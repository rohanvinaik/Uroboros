"""Offline checks for the fresh cohort and the shared historical scheduler."""

import json
import subprocess
import sys
from types import SimpleNamespace

import fresh_controlled_inputs as fresh
import fresh_exposure as exposure
import pytest
import run_controlled as shared
import run_fresh_controlled as campaign

from uroboros.harness import premises


def test_plan_cli_freezes_fresh_cohort_with_admitted_nonoverlapping_mappings(tmp_path):
    path = tmp_path / "plan.json"
    done = subprocess.run(
        [sys.executable, campaign.__file__, "plan", "--expected-head", "a" * 40, "--out", str(path)],
        capture_output=True, check=False,
    )
    assert done.returncode == 0 and json.loads(done.stdout)["model_calls"] == 0
    plan = fresh.transfer.read(path)
    assert plan["cohort"] == "fresh-compatible-recipients" and len(plan["cells"]) == 36
    assert len(plan["confirmation_order"]) == 6 and len(plan["seed_sha256"]) == 9
    prior = fresh.transfer.read(fresh.historical.FIXTURES)
    assert set(plan["confirmation_order"]).isdisjoint(prior["tasks"])
    for task, report in plan["preflight"].items():
        assert report["held_out"] >= 7
        unit = fresh.transfer.read(fresh.FIXTURES.parent / "contracts" / (task + ".json"))
        assert premises.state(unit, task) == "premises:unconfirmed"
        assert {arm: len(row["calls"]) for arm, row in report["mapped"].items()} == {
            "empty": 0, "relevant": 3, "sham": 3}
        assert all(call["domain"] == "admitted" for row in report["mapped"].values() for call in row["calls"])


def test_shared_scheduler_preserves_historical_validity_and_fresh_ineligibility(tmp_path, monkeypatch):
    basis = {}
    runner = SimpleNamespace(_stable=lambda _basis: None, _request_checks=lambda *_: 1)
    monkeypatch.setattr(shared, "_fresh", lambda _name: runner)
    path = tmp_path / "plan.json"
    path.write_text("{}")
    first = {"index": 0, "task": "same", "inquiry_budget": 0}
    second = {"index": 1, "task": "same", "inquiry_budget": 2}
    plan = {"study": "inquiry", "temperature": 0, "files": {}, "cells": [first, second]}
    fixture = {"process": {"status": "exited", "exit_code": 1}, "wire": {"calls": 1, "by_status": {"returned": 1}},
               "checkpoint_condition": "matched", "acceptance": {"outcome": "no_code"}}
    calls = []

    def measured(cell, _folder):
        calls.append(cell["inquiry_budget"])
        return fixture

    result = shared.run_cells(path, plan, basis, {}, tmp_path / "historical", measured)
    assert calls == [0, 2] and result["status"] == "completed_valid"
    assert all(cell["process"]["exit_code"] == 1 for cell in result["cells"])
    result = shared.run_cells(path, {**plan, "cohort": "fresh-compatible-recipients"}, basis, {},
                              tmp_path / "fresh", lambda *_: {"status": "ineligible"})
    assert result["cohort"] == "fresh-compatible-recipients"
    assert result["status"] == "completed_unmeasured" and result["completion"]["ineligible"] == 2
    assert not result["completion"]["all_ran"]


def test_fresh_acceptance_uses_frozen_independent_cases_and_shared_checker(tmp_path):
    script = fresh.FIXTURES.parent / "acceptance/acceptance.py"
    source = tmp_path / "candidate.py"
    source.write_text("def first_run_width(values): return False\n")
    done = subprocess.run([sys.executable, str(script), "first_run_width", str(source), "--worker"],
                          capture_output=True, check=False)
    result = json.loads(done.stdout)
    assert done.returncode == 0 and result["outcome"] == "failed"
    assert result["total"] == {"checked": 7, "passed": 0, "failed": 7}
    assert all("result_type" in row["issues"] for row in result["failures"])


def test_every_fresh_result_relation_matches_the_independent_held_out_cases():
    suite = fresh._module(fresh.FIXTURES.parent / "acceptance/cases.py", "fresh_contract_check_cases")
    for task in suite.TASKS:
        unit = fresh.transfer.read(fresh.FIXTURES.parent / "contracts" / (task + ".json"))
        compiled = premises.compile_premises(unit, task)
        assert isinstance(compiled, dict)
        [definition] = [row for row in compiled["relations"] if row["defines"] is not None]
        assert definition["id"] == "definition"
        reference = premises.reference(unit, task)
        assert reference is not None
        for case in suite.cases(task):
            witness = task, case["class"]
            if "raises" in case:
                assert case["raises"] == "ValueError", witness
                with pytest.raises(ValueError) as error:
                    reference(*case["args"])
                assert type(error.value) is ValueError, witness
            else:
                value = reference(*case["args"])
                assert type(value) is int and value == case["expected"], witness


def test_fresh_only_escape_sham_binds_real_donor_and_all_six_matched_exposures():
    manifest, _, current, _ = fresh.preflight()
    _, _, original, _ = fresh.preflight(corrected=False)
    assert all(current[key] == seed for key, seed in original.items() if key != ("escapes", "sham"))
    assert current["escapes", "sham"] != original["escapes", "sham"]
    receipt = fresh.transfer.read(exposure.RECEIPT)
    assert receipt["selected"] == ["qthpk", "voooooooo", "zmmkzy2lbia"]
    for event, expected in zip(receipt["donor_observations"], ("5", "9", "11"), strict=True):
        assert event["observation"]["record"]["observed"] == {"returns": "None"}
        assert event["retention"]["judgment"]["expected"] == expected
        assert event["retention"]["check"] == "checked"
    assert set(receipt["comparison"]) == set(manifest["tasks"])
    for rows in receipt["comparison"].values():
        for metric in ("prompt_bytes", "learning_bytes", "prompt_tokens", "learning_tokens", "outside_learning_sha256"):
            assert rows["relevant"][metric] == rows["sham"][metric]


def test_observed_first_writer_requires_the_exact_frozen_request(tmp_path):
    fixture, _, memories, _ = fresh.preflight()
    task = "longest_field"
    unit = fresh.transfer.read(fresh.FIXTURES.parent / fixture["tasks"][task]["files"]["contract"]["path"])
    payload, _ = exposure._request(unit, task, json.loads(memories["escapes", "sham"]))
    path = tmp_path / "request.json"
    path.write_text(json.dumps({"request": payload, "raw_response": {"prompt_eval_count": 1200}}))
    expected = fresh.transfer.read(exposure.RECEIPT)["comparison"][task]["sham"]
    captured = {"wire": {"records": [{"writer": True, "file": str(path)}]}}
    result = campaign._first_writer(captured, expected)
    assert result["status"] == "matched" and result["server_prompt_tokens"] == 1200
    payload["options"]["num_predict"] += 1
    path.write_text(json.dumps({"request": payload}))
    assert campaign._first_writer(captured, expected)["status"] == "different"
