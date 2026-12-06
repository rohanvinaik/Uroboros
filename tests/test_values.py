"""Tests for uroboros/values.py: exact-typed equality and sorts (docs/INTENT_LANGUAGE.md, Primitives)."""

import pytest

from uroboros import values
from uroboros.values import Raised


def test_sort_of_is_exact_type():
    assert values.sort_of(True) == "bool"
    assert values.sort_of(1) == "int"
    assert values.sort_of(None) == "none"
    assert values.sort_of(frozenset()) == "frozenset"


def test_sort_of_rejects_other_types():
    class MyInt(int):
        pass

    with pytest.raises(ValueError):
        values.sort_of(MyInt(1))
    with pytest.raises(ValueError):
        values.sort_of(object())


def test_one_is_not_true():
    assert not values.same(1, True)
    assert not values.same(True, 1)


def test_one_is_not_one_point_zero():
    assert not values.same(1, 1.0)


def test_list_is_not_tuple():
    assert not values.same([1], (1,))


def test_signed_zero_is_distinct():
    assert not values.same(0.0, -0.0)
    assert values.same(0.0, 0.0)


def test_nan_is_same_as_nan():
    assert values.same(float("nan"), float("nan"))
    assert not values.same(float("nan"), 1.0)


def test_nested_structures_compare_recursively():
    assert values.same({"a": [1]}, {"a": [1]})
    assert not values.same({"a": [1]}, {"a": [True]})
    assert not values.same({"a": 1}, {"b": 1})


def test_sequences_compare_in_order():
    assert values.same((1, 2), (1, 2))
    assert not values.same((1, 2), (2, 1))
    assert not values.same([1], [1, 2])


def test_sets_compare_by_membership_exactly():
    assert values.same({1, 2}, {2, 1})
    assert not values.same({1}, {True})
    assert not values.same(frozenset({1}), {1})


def test_has_property():
    assert values.has_property("int", "ordered")
    assert not values.has_property("int", "mutable")
    assert values.has_property("dict", "keyed")
    assert values.has_property("list", "mutable")
    assert not values.has_property("frozenset", "mutable")
    assert not values.has_property("bool", "ordered")


def test_has_property_rejects_unknown_sort():
    with pytest.raises(ValueError):
        values.has_property("complex", "ordered")


def test_sets_match_one_to_one():
    nan1, nan2 = float("nan"), float("nan")
    assert not values.same({nan1, nan2}, {float("nan"), 1.0})
    assert not values.same({float("nan"), 1.0}, {nan1, nan2})
    assert values.same({nan1, 1.0}, {float("nan"), 1.0})
    assert values.same({nan1, nan2}, {float("nan"), float("nan")})


def test_dict_keys_match_one_to_one():
    assert not values.same({1: "a"}, {True: "a"})
    assert not values.same({float("nan"): 1, float("nan"): 1}, {float("nan"): 1, 1.0: 1})
    assert values.same({float("nan"): 1}, {float("nan"): 1})


def test_nan_and_signed_zero_nested_in_containers():
    assert values.same([float("nan")], [float("nan")])
    assert not values.same([0.0], [-0.0])
    assert not values.same((0.0, 1), (-0.0, 1))
    assert not values.same({0.0}, {-0.0})
    assert not values.same({"k": -0.0}, {"k": 0.0})
    assert values.same({"k": [float("nan")]}, {"k": [float("nan")]})


def test_dict_items_match_one_to_one_over_key_and_value_together():
    nan1, nan2 = float("nan"), float("nan")
    # nan1 could pair with either NaN key of b; pairing it with the first by key alone would strand nan2.
    assert values.same({nan1: 1, nan2: 2}, {float("nan"): 2, float("nan"): 1})
    assert values.same({nan1: 2, nan2: 1}, {float("nan"): 1, float("nan"): 2})
    assert not values.same({nan1: 1, nan2: 2}, {float("nan"): 1, float("nan"): 3})


def test_raised_is_the_same_as_the_same_exception_only():
    assert values.same(Raised("E"), Raised("E"))
    assert not values.same(Raised("E"), Raised("K"))
    assert not values.same(Raised("E"), 1)
    assert not values.same(1, Raised("E"))


def test_raised_inside_containers_compares_by_same():
    assert values.same([Raised("E")], [Raised("E")])
    assert not values.same([Raised("E")], [Raised("K")])


def test_a_raise_is_no_sort_and_sorts_keeps_its_ten():
    with pytest.raises(ValueError):
        values.sort_of(Raised("E"))
    assert len(values.SORTS) == 10


def test_raised_needs_a_python_identifier():
    with pytest.raises(ValueError):
        Raised("not valid")
    assert Raised("E").exception == "E"


def test_is_raised():
    assert values.is_raised(Raised("E"))
    assert not values.is_raised(1)
    assert not values.is_raised("E")


def test_raised_refuses_a_python_keyword():
    with pytest.raises(ValueError):
        Raised("class")
