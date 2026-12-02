"""Conservative composition of source-backed finite receiver obligations."""

import json
import textwrap
from copy import deepcopy

import pytest

from scripts import record_run
from uroboros.harness import (
    build,
    contract,
    interface_build,
    interface_repair,
    interface_shape,
    model,
    receiver_norms,
    receiver_progress,
    receiver_public_reading,
    receiver_public_trial,
    receiver_semantic,
    receiver_specification,
    state_contract,
)
from uroboros.harness import (
    receiver_public_relation as public,
)

SOURCE = """class Ledger:
    def __init__(self):
        self.face = 5
        self.stored = 2

    def display(self, screen: str) -> int:
        return self.face

    def saved(self, label: str) -> int:
        return self.stored

    def serial(self) -> str:
        return "device"

    def turn(self, setting: int) -> None:
        self.face = setting

    def scan(self, screen: str) -> int:
        return self.face
"""
PROSE = """The display and saved calls read their respective values without changing them.
The scan returns the value from display.
{effect}
The serial read reports the device name.
The first face is 5.
The initial saved value is 2.
The turn sets display to setting.

display("north") returns 5
turn(9) returns None
display("north") returns 9
saved("paper") returns 2
serial() returns "device"
"""


def _inputs(source, prose):
    signatures = interface_shape.inspect_interface(source, source, None)["signatures"]
    catalog = receiver_norms.catalog(prose, signatures, whole_clauses=True, include_context=True)
    semantics = state_contract.derive(prose, signatures, norm_lines=catalog["excluded"], allow_single=True)
    return signatures, catalog, semantics


def test_trial_needs_exact_typed_prefix_and_preserves_native_outcome_equality():
    setter = {"method": "seed", "args": [True, {"one": 1, "two": 2}], "kwargs": {}, "expect": {"return": None}}
    terminal = {"method": "read", "args": [], "kwargs": {}, "expect": {"return": {"a": True, "b": 1}}}
    rival = {**terminal, "expect": {"return": {"a": 1, "b": 1}}}
    history = {"construct": {"args": [], "kwargs": {}}, "steps": [setter, terminal]}
    key = "relation1:effect"
    plan = {"comparisons": {key: ["wrong_sort"]}, "traces": {key: history},
            "relation": {"operators": {"relation1": {"alternatives": {"wrong_sort": rival}}}}}
    link = {"history": key, "law": "relation1:projection"}
    row_id = "history:0:1"
    row = {"status": "passed", "step": terminal, "prefix_length": 2, "observed": {"return": {"b": 1, "a": True}}}
    projection = {"runnable": {"history:0"}, "completed_steps": {"history:0:0"}}
    checked = receiver_public_trial.comparison(plan, row_id, link, [history], row, projection)
    assert checked["requirement_matches"] and checked["rivals_excluded"] == ["wrong_sort"]
    for args in ([1, {"one": 1, "two": 2}], [True, {"two": 2, "one": 1}]):
        changed = {**history, "steps": [{**setter, "args": args}, terminal]}
        assert receiver_public_trial.comparison(plan, row_id, link, [changed], row, projection) is None
    mismatch = {**row, "step": rival}
    assert receiver_public_trial.comparison(plan, row_id, link, [history], mismatch, projection)["standing"] == "unavailable"
    fractional_length = {**row, "prefix_length": 2.0}
    assert receiver_public_trial.comparison(plan, row_id, link, [history], fractional_length, projection)["standing"] == "unavailable"
    outside = {**row, "status": "contradicted", "observed": {"return": {"a": False, "b": 1}}}
    checked = receiver_public_trial.comparison(plan, row_id, link, [history], outside, projection)
    assert checked["standing"] == "outside_family" and checked["requirement_matches"] is False

    legacy = {**row, "status": "contradicted", "observed": {"unsupported_type": "dict"}}
    assert receiver_public_trial.comparison(plan, row_id, link, [history], legacy, projection) == (
        receiver_public_trial.comparison(plan, row_id, link, [history], mismatch, projection)
    )


def test_reached_requires_exact_typed_linked_row_even_without_an_enrolled_rival():
    authority, source, observer, behavior = "authority", "source", "observer", "behavior"
    observer_basis = {"observer": "native"}
    first = {"method": "seed", "args": [], "kwargs": {}}
    step = {"method": "put", "args": [True], "kwargs": {"a": 1, "b": 2},
            "expect": {"return": None}, "source": {"basis": authority}}
    histories = [{"construct": {"args": [], "kwargs": {}}, "steps": [first, step]}]
    row_id = "history:0:1"
    links = {row_id: {"history": "relation1:checked", "law": "relation1:example", "cone": ["put"]}}
    first_row = {"id": "history:0:0", "step": first, "prefix_length": 1,
                 "status": "unjudged", "observed": {"return": None}}
    row = {"id": row_id, "step": step, "prefix_length": 2, "status": "contradicted", "observed": {"return": 4}}
    measured = {"code": "interface:observed", "test_inventory": [], "rows": [first_row, row],
                "receiver_execution": {"source_sha256": source, "observer_sha256": observer,
                                       "histories_sha256": interface_repair.histories_sha256(histories),
                                       "histories_format": interface_repair.HISTORIES_FORMAT},
                "semantic_execution": receiver_semantic.execution_receipt(source, observer_basis, behavior, histories)}

    def reached(observation):
        return receiver_progress.reached(links, observation, source, histories, observer, behavior, authority,
                                         observer_basis=observer_basis, public_plan={"comparisons": {}})

    assert reached(measured)["scope"] == ["put"]
    for wrong in ({**row, "step": {**step, "args": [1]}},
                  {**row, "step": {**step, "kwargs": {"b": 2, "a": 1}}},
                  {**row, "prefix_length": 2.0}):
        assert reached({**measured, "rows": [first_row, wrong]}) is None
    assert reached({**measured, "semantic_execution": {**measured["semantic_execution"], "source": "foreign"}}) is None


