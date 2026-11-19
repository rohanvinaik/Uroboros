"""Design experiments return checked Python observations to a fresh scoped decision."""

import copy
import hashlib
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_project_behavior_repair import BRIEF, HELPER, PUBLIC, _past
from uroboros.harness import (
    local_calls,
    project_behavior_inquiry,
    project_behavior_repair,
    project_translation,
)

FUNCTION = {"name": "total", "inputs": {"label": "str"}, "returns": "int"}
DEFINITION = 'def total(label: str) -> int:\n    if label == "":\n        raise ValueError("empty")\n    return len(label)'
EXPERIMENT = {"outcome": "experiment", "definition": DEFINITION, "calls": ['total("x")', 'total("")']}


def _prompt(row):
    return json.loads(row["request"]["payload"]["messages"][0]["content"])


def _run(tmp_path, *choices, budget=1, reconsider=False):
    _, summary = _past(tmp_path)
    folder = tmp_path / "retry"
    folder.mkdir()
    options = {"reconsider_objection": True} if reconsider else {}
    return project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, *choices), design_inquiry_budget=budget, **options)


def test_model_authors_experiment_then_revises_under_same_scope_and_independent_review(tmp_path):
    result = _run(tmp_path, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE)
    assert result["code"] == "project:ready", result["residuals"]
    _, attempt, resolution, review, *_ = result["calls"]
    assert attempt["operation"] == resolution["operation"] == "project_behavior_revision"
    assert attempt["function"] == resolution["function"] == "total"
    assert review["operation"] == "project_translation_review"
    assert attempt["identity"] != resolution["identity"]
    assert _prompt(attempt)["python_experiment"]["header"] == DEFINITION.splitlines()[0]
    recorded, = result["behavior_revision"]["inquiries"]
    assert json.loads((tmp_path / "retry/behavior-inquiries.json").read_text()) == [recorded]
    assert recorded["basis"] == result["behavior_revision"]["basis"]
    assert recorded["origin"] == attempt["identity"] and recorded["definition"] == DEFINITION
    assert recorded["runtime"]["policy"] and recorded["runtime"]["observer_sha256"]
    good, bad = recorded["observations"]
    assert good["source"] == DEFINITION + '\nresult = total("x")'
    assert good["observation"] == {"status": "returned", "value": {"type": "int", "value": "1"}}
    assert bad["source"] == DEFINITION + '\nresult = total("")'
    assert bad["observation"]["status"] == "raised" and bad["observation"]["exception"]["type"] == "ValueError"
    first, second = _prompt(attempt), _prompt(resolution)
    first.pop("python_experiment")
    seen = second.pop("python_observations")
    assert seen["observations"] == [{key: row[key] for key in ("call", "observation")} for row in (good, bad)]
    assert first == second
    assert not local_calls.matches({"answer": EXPERIMENT}, resolution["request"]["payload"]["format"])
    assert _prompt(review)["rendered_functions"] == result["spec"]["functions"]
    # The experiment would raise on the empty input. The actual selected design
    # delegates a character count, so its confirmed contract requires zero.
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    direct = _run(baseline, PUBLIC, AGREE, AGREE, AGREE, budget=0)
    assert direct["code"] == "project:ready" and result["spec"] == direct["spec"]
    assert "python_experiment" not in _prompt(direct["calls"][1]) and "inquiries" not in direct["behavior_revision"]


@pytest.mark.parametrize("change", [
    {"definition": "module.py"}, {"definition": DEFINITION.replace("str", "int", 1)}, {"calls": []},
    {"calls": ['total("x")'] * 3}, {"calls": ["other(1)"]}, {"calls": None},
])
def test_decode_form_refuses_wrong_declaration_and_unbounded_calls(change):
    assert not local_calls.matches({**EXPERIMENT, **change}, project_behavior_inquiry.offer(FUNCTION)["form"])


@pytest.mark.parametrize(("definition", "call", "status", "code"), [
    (DEFINITION, "total(other())", "refused", "inquiry_schema:call_not_literal"),
    (DEFINITION + "\nvalue = 1", 'total("x")', "refused", "inquiry_schema:definition_shape"),
    ('def total(label: str) -> int:\n    return label.upper()', 'total("x")', "refused", "inquiry:call_not_allowed"),
    ('def total(label: str) -> int:\n    if', 'total("x")', "compile_error", None),
])
def test_refusals_and_compiler_diagnostics_reach_next_decision_without_adoption(tmp_path, definition, call, status, code):
    attempt = {"outcome": "experiment", "definition": definition, "calls": [call]}
    result = _run(tmp_path, attempt, {"outcome": "abstain", "reason": "Question remains."})
    assert result["code"] == "project:behavior_revision_abstained"
    observation = _prompt(result["calls"][-1])["python_observations"]["observations"][0]["observation"]
    assert observation["status"] == status and observation.get("code") == code
    assert "contract" not in result["artifacts"]


def test_exact_budget_reserves_each_remaining_design_decision(monkeypatch, tmp_path):
    monkeypatch.setattr(project_behavior_repair, "MAX_REVISION_CALLS", 2)
    result = _run(tmp_path, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE)
    assert result["code"] == "project:ready"
    counter = result["behavior_revision"]
    assert counter["decision_budget"] == 2 and counter["inquiry_budget"] == 1 and counter["call_budget"] == 3
    assert [call["function"] for call in result["calls"][:3]] == ["character_count", "total", "total"]


