"""Domain, guard and polarity operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 4).

Frozen interface (L3, unit 4): OPERATORS: shift_boundary, negate_guard, drop_guard, change_sign (family "Domain,
guard and polarity"). Each apply(obligation, roles) follows the realization table. An int endpoint is an int
(not bool) literal operand of an ordering comparison (lt, le, gt, ge); shift_boundary acts on the comparison's
operands only when their static sort is ordered. Standard library only.
"""

import dataclasses

from uroboros import obligations, values
from uroboros.operators import Generated, Operator, results, static_sort, term_at, vary_terms
from uroboros.terms import Lit, Op, Term

Variant = tuple[str, str, object]

FAMILY = "Domain, guard and polarity"
_BOUNDARY_SWAP = {"lt": "le", "le": "lt", "gt": "ge", "ge": "gt"}
_ORDERING = frozenset(_BOUNDARY_SWAP)
_SIGNS_CHANGEABLE = ("required", "forbidden", "permitted")


def _ordered(sort: str | None) -> bool:
    return sort is not None and sort in values.SORTS and values.has_property(sort, "ordered")


def _ordered_comparison(term: Op, roles: dict[str, str]) -> bool:
    if term.name not in _ORDERING or len(term.args) != 2:
        return False
    return _ordered(static_sort(term.args[0], roles)) and _ordered(static_sort(term.args[1], roles))


def _boundary_fn(roles: dict[str, str]):
    def fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
        if isinstance(sub, Op) and sub.name in _BOUNDARY_SWAP and _ordered_comparison(sub, roles):
            return (Op(_BOUNDARY_SWAP[sub.name], sub.args),)
        if isinstance(sub, Lit) and isinstance(sub.value, int) and not isinstance(sub.value, bool):
            if path and _is_ordering_operand(root, path, roles):
                return (Lit(sub.value + 1), Lit(sub.value - 1))
        return ()

    return fn


def _is_ordering_operand(root: Term, path: tuple[int, ...], roles: dict[str, str]) -> bool:
    parent = term_at(root, path[:-1])
    return isinstance(parent, Op) and _ordered_comparison(parent, roles)


def shift_boundary(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _boundary_fn(roles), skipped)
    return results("shift_boundary", FAMILY, ("return",), ob, variants, skipped)


def _is_guarded(ob) -> bool:
    return isinstance(ob, obligations.Obligation) and ob.applicability != Lit(True)


def _negate_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    """Wraps an ifelse condition (the first argument of an ifelse) in not."""
    if not path or path[-1] != 0:
        return ()
    parent = term_at(root, path[:-1])
    if isinstance(parent, Op) and parent.name == "ifelse":
        return (Op("not", (sub,)),)
    return ()


def negate_guard(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    variants: tuple[Variant, ...] = ()
    if _is_guarded(ob):
        negated = Op("not", (ob.applicability,))
        variants = (("applicability", "applicability: negated", dataclasses.replace(ob, applicability=negated)),)
    skipped: list[str] = []
    variants = variants + vary_terms(ob, _negate_fn, skipped)
    return results("negate_guard", FAMILY, ("return",), ob, variants, skipped)


def drop_guard(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    variants: tuple[Variant, ...] = ()
    if _is_guarded(ob):
        variants = (
            ("applicability", "applicability: dropped (always)", dataclasses.replace(ob, applicability=Lit(True))),
        )
    return results("drop_guard", FAMILY, ("return",), ob, variants)


def change_sign(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    variants: tuple[Variant, ...] = ()
    if ob.sign in _SIGNS_CHANGEABLE:
        variants = tuple(
            ("sign", f"sign: {ob.sign} -> {other}", dataclasses.replace(ob, sign=other))
            for other in _SIGNS_CHANGEABLE
            if other != ob.sign
        )
    return results("change_sign", FAMILY, ("return", "raise"), ob, variants)


OPERATORS: tuple[Operator, ...] = (
    Operator("shift_boundary", FAMILY, ("return",), shift_boundary),
    Operator("negate_guard", FAMILY, ("return",), negate_guard),
    Operator("drop_guard", FAMILY, ("return",), drop_guard),
    Operator("change_sign", FAMILY, ("return", "raise"), change_sign),
)
