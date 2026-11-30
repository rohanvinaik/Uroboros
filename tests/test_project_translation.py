"""Public declaration binding, independent review and replay of the original local proposals."""

import copy
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import BRIEF, proposal
from uroboros.harness import local_calls, project_translation

ARCHIVES = Path(__file__).parents[1] / "experiments/project-20261118/results"


def review_only(tmp_path, choice, reason=None):
    review = {"decision": "abstain", "reason": "No judgment supplied."}
    if reason:
        review = {"decision": "dissent", "reason": reason, "objection": {
            "surface": "python_call", "brief_quote": "Return that count plus one with measure.",
            "witness": {"function": "measure", "argument": "abc", "proposal_quote": "Return width(text)."},
            "expected": "4", "discrepancy": "3"}}
    return project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice, review))


def test_historical_proposals_are_outside_the_actual_new_wire_form(tmp_path):
    captured = review_only(tmp_path, proposal())
    new_schema = captured["calls"][0]["request"]["payload"]["format"]
    path = ARCHIVES / "local4b-01/evidence.tar.gz"
    with tarfile.open(path) as archive:
        for i in range(3):
            [draft, review] = json.load(archive.extractfile(f"campaign/project/design_{i:02d}/calls.json"))
            assert draft["operation"] == "project_translation" and review["value"]["decision"] == "dissent"
            raw = json.loads(draft["records"]["records"][-1]["content"])
            assert raw["answer"] == draft["value"]
            assert raw["answer"]["cli"]["function"] == "main"
            assert [row["name"] for row in raw["answer"]["functions"]] == ["measure"]
            assert local_calls.matches(raw, draft["request"]["payload"]["format"])
            assert not local_calls.matches(raw, new_schema)


def test_distinguished_public_has_one_string_parameter_and_no_second_identity(tmp_path):
    choice = proposal()
    choice.update(helpers=[])
    choice["public"].update(name="length", parameter="word", prose="Return the length of word.")
    record = project_translation.translate("Provide a command that measures text.", tmp_path, MODEL, [], _chat(choice, AGREE, AGREE))
    assert record["code"] == "project:ready", record["residuals"]
    assert record["cli"] == {**choice["command"], "function": "length", "return_type": "int"}
    assert record["spec"]["functions"] == [{"name": "length", "inputs": {"word": "str"}, "prose": choice["public"]["prose"], "returns": "int"}]
    assert record["layout_check"]["edges"] == {"measure_cmd": ["measure_logic"], "measure_logic": []}
    schema = record["calls"][0]["request"]["payload"]["format"]["properties"]["answer"]
    assert local_calls.matches(choice, schema)
    # The native converter silently drops unanchored string patterns.
    identifier = schema["anyOf"][0]["properties"]["public"]["properties"]["name"]["pattern"]
    assert identifier.startswith("^") and identifier.endswith("$")
    for key, addition in (("command", {"function": "main"}), ("public", {"inputs": []}),
                          ("public", {"parameter": None}), ("public", {"name": "not/a/name"})):
        altered = copy.deepcopy(choice)
        altered[key].update(addition)
        assert not local_calls.matches(altered, schema)
    assert not local_calls.matches(None, schema)


def test_actual_review_exposes_call_import_arity_and_exact_streams(tmp_path):
    reason = "The input 'abc' requires 4 but the proposed expression permits 3."
    sent = proposal(measure="Return width(text).")
    result = review_only(tmp_path, sent, reason)
    assert result["code"] == "build:project_translation_review:dissent"
    assert result["residuals"][-1]["detail"] == reason
    first, second = result["calls"]
    assert first["identity"]["call"] != second["identity"]["call"]
    prompt = json.loads(second["request"]["payload"]["messages"][0]["content"])
    assert prompt["original"] == BRIEF and prompt["proposal"] == sent
    assert "what the proposal permits" in prompt["task"] and "missing case" in prompt["task"]
    api = prompt["public_interface"]
    assert api["import"] == "from measure_cmd import measure" and api["implementation"] == "measure_logic.measure"
    assert api["python_call"] == "measure(text)" and api["parameter_type"] == "str"
    assert api["return_type"] == "int" and "result_types" not in api
    assert api["command"] == ["python", "-m", "measure_cmd", "<text>"] and api["positional_arguments"] == 1
    assert api["on_return"]["stdout_suffix"] == "\n" and api["on_return"]["stderr"] == "" and api["on_return"]["exit"] == 0
    assert api["on_invalid_arity_or_ValueError"] == {"stdout": "", "stderr": "bad argument\n", "exit": 9}
    assert "ValueError" in api["direct_python_exception"]
    assert not (tmp_path / "draft.json").exists()


