"""Tests for uroboros/rivals.py: the registry and the generator over checked obligations (L3, unit 11)."""

import dataclasses
import re
from pathlib import Path

from operator_fixtures import brief, expression_obligation, history_obligation
from uroboros.operators import Rival
from uroboros.rivals import generate, registry
from uroboros.terms import Lit, Op, Role

DOCS = Path(__file__).resolve().parent.parent / "docs" / "SEMANTIC_OPERATORS.md"
EXPECTED = {
    "swap_operands", "substitute_role", "rebind_event",
    "shift_boundary", "negate_guard", "drop_guard", "change_sign",
    "return_or_raise", "exception_class", "exact_type", "result_relation",
    "count_unit", "identity_key", "vary_quantifier", "alias_or_copy", "output_order",
    "drop_effect", "effect_on_refusal", "reorder_effect", "effect_target", "return_phase", "repeat_policy",
    "direction", "objective", "tie_rule", "infeasible_outcome",
    "rounding_mode", "division_kind", "index_base", "range_inclusive",
    "move_owner", "interface_assumption", "effect_owner",
}


def test_registry_has_each_operator_of_the_families_exactly_once():
    names = [op.name for op in registry()]
    assert len(names) == len(set(names)) == 33
    assert set(names) == EXPECTED


def test_each_registry_name_is_named_in_the_spec_families():
    text = DOCS.read_text(encoding="utf-8")
    families = text.split("### The backstop")[0]
    for name in EXPECTED:
        assert re.search(rf"`{name}`", families), name


def test_generate_gives_rivals_from_binding_domain_outcome_and_the_unsupported_entries():
    obligation = expression_obligation(
        body=Op("lt", (Role("n", "int"), Lit(10))),
        applicability=Op("ge", (Role("n", "int"), Lit(0))),
    )
    history = history_obligation()
    out = generate((obligation, history), brief())
    operators_with_rivals = {g.operator for g in out if g.code == "generated"}
    assert {"substitute_role", "shift_boundary", "exact_type"} <= operators_with_rivals
    unsupported = {g.operator for g in out if g.code == "unsupported"}
    assert {"identity_key", "alias_or_copy", "objective", "tie_rule", "infeasible_outcome"} <= unsupported
    assert {"move_owner", "interface_assumption", "effect_owner"} <= unsupported
    assert all(isinstance(g.rival, Rival) for g in out if g.code == "generated")


def test_generate_skips_proposed_obligations():
    checked = expression_obligation(body=Op("lt", (Role("n", "int"), Lit(10))), oid="p1")
    proposed = dataclasses.replace(checked, status="proposed")
    assert generate((proposed,), brief()) == ()


def test_every_generated_code_is_an_operator_generator_code():
    from uroboros import codes

    obligation = expression_obligation(body=Op("lt", (Role("n", "int"), Lit(10))))
    out = generate((obligation, history_obligation()), brief())
    assert {g.code for g in out} <= set(codes.codes_of("operator_generator"))
