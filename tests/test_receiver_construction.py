"""Source authority, finite receiver AST lowering and actual checked adoption."""

import ast
import json
import textwrap
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import build, detective, interface_shape, receiver_construction
from uroboros.harness.receiver_semantic import execution_receipt

SOURCE = """class QueueOfChoices:
    def select(s) -> None | dict[str, str]: raise NotImplementedError
    def permits(s, sorted: str) -> list[str]: raise NotImplementedError
    def apart(s, left: str, right: str) -> None: raise NotImplementedError
    def offer(s, options: list[str], label: str) -> None: raise NotImplementedError
    def same(s, west: str, east: str) -> None: raise NotImplementedError
"""

PROSE = """Implement QueueOfChoices in choices.py.

Requirements:
- apart(s, left: str, right: str) -> None:
  Require value(right) != value(left).
- select(s) -> None | dict[str, str]:
  Return lexicographically smallest valid assignment {variable: value} (minimizing sorted(assignment.items())), or None if unsatisfiable.
- offer(s, options: list[str], label: str) -> None:
  Register variable label with allowed value set (intersect if label already exists).
- same(s, west: str, east: str) -> None:
  Require value(west) == value(east).
- permits(s, sorted: str) -> list[str]:
  Return sorted list of concrete values candidate for sorted that appear in AT LEAST ONE globally valid assignment across all variables (or [] if unsatisfiable).
"""


def _frame(source=SOURCE):
    return {"module": None, "source": source, "starter": source}


def _shape(frame):
    return interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"])


@pytest.mark.parametrize(("before", "after"), [
    ("Implement QueueOfChoices", "Implement DifferentClass"),
    ("in choices.py", "in another.py"),
    ("{variable: value}", "{value: variable}"),
    ("Require value(west) == value(east).", "Require type(west) == type(east)."),
    ("Require value(west) == value(east).", "Require value(west) != value(east)."),
    ("Require value(west) == value(east).", ""),
    ("or None if unsatisfiable.", "or None if unsatisfiable. Unknown variables must raise KeyError."),
    ("or None if unsatisfiable.", "or None if unsatisfiable. Use polynomial time."),
])
def test_open_or_conflicting_clause_keeps_construction_open(before, after):
    frame = _frame()
    plan = receiver_construction.prepare(PROSE.replace(before, after), frame, _shape(frame), "choices.py")
    assert plan["code"] == "receiver_construction:open"
    assert "seat" not in plan


def test_an_example_cannot_hide_an_unread_clause():
    frame = _frame()
    examples = """
Worked example:

| Call | Expected |
|---|---|
| `select()` | returns `{}`; raise on unknown variables |
"""
    plan = receiver_construction.prepare(PROSE + examples, frame, _shape(frame), "choices.py")
    assert plan["code"] == "receiver_construction:open"
    assert "raise on unknown variables" in plan["unread"][-1]["text"]


def test_existing_receiver_semantics_remain_open():
    frame = _frame(SOURCE.replace("def permits(s, sorted: str) -> list[str]: raise NotImplementedError",
                                  "def permits(s, sorted: str) -> list[str]: return [sorted]"))
    plan = receiver_construction.prepare(PROSE, frame, _shape(frame), "choices.py")
    assert plan["code"] == "receiver_construction:open"
    assert "Existing receiver code" in plan["detail"]


def test_lower_refuses_foreign_source_prose_path_and_public_basis():
    frame = _frame()
    shape = _shape(frame)
    opening = receiver_construction.prepare(PROSE, frame, shape, "choices.py")
    basis = "b" * 64
    execution = execution_receipt(opening["source_sha256"], "c" * 64, basis, [])

    def lower(prose=PROSE, source=SOURCE, path="choices.py", prior=execution, expected=execution, active_basis=basis):
        return receiver_construction.lower(opening, prose, frame, shape, path, source, active_basis, prior, expected)

    assert lower()["outcome"] == "written"
    for result in (lower(prose=PROSE + "\n"), lower(source=SOURCE + "\n"), lower(path="relocated.py"),
                   lower(prior={**execution, "history": "foreign"}), lower(expected={**execution, "observer": "foreign"}),
                   lower(active_basis="f" * 64)):
        assert result["code"] == "receiver_construction:stale_basis"


def _no_writer(*_args):
    pytest.fail("the closed receiver fragment permits zero model calls")


def _build(tmp_path, frame):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the production candidate sandbox")
    return build.build({"path": "choices.py", "prose": PROSE, "interface": frame},
                       tmp_path / "run", "qwen3.5-4b", chat=_no_writer, interface_attempts=1)


def _step(method, args, expected):
    return {"method": method, "args": args, "expect": {"return": expected}}


