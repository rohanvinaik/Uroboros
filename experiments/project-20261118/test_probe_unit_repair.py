"""Offline falsifiers for the sealed authority, first-call comparison and inquiry measurement."""

import copy
import json
import tarfile

import probe_unit_repair as probe
import pytest


def test_offline_preparation_preserves_sealed_unit_and_old_authority(tmp_path):
    out = tmp_path / "evidence"
    assert probe.main(["--out", str(out)]) == 0
    receipt = json.loads((out / "frozen.json").read_bytes())
    assert probe.campaign.digest(out / "contract.json") == receipt["contract_sha256"] == probe.UNIT
    assert set(receipt["authority"]) == {"charge", "charge_impl"}
    assert all(row["author"]["call"] != row["confirmer"]["call"] for row in receipt["authority"].values())
    assert receipt["line_options"]["ceiling"] == receipt["line_options"]["learning_budget"] == receipt["line_options"]["inquiry_budget"] == 2
    assert json.loads((out / "probe.json").read_bytes())["model_calls"] == 0
    with pytest.raises(FileExistsError):
        probe.execute(out)


@pytest.mark.parametrize("defect", ["missing", "changed", "other_confirmer", "missing_confirmer"])
def test_missing_or_stale_authority_refuses_before_model(defect, tmp_path):
    probe.prepare(tmp_path)
    unit = json.loads((tmp_path / "contract.json").read_bytes())
    with tarfile.open(probe.ARCHIVE) as archive:
        confirmations = json.load(archive.extractfile("campaign/" + probe.DESIGN + "confirmations.json"))
    if defect == "missing":
        confirmations.pop()
    elif defect == "changed":
        unit["body"][0]["premises"]["relations"][0]["holds"] = "result == len(text)"
    elif defect == "missing_confirmer":
        del unit["body"][0]["premises"]["confirmation"]["confirmer"]
    else:
        confirmations[0]["identity"] = confirmations[1]["identity"]
    with pytest.raises(ValueError, match="unit_probe:"):
        probe._authority(unit, confirmations)


def test_compare_original_writer_even_when_retry_matches_and_missing_is_unobserved(tmp_path):
    _, prior = probe.prepare(tmp_path)
    first = prior[0]
    original = {"callers": [{"module": "uroboros.harness.contract", "function": "_sent"}],
                "request": first["request"], "content": first["reply"]}
    changed = copy.deepcopy(original)
    changed["content"] = "{"
    changed["request"]["format"] = {}
    results = probe._first_writers(prior, [("first", changed), ("retry", original), ("judgment", {"callers": []})])
    assert results[0] == {"function": "charge", "wire": "first", "messages_matched": True,
                          "form_matched": False, "request_matched": False, "reply_matched": False}
    assert results[1]["wire"] is None and results[1]["reply_matched"] is None


def test_archive_unresolved_inquiry_reports_actual_wire_offer_and_unavailable_candidate(tmp_path):
    line = tmp_path / "line"
    inquiry = line / "inquiry_01"
    inquiry.mkdir(parents=True)
    with tarfile.open(probe.ARCHIVE) as archive:
        for name in ("inquiry.json", "candidate.json"):
            member = "campaign/" + probe.DESIGN + "unit/attempt_00/inquiry_01/" + name
            (inquiry / name).write_bytes(archive.extractfile(member).read())
    saved = json.loads((inquiry / "inquiry.json").read_bytes())
    wire = [(str(i), {"request": ep["selection"]["request"]["payload"]}) for i, ep in enumerate(saved["episodes"])]
    [result] = probe._inquiries(line, wire)
    assert result["status"] == "budget_exhausted" and result["candidate"]["status"] == "unavailable"
    for ep in result["episodes"]:
        assert ep["wire"] and ep["function"] == "charge" and "try_definition" not in ep["offered_operations"]
        assert ep["selected"]["operation"] == "construct" and ep["experiment"]["status"] == "refused"
    [without_wire] = probe._inquiries(line, [])
    assert without_wire["episodes"][0]["offered_operations"] is None


