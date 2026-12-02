"""Adapt the shared semantic controller to public receiver histories.

``prepare(document, signatures)`` seats explicit and synthesized probes and
returns the variant family and, when requested, the exact synthesis receipt.
``Session.plan()`` and ``Session.checked(...)`` use the same
shared epoch before and after observing a probe. ``history(plan)`` accepts
only a receiver singleton. ``coverage(plan, semantics, signatures)`` appends
that public prefix through the existing receiver contract validator. For a
compound observation, an earlier action's reviewed literal expectation and
the derived terminal return are separate obligations on this *same* history.
A matching terminal point never discharges the earlier judgment. Receiver
projections use the projected outcome channel throughout execution and seating.
"""

from __future__ import annotations

import json
from collections import defaultdict
from copy import deepcopy
from dataclasses import dataclass

from . import receiver_inquiry, state_contract

READY = "receiver_semantic:ready"
HISTORY = "receiver_semantic:history"
QUESTION_LIMIT = 32
TARGET_POLICY = "receiver_public_targets/1"
PRIMARY_REQUEST = "Grounded public relations and enrolled history identities:\n"
COMPANION_REQUEST = "Independently grounded public targets:\n"
_SET_ITEM = state_contract.HANDLE_ACTION


def _target_closure(validated, probe):
    """Identify positive rules that exhaust the public result on this binding."""
    from ..semantics import relational_contract, relational_eval

    document = validated["contract"]
    output, bindings = probe["output"], probe["bind"]
    domain = document["roles"][output]["domain"]
    detached, language = relational_contract._prepare({**document, "obligations": []})
    facts = [{"id": "receiver_target_binding", "basis": detached["basis"], "bindings": bindings}]
    fixed = {language.names[name] for name in bindings}
    fixed.update(index for index, values in enumerate(language.domains)
                 if len(values) == 1 and index != language.names[output])

    def entailed(query):
        if not language.predicate(relational_contract._wire(query)).free <= fixed:
            return False
        return relational_eval.evaluate(detached, facts, query)["code"] == "semantic_eval:entailed"

    def inside(term):
        return any(entailed({"op": "eq", "args": [term, {"literal": value}]}) for value in domain)

    def closes(term):
        op, args = term.get("op"), term.get("args", ())
        if op == "eq":
            left, right = args
            return ((left == {"ref": output} and inside(right))
                    or (right == {"ref": output} and inside(left)))
        if op == "and":
            return any(closes(part) for part in args)
        if op == "or":
            return all(closes(part) for part in args)
        if op == "implies" and closes(args[1]):
            # A guard must follow from the scoped binding alone. A target
            # result constrained by other rules cannot settle its own guard.
            return entailed(args[0])
        return False

    return [rule["id"] for rule in document["obligations"] if closes(rule["predicate"])]


class _UngroundedDefault(ValueError):
    """A named role relies on a default whose value cannot be read without execution."""


def _target_arguments(step, signatures, bindings):
    name = step["method"]
    values, ungrounded = state_contract.bind_public_arguments(
        name, signatures[name], step.get("args", []), step.get("kwargs", {}),
    )
    if unresolved := [role for role in bindings if role in ungrounded]:
        raise _UngroundedDefault(unresolved[0])
    if any(state_contract._json(value) != state_contract._json(values[role])
           for role, value in bindings.items() if role in values):
        raise TypeError("An authored role binding disagrees with the declared call argument")
    return values


def _public_prefixes(history):
    """Use the physical call identity of state_contract, without event labels."""
    constructor = history.get("construct", {"args": [], "kwargs": {}})
    prefix = state_contract._digest(json.dumps(constructor, allow_nan=False))
    for step in history["steps"]:
        call = json.dumps(state_contract.step_identity(step, include_event=False), allow_nan=False)
        prefix = state_contract._digest(prefix + call)
        yield prefix


def _opening_grounds(probe, lowered):
    """Associate each judgment with the assertion at its own public occurrence."""
    support = probe["support"]
    terminal = probe["execution"]["point"]
    for point, step in enumerate(lowered["steps"]):
        if "expect" not in step:
            yield []
        elif point == terminal:
            sources = [{"kind": "relational_target", "expected": step["expect"], **support}]
            explicit = probe["execution"]["history"]["steps"][point].get("expect")
            if explicit is not None:
                sources.append({"kind": "authored_terminal_expectation", "probe": probe["id"], "point": point,
                                "expected": explicit, "authority": support["authority"]})
            yield sources
        else:
            exact_point = probe.get("reviewed_points", {}).get(str(point))
            ground = ({"kind": "reviewed_finite_prefix", "source": exact_point} if exact_point is not None else
                      {"kind": "authored_prefix_expectation"})
            yield [{**ground, "probe": probe["id"], "point": point, "expected": step["expect"],
                    "authority": support["authority"]}]


