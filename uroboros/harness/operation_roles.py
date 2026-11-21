"""Read operand roles from checked premises without selecting a Python realization."""

import ast


def _comparison(source: str | None, forward: type, reverse: type) -> tuple[ast.expr, ast.expr] | None:
    if source is None:
        return None
    try:
        expression = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return None
    match expression:
        case ast.Compare(left=left, ops=[op], comparators=[right]):
            if type(op) is forward:
                return left, right
            if type(op) is reverse:
                return right, left
    return None


def _integer(node: ast.expr, value: int) -> bool:
    return isinstance(node, ast.Constant) and type(node.value) is int and node.value == value


def _domain_quantity(compiled: dict) -> str | None:
    comparison = _comparison(compiled["domain"], ast.GtE, ast.LtE)
    if comparison is None:
        return None
    quantity, zero = comparison
    if isinstance(quantity, ast.Name) and quantity.id != "result" and compiled["inputs"] == {quantity.id: "int"} and _integer(zero, 0):
        return quantity.id
    return None


def _capacity(relation: dict, quantity: str, *, minimal: bool) -> int | None:
    forward, reverse = (ast.Lt, ast.Gt) if minimal else (ast.GtE, ast.LtE)
    comparison = _comparison(relation["holds"], forward, reverse)
    if comparison is None:
        return None
    product, bound = comparison
    if not isinstance(bound, ast.Name) or bound.id != quantity:
        return None
    match product:
        case ast.BinOp(left=left, op=ast.Mult(), right=right):
            literal, count = (left, right) if isinstance(left, ast.Constant) else (right, left)
        case _:
            return None
    if not isinstance(literal, ast.Constant) or type(literal.value) is not int or literal.value <= 0:
        return None
    if minimal:
        match count:
            case ast.BinOp(left=ast.Name(id="result"), op=ast.Sub(), right=one) if _integer(one, 1):
                return literal.value
        return None
    return literal.value if isinstance(count, ast.Name) and count.id == "result" else None


def least_sufficient_count(compiled: dict) -> dict | None:
    """Recognize three exact unguarded obligations for one declared nonnegative integer input."""
    relations = compiled["relations"]
    if len(relations) != 3 or compiled["rules"] or compiled["results"] or compiled["unexpressed"]:
        return None
    if any(row["when"] or row["effect"] or row["defines"] is not None or row["refusal"] is not None for row in relations):
        return None
    quantity = _domain_quantity(compiled)
    if quantity is None:
        return None
    covers = [(row["id"], value) for row in relations if (value := _capacity(row, quantity, minimal=False)) is not None]
    minima = [(row["id"], value) for row in relations if (value := _capacity(row, quantity, minimal=True)) is not None]
    types = [row["id"] for row in relations if row.get("result_type") == "int"]
    if len(covers) != 1 or len(minima) != 1 or len(types) != 1 or covers[0][1] != minima[0][1]:
        return None
    cover, capacity = covers[0]
    return {
        "operation": "least_sufficient_count",
        "quantity": quantity,
        "capacity_per_unit": capacity,
        "relations": [cover, minima[0][0], types[0]],
    }
