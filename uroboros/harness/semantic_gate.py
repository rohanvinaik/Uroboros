"""Compare authored claims with the shared semantic platform.

compare(unit, qualname, node, compiled) returns status
matched|differs|unresolved, blocking findings, nonblocking residuals, and the full
reading account. Only the shared semantics.read reads prose. Unsupported prose
is not false; no confirmation, intent, tests or contract data are manufactured.

Exact scope: supported scalar domains/rules use the existing entail decider;
identical relation ASTs preserve literal types and imply identical expressions.
Other relations may produce a concrete differing premise-defined outcome on at
most 16 points selected by teaching's existing generator from both contracts.
Two sandboxed batches evaluate the premises, never implementation code. Failure
to find a difference is unresolved, never universal agreement. Effects have no
after-state in these probes. No confirmed status or local-model identity changes.
The initial probe compares scalar literals and named exceptions only; container
outcomes and property-only specifications remain unresolved, avoiding an invented
general value-equivalence API or mistaking different dict repr order for a change.

The authoring gate exposes this report independently of its blocking findings.
"""

from __future__ import annotations

import ast
import copy
import random

from uroboros import semantics
from uroboros.harness import contract, entail, premises, teaching
from uroboros.semantics.read import _check_frame, trace_hash

POINT_LIMIT = 16
_OPS = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}


def _ast_key(text):
    return ast.dump(ast.parse(text, mode="eval"), include_attributes=False)


def _formula(text, qualname, inputs):
    """Bounded syntax adapter to entail; unsupported forms stay unsupported."""
    def term(node):
        if isinstance(node, ast.Constant) and type(node.value) is bool:
            return entail.AllOf(()) if node.value else entail.AnyOf(())
        if isinstance(node, ast.BoolOp):
            constructor = entail.AllOf if isinstance(node.op, ast.And) else entail.AnyOf
            return constructor(tuple(term(value) for value in node.values))
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            return entail.Not(term(node.operand))
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.left, ast.Name):
            name = node.left.id
            if name not in inputs or type(node.ops[0]) not in _OPS:
                raise ValueError("comparison")
            return entail.Literal(f"{qualname}.{name}", _OPS[type(node.ops[0])], ast.literal_eval(node.comparators[0]))
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "isinstance" and len(node.args) == 2 and not node.keywords:
            value, kind = node.args
            if isinstance(value, ast.Name) and isinstance(kind, ast.Name) and kind.id not in inputs:
                declared = inputs.get(value.id)
                if isinstance(declared, str) and declared in premises._PYTHON and kind.id in premises._TYPES:
                    admitted = premises._PYTHON[declared]
                    classes = admitted if isinstance(admitted, tuple) else (admitted,)
                    truth = {issubclass(cls, premises._TYPES[kind.id]) for cls in classes}
                    if len(truth) == 1:
                        return entail.AllOf(()) if truth.pop() else entail.AnyOf(())
        raise ValueError("domain_expression")

    return term(ast.parse(text or "True", mode="eval").body)


def _possible(formula, types):
    if formula == entail.AllOf(()):
        return "yes"
    if formula == entail.AnyOf(()):
        return "no"
    decision = entail.decide([entail.Premise("reading_region", None, formula, "known")], formula, types)
    if decision.result == entail.ENTAILED or decision.blockers == ("no_constraint_mentions_query",):
        # decide checks satisfiability of every component before reporting an independent query.
        return "yes"
    return "no" if decision.result == entail.INCONSISTENT else "unknown"


def _domain(authored, read, qualname):
    """Explicit read domains require equality; absent prose domains add no claim."""
    if read["domain"] is None:
        return "not_stated", None
    if _ast_key(authored["domain"] or "True") == _ast_key(read["domain"]):
        return "matched", None
    try:
        left = _formula(authored["domain"], qualname, authored["inputs"])
        right = _formula(read["domain"], qualname, read["inputs"])
    except (ValueError, SyntaxError, TypeError):
        return "unresolved", "domain_unsupported"
    regions = [_possible(entail.AllOf((a, entail.Not(b))), authored["types"]) for a, b in ((left, right), (right, left))]
    if "yes" in regions:
        return "differs", "domain_differs"
    return ("matched", None) if regions == ["no", "no"] else ("unresolved", "domain_undetermined")


