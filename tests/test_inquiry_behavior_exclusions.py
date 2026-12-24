"""Fresh destination contradictions constrain exact next-wire representations."""

import copy
import json

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate_line import experiment, whole_body
from tests.test_inquiry_construct_flow import expression_unit, selection
from tests.test_inquiry_learning import ledger, prompt
from tests.test_loop import WRITER
from uroboros.harness import inquiry, inquiry_schema, learning, local_calls
from uroboros.harness.inquiry_learning import Session


def value(operation, body="return high"):
    text = selection(body) if operation == "construct" else experiment(body, operation=operation)
    return json.loads(text)["answer"]


def wire(*values):
    return FakeChat(*(json.dumps({"answer": item}) for item in values))


@pytest.mark.parametrize("operation", ["construct", "compile", "execute"])
def test_fresh_rejection_prunes_exact_next_wire_choice_but_not_a_revision(tmp_path, operation):
    unit = whole_body()
    first = value(operation)
    revised = value(operation, "return min(max(value, low), high)")
    chat = wire(first, revised)
    report = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER, chat=chat, budget=2,
                                 learning_memory=ledger(unit))
    actual = chat.payloads[1]["format"]["properties"]["answer"]
    assert not local_calls.matches(first, actual)
    assert not local_calls.matches({**first, "claim": "A different claim."}, actual)
    parent = report["knowledge"]["hypotheses"][0]["id"]
    assert not local_calls.matches({**first, "revision_of": parent}, actual)
    assert local_calls.matches(revised, actual)
    assert [row["result"]["status"] for row in report["learning"]["checks"]] == ["contradicts", "compatible"]
    context = prompt(chat.payloads[1])
    assert context["remaining_selections"] == 1 and chat.calls == 2
    assert context["learning_feedback"]["counterexamples"][0]["points"][0]["observed"] == {"returns": "3"}
    assert "mappings" not in context["behavior_exclusions"]
    assert report["knowledge"]["constraints"] == report["construction_constraints"] == report["request_constraints"] == []
    assert all(h["standing"] == "proposed" for h in report["knowledge"]["hypotheses"])
    if operation in ("compile", "construct"):
        assert all(f["observation"] == {"status": "compiled", "executed": False} for f in report["knowledge"]["facts"])
    if operation == "execute":
        assert local_calls.matches({**first, "call": "clamp(1, 1, 3)"}, actual)
    if operation == "construct":
        assert report["behavior_exclusions"]["construction_exclusions"] == [first["holes"]]


@pytest.mark.parametrize("operation", ["construct", "compile", "execute"])
def test_injected_repeat_is_refused_locally_without_a_second_behavior_check(tmp_path, operation):
    first = value(operation)
    chat = wire(first, {**first, "claim": "Claim-only revision."})
    report = inquiry.investigate(whole_body(), "clamp", {}, tmp_path, WRITER, chat=chat, budget=2,
                                 learning_memory=ledger(whole_body()))
    assert report["status"] == "selection_failed" and chat.calls == 2
    assert [row["status"] for row in report["episodes"]] == ["observed", "selection_failed"]
    assert report["episodes"][1]["selection"]["outcome"] == "schema_violation"
    assert len(report["learning"]["checks"]) == len(report["learning"]["rejected"]) == len(report["knowledge"]["facts"]) == 1


def test_behavior_tuple_exclusion_preserves_other_hole_combinations(tmp_path):
    unit = expression_unit()
    template = unit["body"][0]["ast_template"]
    template.update(holes={"left": "expr", "right": "expr"}, code=[{"_type": "Return", "value": {
        "_type": "BinOp", "left": {"$slot": "left"}, "op": "Add", "right": {"$slot": "right"}}}])
    first = {"operation": "construct", "holes": {"left": "low", "right": "high"}, "claim": "Check.", "revision_of": None}
    stop = {"operation": "stop", "source": "", "claim": "Stop.", "revision_of": None}
    chat = wire(first, stop)
    report = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER, chat=chat, budget=2,
                                 learning_memory=ledger(unit))
    form = chat.payloads[1]["format"]["properties"]["answer"]
    assert report["learning"]["rejected"]
    for left in ("low", "value", "high"):
        for right in ("low", "value", "high"):
            choice = {**first, "holes": {"left": left, "right": right}}
            assert local_calls.matches(choice, form) == (choice["holes"] != first["holes"])


