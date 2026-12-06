"""Tests for uroboros/evaluate.py: evaluation of terms over an assignment (docs/INTENT_LANGUAGE.md)."""

import pytest

from uroboros.evaluate import UNLISTED, Undefined, evaluate
from uroboros.relations import Relation
from uroboros.terms import AtEvent, Apply, Lit, Op, Quant, Role, Var
from uroboros.values import Raised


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
    assert _ev(Op("or", (Lit(0), Lit(False)))) == Undefined("not boolean: or")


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


def test_getitem_on_a_dict_looks_the_key_up_by_exact_typed_equality():
    assert _ev(Op("getitem", (Lit({1: "a"}), Lit(1)))) == "a"
    assert _ev(Op("getitem", (Lit({True: "a"}), Lit(1)))) == Undefined("getitem: KeyError")
    assert _ev(Op("getitem", (Lit({1: "a"}), Lit(True)))) == Undefined("getitem: KeyError")
    assert _ev(Op("getitem", (Lit({1.0: "a"}), Lit(1)))) == Undefined("getitem: KeyError")


def test_getitem_on_a_sequence_needs_an_int_that_is_not_a_bool():
    assert _ev(Op("getitem", (Lit([5, 6]), Lit(1)))) == 6
    assert _ev(Op("getitem", (Lit("ab"), Lit(0)))) == "a"
    assert _ev(Op("getitem", (Lit([5, 6]), Lit(True)))) == Undefined("getitem: TypeError")
    assert _ev(Op("getitem", (Lit((5, 6)), Lit(1.0)))) == Undefined("getitem: TypeError")
    assert _ev(Op("getitem", (Lit([5]), Lit(3)))) == Undefined("getitem: IndexError")
    assert _ev(Op("getitem", (Lit({1, 2}), Lit(0)))) == Undefined("getitem: TypeError")


def test_in_is_substring_for_two_strings():
    assert _ev(Op("in", (Lit("ab"), Lit("xaby")))) is True
    assert _ev(Op("in", (Lit("ba"), Lit("xaby")))) is False
    assert _ev(Op("not_in", (Lit("ab"), Lit("xaby")))) is False
    assert _ev(Op("in", (Lit(1), Lit("abc")))) == Undefined("in: TypeError")


def test_in_is_exact_typed_membership_in_containers_and_dict_keys():
    assert _ev(Op("in", (Lit("a"), Lit(["a", "b"])))) is True
    assert _ev(Op("in", (Lit(1), Lit({1, 2})))) is True
    assert _ev(Op("in", (Lit(True), Lit({1, 2})))) is False
    assert _ev(Op("in", (Lit(1), Lit(frozenset({1}))))) is True
    assert _ev(Op("in", (Lit(1), Lit({1: "a"})))) is True
    assert _ev(Op("in", (Lit(True), Lit({1: "a"})))) is False
    assert _ev(Op("not_in", (Lit("a"), Lit(("b",))))) is True


def test_in_on_anything_else_is_undefined():
    assert _ev(Op("in", (Lit(1), Lit(5)))) == Undefined("in: TypeError")
    assert _ev(Op("in", (Lit(1), Lit(None)))) == Undefined("in: TypeError")
    assert _ev(Op("not_in", (Lit(1), Lit(5)))) == Undefined("not_in: TypeError")


def test_unlisted_is_undefined_under_ordering_arithmetic_and_as_a_result():
    assert _ev(Role("x", "int"), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("ge", (Role("x", "int"), Lit(0))), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("add", (Role("x", "int"), Lit(0))), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("getitem", (Lit([1]), Role("x", "int"))), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("abs", (Role("x", "int"),)), x=UNLISTED) == Undefined("unlisted")
    assert evaluate(AtEvent("n", "e1"), {"n@e1": UNLISTED}) == Undefined("unlisted")
    assert _ev(Quant("all", "v", "xs", Lit(True)), xs=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("and", (Lit(True), Role("x", "bool"))), x=UNLISTED) == Undefined("unlisted")
    # Short-circuiting still decides before the unlisted operand is read.
    assert _ev(Op("or", (Lit(True), Op("ge", (Role("x", "int"), Lit(0))))), x=UNLISTED) is True


