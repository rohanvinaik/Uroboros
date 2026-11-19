"""Scripted wiring and pointwise checks for the recorded parser conclusion."""

import copy
import json

import probe_parser_construction as probe
import pytest

from tests.test_project_hard_expressivity import _guarded_span

DECISION = {"outcome": "redesign", "reason": "Alternative declarations needed."}
IDENTITY = {"kind": "model", "model": "scripted", "call": "construction-test"}


def _script(monkeypatch, respond):
    frame, *_ = probe.prepare()
    monkeypatch.setattr(probe, "_basis", lambda: {"model": frame["model"], "revision": "test"})
    monkeypatch.setattr(probe.historical.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)
    monkeypatch.setattr(probe.model, "_post", respond)


def _answer(choice):
    return {"message": {"content": json.dumps({"answer": choice})}, "prompt_eval_count": 16, "eval_count": 7, "done_reason": "stop"}


def test_preparation_verifies_native_149_and_only_the_production_prompt_delta(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Unexpected inference"))
    assert probe.main(["--out", str(tmp_path / "run")]) == 0
    run = tmp_path / "run"
    original, derived = (json.loads((run / (key + ".request.json")).read_bytes()) for key in ("historical", "construction"))
    old, new = (probe.historical.earlier._question(r["payload"]) for r in (original, derived))
    prior = new.pop("prior_design_decision")
    assert prior["reply_sha256"] == probe.RAW_SHA and prior["origin"]["call"] == probe.CALL
    assert new.pop("typed_behavior")
    assert old.pop("experiment_revision") and old.pop("task") != new.pop("task") and old == new
    restored = {**derived, "payload": {**derived["payload"], "messages": original["payload"]["messages"]}}
    assert restored == original and derived["payload"]["options"]["num_ctx"] == 16384
    assert "cases" not in new and "expected" not in new
    f, historical, _, _ = probe.prepare()
    record, = historical["records"]["records"]
    native = probe.scoped._ask(f, derived["payload"], lambda *_: (record["content"], record["telemetry"]))
    assert native["value"] == historical["value"]


def test_zero_call_on_tampered_historical_provenance(monkeypatch):
    load = probe.historical._archive_members
    def tampered(*args):
        records = load(*args)
        records[0][3]["identity"]["call"] = "invented"
        return records
    monkeypatch.setattr(probe.historical, "_archive_members", tampered)
    with pytest.raises(ValueError, match="historical_selection_changed"):
        probe.prepare()


def test_scoring_requires_checked_self_contained_behavior_and_exact_types():
    frame, *_ = probe.prepare()
    def score(behavior):
        return probe.assess(frame, {"outcome": "admitted", "value": {"outcome": "replace", "behavior": behavior}, "identity": IDENTITY})
    good = score(_guarded_span())
    assert good["readability"] == "readable" and good["counts"] == {"passed": 40, "failed": 0, "unobserved": 0}
    assert [r["observation"]["type"] for r in good["cases"]].count("int") == 15
    wrong = score({"kind": "prose", "text": "Return text."})
    assert wrong["readability"] == "readable" and wrong["counts"]["failed"] == 40
    assert all(r["observation"]["type"] == "str" for r in wrong["cases"])
    refused = score({"kind": "prose", "text": "Return typed result: integer(text)\nthird line"})
    assert refused["readability"] == "reader_refused" and refused["case_status"] == "unmeasured"
    ill_typed = score({"kind": "delegate", "helper": "check_order", "parameter": "text", "exception": "ValueError"})
    assert ill_typed["readability"] == "compiler_refused" and ill_typed["case_status"] == "unmeasured"
    dependent = score({"kind": "prose", "text": "Return parse_positions(text)."})
    assert dependent["readability"] == "readable" and dependent["case_status"] == "unresolved_dependencies"
    assert dependent["dependencies"] == ["parse_positions"] and "cases" not in dependent


def test_one_native_generation_and_inference_free_recovery(tmp_path, monkeypatch):
    seen = []
    def respond(_endpoint, payload, _timeout):
        seen.append(payload)
        return _answer(DECISION)
    _script(monkeypatch, respond)
    run = tmp_path / "live"
    result = probe.execute(run, "test")
    assert result["status"] == "completed", result.get("error")
    assert result["model_calls"] == len(seen) == 1
    assert result["assessment"] == {"disposition": "redesign", "choice": DECISION, "case_status": "unmeasured", "readability": "unmeasured"}
    assert result["identity"] != result["original_identity"] and result["identity"]["call"].startswith(probe.OPERATION + ":")
    assert result["cost"] == {"prompt_eval_count": 16, "eval_count": 7}
    assert result["delivery"] == "unmeasured" and result["project_review"] == "unmeasured"
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    report = copy.deepcopy(result)
    report["status"] = "running"
    report.pop("assessment")
    probe.campaign.save(run / "probe.json", report)
    assert probe.execute(run, resume=True) == result
    changed = json.loads((run / "selection.json").read_bytes())
    changed["identity"]["call"] = probe.OPERATION + ":forged"
    probe.campaign.save(run / "selection.json", changed)
    failed = probe.execute(run, resume=True)
    assert failed["status"] == "instrument_error" and failed["error"] == "construction_probe:identity_unattested"
    assert "assessment" not in failed


def test_transport_fault_and_interrupted_wire_never_supply_a_model_judgment(tmp_path, monkeypatch):
    def fault(*_):
        raise probe.model.TransportError("simulated timeout")
    _script(monkeypatch, fault)
    folder = tmp_path / "fault"
    failed = probe.execute(folder, "test")
    assert failed["status"] == "incomplete_transport" and failed["model_calls"] == 1
    assert "assessment" not in failed and failed["cost"] == {"prompt_eval_count": None, "eval_count": None}
    w = folder / "wire/call_0000.json"
    row = json.loads(w.read_bytes())
    probe.campaign.save(w, {**row, "status": "started"})
    result = probe.execute(folder, resume=True)
    assert result["status"] == "incomplete_capture" and result["model_calls"] == 1


def test_resume_rejects_missing_request_and_live_preflight_rejects_dirty_tree(tmp_path, monkeypatch):
    _script(monkeypatch, lambda *_: pytest.fail("Unexpected inference"))
    monkeypatch.setattr(probe.historical.helper, "_clean", lambda: False)
    folder = tmp_path / "dirty"
    result = probe.execute(folder, "test")
    assert result["status"] == "instrument_error" and result["model_calls"] == 0
    assert result["error"] == "construction_probe:live_basis_changed"
    result = probe.execute(folder, resume=True)
    assert result["error"] == "construction_probe:no_captured_run"


def test_recovery_distinguishes_true_on_the_native_wire_from_selected_integer_one(tmp_path, monkeypatch):
    choice: dict = {"outcome": "replace", "behavior": {"kind": "tree", "root": {"kind": "integer", "value": 1}}}
    _script(monkeypatch, lambda *_: _answer(choice))
    monkeypatch.setattr(probe, "assess", lambda *_: {"case_status": "scripted"})
    run = tmp_path / "typed"
    report = probe.execute(run, "test")
    assert report["status"] == "completed"
    changed = copy.deepcopy(choice)
    changed["behavior"]["root"]["value"] = True
    wire_path = run / "wire/call_0000.json"
    wire = json.loads(wire_path.read_bytes())
    wire["raw_response"]["message"]["content"] = wire["content"] = json.dumps({"answer": changed})
    probe.campaign.save(wire_path, wire)
    selection_path = run / "selection.json"
    selection = json.loads(selection_path.read_bytes())
    selection["records"]["records"][0]["content"] = wire["content"]
    probe.campaign.save(selection_path, selection)
    report["selection_sha256"] = probe.campaign.digest(selection_path)
    probe.campaign.save(run / "probe.json", report)
    refused = probe.execute(run, resume=True)
    assert refused["status"] == "instrument_error" and refused["error"] == "construction_probe:admitted_value_changed"
    assert "assessment" not in refused
