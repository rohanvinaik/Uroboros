"""Recheck the failed module partition and propagate it into the actual decode form."""

import copy
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_module_project import (  # noqa: F401 — shared public CLI fixture
    BRIEF,
    proposal,
    read_report,
    world,
)
from uroboros.harness import (
    local_calls,
    module_layout,
    module_project,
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
    move = {"outcome": "move_owners", "module": "logic", "owners": owners}
    revised_form = {"anyOf": project_partition._moves(warrant)}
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
    scoped = {"outcome": "move_owners", "module": "logic",
              "owners": {"measure": True, "width": True}}
    assert not project_partition._moves(warrant)
    assert not local_calls.matches(scoped, project_partition.wire_form(form))
    assert local_calls.matches({"outcome": "abstain", "reason": "Unresolved."}, project_partition.wire_form(form))
    with pytest.raises(ValueError, match="layout:partition_basis"):
        project_partition.resolve(scoped, warrant)


@pytest.mark.parametrize("owners", [
    {"measure": False, "width": False}, {"measure": True}, {"measure": True, "width": True, "extra": False},
    {"measure": 1, "width": True}, ["measure", "measure"],
])
def test_move_subset_disallows_ambiguous_or_unlisted_choices(tmp_path, owners):
    _, prior, form = retained_partition(tmp_path)
    warrant = check_basis(prior, form)
    move = {"outcome": "move_owners", "module": "logic", "owners": owners}
    assert not local_calls.matches(move, {"anyOf": project_partition._moves(warrant)})
    with pytest.raises(ValueError, match="layout:partition_choice"):
        project_partition.resolve(move, warrant)


def test_wrong_basis_and_reserved_module_refuse(tmp_path):
    _, prior, form = retained_partition(tmp_path)
    warrant = check_basis(prior, form)
    move = {"outcome": "move_owners", "module": "logic", "owners": {"measure": True, "width": True}}
    assert not local_calls.matches({**move, "basis": "unrelated"}, {"anyOf": project_partition._moves(warrant)})
    with pytest.raises(ValueError, match="layout:partition_basis"):
        project_partition.resolve(move)
    with pytest.raises(ValueError, match="layout:partition_module"):
        project_partition.resolve({**move, "module": "sys"}, warrant)


def test_move_reaches_independent_whole_review_and_normal_authoring(tmp_path):
    original, prior, _ = retained_partition(tmp_path / "old")
    folder = tmp_path / "new"
    folder.mkdir()
    move = {"outcome": "move_owners", "module": "logic",
            "owners": {"measure": True, "width": True}}
    result = project_translation.translate(BRIEF, folder, MODEL, [prior], _chat(move, AGREE, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    assert result["proposal"] == result["partition_revision"]["choice"] == move
    proposed, reviewed, *_ = result["calls"]
    request = json.loads(reviewed["request"]["payload"]["messages"][0]["content"])
    assert request["partition_revision"] == result["partition_revision"]
    assert request["partition_revision"]["check"]["proposal"] == prior["identity"]
    assert request["partition_revision"]["author"] == proposed["identity"]
    assert request["partition_revision"]["prior_author"] == prior["partition_basis"]["author"]
    assert [c["operation"] for c in result["calls"]] == [
        "project_partition_selection", "project_translation_review", "build_confirm", "build_confirm",
    ]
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
    expected = "project:partition_abstained" if branch == "decline" else "build:call:schema_violation"
    assert result["residuals"][0]["code"] == expected


@pytest.mark.parametrize("reply,code,count", [
    ({"outcome": "abstain", "reason": "Layout unresolved."}, "project:partition_abstained", 2),
    (RuntimeError("layout transport failed"), "build:call:error", 2),
    ({"outcome": "redesign", "reason": "Need different helper behavior."}, "project:translation_abstained", 3),
])
def test_public_project_only_explicit_redesign_opens_full_question_and_restores(request, reply, code, count):
    _, root, responses, requests, invoke = request.getfixturevalue("world")
    original = proposal()
    original["public"]["implementation_module"] = original["command"]["module"]
    original["helpers"][0]["implementation_module"] = original["command"]["module"]
    responses.extend([original, reply])
    if count == 3:
        responses.append({"outcome": "abstain", "reason": "No usable redesigned behavior."})
    status, result = invoke(budget=2)
    assert status == 1 and result["code"] == code
    assert len(requests) == count and not responses
    revision = read_report(root, 1)["translation"]
    assert revision["calls"][0]["operation"] == "project_partition_selection"
    assert not (root / "design_02").exists()
    if count == 3:
        scoped, full = revision["calls"]
        assert full["operation"] == "project_translation" and scoped["value"] == reply
        full_request = json.loads(full["request"]["payload"]["messages"][0]["content"])
        assert full_request["layout_selection"]["choice"] == reply
    status, restored = invoke("--resume", budget=2)
    assert status == 1 and restored == {**result, "restored": True}
    assert len(requests) == count


def test_scoped_move_can_lead_to_unconfirmed_behavior_repair(tmp_path):
    composed = proposal()
    composed.update(outcome="composed", helpers=[])
    composed["public"].pop("prose")
    composed["public"].update(implementation_module=composed["command"]["module"],
                              behavior={"kind": "expression", "steps": [{"kind": "length"}]})
    old, moved, revised = (tmp_path / kind for kind in ("old", "moved", "revised"))
    for path in (old, moved, revised):
        path.mkdir()
    initial = project_translation.translate(BRIEF, old, MODEL, [], _chat(composed))
    previous = module_project._summary({"code": initial["code"], "translation": initial})
    move = {"outcome": "move_owners", "module": "logic", "owners": {"measure": True}}
    middle = project_translation.translate(BRIEF, moved, MODEL, [previous], _chat(move))
    assert middle["code"] == "project:semantic_residual" and not middle["confirmations"]
    assert [call["operation"] for call in middle["calls"]] == ["project_partition_selection"]
    intermediate = module_project._summary({"code": middle["code"], "translation": middle})
    prior = intermediate["behavior_basis"]
    assert prior["reviewer"] is None and prior["choice"]["public"]["implementation_module"] == "logic"
    origins = [middle["calls"][0]["identity"], initial["calls"][0]["identity"]]
    assert [prior["proposer"], *prior["prior_authors"]] == origins
    replacement = {"outcome": "replace", "behavior": {"kind": "tree", "root": {"kind": "length", "parameter": "text"}}}
    result = project_translation.translate(BRIEF, revised, MODEL, [previous, intermediate], _chat(replacement, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    assert [call["operation"] for call in result["calls"]] == [
        "project_behavior_revision", "project_translation_review", "build_confirm",
    ]
    review = result["calls"][1]
    prompt = json.loads(review["request"]["payload"]["messages"][0]["content"])
    assert prompt["revision_standing"] == "unconfirmed" and prompt["revision_prior_authors"] == origins
    assert review["identity"] not in origins
    assert result["layout_check"]["edges"] == {"logic": [], "measure_cmd": ["logic"]}


def test_legacy_raw_move_can_still_be_summarized():
    legacy = {"partition_revision": {"outcome": "move_owners", "basis": "old", "module": "logic", "owners": {"measure": True}}}
    summary = module_project._summary({"code": "layout:module_cycle", "translation": legacy})
    assert summary["code"] == "layout:module_cycle" and "partition_choice" not in summary


def test_incomplete_scoped_wire_does_not_open_another_question(tmp_path):
    _, prior, _ = retained_partition(tmp_path / "old")
    folder = tmp_path / "revision"
    folder.mkdir()
    wire = []

    def partial(_endpoint, payload, _timeout, _api):
        wire.append(payload)
        return "{", {"done_reason": "length"}

    result = project_translation.translate(BRIEF, folder, MODEL, [prior], partial)
    assert result["stage"] == "layout_revision" and result["code"].startswith("build:call:")
    assert len(wire) == 1
    [call] = json.loads((folder / "calls.json").read_text())
    assert call["operation"] == "project_partition_selection"
    assert call["records"]["records"][0]["content"] == "{"
    assert not (folder / "draft.json").exists()


def test_old_author_identity_cannot_choose_a_scoped_layout(tmp_path, monkeypatch):
    _, prior, _ = retained_partition(tmp_path / "old")
    folder = tmp_path / "revision"
    folder.mkdir()
    move = {"outcome": "move_owners", "module": "logic", "owners": {"measure": True, "width": True}}
    monkeypatch.setattr(local_calls, "ask", lambda *_args, **_kwargs: {
        "outcome": "admitted", "value": move, "identity": prior["partition_basis"]["author"],
    })
    result = project_translation.translate(BRIEF, folder, MODEL, [prior], _chat())
    assert result["code"] == "project:partition_selection_reused_identity"
    assert len(result["calls"]) == 1 and "partition_revision" not in result
