"""Compact source holes reach current-construction checks before the next choice.

Scripted wires and engine/admission adapters establish integration, not live model
capability. Compiler, bounded point observer and destination judgments are real.
"""

import copy
import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_budget_inquiry import initial_is_unmeasured
from tests.test_inquiry_candidate_line import whole_body
from tests.test_inquiry_learning import RevisionWire, ledger, prompt
from tests.test_loop import WRITER, Junctions, Rounds, written
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import (
    inquiry,
    inquiry_candidate,
    inquiry_schema,
    junction,
    line,
    local_calls,
    project,
)


def expression_unit():
    unit = whole_body()
    template = unit["body"][0]["ast_template"]
    template["code"] = [{"_type": "Return", "value": {"$slot": "result"}}]
    template["holes"] = {"result": "expr"}
    return unit


def selection(source, hole="body"):
    return json.dumps({"answer": {"operation": "construct", "holes": {hole: source},
                                 "claim": "Check this construction.", "revision_of": None}})


@pytest.mark.parametrize("entry", ["line", "project"])
@pytest.mark.parametrize("shape", ["body", "expr"])
def test_compact_first_construction_is_refuted_and_revised_within_two_selections(tmp_path, monkeypatch, entry, shape):
    unit = whole_body() if shape == "body" else expression_unit()
    hole, prefix = ("body", "return ") if shape == "body" else ("result", "")
    out = tmp_path / "run"
    attempt = out if entry == "line" else out / "attempt_00"
    admitted = checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    wire = RevisionWire(selection(prefix + "high", hole), selection(prefix + "min(max(value, low), high)", hole))
    runner = Rounds(attempt, initial_is_unmeasured, replay_round(fixture("clamp")))
    options = {"chat": wire, "runner": runner, "inquiry_budget": 2, "learning_budget": 0,
               "learning_memory_file": written(tmp_path, ledger(unit), "learning.json")}
    source = written(tmp_path, unit)
    result = (line.execute_line(source, out, WRITER, "local", 2, **options) if entry == "line"
              else project.run(source, out, WRITER, ceiling=2, design_budget=2, **options))
    assert result["outcome"] == "done", result
    assert wire.calls == 4 and len(admitted) == 1
    first, second = prompt(wire.payloads[2]), prompt(wire.payloads[3])
    assert first["construction"]["holes"] == {hole: shape}
    assert first["remaining_selections"] == 2
    [counterexample] = second["learning_feedback"]["counterexamples"]
    assert counterexample["points"][0]["observed"] == {"returns": "3"}
    assert second["remaining_selections"] == 1
    report = json.loads((attempt / "inquiry_01/inquiry.json").read_text())
    assert [row["result"]["status"] for row in report["learning"]["checks"]] == ["contradicts", "compatible"]
    assert all(fact["operation"] == "compile" and fact["observation"] == {"status": "compiled", "executed": False}
               for fact in report["knowledge"]["facts"])
    assert all(hypothesis["standing"] == "proposed" for hypothesis in report["knowledge"]["hypotheses"])
    assert report["episodes"][0]["selection"]["value"]["operation"] == "construct"
    assert not (attempt / "round_01/calls.jsonl").exists()
    assert all(replay.left == 0 for replay in runner.replays.values())


def test_refused_fragment_is_pruned_before_next_wire_and_revalidated_on_restore(tmp_path):
    unit = whole_body()
    bad = {"body": "return [value for value in [low, high]]"}
    chat = FakeChat(selection(bad["body"]), selection("return high"))
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "first", WRITER, chat=chat, budget=2)
    assert report["episodes"][0]["status"] == "refused"
    assert len(report["knowledge"]["facts"]) == 1
    [constraint] = report["construction_constraints"]
    assert constraint["holes"] == bad
    planned = inquiry_schema.request(unit, "clamp", construction_exclusions=[bad])
    assert not local_calls.matches(json.loads(selection(bad["body"]))["answer"], planned["form"])
    assert local_calls.matches(json.loads(selection("return high"))["answer"], planned["form"])
    assert prompt(chat.payloads[1])["construction_refusals"] == [constraint]
    assert inquiry_candidate.select(unit, "clamp", report)["status"] == "proposed"
    tampered = copy.deepcopy(report)
    tampered["construction_constraints"][0]["code"] = "invented"
    unused = FakeChat()
    refused = inquiry.investigate(unit, "clamp", {}, tmp_path / "restored", WRITER, chat=unused, memory=tampered)
    assert refused["status"] == "refused" and unused.calls == 0
    assert refused["residuals"] == [{"code": "inquiry_schema:construction_memory_invalid"}]