def _answer(question, effect):
    readers = {item["call"]["method"]: name for name, item in question["readers"].items()}
    return {
        "decision": "bind", "result_from": readers["display"], "target": readers["saved"],
        "effect": effect, "result_clause": "R2.1", "effect_clause": "R3.1",
        "target_observer_clause": "R1.1", "preserved": [],
        "support": [
            {"kind": "literal", "point": 4, "clause": "R4.1"},
            {"kind": "literal", "point": 0, "clause": "R5.1"},
            {"kind": "initial", "slot": readers["saved"], "point": 3, "clause": "R6.1"},
            {"kind": "argument", "point": 2, "formal": "setting", "clause": "R7.1"},
        ],
    }


def test_prior_roles_use_exact_argumentized_calls_among_mixed_sorts():
    prose = PROSE.format(effect="Save the displayed number when scanning.")
    signatures, catalog, semantics = _inputs(SOURCE, prose)
    questions = public.make(prose, signatures, semantics, catalog)
    reordered = dict(reversed(list(signatures.items())))
    assert questions == public.make(prose, reordered, semantics, catalog)
    question, = questions
    assert question["action"] == {"method": "scan", "args": [], "kwargs": {"screen": "north"}}
    assert len(question["readers"]) == 3
    assert len(question["result_roles"]) == 2
    answer = _answer(question, "copy")
    plan = public._plan(prose, signatures, semantics, question, answer, "scripted")
    assert plan["relation"]["open_clauses"] == []
    assert plan["traces"]["effect"]["steps"][-1]["expect"] == {"return": 9}
    assert plan["traces"]["effect"]["steps"][-1]["args"] == ["paper"]
    assert plan["traces"]["control"]["steps"][-1]["expect"] == {"return": 2}
    assert plan["traces"]["setup4"]["steps"][-2]["args"] == [9]
    wrong = {**answer, "target": "read3"}
    with pytest.raises(ValueError, match="same exact copy sort"):
        public._plan(prose, signatures, semantics, question, wrong, "scripted")
    wrong = {**answer, "preserved": [{"slot": "read1", "action_clause": "R1.1", "observer_clause": "R1.1"}]}
    with pytest.raises(ValueError, match="action premise"):
        public._plan(prose, signatures, semantics, question, wrong, "scripted")
    omitted = deepcopy(answer)
    omitted["support"] = omitted["support"][:-1]
    plan = public._plan(prose, signatures, semantics, question, omitted, "scripted")
    assert [item["id"] for item in plan["relation"]["open_clauses"]] == ["R7.1"]


def test_one_open_effect_question_keeps_the_exact_source_return():
    prose = PROSE.format(effect="The longer-term consequences of scanning remain unspecified.")
    signatures, catalog, semantics = _inputs(SOURCE, prose)
    question, = public.make(prose, signatures, semantics, catalog)
    seen = []

    def read(prompt, form):
        seen.append(prompt["purpose"])
        assert form["required"] == ["choice"]
        return {"choice": "open"}

    selected = receiver_public_reading.binding(prose, question, read)
    assert seen == ["target_effect"]
    assert selected["effect"] == "open"
    plan = public._plan(prose, signatures, semantics, question, selected, "scripted")
    assert set(plan["laws"]) == {"return_prior"}
    assert any(row["id"] == "R3.1" for row in plan["relation"]["open_clauses"])
    assert plan["traces"]["return_only"]["steps"][-1]["expect"] == {"return": 9}


ORDERED = """class Catalog:
    def offer(self, tag: str, weight: int) -> None:
        pass
    def lookup(self, tag: str) -> int | None:
        pass
    def order(self) -> list[str]:
        pass
    def archive(self) -> list[str]:
        pass
"""
ORDERED_PROSE = """Requirements:
- offer(self, tag: str, weight: int) -> None:
  Insert the tag with its weight at the end.
- lookup(self, tag: str) -> int | None:
  If tag is present, move it to the front and return its weight; otherwise return None. {extra}
- order(self) -> list[str]:
  Return current tags in order without changing them.
- archive(self) -> list[str]:
  Return the fixed archival identifiers.

Worked example:
| Call | Expected |
|---|---|
| offer("a", 1) | returns None |
| offer("b", 2) | returns None |
| lookup("b") | returns 2 |
| lookup("missing") | returns None |
| order() | returns ["b", "a"] |
| archive() | returns ["old1", "old2"] |
"""


def test_ordered_guard_binds_distinct_channels_and_cannot_close_other_claim():
    prose = ORDERED_PROSE.format(extra="Also restore the unrelated tally.")
    signatures, catalog, semantics = _inputs(ORDERED, prose)
    question, = public.make(prose, signatures, semantics, catalog)
    answer = {"decision": "bind", "reader": "order", "observer_clause": "R7.1",
              "guard_clause": "R5.1", "hit_clause": "R5.1", "miss_clause": "R5.2",
              "effect": {"operation": "move_first", "clause": "R5.1"},
              "before_hit": ["a", "b"], "before_miss": []}
    plan = public._plan(prose, signatures, semantics, question, answer, "scripted")
    assert plan["traces"]["present"]["steps"][-1]["expect"] == {"return": ["b", "a"]}
    assert plan["traces"]["control"]["steps"][-1]["expect"] == {"return": ["a", "b"]}
    assert plan["traces"]["absent"]["steps"][-1]["args"] == ["b"]
    assert plan["traces"]["absent"]["steps"][-1]["expect"] == {"return": None}
    assert "coverage_gap" not in plan["relation"]
    assert [item["id"] for item in plan["relation"]["open_clauses"]] == ["R5.3"]
    for wrong in (
        {**answer, "reader": "archive"},
        {**answer, "effect": {"operation": "move_last", "clause": "R5.1"}},
        {**answer, "before_miss": ["b"]},
    ):
        with pytest.raises(ValueError):
            public._plan(prose, signatures, semantics, question, wrong, "scripted")
    opened = {**answer, "effect": {"operation": "open"}}
    plan = public._plan(prose, signatures, semantics, question, opened, "scripted")
    assert "hit_effect" not in plan["laws"]
    assert "coverage_gap" not in plan["relation"]


