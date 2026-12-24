"""Protect the matched writer-decision boundary without inference."""

import hashlib
import json

import probe_writer_source_handoff as probe
import pytest

from tests.test_inquiry_candidate_line import whole_body
from uroboros.harness import (
    contract,
    inquiry_slots,
    learning,
    local_calls,
    writer_repair,
    writer_source,
)


def test_cycle_replay_varies_only_the_measured_source_grammar(tmp_path, monkeypatch):
    def no_live(*_args):
        pytest.fail("offline replay contacted a model")

    monkeypatch.setattr(probe.model, "chat", no_live)
    out = tmp_path / "cycle"
    report = probe.execute(out, "behavioral", representation="definition", prune_history=True)
    request = json.loads((out / "request.json").read_bytes())
    control = probe._member(probe._CYCLE, "campaign/request.json")
    assert report["model_calls"] == 0 and {**request, "format": control["format"]} == control
    assert {row["standing"] for row in report["source_choice"]["exclusions"]} == {"representation_refusal", "fresh_contradiction"}
    for archive in (probe._LIVE, probe._SECOND, probe._CYCLE):
        candidate = json.loads(probe._member(archive, "campaign/live.json")["row"]["reply"])
        assert local_calls.matches(candidate, control["format"]) and not local_calls.matches(candidate, request["format"])
        padded = {"definition": candidate["definition"] + "\n"}
        assert local_calls.matches(padded, control["format"]) and not local_calls.matches(padded, request["format"])
        assert local_calls.matches({"definition": candidate["definition"].replace("invalid escape", "invalid Escape", 1)}, request["format"])
    with pytest.raises(ValueError, match="cycle_requires_behavioral_definition"):
        probe.execute(tmp_path / "bad", "syntax", prune_history=True)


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
    assert result["evaluation"]["parsed_reply"] and not result["evaluation"]["typed_reply"]
    assert result["evaluation"]["source_checks"] == []
    assert all(witness["status"] == "not_observed" for witness in result["evaluation"]["witnesses"])


def test_counterfactual_has_no_live_definition_cell(tmp_path):
    with pytest.raises(ValueError, match="live_comparison_requires_original_source"):
        probe.execute(tmp_path / "unused", "literal", "a" * 40, representation="definition")
    assert not (tmp_path / "unused").exists()


def test_behavioral_followup_uses_actual_wire_checks_and_exact_repeat(tmp_path, monkeypatch):
    def no_model(*_args):
        pytest.fail("offline behavioral replay must not use the model")

    monkeypatch.setattr(probe.model, "chat", no_model)
    out = tmp_path / "behavioral"
    report = probe.execute(out, "behavioral", representation="definition")
    assert report["status"] == "replayed" and report["model_calls"] == 0
    request = json.loads((out / "request.json").read_text())
    control = probe._member(probe._SECOND, "campaign/request.json")
    assert probe._without_handoff(request) == probe._without_handoff(control)
    assert request["options"] == probe.writer.OPTIONS
    evidence = json.loads((out / report["behavioral_input"]).read_text())
    prior, repeated = evidence["prior"], evidence["exact_repeat"]
    assert prior["typed_reply"] and prior["route"] == "writer_source:contradicts"
    assert [(row["observed"]["returns"], row["expected"]) for row in prior["source_checks"]] == [
        ("[0, 1, 0, 0, 0]", "[3, 1]"), ("[0, 1, 0, 0]", "[3, 0]"),
    ]
    assert repeated["route"] == "writer_source:repeated"
    assert repeated["typed_reply_sha256"] == prior["typed_reply_sha256"]
    assert repeated["source_checks"] == []
    assert report["source_handoff"]["source"]["sha256"] == prior["definition_sha256"]
    assert report["source_handoff"]["witnesses"] == prior["source_checks"]
    assert not (out / "candidate-contract.json").exists()


def test_behavioral_followup_refuses_bad_wire_and_wrong_representation(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="behavioral_requires_definition"):
        probe.execute(tmp_path / "invalid", "behavioral", representation="ast")
    assert not (tmp_path / "invalid").exists()
    member = probe._member

    def changed(path, name):
        read = member(path, name)
        return {**read, "content": "changed"} if path == probe._SECOND and name == "campaign/wire/call_0000.json" else read

    monkeypatch.setattr(probe, "_member", changed)
    with pytest.raises(ValueError, match="behavioral_wire_changed"):
        probe.execute(tmp_path / "changed", "behavioral", representation="definition")


def test_behavioral_followup_refuses_stale_archived_witness(tmp_path, monkeypatch):
    member = probe._member

    def changed(path, name):
        read = member(path, name)
        if path == probe._SECOND and name == "campaign/live.json":
            read["row"]["source_repair"]["witnesses"][0]["expected"] = "[0]"
        return read

    monkeypatch.setattr(probe, "_member", changed)
    with pytest.raises(ValueError, match="behavioral_evidence_changed"):
        probe.execute(tmp_path / "changed", "behavioral", representation="definition")


