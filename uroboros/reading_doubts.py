"""The confirmer's dissent as a doubt (docs/BUILD_SPEC.md, Phase 2L, unit 13; design item 8).

The confirmer can no longer make anything known. Its dissent is a doubt: it names the sites of the spans the dissent reads
(confirm_acts decides which spans), it can cost the person a question, and it never removes a candidate or confirms one.
The loop (unit 14) applies the three effects when it closes a doubted site again: the complete reading is not held (the
site's token rulings are), the neighborhood is made with the wide ring of ring_for, and the 4B is asked again for the site.

Frozen interface (pure):
    Doubt(site_id, kind, quote): frozen; kind a confirm.CLASSES member (ValueError otherwise); quote is the dissent's brief
        quote when it has one, else its restatement quote.
    doubts_of(result, brief, unit_obligations, sites) -> tuple[Doubt, ...]: one Doubt per site of every span that
        confirm_acts.acts(result, brief, unit_obligations).spans names, in the order of sites; () for a result whose code is
        not in confirm.CLASSES.
    withdrawn(doubts, site_id) -> bool: the site's complete reading has lost its standing.
    ring_for(doubts, site_id) -> tuple[str, ...]: RING_FAMILIES, or, for a doubted site, every family of rivals.registry()
        but "repair" and "backstop", in registry order.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros import confirm_acts, rivals
from uroboros.brief import Brief
from uroboros.confirm import CLASSES, ConfirmResult
from uroboros.reading_neighborhood import RING_FAMILIES, Site

_NOT_WIDENED = ("repair", "backstop")


@dataclass(frozen=True)
class Doubt:
    site_id: str
    kind: str
    quote: str

    def __post_init__(self):
        if self.kind not in CLASSES:
            raise ValueError(f"a doubt's kind is a dissent class, not {self.kind!r}")


def doubts_of(result: ConfirmResult, brief: Brief, unit_obligations: tuple, sites: tuple[Site, ...]) -> tuple[Doubt, ...]:
    if result.code not in CLASSES:
        return ()
    named = set(confirm_acts.acts(result, brief, unit_obligations).spans)
    quote = _quote(result)
    return tuple(Doubt(site.id, result.code, quote) for site in sites if site.span_id in named)


def _quote(result: ConfirmResult) -> str:
    dissent = result.dissent
    if dissent is None:
        raise ValueError("a dissent class has its dissent")
    quote = dissent.brief_quote if dissent.brief_quote is not None else dissent.restatement_quote
    if quote is None:
        raise ValueError("a dissent names a quote")
    return quote


def withdrawn(doubts: tuple[Doubt, ...], site_id: str) -> bool:
    return any(doubt.site_id == site_id for doubt in doubts)


def ring_for(doubts: tuple[Doubt, ...], site_id: str) -> tuple[str, ...]:
    if not withdrawn(doubts, site_id):
        return RING_FAMILIES
    return tuple(dict.fromkeys(op.family for op in rivals.registry() if op.family not in _NOT_WIDENED))
