"""Offer a confirmed definition as an optional repair construction.

offer(unit, qualname, repair) rechecks the latest rejected fill and the proposed
expression on one exact string witness. Only a bare return expression with one
confirmed, unconditional definition over a single annotated string is eligible.
The bounded language is integer literals, len(parameter) and integer +, -, *.
No tests, transfer values or reference-function source enter this derivation.
The offer's two judgments concern that witness. A model may choose a different
construction. Selecting this one still requires normal compilation and admission.
"""

from __future__ import annotations

import ast

from . import contract, inquiry_slots, learning, premises
from .repair import candidate_key


def _unavailable(code):
    return {"status": "unavailable", "code": "inquiry_definition:" + code}


def _integer_expression(expression, parameter):
    match expression:
        case ast.Constant(value=value):
            return type(value) is int and abs(value) <= 1024
        case ast.Call(func=ast.Name(id="len"), args=[ast.Name(id=name)], keywords=[]):
            return name == parameter
        case ast.BinOp(left=left, op=(ast.Add() | ast.Sub() | ast.Mult()), right=right):
            return _integer_expression(left, parameter) and _integer_expression(right, parameter)
        case _:
            return False


def _operand(unit, qualname, compiled):
    node = contract._find(unit, qualname)[0]
    template = node.get("ast_template") or {}
    signature = template.get("signature") or {}
    inputs = compiled["inputs"]
    if (len(inputs) != 1 or list(inputs.values()) != ["str"] or compiled["domain"] is not None
            or node.get("objects") or node.get("functions") or node.get("combines") or unit.get("objects") or unit.get("imports")
            or unit.get("added_imports") or "." in qualname or template.get("choices")
            or template.get("holes") != {"result": "expr"}
            or template.get("code") != [{"_type": "Return", "value": {"$slot": "result"}}]):
        return _unavailable("frame")
    parameter = next(iter(inputs))
    builtins = {"len", "int", "str"}
    if (parameter in builtins or any(q in builtins for q, _, _, _ in contract.elements(unit))
            or signature != {"args": {"args": [{"arg": parameter, "annotation": {"_type": "Name", "id": "str", "ctx": "Load"}}]},
                             "returns": {"_type": "Name", "id": "int", "ctx": "Load"}, "decorator_list": []}):
        return _unavailable("signature")
    if (len(compiled["relations"]) != 1 or compiled["rules"] or compiled["results"] or compiled["unexpressed"]):
        return _unavailable("competing_obligations")
    relation = compiled["relations"][0]
    if (not isinstance(relation["defines"], str) or relation["when"] or relation["open"] is not None
            or relation["effect"] or relation["refusal"] is not None or relation["formula"] is not None):
        return _unavailable("partial_definition")
    expression = ast.parse(relation["defines"], mode="eval").body
    if sum(1 for _ in ast.walk(expression)) > 32 or not _integer_expression(expression, parameter):
        return _unavailable("expression")
    return {"status": "eligible", "relation": relation["id"], "holes": {"result": ast.unparse(expression)}}


def _check(unit, qualname, reply, call):
    observation = learning.observe(unit, qualname, reply, call)
    if observation["status"] != "observed":
        return None
    record = observation["record"]
    checked, outcomes = premises.decide_records(unit, qualname, [record])
    if checked != "checked" or record["id"] not in outcomes:
        return None
    return {"record": record, "judgment": outcomes[record["id"]]}


def offer(unit, qualname, repair):
    """Return a checked hypothesis or a named reason the ordinary repair stays open."""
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
        return _unavailable("fill")
    if any(candidate_key(filled["reply"]) == candidate_key(previous) for previous in rejected):
        return _unavailable("already_rejected")
    call = f"{qualname}('x')"
    previous = _check(unit, qualname, rejected[-1], call)
    if not previous or previous["judgment"]["verdict"] != "contradicts:relation:" + proposal["relation"]:
        return _unavailable("failure_unobserved")
    proposed = _check(unit, qualname, filled["reply"], call)
    if not proposed or proposed["judgment"]["verdict"] != "entailed":
        return _unavailable("candidate_unobserved")
    observed = proposed["record"]["observed"]
    if "returns" not in observed or type(ast.literal_eval(observed["returns"])) is not int:
        return _unavailable("return_type")
    return {**proposal, "status": "offered", "operation": "try_definition",
            "basis": repair["basis"], "restatement": compiled["confirmation"]["restatement"],
            "previous": previous, "proposed": proposed}


def matches_choice(unit, qualname, offered, holes, reply):
    """Compare a checked construction with the available definition in this frame."""
    if offered is None:
        return False
    if holes == offered["holes"]:
        return True
    expected = inquiry_slots.render(unit, qualname, offered["holes"])
    return expected["status"] == "rendered" and candidate_key(reply) == candidate_key(expected["reply"])