def test_archived_second_definition_preserves_actual_witnesses(tmp_path, monkeypatch):
    archived = probe._RESULTS / "local4b-writer-second-definition-01" / "evidence.tar.gz"
    monkeypatch.setitem(probe._ARCHIVES, archived, "bc2bad15a57468dcc85fe87a9093a3f23cb3d0a6ca9765cfc8a51203cea5fc27")
    saved = probe._member(archived, "campaign/live.json")
    frozen = probe.writer.inputs()
    ordinary, source_row, _ = probe.replay(frozen, probe._source("syntax"), tmp_path / "replay")
    plan = probe._definition_request(frozen, ordinary)
    request = plan["request"]["payload"]
    assert request == probe._member(archived, "campaign/request.json")
    monkeypatch.setattr(probe.model, "chat", lambda *_: (saved["row"]["reply"], saved["row"]["telemetry"]))
    result = probe._observe(frozen, request, plan, source_row, "scripted")
    evaluated = result["evaluation"]
    assert result["row"]["source_repair"] == saved["row"]["source_repair"]
    assert evaluated["parsed_reply"] and evaluated["typed_reply"]
    assert evaluated["fill"] == "not_attempted" and evaluated["admission"] == "unmeasured"
    assert evaluated["source_checks"] == saved["row"]["source_repair"]["witnesses"]
    assert evaluated["typed_reply_sha256"] == hashlib.sha256(probe.repair.candidate_key(saved["row"]["source_repair"]["typed_reply"]).encode()).hexdigest()
    assert [(row["status"], row["observed"]["returns"], row["expected"]) for row in evaluated["witnesses"]] == [
        ("contradicts", "[0, 1, 0, 0, 0]", "[3, 1]"), ("contradicts", "[0, 1, 0, 0]", "[3, 0]"),
    ]
    probe.definition._handoff(tmp_path, frozen, result, None)
    assert not (tmp_path / "candidate-contract.json").exists()


@pytest.mark.parametrize(("definition_arm", "reason", "code"), [
    (False, "length", "truncated"),
    (True, "stop", "writer_source:unparseable"),
])
def test_malformed_replies_produce_no_typed_observations(tmp_path, monkeypatch, definition_arm, reason, code):
    frozen = probe.writer.inputs()
    ordinary, source_row, _ = probe.replay(frozen, probe._source("syntax"), tmp_path / "replay")
    plan = probe._definition_request(frozen, ordinary) if definition_arm else None
    request = plan["request"]["payload"] if plan else ordinary
    raw = "{" if definition_arm else probe._member(probe._FALLBACK, "campaign/live.json")["row"]["reply"]
    monkeypatch.setattr(probe.model, "chat", lambda *_: (raw, {"done_reason": reason}))
    result = probe._observe(frozen, request, plan, source_row, "scripted")["evaluation"]
    assert result["route"] == code
    assert not result["parsed_reply"] and result["fill"] == "not_attempted"
    assert all(witness["status"] == "not_observed" for witness in result["witnesses"])


def test_checked_source_uses_ordinary_fill_and_writes_only_a_handoff(tmp_path, monkeypatch):
    unit = whole_body()
    name = "clamp"
    monkeypatch.setattr(probe.writer, "TARGET", name)
    context = {"judgment": "code_wrong", "rejected": [], "witnesses": [
        {"call": "clamp(value=0, low=1, high=3)", "observed": {"returns": "3"}, "expected": "1"},
    ]}
    frozen = {"unit": unit, "repair": context, "memory": learning.empty(), "wire": {"timeout_seconds": 30}}
    profile = contract.MODELS[probe.writer.KEY]
    brief = writer_repair.project(context, {"body": "body"})
    ordinary = contract.call_payload(unit, name, profile, "ollama", context, writer_brief=brief)
    plan = writer_source.plan(unit, name, profile, "ollama", brief, ordinary)
    assert plan["code"] == "writer_source:ready"
    prefix = inquiry_slots.frame(unit, name)["preview"].splitlines()[0]
    response = {"definition": prefix + "\n    return min(max(value, low), high)"}
    monkeypatch.setattr(probe.model, "chat", lambda *_: (json.dumps(response), {"done_reason": "stop"}))
    result = probe._observe(frozen, plan["request"]["payload"], plan,
                            {"source_repair": {"code": "writer_source:syntax"}}, "scripted")
    evaluated = result["evaluation"]
    assert evaluated["route"] == evaluated["fill"] == "filled"
    assert evaluated["parsed_reply"] and evaluated["typed_reply"]
    assert evaluated["source_checks"][0]["verdict"] == "entailed"
    _, helper = probe.writer.instruments()
    helper.save(tmp_path / "live.json", result)
    probe.definition._handoff(tmp_path, frozen, result, helper)
    receipt = json.loads((tmp_path / "admission-handoff.json").read_text())
    assert receipt["status"] == "ready_for_line" and receipt["admission"] == "unmeasured"