def test_ordered_candidate_uses_authored_projection_values_without_asking_again():
    prose = ORDERED_PROSE.format(extra="").split("Worked example:", 1)[0] + '''Worked example 1:
| Call | Expected |
|---|---|
| offer("a", 1) | returns None |
| offer("b", 2) | returns None |
| lookup("a") | returns 1 |
| order() | returns ["a", "b"] |

Worked example 2:
| Call | Expected |
|---|---|
| offer("a", 1) | returns None |
| lookup("b") | returns None |
| order() | returns ["a"] |
'''
    signatures, catalog, semantics = _inputs(ORDERED, prose)
    question, = public.make(prose, signatures, semantics, catalog)
    asked = []

    def choose(prompt, _form):
        asked.append(prompt["purpose"])
        return {"choice": "1"}

    answer = receiver_public_reading.binding(prose, question, choose)
    assert asked == ["position_effect"]
    assert answer["anchor"] in question["anchors"]
    plan = public._plan(prose, signatures, semantics, question, answer, "scripted")
    present = plan["traces"]["present"]["steps"]
    absent = plan["traces"]["absent"]["steps"]
    assert present[-3]["expect"] == {"return": ["a", "b"]}
    assert present[-2]["args"] == absent[-1]["args"] == ["b"]
    assert present[-2]["expect"] == {"return": 2}
    assert absent[-2]["expect"] == {"return": ["a"]}
    assert absent[-1]["expect"] == {"return": None}
    assert plan["laws"]["hit_result"]["source"]["stored_value_from"]["args"] == ["b", 2]


def test_reconstructs_v1_per_question_format_from_literal_guard_receipt():
    source = "class Volume:\n    def adjust(self, count: int) -> None: pass\n    def read(self) -> int: return 3\n"
    prose = """- adjust(self, count: int) -> None:
  Validate count is non-negative int (not bool); else raise ValueError.

adjust(1) returns None
read() returns 3
"""
    signatures, catalog, semantics = _inputs(source, prose)
    archived_question = {
        "format": "receiver_public_relation/1", "kind": "argument_guard",
        "source": {"kind": "exact_argument_guard", "scope": "adjust", "line": 2, "span": [36, 107],
                   "text": "  Validate count is non-negative int (not bool); else raise ValueError."},
        "formal": "count", "exception": "ValueError", "boundary": "nonnegative", "clauses": [],
    }
    receipt = public.seat(prose, signatures, semantics, [archived_question], None, None)
    assert receipt["readings"][0]["question"] == archived_question
    assert public.reconstruct(prose, signatures, semantics, catalog, receipt) == receipt["plan"]
    del receipt["readings"][0]["question"]["format"]
    assert public.reconstruct(prose, signatures, semantics, catalog, receipt) is None


def test_exact_argument_guard_cannot_be_voted_over_a_given_conflict():
    source = "class Volume:\n    def adjust(self, count: int) -> None: pass\n    def read(self) -> int: return 3\n"
    prose = '''Requirements:
- adjust(self, count: int) -> None:
  Validate count is non-negative int (not bool); else raise ValueError. Update the volume.

adjust(-1) returns None
read() returns 3
'''
    signatures, catalog, semantics = _inputs(source, prose)
    questions = public.make(prose, signatures, semantics, catalog)
    receipt = public.seat(prose, signatures, semantics, questions, None, None)
    assert receipt["code"] == "receiver_public_relation:conflict"
    assert receipt["readings"][0]["calls"] == []
    assert "-1" in receipt["detail"][0]
    assert "plan" not in receipt


@pytest.mark.parametrize("same", [True, False])
def test_exact_refusals_distinguish_shared_support_from_source_conflict(tmp_path, same):
    source = """class Volume:
    def adjust(self, count: int) -> None:
        if type(count) is not int or count <= 0:
            raise ValueError

    def read(self) -> int:
        return 3
"""
    exception = "ValueError" if same else "TypeError"
    prose = f"""- adjust(self, count: int) -> None:
  Validate count is positive int (not bool); else raise ValueError.
  Validate count is positive int (not bool); else raise {exception}.

adjust(3) returns None
read() returns 3
"""
    run = tmp_path / "run"
    result = build.build({"path": "volume.py", "prose": prose,
                          "interface": {"module": None, "source": source, "starter": source}},
                         run, "qwen3.5-4b", chat=lambda *_: pytest.fail("unexpected writer"))
    publication = json.loads((run / "receiver_public_relation.json").read_text())
    if same:
        assert result["outcome"] == "checked_histories"
        checked = json.loads((run / "receiver_public_relation_checked.json").read_text())
        first, second = checked["clauses"].values()
        assert first["standing"] == second["standing"] == "checked"
        assert first["rows"] == second["rows"] and len(first["rows"]) == 4
        assert first["source"]["span"] != second["source"]["span"]
    else:
        assert result["outcome"] == "refused" and not result["attempts"]
        [finding] = publication["detail"]
        assert finding["overlap"] == -1 and finding["scope"] == "adjust"
        assert finding["left"]["expect"] == {"raises": "ValueError"}
        assert finding["right"]["expect"] == {"raises": "TypeError"}


