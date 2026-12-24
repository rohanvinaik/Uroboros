"""Archived inputs and scripted transport only. The observer and premise checks are real."""

import ast
import importlib.util
import json
from pathlib import Path

import pytest

from uroboros.harness import contract, model


@pytest.fixture
def probe():
    path = Path(__file__).with_name("probe_writer.py")
    spec = importlib.util.spec_from_file_location("matched_writer_probe", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read(path):
    return json.loads(path.read_text())


def never(*_args, **_options):
    pytest.fail("An offline probe called a live instrument")


def test_offline_replay_reconstructs_closed_payload_and_reobserves_both_witnesses(probe, tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "_environment", never)
    monkeypatch.setattr(model, "_post", never)
    folder = tmp_path / "replay"
    receipt = probe.execute(folder)
    assert receipt["status"] == "replayed" and receipt["model_calls_started"] == 0
    full = read(folder / "record/planned-request.json")
    short = read(folder / "compact/planned-request.json")
    assert full["options"] == short["options"] == probe.OPTIONS
    assert full["format"] == short["format"]
    assert [receipt["arms"][arm]["prompt_bytes"] for arm in probe.ARMS] == [90589, 6086]
    evidence = read(folder / "historical-check.json")
    shown = json.loads(full["messages"][0]["content"])["repair"]["witnesses"]
    checks = {r["call"]: r for r in evidence["checks"]}
    assert len(shown) == 2 and all(checks[row["call"]]["status"] == "contradicts" for row in shown)
    assert checks["field_lengths(text='')"]["status"] == "contradicts"
    with pytest.raises(FileExistsError):
        probe.execute(folder)


@pytest.mark.parametrize("first_outcome", ["truncated", "transport"])
def test_scripted_match_retains_raw_messages_and_fresh_witness_judgments(probe, tmp_path, monkeypatch, first_outcome):
    frozen = probe.inputs()
    head = probe._head()
    monkeypatch.setattr(probe, "_environment", lambda *_: {"head": head, "model": frozen["model"]})
    # Keep the fake generation from registering the live Ollama server for exit-time release.
    monkeypatch.setattr(model, "_used", set())
    status, statements = contract.json_from_ast(ast.parse("return [3, 1]").body)
    assert status == "ok"
    good_json = json.dumps({"holes": {"body": statements}})
    observed_requests = []

    def scripted(url, payload, _timeout):
        observed_requests.append(payload)
        assert url == frozen["wire"]["endpoint"] + "/api/chat"
        complete = len(observed_requests) == 2
        if not complete and first_outcome == "transport":
            raise model.TransportError("scripted timeout")
        return {"message": {"content": good_json if complete else "{"},
                "done": True, "done_reason": "stop" if complete else "length",
                "prompt_eval_count": 10, "eval_count": 5, "total_duration": 500000}

    monkeypatch.setattr(model, "_post", scripted)
    folder = tmp_path / "test"
    receipt = probe.execute(folder, expected_head=head)
    assert receipt["status"] == "completed" and receipt["model_calls_started"] == 2
    assert len(observed_requests) == 2
    original, compact = [receipt["arms"][arm] for arm in probe.ARMS]
    assert original["route"] == first_outcome and original["fill"] == "not_attempted"
    assert not original["parsed_reply"]
    assert original["done_reason"] == ("length" if first_outcome == "truncated" else None)
    assert compact["cost"]["prompt_tokens"]["sum"] == 10 and compact["cost"]["output_tokens"]["sum"] == 5
    assert original["cost"]["eval_ns"]["status"] == "unmeasured" and original["cost"]["eval_ns"]["sum"] is None
    assert compact["parsed_reply"] and compact["fill"] == "filled" and compact["route"] == "learning:contradicts"
    assert [row["status"] for row in compact["witnesses"]] == ["compatible", "contradicts"]
    assert all(row["status"] == "not_observed" for row in original["witnesses"])
    for i, arm in enumerate(probe.ARMS):
        actual = read(folder / arm / "wire/call_0000.json")
        assert actual["request"] == observed_requests[i] == read(folder / arm / "planned-request.json")
        if i == 0 and first_outcome == "transport":
            assert actual["status"] == "fault" and "raw_response" not in actual
            assert original["cost"]["prompt_tokens"]["status"] == "unmeasured"
        else:
            assert actual["raw_response"]["prompt_eval_count"] == 10
            assert actual["content"] == actual["raw_response"]["message"]["content"]
        score = read(folder / arm / "evaluation.json")
        assert score["admission"] == score["independent_delivery"] == "unmeasured"
    assert read(folder / "compact/writer-call.json")["reply"] == good_json


def test_drift_rejects_the_pair_before_any_generation(probe, tmp_path, monkeypatch):
    frozen = probe.inputs()
    head = probe._head()
    snapshots = iter([{"head": head, "model": frozen["model"]}, {"head": head, "model": {"digest": "replaced"}}])
    monkeypatch.setattr(probe, "_environment", lambda *_: next(snapshots))
    monkeypatch.setattr(model, "_post", never)
    folder = tmp_path / "drift"
    with pytest.raises(ValueError, match="writer_probe:environment_drift"):
        probe.execute(folder, expected_head=head)
    assert read(folder / "probe.json")["model_calls_started"] == 0


def test_exact_repeat_and_malformed_cell_cannot_acquire_new_observations(probe):
    frozen = probe.inputs()
    [previous] = frozen["repair"]["rejected"]
    repeated = probe.evaluate(frozen, previous, "")
    assert repeated["route"] == "bad_reply:repeated" and repeated["fill"] == "not_attempted"
    malformed = probe.evaluate(frozen, {"holes": {"body": ["not an AST"]}}, "")
    assert malformed["fill"] != "filled" and malformed["route"] == malformed["fill"]
    for result in (repeated, malformed):
        assert result["parsed_reply"] and all(row["status"] == "not_observed" for row in result["witnesses"])