def test_unlisted_differs_from_every_named_value():
    x = Role("x", "int")
    assert _ev(Op("eq", (x, Lit(1))), x=UNLISTED) is False
    assert _ev(Op("eq", (Lit(1), x)), x=UNLISTED) is False
    assert _ev(Op("ne", (x, Lit(1))), x=UNLISTED) is True
    assert _ev(Op("ne", (Lit(None), x)), x=UNLISTED) is True


def test_two_unlisted_values_may_or_may_not_be_equal():
    both = Op("eq", (Role("x", "int"), Role("y", "int")))
    assert _ev(both, x=UNLISTED, y=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("ne", (Role("x", "int"), Role("y", "int"))), x=UNLISTED, y=UNLISTED) == Undefined("unlisted")


def test_unlisted_is_not_in_a_concrete_container_and_an_unlisted_container_is_undefined():
    x = Role("x", "int")
    assert _ev(Op("in", (x, Lit([1, 2]))), x=UNLISTED) is False
    assert _ev(Op("in", (x, Lit("ab"))), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("not_in", (x, Lit({1: "a"}))), x=UNLISTED) is True
    assert _ev(Op("in", (Lit(1), x)), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("not_in", (Lit(1), x)), x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("in", (x, Lit(5))), x=UNLISTED) == Undefined("in: TypeError")


def test_and_or_are_kleene_whatever_the_operand_order():
    u = Role("missing", "bool")
    assert _ev(Op("and", (u, Lit(False)))) is False
    assert _ev(Op("and", (Lit(False), u))) is False
    assert _ev(Op("and", (Lit(True), u))) == Undefined("unbound: missing")
    assert _ev(Op("or", (u, Lit(True)))) is True
    assert _ev(Op("or", (Lit(True), u))) is True
    assert _ev(Op("or", (Lit(False), u))) == Undefined("unbound: missing")
    assert _ev(Op("or", (Lit(0), Lit(True)))) is True
    assert _ev(Op("and", (Lit(1), Lit(False)))) is False


def test_all_and_any_are_kleene_over_the_domain_in_any_element_order():
    all_pos = Quant("all", "x", "xs", Op("gt", (Var("x"), Lit(0))))
    any_neg = Quant("any", "x", "xs", Op("lt", (Var("x"), Lit(0))))
    assert _ev(all_pos, xs=[None, -1]) is False  # a decisive False after an Undefined
    assert _ev(all_pos, xs=[-1, None]) is False  # and before one
    assert _ev(all_pos, xs=[1, None]) == Undefined("gt: TypeError")
    assert _ev(any_neg, xs=[None, -1]) is True
    assert _ev(any_neg, xs=[-1, None]) is True
    assert _ev(any_neg, xs=[1, None]) == Undefined("lt: TypeError")


def test_a_non_boolean_quantifier_body_is_unresolved_not_decisive():
    body = Quant("all", "x", "xs", Var("x"))
    assert _ev(body, xs=[1, 2]) == Undefined("not boolean: all")
    assert _ev(body, xs=[1, False]) is False
    assert _ev(Quant("any", "x", "xs", Var("x")), xs=[1, True]) is True


def test_a_set_domain_is_iterated_in_a_deterministic_order():
    seen = []
    for _ in range(3):
        term = Quant("all", "x", "xs", Op("ne", (Var("x"), Lit(0))))
        seen.append(_ev(term, xs={3, 0, 1}))
    assert seen == [False, False, False]
    undefined_first = Quant("all", "x", "xs", Op("gt", (Var("x"), Lit(0))))
    assert _ev(undefined_first, xs=frozenset({-1, "a"})) is False


def test_not_and_ifelse_propagate_undefined():
    assert _ev(Op("not", (Role("missing", "bool"),))) == Undefined("unbound: missing")
    assert _ev(Op("ifelse", (Role("missing", "bool"), Lit(1), Lit(2)))) == Undefined("unbound: missing")


