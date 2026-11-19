"""Grounded project review through the real recorded local-call adapter."""

import copy
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import BRIEF, proposal
from uroboros.harness import local_calls, project_review, project_translation

AUTHOR = {"kind": "model", "model": "proposer", "call": "proposal:1"}


def review_prompt():
    choice = proposal(measure="Return width(text).")
    _, _, _, cli = project_translation._declarations(choice)
    return {
        "original": BRIEF + " Expose measure(text: str) -> int from the importable module measure_cmd.",
        "interface_reading": {"status": "identified", "module": "measure_cmd", "name": "measure", "return_type": "int"},
        "proposal": choice,
        "public_interface": project_translation._public_interface(choice["public"], cli),
    }


def result_record():
    return {"residuals": [], "calls": [], "artifacts": {}}


def behavioral_dissent():
    return {"decision": "dissent", "reason": "The proposal omits the increment.", "objection": {
        "surface": "python_call", "brief_quote": "Return that count plus one with measure.",
        "witness": {"function": "measure", "argument": "", "proposal_quote": "Return width(text)."},
        "expected": "Return 1.", "discrepancy": "The public prose returns width alone, which is zero.",
    }}


def test_grounded_empty_string_dissent_is_a_typed_residual(tmp_path):
    record = result_record()
    dissent = behavioral_dissent()
    assert project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, _chat(dissent)) is None
    assert record["residuals"] == [{
        "code": "build:project_translation_review:dissent", "detail": dissent["reason"], "objection": dissent["objection"],
    }]
    assert json.loads((tmp_path / "calls.json").read_text()) == record["calls"]
    [call] = record["calls"]
    assert call["identity"]["call"] != AUTHOR["call"]
    assert local_calls.matches({"answer": dissent}, call["request"]["payload"]["format"])


def test_wrong_rendered_type_gets_one_fresh_review_and_retains_first_dissent(tmp_path):
    record = result_record()
    dissent = behavioral_dissent()
    dissent["objection"].update(surface="structural", witness={"field": "return_type", "actual": "int or str"},
                                 expected="int", discrepancy="The type is ambiguous.")
    dissent["objection"]["brief_quote"] = "Expose measure(text: str) -> int"
    answer = project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, _chat(dissent, AGREE))
    first, last = record["calls"]
    assert answer is not None and answer["identity"] == last["identity"]
    assert first["identity"] != last["identity"] and not record["residuals"]
    [unsupported] = record["unsupported_objections"]
    assert unsupported["objection"] == dissent["objection"] and unsupported["identity"] == first["identity"]
    revised = json.loads(last["request"]["payload"]["messages"][0]["content"])
    assert "disagrees with the rendered interface" in revised["review_question"]
    assert revised["proposal"] == review_prompt()["proposal"] and revised["original"] == review_prompt()["original"]


def test_retry_reports_invalid_quote_and_existing_import_without_echoing_narrative(tmp_path):
    record, prompt = result_record(), review_prompt()
    narrative = "This detailed narrative belongs only in the recorded objection."
    dissent = {
        "decision": "dissent", "reason": narrative,
        "objection": {
            "surface": "public_import", "brief_quote": '"Return that count plus one with measure."',
            "witness": {"module": "measure_logic", "name": "measure"},
            "expected": "The direct call should return four.", "discrepancy": narrative,
        },
    }
    abstain = {"decision": "abstain", "reason": "I have no supported change to the proposed behavior."}
    assert project_review.review(tmp_path, record, MODEL, prompt, AUTHOR, _chat(dissent, abstain)) is None
    first, revised = record["calls"]
    assert first["value"] == dissent and record["unsupported_objections"][0]["objection"] == dissent["objection"]
    assert len(record["unsupported_objections"][0]["findings"]) == 2
    request = json.loads(revised["request"]["payload"]["messages"][0]["content"])
    assert "without adding quotation marks" in request["review_question"]
    assert "already declares from measure_logic import measure" in request["review_question"]
    assert "unsupported_objection" not in request and narrative not in json.dumps(request)
    assert record["residuals"][0]["code"] == "build:project_translation_review:abstain"


def test_one_exact_excerpt_can_cite_multiple_adjacent_clauses(tmp_path):
    record = result_record()
    dissent = behavioral_dissent()
    dissent["objection"]["brief_quote"] = (
        "Count the characters in text with width. Return that count plus one with measure."
    )
    assert project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, _chat(dissent)) is None
    assert record["residuals"][0]["objection"] == dissent["objection"]


