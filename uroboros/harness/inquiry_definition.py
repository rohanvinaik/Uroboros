"""Offer a confirmed definition as an optional repair construction.

``offer(unit, qualname, repair, *, learning_memory=None)`` projects one confirmed,
unconditional defining relation into a fixed return-expression cell. The subset
has exact int/str inputs, an int result, and closed integer arithmetic (including
len of a str input and floor division by a bounded nonzero integer literal,
optionally signed). A declared domain must admit the actual witness. No runtime
dependencies, open/guarded definitions, or competing obligations are lowered.
Rejected code and the new fill are both reobserved at the same legal input and
judged by the destination premises. Repair witnesses, mapped retained points and
premise-derived teaching points supply *inputs*, not grades. The offer records
point provenance, exact observer evidence, and the confirmation restatement.
The model can choose another construction; normal compilation and admission
still apply. No witness in the bounded instruments does not prove equivalence.
"""

from __future__ import annotations

import ast
import hashlib

from . import contract, inquiry_slots, learning, premises, teaching
from .repair import candidate_key


def _unavailable(code, **details):
    return {"status": "unavailable", "code": "inquiry_definition:" + code, **details}


def _integer_expression(expression, inputs):
    match expression:
        case ast.Constant(value=value):
            return type(value) is int and abs(value) <= 1024
        case ast.Name(id=name):
            return inputs.get(name) == "int"
        case ast.Call(func=ast.Name(id="len"), args=[ast.Name(id=name)], keywords=[]):
            return inputs.get(name) == "str"
        case ast.UnaryOp(op=(ast.UAdd() | ast.USub()), operand=operand):
            return _integer_expression(operand, inputs)
        case ast.BinOp(left=left, op=(ast.Add() | ast.Sub() | ast.Mult()), right=right):
            return _integer_expression(left, inputs) and _integer_expression(right, inputs)
        case ast.BinOp(left=left, op=ast.FloorDiv(), right=right):
            # A single literal sign preserves exact type, magnitude and nonzeroness.
            if isinstance(right, ast.UnaryOp) and isinstance(right.op, (ast.UAdd, ast.USub)):
                right = right.operand
            return (isinstance(right, ast.Constant) and _integer_expression(right, inputs)
                    and right.value != 0 and _integer_expression(left, inputs))
        case _:
            return False


def _signature(unit, signature, inputs):
    if contract._signature_verdict(signature) != "ok" or signature.get("decorator_list"):
        return False
    args = contract.ast_from_json(signature["args"], "arguments")[1]
    returns = contract.ast_from_json(signature.get("returns"), "expr", "?")[1]
    parameters = [*args.posonlyargs, *args.args, *args.kwonlyargs]
    builtins = {"len", "int", "str"}
    return (args.vararg is None and args.kwarg is None and not args.defaults and not any(args.kw_defaults)
            and not (set(inputs) & builtins) and not any(q in builtins for q, _, _, _ in contract.elements(unit))
            and {arg.arg for arg in parameters} == set(inputs)
            and all(isinstance(arg.annotation, ast.Name) and arg.annotation.id == inputs[arg.arg]
                    for arg in parameters)
            and (returns is None or isinstance(returns, ast.Name) and returns.id == "int"))


def _operand(unit, qualname, compiled):
    node = contract._find(unit, qualname)[0]
    template = node.get("ast_template") or {}
    inputs, holes = compiled["inputs"], template.get("holes")
    if (not inputs or any(kind not in ("int", "str") for kind in inputs.values())
            or compiled["domain"] != node.get("domain")
            or "." in qualname or template.get("choices") or not isinstance(holes, dict) or len(holes) != 1):
        return _unavailable("frame")
    slot = next(iter(holes))
    if holes[slot] != "expr" or template.get("code") != [{"_type": "Return", "value": {"$slot": slot}}]:
        return _unavailable("frame")
    if node.get("combines") or node.get("objects") or node.get("functions") or any(
        unit.get(key) for key in ("objects", "imports", "added_imports")
    ):
        return _unavailable("frame", detail="runtime_dependency")
    if not _signature(unit, template.get("signature"), inputs):
        return _unavailable("signature")
    if (len(compiled["relations"]) != 1 or compiled["rules"] or compiled["results"] or compiled["unexpressed"]):
        return _unavailable("competing_obligations")
    relation = compiled["relations"][0]
    if relation["when"] or relation["formula"] is not None:
        return _unavailable("partial_definition", detail="guarded")
    if relation["open"] is not None:
        return _unavailable("partial_definition", detail="open")
    if not isinstance(relation["defines"], str) or relation["effect"] or relation["refusal"] is not None:
        return _unavailable("partial_definition", detail="not_executable_definition")
    expression = ast.parse(relation["defines"], mode="eval").body
    if teaching._reads_functions(compiled, relation):
        return _unavailable("runtime_dependency")
    if sum(1 for _ in ast.walk(expression)) > 32 or not _integer_expression(expression, inputs):
        return _unavailable("expression")
    return {"status": "eligible", "relation": relation["id"], "holes": {slot: ast.unparse(expression)}}


