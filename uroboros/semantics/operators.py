"""uroboros.semantics.operators — L4, one pure function per operator label (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator):

OPERATIONS  ``{label: function}``: each ``function(operands, sign, signs) -> predicate | Unread-code str`` is pure,
            total over its arity, and the only place its label's meaning lives (one rule per operator: a lexicon
            entry, this function, a frozen predicate, its OPERAND_FIELDS row). Labels: ``COMPARE`` (signs from the
            entry), ``AT_LEAST``, ``AT_MOST``, ``EXCEED``, ``BELOW``, ``BETWEEN`` (arity 3, inclusivity per bound),
            ``EQUALS``, ``IN``, ``EXCEPT``, ``EACH``, ``EVERY``, ``ANY``, ``NO``, ``RETURN``, ``RAISE``, ``SIGN``
            (negative, positive, nonnegative, zero), ``MUST``; the arithmetic ``PLUS``, ``MINUS``, ``TIMES``,
            ``DIVIDE``, ``FLOOR_DIVIDE``, ``MODULO``, ``ROUND``, ``SUM``; ``APPLY`` (a declared function or a lexicon
            transform), ``INDEX``, ``LENGTH``. The first register (parity with ``brief.read``) needs only the
            comparators, ``BETWEEN``, ``SIGN``, ``RETURN``, ``RAISE`` and the linkers; the rest land after parity.
evaluate(tree) -> predicate | str    a parse tree (``parse.Op`` / ``Clause`` / ``Linked``) to a predicate, or a refusal
                                     code; never a guess.
"""

from __future__ import annotations

OPERATIONS: dict = {}


def evaluate(tree: object) -> object:
    raise NotImplementedError
