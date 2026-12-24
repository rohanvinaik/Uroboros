"""Project one candidate's receiver observations into an optional writer hint.

project(observations, histories) takes the complete observer receipt for one
source and the corresponding compiled contract histories. Its output has no
authority over selection, method scope, or the next candidate's body.
"""

import json

from . import receiver_specification


def _status(row, step):
    """Accept only observed calls identified by the same compiled source step."""
    if not row or json.dumps(row.get("step")) != json.dumps(step):
        return None
    actual = row.get("observed")
    if not isinstance(actual, dict) or set(actual) not in ({"return"}, {"raises"}):
        return None
    status = row.get("status")
    if "expect" in step and status in ("passed", "contradicted"):
        return status
    if "expect" not in step and status == "unjudged" and "return" in actual:
        return status
    return None


def _classify(history_id, steps, rows):
    methods = []
    judged = False
    for i, step in enumerate(steps):
        row = rows.get(f"{history_id}:{i}")
        status = _status(row, step)
        if status is None:
            break
        methods.append(step["method"])
        if status == "contradicted":
            return (
                "contradiction",
                methods,
                {k: row[k] for k in ("id", "step", "observed")},
            )
        judged |= status == "passed"
    else:
        if judged and len(rows) == len(steps):
            return "control", methods, None
    return "incomplete", [], None


def project(observations, histories, *, basis=None, source_sha256=None):
    """Return a source-linked advisory, or an abstention with its missing basis."""
    if observations.get("code") != "interface:observed":
        return {"standing": "abstained", "code": "focus:unobserved"}
    by_history = {}
    for row in observations["rows"]:
        key = row["id"]
        if key.startswith("history:"):
            group = by_history.setdefault(key.rpartition(":")[0], {})
            group[key] = None if key in group else row

    # A matrix of another contract or source, or one that could not be measured, authorizes no witness. The
    # contradiction the observer executed stays visible in execution order, as when no basis is supplied.
    attested = basis is not None and receiver_specification.attests(basis, histories, source_sha256)
    preferred = receiver_specification.checked_witness(basis) if attested else None
    selection = "checked_cover" if preferred else "execution_order"
    basis = basis if attested else None
    controls, control_methods, first_failure = [], set(), None
    for i, history in enumerate(histories):
        key = f"history:{i}"
        kind, methods, failure = _classify(
            key, history["steps"], by_history.get(key, {})
        )
        if kind == "control" and basis is not None:
            rows = by_history[key]
            if any(rows[f"{key}:{i}"].get("prefix_length") != i + 1 or
                   ("expect" in step and json.dumps(rows[f"{key}:{i}"]["observed"], sort_keys=True) !=
                    json.dumps(step["expect"], sort_keys=True)) for i, step in enumerate(history["steps"])):
                continue
        if kind == "control":
            controls.append(key)
            control_methods.update(methods)
        elif kind == "contradiction" and not preferred and first_failure is None:
            first_failure = methods, failure
    if preferred:
        witness = preferred
        key = witness["id"]
        bucket = by_history.get(key.rpartition(":")[0], {})
        row = bucket.get(key)
        if (_status(row, witness["prefix"][-1]) == "contradicted"
                and json.dumps(row["observed"], sort_keys=True) == json.dumps(witness["observed"], sort_keys=True)):
            first_failure = ([step["method"] for step in witness["prefix"]],
                             {k: row[k] for k in ("id", "step", "observed")})
    if first_failure is None:
        return {"standing": "abstained", "code": "focus:no_checked_contradiction"}
    if not controls:
        return {"standing": "abstained", "code": "focus:no_passing_history"}
    prefix, failure = first_failure
    distinct = [name for name in dict.fromkeys(prefix) if name not in control_methods]
    if not distinct:
        return {"standing": "abstained", "code": "focus:no_distinguishing_method"}
    target = ", ".join(distinct[:3])
    if len(target) > 96:
        target = "the listed methods"
    return {
        "standing": "advisory",
        "code": "focus:prefix_contrast",
        "selection": selection,
        "failing_call": failure,
        "control_histories": controls,
        "distinguishing_methods": distinct,
        "writer_hint": (
            f"Start with {target}. These calls occur before or at the disagreement and are absent "
            "from complete passing histories. Trace what the failing call needs. Try one targeted "
            "edit, changing coupled methods together if needed, and rerun the passing histories."
        ),
    }
