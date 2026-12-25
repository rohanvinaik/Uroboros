"""Render typed project behavior into the ordinary GSE authoring register.

``schema(full_draft=True) -> dict`` describes bounded choices of verbatim
prose, an expression tree, postfix steps, guarded behavior and delegation.
The scoped repair constructs its own tree in a fixed declaration frame.
A call consumes its declared positional inputs and requires a
declared result type. Expression steps consume their operands in source order.
The ordinary helper-call register and the bounded parsing register have
separate forms. The parsing register checks that each component extraction and
conversion follows the required arity and ASCII guards.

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

from uroboros.semantics import comparison, formal, read
from uroboros.semantics.predicates import (
    Apply,
    Arithmetic,
    Comparison,
    Conditional,
    Conjunction,
    Disjunction,
    Literal,
    Negation,
    Outcome,
    Refusal,
    TypeAssertion,
    Var,
    canonical,
)

from . import local_calls, project_expression

_MAX_STEPS = 16
_NAME = {"type": "string", "pattern": "^[A-Za-z_][A-Za-z0-9_]{0,63}$"}
_INTEGER = {"type": "integer", "minimum": -(2**31), "maximum": 2**31 - 1}
_DELIMITER = {"type": "string", "minLength": 1, "maxLength": formal.MAX_DELIMITER}
_COMPARE_OPS = ("==", "!=", "<", "<=", ">", ">=")  # this module's compare-step schema-enum order


def _object(kind: str, **fields: dict) -> dict:
    fields = {"kind": {"enum": [kind]}, **fields}
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _bounds(minimum: int, maximum: int) -> dict:
    return {"type": "integer", "minimum": minimum, "maximum": maximum}


def schema(*, full_draft: bool = False) -> dict:
    """Use the bounded, nonrecursive JSON Schema vocabulary of local seats."""
    steps = {"anyOf": [
        _object("parameter", name=_NAME),
        _object("integer", value=_INTEGER),
        _object("length"),
        _object("multiply"),
        _object("call", name=_NAME),
        _object("split_count", delimiter=_DELIMITER, limit=_bounds(1, formal.MAX_PARTS)),
        _object("component", delimiter=_DELIMITER, index=_bounds(0, formal.MAX_PARTS - 1)),
        _object("ascii_decimal", max_digits=_bounds(1, formal.MAX_DIGITS)),
        _object("to_integer"),
        _object("compare", operator={"enum": list(_COMPARE_OPS)}),
        _object("subtract"),
        _object("and"),
        _object("or"),
        _object("not"),
    ]}
    program = {"type": "array", "items": steps, "minItems": 1, "maxItems": _MAX_STEPS}
    return {"anyOf": [
        *([project_expression.draft_form(_NAME)] if full_draft else []),
        _object("prose", text={"type": "string", "minLength": 1, "maxLength": 2000}),
        _object("expression", steps=program),
        _object("guarded", condition={**program, "maxItems": 32}, exception={"enum": ["ValueError"]}, steps=program),
        _object("delegate", helper=_NAME, parameter=_NAME, exception={"enum": ["ValueError"]}),
    ]}


@dataclass(frozen=True)
class _Term:
    prose: str
    kind: str
    predicate: object
    notation: str | None = None
    typed: bool = False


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
        notation = None if term.notation is None else f"size({term.notation})"
        return _Term(f"the length of {term.prose}", "int", Apply("len", (term.predicate,)), notation, term.typed)
    if len(stack) < 2:
        return "project:behavior_operand_count"
    right, left = stack.pop(), stack.pop()
    if left.kind != "int" or right.kind != "int":
        return "project:behavior_multiply_type"
    notation = None if left.notation is None or right.notation is None else f"({left.notation} * {right.notation})"
    return _Term(f"({left.prose} times {right.prose})", "int", Arithmetic("*", (left.predicate, right.predicate)),
                 notation, left.typed or right.typed)


def _intrinsic(step: dict, stack: list[_Term]) -> _Term | str:
    if not stack:
        return "project:behavior_operand_count"
    arg = stack.pop()
    if arg.notation is None or arg.kind != "str":
        return "project:behavior_string_operation_type"
    name = step["kind"]
    extras: tuple = ()
    result_type = "int"
    if name == "to_integer":
        name = "integer"
    elif name == "ascii_decimal":
        result_type = "bool"
        extras = (Literal(step["max_digits"], "int"),)
    else:
        field = "index" if name == "component" else "limit"
        result_type = "str" if name == "component" else "int"
        extras = (Literal(step["delimiter"], "str"), Literal(step[field], "int"))
    suffix = "".join(f", {extra.value!r}" for extra in extras)
    notation = f"{name}({arg.notation}{suffix})"
    return _Term(notation, result_type, Apply("@" + name, (arg.predicate, *extras)), notation, True)


def _combine(step: dict, stack: list[_Term]) -> _Term | str:
    kind = step["kind"]
    if len(stack) < (1 if kind == "not" else 2):
        return "project:behavior_operand_count"
    right = stack.pop()
    if kind == "not":
        if right.kind != "bool" or right.notation is None:
            return "project:behavior_condition_type"
        notation = f"(not {right.notation})"
        return _Term(notation, "bool", Negation(right.predicate), notation, True)
    left = stack.pop()
    if left.notation is None or right.notation is None:
        return "project:behavior_typed_helper_call"
    if kind in ("and", "or"):
        if left.kind != "bool" or right.kind != "bool":
            return "project:behavior_condition_type"
        connective = Conjunction if kind == "and" else Disjunction
        notation = f"({left.notation} {kind} {right.notation})"
        return _Term(notation, "bool", connective((left.predicate, right.predicate)), notation, True)
    if left.kind != "int" or right.kind != "int":
        return "project:behavior_comparison_type" if kind == "compare" else "project:behavior_subtract_type"
    op = step["operator"] if kind == "compare" else "-"
    notation = f"({left.notation} {op} {right.notation})"
    if kind == "compare":
        return _Term(notation, "bool", Comparison(left.predicate, right.predicate, comparison.signs_for(op)), notation, True)
    return _Term(notation, "int", Arithmetic("-", (left.predicate, right.predicate)), notation, True)


def _step(step: dict, stack: list[_Term], function: str, functions: dict) -> _Term | str:
    kind = step["kind"]
    inputs = functions[function]["inputs"]
    if kind == "parameter":
        name = step["name"]
        if name not in inputs:
            return "project:behavior_unknown_parameter"
        return _Term(name, inputs[name], Var(name, inputs[name]), name)
    if kind == "integer":
        value = step["value"]
        return _Term(str(value), "int", Literal(value, "int"), str(value))
    if kind == "call":
        return _call(step["name"], stack, function, functions)
    if kind in ("split_count", "component", "ascii_decimal", "to_integer"):
        return _intrinsic(step, stack)
    if kind in ("compare", "subtract", "and", "or", "not"):
        return _combine(step, stack)
    return _operation(kind, stack, len_shadowed="len" in inputs or "len" in functions)


def _refuse(function: str, code: str, detail: object, trace: dict | None = None) -> dict:
    return {"outcome": "refused", "prose": None, "trace": trace,
            "residuals": [{"code": code, "detail": detail, "function": function}]}


def _program(steps: list, section: str, function: str, functions: dict, trace: dict) -> _Term | dict:
    stack: list[_Term] = []
    for number, step in enumerate(steps):
        term = _step(step, stack, function, functions)
        if isinstance(term, str):
            return _refuse(function, term, {"section": section, "index": number, "step": step}, trace)
        stack.append(term)
    if len(stack) != 1:
        return _refuse(function, "project:behavior_result_count", {"section": section, "count": len(stack)}, trace)
    return stack.pop()


def compile_behavior(behavior: object, *, function: str, functions: dict) -> dict:
    """Translate a validated expression only when the ordinary reader agrees."""
    if not isinstance(behavior, dict) or not local_calls.matches(behavior, schema(full_draft=behavior.get("kind") == "tree")):
        return _refuse(function, "project:behavior_shape", behavior)
    trace = {"proposal": copy.deepcopy(behavior)}
    if behavior["kind"] == "prose":
        return {"outcome": "rendered", "prose": behavior["text"], "trace": trace, "residuals": []}
    delegates = behavior["kind"] == "delegate"
    if delegates:
        steps = [{"kind": "parameter", "name": behavior["parameter"]}, {"kind": "call", "name": behavior["helper"]}]
    elif behavior["kind"] == "tree":
        root = trace["proposal"]["root"]
        if root["kind"] == "call" and root["name"] in functions:
            expected = len(functions[root["name"]]["inputs"])
            if len(root["arguments"]) != expected:
                return _refuse(function, "project:behavior_call_arity",
                               {"root": root, "expected": expected, "actual": len(root["arguments"])}, trace)
        steps = trace["lowered_steps"] = project_expression.steps(root, functions)
    else:
        steps = behavior["steps"]
    term = _program(steps, "result", function, functions, trace)
    if isinstance(term, dict):
        return term
    declaration = functions[function]
    if declaration.get("returns", term.kind) != term.kind:
        return _refuse(function, "project:behavior_result_type",
                       {"expected": declaration["returns"], "actual": term.kind}, trace)
    program: list = [Outcome(term.predicate)]
    prose = f"Return {term.prose}."
    if delegates:
        refusal = Refusal(Literal(behavior["exception"], "exception"))
        condition = Conjunction((TypeAssertion(term.predicate, "RAISE"),))
        program.insert(0, Conditional(condition, refusal))
        prose = f"If {behavior['helper']} refuses {behavior['parameter']}, raise ValueError. " + prose
    if term.typed or behavior["kind"] == "guarded":
        if term.notation is None:
            return _refuse(function, "project:behavior_typed_helper_call", "result", trace)
        prose = formal.RETURN + term.notation
    if behavior["kind"] == "guarded":
        condition = _program(behavior["condition"], "condition", function, functions, trace)
        if isinstance(condition, dict):
            return condition
        if condition.kind != "bool" or condition.notation is None:
            return _refuse(function, "project:behavior_condition_type", condition.kind, trace)
        program.insert(0, Conditional(Conjunction((condition.predicate,)), Refusal(Literal("ValueError", "exception"))))
        prose = formal.REFUSE + condition.notation + "\n" + prose
    reading = read(prose, {"inputs": declaration["inputs"], "functions": list(functions)})
    expected = [canonical(predicate) for predicate in program]
    interpreted = [canonical(claim.predicate) for claim in reading.claims]
    trace.update(prose=prose, expected=expected[0] if len(expected) == 1 else expected, interpreted=interpreted,
                 reader=reading.trace, refused=list(reading.refused), non_bearing=list(reading.non_bearing))
    if reading.premises is None or interpreted != expected:
        return _refuse(function, "project:behavior_unrepresented", prose, trace)
    return {"outcome": "rendered", "prose": prose, "trace": trace, "residuals": []}
