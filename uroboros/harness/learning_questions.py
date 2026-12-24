"""Select bounded questions from measured alternatives and propagate resolved rules.

``plan(unit, qualname, memory, *, budget=2, rejected=(), candidates=None)`` returns
``{status, memory, rejected, live, questions, question_count, constraints, guidance,
residuals, family}``. Rejected and live candidates are whole typed writer replies.
Status is ``ready``, ``exhausted`` (no live member of the supplied finite family),
or ``unresolved``. None certifies code. Invalid memory returns a named residual
and ``memory=None``; no replacement ledger is invented.

Complete choice-only templates enumerate at most 32 correlated whole assignments.
An explicit alternative list defines only that supplied family, even for open
AST cells. Otherwise an open AST space stays unenumerated and keeps a residual.
Potential questions are literal direct calls in the target's intent source plus
mapped retained points; their arguments are parsed, never the tests executed.
At most 32 distinct question points are measured for ranking, with a named residual
for truncation. Existing retained constraints are separately reapplied in full.
Budgets are integer question counts from 0 through 8.

Observed candidate records partition exact typed outcome representations, not
general Python-value equivalence and never intent truth. Unknown observations
are outside the buckets. For a closed choice product, a test is an unanswered
literal call and a distinction is an observed difference between two surviving
whole replies. Choose a call from a minimum covering set, or a witnessed upper
bound if search runs out. Within that set prefer the most separated pairs,
ties by canonical call spelling. This is an identification cover before the
target outcome is known. Only the selected question reaches premises.decide_records;
learning.retain stores resolved judgments. Existing and newly retained rules
are freshly applied by learning.check; only exact contradictions reject replies.
After each answer, partitions are recomputed over the surviving whole replies.
Already retained or attempted input points are not asked again in the plan.

``project(units, memory=None, *, budget=2)`` accepts an explicit mapping of unit
labels to contracts and returns ``{status, memory, plans, questions_used,
residuals}``, with plans indexed by label then qualname. Its budget is global.
The final pass reapplies the final ledger to every earlier unit with budget zero,
so their exclusions are current. Changed premises always receive fresh judgments;
source observations never supply a destination's intended value. Project allocation
is deterministic unit/function scheduling, not global coverage optimization.
``forced_choices`` records choices common to all surviving whole replies, scoped
to that finite family and compared with strict candidate identity.
"""

import ast
import copy
import itertools
import math

from . import contract as contracts
from . import learning, premises, repair
from .receiver_specification import _cover

MAX_FAMILY = 32
MAX_POINTS = 32


def _residual(code, **details):
    return {"code": code, **details}


def _findings(values):
    return [copy.deepcopy(value) if isinstance(value, dict) else _residual(value) for value in values]


def _base(memory):
    return {"status": "unresolved", "memory": memory, "rejected": [], "live": [],
            "questions": [], "question_count": 0, "constraints": [], "guidance": "",
            "forced_choices": {}, "residuals": [],
            "family": {"scope": "unenumerated", "complete": False, "total": None, "live": None}}


def _unit_problem(unit, qualname):
    try:
        repair.candidate_key(unit)
        verdict = contracts.contract_verdict(unit)
        if verdict != "ok":
            return verdict
        if not isinstance(qualname, str) or contracts._find(unit, qualname)[1] != "function":
            return "unknown_target"
        state = premises.state(unit, qualname)
        return None if state == "known" else state
    except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
        return "learning_unit_invalid"


def _replies(values):
    if not isinstance(values, (list, tuple)):
        raise ValueError("learning_replies_invalid")  # noqa: TRY004 — malformed serialized family; validation API uses ValueError
    replies = {}
    for reply in values:
        if not isinstance(reply, dict):
            raise ValueError("learning_replies_invalid")  # noqa: TRY004 — malformed serialized reply
        replies.setdefault(repair.candidate_key(reply), copy.deepcopy(reply))
    return replies


def _family(node, candidates, schema):
    if candidates is not None:
        if not isinstance(candidates, list):
            return {}, "supplied", False, "learning_candidates_invalid"
        try:
            replies = _replies(candidates)
        except ValueError:
            return {}, "supplied", False, "learning_candidates_invalid"
        if len(replies) > MAX_FAMILY:
            return {}, "supplied", False, "learning_family_bound"
        if not replies:
            return {}, "supplied", False, "learning_candidates_empty"
        return replies, "supplied", False, None
    template = node.get("ast_template")
    if not isinstance(template, dict) or template.get("holes"):
        return {}, "unenumerated", False, "learning_open_ast"
    if (not isinstance(schema, dict) or schema.get("type") != "object" or schema.get("additionalProperties") is not False
            or set(schema.get("properties", {})) not in ({"choices"}, set())
            or set(schema.get("required", [])) != set(schema.get("properties", {}))):
        return {}, "unenumerated", False, "learning_writer_cells_unenumerated"
    if not schema["properties"]:
        return _replies([{}]), "choice_product", True, None
    choices = template["choices"]
    slots = sorted(choices)
    if math.prod(len(choices[slot]) for slot in slots) > MAX_FAMILY:
        return {}, "choice_product", False, "learning_family_bound"
    replies = [{"choices": dict(zip(slots, labels, strict=True))} if slots else {}
               for labels in itertools.product(*(sorted(choices[slot]) for slot in slots))]
    return _replies(replies), "choice_product", True, None


