"""Read explicit typed notation into GSE claims with source spans.

The register accepts a return expression with an optional preceding ValueError
guard. Parsing uses Python's syntax for names, literals, comparisons and
boolean composition. Intrinsic calls are symbolic names interpreted here, with
literal bounds and typed operands. No source runs during reading.
"""

from __future__ import annotations

import ast
from typing import cast

from .claims import Claim
from .parse import Unread
from .predicates import (
    OPERAND_FIELDS,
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
    Var,
)

RETURN = "Return typed result: "
REFUSE = "Refuse with ValueError when: "
DOMAIN = "Input domain: "
TOTAL = "All declared inputs are admitted."
MAX_PARTS = 16
MAX_DIGITS = 128
MAX_DELIMITER = 8
_MAX_PROSE = 4096
_MAX_NODES = 192
_OPERATORS: dict[type[ast.operator], str] = {ast.Add: "+", ast.Mult: "*", ast.Sub: "-"}
_SIGNS: dict[type[ast.cmpop], set[int]] = {
    ast.Eq: {0}, ast.NotEq: {-1, 1}, ast.Lt: {-1}, ast.LtE: {-1, 0}, ast.Gt: {1}, ast.GtE: {0, 1},
}


class _Unsupported(ValueError):
    pass


def _literal[Value](node: ast.AST, kind: type[Value]) -> Value:
    if not isinstance(node, ast.Constant) or type(node.value) is not kind:
        raise _Unsupported("typed_literal")
    return cast(Value, node.value)


def _size(node: ast.AST, low: int, high: int) -> int:
    value = _literal(node, int)
    if not low <= value <= high:
        raise _Unsupported("typed_bound")
    return value


def _delimiter(node: ast.AST) -> Literal:
    value = _literal(node, str)
    if not 1 <= len(value) <= MAX_DELIMITER:
        raise _Unsupported("typed_delimiter")
    return Literal(value, "str")


def _call(node: ast.Call, inputs: dict):
    if not isinstance(node.func, ast.Name) or node.keywords or not node.args:
        raise _Unsupported("typed_call")
    name = node.func.id
    arg, kind = _term(node.args[0], inputs)
    rest = node.args[1:]
    if name == "size" and not rest and kind in ("str", "list", "tuple", "dict"):
        return Apply("len", (arg,)), "int"
    if kind != "str":
        raise _Unsupported("typed_operand")
    if name == "integer" and not rest:
        return Apply("@integer", (arg,)), "int"
    if name == "ascii_decimal" and len(rest) == 1:
        return Apply("@ascii_decimal", (arg, Literal(_size(rest[0], 1, MAX_DIGITS), "int"))), "bool"
    if name == "split_count" and len(rest) == 2:
        return Apply("@split_count", (arg, _delimiter(rest[0]), Literal(_size(rest[1], 1, MAX_PARTS), "int"))), "int"
    if name == "component" and len(rest) == 2:
        return Apply("@component", (arg, _delimiter(rest[0]), Literal(_size(rest[1], 0, MAX_PARTS - 1), "int"))), "str"
    raise _Unsupported("typed_call")


def _term(node: ast.AST, inputs: dict):
    if isinstance(node, ast.Name) and node.id in inputs:
        return Var(node.id, inputs[node.id]), inputs[node.id]
    if isinstance(node, ast.Constant):
        return Literal(_size(node, 0, 2**31 - 1), "int"), "int"
    if isinstance(node, ast.IfExp):
        yes, yes_kind = _term(node.body, inputs)
        no, no_kind = _term(node.orelse, inputs)
        if yes_kind != no_kind:
            raise _Unsupported("typed_operand")
        return Conditional(_condition(node.test, inputs), yes, no), yes_kind
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
        value = _size(node.operand, 0, 2**31)
        return Literal(-value, "int"), "int"
    if isinstance(node, ast.BinOp) and type(node.op) in _OPERATORS:
        left, left_kind = _term(node.left, inputs)
        right, right_kind = _term(node.right, inputs)
        if left_kind == right_kind == "int":
            return Arithmetic(_OPERATORS[type(node.op)], (left, right)), "int"
        raise _Unsupported("typed_operand")
    if isinstance(node, ast.Call):
        return _call(node, inputs)
    raise _Unsupported("typed_term")


def _condition(node: ast.AST, inputs: dict):
    if isinstance(node, ast.Constant) and type(node.value) is bool:
        return Literal(node.value, "bool")
    if isinstance(node, ast.BoolOp):
        terms = tuple(_condition(value, inputs) for value in node.values)
        return Conjunction(terms) if isinstance(node.op, ast.And) else Disjunction(terms)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        return Negation(_condition(node.operand, inputs))
    if isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in _SIGNS:
        left, left_kind = _term(node.left, inputs)
        right, right_kind = _term(node.comparators[0], inputs)
        if left_kind == right_kind == "int":
            return Comparison(left, right, frozenset(_SIGNS[type(node.ops[0])]))
        raise _Unsupported("typed_operand")
    term, kind = _term(node, inputs)
    if kind == "bool":
        return term
    raise _Unsupported("typed_condition")


def _parse(text: str) -> ast.AST:
    try:
        tree = ast.parse(text, mode="eval")
    except (SyntaxError, RecursionError) as exc:
        raise _Unsupported("typed_syntax") from exc
    if sum(1 for _ in ast.walk(tree)) > _MAX_NODES:
        raise _Unsupported("typed_size")
    return tree.body


