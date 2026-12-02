"""Project exact receiver observations into scoped selection facts.

An authored prefix is a conjunction of its specified checks and the execution
of its unjudged setup. The projection does not assign a cause to any later
outcome. A discovered supplied test retains its own complete verdict.
``reached`` joins source-bound observations to enrolled opening obligations.
"""

from ..semantics.relational_contract import is_outcome
from . import (
    interface_repair,
    interface_transition,
    receiver_public_trial,
    receiver_semantic,
    state_contract,
)

POLICY = "receiver_selection_progress/1"
CURRENT = "receiver_selection_progress/2"


def setup_completed(row, step):
    """Recognize execution of an unjudged setup without asserting its return value."""
    observed = row.get("observed")
    return row.get("status") == "unjudged" and isinstance(observed, dict) and (
        set(observed) == {state_contract.outcome_channel(step)}
        or "projection" not in step and step["method"] != "@set_item"
        and state_contract.unencoded_return(row)
    )


def project(measured, source, histories, observer):
    """Return reached constructor boundaries, complete check IDs and suite passes."""
    if not interface_repair._exact_execution(measured, source, histories, observer):
        return None
    rows = interface_transition._index(measured)
    inventory = sorted(measured["test_inventory"])
    if rows is None or len(inventory) != len(set(inventory)) or set(inventory) != {
        key for key in rows if key.startswith("test:")
    }:
        return None
    completed, runnable, interrupted, completed_steps = set(), set(), set(), set()
    for number, history in enumerate(histories):
        scope = f"history:{number}"
        initial = rows.get(f"{scope}:init")
        if initial is not None:
            if initial["status"] == "error":
                interrupted.add(scope)
            continue
        for index, step in enumerate(history["steps"]):
            key = f"{scope}:{index}"
            row = rows.get(key)
            if not receiver_public_trial.row_matches(row, step, index) or not isinstance(row.get("observed"), dict):
                break
            # A row produced after construction establishes that boundary
            # even if the call itself raised or its projection was unavailable.
            if index == 0:
                runnable.add(scope)
            if "expect" not in step:
                if not setup_completed(row, step):
                    break
            elif (
                row["status"] == "passed"
                and state_contract.outcome_verdict(row["observed"], step["expect"]) == "passed"
            ):
                completed.add(key)
            else:
                break
            completed_steps.add(key)
    tests = {key for key in inventory if rows[key]["status"] == "passed"}
    raw = {key for key, row in rows.items() if row["status"] == "passed"} - tests
    return {"completed": completed, "runnable": runnable, "interrupted": interrupted,
            "tests": tests, "inventory": inventory, "raw": raw, "completed_steps": completed_steps}


def losses(old, new):
    """Report the exact protected observations the successor no longer establishes."""
    return {
        "completed_prefix_losses": sorted(old["completed"] - new["completed"]),
        "runnable_boundary_losses": sorted(old["runnable"] - new["runnable"]),
        "standalone_test_losses": sorted(old["tests"] - new["tests"]),
    }


def _observed_blocker(scope, steps, projection, rows):
    if scope in projection["interrupted"]:
        return f"{scope}:init"
    for index, step in enumerate(steps):
        key = f"{scope}:{index}"
        if key in projection["completed_steps"]:
            continue
        row = rows.get(key)
        if not receiver_public_trial.row_matches(row, step, index):
            return None
        if state_contract.unencoded_return(row):
            return key if state_contract.observed_verdict(row) == "contradicted" else None
        observed = row.get("observed")
        if not is_outcome(observed) or set(observed) not in ({"raises"}, {state_contract.outcome_channel(step)}):
            return None
        if "expect" in step:
            return key if row["status"] == "contradicted" and state_contract.outcome_verdict(observed, step["expect"]) == "contradicted" else None
        return key if row["status"] == "interrupted" and "raises" in observed else None
    return None


def _loss_evidence(removed, projection, candidate, histories):
    """Classify lost proof by the first observed blocker of its original prefix."""
    rows = interface_transition._index(candidate)
    blockers = {f"history:{number}": _observed_blocker(f"history:{number}", history["steps"], projection, rows)
                for number, history in enumerate(histories)}
    witnessed = {
        "completed_prefix_losses": {key: blockers[key.rsplit(":", 1)[0]] for key in removed["completed_prefix_losses"]
                                    if blockers[key.rsplit(":", 1)[0]] is not None},
        "runnable_boundary_losses": {key: f"{key}:init" for key in removed["runnable_boundary_losses"]
                                     if key in projection["interrupted"]},
        "standalone_test_losses": {key: key for key in removed["standalone_test_losses"]
                                   if rows[key]["status"] == "contradicted"},
    }
    return {"checked_losses": witnessed,
            "unavailable": {channel: sorted(set(ids) - witnessed[channel].keys()) for channel, ids in removed.items()}}


