"""Finite pre-code specification complexity for declared receiver histories.

A point rival changes one fixed return/raise at one public call prefix. The
representative changes a return to a named exception or an exception to None.
All other outcomes at that point have the same kill column. One test runs one
declared history and judges only its explicit expectations. Minimum set cover
of these columns is sigma for this policy. Arguments preserve dictionary and
keyword order. Returned mappings use the stock observer's unordered key/value
comparison. No claim is made about unlisted inputs, tests or program mutations.
"""

import hashlib
import itertools
import json
import math
import re

from uroboros.harness.state_contract import (
    HANDLE_ACTION,
    PUBLIC_CALL_FIELDS,
    capture_attested,
    check_expectation,
    check_handle_step,
    observed_verdict,
    outcome_channel,
    outcome_verdict,
    step_identity,
    unencoded_return,
)

POLICY = "declared_receiver_point_outcome_v1"
_MAX_HISTORIES = 128
_MAX_STEPS = 2048
_MAX_DEPTH = 128
_MAX_PREFIX_BYTES = 2_000_000


def _wire(value, *, sort=False):
    return json.dumps(
        value, ensure_ascii=True, allow_nan=False, sort_keys=sort, separators=(",", ":")
    )


def _unknown(reason):
    return {
        "standing": "unknown",
        "sigma": None,
        "lower": None,
        "upper": None,
        "chosen_histories": [],
        "eligible_witness_ids": [],
        "distinctions": None,
        "reason": reason,
    }


def _json_value(value, budget, depth=0):
    budget[0] -= 1
    if budget[0] < 0 or depth > 24:
        raise ValueError("value_budget")
    kind = type(value)
    if value is None or kind is bool:
        return
    if (
        kind is str
        and len(value) <= 8192
        or kind is int
        and value.bit_length() <= 4096
        or kind is float
        and math.isfinite(value)
    ):
        if kind is str:
            budget[1] -= len(value)
            if budget[1] < 0:
                raise ValueError("value_budget")
        return
    if kind is list:
        for item in value:
            _json_value(item, budget, depth + 1)
        return
    if kind is dict:
        for key, item in value.items():
            if type(key) is not str or len(key) > 8192:
                raise ValueError("value")
            _json_value(item, budget, depth + 1)
        return
    raise ValueError("value")


def _outcome(outcome):
    if type(outcome) is not dict:
        return False
    return (
        set(outcome) in ({"return"}, {"projected"})
        or set(outcome) == {"raises"}
        and isinstance(outcome["raises"], str)
        and outcome["raises"].isidentifier()
    )


def _point_rival(expect):
    if "all_of" in expect:
        return next((rival for member in expect["all_of"] if (rival := _point_rival(member)) is not None), None)
    if "any_of" not in expect:
        return {"raises": "AssertionError"} if "return" in expect else {"return": None}
    domain = expect.get("domain")
    if domain is None:
        # A fresh exception name witnesses the complement of any finite set.
        names = {item["raises"] for item in expect["any_of"] if "raises" in item}
        name = "ReceiverPointRival"
        while name in names:
            name += "_"
        return {"raises": name}
    return next((member for member in domain if outcome_verdict(member, expect) == "contradicted"), None)


def _args(call):
    args, kwargs = call.get("args", []), call.get("kwargs", {})
    if type(args) is not list or type(kwargs) is not dict:
        raise ValueError("arguments")
    return args, kwargs


def _step_basis(step: dict, captures: set[str]) -> tuple[str, dict, str]:
    if step.keys() - {
        "method",
        "args",
        "kwargs",
        "source",
        "expect",
        *PUBLIC_CALL_FIELDS,
    }:
        raise ValueError("call")
    name = step.get("method")
    if type(name) is not str or not (name.isidentifier() or name == HANDLE_ACTION):
        raise ValueError("call")
    origin = step.get("source")
    if "args" not in step or type(origin) is not dict or not origin:
        raise ValueError("source_or_arguments")
    _, kwargs = _args(step)
    action = check_handle_step(step, captures, normalized=True)
    wire = _wire(step_identity(action if action is not None else {**step, "kwargs": kwargs}))
    return name, origin, wire


