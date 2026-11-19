"""Verify the boundary between the one archived parser decision and live inquiry."""

import hashlib
import json

import probe_objection_inquiry as probe
import pytest


def test_preparation_replays_actual_historical_wire_and_no_inference(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("offline preparation reached inference"))
    out = tmp_path / "prepare"
    assert probe.main(["--out", str(out)]) == 0
    result = json.loads((out / "probe.json").read_bytes())
    assert result["status"] == "prepared" and result["model_calls"] == 0
    assert result["request_sha256"] == "31f2b060a725d166bbaf8c4d7c6a367684d093570cc0672ebd79ee2d77683aeb"
    stored = json.loads((out / "historical.json").read_bytes())
    [replayed] = json.loads((out / "offline-prefix/calls.json").read_bytes())
    assert replayed["historical_replay"]["live"] is False
    assert all(replayed[k] == stored[k] for k in ("request", "records", "value", "identity"))
    assert result["historical"]["raw_content_sha256"] == hashlib.sha256(stored["records"]["records"][0]["content"].encode()).hexdigest()
    first = probe.earlier._question(json.loads((out / "first-live.request.json").read_bytes())["payload"])
    assert first["objection"]["origin"] == stored["identity"] and first["objection"]["selection"] == stored["value"]
    assert first["function"] == result["frame"] and first["standing"] == result["standing"]
    assert not list(out.rglob("call_*.json"))


def _script(monkeypatch, choose):
    served = probe.earlier._archive()["served"]
    monkeypatch.setattr(probe.campaign, "basis", lambda _: {"revision": "test", "model": served})
    monkeypatch.setattr(probe.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)

    def respond(_url, payload, _timeout):
        choice = choose(probe.earlier._question(payload))
        return {"message": {"content": json.dumps({"answer": choice})}, "done_reason": "stop", "prompt_eval_count": 4, "eval_count": 1}

    monkeypatch.setattr(probe.model, "_post", respond)


def test_scripted_experiment_observations_revision_and_actual_next_target(tmp_path, monkeypatch):
    visited = []

    def choose(prompt):
        visited.append(prompt.get("function", {}).get("name"))
        if len(visited) == 1:
            assert prompt["objection"]["selection"]["outcome"] == "redesign"
            return {"outcome": "experiment", "definition": 'def parse_span(text: str) -> int:\n    if text == "x":\n        raise ValueError("invalid")\n    return 7',
                    "calls": ['parse_span("ok")', 'parse_span("x")']}
        if len(visited) == 2:
            assert prompt["objection"]["selection"]["outcome"] == "redesign"
            rows = prompt["python_observations"]["observations"]
            assert [i["observation"]["status"] for i in rows] == ["returned", "raised"]
            return {"outcome": "replace", "behavior": {"kind": "delegate", "helper": "validate_format", "parameter": "text", "exception": "ValueError"}}
        return {"outcome": "abstain", "reason": "End this scripted continuation."}

    _script(monkeypatch, choose)
    result = probe.execute(tmp_path / "trial", "test")
    assert result["status"] == "completed" and result["model_calls"] == 3
    assert result["cost_by_live_call"] == [{"prompt_eval_count": 4, "eval_count": 1}] * 3
    assert visited == ["parse_span", "parse_span", "validate_format"]
    assert result["objection_decision"]["selection"]["outcome"] == "experiment"
    assert result["observed_value_error"] and result["observed_int"] and result["feedback_in_followup"]
    assert result["withdrawal"]["evidence_route"] == "python_demonstrated_return_and_raise"
    assert result["withdrawal"]["disposition"] == "changed_to_replacement"
    assert [r["selection"]["outcome"] for r in result["parser_decisions"]] == ["replace"]
    assert result["code"] == "project:behavior_revision_abstained" and not result["contract_ready"]


def test_scripted_uphold_preserves_replayed_redesign_and_zero_observations(tmp_path, monkeypatch):
    requests = []

    def choose(prompt):
        requests.append(prompt)
        if len(requests) == 1:
            return {"outcome": "uphold", "reason": "Keep the original redesign."}
        return {"outcome": "abstain", "reason": "End scripted redesign."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "uphold", "test")
    assert report["status"] == "completed" and report["model_calls"] == 2
    assert requests[1]["behavior_redesign"]["reason"] == report["historical"]["selection"]["reason"]
    assert report["objection_decision"]["selection"]["outcome"] == "uphold"
    assert report["withdrawal"]["disposition"] == "upheld_original"
    assert report["code"] == "project:translation_abstained"
    assert not report["inquiries"] and not report["observed_int"] and not report["observed_value_error"]


def test_scripted_role_only_reconsideration_has_an_independent_final_selection(tmp_path, monkeypatch):
    replies = iter(("reconsider", "replace", "abstain"))

    def choose(prompt):
        action = next(replies)
        if action == "reconsider":
            return {"outcome": action, "reason": "The command reports errors on stderr; the callable can raise."}
        if action == "replace":
            assert prompt["objection_review"]["selection"]["outcome"] == "reconsider" and "python_observations" not in prompt
            return {"outcome": action, "behavior": {"kind": "delegate", "helper": "validate_format", "parameter": "text", "exception": "ValueError"}}
        return {"outcome": action, "reason": "End the scripted check."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "roles", "test")
    assert report["model_calls"] == 3 and report["status"] == "completed"
    assert report["withdrawal"]["disposition"] == "changed_to_replacement"
    assert report["withdrawal"]["evidence_route"] == "role_facts_without_execution"
    assert not (report["observed_int"] or report["observed_value_error"] or report["inquiries"])