def test_raw_suffix_pass_does_not_veto_a_completed_prefix_gain(tmp_path):
    source = """class Counter:
    def __init__(self):
        self.n = 0

    def set(self, count: int) -> None:
        self.n = count
        return count

    def value(self) -> int:
        return self.n
"""
    prose = "set(3) returns None\nvalue() returns 3\n"
    result = build.build({"path": "counter.py", "prose": prose,
                          "interface": {"module": None, "source": source, "starter": source}},
                         tmp_path / "run", "qwen3.5-4b", interface_attempts=1,
                         chat=lambda *_: ("def set(self, count: int) -> None:\n    return None\n", {}))
    [attempt] = result["attempts"]
    assert attempt["selected"] and attempt["next_action"] == "retain_progress"
    assert attempt["transition"]["lost"] == ["history:0:1"]
    progress = attempt["receiver_progress"]
    assert progress["completed_prefix_gains"] == ["history:0:0"]
    assert progress["preserved"] and not attempt["lost"]
    assert result["residuals"][-1]["code"] == "interface:repair_ceiling"


@pytest.mark.parametrize("guard", [False, True])
@pytest.mark.parametrize("raises", [False, True])
def test_literal_outcomes_use_the_same_scoped_python_question_alongside_a_guard(tmp_path, guard, raises):
    source = """class Choice:
    def adjust(self, count: int) -> None:
        if type(count) is not int or count <= 0:
            raise ValueError

    def select(self, mode: str) -> object:
        return ["north", 1]
"""
    branch = "raise ValueError." if raises else 'return ["south", 2].'
    expected = {"raises": "ValueError"} if raises else {"return": ["south", 2]}
    validation = ("- adjust(self, count: int) -> None:\n"
                  "  Validate count is positive int (not bool); else raise ValueError.\n") if guard else ""
    prose = f"""{validation}- select(self, mode: str) -> object:
  If mode is 'a', return ["north", 1].
  If mode is 'b', {branch}

adjust(3) returns None
select('a') returns ["north", 1]
"""
    calls = []

    def withheld(_endpoint, request, *_):
        calls.append(request)
        raise model.TransportError("writer reply withheld")

    run = tmp_path / "run"
    result = build.build({"path": "choice.py", "prose": prose,
                          "interface": {"module": None, "source": source, "starter": source}},
                         run, "qwen3.5-4b", chat=withheld, interface_attempts=1)
    [attempt] = result["attempts"]
    assert len(calls) == 1 and attempt["code"] == "interface:transport_unavailable"
    assert attempt["wire_construction"]["scope"] == ["select"]
    witness = attempt["construction"]["warrant"]["observation"]
    assert witness["step"]["args"] == ["b"] and witness["step"]["expect"] == expected
    assert witness["observed"] == {"return": ["north", 1]}
    assert (run / "receiver_coverage.json").is_file()
    native = json.loads((run / "baseline" / "observations.json").read_text())
    semantics = json.loads((run / "receiver_contract.json").read_text())["semantics"]
    histories = semantics["histories"]
    measured = receiver_specification.measure(histories, native)
    assert measured["source_sha256"] == native["receiver_execution"]["source_sha256"]
    wrong_source = "f" * 64
    foreign = receiver_specification.measure(histories, native, source_sha256=wrong_source)
    assert not receiver_specification.attests(foreign, histories, wrong_source)
    assert receiver_specification.checked_witness(foreign) is None


@pytest.mark.parametrize("starter", ["ready", "stub_guard", "broken_reader"])
def test_cli_keeps_exact_guard_conflict_and_independent_sibling(tmp_path, monkeypatch, starter):
    source = """class Volume:
    def adjust(self, count: int) -> None:
        pass

    def increase(self, count: int) -> None:
        if type(count) is not int or count <= 0:
            raise ValueError

    def read(self) -> int:
        return 3
"""
    if starter == "stub_guard":
        source = source.replace("raise ValueError", "pass")
    elif starter == "broken_reader":
        source = source.replace("return 3", "return 42")
    prose = """Requirements:
- adjust(self, count: int) -> None:
  Validate count is non-negative int (not bool); else raise ValueError.
- increase(self, count: int) -> None:
  Validate count is positive int (not bool); else raise ValueError.

adjust(-1) returns None
increase(3) returns None
read() returns 3
"""
    (tmp_path / "brief.txt").write_text(prose)
    (tmp_path / "volume.py").write_text(source)
    monkeypatch.setattr(model, "chat", lambda *a, **kw: pytest.fail("unexpected inference"))
    run = tmp_path / "run"
    contract.main(["--model", "qwen3.5-4b", "build", str(tmp_path / "brief.txt"), "--interface",
                   str(tmp_path / "volume.py"), "--path", "volume.py", "--out", str(run)])
    result = json.loads((run / "build.json").read_text())
    receipt = json.loads((run / "receiver_public_relation.json").read_text())
    assert receipt["plan"]["laws"].keys() == {"relation2:integer_guard"}
    conflicts = receipt["plan"]["relation"]["conflicts"]
    assert conflicts[0]["source"]["scope"] == "adjust"
    assert conflicts[0]["worked_call"]["expect"] == {"return": None}
    assert result["receiver_source_conflicts"] == conflicts
    assert result["outcome"] == "refused"
    assert result["attempts"] == []
    assert result["residuals"] == [{"code": "receiver_public_relation:conflict", "detail": conflicts}]
    checked = json.loads((run / "receiver_public_relation_checked.json").read_text())
    standing = "unobserved" if starter == "stub_guard" else "checked"
    assert checked["clauses"]["relation2:integer_guard"]["standing"] == standing
    assert result["receiver_partial_source"]["observations_passed"] >= 2
    if starter != "ready":
        baseline = json.loads((run / "baseline" / "observations.json").read_text())
        assert any(row["status"] == "contradicted" for row in baseline["rows"])
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "public:conflicting_guards", "project_id": "Uroboros",
                                "family_id": "receiver", "split": "development", "mode": "replay",
                                "entrypoint": "build", "execution_roots": ["run"],
                                "inputs": ["brief.txt", "volume.py"], "provenance": "run/brief.json"}))
    bundle = tmp_path.parent / f"guard-conflict-record-{starter}"
    record = record_run.pack(tmp_path, case, bundle)
    assert record_run.verify(bundle) == record


