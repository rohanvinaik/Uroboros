"""uroboros.semantics.claims — L5, propositions, the commitment gate for briefs, claim keys (docs/ARCHITECTURE.md,
item 11).

GSE's narrative gate commits neither a deontic MUST nor a refusal, which is how its conditionals became facts. For
briefs:

Claim       ``Claim(predicate, commitment, span)``: ``commitment`` one of
            ``obligation`` (a MUST, or a plain statement of what the function does) ·
            ``negated_obligation`` (a refusal, MUST NOT) ·
            ``rule`` (a Conditional: committed as a rule, neither arm committed alone) ·
            ``domain`` (what the inputs are: a type or sign sentence) ·
            ``non_bearing`` (a heading or type restatement that agrees; listed) ·
            ``abstained`` · ``unresolved`` (hand-backs, never obligations).
claims(trees, frame) -> list     every tree's claims, in order; an Unread becomes ``unresolved`` with its span.
claim_key(claim) -> str          ``"code.claim/1:" + sha256`` of the canonical predicate: two briefs needing different
                                 contracts must never share one (argument swap, clause order).
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class Claim:
    predicate: object
    commitment: str
    span: tuple


def claims(trees: list, frame: dict) -> list:
    raise NotImplementedError


def claim_key(claim: Claim) -> str:
    raise NotImplementedError