def test_recorded_alternative_source_spelling_is_freshly_mapped_after_restore(tmp_path):
    unit = whole_body()
    first, alternative = value("compile"), value("compile", "return high  # same body")
    old = inquiry.investigate(unit, "clamp", {}, tmp_path / "old", WRITER, chat=wire(first, alternative), budget=2)
    old["learning"] = {"rejected": "forged"}
    old["behavior_exclusions"] = {"source_exclusions": [{"operation": "compile", "source": "forged"}]}
    revised = value("compile", "return min(max(value, low), high)")
    chat = wire(revised)
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "new", WRITER, chat=chat, budget=1,
                                 memory=old, learning_memory=ledger(unit))
    form = chat.payloads[0]["format"]["properties"]["answer"]
    assert not local_calls.matches(first, form) and not local_calls.matches(alternative, form)
    assert local_calls.matches(revised, form)
    assert len(report["learning"]["rejected"]) == 1
    assert report["knowledge"]["facts"][:2] == old["knowledge"]["facts"]
    assert "forged" not in json.dumps(report["behavior_exclusions"])


def test_changed_ledger_does_not_restore_behavior_exclusion_authority(tmp_path):
    unit = whole_body()
    first = value("compile")
    old = inquiry.investigate(unit, "clamp", {}, tmp_path / "old", WRITER, chat=wire(first), budget=1,
                              learning_memory=ledger(unit))
    assert old["behavior_exclusions"]["source_exclusions"]
    chat = wire(first)
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "new", WRITER, chat=chat, budget=1,
                                 memory=old, learning_memory=learning.empty())
    assert local_calls.matches(first, chat.payloads[0]["format"]["properties"]["answer"])
    assert report["learning"]["checks"][0]["result"]["status"] == "no_constraints"
    assert report["behavior_exclusions"]["source_exclusions"] == report["behavior_exclusions"]["mappings"] == []
    assert report["knowledge"]["facts"] == old["knowledge"]["facts"]


@pytest.mark.parametrize("operation", ["construct", "compile", "execute"])
def test_unknown_observation_never_produces_behavior_pruning(tmp_path, monkeypatch, operation):
    monkeypatch.setattr(learning, "observe", lambda *args: {"status": "unresolved", "code": "inquiry:runtime_unavailable"})
    first = value(operation)
    chat = wire(first, first)
    report = inquiry.investigate(whole_body(), "clamp", {}, tmp_path, WRITER, chat=chat, budget=2,
                                 learning_memory=ledger(whole_body()))
    assert local_calls.matches(first, chat.payloads[1]["format"]["properties"]["answer"])
    assert report["behavior_exclusions"]["source_exclusions"] == report["behavior_exclusions"]["construction_exclusions"] == []
    assert report["learning"]["rejected"] == []
    assert report["episodes"][1]["status"] == "reused"


@pytest.mark.parametrize("damage", ["basis", "source", "construction"])
def test_malformed_or_stale_mapping_cannot_borrow_a_fresh_rejection(tmp_path, damage):
    unit = whole_body()
    report = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER, chat=wire(value("construct")), budget=1)
    session = Session(unit, "clamp", ledger(unit))
    session.assess(report)
    assert session.rejected
    damaged = copy.deepcopy(report)
    if damage == "basis":
        damaged["basis"] = "other"
    elif damage == "source":
        damaged["knowledge"]["facts"][0]["source"] += "\n"
    else:
        damaged["constructions"][0]["holes"]["body"] = "return low"
    projected = session.exclusions(damaged)
    assert projected["source_exclusions"] == projected["construction_exclusions"] == projected["mappings"] == []
    assert projected["residuals"]


def test_malformed_older_warrant_prevents_partial_projection(tmp_path):
    unit = whole_body()
    report = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER,
                                 chat=wire(value("construct"), value("construct", "return high # second")), budget=2)
    session = Session(unit, "clamp", ledger(unit))
    session.assess(report)
    assert session.rejected
    report["constructions"][0]["local_names"] = {"high": "low"}
    projected = session.exclusions(report)
    assert projected["source_exclusions"] == projected["construction_exclusions"] == projected["mappings"] == []
    assert projected["residuals"] == [{"code": "inquiry_candidate:construction_invalid"}]


def test_schema_budget_never_silently_drops_fresh_behavior_exclusions(tmp_path, monkeypatch):
    monkeypatch.setattr(inquiry_schema, "MAX_EXCLUSIONS", 0)
    chat = wire(value("compile"))
    report = inquiry.investigate(whole_body(), "clamp", {}, tmp_path, WRITER, chat=chat, budget=2,
                                 learning_memory=ledger(whole_body()))
    assert chat.calls == 1 and report["status"] == "refused"
    assert report["behavior_exclusions"]["source_exclusions"]
    assert any(row["code"] == "inquiry_schema:exclusions_invalid" for row in report["residuals"])
    assert report["learning"]["rejected"]
