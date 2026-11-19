"""Design experiments return checked Python observations to a fresh scoped decision."""

import copy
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


def _run(tmp_path, *choices, budget=1):
    _, summary = _past(tmp_path)
    folder = tmp_path / "retry"
    folder.mkdir()
    return project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, *choices), design_inquiry_budget=budget)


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
