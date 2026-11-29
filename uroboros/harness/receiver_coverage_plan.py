"""Finite ordinary receiver call sheets, protocol ``receiver.coverage.plan/1``.

``prepare(cases, missing, histories, methods, signatures, basis)`` takes checked
coverage inputs. Return a detached catalog with code, bounds, per-case status
and plans. No runtime observations, author answers or previous verdicts enter.
A plan fixes constructor, calls, addressed points and prefix digests. Known
returns come only from the identical prefix in checked histories. Unlocked
returns are absent. Binding a signature is not proof of input legality.

Search in history/step order for a represented sibling on the same role.
Replay its contiguous setup of opposite-role calls, substituting the sibling
member there and the missing member at the action. One trailing declared read
in the seed may be omitted (recorded). Insert one declared nullary projection
before and after the action. This proposes a state reference alternative, not
a symmetry claim, nor proof the projection is pure or the action feasible.
Try the direct substitution first, then one changed non-role scalar formal at
a time in declaration order, from seed setup occurrences in call order. Try
projections in lexical order for each action candidate. Take at most eight
unique call sheets per case, from at most eight action choices per seed; the
outer coverage step and source bounds apply as well. No multi-site search,
handles, variadics, or synthesized identifiers. All fixed paths are zero-based.

``form(catalog, line_count)`` is the decoder form for selecting one plan per
case and labeling exactly its unlocked addresses (including the earlier
contrast when unknown), or abstaining. ``materialize(rows, catalog)`` lowers
answers to the existing witness wire and returns per-point outcome origins.
Only the existing recipe/compiler and fresh independent review can authorize
that history. Known values cannot be supplied by the proposer.
"""

from __future__ import annotations

from copy import deepcopy
from inspect import Parameter

from . import local_calls, receiver_coverage as coverage, receiver_coverage_recipe as recipe
from . import semantic_contract as semantic

PROTOCOL = "receiver.coverage.plan/1"
_MAX_PLANS = 8
_MAX_ACTIONS = 8
INSTRUCTIONS = (
    "Select one immutable plan per case, or abstain with a reason (e.g. no legal or separating plan). "
    "For each plan give exactly one result for each unlocked point, with source_lines justifying that exact "
    "return on its full call prefix. Do not label known points, edit calls, or assume semantics are mirrored. "
    "Check domain legality, that the projection is a read, that the action exercises selection, and that "
    "the following projection differs from the earlier same-call contrast at the same exact scalar type. "
    "The call sheets make no claim about any unlocked value."
)


def _args(method, step):
    return list(method.bind(object(), *step["args"], **step["kwargs"]).arguments.values())[1:]


def _refs(*lines):
    return sorted({entry["line"] for entry in lines if type(entry.get("line")) is int})[:8]


def _call(step, refs):
    return {"args": step["args"], "kwargs": step["kwargs"], "source_lines": refs,
            **({"method": step["method"]} if "method" in step else {})}


def _replace(step, names, changes):
    args, kwargs = list(step["args"]), dict(step["kwargs"])
    for index, value in changes.items():
        if names[index] in kwargs:
            kwargs[names[index]] = value
        else:
            args[index] = value
    return {"method": step["method"], "args": args, "kwargs": kwargs}


def _choices(seed, support, role_index, target):
    yield {role_index: target}, {}
    emitted = 1
    for index, old in enumerate(seed):
        if index == role_index or type(old) not in coverage._SCALAR_SORTS:
            continue
        seen = {semantic._wire(old)}
        for point, values in enumerate(support):
            value = values[index]
            key = semantic._wire(value)
            if type(value) is type(old) and key not in seen:
                yield {role_index: target, index: value}, {"formal_index": index, "step": point, "value": value}
                seen.add(key)
                emitted += 1
                if emitted >= _MAX_ACTIONS:
                    return


def _known(histories):
    found = {}
    for number, history in enumerate(histories):
        for point, step in enumerate(history["steps"]):
            if "expect" in step:
                key = semantic._digest(coverage._prefix(history, point))
                found.setdefault(key, {"standing": "checked_public_history", "history": number, "point": point,
                                       "source": step["source"], "expect": step["expect"]})
    return found


