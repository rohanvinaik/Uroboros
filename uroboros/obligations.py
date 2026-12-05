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
from typing import TYPE_CHECKING, Iterable

from uroboros import histories
from uroboros.evaluate import evaluate
from uroboros.scope import Scope
from uroboros.terms import Lit, Op, Term, at_events, free_roles

if TYPE_CHECKING:  # annotation only: separators imports this module, so it is not imported at run time here
    from uroboros import separators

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


def claim(ob: Obligation) -> Term:
    """What the obligation constrains, as a term (moved from separators.py unchanged, Phase 2S unit 1)."""
    if ob.sign == "required":
        return Op("or", (Op("not", (ob.applicability,)), ob.body))
    if ob.sign == "forbidden":
        return Op("or", (Op("not", (ob.applicability,)), Op("not", (ob.body,))))
    return Lit(True)


def sign_at(obligation: Obligation, probe: "separators.Probe | None", domain: tuple[object, ...],
            assignment: dict[str, object] | None = None) -> str:
    """The premise's sign at the probe's input, computed from the outcomes its claim allows there (Phase 2S, unit 1).

    The env is the probe's assignment, or `assignment` when there is no probe. A claim with no unbound role is
    silent when it is True at the env and negative otherwise. One unbound role is the result role, and the domain
    is read as its outcomes. More than one is a ValueError.
    """
    env = dict(probe.assignment) if probe is not None else dict(assignment or {})
    claim_term = claim(obligation)
    unbound = sorted(free_roles(claim_term) - env.keys())
    if not unbound:
        return "silent" if evaluate(claim_term, env) is True else "negative"
    if len(unbound) > 1:
        raise ValueError("a premise names more than one outcome role")
    (result,) = unbound
    return sign_over(claim_term, env, tuple({result: v} for v in domain))


def sign_over(claim_term: Term, env: dict[str, object], outcomes: tuple[dict[str, object], ...]) -> str:
    """The sign of the claim over joint outcomes: each outcome is a dict of the outcome roles' values.

    An outcome is allowed unless the claim is False at it (an Undefined value leaves it allowed). All allowed is
    silent, exactly one is positive, and a proper subset, or none, is negative. No outcomes is silent.
    """
    if not outcomes:
        return "silent"
    allowed = [o for o in outcomes if evaluate(claim_term, {**env, **o}) is not False]
    if len(allowed) == len(outcomes):
        return "silent"
    if len(allowed) == 1:
        return "positive"
    return "negative"
