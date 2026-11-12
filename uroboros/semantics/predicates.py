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

The first register (parity with ``brief.read``) builds Literal, Var, Comparison, Interval, Outcome, Refusal,
Conditional, Conjunction, Negation and TypeAssertion (a type restatement's type); the others are shapes for the
registers after it. ``canonical`` is the one encoding that claim keys and reading traces hash.
"""

from __future__ import annotations

import dataclasses
from fractions import Fraction

# ── Terms ────────────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class Literal:
    value: object
    type: str


@dataclasses.dataclass(frozen=True)
class Var:
    name: str
    type: object = None


@dataclasses.dataclass(frozen=True)
class Arithmetic:
    op: str
    operands: tuple


@dataclasses.dataclass(frozen=True)
class Apply:
    callee: str
    args: tuple


@dataclasses.dataclass(frozen=True)
class Index:
    term: object
    index: object


# ── Predicates ───────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class Comparison:
    lhs: object
    rhs: object
    signs: frozenset


@dataclasses.dataclass(frozen=True)
class Interval:
    term: object
    low: object
    high: object


@dataclasses.dataclass(frozen=True)
class Membership:
    element: object
    collection: object
    sign: int


@dataclasses.dataclass(frozen=True)
class Quantified:
    quantifier: str
    var: object
    domain: object
    body: object


@dataclasses.dataclass(frozen=True)
class Equality:
    lhs: object
    rhs: object


@dataclasses.dataclass(frozen=True)
class TypeAssertion:
    term: object
    property: str


@dataclasses.dataclass(frozen=True)
class Outcome:
    value: object


@dataclasses.dataclass(frozen=True)
class Refusal:
    exception: object


@dataclasses.dataclass(frozen=True)
class Conditional:
    condition: object
    consequent: object
    alternative: object = None


@dataclasses.dataclass(frozen=True)
class Obligation:
    body: object
    sign: int


@dataclasses.dataclass(frozen=True)
class Conjunction:
    parts: tuple


@dataclasses.dataclass(frozen=True)
class Disjunction:
    parts: tuple


@dataclasses.dataclass(frozen=True)
class Negation:
    part: object


OPERAND_FIELDS: dict = {
    "Literal": (),
    "Var": (),
    "Arithmetic": ("operands",),
    "Apply": ("args",),
    "Index": ("term", "index"),
    "Comparison": ("lhs", "rhs"),
    "Interval": ("term", "low", "high"),
    "Membership": ("element", "collection"),
    "Quantified": ("var", "domain", "body"),
    "Equality": ("lhs", "rhs"),
    "TypeAssertion": ("term",),
    "Outcome": ("value",),
    "Refusal": ("exception",),
    "Conditional": ("condition", "consequent", "alternative"),
    "Obligation": ("body",),
    "Conjunction": ("parts",),
    "Disjunction": ("parts",),
    "Negation": ("part",),
}

FULL = frozenset({-1, 0, 1})


def complement(signs: frozenset) -> frozenset:
    """The truth set of NOT: every sign the comparison does not hold at (pure)."""
    return FULL - signs


def literal_type(value: object) -> str:
    """The Literal type of a Python constant (pure)."""
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int):
        return "int"
    if isinstance(value, float | Fraction):
        return "float"
    return "str" if isinstance(value, str) else "none"


def canonical(value: object) -> object:
    """A JSON-ready encoding that never conflates values Python treats as equal: numbers are tagged by type
    (``True``, ``1`` and ``1.0`` differ), sets are sorted, dataclasses carry their type name (pure)."""
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {"_": type(value).__name__, **{f.name: canonical(getattr(value, f.name)) for f in dataclasses.fields(value)}}
    if isinstance(value, bool):
        return {"bool": value}
    if isinstance(value, int):  # hex: exact at any length (decimal str is capped at 4300 digits)
        return {"int": hex(value)}
    if isinstance(value, float):
        return {"float": repr(value)}
    if isinstance(value, Fraction):
        return {"fraction": [hex(value.numerator), hex(value.denominator)]}
    if isinstance(value, frozenset | set):
        items = [canonical(v) for v in value]
        return {"set": sorted(items, key=repr)}
    if isinstance(value, tuple | list):
        return [canonical(v) for v in value]
    if isinstance(value, dict):
        return {"dict": sorted([[canonical(k), canonical(v)] for k, v in value.items()], key=repr)}
    return value
