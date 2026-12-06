"""Tests for uroboros/proposal_expr.py: the approved expression subset, its refusals, and static type checks."""

import pytest

from uroboros import codes
from uroboros.proposal_expr import parse_expr, render_term
from uroboros.terms import Lit, Op, Quant, Role, Var
from uroboros.values import Raised

ROLES = {"n": "int", "x": "int", "f": "float", "s": "str", "xs": "list", "d": "dict", "b": "bool", "result": "int"}


def _admitted(text: str, roles: dict[str, str] = ROLES):
    parsed = parse_expr(text, roles)
    assert parsed.code == "admitted", (parsed.code, parsed.detail)
    assert parsed.detail == ""
    return parsed.term


def _refused(text: str, roles: dict[str, str] = ROLES) -> tuple[str, str]:
    parsed = parse_expr(text, roles)
    assert parsed.code != "admitted"
    assert parsed.term is None
    assert parsed.detail != ""
    return parsed.code, parsed.detail


def test_refusal_codes_are_checker_codes():
    checker = set(codes.codes_of("checker"))
    assert {"admitted", "syntax", "undeclared_call", "unsupported_form", "type_mismatch"} <= checker


@pytest.mark.parametrize("text, name", [
    ("n + 1", "add"),
    ("n - 1", "sub"),
    ("n * 2", "mul"),
    ("n / 2", "truediv"),
    ("n // 2", "floordiv"),
    ("n % 2", "mod"),
    ("n == 1", "eq"),
    ("n != 1", "ne"),
    ("n < 1", "lt"),
    ("n <= 1", "le"),
    ("n > 1", "gt"),
    ("n >= 1", "ge"),
    ("1 in xs", "in"),
    ("1 not in xs", "not_in"),
])
def test_binary_and_comparison_operators(text, name):
    term = _admitted(text)
    assert isinstance(term, Op) and term.name == name


def test_unary_operators():
    assert _admitted("-n") == Op("neg", (Role("n", "int"),))
    assert _admitted("not b") == Op("not", (Role("b", "bool"),))


def test_chained_comparison_is_an_and_of_the_pairs():
    term = _admitted("0 < n <= 10")
    assert term == Op("and", (
        Op("lt", (Lit(0), Role("n", "int"))),
        Op("le", (Role("n", "int"), Lit(10))),
    ))


def test_boolean_operators_take_all_operands():
    assert _admitted("n > 0 and b and x > 0") == Op("and", (
        Op("gt", (Role("n", "int"), Lit(0))),
        Role("b", "bool"),
        Op("gt", (Role("x", "int"), Lit(0))),
    ))
    assert _admitted("b or n == 1") == Op("or", (Role("b", "bool"), Op("eq", (Role("n", "int"), Lit(1)))))


def test_conditional_expression_is_ifelse():
    assert _admitted("1 if b else 2") == Op("ifelse", (Role("b", "bool"), Lit(1), Lit(2)))


def test_subscript_is_getitem():
    assert _admitted("xs[0]") == Op("getitem", (Role("xs", "list"), Lit(0)))
    assert _admitted('d["k"]') == Op("getitem", (Role("d", "dict"), Lit("k")))


def test_literals_including_displays():
    assert _admitted("None") == Lit(None)
    assert _admitted("[1, 2]") == Lit([1, 2])
    assert _admitted("(1, 'a')") == Lit((1, "a"))
    assert _admitted("{'k': 1}") == Lit({"k": 1})
    assert _admitted("{1, 2}") == Lit({1, 2})


@pytest.mark.parametrize("name", ["len", "min", "max", "abs", "sorted", "sum", "round"])
def test_builtin_calls_are_ops(name):
    term = _admitted(f"{name}(xs)")
    assert term == Op(name, (Role("xs", "list"),))


def test_round_takes_one_or_two_arguments():
    assert _admitted("round(f, 2)") == Op("round", (Role("f", "float"), Lit(2)))


def test_all_and_any_are_quantifiers_over_a_role():
    assert _admitted("all(v > 0 for v in xs)") == Quant(
        "all", "v", "xs", Op("gt", (Var("v"), Lit(0))))
    assert _admitted("any(v == n for v in xs)") == Quant(
        "any", "v", "xs", Op("eq", (Var("v"), Role("n", "int"))))


def test_binder_shadows_a_role_of_the_same_name():
    assert _admitted("all(x > 0 for x in xs)") == Quant("all", "x", "xs", Op("gt", (Var("x"), Lit(0))))


def test_nested_quantifiers_see_outer_binders():
    term = _admitted("all(any(a == b for b in xs) for a in xs)")
    assert term == Quant("all", "a", "xs", Quant("any", "b", "xs", Op("eq", (Var("a"), Var("b")))))


def test_role_in_scope_with_sort():
    assert _admitted("n") == Role("n", "int")


