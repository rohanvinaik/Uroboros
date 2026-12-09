"""The frame default and its suspension (docs/BUILD_SPEC.md, Phase 2M, unit 6, design items 6 and 9; docs/INTENT_LANGUAGE.md, State
and effects). Rohan, 2026-12-08, on the frame: "Let's go with A for now, see how it works".

Frozen interface (Phase 2M, unit 6; pure):
    SOURCE = "frame_default": the code source of the default's two codes (codes.TABLE).
    Suspension(default_id, defeaters, origin): frozen. defeaters: the other deciding ids; origin: "premises", "example" or "answer"
        (ValueError otherwise).
    Settled(premises, suspended): frozen. premises: the premises without the suspended defaults; suspended: Suspensions, in the
        order of the ids.
    defaults(brief, known) -> tuple[Obligation, ...]: for each known abstract value, each declared method of its class other than
        __init__ (the declarations' order) and each of its roles (the value's order): a gap default, body after.r == before.r, and
        a pointwise default for each required obligation of the form after.r[k] == v. known: the Obligations whose status is known
        or interpolated and whose authority is not frame_default; any other is ignored, a proposed abstract value gives none. A default among
        them is a suspended one (sign open; TrialLedger: conflicting defaults are suspended and reported) or a rival made of one: its id is left out.
    settle(premises, deciding_of, origin) -> Settled: while deciding_of(premises) holds a frame default, every frame default in it
        is suspended together, none chosen by its position, and the premises are decided again without them.
    code_of(default_id, settled) -> "suspended" or "standing".

A default is status interpolated, authority frame_default, with no span, required, scoped to the method. It is a pure function
of the known set and is recomputed whenever the set changes; nothing persists it and nothing promotes it.

Dependencies: abstract_value, brief, obligations, scope, terms. Standard library only.
"""

from dataclasses import dataclass
from typing import Callable

from uroboros import obligations, scope
from uroboros.abstract_value import AbstractValue
from uroboros.brief import Brief
from uroboros.obligations import FRAME_DEFAULT, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Term, at_events

SOURCE = "frame_default"
ORIGINS: tuple[str, ...] = ("premises", "example", "answer")


@dataclass(frozen=True)
class Suspension:
    default_id: str
    defeaters: tuple[str, ...]
    origin: str

    def __post_init__(self):
        if self.origin not in ORIGINS:
            raise ValueError(f"unknown origin: {self.origin}")


@dataclass(frozen=True)
class Settled:
    premises: tuple[Obligation, ...]
    suspended: tuple[Suspension, ...]


# The defaults.

def defaults(brief: Brief, known: tuple[Obligation, ...]) -> tuple[Obligation, ...]:
    """Every default of the known set, in the declarations' order of methods and the abstract value's order of roles."""
    standing = tuple(sorted((ob for ob in known if _counts(ob)), key=lambda ob: ob.id))
    # A default among the known set is a suspended one (sign open) or a rival made of one (its id carries ~<n>): the default is left out.
    suspended = {ob.id.split("~")[0] for ob in known if isinstance(ob, Obligation) and obligations.is_default(ob)
                 and (ob.sign == "open" or "~" in ob.id)}
    found: list[Obligation] = []
    for value in brief.abstract:
        if value.status != "known":
            continue
        for path in _methods(brief, value):
            found.extend(_of_method(value, path, standing))
    return tuple(ob for ob in found if ob.id not in suspended)


def _counts(ob: object) -> bool:
    """Whether the premise is an Obligation the defaults read: known or interpolated, and not itself a default."""
    return isinstance(ob, Obligation) and ob.status in ("known", "interpolated") and not obligations.is_default(ob)


def _methods(brief: Brief, value: AbstractValue) -> tuple[tuple[str, ...], ...]:
    return tuple(c.path for c in brief.declarations.callables
                 if c.kind == "method" and c.path[:-1] == value.unit and c.path[-1] != "__init__")


