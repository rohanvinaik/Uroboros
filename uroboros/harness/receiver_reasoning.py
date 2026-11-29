"""Reduce a finite set of successor constructions after a checked receiver edit.

plan joins exact frozen receiver receipts and returns (decision, routing).
One adapter joins a scalar-state collision across two authorized histories
to an independently corroborated, directly dispatched no-effect producer.
The other joins an absent-member runtime occurrence to a direct receiver AST
load on the rejected source. Both eliminate the checked rejected realization
and constrain the required successor bodies through the same selection step.
The checked incumbent and existing observer/epoch selection gates are owned by
the build. No finding supplies a private representation or behavior authority.
"""

import ast
import hashlib
import json
from pathlib import Path

from . import interface_repair, interface_shape, interface_transition, receiver_ast, receiver_repair_move

TYPE = "checked_receiver_reasoning"
MAX_HISTORY_ROWS = 256


def _identity(value):
    return hashlib.sha256(interface_repair._wire(value).encode()).hexdigest()


def _calls(prefix):
    # Preserve literal dict and **kwargs order for an exact executed prefix.
    return json.dumps([{"method": step["method"], "args": step["args"], "kwargs": step["kwargs"]}
                       for step in prefix], ensure_ascii=False)


def _construct(construct):
    return json.dumps(construct, ensure_ascii=False)


def _single_statement(method):
    body = list(method.body)
    if body and interface_shape._doc(body[0]):
        body = body[1:]
    if len(body) == 1 and not method.decorator_list:
        return body[0]
    return None


def _projective_field(method):
    args = method.args.posonlyargs + method.args.args
    if not args:
        return None
    match _single_statement(method):
        case ast.Return(value=ast.Attribute(value=ast.Name(id=receiver), attr=field)):
            if receiver == args[0].arg:
                return field
    return None


def _method_position(method, class_name, source_path):
    return {"qualname": f"{class_name}.{method.name}", "path": source_path, "line": method.lineno}


def producer_proof(method, class_name, source_path, position):
    """Confirm that the method actually called can only pass or return a literal."""
    dispatch = _method_position(method, class_name, source_path)
    if position != dispatch:
        return None
    match _single_statement(method):
        case ast.Pass():
            kind = "pass"
        case ast.Return(value=None | ast.Constant()):
            kind = "literal_return"
        case _:
            return None
    return {"kind": kind, "standing": "direct_effect_free_body", "dispatch": dispatch}


def _point(row, construct, prefix):
    return {"row": row["id"], "observation_sha256": _identity(row), "construct": construct,
            "prefix": prefix, "observed": row["observed"], "expected": prefix[-1].get("expect")}


def _collision(rows, before, histories, members, class_name, incumbent_path):
    points = {}
    longer = []
    if len(rows) > MAX_HISTORY_ROWS:
        return None, "state_projection_budget"
    by_id = {row["id"]: row for row in rows}
    for row in rows:
        state = (row.get("scalar_state") or {}).get("before")
        if not isinstance(state, dict) or row["status"] not in {"passed", "contradicted"}:
            continue
        joined = interface_repair._prefix_row(before, row["id"], histories)
        if joined is None:
            continue
        _, construct, prefix = joined
        address = row["id"].rsplit(":", 1)[0]
        if any(
            (earlier := by_id.get(f"{address}:{index}")) is None
            or earlier["status"] not in {"passed", "unjudged"}
            or earlier["observed"].keys() not in ({"return"}, {"raises"})
            for index in range(len(prefix) - 1)
        ):
            continue
        observation, expectation = row["observed"], prefix[-1].get("expect", {})
        if (any(step["method"].startswith("@") or "capture" in step for step in prefix)
                or observation.keys() != {"return"} or expectation.keys() != {"return"}
                or not prefix[-1].get("source")):
            continue
        method = members.get(prefix[-1]["method"])
        field = _projective_field(method) if method else None
        if (field is None or field not in state
                or row.get("method_position") != _method_position(method, class_name, incumbent_path)):
            continue
        key = (_construct(construct), _calls(prefix), _identity(state), _identity(observation))
        points.setdefault(key, []).append((row, construct, prefix, state, field))
        if len(prefix) >= 2 and prefix[-2]["method"] in members and prefix[-2]["method"] != method.name:
            longer.append((row, construct, prefix, state, field))
    if not points:
        return None, "no_complete_projective_observer"

    proofs = {}
    unproved_producer = False
    for row, construct, prefix, state, field in longer:
        kind, history, step = row["id"].split(":")
        producer_id = f"{kind}:{history}:{int(step) - 1}"
        producer = interface_repair._prefix_row(before, producer_id, histories)
        if producer is None:
            continue
        produced = producer[0]
        if (produced["status"] not in {"passed", "unjudged"} or produced["observed"].keys() != {"return"}
                or produced.get("scalar_state") != {"before": state, "after": state}):
            continue
        shorter_key = (_construct(construct), _calls([*prefix[:-2], prefix[-1]]),
                       _identity(state), _identity(row["observed"]))
        for other, other_construct, other_prefix, _, _ in points.get(shorter_key, ()):
            if {other["status"], row["status"]} != {"passed", "contradicted"}:
                continue
            if _identity(other_prefix[-1]["expect"]) == _identity(prefix[-1]["expect"]):
                continue
            action, observer = prefix[-2]["method"], prefix[-1]["method"]
            proof = producer_proof(members[action], class_name, incumbent_path, produced.get("method_position"))
            if proof is None:
                unproved_producer = True
                continue
            proofs.setdefault((action, observer), {
                "kind": "state_collision", "producer": action, "observer": observer,
                "projection": {"kind": "plain_receiver_scalar_storage", "digests": state, "read_field": field},
                "producer_no_op": _point(produced, construct, prefix[:-1]),
                "producer_proof": proof,
                "obligations": [_point(other, other_construct, other_prefix), _point(row, construct, prefix)],
            })
    if len(proofs) > 1:
        return None, "ambiguous_producer"
    if not proofs:
        return None, "producer_effect_unproved" if unproved_producer else "no_checked_state_collision"
    return next(iter(proofs.values())), None


