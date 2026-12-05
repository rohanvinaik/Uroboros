"""Binding and reference operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 3).

Frozen interface (L3, unit 3): OPERATORS: swap_operands, substitute_role, rebind_event (family "Binding and
reference"). Each apply(obligation, roles) follows the realization table; the rival changes only its own site.
Standard library only.
"""

from uroboros import obligations
from uroboros.operators import Generated, Operator, results, static_sort, vary_terms
from uroboros.terms import Op, Role, Term

FAMILY = "Binding and reference"
_SWAPPABLE = frozenset({"sub", "truediv", "floordiv", "mod", "lt", "le", "gt", "ge"})


def _swap_fn(roles: dict[str, str]):
    def fn(term: Term, path, sub: Term) -> tuple[Term, ...]:
        if not (isinstance(sub, Op) and sub.name in _SWAPPABLE and len(sub.args) == 2):
            return ()
        first, second = sub.args
        sort = static_sort(first, roles)
        if sort is None or sort != static_sort(second, roles):
            return ()
        return (Op(sub.name, (second, first)),)

    return fn


def swap_operands(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _swap_fn(roles), skipped)
    return results("swap_operands", FAMILY, ("return",), ob, variants, skipped)


def _substitute_fn(roles: dict[str, str]):
    def fn(term: Term, path, sub: Term) -> tuple[Term, ...]:
        if not isinstance(sub, Role):
            return ()
        sort = roles.get(sub.name, sub.sort)
        return tuple(Role(name, other) for name, other in roles.items() if name != sub.name and other == sort)

    return fn


def substitute_role(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _substitute_fn(roles), skipped)
    return results("substitute_role", FAMILY, ("return",), ob, variants, skipped)


def _rebind_fn(ob: obligations.HistoryObligation):
    """Rebinds a role that is the result of call ei to the result of another call ej of the same method on the same
    receiver. Each ej is one replacement."""
    calls = ob.history.calls
    result_call = {call.result: index for index, call in enumerate(calls) if call.result is not None}

    def fn(term: Term, path, sub: Term) -> tuple[Term, ...]:
        if not isinstance(sub, Role) or sub.name not in result_call:
            return ()
        here = calls[result_call[sub.name]]
        return tuple(
            Role(other.result, sub.sort)
            for other in calls
            if other.event != here.event
            and other.result is not None
            and other.name == here.name
            and other.receiver == here.receiver
        )

    return fn


def rebind_event(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    if not isinstance(ob, obligations.HistoryObligation):
        return results("rebind_event", FAMILY, ("later_read",), ob, ())
    skipped: list[str] = []
    variants = vary_terms(ob, _rebind_fn(ob), skipped)
    return results("rebind_event", FAMILY, ("later_read",), ob, variants, skipped)


OPERATORS: tuple[Operator, ...] = (
    Operator("swap_operands", FAMILY, ("return",), swap_operands),
    Operator("substitute_role", FAMILY, ("return",), substitute_role),
    Operator("rebind_event", FAMILY, ("later_read",), rebind_event),
)
