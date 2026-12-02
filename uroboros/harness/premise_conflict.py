"""Joint outcome proofs at one bound call in the confirmed premise language.

The proof uses a closed outcome enumeration or the exact built-in int domain
together with the relation-only return closure. Unsupported relations contribute
no symbolic constraint and can still decide a separately observed outcome.
"""

import ast
from itertools import combinations

from . import entail, premises

_OPS = {ast.Lt: "<", ast.LtE: "<=", ast.Gt: ">", ast.GtE: ">=", ast.Eq: "==", ast.NotEq: "!="}
_REVERSE = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}
_FALSE = entail.AnyOf(())
_TRUE = entail.AllOf(())
_SILENT = object()


def _fragment(tree):
    """Only side-effect-free comparisons with ordinary literal semantics."""
    if isinstance(tree, ast.Name | ast.Constant):
        return True
    if isinstance(tree, ast.BoolOp):
        return all(_fragment(child) for child in tree.values)
    if isinstance(tree, ast.UnaryOp):
        return isinstance(tree.op, ast.Not | ast.UAdd | ast.USub) and _fragment(tree.operand)
    if isinstance(tree, ast.Compare) and len(tree.ops) == 1:
        other = tree.comparators[0]
        op = tree.ops[0]
        identity = isinstance(op, ast.Is | ast.IsNot) and isinstance(other, ast.Constant) and other.value is None
        return (type(op) in _OPS or identity) and _fragment(tree.left) and _fragment(other)
    return False


def _selected(tree, env):
    """Reduce only input-side conditionals whose guard has a defined literal value."""
    while isinstance(tree, ast.IfExp):
        if not _fragment(tree.test) or premises._reads(tree.test) - env.keys():
            return None
        tree = tree.body if premises._value(tree.test, env) else tree.orelse
    return tree


def _formula(tree, env, key):
    """Lower comparisons on the exact integer result and known return channel."""
    if isinstance(tree, ast.Name) and tree.id == "SILENT":
        return _SILENT
    if not _fragment(tree):
        return None
    if isinstance(tree, ast.BoolOp):
        parts = tuple(_formula(child, env, key) for child in tree.values)
        if any(part is None or part is _SILENT for part in parts):
            return None
        return entail.AllOf(parts) if isinstance(tree.op, ast.And) else entail.AnyOf(parts)
    if isinstance(tree, ast.UnaryOp) and isinstance(tree.op, ast.Not):
        part = _formula(tree.operand, env, key)
        return entail.Not(part) if part is not None and part is not _SILENT else None
    if isinstance(tree, ast.Compare) and len(tree.ops) == 1:
        left, right = tree.left, tree.comparators[0]
        op = _OPS.get(type(tree.ops[0]))
        if op is not None:
            if isinstance(right, ast.Name) and right.id == "result":
                left, right, op = right, left, _REVERSE[op]
            if isinstance(left, ast.Name) and left.id == "result" and not premises._reads(right) - env.keys():
                value = premises._value(right, env)
                return entail.Literal(key, op, value)
    if not premises._reads(tree) - env.keys():
        value = premises._value(tree, env)
        if type(value) is bool:
            return _TRUE if value else _FALSE
    return None


def _guard_holds(conditions, env):
    return all(premises._COMPARE[_OP_AST[op]](env[name], value) for name, op, value in conditions)


_OP_AST = {op: kind for kind, op in _OPS.items()}


def _outcome_formula(tree, env, key, outcomes, raises_decided):
    """Exclude only enumerated outcomes this supported expression actually refutes."""
    excluded = []
    for outcome in outcomes:
        kind, _, value = outcome.partition(":")
        if kind == "raises" and not raises_decided:
            continue  # a silent refusal suspends property judgments on exceptions
        scope = {**env, "raised": value if kind == "raises" else None}
        scope["result"] = None if kind == "raises" else ast.literal_eval(value)
        try:
            selected = _selected(tree, scope)
            if selected is None or not _fragment(selected) or premises._reads(selected) - scope.keys():
                continue
            if premises._value(selected, scope) is False:
                excluded.append(entail.Literal(key, "!=", outcome))
        except premises._UNEVALUABLE:
            continue
    return entail.AllOf(tuple(excluded))


def _refusals(compiled, env):
    """Refusals computable without written code and without interpreting SILENT."""
    found = {}
    for relation in compiled["relations"]:
        refusal = relation["refusal"]
        if refusal is None:
            continue
        tree = ast.parse(refusal["cond"], mode="eval").body
        try:
            value = premises._value(tree, env) if _fragment(tree) else None
        except premises._UNEVALUABLE:
            value = None
        found[relation["id"]] = value if type(value) is bool else None
    return found


def _defined_value(relation, env):
    """Compute only the supported, exact scalar values of applicable definitions."""
    if relation["open"] is not None:
        guard = ast.parse(relation["open"], mode="eval").body
        if not _fragment(guard) or premises._value(guard, env):
            return _SILENT
    tree = ast.parse(relation["defines"], mode="eval").body
    if not _fragment(tree) or premises._reads(tree) - env.keys():
        return _SILENT
    value = premises._value(tree, env)
    return value if type(value) in (int, str, bool, float, type(None)) else _SILENT


