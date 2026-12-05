"""Computation operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 9).

Frozen interface (L3, unit 9): OPERATORS: rounding_mode, division_kind, index_base, range_inclusive (family
"Computation"). rounding_mode uses the internal floor, trunc and round_half_up; division_kind uses fmod. Standard
library only.
"""

from uroboros.operators import Generated, Operator, results, static_sort, vary_terms
from uroboros.terms import Lit, Op, Term

FAMILY = "Computation"
_DIVISION = {"truediv": "floordiv", "floordiv": "truediv", "mod": "fmod"}
_INDEXABLE = frozenset({"list", "tuple", "str"})
_ORDERING = frozenset({"lt", "le"})


def _rounding_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    if isinstance(sub, Op) and sub.name == "round" and len(sub.args) == 1:
        operand = sub.args[0]
        return tuple(Op(name, (operand,)) for name in ("floor", "trunc", "round_half_up"))
    return ()


def rounding_mode(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _rounding_fn, skipped)
    return results("rounding_mode", FAMILY, ("return",), ob, variants, skipped)


def _division_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    if isinstance(sub, Op) and sub.name in _DIVISION and len(sub.args) == 2:
        return (Op(_DIVISION[sub.name], sub.args),)
    return ()


def division_kind(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _division_fn, skipped)
    return results("division_kind", FAMILY, ("return",), ob, variants, skipped)


def _index_fn(roles: dict[str, str]):
    def fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
        if not (isinstance(sub, Op) and sub.name == "getitem" and len(sub.args) == 2):
            return ()
        sequence, index = sub.args
        if static_sort(sequence, roles) not in _INDEXABLE:
            return ()
        return (
            Op("getitem", (sequence, Op("sub", (index, Lit(1))))),
            Op("getitem", (sequence, Op("add", (index, Lit(1))))),
        )

    return fn


def index_base(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _index_fn(roles), skipped)
    return results("index_base", FAMILY, ("return",), ob, variants, skipped)


def _range_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    """and(c1, c2) with c1 = a ? m and c2 = m ? b (? is lt or le): toggles c2 between lt and le."""
    if not (isinstance(sub, Op) and sub.name == "and" and len(sub.args) == 2):
        return ()
    first, second = sub.args
    if not (_bound_pair(first, second)):
        return ()
    assert isinstance(first, Op) and isinstance(second, Op)
    if first.args[1] != second.args[0]:
        return ()
    toggled = "le" if second.name == "lt" else "lt"
    return (Op("and", (first, Op(toggled, second.args))),)


def _bound_pair(first: Term, second: Term) -> bool:
    return (
        isinstance(first, Op)
        and isinstance(second, Op)
        and first.name in _ORDERING
        and second.name in _ORDERING
        and len(first.args) == 2
        and len(second.args) == 2
    )


def range_inclusive(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _range_fn, skipped)
    return results("range_inclusive", FAMILY, ("return",), ob, variants, skipped)


OPERATORS: tuple[Operator, ...] = (
    Operator("rounding_mode", FAMILY, ("return",), rounding_mode),
    Operator("division_kind", FAMILY, ("return",), division_kind),
    Operator("index_base", FAMILY, ("return",), index_base),
    Operator("range_inclusive", FAMILY, ("return",), range_inclusive),
)