@pytest.mark.parametrize("change", ["invented_brief", "invented_proposal", "wrong_function", "wrong_import", "nul_argv"])
def test_unfounded_repeated_objection_stops_without_confirmation(tmp_path, change):
    record = result_record()
    dissent = behavioral_dissent()
    objection = dissent["objection"]
    if change == "invented_brief":
        objection["brief_quote"] = "Not in the brief."
    elif change == "invented_proposal":
        objection["witness"]["proposal_quote"] = "Return 7."
    elif change == "wrong_function":
        objection["witness"]["function"] = "charge"
    elif change == "wrong_import":
        objection.update(surface="public_import", witness={"module": "measure_logic", "name": "measure"})
    else:
        objection.update(surface="argv", witness={"module": "measure_cmd", "arguments": ["\x00"],
                                                   "proposal_quote": "Return width(text)."})
    assert project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, _chat(dissent, copy.deepcopy(dissent))) is None
    assert record["residuals"][-1]["code"] == "project:project_translation_review:unsupported_objection"
    assert len(record["calls"]) == 2 and len(record["unsupported_objections"]) == 2


@pytest.mark.parametrize("argument", [7, None, False, [], {}])
@pytest.mark.parametrize("surface", ["python_call", "argv"])
def test_nonstring_arguments_are_outside_the_review_wire(argument, surface):
    dissent = behavioral_dissent()
    if surface == "python_call":
        dissent["objection"]["witness"]["argument"] = argument
    else:
        dissent["objection"].update(surface="argv", witness={"module": "measure_cmd", "arguments": [argument],
                                                               "proposal_quote": "Return width(text)."})
    assert not local_calls.matches(dissent, project_review.REVIEW_FORM)


def test_fixed_stream_discrepancy_survives_review(tmp_path):
    record, prompt = result_record(), review_prompt()
    prompt["public_interface"]["on_invalid_arity_or_ValueError"] = {"stdout": "", "stderr": "bad argument\n", "exit": 8}
    dissent = {"decision": "dissent", "reason": "The error status is eight.", "objection": {
        "surface": "structural", "brief_quote": "exit 9", "witness": {"field": "error_exit", "actual": "8"},
        "expected": "9", "discrepancy": "The configured status is 8.",
    }}
    assert project_review.review(tmp_path, record, MODEL, prompt, AUTHOR, _chat(dissent)) is None
    assert record["residuals"][0]["objection"] == dissent["objection"]


def test_abstention_and_self_confirmation_never_pass(tmp_path, monkeypatch):
    record = result_record()
    abstention = {"decision": "abstain", "reason": "The behavior of an empty string is unsettled."}
    assert project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, _chat(abstention)) is None
    assert record["residuals"][0]["code"] == "build:project_translation_review:abstain"

    def same_call(*args, **kwargs):
        return {"outcome": "admitted", "identity": AUTHOR, "value": AGREE}

    monkeypatch.setattr(local_calls, "ask", same_call)
    record = result_record()
    assert project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, None) is None
    assert record["residuals"][0]["code"] != "known"


def test_public_declaration_leaves_secondary_import_objection_open(tmp_path):
    record, prompt = result_record(), review_prompt()
    requirement = "Also make width available from legacy_width."
    prompt["original"] += " " + requirement
    dissent = {"decision": "dissent", "reason": "The secondary import is missing.", "objection": {
        "surface": "public_import", "brief_quote": requirement,
        "witness": {"module": "legacy_width", "name": "width"},
        "expected": "Import width from legacy_width.", "discrepancy": "The helper belongs to width_logic.",
    }}
    assert project_review.review(tmp_path, record, MODEL, prompt, AUTHOR, _chat(dissent)) is None
    assert record["residuals"][0]["objection"] == dissent["objection"]


def test_module_separation_discrepancy_can_be_reported_without_inventing_module_name(tmp_path):
    record, prompt = result_record(), review_prompt()
    requirement = "Keep reusable logic in a separate module."
    prompt["original"] += " " + requirement
    prompt["proposal"]["public"]["implementation_module"] = "measure_cmd"
    dissent = {"decision": "dissent", "reason": "Move the reusable logic out of the command.", "objection": {
        "surface": "structural", "brief_quote": requirement,
        "witness": {"field": "module_separation", "actual": "same_module"},
        "expected": "separate_modules", "discrepancy": "The command module owns measure.",
    }}
    assert project_review.review(tmp_path, record, MODEL, prompt, AUTHOR, _chat(dissent)) is None
    assert record["residuals"][0]["objection"] == dissent["objection"]