def _matrix(histories, method):
    if type(histories) is not list or len(histories) > _MAX_HISTORIES:
        raise ValueError("history_budget_or_shape")
    _json_value(histories, [64_000, _MAX_PREFIX_BYTES])
    witnesses, columns, rows = {}, {}, {}
    prefix_bytes = steps_count = 0
    basis = hashlib.sha256()
    origins = {}
    for h, history in enumerate(histories):
        if type(history) is not dict or history.keys() - {
            "steps",
            "construct",
            "construct_source",
        }:
            raise ValueError("history")
        steps = history.get("steps")
        if type(steps) is not list or not steps or len(steps) > _MAX_DEPTH:
            raise ValueError("history_depth_or_shape")
        steps_count += len(steps)
        if steps_count > _MAX_STEPS:
            raise ValueError("step_budget")
        construct = history.get("construct", {})
        if type(construct) is not dict or construct.keys() - {"args", "kwargs"}:
            raise ValueError("constructor")
        args, kwargs = _args(construct)
        constructor = {"args": args, "kwargs": kwargs}
        prefix = [_wire([args, kwargs])]
        witness_cost = len(prefix[0])
        row = rows[f"history:{h}"] = set()
        in_scope = method is None or method == "__init__"
        captures = set()
        for i, step in enumerate(steps):
            if type(step) is not dict:
                raise ValueError("call")
            name, origin, wire = _step_basis(step, captures)
            prefix.append(wire)
            witness_cost += len(_wire(step))
            in_scope |= name != HANDLE_ACTION and name == method
            if "expect" not in step:
                continue
            expect = step.get("expect")
            check_expectation(expect, step)
            key = (*prefix, _wire(expect, sort=True)) if expect.keys() & {"any_of", "all_of"} else tuple(prefix)
            witness = f"history:{h}:{i}"
            point, expected = origins.setdefault(
                key, (witness, _wire(expect, sort=True))
            )
            if expected != _wire(expect, sort=True):
                raise ValueError("conflicting_declared_outcomes")
            if not in_scope:
                continue
            prefix_bytes += witness_cost
            if prefix_bytes > _MAX_PREFIX_BYTES:
                raise ValueError("prefix_budget")
            witnesses[witness] = {
                "point": point,
                "construct": constructor,
                "prefix": steps[: i + 1],
                "source": origin,
                "expect": expect,
            }
            row.add(point)
            columns.setdefault(point, []).append(witness)
        basis.update(_wire(history).encode() + b"\0")
    if not origins:
        raise ValueError("no_declared_expectations")
    return rows, columns, witnesses, basis.hexdigest()


def _cover(rows, points, eligible, budget):
    """A constructive upper bound plus exhaustive smaller cardinalities when necessary."""
    target = set(points)
    sets = {h: group & target for h, group in rows.items() if group & target}
    chosen, remaining = [], set(target)
    while remaining:
        best = max(sets, key=lambda h: len(remaining & sets[h]))
        chosen.append(best)
        remaining -= sets[best]
    largest = max(map(len, sets.values()), default=0)
    lower = (len(target) + largest - 1) // largest if largest else 0
    first_lower = lower
    checked = 0
    while lower < len(chosen):
        for combination in itertools.combinations(sets, lower):
            if checked >= budget:
                break
            checked += 1
            if set().union(*(sets[h] for h in combination)) == target:
                chosen = list(combination)
                break
        else:
            lower += 1
            continue
        break
    exact = lower == len(chosen)
    return {
        "standing": "exact" if exact else "bounded",
        "sigma": lower if exact else None,
        "lower": lower,
        "upper": len(chosen),
        "chosen_histories": chosen,
        "distinctions": len(target),
        "eligible_witness_ids": list(eligible),
        "certificate": {
            "largest_row_cardinality": largest,
            "counting_lower_bound": first_lower,
            "subsets_examined": checked,
        },
    }


def selects(receipt):
    """Whether a receipt measured the declared histories and can therefore choose among their contradictions."""
    return isinstance(receipt, dict) and receipt.get("basis_sha256") is not None


def attests(receipt, histories, source_sha256=None):
    """Whether a receipt measured these exact histories, and this exact source when a digest is supplied.

    A matrix of another contract, or of another source's observations, names witnesses that do not belong
    to the rows being rendered; it can authorize nothing here."""
    if not selects(receipt):
        return False
    try:
        expected = measure(histories)["basis_sha256"]
    except (ValueError, TypeError, RecursionError, OverflowError):
        return False
    return expected == receipt["basis_sha256"] and (
        source_sha256 is None or receipt.get("source_sha256") == source_sha256
    )


def checked_witness(receipt):
    """Select a contradicted, source-bound observation from the chosen residual cover."""
    residual = receipt.get("residual") or {}
    if residual.get("standing") not in {"exact", "bounded"} or not receipt.get("source_sha256"):
        return None
    for history in residual["chosen_histories"]:
        candidates = [key for key in residual["eligible_witness_ids"]
                      if key.rpartition(":")[0] == history and receipt["witnesses"][key].get("status") == "contradicted"
                      and "observed" in receipt["witnesses"][key]]
        if candidates:
            key = min(candidates, key=lambda item: len(receipt["witnesses"][item]["prefix"]))
            return {"id": key, "source_sha256": receipt["source_sha256"], **receipt["witnesses"][key]}
    return None


def _same_step(actual, declared):
    if type(actual) is not dict or actual.keys() != declared.keys():
        return False
    for key in declared:
        ordered = key in {"args", "kwargs"}
        if _wire(actual[key], sort=not ordered) != _wire(
            declared[key], sort=not ordered
        ):
            return False
    return True


