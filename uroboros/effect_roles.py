"""The roles of a method, and the checks of an effect obligation against them (docs/BUILD_SPEC.md, Phase 2M, unit 5, and M-S1;
docs/INTENT_LANGUAGE.md, State and effects).

Frozen interface (Phase 2M, unit 5):
    roles_with_state(brief, path) -> dict[str, str]: roles_for(brief.declarations, path) plus, for a method of a class with a
        known AbstractValue, its state roles (role name -> concrete sort). For the constructor's path (constructor_path) the
        class's constructor parameters plus the state roles. A path of no class with a known value: roles_for.
    check(ob, brief) -> tuple[str, str]: ("admitted", "") or a code of the checker: "unsupported_form" or "type_mismatch", with
        a detail. The rules are M-S1's (BUILD_SPEC, Phase 2M): every state read names a role of the class's abstract value at
        "before" or "after"; a state role read with no event is unsupported; at a constructor, "before" is unsupported; a
        method of a class with no known value reads no state; the two sides of eq or ne whose sorts are settled and differ are a
        type_mismatch; a history whose event is named "before" or "after" is unsupported.

Standard library only.
"""

from uroboros import operators
from uroboros.abstract_value import RESERVED_EVENTS, AbstractValue, state_roles
from uroboros.brief import Brief, roles_for
from uroboros.histories import History
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.terms import AtEvent, Apply, Comp, Lit, Op, Quant, Role, Term, at_events


def roles_with_state(brief: Brief, path: tuple[str, ...]) -> dict[str, str]:
    """The roles of a unit: its parameters and result (roles_for), with the state roles of its class's known value."""
    if path[-1:] == ("__init__",):
        class_path = path[:-1]
        roles = dict(roles_for(brief.declarations, class_path))
    else:
        class_path = path[:-1]
        roles = roles_for(brief.declarations, path)
    value = _known_value(brief, class_path)
    if value is None:
        return roles
    return {**roles, **state_roles(value)}


def check(ob: Obligation | HistoryObligation, brief: Brief) -> tuple[str, str]:
    """Admitted, or the code and detail of the first rule the obligation breaks (M-S1)."""
    if isinstance(ob, HistoryObligation):
        return _check_history(ob.history)
    unit = ob.scope.unit
    constructor = unit.path[-1:] == ("__init__",)
    value = _known_value(brief, unit.path[:-1])
    state = frozenset(role.name for role in value.roles) if value is not None else frozenset()
    for term in (ob.body, ob.applicability):
        found = _check_state_reads(term, value, state, constructor)
        if found != ("admitted", ""):
            return found
    roles = _roles_or_none(brief, unit.path)
    for term in (ob.body, ob.applicability):
        mismatch = _mismatch(term, roles)
        if mismatch is not None:
            return "type_mismatch", mismatch
    return "admitted", ""


def _known_value(brief: Brief, class_path: tuple[str, ...]) -> AbstractValue | None:
    return next((value for value in brief.abstract if value.unit == class_path and value.status == "known"), None)


def _roles_or_none(brief: Brief, path: tuple[str, ...]) -> dict[str, str]:
    """The unit's roles, or none when the path is not a declared callable (a module or a class path)."""
    try:
        return roles_with_state(brief, path)
    except KeyError:
        return {}


def _check_history(history: History) -> tuple[str, str]:
    events = [call.event for call in history.calls] + [expect.event for expect in history.expects]
    for event in events:
        if event in RESERVED_EVENTS:
            return "unsupported_form", f"the event {event} is reserved for the call under obligation"
    return "admitted", ""


def _check_state_reads(term: Term, value: AbstractValue | None, state: frozenset[str], constructor: bool) -> tuple[str, str]:
    for role, event in sorted(at_events(term)):
        if value is None or role not in state or event not in RESERVED_EVENTS:
            return "unsupported_form", f"{role} as of {event} is not a state role read"
        if constructor and event == "before":
            return "unsupported_form", f"{role} as of before at a constructor"
    plain = _plain_reads(term)
    if plain & state:
        return "unsupported_form", f"the state role {sorted(plain & state)[0]} is read with no event"
    return "admitted", ""


def _plain_reads(term: Term) -> frozenset[str]:
    """The names read as a role with no event: a Role node, or a Quant's domain (a role read)."""
    if isinstance(term, Role):
        return frozenset({term.name})
    if isinstance(term, Quant):
        return _plain_reads(term.body) | {term.domain}
    if isinstance(term, Comp):
        return _plain_reads(term.source) | _plain_reads(term.body)
    if isinstance(term, (Op, Apply)):
        return frozenset().union(frozenset(), *(_plain_reads(arg) for arg in term.args))
    return frozenset()


def _mismatch(term: Term, roles: dict[str, str]) -> str | None:
    """The detail of the first eq or ne whose two sides have settled, different sorts, else None."""
    if isinstance(term, Op) and term.name in ("eq", "ne") and len(term.args) == 2:
        left = operators.static_sort(term.args[0], roles)
        right = operators.static_sort(term.args[1], roles)
        if left is not None and right is not None and left != right:
            return f"{term.name} of {left} and {right}"
    children: tuple[Term, ...] = ()
    if isinstance(term, (Op, Apply)):
        children = term.args
    elif isinstance(term, Quant):
        children = (term.body,)
    elif isinstance(term, Comp):
        children = (term.source, term.body)
    for child in children:
        found = _mismatch(child, roles)
        if found is not None:
            return found
    return None


__all__ = ["roles_with_state", "check"]
