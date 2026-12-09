"""The reader's operators (docs/BUILD_SPEC.md, 2C unit 11, L4 of the deterministic reader): one pure function per operator label, each
yielding a term of the intent language (terms.py), or a refusal name. There is no predicate layer of its own: terms.py is the
predicate language (docs/INTENT_LANGUAGE.md).

Frozen interface (2C unit 11, pure):
    OPERATIONS: dict label -> Callable[(operands, sign, signs), Term | str]. Keys COMPARE, BETWEEN, SIGN, RETURN, RAISE, AND, OR; each
        key is one of gse_code_lexicon.LABELS. IMPLIES and OTHERWISE have none: they are structure (units 10 and 13).
    evaluate(tree, frame) -> Term | str: a parse tree (gse_code_parse) to a term, or a refusal name; never a guess. An Unread gives its
        why. A label outside OPERATIONS is a ValueError.

2R unit 7 (docs/BUILD_SPEC.md, Phase 2R): OPERATIONS gains ADD, SUB, MUL, DIV (`add`, `sub`, `mul`, `truediv`), ROUND_DOWN (`floordiv` of a
    truediv term, else `rounding_unread`) and INT_PART (`trunc` of a truediv term, else `rounding_unread`). An operand that is itself an Op is
    evaluated first, so a refusal of it is the refusal of the whole.

Decisions made in the build (the lead, 2026-12-06, recorded in BUILD_SPEC unit 11):
    - RETURN and RAISE take the frame's result role as their first operand: evaluate passes terms.Role(result_role, sort) and the
      outcome's value. A frame with no result role is `no_outcome` before OPERATIONS runs.
    - BETWEEN with sign -1 is the complement of the range: each end's comparison is negated (ge becomes lt, le becomes gt; gt becomes
      le, lt becomes ge), joined by or.
    - A decimal literal is Lit(float(its source text)).
    - A comparison whose sign set is not one of the six named sets is refused `unparsed`.
    - The complement rule (sign -1 takes ALL minus signs) applies to SIGN as well, since SIGN is COMPARE against 0.
"""

from __future__ import annotations

import math
import operator
from collections.abc import Callable
from typing import Any

from uroboros import terms, values
from uroboros.gse_code_parse import Atom, Op, Unread
from uroboros.gse_code_tokens import Frame

ALL_SIGNS = frozenset({-1, 0, 1})
COMPARISON_OF_SET: dict[frozenset, str] = {
    frozenset({-1}): "lt",
    frozenset({-1, 0}): "le",
    frozenset({0}): "eq",
    frozenset({-1, 1}): "ne",
    frozenset({0, 1}): "ge",
    frozenset({1}): "gt",
}
NEGATED: dict[str, str] = {"ge": "lt", "le": "gt", "gt": "le", "lt": "ge"}
PYTHON_OF: dict[str, Callable[[Any, Any], bool]] = {
    "lt": operator.lt, "le": operator.le, "gt": operator.gt, "ge": operator.ge, "eq": operator.eq, "ne": operator.ne,
}
COMPARISONS = tuple(PYTHON_OF)

def build_return(result: terms.Term, value: terms.Term) -> terms.Term:
    return terms.Op("eq", (result, value))


def build_raise(result: terms.Term, exception: str) -> terms.Term:
    return terms.Op("eq", (result, terms.Lit(values.Raised(exception))))


def build_compare(subject: terms.Term, bound: terms.Term, name: str) -> terms.Term:
    if name not in COMPARISONS:
        raise ValueError(f"not a comparison: {name!r}")
    return terms.Op(name, (subject, bound))


Operation = Callable[[tuple, int, frozenset | None], "terms.Term | str"]


def _compare(subject: terms.Term, bound: terms.Term, sign: int, signs: frozenset | None) -> terms.Term | str:
    """The comparison of the subject with the bound, by the sign set (complemented when the sign is -1)."""
    if signs is None:
        return "unparsed"
    truth = signs if sign == 1 else ALL_SIGNS - signs
    if truth in (frozenset(), ALL_SIGNS):
        return "empty_condition" if sign == -1 else "unparsed"
    name = COMPARISON_OF_SET.get(truth)
    if name is None:
        return "unparsed"
    return build_compare(subject, bound, name)