def _claim(line: str, offset: int, inputs: dict) -> Claim:
    span = (offset, offset + len(line))
    try:
        if line == TOTAL:
            return Claim(Literal(True, "bool"), "domain", span, {"register": "typed-result/1"})
        if line.startswith(DOMAIN):
            return Claim(_condition(_parse(line.removeprefix(DOMAIN)), inputs), "domain", span, {"register": "typed-result/1"})
        if line.startswith(REFUSE):
            condition = _condition(_parse(line.removeprefix(REFUSE)), inputs)
            predicate = Conditional(Conjunction((condition,)), Refusal(Literal("ValueError", "exception")))
            return Claim(predicate, "rule", span, {"register": "typed-result/1"})
        term, kind = _term(_parse(line.removeprefix(RETURN)), inputs)
        if kind not in ("int", "str"):
            raise _Unsupported("typed_result")
        return Claim(Outcome(term), "obligation", span, {"register": "typed-result/1"})
    except _Unsupported as exc:
        return Claim(Unread(span, str(exc)), "unresolved", span)


def _assume(predicate: object, truth: bool) -> list:
    """Facts that follow syntactically from a known branch of a short-circuit test."""
    if isinstance(predicate, Negation):
        return _assume(predicate.part, not truth)
    if (truth and isinstance(predicate, Conjunction)) or (not truth and isinstance(predicate, Disjunction)):
        return [fact for part in predicate.parts for fact in _assume(part, truth)]
    return [(predicate, truth)]


def _has_component(subject: object, delimiter: Literal, index: Literal, facts: list) -> bool:
    for predicate, truth in facts:
        if not isinstance(predicate, Comparison):
            continue
        if predicate.signs != ({0} if truth else {-1, 1}):
            continue
        for measure, value in ((predicate.lhs, predicate.rhs), (predicate.rhs, predicate.lhs)):
            if not isinstance(measure, Apply) or measure.callee != "@split_count" or not isinstance(value, Literal):
                continue
            receiver, separator, limit = measure.args
            at, expected = index.value, value.value
            if receiver == subject and separator == delimiter and value == limit and type(at) is int and type(expected) is int and at < expected:
                return True
    return False


def _warrant(predicate: object, facts: list, shadowed: set[str]) -> None:
    """Check partial string operations where they execute, without observing a candidate."""
    if isinstance(predicate, Conjunction | Disjunction):
        pending = list(facts)
        for part in predicate.parts:
            _warrant(part, pending, shadowed)
            pending.extend(_assume(part, isinstance(predicate, Conjunction)))
        return
    if isinstance(predicate, Conditional) and predicate.alternative is not None:
        _warrant(predicate.condition, facts, shadowed)
        _warrant(predicate.consequent, [*facts, *_assume(predicate.condition, True)], shadowed)
        _warrant(predicate.alternative, [*facts, *_assume(predicate.condition, False)], shadowed)
        return
    if isinstance(predicate, Apply):
        if predicate.callee in ("len", "@split_count", "@ascii_decimal") and "len" in shadowed:
            raise _Unsupported("typed_shadowed_length")
        if predicate.callee == "@integer":
            if "int" in shadowed:
                raise _Unsupported("typed_shadowed_integer")
            if not any(truth and isinstance(fact, Apply) and fact.callee == "@ascii_decimal" and fact.args[0] == predicate.args[0] for fact, truth in facts):
                raise _Unsupported("typed_unchecked_integer")
        if predicate.callee == "@component" and not _has_component(*predicate.args, facts):
            raise _Unsupported("typed_unchecked_component")
    for field in OPERAND_FIELDS.get(type(predicate).__name__, ()):
        children = getattr(predicate, field)
        for child in children if isinstance(children, tuple) else (children,):
            _warrant(child, facts, shadowed)


def _checked(claims: list[Claim], shadowed: set[str]) -> list[Claim]:
    facts: list = []
    output = []
    for claim in claims:
        predicate = claim.predicate
        try:
            if claim.commitment == "domain":
                _warrant(predicate, [], shadowed)
                facts.extend(_assume(predicate, True))
            elif isinstance(predicate, Conditional) and isinstance(predicate.condition, Conjunction):
                _warrant(predicate.condition, facts, shadowed)
                facts.extend(_assume(predicate.condition.parts[0], False))
            elif isinstance(predicate, Outcome):
                _warrant(predicate, facts, shadowed)
        except _Unsupported as exc:
            claim = Claim(Unread(claim.span, str(exc)), "unresolved", claim.span)
        output.append(claim)
    return output


def read(prose: str, inputs: dict, functions: list[str]) -> list[Claim] | None:
    """Read this explicitly marked register, or defer entirely to ordinary prose."""
    markers = (DOMAIN, REFUSE, RETURN, TOTAL)
    if not prose.startswith(markers):
        return None
    lines = prose.split("\n") if len(prose) <= _MAX_PROSE else []
    shadowed = set(inputs) | set(functions)
    if (0 < len(lines) <= MAX_PARTS and all(line.startswith(markers) for line in lines)
            and lines[-1].startswith(RETURN) and sum(line.startswith(RETURN) for line in lines) == 1):
        claims, offset = [], 0
        for line in lines:
            claims.append(_claim(line, offset, inputs))
            offset += len(line) + 1
        return _checked(claims, shadowed)
    span = (0, len(prose))
    return [Claim(Unread(span, "typed_layout"), "unresolved", span)]
