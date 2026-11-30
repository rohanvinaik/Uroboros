"""Adapt current, checked legacy comparisons to the shared epoch reducer.

The module adapter consumes the result of revision_evidence.compare in the
same reissue. The project adapter consumes the result of a fresh parent
comparison, including its re-execution during checkpoint restore. The seat
basis identifies that existing authority and observer. Neither adapter
proposes a new premise or admits a candidate.
"""

import hashlib
import json
import sys


def _digest(value):
    data = json.dumps(value, sort_keys=True, ensure_ascii=True, allow_nan=False)
    return hashlib.sha256(data.encode()).hexdigest()


def _is_digest(value):
    return (
        isinstance(value, str)
        and len(value) == 64
        and not set(value) - set("0123456789abcdef")
    )


def _unavailable(reason):
    return {"code": "semantic_continuation:" + reason, "action": "open"}


def _decision(authority, scope, before, after):
    from . import semantic_epoch

    observer = _digest(scope)
    basis = _digest({"authority": authority, "observer": observer})
    first = {**before, "observer": observer}
    second = {**after, "observer": observer}
    return semantic_epoch.advance_checked(
        {"basis": basis, "incumbent": first, "asked": [], "history": []},
        second,
        basis=basis,
    )


def _row(point, standing, witness=None):
    result = {"id": point, "standing": standing, "kind": "behavior"}
    if witness is not None:
        result["witness"] = witness
    return result


def _observed_point(point, row, passed):
    verdict = row["judgment"]["verdict"]
    if not isinstance(row["record"]["call"], str) or not (
        verdict == "entailed" if passed else verdict.startswith("contradicts:")
    ):
        raise ValueError("semantic_continuation:point")
    return _row(
        point,
        "passed" if passed else "contradicted",
        {
            "observation": row["record"],
            "obligation": row["judgment"],
        },
    )


def module_repair(revision):
    """Compare only the verified changes and remaining points of one reissue."""
    from . import inquiry, premises

    try:
        sources = {row["before"]["source_digest"] for row in revision["changes"]}
        if len(sources) != 1:
            return _unavailable("multiple_prior_sources")
        prior = next(iter(sources))
        source, authority = revision["source_digest"], revision["basis"]
        if (
            not all(_is_digest(value) for value in (prior, source, authority))
            or prior == source
        ):
            return _unavailable("source_basis")
        before = {}
        after = {}
        for row in revision["changes"]:
            point = row["call"]
            if row["before"]["record"]["call"] != point:
                return _unavailable("point")
            # The comparison already checked exact role remapping. Keep the
            # measured call in the witness even when it uses keyword spelling.
            old = _observed_point(point, row["before"], False)
            new = _observed_point(point, row["after"], True)
            if point in before and (before[point] != old or after[point] != new):
                return _unavailable("ambiguous_point")
            before[point], after[point] = old, new
        for row in revision["remaining"]:
            point = row["record"]["call"]
            current = _observed_point(point, row, False)
            if point in after and after[point] != current:
                return _unavailable("ambiguous_point")
            before[point] = _row(point, "unavailable")
            after[point] = current
        if not before or not revision["remaining"]:
            return _unavailable("no_contrast")
        scope = {
            "kind": "module_literal_check/1",
            "function": revision["function"],
            "points": list(before),
            "runtime": [
                sys.executable,
                sys.version,
                _digest([inquiry._WORKER, premises._EVALUATOR]),
            ],
        }
        return _decision(
            authority,
            scope,
            {"source": prior, "rows": list(before.values())},
            {"source": source, "rows": list(after.values())},
        )
    except (ValueError, TypeError, AttributeError, KeyError):
        return _unavailable("malformed_comparison")


def _project_points(receipt, witness, function):
    from .project_design_learning import _record, _same

    for point in receipt["points"]:
        parent, candidate = point["parent"], point["candidate"]
        if (
            parent["status"] == candidate["status"] == "observed"
            and point["status"] == "separates"
            and point.get("check") == "checked"
            and _record(function, point, "candidate")["call"] == witness["call"]
            and _same(candidate["outcome"], witness["candidate"])
            and _same(point.get("judgments", {}).get("candidate"), witness["judgment"])
        ):
            yield point