def test_ifelse_returning_unlisted_is_unlisted_as_a_result_and_decidable_as_an_operand():
    x = Role("x", "int")
    pick = Op("ifelse", (Lit(True), x, Lit(1)))
    assert _ev(pick, x=UNLISTED) == Undefined("unlisted")
    assert _ev(Op("eq", (pick, Lit(1))), x=UNLISTED) is False


def test_a_value_outside_the_sorts_makes_eq_and_in_undefined():
    thing = Lit(object())
    assert _ev(Op("eq", (thing, Lit(1)))) == Undefined("eq: ValueError")
    assert _ev(Op("in", (thing, Lit([1])))) == Undefined("in: ValueError")


def test_an_unknown_relation_raises_value_error():
    with pytest.raises(ValueError):
        evaluate(Apply("nope", (Lit(1),)), {})


def test_distinct_keeps_first_occurrence_by_values_same():
    assert evaluate(Op("distinct", (Lit([1, True, 1.0, 2, 1, 2]),)), {}) == [1, True, 1.0, 2]
    assert evaluate(Op("distinct", (Lit((3, 3)),)), {}) == [3]
    assert evaluate(Op("distinct", (Lit([]),)), {}) == []


def test_distinct_of_a_non_sequence_is_undefined():
    result = evaluate(Op("distinct", (Lit("ab"),)), {})
    assert isinstance(result, Undefined)


def test_floor_ceil_trunc_on_numbers():
    assert evaluate(Op("floor", (Lit(-1.5),)), {}) == -2
    assert evaluate(Op("ceil", (Lit(-1.5),)), {}) == -1
    assert evaluate(Op("trunc", (Lit(-1.5),)), {}) == -1
    assert evaluate(Op("floor", (Lit(4),)), {}) == 4


def test_floor_ceil_trunc_on_a_non_number_is_undefined():
    for name in ("floor", "ceil", "trunc"):
        assert isinstance(evaluate(Op(name, (Lit("2.5"),)), {}), Undefined)
        assert isinstance(evaluate(Op(name, (Lit(True),)), {}), Undefined)


def test_round_half_up_rounds_halves_upward():
    assert evaluate(Op("round_half_up", (Lit(2.5),)), {}) == 3
    assert evaluate(Op("round_half_up", (Lit(-2.5),)), {}) == -2
    assert evaluate(Op("round_half_up", (Lit(2.4),)), {}) == 2
    assert isinstance(evaluate(Op("round_half_up", (Lit(None),)), {}), Undefined)


def test_fmod_is_math_fmod_and_an_int_for_ints():
    assert evaluate(Op("fmod", (Lit(-7), Lit(3))), {}) == -1
    assert type(evaluate(Op("fmod", (Lit(-7), Lit(3))), {})) is int
    assert evaluate(Op("fmod", (Lit(7.5), Lit(2))), {}) == 1.5
    assert type(evaluate(Op("fmod", (Lit(7.5), Lit(2))), {})) is float


def test_fmod_of_ints_is_exact_beyond_float_precision():
    big = 10**30 + 1
    assert evaluate(Op("fmod", (Lit(big), Lit(10**15))), {}) == 1
    assert evaluate(Op("fmod", (Lit(-big), Lit(10**15))), {}) == -1
    assert type(evaluate(Op("fmod", (Lit(big), Lit(10**15))), {})) is int


def test_fmod_of_ints_takes_the_sign_of_the_dividend():
    assert evaluate(Op("fmod", (Lit(7), Lit(-3))), {}) == 1
    assert evaluate(Op("fmod", (Lit(-7), Lit(-3))), {}) == -1
    assert evaluate(Op("fmod", (Lit(6), Lit(3))), {}) == 0


def test_fmod_by_zero_and_non_numbers_are_undefined():
    assert isinstance(evaluate(Op("fmod", (Lit(1), Lit(0))), {}), Undefined)
    assert isinstance(evaluate(Op("fmod", (Lit("a"), Lit(2))), {}), Undefined)


