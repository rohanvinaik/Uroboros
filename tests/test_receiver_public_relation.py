"""Conservative composition of source-backed finite receiver obligations."""

import json
import textwrap
from copy import deepcopy

import pytest

from scripts import record_run
from uroboros.harness import (
    build,
    contract,
    interface_shape,
    model,
    receiver_norms,
    receiver_public_reading,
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
        assert "counterfactuals" in payload
        return json.dumps({"answer": {"decision": "confirm", "reason": "Exact public roles and source fragments."}}), {}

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
    else:
        assert not any("format" not in row for row in requests)
    checks = json.loads((run / "receiver_public_relation_checked.json").read_text())
    assert all(row["standing"] == "checked" for row in checks["clauses"].values())
    assert checks["residual"] is None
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