@pytest.mark.parametrize("copy", [True, False])
@pytest.mark.parametrize("reorder", [False, True])
def test_actual_cli_composes_guard_and_reviewed_effect(copy, reorder, tmp_path, monkeypatch):
    path = tmp_path / "raw"
    path.mkdir()
    source = SOURCE.replace("        self.face = setting", textwrap.indent(
        "if type(setting) is not int or setting < 0:\n    raise ValueError\nself.face = setting", "        ",
    ))
    if reorder:
        header, *members = source.split("\n\n    def ")
        source = "\n\n    def ".join([header, *reversed(members)])
    prose = PROSE.format(effect=(
        "Put that value in the saved slot when you scan." if copy else "Leave the saved slot alone when you scan."
    )).replace(
        "The turn sets display to setting.",
        "Requirements:\n- turn(self, setting: int) -> None:\n"
        "  Validate setting is non-negative int (not bool); else raise ValueError. "
        "The turn sets display to setting.",
    )
    paths = {"brief.txt": prose, "ledger.py": source}
    for name, content in paths.items():
        (path / name).write_text(content)
    requests = []

    def chat(_endpoint, request, _timeout, _api):
        requests.append(request)
        if "format" not in request:
            return "def scan(self, screen: str) -> int:\n    self.stored = self.face\n    return self.face", {}
        payload = json.loads(request["messages"][-1]["content"])
        assert payload["protocol"] == "receiver_public_source_review/1"
        assert not {"histories", "counterfactuals"} & payload.keys()
        bindings = {"return_source": {"actor": "scan", "meaning": "display('north')", "citation": "R2.1"},
                    "effect": {"actor": "scan", "meaning": f"{'copy' if copy else 'preserve'}: saved('paper')",
                               "citation": "R3.1"}}
        return json.dumps({"answer": {"decision": "confirm", "reason": "Exact public roles and source fragments.",
                                      "bindings": bindings}}), {}

    native = build.build
    monkeypatch.setattr(build, "build", lambda *a, **kw: native(*a, **kw, chat=chat))
    monkeypatch.setattr(model, "chat", lambda *a, **kw: pytest.fail("unexpected inference"))
    run = path / "run"
    contract.main(["--model", "qwen3.5-4b", "build", str(path / "brief.txt"), "--interface",
                   str(path / "ledger.py"), "--path", "ledger.py", "--out", str(run)])
    result = json.loads((run / "build.json").read_text())
    assert result["outcome"] == "checked_histories", result["residuals"]
    receipt = json.loads((run / "receiver_public_relation.json").read_text())
    assert {reading["question"]["kind"] for reading in receipt["readings"]} == {"prior_read_effect", "argument_guard"}
    if copy:
        request = next(row for row in requests if "format" not in row)
        assert "Resolve this checked public obligation" in request["messages"][-1]["content"]
        assert result["attempts"][0]["wire_construction"]["scope"] == ["scan"]
        trial = result["attempts"][0]["construction"]["warrant"]["checked_trial"]
        assert trial["requirement_matches"] is False and trial["rivals_matching"] == ["effect"]
        assert json.dumps(trial, ensure_ascii=False) in request["messages"][-1]["content"]
    else:
        assert not any("format" not in row for row in requests)
    checks = json.loads((run / "receiver_public_relation_checked.json").read_text())
    assert all(row["standing"] == "checked" for row in checks["clauses"].values())
    assert checks["residual"] is None
    assert len(checks["checked_trials"]) == 1
    assert checks["checked_trials"][0]["requirement_matches"] is True
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "public:combined", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "replay", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": list(paths), "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    record = record_run.pack(path, case, bundle)
    assert record_run.verify(bundle) == record
    if copy:
        file = run / "receiver_public_relation_checked.json"
        exact = file.read_bytes()
        checks["clauses"][next(iter(checks["clauses"]))]["standing"] = "unobserved"
        file.write_text(json.dumps(checks))
        with pytest.raises(ValueError, match="finite public clause standing"):
            record_run.pack(path, case, tmp_path / "forged")
        file.write_bytes(exact)
        file = run / "receiver_public_relation.json"
        review = receipt["readings"][0]["calls"][-1]["request"]["payload"]
        message = review["messages"][-1]
        message["content"] = message["content"].replace("Original worked outcomes", "Editable worked outcomes")
        file.write_text(json.dumps(receipt))
        with pytest.raises(ValueError, match="receiver keyed grounding differs"):
            record_run.pack(path, case, tmp_path / "forged-review")


