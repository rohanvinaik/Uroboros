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


def retained_partition(tmp_path):
    tmp_path.mkdir(exist_ok=True)
    choice = proposal()
    module = choice["command"]["module"]
    choice["public"]["implementation_module"] = module
    choice["helpers"][0]["implementation_module"] = module
    failed = project_translation.translate(BRIEF, tmp_path, MODEL, [], _chat(choice))
    assert failed["code"] == "layout:module_count"
    summary = {key: failed[key] for key in ("code", "layout", "cli", "identity")}
    summary["partition_basis"] = project_partition.basis(failed)
    form = project_translation.proposal_form(project_translation.read_interface(BRIEF))
    return choice, summary, form


def check_basis(summary, form, *, brief=BRIEF):
    return project_partition.constraint([summary], brief=brief, form=form,
                                        declarations=project_translation._declarations)


@pytest.mark.parametrize("owners,edges", [
    ({"measure": True, "width": False}, None),
    ({"measure": False, "width": True}, {"measure_cmd": ["logic"], "logic": []}),
    ({"measure": True, "width": True}, {"measure_cmd": ["logic"], "logic": []}),
])
def test_scoped_move_changes_only_owners_and_preserves_cli_and_prose(tmp_path, owners, edges):
    original, prior, form = retained_partition(tmp_path)
    warrant = check_basis(prior, form)
    assert warrant["basis"]["choice"] == original
    move = {"outcome": "move_owners", "basis": prior["identity"], "module": "logic", "owners": owners}
    revised_form = project_partition.wire_form(form, warrant)
    assert local_calls.matches(move, revised_form)
    assert sum(local_calls.matches(move, branch) for branch in revised_form["anyOf"]) == 1
    resolved = project_partition.resolve(move, warrant)
    checked, functions, layout, cli = project_translation._declarations(resolved)
    assert checked["outcome"] == "ready" and cli == prior["cli"]
    assert layout == {name: "logic" if moved else cli["module"] for name, moved in owners.items()}
    assert [f["prose"] for f in functions] == [row["prose"] for row in [original["public"], *original["helpers"]]]
    from uroboros.harness import authoring

    draft = authoring.draft({"path": "project_unit.py", "doc": BRIEF, "functions": functions}, warrant["basis"]["author"])
    assert draft["outcome"] == "drafted"
    layout_result = module_layout.check_edges(draft["contract"], layout, cli)
    if edges is None:
        assert layout_result["code"] == "layout:module_cycle"
    else:
        assert layout_result["edges"] == edges
    assert warrant["basis"]["choice"] == original and prior["partition_basis"]["choice"] == original


@pytest.mark.parametrize("case", ["wrong_digest", "different_brief", "conflicting_layout", "conflicting_binding"])
def test_bad_retained_basis_cannot_authorize_scoped_move(tmp_path, case):
    _, prior, form = retained_partition(tmp_path)
    brief = BRIEF
    if case == "wrong_digest":
        prior["identity"] = "1" * 64
    elif case == "different_brief":
        brief += " More."
    elif case == "conflicting_layout":
        prior["layout"]["absent"] = prior["cli"]["module"]
    else:
        basis = prior["partition_basis"]["choice"]
        basis["helpers"].append(copy.deepcopy(basis["helpers"][0]))
        prior["identity"] = project_partition._digest(project_partition.repair.candidate_key(basis))
    warrant = check_basis(prior, form, brief=brief)
    assert "basis" not in warrant
    scoped = {"outcome": "move_owners", "basis": prior["identity"], "module": "logic",
              "owners": {"measure": True, "width": True}}
    assert not local_calls.matches(scoped, project_partition.wire_form(form, warrant))
    assert local_calls.matches({"outcome": "abstain", "reason": "Unresolved."}, project_partition.wire_form(form, warrant))
    with pytest.raises(ValueError, match="layout:partition_basis"):
        project_partition.resolve(scoped, warrant)


@pytest.mark.parametrize("owners", [
    {"measure": False, "width": False}, {"measure": True}, {"measure": True, "width": True, "extra": False},
    {"measure": 1, "width": True}, ["measure", "measure"],
])
def test_move_subset_disallows_ambiguous_or_unlisted_choices(tmp_path, owners):
    _, prior, form = retained_partition(tmp_path)
    warrant = check_basis(prior, form)
    move = {"outcome": "move_owners", "basis": prior["identity"], "module": "logic", "owners": owners}
    assert not local_calls.matches(move, project_partition.wire_form(form, warrant))
    with pytest.raises(ValueError, match="layout:partition_choice"):
        project_partition.resolve(move, warrant)


def test_wrong_basis_and_reserved_module_refuse(tmp_path):
    _, prior, form = retained_partition(tmp_path)
    warrant = check_basis(prior, form)
    move = {"outcome": "move_owners", "basis": "unrelated", "module": "logic", "owners": {"measure": True, "width": True}}
    assert not local_calls.matches(move, project_partition.wire_form(form, warrant))
    with pytest.raises(ValueError, match="layout:partition_basis"):
        project_partition.resolve(move, warrant)
    with pytest.raises(ValueError, match="layout:partition_module"):
        project_partition.resolve({**move, "basis": prior["identity"], "module": "sys"}, warrant)


def test_move_reaches_independent_whole_review_and_normal_authoring(tmp_path):
    original, prior, _ = retained_partition(tmp_path / "old")
    folder = tmp_path / "new"
    folder.mkdir()
    move = {"outcome": "move_owners", "basis": prior["identity"], "module": "logic",
            "owners": {"measure": True, "width": True}}
    result = project_translation.translate(BRIEF, folder, MODEL, [prior], _chat(move, AGREE, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    assert result["proposal"] == result["partition_revision"] == move
    proposed, reviewed, *_ = result["calls"]
    request = json.loads(reviewed["request"]["payload"]["messages"][0]["content"])
    assert request["partition_revision"] == move
    assert request["proposal"] == project_partition.resolve(move, result["partition_constraint"])
    assert request["proposal"]["command"] == original["command"]
    assert reviewed["identity"] not in (proposed["identity"], prior["partition_basis"]["author"])
    assert result["layout_check"]["edges"] == {"measure_cmd": ["logic"], "logic": []}


@pytest.mark.parametrize("branch", ["decline", "wrong_basis"])
def test_declined_or_wrong_basis_move_never_reaches_review(tmp_path, branch):
    _, prior, _ = retained_partition(tmp_path / "old")
    folder = tmp_path / "new"
    folder.mkdir()
    choice = {"outcome": "abstain", "reason": "The revised layout cannot resolve unclear behavior."} if branch == "decline" else {
        "outcome": "move_owners", "basis": "wrong", "module": "logic", "owners": {"measure": True, "width": True},
    }
    result = project_translation.translate(BRIEF, folder, MODEL, [prior], _chat(choice))
    assert len(result["calls"]) == 1 and not (folder / "draft.json").exists()
    expected = "project:translation_abstained" if branch == "decline" else "build:call:schema_violation"
    assert result["residuals"][0]["code"] == expected
