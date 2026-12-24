"""Check the parser instrument against sealed inputs, scripted choices, and real Python."""

import json

import probe_design_inquiry as probe
import pytest


def test_prepare_exact_decision_without_any_generation(tmp_path, monkeypatch):
    def no_model(*_args):
        pytest.fail("preparation sent a model request")

    monkeypatch.setattr(probe.model, "chat", no_model)
    out = tmp_path / "prepare"
    assert probe.main(["--out", str(out)]) == 0
    result = json.loads((out / "probe.json").read_bytes())
    assert (result["status"], result["model_calls"]) == ("prepared", 0)
    assert not list(out.rglob("call_*.json"))
    history = json.loads((out / "prefix.json").read_bytes())
    assert [item["code"] for item in history] == ["layout:module_count", "project:semantic_residual"]
    old = json.loads((out / "historical.json").read_bytes())
    augmented, control = [json.loads((out / (arm + ".request.json")).read_bytes())["payload"] for arm in probe.ARMS]
    assert old["value"]["outcome"] == "redesign"
    assert augmented["options"] == control["options"] == old["request"]["payload"]["options"]
    assert augmented["options"]["temperature"] == 0
    prompt = probe._question(augmented)
    assert prompt.pop("python_experiment")["header"] == "def parse_span(text: str) -> int:"
    assert prompt == probe._question(control)
    assert prompt["residuals"][0]["code"] == "project:behavior_call_arity"
    assert not any(key.startswith("expected") for key in prompt)
    with pytest.raises(FileExistsError):
        probe.execute(out)


def _setup_transport(monkeypatch, dispatch):
    served = probe._archive()["served"]
    monkeypatch.setattr(probe, "_basis", lambda: {"revision": "scripted-test", "model": served})
    monkeypatch.setattr(probe.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)

    def reply(_url, payload, _timeout):
        answer = dispatch(probe._question(payload))
        return {"message": {"content": json.dumps({"answer": answer})}, "done": True, "done_reason": "stop",
                "prompt_eval_count": 9, "eval_count": 3}

    monkeypatch.setattr(probe.model, "_post", reply)


def test_scripted_model_experiment_reenters_and_next_helper_is_live(tmp_path, monkeypatch):
    trial = {"outcome": "experiment", "definition": 'def parse_span(text: str) -> int:\n    if text == "bad":\n        raise ValueError("bad")\n    return 4',
             "calls": ['parse_span("ok")', 'parse_span("bad")']}
    stop = {"outcome": "abstain", "reason": "Stop this scripted measurement."}
    visited = []

    def choose(prompt):
        visited.append(prompt["function"]["name"])
        if visited == ["parse_span"]:
            return trial
        if visited == ["parse_span", "parse_span"]:
            facts = prompt["python_observations"]["observations"]
            assert facts[0]["observation"]["value"] == {"type": "int", "value": "4"}
            assert facts[1]["observation"]["exception"]["type"] == "ValueError"
            return {"outcome": "replace", "behavior": {"kind": "delegate", "helper": "validate_format",
                                                       "parameter": "text", "exception": "ValueError"}}
        return stop

    _setup_transport(monkeypatch, choose)
    out = tmp_path / "live-shaped"
    report = probe.execute(out, "scripted-test", with_baseline=True)
    assert report["status"] == "completed" and report["model_calls"] == 4
    assert visited == ["parse_span", "parse_span", "validate_format", "parse_span"]
    arm = report["arms"]["inquiry"]
    assert arm["observed_int"] and arm["observed_value_error"] and arm["feedback_in_followup"]
    assert arm["code"] == "project:behavior_revision_abstained" and not arm["contract_ready"]
    assert arm["parser_decisions"][1]["selection"]["behavior"]["kind"] == "delegate"
    assert arm["later_calls"][0]["function"] == "validate_format"
    control = report["arms"]["decision_only"]
    assert control["parser_decisions"][0]["selection"] == stop
    assert not control["inquiries"] and not control["feedback_in_followup"]
    for label in probe.ARMS:
        saved = json.loads((out / (label + ".request.json")).read_bytes())
        actual = json.loads((out / (label + "-wire/call_0000.json")).read_bytes())
        assert actual["request"] == saved["payload"]


def test_scripted_unsupported_method_stays_unobserved(tmp_path, monkeypatch):
    def choose(prompt):
        if "python_experiment" in prompt:
            return {"outcome": "experiment", "definition": 'def parse_span(text: str) -> int:\n    return text.count(":")',
                    "calls": ['parse_span("1:3")']}
        assert prompt["python_observations"]["observations"][0]["observation"]["status"] == "refused"
        return {"outcome": "abstain", "reason": "No interpreter value was returned."}

    _setup_transport(monkeypatch, choose)
    report = probe.execute(tmp_path / "refusal", "scripted-test")
    assert report["status"] == "completed" and report["model_calls"] == 2
    arm = report["arms"]["inquiry"]
    assert arm["feedback_in_followup"] and not (arm["observed_int"] or arm["observed_value_error"])
    assert arm["inquiries"][0]["observations"][0]["observation"]["code"] == "inquiry:call_not_allowed"


def test_model_basis_change_refuses_without_sending(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe, "_basis", lambda: {"revision": "wrong", "model": {}})
    report = probe.execute(tmp_path / "wrong", "pinned")
    assert report["status"] == "instrument_error" and report["error"] == "design_probe:basis_changed"
    assert report["model_calls"] == 0