def _compose_targets(proposals, semantics, signatures):
    """Seat all applicable grounds before selecting which histories can run."""
    grounds, conflicts, judgments = defaultdict(list), {}, {}
    for number, history in enumerate(semantics["histories"]):
        for point, (key, step) in enumerate(zip(_public_prefixes(history), history["steps"], strict=True)):
            if "expect" in step:
                grounds[key].append({"kind": "existing_public_history", "history": number, "point": point,
                                     "expected": step["expect"], "source": step["source"]})
    for probe, history in proposals:
        for key, sources in zip(_public_prefixes(history), _opening_grounds(probe, history), strict=True):
            grounds[key].extend(sources)
    for key, support in grounds.items():
        if not support:
            continue
        expectations = [ground["expected"] for ground in support]
        if not state_contract.compatible_expectations(expectations):
            conflicts[key] = {"code": "state_contract:conflicting_history", "prefix": key,
                              "supports": sorted(support, key=state_contract._json)}
        else:
            judgments[key] = state_contract.combine_expectations(expectations)
    checks, unresolved = [], [conflicts[key] for key in sorted(conflicts)]
    for probe, history in proposals:
        keys = list(_public_prefixes(history))
        if any(key in conflicts for key in keys):
            continue
        selected = {**probe, "judgment": judgments[keys[-1]],
                    "point_expectations": [judgments.get(key) for key in keys],
                    "point_supports": [sorted(grounds[key], key=state_contract._json) for key in keys]}
        lowered = coverage({"selected": selected}, semantics, signatures, allow_single=True)
        if lowered["code"] != HISTORY:
            unresolved.append({**probe["support"], "code": lowered["code"], "detail": lowered.get("detail")})
            continue
        semantics = lowered["semantics"]
        checks.append({"probe": selected, "history": len(semantics["histories"]) - 1})
    return semantics, checks, unresolved


def target_opening(session, semantics, signatures, *, reviewed_cases=()):
    """Enroll independently supported public targets alongside the rival plan."""
    from . import semantic_questions

    seat = session.seated
    plan = semantic_questions.plan(seat, session.family, None, public=True)
    comparisons = {row["probe"]: row for row in plan["comparisons"]}
    source_support = {witness["probe"]: witness
                      for case in reviewed_cases for witness in case["witnesses"]}
    proposals, unresolved = [], []
    for probe in seat["probes"]:
        identity = probe["id"]
        if probe["mode"] != "receiver":
            continue
        comparison = comparisons.get(identity, {})
        target = comparison.get("target")
        role = seat["validated"]["contract"]["roles"][probe["output"]]
        execution = probe["execution"]
        step = execution["history"]["steps"][execution["point"]]
        support = {"probe": identity, "bindings": probe["bind"], "execution": execution, "authority": seat["authority"]}
        try:
            bound = _target_arguments(step, signatures, probe["bind"])
        except _UngroundedDefault as error:
            unresolved.append({**support, "code": "receiver_semantic:target_default_ungrounded", "argument": str(error)})
            continue
        except (KeyError, TypeError, state_contract._Refused) as error:
            unresolved.append({**support, "code": "receiver_semantic:target_arguments", "detail": str(error)})
            continue

        def output(values):
            return [expected_outcome(step, value) for value in values]
        closure = _target_closure(seat["validated"], probe)
        support.update(target=target, closure=closure, bound_arguments=bound, membership=[
            {key: reading[key] for key in ("value", "code", "support")}
            for reading in comparison.get("target_evidence", [])
        ])
        reviewed = source_support.get(identity)
        if reviewed is not None:
            support["channel_authorities"] = {
                tag: ground for tag, ground in reviewed["channel_authorities"].items()
                if (reviewed["action_point"] if tag == "action_return" else reviewed["terminal_point"]) == execution["point"]
            }
        if not target or not closure and len(target) == len(role["domain"]):
            unresolved.append({**support, "code": "receiver_semantic:target_open"})
            continue
        allowed = output(target)
        expected = allowed[0] if closure and len(allowed) == 1 else {"any_of": allowed}
        if not closure:
            expected["domain"] = output(role["domain"])
            unresolved.append({**support, "code": "receiver_semantic:target_domain_open"})
        selected = {**probe, "judgment": expected, "basis": seat["basis"], "support": support,
                    "separates": comparison["separates"]}
        if reviewed is not None:
            selected["reviewed_points"] = reviewed["prefix_authorities"]
        if closure and len(target) == 1:
            selected["expected"] = target[0]
        lowered = coverage({"selected": selected}, {"histories": []}, signatures, allow_single=True)
        if lowered["code"] != HISTORY:
            unresolved.append({**support, "code": lowered["code"], "detail": lowered.get("detail")})
            continue
        proposals.append((selected, lowered["semantics"]["histories"][-1]))
    semantics, checks, conflicts = _compose_targets(proposals, semantics, signatures)
    unresolved.extend(conflicts)
    return {"code": "receiver_semantic:opening_ready" if checks else "receiver_semantic:opening_gap",
            "policy": TARGET_POLICY, "plan": plan, "checks": checks,
            "unresolved": unresolved, "semantics": semantics}


def sole_separating_target(opening, session):
    """A single complete target can use the seeded observable question route."""
    if len(session.seated["probes"]) != 1 or len(opening["checks"]) != 1 or opening["unresolved"]:
        return False
    probe = opening["checks"][0]["probe"]
    execution = probe["execution"]
    point = execution["point"]
    return ("expected" in probe and bool(probe["separates"])
            and state_contract.outcome_verdict(expected_outcome(execution["history"]["steps"][point], probe["expected"]),
                                              probe["judgment"]) == "passed")


def enrolled_selection(plan, target):
    """Keep an admitted question's identity and use the separately seated public judgment."""
    selected = plan.get("selected")
    if selected is None or target is None or selected["id"] != target["id"]:
        return None
    if (state_contract._json(selected["execution"]) != state_contract._json(target["execution"])
            or state_contract._json(selected.get("expected")) != state_contract._json(target.get("expected"))
            or selected["basis"] != target["basis"]):
        return None
    return {**target, "separates": selected["separates"]}


def enrolled_checks(history):
    """Project the executable prefix's judgments and the grounds at their own points."""
    return [
        {"point": point, "expected": step["expect"], "grounds": step["source"]["grounds"]}
        for point, step in enumerate(history["steps"])
        if "expect" in step and "grounds" in step["source"]
    ]


