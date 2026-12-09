"""The 4B's proposals as candidates (docs/BUILD_SPEC.md, Phase 2L, unit 9; design item 7; L-S2, L-S12, Q5).

The 4B's clauses (each read by the deterministic reader), its formula proposal (checked by the checker) and GSE add candidates to
a site's neighborhood, with origins naming the proposing source; the rank of a candidate is the number of distinct proposal
sources among its origins. A proposal is a candidate with an obligation: never a premise, never a ruling, and never a status
of its own (a candidate only a proposal proposed is `proposed` in closure, unit 3). This module does not import
`reading_rulings`: a reading of the 4B's text yields candidates and no rulings (provenance decides the kind and never the label).

Frozen interface (pure):
    SOURCES = ("clauses", "formula", "gse").
    from_gse(result, site, brief) -> tuple[Candidate, ...]: always () (the lead's decision, 2026-12-09: GSE gives propositions,
        not obligations, and no producer maps them to obligations yet). GSE stays wired as a proposal source with no candidates.
    from_clauses(reading, site, brief) -> tuple[Candidate, ...]: each obligation of the clauses' gse_code.Reading, origins
        {"clauses"}; the reading's ids are provisional and with_proposals assigns the final ids.
    from_formula(checked, site, brief) -> tuple[Candidate, ...]: each checker.Checked entry whose code is "admitted", origins
        {"formula"}; every other code adds nothing.
    with_proposals(neighborhood, proposals) -> Neighborhood: a candidate whose key is present gains the proposal's origins; an
        absent key is added; ids are re-assigned `<site id>.c<j>` in key order, NONE first as `.c0`.
    rank_of(candidate) -> int: the number of distinct proposal sources (SOURCES) among the candidate's origins.

`site` and `brief` are named by the frozen interface; the rules read neither (a candidate's obligation carries its own span).
Standard library and the built modules only.
"""

import dataclasses
from collections.abc import Iterable

from uroboros import checker, gse_code, gse_reader
from uroboros.brief import Brief
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.reading_neighborhood import Neighborhood, Site
from uroboros.reading_types import Candidate, candidate_key, candidate_size

SOURCES: tuple[str, ...] = ("clauses", "formula", "gse")


def from_gse(result: gse_reader.GseResult, site: Site, brief: Brief) -> tuple[Candidate, ...]:
    """No candidates: GSE gives propositions, and no producer maps them to obligations yet (the lead's decision, 2026-12-09).
    A result of any code gives (); an unknown code is a caller's fault."""
    if result.code not in ("structured", "partial", "unread"):
        raise ValueError(f"not a GSE code: {result.code!r}")
    return ()


def from_clauses(reading: gse_code.Reading, site: Site, brief: Brief) -> tuple[Candidate, ...]:
    """The candidates of the clauses' obligations (origins {"clauses"}); a reading that holds no obligation gives ()."""
    return tuple(_candidate(ob, site, "clauses", n) for n, ob in enumerate(reading.obligations, 1))


def from_formula(checked: Iterable[checker.Checked], site: Site, brief: Brief) -> tuple[Candidate, ...]:
    """The candidates of the admitted entries (origins {"formula"}); every entry with another code adds nothing."""
    admitted = [entry.obligation for entry in checked if entry.code == "admitted"]
    obligations = [ob for ob in admitted if isinstance(ob, (Obligation, HistoryObligation))]
    return tuple(_candidate(ob, site, "formula", n) for n, ob in enumerate(obligations, 1))


def with_proposals(neighborhood: Neighborhood, proposals: Iterable[Candidate]) -> Neighborhood:
    """The neighborhood with the proposals merged by key (a key present gains the origins; an absent one is added), and its ids
    re-assigned in key order, NONE first. A proposal is never NONE. The ceiling and the bounded flag are not changed here."""
    merged: dict[str, dict] = {}
    for candidate in neighborhood.candidates:
        if candidate.obligation is not None:
            merged.setdefault(candidate.key, {"obligation": candidate.obligation, "origins": set()})["origins"].update(
                candidate.origins)
    for proposal in proposals:
        if proposal.obligation is None:
            raise ValueError("a proposal is an obligation, never NONE")
        entry = merged.setdefault(proposal.key, {"obligation": proposal.obligation, "origins": set()})
        entry["origins"].update(proposal.origins)
    site = neighborhood.site
    candidates = [Candidate(f"{site.id}.c0", None, frozenset({"generated"}), "", 0)]
    for j, key in enumerate(sorted(merged), 1):
        entry = merged[key]
        cid = f"{site.id}.c{j}"
        ob = dataclasses.replace(entry["obligation"], id=cid, status="proposed")
        candidates.append(Candidate(cid, ob, frozenset(entry["origins"]), candidate_key(ob), candidate_size(ob)))
    return Neighborhood(site, tuple(candidates), neighborhood.bounded, neighborhood.detail)


def rank_of(candidate: Candidate) -> int:
    """The number of distinct proposal sources among the candidate's origins (a source counts once)."""
    return len(candidate.origins & frozenset(SOURCES))


def _candidate(obligation: Obligation | HistoryObligation, site: Site, origin: str, n: int) -> Candidate:
    """A candidate with a provisional id (site id, origin, ordinal); with_proposals assigns the final id."""
    return Candidate(f"{site.id}.{origin}{n}", obligation, frozenset({origin}), candidate_key(obligation),
                     candidate_size(obligation))
