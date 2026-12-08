"""Tests for selection and mapping terms (docs/BUILD_SPEC.md, Phase 2M, unit 3; docs/INTENT_LANGUAGE.md, the means of combination):
Comp(kind, binder, source, body) for filter and map, the unary all and any over a sequence of Booleans, the comprehension text,
and the wording."""

import pytest

from uroboros.evaluate import Undefined, evaluate
from uroboros.operators import static_sort
from uroboros.proposal_expr import parse_expr, render_term
from uroboros.restatement import words
from uroboros.terms import OPS, Comp, Lit, Op, Quant, Role, Var, free_roles, free_vars, substitute

XS = Role("xs", "list")
POSITIVE = Op("gt", (Var("x"), Lit(0)))
ENV: dict[str, object] = {"xs": [1, -2, 3]}


def _all_of(term):
    return Op("all", (term,))


def test_comp_kind_is_filter_or_map():
    with pytest.raises(ValueError):
        Comp("sort", "x", XS, POSITIVE)


def test_all_and_any_are_unary_operators():
    assert OPS["all"] == 1
    assert OPS["any"] == 1


def test_filter_keeps_the_elements_at_which_the_body_holds():
    assert evaluate(Comp("filter", "x", XS, POSITIVE), ENV) == [1, 3]


def test_map_is_the_body_at_each_element():
    assert evaluate(Comp("map", "x", XS, Op("mul", (Var("x"), Lit(2)))), ENV) == [2, -4, 6]


def test_sum_over_a_map_of_a_filter_is_the_sum_of_squares_of_the_positives():
    term = Op("sum", (Comp("map", "x", Comp("filter", "x", XS, POSITIVE), Op("mul", (Var("x"), Var("x")))),))
    assert evaluate(term, ENV) == 10


def test_a_non_boolean_element_of_a_filter_makes_it_undefined():
    assert isinstance(evaluate(Comp("filter", "x", Role("xs", "list"), POSITIVE), {"xs": [1, "a"]}), Undefined)


def test_a_filter_over_a_non_sequence_is_undefined():
    assert isinstance(evaluate(Comp("filter", "x", XS, POSITIVE), {"xs": 5}), Undefined)


@pytest.mark.parametrize(
    ("xs", "expected"),
    [([1, 2], True), ([1, -1], False), ([], True)],
)
def test_all_over_a_map(xs, expected):
    assert evaluate(_all_of(Comp("map", "x", XS, POSITIVE)), {"xs": xs}) is expected


def test_any_of_an_empty_map_is_false():
    assert evaluate(Op("any", (Comp("map", "x", XS, POSITIVE),)), {"xs": []}) is False


def test_all_and_any_follow_kleene_over_undefined_elements():
    assert evaluate(_all_of(Role("xs", "list")), {"xs": [Undefined("u"), False]}) is False
    assert isinstance(evaluate(_all_of(Role("xs", "list")), {"xs": [Undefined("u"), True]}), Undefined)


def test_substitute_renames_the_binder_and_keeps_the_replacement_s_x_free():
    term = Comp("map", "x", XS, Op("add", (Var("x"), Role("y", "int"))))
    out = substitute(term, {"y": Var("x")})
    assert isinstance(out, Comp)
    assert out.binder != "x"
    assert free_vars(out) == frozenset({"x"})


def test_free_roles_and_free_vars_of_a_comp():
    term = Comp("map", "x", Role("xs", "list"), Op("add", (Var("x"), Role("y", "int"))))
    assert free_roles(term) == frozenset({"xs", "y"})
    assert free_vars(term) == frozenset()
    assert free_vars(Comp("map", "x", Var("z"), Var("x"))) == frozenset({"z"})


@pytest.mark.parametrize(
    ("source", "detail"),
    [
        ("[x for x in xs if x > 0]", "ListComp is outside the expression subset"),
        ("{x for x in xs}", "SetComp is outside the expression subset"),
        ("[x for x in xs for y in xs]", "ListComp is outside the expression subset"),
    ],
)
def test_comprehensions_stay_refused_by_the_formula_rung_with_today_s_code(source, detail):
    parsed = parse_expr(source, {"xs": "list"})
    assert (parsed.code, parsed.detail) == ("unsupported_form", detail)


def test_all_of_a_generator_still_parses_to_a_quant():
    parsed = parse_expr("all(x > 0 for x in xs)", {"xs": "list"})
    assert parsed.code == "admitted"
    assert isinstance(parsed.term, Quant)


def test_render_of_a_filter_a_map_and_a_map_over_a_filter():
    assert render_term(Comp("filter", "x", XS, POSITIVE)) == "[x for x in xs if (x > 0)]"
    assert render_term(Comp("map", "x", XS, Op("mul", (Var("x"), Lit(2))))) == "[(x * 2) for x in xs]"
    merged = Comp("map", "x", Comp("filter", "x", XS, POSITIVE), Op("mul", (Var("x"), Var("x"))))
    assert render_term(merged) == "[(x * x) for x in xs if (x > 0)]"


@pytest.mark.parametrize("values_", [[], [1], [-1], [1, -1], [0, 2]])
def test_quant_and_all_over_map_agree_on_a_grid(values_):
    quant = Quant("all", "x", "xs", POSITIVE)
    mapped = _all_of(Comp("map", "x", XS, POSITIVE))
    assert evaluate(quant, {"xs": values_}) == evaluate(mapped, {"xs": values_})


def test_static_sorts_of_the_selection_terms():
    assert static_sort(Comp("map", "x", XS, POSITIVE), {}) == "list"
    assert static_sort(Comp("filter", "x", Role("xs", "list"), POSITIVE), {}) == "list"
    assert static_sort(_all_of(Comp("map", "x", XS, POSITIVE)), {}) == "bool"
    assert static_sort(Op("any", (Role("xs", "list"),)), {}) == "bool"


def test_wording_of_a_filter_and_a_map():
    assert words(Comp("filter", "x", XS, POSITIVE)) == "the items of xs for which x is greater than 0"
    assert words(Comp("map", "x", XS, Op("mul", (Var("x"), Lit(2))))) == "x times 2 for each item of xs"
