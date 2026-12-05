"""Tests for uroboros/relations.py: named relations, instantiation and expansion (docs/INTENT_LANGUAGE.md)."""

from typing import cast

import pytest

from uroboros.relations import Relation, expand, instantiate
from uroboros.terms import Apply, Lit, Op, Quant, Role, Var


def _restore_expiry():
    # restored_expiry == restore_time + (original_expiry - capture_time), as a named relation over four roles.
    body = Op("eq", (Role("restored", "int"),
                     Op("add", (Role("restore_time", "int"),
                                Op("sub", (Role("original", "int"), Role("capture_time", "int")))))))
    return Relation("restores", (("restored", "int"), ("restore_time", "int"), ("original", "int"),
                                 ("capture_time", "int")), body)


def test_instantiate_substitutes_arguments():
    rel = _restore_expiry()
    out = instantiate(rel, (Role("a", "int"), Lit(10), Lit(7), Lit(3)))
    assert out == Op("eq", (Role("a", "int"),
                            Op("add", (Lit(10), Op("sub", (Lit(7), Lit(3)))))))


def test_instantiate_rejects_arity_mismatch():
    with pytest.raises(ValueError):
        instantiate(_restore_expiry(), (Lit(1),))


def test_instantiate_is_capture_avoiding():
    # The parameter 'v' is replaced by a term with a free Var 'x', under a quantifier binding 'x'.
    rel = Relation("some_big", (("v", "int"),),
                   Quant("any", "x", "xs", Op("gt", (Var("x"), Role("v", "int")))))
    out = cast(Quant, instantiate(rel, (Var("x"),)))
    assert out.binder != "x"
    assert out.body == Op("gt", (Var(out.binder), Var("x")))


def test_expand_replaces_applications_recursively():
    inner = Relation("double", (("n", "int"),), Op("add", (Role("n", "int"), Role("n", "int"))))
    outer = Relation("quad", (("m", "int"),), Apply("double", (Apply("double", (Role("m", "int"),)),)))
    relations = {"double": inner, "quad": outer}
    out = expand(Apply("quad", (Lit(3),)), relations)
    assert out == Op("add", (Op("add", (Lit(3), Lit(3))), Op("add", (Lit(3), Lit(3)))))


def test_expand_reaches_inside_quantifiers():
    rel = Relation("positive", (("n", "int"),), Op("gt", (Role("n", "int"), Lit(0))))
    term = Quant("all", "x", "xs", Apply("positive", (Var("x"),)))
    out = expand(term, {"positive": rel})
    assert out == Quant("all", "x", "xs", Op("gt", (Var("x"), Lit(0))))


def test_expand_names_the_cycle():
    a = Relation("a", (), Apply("b", ()))
    b = Relation("b", (), Apply("a", ()))
    with pytest.raises(ValueError, match="a -> b -> a"):
        expand(Apply("a", ()), {"a": a, "b": b})


def test_expand_rejects_unknown_relation():
    with pytest.raises(ValueError):
        expand(Apply("missing", ()), {})
