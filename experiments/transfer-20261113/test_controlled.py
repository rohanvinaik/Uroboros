"""Offline prerequisites and real plan CLI tests. No model calls."""

import json
import subprocess
import sys

import controlled_inputs as inputs
import controlled_observations as observed
import pytest
import run_controlled as controlled


def test_real_plan_cli_freezes_36_cells_and_captures_prior_outcomes(tmp_path):
    out = tmp_path / "plan.json"
    command = [sys.executable, controlled.__file__, "plan", "inquiry", "--expected-head", "a" * 40, "--out", str(out)]
    generated = subprocess.run(command, capture_output=True, check=False)
    assert generated.returncode == 0 and json.loads(generated.stdout)["model_calls"] == 0
    held = inputs.transfer.read(out)
    assert len(held["cells"]) == 36
    assert len(held["history"]["prior_cells"]) == 18
    assert len(held["history"]["frozen_members"]) == 15
    assert held["history"]["readiness"]["status"] == "ready"
    assert all(set(sizes) == set(inputs.SEEDS) and all(size > 0 for size in sizes.values())
               for sizes in held["history"]["seed_file_bytes"].values())
    assert held["options"]["learning_budget"] == 2
    by_task = {}
    for row in held["cells"]:
        by_task.setdefault(row["task"], []).append((row["seed"], row["inquiry_budget"]))
    assert len(by_task) == 6 and len({conditions[0] for conditions in by_task.values()}) == 6
    assert all(set(conditions) == {(arm, budget) for arm in inputs.SEEDS for budget in inputs.INQUIRY}
               for conditions in by_task.values())
    duplicate = subprocess.run(command, capture_output=True, check=False)
    assert duplicate.returncode == 2


def test_guidance_needs_completed_breadth_and_keeps_late_taste(tmp_path):
    with pytest.raises(ValueError, match="controlled:breadth_report_required"):
        controlled.plan("guidance", "a" * 40)
    verifier = controlled._fresh("breadth_verify")
    (tmp_path / "basis.json").write_text(json.dumps({"manifest_sha256": inputs.transfer.digest(verifier.MANIFEST)}))
    report = tmp_path / "campaign.json"
    report.write_text(json.dumps({"format": "uroboros.breadth-campaign/1", "status": "complete",
                                  "cells": {task: {"status": "observed", "scope": "unary_project",
                                                   "acceptance": {"outcome": "no_code"}}
                                            for task in inputs.GUIDANCE_TASKS}}))
    plan = controlled.plan("guidance", "a" * 40, report)
    assert [(row["task"], row["project_guidance"]) for row in plan["cells"]] == [
        ("ribbon_fee", "off"), ("ribbon_fee", "on"), ("ink_load", "on"), ("ink_load", "off")]
    settings = [controlled._argv("brief.txt", "out", row) for row in plan["cells"][:2]]
    assert "--taste" in settings[1]
    slot = settings[0].index("--project-guidance") + 1
    settings[1][slot] = "off"
    assert settings[0] == settings[1]
    assert plan["history"]["prior_tasks"]["ribbon_fee"]["acceptance"]["outcome"] == "no_code"


def test_initial_guidance_match_only_projects_named_field(tmp_path):
    def record(root, guidance=None, changed=False, endpoint="local"):
        wire = tmp_path / root
        wire.mkdir()
        context = {"brief": "main" if not changed else "unmatched", "interface_reading": {}, "previous_attempts": []}
        if guidance is not None:
            context["design_guidance"] = guidance
        (wire / "call_0000.json").write_text(json.dumps({
            "endpoint": endpoint,
            "request": {"format": {"type": "object"}, "messages": [{"role": "user", "content": json.dumps(context)}]}}))
        return wire

    off, on, mismatch = record("off"), record("on", "lens guidance"), record("changed", "lens guidance", changed=True)
    [original] = observed.guidance_offers(off, "off")
    [guided] = observed.guidance_offers(on, "on")
    [changed] = observed.guidance_offers(mismatch, "on")
    assert original["status"] == guided["status"] == "matched"
    assert original["request_without_guidance_sha256"] == guided["request_without_guidance_sha256"]
    assert original["request_without_guidance_sha256"] != changed["request_without_guidance_sha256"]
    [changed_endpoint] = observed.guidance_offers(record("endpoint", "lens guidance", endpoint="remote"), "on")
    assert original["request_without_guidance_sha256"] != changed_endpoint["request_without_guidance_sha256"]
    assert observed.guidance_offers(on, "off")[0]["status"] == "condition_invalid"
    assert observed.guidance_offers(tmp_path / "missing", "on") == []
    replan = inputs.transfer.read(on / "call_0000.json")
    context = json.loads(replan["request"]["messages"][0]["content"])
    context["previous_attempts"] = [{"code": "old"}]
    replan["request"]["messages"][0]["content"] = json.dumps(context)
    (on / "call_0001.json").write_text(json.dumps(replan))
    assert [row["prior_designs"] for row in observed.guidance_offers(on, "on")] == [0, 1]


