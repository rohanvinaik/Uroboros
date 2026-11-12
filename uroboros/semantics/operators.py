"""uroboros.semantics.operators — L4, one pure function per operator label (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; the comparators made one ``COMPARE`` with the integrator, 2026-11-12):

OPERATIONS  ``{label: function}``: each ``function(operands, sign, signs) -> predicate | Unread-code str`` is pure,
            total over its arity, and the only place its label's meaning lives (one rule per operator: a lexicon
            entry, this function, a frozen predicate, its OPERAND_FIELDS row). ``signs`` is the Op's (``parse.Op.signs``,
            its entry's ``Operator.signs``). Labels: ``COMPARE`` (one operator for every comparator: its meaning is its
            entry's truth set, never narrowed; NOT is the Op's sign, the complement), ``BETWEEN`` (arity 3, the sign
            set its words add to each end), ``IN``, ``EXCEPT``, ``EACH``, ``EVERY``, ``ANY``, ``NO``, ``RETURN``,
            ``RAISE``, ``SIGN`` (negative, positive, nonnegative, zero: COMPARE with zero), ``MUST``; the arithmetic
            ``PLUS``, ``MINUS``, ``TIMES``, ``DIVIDE``, ``FLOOR_DIVIDE``, ``MODULO``, ``ROUND``, ``SUM``; ``APPLY`` (a
            declared function or a lexicon transform), ``INDEX``, ``LENGTH``. The first register (parity with
            ``brief.read``) needs only ``COMPARE``, ``BETWEEN``, ``SIGN``, ``RETURN``, ``RAISE`` and the linkers; the
            rest land after parity.
evaluate(tree) -> predicate | str    a parse tree (``parse.Op`` / ``Clause`` / ``Linked``) to a predicate, or a refusal
                                     code; never a guess.

The first register's operations. A comparison's subject is the condition's, which the claims layer binds: until
then it is ``SUBJECT``. "other than 13" is COMPARE 13 at {-1, +1}; "not at most 12" is COMPARE 12 at {-1, 0} with sign
-1, which holds at {+1}. A sign word is SIGN applied to itself, a word whose value is zero. BETWEEN owns inclusivity:
its ends include SAME exactly when its sign set holds 0, and the first register reads only a range whose words state
both ends included (anything else is ``range_unspecified``, as in the brief reader); then it checks that the ends are
ordered numbers. A decimal numeral's Literal is the float its text reads as, as in the brief reader (its token keeps
the exact Fraction): the rules are rendered with that float, so their normal forms and complements are computed with
it too. A linker combines what its clauses evaluate to; UNLESS and EXCEPT name a scope the first register does not
read.
"""

from __future__ import annotations

import ast
from fractions import Fraction

from uroboros.semantics.predicates import (
    Comparison,
    Conditional,
    Conjunction,
    Disjunction,
    Interval,
    Literal,
    Negation,
    Outcome,
    Refusal,
    Var,
    complement,
)

SUBJECT = Var("_", None)  # the subject a condition is about, bound by the claims layer
INCLUDED = frozenset({0})  # the sign set that includes an end: SAME joins it


def _numeric(term: object) -> bool:
    return isinstance(term, Literal) and term.type in ("int", "float")


# ── The operations ───────────────────────────────────────────────────────────────────────────────────────────────────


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


