"""uroboros.semantics.predicates — L4, the frozen predicate types (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator). Every predicate is a frozen dataclass; ``OPERAND_FIELDS[type name]``
names the fields that hold further predicates or terms, the single recursion map.

Terms (what a predicate compares, computes or returns):

Literal(value, type)                 a typed constant outside the vector: ``type`` ``int`` · ``float`` · ``str`` ·
                                     ``bool`` · ``none`` · ``exception``.
Var(name, type)                      a declared input, ``result``, or a variable a quantifier binds.
Arithmetic(op, operands)             ``op`` ``+`` · ``-`` · ``*`` · ``/`` (exact) · ``//`` · ``%`` · ``neg`` ·
                                     ``round_half_even`` · ``floor`` · ``sum`` (over a Quantified domain): "the base fee
                                     plus rate_cents for each excess unit", "amount_cents * basis_points / 10000".
Apply(callee, args)                  ``callee`` a declared function's name (``excess_units(used, included)``: read
                                     through that function's own premises, never written code) or a library transform
                                     named in the lexicon (``len``, ``strip``, ``lower``, ``split_first``, ``sorted``,
                                     ``reversed``, ``keys``): "exactly ten characters" is Equality(Apply(len, ...), 10).
Index(term, index)                   an element or slice: ``digits[n]``, "the last character".

Predicates:

Comparison(lhs, rhs, signs)          ``signs ⊆ {-1, 0, +1}`` a disjunctive truth condition, never narrowed: ``>`` is
                                     {+1}, ``>=`` {0, +1}, ``==`` {0}, ``!=`` {-1, +1}.
Interval(term, low, high)            two Comparisons, each bound with its own inclusivity (a Comparison or None).
Membership(element, collection, sign)
Quantified(quantifier, var, domain, body)   ``quantifier`` ``EACH`` · ``EVERY`` · ``ANY`` · ``NO``.
Equality(lhs, rhs)
TypeAssertion(term, property)        a property of a term ("the result is sorted"): ``property`` a lexicon prime.
Outcome(value)                       the function returns ``value`` (a term).
Refusal(exception)                   the function raises ``exception`` (a Literal of type exception).
Conditional(condition, consequent, alternative)   ``alternative`` the OTHERWISE arm, or None.
Obligation(body, sign)               a deontic MUST (+1) or MUST NOT (-1) over ``body``.
Conjunction(parts) · Disjunction(parts) · Negation(part)
"""

from __future__ import annotations

OPERAND_FIELDS: dict = {}
