"""Control-14 retains a reviewed typed frame after its actual GSE drafting failure."""

import copy
import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE
from tests.test_module_project import read_report, world  # noqa: F401 -- pytest fixture
from uroboros.harness import authoring, module_project, project_translation
from uroboros.semantics.interface import read_interface

LENGTH = {"outcome": "replace", "behavior": {"kind": "tree", "root": {"kind": "length", "parameter": "text"}}}
MULTIPLY = {"outcome": "replace", "behavior": {"kind": "tree", "root": {
    "kind": "multiply", "left": {"kind": "parameter", "name": "left"}, "right": {"kind": "parameter", "name": "right"}}}}
STOP = {"decision": "abstain", "reason": "The changed design needs a separate premise judgment."}
REPLACEMENTS = {"length": LENGTH, "multiply": MULTIPLY}
READABLE = {"length": "Return the length of text.", "multiply": "Return (left times right)."}
# Scripted phrasings independent of the archived model and the two reader additions.
UNREAD = {"length": "Return the code-point count denoted by the notation |text|.",
          "multiply": "Return the mathematical product written left × right."}
HISTORICAL = [
    {"code": "semantics:reference_unresolved", "function": "length",
     "detail": {"span": "the number", "why": "reference_unresolved"}},
    {"code": "semantics:unread", "function": "multiply", "detail": {"span": "by right", "why": "unread"}},
]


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


@pytest.mark.parametrize("fixture_targets", [None, ("length", "multiply"), ("multiply",), ()],
                         ids=["archived-model-replies", "two-scripted-refusals", "one-scripted-refusal", "no-refusal"])
def test_cli_asks_only_unread_helpers_and_submits_all_functions_to_fresh_review(world, historical, fixture_targets):  # noqa: F811
    source, root, responses, requests, invoke = world
    report, recorded = historical
    old = report["translation"]
    source.write_text(old["original"]["prose"])
    proposal = copy.deepcopy(recorded[0]["value"])
    if fixture_targets is None:
        assert old["residuals"] == HISTORICAL
        reviews = [call["value"] for call in recorded[1:]]
        assert [row["decision"] for row in reviews] == ["dissent", "confirm"]
        current = authoring.draft(old["spec"], recorded[0]["identity"])["residuals"]
        assert all(finding in HISTORICAL for finding in current)
        targets = [finding["function"] for finding in current]
    else:
        targets = list(fixture_targets)
        for helper in proposal["helpers"]:
            name = helper["name"]
            if name in READABLE:
                helper["behavior"]["text"] = (UNREAD if name in targets else READABLE)[name]
        reviews = [{"decision": "confirm", "reason": "The public charge uses three units per character. The two helpers express a character count and an integer product."}]
    responses.extend([proposal, *reviews, *(REPLACEMENTS[name] for name in targets), *([AGREE] if targets else []), STOP])
    status, _ = invoke(budget=1)
    assert status == 1 and not responses and len(requests) == 2 + len(reviews) + len(targets) + bool(targets)
    first = read_report(root, 0)
    initial = first["translation"]
    if not targets:
        assert initial["code"] == "build:build_confirm:abstain" and initial["stage"] == "confirmation"
        assert [call["operation"] for call in initial["calls"]] == [
            "project_translation", *(["project_translation_review"] * len(reviews)), "build_confirm"]
        assert not (root / "design_01").exists()
        return
    assert [finding["function"] for finding in initial["residuals"]] == targets
    assert "behavior_basis" not in module_project._summary(first)
    _check_scoped_warrant(first, root / "design_00", targets)
    revised = read_report(root, 1)["translation"]
    assert revised["code"] == "build:build_confirm:abstain" and revised["stage"] == "confirmation"
    assert revised["behavior_revision"]["targets"] == targets
    assert revised["behavior_revision"]["standing"] == "reviewed"
    *scoped, review, local = revised["calls"]
    assert review["operation"] == "project_translation_review" and local["operation"] == "build_confirm"
    for c, name in zip(scoped, targets, strict=True):
        assert c["operation"] == "project_behavior_revision"
        prompt = json.loads(c["request"]["payload"]["messages"][0]["content"])
        assert prompt["function"]["returns"] == "int" and prompt["function"]["name"] == name
        assert [f["function"] for f in prompt["residuals"]] == [name]
    whole = json.loads(review["request"]["payload"]["messages"][0]["content"])
    assert whole["revision_basis"] == initial["identity"] and whole["original"] == source.read_text()
    assert whole["rendered_functions"] == [
        {**row, "prose": READABLE[row["name"]]} if row["name"] in targets else row for row in initial["spec"]["functions"]]
    assert whole["revision_prior_authors"] == [initial["calls"][i]["identity"] for i in (0, -1)]
    assert all(c["identity"] != review["identity"] for c in initial["calls"])
    assert not (root / "design_01" / "contract.json").exists()


def _check_scoped_warrant(report, directory, targets):
    t = report["translation"]
    summary = module_project._summary(report, partition_history=True, directory=directory)
    brief = t["original"]["prose"]
    form = project_translation.proposal_form(read_interface(brief))
    assert project_translation._revision_basis(brief, [summary], form)["targets"] == targets
    for change in ("finding", "reviewer", "brief", "render"):
        stale = copy.deepcopy(summary)
        if change == "finding":
            stale["residuals"][0]["detail"]["span"] = "other"
        elif change == "reviewer":
            stale["behavior_basis"]["reviewer"] = t["calls"][0]["identity"]
        elif change == "render":
            stale["functions"][0]["prose"] = "Return zero."
        presented = brief + " Changed." if change == "brief" else brief
        assert project_translation._revision_basis(presented, [stale], form) is None


def test_archived_record_requires_its_call_copy_and_exact_present_finding_set(tmp_path, historical):
    report, recorded = historical
    t = report["translation"]
    (tmp_path / "calls.json").write_text(json.dumps(recorded))
    summary = module_project._summary(report, partition_history=True, directory=tmp_path)
    assert summary["residuals"] == HISTORICAL and summary["behavior_basis"]["reviewer"] == recorded[-1]["identity"]
    brief = t["original"]["prose"]
    form = project_translation.proposal_form(read_interface(brief))
    basis = project_translation._revision_basis(brief, [summary], form)
    if authoring.draft(t["spec"], recorded[0]["identity"])["residuals"] == HISTORICAL:
        assert basis["targets"] == ["length", "multiply"]
    else:
        assert basis is None
    for index, key, value in [(2, "identity", recorded[1]["identity"]), (0, "outcome", "refused")]:
        other = copy.deepcopy(recorded)
        other[index][key] = value
        assert project_translation.behavior_basis(t, recorded_calls=other) is None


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


def test_authentic_old_review_does_not_attest_a_current_source_reading(historical):
    report, _ = historical
    translation = copy.deepcopy(report["translation"])
    brief = translation["original"]["prose"]
    translation["source_reading"] = project_translation.source_scope(brief)
    assert project_translation.behavior_basis(translation, recorded_calls=translation["calls"]) is None

    del translation["source_reading"]
    brief += " Use exactly two flat Python modules."
    assert project_translation.source_scope(brief)["facts"]
    translation["original"]["prose"] = translation["spec"]["doc"] = brief
    for call in translation["calls"]:
        message = call["request"]["payload"]["messages"][0]
        prompt = json.loads(message["content"])
        prompt["brief" if call["operation"] == "project_translation" else "original"] = brief
        message["content"] = json.dumps(prompt)
    assert project_translation.behavior_basis(translation, recorded_calls=translation["calls"]) is None