def _definition_formula(relation, env, key, outcomes):
    value = _defined_value(relation, env)
    if value is _SILENT:
        return None
    if not outcomes:
        return entail.Literal(key, "==", value) if type(value) is int else _FALSE
    excluded = []
    for outcome in outcomes:
        if outcome.startswith("returns:"):
            returned = ast.literal_eval(outcome[8:])
            if type(returned) is not type(value) or returned != value:
                excluded.append(entail.Literal(key, "!=", outcome))
    return entail.AllOf(tuple(excluded))


def _constraints(compiled, env, active, types, outcomes=(), *, refusals):
    key = compiled["result_key"]
    scope = {**env, "raised": None}
    checked = []
    for relation in active:
        if relation.get("effect"):
            continue
        tree = ast.parse(relation["holds"], mode="eval").body
        try:
            if refusal := relation["refusal"]:
                applies = refusals[relation["id"]]
                if not outcomes or applies is None:
                    continue
                formula = entail.Literal(key, "==" if applies else "!=", f"raises:{refusal['exception']}")
            elif "result_type" in relation:
                if not outcomes:
                    continue
                expected = relation["result_type"]
                excluded = tuple(entail.Literal(key, "!=", outcome) for outcome in outcomes
                                 if outcome.startswith("returns:") and type(ast.literal_eval(outcome[8:])).__name__ != expected)
                formula = entail.AllOf(excluded)
            elif relation["defines"] is not None:
                if any(value is not False for value in refusals.values()):
                    continue
                formula = _definition_formula(relation, env, key, outcomes)
            elif outcomes:
                formula = _outcome_formula(tree, env, key, outcomes, None not in refusals.values())
            elif (selected := _selected(tree, scope)) is not None:
                formula = _formula(selected, scope, key)
            else:
                continue
        except premises._UNEVALUABLE:
            continue
        if formula is not None and formula is not _SILENT and entail.formula_problem(formula, types) == "ok":
            checked.append(entail.Premise(relation["id"], None, formula))
    return checked


def _proof(compiled, env, active, clauses):
    key = compiled["result_key"]
    refusals = _refusals(compiled, env)
    if (outcomes := compiled["results"]) and premises.RESULTS_ID not in clauses:
        types = {**compiled["types"], key: ("enum", tuple(outcomes))}
        constraints = _constraints(compiled, env, active, types, outcomes, refusals=refusals)
        if compiled["rules"]:
            pins = tuple(entail.Literal(k, "==", env[k.rpartition(".")[2]]) for k in compiled["types"])
            constraints.extend([entail.Premise(premises.CALL_ID, None, entail.AllOf(pins)),
                                *(rule["premise"] for rule in compiled["rules"])])
        answer = entail.decide(constraints, _TRUE, types)
        if answer.result == entail.INCONSISTENT:
            support = [rid for rid in answer.proof if rid != premises.CALL_ID]
            if any(outcome.startswith("raises:") for outcome in outcomes):
                support.extend(rid for rid in refusals if rid not in support)
            if any(rule["id"] in support for rule in compiled["rules"]):
                return support  # a fired rule itself forces one outcome
            clauses[premises.RESULTS_ID] = premises._results_clause(compiled)
            return [premises.RESULTS_ID, *support]
    if premises.CLOSURE_ID in clauses or not premises._closes(compiled) or any(value is not False for value in refusals.values()):
        return []
    basis = [premises.CLOSURE_ID, *refusals]
    type_clauses = {relation["id"]: relation["result_type"] for relation in active if "result_type" in relation}
    for first, second in combinations(type_clauses, 2):
        if type_clauses[first] != type_clauses[second]:
            clauses[premises.CLOSURE_ID] = premises.CLOSURE
            return [*basis, first, second]
    exact_int = next((r["id"] for r in active if r.get("result_type") == "int"), None)
    if exact_int is not None:
        types = {key: "int"}
        answer = entail.decide(_constraints(compiled, env, active, types, refusals=refusals), _TRUE, types)
        if answer.result == entail.INCONSISTENT:
            clauses[premises.CLOSURE_ID] = premises.CLOSURE
            return [*basis, exact_int, *answer.proof]
    return []


def at_bound_call(compiled, env, call):
    """Return the premises that jointly rule out every supported outcome."""
    if not compiled["results"] and not any("result_type" in r for r in compiled["relations"]):
        return None
    try:
        tree = ast.parse(call, mode="eval").body
        target = ast.unparse(tree.func) if isinstance(tree, ast.Call) else None
        if target not in {compiled["qualname"], compiled["function"]} or {"result", "raised", "SILENT"} & env.keys():
            return None
        if compiled["domain"] is not None and not premises._value(ast.parse(compiled["domain"], mode="eval").body, env):
            return None
        active = [r for r in compiled["relations"] if _guard_holds(r["when"], env)]
        clauses = {row["id"]: row["clause"] for row in [*active, *compiled["rules"]]}
        proof = _proof(compiled, env, active, clauses)
    except premises._UNEVALUABLE:
        return None
    if proof:
        return {**premises._judged("spec_conflict", by=proof),
                "grounds": [{"by": [aid], "clause": clauses[aid], "expected": None} for aid in proof]}
    return None
