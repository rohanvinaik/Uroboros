"""Breadth gating and bookkeeping regressions perform no generation."""

import json
import subprocess
import sys

import pytest

import breadth_prerequisite
import breadth_run as run


def never(*_args, **_kwargs):
    pytest.fail("Generation was reached without a verified prerequisite")


def test_unresolved_restore_cannot_unlock_workload(tmp_path, monkeypatch):
    prerequisite = tmp_path / "old"
    prerequisite.mkdir()
    (prerequisite / "campaign.json").write_text(
        json.dumps({"format": "uroboros.stage20-campaign/1", "outcome": "unresolved_restored"}))
    monkeypatch.setattr(run.verify, "sandbox_ready", lambda: True)
    monkeypatch.setattr(run, "_basis", lambda _head: {})
    monkeypatch.setattr(run, "_conditions", lambda *_: None)
    monkeypatch.setattr(run, "_cell", never)
    out = tmp_path / "refused"
    with pytest.raises(ValueError, match="breadth:prerequisite:campaign_outcome"):
        run.run(out, prerequisite, "revision")
    receipt = run.verify.read(out / "campaign.json")
    assert receipt["status"] == "refused"
    assert all(row["status"] == "not_started" for row in receipt["cells"].values())


def test_success_claim_without_native_receipts_is_ineligible(tmp_path):
    (tmp_path / "campaign.json").write_text(
        json.dumps({"format": "uroboros.stage20-campaign/1", "outcome": "delivered_and_restored"}))
    with pytest.raises(FileNotFoundError, match="basis-before.json"):
        breadth_prerequisite.verify(tmp_path, {}, 0)


@pytest.fixture
def preparation(monkeypatch):
    monkeypatch.setattr(run.verify, "sandbox_ready", lambda: True)
    monkeypatch.setattr(run, "_basis", lambda _head: {"head": "test"})
    monkeypatch.setattr(run, "_conditions", lambda *_: None)
    monkeypatch.setattr(run.breadth_prerequisite, "verify", lambda *_: {})


def test_fault_preserves_cell_and_other_independent_cells_continue(tmp_path, monkeypatch, preparation):
    attempted = []

    def cell(task, _conditions, _basis, _folder, row):
        attempted.append(task["task"])
        row["process"] = {"status": "timeout" if len(attempted) == 1 else "exited"}
        if len(attempted) == 1:
            raise ValueError("breadth:process:timeout")
        row["status"] = "observed"

    monkeypatch.setattr(run, "_cell", cell)
    result = run.run(tmp_path / "cells", tmp_path, "test")
    assert result["status"] == "complete_with_faults" and len(set(attempted)) == len(attempted) == 8
    assert result["cells"][attempted[0]]["status"] == "fault"
    assert result["cells"][attempted[0]]["process"]["status"] == "timeout"
    assert all(result["cells"][name]["status"] == "observed" for name in attempted[1:])


def test_basis_drift_identifies_affected_cell_and_stops_before_followups(tmp_path, monkeypatch, preparation):
    calls = []
    checks = iter((None, ValueError("breadth:runtime_or_evaluation_identity_changed")))

    def cell(task, _conditions, _basis, _folder, row):
        calls.append(task["task"])
        row.update(status="observed", controller={"outcome": "done"})

    def stable(_basis):
        error = next(checks)
        if error is not None:
            raise error

    monkeypatch.setattr(run, "_cell", cell)
    monkeypatch.setattr(run, "_stable", stable)
    out = tmp_path / "drift"
    with pytest.raises(ValueError, match="breadth:runtime_or_evaluation_identity_changed"):
        run.run(out, tmp_path, "test")
    result = run.verify.read(out / "campaign.json")
    assert result["status"] == "interrupted" and calls == [result["active"]]
    assert result["cells"][calls[0]]["status"] == "interrupted"
    assert result["cells"][calls[0]]["controller"]["outcome"] == "done"
    assert sum(row["status"] == "not_started" for row in result["cells"].values()) == 7


def test_missing_counter_is_not_reported_as_zero():
    process = {"wire": {"telemetry": {"prompt_tokens": 41, "output_tokens": 0,
                                     "missing": {"prompt_tokens": 1, "output_tokens": 2}}}}
    result = run._cost(process, 2)
    assert result["prompt_tokens"] == {"sum": 41, "measured_calls": 1, "missing_calls": 1}
    assert result["output_tokens"] == {"sum": None, "measured_calls": 0, "missing_calls": 2}


def test_real_cli_refuses_wrong_head_before_generation(tmp_path):
    out = tmp_path / "refused"
    done = subprocess.run(
        [sys.executable, run.__file__, "run", "--out", str(out), "--prerequisite", str(tmp_path),
         "--expected-head", "ineligible"], capture_output=True, check=False,
    )
    assert done.returncode == 2
    code = json.loads(done.stdout)["code"]
    assert code == ("breadth:head_changed" if run.verify.sandbox_ready() else "breadth:sandbox_unavailable")
    assert all(row["status"] == "not_started" for row in run.verify.read(out / "campaign.json")["cells"].values())


def test_worker_uses_installed_cli_without_model_generation(tmp_path):
    wire = tmp_path / "wire"
    done = subprocess.run(
        [sys.executable, run.__file__, "_cli", "--wire-dir", str(wire), "--temperature", "0", "--", "schema"],
        capture_output=True, check=False,
    )
    assert done.returncode == 0 and isinstance(json.loads(done.stdout), dict)
    assert run.verify.read(wire / "capture.json")["calls_started"] == 0