def prepare(document, signatures):
    from uroboros.semantics import relational_contract, semantic_operators

    from . import semantic_contract, semantic_synthesis

    required = {"contract", "authority", "probes", "policy"}
    if (
        not isinstance(document, dict)
        or not required <= document.keys() <= required | {"experiments"}
    ):
        return {
            "code": "receiver_semantic:fields",
            "detail": "Expected contract, authority, probes and policy.",
        }
    authored = {key: document[key] for key in ("contract", "authority", "probes")}
    synthesis = None
    if "experiments" in document:
        if type(authored["probes"]) is not list:
            return {
                "code": "semantic_seat:probe",
                "detail": "Expected an ordered list of explicit probes",
            }
        validated = relational_contract.validate(authored["contract"])
        if validated["code"] != "semantic_contract:ready":
            return {
                "code": "semantic_seat:contract",
                "detail": f"{validated['code']}: {validated['detail']}",
            }
        synthesis = semantic_synthesis.synthesize(validated, document["experiments"])
        if synthesis["code"] not in {"semantic_synthesis:ready", "semantic_synthesis:bounded"}:
            return synthesis
        authored["probes"] = [*authored["probes"], *synthesis["probes"]]
    provenance = {"synthesis": synthesis} if synthesis is not None else {}
    seated = semantic_contract.seat(authored, signatures, document["policy"])
    if seated["code"] != "semantic_seat:ready":
        return {**seated, **provenance}
    family = semantic_operators.generate(
        seated["validated"], seated["policy"], None, None
    )
    if family["code"] not in {"semantic_variants:ready", "semantic_variants:bounded"}:
        return {**family, **provenance}
    return {"code": READY, "seated": seated, "family": family, **provenance}


def opening(session, semantics, signatures, *, required=(), only_required=False, allow_single=False):
    """Validate reviewed receiver predictions on their full public prefixes before construction.

    Return the closed cover and the extended history basis, or a named refusal.
    Unambiguous controls with no distinguishing rival remain executable checks.
    Intent probes and non-singleton predictions remain in the plan as residuals.
    """
    plan = session.plan()
    chosen = set(plan["coverage"]["chosen"]) | set(required)
    comparisons = {row["probe"]: row for row in plan["comparisons"]}
    checks = []
    unresolved = []
    for probe in session.seated["probes"]:
        identity = probe["id"]
        if only_required and identity not in required:
            continue
        comparison = comparisons.get(identity)
        if not comparison:
            continue
        target = comparison["target"]
        if probe["mode"] == "intent" or target is None or len(target) != 1:
            unresolved.append({"probe": identity, "mode": probe["mode"], "target": target})
            continue
        if identity not in chosen and comparison["separates"]:
            continue
        selected = {**probe, "expected": target[0], "basis": plan["basis"], "separates": comparison["separates"]}
        lowered = coverage({"selected": selected}, semantics, signatures, allow_single=allow_single)
        if lowered["code"] != HISTORY:
            return {"code": lowered["code"], "plan": plan, "detail": lowered.get("detail")}
        semantics = lowered["semantics"]
        checks.append({"probe": selected, "history": len(semantics["histories"]) - 1})
    if not checks or set(required) - {row["probe"]["id"] for row in checks}:
        return {"code": "receiver_semantic:opening_gap", "plan": plan}
    return {"code": "receiver_semantic:opening_ready", "plan": plan, "checks": checks,
            "unresolved": unresolved, "semantics": semantics}


def opening_view(seated, opening):
    """Expose only grounded obligations and their public witnesses to the writer."""
    rows = {}
    for row in opening["checks"]:
        probe = row["probe"]
        judgment = ({"expected": probe["expected"]} if "judgment" not in probe else
                    {"expected": probe["judgment"], "support": probe["point_supports"][-1]})
        rows[probe["id"]] = {"output": probe["output"], "bindings": probe["bind"],
                             "history": row["history"], **judgment}
    view = {"basis": seated["basis"], "authority": seated["authority"], "histories": rows,
            "relations": _construction_relations(seated, rows, [])}
    if opening.get("policy") == TARGET_POLICY:
        view["observation_links"] = opening_links(opening, opening["semantics"]["histories"])
    return view


def authored_single_needed(session, semantics):
    return semantics["code"] == "state_contract:no_cross_call_observation" or (
        semantics["code"] == "state_contract:no_evidence" and any(
            probe["mode"] == "receiver" and probe["execution"]["point"] == 0 for probe in session.seated["probes"]
        )
    )


def authored_opening(session, semantics, signatures, *, initial_only=False):
    comparisons = {row["probe"]: row for row in session.plan()["comparisons"]}
    if not initial_only and any(row["separates"] for row in comparisons.values()):
        return None
    required = [probe["id"] for probe in session.seated["probes"] if probe["mode"] == "receiver"
                and (initial_only or not comparisons.get(probe["id"], {}).get("separates"))]
    if not required:
        return None
    planned = opening(session, semantics, signatures, required=required, only_required=True, allow_single=True)
    if planned["code"] == "receiver_semantic:opening_gap":
        return {**planned, "code": "receiver_semantic:authored_observation_open", "detail": required}
    return {**planned, "authored_required": required}


def opening_links(opening, histories):
    """Map the seated public dependencies to exact observation row identifiers."""
    links = {}
    for row in opening["checks"]:
        number = row["history"]
        probe = row["probe"]
        prefix = {}
        for index, step in enumerate(histories[number]["steps"]):
            if step["method"] != _SET_ITEM:
                prefix[step["method"]] = None
            links[f"history:{number}:{index}"] = {
                "probe": probe["id"], "history": number, "point": index, "cone": list(prefix),
                **({"relation": probe["output"]} if "point_supports" not in probe or index == probe["execution"]["point"] else {}),
                "expected": step.get("expect"),
                **({"support": probe["point_supports"][index]} if "point_supports" in probe else {}),
            }
    return links


