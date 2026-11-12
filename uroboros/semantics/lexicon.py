"""uroboros.semantics.lexicon — L1, forms to decompositions over the CODE basis (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator):

Entry       ``Entry(form, decomposition, operator, sources)``: ``form`` a tuple of lowercase words (multiword forms are
            first-class, e.g. ``("at", "least")``); ``decomposition`` ``{prime: Value}`` over ``basis``; ``operator`` an
            ``Operator`` or None; ``sources`` a tuple of source ids (``"curated:<note>"``, ``"stdlib:<qualname>"``,
            ``"brief-reader"``, ``"gse:<entry id>"``). A hard source assertion is never overridden.
Operator    ``Operator(label, arity, signs)``: ``label`` an ``operators.OPERATIONS`` key; ``arity`` its operand count;
            ``signs`` for a comparator its disjunctive truth set (``frozenset({0, 1})`` for "at least"), else None.
Lexicon     ``Lexicon(entries)``: ``lookup(words, start) -> (Entry, length) | None`` by longest match from ``start``;
            ``root() -> str`` the Merkle root over the entries' canonical JSON, changing iff an entry changes;
            ``basis`` the ``basis.FINGERPRINT`` it was built against.
seed() -> Lexicon                the shipped lexicon: the brief reader's register (comparators, postfix bounds, range
                                 links, signs, quantifiers, outcomes, connectives), the operators, and the datum and
                                 action words, each with its sources.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class Operator:
    label: str
    arity: int
    signs: frozenset | None = None


@dataclasses.dataclass(frozen=True)
class Entry:
    form: tuple
    decomposition: dict
    operator: Operator | None
    sources: tuple


class Lexicon:
    def __init__(self, entries: list):
        raise NotImplementedError

    def lookup(self, words: list, start: int) -> tuple | None:
        raise NotImplementedError

    def root(self) -> str:
        raise NotImplementedError


def seed() -> Lexicon:
    """The shipped lexicon."""
    raise NotImplementedError
