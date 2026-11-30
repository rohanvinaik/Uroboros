"""Project exact receiver observations into scoped selection facts.

An authored prefix is a conjunction of its specified checks and the execution
of its unjudged setup. The projection does not assign a cause to any later
outcome. A discovered supplied test retains its own complete verdict.
"""

import json

from . import interface_repair, interface_transition, state_contract

POLICY = "receiver_selection_progress/1"


def setup_completed(row, step):
    """Recognize execution of an unjudged setup without asserting its return value."""
    observed = row.get("observed")
    return row.get("status") == "unjudged" and isinstance(observed, dict) and (
        set(observed) == {state_contract.outcome_channel(step)}
        or "projection" not in step and step["method"] != "@set_item"
        and set(observed) == {"unsupported_type"} and isinstance(observed["unsupported_type"], str)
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
            if (
                row is None
                or type(row.get("prefix_length")) is not int
                or row["prefix_length"] != index + 1
                or json.dumps(row.get("step"), ensure_ascii=False) != json.dumps(step, ensure_ascii=False)
                or not isinstance(row.get("observed"), dict)
            ):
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
                and state_contract._json(row["observed"]) == state_contract._json(step["expect"])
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


def ready(projection, histories):
    """Delivery requires every authored judgment and successful setup in each history."""
    return projection is not None and all(
        f"history:{number}" in projection["runnable"] and all(
            f"history:{number}:{index}" in projection["completed_steps"] for index in range(len(history["steps"]))
        )
        for number, history in enumerate(histories) if history["steps"]
    )


def compare(before, after, transition, histories, observer):
    """Return a scoped progress receipt for two observations on one frozen basis."""
    basis = transition["basis"]
    baseline, candidate = transition["baseline"], transition["candidate"]
    old = project(before, baseline, histories, observer)
    new = project(after, candidate, histories, observer)
    receipt = {"policy": POLICY, "baseline": baseline, "candidate": candidate, "behavior_basis": basis,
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
    return {**receipt, "code": "receiver_progress:checked", "progress": bool(gained or runnable or tests),
            "preserved": not any(lost.values()), **lost,
            "completed_prefix_gains": gained, "constructor_progress": runnable,
            "standalone_test_gains": tests,
            "raw_gains_outside_complete_prefixes": sorted(new["raw"] - old["raw"] - set(gained))}