def checked_targets(links, projection, measured, histories, authority, source, behavior_basis, observer):
    """Record which enrolled public targets retain a complete observed prefix."""
    from . import receiver_public_trial

    completed = projection["completed_steps"]
    rows = {row["id"]: row for row in measured["rows"]}
    checks = {}
    for identity, link in links.items():
        scope = f"history:{link['history']}"
        point = link["point"]
        prefix = {f"{scope}:{index}" for index in range(point)}
        row = rows.get(identity)
        step = histories[link["history"]]["steps"][point]
        if identity in completed:
            standing = "checked"
        elif scope in projection["interrupted"] or not prefix <= completed:
            standing = "unreached"
        elif not receiver_public_trial.row_matches(row, step, point):
            standing = "unavailable"
        elif "unavailable" in row.get("observed", {}):
            standing = "unavailable"
        else:
            standing = state_contract.observed_verdict(row)
        checks[identity] = {"link": link, "standing": standing}
    return {
        "authority": authority, "source_sha256": source, "behavior_basis": behavior_basis, "observer_sha256": observer,
        "checks": checks,
    }


@dataclass
class Session:
    seated: dict
    family: dict
    epoch: dict | None = None
    coverage_start: int = 0
    coverage_histories: tuple = ()
    active_residual: dict | None = None
    normative_prefix: bool = False
    enrolled_target: dict | None = None

    def lower_question(self, plan, semantics, signatures):
        """Lower the admitted question on the already-enrolled prefix where applicable."""
        selected = enrolled_selection(plan, self.enrolled_target)
        if selected is not None:
            lowered = coverage({"selected": selected}, semantics, signatures, allow_single=True)
            return lowered, selected
        return coverage(plan, semantics, signatures), None

    def plan(self, *, repair=False, subject=None):
        from . import semantic_questions

        if subject is None and self.epoch is not None:
            subject = self.epoch["incumbent"]
        receiver = ({"source": subject["source"], "observer": subject["observer"], "repair": repair,
                     **({"normative_prefix": True} if self.normative_prefix else {})}
                    if subject is not None else None)
        return semantic_questions.plan(
            self.seated, self.family, self.epoch or {"asked": []}, None, receiver=receiver
        )

    def advance(self, kind, **evidence):
        from . import semantic_epoch

        decision = semantic_epoch.advance(
            self.epoch,
            {"kind": kind, "basis": self.seated["basis"], **evidence},
            self.seated,
            None,
        )
        self.epoch = decision["epoch"]
        return decision

    def checked(self, receipt, semantics, source, observer, behavior_basis):
        histories = semantics["histories"]
        if receipt.get("semantic_execution") != execution_receipt(source, observer, behavior_basis, histories):
            return {"code": "semantic_epoch:public_basis", "action": "inspect_observation",
                    "epoch": deepcopy(self.epoch), "evidence": {"reason": "unattested_receiver_execution"}}
        snapshot = {
            "source": source,
            "observer": observer,
            "rows": _rows(receipt, semantics, behavior_basis, self.seated["probes"],
                          normative_prefix=self.normative_prefix, enrolled_target=self.enrolled_target),
            "public": {
                "basis": self.seated["basis"], "behavior_basis": behavior_basis,
                "points": _public_points(receipt, histories, self.seated["probes"],
                                         normalized_prefix=self.enrolled_target is not None),
            },
        }
        existing = sum(not _is_probe(h) for h in histories)
        for number, h in enumerate(self.coverage_histories, self.coverage_start):
            if number >= existing:
                snapshot["rows"].extend(_unreached(f"history:{number}", h["steps"]))
        decision = self.advance("checked", observation=snapshot)
        if decision["code"] == "semantic_epoch:ready":
            if self.enrolled_target is not None:
                checked_history = next((history for history in histories if _is_probe(history)
                                        and history["steps"][-1]["source"]["probe"] == self.enrolled_target["id"]), None)
                if checked_history is not None:
                    decision["enrolled_checks"] = enrolled_checks(checked_history)
            residual = self.plan(subject=snapshot).get("behavioral_residual")
            if residual is not None:
                before = self.active_residual
                prior = before["rivals"] if before is not None else {}
                decision["behavioral"] = residual
                decision["evidence"]["behavioral_delta"] = {
                    "incumbent": before["source"] if before is not None else None,
                    "candidate": source,
                    "rivals": {key: {"before": prior.get(key, {}).get("standing", "unclassified"),
                                     "after": row["standing"]}
                               for key, row in residual["rivals"].items()
                               if prior.get(key, {}).get("standing", "unclassified") != row["standing"]},
                }
                if decision["evidence"]["adopted"] == source:
                    self.active_residual = residual
        return decision

    def construction_requirement(self, plan, checked, row_id, *, question=None):
        """Project admitted source evidence without planning or evaluating again."""
        from .semantic_contract import _digest, _wire
        from .semantic_questions import execution_keys

        if checked["code"] != "semantic_epoch:ready" or checked["action"] != "repair":
            return None
        probe = plan["selected"]
        reason = plan.get("receiver_question")
        evidence = checked["evidence"]
        residual = checked.get("behavioral", {})
        if reason is None:
            if (question is None or question["action"] != "observe"
                    or question["evidence"].get("plan_digest") != _digest(plan)
                    or _wire(question["evidence"].get("probe")) != _wire(probe)
                    or probe["id"] not in question["epoch"]["asked"]
                    or not question["epoch"]["history"]):
                return None
            incumbent = question["epoch"]["incumbent"]
            if incumbent is None:
                return None
            origin = question["epoch"]["history"][-1]["digest"]
        else:
            incumbent, origin = reason, reason["after"]
        subject = {"source": incumbent["source"], "observer": incumbent["observer"], "basis": self.seated["basis"]}
        if (
            plan["basis"] != subject["basis"] or probe["basis"] != subject["basis"]
            or self.family["basis"] != self.seated["validated"]["basis"]
            or evidence["previous"] != origin
            or evidence["adopted"] != subject["source"]
            or any(record.get(k) != v for record in (evidence, residual) for k, v in subject.items())
        ):
            return None

        pid, execution = probe["id"], probe["execution"]
        obligation = f"probe:{pid}:{execution['point']}"
        if obligation not in evidence["obligations"]:
            return None
        key = execution_keys(execution["history"], execution["point"])[-1]
        step = execution["history"]["steps"][execution["point"]]
        expected = expected_outcome(step, probe["expected"])
        anchor = next((p for p in evidence["public"]["points"]
                       if p["key"] == key and p["row"] == row_id and p["standing"] == "contradicted"
                       and ("outcome" in p or "return_kind" in p)
                       and _wire(p.get("expected")) == _wire(expected)), None)
        if anchor is None or (reason is None and "return_kind" not in anchor):
            return None
        if "return_kind" in anchor and not state_contract.return_kind_refutes(anchor["return_kind"], expected):
            return None

        witnesses, exclusions = _exclusion_projection(self.seated, self.family, residual, evidence["digest"])
        witnesses[pid] = _construction_witness(probe, anchor)
        return deepcopy({
            **subject, "obligation": obligation, "history": pid,
            "observation": witnesses[pid]["observation"], "expected": expected,
            **({"return_kind": anchor["return_kind"]} if "return_kind" in anchor else {}),
            "rule_out": [item["variant"] for item in exclusions],
            "exclusions": exclusions, "witnesses": witnesses,
            "relations": _construction_relations(self.seated, witnesses, exclusions, self.family["variants"]),
            "limits": (
                "Exclusions refute competing explanations only on this checked source and basis. "
                "Bindings are authored public roles, not inferred private fields. "
                "Neither refutation nor consistency changes user intent or proves an implementation."
            ),
        })