def project_repair(receipt, function):
    """Compare a confirmed parent's checked definition and its ruled-out candidate."""
    from . import premises, teaching

    try:
        if receipt["code"] != "project:design_contradicts_parent":
            return _unavailable("no_contradiction")
        parent, candidate = receipt["parent"], receipt["candidate"]
        family = receipt["family"]
        if (
            not _is_digest(parent)
            or not _is_digest(candidate)
            or parent == candidate
            or family["authority"] != parent
            or family["start"]["candidate"] != candidate
        ):
            return _unavailable("source_basis")
        witness = receipt["witness"]
        if family["ruled_out"]["candidate"] != witness or not witness["judgment"][
            "verdict"
        ].startswith("contradicts:"):
            return _unavailable("witness_disagreement")
        points = list(_project_points(receipt, witness, function))
        if len(points) != 1:
            return _unavailable("ambiguous_point")
        point = points[0]
        call = witness["call"]
        scope = {
            "kind": "project_definition_check/1",
            "function": function,
            "point": call,
            "runtime": [
                premises._python(None),
                sys.version,
                _digest([teaching._DRIVER, premises._EVALUATOR]),
            ],
        }
        return _decision(
            parent,
            scope,
            {
                "source": parent,
                "rows": [
                    _row(
                        call,
                        "passed",
                        {
                            "observation": point["parent"],
                            "obligation": {
                                "authority": parent,
                                "premise": point["parent"]["premise"],
                            },
                        },
                    )
                ],
            },
            {
                "source": candidate,
                "rows": [
                    _row(
                        call,
                        "contradicted",
                        {
                            "observation": point["candidate"],
                            "obligation": witness["judgment"],
                        },
                    )
                ],
            },
        )
    except (ValueError, TypeError, AttributeError, KeyError):
        return _unavailable("malformed_comparison")


def construction_recovery(context, refusal, current, choices, issued, *, observed_wires=()):
    """Select a different admissible construction on the exact checked basis.

    Construction standing has no behavioral force. Choices carry preflighted
    AST wire identities and the controller's source-scoped warrants.
    """
    keys = {"source", "authority", "observer", "history"}
    if set(context) != keys or not all(_is_digest(context[key]) for key in keys):
        return _unavailable("construction_basis"), None
    if refusal.get("source_sha256") != context["source"] or refusal.get("behavior_basis") != context["history"]:
        return _unavailable("construction_basis"), None
    basis = _digest(context)
    retired = {current, *observed_wires, *(wire for there, wire in issued if there == basis)}
    trace = {"basis": basis, "context": context, "refusal": refusal, "current_wire": current,
             "spent_wires": sorted(retired), "standing": "construction_only"}
    for identity, move in choices:
        if _is_digest(identity) and identity not in retired:
            return {**trace, "code": "semantic_continuation:construction_recovery",
                    "action": "construct", "issued_wire": identity}, move
    return {**trace, "code": "semantic_continuation:construction_exhausted",
            "action": "open", "blocker": "no_distinct_admissible_wire"}, None


def project_intent(source):
    """Return one minimal source-linked observable choice, if expressly open."""
    choices = source["choices"]
    if not choices:
        return None
    settled = [fact for fact in source["facts"] if fact["field"] == "error_exit"]
    if settled:
        if all(settled[0]["value"] in choice["alternatives"] for choice in choices):
            return None
        return {"action": "open", "code": "project:source_intent_conflict", "choices": choices,
                "facts": settled, "source_sha256": source["source_sha256"]}
    selected = min(choices, key=lambda item: (item["source"]["end"] - item["source"]["start"], item["source"]["start"]))
    if any(choice["alternatives"] != selected["alternatives"] for choice in choices):
        return {"action": "open", "code": "project:source_intent_conflict", "choices": choices,
                "source_sha256": source["source_sha256"]}
    first, second = selected["alternatives"]
    return {"action": "ask_intent", "code": "project:source_intent_open",
            "question": f"Should invalid input exit with status {first} or {second}?",
            "source_sha256": source["source_sha256"], **selected}


def module_construction(repeat, basis, retry, spent):
    """Authorize one checked alternative representation for an exact native repeat."""
    if not _is_digest(basis) or repeat.get("basis") != basis or not isinstance(repeat.get("candidate_key"), str):
        return _unavailable("module_construction_basis")
    identity = _digest({"basis": basis, "prior": repeat["candidate_key"], "form": "checked_result_expression"})
    receipt = {"basis": basis, "standing": "construction_only", "repeat": repeat, "wire": identity}
    if identity in spent:
        return {**receipt, "action": "open", "code": "semantic_continuation:module_construction_spent"}
    if retry is None or retry.get("repeat") != repeat or not retry.get("witnesses"):
        return {**receipt, "action": "open", "code": "semantic_continuation:module_construction_unwarranted"}
    return {**receipt, "action": "construct", "code": "semantic_continuation:module_construction"}
