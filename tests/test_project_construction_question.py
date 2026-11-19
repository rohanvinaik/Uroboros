"""Exercise the decision after a scoped experiment through ordinary project translation."""

import hashlib
import json

import pytest

from tests.test_build import AGREE
from tests.test_project_behavior_inquiry import (
    EXPERIMENT,
    STOP,
    UNSUPPORTED,
    _prompt,
    _run,
)
from tests.test_project_behavior_repair import PUBLIC
from uroboros.harness import local_calls, model

REDESIGN = {"outcome": "redesign", "reason": "The expression I considered does not handle all the stated cases."}
REPLACE = {"outcome": "replace", "behavior": {"kind": "prose", "text": "Return character_count(label)."}}


def _constructions(result):
    return [row for row in result["calls"] if row.get("request") and "prior_design_decision" in _prompt(row)]


def test_post_experiment_redesign_can_become_a_scoped_replacement_with_independent_review(tmp_path):
    result = _run(tmp_path, EXPERIMENT, REDESIGN, REPLACE, AGREE, AGREE, AGREE, reconsider=True)
    assert result["code"] == "project:ready", result["residuals"]
    _, experiment, prior, construction, review, *confirmations = result["calls"]
    assert _constructions(result) == [construction]
    assert prior["function"] == construction["function"] == "total"
    assert construction["operation"] == "project_behavior_construction"
    assert construction["request"]["payload"]["format"] == prior["request"]["payload"]["format"]
    question = _prompt(construction)
    original = _prompt(prior)
    assert question["prior_design_decision"] == {
        "origin": prior["identity"], "selection": REDESIGN,
        "reply_sha256": hashlib.sha256(prior["records"]["records"][0]["content"].encode()).hexdigest(),
    }
    assert question["task"] != original["task"] and question["typed_behavior"]
    assert {k: question[k] for k in original if k != "task"} == {k: v for k, v in original.items() if k != "task"}
    assert question["python_observations"]["origin"] == experiment["identity"]
    assert [row["observation"]["status"] for row in question["python_observations"]["observations"]] == ["returned", "raised"]
    assert review["operation"] == "project_translation_review" and review["value"] == AGREE
    assert [row["operation"] for row in confirmations] == ["build_confirm", "build_confirm"]
    assert len({row["identity"]["call"] for row in result["calls"]}) == len(result["calls"])
    assert next(row for row in _prompt(review)["rendered_functions"] if row["name"] == "total")["prose"] == REPLACE["behavior"]["text"]


def test_renewed_redesign_goes_to_the_project_once_with_its_actual_author(tmp_path):
    renewed = {"outcome": "redesign", "reason": "A different module interface is required."}
    result = _run(tmp_path, EXPERIMENT, REDESIGN, renewed, STOP, reconsider=True)
    [construction] = _constructions(result)
    assert result["code"] == "project:translation_abstained"
    full = result["calls"][-1]
    assert full["operation"] == "project_translation"
    handoff = _prompt(full)["behavior_redesign"]
    assert handoff["reason"] == renewed["reason"] and handoff["requested_by"] == construction["identity"]


def test_refused_experiment_reaches_construction_with_only_its_actual_observations(tmp_path):
    result = _run(tmp_path, UNSUPPORTED, REDESIGN, STOP, reconsider=True)
    [construction] = _constructions(result)
    assert result["code"] == "project:behavior_revision_abstained" and not result["confirmations"]
    [experiment] = result["behavior_revision"]["inquiries"]
    observed = _prompt(construction)["python_observations"]
    assert observed["origin"] == experiment["origin"] and observed["definition"] == UNSUPPORTED["definition"]
    assert observed["observations"] == [{"call": r["call"], "observation": r["observation"]} for r in experiment["observations"]]
    assert all(r["observation"] == {"status": "refused", "code": "inquiry:syntax_not_allowed:Try"} for r in observed["observations"])


def test_construction_after_a_declined_experiment_retry_offers_only_design_choices(tmp_path):
    result = _run(tmp_path, UNSUPPORTED, REDESIGN, STOP, reconsider=True, budget=2)
    [construction] = _constructions(result)
    prior = result["calls"][-2]
    assert prior["value"] == REDESIGN and _prompt(prior)["experiment_revision"]["exclusion"] == "definition"
    assert local_calls.matches({"answer": EXPERIMENT}, prior["request"]["payload"]["format"])
    question, form = _prompt(construction), construction["request"]["payload"]["format"]
    assert "experiment_revision" not in question
    assert question["python_observations"] == _prompt(prior)["python_observations"]
    assert local_calls.matches({"answer": REPLACE}, form) and local_calls.matches({"answer": STOP}, form)
    assert not local_calls.matches({"answer": EXPERIMENT}, form)
    assert result["code"] == "project:behavior_revision_abstained"


@pytest.mark.parametrize("failure", ["transport", "reused_identity"])
def test_construction_failure_preserves_the_prior_model_judgment(tmp_path, monkeypatch, failure):
    ask = local_calls.ask

    def broken(_endpoint, _payload, _timeout, _api):
        raise model.TransportError("scripted transport failure")

    def at_construction(key, prompt, form, operation, *, chat=None):
        if operation != "project_behavior_construction":
            return ask(key, prompt, form, operation, chat=chat)
        if failure == "transport":
            return ask(key, prompt, form, operation, chat=broken)
        reply = ask(key, prompt, form, operation, chat=chat)
        reply["identity"] = json.loads(prompt)["prior_design_decision"]["origin"]
        return reply

    monkeypatch.setattr(local_calls, "ask", at_construction)
    result = _run(tmp_path, EXPERIMENT, REDESIGN, REPLACE, reconsider=True)
    [construction] = _constructions(result)
    previous = _prompt(construction)["prior_design_decision"]
    assert result["behavior_revision"]["construction"] == {"function": "total", "prior_design_decision": previous}
    assert previous["selection"] == REDESIGN and not result["confirmations"]
    if failure == "transport":
        assert result["code"] == "build:call:failed"
        assert construction["records"]["records"][0]["admission"] == "transport_error"
    else:
        assert result["code"] == "project:behavior_revision_reused_identity"


@pytest.mark.parametrize(("answers", "budget", "reconsider", "terminal"), [
    ([EXPERIMENT, STOP], 1, True, "project:behavior_revision_abstained"),
    ([EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE], 1, True, "project:ready"),
    ([REDESIGN, {"outcome": "uphold", "reason": "The objection still stands."}, STOP], 1, True, "project:translation_abstained"),
    ([EXPERIMENT, REDESIGN, STOP], 1, False, "project:translation_abstained"),
    ([REDESIGN, STOP], 0, True, "project:translation_abstained"),
])
def test_other_decisions_keep_their_routes(tmp_path, answers, budget, reconsider, terminal):
    result = _run(tmp_path, *answers, budget=budget, reconsider=reconsider)
    assert result["code"] == terminal and not _constructions(result)
