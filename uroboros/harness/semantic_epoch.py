"""Reduce one semantic controller event without observing or delivering code.

``advance(epoch, event, seated, limits)`` and
``advance_checked(epoch, observation, *, basis)`` return ``code, action, epoch,
evidence``. Questions are consumed once on the exact authored seat. The checked-only
entry takes evidence whose provenance the legacy adapter has verified. Checked
transitions compare the same row IDs and kinds on the same observer and basis,
and retain source-bound evidence even when the candidate is not adopted.
Transition digests identify receipts, not signatures of authority. ``deliver``
is a scoped next move only; the controller still owns admission.
"""

from __future__ import annotations

import re
from copy import deepcopy

from . import state_contract
from .semantic_contract import _attested, _digest, _in_domain, _label, _object, _wire

_CHECKED = ("passed", "contradicted")
_OPEN = ("unreached", "unavailable")


class _Refusal(ValueError):
    def __init__(self, code, detail, *, action="open", evidence=None):
        super().__init__(detail)
        self.code = code
        self.action = action
        self.evidence = evidence or {}


def _require(condition, code, detail):
    if not condition:
        raise _Refusal(code, detail)


def _result(state, action, evidence, code="ready"):
    return {
        "code": f"semantic_epoch:{code}",
        "action": action,
        "epoch": deepcopy(state),
        "evidence": deepcopy(evidence),
    }


def propagate_supports(previous, context, claims, supports):
    """Revalidate finite claims using an OR of jointly sufficient support sets.

    The checked adapter supplies the complete live keys for this generation.
    Retain prior claims and keys for audit. An old key alone supplies no current
    evidence. Each claim carries its subject and its authority/basis context.
    """
    previous = previous or {}
    known_supports = {**previous.get("supports", {}), **supports}
    known_claims = {}
    old = {claim["id"]: claim for claim in previous.get("claims", ())}
    for claim in (*old.values(), *claims):
        held = known_claims.setdefault(claim["id"], {**claim, "support_sets": []})
        for group in claim["support_sets"]:
            if group and group not in held["support_sets"]:
                held["support_sets"].append(group)
    for claim in known_claims.values():
        live = [group for group in claim["support_sets"]
                if claim["context"] == context and all(key in supports for key in group)]
        claim.update(live_support_sets=live, standing="supported" if live else "retracted")
    return {
        "context": context, "claims": list(known_claims.values()), "supports": known_supports,
        "added": [key for key, claim in known_claims.items() if claim["live_support_sets"]
                  and not old.get(key, {}).get("live_support_sets")],
        "retracted": [key for key, claim in old.items() if claim["live_support_sets"]
                      and not known_claims[key]["live_support_sets"]],
    }


def _sha(value):
    return type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value) is not None


def _public(public, basis):
    """Validate the receiver adapter's checked public channel, not its telemetry."""
    _require(
        _object(public, {"basis", "behavior_basis", "points"})
        and public["basis"] == basis and _sha(public["behavior_basis"])
        and type(public["points"]) is list,
        "public_basis", "Expected exact seat and execution bases for public evidence",
    )
    for point in public["points"]:
        _require(
            _object(point, {"key", "row", "standing"}, {"outcome", "expected", "return_kind", "unsupported_type"})
            and _sha(point["key"]) and _label(point["row"])
            and point["standing"] in (*_CHECKED, *_OPEN, "unjudged", "interrupted")
            and ("outcome" not in point or (
                point["standing"] in (*_CHECKED, "unjudged")
                and (_object(point["outcome"], {"return"})
                     or _object(point["outcome"], {"projected"})
                     or _object(point["outcome"], {"raises"}))
            ))
            and (("return_kind" in point) == ("unsupported_type" in point))
            and ("return_kind" not in point or (
                point["return_kind"] in state_contract.RETURN_KINDS
                and _label(point["unsupported_type"]) and "outcome" not in point
            )),
            "public_point", "Expected a checked public point or a named blocker",
        )


