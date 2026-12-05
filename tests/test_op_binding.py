"""Tests for uroboros/op_binding.py: swap_operands, substitute_role, rebind_event (L3, unit 3)."""

from operator_fixtures import brief, expression_obligation, history_obligation, relation_term
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation
from uroboros.op_binding import OPERATORS
from uroboros.operators import role_table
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
    rival = out[0].rival
    assert rival.rival.body == Op("sub", (Role("m", "int"), Role("n", "int")))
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
    matches = [g for g in out if g.rival and g.rival.rival.history.expects[0].term == expected]
    assert len(matches) == 1
    assert matches[0].rival.id == "substitute_role:h1:expect/0/1/1/1:" + matches[0].rival.id.rsplit(":", 1)[1]
    assert matches[0].rival.site == "expect/0/1/1/1"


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
    assert all(g.rival.footprint == ("later_read",) for g in out)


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
