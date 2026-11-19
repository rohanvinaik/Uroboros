"""Form finite result expressions for full and scoped project proposals.

A full draft supplies positional operands while declaring its own helper
signatures. A scoped repair supplies named operands from its fixed declaration
frame. Both lower through ``steps`` into the same project behavior compiler.
"""

from __future__ import annotations


def _object(kind: str, **fields: dict) -> dict:
    props = {"kind": {"enum": [kind]}, **fields}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _choice(alternatives: list[dict]) -> dict:
    return alternatives[0] if len(alternatives) == 1 else {"anyOf": alternatives}


def _leaves(parameter: dict | None, integer: bool, length: dict | None) -> list[dict]:
    values = [_object("parameter", name=parameter)] if parameter else []
    if integer:
        values.append(_object("integer", value={"type": "integer", "minimum": -(2**31), "maximum": 2**31 - 1}))
    if length:
        values.append(_object("length", parameter=length))
    return values


def _values(expected: str, inputs: dict, *, length: bool = True) -> list[dict]:
    names = [name for name, kind in inputs.items() if kind == expected or expected == "any"]
    integers = expected in ("int", "any")
    collections = [name for name, kind in inputs.items() if kind in ("str", "list", "tuple", "dict")]
    return _leaves({"enum": names} if names else None, integers,
                   {"enum": collections} if length and integers and collections else None)


def draft_form(name: dict) -> dict:
    """Full drafts introduce names in the same reply. Require operands on the wire."""
    leaves = _leaves(name, True, None)
    scalar = _choice([*leaves, _object("length", parameter=name)])
    call = _object("call", name=name, arguments={"type": "array", "minItems": 1, "maxItems": 8, "items": _choice(leaves)})
    return _object("tree", root=_choice([call, scalar, _object("multiply", left=scalar, right=scalar),
                                         _object("subtract", left=scalar, right=scalar)]))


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
        arguments = expression["arguments"]
        if isinstance(arguments, dict):
            arguments = [arguments[param] for param in functions[name]["inputs"]]
        operands = [step for argument in arguments for step in steps(argument, functions)]
        return [*operands, {"kind": "call", "name": name}]
    return [*steps(expression["left"], functions), *steps(expression["right"], functions), {"kind": kind}]
