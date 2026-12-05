"""Selection and tie operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 8).

Frozen interface (L3, unit 8): OPERATORS: direction, objective, tie_rule, infeasible_outcome (family "Selection and
ties"). direction swaps min and max. objective, tie_rule and infeasible_outcome are unsupported until the language
states a selection relation. Standard library only.
"""

from uroboros.operators import Generated, Operator, results, unsupported, vary_terms
from uroboros.terms import Op, Term

FAMILY = "Selection and ties"
_DIRECTION = {"min": "max", "max": "min"}
_SELECTION_REASON = "needs a stated selection relation"


def _direction_fn(root: Term, path: tuple[int, ...], sub: Term) -> tuple[Term, ...]:
    if isinstance(sub, Op) and sub.name in _DIRECTION:
        return (Op(_DIRECTION[sub.name], sub.args),)
    return ()


def direction(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    skipped: list[str] = []
    variants = vary_terms(ob, _direction_fn, skipped)
    return results("direction", FAMILY, ("return",), ob, variants, skipped)


def objective(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("objective", ob, _SELECTION_REASON)


def tie_rule(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("tie_rule", ob, _SELECTION_REASON)


def infeasible_outcome(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("infeasible_outcome", ob, _SELECTION_REASON)


OPERATORS: tuple[Operator, ...] = (
    Operator("direction", FAMILY, ("return",), direction),
    Operator("objective", FAMILY, ("return",), objective),
    Operator("tie_rule", FAMILY, ("return",), tie_rule),
    Operator("infeasible_outcome", FAMILY, ("return",), infeasible_outcome),
)
