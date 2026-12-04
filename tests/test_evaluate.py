"""Tests for uroboros/evaluate.py: evaluation of terms over an assignment (docs/INTENT_LANGUAGE.md)."""

import pytest

from uroboros.evaluate import Undefined, evaluate
from uroboros.relations import Relation
from uroboros.terms import AtEvent, Apply, Lit, Op, Quant, Role, Var


def _ev(term, **env):
    return evaluate(term, env)


def test_literal_and_role_lookup():
    assert _ev(Lit(3)) == 3
    assert _ev(Role("x", "int"), x=7) == 7


def test_unbound_role_is_undefined():
    assert _ev(Role("x", "int")) == Undefined("unbound: x")


def test_at_event_reads_the_event_keyed_entry():
    assert evaluate(AtEvent("n", "e2"), {"n@e2": 4}) == 4
    assert evaluate(AtEvent("n", "e2"), {"n": 4}) == Undefined("unbound: n@e2")


def test_eq_is_exact_typed():
    assert _ev(Op("eq", (Lit(1), Lit(True)))) is False
    assert _ev(Op("ne", (Lit(1), Lit(True)))) is True
    assert _ev(Op("eq", (Lit(1), Lit(1)))) is True


def test_in_uses_exact_typed_membership():
    assert _ev(Op("in", (Lit(True), Lit([1, 2])))) is False
    assert _ev(Op("not_in", (Lit(2), Lit((1, 2))))) is False


def test_arithmetic_and_comparison_follow_python():
    assert _ev(Op("sub", (Lit(7), Lit(3)))) == 4
    assert _ev(Op("truediv", (Lit(7), Lit(2)))) == 3.5
    assert _ev(Op("floordiv", (Lit(7), Lit(2)))) == 3
    assert _ev(Op("lt", (Lit(1), Lit(2)))) is True


def test_python_exception_inside_an_op_is_undefined():
    assert _ev(Op("truediv", (Lit(1), Lit(0)))) == Undefined("truediv: ZeroDivisionError")
    assert _ev(Op("getitem", (Lit({}), Lit("k")))) == Undefined("getitem: KeyError")


def test_undefined_argument_propagates_first_one_wins():
    term = Op("add", (Role("a", "int"), Role("b", "int")))
    assert _ev(term) == Undefined("unbound: a")


def test_and_or_short_circuit_over_booleans():
    assert _ev(Op("and", (Lit(False), Role("missing", "bool")))) is False
    assert _ev(Op("or", (Lit(True), Role("missing", "bool")))) is True
    assert _ev(Op("and", (Lit(True), Lit(True)))) is True


def test_and_or_refuse_non_booleans():
    assert _ev(Op("and", (Lit(1), Lit(True)))) == Undefined("not boolean: and")
    assert _ev(Op("or", (Lit(0), Lit(True)))) == Undefined("not boolean: or")


def test_not_refuses_non_booleans():
    assert _ev(Op("not", (Lit(0),))) == Undefined("not boolean: not")
    assert _ev(Op("not", (Lit(False),))) is True


def test_ifelse_evaluates_only_the_chosen_branch():
    term = Op("ifelse", (Lit(True), Lit(1), Role("missing", "int")))
    assert _ev(term) == 1
    assert _ev(Op("ifelse", (Lit(1), Lit(1), Lit(2)))) == Undefined("not boolean: ifelse")


def test_quantifiers_short_circuit():
    all_pos = Quant("all", "x", "xs", Op("gt", (Var("x"), Lit(0))))
    assert _ev(all_pos, xs=[1, 2]) is True
    assert _ev(all_pos, xs=[1, -1]) is False
    any_neg = Quant("any", "x", "xs", Op("lt", (Var("x"), Lit(0))))
    assert _ev(any_neg, xs=[1, -1]) is True
    assert _ev(any_neg, xs=[]) is False


def test_quantifier_over_unbound_or_non_iterable_domain_is_undefined():
    term = Quant("all", "x", "xs", Lit(True))
    assert _ev(term) == Undefined("unbound: xs")
    assert _ev(term, xs=3) == Undefined("not iterable: xs")


def test_quantifier_body_undefined_stops_the_quantifier():
    term = Quant("all", "x", "xs", Op("gt", (Var("x"), Lit(0))))
    assert _ev(term, xs=[1, None]) == Undefined("gt: TypeError")


def test_apply_is_expanded_then_evaluated():
    rel = Relation("bigger", (("a", "int"), ("b", "int")), Op("gt", (Role("a", "int"), Role("b", "int"))))
    assert evaluate(Apply("bigger", (Role("p", "int"), Lit(2))), {"p": 5}, {"bigger": rel}) is True


def test_builtins_follow_python():
    assert _ev(Op("len", (Role("xs", "list"),)), xs=[1, 2, 3]) == 3
    assert _ev(Op("min", (Lit(3), Lit(1)))) == 1
    assert _ev(Op("round", (Lit(2.567), Lit(1)))) == 2.6
    assert _ev(Op("sorted", (Lit((3, 1)),))) == [1, 3]
