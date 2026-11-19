"""Render typed project behavior into the ordinary GSE authoring register.

``schema() -> dict`` describes a bounded wire choice between verbatim behavior
prose and a postfix expression. A call consumes its declared positional inputs
and requires a declared result type. Expression steps consume their operands in
source order.

``compile_behavior(behavior, *, function, functions)`` takes the exact proposal
and a mapping from function names to validated declarations with ``inputs`` and
optional ``returns``. It returns outcome, prose, trace and residuals. An expression
is rendered only if GSE reads the exact proposed outcome predicate in that
scope. Retain the original steps and the reader's trace even on disagreement.
The ordinary authoring and confirmation paths still own premises, call-tree
admission and confirmation of intent.
"""

from __future__ import annotations

import copy
from dataclasses import dataclass

from uroboros.semantics import read
from uroboros.semantics.predicates import (
    Apply,
    Arithmetic,
    Literal,
    Outcome,
    Var,
    canonical,
)

from . import local_calls

_MAX_STEPS = 16
_NAME = {"type": "string", "pattern": "^[A-Za-z_][A-Za-z0-9_]{0,63}$"}
_INTEGER = {"type": "integer", "minimum": -(2**31), "maximum": 2**31 - 1}


def _object(kind: str, **fields: dict) -> dict:
    fields = {"kind": {"enum": [kind]}, **fields}
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def schema() -> dict:
    """Use the bounded, nonrecursive JSON Schema vocabulary of local seats."""
    steps = {"anyOf": [
        _object("parameter", name=_NAME),
        _object("integer", value=_INTEGER),
        _object("length"),
        _object("multiply"),
        _object("call", name=_NAME),
    ]}
    return {"anyOf": [
        _object("prose", text={"type": "string", "minLength": 1, "maxLength": 2000}),
        _object("expression", steps={"type": "array", "items": steps, "minItems": 1, "maxItems": _MAX_STEPS}),
    ]}


@dataclass(frozen=True)
class _Term:
    prose: str
    kind: str
    predicate: Apply | Arithmetic | Literal | Var


def _call(name: str, stack: list[_Term], function: str, functions: dict) -> _Term | str:
    if name == function:
        return "project:behavior_recursive_call"
    declaration = functions.get(name)
    if declaration is None or name in functions[function]["inputs"]:
        return "project:behavior_unknown_helper"
    result_type = declaration.get("returns")
    if result_type not in ("int", "str"):
        return "project:behavior_helper_result_type"
    types = tuple(declaration["inputs"].values())
    if len(stack) < len(types):
        return "project:behavior_call_arity"
    args = [stack.pop() for _ in types][::-1]
    if any(expected not in (arg.kind, "any") for expected, arg in zip(types, args, strict=True)):
        return "project:behavior_call_argument_type"
    prose = ", ".join(arg.prose for arg in args)
    return _Term(f"{name}({prose})", result_type, Apply(name, tuple(arg.predicate for arg in args)))


def _operation(kind: str, stack: list[_Term], *, len_shadowed: bool) -> _Term | str:
    if kind == "length":
        if len_shadowed:
            return "project:behavior_shadowed_length"
        if not stack:
            return "project:behavior_operand_count"
        term = stack.pop()
        if term.kind not in ("str", "list", "tuple", "dict"):
            return "project:behavior_length_type"
        return _Term(f"the length of {term.prose}", "int", Apply("len", (term.predicate,)))
    if len(stack) < 2:
        return "project:behavior_operand_count"
    right, left = stack.pop(), stack.pop()
    if left.kind != "int" or right.kind != "int":
        return "project:behavior_multiply_type"
    return _Term(f"({left.prose} times {right.prose})", "int", Arithmetic("*", (left.predicate, right.predicate)))


def _step(step: dict, stack: list[_Term], function: str, functions: dict) -> _Term | str:
    kind = step["kind"]
    inputs = functions[function]["inputs"]
    if kind == "parameter":
        name = step["name"]
        if name not in inputs:
            return "project:behavior_unknown_parameter"
        return _Term(name, inputs[name], Var(name, inputs[name]))
    if kind == "integer":
        value = step["value"]
        return _Term(str(value), "int", Literal(value, "int"))
    if kind == "call":
        return _call(step["name"], stack, function, functions)
    return _operation(kind, stack, len_shadowed="len" in inputs or "len" in functions)


def _refuse(function: str, code: str, detail: object, trace: dict | None = None) -> dict:
    return {"outcome": "refused", "prose": None, "trace": trace,
            "residuals": [{"code": code, "detail": detail, "function": function}]}


def compile_behavior(behavior: object, *, function: str, functions: dict) -> dict:
    """Translate a validated expression only when the ordinary reader agrees."""
    if not isinstance(behavior, dict) or not local_calls.matches(behavior, schema()):
        return _refuse(function, "project:behavior_shape", behavior)
    trace = {"proposal": copy.deepcopy(behavior)}
    if behavior["kind"] == "prose":
        return {"outcome": "rendered", "prose": behavior["text"], "trace": trace, "residuals": []}
    stack: list[_Term] = []
    for number, step in enumerate(behavior["steps"]):
        term = _step(step, stack, function, functions)
        if isinstance(term, str):
            return _refuse(function, term, {"index": number, "step": step}, trace)
        stack.append(term)
    if len(stack) != 1:
        return _refuse(function, "project:behavior_result_count", len(stack), trace)
    term = stack.pop()
    declaration = functions[function]
    if declaration.get("returns", term.kind) != term.kind:
        return _refuse(function, "project:behavior_result_type",
                       {"expected": declaration["returns"], "actual": term.kind}, trace)
    prose = f"Return {term.prose}."
    reading = read(prose, {"inputs": declaration["inputs"], "functions": list(functions)})
    expected = canonical(Outcome(term.predicate))
    interpreted = [canonical(claim.predicate) for claim in reading.claims]
    trace.update(prose=prose, expected=expected, interpreted=interpreted,
                 reader=reading.trace, refused=list(reading.refused), non_bearing=list(reading.non_bearing))
    if reading.premises is None or interpreted != [expected]:
        return _refuse(function, "project:behavior_unrepresented", prose, trace)
    return {"outcome": "rendered", "prose": prose, "trace": trace, "residuals": []}