def _return(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """The function returns a literal, which must render as itself."""
    if len(operands) != 1 or not isinstance(operands[0], Literal) or operands[0].type == "exception":
        return "outcome_not_literal"
    if sign < 0:
        return "negated_outcome"
    value = operands[0].value
    try:
        exact = ast.literal_eval(repr(value)) == value
    except (ValueError, SyntaxError):
        exact = False
    return Outcome(operands[0]) if exact else "outcome_not_literal"


def _raise(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """The function raises a named exception."""
    if len(operands) != 1 or not isinstance(operands[0], Literal) or operands[0].type != "exception":
        return "exception_unnamed"
    return Refusal(operands[0]) if sign > 0 else "negated_outcome"


def _implies(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A conditional: its conditions, conjoined, then its consequent."""
    conditions = [p for p in operands if not isinstance(p, Outcome | Refusal)]
    consequents = [p for p in operands if isinstance(p, Outcome | Refusal)]
    if len(consequents) != 1 or not conditions:
        return "consequent_unattached" if consequents else "antecedent_unattached"
    condition = conditions[0] if len(conditions) == 1 else Conjunction(tuple(conditions))
    return Conditional(condition, consequents[0], None)


def _otherwise(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """The consequent under the complement of what precedes it: what precedes is the claims layer's to know."""
    return "complement_scope"


def _conjoin(operands: tuple, sign: int, signs: frozenset | None) -> object:
    return Conjunction(tuple(operands))


def _disjoin(operands: tuple, sign: int, signs: frozenset | None) -> object:
    return Disjunction(tuple(operands))


def _every(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """EVERY, EACH and ANY over a subject add nothing to its condition."""
    return operands[0] if len(operands) == 1 else Conjunction(tuple(operands))


def _no(operands: tuple, sign: int, signs: frozenset | None) -> object:
    return "quantifier"


def _connective(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """UNLESS and EXCEPT: a scope the first register does not read."""
    return "connective"


OPERATIONS: dict = {
    "COMPARE": _compare,
    "SIGN": _sign,
    "BETWEEN": _between,
    "RETURN": _return,
    "RAISE": _raise,
    "IMPLIES": _implies,
    "OTHERWISE": _otherwise,
    "AND": _conjoin,
    "OR": _disjoin,
    "EACH": _every,
    "EVERY": _every,
    "ANY": _every,
    "NO": _no,
    "UNLESS": _connective,
    "EXCEPT": _connective,
}


# ── Evaluation ───────────────────────────────────────────────────────────────────────────────────────────────────────


def term(atom: object) -> object:
    """The term a parse Atom denotes: a Literal or an input's Var, or a refusal code (pure). A sign word denotes zero."""
    entry, token = atom.entry, atom.token
    if entry is not None and entry.operator is not None and entry.operator.label == "SIGN":
        return Literal(0, "int")
    kind, value = token.kind, token.value
    if kind == "NUMBER":  # a decimal numeral is the float its text reads as (inf beyond range), as in the brief reader
        return Literal(float(token.text), "float") if isinstance(value, Fraction) else Literal(value, "int")
    if kind in ("STRING", "BOOL", "NONE", "EXCEPTION"):
        return Literal(value, {"STRING": "str", "BOOL": "bool", "NONE": "none", "EXCEPTION": "exception"}[kind])
    if kind == "INPUT":
        return Var(value, None)
    return "operand_not_constant"


def evaluate(tree: object) -> object:
    """A parse tree to a predicate, or a refusal code; never a guess (pure)."""
    kind = type(tree).__name__
    if kind == "Atom":
        return term(tree)
    if kind == "Unread":
        return tree.why
    if kind == "Op":
        operands = [evaluate(o) for o in tree.operands]
        failed = next((o for o in operands if isinstance(o, str)), None)
        if failed is not None or tree.label not in OPERATIONS:
            return failed or "unread"
        return OPERATIONS[tree.label](tuple(operands), tree.sign, tree.signs)
    if kind == "Clause":
        if tree.kind == "otherwise":  # what precedes is the claims layer's to know
            return "complement_scope"
        if tree.kind not in ("condition", "consequent"):
            return "unread"
        parts = [evaluate(p) for p in tree.parts if type(p).__name__ != "Atom"]  # an atom's subject is bound later
        failed = next((p for p in parts if isinstance(p, str)), None)
        if failed is not None:
            return failed
        return parts[0] if len(parts) == 1 else Conjunction(tuple(parts))
    if kind == "Linked":
        clauses = [evaluate(c) for c in tree.clauses]
        failed = next((c for c in clauses if isinstance(c, str)), None)
        if failed is not None:
            return failed
        return OPERATIONS[tree.linker](tuple(clauses), 1, None) if tree.linker in OPERATIONS else "unread"
    return "unread"