@pytest.mark.parametrize("prose,issue", [
    ("Return the length of text.", None),
    ("Return width(text).", "disagrees with the declared applications"),
    ("Return the fanciness of text.", "dependency is unresolved"),
])
def test_helper_dependency_is_checked_against_declared_applications(tmp_path, prose, issue):
    record, prompt = result_record(), review_prompt()
    requirement = "Use width as the helper called by measure."
    prompt["original"] += " " + requirement
    prompt["proposal"]["public"]["prose"] = prose
    dissent = {"decision": "dissent", "reason": "The helper is unused.", "objection": {
        "surface": "structural", "brief_quote": requirement,
        "witness": {"field": "helper_dependency", "caller": "measure", "callee": "width", "actual": "absent"},
        "expected": "present", "discrepancy": "The proposal does not invoke width from measure.",
    }}
    outcome = project_review.review(tmp_path, record, MODEL, prompt, AUTHOR, _chat(dissent, AGREE))
    if issue is None:
        assert outcome is None and record["residuals"][0]["objection"] == dissent["objection"]
    else:
        assert outcome is not None and issue in record["unsupported_objections"][0]["detail"]


def composed_review_prompt():
    prompt = review_prompt()
    proposal_ = prompt["proposal"]
    _, functions, _, _ = project_translation._declarations(proposal_)
    proposal_["outcome"] = "composed"
    public = proposal_["public"]
    del public["prose"]
    public["behavior"] = {"kind": "expression", "steps": [
        {"kind": "parameter", "name": "text"}, {"kind": "call", "name": "width"},
    ]}
    helper = proposal_["helpers"][0]
    helper["behavior"] = {"kind": "prose", "text": helper.pop("prose")}
    helper["return_type"] = "int"
    prompt["rendered_functions"] = functions
    prompt["expression_helper_calls"] = {"measure": ["width"]}
    return prompt


def test_composed_dissent_uses_rendered_behavior(tmp_path):
    record = result_record()
    answer = project_review.review(tmp_path, record, MODEL, composed_review_prompt(), AUTHOR, _chat(behavioral_dissent()))
    assert answer is None and record["residuals"][0]["code"] == "build:project_translation_review:dissent"


def test_composed_false_dependency_objection_uses_rendered_edges(tmp_path):
    record, prompt = result_record(), composed_review_prompt()
    requirement = "Use width as the helper called by measure."
    prompt["original"] += " " + requirement
    dissent = {"decision": "dissent", "reason": "The helper is unused.", "objection": {
        "surface": "structural", "brief_quote": requirement,
        "witness": {"field": "helper_dependency", "caller": "measure", "callee": "width", "actual": "absent"},
        "expected": "present", "discrepancy": "The proposal does not invoke width from measure.",
    }}
    answer = project_review.review(tmp_path, record, MODEL, prompt, AUTHOR, _chat(dissent, AGREE))
    assert answer is not None and len(record["calls"]) == 2
    assert "disagrees with the declared applications" in record["unsupported_objections"][0]["detail"]


@pytest.mark.parametrize(("text", "accepted"), [
    ("é" * 2000 + "\n", True), ("é" * 2001 + "\n", False),
])
def test_ollama_review_enforces_full_stream_text_bound_during_decoding(tmp_path, text, accepted):
    record = result_record()
    project_review.review(tmp_path, record, MODEL, review_prompt(), AUTHOR, _chat(AGREE))
    [call] = record["calls"]
    form = call["request"]["payload"]["format"]
    dissent = behavioral_dissent()
    dissent["objection"].update(surface="structural", witness={"field": "error_stderr", "actual": text},
                                expected="", discrepancy="The declared error stream should be empty.")
    assert local_calls.matches({"answer": dissent}, form) is accepted
    structural = form["properties"]["answer"]["anyOf"][1]["properties"]["objection"]["anyOf"][3]
    for field in (structural["properties"]["expected"], structural["properties"]["witness"]["properties"]["actual"]):
        assert field["x-uroboros-string-encoding"] == "canonical-json/1"
