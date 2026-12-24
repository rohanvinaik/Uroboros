"""Exercise the signature decision and conditional construction through project translation."""

import hashlib
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_project_behavior_repair import BRIEF, PUBLIC, _past
from tests.test_project_construction_question import REDESIGN
from uroboros.harness import (
    local_calls,
    project_behavior_inquiry,
    project_formula,
    project_signature_repair,
    project_translation,
)

KEEP = {"outcome": "keep_signature", "reason": "The input and result can express my algorithm."}
STOP = {"outcome": "abstain", "reason": "I cannot construct the specified guards."}
CURRENT = {"name": "character_count", "parameters": [{"name": "word", "type": "str"}], "return_type": "int"}


def _run(tmp_path, *answers):
    _, previous = _past(tmp_path)
    helper = next(d for d in previous["functions"] if d["name"] == CURRENT["name"])
    prefix = project_behavior_inquiry.offer(helper)["frame"]["prefix"]
    experiment = {"outcome": "experiment", "definition": prefix + "    return len(word)", "calls": ['character_count("xy")']}
    prose = {"outcome": "replace", "return_type": "int", "behavior": {"kind": "prose", "text": "It must calculate the quantity."}}
    refused = {"outcome": "express", "refuse_when": [], "result": "ascii_decimal(word, 2) - 1"}
    directory = tmp_path / "signature"
    directory.mkdir()
    return project_translation.translate(BRIEF, directory, MODEL, [previous], _chat(
        experiment, REDESIGN, prose, refused, REDESIGN, *answers), design_inquiry_budget=1, reconsider_objection=True)


@pytest.mark.parametrize(("selected", "outcome"), [
    ({"outcome": "express", "refuse_when": [], "result": "size(word)"}, "project:ready"),
    ({"outcome": "express", "refuse_when": [], "result": "integer(word)"}, "project:semantic_residual"),
    (STOP, "project:behavior_revision_abstained"),
])
def test_keep_opens_the_same_operand_grammar_and_checks_the_result(tmp_path, selected, outcome):
    retry = [selected] if outcome == "project:semantic_residual" else []
    result = _run(tmp_path, KEEP, selected, *retry, PUBLIC, AGREE, AGREE, AGREE)
    assert result["code"] == outcome, result["residuals"]
    seats = {call["operation"]: call for call in result["calls"]}
    operand, scope, retained = (seats["project_behavior_" + op] for op in ("operands", "scope", "retained"))
    record = result["behavior_revision"]["construction"]
    assert record["current_signature"] == CURRENT
    for key, call in (("scope_decision", scope), ("retained_selection", retained), ("operand_redesign", operand)):
        assert record[key] == {"origin": call["identity"], "selection": call["value"],
                               "reply_sha256": hashlib.sha256(call["records"]["records"][0]["content"].encode()).hexdigest()}
    prompt = json.loads(retained["request"]["payload"]["messages"][0]["content"])
    assert prompt["scope_decision"] == record["scope_decision"] and prompt["current_signature"] == CURRENT
    original, final = [c["request"]["payload"]["format"]["properties"]["answer"] for c in (operand, retained)]
    assert original["anyOf"][0] == final["anyOf"][0]
    assert local_calls.matches(STOP, final) and not local_calls.matches(REDESIGN, final)
    assert len({call["identity"]["call"] for call in result["calls"]}) == len(result["calls"])
    if outcome == "project:ready":
        assert record["retained_check"]["outcome"] == "readable"
        assert result["proposal"]["helpers"][0]["prose"] == "Return typed result: size(word)"
        assert [r["operation"] for r in result["calls"][-3:]] == ["project_translation_review", "build_confirm", "build_confirm"]
    elif selected["outcome"] == "express":
        assert record["guard_check"]["residuals"][0]["code"] == "semantics:typed_unchecked_integer"
        assert record["guard_findings"]["origin"] == retained["identity"]
    else:
        assert "retained_check" not in record


def _change(signature):
    return {"outcome": "change_interface", "signature": signature, "reason": "My design needs this declaration."}


def test_named_change_reaches_whole_design_as_a_proposal(tmp_path):
    changed = {**CURRENT, "name": "field_length"}
    result = _run(tmp_path, _change(changed), STOP)
    assert result["code"] == "project:translation_abstained"
    scope, whole = result["calls"][-2:]
    assert scope["operation"] == "project_behavior_scope" and whole["operation"] == "project_translation"
    prompt = json.loads(whole["request"]["payload"]["messages"][0]["content"])
    assert prompt["behavior_redesign"]["requested_signature"] == changed
    assert prompt["behavior_redesign"]["requested_by"] == scope["identity"]
    assert result["behavior_revision"]["construction"]["current_signature"] == CURRENT


@pytest.mark.parametrize(("selection", "code"), [
    (_change({**CURRENT, "parameters": CURRENT["parameters"] * 2}), "project:invalid_signature_change"),
    (STOP, "project:behavior_revision_abstained"),
])
def test_scope_can_stop_before_construction(tmp_path, selection, code):
    result = _run(tmp_path, selection)
    assert result["code"] == code and result["calls"][-1]["operation"] == "project_behavior_scope"
    assert "retained_selection" not in result["behavior_revision"]["construction"]


