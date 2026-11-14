"""No-model worker-entry tests for the transfer experiment's explicit temperature."""

import copy
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from uroboros.harness import daemon, local_calls, model, run
from uroboros.harness.cassette import find_cassette


@pytest.fixture
def runner():
    path = Path(__file__).with_name("run_transfer.py")
    spec = importlib.util.spec_from_file_location("temperature_transfer_runner", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def ordinary_temperature():
    return model.request_payload("ollama", "unused", [], None, {"temperature": 0.1}, None, "")[0]["options"]["temperature"]


def confirmation_input(runner, tmp_path):
    source = tmp_path / "input.json"
    runner.save(source, {"task": "list_length", "brief": "Return the number of input elements.",
                         "contract": runner.read(runner.PACKAGE / "fixtures/contracts/list_length.json")})
    return source


@pytest.mark.parametrize("api", ["ollama", "openai"])
@pytest.mark.parametrize("worker", ["_cli", "_confirm"])
def test_worker_entry_capture_matches_final_transport_and_restores(runner, tmp_path, monkeypatch, api, worker):
    profile = copy.deepcopy(runner.contract.MODELS[runner.MODEL])
    profile.update(api=api)
    profile["options"]["temperature"] = 0.7
    monkeypatch.setitem(runner.contract.MODELS, runner.MODEL, profile)
    monkeypatch.setattr(sys, "argv", list(sys.argv))
    sent = []

    def post(url, request, timeout):
        sent.append(copy.deepcopy(request))
        value = {"answer": {"decision": "confirm", "reason": "Synthetic transport test only."}} if worker == "_confirm" else {"answers": {"value": "ok"}}
        content = json.dumps(value)
        return {"message": {"content": content}} if api == "ollama" else {"choices": [{"message": {"content": content}}]}

    def cli(path, run_name):
        seat = daemon._seat(find_cassette("daemon-judge"), profile)
        assert seat.options["temperature"] == 0.1
        form = {"type": "object", "properties": {"value": {"enum": ["ok"]}}, "required": ["value"], "additionalProperties": False}
        outcome = run.invoke(seat, {"record": "synthetic judgment"}, {"answers": form})
        assert outcome.status == "admitted"

    monkeypatch.setattr(model, "_post", post)
    monkeypatch.setattr(model, "_note_used", lambda *args: None)
    monkeypatch.setattr(runner.runpy, "run_path", cli)
    wire = tmp_path / "wire"
    args = [worker, "--wire-dir", str(wire)]
    if worker == "_confirm":
        args += ["--input", str(confirmation_input(runner, tmp_path)), "--out", str(tmp_path / "confirmed")]
    else:
        args += ["--", "--model", runner.MODEL, "project", "synthetic-input"]
    assert runner.main(args) == 0
    assert len(sent) == 1
    record = runner.read(wire / "call_0000.json")
    assert record["request"] == sent[0]
    assert record["api"] == api
    assert record["status"] == "returned"
    assert runner.wire_metrics(wire)["temperature_violations"] == []
    assert runner.wire_metrics(wire)["records"][0]["temperature"] == runner.TEMPERATURE == 0
    assert ordinary_temperature() == 0.1
    assert profile["options"]["temperature"] == 0.7


def test_cli_policy_mismatch_has_named_receipt_no_post_and_no_retry(runner, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(sys, "argv", list(sys.argv))
    monkeypatch.setattr(model, "_post", lambda *args: pytest.fail("mismatch posted"))

    def cli(path, run_name):
        model.chat("http://unused", {"options": {"temperature": 0.1}}, 1, "ollama")

    monkeypatch.setattr(runner.runpy, "run_path", cli)
    wire = tmp_path / "wire"
    assert runner.main(["_cli", "--wire-dir", str(wire), "--", "project", "synthetic"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "refused"
    assert result["code"] == "model:temperature_policy_mismatch"
    assert runner.read(wire / "capture.json")["calls_started"] == 1
    record = runner.read(wire / "call_0000.json")
    assert record["status"] == "fault"
    assert record["request"]["options"]["temperature"] == 0.1
    assert "raw_response" not in record
    assert runner.wire_metrics(wire)["temperature_violations"] == [str(wire / "call_0000.json")]
    assert ordinary_temperature() == 0.1


def test_confirmation_policy_mismatch_keeps_named_refusal_no_post(runner, tmp_path, monkeypatch):
    monkeypatch.setattr(model, "_post", lambda *args: pytest.fail("mismatch posted"))

    def ask(*args, **kwargs):
        return model.chat("http://unused", {"options": {"temperature": 0.1}}, 1, "ollama")

    monkeypatch.setattr(local_calls, "ask", ask)
    wire, out = tmp_path / "wire", tmp_path / "confirmation"
    assert runner.main(["_confirm", "--input", str(confirmation_input(runner, tmp_path)),
                        "--out", str(out), "--wire-dir", str(wire)]) == 1
    result = runner.read(out / "confirmation.json")
    assert result["status"] == "refused"
    assert result["code"] == result["call"]["code"] == "model:temperature_policy_mismatch"
    assert result["call"]["outcome"] == "refused"
    assert runner.read(wire / "capture.json")["calls_started"] == 1
    assert not (out / "confirmed.contract.json").exists()
    assert ordinary_temperature() == 0.1


def test_invalid_declared_policy_refuses_worker_before_execution(runner, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner, "TEMPERATURE", True)
    monkeypatch.setattr(runner.runpy, "run_path", lambda *args, **kwargs: pytest.fail("invalid policy ran worker"))
    wire = tmp_path / "wire"
    assert runner.main(["_cli", "--wire-dir", str(wire), "--", "project", "synthetic"]) == 2
    assert json.loads(capsys.readouterr().out)["code"] == "model:temperature_policy_invalid"
    assert runner.read(wire / "capture.json")["calls_started"] == 0
    assert ordinary_temperature() == 0.1


def test_seed_worker_does_not_activate_override(runner, tmp_path, monkeypatch):
    source = tmp_path / "input.json"
    runner.save(source, {"frozen": {}, "donor_project": "unused", "task": "unused", "points": []})
    seen = []

    def seed(*args):
        seen.append(ordinary_temperature())
        return {"status": "empty", "memory": {"rules": []}}

    monkeypatch.setattr(runner, "seed", seed)
    wire = tmp_path / "wire"
    assert runner.main(["_seed", "--input", str(source), "--out", str(tmp_path / "seed"), "--wire-dir", str(wire)]) == 0
    assert seen == [0.1]
    assert runner.read(wire / "capture.json")["calls_started"] == 0


def test_plan_declares_policy_and_retains_actual_wire_violation_detection(runner, tmp_path):
    planned = runner.plan(runner.PACKAGE / "fixtures/manifest.json", "a" * 40)
    assert planned["temperature"] == runner.TEMPERATURE == 0
    assert planned["temperature_policy"] == {"scope": ["_cli", "_confirm"], "boundary": "model.request_payload",
                                              "precedence": "after cassette/profile merge"}
    for index, value in enumerate([0, 0.0, 0.1, None, False]):
        runner.save(tmp_path / f"call_{index:04d}.json", {"api": "openai", "request": {"temperature": value}})
    assert runner.wire_metrics(tmp_path)["temperature_violations"] == [str(tmp_path / f"call_{index:04d}.json") for index in (2, 3, 4)]
