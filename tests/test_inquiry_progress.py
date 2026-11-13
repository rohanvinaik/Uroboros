"""Tool refusals constrain questions, never the behavioral candidate space."""

import copy
import json

import pytest

from tests.test_inquiry import REPAIR, UNIT, investigate, selection
from uroboros.harness import contract, inquiry


def test_filename_refusal_is_consumed_by_next_selection_and_not_a_fact(tmp_path):
    source = "def f(x):\n    return x + 1\nresult = f(2)"
    result, chat = investigate(
        tmp_path,
        selection("execute", "split_escaped.py", "A construction to try."),
        selection("execute", source, "Now supply the implementation."),
    )
    rejected, observed = result["episodes"]
    assert rejected["observation"] == {"status": "refused", "code": "inquiry:inline_source_required"}
    assert observed["status"] == "observed"
    assert len(result["knowledge"]["facts"]) == 1
    assert len(result["knowledge"]["constraints"]) == 1
    assert "Write the actual Python program in source" in json.dumps(chat.payloads[1])
    assert result["knowledge"]["checks"][0]["disposition"] == "unresolved"
    assert result["knowledge"]["facts"][0]["source"] == source
    assert "inline Python" in json.dumps(chat.payloads[0])


@pytest.mark.parametrize("source", ["", "  ", "file.py", "./folder/code.py", "/tmp/code.py", "result = thing.real"])
def test_repeated_static_refusal_is_retained_without_a_claim_or_execution(tmp_path, monkeypatch, source):
    monkeypatch.setattr(inquiry, "_execute", lambda _: pytest.fail("Unsupported source must not execute"))
    result, chat = investigate(tmp_path, selection("execute", source), selection("execute", source))
    first, second = result["episodes"]
    assert first["status"] == "refused" and second["status"] == "refusal_reused"
    assert first["observation"] == second["observation"]
    assert len(result["knowledge"]["constraints"]) == 1
    assert result["knowledge"]["facts"] == [] and result["knowledge"]["hypotheses"] == []
    assert second["origin"] == result["knowledge"]["constraints"][0]["provenance"]
    assert len(chat.payloads) == 2 and result["status"] == "budget_exhausted"
    assert first["observation"]["code"] in json.dumps(chat.payloads[1])


def test_restored_constraint_keeps_provenance_and_is_independent_of_intent(tmp_path):
    first, _ = investigate(tmp_path / "one", selection("execute", "f.py"))
    before = copy.deepcopy(first)
    from tests.detective_replay import FakeChat

    chat = FakeChat(selection("execute", "f.py"))
    second = inquiry.investigate({**UNIT, "doc": "different intent"}, "f", REPAIR, tmp_path / "two",
                                 contract.LINE_MODEL, chat=chat, budget=1, memory=first)
    assert first == before
    assert second["basis"] != first["basis"] and second["scope"] == first["scope"]
    assert second["episodes"][0]["status"] == "refusal_reused"
    assert second["knowledge"]["constraints"] == first["knowledge"]["constraints"]
    assert second["knowledge"]["facts"] == []


@pytest.mark.parametrize("corruption", ["code", "source", "scope", "standing", "provenance", "duplicate", "null"])
def test_malformed_or_forged_constraints_fail_closed(tmp_path, corruption):
    first, _ = investigate(tmp_path / "one", selection("execute", "f.py"))
    row = first["knowledge"]["constraints"][0]
    if corruption == "code":
        row["observation"]["code"] = "inquiry:private_name"
    elif corruption == "source":
        row["source"] = "result = 1"
        row["experiment"] = inquiry._experiment_key(first["scope"], "execute", row["source"])
    elif corruption == "scope":
        row["scope"] = "wrong"
    elif corruption == "standing":
        row["standing"] = "observed"
    elif corruption == "provenance":
        row["provenance"]["episode"] = True
    elif corruption == "duplicate":
        first["knowledge"]["constraints"].append(copy.deepcopy(row))
    else:
        first["knowledge"]["constraints"] = None
    second = inquiry.investigate(UNIT, "f", REPAIR, tmp_path / "two", contract.LINE_MODEL, budget=0, memory=first)
    assert second["status"] == "refused"
    assert second["residuals"] == [{"code": "inquiry:memory_invalid"}]


