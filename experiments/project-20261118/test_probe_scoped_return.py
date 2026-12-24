"""The held parse_span decision, its single-field treatment and its live-seat recorder."""

import copy
import json

import probe_scoped_return as probe


def test_archived_question_and_reply_preserve_every_other_wire_byte(tmp_path):
    frozen = probe.prepare()
    old, new = [frozen["payloads"][arm] for arm in probe.ARMS]
    assert old["format"] == new["format"]
    assert old["options"] == new["options"] == {"temperature": 0, "num_ctx": 16384, "num_predict": 2048}
    restored = copy.deepcopy(new)
    message = json.loads(restored["messages"][0]["content"])
    assert message["grammar"].pop("return_on_success") == frozen["cue"]
    restored["messages"][0]["content"] = json.dumps(message, ensure_ascii=False)
    assert restored == old
    assert probe.execute(tmp_path / "offline")["historical"] == frozen["historical"]
    assert not list((tmp_path / "offline").rglob("call_*.json"))


def test_matched_instrument_uses_real_parser_and_compiler_with_scripted_transport(tmp_path, monkeypatch):
    frozen = probe.prepare()
    monkeypatch.setattr(probe, "_basis", lambda: {"revision": "fixture", "model": frozen["model"]})
    monkeypatch.setattr(probe.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)
    delegate = {"outcome": "replace", "behavior": {"kind": "delegate", "helper": "validate_format",
                                                   "parameter": "text", "exception": "ValueError"}}
    choices = iter((frozen["historical"], delegate))
    monkeypatch.setattr(probe.model, "_post", lambda *_: {"message": {"content": json.dumps({"answer": next(choices)})},
                                                          "eval_count": 11, "done_reason": "stop"})
    out = tmp_path / "pair"
    result = probe.execute(out, "fixture")
    assert result["status"] == "completed" and result["model_calls"] == 2
    first, second = [result["arms"][arm] for arm in probe.ARMS]
    assert first["disposition"] == "redesign" and second["choice"] == delegate
    assert second["readable"] and second["residuals"] == [] and second["reading"]
    assert first["identity"] != second["identity"] and result["delivery"] == "unmeasured"
    for arm in probe.ARMS:
        wire = json.loads((out / arm / "call_0000.json").read_bytes())
        assert wire["request"] == frozen["payloads"][arm] and wire["status"] == "returned"
    impossible = {**delegate, "behavior": {**delegate["behavior"], "exception": "KeyError"}}
    selected = probe._ask(frozen, frozen["payloads"][probe.ARMS[1]], lambda *_: (json.dumps({"answer": impossible}), {}))
    assert probe._result(frozen, selected)["disposition"].startswith("seat:")


def test_observed_transport_fault_keeps_both_raw_arms(tmp_path, monkeypatch):
    frozen = probe.prepare()
    monkeypatch.setattr(probe, "_basis", lambda: {"revision": "fixture", "model": frozen["model"]})
    monkeypatch.setattr(probe.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)
    replies = iter((None, {"message": {"content": json.dumps({"answer": {"outcome": "abstain", "reason": "Uncertain."}})}}))
    monkeypatch.setattr(probe.model, "_post", lambda *_: next(replies))
    out = tmp_path / "pair"
    result = probe.execute(out, "fixture")
    assert result["status"] == "incomplete_transport" and result["model_calls"] == 2
    assert result["arms"]["original"]["disposition"] == "transport_fault"
    assert result["arms"]["return_on_success"]["disposition"] == "abstain"
    assert json.loads((out / "original/call_0000.json").read_bytes())["raw_response"] is None


def test_guarded_replacement_is_measured_at_compilation_even_if_schema_accepts_it():
    frozen = probe.prepare()
    payload = frozen["payloads"]["return_on_success"]
    condition = [{"kind": "parameter", "name": "text"}, {"kind": "length"}, {"kind": "integer", "value": 0},
                 {"kind": "compare", "operator": "=="}]
    for steps, readable in ((condition, True), (condition[-1:], False)):
        value = {"outcome": "replace", "behavior": {"kind": "guarded", "condition": steps,
                                                     "exception": "ValueError", "steps": [{"kind": "integer", "value": 1}]}}
        selected = probe._ask(frozen, payload, lambda *_, answer=value: (json.dumps({"answer": answer}), {}))
        checked = probe._result(frozen, selected)
        assert checked["disposition"] == "replace" and checked["readable"] is readable
        assert bool(checked["residuals"]) is not readable
