"""Tests for uroboros/terms.py: terms, operator arity, free roles and variables, capture-avoiding substitution."""

import pytest

from uroboros.terms import OPS, AtEvent, Apply, Lit, Op, Quant, Role, Var, free_roles, free_vars, substitute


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
    out = substitute(term, {"k": Var("x")})
    assert out.binder != "x"
    assert free_vars(out) == frozenset({"x"})
    # The free Var from the replacement is still the outer x, and the bound one has been renamed.
    assert out == Quant(out.kind, out.binder, "xs", Op("eq", (Var(out.binder), Var("x"))))


def test_substitution_rejects_non_role_for_quantifier_domain():
    term = Quant("any", "x", "xs", Lit(True))
    with pytest.raises(ValueError):
        substitute(term, {"xs": Lit([1])})
    renamed = substitute(term, {"xs": Role("ys", "list")})
    assert renamed.domain == "ys"


def test_substitution_rejects_non_role_for_at_event():
    with pytest.raises(ValueError):
        substitute(AtEvent("a", "e1"), {"a": Lit(1)})
