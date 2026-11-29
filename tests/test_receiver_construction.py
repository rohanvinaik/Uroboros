"""Source authority, finite receiver AST lowering and actual checked adoption."""

import json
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
