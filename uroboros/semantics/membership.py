"""The membership element — a character or value in or not in a string/collection ("with '='", "without
'='"). Owns its read-builder _in (Op "IN" -> a Membership predicate); its parse routing stays in parse, and
its gate is the shared relation-string machinery."""
from uroboros.semantics.base import SUBJECT
from uroboros.semantics.predicates import Membership, Literal


def _in(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"with '='", "without '='": the character in the subject (sign -1: not in it)."""
    if len(operands) != 1 or not isinstance(operands[0], Literal):
        return "operand_not_constant"
    return Membership(operands[0], SUBJECT, sign)