def _construction_witness(probe, point):
    return {
        "row": point["row"], "bindings": probe["bind"], "output": probe["output"],
        "observation": point["outcome"] if "outcome" in point else {"unsupported_type": point["unsupported_type"]},
        **({"return_kind": point["return_kind"]} if "return_kind" in point else {}),
        **({"expected": point["expected"]} if "expected" in point else {}),
    }


def _exclusion_projection(seated, family, residual, transition):
    from .semantic_contract import _wire

    # Direct evidence joins exact prefixes and admitted rows to current predictions.
    probes = {probe["id"]: probe for probe in seated["probes"]}
    matched = {}
    for item in residual["direct"]:
        channel = "return_kind" if "return_kind" in item else "outcome"
        outcome = _wire(item[channel])
        row = max(
            (p for p in reversed(item["rows"]) if channel in p and _wire(p[channel]) == outcome),
            key=lambda p: (p["transition"] == transition, "expected" in p),
            default=None,
        )
        if row is not None:
            witness = _construction_witness(probes[item["probe"]], row)
            if row["transition"] != transition:
                witness["transition"] = row["transition"]
            matched[item["probe"]] = witness
    witnesses, exclusions = {}, []
    for variant in family["variants"]:
        identifier = variant["id"]
        points = [pid for pid in residual["rivals"][identifier]["exclusions"] if pid in matched]
        if points:
            witnesses.update((pid, matched[pid]) for pid in points)
            exclusions.append({"variant": identifier, "witnesses": points,
                               **{k: variant[k] for k in ("site", "operator", "change")}})
    return witnesses, exclusions


def _dependencies(term, definitions):
    from ..semantics.relational_contract import _walk

    pending = {name for tag, name in _walk(term) if tag == "call"}
    found = set()
    while pending:
        name = pending.pop()
        found.add(name)
        pending.update(child for tag, child in _walk(definitions[name]["body"])
                       if tag == "call" and child not in found)
    return found


def _checked_support(validated, identity, witness, change=None):
    """Close the witnessed output over unsettled roles and verify the resulting basis."""
    from ..semantics.relational_contract import _prepare
    from .semantic_questions import _membership

    contract, language = _prepare(validated["contract"])
    document = contract["contract"]
    output, bindings = witness["output"], witness["bindings"]
    fixed = {language.names[role] for role in bindings}
    fixed.update(index for index, domain in enumerate(language.domains) if len(domain) == 1)
    pending = list(language.obligations)
    connected = {language.names[output]}
    selected = set()
    if change is not None:
        name = change["name"]
        for rule, (_, term) in zip(document["obligations"], pending, strict=True):
            targeted = rule["id"] == name if change["owner"] == "obligation" else (
                name in _dependencies(rule["predicate"], document["definitions"])
            )
            if targeted:
                selected.add(rule["id"])
                connected.update(term.free - fixed)
    while True:
        additions = [(name, term) for name, term in pending if name not in selected and term.free & connected]
        if not additions:
            break
        for name, term in additions:
            selected.add(name)
            connected.update(term.free - fixed)

    if len(selected) == len(pending):
        return selected
    reduced, _ = _prepare({
        **document, "obligations": [rule for rule in document["obligations"] if rule["id"] in selected],
    })
    probe = {"id": identity, "output": output, "bind": bindings}
    domain = document["roles"][output]["domain"]
    original, _ = _membership(validated, probe, domain, None, [])
    projection, _ = _membership(reduced, probe, domain, None, [])
    # If the finite check cannot certify this reduction, retain the seated basis.
    return selected if None not in original and original == projection else {name for name, _ in pending}