def test_second_experiment_at_same_target_and_reused_call_identity_fail_closed(monkeypatch, tmp_path):
    repeat = _run(tmp_path, EXPERIMENT, EXPERIMENT)
    assert repeat["code"] == "build:call:schema_violation"
    assert len(repeat["behavior_revision"]["inquiries"]) == 1
    identities = []
    actual = local_calls.ask

    def recycled(model_key, prompt, form, operation, **kwargs):
        call = actual(model_key, prompt, form, operation, **kwargs)
        if call.get("value") == EXPERIMENT:
            identities.append(call["identity"])
        elif call.get("value") == PUBLIC and identities:
            call["identity"] = copy.deepcopy(identities[0])
        return call

    monkeypatch.setattr(local_calls, "ask", recycled)
    other = tmp_path / "reused"
    other.mkdir()
    reused = _run(other, EXPERIMENT, PUBLIC)
    assert reused["code"] == "project:behavior_revision_reused_identity"
    assert reused["calls"][-1]["function"] == "total" and "contract" not in reused["artifacts"]


STOP = {"outcome": "abstain", "reason": "I think the callable is responsible for process I/O."}


def test_exact_objection_can_trigger_one_experiment_then_an_ordinary_replacement(tmp_path):
    result = _run(tmp_path, STOP, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE, reconsider=True)
    assert result["code"] == "project:ready", result["residuals"]
    _, first, trial, decision, review, *_ = result["calls"]
    assert trial["operation"] == "project_behavior_objection" and review["operation"] == "project_translation_review"
    f, q, answer = _prompt(first), _prompt(trial), _prompt(decision)
    raw = first["records"]["records"][0]["content"]
    assert q["objection"] == {"origin": first["identity"], "selection": STOP, "reply_sha256": hashlib.sha256(raw.encode()).hexdigest()}
    assert q["basis"] == result["behavior_revision"]["basis"]
    assert q["roles"]["standing"] == q["standing"] == "reviewed"
    assert q["roles"]["owners"] == {"character_count": "field_math", "total": "field_command"}
    assert q["roles"]["target_role"] == "public_callable"
    assert q["roles"]["public_interface"]["on_invalid_arity_or_ValueError"] == {"stdout": "", "stderr": "Bad request\n", "exit": 5}
    assert f["function"] == q["function"] == answer["function"]
    assert answer["objection"] == q["objection"] and answer["roles"] == q["roles"]
    assert answer["python_observations"]["origin"] == trial["identity"]
    assert [row["observation"]["status"] for row in answer["python_observations"]["observations"]] == ["returned", "raised"]
    assert {row["operation"] for row in result["calls"]} >= {"build_confirm", "project_translation_review"}
    record, = json.loads((tmp_path / "retry/behavior-objections.json").read_text())
    assert record["objection"] == q["objection"] and record["review"]["selection"] == EXPERIMENT
    assert result["behavior_revision"]["call_budget"] == 4


@pytest.mark.parametrize("outcome", ["abstain", "redesign"])
def test_upholding_preserves_the_original_disposition_and_its_author(tmp_path, outcome):
    original = {**STOP, "outcome": outcome}
    answer = {"outcome": "uphold", "reason": "An open question about the brief remains."}
    later = [STOP] if outcome == "redesign" else []
    result = _run(tmp_path, original, answer, *later, reconsider=True)
    assert result["behavior_revision"]["decision"] == outcome and result["behavior_revision"]["reason"] == STOP["reason"]
    _, first, objection, *next_calls = result["calls"]
    assert objection["operation"] == "project_behavior_objection" and "inquiries" not in result["behavior_revision"]
    assert result["behavior_revision"]["objections"][0]["review"]["origin"] == objection["identity"]
    if outcome == "redesign":
        next_question = _prompt(next_calls[0])["behavior_redesign"]
        assert next_question["requested_by"] == first["identity"] and next_question["reason"] == original["reason"]
    else:
        assert result["code"] == "project:behavior_revision_abstained" and not next_calls


def test_role_facts_alone_can_reopen_the_same_decision_without_running_python(tmp_path):
    answer = {"outcome": "reconsider", "reason": "The command owns stderr and the exit status."}
    result = _run(tmp_path, STOP, answer, PUBLIC, AGREE, AGREE, AGREE, reconsider=True)
    assert result["code"] == "project:ready" and "inquiries" not in result["behavior_revision"]
    _, original, review, revised, *later = result["calls"]
    question = _prompt(revised)
    assert "python_observations" not in question
    assert question["objection_review"] == {"origin": review["identity"], "selection": answer}
    assert question["roles"] == _prompt(review)["roles"]
    assert question["objection"]["origin"] == original["identity"]
    assert question["objection"] == _prompt(review)["objection"]
    assert [row["operation"] for row in later] == ["project_translation_review", "build_confirm", "build_confirm"]


@pytest.mark.parametrize("budget", [0, 1])
def test_faults_and_used_opportunities_cannot_open_another_objection(tmp_path, budget):
    if budget:
        choices = [EXPERIMENT, STOP]
    else:
        choices = [STOP]
    result = _run(tmp_path, *choices, budget=budget, reconsider=True)
    assert result["code"] == "project:behavior_revision_abstained"
    assert not any(row["operation"] == "project_behavior_objection" for row in result["calls"])
    assert len(result["behavior_revision"].get("inquiries", [])) == budget
    another = tmp_path / "machine_fault"
    another.mkdir()
    fault = _run(another, None, budget=budget, reconsider=True)
    assert fault["code"].startswith("build:call:") and "objections" not in fault["behavior_revision"]