@pytest.mark.parametrize(("case", "code"), [
    ("same_function", "project:duplicate_binding"), ("same_parameter", "project:duplicate_binding"),
    ("keyword_parameter", "layout:parameter_name"), ("helper_shadow", "layout:shadowed_function"),
    ("builtin_function", "layout:shadowed_builtin"), ("reserved_module", "layout:mapping"),
    ("case_collision", "layout:module_collision"), ("extra_module", "layout:module_count"),
    ("error_newline", "layout:cli_error"),
])
def test_incompatible_bindings_stop_before_review_or_confirmation(tmp_path, case, code):
    choice = proposal()
    if case == "same_function":
        choice["helpers"][0]["name"] = choice["public"]["name"]
    elif case == "same_parameter":
        choice["helpers"][0]["inputs"] *= 2
    elif case == "keyword_parameter":
        choice["public"]["parameter"] = "if"
    elif case == "helper_shadow":
        choice["public"]["parameter"] = "width"
    elif case == "builtin_function":
        choice["public"]["name"] = "len"
    elif case == "reserved_module":
        choice["public"]["implementation_module"] = "sys"
    elif case == "case_collision":
        choice["helpers"][0]["implementation_module"] = "Measure_logic"
    elif case == "extra_module":
        choice["helpers"].append({**choice["helpers"][0], "name": "extra", "implementation_module": "another"})
    else:
        choice["command"]["error_text"] += "\n"
    result = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice))
    assert result["code"] == code and result["stage"] == "layout"
    assert [call["operation"] for call in result["calls"]] == ["project_translation"]
    assert result["calls"][0]["value"] == choice


@pytest.mark.parametrize(("campaign", "name", "module"), [
    ("local4b-hard-02", "measure", "span_width"), ("local4b-control-01", "charge", "stamp_rate"),
])
def test_original_positive_declaration_constrains_the_real_wire_and_six_archived_errors(tmp_path, campaign, name, module):
    with tarfile.open(ARCHIVES / campaign / "evidence.tar.gz") as archive:
        brief = archive.extractfile("campaign/project/brief.txt").read().decode()
        abstention = {"outcome": "abstain", "reason": "A behavior obligation remains unresolved."}
        record = project_translation.translate(brief, tmp_path, MODEL, [], _chat(abstention))
        assert record["code"] == "project:translation_abstained"
        reading = record["interface_reading"]
        assert reading["status"] == "identified" and reading["provenance"]
        assert all(brief[p["start"]:p["end"]] == p["text"] for p in reading["provenance"])
        schema = record["calls"][0]["request"]["payload"]["format"]
        assert local_calls.matches({"answer": abstention}, schema)
        for i in range(3):
            previous = json.load(archive.extractfile(f"campaign/project/design_{i:02d}/calls.json"))[0]
            raw = json.loads(previous["records"]["records"][-1]["content"])
            assert raw["answer"] == previous["value"] and raw["answer"]["public"]["name"] == module
            assert local_calls.matches(raw, previous["request"]["payload"]["format"])
            assert not local_calls.matches(raw, schema)
            bridged = copy.deepcopy(raw)
            bridged["answer"]["public"]["return_type"] = "int"
            assert not local_calls.matches(bridged, schema)
            public = bridged["answer"]["public"]
            public.update(name=name, parameter="text")
            bridged["answer"]["command"]["module"] = module
            assert local_calls.matches(bridged, schema)
            for component, field, value in (("public", "name", module), ("public", "parameter", "argument"),
                                            ("public", "return_type", "str"), ("command", "module", "other")):
                wrong = copy.deepcopy(bridged)
                wrong["answer"][component][field] = value
                assert not local_calls.matches(wrong, schema)


def test_string_declaration_is_rendered_with_one_precise_result_to_the_independent_reviewer(tmp_path):
    brief = "Expose label(word: str) -> str from the importable module labels."
    chosen = proposal()
    chosen["public"].update(name="label", parameter="word", return_type="str")
    chosen["command"]["module"] = "labels"
    reason = "The original brief does not decide what label('') should return."
    result = project_translation.translate(brief, tmp_path, MODEL, [], _chat(chosen, {"decision": "abstain", "reason": reason}))
    assert result["code"] == "build:project_translation_review:abstain"
    first, second = result["calls"]
    assert first["identity"]["call"] != second["identity"]["call"]
    request = json.loads(second["request"]["payload"]["messages"][0]["content"])
    assert request["interface_reading"] == result["interface_reading"] and result["interface_reading"]["status"] == "identified"
    assert result["spec"]["functions"][0]["returns"] == result["cli"]["return_type"] == "str"
    assert request["public_interface"]["return_type"] == "str"
    assert request["public_interface"]["on_return"]["stdout"] == "the returned text"
    assert request["original"] == brief


def test_conflicting_public_declarations_stop_before_calls(tmp_path):
    brief = ("Expose label(word: str) -> str from the importable module labels. "
             "Expose mark(word: str) -> str from the importable module labels.")
    record = project_translation.translate(brief, tmp_path, MODEL, [], _chat())
    assert record["code"] == "project:interface_conflict" and record["stage"] == "interface"
    assert record["calls"] == [] and not (tmp_path / "calls.json").exists()
    assert record["residuals"][0]["detail"]["status"] == "conflict"


def test_explicitly_unsupported_result_stays_unresolved_without_issuing_a_guessed_proposal(tmp_path):
    brief = "Expose rate(text: str) -> float from the importable module rates."
    record = project_translation.translate(brief, tmp_path, MODEL, [], _chat())
    assert record["code"] == "project:interface_unsupported_signature"
    assert record["calls"] == [] and not (tmp_path / "calls.json").exists()
    assert record["interface_reading"]["reason"] == "unsupported_signature"
    assert record["interface_reading"]["provenance"]