def test_exact_tuple_pruning_keeps_other_hole_combinations():
    unit = expression_unit()
    template = unit["body"][0]["ast_template"]
    template["code"] = [{"_type": "Return", "value": {"_type": "BinOp", "left": {"$slot": "left"},
                                                       "op": "Add", "right": {"$slot": "right"}}}]
    template["holes"] = {"left": "expr", "right": "expr"}
    excluded = [{"left": "low", "right": "high"}, {"left": "high", "right": "low"}]
    planned = inquiry_schema.request(unit, "clamp", construction_exclusions=excluded)
    assert planned["status"] == "ready"
    for left in ("low", "high", "value"):
        for right in ("low", "high", "value"):
            holes = {"left": left, "right": right}
            value = {"operation": "construct", "holes": holes, "claim": "", "revision_of": None}
            assert local_calls.matches(value, planned["form"]) == (holes not in excluded)


def test_fresh_construction_can_use_old_compile_fact_without_relabeling_it(tmp_path):
    unit = whole_body()
    first = inquiry.investigate(unit, "clamp", {}, tmp_path / "first", WRITER,
                                chat=FakeChat(selection("return high")), budget=1)
    changed = copy.deepcopy(unit)
    changed["doc"] += " A new construction basis."
    second = inquiry.investigate(changed, "clamp", {}, tmp_path / "second", WRITER,
                                 chat=FakeChat(selection("return high")), memory=first,
                                 learning_memory=ledger(changed), budget=1)
    assert first["basis"] != second["basis"]
    assert second["episodes"][0]["status"] == "reused"
    assert second["knowledge"]["facts"] == first["knowledge"]["facts"]
    assert len(second["learning"]["rejected"]) == 1
    assert second["learning"]["rejected"][0]["provenance"]["basis"] == second["basis"]


@pytest.mark.parametrize("cached", [False, True])
def test_later_ordinary_compile_revision_takes_precedence_over_an_earlier_construction(tmp_path, cached):
    from tests.test_inquiry_candidate_line import experiment

    unit = whole_body()
    correct = experiment("return min(max(value, low), high)", operation="compile")
    prior = (inquiry.investigate(unit, "clamp", {}, tmp_path / "prior", WRITER,
                                 chat=FakeChat(correct), budget=1) if cached else None)
    chat = FakeChat(selection("return high"), correct)
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "run", WRITER, chat=chat, budget=2, memory=prior)
    selected = inquiry_candidate.select(unit, "clamp", report)
    assert selected["status"] == "proposed"
    assert "min(max(value, low), high)" in selected["provenance"]["source"]
    assert len(report["learning"]["checks"]) == 2
    assert report["episodes"][1]["status"] == ("reused" if cached else "observed")
    if cached:
        assert report["knowledge"]["facts"][0] == prior["knowledge"]["facts"][0]


@pytest.mark.parametrize("field,value", [
    ("basis", "other"), ("source", "def clamp(value, low, high):\n    return low"),
    ("local_names", {"high": "low"}), ("representation", {}), ("experiment", "unobserved"),
    ("provenance", {"transcript": "file", "episode": True}),
])
def test_forged_construction_warrant_cannot_authorize_a_proposal(tmp_path, field, value):
    unit = whole_body()
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "first", WRITER,
                                 chat=FakeChat(selection("return high")), budget=1)
    report["constructions"][0][field] = value
    selected = inquiry_candidate.select(unit, "clamp", report)
    assert selected["status"] == "unavailable"
    assert selected["reply"] is None
    assert selected["residuals"][0]["code"] in ("inquiry_candidate:construction_invalid", "inquiry_candidate:construction_unobserved")


@pytest.mark.parametrize("holes", [{}, {"body": "return high", "extra": "return low"}, {"body": None}, []])
def test_construction_shape_is_closed_during_decoding(holes):
    form = inquiry_schema.request(whole_body(), "clamp")["form"]
    assert not local_calls.matches({"operation": "construct", "holes": holes, "claim": "", "revision_of": None}, form)
