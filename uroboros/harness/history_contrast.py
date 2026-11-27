"""Project one candidate's receiver observations into an optional writer hint.

project(observations, histories) takes the complete observer receipt for one
source and the corresponding compiled contract histories. Its output has no
authority over selection, method scope, or the next candidate's body.
"""

import json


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


def project(observations, histories):
    """Return a source-linked advisory, or an abstention with its missing basis."""
    if observations.get("code") != "interface:observed":
        return {"standing": "abstained", "code": "focus:unobserved"}
    by_history = {}
    for row in observations["rows"]:
        key = row["id"]
        if key.startswith("history:"):
            group = by_history.setdefault(key.rpartition(":")[0], {})
            group[key] = None if key in group else row

    controls, control_methods, first_failure = [], set(), None
    for i, history in enumerate(histories):
        key = f"history:{i}"
        kind, methods, failure = _classify(
            key, history["steps"], by_history.get(key, {})
        )
        if kind == "control":
            controls.append(key)
            control_methods.update(methods)
        elif kind == "contradiction" and first_failure is None:
            first_failure = methods, failure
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
        "failing_call": failure,
        "control_histories": controls,
        "distinguishing_methods": distinct,
        "writer_hint": (
            f"Start with {target}. These calls occur before or at the disagreement and are absent "
            "from complete passing histories. Trace what the failing call needs. Try one targeted "
            "edit, changing coupled methods together if needed, and rerun the passing histories."
        ),
    }