def _absent_member(rows, after, histories, members, candidate_path, active, changed):
    proofs = {}
    for row in rows:
        site = row.get("missing_receiver_member")
        if (not site or row["status"] != "contradicted" or row.get("observed") != {"raises": "AttributeError"}
                or site.get("path") != candidate_path or site.get("opname") not in {"LOAD_ATTR", "LOAD_METHOD"}):
            continue
        owner = site.get("qualname", "").split(".")
        if len(owner) != 2 or owner[0] != active["class_name"] or owner[1] not in active["signatures"]:
            continue
        name = owner[1]
        method = members.get(name)
        joined = interface_repair._prefix_row(after, row["id"], histories)
        if (method is None or name not in changed or joined is None or
                not joined[2][-1].get("source") or joined[2][-1].get("expect") == row["observed"]):
            continue
        slot = receiver_ast.member_slot(method, site)
        if slot is None:
            continue
        _, construct, prefix = joined
        key = (name, tuple(slot["path"]), site["name"])
        proofs.setdefault(key, {"kind": "missing_receiver_member", "method": name,
                                "site": site, "slot": slot, "case": _point(row, construct, prefix)})
    if len(proofs) != 1:
        return None, "ambiguous_receiver_member" if proofs else "no_corroborated_receiver_dependency"
    return next(iter(proofs.values())), None


def _alternative(form, scope=(), required=(), *, realization=None, support=None):
    return {"form": form, "scope": list(scope), "required_bodies": list(required),
            "realization": realization, "support": support}


def _problem(collision, prerequisite, normalize):
    """Instantiate the finite move policy and translate observations into constraints."""
    alternatives, constraints = [], []
    if normalize:
        alternatives.append(_alternative("repeat_rejected_source", realization=normalize))
        constraints.append({"forbidden_realization": normalize, "reason": "checked_rejected_source",
                            "support": normalize})
    if collision:
        producer, observer = collision["producer"], collision["observer"]
        support = _identity(collision)
        alternatives.extend([
            _alternative("observer_projection", [observer], [observer], support=support),
            _alternative("producer_with_observer", [producer, observer], [producer], support=support),
        ])
        constraints.append({"affected_bodies": [producer, observer], "requires_change": [producer],
                            "reason": "equal_projection_requires_distinct_outcomes", "support": support})
    if prerequisite:
        owner, support = prerequisite["method"], _identity(prerequisite)
        alternatives.append(_alternative("repair_owner", [owner], [owner], support=support))
    return alternatives, constraints


def _violates(move, constraint):
    if "forbidden_realization" in constraint:
        return move["realization"] == constraint["forbidden_realization"]
    return (set(constraint["affected_bodies"]) & set(move["scope"])
            and not set(constraint["requires_change"]) <= set(move["required_bodies"]))


def _reduce(alternatives, constraints, declined):
    """Apply the same constraints to every finite move, then prefer smaller scope."""
    for move in alternatives:
        conflicts = [constraint for constraint in constraints if _violates(move, constraint)]
        if conflicts:
            move.update(standing="excluded", reason=conflicts[0]["reason"], exclusions=conflicts)
        elif (tuple(move["scope"]), tuple(move["required_bodies"])) in declined:
            move.update(standing="spent", reason="same_scope_already_issued_on_checked_basis")
        else:
            move.update(standing="eligible", reason=None)
    viable = [move for move in alternatives if move["standing"] == "eligible"]
    selected = min(viable, key=lambda move: len(move["scope"]), default=None)
    return alternatives, selected


