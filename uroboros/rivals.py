"""The rival generator: every operator over every checked obligation (docs/SEMANTIC_OPERATORS.md, Realization;
docs/BUILD_SPEC.md, L3, unit 11).

Frozen interface (L3, unit 11):
    registry() -> tuple[operators.Operator, ...]: the OPERATORS of the eight operator modules, in table order.
    generate(obligations, brief) -> tuple[operators.Generated, ...]: for each obligation whose status is not
        "proposed" (rivals are generated only for checked readings: known or interpolated), each operator's results
        over role_table(obligation, brief), in obligation then registry order. An operator over state that is contextual is given the
        operators.Context (the obligations and the brief) as well.
Standard library only.
"""

from uroboros import op_binding, op_composition, op_computation, op_domain, op_effects, op_identity, op_outcome
from uroboros import op_selection
from uroboros.operators import Context, Generated, Operator, role_table

_MODULES = (
    op_binding,
    op_domain,
    op_outcome,
    op_identity,
    op_effects,
    op_selection,
    op_computation,
    op_composition,
)


def registry() -> tuple[Operator, ...]:
    return tuple(operator for module in _MODULES for operator in module.OPERATORS)


def generate(obligations: tuple, brief) -> tuple[Generated, ...]:
    operators = registry()
    context = Context(tuple(obligations), brief)
    out: list[Generated] = []
    for ob in obligations:
        if ob.status == "proposed":
            continue
        roles = role_table(ob, brief)
        for operator in operators:
            out.extend(operator.apply(ob, roles, context) if operator.contextual else operator.apply(ob, roles))
    return tuple(out)
