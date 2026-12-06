"""Tests for uroboros/terms.py: terms, operator arity, free roles and variables, capture-avoiding substitution."""

from typing import cast

import pytest

from uroboros.terms import (
    OPS,
    AtEvent,
    Apply,
    Lit,
    Op,
    Quant,
    Role,
    Var,
    at_events,
    free_roles,
    free_vars,
    substitute,
    substitute_role,
)
from uroboros.values import Raised


def test_op_rejects_unknown_name():
    with pytest.raises(ValueError):
        Op("pow", (Lit(1), Lit(2)))


def test_op_rejects_bad_fixed_arity():
    with pytest.raises(ValueError):
        Op("add", (Lit(1),))
    with pytest.raises(ValueError):
        Op("ifelse", (Lit(True), Lit(1)))


def test_op_variadic_minimums():
    with pytest.raises(ValueError):
        Op("and", (Lit(True),))
    with pytest.raises(ValueError):
        Op("min", ())
    Op("min", (Lit(1),))


def test_round_takes_one_or_two_arguments():
    Op("round", (Lit(1.5),))
    Op("round", (Lit(1.5), Lit(0)))
    with pytest.raises(ValueError):
        Op("round", ())
    with pytest.raises(ValueError):
        Op("round", (Lit(1.5), Lit(0), Lit(0)))


def test_table_names_every_operator():
    assert set(OPS) >= {"add", "sub", "mul", "truediv", "floordiv", "mod", "neg", "eq", "ne", "lt", "le", "gt", "ge",
                        "in", "not_in", "and", "or", "not", "ifelse", "getitem", "len", "abs", "sorted", "sum",
                        "round", "min", "max"}


def test_quant_rejects_bad_kind():
    with pytest.raises(ValueError):
        Quant("some", "x", "xs", Lit(True))
    Quant("all", "x", "xs", Lit(True))


def test_free_roles_and_vars():
    body = Op("eq", (Var("x"), AtEvent("count", "e1")))
    term = Quant("all", "x", "items", Op("and", (body, Role("flag", "bool"))))
    assert free_roles(term) == frozenset({"items", "count", "flag"})
    assert free_vars(term) == frozenset()
    assert free_vars(body) == frozenset({"x"})


def test_substitution_is_simultaneous():
    term = Op("sub", (Role("a", "int"), Role("b", "int")))
    swapped = substitute(term, {"a": Role("b", "int"), "b": Role("a", "int")})
    assert swapped == Op("sub", (Role("b", "int"), Role("a", "int")))


def test_substitution_reaches_into_apply_and_at_event():
    term = Apply("same", (Role("a", "int"), AtEvent("a", "e1")))
    out = substitute(term, {"a": Role("z", "int")})
    assert out == Apply("same", (Role("z", "int"), AtEvent("z", "e1")))


def test_substitution_avoids_capture_by_quantifier_binder():
    # Replacing the role 'k' with a term containing Var('x') under a quantifier that binds 'x' must rename the binder.
    term = Quant("all", "x", "xs", Op("eq", (Var("x"), Role("k", "int"))))
    out = cast(Quant, substitute(term, {"k": Var("x")}))
    assert out.binder != "x"
    assert free_vars(out) == frozenset({"x"})
    # The free Var from the replacement is still the outer x, and the bound one has been renamed.
    assert out == Quant(out.kind, out.binder, "xs", Op("eq", (Var(out.binder), Var("x"))))


def test_substitution_rejects_non_role_for_quantifier_domain():
    term = Quant("any", "x", "xs", Lit(True))
    with pytest.raises(ValueError):
        substitute(term, {"xs": Lit([1])})
    renamed = cast(Quant, substitute(term, {"xs": Role("ys", "list")}))
    assert renamed.domain == "ys"


def test_substitution_rejects_non_role_for_at_event():
    with pytest.raises(ValueError):
        substitute(AtEvent("a", "e1"), {"a": Lit(1)})


def test_capture_avoidance_with_a_nested_binder_named_like_the_fresh_name():
    # Renaming the outer x must not pick x_1, which the inner quantifier binds and the body reads.
    inner = Quant("all", "x_1", "ys", Op("eq", (Var("x"), Var("x_1"))))
    term = Quant("all", "x", "xs", Op("and", (inner, Op("eq", (Var("x"), Role("k", "int"))))))
    out = cast(Quant, substitute(term, {"k": Var("x")}))
    assert out.binder not in ("x", "x_1")
    # The outer's own reads follow the renamed binder; the inner reads of the outer and of x_1 stay distinct.
    assert cast(Op, out.body).args[0] == Quant("all", "x_1", "ys", Op("eq", (Var(out.binder), Var("x_1"))))
    assert cast(Op, out.body).args[1] == Op("eq", (Var(out.binder), Var("x")))
    assert free_vars(out) == frozenset({"x"})