SHELF = """class Shelf:
    def __init__(self):
        self.books = {}
        self.sequence = []

    def publish(self, title: str, copies: int) -> None:
        if title not in self.books:
            self.sequence.append(title)
        self.books[title] = copies

    def preview(self, *, title: str) -> int | None:
        if title not in self.books:
            return None
        self.sequence.remove(title)
        self.sequence.append(title)
        return self.books[title]

    def catalog(self) -> list[str]:
        return self.sequence.copy()
"""

SHELF_PROSE = """Use publish(title, copies) to record the title and its copy count.
Use preview(title=title) to read the count. If the title is absent, return None and leave the catalog unchanged. When the title is present, return its count and move it to the last position.
Catalog returns the current list ordered from first to last.

First example:
| Call | Expected |
|---|---|
| publish("a", 2) | returns None |
| publish("b", 4) | returns None |
| publish("c", 8) | returns None |
| catalog() | returns ["a", "b", "c"] |
| preview(title="z") | returns None |

Second example:
| Call | Expected |
|---|---|
| catalog() | returns [] |
| preview(title="a") | returns None |
"""


def test_prospective_branch_with_only_worked_misses_on_normal_cli(tmp_path, monkeypatch):
    path = tmp_path / "raw"
    path.mkdir()
    (path / "shelf.py").write_text(SHELF)
    (path / "brief.txt").write_text(SHELF_PROSE)
    sheets = []

    def chat(_endpoint, request, _timeout, _api):
        payload = json.loads(request["messages"][-1]["content"])
        assert payload["protocol"] == "receiver_public_source_review/1", payload
        sheets.append(payload)
        bindings = {
            "present_effect": {"actor": "preview", "meaning": "move_last", "citation": "R2.3"},
            "absent_effect": {"actor": "preview", "meaning": "preserve", "citation": "R2.2"},
            "present_result": {"actor": "preview", "meaning": "read_member", "citation": "R2.3"},
            "absent_result": {"actor": "preview", "meaning": "absent_result", "citation": "R2.2"},
            "value_producer": {"actor": "publish", "meaning": "copies", "citation": "R1.1"},
        }
        return json.dumps({"answer": {"decision": "confirm", "reason": "The source places the member last.",
                                      "bindings": bindings}}), {}

    native = build.build
    monkeypatch.setattr(build, "build", lambda *a, **kw: native(*a, **kw, chat=chat))
    monkeypatch.setattr(model, "chat", lambda *a, **kw: pytest.fail("unexpected inference"))
    run = path / "run"
    contract.main(["--model", "qwen3.5-4b", "build", str(path / "brief.txt"), "--interface",
                   str(path / "shelf.py"), "--path", "shelf.py", "--out", str(run)])
    receipt = json.loads((run / "receiver_public_relation.json").read_text())
    assert receipt["format"] == public.CURRENT
    reading, = receipt["readings"]
    [first] = reading["attempts"]
    assert first["review"]["decision"] == "confirm"
    assert len(sheets) == 1
    assert not {"histories", "counterfactuals"} & sheets[0].keys()
    checks = json.loads((run / "receiver_public_relation_checked.json").read_text())
    assert set(checks["clauses"]) == {f"relation1:{law}" for law in (
        "membership", "hit_result", "miss_result", "read_control", "miss_effect", "hit_effect", "lookup_present",
        "lookup_absent",
    )}
    assert all(row["standing"] == "checked" for row in checks["clauses"].values())
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "public:unoccupied", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "replay", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": ["brief.txt", "shelf.py"],
                                "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    record = record_run.pack(path, case, bundle)
    assert record_run.verify(bundle) == record
    first["public_basis_sha256"] = "0" * 64
    signatures, catalog, semantics = _inputs(SHELF, SHELF_PROSE)
    assert public.reconstruct(SHELF_PROSE, signatures, semantics, catalog, receipt) is None


