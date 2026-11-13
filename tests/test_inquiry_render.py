"""Authored obligations for inquiry projections; no model or behavioral authority."""

import copy
import hashlib
import json

import pytest

from uroboros.harness import inquiry
from uroboros.harness.inquiry_render import repair_context, request_feedback
from uroboros.harness.repair import candidate_key


def constraint(source="result = thing.real", operation="execute", scope="current-policy"):
    observation = inquiry._static_refusal(operation, source)
    assert observation is not None
    return {
        "standing": "tool_constraint", "scope": scope,
        "operation": operation, "source": source,
        "observation": observation, "feedback": inquiry._feedback(observation),
    }


def test_record_preserves_existing_projection_and_nested_diagnosis_exactly():
    repair = {
        "judgment": "unresolved", "ending": "repeated", "decision": "ask",
        "observations": {"failing_tests": ["test_boundary"], "measured": False},
        "prior_code": {"body": []}, "instruction": "Investigate the boundary.",
        "witnesses": [{"call": "f(0)", "expected": "1"}], "basis": "basis",
        "rejected": [{"body": [1, True]}], "fill_failure": {"reply": "raw wire"},
        "diagnosis": {"ending": "intent_contradicts", "witnesses": [{"call": "f(0)"}],
                      "fill_failure": {"reply": "other raw wire"}, "diagnosis": {"ending": "nested"}},
    }
    before = copy.deepcopy(repair)
    expected = {key: value for key, value in before.items() if key not in ("fill_failure", "diagnosis")}
    expected["diagnosis"] = {"ending": "intent_contradicts", "witnesses": [{"call": "f(0)"}]}
    assert repair_context(repair) == expected
    assert repair_context(repair, "record") == expected
    context = repair_context(repair)
    context["witnesses"][0]["call"] = "changed"
    context["diagnosis"]["witnesses"].clear()
    assert repair == before


@pytest.mark.parametrize("repair", [{}, {"diagnosis": None}, {"diagnosis": []}, {"diagnosis": "unknown"}])
def test_record_keeps_empty_distinct_from_an_object_diagnosis(repair):
    assert repair_context(repair) == {}
    assert repair_context({"diagnosis": {}}) == {"diagnosis": {}}


def test_compact_is_opt_in_and_retains_named_unknowns_without_correctness_claims():
    repair = {"judgment": "unresolved", "ending": "representation_incomplete",
              "observations": {"measured": False, "count": 0, "value": None, "number": 1.0},
              "instruction": "Try a concrete input.", "fill_failure": {"reply": "partial"}}
    before = copy.deepcopy(repair)
    baseline = repair_context(repair)
    brief = repair_context(repair, "compact")
    assert "format" not in baseline
    assert brief["format"] == "uroboros.inquiry-failure-brief/1"
    assert brief["diagnostics"] == baseline
    assert brief["omissions"] == []
    assert brief["raw_evidence"]["path"] == ["repair"]
    assert "not a correctness judgment" in brief["raw_evidence"]["note"]
    assert type(brief["diagnostics"]["observations"]["measured"]) is bool
    assert type(brief["diagnostics"]["observations"]["number"]) is float
    assert repair == before


def test_compact_omits_whole_candidate_and_long_values_with_exact_receipts():
    repair = {"prior_code": {"body": ["candidate-marker"]}, "rejected": [{"holes": {"x": 1}}],
              "instruction": "message-marker" * 100,
              "diagnosis": {"prior_code": ["old-candidate"], "ending": "bad_reply"}}
    before = copy.deepcopy(repair)
    brief = repair_context(repair, "compact")
    assert "candidate-marker" not in json.dumps(brief)
    assert "message-marker" not in json.dumps(brief)
    for record in brief["omissions"]:
        original = {"repair": repair}
        for part in record["path"]:
            original = original[part]
        serialized = candidate_key(original).encode()
        assert record["bytes"] == len(serialized)
        assert record["sha256"] == hashlib.sha256(serialized).hexdigest()
    assert [row["reason"] for row in brief["omissions"]] == [
        "candidate_representation", "text_limit", "candidate_representation", "candidate_representation"]
    assert brief["diagnostics"]["diagnosis"]["ending"] == "bad_reply"
    assert repair == before


def test_compact_bounds_collections_and_marks_omitted_items_and_depth():
    repair = {
        "witnesses": [{"call": f"f({i})"} for i in range(5)],
        "observations": {f"field_{i}": i for i in range(10)},
        "diagnosis": {"observations": {"a": {"b": {"c": {"d": {"e": 1}}}}}},
    }
    before = copy.deepcopy(repair)
    brief = repair_context(repair, "compact")
    assert brief["diagnostics"]["witnesses"] == repair["witnesses"][:3]
    assert len(brief["diagnostics"]["observations"]) == 8
    omitted = {row["reason"]: row for row in brief["omissions"]}
    assert omitted["list_items"]["items"] == 2
    assert omitted["list_items"]["retained_items"] == 3
    assert omitted["mapping_items"]["items"] == 2
    assert omitted["mapping_items"]["retained_items"] == 8
    assert omitted["depth_limit"]["path"] == ["repair", "diagnosis", "observations", "a", "b", "c", "d"]
    assert repair == before


