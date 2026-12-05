"""Tests for uroboros/op_computation.py: rounding_mode, division_kind, index_base, range_inclusive (L3, unit 9)."""

from operator_fixtures import expression_obligation
from uroboros.op_computation import OPERATORS
from uroboros.terms import Lit, Op, Role

OPS = {op.name: op for op in OPERATORS}


def _bodies(out):
    return [g.rival.rival.body for g in out if g.code == "generated"]


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == ["rounding_mode", "division_kind", "index_base", "range_inclusive"]
    assert all(op.family == "Computation" for op in OPERATORS)


def test_rounding_mode_gives_floor_trunc_and_round_half_up():
    ob = expression_obligation(body=Op("round", (Role("x", "float"),)))
    assert _bodies(OPS["rounding_mode"].apply(ob, {"x": "float"})) == [
        Op("floor", (Role("x", "float"),)),
        Op("trunc", (Role("x", "float"),)),
        Op("round_half_up", (Role("x", "float"),)),
    ]


def test_rounding_mode_is_inapplicable_without_a_one_argument_round():
    out = OPS["rounding_mode"].apply(expression_obligation(body=Op("round", (Role("x", "float"), Lit(1)))), {"x": "float"})
    assert [g.code for g in out] == ["inapplicable"]


def test_division_kind_swaps_true_and_floor_division_and_maps_mod_to_fmod():
    ob = expression_obligation(body=Op("eq", (Op("truediv", (Role("n", "int"), Lit(2))), Op("mod", (Role("n", "int"), Lit(3))))))
    bodies = _bodies(OPS["division_kind"].apply(ob, {"n": "int"}))
    assert Op("eq", (Op("floordiv", (Role("n", "int"), Lit(2))), Op("mod", (Role("n", "int"), Lit(3))))) in bodies
    assert Op("eq", (Op("truediv", (Role("n", "int"), Lit(2))), Op("fmod", (Role("n", "int"), Lit(3))))) in bodies


def test_division_kind_is_inapplicable_without_a_division():
    assert [g.code for g in OPS["division_kind"].apply(expression_obligation(body=Lit(True)), {})] == ["inapplicable"]


def test_index_base_shifts_the_index_of_a_list_read_both_ways():
    ob = expression_obligation(body=Op("getitem", (Role("xs", "list"), Lit(0))))
    assert _bodies(OPS["index_base"].apply(ob, {"xs": "list"})) == [
        Op("getitem", (Role("xs", "list"), Op("sub", (Lit(0), Lit(1))))),
        Op("getitem", (Role("xs", "list"), Op("add", (Lit(0), Lit(1))))),
    ]


def test_index_base_is_inapplicable_to_a_dict_read():
    ob = expression_obligation(body=Op("getitem", (Role("d", "dict"), Lit("k"))))
    assert [g.code for g in OPS["index_base"].apply(ob, {"d": "dict"})] == ["inapplicable"]


def test_range_inclusive_toggles_the_end_of_a_bounded_range():
    body = Op(
        "and",
        (Op("le", (Lit(1), Role("n", "int"))), Op("lt", (Role("n", "int"), Lit(9)))),
    )
    assert _bodies(OPS["range_inclusive"].apply(expression_obligation(body=body), {"n": "int"})) == [
        Op("and", (Op("le", (Lit(1), Role("n", "int"))), Op("le", (Role("n", "int"), Lit(9)))))
    ]


def test_range_inclusive_is_inapplicable_when_the_middle_terms_differ():
    body = Op("and", (Op("le", (Lit(1), Role("n", "int"))), Op("lt", (Role("m", "int"), Lit(9)))))
    assert [g.code for g in OPS["range_inclusive"].apply(expression_obligation(body=body), {"n": "int", "m": "int"})] == [
        "inapplicable"
    ]