def checked_loss(progress):
    return any(progress.get("checked_losses", {}).values())


def ready(projection, histories):
    """Delivery requires every authored judgment and successful setup in each history."""
    return projection is not None and all(
        f"history:{number}" in projection["runnable"] and all(
            f"history:{number}:{index}" in projection["completed_steps"] for index in range(len(history["steps"]))
        )
        for number, history in enumerate(histories) if history["steps"]
    )


def reached(links, measured, source, histories, observer, behavior_basis, authority, *, observer_basis, tried=(),
            public_plan=None, tried_public=()):
    """Return a checked prerequisite or reached contradiction and its allowed edit scope."""
    if measured.get("semantic_execution") != receiver_semantic.execution_receipt(source, observer_basis, behavior_basis, histories):
        return None
    projection = project(measured, source, histories, observer)
    if projection is None:
        return None
    rows = interface_transition._index(measured)
    for row, link in links.items():
        _, index, point = row.split(":")
        boundary = f"history:{index}"
        point = int(point)
        step = histories[int(index)]["steps"][point]
        if step["source"].get("basis") != authority:
            continue
        observation = rows.get(row)
        standing = "contradiction"
        if boundary not in projection["runnable"]:
            observation = rows.get(boundary + ":init")
            if not observation or observation.get("status") != "error":
                continue
            standing = "prerequisite"
            cone = ["__init__"]
        else:
            prefix = {f"{boundary}:{i}" for i in range(point)}
            if not receiver_public_trial.row_matches(observation, step, point) or not prefix <= projection["completed_steps"]:
                continue
            verdict = state_contract.observed_verdict(observation)
            if verdict not in {"contradicted", "interrupted"}:
                continue
            if verdict == "contradicted" and not state_contract.unencoded_return(observation):
                observed = observation.get("observed")
                if (not is_outcome(observed) or set(observed) not in ({state_contract.outcome_channel(step)}, {"raises"})
                        or "expect" not in step or state_contract.outcome_verdict(observed, step["expect"]) != "contradicted"):
                    continue
            cone = link["cone"]
            if verdict == "interrupted":
                if "raises" not in observation.get("observed", {}):
                    continue
                standing = "prerequisite"
                cone = [step["method"]]
        warrant = {"type": "checked_opening_relation", "basis": authority, "behavior_basis": behavior_basis,
                "source_sha256": source, "observer_sha256": observer, "standing": standing, "row": observation["id"],
                "link": link, "scope": cone, "observation": observation,
                "protected": sorted(projection["completed"] | projection["tests"])}
        if public_plan is None:
            if (source, tuple(cone)) not in tried:
                return warrant
            continue
        warrant["public_site"] = receiver_public_trial.site(
            observation["id"], link, histories, prerequisite=cone if standing == "prerequisite" else None,
        )
        if receiver_public_trial.issued_key(warrant) in tried_public:
            continue
        if standing == "contradiction" and (comparison := receiver_public_trial.comparison(
            public_plan, row, link, histories, observation, projection,
        )) is not None:
            if comparison["requirement_matches"] is not False:
                continue
            warrant["checked_trial"] = comparison
        return warrant
    return None


def compare(before, after, transition, histories, observer, *, policy=POLICY):
    """Return a scoped progress receipt for two observations on one frozen basis."""
    basis = transition["basis"]
    baseline, candidate = transition["baseline"], transition["candidate"]
    old = project(before, baseline, histories, observer)
    new = project(after, candidate, histories, observer)
    receipt = {"policy": policy, "baseline": baseline, "candidate": candidate, "behavior_basis": basis,
               "baseline_observation": transition["baseline_observation"],
               "candidate_observation": transition["candidate_observation"]}
    if (
        not basis or basis != transition["candidate_basis"] or old is None or new is None
        or old["inventory"] != new["inventory"]
        or transition["baseline_observation"] != interface_transition._receipt_sha256(before)
        or transition["candidate_observation"] != interface_transition._receipt_sha256(after)
    ):
        return {**receipt, "code": "receiver_progress:unavailable", "progress": False, "preserved": False}
    gained = sorted(new["completed"] - old["completed"])
    runnable = sorted(new["runnable"] & old["interrupted"])
    tests = sorted(new["tests"] - old["tests"])
    lost = losses(old, new)
    if policy == CURRENT:
        receipt.update(_loss_evidence(lost, new, after, histories))
    return {**receipt, "code": "receiver_progress:checked", "progress": bool(gained or runnable or tests),
            "preserved": not any(lost.values()), **lost,
            "completed_prefix_gains": gained, "constructor_progress": runnable,
            "standalone_test_gains": tests,
            "raw_gains_outside_complete_prefixes": sorted(new["raw"] - old["raw"] - set(gained))}
