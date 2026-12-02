"""Join an enrolled public trial to the exact reached Python outcome.

The normative expectation stays on the seated law. Rival fit describes only
the measured implementation at this site and expires on a changed source.
"""

from ..semantics.relational_contract import same_outcome
from . import semantic_contract, semantic_questions, state_contract


def row_matches(row, step, point):
    """Bind an observed row to the exact ordered call and integer prefix length."""
    return (
        isinstance(row, dict)
        and type(row.get("prefix_length")) is int
        and row["prefix_length"] == point + 1
        and semantic_contract._wire(row.get("step")) == semantic_contract._wire(step)
    )


def site(row_id, link, histories, *, prerequisite=None):
    _, index, position = row_id.split(":")
    history = histories[int(index)]
    point = -1 if position == "init" else int(position)
    key = semantic_questions.execution_keys(history, point)[-1]
    return {"prefix_sha256": key, "law": link["law"]} if prerequisite is None else {
        "prefix_sha256": key, "prerequisite": prerequisite,
    }


def issued_key(warrant):
    return (warrant["source_sha256"], warrant["behavior_basis"], state_contract._json(warrant["public_site"]))


def _prefix(history, point, terminal=None):
    if terminal is not None:
        history = {**history, "steps": [*history["steps"][:point], terminal]}
    return semantic_questions.execution_keys(history, point)[-1]


def comparison(plan, row_id, link, histories, row, projection):
    """Return one planned terminal comparison, including unavailable standing."""
    name = link["history"]
    selected = plan["comparisons"].get(name)
    if not selected:
        return None
    trace = plan["traces"][name]
    _, index, position = row_id.split(":")
    point = int(position)
    history = histories[int(index)]
    if point != len(trace["steps"]) - 1:
        return None
    step = history["steps"][point]
    retained = trace["steps"][point]
    call_key = _prefix(history, point)
    if (call_key != _prefix(trace, point)
            or not same_outcome(step["expect"], retained["expect"])):
        return None
    operator = plan["relation"]["operators"][name.partition(":")[0]]
    alternatives = operator["alternatives"]
    rivals = {rival: alternatives[rival]["expect"] for rival in selected
              if _prefix(history, point, alternatives[rival]) == call_key}
    if not rivals:
        return None
    target = step["expect"]
    result = {"site": site(row_id, link, histories), "row": row_id, "target": target, "rivals": rivals,
              "standing": "unavailable", "observation": None, "requirement_matches": None,
              "rivals_matching": [], "rivals_excluded": []}
    prefix = {f"history:{index}:{prior}" for prior in range(point)}
    if f"history:{index}" not in projection["runnable"] or not prefix <= projection["completed_steps"]:
        return {**result, "standing": "prerequisite_unmet"}
    observed = (row or {}).get("observed")
    if not row_matches(row, step, point):
        return result
    if state_contract.unencoded_return(row):
        if "return_kind" not in row or row["status"] not in {"contradicted", "unavailable"}:
            return result
        excluded = [rival for rival, outcome in rivals.items() if state_contract.return_kind_mismatch(row, outcome)]
        mismatch = state_contract.observed_verdict(row) == "contradicted"
        return {**result, "standing": "type_contradiction" if mismatch else "unavailable",
                "return_kind": row.get("return_kind"), "observation": observed,
                "requirement_matches": False if mismatch else None, "rivals_excluded": excluded}
    if (not isinstance(observed, dict) or set(observed) not in ({state_contract.outcome_channel(step)}, {"raises"})
            or row.get("status") not in {"passed", "contradicted"}):
        return result
    matches = [rival for rival, outcome in rivals.items() if same_outcome(outcome, observed)]
    satisfies = same_outcome(target, observed)
    return {**result, "standing": "reached" if satisfies or matches else "outside_family", "observation": observed,
            "requirement_matches": satisfies, "rivals_matching": matches,
            "rivals_excluded": [rival for rival in rivals if rival not in matches]}


def checked(plan, links, measured, histories, projection):
    rows = {row["id"]: row for row in measured["rows"]}
    return [fact for row_id, link in links.items()
            if (fact := comparison(plan, row_id, link, histories, rows.get(row_id), projection)) is not None]
