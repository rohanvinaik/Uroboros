"""Tests for uroboros/op_domain.py: shift_boundary, negate_guard, drop_guard, change_sign (L3, unit 4)."""

from typing import cast

from operator_fixtures import expression_obligation, history_obligation

from uroboros.obligations import Obligation
from uroboros.op_domain import OPERATORS
from uroboros.operators import Generated, Rival
from uroboros.terms import Lit, Op, Role

OPS = {op.name: op for op in OPERATORS}
ROLES = {"n": "int"}


def _rival(g: Generated) -> Rival:
    return cast(Rival, g.rival)


def _obligation(g: Generated) -> Obligation:
    return cast(Obligation, _rival(g).rival)


def _codes(out):
    return [g.code for g in out]


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == ["shift_boundary", "negate_guard", "drop_guard", "change_sign"]
    assert all(op.family == "Domain, guard and polarity" for op in OPERATORS)


def test_shift_boundary_swaps_the_comparison_and_moves_the_endpoint():
    ob = expression_obligation(body=Op("lt", (Role("n", "int"), Lit(10))))
    out = OPS["shift_boundary"].apply(ob, ROLES)
    bodies = [_obligation(g).body for g in out if g.code == "generated"]
    assert Op("le", (Role("n", "int"), Lit(10))) in bodies
    assert Op("lt", (Role("n", "int"), Lit(11))) in bodies
    assert Op("lt", (Role("n", "int"), Lit(9))) in bodies
    assert all(_rival(g).footprint == ("return",) for g in out if g.code == "generated")


def test_shift_boundary_is_inapplicable_to_an_equality():
    ob = expression_obligation(body=Op("eq", (Role("n", "int"), Lit(10))))
    assert _codes(OPS["shift_boundary"].apply(ob, ROLES)) == ["inapplicable"]


def test_shift_boundary_leaves_bool_literals_alone():
    ob = expression_obligation(body=Op("lt", (Role("n", "int"), Lit(True))))
    out = OPS["shift_boundary"].apply(ob, ROLES)
    assert all(_rival(g).site != "body/1" for g in out if g.code == "generated")


def test_negate_guard_negates_the_applicability():
    ob = expression_obligation(body=Lit(True), applicability=Op("ge", (Role("n", "int"), Lit(0))))
    out = OPS["negate_guard"].apply(ob, ROLES)
    negated = [g for g in out if g.code == "generated" and _rival(g).site == "applicability"]
    assert len(negated) == 1
    assert _obligation(negated[0]).applicability == Op("not", (Op("ge", (Role("n", "int"), Lit(0))),))


def test_negate_guard_is_inapplicable_without_a_guard():
    assert _codes(OPS["negate_guard"].apply(expression_obligation(body=Lit(True)), ROLES)) == ["inapplicable"]


def test_drop_guard_makes_the_applicability_always():
    ob = expression_obligation(body=Lit(True), applicability=Op("ge", (Role("n", "int"), Lit(0))))
    out = OPS["drop_guard"].apply(ob, ROLES)
    assert _codes(out) == ["generated"]
    assert _obligation(out[0]).applicability == Lit(True)


def test_drop_guard_is_inapplicable_without_a_guard():
    assert _codes(OPS["drop_guard"].apply(expression_obligation(body=Lit(True)), ROLES)) == ["inapplicable"]


def test_change_sign_gives_the_other_two_signs_of_a_required_obligation():
    ob = expression_obligation(body=Lit(True), sign="required")
    out = OPS["change_sign"].apply(ob, ROLES)
    assert sorted(_obligation(g).sign for g in out) == ["forbidden", "permitted"]
    assert all(_rival(g).footprint == ("return", "raise") for g in out)


def test_change_sign_is_inapplicable_to_an_open_obligation():
    ob = expression_obligation(body=Lit(True), sign="open")
    assert _codes(OPS["change_sign"].apply(ob, ROLES)) == ["inapplicable"]


def test_change_sign_applies_to_a_history_obligation():
    ob = history_obligation(sign="forbidden")
    out = OPS["change_sign"].apply(ob, {"store": "DocStore"})
    assert sorted(_obligation(g).sign for g in out) == ["permitted", "required"]


def test_shift_boundary_acts_on_a_comparison_of_an_abs_expression():
    ob = expression_obligation(body=Op("le", (Op("abs", (Role("n", "int"),)), Lit(3))))
    out = OPS["shift_boundary"].apply(ob, ROLES)
    assert [g.code for g in out] == ["generated"] * 3
    assert Op("lt", (Op("abs", (Role("n", "int"),)), Lit(3))) in [_obligation(g).body for g in out]


def test_shift_boundary_acts_on_a_comparison_of_an_addition():
    ob = expression_obligation(body=Op("lt", (Op("add", (Role("n", "int"), Lit(1))), Lit(5))))
    out = OPS["shift_boundary"].apply(ob, ROLES)
    assert [g.code for g in out] == ["generated"] * 3
    sites = sorted(_rival(g).site for g in out)
    assert sites == ["body", "body/1", "body/1"]


def test_shift_boundary_swaps_a_float_comparison_but_moves_no_float_endpoint():
    ob = expression_obligation(body=Op("lt", (Op("add", (Role("x", "float"), Lit(1.0))), Lit(5.0))))
    out = OPS["shift_boundary"].apply(ob, {"x": "float"})
    assert [g.code for g in out] == ["generated"]
    assert _rival(out[0]).site == "body"


def test_shift_boundary_swaps_gt_and_ge_and_moves_the_endpoint():
    ob = expression_obligation(body=Op("gt", (Role("n", "int"), Lit(3))))
    out = OPS["shift_boundary"].apply(ob, ROLES)
    bodies = [_obligation(g).body for g in out]
    assert len(bodies) == 3
    assert Op("ge", (Role("n", "int"), Lit(3))) in bodies
    assert Op("gt", (Role("n", "int"), Lit(4))) in bodies
    assert Op("gt", (Role("n", "int"), Lit(2))) in bodies
    ob2 = expression_obligation(body=Op("ge", (Role("n", "int"), Lit(3))))
    assert Op("gt", (Role("n", "int"), Lit(3))) in [_obligation(g).body for g in OPS["shift_boundary"].apply(ob2, ROLES)]


def test_negate_guard_wraps_an_ifelse_condition():
    body = Op("ifelse", (Op("lt", (Role("n", "int"), Lit(1))), Lit(1), Lit(2)))
    out = OPS["negate_guard"].apply(expression_obligation(body=body), ROLES)
    assert _codes(out) == ["generated"]
    assert _rival(out[0]).site == "body/0"
    assert _obligation(out[0]).body == Op(
        "ifelse", (Op("not", (Op("lt", (Role("n", "int"), Lit(1))),)), Lit(1), Lit(2))
    )