def _compare_op(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
    subject, bound = operands
    return _compare(subject, bound, sign, signs)


def _sign_op(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
    (subject,) = operands
    return _compare(subject, terms.Lit(0), sign, signs)


def _between_op(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
    if signs is None:
        return "range_unspecified"
    subject, low, high = operands
    low_name = "ge" if 0 in signs else "gt"
    high_name = "le" if 0 in signs else "lt"
    if sign == 1:
        return _conjunction((terms.Op(low_name, (subject, low)), terms.Op(high_name, (subject, high))))
    return terms.Op(
        "or", (terms.Op(NEGATED[low_name], (subject, low)), terms.Op(NEGATED[high_name], (subject, high))),
    )


def _outcome_op(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
    result, value = operands
    return build_return(result, value)


def _arithmetic_op(name: str) -> Operation:
    def operation(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
        left, right = operands
        return terms.Op(name, (left, right))

    return operation


def _rounding_of_division(name: str) -> Operation:
    """ROUND_DOWN and INT_PART: the division's own term, rounded; over anything but a division, `rounding_unread`."""
    def operation(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
        (inner,) = operands
        if not (isinstance(inner, terms.Op) and inner.name == "truediv"):
            return "rounding_unread"
        if name == "floordiv":
            return terms.Op("floordiv", inner.args)
        return terms.Op("trunc", (inner,))

    return operation


def _and_op(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
    return _conjunction(operands)


def _or_op(operands: tuple, sign: int, signs: frozenset | None) -> terms.Term | str:
    return terms.Op("or", operands)


def _conjunction(arms: tuple) -> terms.Term | str:
    """The and of the arms, or empty_condition when the arms are comparisons of one int role with numbers that nothing satisfies."""
    if _nothing_satisfies(arms):
        return "empty_condition"
    return terms.Op("and", arms)


def _flatten(term: terms.Term):
    if isinstance(term, terms.Op) and term.name == "and":
        for arm in term.args:
            yield from _flatten(arm)
    else:
        yield term


def _nothing_satisfies(arms: tuple) -> bool:
    """Decided over the integers: every leaf compares one int role with an int or float literal, and no integer satisfies them all.
    The candidates are each literal's floor plus -1, 0, 1 and 2, which cover every region the literals cut the integers into."""
    leaves = [leaf for arm in arms for leaf in _flatten(arm)]
    comparisons = [_numeric_comparison(leaf) for leaf in leaves]
    if any(c is None for c in comparisons):
        return False
    decided = [c for c in comparisons if c is not None]
    if len({role for _, role, _ in decided}) != 1:
        return False
    points = {math.floor(number) + d for _, _, number in decided for d in (-1, 0, 1, 2)}
    return not any(all(PYTHON_OF[name](point, number) for name, _, number in decided) for point in points)


def _numeric_comparison(leaf: terms.Term) -> tuple[str, str, int | float] | None:
    """(comparison name, role name, number) when the leaf compares an int role with a number, else None."""
    if not isinstance(leaf, terms.Op) or leaf.name not in PYTHON_OF or len(leaf.args) != 2:
        return None
    subject, bound = leaf.args
    if not (isinstance(subject, terms.Role) and subject.sort == "int"):
        return None
    if not isinstance(bound, terms.Lit):
        return None
    number = bound.value
    if isinstance(number, bool) or not isinstance(number, (int, float)):
        return None
    return leaf.name, subject.name, number


OPERATIONS: dict[str, Operation] = {
    "COMPARE": _compare_op,
    "BETWEEN": _between_op,
    "SIGN": _sign_op,
    "RETURN": _outcome_op,
    "RAISE": _outcome_op,
    "AND": _and_op,
    "OR": _or_op,
    "ADD": _arithmetic_op("add"),
    "SUB": _arithmetic_op("sub"),
    "MUL": _arithmetic_op("mul"),
    "DIV": _arithmetic_op("truediv"),
    "ROUND_DOWN": _rounding_of_division("floordiv"),
    "INT_PART": _rounding_of_division("trunc"),
}


def evaluate(tree: Op | Unread, frame: Frame) -> terms.Term | str:
    """A parse tree to a term of the intent language, or the refusal name it stops at."""
    if isinstance(tree, Unread):
        return tree.why
    if tree.label not in OPERATIONS:
        raise ValueError(f"no operation for label {tree.label}")
    if tree.label in ("RETURN", "RAISE"):
        if not frame.result_role:
            return "no_outcome"
        sort = dict(frame.roles)[frame.result_role]
        value = _term(tree.operands[0], frame)
        if isinstance(value, str):
            return value
        operands: tuple = (terms.Role(frame.result_role, sort), value)
    elif tree.label in ("AND", "OR"):
        arms = [evaluate(arm, frame) for arm in tree.operands]
        refusal = next((arm for arm in arms if isinstance(arm, str)), None)
        if refusal is not None:
            return refusal
        operands = tuple(arms)
    else:
        found = [_term(node, frame) for node in tree.operands]
        refusal = next((item for item in found if isinstance(item, str)), None)
        if refusal is not None:
            return refusal
        operands = tuple(found)
    return OPERATIONS[tree.label](operands, tree.sign, tree.signs)


def _term(node: Atom | Op | Unread, frame: Frame) -> terms.Term | str:
    if isinstance(node, Op):
        return evaluate(node, frame)
    if isinstance(node, Unread):
        return node.why
    atom = node
    token = atom.token
    if token.kind == "INPUT":
        name = str(token.value)
        return terms.Role(name, dict(frame.roles)[name])
    if token.kind == "EXCEPTION":
        return terms.Lit(values.Raised(str(token.value)))
    if token.kind == "NUMBER" and not isinstance(token.value, int):
        return terms.Lit(float(token.text))
    return terms.Lit(token.value)