@pytest.mark.parametrize("text, code, fragment", [
    ("n +", "syntax", ""),
    ("y + 1", "undeclared_call", "y"),
    ("foo(n)", "undeclared_call", "foo"),
    ("xs.count(1)", "undeclared_call", "xs.count"),
    ("all(v > 0 for v in ys)", "undeclared_call", "ys"),
    ("all(v > 0 for v in xs if v)", "unsupported_form", "all"),
    ("all(v > 0 for v in xs for w in xs)", "unsupported_form", "all"),
    ("any(v for v in f(xs))", "unsupported_form", "any"),
    ("all()", "unsupported_form", "all"),
    ("all(xs)", "unsupported_form", "all"),
    ("sorted(xs, key=n)", "unsupported_form", "keyword"),
    ("len()", "unsupported_form", "len"),
    ("xs[1:2]", "unsupported_form", "Slice"),
    ("lambda v: v", "unsupported_form", "Lambda"),
    ("xs.real", "unsupported_form", "Attribute"),
    ("n ** 2", "unsupported_form", "Pow"),
    ("~n", "unsupported_form", "Invert"),
    ("n is None", "unsupported_form", "Is"),
    ("[n]", "unsupported_form", "Name"),
    ("[[1]]", "unsupported_form", "List"),
    ("[1, *xs]", "unsupported_form", "Starred"),
    ("b'x'", "unsupported_form", "bytes"),
    ("...", "unsupported_form", "ellipsis"),
    ("{**d}", "unsupported_form", "unpacking"),
    ("[x for x in xs]", "unsupported_form", "ListComp"),
    ("(v := 1)", "unsupported_form", "NamedExpr"),
])
def test_refusals_name_the_node_or_the_name(text, code, fragment):
    refused_code, detail = _refused(text)
    assert refused_code == code
    assert fragment in detail
    assert refused_code in codes.codes_of("checker")


@pytest.mark.parametrize("text, detail", [
    ("x == True", "eq between int and bool"),
    ("n == 'a'", "eq between int and str"),
    ("s + 1", "add between str and int"),
    ("n == f", "eq between int and float"),
    ("n < None", "lt between int and none"),
    ("xs == d", "eq between list and dict"),
])
def test_type_mismatch_reports_the_pair(text, detail):
    code, found = _refused(text)
    assert code == "type_mismatch"
    assert found == detail


def test_int_with_float_is_allowed_in_arithmetic_and_ordering():
    _admitted("n + f")
    _admitted("n < f")
    _admitted("n * 2.5 >= f")


def test_int_with_float_is_refused_in_equality():
    assert _refused("n == f") == ("type_mismatch", "eq between int and float")


def test_bool_never_mixes_with_int():
    assert _refused("b + n")[0] == "type_mismatch"


def test_membership_is_not_type_checked():
    _admitted("n in xs")
    _admitted("s in d")


def test_unknown_sorts_are_not_checked():
    roles = {"a": "", "b": "Shape"}
    _admitted("a == 1", roles)
    _admitted("b == 1", roles)
    _admitted("a + b", roles)


def test_operator_arity_error_is_unsupported_form():
    # min takes at least one argument; an empty call is refused through the Op arity check.
    code, detail = _refused("min()")
    assert code == "unsupported_form"
    assert "min" in detail


_ROUND_TRIP_TEXTS = (
    "-n",
    "not b",
    "0 < n <= 10",
    "n > 0 and b and x > 0",
    "b or n == 1",
    "1 if b else 2",
    "xs[0]",
    'd["k"]',
    "None",
    "[1, 2]",
    "(1, 'a')",
    "{'k': 1}",
    "{1, 2}",
    "len(xs)",
    "round(f, 2)",
    "all(v > 0 for v in xs)",
    "any(v == n for v in xs)",
    "all(x > 0 for x in xs)",
    "all(any(a == b for b in xs) for a in xs)",
    "n",
    "n + f",
    "n * 2.5 >= f",
    "n in xs",
    "s in d",
    "restored_expiry == restore_time + (original_expiry - capture_time)",
)


@pytest.mark.parametrize("text", _ROUND_TRIP_TEXTS)
def test_render_term_round_trips_through_parse_expr(text):
    roles = dict(ROLES)
    roles.update({"restored_expiry": "int", "restore_time": "int", "original_expiry": "int", "capture_time": "int"})
    term = _admitted(text, roles)
    assert term is not None
    rendered = render_term(term)
    assert parse_expr(rendered, roles).term == term, rendered


def test_render_term_shows_python_with_full_parentheses():
    assert render_term(Op("add", (Role("n", "int"), Op("mul", (Lit(2), Lit(3)))))) == "(n + (2 * 3))"
    assert render_term(Op("ifelse", (Role("b", "bool"), Lit(1), Lit(2)))) == "(1 if b else 2)"
    assert render_term(Op("getitem", (Role("xs", "list"), Lit(0)))) == "xs[0]"
    assert render_term(Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0))))) == "all((v > 0) for v in xs)"


def test_render_term_marks_at_event_as_display_only():
    from uroboros.terms import AtEvent

    assert render_term(AtEvent("n", "e1")) == "n@e1"


def test_render_term_refuses_apply_with_value_error():
    from uroboros.terms import Apply

    with pytest.raises(ValueError):
        render_term(Apply("rel", (Role("n", "int"),)))


def test_render_term_shows_internal_operators_as_calls():
    assert render_term(Op("distinct", (Role("xs", "list"),))) == "distinct(xs)"
    assert render_term(Op("fmod", (Role("a", "int"), Lit(3)))) == "fmod(a, 3)"
    assert render_term(Op("round_half_up", (Role("x", "float"),))) == "round_half_up(x)"


def test_render_term_shows_a_raise_as_raises():
    assert render_term(Lit(Raised("E"))) == "raises(E)"
    assert render_term(Op("eq", (Role("result", "int"), Lit(Raised("E"))))) == "(result == raises(E))"


def test_parse_expr_does_not_read_raises():
    assert _refused("raises(E)")[0] == "undeclared_call"
