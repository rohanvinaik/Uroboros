"""Tests for uroboros/op_binding.py: swap_operands, substitute_role, rebind_event (L3, unit 3)."""

from typing import cast

from operator_fixtures import brief, expression_obligation, history_obligation, relation_term
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.op_binding import OPERATORS
from uroboros.operators import Rival, role_table
from uroboros.terms import Lit, Op, Role

OPS = {op.name: op for op in OPERATORS}
ROLES_INT = {"n": "int", "m": "int"}


def _codes(out):
    return [g.code for g in out]


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == ["swap_operands", "substitute_role", "rebind_event"]
    assert all(op.family == "Binding and reference" for op in OPERATORS)


def test_swap_operands_swaps_two_same_sort_operands():
    ob = expression_obligation(body=Op("sub", (Role("n", "int"), Role("m", "int"))))
    out = OPS["swap_operands"].apply(ob, ROLES_INT)
    assert _codes(out) == ["generated"]
    rival = cast(Rival, out[0].rival)
    assert cast(Obligation, rival.rival).body == Op("sub", (Role("m", "int"), Role("n", "int")))
    assert rival.site == "body" and rival.footprint == ("return",)


def test_swap_operands_is_inapplicable_across_sorts():
    ob = expression_obligation(body=Op("sub", (Role("n", "int"), Lit("x"))))
    assert _codes(OPS["swap_operands"].apply(ob, ROLES_INT)) == ["inapplicable"]


def test_substitute_role_gives_the_approved_docstore_rival():
    ob = history_obligation()
    roles = role_table(ob, brief())
    out = OPS["substitute_role"].apply(ob, roles)
    expected = Op(
        "eq",
        (
            Role("r", "int"),
            Op("add", (Role("now_e3", "int"), Op("sub", (Role("expiry_e1", "int"), Role("now_e3", "int"))))),
        ),
    )
    matches = [g for g in out if g.rival and cast(HistoryObligation, cast(Obligation, g.rival.rival)).history.expects[0].term == expected]
    assert len(matches) == 1
    assert cast(Rival, matches[0].rival).id == "substitute_role:h1:expect/0/1/1/1:" + cast(Rival, matches[0].rival).id.rsplit(":", 1)[1]
    assert cast(Rival, matches[0].rival).site == "expect/0/1/1/1"


def test_substitute_role_is_inapplicable_without_another_role_of_the_sort():
    ob = expression_obligation(body=Lit(True))
    assert _codes(OPS["substitute_role"].apply(ob, {"n": "int"})) == ["inapplicable"]


def test_rebind_event_rebinds_a_result_to_another_call_of_the_same_method():
    ob = history_obligation()
    roles = role_table(ob, brief())
    out = OPS["rebind_event"].apply(ob, roles)
    assert _codes(out) and set(_codes(out)) == {"generated"}
    details = sorted(g.detail for g in out)
    assert any("now_e3 -> now_e2" in detail for detail in details)
    assert any("now_e2 -> now_e3" in detail for detail in details)
    assert all(cast(Rival, g.rival).footprint == ("later_read",) for g in out)


def test_rebind_event_is_inapplicable_to_an_expression_obligation():
    ob = expression_obligation()
    assert _codes(OPS["rebind_event"].apply(ob, {"n": "int"})) == ["inapplicable"]


def test_rebind_event_skips_a_rebinding_that_the_history_refuses():
    # a single now call has no other call of the method to rebind to
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e1", "store", "now", (), (), "now_e1"),
        Call("e2", "store", "restore", (Lit("k"),), (), "r"),
    )
    ob = HistoryObligation(
        "h3",
        "required",
        History(calls, (Expect("e2", "assert", term=Op("eq", (Role("r", "int"), Role("now_e1", "int")))),)),
        (),
        (),
        history_obligation().scope,
        "known",
        history_obligation().provenance,
    )
    assert _codes(OPS["rebind_event"].apply(ob, role_table(ob, brief()))) == ["inapplicable"]


def test_swap_operands_swaps_the_ordering_and_division_operators():
    for name in ("lt", "le", "gt", "ge", "truediv", "floordiv", "mod"):
        ob = expression_obligation(body=Op(name, (Role("n", "int"), Role("m", "int"))))
        out = OPS["swap_operands"].apply(ob, ROLES_INT)
        assert _codes(out) == ["generated"], name
        assert cast(Obligation, cast(Rival, out[0].rival).rival).body == Op(name, (Role("m", "int"), Role("n", "int"))), name


def test_swap_operands_does_not_swap_add_mul_or_eq():
    for name in ("add", "mul", "eq"):
        ob = expression_obligation(body=Op(name, (Role("n", "int"), Role("m", "int"))))
        assert _codes(OPS["swap_operands"].apply(ob, ROLES_INT)) == ["inapplicable"], name


def _now_history(calls, assertion):
    from uroboros.histories import Call as C

    return HistoryObligation(
        "hn",
        "required",
        History(tuple(calls), (Expect("e4", "assert", term=assertion),)),
        (),
        (),
        history_obligation().scope,
        "known",
        history_obligation().provenance,
    )


def test_rebind_event_with_a_third_call_gives_one_rebinding_per_other_call():
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e1", "store", "now", (), (), "now_e1"),
        Call("e2", "store", "now", (), (), "now_e2"),
        Call("e3", "store", "now", (), (), "now_e3"),
        Call("e4", "store", "restore", (Lit("k"),), (), "r"),
    )
    ob = _now_history(calls, Op("eq", (Role("now_e1", "int"), Lit(0))))
    out = OPS["rebind_event"].apply(ob, {"now_e1": "int", "now_e2": "int", "now_e3": "int", "store": "DocStore", "r": "int"})
    assert sorted(g.detail for g in out) == [
        "expect/0/0: now_e1 -> now_e2",
        "expect/0/0: now_e1 -> now_e3",
    ]


def test_rebind_event_ignores_a_call_on_a_different_receiver():
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e0b", None, "DocStore", (), (), "other"),
        Call("e1", "store", "now", (), (), "now_e1"),
        Call("e2", "other", "now", (), (), "now_e2"),
        Call("e4", "store", "restore", (Lit("k"),), (), "r"),
    )
    ob = _now_history(calls, Op("eq", (Role("now_e1", "int"), Lit(0))))
    out = OPS["rebind_event"].apply(ob, {"now_e1": "int", "now_e2": "int", "store": "DocStore", "other": "DocStore", "r": "int"})
    assert _codes(out) == ["inapplicable"]
