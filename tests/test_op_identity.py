"""Tests for uroboros/op_identity.py: count_unit, identity_key, vary_quantifier, alias_or_copy, output_order (L3, unit 6)."""

from typing import cast

from operator_fixtures import expression_obligation

from uroboros.obligations import Obligation
from uroboros.op_identity import OPERATORS
from uroboros.operators import Generated, Rival
from uroboros.terms import Lit, Op, Quant, Role, Var

OPS = {op.name: op for op in OPERATORS}


def _rival(g: Generated) -> Rival:
    return cast(Rival, g.rival)


def _obligation(g: Generated) -> Obligation:
    return cast(Obligation, _rival(g).rival)


def _codes(out):
    return [g.code for g in out]


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == [
        "count_unit",
        "identity_key",
        "vary_quantifier",
        "alias_or_copy",
        "output_order",
    ]
    assert all(op.family == "Identity and multiplicity" for op in OPERATORS)


def test_count_unit_counts_distinct_values():
    ob = expression_obligation(body=Op("eq", (Op("len", (Role("xs", "list"),)), Lit(2))))
    out = OPS["count_unit"].apply(ob, {"xs": "list"})
    assert [_obligation(g).body for g in out if g.code == "generated"] == [
        Op("eq", (Op("len", (Op("distinct", (Role("xs", "list"),)),)), Lit(2)))
    ]


def test_count_unit_counts_occurrences_when_the_obligation_counts_distinct_values():
    ob = expression_obligation(body=Op("eq", (Op("len", (Op("distinct", (Role("xs", "list"),)),)), Lit(2))))
    out = OPS["count_unit"].apply(ob, {"xs": "list"})
    assert [_obligation(g).body for g in out if g.code == "generated"] == [
        Op("eq", (Op("len", (Role("xs", "list"),)), Lit(2)))
    ]  # one rival: len(distinct(distinct(xs))) would be the same reading


def test_count_unit_is_inapplicable_without_a_length():
    assert _codes(OPS["count_unit"].apply(expression_obligation(body=Lit(True)), {})) == ["inapplicable"]


def test_identity_key_is_unsupported_with_its_reason():
    out = OPS["identity_key"].apply(expression_obligation(), {})
    assert [(g.code, g.detail) for g in out] == [("unsupported", "the language declares no keys yet")]


def test_vary_quantifier_flips_all_and_any_and_reports_the_ever_added_case():
    body = Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0))))
    out = OPS["vary_quantifier"].apply(expression_obligation(body=body), {"xs": "list"})
    assert [cast(Quant, _obligation(g).body).kind for g in out if g.code == "generated"] == ["any"]
    unsupported = [g for g in out if g.code == "unsupported"]
    assert len(unsupported) == 1 and "over every member ever added" in unsupported[0].detail


def test_vary_quantifier_is_inapplicable_without_a_quantifier():
    assert _codes(OPS["vary_quantifier"].apply(expression_obligation(body=Lit(True)), {})) == ["inapplicable"]


def test_alias_or_copy_is_unsupported_with_its_reason():
    out = OPS["alias_or_copy"].apply(expression_obligation(), {})
    assert [(g.code, g.detail) for g in out] == [("unsupported", "histories carry no handle writes yet")]


def test_output_order_drops_a_sort_and_sorts_both_sides_of_a_list_equality():
    body = Op("eq", (Op("sorted", (Role("xs", "list"),)), Role("ys", "list")))
    out = OPS["output_order"].apply(expression_obligation(body=body), {"xs": "list", "ys": "list"})
    bodies = [_obligation(g).body for g in out if g.code == "generated"]
    assert Op("eq", (Op("sorted", (Op("sorted", (Role("xs", "list"),)),)), Op("sorted", (Role("ys", "list"),)))) in bodies
    assert Op("eq", (Role("xs", "list"), Role("ys", "list"))) in bodies


def test_vary_quantifier_flips_any_to_all_inside_a_history():
    from operator_fixtures import history_obligation

    from uroboros.histories import Call, Expect, History
    from uroboros.obligations import HistoryObligation
    from uroboros.terms import Quant as Q

    base = history_obligation()
    term = Q("any", "v", "xs", Op("gt", (Var("v"), Lit(0))))
    ob = HistoryObligation(
        "hq",
        "required",
        History((Call("e0", None, "DocStore", (), (), "store"),), (Expect("e0", "assert", term=term),)),
        (("xs", "list"),),
        (("xs", [1]),),
        base.scope,
        "known",
        base.provenance,
    )
    out = OPS["vary_quantifier"].apply(ob, {"xs": "list"})
    generated = [g for g in out if g.code == "generated"]
    assert [cast(Quant, cast(HistoryObligation, _obligation(g)).history.expects[0].term).kind for g in generated] == ["all"]
    assert [g.code for g in out if g.code == "unsupported"] == ["unsupported"]