def _snapshot(snapshot, basis):
    _require(
        _object(snapshot, {"source", "observer", "rows"}, {"basis", "public"}),
        "observation",
        "Expected a source-bound observation snapshot",
    )
    _require(
        snapshot.get("basis", basis) == basis,
        "basis_mismatch",
        "Foreign observation basis",
    )
    _require(
        type(snapshot["source"]) is str
        and re.fullmatch(r"[0-9a-f]{64}", snapshot["source"])
        and _label(snapshot["observer"])
        and type(snapshot["rows"]) is list,
        "observation",
        "Expected a source SHA256, observer identity and row list",
    )
    if "public" in snapshot:
        _public(snapshot["public"], basis)
    index = {}
    for row in snapshot["rows"]:
        _require(
            _object(row, {"id", "standing", "kind"}, {"witness"})
            and _label(row["id"])
            and row["standing"] in (*_CHECKED, *_OPEN)
            and row["kind"] in ("prerequisite", "behavior")
            and (
                "witness" not in row
                or type(row["witness"]) is dict
                and bool(row["witness"])
            ),
            "row",
            "Expected an identified obligation row, standing and kind",
        )
        _require(
            row["id"] not in index,
            "duplicate_row",
            f"Repeated observation row {row['id']!r}",
        )
        index[row["id"]] = row
    return index


def _history_digest(transition):
    return _digest(
        [
            "semantic.transition/1",
            {k: v for k, v in transition.items() if k != "digest"},
        ]
    )


def _state(epoch, basis, known_probes):
    if epoch is None:
        return {"basis": basis, "incumbent": None, "asked": [], "history": []}, {}
    _require(
        _object(epoch, {"basis", "incumbent", "asked", "history"}),
        "state",
        "Invalid epoch shape",
    )
    _require(epoch["basis"] == basis, "basis_mismatch", "Foreign epoch basis")
    asked, history = epoch["asked"], epoch["history"]
    _require(
        type(asked) is list
        and all(_label(key) and key in known_probes for key in asked)
        and len(set(asked)) == len(asked)
        and type(history) is list,
        "state",
        "Invalid asked probe IDs or transition history",
    )
    incumbent = epoch["incumbent"]
    index = _snapshot(incumbent, basis) if incumbent is not None else {}
    previous = None
    for receipt in history:
        _require(
            type(receipt) is dict
            and receipt.get("basis") == basis
            and "previous" in receipt
            and receipt["previous"] == previous
            and receipt.get("digest") == _history_digest(receipt),
            "history",
            "Transition history does not attest to this seat and chain",
        )
        previous = receipt["digest"]
    if history:
        _require(
            "adopted_observation" in history[-1]
            and history[-1]["adopted_observation"] == _observation_digest(incumbent),
            "history",
            "Incumbent differs from the last attested selection",
        )
    return deepcopy(epoch), index


def checked_public(epoch, seated, source, observer):
    """Read admitted points for one exact source on the frozen observer/seat."""
    state, _ = _state(epoch, seated["basis"], {p["id"] for p in seated["probes"]})
    for event in state["history"]:
        if (event.get("candidate") == source and event.get("observer") == observer
                and "public" in event):
            public = event["public"]
            _public(public, seated["basis"])
            for point in public["points"]:
                yield dict(point, behavior_basis=public["behavior_basis"],
                           transition=event["digest"])


