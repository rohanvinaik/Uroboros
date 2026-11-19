"""Scoped project behavior revisions keep their sealed declarations and independent review."""

import copy
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from uroboros.harness import local_calls, project_translation

BRIEF = (
    "Expose total(label: str) -> int from the importable module field_command. "
    "Return the number of characters in label. Keep the operation in a separate module."
)
LEGACY: dict = {
    "outcome": "proposed",
    "public": {"name": "total", "parameter": "label", "return_type": "int", "implementation_module": "field_command",
               "prose": "The function calculates the measure and returns the computed metric."},
    "command": {"module": "field_command", "error_text": "Bad request", "error_exit": 5},
    "helpers": [{"name": "character_count", "implementation_module": "field_math", "inputs": [{"name": "word", "type": "str"}],
                 "prose": "This helper calculates the metric as desired."}],
}
HELPER: dict = {"outcome": "replace", "return_type": "int", "behavior": {"kind": "expression", "steps": [
    {"kind": "parameter", "name": "word"}, {"kind": "length"},
]}}
PUBLIC: dict = {"outcome": "replace", "behavior": {"kind": "expression", "steps": [
    {"kind": "parameter", "name": "label"}, {"kind": "call", "name": "character_count"},
]}}


def _past(tmp_path):
    folder = tmp_path / "old"
    folder.mkdir()
    prior = project_translation.translate(BRIEF, folder, MODEL, [], _chat(LEGACY, AGREE))
    assert prior["code"] == "project:semantic_residual", prior["residuals"]
    basis = project_translation.behavior_basis(prior)
    assert basis is not None
    summary = {"code": prior["code"], "identity": prior["identity"], "functions": prior["spec"]["functions"],
               "layout": prior["layout"], "cli": prior["cli"], "residuals": prior["residuals"], "behavior_basis": basis}
    return prior, summary


def test_repaired_open_functions_go_through_independent_whole_review(tmp_path):
    prior, summary = _past(tmp_path)
    folder = tmp_path / "revision"
    folder.mkdir()
    result = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, PUBLIC, AGREE, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    assert result["layout"] == prior["layout"] and result["cli"] == prior["cli"]
    assert result["identity"] != prior["identity"]
    assert result["behavior_revision"]["targets"] == ["character_count", "total"]
    scoped_helper, scoped_public, whole_review, *confirmed = result["calls"]
    assert [call["operation"] for call in result["calls"]] == [
        "project_behavior_revision", "project_behavior_revision", "project_translation_review", "build_confirm", "build_confirm",
    ]
    for call, answer in ((scoped_helper, HELPER), (scoped_public, PUBLIC)):
        form = call["request"]["payload"]["format"]
        assert local_calls.matches({"answer": answer}, form)
        assert not local_calls.matches({"answer": LEGACY}, form)
        not_in_scope = copy.deepcopy(answer)
        not_in_scope["behavior"]["steps"][0]["name"] = "foreign"
        assert not local_calls.matches({"answer": not_in_scope}, form)
        legacy = json.loads(call["request"]["payload"]["messages"][0]["content"])
        assert legacy["standing"] == "reviewed"
        assert set(legacy["grammar"]) == {"form", "steps", "guarded", "parsing", "delegate", "tree"}
    request = json.loads(whole_review["request"]["payload"]["messages"][0]["content"])
    assert request["original"] == BRIEF
    assert request["rendered_functions"] == result["spec"]["functions"]
    assert request["revision_basis"] == prior["identity"]
    assert len({call["identity"]["call"] for call in [scoped_helper, scoped_public, whole_review, *confirmed]}) == 5
    assert result["layout_check"]["edges"] == {"field_command": ["field_math"], "field_math": []}


def test_scoped_abstention_stops_without_proposing_or_reviewing(tmp_path):
    _, summary = _past(tmp_path)
    folder = tmp_path / "revision"
    folder.mkdir()
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat({"outcome": "abstain", "reason": "Need a missing obligation."}))
    assert record["code"] == "project:behavior_revision_abstained"
    assert [call["operation"] for call in record["calls"]] == ["project_behavior_revision"]