def _check(unit, qualname, reply, call):
    observed = learning.observe(unit, qualname, reply, call)
    if observed["status"] != "observed":
        return None
    record = observed["record"]
    checked, outcomes = premises.decide_records(unit, qualname, [record])
    if checked != "checked" or record["id"] not in outcomes:
        return None
    return {"record": record, "judgment": outcomes[record["id"]], "observation": observed["observation"],
            "representation": observed["representation"],
            "candidate_sha256": hashlib.sha256(candidate_key(reply).encode()).hexdigest()}


def _points(unit, qualname, repair, memory, relation):
    """Use destination call candidates from the existing instruments, in that order."""
    witnesses = repair.get("witnesses")
    if isinstance(witnesses, list):
        for row in witnesses:
            if isinstance(row, dict):
                yield row.get("call"), {"kind": "repair_witness"}
    if memory is not None:
        try:
            ledger = learning.validate(memory)
        except ValueError:
            yield None, _unavailable("learning_memory_invalid")
            return
        for row in learning._mapped(ledger, unit, qualname):
            yield row["call"], {"kind": "retained_point", "rule": row["rule"]}
    derived = teaching.derive(unit, qualname)
    if isinstance(derived, str):
        if derived != teaching.NOTHING:
            yield None, _unavailable("teaching_unavailable", detail=derived)
        return
    if derived["skipped"]["conflict"]:
        yield None, _unavailable("conflicting_premises")
        return
    for test in derived["tests"]:
        if test["kind"] == "defines" and test["premise"] == relation:
            for case in test["cases"]:
                yield teaching._text(qualname, case["call"]), {
                    "kind": "teaching_point", "premise": relation, "restatement": derived["digest"]}


def _legal_point(call, node, args, compiled):
    """Use the premise binder and domain reader, failing closed on unread domains."""
    try:
        if learning._call(call).func.id != node["function"]:
            return None
        env = premises.bound(call, args)
        domain = node.get("domain")
        if not premises._typed(compiled, env) or domain is not None and (
            not contract._domain_ok(domain) or not premises._value(ast.parse(domain, mode="eval").body, env)
        ):
            return None
        return candidate_key({name: repr(value) for name, value in env.items()})
    except premises._UNEVALUABLE:
        return None


def offer(unit, qualname, repair, *, learning_memory=None):
    """Return a checked contrast or a named reason ordinary repair stays open."""
    rejected = repair.get("rejected")
    if repair.get("judgment") != "code_wrong" or not isinstance(rejected, list) or not rejected:
        return _unavailable("no_failed_candidate")
    if repair.get("basis") != contract.contract_digest(unit) or premises.state(unit, qualname) != "known":
        return _unavailable("authority")
    compiled = premises.compile_premises(unit, qualname)
    if isinstance(compiled, str):
        return _unavailable("authority")
    proposal = _operand(unit, qualname, compiled)
    if proposal["status"] != "eligible":
        return proposal
    filled = inquiry_slots.render(unit, qualname, proposal["holes"])
    if filled["status"] != "rendered":
        return _unavailable("fill", detail=filled["code"])
    if any(candidate_key(filled["reply"]) == candidate_key(previous) for previous in rejected):
        return _unavailable("already_rejected")
    if contract.fill(unit, qualname, rejected[-1])[0] != "filled":
        return _unavailable("rejected_unavailable")
    node = contract._find(unit, qualname)[0]
    args = premises.parameters(node)
    relation = proposal["relation"]
    seen = set()
    residual = _unavailable("no_witness")
    for call, origin in _points(unit, qualname, repair, learning_memory, relation):
        if origin.get("status") == "unavailable":
            return origin
        point = _legal_point(call, node, args, compiled)
        if point is None or point in seen:
            continue
        seen.add(point)
        previous = _check(unit, qualname, rejected[-1], call)
        if previous is None:
            residual = _unavailable("failure_unavailable")
            continue
        verdict = previous["judgment"]["verdict"]
        if verdict == "spec_conflict":
            return _unavailable("conflicting_premises")
        if verdict != "contradicts:relation:" + relation:
            if residual["code"] == "inquiry_definition:no_witness":
                residual = _unavailable("failure_unobserved")
            continue
        proposed = _check(unit, qualname, filled["reply"], call)
        if not proposed or proposed["judgment"]["verdict"] != "entailed":
            return _unavailable("candidate_unobserved")
        value = proposed["observation"].get("value", {})
        if value.get("type") != "int":
            return _unavailable("return_type")
        return {**proposal, "status": "offered", "operation": "try_definition",
                "basis": repair["basis"], "restatement": compiled["confirmation"]["restatement"],
                "point_origin": origin, "previous": previous, "proposed": proposed}
    return residual


def matches_choice(unit, qualname, offered, holes, reply):
    """Compare a checked construction with the available definition in this frame."""
    if offered is None:
        return False
    if holes == offered["holes"]:
        return True
    expected = inquiry_slots.render(unit, qualname, offered["holes"])
    return expected["status"] == "rendered" and candidate_key(reply) == candidate_key(expected["reply"])