def test_signature_comparison_uses_order_and_checks_legal_names():
    a, b = CURRENT["parameters"][0], {"name": "other", "type": "str"}
    original = {**CURRENT, "parameters": [a, b]}
    changed = {**original, "parameters": [b, a]}
    assert project_signature_repair.changed_signature(original, _change(changed)) == (changed, None)
    for invalid in (None, {}, {**CURRENT, "name": "while"}, {**CURRENT, "return_type": True},
                    {**CURRENT, "parameters": []}, {**CURRENT, "name": "word"}):
        assert project_signature_repair.changed_signature(original, _change(invalid)) == (None, "project:invalid_signature_change")
    for nonproposal in (None, KEEP, STOP):
        assert project_signature_repair.changed_signature(original, nonproposal) == (None, "project:invalid_signature_change")


@pytest.mark.parametrize(("operation", "basis"), [
    ("project_behavior_scope", "operand_redesign"), ("project_behavior_retained", "scope_decision")
])
def test_a_previous_author_identity_cannot_decide_the_new_question(tmp_path, monkeypatch, operation, basis):
    ask = local_calls.ask

    def reused(model_key, prompt, form, seat, *, chat=None):
        reply = ask(model_key, prompt, form, seat, chat=chat)
        if seat == operation:
            reply["identity"] = json.loads(prompt)[basis]["origin"]
        return reply

    monkeypatch.setattr(local_calls, "ask", reused)
    result = _run(tmp_path, KEEP, STOP)
    assert result["code"] == "project:behavior_revision_reused_identity"
    assert result["calls"][-1]["operation"] == operation and not result["confirmations"]


def _edit(field, **fields):
    return {"outcome": "change_interface", "edit": {"field": field, **fields}, "reason": "A binding must change."}


@pytest.mark.parametrize(("selection", "code"), [
    ({"outcome": "express", "refuse_when": [], "result": "size(word)"}, "project:ready"),
    ({"outcome": "express", "refuse_when": [], "result": "integer(word)"}, "project:semantic_residual"),
    (STOP, "project:behavior_revision_abstained"),
])
def test_exact_signature_contradiction_opens_one_real_construction(tmp_path, selection, code):
    retry = [selection] if code == "project:semantic_residual" else []
    result = _run(tmp_path, _change(CURRENT), selection, *retry, PUBLIC, AGREE, AGREE, AGREE)
    assert result["code"] == code, result["residuals"]
    record = result["behavior_revision"]["construction"]
    proof = record["signature_discrepancy"]
    assert proof["current"] == proof["proposed"] == CURRENT
    assert proof["code"] == "project:unchanged_signature" and proof["proposal"] == record["scope_decision"]
    assert record["discrepancy_selection"]["selection"] == selection
    seats = {c["operation"]: c for c in result["calls"]}
    terminal = seats["project_behavior_signature_repair"]
    assert record["discrepancy_selection"]["origin"] == terminal["identity"]
    assert "project_behavior_retained" not in seats
    earlier, current = [call["request"]["payload"]["format"]["properties"]["answer"] for call in (seats["project_behavior_operands"], terminal)]
    assert earlier["anyOf"][0] == current["anyOf"][0] and not local_calls.matches(_change(CURRENT), current)
    if selection["outcome"] == "express":
        if code == "project:ready":
            assert record["discrepancy_check"]["outcome"] == "readable"
        else:
            assert record["guard_check"]["outcome"] == "refused" and record["guard_findings"]["origin"] == terminal["identity"]
    if code == "project:ready":
        assert result["proposal"]["helpers"][0]["prose"] == "Return typed result: size(word)"


def test_edit_is_a_new_authors_request_to_whole_design(tmp_path):
    result = _run(tmp_path, _change(CURRENT), _edit("return_type", value="str"), STOP)
    assert result["code"] == "project:translation_abstained"
    changed, whole = result["calls"][-2:]
    handoff = json.loads(whole["request"]["payload"]["messages"][0]["content"])["behavior_redesign"]
    assert changed["operation"] == "project_behavior_signature_repair"
    assert handoff["requested_by"] == changed["identity"] and handoff["requested_signature"] == {**CURRENT, "return_type": "str"}