def test_redesign_goes_to_full_proposal_and_cannot_repeat_old_choice(tmp_path):
    _, summary = _past(tmp_path)
    folder = tmp_path / "revision"
    folder.mkdir()
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat({"outcome": "redesign", "reason": "Change layout."}, LEGACY))
    assert record["code"] == "project:repeated_translation"
    calls = record["calls"]
    assert [call["operation"] for call in calls] == ["project_behavior_revision", "project_translation"]
    request = json.loads(calls[1]["request"]["payload"]["messages"][0]["content"])
    assert "behavior_basis" not in request["previous_attempts"][0]


def test_unrepresentable_replacement_does_not_reach_review(tmp_path):
    _, summary = _past(tmp_path)
    folder = tmp_path / "revision"
    folder.mkdir()
    invalid = {"outcome": "replace", "behavior": {"kind": "expression", "steps": [{"kind": "call", "name": "character_count"}]}}
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, invalid))
    assert record["code"] == "project:semantic_residual" and record["stage"] == "behavior_revision"
    assert record["residuals"][0]["code"] == "project:behavior_call_arity"
    assert [call["operation"] for call in record["calls"]] == ["project_behavior_revision"] * 2


def test_new_graph_still_requires_a_reachable_cross_module_helper(tmp_path):
    _, summary = _past(tmp_path)
    folder = tmp_path / "revision"
    folder.mkdir()
    unrelated = {"outcome": "replace", "behavior": {"kind": "expression", "steps": [
        {"kind": "parameter", "name": "label"}, {"kind": "length"},
    ]}}
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, unrelated, AGREE))
    assert record["stage"] == "layout"
    assert record["code"] == "layout:unreachable_modules"
    assert record["confirmations"] == []


def test_forged_or_stale_semantic_warrant_uses_the_ordinary_path(tmp_path):
    prior, summary = _past(tmp_path)
    forged = copy.deepcopy(prior)
    forged["calls"][1]["value"]["decision"] = "abstain"
    assert project_translation.behavior_basis(forged) is None
    folder = tmp_path / "revision"
    folder.mkdir()
    summary["residuals"][0]["detail"]["span"] = "changed"
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat({"outcome": "abstain", "reason": "Cannot proceed."}))
    assert record["code"] == "project:translation_abstained"
    assert [call["operation"] for call in record["calls"]] == ["project_translation"]


def test_changed_executable_relation_needs_reviewer_consent(tmp_path):
    _, summary = _past(tmp_path)
    folder = tmp_path / "revision"
    folder.mkdir()
    no = {"decision": "abstain", "reason": "The revised dependency is unresolved."}
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, PUBLIC, no))
    assert record["code"] == "build:project_translation_review:abstain"
    assert record["confirmations"] == [] and not (folder / "contract.json").exists()