def _construction_relations(seated, witnesses, exclusions, variants=()):
    """Render contractual support at each exact probe binding and changed occurrence."""
    from ..semantics.relational_contract import _walk

    target = seated["validated"]
    contract = target["contract"]
    definitions = contract["definitions"]
    rivals = {variant["id"]: variant["contract"] for variant in variants}
    selected = set().union(*(_checked_support(target, pid, witness) for pid, witness in witnesses.items()))
    needed, roles, changed_terms = set(), set(), []
    for exclusion in exclusions:
        change = exclusion["change"]
        for pid in exclusion["witnesses"]:
            selected.update(_checked_support(rivals[exclusion["variant"]], pid, witnesses[pid], change))
            selected.update(_checked_support(target, pid, witnesses[pid], change))
        changed_terms.append(change["after"])
        if change["owner"] == "definition":
            needed.add(change["name"])
    rules = [rule for rule in contract["obligations"] if rule["id"] in selected]
    terms = [*(rule["predicate"] for rule in rules), *changed_terms]
    for term in terms:
        needed.update(_dependencies(term, definitions))
    for name in needed:
        roles.update(definitions[name]["parameters"])
        terms.append(definitions[name]["body"])
    for term in terms:
        for tag, value in _walk(term):
            if tag == "ref":
                roles.add(value)
            elif tag == "quantifier":
                roles.add(value[2])
    for witness in witnesses.values():
        roles.add(witness["output"])
        roles.update(witness["bindings"])
    declared = {name: role for name, role in contract["roles"].items() if name in roles}
    return {"obligations": rules, "definitions": {k: v for k, v in definitions.items() if k in needed},
            "role_sorts": {k: v["sort"] for k, v in declared.items()},
            "role_domains": {k: v["domain"] for k, v in declared.items()}}


def execution_receipt(source, observer, behavior_basis, histories):
    from .semantic_contract import _digest

    return {"source": source, "observer": observer, "behavior_basis": behavior_basis,
            "histories": _digest(histories)}


def expected_outcome(step, value):
    """Lower an evaluator result through the receiver's public outcome wire."""
    from ..semantics.relational_contract import is_outcome

    return value if is_outcome(value) else {state_contract.outcome_channel(step): value}


def _public_points(receipt, histories, probes, *, normalized_prefix=False):
    from .semantic_questions import execution_keys

    actual = _actual(receipt)
    if actual is None:
        return []
    relevant = {
        key for probe in probes if probe["mode"] == "receiver"
        for key in execution_keys(probe["execution"]["history"], probe["execution"]["point"])
    }
    points = []
    for number, h in enumerate(histories):
        origin = f"history:{number}"
        init = actual.get(f"{origin}:init")
        keys = execution_keys(h, len(h["steps"]) - 1)
        halted = init is not None
        status = "interrupted" if halted else "unavailable"
        if not halted and _exact_row(actual.get(f"{origin}:0"), h["steps"][0], 0):
            status = "passed"
        if keys[0] in relevant:
            points.append({"key": keys[0], "row": f"{origin}:init", "standing": status})
        uncertain = False
        for index, (key, step) in enumerate(zip(keys[1:], h["steps"], strict=True)):
            rid = f"{origin}:{index}"
            row = actual.get(rid)
            point = {"key": key, "row": rid, "standing": "unreached" if halted else "unavailable"}
            if not halted and not uncertain:
                if not _exact_row(row, step, index):
                    uncertain = True
                elif row["status"] == "interrupted":
                    point["standing"] = "interrupted"
                    halted = True
                else:
                    outcome = row.get("observed")
                    if (type(outcome) is dict and set(outcome) in ({state_contract.outcome_channel(step)}, {"raises"})
                            and row["status"] in ("passed", "contradicted", "unjudged")):
                        point.update(standing=row["status"], outcome=outcome)
                        if "expect" in step:
                            point["expected"] = step["expect"]
                    elif state_contract.unencoded_return(row) and "return_kind" in row:
                        point.update(standing=state_contract.observed_verdict(row),
                                     return_kind=row["return_kind"], unsupported_type=outcome["unsupported_type"])
                        if "expect" in step:
                            point["expected"] = step["expect"]
                    elif (row["status"] == "unjudged" and "expect" not in step
                          and state_contract.capture_attested(row, step)):
                        point["standing"] = "unjudged"
                    elif step["method"] == _SET_ITEM or row["status"] not in ("passed", "contradicted", "unjudged"):
                        uncertain = True
            if key in relevant:
                points.append(point)
            if normalized_prefix and "grounds" in step["source"] and "expect" in step and point["standing"] != "passed":
                halted = True
    return points