def test_renamed_and_reordered_public_roles_compile_and_reach_real_observer(tmp_path):
    frame = _frame()
    frame["histories"] = [{"steps": [
        _step("select", [], {}),
        _step("offer", [["red", "green", "blue"], "zulu"], None),
        _step("offer", [["green", "red"], "able"], None),
        _step("offer", [["red", "green"], "middle"], None),
        _step("offer", [["blue", "red", "yellow"], "zulu"], None),
        _step("apart", ["zulu", "able"], None),
        _step("same", ["able", "middle"], None),
        _step("permits", ["able"], ["green", "red"]),
        _step("permits", ["zulu"], ["blue", "red"]),
        _step("select", [], {"able": "green", "middle": "green", "zulu": "blue"}),
        _step("offer", [["red"], "zulu"], None),
        _step("permits", ["able"], ["green"]),
        _step("apart", ["able", "middle"], None),
        _step("permits", ["able"], []),
        _step("select", [], None),
    ]}]
    result = _build(tmp_path, frame)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert result["attempts"] == []
    opening = result["compiled_opening"]
    assert opening["selected"] and opening["semantic_decision"]["evidence"]["adopted"] == result["selected_sha256"]
    assert opening["warrant"]["roles"]["register"]["operands"] == ["label", "options"]
    assert opening["warrant"]["roles"]["different"]["operands"] == ["right", "left"]
    for role in opening["warrant"]["roles"].values():
        start, stop = role["source"]["span"]
        assert PROSE[start:stop] == role["source"]["text"]
    assert "history:0:14" in opening["transition"]["gained"] and not opening["transition"]["lost"]
    candidate = Path(result["selected"]).read_text()
    observed = interface_shape.inspect_interface(frame["source"], candidate, None)
    assert observed["signatures"] == _shape(frame)["signatures"]


def test_protected_supplied_check_prevents_compiler_adoption(tmp_path):
    frame = _frame()
    frame["tests"] = {"checks.py": """import unittest
from choices import QueueOfChoices

class Protected(unittest.TestCase):
    def test_original_return(self):
        with self.assertRaises(NotImplementedError):
            QueueOfChoices().select()
"""}
    result = _build(tmp_path, frame)
    assert result["outcome"] == "refused"
    assert result["residuals"][0]["code"] == "interface:receiver_construction_open"
    opening = result["compiled_opening"]
    assert not opening["selected"] and not result["attempts"]
    assert opening["transition"]["gained"]
    lost, = opening["transition"]["lost"]
    assert lost.startswith("test:checks.py:") and lost.endswith("Protected.test_original_return")
    assert opening["semantic_decision"]["evidence"]["adopted"] == opening["warrant"]["source_sha256"]
    assert opening["warrant"]["source_sha256"] == result["residuals"][0]["detail"]["incumbent"]
    assert (tmp_path / "run" / "baseline" / "choices.py").read_text() == SOURCE


def test_v3_compiled_opening_keeps_the_plan_independent_of_the_checked_result(tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir()
    result = _build(raw, _frame())
    assert result["compiled_opening"]["selected"]
    (raw / "brief.txt").write_text(PROSE)
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "run_id": "compiled-opening", "project_id": "Uroboros", "family_id": "receiver",
        "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
        "inputs": ["brief.txt"], "provenance": "run/brief.json",
    }))

    def pack(label):
        bundle = tmp_path / label
        record = record_run.pack(raw, case, bundle)
        assert record_run.verify(bundle) == record
        event = "run/compiled_opening:semantic_question:1"
        return bundle, record, event

    bundle, record, event = pack("valid")
    before = session_arc.question(bundle, record, event)
    after = session_arc.outcome(bundle, record, event)["answers"]
    assert before["plan"] == result["compiled_opening"]["warrant"]
    assert before["grounding"]["code"] == "receiver_construction:grounded"
    assert before["requests"] == [] and "checked_action" not in before and "observation" not in before
    assert after["checked_action"][0]["value"] == result["compiled_opening"]["transition"]
    assert "observation" in after and "reply" not in after and "next_request" not in after

    observation = raw / "run" / "compiled_opening" / "observations.json"
    observation.unlink()
    bundle, record, event = pack("absent-outcome")
    assert session_arc.question(bundle, record, event) == before
    after = session_arc.outcome(bundle, record, event)["answers"]
    assert "observation" not in after and "checked_action" not in after

    authority = raw / "run" / "receiver_construction.json"
    edited = json.loads(authority.read_text())
    edited["roles"]["equal"]["source"]["text"] += " changed"
    authority.write_text(json.dumps(edited))
    _, record, event = pack("different-authority")
    assert not any(row["id"] == event for row in record["iterations"])


GRAPH = """class Routes:
    def cluster(_item2) -> list[list[str]]: raise NotImplementedError
    def visit(self, end: str, start: str) -> None: raise NotImplementedError
    def can_get(self, end: str, start: str) -> bool: raise NotImplementedError
"""

GRAPH_PROSE = """Implement Routes in routes.py.

Requirements:
- can_get(self, end: str, start: str) -> bool:
  Return True if start and end are registered nodes and there is a directed path of 0 or more edges from start to end; else False.
- cluster(_item2) -> list[list[str]]:
  Return components of mutual directed reachability, with vertices in each component sorted and components sorted by their first vertex.
- visit(self, end: str, start: str) -> None:
  Register both start and end as nodes and add directed edge start -> end.
"""