def test_checkpoint_binds_guidance_separately_from_late_taste_and_budgets(tmp_path):
    path = tmp_path / "project.json"
    original = {"basis": {"options": {**inputs.COMMON, "inquiry_budget": 2}, "design_budget": 2,
                          "initial_learning": None, "project_guidance": False}}
    path.write_text(json.dumps(original))
    assert controlled._options(tmp_path, {"inquiry_budget": 2, "project_guidance": "off"}) == "matched"
    with pytest.raises(ValueError, match="controlled:checkpoint_guidance"):
        controlled._options(tmp_path, {"inquiry_budget": 2, "project_guidance": "on"})
    with pytest.raises(ValueError, match="controlled:checkpoint_condition"):
        controlled._options(tmp_path, {"inquiry_budget": 0, "project_guidance": "off"})


def test_taste_first_proposal_checked_dependencies_and_certification_have_separate_denominators(tmp_path, monkeypatch):
    folder = tmp_path / "design_00"
    folder.mkdir()
    report = folder / "report.json"
    translation = {"layout": {"public": "command", "helper": "compute"},
                   "cli": {"module": "command", "function": "public"},
                   "proposal": {"helpers": [{"name": "helper", "inputs": [{"type": "str"}], "return_type": "int"}]}}
    report.write_text(json.dumps({"translation": translation}))
    proposed = observed.first_design(tmp_path)
    assert proposed["declared_computation_functions_outside_command"] == {"numerator": 1, "denominator": 2}
    assert proposed["helper_declared_callers"] is None and proposed["shared_state_at_proposal"] == "unassessable"
    (folder / "contract.json").write_text("{}")
    monkeypatch.setattr(observed.contract, "callees", lambda _unit: {"public": ["helper"]})
    translation["layout_check"] = {"outcome": "ready", "edges": {"command": ["compute"], "compute": []}}
    report.write_text(json.dumps({"translation": translation}))
    checked = observed.first_design(tmp_path)
    assert checked["helper_declared_callers"] == {"helper": {"numerator": 1, "denominator": 1, "callers": ["public"]}}
    assert checked["checked_dependency_graph"] == "checked_declarations"
    assert observed.post_certification(tmp_path)["status"] == "unassessable"
    (folder / "taste.json").write_text(json.dumps({
        "plan": {"public": {"unmeasured": ["purity"], "smells": []},
                 "helper": {"unmeasured": [], "smells": [{"lens": "purity"}]}}}))
    [late] = observed.post_certification(tmp_path)["plans"]
    assert late["lenses"]["purity"] == {"numerator": 1, "denominator": 1, "regions_total": 2}


def test_completed_schedule_with_fault_or_invalid_pair_is_not_valid():
    process = {"status": "exited", "exit_code": 0}
    report: dict = {"status": "running", "study": "inquiry",
                    "cells": [{"status": "fault", "process": process}, {"status": "observed", "process": process}]}
    controlled._finish(report)
    assert report["completion"]["all_ran"] and not report["completion"]["all_valid"]
    assert report["status"] == "completed_with_faults"
    records = [{"task": "ribbon_fee", "project_guidance": name, "status": "observed", "process": process,
                "translation_offers": [{"request_without_guidance_sha256": name}]} for name in inputs.GUIDANCE]
    mismatch = {"status": "running", "study": "guidance", "cells": records}
    controlled._finish(mismatch)
    assert mismatch["status"] == "completed_condition_invalid" and not mismatch["completion"]["all_valid"]
