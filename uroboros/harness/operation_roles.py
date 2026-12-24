"""Read operand roles from checked premises without selecting a Python realization."""

import ast
import keyword

from uroboros.harness import decisions

_RESERVED_NAMES = frozenset({"after", "all", "bool", "int", "isinstance", "len", "raised", "result", "sum", "type"})


def _expression(source: str | None) -> ast.expr | None:
    if source is None:
        return None
    try:
        return ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return None


def _comparison(source: str | None, forward: type, reverse: type) -> tuple[ast.expr, ast.expr] | None:
    match _expression(source):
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


def _same_expression(expression: ast.expr | None, expected: str) -> bool:
    return expression is not None and ast.dump(expression) == ast.dump(ast.parse(expected, mode="eval").body)


def _binder(expression: ast.expr) -> str | None:
    generators = [node for node in ast.walk(expression) if isinstance(node, ast.GeneratorExp)]
    if len(generators) == 1 and len(generators[0].generators) == 1:
        target = generators[0].generators[0].target
        if isinstance(target, ast.Name):
            return target.id
    return None


def _median_collection(compiled: dict) -> str | None:
    if len(compiled["inputs"]) != 1:
        return None
    (name, kind), = compiled["inputs"].items()
    if kind != "list" or name in _RESERVED_NAMES:
        return None
    domain = _expression(compiled["domain"])
    item = _binder(domain) if domain is not None else None
    if item in (None, "isinstance", "int", "bool"):
        return None
    expected = f"all(isinstance({item}, int) and not isinstance({item}, bool) for {item} in {name})"
    return name if _same_expression(domain, expected) else None


def _median_relation_role(row: dict, name: str) -> str | None:
    expression = _expression(row["holds"])
    if row["effect"]:
        return "unchanged" if _same_expression(expression, f"after.{name} == {name}") else None
    refusal = row["refusal"]
    if refusal is not None:
        empty = _same_expression(_expression(refusal["cond"]), f"len({name}) == 0")
        return "empty" if refusal["exception"] == "ValueError" and empty else None
    if row.get("result_type") == "int":
        return "type"
    item = _binder(expression) if expression is not None else None
    if item in (None, "result"):
        return None
    rank = f"(len({name}) - 1) // 2"
    guard = "raised is not None or"
    if _same_expression(expression, f"{guard} sum({item} < result for {item} in {name}) <= {rank}"):
        return "less"
    if _same_expression(expression, f"{guard} sum({item} <= result for {item} in {name}) > {rank}"):
        return "less_equal"
    return None


def lower_median(compiled: dict) -> dict | None:
    """Recognize the lower-middle rank contract for one list of integers."""
    relations = compiled["relations"]
    if len(relations) != 5 or compiled["rules"] or compiled["results"] or compiled["unexpressed"]:
        return None
    if any(row["when"] or row["defines"] is not None for row in relations):
        return None
    name = _median_collection(compiled)
    if name is None:
        return None
    roles = {_median_relation_role(row, name): row["id"] for row in relations}
    ordered = ("less", "less_equal", "type", "empty", "unchanged")
    if set(roles) != set(ordered):
        return None
    return {
        "operation": "lower_median",
        "collection": name,
        "rank": "lower_middle",
        "duplicates": "count_each",
        "relations": [roles[role] for role in ordered],
    }


def _frame_name(name: object) -> bool:
    return (
        isinstance(name, str)
        and name.isascii()
        and name.isidentifier()
        and not keyword.iskeyword(name)
        and not decisions.is_dunder(name)
        and name not in decisions.FORBIDDEN_NAMES
        and name not in _RESERVED_NAMES
    )


def _count_premises(name: str, capacity: int) -> tuple[str, dict[str, str]]:
    try:
        literal = str(capacity)
    except ValueError:
        literal = hex(capacity)
    return f"{name} >= 0", {
        "cover": f"{literal} * result >= {name}",
        "minimal": f"{literal} * (result - 1) < {name}",
        "whole": "type(result) is int",
    }


def _median_premises(name: str) -> tuple[str, dict[str, str]]:
    item = "member" if name != "member" else "item"
    rank = f"(len({name}) - 1) // 2"
    return f"all(isinstance({item}, int) and not isinstance({item}, bool) for {item} in {name})", {
        "below": f"raised is not None or sum({item} < result for {item} in {name}) <= {rank}",
        "at_or_below": f"raised is not None or sum({item} <= result for {item} in {name}) > {rank}",
        "kind": "type(result) is int",
        "empty": f"(raised == 'ValueError') == (len({name}) == 0)",
        "state": f"after.{name} == {name}",
    }


def _quoted(clause: object, source: str) -> bool:
    if not isinstance(clause, str):
        return False
    phrase = " ".join(clause.split())
    if not phrase:
        return False
    start = source.find(phrase)
    while start >= 0:
        end = start + len(phrase)
        if (not start or not (source[start - 1].isalnum() and phrase[0].isalnum())) and (
            end == len(source) or not (phrase[-1].isalnum() and source[end].isalnum())
        ):
            return True
        start = source.find(phrase, start + 1)
    return False


def lower_from_frame(function: object) -> dict | str:
    """Lower an explicit operation proposal to unconfirmed premises with quoted source clauses."""
    if not isinstance(function, dict):
        return "authoring:operation:shape"
    if "operation" not in function:
        return "authoring:operation:missing"
    operation = function["operation"]
    if not isinstance(operation, dict):
        return "authoring:operation:shape"
    match operation.get("kind"):
        case "least_sufficient_count":
            role, input_kind, fields = "quantity", "int", {"capacity_per_unit"}
        case "lower_median":
            role, input_kind, fields = "collection", "list", set()
        case _:
            return "authoring:operation:kind"
    if set(operation) != {"kind", "clauses", role} | fields:
        return "authoring:operation:shape"
    name = operation[role]
    if not _frame_name(function.get("name")) or not _frame_name(name) or function.get("inputs") != {name: input_kind}:
        return "authoring:operation:role"
    if role == "collection" and (name.startswith("_") or "ValueError" in (name, function["name"])):
        return "authoring:operation:role"
    if function.get("returns", "int") != "int":
        return "authoring:operation:returns"
    if role == "quantity":
        capacity = operation["capacity_per_unit"]
        if type(capacity) is not int or capacity <= 0:
            return "authoring:operation:capacity"
        domain, obligations = _count_premises(name, capacity)
    else:
        domain, obligations = _median_premises(name)
    clauses = operation["clauses"]
    prose = function.get("prose")
    if not isinstance(clauses, dict) or set(clauses) != set(obligations) or not isinstance(prose, str):
        return "authoring:operation:clauses"
    source = " ".join(prose.split())
    if not all(_quoted(clause, source) for clause in clauses.values()):
        return "authoring:operation:clauses"
    return {
        "domain": domain,
        "premises": {
            "status": "proposed",
            "inputs": {name: input_kind},
            "relations": [
                {"id": key, "when": [], "holds": holds, "clause": clauses[key]}
                for key, holds in obligations.items()
            ],
        },
    }