@pytest.mark.parametrize("case", ["complete", "partial", "destructive"])
def test_compiled_directed_opening_checks_selected_program_and_freezes_settled_cells(tmp_path, case):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the production candidate sandbox")
    starter, prose = GRAPH, GRAPH_PROSE
    partial = case != "complete"
    if partial:
        starter += "    def distance(self, start: str, end: str) -> int: raise NotImplementedError\n"
        prose += (
            "- distance(self, start: str, end: str) -> int:\n"
            "  Return the minimum number of directed edges from start to end if both are "
            "registered and a path exists; else -1.\n"
        )
    assert_calls = """
        for index in range(96):
            graph.visit(str(index + 1), str(index))
        self.assertTrue(graph.can_get("96", "0"))
        self.assertFalse(graph.can_get("0", "96"))
        self.assertTrue(graph.can_get("96", "96"))
        self.assertFalse(graph.can_get("x", "x"))
        graph.visit("0", "96")
        self.assertEqual(graph.cluster(), [sorted(str(index) for index in range(97))])
"""
    independent = {
        "accept.py": """
import unittest
from routes import Routes

class Acceptance(unittest.TestCase):
    def test_direction_and_components(self):
        graph = Routes()
""" + assert_calls,
    }
    payloads = []

    def write(_endpoint, payload, _timeout, _api):
        payloads.append(payload)
        assert partial
        assert "format" not in payload
        assert "Define only these methods: distance." in payload["messages"][0]["content"]
        body = """\
seen = {start}
frontier = [start] if start in self._uroboros_edges else []
distance = 0
while frontier:
    if end in frontier:
        return distance
    following = []
    for node in frontier:
        for neighbor in self._uroboros_edges[node]:
            if neighbor not in seen:
                seen.add(neighbor)
                following.append(neighbor)
    frontier = following
    distance += 1
return -1
"""
        if case == "destructive":
            body = body.replace("        return distance", "        self._uroboros_edges.clear()\n        return distance")
        return "def distance(self, start, end):\n" + textwrap.indent(body, "    "), {"done_reason": "stop"}

    raw = tmp_path / "raw"
    result = build.build(
        {"path": "routes.py", "prose": prose, "interface": {**_frame(starter), "tests": independent}},
        raw / "run", "qwen3.5-4b", chat=write, interface_attempts=1,
    )
    opening = result["compiled_opening"]
    assert opening["selected"] and not opening["transition"]["lost"]
    assert opening["warrant"]["open_cells"] == (["distance"] if partial else [])
    assert len(payloads) == int(partial)
    if case == "destructive":
        assert result["outcome"] == "refused" and "selected" not in result
        attempt, = result["attempts"]
        assert not attempt["selected"] and attempt["gained"]
        assert not attempt["receiver_progress"]["completed_prefix_losses"]
        measured = json.loads((raw / "run/attempt_01/candidate/observations.json").read_text())
        rows = measured["rows"]
        unmet = attempt["compiled_controls_unmet"]
        assert unmet and {row["step"]["method"] for row in rows if row["id"] in unmet} == {"can_get", "cluster"}
        assert any(
            one.get("step", {}).get("method") == two.get("step", {}).get("method") == "distance"
            and one["status"] == "passed" and two["status"] == "contradicted"
            and three["step"]["method"] == "can_get" and three["status"] == "contradicted"
            and four["step"]["method"] == "cluster" and four["status"] == "contradicted"
            for one, two, three, four in zip(rows, rows[1:], rows[2:], rows[3:])
        )
        (raw / "brief.txt").write_text(prose)
        case = tmp_path / "case.json"
        case.write_text(json.dumps({
            "run_id": "compiled-controls", "project_id": "Uroboros", "family_id": "receiver",
            "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
            "inputs": ["brief.txt"], "provenance": "run/brief.json",
        }))
        bundle = tmp_path / "bundle"
        record = record_run.pack(raw, case, bundle)
        assert record_run.verify(bundle) == record
        path = raw / "run/attempt_01/decision.json"
        path.write_text(json.dumps({**attempt, "compiled_controls_unmet": []}))
        with pytest.raises(ValueError, match="compiler-enrolled control"):
            record_run.pack(raw, case, tmp_path / "altered-bundle")
        return
    assert result["outcome"] == "checked_histories", result["residuals"]
    if partial:
        attempt, = result["attempts"]
        assert attempt["baseline"] == opening["warrant"]["candidate_sha256"]
        assert attempt["selected"] and not attempt["lost"]
        feedback = next(message["content"] for message in payloads[0]["messages"]
                        if "Python ran the retained source." in message["content"])
        witness, _ = json.JSONDecoder().raw_decode(feedback.split("call without the state it needs.\n", 1)[1])
        calls = witness["history"]["executed_prefix"]
        assert calls[-1]["method"] == "distance" and calls[-1]["status"] == "contradicted"
        assert all(call["status"] != "contradicted" for call in calls[:-1])
    else:
        assert result["selected_sha256"] == opening["warrant"]["candidate_sha256"]
