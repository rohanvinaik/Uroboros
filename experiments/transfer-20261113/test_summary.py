"""Synthetic fixtures only: report boundary tests, never live campaign evidence."""

from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest


@pytest.fixture(scope="module")
def summary():
    path = Path(__file__).with_name("summarize.py")
    spec = importlib.util.spec_from_file_location("transfer_summary_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def counter(total, calls=1):
    return {"status": "measured", "sum": total, "measured_calls": calls, "missing_calls": 0}


def result(outcome="passed", *, tokens=10):
    """An explicitly synthetic record with the runner's saved measurement shape."""
    return {
        "status": "completed", "fixture": "synthetic, no model or engine executed",
        "process": {"status": "exited", "exit_code": 0, "wall_seconds": 2.5},
        "measurement": {"status": "condition_matched", "code": "transfer:recorded_condition", "violations": []},
        "selection": {"status": "selected", "admission": {"outcome": "checked", "qualification": "synthetic conditional mutant floor"},
                      "taste": None, "module": "/synthetic/module.py", "module_sha256": "a" * 64},
        "acceptance": {"outcome": outcome, "file": "/synthetic/acceptance.json",
                       "receipt": {"outcome": outcome, "sandbox": "sandboxed", "worker": {"returncode": 0},
                                   "classes": {"boundary": {"passed": int(outcome == "passed"), "failed": int(outcome == "failed")}},
                                   "total": {"checked": 1}, "scope": "Synthetic finite acceptance record"}},
        "wire": {"calls": 2, "writer_calls": 1,
                 "all_call_counters": {"prompt_tokens": counter(tokens * 2, 2), "output_tokens": counter(tokens, 2)},
                 "writer_counters": {"prompt_tokens": counter(tokens), "output_tokens": counter(tokens // 2)},
                 "records": [{"writer": True, "explicit_constraint_calls": ["task(values=[1])"],
                              "learning_context_canonical_json_bytes": 30, "request_canonical_json_bytes": 100, "message_content_utf8_bytes": 80},
                             {"writer": False, "explicit_constraint_calls": [], "learning_context_canonical_json_bytes": 0,
                              "request_canonical_json_bytes": 20, "message_content_utf8_bytes": 10}]},
        "observations": {"inquiry": [], "bridge": [], "learning_checks": [], "ledgers": []},
        "mapped_seed_calls": ["task(values=[1])"], "initial_memory_sha256": "b" * 64,
    }


def campaign_fixture():
    """All 18 declared synthetic cells; no values are benchmark observations."""
    cells = [{"index": task * 3 + arm, "task": f"task{task}", "family": f"family{task // 2}", "arm": name}
             for task in range(6) for arm, name in enumerate(("empty", "relevant", "sham"))]
    plan = {"format": "uroboros.transfer-plan/1", "cells": cells, "confirmations": [f"task{i}" for i in range(6)],
            "donors": ["synthetic_donor"], "model": "synthetic", "options": {"inquiry_budget": 2}, "design_budget": 2}
    campaign = {"format": "uroboros.transfer-run/1", "status": "completed", "code": "transfer:scheduled_cells_finished",
                "root": "/synthetic", "fixture": "synthetic, no model or engine executed",
                "cells": [{"cell": copy.deepcopy(cell), "result": result()} for cell in cells],
                "steps": [{"name": f"recipient-{cell['index']:02d}", "status": "completed", "comparison": {"status": "matched"}}
                          for cell in cells],
                "confirmations": {f"task{i}": {"confirmation": {"status": "confirmed", "fixture": "synthetic"}} for i in range(6)},
                "donors": {}, "seeds": {f"family{i}": {"status": "matched", "matched_rules": 3,
                    "available": {"relevant": 3, "sham": 3}, "shortage_from_declared_three": {"relevant": 0, "sham": 0}} for i in range(3)}}
    return campaign, plan


def check_record(identity="candidate-A", *, status="contradicts", basis="synthetic contract A"):
    """Hash a labeled synthetic basis, never a measured production contract."""
    return {"status": "returned", "function": "task0", "contract_digest": hashlib.sha256(basis.encode()).hexdigest(),
            "fixture": "synthetic basis and check; no execution", "result": {
        "status": status, "candidate_key": identity, "applicable_rules": [{"rule": "rule:A", "call": "task0([1])"}],
        "checks": [{"rules": ["rule:A"], "call": "task0([1])", "status": status, "check": "checked",
                    "judgment": {"verdict": "contradicts" if status == "contradicts" else "entailed"},
                    "record": {"observed": {"returns": "0"}}}], "residuals": []}}


def test_all_declared_cells_and_qualifications_are_reported_without_mutation(summary):
    campaign, plan = campaign_fixture()
    frozen = copy.deepcopy((campaign, plan))
    report = summary.summarize(campaign, plan)
    assert report["status"] == "reported"
    assert report["declared"]["cells"] == 18 and report["declared"]["tasks"] == 6
    assert len(report["cells"]) == 18 and len(report["paired_tasks"]) == 6
    assert report["cells"][0]["delivery"]["admission"]["qualification"] == "synthetic conditional mutant floor"
    assert report["cells"][0]["delivery"]["acceptance"]["classes"]["boundary"]["passed"] == 1
    assert (campaign, plan) == frozen


def test_missing_and_not_run_are_unknown_not_failed(summary):
    campaign, plan = campaign_fixture()
    campaign["cells"] = [{"cell": plan["cells"][0], "result": {"status": "not_run", "code": "transfer:recipient_unconfirmed"}}]
    campaign["steps"] = []
    campaign["status"] = "unavailable"
    report = summary.summarize(campaign, plan)
    assert report["coverage"]["absent_cells"] == 17
    assert report["cells"][0]["delivery"]["status"] == "not_run"
    assert report["cells"][1]["delivery"]["status"] == "unresolved"
    for arm in report["arms"].values():
        assert arm["delivery"] == {"delivered": 0, "acceptance_failed": 0, "known_denominator": 0, "unknown_denominator": 6, "declared_denominator": 6}
        assert arm["cost"]["writer"]["prompt_tokens"]["status"] == "unmeasured"
        assert arm["cost"]["writer"]["prompt_tokens"]["sum"] is None
    assert report["cells"][0]["learning"]["checked_contradictions"]["value"] is None


def test_checked_failure_has_negative_standing_separate_from_unavailable(summary):
    campaign, plan = campaign_fixture()
    campaign["cells"][0]["result"] = result("failed")
    campaign["cells"][3]["result"]["acceptance"] = {"outcome": "unresolved", "code": "sandbox_unavailable"}
    report = summary.summarize(campaign, plan)
    assert report["arms"]["empty"]["delivery"] == {"delivered": 4, "acceptance_failed": 1, "known_denominator": 5, "unknown_denominator": 1, "declared_denominator": 6}
    assert report["cells"][0]["delivery"]["decision"] == "negative"
    assert report["cells"][3]["delivery"]["decision"] == "unknown"


@pytest.mark.parametrize("damage", ["no_admission", "missing_receipt", "unsandboxed", "taste_unchecked", "boolean_worker_exit"])
def test_a_pass_string_alone_never_becomes_delivery(summary, damage):
    campaign, plan = campaign_fixture()
    record = campaign["cells"][0]["result"]
    if damage == "no_admission":
        record["selection"]["admission"] = {"outcome": "refused"}
    elif damage == "missing_receipt":
        del record["acceptance"]["receipt"]
    elif damage == "unsandboxed":
        record["acceptance"]["receipt"]["sandbox"] = "unavailable"
    elif damage == "taste_unchecked":
        record["selection"]["taste"] = {"outcome": "improved", "admission": {"outcome": "refused"}}
    else:
        record["acceptance"]["receipt"]["worker"]["returncode"] = False
    assert summary.summarize(campaign, plan)["cells"][0]["delivery"]["decision"] == "unknown"


def test_partial_tokens_keep_observed_sum_and_unknown_cell_count(summary):
    campaign, plan = campaign_fixture()
    first = campaign["cells"][0]["result"]["wire"]
    first["all_call_counters"]["prompt_tokens"] = {"status": "partial", "sum": 7, "measured_calls": 1, "missing_calls": 1}
    campaign["cells"][3]["result"].pop("wire")
    report = summary.summarize(campaign, plan)
    total = report["arms"]["empty"]["cost"]["all_roles"]["prompt_tokens"]
    assert total == {"status": "partial", "sum": 87, "measured_calls": 9, "missing_calls": 1, "unknown_cells": 1, "known_cells": 5}
    assert report["cells"][0]["cost"]["all_roles"]["prompt_tokens"]["sum"] == 7


@pytest.mark.parametrize("bad", [True, False, -1, 1.5, None, "2"])
def test_invalid_numeric_counters_never_become_measured(summary, bad):
    campaign, plan = campaign_fixture()
    wire = campaign["cells"][0]["result"]["wire"]
    wire["writer_counters"]["prompt_tokens"]["sum"] = bad
    report = summary.summarize(campaign, plan)
    assert report["cells"][0]["cost"]["writer"]["prompt_tokens"]["status"] == "unmeasured"
    assert report["cells"][0]["cost"]["writer"]["prompt_tokens"]["sum"] is None


def test_explicit_no_calls_differs_from_missing_counters(summary):
    campaign, plan = campaign_fixture()
    wire = campaign["cells"][0]["result"]["wire"]
    wire.update(calls=0, writer_calls=0, records=[])
    for group in ("writer_counters", "all_call_counters"):
        wire[group] = {name: {"status": "no_calls", "sum": None, "measured_calls": 0, "missing_calls": 0}
                       for name in ("prompt_tokens", "output_tokens")}
    report = summary.summarize(campaign, plan)["cells"][0]
    assert report["cost"]["writer"]["calls"]["value"] == 0
    assert report["cost"]["writer"]["prompt_tokens"]["status"] == "no_calls"
    assert report["exposure"]["writer_constraint_occurrences"]["value"] == 0
    assert report["exposure"]["writer_distinct_constraint_calls"] == []


def test_learning_counts_fresh_contradictions_and_distinct_candidates_once(summary):
    campaign, plan = campaign_fixture()
    observations = campaign["cells"][0]["result"]["observations"]
    observations["learning_checks"] = [check_record(), check_record(), check_record("B", status="compatible")]
    observations["bridge"] = [{"status": "proposed", "disposition": "rejected_by_learning", "learning": check_record()["result"]}]
    cell = summary.summarize(campaign, plan)["cells"][0]
    assert cell["learning"]["applicable_point_checks"]["value"] == 3
    assert cell["learning"]["rule_call_applications"]["value"] == 3
    assert cell["learning"]["checked_contradictions"]["value"] == 2
    assert cell["learning"]["candidate_check_contradictions"]["value"] == 2
    assert cell["learning"]["distinct_eliminated_candidates"]["value"] == 1
    assert cell["inquiry"]["bridge_dispositions"] == {"rejected_by_learning": 1}


@pytest.mark.parametrize(("basis", "expected"), [("synthetic contract A", 1), ("synthetic contract B", 2)])
def test_candidate_identity_binds_contract_basis_and_deduplicates_repeats(summary, basis, expected):
    campaign, plan = campaign_fixture()
    campaign["cells"][0]["result"]["observations"]["learning_checks"] = [
        check_record(), check_record(), check_record(basis=basis)]
    measured = summary.summarize(campaign, plan)["cells"][0]["learning"]
    assert measured["candidate_check_contradictions"]["value"] == 3
    assert measured["distinct_eliminated_candidates"] == {
        "status": "measured", "value": expected, "missing_identities": 0, "unknown_checks": 0}


@pytest.mark.parametrize("component", ["contract_digest", "function", "candidate_key"])
def test_missing_candidate_identity_component_retains_partial_standing(summary, component):
    campaign, plan = campaign_fixture()
    missing = check_record()
    (missing["result"] if component == "candidate_key" else missing).pop(component)
    campaign["cells"][0]["result"]["observations"]["learning_checks"] = [check_record(), missing]
    measured = summary.summarize(campaign, plan)["cells"][0]["learning"]
    assert measured["candidate_check_contradictions"]["value"] == 2
    assert measured["distinct_eliminated_candidates"] == {
        "status": "partial", "value": 1, "missing_identities": 1, "unknown_checks": 0}


def test_unresolved_checks_and_missing_candidate_identities_are_not_eliminations(summary):
    campaign, plan = campaign_fixture()
    missing = check_record(None)
    unsupported = check_record("B")
    unsupported["result"]["checks"][0]["check"] = "unsupported"
    observations = campaign["cells"][0]["result"]["observations"]
    observations["learning_checks"] = [check_record(), missing, unsupported, {"status": "fault"}]
    report = summary.summarize(campaign, plan)
    learning = report["cells"][0]["learning"]
    assert learning["checked_contradictions"]["status"] == "partial"
    assert learning["checked_contradictions"]["value"] == 2
    assert learning["distinct_eliminated_candidates"] == {"status": "partial", "value": 1, "missing_identities": 1, "unknown_checks": 1}
    assert report["arms"]["empty"]["learning"]["checked_contradictions"]["observed_sum"] == 2
    assert report["arms"]["empty"]["learning"]["checked_contradictions"]["partial_items"] == 1


def test_missing_check_status_is_unmeasured_not_zero_contradictions(summary):
    campaign, plan = campaign_fixture()
    malformed = check_record()
    malformed["result"]["checks"][0].pop("status")
    campaign["cells"][0]["result"]["observations"]["learning_checks"] = [malformed]
    value = summary.summarize(campaign, plan)["cells"][0]["learning"]
    assert value["checked_contradictions"]["status"] == "unmeasured"
    assert value["checked_contradictions"]["value"] is None
    assert value["distinct_eliminated_candidates"]["value"] is None


def test_inquiry_observed_reused_revision_and_bridge_measures_stay_distinct(summary):
    campaign, plan = campaign_fixture()
    hypothesis = {"id": "hypothesis:revised", "revision_of": "hypothesis:original"}
    first = {"status": "budget_exhausted", "knowledge": {"hypotheses": [hypothesis]}, "episodes": [
        {"status": "observed", "selection": {"outcome": "admitted", "value": {"revision_of": None}}, "observation": {"status": "returned"}},
        {"status": "reused", "selection": {"outcome": "admitted", "value": {"revision_of": "hypothesis:original"}}, "observation": {"status": "returned"}}]}
    second = {"status": "stopped", "knowledge": {"hypotheses": [hypothesis]}, "episodes": [
        {"status": "stopped", "selection": {"outcome": "admitted", "value": {"revision_of": None}}}]}
    campaign["cells"][0]["result"]["observations"]["inquiry"] = [first, second]
    value = summary.summarize(campaign, plan)["cells"][0]["inquiry"]
    assert value["episodes"]["value"] == 3
    assert value["observed_episodes"]["value"] == value["reused_episodes"]["value"] == 1
    assert value["revision_selections"]["value"] == value["retained_revisions"]["value"] == 1
    assert value["report_statuses"] == {"budget_exhausted": 1, "stopped": 1}
    assert value["observation_statuses"] == {"returned": 2}


def test_absent_inquiry_fields_are_unmeasured_while_empty_lists_are_zero(summary):
    campaign, plan = campaign_fixture()
    campaign["cells"][0]["result"]["observations"]["inquiry"] = [{"episodes": [{}]}]
    values = summary.summarize(campaign, plan)["cells"]
    assert values[0]["inquiry"]["observed_episodes"]["value"] is None
    assert values[0]["inquiry"]["revision_selections"]["value"] is None
    assert values[0]["inquiry"]["retained_revisions"]["status"] == "unmeasured"
    assert values[1]["inquiry"]["observed_episodes"]["value"] == 0


def test_exposure_measures_visible_writer_context_and_names_missing_data(summary):
    campaign, plan = campaign_fixture()
    campaign["cells"][3]["result"]["wire"]["records"][0].pop("learning_context_canonical_json_bytes")
    campaign["cells"][6]["result"]["wire"]["records"][0].pop("explicit_constraint_calls")
    report = summary.summarize(campaign, plan)
    first = report["cells"][0]["exposure"]
    assert first["initial_rule_count"]["value"] == 0
    assert report["cells"][1]["exposure"]["initial_rule_count"]["value"] == 3
    assert first["writer_mapped_seed_calls_present"] == ["task(values=[1])"]
    assert first["writer_learning_context_bytes"]["value"] == 30
    assert report["arms"]["empty"]["exposure"]["writer_learning_context_bytes"]["observed_sum"] == 150
    assert report["cells"][6]["exposure"]["writer_distinct_constraint_calls"] is None
    assert report["cells"][6]["exposure"]["writer_constraint_status"] == "unmeasured"


def test_boolean_call_counts_do_not_establish_empty_exposure(summary):
    campaign, plan = campaign_fixture()
    campaign["cells"][0]["result"]["wire"].update(calls=False, writer_calls=False, records=[])
    value = summary.summarize(campaign, plan)["cells"][0]["exposure"]
    assert value["writer_constraint_occurrences"]["value"] is None
    assert value["writer_distinct_constraint_calls"] is None


def test_paired_costs_require_two_deliveries_with_matched_conditions(summary):
    campaign, plan = campaign_fixture()
    campaign["cells"][1]["result"] = result(tokens=7)
    campaign["cells"][2]["result"] = result("failed")
    report = summary.summarize(campaign, plan)
    pairs = report["paired_tasks"][0]["comparisons"]
    assert pairs[0]["outcome"] == "both_delivered"
    assert pairs[0]["token_differences"]["writer"]["prompt_tokens"] == {"status": "measured", "left_minus_right": -3}
    assert pairs[1]["outcome"] == "left_delivered_right_acceptance_failed"
    assert pairs[1]["token_differences"]["writer"]["prompt_tokens"]["left_minus_right"] is None
    campaign["steps"][1]["comparison"] = {"status": "drifted"}
    row = summary.summarize(campaign, plan)
    assert row["cells"][1]["delivery"]["status"] == "delivered"
    assert row["cells"][1]["condition"]["status"] == "invalid"
    assert row["paired_tasks"][0]["comparisons"][0]["token_differences"]["writer"]["prompt_tokens"]["status"] == "unmeasured"


def test_post_snapshot_fault_preserves_completed_stage_evidence(summary):
    campaign, plan = campaign_fixture()
    campaign["status"] = "unavailable"
    campaign["steps"][0] = {"name": "recipient-00", "status": "fault", "phase": "after_snapshot", "result": campaign["cells"][0]["result"]}
    campaign["cells"][0]["result"] = None
    row = summary.summarize(campaign, plan)["cells"][0]
    assert row["record_origin"] == "campaign.steps.result"
    assert row["delivery"]["status"] == "delivered"
    assert row["condition"]["status"] == "unmeasured"
    assert row["stage"]["phase"] == "after_snapshot"


@pytest.mark.parametrize("kind", ["unplanned", "duplicate", "mismatch", "invalid_result", "unplanned_stage"])
def test_unplanned_or_inconsistent_actual_records_remain_named_invalid(summary, kind):
    campaign, plan = campaign_fixture()
    if kind == "unplanned":
        campaign["cells"].append({"cell": {"index": 99, "task": "extra", "family": "extra", "arm": "empty"}, "result": result()})
    elif kind == "duplicate":
        campaign["cells"].append(copy.deepcopy(campaign["cells"][0]))
    elif kind == "mismatch":
        campaign["cells"][0]["cell"]["task"] = "wrong-task"
    elif kind == "invalid_result":
        campaign["cells"][0]["result"] = 2
    else:
        campaign["steps"].append({"name": "recipient-99", "result": result()})
    report = summary.summarize(campaign, plan)
    assert report["status"] == "invalid" and len(report["cells"]) == 18
    assert report["coverage"]["invalid_records"] == 1
    assert report["invalid_records"][0]["record"]


@pytest.mark.parametrize("bad", [None, [], {}, {"format": "unknown"}])
def test_malformed_campaign_is_named_refusal(summary, bad):
    _, plan = campaign_fixture()
    with pytest.raises(ValueError, match="summary:campaign_invalid"):
        summary.summarize(bad, plan)


@pytest.mark.parametrize("kind", ["null", "empty", "duplicate", "boolean_index"])
def test_malformed_plan_is_named_refusal(summary, kind):
    campaign, plan = campaign_fixture()
    if kind == "null":
        plan = None
    elif kind == "empty":
        plan = {}
    elif kind == "duplicate":
        plan["cells"].append(copy.deepcopy(plan["cells"][0]))
    else:
        plan["cells"][0]["index"] = False
    with pytest.raises(ValueError, match="summary:(plan|cell_declaration)_invalid"):
        summary.summarize(campaign, plan)


def write_inputs(tmp_path):
    campaign, plan = campaign_fixture()
    plan_bytes = (json.dumps(plan, indent=2) + "\n").encode()
    (tmp_path / "plan.json").write_bytes(plan_bytes)
    campaign["plan_sha256"] = hashlib.sha256(plan_bytes).hexdigest()
    path = tmp_path / "campaign.json"
    path.write_text(json.dumps(campaign, indent=2) + "\n")
    return path


def test_file_report_has_exact_source_hash_and_is_deterministic(summary, tmp_path):
    path = write_inputs(tmp_path)
    first = summary.report(path)
    assert first == summary.report(path)
    assert first["integrity"]["status"] == "matched"
    assert first["source"]["campaign"]["sha256"] == hashlib.sha256(path.read_bytes()).hexdigest()
    assert first["source"]["instrument"]["sha256"] == hashlib.sha256(Path(summary.__file__).read_bytes()).hexdigest()
    changed = json.loads((tmp_path / "plan.json").read_text())
    changed["model"] = "changed-synthetic"
    (tmp_path / "plan.json").write_text(json.dumps(changed))
    assert summary.report(path)["integrity"]["status"] == "mismatch"
    assert summary.report(path)["status"] == "invalid"


def test_public_cli_writes_new_report_and_never_overwrites_input(summary, tmp_path):
    path = write_inputs(tmp_path)
    output = tmp_path / "summary.json"
    command = [sys.executable, "-B", summary.__file__, str(path), "--out", str(output)]
    done = subprocess.run(command, text=True, capture_output=True, check=False)
    assert done.returncode == 0, done.stderr
    assert json.loads(output.read_text())["declared"]["cells"] == 18
    original = path.read_bytes()
    refused = subprocess.run([sys.executable, "-B", summary.__file__, str(path), "--out", str(path)], text=True, capture_output=True, check=False)
    assert refused.returncode == 2 and json.loads(refused.stdout)["code"] == "summary:out_exists"
    assert path.read_bytes() == original


def test_cli_rejects_malformed_json_without_manufacturing_report(summary, tmp_path):
    path = tmp_path / "campaign.json"
    path.write_text("null")
    (tmp_path / "plan.json").write_text("{}")
    output = tmp_path / "summary.json"
    done = subprocess.run([sys.executable, "-B", summary.__file__, str(path), "--out", str(output)], text=True, capture_output=True, check=False)
    assert done.returncode == 2 and json.loads(done.stdout)["code"] == "summary:campaign_invalid"
    assert not output.exists()
