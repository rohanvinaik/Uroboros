"""Derived learning labels must survive reconstruction from independent native receipts."""

import copy
import hashlib
import json

import pytest

from scripts import check_learning_claim as claims
from scripts import record_run


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, str):
        path.write_text(value)
    else:
        path.write_text(json.dumps(value, indent=2))


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def case(
    tmp,
    name="one",
    *,
    change=None,
    before="contradicted",
    after="passed",
    selected=True,
):
    raw, bundle = tmp / name / "work", tmp / name / "bundle"
    folder = raw / "run"
    old, new = "original", "proposed"
    key = "history:0:1"
    observed_step = {
        "method": "read",
        "args": [],
        "kwargs": {},
        "expect": {"return": 1},
    }
    steps: list[dict] = [
        {"method": "write", "args": [1], "expect": {"return": None}},
        observed_step,
    ]
    for i, step in enumerate(steps):
        step["source"] = {"line": i + 1}
    steps[0]["kwargs"] = {"first": 1, "second": 2}
    steps[0]["args"] = [{"alpha": 1, "beta": 2}]
    if change == "ordered_variant":
        steps[0]["kwargs"] = {"second": 2, "first": 1}
    if change == "mapping_result":
        observed_step["expect"] = {"return": {"one": 1, "two": 2}}
    put(raw / "provenance.json", {})
    put(
        folder / "brief.json",
        {
            "path": "draft.py",
            "interface": {"starter": old, "tests": {"check.py": "original tests"}},
        },
    )
    put(
        folder / "receiver_contract.json",
        {
            "semantics": {
                "outcome": "ready",
                "code": "state_contract:ready",
                "histories": [{"steps": steps}],
            }
        },
    )
    put(folder / "observer/run.py", "observer")
    attempt = folder / "attempt_01"
    put(attempt / "request.json", {"messages": [{"content": "test action"}]})
    put(attempt / "reply.txt", "recorded proposal")
    gained = [key] if (before, after) == ("contradicted", "passed") else []
    lost = [key] if (before, after) == ("passed", "contradicted") else []
    decision = {
        "number": 1,
        "code": "interface:observed",
        "selected": selected,
        "baseline": sha(old),
        "candidate": sha(new),
        "gained": gained,
        "lost": lost,
    }
    for target, status, src in [
        (folder / "baseline", before, old),
        (attempt / "candidate", after, new),
    ]:
        put(target / "draft.py", src)
        drift = target == attempt / "candidate" and change == "test_contents"
        put(target / "tests/check.py", "changed tests" if drift else "original tests")
        rows = [
            {
                "id": "history:0:0",
                "step": steps[0],
                "prefix_length": 1,
                "status": "passed",
                "observed": {"return": None},
            },
            {
                "id": key,
                "step": observed_step,
                "prefix_length": 2,
                "status": status,
                "observed": {"return": 1 if status == "passed" else 0},
            },
        ]
        receipt = {"code": "interface:observed", "test_inventory": [], "rows": rows}
        if target == attempt / "candidate":
            if change == "mapping_result":
                rows[1]["observed"] = {"return": {"two": 2, "one": 1}}
            if change == "inventory":
                receipt["test_inventory"] = ["test:elsewhere"]
            if change == "prefix":
                rows[0]["step"] = {**steps[0], "args": [True]}
            if change == "point":
                rows[1]["step"] = {**observed_step, "expect": {"return": True}}
            if change == "advisory":
                rows[1]["status"] = "unjudged"
            if change == "wrong_observation":
                rows[1]["observed"] = {"return": True}
            if change == "interrupted":
                rows[0]["status"] = "interrupted"
            if change == "kwargs_order":
                rows[0]["step"] = {
                    **steps[0],
                    "kwargs": dict(reversed(steps[0]["kwargs"].items())),
                }
            if change == "mapping_order":
                rows[0]["step"] = {**steps[0], "args": [{"beta": 2, "alpha": 1}]}
            if change == "duplicate":
                rows.append(rows[1])
        put(target / "observations.json", receipt)
    if change == "transport":
        decision.update(code="interface:transport")
        decision.pop("candidate")
        decision.pop("selected")
    if change == "receipt":
        decision["gained"] = []
    if change == "basis":
        decision["baseline"] = sha("unrelated source")
    put(attempt / "decision.json", decision)
    put(
        folder / "build.json",
        {
            "attempts": [decision],
            "observer_sha256": {
                "run.py": sha(
                    "different observer" if change == "observer" else "observer"
                )
            },
        },
    )
    metadata = {
        "run_id": name,
        "project_id": "sample",
        "family_id": "ordinary",
        "split": "development",
        "mode": "scripted",
        "entrypoint": "build",
        "execution_roots": ["run"],
        "inputs": ["run/brief.json"],
        "provenance": "provenance.json",
    }
    path = tmp / name / "case.json"
    put(path, metadata)
    record = record_run.pack(raw, path, bundle)
    ref = {
        "run_id": name,
        "case_sha256": claims.digest(record["case"]),
        "inventory_sha256": claims.digest(record["artifacts"]),
        "event": "run:receiver_attempt:1",
        "point": key,
    }
    return {
        "format": claims.FORMAT,
        "source": ref,
        "label": "resolved_point",
        "hypothesis": "Why did the value differ?",
        "proposed_significance": "Check the same operation after another update.",
        "recipient": None,
    }, bundle