def _literal_call(text, node):
    """Normalize an inert direct call through the existing literal binder."""
    try:
        tree = ast.parse(text, mode="eval").body
        if not isinstance(tree, ast.Call) or not isinstance(tree.func, ast.Name) or tree.func.id != node["function"]:
            return None
        args = premises.parameters(node)
        open_signature = args is None
        if args is None:
            inputs = (node.get("premises") or {}).get("inputs")
            if not isinstance(inputs, dict):
                return None
            fallback = ast.parse(f"def f({', '.join(inputs)}): pass").body[0]
            if not isinstance(fallback, ast.FunctionDef):
                return None
            args = fallback.args
        env = premises.bound(text, args)
        if open_signature:
            # Input names are known, but no positional writer signature is settled.
            arguments = [f"{parameter.arg}={env[parameter.arg]!r}" for parameter in args.args]
            return ast.unparse(ast.parse(f"{node['function']}({', '.join(arguments)})", mode="eval"))
        positional = [repr(env[p.arg]) for p in [*args.posonlyargs, *args.args]]
        if args.vararg:
            positional += [repr(value) for value in env[args.vararg.arg]]
        keywords = [f"{p.arg}={env[p.arg]!r}" for p in args.kwonlyargs]
        if args.kwarg:
            keywords += [f"{key}={value!r}" for key, value in sorted(env[args.kwarg.arg].items())]
        return ast.unparse(ast.parse(f"{node['function']}({', '.join(positional + keywords)})", mode="eval"))
    except premises._UNEVALUABLE:
        return None


def _points(unit, qualname, node, memory):
    retained = {_literal_call(call, node) for call in learning.points(memory, unit, qualname)} - {None}
    source = ast.parse(node["intent_test"]["source"])
    calls = {_literal_call(ast.unparse(call), node) for call in ast.walk(source)
             if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == node["function"]} - {None}
    ordered = sorted(calls | retained)
    residuals = [_residual("learning_points_bound", available=len(ordered), selected=MAX_POINTS)] if len(ordered) > MAX_POINTS else []
    return ordered[:MAX_POINTS], retained, residuals


def _apply(memory, unit, qualname, live, rejected):
    constraints, residuals = {}, []
    for key, reply in list(live.items()):
        checked = learning.check(memory, unit, qualname, reply)
        for rule in checked.get("applicable_rules", []):
            constraints[repair.candidate_key(rule)] = rule
        residuals.extend(_findings(checked.get("residuals", [])))
        if checked["status"] == "contradicts":
            rejected[key] = live.pop(key)
    return list(constraints.values()), residuals


def _measure(unit, qualname, call, live, cache):
    buckets, observations, unknown = {}, [], []
    for index, (key, reply) in enumerate(live.items()):
        cache_key = (key, call)
        if cache_key not in cache:
            cache[cache_key] = learning.observe(unit, qualname, reply, call)
        observed = cache[cache_key]
        if observed["status"] != "observed":
            unknown.append({"candidate": key, "code": observed.get("code", "learning_observation_unavailable")})
            continue
        record = {**observed["record"], "id": f"candidate_{index}"}
        outcome = premises._observed(record["observed"])
        buckets.setdefault(outcome, []).append(key)
        observations.append({"candidate": key, "record": record})
    sizes = [len(keys) for keys in buckets.values()]
    count = sum(sizes)
    separated = count * (count - 1) // 2 - sum(size * (size - 1) // 2 for size in sizes)
    return {"call": call, "separated_pairs": separated, "known": count, "unknown": unknown,
            "partition_scope": "exact_typed_outcome_representations",
            "partition": [{"outcome": outcome, "candidates": keys} for outcome, keys in sorted(buckets.items())],
            "observations": observations, "live_before": len(live)}