@pytest.mark.parametrize("length,omitted", [(512, False), (513, True)])
def test_compact_text_boundary_never_produces_partial_values(length, omitted):
    text = "é" * length
    brief = repair_context({"instruction": text}, "compact")
    if omitted:
        assert brief["diagnostics"]["instruction"] == {"omitted": 0}
        assert brief["omissions"][0]["bytes"] == len(candidate_key(text).encode())
    else:
        assert brief["diagnostics"]["instruction"] == text
        assert brief["omissions"] == []


def test_compact_long_mapping_key_is_not_leaked_through_omission_path():
    brief = repair_context({"observations": {"long-key" * 100: 1}}, "compact")
    assert brief["omissions"][0]["reason"] == "mapping_key_limit"
    assert "long-key" not in json.dumps(brief)


@pytest.mark.parametrize("mode", [None, "baseline", "prompt", True, []])
def test_unknown_render_mode_never_silently_changes_the_factor(mode):
    with pytest.raises(ValueError, match="^inquiry_render:mode_invalid$"):
        repair_context({}, mode)


@pytest.mark.parametrize("repair", [None, [], "", True])
def test_non_object_repair_is_named_invalid(repair):
    with pytest.raises(ValueError, match="^inquiry_render:repair_invalid$"):
        repair_context(repair)


@pytest.mark.parametrize("value", [float("nan"), (1,), {1: "not a JSON key"}])
def test_malformed_compact_evidence_is_not_silently_stringified(value):
    with pytest.raises(ValueError, match="^inquiry_render:repair_invalid$"):
        repair_context({"observations": value}, "compact")


def test_exact_refusal_source_operation_and_remedy_are_independent_outputs():
    rows = [constraint(), constraint("thing.real", "evaluate"), constraint("result = thing.real\n")]
    before = copy.deepcopy(rows)
    result = request_feedback(rows, "current-policy")
    assert isinstance(result, dict)
    assert result["exclusions"] == [{"operation": row["operation"], "source": row["source"]} for row in rows]
    assert result["remedies"] == [{"operation": row["operation"], "code": row["observation"]["code"], "reason": row["feedback"]} for row in rows]
    assert "not judgments about the intended algorithm" in result["guidance"]
    assert "Runtime faults remain retryable" in result["guidance"]
    assert rows[0]["feedback"] in result["guidance"]
    result["exclusions"][0]["source"] = "new source"
    assert rows == before


def test_empty_constraints_are_ready_without_a_fabricated_refusal():
    assert request_feedback([], "policy") == {
        "status": "ready", "scope": "policy", "exclusions": [], "remedies": [], "guidance": ""}


@pytest.mark.parametrize("scope", [None, "", 0, True, []])
def test_invalid_scope_is_distinct_from_changed_scope(scope):
    assert request_feedback([], scope) == "inquiry_render:scope_invalid"


def test_changed_scope_refuses_all_exclusions_without_partial_pruning():
    rows = [constraint(), constraint("thing.real", "evaluate", "old-policy")]
    assert request_feedback(rows, "current-policy") == "inquiry_render:scope_changed"


@pytest.mark.parametrize("rows", [None, {}, (), [None], [False]])
def test_unread_or_malformed_constraint_collection_never_becomes_empty(rows):
    assert request_feedback(rows, "current-policy") == "inquiry_render:constraints_invalid"


@pytest.mark.parametrize("corruption", ["standing", "operation", "source", "observation", "status", "code", "feedback", "duplicate"])
def test_malformed_refusal_row_is_not_a_partial_exclusion(corruption):
    row = constraint()
    rows = [row]
    if corruption == "standing":
        row["standing"] = "observed"
    elif corruption == "operation":
        row["operation"] = "hypothesize"
    elif corruption == "source":
        row["source"] = None
    elif corruption == "observation":
        row["observation"] = None
    elif corruption == "status":
        row["observation"]["status"] = "unknown"
    elif corruption == "code":
        row["observation"]["code"] = ""
    elif corruption == "feedback":
        row["feedback"] = None
    else:
        rows.append(copy.deepcopy(row))
    assert request_feedback(rows, "current-policy") == "inquiry_render:constraints_invalid"


@pytest.mark.parametrize("observation", [
    {"status": "fault", "code": "inquiry:runtime_timeout"},
    {"status": "unknown", "code": "inquiry:runtime_unreadable"},
    {"status": "refused", "code": "inquiry:runtime_limit:steps"},
    {"status": "unresolved", "code": "inquiry:no_result"},
    {"status": "refused", "code": "inquiry:no_result"},
])
def test_retryable_residual_cannot_enter_refusal_projection(observation):
    row = constraint()
    row["observation"] = observation
    assert request_feedback([row], "current-policy") == "inquiry_render:constraints_invalid"