def test_refused_python_is_counted_separately_from_evidence_for_the_objection(tmp_path, monkeypatch):
    replies = iter(("experiment", "abstain"))

    def choose(prompt):
        if next(replies) == "experiment":
            return {"outcome": "experiment", "definition": 'def parse_span(text: str) -> int:\n    return text.count(":")', "calls": ['parse_span("1:3")']}
        assert prompt["python_observations"]["observations"][0]["observation"]["status"] == "refused"
        return {"outcome": "abstain", "reason": "Python returned no value."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "refused", "test")
    assert report["model_calls"] == 2 and report["status"] == "completed"
    assert report["withdrawal"]["evidence_route"] == "python_without_runtime_observation"
    assert report["withdrawal"]["disposition"] == "abstain" and not report["observed_value_error"]


def test_basis_mismatch_is_zero_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.helper, "_clean", lambda: False)
    monkeypatch.setattr(probe.campaign, "basis", lambda _: {"revision": "wrong"})
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("basis failure reached inference"))
    report = probe.execute(tmp_path / "wrong", "pinned")
    assert report["status"] == "instrument_error" and report["error"] == "objection_probe:live_basis_changed"
    assert report["model_calls"] == 0


def test_retry_starts_after_both_exact_replayed_refusals(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("replay used inference"))
    out = tmp_path / "retry"
    assert probe.main(["--retry-refusal", "--out", str(out)]) == 0
    result = json.loads((out / "probe.json").read_bytes())
    assert result["model_calls"] == 0 and result["baseline"]["withdrawal"]["final_scoped_choice"] == "redesign"
    held = json.loads((out / "historical-trial.json").read_bytes())
    _, second = json.loads((out / "offline-prefix/calls.json").read_bytes())
    assert second["identity"] == held["row"]["identity"] and second["request"] == held["row"]["request"]
    assert second["historical_replay"]["archive_sha256"] == probe.TRIAL_SHA
    wire = json.loads((out / "first-live.request.json").read_bytes())
    question = probe.earlier._question(wire["payload"])
    assert question["experiment_revision"]["definition_sha256"] == result["refused_definition_sha256"]
    assert [r["call"] for r in question["python_observations"]["observations"]] == ["parse_span('1:3')", "parse_span('3:1')"]
    assert not probe.local_calls.matches(second["value"], wire["payload"]["format"]["properties"]["answer"])
    assert result["retry_context"]["num_ctx"] == wire["payload"]["options"]["num_ctx"]
    assert not list(out.rglob("call_*.json"))


def test_scripted_retry_after_refusal_observes_two_paths_from_same_new_definition(tmp_path, monkeypatch):
    answers = iter(("experiment", "replace", "abstain"))

    def choose(prompt):
        action = next(answers)
        if action == "experiment":
            assert prompt["experiment_revision"]["exclusion"] == "definition"
            return {"outcome": action, "definition": 'def parse_span(text: str) -> int:\n    if not text:\n        raise ValueError("empty")\n    return 1',
                    "calls": ['parse_span("a")', 'parse_span("")']}
        if action == "replace":
            assert prompt["prior_python_observations"]["observations"][0]["observation"]["status"] == "refused"
            assert [r["observation"]["status"] for r in prompt["python_observations"]["observations"]] == ["returned", "raised"]
            return {"outcome": action, "behavior": {"kind": "delegate", "helper": "validate_format", "parameter": "text", "exception": "ValueError"}}
        return {"outcome": action, "reason": "End scripted continuation."}

    _script(monkeypatch, choose)
    result = probe.execute(tmp_path / "retry-live", "test", retry_refusal=True)
    assert result["status"] == "completed" and result["model_calls"] == 3
    assert result["retry"]["new_source_bytes"] < result["retry"]["prior_source_bytes"]
    assert result["retry"]["revised_calls"] != result["retry"]["prior_calls"]
    assert result["withdrawal"]["evidence_route"] == "python_demonstrated_return_and_raise"
    assert result["withdrawal"]["disposition"] == "changed_to_replacement" and result["later_calls"][0]["function"] == "validate_format"
    assert result["cost_by_live_call"] == [{"prompt_eval_count": 4, "eval_count": 1}] * 3


def test_model_can_skip_retry_and_maintain_original_redesign(tmp_path, monkeypatch):
    answers = iter(("redesign", "abstain"))

    def choose(_prompt):
        return {"outcome": next(answers), "reason": "End scripted continuation."}

    _script(monkeypatch, choose)
    result = probe.execute(tmp_path / "declined", "test", retry_refusal=True)
    assert result["status"] == "completed" and result["model_calls"] == 2
    assert result["withdrawal"] == {"initial": "redesign", "evidence_route": "no_new_runtime_observation",
                                    "final_scoped_choice": "redesign", "disposition": "redesign"}
    assert result["code"] == "project:translation_abstained"