def _rules(authored, read, qualname):
    """Check rule outcomes on the common domain and detect a completely excluded explicit case."""
    findings, residuals = [], []
    if not read["rules"]:
        return findings, residuals
    outcomes = tuple(dict.fromkeys([
        *authored["results"], *read["results"], *(r["then"] for r in authored["rules"] + read["rules"]), premises.OPEN,
    ]))
    types = {**authored["types"], authored["result_key"]: ("enum", outcomes)}
    try:
        authored_domain = _formula(authored["domain"], qualname, authored["inputs"])
        read_domain = _formula(read["domain"], qualname, read["inputs"])
        domain = entail.AllOf((authored_domain, read_domain))
    except (ValueError, SyntaxError, TypeError):
        return findings, [{"why": "rule_domain_unsupported"}]
    given = [rule["premise"] for rule in authored["rules"]]
    domain_id = "reading_domain"
    while any(p.id == domain_id for p in given):
        domain_id += "_"
    given.append(entail.Premise(domain_id, None, domain, "known"))
    inherited_domain = authored["domain"] is not None and read["domain"] is None
    for rule in read["rules"]:
        guard = rule["premise"].when
        # A conditional explicitly names a case. An empty intersection cannot
        # satisfy that promise just by making the implication vacuously true.
        if (inherited_domain and guard is not None
                and _possible(entail.AllOf((domain, guard)), types) == "no"
                and _possible(guard, types) == "yes"):
            findings.append(f"the authored domain excludes the brief's explicit case {rule['clause']!r} ({rule['id']})")
            continue
        claim = premises._implication(rule)
        decision = entail.decide(given, claim, types)
        if decision.result == entail.ENTAILED:
            continue
        counterexample = decision.result == entail.REFUTED or decision.blockers == ("undecided_by_constraints",)
        if decision.blockers == ("no_constraint_mentions_query",):
            # An independent query may itself be a tautology.
            outside = _possible(entail.Not(claim), types)
            if outside == "no":
                continue
            counterexample = outside == "yes"
        if not authored["relations"] and counterexample:
            findings.append(f"the brief, as read, says {rule['clause']!r} ({rule['id']}), which the premises do not entail")
        else:
            residuals.append({"why": "rule_not_entailed", "rule": rule["id"], "decision": decision.result, "blockers": list(decision.blockers)})
    for other in authored["rules"]:
        for rule in read["rules"]:
            if rule["then"] == other["then"]:
                continue
            region = entail.AllOf((domain, rule["premise"].when or entail.AllOf(()), other["premise"].when or entail.AllOf(())))
            possible = _possible(region, types)
            if possible == "yes":
                findings.append(f"the premises say {other['clause']!r} ({other['id']}), where the brief, as read, says {rule['clause']!r}")
                break
            if possible == "unknown":
                residuals.append({"why": "rule_overlap_undetermined", "read_rule": rule["id"], "authored_rule": other["id"]})
    return findings, residuals


def _inside(claims, domain, point):
    """A counterexample requires positive membership; an unevaluable domain gives no point."""
    if not premises._typed(claims, point):
        return False
    if domain is None:
        return True
    try:
        return bool(premises._value(domain, point))
    except premises._UNEVALUABLE:
        return False