def _of_method(value: AbstractValue, path: tuple[str, ...], known: tuple[Obligation, ...]) -> list[Obligation]:
    context = Unit("method", path)
    found: list[Obligation] = []
    for role in value.roles:
        named = tuple(ob for ob in known if scope.applies(ob.scope, context) and _names_after(ob, role.name))
        gap = _gap(path, role.name, named)
        if gap is not None:
            found.append(gap)
        found.extend(_pointwise(path, role.name, named))
    return found


def _names_after(ob: Obligation, role: str) -> bool:
    """Whether the body or the applicability reads the role as of after. at_events, never free_roles, which merges before and after."""
    return (role, "after") in at_events(ob.body) | at_events(ob.applicability)


def _identifier(path: tuple[str, ...], role: str) -> str:
    return f"frame:{'.'.join(path)}:{role}"


def _provenance() -> Provenance:
    return Provenance(FRAME_DEFAULT, None)


def _gap(path: tuple[str, ...], role: str, named: tuple[Obligation, ...]) -> Obligation | None:
    """The default over what the sentences leave unsaid: the role is unchanged where no obligation naming its after applies."""
    if any(ob.applicability == Lit(True) for ob in named):
        return None
    nots = tuple(Op("not", (ob.applicability,)) for ob in named)
    applicability: Term = Lit(True) if not nots else nots[0] if len(nots) == 1 else Op("and", nots)
    body = Op("eq", (AtEvent(role, "after"), AtEvent(role, "before")))
    return Obligation(_identifier(path, role), "required", body, Scope(Unit("method", path)), "interpolated", _provenance(),
                      applicability)


def _pointwise(path: tuple[str, ...], role: str, named: tuple[Obligation, ...]) -> list[Obligation]:
    found: list[Obligation] = []
    for ob in named:
        if ob.sign != "required":
            continue
        key = _pointwise_key(ob.body, role)
        if key is None:
            continue
        before, after = AtEvent(role, "before"), AtEvent(role, "after")
        kept = Op("ifelse", (Op("in", (key, before)), Op("delete", (before, key)), before))
        body = Op("eq", (Op("delete", (after, key)), kept))
        found.append(Obligation(f"{_identifier(path, role)}:pointwise:{ob.id}", "required", body, Scope(Unit("method", path)),
                                "interpolated", _provenance(), ob.applicability))
    return found


def _pointwise_key(body: Term, role: str) -> Term | None:
    """k when the body is eq(getitem(after.role, k), v), in either order; else None."""
    if not (isinstance(body, Op) and body.name == "eq"):
        return None
    for side in body.args:
        if isinstance(side, Op) and side.name == "getitem" and side.args[0] == AtEvent(role, "after"):
            return side.args[1]
    return None


# Suspension.

def settle(premises: tuple[Obligation, ...], deciding_of: Callable[[tuple[Obligation, ...]], tuple[str, ...]], origin: str) -> Settled:
    """Suspend every default of a minimal contradiction together, and decide again, until the contradiction holds none."""
    if origin not in ORIGINS:
        raise ValueError(f"unknown origin: {origin}")
    current = tuple(premises)
    suspended: list[Suspension] = []
    while True:
        ids = tuple(deciding_of(current))
        defaults_in = tuple(i for i in ids if any(ob.id == i and obligations.is_default(ob) for ob in current))
        if not defaults_in:
            return Settled(current, tuple(suspended))
        others = tuple(i for i in ids if i not in defaults_in)
        for given in defaults_in:
            together = tuple(i for i in defaults_in if i != given)
            suspended.append(Suspension(given, others + together, origin))
        current = tuple(ob for ob in current if ob.id not in defaults_in)


def code_of(default_id: str, settled: Settled) -> str:
    """The code of a default: suspended if the settling removed it, else standing."""
    return "suspended" if any(s.default_id == default_id for s in settled.suspended) else "standing"
