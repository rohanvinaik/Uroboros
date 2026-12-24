"""Tool refusals constrain questions, never the behavioral candidate space."""

import copy
import json

import pytest

from tests.test_inquiry import REPAIR, UNIT, execute_selection, investigate, selection
from tests.test_inquiry_candidate import _unit
from uroboros.harness import contract, inquiry, inquiry_schema, local_calls


def fixed_unit():
    return _unit("def f(x: int) -> int:\n    pass")


def execute(body="return x.real", claim=""):
    frame = inquiry_schema.frame(fixed_unit(), "f")
    assert frame["status"] == "ready"
    return execute_selection(frame["prefix"] + body, "f(2)", claim)


@pytest.mark.parametrize("definition", ["", "  ", "file.py", "./folder/code.py", "/tmp/code.py"])
def test_filename_or_empty_definition_is_excluded_before_observation(tmp_path, monkeypatch, definition):
    monkeypatch.setattr(inquiry, "_execute", lambda _: pytest.fail("A schema-invalid reply must not execute"))
    reply = json.loads(execute())
    reply["answer"]["definition"] = definition
    result, chat = investigate(tmp_path, json.dumps(reply), unit=fixed_unit())
    assert result["status"] == "selection_failed"
    assert not local_calls.matches(reply["answer"], chat.payloads[0]["format"]["properties"]["answer"])
    assert "observation" not in result["episodes"][0]
    assert all(not rows for rows in result["knowledge"].values())
    assert result["request_constraints"] == []


def test_static_refusal_feedback_is_consumed_by_next_selection_and_not_a_fact(tmp_path):
    accepted = json.loads(execute("return x + 1", "Now supply an admitted implementation."))["answer"]
    result, chat = investigate(
        tmp_path,
        execute(claim="A construction to try."),
        json.dumps({"answer": accepted}), unit=fixed_unit(),
    )
    rejected, observed = result["episodes"]
    assert rejected["observation"] == {"status": "refused", "code": "inquiry:attribute_not_allowed"}
    assert observed["status"] == "observed"
    assert len(result["knowledge"]["facts"]) == 1
    assert len(result["knowledge"]["constraints"]) == 1
    assert rejected["observation"]["code"] in json.dumps(chat.payloads[1])
    next_form = chat.payloads[1]["format"]["properties"]["answer"]
    assert not local_calls.matches(json.loads(execute())["answer"], next_form)
    assert local_calls.matches(accepted, next_form)
    assert result["knowledge"]["checks"][0]["disposition"] == "unresolved"
    assert result["knowledge"]["facts"][0]["source"] == accepted["definition"] + "\nresult = " + accepted["call"]
    assert result["knowledge"]["facts"][0]["observation"] == {"status": "returned", "value": {"type": "int", "value": "3"}}
    assert "Do not supply a filename" in json.dumps(chat.payloads[0])


def test_repeated_static_refusal_is_retained_without_a_claim_or_execution(tmp_path, monkeypatch):
    monkeypatch.setattr(inquiry, "_execute", lambda _: pytest.fail("Unsupported source must not execute"))
    result, chat = investigate(tmp_path, execute(), execute(), unit=fixed_unit())
    first, second = result["episodes"]
    assert first["status"] == "refused" and second["status"] == "selection_failed"
    assert "observation" not in second
    assert len(result["knowledge"]["constraints"]) == 1
    assert result["knowledge"]["facts"] == [] and result["knowledge"]["hypotheses"] == []
    assert result["knowledge"]["constraints"][0]["provenance"]["episode"] == 0
    assert len(chat.payloads) == 2 and result["status"] == "selection_failed"
    assert first["observation"]["code"] in json.dumps(chat.payloads[1])
    assert not local_calls.matches(json.loads(execute())["answer"], chat.payloads[1]["format"]["properties"]["answer"])


def test_restored_constraint_keeps_provenance_and_is_independent_of_intent(tmp_path, monkeypatch):
    first, _ = investigate(tmp_path / "one", execute(), unit=fixed_unit())
    before = copy.deepcopy(first)
    from tests.detective_replay import FakeChat

    chat = FakeChat(execute())
    monkeypatch.setattr(inquiry, "_execute", lambda _: pytest.fail("Restored refused source must not execute"))
    second = inquiry.investigate({**fixed_unit(), "doc": "different intent"}, "f", REPAIR, tmp_path / "two",
                                 contract.LINE_MODEL, chat=chat, budget=1, memory=first)
    assert first == before
    assert second["basis"] != first["basis"] and second["scope"] == first["scope"]
    assert second["episodes"][0]["status"] == "selection_failed"
    assert "observation" not in second["episodes"][0]
    assert not local_calls.matches(json.loads(execute())["answer"], chat.payloads[0]["format"]["properties"]["answer"])
    assert second["knowledge"]["constraints"] == first["knowledge"]["constraints"]
    assert second["knowledge"]["facts"] == []


@pytest.mark.parametrize("corruption", ["code", "source", "scope", "standing", "provenance", "duplicate", "null"])
def test_malformed_or_forged_constraints_fail_closed(tmp_path, corruption):
    first, _ = investigate(tmp_path / "one", execute(), unit=fixed_unit())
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
    second = inquiry.investigate(fixed_unit(), "f", REPAIR, tmp_path / "two", contract.LINE_MODEL, budget=0, memory=first)
    assert second["status"] == "refused"
    assert second["residuals"] == [{"code": "inquiry:memory_invalid"}]


def test_changed_policy_drops_constraints_and_remeasures(tmp_path):
    first, _ = investigate(tmp_path / "one", execute(), unit=fixed_unit())
    first["runtime"]["policy"] = "previous-policy"
    second, _ = investigate(tmp_path / "two", execute(), unit=fixed_unit(), memory=first)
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
    result, _ = investigate(tmp_path, execute("return 1"), execute("return 1"), unit=fixed_unit())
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
    report, _ = investigate(tmp_path / "one", execute(), unit=fixed_unit())
    constraint = report["knowledge"]["constraints"][0]
    report["knowledge"]["facts"].append({
        "standing": "observed", "experiment": constraint["experiment"],
        "basis": report["basis"], "scope": report["scope"], "runtime": report["runtime"],
        "operation": "execute", "source": constraint["source"], "assumption_refs": [],
        "observation": {"status": "returned", "value": {"type": "int", "value": "1"}},
        "provenance": constraint["provenance"],
    })
    second = inquiry.investigate(fixed_unit(), "f", REPAIR, tmp_path / "two", contract.LINE_MODEL, budget=0, memory=report)
    assert second["status"] == "refused"
    assert second["residuals"] == [{"code": "inquiry:memory_invalid"}]