def _question(state, plan, probes, seated):
    _require(
        type(plan) is dict
        and "selected" in plan
        and plan.get("code")
        in (
            "semantic_questions:ready",
            "semantic_questions:open",
            "semantic_questions:bounded",
        ),
        "plan",
        "Expected a question planner receipt",
    )
    basis = state["basis"]
    _require(
        plan.get("basis") == basis, "basis_mismatch", "Foreign question plan basis"
    )
    selected = plan["selected"]
    evidence = {"basis": basis, "plan_code": plan["code"], "plan_digest": _digest(plan)}
    if "receiver_question" in plan:
        reason, incumbent = plan["receiver_question"], state["incumbent"]
        _require(
            type(reason) is dict and incumbent is not None and bool(state["history"])
            and reason.get("source") == incumbent["source"]
            and reason.get("observer") == incumbent["observer"]
            and reason.get("after") == state["history"][-1]["digest"],
            "stale_receiver_question", "A scoped question requires the current checked source",
        )
        evidence["receiver_question"] = reason
    if selected is None and "receiver_prerequisite" in plan:
        return _prerequisite_question(state, plan["receiver_prerequisite"], probes, seated, evidence)
    if selected is None:
        action = (
            "construct"
            if plan["code"] == "semantic_questions:ready" and state["incumbent"] is None
            else "open"
        )
        return _result(
            state,
            action,
            dict(
                evidence,
                reason="no_selected_probe",
                residuals=plan.get("residuals", []),
            ),
        )
    _require(type(selected) is dict, "plan", "Invalid selected probe")
    _require(
        selected.get("basis") == basis, "basis_mismatch", "Foreign selected probe basis"
    )
    probe_id = selected.get("id")
    _require(
        _label(probe_id) and probe_id in probes, "plan", "Selected probe is not seated"
    )
    separates = selected.get("separates")
    _require(
        type(separates) is list
        and bool(separates)
        and all(_label(key) for key in separates)
        and len(separates) == len(set(separates)),
        "plan",
        "Selected probe must identify the variants it separates",
    )
    original = probes[probe_id]
    descriptor = {
        key: value
        for key, value in selected.items()
        if key not in {"expected", "separates", "basis"}
    }
    # Match every authored field, including the order of runtime argument maps.
    _require(
        descriptor.keys() == original.keys()
        and all(_wire(descriptor[key]) == _wire(original[key]) for key in original),
        "plan",
        "Selected descriptor does not match the seated probe",
    )
    has_expected = "expected" in selected
    if has_expected:
        output = seated["validated"]["contract"]["roles"][original["output"]]
        _require(
            _in_domain(selected["expected"], output),
            "plan",
            "Selected expected value is outside the exact output domain",
        )
    evidence["probe"] = selected
    if probe_id in state["asked"]:
        return _result(state, "open", dict(evidence, reason="already_asked"))
    if original["mode"] == "receiver" and has_expected and state["incumbent"] is not None:
        _, blocked = _checked_prefix(state, original, seated)
        if blocked:
            raise _Refusal("blocked_receiver_question", "The checked prefix does not continue under this probe",
                           action="inspect_observation", evidence={**evidence, "blocker": blocked[0]})
    state["asked"].append(probe_id)
    action = (
        "observe" if original["mode"] != "intent" and has_expected else "ask_intent"
    )
    return _result(state, action, dict(evidence, reason="selected_probe"))


def _checked_prefix(state, probe, seated):
    from .semantic_questions import _reachability, execution_keys

    current = state["incumbent"]
    execution = probe["execution"]
    keys = execution_keys(execution["history"], execution["point"])
    points = {}
    for row in checked_public(state, seated, current["source"], current["observer"]):
        points.setdefault(row["key"], []).append(row)
    _, blocked, _ = _reachability(execution, keys, points)
    return keys, blocked