def plan(incumbent, candidate, before, after, transition, *, shape, histories, basis, observer,
         incumbent_path, candidate_path, issued, adopted=False):
    """Return a source/basis/observation-bound decision and any scoped compiler plan."""
    baseline, trial = map(interface_transition.source_sha256, (incumbent, candidate))
    if (baseline == trial or not basis
            or not interface_repair._exact_execution(before, baseline, histories, observer)
            or not interface_repair._exact_execution(after, trial, histories, observer)):
        return {"code": "receiver_reasoning:unavailable_basis"}, None
    comparison = interface_transition.compare(before, after, baseline=baseline, candidate=trial,
                                             basis=basis, candidate_basis=basis, scope=transition["scope"])
    if (_identity(transition) != _identity(comparison)
            or transition["code"] in {"interface:probe_basis_changed", "interface:probe_unobserved"}):
        return {"code": "receiver_reasoning:unavailable_transition"}, None
    incumbent_path, candidate_path = (Path(path).resolve() for path in (incumbent_path, candidate_path))
    try:
        if hashlib.sha256(incumbent_path.read_bytes()).hexdigest() != baseline:
            return {"code": "receiver_reasoning:stale_incumbent"}, None
        if hashlib.sha256(candidate_path.read_bytes()).hexdigest() != trial:
            return {"code": "receiver_reasoning:stale_candidate"}, None
        old, new = (interface_shape._module(source) for source in (incumbent, candidate))
        members = [interface_shape._members(cls, interface=False) for _, cls in (old, new)]
    except (OSError, ValueError, SyntaxError, interface_shape._Refusal):
        return {"code": "receiver_reasoning:unavailable_source"}, None
    active = set(shape["signatures"])
    current = after if adopted else before
    source = candidate if adopted else incumbent
    selected_path = candidate_path if adopted else incumbent_path
    selected_members = members[1] if adopted else members[0]
    source_digest = trial if adopted else baseline
    observation = transition["candidate_observation" if adopted else "baseline_observation"]
    collision, state_gap = _collision(
        [row for row in current["rows"] if row["id"].startswith("history:")], current, histories,
        {name: method for name, method in selected_members.items() if name in active},
        shape["class_name"], str(selected_path),
    )
    prerequisite, dependency_gap, normalize = None, None, None
    if not adopted:
        changed = {name for name in active & members[1].keys() if name not in members[0]
                   or ast.dump(members[0][name]) != ast.dump(members[1][name])}
        prerequisite, dependency_gap = _absent_member(after["rows"], after, histories, members[1],
                                                       str(candidate_path), shape, changed)
        normalize = receiver_ast.source_ast_sha256(candidate)
    identity = {name: transition[name] for name in ("baseline", "candidate", "basis", "baseline_observation",
                                                    "candidate_observation", "gained", "lost", "code")}
    applicable = [proof for proof in (collision, prerequisite) if proof is not None]
    declined = {(scope, bodies) for source, frozen, observation, rejected, scope, bodies in issued
                if (source, frozen, observation, rejected) == (
                    source_digest, basis, observation, normalize,
                )}
    alternatives, constraints = _problem(collision, prerequisite, normalize)
    alternatives, selected = _reduce(alternatives, constraints, declined)
    decision = {
        "code": "receiver_reasoning:construct" if selected else "receiver_reasoning:open",
        "type": TYPE, "source_sha256": source_digest, "behavior_basis": basis, "observer_sha256": observer,
        "observation_sha256": observation, "candidate_adopted": adopted,
        "transition": identity, "findings": applicable, "constraints": constraints,
        "alternatives": alternatives, "selected": selected,
        "rejected_ast_sha256": normalize,
        "protected": sorted(row["id"] for row in current["rows"] if row["status"] == "passed"),
        "residuals": [gap for gap in (state_gap, dependency_gap) if gap],
    }
    if selected is None:
        if applicable:
            decision["residuals"].append("supported_construction_exhausted")
        return decision, None
    decision["decision_sha256"] = _identity(decision)
    route = receiver_repair_move.prepare_scope(source, shape, selected["scope"], warrant=decision,
                                              use_declaration=True)
    if route is None:
        decision.update(code="receiver_reasoning:open", selected=None)
        del decision["decision_sha256"]
        decision["residuals"].append("scope_unavailable")
        return decision, None
    return decision, {**route, "behavior_basis": basis}


def issued_key(warrant):
    selected = warrant["selected"]
    return (warrant["source_sha256"], warrant["behavior_basis"], warrant["observation_sha256"],
            warrant["rejected_ast_sha256"],
            tuple(selected["scope"]), tuple(selected["required_bodies"]))