def composed_proposal():
    choice = proposal()
    public, helper = choice["public"], choice["helpers"][0]
    choice["outcome"] = "composed"
    public.pop("prose")
    public["behavior"] = {"kind": "expression", "steps": [
        {"kind": "parameter", "name": public["parameter"]}, {"kind": "call", "name": helper["name"]},
        {"kind": "integer", "value": 3}, {"kind": "multiply"},
    ]}
    helper.pop("prose")
    helper.update(return_type="int", behavior={"kind": "expression", "steps": [
        {"kind": "parameter", "name": helper["inputs"][0]["name"]}, {"kind": "length"},
    ]})
    return choice


def test_composed_proposal_reaches_real_review_and_authoring(tmp_path):
    choice = composed_proposal()
    record = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice, AGREE, AGREE, AGREE))
    assert record["code"] == "project:ready", record["residuals"]
    proposal_call, review_call, *confirmations = record["calls"]
    assert local_calls.matches({"answer": choice}, proposal_call["request"]["payload"]["format"])
    review = json.loads(review_call["request"]["payload"]["messages"][0]["content"])
    assert review["proposal"] == record["proposal"] == choice
    assert review["rendered_functions"] == record["spec"]["functions"]
    assert review["expression_helper_calls"] == {"measure": ["width"], "width": []}
    assert review["rendered_functions"][0]["prose"] == "Return (width(text) times 3)."
    assert all(call["identity"]["call"] != proposal_call["identity"]["call"] for call in confirmations)
    finalized = json.loads((tmp_path / "finalized.json").read_text())
    assert finalized["outcome"] == "written"
    assert finalized["contract"]["body"][0]["premises"]["relations"][0]["holds"] == "result == width(text) * 3"
    artifact = json.loads((tmp_path / "behavior.json").read_text())
    assert artifact["proposal"] == choice and artifact["traces"] == record["behavior_traces"]


def test_composed_unknown_helper_yields_revisable_residual_before_review(tmp_path):
    choice = composed_proposal()
    choice["public"]["behavior"]["steps"][1]["name"] = "absent"
    record = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice))
    assert record["stage"] == "draft" and record["code"] == "project:semantic_residual"
    assert record["residuals"][0]["code"] == "project:behavior_unknown_helper"
    assert [call["operation"] for call in record["calls"]] == ["project_translation"]
    assert "prose" not in record["spec"]["functions"][0]
    assert record["behavior_traces"]["measure"]["proposal"] == choice["public"]["behavior"]


def test_composed_prose_outside_gse_keeps_the_words_and_semantic_refusal(tmp_path):
    choice = composed_proposal()
    prose = "Return the score according to the mood of the crowd."
    choice["helpers"][0]["behavior"] = {"kind": "prose", "text": prose}
    record = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice, AGREE))
    assert record["stage"] == "draft" and record["code"] == "project:semantic_residual"
    assert record["residuals"][0]["code"].startswith("semantics:")
    assert record["spec"]["functions"][1]["prose"] == prose
    request = json.loads(record["calls"][1]["request"]["payload"]["messages"][0]["content"])
    assert request["rendered_functions"][1]["prose"] == prose


def test_unrepresented_source_is_distinct_from_explicit_open_intent(tmp_path):
    brief = "Expose measure(text: str) -> int from the importable module measure_cmd. Keep the notation familiar."
    (tmp_path / "unknown").mkdir()
    (tmp_path / "open").mkdir()
    unknown = project_translation.translate(brief, tmp_path / "unknown", MODEL, [], _chat({"outcome": "abstain", "reason": "Unsupported."}))
    assert unknown["code"] == "project:translation_abstained"
    assert unknown["source_reading"]["residuals"][0]["source"]["text"] == "Keep the notation familiar."
    assert "semantic_intent" not in unknown and len(unknown["calls"]) == 1

    exact = "The invalid-input exit status is undecided between 8 and 2."
    opened = project_translation.translate(
        brief + " " + exact, tmp_path / "open", MODEL, [],
        lambda *_args: pytest.fail("the already-known distinction needs no model call"),
    )
    assert opened["code"] == "project:source_intent_open" and not opened["calls"]
    decision = opened["semantic_intent"]
    assert decision["question"] == "Should invalid input exit with status 2 or 8?"
    assert decision["source"]["text"] == exact


def test_exact_project_prose_conflict_stops_before_writer(tmp_path):
    brief = (
        "Expose measure(text: str) -> int from the importable module measure_cmd. "
        "The module measure_cmd owns measure and the command. "
        "The module measure_logic owns measure and the command."
    )
    result = project_translation.translate(
        brief, tmp_path, MODEL, [], lambda *_args: pytest.fail("a source conflict needs no model"),
    )
    assert result["code"] == "project:source_conflict" and not result["calls"]
    assert all(fact["source"]["text"] in brief for fact in result["residuals"][0]["facts"])
