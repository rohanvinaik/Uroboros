"""Construct refusal guards for one model-authored, single-family integer result.

offer(current, selected) returns the construct arm and its lowering plan, or
None when the previous lexical formula lies outside this representation. The
model chooses the exact field count and optional ordered operand comparisons.
lower(proposal, choice) returns an ordinary express selection. GSE still
checks the resulting refusal sequence and the previously authored result.
"""

from __future__ import annotations

import ast

from uroboros.semantics import formal

from . import local_calls, module_layout, project_formula


def _arguments(node, name, count):
    if (not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name)
            or node.func.id != name or len(node.args) != count or node.keywords):
        raise ValueError("unexpected call")
    return node.args


def _field(node, inputs):
    receiver, separator, index = _arguments(node, "component", 3)
    if not isinstance(receiver, ast.Name) or inputs.get(receiver.id) != "str":
        raise ValueError("expected a declared string input")
    return receiver.id, formal._delimiter(separator).value, formal._size(index, 0, formal.MAX_PARTS - 1)


def _operands(node):
    if isinstance(node, ast.BinOp) and isinstance(node.op, (ast.Sub, ast.Mult)):
        yield from _operands(node.left)
        yield from _operands(node.right)
    else:
        yield node


def _result_terms(result, inputs):
    fields = set()
    operands = {}
    for node in _operands(formal._parse(result)):
        if isinstance(node, ast.Call):
            argument, = _arguments(node, "integer", 1)
            fields.add(_field(argument, inputs))
        elif not isinstance(node, (ast.Constant, ast.Name, ast.UnaryOp)) or formal._term(node, inputs)[1] != "int":
            raise ValueError("unexpected numeric operand")
        operands.setdefault(ast.dump(node), ast.get_source_segment(result, node))
    if len({(receiver, delimiter) for receiver, delimiter, _ in fields}) != 1:
        raise ValueError("expected one split family")
    return fields, list(operands.values())


def _digit_guards(guards, inputs, fields):
    retained, removed = [], []
    required, excluded = set(), set()
    for guard in guards:
        node = formal._parse(guard)
        negative = isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not)
        argument, digits = _arguments(node.operand if negative else node, "ascii_decimal", 2)
        field = _field(argument, inputs)
        if field not in fields:
            raise ValueError("guard on an unused field")
        validation = (field, formal._size(digits, 1, formal.MAX_DIGITS))
        if negative:
            required.add(validation)
            retained.append(guard)
        else:
            excluded.add(validation)
            removed.append(guard)
    if {field for field, _ in required} != fields or len(required) != len(fields) or not excluded <= required:
        raise ValueError("missing or ambiguous digit validation")
    return retained, removed


def _form(minimum, operands, remaining):
    operand = {"enum": operands}
    comparison = {"left": operand, "operator": {"enum": ["==", "!=", "<", "<=", ">", ">="]}, "right": operand}
    fields = {
        "outcome": {"enum": ["construct"]},
        "field_count": {"type": "integer", "enum": list(range(minimum, formal.MAX_PARTS + 1))},
        "comparisons": {
            "type": "array", "minItems": 0, "maxItems": remaining,
            "items": {"type": "object", "properties": comparison, "required": list(comparison), "additionalProperties": False},
        },
    }
    return {"type": "object", "properties": fields, "required": ["outcome", "field_count"], "additionalProperties": False}


def offer(current, selected):
    """Recognize exactly the construction for which prior digit bounds can be retained."""
    if not isinstance(current, dict) or current.get("returns") != "int" or not isinstance(selected, dict):
        return None
    inputs = current.get("inputs")
    if not isinstance(inputs, dict) or not all(isinstance(name, str) and module_layout._name(name) for name in inputs):
        return None
    if not local_calls.matches(selected, project_formula.form(current)):
        return None
    result = selected["result"]
    try:
        fields, operands = _result_terms(result, inputs)
        retained, removed = _digit_guards(selected["refuse_when"], inputs, fields)
    except ValueError:
        return None
    remaining = project_formula.MAX_GUARDS - 1 - len(retained)
    if remaining < 0:
        return None
    receiver, delimiter, _ = next(iter(fields))
    minimum = max(index for _, _, index in fields) + 1
    guidance = {
        "semantics": "Choose the exact field count. First refuse a different count, then apply the retained digit checks in order. "
                     "The listed positive checks contradict the retained checks and are removed. Each optional comparison "
                     "also refuses when true. The successful result is fixed.",
        "retained_digit_guards": retained, "removed_positive_guards": removed, "numeric_operands": operands,
    }
    return {"form": _form(minimum, operands, remaining), "guidance": guidance,
            "receiver": receiver, "delimiter": delimiter, "result": result}


def lower(proposal, choice):
    """Render only a choice admitted by this offer's construct arm."""
    if not local_calls.matches(choice, proposal["form"]):
        raise ValueError("project:invalid_guard_construction")
    count = choice["field_count"]
    arity = f"split_count({proposal['receiver']}, {proposal['delimiter']!r}, {count}) != {count}"
    guards = [arity, *proposal["guidance"]["retained_digit_guards"]]
    guards.extend(f"{item['left']} {item['operator']} {item['right']}" for item in choice.get("comparisons", []))
    return {"outcome": "express", "refuse_when": guards, "result": proposal["result"]}