def _next_question(measured, live, complete):
    """Choose using actual unanswered-call partitions; a pair split is no intent judgment."""
    ranked = sorted(measured, key=lambda row: (-row["separated_pairs"], row["call"]))
    if not complete:
        return ranked[0], {"policy": "observed_pair_count", "family": "supplied"}
    keys = sorted(live)
    index = {key: i for i, key in enumerate(keys)}
    matrix = {}
    partitions = {}
    for row in ranked:
        groups = [[index[key] for key in group["candidates"]] for group in row["partition"]]
        partitions[row["call"]] = groups
        matrix[row["call"]] = {
            (min(a, b), max(a, b))
            for left, right in itertools.combinations(groups, 2)
            for a in left for b in right
        }
    separable = set().union(*matrix.values())
    cover = _cover(matrix, separable, (), 20_000)
    chosen = cover["chosen_histories"]
    basis = {
        "policy": "live_choice_pair_cover", "scope": "observed_distinctions_on_unanswered_calls",
        "standing": cover["standing"], "lower": cover["lower"], "upper": cover["upper"],
        "chosen_calls": chosen, "certificate": cover["certificate"],
        "candidates": keys, "observed_partitions": partitions,
        "separable_pairs": len(separable), "unseparated_pairs": math.comb(len(keys), 2) - len(separable),
        "unobserved_cells": sum(len(row["unknown"]) for row in ranked),
    }
    return next(row for row in ranked if row["call"] in chosen), basis


def _ask(unit, qualname, memory, question, live, rejected):
    records = [observed["record"] for observed in question["observations"]]
    check, judgments = premises.decide_records(unit, qualname, records)
    question.update({"check": check, "judgments": judgments, "retained": [], "rejected": []})
    residuals = []
    if check != "checked":
        residuals.append(_residual(check, call=question["call"]))
    for observed in question["observations"]:
        record, key = observed["record"], observed["candidate"]
        judgment = judgments.get(record["id"], {})
        verdict = judgment.get("verdict", "cannot_tell")
        if verdict == "entailed" or verdict.startswith("contradicts:"):
            retained = learning.retain(memory, unit, qualname, record,
                                       origin={"kind": "selected_question", "partition_scope": question["partition_scope"]})
            memory = retained["memory"]
            residuals.extend(_findings(retained.get("residuals", [])))
            if retained.get("rule"):
                question["retained"].append(retained["rule"])
        else:
            residuals.append(_residual(verdict, call=question["call"], candidate=key))
        if check == "checked" and verdict.startswith("contradicts:") and key in live:
            rejected[key] = live.pop(key)
            question["rejected"].append(key)
    return memory, residuals


def _forced(live):
    if not live or any(not isinstance(reply.get("choices"), dict) for reply in live.values()):
        return {}
    choices = [reply["choices"] for reply in live.values()]
    return {slot: copy.deepcopy(value) for slot, value in choices[0].items()
            if all(slot in other and repair.candidate_key(other[slot]) == repair.candidate_key(value) for other in choices[1:])}


def _finish(result, live, rejected, scope, complete, total):
    result["live"], result["rejected"] = list(live.values()), list(rejected.values())
    enumerated = total is not None
    result["family"] = {"scope": scope, "complete": complete, "total": total,
                        "live": len(live) if enumerated else None,
                        "rejected": total - len(live) if enumerated else None}
    result["forced_choices"] = _forced(live)
    result["question_count"] = len(result["questions"])
    result["residuals"] = list({repair.candidate_key(r): r for r in result["residuals"]}.values())
    result["status"] = "exhausted" if enumerated and not live else "unresolved" if result["residuals"] else "ready"
    guidance = []
    if result["constraints"]:
        calls = sorted({r["call"] for r in result["constraints"]})
        guidance.append("Retained input points constrain each proposed reply only through this function's own confirmed premises: "
                        + ", ".join(calls[:MAX_POINTS]))
        if len(calls) > MAX_POINTS:
            guidance.append(f"{len(calls) - MAX_POINTS} further mapped points are retained in the evidence.")
    if result["forced_choices"]:
        guidance.append("Every surviving whole reply in this finite family agrees on these choices: "
                        + repair.candidate_key(result["forced_choices"]) + ". This is scoped to the measured family, not universal code correctness.")
    result["guidance"] = "\n".join(guidance)
    return result