def _sheet(history, calls, case, sibling, basis, known, seed, evidence):
    execution = {"steps": calls}
    construct = None
    if "construct" in history:
        execution["construct"] = history["construct"]
        construct = _call(history["construct"], _refs(history["construct_source"], case["source"]))
    action = len(calls) - 2
    contrast, observation = action - 1, action + 1
    required = {contrast, action, observation}
    points = []
    for index, call in enumerate(calls):
        prefix = semantic._digest(coverage._prefix(execution, index))
        fixed = known.get(prefix)
        if fixed is not None and ("return" not in fixed["expect"]
                                  or not local_calls.matches(fixed["expect"]["return"], recipe._VALUE)):
            return None  # This recipe cannot carry a checked exception or larger return.
        points.append({"point": index, "prefix": prefix, **call,
                       "outcome": fixed if fixed is not None else {
                           "standing": "awaiting_authorized_value" if index in required else "unjudged_setup",
                       }})
    sheet = {"basis": basis, "case": case["id"], "sibling": sibling["id"], "seed": seed,
             "steps": points, "required_point": action, "observed_point": observation, "contrast_point": contrast,
             "unlock": [p["point"] for p in points if p["outcome"]["standing"] == "awaiting_authorized_value"],
             "argument_origins": evidence, "domain_standing": "provisional_requires_independent_review",
             "limits": ["one_finite_trial", "same_call_other_prefix_only", "no_mirror_or_general_order_entailment"]}
    if construct is not None:
        sheet.update(construct=construct, construct_origin=history["construct_source"])
    sheet["id"] = "plan:" + semantic._digest(sheet)
    return sheet


def _plans(case, sibling, histories, methods, signatures, basis, known):
    method = case["method"]
    signature = methods[method]
    parameters = list(signature.parameters.values())[1:]
    if any(p.kind in {Parameter.VAR_POSITIONAL, Parameter.VAR_KEYWORD} for p in parameters):
        return [], "unsupported_action_signature"
    names = [p.name for p in parameters]
    role = names.index(case["parameter"])
    observers = [name for name in sorted(case["observer_methods"]) if len(methods[name].parameters) == 1]
    if not observers:
        return [], "unsupported_observer_signature"
    seeds, _ = coverage._case_points(sibling, histories, methods)
    if not seeds:
        return [], "no_represented_sibling"
    plans, prefixes = [], set()
    for seed in seeds:
        history = histories[seed["history"]]
        original = history["steps"]
        action = original[seed["action"]]
        setup = original[:seed["action"]]
        omitted = None
        if setup and setup[-1]["method"] in sibling["observer_methods"]:
            omitted = len(setup) - 1
            setup = setup[:-1]
        if (not setup or len(setup) + 3 > recipe._MAX_STEPS
                or any(step["method"] != method or "capture" in step or "raises" in step.get("expect", {})
                       for step in [*setup, action])):
            continue
        vectors = [_args(signature, step) for step in [*setup, action]]
        # Require an explicit value for every formal; do not interpret defaults.
        if any(len(values) != len(names) for values in vectors):
            continue
        if any(semantic._wire(v[role]) != semantic._wire(case["case"]) for v in vectors[:-1]):
            continue
        if any(any(type(x) is not type(y) for x, y in zip(v, vectors[-1], strict=True)) for v in vectors[:-1]):
            continue
        if any(not local_calls.matches(value, recipe._VALUE) for v in vectors for value in v):
            continue
        declarations = {"action": signatures[method], "constructor": signatures.get("__init__")}
        prior = [_call(_replace(step, names, {role: sibling["case"]}), _refs(step["source"], sibling["source"]))
                 for step in setup]
        for changes, alternate in _choices(vectors[-1], vectors[:-1], role, case["case"]):
            for observer in observers:
                read = _call({"method": observer, "args": [], "kwargs": {}}, _refs(*case["observer_sources"][observer]))
                act = _call(_replace(action, names, changes), _refs(action["source"], case["source"]))
                evidence = {"declarations": {**declarations, "observer": signatures[observer]},
                            "role": case["parameter"], "setup_role": sibling["source"], "action_role": case["source"],
                            "domain": case["domain_source"], "effects": case["effect_sources"],
                            "setup": [s["source"] for s in setup], "action": action["source"],
                            "observer": case["observer_sources"][observer],
                            "alternate": {**alternate, "source": setup[alternate["step"]]["source"]} if alternate else None}
                calls = [*prior, read, act, read]
                sheet = _sheet(history, calls, case, sibling, basis, known, {**seed, "omitted_read": omitted}, evidence)
                if sheet is None:
                    continue
                key = sheet["steps"][-1]["prefix"]
                if key not in prefixes:
                    prefixes.add(key)
                    plans.append(sheet)
                    if len(plans) >= _MAX_PLANS:
                        return plans, "awaiting_values_at_plan_bound"
    return plans, "awaiting_values" if plans else "unsupported_seed_prefix"


