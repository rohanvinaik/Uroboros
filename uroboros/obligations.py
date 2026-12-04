"""Scoped obligations (docs/INTENT_LANGUAGE.md, Obligations; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 5):
    SIGNS = ("required", "forbidden", "permitted", "open").
    STATUSES = ("proposed", "interpolated", "known"), weakest first.
    AUTHORITIES = ("brief", "person", "operator").
    Provenance(authority, span): span is a half-open character span of the brief, or None.
    Obligation(id, sign, body, scope, status, provenance, applicability=Lit(True)): frozen dataclass.
        ValueError for an unknown sign, status or authority; for status "interpolated" with an authority other
        than "person" or "operator" (the person, or an operator answering in their place, with that authority
        recorded: the lead's decision); and for status "known" with authority "brief" unless the span is a
        half-open character span with 0 <= start < end.
    weakest(statuses) -> str: the weakest status of the input; ValueError on empty input.

Standard library only.
"""

from dataclasses import dataclass

from uroboros.scope import Scope
from uroboros.terms import Lit, Term

SIGNS: tuple[str, ...] = ("required", "forbidden", "permitted", "open")
STATUSES: tuple[str, ...] = ("proposed", "interpolated", "known")
AUTHORITIES: tuple[str, ...] = ("brief", "person", "operator")


@dataclass(frozen=True)
class Provenance:
    authority: str
    span: tuple[int, int] | None


@dataclass(frozen=True)
class Obligation:
    id: str
    sign: str
    body: Term
    scope: Scope
    status: str
    provenance: Provenance
    applicability: Term = Lit(True)

    def __post_init__(self):
        if self.sign not in SIGNS:
            raise ValueError(f"unknown sign: {self.sign}")
        if self.status not in STATUSES:
            raise ValueError(f"unknown status: {self.status}")
        if self.provenance.authority not in AUTHORITIES:
            raise ValueError(f"unknown authority: {self.provenance.authority}")
        if self.status == "interpolated" and self.provenance.authority not in ("person", "operator"):
            raise ValueError("an interpolated obligation needs the person's or the operator's adoption")
        if self.status == "known" and self.provenance.authority == "brief" and not _valid_span(self.provenance.span):
            raise ValueError("a known obligation from the brief needs a span with 0 <= start < end")


def _valid_span(span: tuple[int, int] | None) -> bool:
    return span is not None and 0 <= span[0] < span[1]


def weakest(statuses: tuple[str, ...]) -> str:
    """The weakest of the statuses, in STATUSES order."""
    if not statuses:
        raise ValueError("no statuses to take the weakest of")
    for status in statuses:
        if status not in STATUSES:
            raise ValueError(f"unknown status: {status}")
    return min(statuses, key=STATUSES.index)