@pytest.mark.parametrize(
    ("before", "after", "label"),
    [
        ("contradicted", "passed", "resolved_point"),
        ("passed", "contradicted", "lost_point"),
        ("passed", "passed", "preserved_point"),
        ("contradicted", "contradicted", "persistent_contradiction"),
    ],
)
def test_scoped_delta_can_describe_a_rolled_back_candidate(
    tmp_path, before, after, label
):
    claim, bundle = case(tmp_path, before=before, after=after, selected=False)
    result = claims.check({**claim, "label": label}, bundle)
    source = result["source"]
    assert source["label"] == label and source["candidate_selected"] is False
    assert source["before"]["status"] == before and source["after"]["status"] == after
    assert source["evidence"]["reply"] and source["evidence"]["request"]
    assert (
        result["hypothesis"]["standing"]
        == result["proposed_significance"]["standing"]
        == "advisory"
    )
    assert result["effect_of_exposure"] == "undetermined" and result["transfer"] == {
        "standing": "not_rechecked"
    }


@pytest.mark.parametrize(
    "change",
    [
        "inventory",
        "point",
        "prefix",
        "observer",
        "basis",
        "transport",
        "receipt",
        "duplicate",
        "advisory",
        "wrong_observation",
        "interrupted",
        "kwargs_order",
        "mapping_order",
        "test_contents",
    ],
)
def test_fault_or_different_constraint_cannot_warrant_resolution(tmp_path, change):
    claim, bundle = case(tmp_path, change=change)
    with pytest.raises(ValueError, match="derived 'undetermined'"):
        claims.check(claim, bundle)
    result = claims.check({**claim, "label": "undetermined"}, bundle)
    assert result["source"]["reason"] and "after" not in result["source"]


def test_unknown_advisory_and_recipient(tmp_path):
    claim, bundle = case(tmp_path)
    other, target = case(tmp_path, "two", before="passed", after="passed")
    for edit in ({"point": "another:domain"}, {"point": None}):
        note = {**claim, "source": {**claim["source"], **edit}, "label": "undetermined"}
        assert claims.check(note, bundle)["source"]["family"] == "unknown"
    transferred = claims.check({**claim, "recipient": other["source"]}, bundle, target)
    assert transferred["transfer"]["standing"] == "same_declared_point_rechecked"
    assert transferred["transfer"]["recipient"]["label"] == "preserved_point"
    assert transferred["effect_of_exposure"] == "undetermined"
    with pytest.raises(ValueError, match="recheck itself"):
        claims.check({**claim, "recipient": claim["source"]}, bundle, bundle)
    with pytest.raises(ValueError, match="different run inventory"):
        claims.check(claim, target)
    wrong = copy.deepcopy(claim)
    wrong["source"]["inventory_sha256"] = sha("invented")
    with pytest.raises(ValueError, match="different run inventory"):
        claims.check(wrong, bundle)
    path = bundle / "raw/run/attempt_01/reply.txt"
    put(path, "different evidence")
    with pytest.raises(ValueError, match="record differs"):
        claims.check(claim, bundle)


def test_constraint_identity_preserves_argument_order_and_outcome_equality(tmp_path):
    claim, bundle = case(tmp_path)
    ordered, recipient = case(tmp_path, "ordered", change="ordered_variant")
    result = claims.check({**claim, "recipient": ordered["source"]}, bundle, recipient)
    assert (
        result["source"]["constraint_sha256"]
        != result["transfer"]["recipient"]["constraint_sha256"]
    )
    assert result["transfer"]["standing"] == "correspondence_unverified"
    mapping, sample = case(tmp_path, "result", change="mapping_result")
    assert claims.check(mapping, sample)["source"]["after"]["status"] == "passed"
