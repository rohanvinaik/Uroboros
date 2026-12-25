"""The comparison sign/operator table, uroboros.semantics.comparison: each sign-set entry, the inverse of that table, each
negation entry, and the misses."""

from __future__ import annotations

import pytest

from uroboros.semantics import comparison

# Each operator with the sign set it denotes, as the table states them.
SIGN_ENTRIES = [
    ("<", frozenset({-1})),
    ("<=", frozenset({-1, 0})),
    (">", frozenset({1})),
    (">=", frozenset({0, 1})),
    ("==", frozenset({0})),
    ("!=", frozenset({-1, 1})),
]
# Each operator with its negation, as the table states them.
NEGATION_ENTRIES = [
    ("<", ">="),
    ("<=", ">"),
    (">", "<="),
    (">=", "<"),
    ("==", "!="),
    ("!=", "=="),
]


@pytest.mark.parametrize(("op", "signs"), SIGN_ENTRIES)
def test_each_sign_set_entry_maps_the_operator_to_its_stated_frozenset(op, signs):
    assert comparison.SIGNS[op] == signs


@pytest.mark.parametrize(("op", "signs"), SIGN_ENTRIES)
def test_op_for_is_the_exact_inverse_of_the_sign_set_table(op, signs):
    assert comparison.op_for(comparison.SIGNS[op]) == op


@pytest.mark.parametrize(("op", "negated"), NEGATION_ENTRIES)
def test_each_negation_entry_maps_the_operator_to_its_negation(op, negated):
    assert comparison.NEGATED[op] == negated


def test_op_for_raises_key_error_on_an_unmapped_sign_set():
    with pytest.raises(KeyError):
        comparison.op_for(frozenset())


def test_signs_for_raises_key_error_on_an_unknown_operator():
    with pytest.raises(KeyError):
        comparison.signs_for("x")


def test_negated_op_raises_key_error_on_an_unknown_operator():
    with pytest.raises(KeyError):
        comparison.negated_op("x")