def _prerequisite_question(state, reason, probes, seated, evidence):
    """A blocked question does not enter asked or supply a behavioral answer."""
    current = state["incumbent"]
    _require(
        type(reason) is dict and current is not None and bool(state["history"])
        and reason.get("source") == current["source"]
        and reason.get("observer") == current["observer"]
        and reason.get("after") == state["history"][-1]["digest"],
        "stale_receiver_question", "A prerequisite requires the current checked source",
    )
    probe = probes.get(reason.get("probe"))
    _require(probe is not None and probe["mode"] == "receiver" and probe["id"] not in state["asked"],
             "plan", "Expected a remaining receiver question")
    keys, blocked = _checked_prefix(state, probe, seated)
    _require(bool(blocked) and all(_wire(reason.get(k)) == _wire(v) for k, v in blocked[0].items()),
             "plan", "Prerequisite must match the checked execution prefix")
    block = blocked[0]
    witness = next((row for row in block["rows"] if row["standing"] == "contradicted"
                    and "expected" in row and "outcome" in row
                    and _wire(row["expected"]) != _wire(row["outcome"])), None)
    if witness is None and block["key"] == keys[0]:
        witness = next((row for row in block["rows"] if row["standing"] == "interrupted"), None)
    return _result(state, "repair_prerequisite" if witness else "inspect_observation", {
        **evidence, "reason": "blocked_receiver_prerequisite", "receiver_prerequisite": reason,
        "witness": witness,
    })


def _observation_digest(snapshot):
    return _digest(snapshot) if snapshot is not None else None


def _source(snapshot):
    return snapshot["source"] if snapshot is not None else None


def _compatible(previous, candidate, old, new, basis):
    if previous is None:
        return
    missing, extra = old.keys() - new.keys(), new.keys() - old.keys()
    changed_kinds = [
        key for key in old.keys() & new.keys() if old[key]["kind"] != new[key]["kind"]
    ]
    changed_observer = previous["observer"] != candidate["observer"]
    if changed_observer or missing or extra or changed_kinds:
        raise _Refusal(
            "incompatible",
            "Comparison requires the same observer, row IDs and row kinds",
            action="inspect_observation",
            evidence={
                "basis": basis,
                "source": candidate["source"],
                "observer": candidate["observer"],
                "incumbent": previous["source"],
                "incumbent_observer": previous["observer"],
                "missing": sorted(missing),
                "unexpected": sorted(extra),
                "changed_kinds": sorted(changed_kinds),
            },
        )


def _changes(old, new):
    evidence = {
        key: []
        for key in (
            "gained",
            "lost",
            "blocked",
            "unavailable",
            "newly_reachable",
            "newly_measured",
            "protected",
            "unverified_protected",
            "changes",
        )
    }
    for key, row in new.items():
        before = old.get(key)
        first, second = before["standing"] if before else None, row["standing"]
        if second == "unreached":
            evidence["blocked"].append(key)
        elif second == "unavailable":
            evidence["unavailable"].append(key)
        if first == "passed":
            evidence["protected"].append(key)
            if second in _OPEN:
                evidence["unverified_protected"].append(key)
        if before is not None and first != second:
            evidence["changes"].append({"id": key, "before": before, "after": row})
            if (first, second) == ("contradicted", "passed"):
                evidence["gained"].append(key)
            elif (first, second) == ("passed", "contradicted"):
                evidence["lost"].append(key)
            elif first == "unreached" and second in _CHECKED:
                evidence["newly_reachable"].append(key)
            elif first == "unavailable" and second in _CHECKED:
                evidence["newly_measured"].append(key)
    return evidence


def _next(previous, candidate, new, evidence):
    """Return the action, its named reason and obligation IDs, and adoption."""
    gained, lost = evidence["gained"], evidence["lost"]
    if lost:
        if gained:
            return "test_subpatch", "mixed_observed_change", gained + lost, False
        return "retain_incumbent", "observed_loss", lost, False
    if evidence["unverified_protected"]:
        return (
            "inspect_observation",
            "protected_pass_unverified",
            evidence["unverified_protected"],
            False,
        )
    progress = gained or evidence["newly_reachable"] or evidence["newly_measured"]
    same_source = _source(previous) == _source(candidate)
    if previous is not None and not (progress or same_source):
        if evidence["unavailable"]:
            return (
                "inspect_observation",
                "observation_unavailable",
                evidence["unavailable"],
                False,
            )
        return "retain_incumbent", "no_checked_improvement", [], False
    faults = [key for key, row in new.items() if row["standing"] == "contradicted"]
    prerequisites = [key for key in faults if new[key]["kind"] == "prerequisite"]
    if prerequisites:
        return "repair_prerequisite", "contradicted_prerequisite", prerequisites, True
    if faults:
        return "repair", "contradicted_behavior", faults, True
    open_rows = evidence["unavailable"] + evidence["blocked"]
    if open_rows or not new:
        return (
            "inspect_observation",
            "incomplete_snapshot",
            open_rows,
            any(row["standing"] == "passed" for row in new.values()),
        )
    if not any(row["kind"] == "behavior" for row in new.values()):
        return "construct", "prerequisites_only", list(new), True
    return "deliver", "passed_snapshot_scope", list(new), True