def test_round_half_up_is_exact_for_large_ints_and_floats_near_half():
    assert evaluate(Op("round_half_up", (Lit(2**60 + 1),)), {}) == 2**60 + 1
    assert evaluate(Op("round_half_up", (Lit(0.49999999999999994),)), {}) == 0
    assert evaluate(Op("round_half_up", (Lit(2.5),)), {}) == 3
    assert evaluate(Op("round_half_up", (Lit(-2.5),)), {}) == -2


RESULT = Role("result", "int")
AGE = Role("age", "int")
RAISE_E = Lit(Raised("E"))


def test_eq_and_ne_compare_a_raise_by_same():
    eq_term = Op("eq", (RESULT, RAISE_E))
    ne_term = Op("ne", (RESULT, RAISE_E))
    assert evaluate(eq_term, {"result": Raised("E")}) is True
    assert evaluate(eq_term, {"result": Raised("K")}) is False
    assert evaluate(eq_term, {"result": 5}) is False
    assert evaluate(eq_term, {"result": UNLISTED}) is False
    assert evaluate(ne_term, {"result": Raised("E")}) is False
    assert evaluate(ne_term, {"result": Raised("K")}) is True
    assert evaluate(ne_term, {"result": 5}) is True
    assert evaluate(ne_term, {"result": UNLISTED}) is True


def test_in_takes_a_raise_as_an_element_of_a_literal_container():
    term = Op("in", (RESULT, Lit((Raised("E"), 5))))
    assert evaluate(term, {"result": Raised("E")}) is True
    assert evaluate(term, {"result": 5}) is True
    assert evaluate(term, {"result": 6}) is False


def test_other_operators_on_a_raise_are_undefined_raised():
    assert evaluate(Op("ge", (RESULT, Lit(0))), {"result": Raised("E")}) == Undefined("raised")
    assert evaluate(Op("add", (RESULT, Lit(1))), {"result": Raised("E")}) == Undefined("raised")
    assert evaluate(Op("abs", (RESULT,)), {"result": Raised("E")}) == Undefined("raised")


def test_kleene_or_takes_the_true_left_over_a_raise():
    term = Op("or", (Op("not", (Op("ge", (AGE, Lit(0))),)), Op("ge", (RESULT, Lit(0)))))
    assert evaluate(term, {"age": -1, "result": Raised("E")}) is True


def test_kleene_and_over_a_raise_is_undefined_raised():
    term = Op("and", (Op("ge", (AGE, Lit(0))), Op("ge", (RESULT, Lit(0)))))
    assert evaluate(term, {"age": 1, "result": Raised("E")}) == Undefined("raised")


def test_a_raise_as_container_of_in_or_not_in_is_undefined_raised():
    assert evaluate(Op("in", (RESULT, RAISE_E)), {"result": 5}) == Undefined("raised")
    assert evaluate(Op("not_in", (RESULT, RAISE_E)), {"result": 5}) == Undefined("raised")


def test_a_raise_operand_of_not_and_or_is_undefined_raised():
    assert evaluate(Op("not", (Lit(Raised("E")),)), {}) == Undefined("raised")
    assert evaluate(Op("and", (Lit(True), Lit(Raised("E")))), {}) == Undefined("raised")
    assert evaluate(Op("or", (Lit(False), Lit(Raised("E")))), {}) == Undefined("raised")


def test_a_raise_as_ifelse_condition_or_quantifier_body_is_undefined_raised():
    assert evaluate(Op("ifelse", (Lit(Raised("E")), Lit(1), Lit(2))), {}) == Undefined("raised")
    assert evaluate(Quant("all", "x", "xs", Op("ne", (Var("x"), RAISE_E))), {"xs": [1], "result": 0}) is True
    assert evaluate(Quant("all", "x", "xs", Lit(Raised("E"))), {"xs": [1]}) == Undefined("raised")
