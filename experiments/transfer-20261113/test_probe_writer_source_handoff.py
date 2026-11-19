"""Protect the matched writer-decision boundary without inference."""

import json

import probe_writer_source_handoff as probe
import pytest


def test_definition_fallback_preserves_measured_evidence_and_observer(tmp_path, monkeypatch):
    frozen = probe.writer.inputs()
    previous = probe._source("syntax")
    ordinary, source_row, evidence = probe.replay(frozen, previous, tmp_path / "replay")
    assert ordinary == probe._member(probe._FALLBACK, "campaign/request.json")
    plan = probe._definition_request(frozen, ordinary)
    request = plan["request"]["payload"]
    content = json.loads(request["messages"][0]["content"])
    assert content["repair"]["source_repair"] == evidence
    assert request["options"] == ordinary["options"] == probe.writer.OPTIONS
    assert request["format"]["required"] == ["definition"]
    sent = []

    def echo(_endpoint, payload, _timeout, _api):
        sent.append(payload)
        return previous, {"done_reason": "stop"}

    monkeypatch.setattr(probe.model, "chat", echo)
    result = probe._observe(frozen, request, plan, source_row, "scripted")
    assert sent == [request]
    assert result["evaluation"]["route"] == "writer_source:execution_policy:inquiry:syntax_not_allowed:JoinedStr"
    assert all(witness["status"] == "not_observed" for witness in result["evaluation"]["witnesses"])


def test_counterfactual_has_no_live_definition_cell(tmp_path):
    with pytest.raises(ValueError, match="live_comparison_requires_original_source"):
        probe.execute(tmp_path / "unused", "literal", "a" * 40, representation="definition")
    assert not (tmp_path / "unused").exists()
