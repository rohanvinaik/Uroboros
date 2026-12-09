"""Scoped obligations (docs/INTENT_LANGUAGE.md, Obligations; docs/BUILD_SPEC.md, L1).

Frozen interface (L1, unit 5):
    SIGNS = ("required", "forbidden", "permitted", "open").
    STATUSES = ("proposed", "interpolated", "known"), weakest first.
    AUTHORITIES = ("brief", "person", "operator", "frame_default").
    Provenance(authority, span): span is a half-open character span of the brief, or None.
    Obligation(id, sign, body, scope, status, provenance, applicability=Lit(True)): frozen dataclass.
        ValueError for an unknown sign, status or authority; for status "interpolated" with an authority other
        than "person", "operator" or "frame_default" (the person, or an operator answering in their place, with that authority
        recorded: the lead's decision; a frame default, Phase 2M, which has no span) unless it is "brief" with a half-open span
        (Phase 2L, unit 12, the lead's decision, 2026-12-09: a premise stated in the brief whose derivation rests on a default is
        interpolated, its weakest support; is_default stays true only for frame_default); and for status "known" with authority "brief" unless the span is a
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
from uroboros.terms import Lit, Op, Role, Term, at_events, free_roles, substitute_role

if TYPE_CHECKING:  # annotation only: separators imports this module, so it is not imported at run time here
    from uroboros import separators

SIGNS: tuple[str, ...] = ("required", "forbidden", "permitted", "open")
STATUSES: tuple[str, ...] = ("proposed", "interpolated", "known")
AUTHORITIES: tuple[str, ...] = ("brief", "person", "operator", "frame_default")
# The authority of a frame default (Phase 2M, design item 6): interpolated, with no span; nothing else may promote it.
FRAME_DEFAULT = "frame_default"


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
    if status == "interpolated" and provenance.authority not in ("person", "operator", FRAME_DEFAULT) \
            and not (provenance.authority == "brief" and _valid_span(provenance.span)):
        raise ValueError("an interpolated obligation needs the person's, the operator's or a frame default's adoption, "
                         "or the brief's with a span (a premise stated in the brief that rests on a default)")
    if provenance.authority == FRAME_DEFAULT and (status != "interpolated" or provenance.span is not None):
        raise ValueError("a frame default is interpolated, with no span")
    if status == "known" and provenance.authority == "brief" and not _valid_span(provenance.span):
        raise ValueError("a known obligation from the brief needs a span with 0 <= start < end")


def is_default(ob: "Obligation | HistoryObligation") -> bool:
    """Whether the obligation is a frame default (Phase 2M, unit 4)."""
    return ob.provenance.authority == FRAME_DEFAULT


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


@dataclass(frozen=True)
class Collision:
    pin: Obligation
    members: tuple[Obligation, ...]
    result: Role
    x: Term
    r: Term
    nearest: Term | None


# Bounds the nearest value is built from, with the op read the other way round, and the result sorts each allows.
_REVERSED_BOUND = {"ge": "le", "le": "ge", "gt": "lt", "lt": "gt"}
_NEAREST_SORTS = {"ge": ("int", "float"), "le": ("int", "float"), "gt": ("int",), "lt": ("int",)}


def collision_region(members: tuple[Obligation, ...], inputs: tuple[str, ...], result: Role,
                     witness: dict[str, object]) -> Collision | None:
    """The collision region R = not other[result := e] by substitution (Phase 2S, unit 3; the lead's construction).

    None unless the group has a pinning premise (required, known or interpolated, body `result == e` either way round,
    e reading only the inputs and no event), and the other premises' claim, with the result replaced by e, reads only
    the inputs and is True at the witness's negation (the witness lies in R). `nearest` is the minimal yield's value,
    None unless the one other premise is a plain bound on the result (see _nearest).
    """
    if len(members) < 2:
        return None
    found = _pinning_premise(members, inputs, result)
    if found is None:
        return None
    pin, e = found
    others = tuple(m for m in members if m is not pin)
    claims = tuple(substitute_role(claim(m), result.name, e) for m in others)
    x = claims[0] if len(claims) == 1 else Op("and", claims)
    if not free_roles(x) <= set(inputs) or not _before_only(x):
        return None
    r = Op("not", (x,))
    if evaluate(r, witness) is not True:
        return None
    return Collision(pin, members, result, x, r, _nearest(others, e, inputs, result))


def _before_only(term: Term) -> bool:
    """The term reads no role as of any event but `before`: at a state probe the state before the call is part of the input (Phase 2M, the lead's
    decision, 2026-12-08), so a role read at before is an input whose name the caller lists with the parameters'."""
    return all(event == "before" for _role, event in at_events(term))


def _pinned_value(ob: Obligation, result: Role) -> Term | None:
    """The e of a premise whose body is `result == e` or `e == result`, else None."""
    body = ob.body
    if not (isinstance(body, Op) and body.name == "eq"):
        return None
    left, right = body.args
    if left == result:
        return right
    if right == result:
        return left
    return None


def _pinning_premise(members: tuple[Obligation, ...], inputs: tuple[str, ...],
                     result: Role) -> tuple[Obligation, Term] | None:
    """The first required, known or interpolated premise that pins the result to an e reading only the inputs, as
    (premise, e)."""
    for m in members:
        if m.sign != "required" or m.status not in ("known", "interpolated"):
            continue
        e = _pinned_value(m, result)
        if e is not None and free_roles(e) <= set(inputs) and _before_only(e):
            return m, e
    return None


def _bound(body: Term, result: Role) -> tuple[str, Term] | None:
    """(op, c) when the body is `result op c` for a bound op, read with op reversed when the result is on the right."""
    if not (isinstance(body, Op) and body.name in _REVERSED_BOUND and len(body.args) == 2):
        return None
    left, right = body.args
    if left == result:
        return body.name, right
    if right == result:
        return _REVERSED_BOUND[body.name], left
    return None


def _nearest(others: tuple[Obligation, ...], e: Term, inputs: tuple[str, ...], result: Role) -> Term | None:
    """The minimal yield's value: the value the other premise allows nearest to e (None unless every condition holds).

    The one other premise must be required, known or interpolated, always applicable, and a bound `result op c` with c
    reading only the inputs and no event; a strict bound needs an int result, and ge and le need an int or float one.
    The value is max(e, c) for ge, min(e, c) for le, max(e, c + 1) for gt and min(e, c - 1) for lt.
    """
    if len(others) != 1:
        return None
    (o,) = others
    if o.sign != "required" or o.status not in ("known", "interpolated") or o.applicability != Lit(True):
        return None
    bound = _bound(o.body, result)
    if bound is None:
        return None
    op, c = bound
    if not free_roles(c) <= set(inputs) or at_events(c) or result.sort not in _NEAREST_SORTS[op]:
        return None
    if op == "ge":
        return Op("max", (e, c))
    if op == "le":
        return Op("min", (e, c))
    if op == "gt":
        return Op("max", (e, Op("add", (c, Lit(1)))))
    return Op("min", (e, Op("sub", (c, Lit(1)))))