def test_changed_policy_drops_constraints_and_remeasures(tmp_path):
    first, _ = investigate(tmp_path / "one", selection("execute", "f.py"))
    first["runtime"]["policy"] = "previous-policy"
    second, _ = investigate(tmp_path / "two", selection("execute", "f.py"), memory=first)
    assert second["episodes"][0]["status"] == "refused"
    assert second["knowledge"]["constraints"][0]["provenance"] != first["knowledge"]["constraints"][0]["provenance"]


@pytest.mark.parametrize("observation", [
    {"status": "fault", "code": "inquiry:runtime_timeout"},
    {"status": "unknown", "code": "inquiry:runtime_unreadable"},
    {"status": "unresolved", "code": "inquiry:no_result"},
    {"status": "refused", "code": "inquiry:runtime_limit:steps"},
])
def test_runtime_residuals_remain_retryable(tmp_path, monkeypatch, observation):
    calls = []

    def runtime(source):
        calls.append(source)
        return copy.deepcopy(observation)

    monkeypatch.setattr(inquiry, "_execute", runtime)
    result, _ = investigate(tmp_path, selection("execute", "result = 1"), selection("execute", "result = 1"))
    assert len(calls) == 2
    assert result["knowledge"]["constraints"] == [] and result["knowledge"]["facts"] == []


def test_raw_partial_reply_stays_in_transcript_but_not_selection_context(tmp_path):
    from tests.detective_replay import FakeChat

    repair = {**REPAIR, "judgment": "representation_incomplete", "fill_failure": {"reply": "partial-marker" * 10000},
              "witnesses": [{"call": "f(2)", "observed": "wrong result"}]}
    before = copy.deepcopy(repair)
    chat = FakeChat(selection("stop"))
    result = inquiry.investigate(UNIT, "f", repair, tmp_path, contract.LINE_MODEL, chat=chat, budget=1)
    request = json.dumps(chat.payloads[0])
    assert "partial-marker" not in request
    assert "representation_incomplete" in request and "wrong result" in request
    assert repair == before
    assert result["status"] == "stopped"
    assert json.loads((tmp_path / "inquiry.json").read_text())["repair"] == before


def test_repeated_candidate_retains_original_diagnosis_without_partial_wire():
    repair = {"ending": "repeated", "diagnosis": {
        "ending": "intent_contradicts", "observations": {"failing_tests": ["test_boundary"]},
        "witnesses": [{"call": "f(0)", "expected": "1"}], "fill_failure": {"reply": "partial"},
    }}
    before = copy.deepcopy(repair)
    context = inquiry._repair_context(repair)
    assert context["ending"] == "repeated"
    assert context["diagnosis"]["ending"] == "intent_contradicts"
    assert context["diagnosis"]["observations"] == {"failing_tests": ["test_boundary"]}
    assert context["diagnosis"]["witnesses"] == [{"call": "f(0)", "expected": "1"}]
    assert "fill_failure" not in context["diagnosis"]
    assert repair == before


def test_contradictory_fact_and_tool_constraint_cannot_share_an_experiment(tmp_path):
    report, _ = investigate(tmp_path / "one", selection("execute", "f.py"))
    constraint = report["knowledge"]["constraints"][0]
    report["knowledge"]["facts"].append({
        "standing": "observed", "experiment": constraint["experiment"],
        "basis": report["basis"], "scope": report["scope"], "runtime": report["runtime"],
        "operation": "execute", "source": "f.py", "assumption_refs": [],
        "observation": {"status": "returned", "value": {"type": "int", "value": "1"}},
        "provenance": constraint["provenance"],
    })
    second = inquiry.investigate(UNIT, "f", REPAIR, tmp_path / "two", contract.LINE_MODEL, budget=0, memory=report)
    assert second["status"] == "refused"
    assert second["residuals"] == [{"code": "inquiry:memory_invalid"}]
