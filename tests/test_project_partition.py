"""Recheck the failed module partition and propagate it into the actual decode form."""

import copy
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import BRIEF, proposal
from uroboros.harness import (
    local_calls,
    module_layout,
    project_partition,
    project_translation,
)

ARCHIVES = Path(__file__).parents[1] / "experiments/project-20261118/results"


@pytest.mark.parametrize("run", ["hard-03", "control-02"])
def test_archived_single_module_designs_cannot_be_repeated_by_rewording(tmp_path, run):
    with tarfile.open(ARCHIVES / ("local4b-" + run) / "evidence.tar.gz") as archive:
        report = json.load(archive.extractfile("campaign/project/design_00/report.json"))
    previous = report["translation"]
    raw = previous["calls"][0]["value"]
    summary = {"code": report["code"], "layout": previous["layout"], "cli": previous["cli"], "identity": previous["identity"]}
    # Original caller evidence is rechecked; unchanged names and interface remain open.
    brief = previous["original"]["prose"]
    stop = {"outcome": "abstain", "reason": "No new design."}
    captured = project_translation.translate(brief, tmp_path, MODEL, [summary], _chat(stop))
    form = captured["calls"][0]["request"]["payload"]["format"]["properties"]["answer"]
    changed = copy.deepcopy(raw)
    changed["public"]["prose"] += " Another wording."
    assert not local_calls.matches(raw, form) and not local_calls.matches(changed, form)
    assert local_calls.matches(stop, form)
    for owner in ("public", "helper"):
        fresh = copy.deepcopy(changed)
        row = fresh["public"] if owner == "public" else fresh["helpers"].pop(0)
        row["separate_module"] = row.pop("implementation_module")
        if owner == "helper":
            fresh["separate_helper"] = row
        assert local_calls.matches(fresh, form)
        resolved = project_partition.resolve(fresh)
        checked, _, layout, cli = project_translation._declarations(resolved)
        assert checked["outcome"] == "ready" and len(set(layout.values()) | {cli["module"]}) == 2
        assert resolved["public"]["name"] == raw["public"]["name"]


def test_partition_is_a_fresh_binding_warrant_and_never_a_generic_ban():
    sent = proposal()
    checked, _, good, cli = project_translation._declarations(sent)
    assert checked["outcome"] == "ready"
    same = dict.fromkeys(good, cli["module"])
    assert project_partition.constraint([{"code": "layout:module_count", "layout": good, "cli": cli}]) is None
    assert project_partition.constraint([{"code": "project:semantic_residual", "layout": same, "cli": cli}]) is None
    assert project_partition.constraint([{"code": "layout:module_count"}]) is None
    origin = {"code": "layout:module_count", "identity": "old", "layout": same, "cli": cli}
    assert project_partition.constraint([{}, origin])["design"] == 1
    assert module_layout.check_bindings(same, cli)["detail"] == "1"


def test_named_helper_is_available_at_its_proposed_noncolliding_module():
    choice = proposal()
    helper = choice["helpers"].pop()
    helper["separate_module"] = helper.pop("implementation_module")
    choice["separate_helper"] = helper
    resolved = project_partition.resolve(choice)
    assert resolved["helpers"][0]["implementation_module"] == "width_logic"
    assert choice["separate_helper"] is helper and "implementation_module" not in helper


def test_distinguished_public_owner_avoids_case_collisions_and_keeps_other_bindings():
    choice = proposal()
    public = choice["public"]
    public.pop("implementation_module")
    public["separate_module"] = "MEASURE_CMD"
    choice["helpers"][0]["implementation_module"] = "measure_cmd_logic"
    actual = project_partition.resolve(choice)
    assert actual["public"]["implementation_module"] == "MEASURE_CMD_logic_2"
    assert actual["helpers"] == choice["helpers"]


def test_resolved_design_and_warrant_reach_review_and_ordinary_authoring(tmp_path):
    first = proposal()
    cli = {**first["command"], "function": "measure", "return_type": "int"}
    prior = [{"code": "layout:module_count", "identity": "old", "cli": cli,
              "layout": {"measure": cli["module"], "width": cli["module"]}}]
    first["public"]["implementation_module"] = cli["module"]
    helper = first["helpers"].pop()
    helper["separate_module"] = helper.pop("implementation_module")
    first["separate_helper"] = helper
    record = project_translation.translate(BRIEF, tmp_path, MODEL, prior, _chat(first, AGREE, AGREE, AGREE))
    assert record["code"] == "project:ready", record["residuals"]
    assert record["partition_constraint"]["proposal"] == "old"
    assert record["calls"][0]["value"] == first
    request = json.loads(record["calls"][1]["request"]["payload"]["messages"][0]["content"])
    assert request["proposal"]["helpers"][0]["implementation_module"] == "width_logic"
    assert record["layout_check"]["edges"] == {"measure_cmd": ["width_logic"], "width_logic": []}
