"""Compare checked outcomes at one retained point under one reissue basis.

``compare(memory, unit, function, basis, reply, round_path, checked, events)``
projects an earlier contradiction and the current fill's fresh compatible
observation at that point, alongside current retained contradictions.
``checked`` is this play's actual learning receipt for the accepted fill.
``events`` are the current line's fresh retention decisions. Scope stops at the
observed calls. The comparison neither judges another point nor changes a fill.
"""

from . import contract, learning
from .repair import candidate_key


def _same_reissue(row: dict, function: str, basis: str, round_path: str) -> bool:
    origin = row["origin"]
    return (
        origin.get("kind") == "reissue"
        and origin.get("basis") == basis
        and origin.get("round") == round_path
        and row.get("function", row.get("source", {}).get("function")) == function
    )


def _observation(row: dict) -> dict:
    return {"record": row["record"], "judgment": row["judgment"]}


def compare(
    memory: dict, unit: dict, function: str, basis: str, reply: dict, round_path: str,
    checked: dict, events: list[dict],
) -> dict | None:
    """Project one revision only from this fill's checked point and fresh reissue."""
    candidate = candidate_key(reply)
    if checked.get("status") not in {"compatible", "unresolved"} or checked.get("candidate_key") != candidate:
        return None
    source_digest = contract.contract_digest(unit)
    rules = {rule["id"]: rule for rule in memory["rules"] if isinstance(rule["origin"], dict)}
    retained = {
        event["rule"]: event for event in events
        if event["status"] == "retained" and event["rule"] in rules
        and candidate_key(rules[event["rule"]]["origin"]) == candidate_key(event.get("origin"))
        and candidate_key(_observation(rules[event["rule"]])) == candidate_key(_observation(event))
    }
    remaining = [
        {"rule": identity, **_observation(event)}
        for identity, event in retained.items()
        if _same_reissue(event, function, basis, round_path)
        and candidate_key(event["origin"]["candidate"]) == candidate
        and event["judgment"]["verdict"].startswith("contradicts:")
        and rules[identity]["source"]["digest"] == source_digest
    ]
    if not remaining:
        return None
    applicable = {(row["rule"], row["call"]) for row in checked["applicable_rules"]}
    changes = []
    for row in checked["checks"]:
        attestation = row.get("representation", {}).get("attestation", {})
        if (row["check"] != "checked" or row["status"] != "compatible" or row["judgment"]["verdict"] != "entailed"
                or row["record"]["call"] != row["call"] or attestation.get("contract_digest") != basis
                or attestation.get("target") != function):
            continue
        for identity in row["rules"]:
            before = rules.get(identity)
            if not before or identity not in retained or (identity, row["call"]) not in applicable:
                continue
            origin = before["origin"]
            previous_round = origin.get("round")
            if (
                not isinstance(previous_round, str)
                or previous_round == round_path
                or not _same_reissue(before, function, basis, previous_round)
                or candidate_key(origin["candidate"]) == candidate
                or not before["judgment"]["verdict"].startswith("contradicts:")
                or candidate_key(before["record"]["observed"]) == candidate_key(row["record"]["observed"])
                or learning.points({**memory, "rules": [before]}, unit, function) != [row["call"]]
            ):
                continue
            changes.append({
                "call": before["record"]["call"],
                "before": {"rule": identity, "round": previous_round,
                           "candidate_key": candidate_key(origin["candidate"]),
                           "source_digest": before["source"]["digest"], **_observation(before)},
                "after": _observation(row),
            })
    if not changes:
        return None
    return {
        "function": function,
        "basis": basis,
        "round": round_path,
        "source_digest": source_digest,
        "candidate_key": candidate,
        "changes": changes,
        "remaining": remaining,
    }


def _display_outcome(row: dict) -> dict:
    judgment = row["judgment"]
    return {
        "observed": row["record"]["observed"],
        **({"result_type": row["record"]["result_type"]} if "result_type" in row["record"] else {}),
        "verdict": judgment["verdict"],
        "clause": judgment["clause"],
    }


def display(repair: dict, function: str | None = None) -> dict | None:
    """Give the writer point-level consequences and links to their saved evidence."""
    evidence = repair.get("revision_evidence")
    if (not isinstance(evidence, dict) or not isinstance(evidence.get("basis"), str)
            or evidence["basis"] != repair.get("basis")
            or repair.get("restored") or function is not None and evidence.get("function") != function):
        return None
    try:
        if not evidence["changes"] or not evidence["remaining"] or not isinstance(evidence["round"], str):
            return None
        return {
            "instruction": "Preserve the checked behavior under 'current' and correct the cases under 'remaining'. "
                           "You may replace the entire open cell.",
            "current_round": evidence["round"],
            "changes": [
                {"call": row["call"], "earlier": _display_outcome(row["before"]), "current": _display_outcome(row["after"]),
                 "earlier_evidence": {"round": row["before"]["round"], "rule": row["before"]["rule"]}}
                for row in evidence["changes"]
            ],
            "remaining": [
                {"call": row["record"]["call"], **_display_outcome(row), "rule": row["rule"]}
                for row in evidence["remaining"]
            ],
        }
    except (KeyError, TypeError):
        return None
