"""The membership element — a character or value in or not in a string/collection ("with '='", "without
'='"). Owns its read-builder _in (Op "IN" -> a Membership predicate) and its formalize renderer
render_membership, which renders a Membership back through the shared term renderer; its parse routing stays
in parse, and its gate is the shared relation-string machinery."""
from uroboros.semantics.base import SUBJECT
from uroboros.semantics.predicates import Membership, Literal


def _in(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"with '='", "without '='": the character in the subject (sign -1: not in it)."""
    if len(operands) != 1 or not isinstance(operands[0], Literal):
        return "operand_not_constant"
    return Membership(operands[0], SUBJECT, sign)


def render_membership(part, negated, render_term):
    """A Membership as Python: ``element in collection`` / ``element not in collection``; inside iff
    (sign > 0) != negated. render_term is the shared term renderer."""
    inside = (part.sign > 0) != negated
    return f"{render_term(part.element)} {'in' if inside else 'not in'} {render_term(part.collection)}"