@pytest.mark.parametrize("case", ["preview", "catalog", "catalog_wrong_type"])
def test_cli_codec_failure_preserves_only_a_proved_mismatch(tmp_path, monkeypatch, case):
    opaque_list = "value = []\n        value.append(value)\n        return value"
    if case == "preview":
        source = SHELF.replace("return self.books[title]", opaque_list)
    else:
        source = SHELF.replace("        if title not in self.books:\n            return None",
                               "        self.previewed = True\n        if title not in self.books:\n            return None")
        unencoded = "value = {}\n        value['loop'] = value\n        return value" if case.endswith("_wrong_type") else opaque_list
        source = source.replace("return self.sequence.copy()", "if getattr(self, 'previewed', False):\n"
                                "            " + unencoded.replace("\n", "\n    ") + "\n        return self.sequence.copy()")
    (tmp_path / "shelf.py").write_text(source)
    (tmp_path / "brief.txt").write_text(SHELF_PROSE)
    requests = []

    def chat(_endpoint, request, _timeout, _api):
        try:
            payload = json.loads(request["messages"][-1]["content"])
        except json.JSONDecodeError:
            requests.append(request)
            raise TimeoutError("withhold the writer reply")
        assert payload["protocol"] == "receiver_public_source_review/1"
        bindings = {
            "present_effect": {"actor": "preview", "meaning": "move_last", "citation": "R2.3"},
            "absent_effect": {"actor": "preview", "meaning": "preserve", "citation": "R2.2"},
            "present_result": {"actor": "preview", "meaning": "read_member", "citation": "R2.3"},
            "absent_result": {"actor": "preview", "meaning": "absent_result", "citation": "R2.2"},
            "value_producer": {"actor": "publish", "meaning": "copies", "citation": "R1.1"},
        }
        return json.dumps({"answer": {"decision": "confirm", "reason": "The source places the member last.",
                                      "bindings": bindings}}), {}

    native = build.build
    monkeypatch.setattr(build, "build", lambda *a, **kw: native(*a, **kw, chat=chat))
    monkeypatch.setattr(model, "chat", lambda *a, **kw: pytest.fail("unexpected inference"))
    run = tmp_path / "run"
    contract.main(["--model", "qwen3.5-4b", "build", str(tmp_path / "brief.txt"), "--interface",
                   str(tmp_path / "shelf.py"), "--path", "shelf.py", "--out", str(run)])

    result = json.loads((run / "build.json").read_text())
    measured = json.loads((run / "baseline" / "observations.json").read_text())
    kind = "dict" if case.endswith("_wrong_type") else "list"
    partial = [row for row in measured["rows"] if row.get("observed") == {"unsupported_type": kind}]
    assert partial and all(row["return_kind"] == kind for row in partial)
    plan = json.loads((run / "receiver_public_relation.json").read_text())["plan"]
    links = json.loads((run / "receiver_keyed_obligations.json").read_text())
    histories = json.loads((run / "receiver_contract.json").read_text())["semantics"]["histories"]
    source_hash = measured["receiver_execution"]["source_sha256"]
    projection = receiver_progress.project(measured, source_hash, histories, result["observer_sha256"])
    compared = {fact["row"]: fact for fact in receiver_public_trial.checked(plan, links, measured, histories, projection)}
    judged = {row["id"]: row for row in partial if "expect" in row["step"]}
    assert judged.keys() - compared.keys()
    if case == "catalog":
        assert {row["status"] for row in judged.values()} == {"unavailable"}
        assert not requests
        assert result["residuals"][-1]["code"] == "interface:coverage_unavailable"
        [trial] = [compared[point] for point in judged.keys() & compared.keys()]
        assert trial["standing"] == "unavailable"
        assert trial["requirement_matches"] is None
        assert not trial["rivals_matching"] and not trial["rivals_excluded"]
    else:
        assert {row["status"] for row in judged.values()} == {"contradicted"}
        assert requests
        issued = json.loads((run / "attempt_01" / "request.json").read_text())
        assert issued == requests[0]
        warrant = result["attempts"][0]["construction"]["warrant"]
        assert warrant["observation"] == judged[warrant["row"]]
        assert f'"return_kind": "{kind}"' in issued["messages"][-1]["content"]
        if case == "preview":
            assert "checked_trial" not in warrant
        else:
            trial = warrant["checked_trial"]
            assert trial == compared[warrant["row"]]
            assert trial["standing"] == "type_contradiction"
            assert trial["requirement_matches"] is False and not trial["rivals_matching"]
            assert set(trial["rivals_excluded"]) == set(trial["rivals"])


@pytest.mark.parametrize("withdrawn", [False, True])
def test_authored_cli_uses_only_incompatible_kind_exclusions(tmp_path, monkeypatch, withdrawn):
    from tests.test_semantic_repair_replay import (
        ROLLBACK_PROSE,
        ROLLBACK_STARTER,
        _rollback_frame,
    )

    starter = ROLLBACK_STARTER.replace("        self.pending.clear()",
                                       "        self.opaque = len(self.pending) == 2\n        self.pending.clear()")
    starter = starter.replace("        return self.pending[-1]", "        if getattr(self, 'opaque', False):\n"
                              "            value = []\n            value.append(value)\n            return value\n"
                              "        return self.pending[-1]")
    semantic = _rollback_frame()
    outcomes = {"outer": {"return": 22}, "inner": {"return": []}, "committed": {"return": {}}}
    roles = semantic["contract"]["roles"]
    roles["visible"] = {"sort": "receiver_outcome", "domain": list(outcomes.values())}
    for name, outcome in outcomes.items():
        roles[f"{name}_outcome"] = {"sort": "receiver_outcome", "domain": [outcome]}
    semantic["contract"]["obligations"][0]["predicate"]["args"][1]["ref"] = "outer_outcome"
    semantic["policy"]["sites"][0]["alternatives"] = [{"ref": "inner_outcome"}, {"ref": "committed_outcome"}]
    spec = {"path": "register.py", "prose": ROLLBACK_PROSE, "interface": {
        "module": None, "source": starter, "starter": starter, "semantic": semantic,
    }}
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps(spec))
    requests = []

    def chat(_endpoint, request, _timeout, _api):
        requests.append(request)
        raise TimeoutError("withhold the writer reply")

    if withdrawn:
        observe = interface_build._observe

        def nominal_only(*args):
            receipt = observe(*args)
            for row in receipt["rows"]:
                row.pop("return_kind", None)
            return receipt

        monkeypatch.setattr(interface_build, "_observe", nominal_only)
    native = build.build
    monkeypatch.setattr(build, "build", lambda *a, **kw: native(*a, **kw, chat=chat))
    monkeypatch.setattr(model, "chat", lambda *a, **kw: pytest.fail("unexpected inference"))
    run = tmp_path / "run"
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--out", str(run)])
    question = json.loads((run / "semantic_question_01.json").read_text())
    result = json.loads((run / "build.json").read_text())
    enrolled = question["enrolled_probe"]
    assert enrolled["id"] == question["plan"]["selected"]["id"]
    assert enrolled["point_expectations"][:3] == [{"return": None}] * 3
    assert all(grounds[0]["kind"] == "existing_public_history" for grounds in enrolled["point_supports"][:3])
    [enforced] = question["coverage"]["checks"]
    assert [step["expect"] for step in enforced["history"]["steps"][:3]] == [{"return": None}] * 3
    comparison, = question["plan"]["comparisons"]
    assert comparison["target"] == [outcomes["outer"]]
    same, = [key for key, values in comparison["rivals"].items() if values == [outcomes["inner"]]]
    different, = [key for key, values in comparison["rivals"].items() if values == [outcomes["committed"]]]
    residual = question["checked"]["behavioral"]
    if withdrawn:
        assert set(residual["live"]) == {same, different}
        assert not residual["direct"] and not requests
        assert result["residuals"][-1]["code"] == "interface:coverage_unavailable"
        return
    direct, = residual["direct"]
    assert direct["return_kind"] == "list" and "outcome" not in direct
    assert direct["refuted"] == [None, different] and direct["unknown"] == [same]
    assert not direct["consistent"] and residual["live"] == [same]
    request, = requests
    marker = "Semantic receiver decision from checked evidence:\n"
    rendered, _ = json.JSONDecoder().raw_decode(request["messages"][-1]["content"].split(marker, 1)[1])
    warrant = rendered["construction_requirement"]
    assert warrant == question["checked"]["construction_requirement"]
    assert rendered["enrolled_checks"] == question["checked"]["enrolled_checks"]
    assert warrant["rule_out"] == [different]
    assert warrant["return_kind"] == "list" and warrant["observation"] == {"unsupported_type": "list"}
    assert warrant["witnesses"][direct["probe"]]["return_kind"] == "list"