def test_grounded_non_delivery_completes_and_missing_admission_cannot_count_as_delivery():
    measured = {"model_calls": 3, "wire_faults": [], "line_outcome": "escalated", "admission": None,
                "escalated": [{"why": "ceiling", "function": "charge"}], "code": None}
    failed = {"status": "exited", "exit_code": 1}
    success = {**failed, "exit_code": 0}
    assert probe._terminal(measured, failed) == "completed"
    assert probe._terminal({**measured, "wire_faults": ["call_0001.json"]}, failed) == "incomplete_transport"
    assert probe._terminal({**measured, "line_outcome": "done"}, success) == "unit_probe:ungrounded_terminal"
    assert probe._terminal({**measured, "line_outcome": "done", "code": {"role": "checked_unit"},
                            "admission": {"outcome": "checked"}}, success) == "completed"


def test_observed_fault_and_unrecorded_exception_are_distinct():
    capture = {"status": "closed", "calls_started": 1}
    malformed = {"status": "fault", "error": "AttributeError", "raw_response": None, "detail": "invalid return"}
    [fault] = probe._transport([("wire/call_0000.json", malformed)], capture)
    assert fault["response_received"] and fault["kind"] == "invalid_response_envelope"
    [fault] = probe._transport([("wire/call_0000.json", {"status": "fault", "error": "TransportError"})], capture)
    assert not fault["response_received"] and fault["kind"] == "transport_error"
    with pytest.raises(ValueError, match="invalid_wire_record"):
        probe._transport([("wire/call_0000.json", {"status": "fault", "error": "AttributeError"})], capture)
    with pytest.raises(ValueError, match="incomplete_capture"):
        probe._transport([], capture)


def test_selected_checked_module_must_match_ordinary_admission_receipt(tmp_path):
    folder = tmp_path / "line" / "round_02"
    folder.mkdir(parents=True)
    (folder / "project_unit.py").write_text("def charge(text): return 3 * len(text)\n")
    adm = {"outcome": "checked", "unit": str(folder)}
    (folder / "admission.json").write_text(json.dumps(adm))
    state = {"played": str(folder), "outcome": "done", "admission": adm}
    (folder.parent / "line.json").write_text(json.dumps(state))
    assert probe._selected(folder.parent, state)["role"] == "checked_unit"
    (folder / "admission.json").write_text(json.dumps({**adm, "outcome": "held_back"}))
    with pytest.raises(ValueError, match="admission_source_mismatch"):
        probe._selected(folder.parent, state)
    state = {"outcome": "escalated", "played": str(folder.parent / "round_03")}
    (folder.parent / "line.json").write_text(json.dumps(state))
    assert probe._selected(folder.parent, state)["role"] == "last_rendered_source"


def test_offline_forced_assembly_reproduces_exact_modules_and_independent_checks(tmp_path):
    assert probe.main(["--out", str(tmp_path / "replay"), "--replay-assembly"]) == 0
    receipt = json.loads((tmp_path / "replay/replay.json").read_bytes())
    assert receipt["status"] == "assembly_replayed" and receipt["model_calls"] == 0
    assert receipt["assembly"]["files"] == {
        "stamp_rate_impl.py": "1e0970b98d6252649d728d4993e4f78e838781972e994838c33a3eb3bee21af5",
        "stamp_rate.py": "198ddc65168650f754a3997a67dba3d9a5e5f5845c217412313623ce148b8316",
    }
    assert receipt["integration"] == "project:integration_checked" and receipt["acceptance"]["checks"] == 25
    assert receipt["selection"] == "forced_offline" and receipt["unit_admission"] == receipt["autonomous_delivery"] == "unmeasured"


def test_unavailable_offer_fails_replay_and_cannot_enable_live_mode(tmp_path, monkeypatch):
    with pytest.raises(SystemExit) as conflict:
        probe.main(["--out", str(tmp_path / "live"), "--expected-head", "test", "--replay-assembly"])
    assert conflict.value.code == 2 and not (tmp_path / "live").exists()
    monkeypatch.setattr(probe.inquiry_definition, "offer", lambda *args: {"status": "unavailable"})
    assert probe.main(["--out", str(tmp_path / "replay"), "--replay-assembly"]) == 1
    receipt = json.loads((tmp_path / "replay/replay.json").read_bytes())
    assert receipt["status"] == "failed" and receipt["error"] == "unit_probe:offer_unavailable:charge"
    assert "acceptance" not in receipt and not (tmp_path / "replay/delivery").exists()