def history(plan):
    """Lower a singleton judgment to a literal receiver prefix for the observer."""
    probe = plan.get("selected")
    if (
        not isinstance(probe, dict)
        or probe.get("mode") != "receiver"
        or not probe.keys() & {"expected", "judgment"}
    ):
        return {"code": "receiver_semantic:unsupported_probe"}
    execution = probe["execution"]
    raw = execution["history"]
    point = execution["point"]
    if type(point) is not int or not 0 <= point < len(raw["steps"]):
        return {"code": "receiver_semantic:point"}
    steps, captures = [], set()
    for index, step in enumerate(raw["steps"][: point + 1]):
        if not isinstance(step, dict):
            return {"code": "receiver_semantic:step"}
        try:
            action = state_contract.check_handle_step(step, captures, normalized=True)
        except state_contract._Refused as exc:
            return {"code": exc.code, "detail": str(exc)}
        if action is not None:
            if index == point:
                return {"code": "receiver_semantic:point"}
            steps.append(receiver_inquiry._plain(action))
            continue
        if "method" not in step:
            return {"code": "receiver_semantic:step"}
        call = {
            "method": step["method"],
            "args": deepcopy(step.get("args", [])),
            "kwargs": deepcopy(step.get("kwargs", {})),
        }
        call.update({key: deepcopy(step[key]) for key in state_contract.PUBLIC_CALL_FIELDS if key in step})
        if "point_expectations" in probe:
            if (expected := probe["point_expectations"][index]) is not None:
                call["expect"] = deepcopy(expected)
        elif index < point and "expect" in step:
            call["expect"] = deepcopy(step["expect"])
        steps.append(call)
    steps[-1]["expect"] = deepcopy(probe["judgment"]) if "judgment" in probe else expected_outcome(
        steps[-1], deepcopy(probe["expected"])
    )
    prefix = {"steps": steps}
    if "construct" in raw:
        prefix["construct"] = deepcopy(raw["construct"])
    return {
        "code": HISTORY,
        "prefix": prefix,
        "warrant": {
            "kind": "semantic_probe",
            "probe": probe["id"],
            "basis": probe["basis"],
            "separates": list(probe["separates"]),
        },
    }


def coverage(plan, semantics, signatures, *, allow_single=False):
    """Validate the exact selected history using the existing receiver evidence owner."""
    lowered = history(plan)
    if lowered["code"] != HISTORY:
        return lowered
    try:
        methods = {
            name: state_contract._signature(name, text)
            for name, text in signatures.items()
        }
        item = lowered["prefix"]
        warrant = lowered["warrant"]
        point_supports = plan["selected"].get("point_supports")
        derived = {
            "steps": [
                (step, {**warrant, "step": index,
                        **({"grounds": point_supports[index]} if point_supports is not None else {})})
                for index, step in enumerate(item["steps"])
            ]
        }
        if "construct" in item:
            derived.update(construct=item["construct"], construct_source=warrant)
        extended = receiver_inquiry._extend(semantics, derived, methods, signatures, allow_single=allow_single)
    except state_contract._Refused as exc:
        return {"code": exc.code, "detail": str(exc)}
    return {
        "code": HISTORY,
        "checks": [{"history": extended["histories"][-1], "warrant": warrant}],
        "semantics": extended,
    }


def prerequisite_eligible(decision, *, candidate_observed):
    """A blocked prefix alone does not establish a realization to repair."""
    return candidate_observed or any(
        row["kind"] == "behavior" and row["standing"] == "passed"
        for row in decision["evidence"].get("rows", ())
    )


def unobserved_prerequisite_terminal(plan):
    """A startup prefix repair must open an as-yet unobserved probe."""
    prerequisite = plan.get("receiver_prerequisite")
    if prerequisite is None:
        return False
    return any(
        blocker["probe"] == prerequisite["probe"] and not blocker["rows"]
        for blocker in plan["behavioral_residual"]["blockers"]
    )


def repair_scope(decision, receipt, histories, signatures, *, candidate_observed=False, deferred_prerequisite_row=None):
    """Project checked faults to eligible methods without asserting cause."""
    action = decision["action"]
    if action not in {"repair", "repair_prerequisite"}:
        return []
    if action == "repair_prerequisite" and not prerequisite_eligible(decision, candidate_observed=candidate_observed):
        return []
    eligible = set(decision["evidence"].get("obligations", ()))
    asked_obligation = decision.get("construction_requirement", {}).get("obligation")
    if asked_obligation in eligible:
        eligible = {asked_obligation}
    scopes = _history_scopes(histories)
    for row in receipt["rows"]:
        if row["id"] == deferred_prerequisite_row or not row["id"].startswith("history:"):
            continue
        _, number, position = row["id"].split(":")
        history = histories[int(number)]
        scope_id = scopes[int(number)]
        if f"{scope_id}:{position}" not in eligible:
            continue
        if position == "init" and action == "repair_prerequisite":
            return ["__init__"] if "__init__" in signatures else []
        step = row.get("step")
        if not isinstance(step, dict):
            continue
        if action == "repair_prerequisite" and row["status"] == "interrupted":
            method = step["method"]
            return [method] if method != _SET_ITEM and method in signatures else []
        if (
            action == "repair"
            and row["status"] == "contradicted"
            and step["source"].get("kind") == "semantic_probe"
        ):
            prefix = history["steps"][: int(position) + 1]
            return list(
                dict.fromkeys(
                    item["method"]
                    for item in prefix
                    if item["method"] != _SET_ITEM and item["method"] in signatures
                )
            )
    return []


def _exact_row(row, step, index):
    from .semantic_contract import _wire

    return (row is not None and type(row.get("prefix_length")) is int
            and row["prefix_length"] == index + 1 and _wire(row.get("step")) == _wire(step))


def _standing(row, *, expected, halted, handle_action):
    if row is None:
        return "unreached" if halted else "unavailable"
    status = state_contract.observed_verdict(row)
    if state_contract.unencoded_return(row):
        if not expected and status == "unjudged" and (
            "return_kind" in row or state_contract.capture_attested(row, row["step"])
        ):
            return "passed"
        return "contradicted" if status == "contradicted" else "unavailable"
    if expected and status in {"passed", "contradicted"}:
        return status
    if not expected:
        if status == "unjudged":
            return "passed"
        if status == "interrupted" and not handle_action:
            return "contradicted"
    return "unavailable"


