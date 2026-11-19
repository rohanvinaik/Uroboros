"""Complete missing operands of a replayed unconfirmed postfix proposal.

``plan`` returns a bounded answer form and a diagnostic tied to the exact
compiler refusal and selected operation sequence. Supported fragments contain
declared inputs, integer literals, length, integer multiplication and declared
helper applications. The compiler's ordinary scope and GSE checks still own
the lowered program. No slot choice asserts intent or a behavioral verdict.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from . import project_behavior, repair

_SEQUENCE = ("str", "list", "tuple", "dict")
_INTEGER = {"type": "integer", "minimum": -(2**31), "maximum": 2**31 - 1}


@dataclass(frozen=True)
class _Part:
    kind: str
    step: dict
    args: tuple[_Part, ...] = ()
    order: str = ""


class _Unsupported(ValueError):
    pass


def _object(fields: dict) -> dict:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


class _Fragment:
    def __init__(self, inputs: dict):
        self.inputs = inputs
        self.operands: dict = {}
        self.orders: dict = {}
        self.questions: list = []

    def slot(self, role: str, wanted: tuple, index: int) -> _Part:
        name = f"operand_{len(self.operands) + 1}"
        names = [key for key, kind in self.inputs.items() if kind in wanted or "any" in wanted]
        literal = "int" in wanted or "any" in wanted
        choices = []
        if names:
            choices.append({"enum": names})
        if literal:
            choices.append(_INTEGER)
        if not choices:
            raise _Unsupported
        self.operands[name] = choices[0] if len(choices) == 1 else {"anyOf": choices}
        self.questions.append({"slot": name, "operation_index": index, "role": role, "operand_types": list(wanted),
                               "parameters": names, "integer_literal_available": literal})
        return _Part(wanted[0], {"missing": name})

    def apply(self, step: dict, index: int, stack: list, current: dict, functions: dict) -> _Part:
        operation = step["kind"]
        if operation == "parameter":
            if step["name"] not in self.inputs:
                raise _Unsupported
            return _Part(self.inputs[step["name"]], step)
        if operation == "integer":
            return _Part("int", step)
        if operation == "length":
            if "len" in self.inputs or "len" in functions or stack and stack[-1].kind not in _SEQUENCE:
                raise _Unsupported
            arg = stack.pop() if stack else self.slot("length input", _SEQUENCE, index)
            return _Part("int", step, (arg,))
        if operation == "multiply":
            return self.multiply(step, index, stack)
        if operation != "call":
            raise _Unsupported
        name = step["name"]
        if name == current["name"] or name in self.inputs or name not in functions:
            raise _Unsupported
        called = functions[name]
        if called.get("returns") not in ("int", "str"):
            raise _Unsupported
        expected = tuple(called["inputs"].items())
        if not stack:
            args = tuple(self.slot(f"{name} argument {param}", (kind,), index) for param, kind in expected)
        else:
            if len(stack) < len(expected):
                raise _Unsupported
            args = tuple(stack.pop() for _ in expected)[::-1]
            if any(kind not in (arg.kind, "any") for (_, kind), arg in zip(expected, args, strict=True)):
                raise _Unsupported
        return _Part(called["returns"], step, args)

    def multiply(self, step: dict, index: int, stack: list) -> _Part:
        order = ""
        if not stack:
            args = (self.slot("left multiply operand", ("int",), index), self.slot("right multiply operand", ("int",), index))
        elif len(stack) == 1:
            if stack[-1].kind != "int":
                raise _Unsupported
            known = stack.pop()
            missing = self.slot("other multiply operand", ("int",), index)
            order = f"order_{len(self.orders) + 1}"
            self.orders[order] = {"enum": ["known_left", "known_right"]}
            self.questions.append({"slot": order, "operation_index": index, "role": "position of the retained operand",
                                   "choices": ["known_left", "known_right"]})
            args = (known, missing)
        else:
            right, left = stack.pop(), stack.pop()
            if left.kind != "int" or right.kind != "int":
                raise _Unsupported
            args = (left, right)
        return _Part("int", step, args, order)


def plan(behavior: dict, failure: dict, current: dict, functions: dict) -> dict | None:
    """Offer completion only for the exact freshly reproduced operand refusal."""
    if behavior.get("kind") != "expression" or failure["code"] not in ("project:behavior_operand_count", "project:behavior_call_arity"):
        return None
    name = current["name"]
    replayed = project_behavior.compile_behavior(behavior, function=name, functions=functions)
    if replayed["residuals"] != [failure]:
        return None
    fragment = _Fragment(current["inputs"])
    stack: list = []
    try:
        for index, step in enumerate(behavior["steps"]):
            stack.append(fragment.apply(step, index, stack, current, functions))
    except _Unsupported:
        return None
    if len(stack) != 1 or stack[0].kind != current.get("returns") or not fragment.operands:
        return None
    if len(behavior["steps"]) + len(fragment.operands) > project_behavior._MAX_STEPS:
        return None
    fields = {"outcome": {"enum": ["complete_fragment"]}, "operands": _object(fragment.operands)}
    if fragment.orders:
        fields["orderings"] = _object(fragment.orders)
    identity = hashlib.sha256(repair.candidate_key({"function": name, "behavior": behavior, "failure": failure}).encode()).hexdigest()
    return {"root": stack[0], "form": _object(fields), "record": {
        "identity": identity, "failure": failure, "original_steps": behavior["steps"], "slots": fragment.questions,
    }}


def _steps(part: _Part, operands: dict, orderings: dict) -> list[dict]:
    if "missing" in part.step:
        value = operands[part.step["missing"]]
        return [{"kind": "integer", "value": value} if type(value) is int else {"kind": "parameter", "name": value}]
    args = part.args[::-1] if part.order and orderings[part.order] == "known_right" else part.args
    return [*(step for arg in args for step in _steps(arg, operands, orderings)), part.step]


def complete(planned: dict, selection: dict) -> dict:
    """Lower schema-admitted operand selections to the ordinary expression wire."""
    return {"kind": "expression", "steps": _steps(planned["root"], selection["operands"], selection.get("orderings", {}))}