def plan(unit, qualname, memory, *, budget=2, rejected=(), candidates=None):
    """Apply retained constraints, then select at most budget distinguishing points."""
    result = _base(None)
    try:
        result["memory"] = learning.validate(memory)
    except ValueError:
        result["residuals"] = [_residual("learning_memory_invalid")]
        return result
    if type(budget) is not int or not 0 <= budget <= 8:
        result["residuals"] = [_residual("learning_budget_invalid")]
        return result
    problem = _unit_problem(unit, qualname)
    if problem:
        result["residuals"] = [_residual(problem)]
        return result
    try:
        excluded = _replies(rejected)
    except ValueError:
        result["residuals"] = [_residual("learning_rejected_invalid")]
        return result
    node = contracts._find(unit, qualname)[0]
    family, scope, complete, problem = _family(node, candidates, contracts.call_schema(unit, qualname))
    total = len(family) if not problem else None
    live = {key: reply for key, reply in family.items() if key not in excluded}
    if problem:
        result["residuals"].append(_residual(problem))
    points, answered, findings = _points(unit, qualname, node, result["memory"])
    result["residuals"].extend(findings)
    result["constraints"] = [{"call": call} for call in sorted(answered)]
    constraints, findings = _apply(result["memory"], unit, qualname, live, excluded)
    result["constraints"].extend(constraints)
    result["residuals"].extend(findings)
    cache = {}
    for _ in range(budget):
        if len(live) < 2:
            break
        measured = [_measure(unit, qualname, call, live, cache) for call in points if call not in answered]
        if not any(row["separated_pairs"] for row in measured):
            result["residuals"].append(_residual("learning_no_distinguishing_point", measured=len(measured)))
            for question in measured:
                result["residuals"].extend(_residual(item["code"], call=question["call"], candidate=item["candidate"]) for item in question["unknown"])
            break
        question, selection = _next_question(measured, live, complete)
        question["selection"] = selection
        question["alternatives"] = [{"call": item["call"], "separated_pairs": item["separated_pairs"],
                                     "known": item["known"], "unknown_count": len(item["unknown"])}
                                    for item in measured]
        result["residuals"].extend(_residual(item["code"], call=question["call"], candidate=item["candidate"])
                                   for item in question["unknown"])
        answered.add(question["call"])
        result["memory"], findings = _ask(unit, qualname, result["memory"], question, live, excluded)
        result["questions"].append(question)
        result["residuals"].extend(findings)
        constraints, findings = _apply(result["memory"], unit, qualname, live, excluded)
        result["constraints"].extend(constraints)
        result["residuals"].extend(findings)
        question["live_after"] = len(live)
    if budget and len(result["questions"]) == budget and len(live) > 1:
        result["residuals"].append(_residual("learning_question_budget_exhausted", remaining=len(live)))
    result["constraints"] = list({repair.candidate_key(c): c for c in result["constraints"]}.values())
    return _finish(result, live, excluded, scope, complete, total)


def project(units, memory=None, *, budget=2):
    """Share a ledger across declared units; reapply final rules to earlier units."""
    result = {"status": "unresolved", "memory": None, "plans": {}, "questions_used": 0,
              "residuals": [], "scheduling": "sorted_unit_then_function_order"}
    try:
        result["memory"] = learning.validate(learning.empty() if memory is None else memory)
    except ValueError:
        result["residuals"] = [_residual("learning_memory_invalid")]
        return result
    if type(budget) is not int or not 0 <= budget <= 8:
        result["residuals"] = [_residual("learning_budget_invalid")]
        return result
    if not isinstance(units, dict) or not units or any(not isinstance(label, str) or not label for label in units):
        result["residuals"] = [_residual("learning_units_invalid")]
        return result
    for label in sorted(units):
        unit = units[label]
        try:
            repair.candidate_key(unit)
            verdict = contracts.contract_verdict(unit)
        except (AttributeError, KeyError, TypeError, ValueError, RecursionError):
            verdict = "learning_unit_invalid"
        if verdict != "ok":
            result["residuals"].append(_residual(verdict, unit=label))
    if result["residuals"]:
        return result
    for label in sorted(units):
        result["plans"][label] = {}
        for qualname in contracts.call_order(units[label]):
            planned = plan(units[label], qualname, result["memory"], budget=budget - result["questions_used"])
            result["plans"][label][qualname] = planned
            result["memory"] = planned["memory"]
            result["questions_used"] += planned["question_count"]
    for label, plans in result["plans"].items():
        for qualname, previous in list(plans.items()):
            final = plan(units[label], qualname, result["memory"], budget=0, rejected=previous["rejected"])
            final["questions"], final["question_count"] = previous["questions"], previous["question_count"]
            final["initial_residuals"] = previous["residuals"]
            historical = previous["residuals"]
            if final["family"]["live"] is not None and final["family"]["live"] <= 1:
                historical = [r for r in historical if r["code"] not in {"learning_no_distinguishing_point", "learning_question_budget_exhausted"}]
            final["residuals"] = list({repair.candidate_key(r): r for r in historical + final["residuals"]}.values())
            if final["residuals"] and final["status"] != "exhausted":
                final["status"] = "unresolved"
            plans[qualname] = final
            result["residuals"].extend({**r, "unit": label, "function": qualname} for r in final["residuals"])
    statuses = {p["status"] for plans in result["plans"].values() for p in plans.values()}
    result["status"] = "exhausted" if "exhausted" in statuses else "unresolved" if result["residuals"] else "ready"
    return result