def test_only_material_changes_reach_signature_validation():
    first = CURRENT["parameters"][0]
    second = {"name": "count", "type": "int"}
    original = {**CURRENT, "parameters": [first, second]}
    options = [
        (_edit("name", value="short"), {**original, "name": "short"}),
        (_edit("parameter_name", parameter="word", value="other_text"), {**original, "parameters": [{**first, "name": "other_text"}, second]}),
        (_edit("parameter_type", parameter="count", value="bool"), {**original, "parameters": [first, {**second, "type": "bool"}]}),
        (_edit("parameters", value=[second]), {**original, "parameters": [second]}),
        (_edit("swap", parameter="word", other="count"), {**original, "parameters": [second, first]}),
    ]
    for choice, expected in options:
        assert project_signature_repair.interface_after_edit(original, choice) == (expected, None)
    for same in (_edit("name", value=original["name"]), _edit("return_type", value="int"), _edit("parameters", value=original["parameters"]),
                 _edit("parameter_name", parameter="word", value="word"), _edit("parameter_type", parameter="word", value="str"),
                 _edit("swap", parameter="word", other="word"), {}, None):
        assert project_signature_repair.interface_after_edit(original, same) == (None, "project:invalid_signature_edit")
    assert project_signature_repair.interface_after_edit(original, _edit("parameter_name", parameter="word", value="count")) == (None, "project:invalid_signature_change")
    assert original["parameters"] == [{"name": "word", "type": "str"}, {"name": "count", "type": "int"}]
    for name in ("x", "x" * 64):
        schema = project_signature_repair._different_name(name)
        for other in ("x", "y", "x1", "_invalid", "Q" * 64, "z" * 65):
            assert local_calls.matches(other, schema) == (other != name and other[0].isalpha() and len(other) <= 64)


@pytest.mark.parametrize("scope", [KEEP, _change(CURRENT)])
def test_guard_revision_binds_the_failed_formula_and_preserves_its_result(tmp_path, scope):
    field = "component(word, '|', 0)"
    digits = f"ascii_decimal({field}, 3)"
    failed = {"outcome": "express", "refuse_when": ["not " + digits, digits], "result": f"integer({field})"}
    fixed = {**failed, "refuse_when": ["split_count(word, '|', 1) != 1", "not " + digits]}
    delegate = {"outcome": "replace", "behavior": {"kind": "delegate", "helper": "character_count",
                                                   "parameter": "label", "exception": "ValueError"}}
    result = _run(tmp_path, scope, failed, fixed, delegate, AGREE, AGREE, AGREE)
    assert result["code"] == "project:ready", result["residuals"]
    record = result["behavior_revision"]["construction"]
    prior = record["retained_selection"] if scope == KEEP else record["discrepancy_selection"]
    findings = record["guard_findings"]
    assert findings["origin"] == prior["origin"] and findings["selection"] == failed
    assert findings["reply_sha256"] == prior["reply_sha256"] and findings["complementary_guards"] == [{"first": 0, "second": 1}]
    assert [r["code"] for r in findings["findings"]] == ["semantics:typed_unchecked_component", "semantics:typed_unchecked_integer"]
    call, = [c for c in result["calls"] if c["operation"] == "project_behavior_guards"]
    form = call["request"]["payload"]["format"]["properties"]["answer"]
    assert not local_calls.matches({**fixed, "result": "0"}, form) and local_calls.matches(STOP, form)
    assert record["guard_selection"]["selection"] == fixed and record["guard_check"]["outcome"] == "readable"
    assert [c["operation"] for c in result["calls"][-3:]] == ["project_translation_review", "build_confirm", "build_confirm"]


def test_complementary_pairs_are_structural_and_keep_the_source_positions():
    assert project_formula.complementary_guards(["x != y", "not (x!=y)", "x == y", "not y", "y"]) == [
        {"first": 0, "second": 1}, {"first": 3, "second": 4}]


def test_structurally_constructed_formula_reaches_ordinary_project_review(tmp_path):
    field = "component(word, '|', 0)"
    digits = f"ascii_decimal({field}, 3)"
    repeated = {"outcome": "express", "refuse_when": ["not " + digits, digits], "result": f"integer({field})"}
    constructed = {"outcome": "construct", "field_count": 1, "comparisons": []}
    delegate = {"outcome": "replace", "behavior": {"kind": "delegate", "helper": "character_count",
                                                   "parameter": "label", "exception": "ValueError"}}
    result = _run(tmp_path, KEEP, repeated, repeated, constructed, delegate, AGREE, AGREE, AGREE)
    assert result["code"] == "project:ready", result["residuals"]
    record = result["behavior_revision"]["construction"]
    assert record["guard_findings"]["selection"] == record["repeated_guards"]["selection"] == repeated
    assert record["guard_findings"]["origin"] != record["repeated_guards"]["origin"]
    assert record["warrant_selection"]["selection"] == constructed and record["warrant_check"]["outcome"] == "readable"
    assert record["lowered_warrant_selection"] == {**repeated, "refuse_when": ["split_count(word, '|', 1) != 1", "not " + digits]}
    assert result["proposal"]["helpers"][0]["prose"] == record["warrant_check"]["prose"]
    assert [c["operation"] for c in result["calls"][-3:]] == ["project_translation_review", "build_confirm", "build_confirm"]


def test_a_changed_guard_answer_with_the_same_reader_errors_is_not_a_repeat(tmp_path):
    field = "component(word, '|', 0)"
    first = {"outcome": "express", "refuse_when": [f"not ascii_decimal({field}, 3)"], "result": f"integer({field})"}
    second = {**first, "refuse_when": [f"not ascii_decimal({field}, 2)"]}
    result = _run(tmp_path, KEEP, first, second)
    assert result["code"] == "project:semantic_residual" and result["calls"][-1]["operation"] == "project_behavior_guards"
    assert "warrant_selection" not in result["behavior_revision"]["construction"]