def _observations(receipt, histories, witnesses):
    statuses = {}
    if not isinstance(receipt, dict) or receipt.get("code") != "interface:observed":
        return statuses
    rows = receipt.get("rows")
    if type(rows) is not list or len(rows) > 65536:
        return statuses
    by_id = {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("id"), str):
            key = row["id"]
            by_id[key] = None if key in by_id else row
    for h, history in enumerate(histories):
        for i, step in enumerate(history["steps"]):
            key = f"history:{h}:{i}"
            row = by_id.get(key)
            if (
                not row
                or row.get("prefix_length") != i + 1
                or not _same_step(row.get("step"), step)
            ):
                break
            actual = row.get("observed")
            channel = outcome_channel(step)
            if unencoded_return(row):
                verdict = observed_verdict(row)
                if verdict == "unjudged" and "expect" not in step and (
                    "return_kind" in row or capture_attested(row, step)
                ):
                    continue
                if key in witnesses and verdict == "contradicted":
                    statuses[key] = (verdict, actual)
                    continue
                break
            if not _outcome(actual) or set(actual) not in ({channel}, {"raises"}):
                if "expect" not in step and row.get("status") == "unjudged" and capture_attested(row, step):
                    continue
                break
            _json_value(actual, [64_000, _MAX_PREFIX_BYTES])
            if "expect" not in step:
                if row.get("status") != "unjudged" or channel not in actual:
                    break
                continue
            status = outcome_verdict(actual, step["expect"])
            if row.get("status") != status:
                break
            if key in witnesses:
                statuses[key] = (status, actual)
    return statuses


def measure(
    histories,
    observations=None,
    *,
    source_sha256=None,
    method=None,
    search_budget=20_000,
):
    """Measure confirmed histories, optionally projecting onto this source's observed contradictions.

    The caller supplies the original histories, the paired candidate observation
    receipt and its measured source digest. A method scope includes downstream
    observations after that method occurs on the same receiver.
    """
    result = {
        "policy": POLICY,
        "scope_method": method,
        "basis_sha256": None,
        "source_sha256": source_sha256,
        "witnesses": {},
        "point_rivals": {},
        "history_matrix": {},
        "residual": None,
        "observation_counts": None,
        "measurement": "not_supplied",
    }
    try:
        if type(search_budget) is not int or not 0 <= search_budget <= 100_000:
            raise ValueError("search_budget")
        if method is not None and (
            type(method) is not str or not method.isidentifier()
        ):
            raise ValueError("method")
        rows, columns, witnesses, basis = _matrix(histories, method)
    except (ValueError, TypeError, RecursionError, OverflowError) as error:
        result["full"] = _unknown(str(error))
        if observations is not None:
            result.update(
                residual=_unknown("unavailable_contract"), measurement="unobserved"
            )
        return result
    result.update(
        basis_sha256=basis,
        witnesses=witnesses,
        point_rivals={
            point: _point_rival(witnesses[point]["expect"])
            for point in columns
        },
        history_matrix={k: sorted(v) for k, v in rows.items()},
        full=_cover(rows, columns, witnesses, search_budget),
    )
    if observations is None:
        return result
    stamp = observations.get("receiver_execution") if isinstance(observations, dict) else None
    if stamp is not None:
        from .interface_repair import _exact_execution

        measured_source = stamp.get("source_sha256") if isinstance(stamp, dict) else None
        claimed = measured_source if source_sha256 is None else source_sha256
        scoped = isinstance(stamp, dict) and _exact_execution(
            observations, claimed, histories, stamp.get("observer_sha256"),
        )
    else:
        # Historical observation receipts had only caller-supplied identities.
        claimed, scoped = source_sha256, True
    if (
        scoped and isinstance(claimed, str)
        and re.fullmatch(r"[0-9a-f]{64}", claimed)
        and isinstance(observations, dict)
        and observations.get("source_sha256", claimed) == claimed
        and observations.get("basis_sha256", basis) == basis
    ):
        result["source_sha256"] = claimed
        try:
            statuses = _observations(observations, histories, witnesses)
        except (ValueError, TypeError, RecursionError, OverflowError):
            statuses = {}
    else:
        statuses = {}
        if stamp is not None:
            result["source_sha256"] = None
    for key, (status, actual) in statuses.items():
        witnesses[key].update(status=status, observed=actual)
    states, eligible = {}, []
    for point, origins in columns.items():
        seen = {statuses[key][0] for key in origins if key in statuses}
        states[point] = seen.pop() if len(seen) == 1 else "unknown"
        if states[point] == "contradicted":
            eligible.extend(
                key
                for key in origins
                if key in statuses and statuses[key][0] == "contradicted"
            )
    counts = {
        status: list(states.values()).count(status)
        for status in ("passed", "contradicted", "unknown")
    }
    unknown = [point for point in states if states[point] == "unknown"]
    faults = [point for point in states if states[point] == "contradicted"]
    measured = counts["passed"] + counts["contradicted"]
    # A declared duplicate prefix can contribute to the pre-code cover. Only
    # the occurrence actually observed contradicting this source can teach its repair.
    observed_rows = {history: set() for history in rows}
    for key in eligible:
        observed_rows[key.rpartition(":")[0]].add(witnesses[key]["point"])
    result.update(
        observation_counts=counts,
        unknown_points=unknown,
        measurement=(
            "unobserved"
            if unknown and not measured
            else "partial"
            if unknown
            else "complete"
        ),
        residual=(
            _unknown("no_judged_observations")
            if unknown and not measured
            else _cover(observed_rows, faults, eligible, search_budget)
        ),
    )
    return result
