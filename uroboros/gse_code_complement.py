"""The reader's complement layer (docs/BUILD_SPEC.md, 2C unit 13, L5 of the deterministic reader): "otherwise" and "anything else" mean
what the earlier rules leave. That needs the earlier rules, so it is its own layer. It reads within one sentence: the reader reads one
span at a time (the approved L2 design), so an `otherwise` that opens a span has no earlier rule to complement (S14, Q8).

Frozen interface (2C unit 13, pure):
    resolve(claims, trees, frame) -> tuple[Claim, ...]: each OTHERWISE claim given its condition, or refused.

An OTHERWISE claim is the one unit 12 left `unresolved` with why `consequent_unattached` and its outcome set, over the span of an
OTHERWISE linker of a tree. When it is the last statement of its own sentence it becomes a `rule` claim whose condition is
`not(or(c1, ..., cn))` (`not(c1)` for one) over the conditions of the claims before it in that sentence. Else it stays unresolved:
    complement_scope      no claim before it in its own sentence
    complement_of_unread  a claim before it in its sentence is not a rule (it was refused)
    after_complement      a claim after it in its sentence
    complement_empty      the earlier conditions cover every input: decided over the integers, only for conditions that compare one
                          int role with number literals (or are Lit(True)); anything else is never decided empty
Decisions of the build: when more than one name applies, the order of the checks is scope, unread, after, empty. A forbidden rule's
condition counts like any rule's. A heading (non_bearing) is not a statement.
"""

from __future__ import annotations

import dataclasses
import math

from uroboros import terms
from uroboros.evaluate import evaluate
from uroboros.gse_code_claims import Claim
from uroboros.gse_code_operators import COMPARISONS
from uroboros.gse_code_sentence import Clause, Linked
from uroboros.gse_code_tokens import Frame

Span = tuple[int, int]


def resolve(claims: tuple[Claim, ...], trees: tuple, frame: Frame) -> tuple[Claim, ...]:
    """Every claim as it was, but each OTHERWISE claim given its condition or refused by name."""
    otherwise_spans = {span for tree in trees for span in _otherwise_spans(tree)}
    return tuple(_resolved(claim, claims, trees) if _is_otherwise(claim, otherwise_spans) else claim for claim in claims)


def _otherwise_spans(tree) -> list[Span]:
    if isinstance(tree, Clause) or not isinstance(tree, Linked):
        return []
    if tree.linker == "OTHERWISE":
        return [tree.span]
    return [span for child in tree.clauses for span in _otherwise_spans(child)]


def _is_otherwise(claim: Claim, otherwise_spans: set[Span]) -> bool:
    return (
        claim.commitment == "unresolved" and claim.why == "consequent_unattached"
        and claim.outcome is not None and claim.span in otherwise_spans
    )


def _resolved(claim: Claim, claims: tuple[Claim, ...], trees: tuple) -> Claim:
    sentence = _sentence_of(claim, trees)
    mates = [c for c in claims if c is not claim and c.commitment != "non_bearing" and _inside(c.span, sentence)]
    before = [c for c in mates if c.span[1] <= claim.span[0]]
    after = [c for c in mates if c.span[0] >= claim.span[1]]
    if not before:
        return _refused(claim, "complement_scope")
    if any(c.commitment != "rule" for c in before):
        return _refused(claim, "complement_of_unread")
    if after:
        return _refused(claim, "after_complement")
    conditions = tuple(c.condition for c in before if c.condition is not None)
    cover = conditions[0] if len(conditions) == 1 else terms.Op("or", conditions)
    if _covers_every_int(cover):
        return _refused(claim, "complement_empty")
    return dataclasses.replace(claim, condition=terms.Op("not", (cover,)), commitment="rule", why="")


def _refused(claim: Claim, why: str) -> Claim:
    return dataclasses.replace(claim, why=why)


def _sentence_of(claim: Claim, trees: tuple) -> Span:
    """The span of the tree (one per sentence) that holds the claim."""
    return next((tree.span for tree in trees if _inside(claim.span, tree.span)), claim.span)


def _inside(inner: Span, outer: Span) -> bool:
    return outer[0] <= inner[0] and inner[1] <= outer[1]


# ---- the integers ----

def _covers_every_int(cover: terms.Term) -> bool:
    """True when `cover` holds at every integer, decided only when its leaves are Lit(True)/Lit(False) or compare one int role with
    number literals: it is evaluated at each literal's floor plus -1, 0, 1 and 2, which covers every region the literals cut."""
    leaves = list(_leaves(cover))
    if not all(_decidable(leaf) for leaf in leaves):
        return False
    comparisons = [leaf for leaf in leaves if isinstance(leaf, terms.Op)]
    roles = {_role_name(leaf) for leaf in comparisons}
    if len(roles) > 1:
        return False
    name = next(iter(roles), "")
    points = {0} | {math.floor(_bound(leaf)) + d for leaf in comparisons for d in (-1, 0, 1, 2)}
    return all(evaluate(cover, {name: point}) is True for point in points)


def _role_name(comparison: terms.Op) -> str:
    subject = comparison.args[0]
    assert isinstance(subject, terms.Role)       # _decidable guarantees it
    return subject.name


def _bound(comparison: terms.Op) -> int | float:
    bound = comparison.args[1]
    assert isinstance(bound, terms.Lit) and isinstance(bound.value, (int, float))       # _decidable guarantees it
    return bound.value


def _leaves(term: terms.Term):
    if isinstance(term, terms.Op) and term.name in ("and", "or", "not"):
        for arg in term.args:
            yield from _leaves(arg)
    else:
        yield term


def _decidable(leaf: terms.Term) -> bool:
    if isinstance(leaf, terms.Lit):
        return isinstance(leaf.value, bool)
    if not isinstance(leaf, terms.Op) or leaf.name not in COMPARISONS or len(leaf.args) != 2:
        return False
    subject, bound = leaf.args
    if not (isinstance(subject, terms.Role) and subject.sort == "int" and isinstance(bound, terms.Lit)):
        return False
    return not isinstance(bound.value, bool) and isinstance(bound.value, (int, float))