def prepare(cases, missing, histories, methods, signatures, basis):
    if not any(case["ordered_selection"] for case in missing):
        return {"code": "legacy_recipe", "standing": "unplanned_source_linked_witness_only"}
    known = _known(histories)
    catalog = {"protocol": PROTOCOL, "code": "awaiting_values", "basis": basis, "cases": [], "plans": [],
               "bounds": {"plans_per_case": _MAX_PLANS, "action_choices_per_seed": _MAX_ACTIONS,
                          "steps_per_plan": recipe._MAX_STEPS, "changed_non_role_formals": 1}}
    for case in missing:
        peers = [p for p in cases if p["method"] == case["method"] and p["parameter"] == case["parameter"]]
        siblings = [p for p in peers if p["id"] != case["id"]]
        plans, standing = [], "unsupported_action_protocol"
        if len(siblings) == 1:
            sibling = siblings[0]
            if type(sibling["case"]) is not type(case["case"]):
                standing = "incompatible_branch_sorts"
            elif all(p["ordered_selection"] and p["observer_methods"] and p["effect_sources"]
                     and p["complete_partition"] and not p.get("language_gap") for p in peers):
                plans, standing = _plans(case, sibling, histories, methods, signatures, basis, known)
        catalog["cases"].append({"case": case["id"], "standing": standing, "plans": [p["id"] for p in plans]})
        catalog["plans"].extend(plans)
        if not plans:
            catalog["code"] = "plan_unavailable"
    return deepcopy(catalog)


def form(catalog, line_count):
    refs = recipe._array({"type": "integer", "minimum": 1, "maximum": line_count}, 8, 1)
    result = recipe._record({"point": recipe._POINT, "return": recipe._VALUE, "source_lines": refs})
    selection = recipe._record({"plan": {"enum": [p["id"] for p in catalog["plans"]]},
                                "results": recipe._array(result, 3)})
    count = len(catalog["cases"])
    return {"anyOf": [
        recipe._record({"decision": {"enum": ["propose"]}, "selections": recipe._array(selection, count, count)}),
        recipe._record({"decision": {"enum": ["abstain"]}, "reason": recipe.state_proposal._TEXT}),
    ]}


def _invocation(call):
    return {"args": call["args"], "kwargs": [{"name": n, "value": v} for n, v in call["kwargs"].items()],
            "source_lines": call["source_lines"]}


def materialize(rows, catalog):
    plans = {p["id"]: p for p in catalog["plans"]}
    witnesses, origins = [], {}
    for row in rows:
        sheet = plans[row["plan"]]
        case = sheet["case"]
        recipe._require(case not in origins, "duplicate_case", "Select one plan per case")
        results = {entry["point"]: entry for entry in row["results"]}
        recipe._require(len(results) == len(row["results"]) and results.keys() == set(sheet["unlock"]),
                        "plan_addresses", "Label exactly the unlocked points; fixed expectations may not be supplied")
        steps, outcomes = [], []
        for entry in sheet["steps"]:
            index = entry["point"]
            step = {"method": entry["method"], **_invocation(entry)}
            origin = entry["outcome"]
            if index in results:
                result = results[index]
                step["expect_return"] = result["return"]
                step["source_lines"] = list(dict.fromkeys([*result["source_lines"], *entry["source_lines"]]))
                recipe._require(len(step["source_lines"]) <= 8 and len(set(result["source_lines"])) == len(result["source_lines"]),
                                "source", "Expected at most eight unique citations per point")
                origin = {"standing": "proposed_awaiting_independent_review", "answer": result}
            elif "expect" in origin:
                step["expect_return"] = origin["expect"]["return"]
            steps.append(step)
            outcomes.append({"point": index, "prefix": entry["prefix"], **origin})
        row = {key: sheet[key] for key in ("case", "required_point", "observed_point", "contrast_point")}
        row["steps"] = steps
        if "construct" in sheet:
            row["construct"] = _invocation(sheet["construct"])
        witnesses.append(row)
        origins[case] = {"plan": sheet["id"], "outcomes": outcomes}
    return witnesses, origins
