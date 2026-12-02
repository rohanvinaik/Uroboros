"""Propagate scoped support and reduce constructions after a checked receiver edit.

plan joins exact frozen receiver receipts and returns (decision, routing).
One adapter joins a scalar or declared collection collision across authorized histories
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

from . import (
    interface_repair,
    interface_shape,
    interface_transition,
    receiver_ast,
    receiver_repair_move,
    semantic_epoch,
    state_contract,
)

TYPE = "checked_receiver_reasoning"
PRODUCER_FALLBACK = "receiver_reasoning/2"
ARCHIVED_POLICY = "receiver_reasoning/3"
CHECKED_REALIZATION_POLICY = "receiver_reasoning/4"
POLICY = "receiver_reasoning/5"
TYPED_POLICIES = (CHECKED_REALIZATION_POLICY, POLICY)
MAX_HISTORY_ROWS = 256


def _identity(value):
    return hashlib.sha256(interface_repair._wire(value).encode()).hexdigest()


def _calls(prefix):
    # Preserve literal dict and **kwargs order for an exact executed prefix.
    fields = ("method", "args", "kwargs", *state_contract.PUBLIC_CALL_FIELDS)
    return json.dumps([{field: step[field] for field in fields if field in step}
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


def _event(row, step):
    return {"name": step.get("event", row["id"]), "row": row["id"], "phase": "after"}


def _projection(row, prefix, earlier, field):
    step = prefix[-1]
    if "projection" not in step:
        state = (row.get("scalar_state") or {}).get("before")
        if (isinstance(state, dict) and field in state
                and not any(s["method"].startswith("@") or "capture" in s for s in prefix)):
            return {"kind": "plain_receiver_scalar_storage", "digests": state, "read_field": field}, None
        return None, None
    receipt = row.get("public_projection", {})
    if receipt.get("declaration") != step["projection"] or receipt.get("event") != _event(row, step):
        return None, "projection_event_unattested"
    gap = receipt.get("gap") or receipt.get("root_gap")
    if gap:
        return None, gap
    dependencies = receipt.get("dependencies")
    return_fields = receipt.get("return_fields")
    if type(dependencies) is not dict or type(return_fields) is not list or field not in return_fields:
        return None, "projection_observer_dependency_unproved"
    names = {target["handle"] for target in state_contract.projection_targets(step["projection"])
             if "handle" in target}
    origins = {}
    for point, call in zip(earlier, prefix[:-1], strict=True):
        capture = call.get("capture")
        if capture in names:
            event = _event(point, call)
            if point.get("capture_event") != event:
                return None, "projection_capture_event_unattested"
            origins[capture] = event
    if names != origins.keys() or origins != receipt.get("captures"):
        return None, "projection_capture_event_unattested"
    return {
        "kind": "declared_receiver_collection_component",
        "standing": "equal_on_declared_component",
        "read_field": field,
        "declaration": step["projection"],
        "dependencies": dependencies,
    }, None


def _executed_prefix(earlier, prefix):
    if any(point is None for point in earlier):
        return False
    if _calls([point["step"] for point in earlier]) != _calls(prefix[:-1]):
        return False
    return all(
        point["status"] in {"passed", "unjudged"}
        and (point["observed"].keys() in ({"return"}, {"raises"}, {"projected"})
             or point["status"] == "unjudged" and state_contract.capture_attested(point, step))
        for point, step in zip(earlier, prefix[:-1], strict=True)
    )


def _earlier_readings(rows, row, count):
    address = row["id"].rsplit(":", 1)[0]
    return [_identity(rows[f"{address}:{index}"]["observed"]) for index in range(count)]


def _collision(rows, before, histories, members, class_name, incumbent_path, *, typed_expectations=False):
    points = {}
    longer = []
    if len(rows) > MAX_HISTORY_ROWS:
        return [], "state_projection_budget"
    by_id = {row["id"]: row for row in rows}
    gaps = []
    for row in rows:
        if row["status"] not in {"passed", "contradicted"}:
            if row.get("public_projection", {}).get("gap"):
                gaps.append(row["public_projection"]["gap"])
            continue
        joined = interface_repair._prefix_row(before, row["id"], histories)
        if joined is None:
            continue
        _, construct, prefix = joined
        address = row["id"].rsplit(":", 1)[0]
        earlier = [by_id.get(f"{address}:{index}") for index in range(len(prefix) - 1)]
        if not _executed_prefix(earlier, prefix) or _calls([row["step"]]) != _calls(prefix[-1:]):
            continue
        observation, expectation = row["observed"], prefix[-1].get("expect", {})
        channel = state_contract.outcome_channel(prefix[-1])
        supported = expectation.keys() == {channel} or typed_expectations and "any_of" in expectation
        if observation.keys() != {channel} or not supported or not prefix[-1].get("source"):
            continue
        method = members.get(prefix[-1]["method"])
        field = _projective_field(method) if method else None
        if field is None or row.get("method_position") != _method_position(method, class_name, incumbent_path):
            if channel == "projected":
                gaps.append("projection_observer_dependency_unproved")
            continue
        state, gap = _projection(row, prefix, earlier, field)
        if state is None:
            if gap:
                gaps.append(gap)
            continue
        key = (_construct(construct), _calls(prefix), _identity(state), _identity(observation))
        points.setdefault(key, []).append((row, construct, prefix, state, field))
        if len(prefix) >= 2 and prefix[-2]["method"] in members and prefix[-2]["method"] != method.name:
            longer.append((row, construct, prefix, state, field))
    if not points:
        return [], min(gaps, default="no_complete_projective_observer")

    proofs = []
    unproved_producer = False
    for row, construct, prefix, state, field in longer:
        kind, history, step = row["id"].split(":")
        producer_id = f"{kind}:{history}:{int(step) - 1}"
        producer = interface_repair._prefix_row(before, producer_id, histories)
        if producer is None:
            continue
        produced = producer[0]
        if (produced["status"] not in {"passed", "unjudged"} or produced["observed"].keys() != {"return"}
                or "capture" in prefix[-2]):
            continue
        if state["kind"] == "plain_receiver_scalar_storage" and produced.get("scalar_state") != {
            "before": state["digests"], "after": state["digests"],
        }:
            continue
        shorter_key = (_construct(construct), _calls([*prefix[:-2], prefix[-1]]),
                       _identity(state), _identity(row["observed"]))
        for other, other_construct, other_prefix, _, _ in points.get(shorter_key, ()):
            if {other["status"], row["status"]} != {"passed", "contradicted"}:
                continue
            expectations = [other_prefix[-1]["expect"], prefix[-1]["expect"]]
            compatible = (state_contract.compatible_expectations(expectations) if typed_expectations
                          else _identity(expectations[0]) == _identity(expectations[1]))
            if compatible:
                continue
            earlier_count = len(other_prefix) - 1
            if _earlier_readings(by_id, row, earlier_count) != _earlier_readings(by_id, other, earlier_count):
                if state["kind"] == "declared_receiver_collection_component":
                    gaps.append("projection_prefix_reading_differs")
                continue
            action, observer = prefix[-2]["method"], prefix[-1]["method"]
            proof = producer_proof(members[action], class_name, incumbent_path, produced.get("method_position"))
            if proof is None:
                unproved_producer = True
                continue
            proofs.append({
                "kind": "state_collision", "producer": action, "observer": observer,
                "projection": state,
                "producer_no_op": _point(produced, construct, prefix[:-1]),
                "producer_proof": proof,
                "obligations": [_point(other, other_construct, other_prefix), _point(row, construct, prefix)],
            })
    if not proofs:
        return [], "producer_effect_unproved" if unproved_producer else min(gaps, default="no_checked_state_collision")
    return proofs, None


def _absent_member(rows, after, histories, members, candidate_path, active, changed):
    proofs = []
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
        proofs.append({"kind": "missing_receiver_member", "method": name,
                       "site": site, "slot": slot, "case": _point(row, construct, prefix)})
    return proofs, None if proofs else "no_corroborated_receiver_dependency"


def _point_key(construct, prefix):
    return _identity([_construct(construct), _calls(prefix)])


def _item(context, kind, subject, proposition):
    claim = {"kind": kind, "subject": subject, "proposition": proposition, "context": context}
    return {**claim, "id": _identity(claim)}


def _append_claim(claims, supports, claim, facts):
    keys = []
    for fact in facts:
        key = _identity(fact)
        keys.append(key)
        supports[key] = fact
    claims.append({**claim, "support_sets": [sorted(set(keys))]})


def _proof_evidence(context, collisions, missing, source, trial, histories, current, after, previous, *,
                    typed_expectations=False):
    """Normalize typed claims and retain each independently sufficient witness."""
    claims, supports, findings = [], {}, {}
    current_rows, trial_rows = ({row["id"]: row for row in measured["rows"]} for measured in (current, after))
    for proof in (*collisions, *missing):
        kind = proof["kind"]
        if kind == "state_collision":
            subject = {"source": source, "producer": proof["producer"], "observer": proof["observer"],
                       "qualname": proof["producer_proof"]["dispatch"]["qualname"]}
            proposition = {"projection": proof["projection"]}
            points = [proof["producer_no_op"], *proof["obligations"]]
            site = proof["producer_proof"]
            rows = current_rows
        else:
            subject = {"source": trial, "method": proof["method"], "path": proof["slot"]["path"],
                       "binding": proof["site"]["name"]}
            proposition = {"slot": proof["slot"]["incumbent"], "instruction": proof["site"]["opname"]}
            points = [proof["case"]]
            site = proof["site"]
            rows = trial_rows
        claim = _item(context, kind, subject, proposition)
        findings.setdefault(claim["id"], proof)
        _append_claim(claims, supports, claim, [
            {"kind": "checked_occurrence", "context": context, "source": subject["source"],
             "site": site, "point": point,
             "prefix_rows": [_identity(rows[point["row"].rsplit(":", 1)[0] + f":{offset}"])
                             for offset in range(len(point["prefix"]))]}
            for point in points
        ])

    observed_boundaries = {_point_key(point["construct"], point["prefix"])
                           for proof in collisions for point in proof["obligations"]}
    alternatives = {}
    for history in histories:
        construct = history.get("construct", {"args": [], "kwargs": {}})
        for index, step in enumerate(history["steps"]):
            if not step.get("source") or "expect" not in step:
                continue
            prefix = history["steps"][:index + 1]
            key = _point_key(construct, prefix)
            if key not in observed_boundaries or any(
                call["method"].startswith("@") or "capture" in call for call in prefix
            ):
                continue
            proposition = {"outcome": step["expect"]}
            subject = {"boundary": key}
            claim = _item(context, "intent_alternative", subject, proposition)
            _append_claim(claims, supports, claim, [
                {"kind": "authorized_public_point", "context": context, "construct": construct,
                 "prefix": prefix}
            ])
            alternatives.setdefault(key, {})[claim["id"]] = proposition
    propagated = semantic_epoch.propagate_supports(previous, context, claims, supports)
    propagated["intent_conflicts"] = [
        {"boundary": key, "alternatives": list(options)}
        for key, options in alternatives.items()
        if len(options) > 1 and (not typed_expectations or not state_contract.compatible_expectations(
            [proposition["outcome"] for proposition in options.values()],
        ))
    ]
    active = {claim["id"]: findings[claim["id"]] for claim in propagated["claims"]
              if claim["live_support_sets"] and claim["id"] in findings}
    return propagated, active


def _alternative(form, scope=(), required=(), *, realization=None, support=None, claims=(), dependencies=()):
    return {"form": form, "scope": list(scope), "required_bodies": list(required),
            "realization": realization, "support": support, "claims": list(claims),
            "dependencies": list(dependencies)}


def _join_move(left, right):
    if not (set(left["scope"]) & set(right["scope"])
            or set(left["dependencies"]) & set(right["dependencies"])):
        return None
    return _alternative(
        "joined_body_requirements",
        dict.fromkeys([*left["scope"], *right["scope"]]),
        dict.fromkeys([*left["required_bodies"], *right["required_bodies"]]),
        claims=dict.fromkeys([*left["claims"], *right["claims"]]),
        dependencies=dict.fromkeys([*left["dependencies"], *right["dependencies"]]),
    )


def _problem(findings, normalize, *, adopted):
    """Instantiate finite moves from direct checked dependencies and role overlap."""
    diagnostic, options, constraints = [], [], []
    if normalize:
        diagnostic.append(_alternative("repeat_rejected_source", realization=normalize))
        constraints.append({"forbidden_realization": normalize, "reason": "checked_rejected_source",
                            "support": normalize})
    missing = {}
    for claim, proof in findings.items():
        support = _identity(proof)
        if proof["kind"] == "state_collision":
            producer, observer = proof["producer"], proof["observer"]
            diagnostic.append(_alternative("observer_projection", [observer], [observer],
                                           support=support, claims=[claim]))
            options.append(_alternative("producer_with_observer", [producer, observer], [producer],
                                        support=support, claims=[claim]))
            constraints.append({"affected_bodies": [producer, observer], "requires_change": [producer],
                                "reason": "equal_projection_requires_distinct_outcomes", "support": support,
                                "claim": claim})
        else:
            name = proof["method"]
            missing.setdefault(name, []).append(claim)
    for owner, claims in missing.items():
        binding_dependencies = {
            _identity([proof["site"]["qualname"].split(".")[0], proof["site"]["name"],
                       _construct(proof["case"]["construct"])])
            for proof in (findings[claim] for claim in claims)
        }
        options.append(_alternative("repair_owner", [owner], [owner],
                                    support=_identity(findings[claims[0]]), claims=claims,
                                    dependencies=sorted(binding_dependencies)))
    sites = [
        {**_alternative("replace_member_slot", [owner], support=_identity(proof), claims=claims),
         "replacement": {"slot": proof["slot"], "site": proof["site"]}}
        for owner, claims in missing.items() if adopted and len(claims) == 1
        for proof in (findings[claims[0]],)
    ]
    # Join groups only where direct evidence names a shared method capability.
    # The closure is an additional experiment; preserve each narrower branch.
    joined = []
    for index, option in enumerate(options):
        move = option
        remaining = [other for offset, other in enumerate(options) if offset != index]
        while pending := [other for other in remaining if _join_move(move, other) is not None]:
            for other in pending:
                combined = _join_move(move, other)
                if combined is not None:
                    move = combined
                remaining.remove(other)
        move["claims"].sort()
        if move is not option and not any(set(existing["claims"]) == set(move["claims"]) for existing in joined):
            joined.append(move)
    return [*diagnostic, *sites, *options, *joined], constraints


def _protected_observer_alternative(incoming, issued, findings, incumbent, candidate, after,
                                    transition, histories, shape, members, candidate_path):
    """Open a narrower experiment after the issued observer slot lost a control."""
    if not isinstance(incoming, dict) or incoming.get("type") != TYPE or not incoming.get("propagation"):
        return None
    if (incoming.get("source_sha256") != transition["baseline"]
            or incoming.get("behavior_basis") != transition["basis"]
            or incoming.get("observation_sha256") != transition["baseline_observation"]
            or issued_key(incoming) not in issued
            or not transition["lost"]):
        return None
    selected = incoming["selected"]
    required, scope = selected["required_bodies"], selected["scope"]
    if len(required) != 1 or len(scope) != 2 or required[0] not in scope:
        return None
    producer, = required
    observer, = set(scope) - {producer}
    changed, _ = interface_transition._replacements(incumbent, candidate, shape["class_name"])
    if not changed or changed.keys() != {producer, observer}:
        return None
    for claim, proof in findings.items():
        if (claim not in selected["claims"] or proof["kind"] != "state_collision"
                or (proof["producer"], proof["observer"]) != (producer, observer)):
            continue
        control = proof["obligations"][0]
        if (control["row"] not in transition["lost"] or control["row"] not in incoming["protected"]
                or any(step["method"] == producer for step in control["prefix"])):
            continue
        joined = interface_repair._prefix_row(after, control["row"], histories)
        if joined is None:
            continue
        row, construct, prefix = joined
        if row.get("method_position") != _method_position(members[observer], shape["class_name"], candidate_path):
            continue
        return {
            **_alternative("producer_only", [producer], [producer], support=_identity(proof), claims=[claim]),
            "preconditions": {
                "kind": "optional_observer_edit_lost_protected_control", "wider_action": incoming["decision_sha256"],
                "incumbent_source": transition["baseline"], "rejected_source": transition["candidate"],
                "protected_observer": observer, "retained_control": control,
                "rejected_control": _point(row, construct, prefix),
            },
        }
    return None


def _violates(move, constraint):
    if "forbidden_realization" in constraint:
        return move["realization"] == constraint["forbidden_realization"]
    return (set(constraint["affected_bodies"]) & set(move["scope"])
            and not set(constraint["requires_change"]) <= set(move["required_bodies"]))


def _reduce(alternatives, constraints, declined, *, blocked=False):
    """Apply the same constraints to every finite move, then prefer smaller scope."""
    for move in alternatives:
        conflicts = [constraint for constraint in constraints if _violates(move, constraint)]
        if conflicts:
            move.update(standing="excluded", reason=conflicts[0]["reason"], exclusions=conflicts)
        elif blocked:
            move.update(standing="blocked", reason="conflicting_authorized_outcomes")
        elif _move_key(move) in declined:
            move.update(standing="spent", reason="same_scope_already_issued_on_checked_basis")
        else:
            move.update(standing="eligible", reason=None)
    viable = [move for move in alternatives if move["standing"] == "eligible"]
    selected = min(viable, key=lambda move: len(move["scope"]), default=None)
    return alternatives, selected


def plan(incumbent, candidate, before, after, transition, *, shape, histories, basis, observer,
         incumbent_path, candidate_path, issued, adopted=False, previous=None, incoming=None, policy=POLICY):
    """Return a source/basis/observation-bound decision and any scoped compiler plan."""
    incumbent_path, candidate_path = (Path(path).resolve() for path in (incumbent_path, candidate_path))
    try:
        if incumbent_path.read_bytes() != incumbent.encode():
            return {"code": "receiver_reasoning:stale_incumbent"}, None
        if candidate_path.read_bytes() != candidate.encode():
            return {"code": "receiver_reasoning:stale_candidate"}, None
    except OSError:
        return {"code": "receiver_reasoning:unavailable_source"}, None
    return derive_checked(
        incumbent, candidate, before, after, transition, shape=shape, histories=histories,
        basis=basis, observer=observer, incumbent_path=str(incumbent_path), candidate_path=str(candidate_path),
        issued=issued, adopted=adopted, previous=previous, incoming=incoming, policy=policy,
    )


def _checked_realization(retained, rejected, transition):
    def outcome(row):
        return {key: row[key] for key in ("status", "observed") if key in row}

    return {
        "python_diff": receiver_ast.realization_diff(retained, rejected),
        "transition": transition["code"],
        "changed_checks": [
            {"check": row["id"], "retained": outcome(row["before"]), "rejected": outcome(row["after"])}
            for row in transition["changes"]
        ],
    }


def derive_checked(incumbent, candidate, before, after, transition, *, shape, histories, basis, observer,
                   incumbent_path, candidate_path, issued, adopted=False, previous=None,
                   incoming=None, policy=None):
    """Reapply the reducer to exact source bytes and their verified native paths."""
    if policy not in (None, PRODUCER_FALLBACK, ARCHIVED_POLICY, *TYPED_POLICIES):
        return {"code": "receiver_reasoning:unavailable_policy"}, None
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
    try:
        old, new = (interface_shape._module(source) for source in (incumbent, candidate))
        members = [interface_shape._members(cls, interface=False) for _, cls in (old, new)]
    except (ValueError, SyntaxError, interface_shape._Refusal):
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
        shape["class_name"], str(selected_path), typed_expectations=policy in TYPED_POLICIES,
    )
    changed = {name for name in active & members[1].keys() if name not in members[0]
               or ast.dump(members[0][name]) != ast.dump(members[1][name])}
    prerequisite, dependency_gap = _absent_member(after["rows"], after, histories, members[1],
                                                   str(candidate_path), shape, active if adopted else changed)
    protected_unverified = any(item["before"] == "passed" for item in transition["unavailable"])
    measurement_open = policy in (ARCHIVED_POLICY, *TYPED_POLICIES) and protected_unverified and not transition["lost"]
    normalize = None if adopted or measurement_open else receiver_ast.source_ast_sha256(candidate)
    identity = {name: transition[name] for name in ("baseline", "candidate", "basis", "baseline_observation",
                                                    "candidate_observation", "gained", "lost", "code")}
    context = {
        "behavior_basis": basis, "observer_sha256": observer,
        "histories_sha256": interface_repair.histories_sha256(histories),
        "declarations_sha256": _identity([shape["class_name"], shape["signatures"]]),
    }
    propagated, findings = _proof_evidence(
        context, collision, prerequisite, source_digest, trial, histories, current, after, previous,
        typed_expectations=policy in TYPED_POLICIES,
    )
    exclusions = dict((previous or {}).get("exclusions", {}))
    if normalize:
        exclusion = {"ast_sha256": normalize, "source_sha256": source_digest,
                     "rejected_source_sha256": trial, "context": context,
                     "baseline_observation": observation,
                     "candidate_observation": transition["candidate_observation"]}
        if policy in TYPED_POLICIES:
            exclusion["checked_realization"] = _checked_realization(incumbent, candidate, transition)
        exclusions[_identity(exclusion)] = exclusion
    propagated["exclusions"] = exclusions
    alternatives, constraints = _problem(findings, normalize, adopted=adopted)
    if policy is not None and not adopted:
        narrow = _protected_observer_alternative(
            incoming, issued, findings, incumbent, candidate, after, transition, histories, shape, members[1],
            candidate_path,
        )
        if narrow is not None:
            alternatives.append(narrow)
    decision = {
        "code": "receiver_reasoning:open",
        "type": TYPE, "source_sha256": source_digest, "behavior_basis": basis, "observer_sha256": observer,
        "observation_sha256": observation, "candidate_adopted": adopted,
        "transition": identity, "findings": list(findings.values()), "constraints": constraints,
        "finding_claims": list(findings),
        "alternatives": alternatives, "selected": None, "propagation": propagated,
        "rejected_ast_sha256": normalize,
        "protected": sorted(row["id"] for row in current["rows"] if row["status"] == "passed"),
        "residuals": [gap for gap in (state_gap, dependency_gap) if gap],
    }
    if policy is not None:
        decision["policy"] = policy
    return next_move(decision, source, shape, issued)


def _move_key(move):
    return tuple(move["scope"]), tuple(move["required_bodies"]), _identity(move.get("replacement"))


def next_move(decision, source, shape, issued):
    """Select against the same checked generation after a compiler-only refusal."""
    decision = {key: value for key, value in decision.items() if key not in {"decision_sha256", "issued_findings"}}
    decision["alternatives"] = [
        {k: v for k, v in option.items() if k not in {"standing", "reason", "exclusions"}}
        for option in decision["alternatives"]
    ]
    _, selected = _reduce(
        decision["alternatives"], decision["constraints"],
        {key[-1] for key in issued if key[:-1] == _issued_context(decision)},
        blocked=bool(decision["propagation"]["intent_conflicts"]),
    )
    decision.update(code="receiver_reasoning:open", selected=None)
    if selected is not None:
        decision.update(
            code="receiver_reasoning:construct", selected=selected,
            issued_findings=[proof for claim, proof in zip(decision["finding_claims"], decision["findings"], strict=True)
                             if claim in selected["claims"]],
        )
        decision["decision_sha256"] = _identity(decision)
        route = receiver_repair_move.prepare_scope(source, shape, selected["scope"], warrant=decision,
                                                  use_declaration=True)
        if route is not None:
            return decision, {**route, "behavior_basis": decision["behavior_basis"]}
        del decision["decision_sha256"]
        del decision["issued_findings"]
        decision.update(code="receiver_reasoning:open", selected=None)
        blocker = "scope_unavailable"
    else:
        blocker = ("conflicting_authorized_outcomes" if decision["propagation"]["intent_conflicts"]
                   else "supported_construction_exhausted")
    if decision["findings"]:
        decision["residuals"] = [*decision["residuals"], blocker]
        decision["open_distinction"] = {"kind": "receiver_construction", "blocker": blocker}
    return decision, None


def exclusions(propagation, source, basis, observer, histories, shape, observation):
    """Project comparable exclusions onto any wire form, including an open request."""
    context = {
        "behavior_basis": basis, "observer_sha256": observer,
        "histories_sha256": interface_repair.histories_sha256(histories),
        "declarations_sha256": _identity([shape["class_name"], shape["signatures"]]),
    }
    return [
        {"id": key, **item} for key, item in propagation.get("exclusions", {}).items()
        if item["context"] == context and item["source_sha256"] == source
        and item["baseline_observation"] == _identity(observation)
    ]


def _issued_context(warrant):
    return (warrant["source_sha256"], warrant["behavior_basis"], warrant["observation_sha256"],
            tuple(claim["id"] for claim in warrant["propagation"]["claims"] if claim["live_support_sets"]))


def issued_key(warrant):
    return (*_issued_context(warrant), _move_key(warrant["selected"]))
