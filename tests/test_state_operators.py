"""Tests for the five state operators (docs/BUILD_SPEC.md, Phase 2M, unit 2; docs/INTENT_LANGUAGE.md, Terms over a state):
put, delete, adjoin, append and tail, their evaluation, static sort, rendering and wording."""

import pytest

from uroboros.evaluate import UNLISTED, Undefined, evaluate
from uroboros.operators import static_sort
from uroboros.proposal_expr import parse_expr, render_term
from uroboros.restatement import words
from uroboros.terms import OPS, AtEvent, Lit, Op, Role

STATE_OPERATORS = {"put": 3, "delete": 2, "adjoin": 2, "append": 2, "tail": 1}


def _lit(value):
    return Lit(value)


def _run(name, *args):
    return evaluate(Op(name, tuple(_lit(arg) for arg in args)), {})


def test_the_five_operators_are_in_ops_with_their_arity():
    for name, arity in STATE_OPERATORS.items():
        assert OPS[name] == arity


@pytest.mark.parametrize(
    ("name", "args", "expected"),
    [
        ("put", ({"a": 1}, "b", 2), {"a": 1, "b": 2}),
        ("put", ({"a": 1}, "a", 2), {"a": 2}),
        ("delete", ({"a": 1, "b": 2}, "a"), {"b": 2}),
        ("delete", ({1, 2}, 2), {1}),
        ("adjoin", ({1}, 2), {1, 2}),
        ("adjoin", ({1}, 1), {1}),
        ("append", ([1], 2), [1, 2]),
        ("tail", ([1, 2, 3],), [2, 3]),
    ],
)
def test_the_state_operators_evaluate(name, args, expected):
    assert _run(name, *args) == expected


@pytest.mark.parametrize(
    ("name", "args"),
    [
        ("put", ([1], "a", 2)),  # not a map
        ("put", ({1: "x"}, True, "y")),  # key collision: 1 and True are equal in Python, not under values.same
        ("delete", ({"a": 1}, "z")),  # absent key
        ("delete", ({1, 2}, 3)),  # absent element
        ("delete", ([1], 1)),  # neither a map nor a set
        ("adjoin", ([1], 2)),  # not a set
        ("append", ((1,), 2)),  # not a list
        ("tail", ([],)),  # empty
    ],
)
def test_the_state_operators_are_undefined_where_the_spec_says(name, args):
    assert isinstance(_run(name, *args), Undefined)


def test_put_collision_has_its_reason():
    assert _run("put", {1: "x"}, True, "y") == Undefined("put: key collision")


def test_put_on_a_role_that_is_empty_or_unlisted():
    assert evaluate(Op("put", (Role("d", "dict"), Lit("k"), Lit(1))), {"d": {}}) == {"k": 1}
    assert isinstance(evaluate(Op("put", (Role("d", "dict"), Lit("k"), Lit(1))), {"d": UNLISTED}), Undefined)


@pytest.mark.parametrize(
    ("term", "sort"),
    [
        (Op("put", (Role("d", "dict"), Lit("k"), Lit(1))), "dict"),
        (Op("adjoin", (Role("s", "set"), Lit(1))), "set"),
        (Op("append", (Role("q", "list"), Lit(1))), "list"),
        (Op("tail", (Role("q", "list"),)), "list"),
    ],
)
def test_static_sort_of_the_state_operators(term, sort):
    assert static_sort(term, {}) == sort


def test_static_sort_of_delete_is_its_first_argument():
    assert static_sort(Op("delete", (Role("c", "set"), Lit(1))), {}) == "set"


def test_render_writes_put_as_a_call():
    text = render_term(Op("put", (AtEvent("values", "before"), Role("key", "str"), Role("value", "int"))))
    assert text == "put(values@before, key, value)"


def test_parse_refuses_put_as_it_refuses_any_unknown_call():
    parsed = parse_expr("put(d, k, v)", {"d": "dict", "k": "str", "v": "int"})
    assert parsed.code == "undeclared_call"
    assert parsed.detail == "put"


def test_words_of_the_five_operators():
    d, k, v = Role("m", "dict"), Lit("k"), Role("v", "int")
    assert words(Op("put", (d, k, v))) == "m with v stored under 'k'"
    assert words(Op("delete", (Role("c", "dict"), Lit("x")))) == "c without 'x'"
    assert words(Op("adjoin", (Role("s", "set"), Lit("x")))) == "s with 'x' added"
    assert words(Op("append", (Role("q", "list"), Lit("x")))) == "q with 'x' added at the end"
    assert words(Op("tail", (Role("q", "list"),))) == "q without its first item"


def test_words_of_the_state_at_each_event():
    assert words(AtEvent("values", "before")) == "the values before the call"
    assert words(AtEvent("values", "after")) == "the values after the call"
    assert words(AtEvent("values", "later")) == "values as of later"
