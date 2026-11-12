"""uroboros.semantics.parse — L3, tokens to expression trees by one left-to-right state machine (docs/ARCHITECTURE.md,
item 11).

GSE's sentence architecture: a sentence is read left to right, each resolved result becoming the next operand; NOT
is a sign carried by an operand, never an operator; a clause is a super-word, read by the same machine recursively.

Frozen shapes (change only with the integrator):

Atom        ``Atom(token, entry)``: one token with its lexicon entry, or None for a literal, input or name.
Op          ``Op(label, operands, sign, span)``: an operator from the lexicon (``Operator.label``) applied to its
            operands (Atoms, Ops or Clauses), ``sign`` +1 or -1 (NOT folded in as a sign), ``span`` the exact text.
Clause      ``Clause(kind, parts, span)``: ``kind`` one of ``statement`` · ``condition`` · ``consequent`` ·
            ``otherwise`` · ``heading``; ``parts`` its trees, in order.
Linked      ``Linked(linker, clauses, span)``: clauses joined by a linker: ``IMPLIES`` (if/when), ``UNLESS`` (IMPLIES over
            a negated antecedent), ``OTHERWISE`` (the else arm of what precedes), ``AND``, ``OR``, ``EACH`` (a
            quantified scope).
Unread      ``Unread(span, why)``: what the machine could not read, with a refusal code (brief.py's codes); never
            dropped.
parse(tokens, lexicon) -> list   one tree per sentence, in order: a Linked, a Clause, or an Unread.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class Atom:
    token: object
    entry: object = None


@dataclasses.dataclass(frozen=True)
class Op:
    label: str
    operands: tuple
    sign: int
    span: tuple


@dataclasses.dataclass(frozen=True)
class Clause:
    kind: str
    parts: tuple
    span: tuple


@dataclasses.dataclass(frozen=True)
class Linked:
    linker: str
    clauses: tuple
    span: tuple


@dataclasses.dataclass(frozen=True)
class Unread:
    span: tuple
    why: str


def parse(tokens: list, lexicon: object) -> list:
    raise NotImplementedError
