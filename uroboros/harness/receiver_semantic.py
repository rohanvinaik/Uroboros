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

from copy import deepcopy
from dataclasses import dataclass

from . import receiver_inquiry, state_contract

READY = "receiver_semantic:ready"
HISTORY = "receiver_semantic:history"
QUESTION_LIMIT = 32
_SET_ITEM = state_contract.HANDLE_ACTION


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
    rows = {row["probe"]["id"]: {"output": row["probe"]["output"], "bindings": row["probe"]["bind"],
                                "history": row["history"], "expected": row["probe"]["expected"]}
            for row in opening["checks"]}
    return {"basis": seated["basis"], "authority": seated["authority"], "histories": rows,
            "relations": _construction_relations(seated, rows, [])}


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
                "relation": probe["output"], "expected": step.get("expect"),
            }
    return links


@dataclass
class Session:
    seated: dict
    family: dict
    epoch: dict | None = None
    coverage_start: int = 0
    coverage_histories: tuple = ()
    active_residual: dict | None = None
    normative_prefix: bool = False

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
                          normative_prefix=self.normative_prefix),
            "public": {
                "basis": self.seated["basis"], "behavior_basis": behavior_basis,
                "points": _public_points(receipt, histories, self.seated["probes"]),
            },
        }
        existing = sum(not _is_probe(h) for h in histories)
        for number, h in enumerate(self.coverage_histories, self.coverage_start):
            if number >= existing:
                snapshot["rows"].extend(_unreached(f"history:{number}", h["steps"]))
        decision = self.advance("checked", observation=snapshot)
        if decision["code"] == "semantic_epoch:ready":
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

    def construction_requirement(self, plan, checked, row_id):
        """Project admitted source evidence without planning or evaluating again."""
        from .semantic_contract import _wire
        from .semantic_questions import execution_keys

        if checked["code"] != "semantic_epoch:ready" or checked["action"] != "repair":
            return None
        probe = plan["selected"]
        reason = plan["receiver_question"]
        evidence = checked["evidence"]
        residual = checked.get("behavioral", {})
        subject = {"source": reason["source"], "observer": reason["observer"],
                   "basis": self.seated["basis"]}
        if (
            plan["basis"] != subject["basis"] or probe["basis"] != subject["basis"]
            or self.family["basis"] != self.seated["validated"]["basis"]
            or evidence["previous"] != reason["after"]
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
                       and "outcome" in p and _wire(p.get("expected")) == _wire(expected)), None)
        if anchor is None:
            return None

        witnesses, exclusions = _exclusion_projection(self.seated, self.family, residual, evidence["digest"])
        witnesses[pid] = _construction_witness(probe, anchor)
        return deepcopy({
            **subject, "obligation": obligation, "history": pid,
            "observation": anchor["outcome"], "expected": expected,
            "rule_out": [item["variant"] for item in exclusions],
            "exclusions": exclusions, "witnesses": witnesses,
            "relations": _construction_relations(self.seated, witnesses, exclusions),
            "limits": (
                "Exclusions refute competing explanations only on this checked source and basis. "
                "Bindings are authored public roles, not inferred private fields. "
                "Neither refutation nor consistency changes user intent or proves an implementation."
            ),
        })


def _construction_witness(probe, point):
    return {
        "row": point["row"], "bindings": probe["bind"], "output": probe["output"],
        "observation": point["outcome"],
        **({"expected": point["expected"]} if "expected" in point else {}),
    }


def _exclusion_projection(seated, family, residual, transition):
    from .semantic_contract import _wire

    # Direct matches already join exact prefixes and admitted execution rows to
    # the current membership predictions. Inferred coverage is not a witness.
    probes = {probe["id"]: probe for probe in seated["probes"]}
    matched = {}
    for item in residual["direct"]:
        outcome = _wire(item["outcome"])
        row = max(
            (p for p in reversed(item["rows"]) if "outcome" in p and _wire(p["outcome"]) == outcome),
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


def _construction_relations(seated, witnesses, exclusions):
    """Carry authored rules about the witnessed outputs and changed occurrences."""
    from ..semantics.relational_contract import _prepare, _walk

    contract = seated["validated"]["contract"]
    _, language = _prepare(contract)  # lexical role references, not another prediction pass
    outputs = {language.names[w["output"]] for w in witnesses.values()}
    changed = {"obligation": set(), "definition": set()}
    definitions = contract["definitions"]

    def calls(term):
        return {name for tag, name in _walk(term) if tag == "call"}

    def ancestry(names):
        found = set()
        while names:
            found.update(names)
            names = set().union(*(calls(definitions[name]["body"]) for name in names)) - found
        return found

    needed = set()
    for item in exclusions:
        change = item["change"]
        changed[change["owner"]].add(change["name"])
        needed.update(calls(change["after"]))
    rules = []
    for rule, (_, term) in zip(contract["obligations"], language.obligations, strict=True):
        dependencies = ancestry(calls(rule["predicate"]))
        if term.free & outputs or rule["id"] in changed["obligation"] or dependencies & changed["definition"]:
            rules.append(rule)
            needed.update(dependencies)
    needed = ancestry(needed | changed["definition"])
    roles = {w["output"] for w in witnesses.values()}.union(*(w["bindings"] for w in witnesses.values()))
    return {"obligations": rules, "definitions": {k: v for k, v in definitions.items() if k in needed},
            "role_sorts": {k: v["sort"] for k, v in contract["roles"].items() if k in roles}}


def execution_receipt(source, observer, behavior_basis, histories):
    from .semantic_contract import _digest

    return {"source": source, "observer": observer, "behavior_basis": behavior_basis,
            "histories": _digest(histories)}


def expected_outcome(step, value):
    """Lower an evaluator result through the receiver's public outcome wire."""
    from ..semantics.relational_contract import is_outcome

    return value if is_outcome(value) else {state_contract.outcome_channel(step): value}


def _public_points(receipt, histories, probes):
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
                    elif (row["status"] == "unjudged" and "expect" not in step
                          and state_contract.capture_attested(row, step)):
                        point["standing"] = "unjudged"
                    elif step["method"] == _SET_ITEM or row["status"] not in ("passed", "contradicted", "unjudged"):
                        uncertain = True
            if key in relevant:
                points.append(point)
    return points


def history(plan):
    """Lower a singleton judgment to a literal receiver prefix for the observer."""
    probe = plan.get("selected")
    if (
        not isinstance(probe, dict)
        or probe.get("mode") != "receiver"
        or "expected" not in probe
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
        if index < point and "expect" in step:
            call["expect"] = deepcopy(step["expect"])
        steps.append(call)
    steps[-1]["expect"] = expected_outcome(steps[-1], deepcopy(probe["expected"]))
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
        derived = {
            "steps": [
                (step, dict(warrant, step=index))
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
    status = row["status"]
    if "unsupported_type" in row.get("observed", {}):
        if not expected and status == "unjudged" and state_contract.capture_attested(row, row["step"]):
            return "passed"
        return "unavailable"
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


def _rows(receipt, semantics, behavior_basis, probes, *, normative_prefix=False):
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
    receiver_probes = [probe for probe in probes if probe["mode"] == "receiver"]
    semantic_rows = [
        projected.pop(f"probe:{probe['id']}", None) or _unreached_probe(probe)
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