def _points(units, compiled, nodes):
    points, residuals, seen = [], [], set()
    domains = [ast.parse(n["domain"], mode="eval").body if n.get("domain") else None for n in nodes]
    for unit, claims, node in zip(units, compiled, nodes, strict=True):
        rng = random.Random(int(premises.digest(claims)[:16], 16))
        constants = teaching._constants(unit, claims, node)
        rules, pool = teaching._candidates(unit, claims, node, rng, constants)
        if pool is None:
            residuals.append({"why": "probe_points_unavailable", "cause": rules})
            continue
        # Allocate half the explicit bound to each side, preserving both origins.
        for point in (rules + pool)[:POINT_LIMIT // 2]:
            key = repr(point)
            if key not in seen and all(_inside(c, domain, point) for c, domain in zip(compiled, domains, strict=True)):
                seen.add(key)
                points.append(point)
    return points, residuals


def _forced(compiled, point, evaluated):
    """Only defined outcomes, never a true property, provide a probe result."""
    values = []
    if any(not relation["effect"] and relation["defines"] is None and relation["refusal"] is None for relation in compiled["relations"]):
        return None
    # The emitted results vocabulary may contain just one value for a conditional
    # brief. Require an applicable rule to force that value at this input.
    asked = "returns:None"
    rule = premises._rules_say({**compiled, "results": []}, point, asked)
    if rule is not None:
        if rule["say"] == "force":
            values.append(asked)
        elif rule["say"] == "refute" and rule["expected"] is not None and not rule["expected"].startswith("!="):
            text = rule["expected"]
            values.append(text if text.startswith("raises:") else "returns:" + text)
        elif rule["say"] in ("cannot", "conflict"):
            return None
    for relation in compiled["relations"]:
        if relation["effect"]:
            continue
        said = evaluated.get(relation["id"])
        if not isinstance(said, dict) or type(said.get("applies")) is not bool or said.get("error") or said.get("silent"):
            return None
        if said.get("applies") and said.get("forces"):
            value = said.get("expected")
            if said.get("holds") is True:
                values.append("returns:None")  # the probe asked about a return of None
            elif said.get("holds") is False and isinstance(value, str):
                values.append(value if value.startswith("raises:") else "returns:" + value)
            else:
                return None
    return values[0] if values and len(set(values)) == 1 else None


def _outcomes(left, right):
    """Typed scalar comparison only; representation differences are not verdicts."""
    if left is None or right is None:
        return "unresolved"
    if left.startswith("raises:") and right.startswith("raises:"):
        return "same" if left == right else "differs"
    try:
        a, b = (None if text.startswith("raises:") else ast.literal_eval(text.partition(":")[2]) for text in (left, right))
    except (ValueError, TypeError, SyntaxError):
        return "unresolved"
    if type(a) not in (int, float, bool, str, type(None)) or type(b) not in (int, float, bool, str, type(None)):
        return "unresolved"
    if left.startswith("raises:") or right.startswith("raises:"):
        return "differs"
    return "same" if type(a) is type(b) and a == b else "differs"


def _probe(units, compiled, nodes, eng):
    """A differing defined result is evidence; absence of one is not equivalence."""
    points, residuals = _points(units, compiled, nodes)
    if not points:
        return [], residuals + [{"why": "no_comparable_probe_points"}]
    outcomes = []
    for unit, claims in zip(units, compiled, strict=True):
        relations = [{key: relation[key] for key in ("id", "when", "holds", "defines", "open", "refusal")} for relation in claims["relations"] if not relation["effect"]]
        cases = [{"env": {name: repr(value) for name, value in point.items()}, "result": "None", "raised": None} for point in points]
        status, observed = premises._evaluate({**premises._spec(unit, confirmed=False), "task": "relations", "relations": relations, "cases": cases}, eng, timeout_s=10)
        if status != "ok" or not isinstance(observed, list) or len(observed) != len(points) or not all(isinstance(row, dict) for row in observed):
            return [], residuals + [{"why": "probe_unavailable", "cause": status if status != "ok" else "shape"}]
        outcomes.append([_forced(claims, point, reply) for point, reply in zip(points, observed, strict=True)])
    unresolved = 0
    for point, left, right in zip(points, *outcomes, strict=True):
        comparison = _outcomes(left, right)
        if comparison == "differs":
            return [f"defined_outcome_differs at {point!r}: the premises say {left}, the brief says {right}"], residuals
        unresolved += comparison == "unresolved"
    return [], residuals + [{
        "why": "relation_equivalence_unresolved", "probed_points": len(points),
        "point_limit": POINT_LIMIT, "unresolved_points": unresolved,
    }]


def compare(unit, qualname, node, compiled, *, eng=None):
    """One whole prose reading, its bounded comparison and preserved provenance."""
    prose = (node.get("doc") or {}).get("prose")
    result = {"status": "unresolved", "findings": [], "residuals": [], "reading": None}
    if not isinstance(prose, str) or not prose.strip():
        return {**result, "residuals": [{"why": "prose_missing"}]}
    frame = {"inputs": compiled["inputs"], "functions": sorted(contract._function_names_of(node))}
    try:
        _check_frame(frame)
    except (ValueError, TypeError) as error:
        return {**result, "residuals": [{"why": "reading_frame_invalid", "detail": str(error)}]}
    try:
        reading = semantics.read(prose, frame)
    except (ValueError, TypeError, RecursionError) as error:
        return {**result, "residuals": [{"why": "reading_failed", "cause": type(error).__name__}]}
    result["reading"] = {"trace": reading.trace, "trace_hash": trace_hash(reading), "refused": list(reading.refused), "non_bearing": list(reading.non_bearing), "domain": reading.domain}
    if reading.premises is None:
        result["residuals"] = [{"why": "semantic_refusal" if reading.refused else "semantic_no_premises", "refused": list(reading.refused)}]
        return result
    twin = copy.deepcopy(unit)
    other_node = contract._find(twin, qualname)[0]
    other_node["premises"] = copy.deepcopy(reading.premises)
    # Silence about domain does not erase the author's explicit domain.
    if reading.domain is not None:
        other_node["domain"] = reading.domain
    other = premises.compile_premises(twin, qualname)
    if isinstance(other, str):
        result["residuals"] = [{"why": "reading_uncompilable", "cause": other}]
        return result
    stated = {**other, "domain": reading.domain}
    domain_state, domain_why = _domain(compiled, stated, qualname)
    differences, residuals = _rules(compiled, stated, qualname)
    if domain_state == "differs":
        differences.append(f"{domain_why}: the premises state {compiled['domain']!r}, the brief states {reading.domain!r}")
    elif domain_state == "unresolved":
        residuals.append({"why": domain_why})
    def relation_keys(claims):
        return {(_ast_key(r["holds"]), repr(r["when"])) for r in claims["relations"]}

    def rule_keys(claims):
        return {(repr(r["when"]), r["then"]) for r in claims["rules"]}

    if relation_keys(compiled) != relation_keys(other) or (other["relations"] and rule_keys(compiled) != rule_keys(other)):
        found, remaining = _probe((unit, twin), (compiled, other), (node, other_node), eng)
        differences += found
        residuals += remaining
    if any(r["effect"] for r in compiled["relations"] + other["relations"]):
        residuals.append({"why": "effect_observation_unavailable"})
    residuals += [{"why": "unexpressed_obligation", "clause": item["clause"]} for item in other["unexpressed"]]
    result["findings"] = [premises._finding(qualname, premises.READING_DIFFERS, item) for item in differences]
    result["residuals"] = residuals
    result["status"] = "differs" if differences else "unresolved" if residuals else "matched"
    return result