def test_renaming_does_not_rewrite_an_inner_binder_of_the_same_name():
    # The inner quantifier rebinds x, so its x is its own and is left alone when the outer x is renamed.
    inner = Quant("any", "x", "ys", Op("eq", (Var("x"), Lit(0))))
    term = Quant("all", "x", "xs", Op("and", (inner, Op("eq", (Var("x"), Role("k", "int"))))))
    out = cast(Quant, substitute(term, {"k": Var("x")}))
    new_inner = cast(Quant, cast(Op, out.body).args[0])
    # The inner may be renamed (it collides with the replacement's x) but its own reads follow its own binder.
    assert new_inner.body == Op("eq", (Var(new_inner.binder), Lit(0)))
    assert cast(Op, out.body).args[1] == Op("eq", (Var(out.binder), Var("x")))
    assert free_vars(out) == frozenset({"x"})


def test_capture_avoidance_through_apply_arguments():
    term = Quant("all", "x", "xs", Apply("rel", (Var("x"), Role("k", "int"))))
    out = cast(Quant, substitute(term, {"k": Var("x")}))
    assert out.binder != "x"
    assert out.body == Apply("rel", (Var(out.binder), Var("x")))


def test_capture_avoidance_with_a_compound_replacement():
    term = Quant("any", "x", "xs", Op("lt", (Var("x"), Role("k", "int"))))
    out = cast(Quant, substitute(term, {"k": Op("add", (Var("x"), Var("x_1")))}))
    assert out.binder not in ("x", "x_1")
    assert free_vars(out) == frozenset({"x", "x_1"})


def test_lit_equality_is_exact_typed():
    assert Lit(1) != Lit(True)
    assert Lit(1) != Lit(1.0)
    assert Lit(0.0) != Lit(-0.0)
    assert Lit(float("nan")) == Lit(float("nan"))
    assert Lit([1]) == Lit([1])
    assert Lit([1]) != Lit((1,))
    assert Op("eq", (Lit(1), Lit(1))) != Op("eq", (Lit(True), Lit(1)))


def test_lit_hash_is_consistent_with_equality():
    assert hash(Lit(float("nan"))) == hash(Lit(float("nan")))
    assert hash(Lit([1, 2])) == hash(Lit([1, 2]))
    assert hash(Lit({1, 2})) == hash(Lit({2, 1}))
    assert len({Lit(1), Lit(True), Lit(1.0), Lit(1)}) == 3


def test_lit_of_a_value_outside_the_sorts_equals_only_itself():
    thing = object()
    assert Lit(thing) == Lit(thing)
    assert Lit(thing) != Lit(object())


def test_at_events_collects_pairs_through_every_term_kind():
    term = Quant("all", "x", "xs", Op("eq", (AtEvent("a", "e1"), Apply("r", (AtEvent("b", "e2"), Var("x"))))))
    assert at_events(term) == frozenset({("a", "e1"), ("b", "e2")})
    assert at_events(Lit(1)) == frozenset()


def test_internal_operators_have_arity_and_are_listed():
    assert OPS["distinct"] == 1
    assert OPS["floor"] == 1 and OPS["ceil"] == 1 and OPS["trunc"] == 1
    assert OPS["round_half_up"] == 1
    assert OPS["fmod"] == 2
    with pytest.raises(ValueError):
        Op("fmod", (Lit(1),))
    with pytest.raises(ValueError):
        Op("distinct", (Lit([1]), Lit([2])))
    Op("floor", (Lit(1.5),))


def test_substitute_role_replaces_one_role_as_substitute_does():
    term = Op("add", (Role("r", "int"), Lit(1)))
    assert substitute_role(term, "r", Lit(7)) == Op("add", (Lit(7), Lit(1)))
    assert substitute_role(term, "r", Lit(7)) == substitute(term, {"r": Lit(7)})


def test_substitute_role_at_event_of_that_role_needs_a_role_replacement():
    with pytest.raises(ValueError):
        substitute_role(AtEvent("r", "e1"), "r", Lit(7))


def test_lit_of_a_raise_is_equal_by_its_exception():
    assert Lit(Raised("E")) == Lit(Raised("E"))
    assert Lit(Raised("E")) != Lit(Raised("K"))
    assert Lit(Raised("E")) != Lit(1)
    assert hash(Lit(Raised("E"))) == hash(Lit(Raised("E")))
    assert hash(Lit(Raised("E"))) == hash(("Raised", "E"))