def _checked(state, candidate, old):
    basis, previous = state["basis"], state["incumbent"]
    new = _snapshot(candidate, basis)
    _compatible(previous, candidate, old, new, basis)
    evidence = _changes(old, new)
    action, reason, obligations, adopt = _next(previous, candidate, new, evidence)
    adopted = candidate if adopt else previous
    witness_source = previous if action == "retain_incumbent" else candidate
    evidence.update(
        action=action,
        reason=reason,
        obligations=obligations,
        basis=basis,
        scope=list(new),
        source=_source(witness_source),
        observer=candidate["observer"],
        incumbent=_source(previous),
        candidate=candidate["source"],
        adopted=_source(adopted),
        incumbent_observation=_observation_digest(previous),
        candidate_observation=_observation_digest(candidate),
        adopted_observation=_observation_digest(adopted),
        rows=candidate["rows"],
        previous=state["history"][-1]["digest"] if state["history"] else None,
    )
    if "public" in candidate:
        evidence["public"] = candidate["public"]
    evidence["digest"] = _history_digest(evidence)
    state["incumbent"] = adopted
    state["history"].append(evidence)
    return _result(state, action, evidence)


def advance(epoch, event, seated, limits=None):
    """Accept a compatible event, or return a named refusal without advancing."""
    unchanged = None
    try:
        _wire(epoch)
        unchanged = epoch
        _require(_attested(seated), "seat", "Invalid or stale seated contract")
        basis = seated["basis"]
        probes = {probe["id"]: probe for probe in seated["probes"]}
        state, old = _state(epoch, basis, probes)
        _require(
            limits is None
            or type(limits) is dict
            and all(
                _label(key) and type(value) is int and value >= 0
                for key, value in limits.items()
            ),
            "limits",
            "Limits must be nonnegative integer counts",
        )
        _wire(event)
        _require(type(event) is dict, "event", "Expected a checked or question event")
        _require(event.get("basis") == basis, "basis_mismatch", "Foreign event basis")
        if event.get("kind") == "question" and "plan" in event:
            return _question(state, event["plan"], probes, seated)
        if event.get("kind") == "checked" and "observation" in event:
            return _checked(state, event["observation"], old)
        raise _Refusal("event", "Expected a checked snapshot or question plan")
    except _Refusal as error:
        return _result(
            unchanged,
            error.action,
            {"detail": str(error), **error.evidence},
            error.code,
        )
    except (ValueError, TypeError, RecursionError, OverflowError) as error:
        return _result(unchanged, "open", {"detail": str(error)}, "invalid")


def advance_checked(epoch, observation, *, basis):
    """Reduce a snapshot on the exact basis verified by its legacy adapter."""
    unchanged = None
    try:
        _wire(epoch)
        unchanged = epoch
        _require(
            type(basis) is str and re.fullmatch(r"[0-9a-f]{64}", basis),
            "basis",
            "Expected an exact SHA256 basis",
        )
        state, old = _state(epoch, basis, known_probes=())
        _wire(observation)
        return _checked(state, observation, old)
    except _Refusal as error:
        return _result(
            unchanged,
            error.action,
            {"detail": str(error), **error.evidence},
            error.code,
        )
    except (ValueError, TypeError, RecursionError, OverflowError) as error:
        return _result(unchanged, "open", {"detail": str(error)}, "invalid")