def _is_probe(history):
    return history["steps"][-1]["source"].get("kind") == "semantic_probe"


def _history_scopes(histories):
    # Appending a semantic history before ordinary inquiry must not renumber
    # ordinary obligations in the epoch (raw observer IDs remain physical).
    scopes = []
    number = 0
    for h in histories:
        if _is_probe(h):
            scopes.append(f"probe:{h['steps'][-1]['source']['probe']}")
        else:
            scopes.append(f"history:{number}")
            number += 1
    return scopes


def rebase_coverage(plan, semantics, signatures):
    """Keep the preplanned ordinary checks when a semantic probe was appended first."""
    if not plan["checks"] or plan["semantics"]["histories"][:len(semantics["histories"])] == semantics["histories"]:
        return plan
    methods = {name: state_contract._signature(name, text) for name, text in signatures.items()}
    extended, checks = semantics, []
    for check in plan["checks"]:
        h = check["history"]
        entry = {"steps": [(receiver_inquiry._plain(s), s["source"]) for s in h["steps"]]}
        if "construct" in h:
            entry.update(construct=h["construct"], construct_source=h.get("construct_source"))
        extended = receiver_inquiry._extend(extended, entry, methods, signatures)
        checks.append(dict(check, history=extended["histories"][-1]))
    return dict(plan, semantics=extended, checks=checks)


def _unreached(scope, steps):
    return [
        {"id": f"{scope}:init", "standing": "unreached", "kind": "prerequisite"},
        *[
            {
                "id": f"{scope}:{index}",
                "standing": "unreached",
                "kind": "behavior" if "expect" in step else "prerequisite",
            }
            for index, step in enumerate(steps)
        ],
    ]


def _unreached_probe(probe):
    execution = probe["execution"]
    prefix = execution["history"]["steps"][:execution["point"]]
    if "point_expectations" in probe:
        prefix = [{"expect": expected} if expected is not None else {} for expected in probe["point_expectations"][:-1]]
    return _unreached(f"probe:{probe['id']}", [*prefix, {"expect": None}])


PREFIX_POLICY = "receiver_normative_prefix/1"


def _history_rows(actual, histories, behavior_basis, *, normative_prefix=False):
    out = {}
    for number, (item, scope) in enumerate(zip(histories, _history_scopes(histories), strict=True)):
        origin = f"history:{number}"
        constructed = actual.get(f"{origin}:init")
        started = f"{origin}:0" in actual
        halted = constructed is not None
        init = {
            "id": f"{scope}:init",
            "standing": "unavailable",
            "kind": "prerequisite",
        }
        if halted:
            init.update(
                standing="contradicted",
                witness={"observation": constructed, "behavior_basis": behavior_basis},
            )
        elif started:
            init["standing"] = "passed"
        rows = [init]
        broken_prefix = halted
        for index, step in enumerate(item["steps"]):
            observed = actual.get(f"{origin}:{index}")
            expected = "expect" in step
            handle_action = step["method"] == _SET_ITEM
            standing = _standing(
                observed, expected=expected, halted=halted, handle_action=handle_action
            )
            kind = "behavior" if expected else "prerequisite"
            if normative_prefix and broken_prefix:
                rows.append({"id": f"{scope}:{index}", "standing": "unreached", "kind": kind})
                continue
            row = {"id": f"{scope}:{index}", "standing": standing, "kind": kind}
            if standing != "passed":
                row["witness"] = {
                    "obligation": step,
                    "observation": observed,
                    "behavior_basis": behavior_basis,
                }
            rows.append(row)
            broken_prefix = broken_prefix or standing != "passed"
            halted = halted or (
                observed is not None
                and (observed["status"] == "interrupted" or handle_action and standing == "unavailable")
            )
        out[scope] = rows
    return out


def _actual(receipt):
    if receipt["code"] != "interface:observed":
        return None
    rows = receipt["rows"]
    if any(not isinstance(row, dict) or not isinstance(row.get("id"), str)
           or not isinstance(row.get("status"), str) for row in rows):
        return None
    indexed = {row["id"]: row for row in rows}
    return indexed if len(indexed) == len(rows) else None


def _rows(receipt, semantics, behavior_basis, probes, *, normative_prefix=False, enrolled_target=None):
    if receipt["code"] != "interface:observed":
        return [
            {
                "id": "receiver:observer",
                "standing": "unavailable",
                "kind": "prerequisite",
                "witness": {
                    "code": receipt["code"],
                    "detail": receipt.get("detail"),
                    "behavior_basis": behavior_basis,
                },
            }
        ]
    actual = _actual(receipt)
    if actual is None:
        return [
            {
                "id": "receiver:observer",
                "standing": "unavailable",
                "kind": "prerequisite",
            }
        ]
    projected = _history_rows(actual, semantics["histories"], behavior_basis, normative_prefix=normative_prefix)
    target = enrolled_target or {}
    receiver_probes = [probe for probe in probes if probe["mode"] == "receiver"]
    semantic_rows = [
        projected.pop(f"probe:{probe['id']}", None) or _unreached_probe(target if probe["id"] == target.get("id") else probe)
        for probe in receiver_probes
    ]
    rows = [row for group in (*projected.values(), *semantic_rows) for row in group]
    for row in receipt["rows"]:
        if row["id"].startswith("test:"):
            standing = (
                row["status"]
                if row["status"] in {"passed", "contradicted"}
                else "unavailable"
            )
            rows.append(
                {
                    "id": row["id"],
                    "standing": standing,
                    "kind": "behavior",
                    "witness": {"observation": row, "behavior_basis": behavior_basis},
                }
            )
    return rows
