"""Form a finite result expression for scoped project behavior revision.

Operands are required object fields. Typed names, helper arguments and the
result type come from the declaration frame. ``steps`` lowers the admitted form
to the existing project behavior compiler, which checks GSE and scope again.
"""

from __future__ import annotations


def _object(kind: str, **fields: dict) -> dict:
    props = {"kind": {"enum": [kind]}, **fields}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _choice(alternatives: list[dict]) -> dict:
    return alternatives[0] if len(alternatives) == 1 else {"anyOf": alternatives}


def _values(expected: str, inputs: dict, *, length: bool = True) -> list[dict]:
    names = [name for name, kind in inputs.items() if kind == expected or expected == "any"]
    values = [_object("parameter", name={"enum": names})] if names else []
    if expected in ("int", "any"):
        values.append(_object("integer", value={"type": "integer", "minimum": -(2**31), "maximum": 2**31 - 1}))
        collections = [name for name, kind in inputs.items() if kind in ("str", "list", "tuple", "dict")]
        if collections and length:
            values.append(_object("length", parameter={"enum": collections}))
    return values


def form(current: dict, functions: dict) -> dict | None:
    """Bound the tree to one arithmetic branch over leaves or definite calls."""
    result = current.get("returns")
    if result not in ("int", "str"):
        return None
    inputs = current["inputs"]
    values = _values(result, inputs)
    base = _choice(list(values)) if values else None
    arithmetic = list(values)
    for name, function in functions.items():
        if name == current["name"] or function.get("returns") != result:
            continue
        operands = {param: _values(kind, inputs, length=False) for param, kind in function["inputs"].items()}
        if not all(operands.values()):
            continue
        fields = {param: _choice(nodes) for param, nodes in operands.items()}
        arguments = {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}
        call = _object("call", name={"enum": [name]}, arguments=arguments)
        values.append(call)
        if len(operands) <= 6:
            arithmetic.append(call)
    if not values:
        return None
    if result == "int":
        atoms = _choice(arithmetic)
        values.append(_object("multiply", left=atoms, right=atoms))
        if base is not None:
            values.append(_object("subtract", left=base, right=base))
    return _object("tree", root=_choice(values))


def steps(expression: dict, functions: dict) -> list[dict]:
    """Lower a schema-admitted expression in declared argument order."""
    kind = expression["kind"]
    if kind in ("parameter", "integer"):
        return [expression]
    if kind == "length":
        return [{"kind": "parameter", "name": expression["parameter"]}, {"kind": "length"}]
    if kind == "call":
        name = expression["name"]
        arguments = [step for param in functions[name]["inputs"] for step in steps(expression["arguments"][param], functions)]
        return [*arguments, {"kind": "call", "name": name}]
    return [*steps(expression["left"], functions), *steps(expression["right"], functions), {"kind": kind}]
