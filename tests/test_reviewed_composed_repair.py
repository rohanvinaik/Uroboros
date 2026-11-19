"""Control-14 retains a reviewed typed frame after its actual GSE drafting failure."""

import copy
import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE
from tests.test_module_project import read_report, world  # noqa: F401 -- pytest fixture
from uroboros.harness import module_project, project_translation
from uroboros.semantics.interface import read_interface

LENGTH = {"outcome": "replace", "behavior": {"kind": "tree", "root": {"kind": "length", "parameter": "text"}}}
MULTIPLY = {"outcome": "replace", "behavior": {"kind": "tree", "root": {
    "kind": "multiply", "left": {"kind": "parameter", "name": "left"}, "right": {"kind": "parameter", "name": "right"}}}}
STOP = {"decision": "abstain", "reason": "The changed design needs a separate premise judgment."}


@pytest.fixture
def historical():
    archive = Path(__file__).resolve().parents[1] / "experiments/project-20261118/results/local4b-control-14"
    manifest = json.loads((archive / "manifest.json").read_bytes())
    path = archive / "evidence.tar.gz"
    assert hashlib.sha256(path.read_bytes()).hexdigest() == manifest["evidence_sha256"]
    with tarfile.open(path) as stream:
        def record(name):
            member = "project/design_00/" + name + ".json"
            item = stream.extractfile("campaign/" + member)
            assert item is not None
            data = item.read()
            assert hashlib.sha256(data).hexdigest() == manifest["files"][member]
            return json.loads(data)
        return record("report"), record("calls")


def test_cli_asks_only_unread_helpers_and_submits_all_functions_to_fresh_review(world, historical):  # noqa: F811
    source, root, responses, requests, invoke = world
    report, recorded = historical
    old = report["translation"]
    assert [call["value"].get("decision") for call in recorded[1:]] == ["dissent", "confirm"]
    source.write_text(old["original"]["prose"])
    responses.extend([*(call["value"] for call in recorded), LENGTH, MULTIPLY, AGREE, STOP])
    status, _ = invoke(budget=1)
    assert status == 1 and not responses and len(requests) == 7
    first = read_report(root, 0)
    assert first["translation"]["residuals"] == old["residuals"]
    assert "behavior_basis" not in module_project._summary(first)
    revised = read_report(root, 1)["translation"]
    assert revised["code"] == "build:build_confirm:abstain" and revised["stage"] == "confirmation"
    assert revised["behavior_revision"]["targets"] == ["length", "multiply"]
    assert revised["behavior_revision"]["standing"] == "reviewed"
    left, right, review, local = revised["calls"]
    assert [c["operation"] for c in (left, right, review, local)] == [
        "project_behavior_revision", "project_behavior_revision", "project_translation_review", "build_confirm",
    ]
    for c, name in ((left, "length"), (right, "multiply")):
        prompt = json.loads(c["request"]["payload"]["messages"][0]["content"])
        assert prompt["function"]["returns"] == "int" and prompt["function"]["name"] == name
        assert [f["function"] for f in prompt["residuals"]] == [name]
    whole = json.loads(review["request"]["payload"]["messages"][0]["content"])
    assert whole["revision_basis"] == old["identity"] and whole["original"] == source.read_text()
    assert whole["rendered_functions"][:2] == old["spec"]["functions"][:2]
    assert [r["prose"] for r in whole["rendered_functions"][2:]] == ["Return the length of text.", "Return (left times right)."]
    assert whole["revision_prior_authors"] == [first["translation"]["calls"][i]["identity"] for i in (0, 2)]
    assert all(c["identity"] != review["identity"] for c in first["translation"]["calls"])
    assert not (root / "design_01" / "contract.json").exists()


def test_sealed_copies_and_recomputed_findings_are_required(tmp_path, historical):
    report, recorded = historical
    t = report["translation"]
    directory = tmp_path / "sealed"
    directory.mkdir()
    (directory / "calls.json").write_text(json.dumps(recorded))
    summary = module_project._summary(report, partition_history=True, directory=directory)
    brief = t["original"]["prose"]
    form = project_translation.proposal_form(read_interface(brief))
    assert project_translation._revision_basis(brief, [summary], form)["targets"] == ["length", "multiply"]
    for index, key, value in [(2, "identity", recorded[1]["identity"]), (0, "outcome", "refused")]:
        other = copy.deepcopy(recorded)
        other[index][key] = value
        assert project_translation.behavior_basis(t, recorded_calls=other) is None
    for change in ("finding", "reviewer", "brief", "render"):
        stale = copy.deepcopy(summary)
        if change == "finding":
            stale["residuals"][0]["detail"]["span"] = "other"
        elif change == "reviewer":
            stale["behavior_basis"]["reviewer"] = recorded[1]["identity"]
        elif change == "render":
            stale["functions"][0]["prose"] = "Return zero."
        presented = brief + " Changed." if change == "brief" else brief
        assert project_translation._revision_basis(presented, [stale], form) is None


@pytest.mark.parametrize("change", ["approval", "reuse", "swap", "wrong_model", "prompt", "field_type", "trace", "raw_reply", "order"])
def test_stale_review_and_origin_observations_never_authorize_a_scoped_question(historical, change):
    report, _ = historical
    t = copy.deepcopy(report["translation"])
    proposal, first, last = t["calls"]
    if change == "approval":
        last["value"] = STOP
    elif change == "reuse":
        last["identity"] = proposal["identity"]
    elif change == "swap":
        first["identity"], last["identity"] = last["identity"], first["identity"]
    elif change == "wrong_model":
        last["identity"]["model"] = "different"
    elif change in {"prompt", "field_type"}:
        message = last["request"]["payload"]["messages"][0]
        prompt = json.loads(message["content"])
        if change == "prompt":
            prompt["rendered_functions"][0]["prose"] = "Return 17."
        else:
            prompt["public_interface"]["positional_arguments"] = True
        message["content"] = json.dumps(prompt)
    elif change == "trace":
        t["behavior_traces"]["charge"]["proposal"]["text"] = "Return 17."
    elif change == "raw_reply":
        proposal["records"]["records"][-1]["content"] = "{}"
    else:
        t["calls"] = [proposal, last, first]
    assert project_translation.behavior_basis(t, recorded_calls=t["calls"]) is None
