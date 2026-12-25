"""The comparison element — the one home for the sign/operator table (SIGNS, NEGATED, op_for, signs_for,
negated_op) and the comparison read-builders (_compare, _sign, _between, with the helper _numeric and the
constant INCLUDED), which turn a parsed Op into a Comparison/Interval predicate. The other forms of this
knowledge elsewhere in the base (ast-keyed, schema-enum, basis-decomposition, and the evaluator callables)
are brought to derive from here in later tasks."""
from __future__ import annotations

from uroboros.semantics.base import SUBJECT
from uroboros.semantics.predicates import Comparison, Interval, Negation, Literal, complement

SIGNS = {"<": frozenset({-1}), "<=": frozenset({-1, 0}), ">": frozenset({1}),
         ">=": frozenset({0, 1}), "==": frozenset({0}), "!=": frozenset({-1, 1})}
NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_OP = {signs: op for op, signs in SIGNS.items()}   # signs -> op, the inverse (the comprehension claims._OP used)
def op_for(signs):  return _OP[signs]       # KeyError on an unmapped sign-set, as the base's _OP[signs]
def signs_for(op):  return SIGNS[op]        # KeyError on an unknown op, as the base's _SIGNS[op]
def negated_op(op): return NEGATED[op]      # KeyError on an unknown op, as the base's _NEGATED[op]


INCLUDED = frozenset({0})  # the sign set that includes an end: SAME joins it


def _numeric(term: object) -> bool:
    return isinstance(term, Literal) and term.type in ("int", "float")


def _compare(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A comparison of the subject with the one operand, holding at ``signs`` (or their complement under NOT)."""
    if signs is None or len(operands) != 1 or isinstance(operands[0], str):
        return "unread"
    return Comparison(SUBJECT, operands[0], signs if sign > 0 else complement(signs))


def _sign(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A sign word: a comparison of the subject with zero."""
    return _compare((Literal(0, "int"),), sign, signs)


def _between(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A range ``[low, high]`` over ordered numbers whose words state both ends included; under NOT, its negation."""
    if len(operands) != 2:
        return "unread"
    if signs != INCLUDED:
        return "range_unspecified"
    low, high = operands
    if not (_numeric(low) and _numeric(high)):
        return "range_not_numeric"
    if low.value > high.value:
        return "empty_range"
    interval = Interval(SUBJECT, Comparison(SUBJECT, low, frozenset({1}) | signs), Comparison(SUBJECT, high, frozenset({-1}) | signs))
    return interval if sign > 0 else Negation(interval)
