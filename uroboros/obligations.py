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
    HistoryObligation(id, sign, history, params, grounding, scope, status, provenance): frozen dataclass (the lead's
        decision). A history obligation is a sequence of calls, which no term expresses. history is the lifted
        history (literal arguments replaced by roles); params are the lifted roles (name, sort), universally
        quantified over; grounding is each lifted role's witness literal, in params order. Same ValueErrors as
        Obligation for sign, status, authority and span; and ValueError when the grounding names differ from the
        params names. The solver works on Obligations; HistoryObligations go to the planner and the observer as tests.
    weakest(statuses) -> str: the weakest status of the input; ValueError on empty input.

Standard library only.
"""

from dataclasses import dataclass

from uroboros import histories
from uroboros.scope import Scope
from typing import Iterable

from uroboros.terms import Lit, Term, at_events, free_roles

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
        _validate(self.sign, self.status, self.provenance)


@dataclass(frozen=True)
class HistoryObligation:
    id: str
    sign: str
    history: histories.History
    params: tuple[tuple[str, str], ...]
    grounding: tuple[tuple[str, object], ...]
    scope: Scope
    status: str
    provenance: Provenance

    def __post_init__(self):
        _validate(self.sign, self.status, self.provenance)
        if tuple(name for name, _sort in self.params) != tuple(name for name, _value in self.grounding):
            raise ValueError("the grounding names differ from the params names")


def _validate(sign: str, status: str, provenance: Provenance) -> None:
    if sign not in SIGNS:
        raise ValueError(f"unknown sign: {sign}")
    if status not in STATUSES:
        raise ValueError(f"unknown status: {status}")
    if provenance.authority not in AUTHORITIES:
        raise ValueError(f"unknown authority: {provenance.authority}")
    if status == "interpolated" and provenance.authority not in ("person", "operator"):
        raise ValueError("an interpolated obligation needs the person's or the operator's adoption")
    if status == "known" and provenance.authority == "brief" and not _valid_span(provenance.span):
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


def is_precondition(obligation: Obligation, inputs: Iterable[str]) -> bool:
    """Whether a required or forbidden obligation constrains the inputs only: the roles its applicability and body name
    are all in inputs (the declared input names of its scope), and there is at least one. An open or permitted sign
    constrains nothing, so it is never a precondition, and neither is one that reads a role at an event: that is state
    after a call, not an input. The one derivation of "precondition" (the lead's decision)."""
    if obligation.sign not in ("required", "forbidden"):
        return False
    terms = (obligation.applicability, obligation.body)
    if any(at_events(term) for term in terms):
        return False
    names = free_roles(obligation.applicability) | free_roles(obligation.body)
    return bool(names) and names <= frozenset(inputs)