def test_effect_has_no_payload_requirement_and_cannot_bind_another_actor():
    source = """class Pulse:
    def relay(self, channel: int) -> None: pass
    def shift(self, channel: int) -> None: pass
    def prime(self, channel: int) -> None: pass
    def route(self) -> list[int]: return []
"""
    prose = """Call shift(channel) to adjust priority. If the channel is not present, leave the route unchanged. When the channel exists, move it to the first position.
Route returns a list of channels in first-to-last order.

Example one:
| Call | Expected |
|---|---|
| prime(4) | returns None |
| prime(8) | returns None |
| route() | returns [4, 8] |

Example two:
| Call | Expected |
|---|---|
| route() | returns [] |
"""
    signatures, catalog, semantics = _inputs(source, prose)
    question, = public.make(prose, signatures, semantics, catalog, version=public.CURRENT)
    answer = next(receiver_public_reading.offers(prose, question, lambda *_: pytest.fail("unneeded query")))
    plan = public._plan(prose, signatures, semantics, question, answer, "independent confirmation")
    assert "hit_result" not in plan["laws"]
    assert "miss_result" not in plan["laws"]
    assert plan["traces"]["present"]["steps"][-2]["method"] == "shift"
    assert plan["traces"]["present"]["steps"][-1]["expect"] == {"return": [8, 4]}
    forged = deepcopy(question)
    for anchor in forged["anchors"].values():
        anchor["action"]["method"] = "relay"
    with pytest.raises(ValueError, match="role's scope"):
        public._plan(prose, signatures, semantics, forged, answer, "independent confirmation")
    unclear = prose.replace("move it to the first position", "handle its priority according to local practice")
    signatures, catalog, semantics = _inputs(source, unclear)
    question, = public.make(unclear, signatures, semantics, catalog, version=public.CURRENT)
    receipt = public.seat(unclear, signatures, semantics, [question], None, None)
    assert receipt["code"] == "receiver_public_relation:open"
    assert receipt["readings"][0]["calls"] == []


def test_two_distinct_unaffected_members_are_needed_for_relative_order():
    prose = SHELF_PROSE.replace(
        "to record the title and its copy count.",
        "to put a new title at the last position and record its copy count.",
    ).replace(
        "move it to the last position.",
        "move it to the last position. Keep the relative order of the other titles.",
    ).replace('| publish("c", 8) | returns None |\n', '').replace('["a", "b", "c"]', '["a", "b"]').replace(
        "| catalog() | returns [] |", '| publish("c", 8) | returns None |\n| catalog() | returns ["c"] |',
    )

    def experiment(prose):
        signatures, catalog, semantics = _inputs(SHELF, prose)
        question, = public.make(prose, signatures, semantics, catalog, version=public.CURRENT)
        answer = next(receiver_public_reading.offers(prose, question, lambda *_: pytest.fail("unneeded query")))
        return public._plan(prose, signatures, semantics, question, answer, "independent confirmation")

    plan = experiment(prose)
    present = plan["traces"]["present"]["steps"]
    assert present[-4]["args"] == ["c", 8]
    assert present[-3]["expect"] == {"return": ["a", "b", "c"]}
    assert present[-2]["kwargs"] == {"title": "a"}
    assert present[-1]["expect"] == {"return": ["b", "c", "a"]}
    assert plan["traces"]["control"]["steps"][-1]["expect"] == {"return": ["a", "b", "c"]}
    assert plan["relation"]["alternatives"]["swap_other_members"]["expect"] == {"return": ["c", "b", "a"]}
    assert "relative_order" in plan["laws"]
    assert "expanded_setup" in plan["laws"]
    assert "lookup_present" in plan["laws"]
    assert "lookup_absent" in plan["laws"]

    bounded = experiment("The capacity is two titles.\n" + prose)
    assert "relative_order" not in bounded["laws"]
    assert "expanded_setup" not in bounded["laws"]
    assert any("relative order" in row["text"] for row in bounded["relation"]["open_clauses"])
    extra = experiment(prose.replace("to read the count.", "to read the count and log an audit entry."))
    assert "lookup_present" not in extra["laws"]
    assert any("audit entry" in row["text"] for row in extra["relation"]["open_clauses"])
