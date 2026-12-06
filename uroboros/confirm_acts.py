"""What a dissent does (docs/BUILD_SPEC.md, 2C unit 19): each class of dissent sends spans down the ladder. This module is that table, as
a pure function of the confirmer's result, the brief and the unit's obligations.

Decisions of the lead, 2026-12-06 (recorded in unit 19's text): acts takes the unit's obligations; "([ids])" in the text is the
obligation ids of the attested restatement lines, in restatement order; a brief quote that lies only in an example names every span
that holds an obligation of the unit; an attested line whose obligation is not given is a ValueError.

Frozen interface (pure, 2C unit 19):
    FACT: the only thing a reader is shown of a dissent.
    Acts(spans, obligations, fact, text): frozen.
    acts(result, brief, obligations) -> Acts; ValueError unless result.code is in CLASSES.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros.brief import Brief
from uroboros.confirm import CLASSES, ConfirmResult

FACT = "an independent check of the whole brief found that this reading does not say what the brief says"

# Which spans each class reads again: L (the spans of the attested lines' obligations) and B (the brief quote's spans).
_READS_LINES = frozenset({"addition", "contradiction", "decided_but_open"})
_READS_BRIEF = frozenset({"omission", "contradiction", "open_but_decided"})


@dataclass(frozen=True)
class Acts:
    spans: tuple[str, ...]  # the prose span ids to read again, in brief order, without repeats
    obligations: tuple[str, ...]  # the attested lines' obligation ids, in restatement order
    fact: str
    text: str  # the reason a run hands back with when the reading budget ends on this dissent


def acts(result: ConfirmResult, brief: Brief, obligations: tuple) -> Acts:
    if result.code not in CLASSES:
        raise ValueError(f"acts takes a dissent class, not {result.code!r}")
    if result.dissent is None or result.attested is None:
        raise ValueError("a dissent class has its dissent and its attested quotes")
    kind = result.code
    attested, dissent = result.attested, result.dissent
    by_id = {ob.id: ob for ob in obligations}
    line_ids = tuple(oid for line in attested.lines for oid in line.obligation_ids)
    line_spans = {span for oid in line_ids for span in _span_ids_of(by_id, oid, brief)}
    brief_spans = set(attested.spans)
    if not brief_spans and kind in _READS_BRIEF:
        # A brief quote that lies only in an example names no prose span: every span that holds an obligation of the unit.
        brief_spans = {span for ob in obligations for span in _span_ids_if_prose(ob, brief)}
    chosen = (line_spans if kind in _READS_LINES else set()) | (brief_spans if kind in _READS_BRIEF else set())
    spans = tuple(span.id for span in brief.spans if span.id in chosen)
    return Acts(spans, line_ids, FACT, _text(kind, line_ids, dissent))


def _span_ids_of(by_id: dict, oid: str, brief: Brief) -> tuple[str, ...]:
    """The prose span of an attested line's obligation: the brief span whose offsets equal the obligation's provenance span."""
    if oid not in by_id:
        raise ValueError(f"the attested line's obligation {oid!r} is not among the unit's obligations")
    span_ids = _span_ids_if_prose(by_id[oid], brief)
    if not span_ids:
        raise ValueError(f"the obligation {oid!r} has no prose span of the brief")
    return span_ids


def _span_ids_if_prose(ob, brief: Brief) -> tuple[str, ...]:
    """The ids of the prose spans whose offsets equal the obligation's provenance span (none for an example's obligation)."""
    provenance = ob.provenance.span
    if provenance is None:
        return ()
    return tuple(span.id for span in brief.spans if (span.start, span.end) == tuple(provenance))


def _text(kind: str, line_ids: tuple[str, ...], dissent) -> str:
    ids = ", ".join(line_ids)
    restatement = f'"{dissent.restatement_quote}"'
    brief = f'"{dissent.brief_quote}"'
    if kind == "addition":
        return f"the confirmer found a statement the brief does not make ({ids}): {restatement}"
    if kind == "omission":
        return f"the confirmer found something the brief states that the reading lacks: {brief}"
    if kind == "contradiction":
        return f"the confirmer found a statement that contradicts the brief ({ids}): {restatement} against {brief}"
    if kind == "decided_but_open":
        return f"the confirmer found a statement that decides what the brief leaves open ({ids}): {restatement}"
    return f"the confirmer found that the reading leaves open what the brief decides: {brief}"
