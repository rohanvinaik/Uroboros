"""Composition and interface operators (docs/SEMANTIC_OPERATORS.md, Realization; docs/BUILD_SPEC.md, L3, unit 10).

Frozen interface (L3, unit 10): OPERATORS: move_owner, interface_assumption, effect_owner (family "Composition and
interface"). All three are unsupported in this phase: they need the multi-module phase (L8). Standard library only.
"""

from uroboros.operators import Generated, Operator, unsupported

FAMILY = "Composition and interface"
_REASON = "multi-module phase (L8)"


def move_owner(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("move_owner", ob, _REASON)


def interface_assumption(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("interface_assumption", ob, _REASON)


def effect_owner(ob, roles: dict[str, str]) -> tuple[Generated, ...]:
    return unsupported("effect_owner", ob, _REASON)


OPERATORS: tuple[Operator, ...] = (
    Operator("move_owner", FAMILY, (), move_owner),
    Operator("interface_assumption", FAMILY, (), interface_assumption),
    Operator("effect_owner", FAMILY, (), effect_owner),
)
