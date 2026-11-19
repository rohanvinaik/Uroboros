"""No-model tests of the archived source reply and the checked line handoff."""

import json

import probe_writer_definition as probe
import pytest
from test_probe_writer_source import REPLACEMENT

from uroboros.harness import contract, model


def test_replay_of_sealed_source_does_not_contact_model(tmp_path, monkeypatch):
    def forbidden(*_args):
        pytest.fail("Replay contacted a live service")

    monkeypatch.setattr(model, "chat", forbidden)
    monkeypatch.setattr(probe.writer, "_environment", forbidden)
    result = probe.execute(tmp_path / "out")
    assert result["status"] == "replayed" and result["model_calls"] == 0
    raw = json.loads((tmp_path / "out" / "historical-replay.json").read_text())
    assert raw["legacy"]["evaluation"]["route"] == "writer_source:envelope"
    assert raw["changed_annotation"]["evaluation"]["route"] == "writer_source:signature_envelope"
    assert "-> list:" in raw["changed_annotation"]["row"]["source_repair"]["expected_header"]
    assert raw["counterfactual_exact_header"]["evaluation"]["route"].startswith("writer_source:execution_policy:")


def test_scripted_usable_reply_prepares_original_contract_and_seed(tmp_path, monkeypatch):
    frozen = probe.writer.inputs()
    head = probe.writer._head()
    monkeypatch.setattr(probe.writer, "_environment", lambda *_: {"head": head, "model": frozen["model"]})
    monkeypatch.setattr(model, "_used", set())
    planned = probe._plan(frozen)

    def scripted(_url, payload, _timeout):
        assert payload == planned["request"]["payload"]
        body = "\n".join("    " + line if line else "" for line in REPLACEMENT.rstrip().splitlines())
        content = json.dumps({"definition": planned["header"][:-4] + body})
        return {"message": {"content": content}, "done": True, "done_reason": "stop",
                "prompt_eval_count": 10, "eval_count": 5}

    monkeypatch.setattr(model, "_post", scripted)
    root = tmp_path / "out"
    result = probe.execute(root, expected_head=head)
    assert result["status"] == "completed" and result["model_calls"] == 1 and result["route"] == "filled"
    handoff = json.loads((root / "admission-handoff.json").read_text())
    assert handoff["status"] == "ready_for_line" and handoff["independent_acceptance"] == "unmeasured"
    assert json.loads((root / "initial-learning.json").read_text()) == frozen["memory"]
    selected = json.loads((root / "candidate-contract.json").read_text())
    assert contract.contract_verdict(selected) == "ok"
    assert handoff["basis"] == contract.contract_digest(frozen["unit"])
    assert handoff["files"] == {name: probe.writer.digest((root / name).read_bytes()) for name in handoff["files"]}