@pytest.mark.parametrize("complete_fragment", [False, True])
def test_unconfirmed_compiler_retry_requires_complete_typed_operands(tmp_path, complete_fragment):
    composed = copy.deepcopy(LEGACY)
    composed["outcome"] = "composed"
    public, helper = composed["public"], composed["helpers"][0]
    public["behavior"] = {"kind": "prose", "text": public.pop("prose")}
    helper.pop("prose")
    helper.update(return_type="int", behavior={"kind": "expression", "steps": [{"kind": "length"}]})
    prior = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(composed))
    assert [call["operation"] for call in prior["calls"]] == ["project_translation"]
    assert prior["residuals"][0]["code"] == "project:behavior_operand_count"
    basis = project_translation.behavior_basis(prior)
    assert basis is not None and basis["reviewer"] is None
    summary = {"code": prior["code"], "identity": prior["identity"], "functions": prior["spec"]["functions"],
               "layout": prior["layout"], "cli": prior["cli"], "residuals": prior["residuals"], "behavior_basis": basis}
    folder = tmp_path / "retry"
    folder.mkdir()
    helper_answer = ({"outcome": "complete_fragment", "operands": {"operand_1": "word"}}
                     if complete_fragment else
                     {"outcome": "replace", "behavior": {"kind": "tree", "root": {"kind": "length", "parameter": "word"}}})
    public_answer: dict = {"outcome": "replace", "behavior": {"kind": "tree", "root": {
        "kind": "call", "name": "character_count", "arguments": {"word": {"kind": "parameter", "name": "label"}},
    }}}
    record = project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(helper_answer, public_answer, AGREE, AGREE, AGREE))
    assert record["code"] == "project:ready", record["residuals"]
    assert record["behavior_revision"]["standing"] == "unconfirmed"
    helper_call, public_call, whole_review, *_ = record["calls"]
    helper_form = helper_call["request"]["payload"]["format"]
    public_form = public_call["request"]["payload"]["format"]
    assert local_calls.matches({"answer": helper_answer}, helper_form)
    assert local_calls.matches({"answer": public_answer}, public_form)
    assert not local_calls.matches({"answer": {"outcome": "replace", "behavior": {
        "kind": "tree", "root": {"kind": "length"}}}}, helper_form)
    assert not local_calls.matches({"answer": PUBLIC}, public_form)
    for bad_arguments in ({}, {"word": {"kind": "integer", "value": 1}},
                          {"word": {"kind": "parameter", "name": "foreign"}},
                          {"word": {"kind": "parameter", "name": "label"}, "extra": {}}):
        bad = copy.deepcopy(public_answer)
        bad["behavior"]["root"]["arguments"] = bad_arguments
        assert not local_calls.matches({"answer": bad}, public_form)
    assert whole_review["operation"] == "project_translation_review"
    request = json.loads(public_call["request"]["payload"]["messages"][0]["content"])
    assert request["standing"] == "unconfirmed"
    assert request["original"] == BRIEF
    assert request["residuals"][0]["code"].startswith("semantics:")
    assert "printing and exits are outside this question" in request["task"]
    grammar = request["grammar"]
    assert list(grammar) == ["tree", "prose", "guarded", "guarded_parsing", "delegate", "return_on_success"]
    assert "result without a refusal condition" in grammar["tree"]
    assert "split_count" not in grammar["tree"]
    assert grammar["guarded"].startswith("Optional.")
    assert grammar["guarded_parsing"].startswith("Only for guarded behavior that parses text.")
    assert "split_count" in grammar["guarded_parsing"] and "ascii_decimal" in grammar["guarded_parsing"]
    helper_request = json.loads(helper_call["request"]["payload"]["messages"][0]["content"])
    assert helper_request["residuals"] == prior["residuals"]
    assert helper_request["fragment"]["original_steps"] == [{"kind": "length"}]
    assert next(iter(helper_request["grammar"])) == "fragment"
    if complete_fragment:
        artifact = json.loads((folder / "behavior-revision.json").read_text())
        assert artifact["fragments"]["character_count"]["selection"] == helper_answer


def test_unconfirmed_question_omits_unavailable_helper_branches(tmp_path):
    choice = copy.deepcopy(LEGACY)
    choice.update(outcome="composed", helpers=[])
    public = choice["public"]
    public.pop("prose")
    public.update(implementation_module="field_math", behavior={"kind": "expression", "steps": [{"kind": "length"}]})
    prior = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice))
    basis = project_translation.behavior_basis(prior)
    summary = {"code": prior["code"], "identity": prior["identity"], "functions": prior["spec"]["functions"],
               "layout": prior["layout"], "cli": prior["cli"], "residuals": prior["residuals"], "behavior_basis": basis}
    revised = tmp_path / "revised"
    revised.mkdir()
    record = project_translation.translate(BRIEF, revised, MODEL, [summary], _chat({"outcome": "abstain", "reason": "Fixture stop."}))
    call, = record["calls"]
    grammar = json.loads(call["request"]["payload"]["messages"][0]["content"])["grammar"]
    assert list(grammar) == ["fragment", "tree", "prose", "guarded", "guarded_parsing", "return_on_success"]
    assert "call names" not in grammar["tree"]
    assert "guarded can raise ValueError" in grammar["return_on_success"] and "delegate" not in grammar["return_on_success"]


def test_return_on_success_guide_follows_the_typed_exception_choices():
    from uroboros.harness import project_behavior_repair as scoped

    current = {"name": "score", "inputs": {"label": "str"}, "returns": "int"}
    functions = {"score": current, "helper": {**current, "name": "helper"}}
    basis = {"standing": "unconfirmed", "residuals": []}
    form = scoped._form(current, functions, unconfirmed=True)

    def guide():
        return scoped._question("A sample function.", basis, current, functions, {}, form)["grammar"]

    assert "int annotation describes a successful return" in guide()["return_on_success"]
    assert "delegate can propagate" in guide()["return_on_success"]
    options = form["anyOf"][0]["properties"]["behavior"]["anyOf"]
    for option in options:
        if "exception" in option["properties"]:
            option["properties"]["exception"] = {"enum": ["RuntimeError"]}
    assert "return_on_success" not in guide()
