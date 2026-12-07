"""Tests for uroboros/gse_code_parse.py (docs/BUILD_SPEC.md, 2C unit 9): tokens to the trees of one condition or one outcome. Every row of
the unit's table is a test, on the fixture lexicon, with `age: int` and, where a second role is named, `weight: int`."""

from fractions import Fraction

import pytest

from gse_code_fixtures import FIXTURE_ENTRIES, fixture_lexicon
from uroboros.gse_code_lexicon import Entry, Lexicon, Operator
from uroboros.gse_code_parse import Atom, Op, Unread, parse_condition, parse_outcome
from uroboros.gse_code_tokens import Frame, tokenize

FRAME = Frame(
    ("m", "age_group"), "function", (("age", "int"), ("weight", "int"), ("result", "str")), ("age", "weight"), ("age_group",), "result",
)
FRAME_NO_RESULT = Frame(("m", "Box"), "class", (("age", "int"),), ("age",), ("Box",), "")
FRAME_TWO_INTS = Frame(("m", "f"), "function", (("age", "int"), ("weight", "int"), ("result", "int")), ("age", "weight"), ("f",), "result")
FRAME_MIXED = Frame(("m", "f"), "function", (("age", "int"), ("name", "str"), ("result", "str")), ("age", "name"), ("f",), "result")
FRAME_LOOSE = Frame(("m", "f"), "function", (("age", "int"), ("result", "str")), ("age",), ("f",), "result")


def _condition(text: str, frame: Frame = FRAME, lexicon: Lexicon | None = None):
    tokens = tokenize(text, frame)
    result, after = parse_condition(tokens, 0, lexicon or fixture_lexicon(), frame)
    return result, after, tokens


def _outcome(text: str, frame: Frame = FRAME, lexicon: Lexicon | None = None):
    tokens = tokenize(text, frame)
    result, after = parse_outcome(tokens, 0, lexicon or fixture_lexicon(), frame)
    return result, after, tokens


def _atom(atom: Atom) -> tuple:
    assert isinstance(atom, Atom)
    assert atom.entry is None
    kind = {"INPUT": "role", "EXCEPTION": "exc"}.get(atom.token.kind, "lit")
    return (kind, atom.token.value)


def _shape(op: Op) -> tuple:
    """(label, operands, sign, signs): an operand is an atom's (kind, value) or the shape of a nested Op."""
    assert isinstance(op, Op)
    operands = tuple(_shape(x) if isinstance(x, Op) else _atom(x) for x in op.operands)
    return (op.label, operands, op.sign, None if op.signs is None else set(op.signs))


def _text(tokens, span: tuple[int, int], text: str) -> str:
    assert span[0] <= span[1]
    return text[span[0]:span[1]]


def _op(result) -> Op:
    assert isinstance(result, Op), result
    return result


def _unread(result, why: str) -> Unread:
    assert isinstance(result, Unread), result
    assert result.why == why
    return result


AGE = ("role", "age")


# ---- conditions: the table of the spec ----

def test_age_is_under_13_is_a_compare_of_the_role_and_the_literal_with_the_entry_signs():
    result, after, tokens = _condition("age is under 13")
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("lit", 13)), 1, {-1})
    assert after == len(tokens)
    assert _text(tokens, result.span, "age is under 13") == "age is under 13"


def test_a_not_is_a_sign_on_the_same_op_never_an_operator_and_the_sign_set_is_not_narrowed():
    result, _, _ = _condition("age is not under 13")
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("lit", 13)), -1, {-1})
    assert result.span == (0, len("age is not under 13"))


def test_at_least_13_and_at_most_19_is_an_and_of_two_compare_ops_over_age():
    text = "age is at least 13 and at most 19"
    result, after, tokens = _condition(text)
    assert _shape(_op(result)) == (
        "AND",
        (("COMPARE", (AGE, ("lit", 13)), 1, {0, 1}), ("COMPARE", (AGE, ("lit", 19)), 1, {-1, 0})),
        1,
        None,
    )
    assert after == len(tokens)
    op = _op(result)
    assert text[op.span[0]:op.span[1]] == text
    second = op.operands[1]
    assert isinstance(second, Op)
    assert text[second.span[0]:second.span[1]] == "at most 19"


def test_20_or_older_is_a_compare_with_the_postfix_entry_signs():
    result, _, _ = _condition("age is 20 or older")
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("lit", 20)), 1, {0, 1})


def test_from_0_through_12_is_a_between_with_the_ends_included():
    result, _, _ = _condition("age is from 0 through 12")
    assert _shape(_op(result)) == ("BETWEEN", (AGE, ("lit", 0), ("lit", 12)), 1, {0})


def test_between_0_and_12_states_no_inclusivity_and_is_refused():
    text = "age is between 0 and 12"
    result, after, tokens = _condition(text)
    assert _unread(result, "range_unspecified").span == (0, len(text))
    assert after == len(tokens)


def test_from_0_to_12_states_no_inclusivity_either():
    _unread(_condition("age is from 0 to 12")[0], "range_unspecified")


def test_between_0_and_12_inclusive_is_a_between_with_the_ends_included():
    result, _, _ = _condition("age is between 0 and 12 inclusive")
    assert _shape(_op(result)) == ("BETWEEN", (AGE, ("lit", 0), ("lit", 12)), 1, {0})


def test_to_with_exclusive_after_it_is_a_between_with_no_end_included():
    result, _, _ = _condition("age is from 0 to 12 exclusive")
    assert _shape(_op(result)) == ("BETWEEN", (AGE, ("lit", 0), ("lit", 12)), 1, set())


def test_from_12_through_0_is_an_empty_condition():
    text = "age is from 12 through 0"
    result, _, _ = _condition(text)
    assert _unread(result, "empty_condition").span == (0, len(text))


def test_a_negative_age_is_a_sign_op_over_age():
    text = "a negative age"
    result, _, _ = _condition(text)
    assert _shape(_op(result)) == ("SIGN", (AGE,), 1, {-1})
    assert result.span == (0, len(text))


def test_age_is_negative_is_the_same_sign_op():
    result, _, _ = _condition("age is negative")
    assert _shape(_op(result)) == ("SIGN", (AGE,), 1, {-1})


def test_under_and_over_then_or_in_one_condition_is_and_or_mixed():
    text = "age is under 13 and over 5 or equal to 2"
    result, after, tokens = _condition(text)
    assert _unread(result, "and_or_mixed").span == (0, len(text))
    assert after == len(tokens)


def test_another_role_is_an_operand_the_language_can_state():
    result, _, _ = _condition("age is under weight")
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("role", "weight")), 1, {-1})


def test_a_word_that_is_no_role_is_an_unread_token_over_that_word():
    text = "age is under heft"
    result, _, _ = _condition(text)
    assert _unread(result, "unread_token").span == (text.index("heft"), len(text))


def test_a_string_against_an_integer_role_is_a_type_mismatch():
    text = "age is under 'x'"
    result, _, _ = _condition(text)
    assert _unread(result, "type_mismatch").span == (0, len(text))


# ---- conditions: the rules ----

def test_or_joins_conditions_as_an_or_op():
    result, _, _ = _condition("age is under 13 or over 65")
    assert _shape(_op(result)) == (
        "OR",
        (("COMPARE", (AGE, ("lit", 13)), 1, {-1}), ("COMPARE", (AGE, ("lit", 65)), 1, {1})),
        1,
        None,
    )


def test_three_conditions_with_and_are_one_flat_and():
    result, _, _ = _condition("age is over 1 and under 9 and not equal to 5")
    op = _op(result)
    assert op.label == "AND"
    assert [_shape(x) for x in op.operands] == [
        ("COMPARE", (AGE, ("lit", 1)), 1, {1}),
        ("COMPARE", (AGE, ("lit", 9)), 1, {-1}),
        ("COMPARE", (AGE, ("lit", 5)), -1, {0}),
    ]


def test_a_comparison_with_its_own_subject_after_and_is_not_about_the_first():
    result, _, _ = _condition("age is under 13 and weight is over 5")
    assert _shape(_op(result)) == (
        "AND",
        (("COMPARE", (AGE, ("lit", 13)), 1, {-1}), ("COMPARE", (("role", "weight"), ("lit", 5)), 1, {1})),
        1,
        None,
    )


def test_a_comparison_naming_no_subject_takes_the_one_role_of_the_operands_sort():
    result, _, _ = _condition("under 13", FRAME_MIXED)
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("lit", 13)), 1, {-1})


def test_a_comparison_naming_no_subject_with_two_roles_of_the_sort_is_subject_ambiguous():
    _unread(_condition("is under 13", FRAME_TWO_INTS)[0], "subject_ambiguous")


def test_a_comparison_naming_no_subject_with_no_role_of_the_sort_is_subject_unread():
    _unread(_condition("is under 'x'", FRAME_LOOSE)[0], "subject_unread")


def test_nothing_after_the_subject_that_a_predicate_can_read_is_unparsed():
    text = "age is"
    result, _, _ = _condition(text)
    assert _unread(result, "unparsed").span == (0, len(text))


def test_a_comparator_with_no_operand_is_unparsed():
    _unread(_condition("age is under")[0], "unparsed")


def test_a_number_after_the_copula_with_no_postfix_bound_is_equality():
    # Changed by the lead's decision (Q1, 2026-12-06): a copula followed directly by a value is equality; this test held the old rule.
    assert _shape(_op(_condition("age is 20")[0])) == ("COMPARE", (AGE, ("lit", 20)), 1, {0})


def test_through_states_both_ends_and_inclusive_after_it_changes_nothing():
    result, _, _ = _condition("age is from 0 through 12 inclusive")
    assert _shape(_op(result)) == ("BETWEEN", (AGE, ("lit", 0), ("lit", 12)), 1, {0})


def test_a_range_ends_at_the_same_literal_is_empty_unless_the_ends_are_included():
    _unread(_condition("age is from 5 to 5 exclusive")[0], "empty_condition")
    assert isinstance(_condition("age is from 5 to 5 inclusive")[0], Op)


def test_a_condition_nothing_satisfies_over_the_integers_is_empty_for_an_and_of_comparisons():
    _unread(_condition("age is under 5 and over 10")[0], "empty_condition")
    _unread(_condition("age is over 5 and under 6")[0], "empty_condition")
    assert isinstance(_condition("age is over 5 and under 7")[0], Op)


def test_an_or_is_empty_only_when_every_arm_is_empty():
    assert isinstance(_condition("age is under 5 or over 10")[0], Op)


def test_a_comparison_with_another_role_is_not_decided_empty():
    assert isinstance(_condition("age is under 5 and over weight")[0], Op)


def test_a_condition_stops_at_the_comma_and_reports_the_index_after_it():
    tokens = tokenize("age is under 13, the result is 'child'", FRAME)
    result, after = parse_condition(tokens, 0, fixture_lexicon(), FRAME)
    assert isinstance(result, Op)
    assert tokens[after].text == ","


def test_a_condition_stops_before_a_linker_and_before_an_outcome_without_a_comma():
    tokens = tokenize("age is under 13 the result is 'child'", FRAME)
    result, after = parse_condition(tokens, 0, fixture_lexicon(), FRAME)
    assert isinstance(result, Op)
    assert tokens[after].text == "the"
    tokens = tokenize("age is under 13 and the result is 'child'", FRAME)
    result, after = parse_condition(tokens, 0, fixture_lexicon(), FRAME)
    assert isinstance(result, Op)
    assert tokens[after].text == "and"


def test_a_condition_is_read_from_the_start_index_given():
    tokens = tokenize("If age is under 13, x", FRAME)
    result, after = parse_condition(tokens, 1, fixture_lexicon(), FRAME)
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("lit", 13)), 1, {-1})
    assert result.span == (3, len("If age is under 13"))
    assert tokens[after].text == ","


def test_a_decimal_literal_is_an_exact_fraction_and_agrees_with_an_integer_role():
    result, _, _ = _condition("age is under 5.5")
    assert _shape(_op(result)) == ("COMPARE", (AGE, ("lit", Fraction(11, 2))), 1, {-1})


def test_a_bool_against_an_integer_role_is_a_type_mismatch():
    _unread(_condition("age is under True")[0], "type_mismatch")


def test_a_sign_word_over_a_string_role_is_a_type_mismatch():
    _unread(_condition("name is negative", FRAME_MIXED)[0], "type_mismatch")


def test_an_unread_word_where_a_subject_should_be_is_an_unread_token():
    text = "whatever age is under 13"
    result, _, _ = _condition(text)
    assert _unread(result, "unread_token").span == (0, len("whatever"))


def test_an_empty_condition_at_the_end_of_the_tokens_is_unparsed():
    tokens = tokenize("age is under 13", FRAME)
    result, after = parse_condition(tokens, len(tokens), fixture_lexicon(), FRAME)
    _unread(result, "unparsed")
    assert after == len(tokens)


def test_the_atoms_of_an_op_hold_the_tokens_read():
    result, _, tokens = _condition("age is under 13")
    op = _op(result)
    assert op.operands[0].token == tokens[0]
    assert op.operands[1].token == tokens[3]


def test_the_trees_are_frozen_and_equal_by_value():
    first, _, _ = _condition("age is under 13")
    second, _, _ = _condition("age is under 13")
    assert first == second
    with pytest.raises(Exception):
        first.sign = -1  # type: ignore[misc]


def test_an_unread_over_a_condition_never_carries_a_partial_op():
    result, _, _ = _condition("age is under 13 and over heft")
    assert isinstance(result, Unread)


# ---- outcomes ----

def test_the_result_is_a_literal_reads_a_return():
    text = "the result is 'child'"
    result, after, tokens = _outcome(text)
    assert _shape(_op(result)) == ("RETURN", (("lit", "child"),), 1, None)
    assert result.span == (0, len(text))
    assert after == len(tokens)


def test_it_returns_and_the_frames_own_callable_returns_read_a_return():
    for text in ("it returns 'child'", "age_group returns 'child'", "returns 'child'"):
        result, _, _ = _outcome(text)
        assert _shape(_op(result)) == ("RETURN", (("lit", "child"),), 1, None)


def test_return_x_reads_when_the_lexicon_holds_the_form():
    extra = Entry(("return",), Operator("RETURN", 1, None, "prefix", "outcome"), ("curated:test",))
    lexicon = Lexicon(FIXTURE_ENTRIES + (extra,))
    result, _, _ = _outcome("return 'child'", lexicon=lexicon)
    assert _shape(_op(result)) == ("RETURN", (("lit", "child"),), 1, None)


def test_return_x_is_unread_when_the_lexicon_holds_no_such_form():
    _unread(_outcome("return 'child'")[0], "unread_token")


def test_the_result_is_another_role_reads_a_return_of_that_role():
    result, _, _ = _outcome("the result is name", FRAME_MIXED)
    assert _shape(_op(result)) == ("RETURN", (("role", "name"),), 1, None)


def test_the_result_of_the_wrong_sort_is_a_type_mismatch():
    text = "the result is 5"
    result, _, _ = _outcome(text)
    assert _unread(result, "type_mismatch").span == (0, len(text))


def test_the_function_raises_an_exception_is_a_raise_with_no_sign_set():
    text = "the function raises ValueError"
    result, after, tokens = _outcome(text)
    assert _shape(_op(result)) == ("RAISE", (("exc", "ValueError"),), 1, None)
    assert result.span == (0, len(text))
    assert after == len(tokens)


def test_it_raises_and_the_frames_own_callable_raises_are_the_same_op():
    for text in ("it raises ValueError", "age_group raises ValueError", "raises ValueError", "raise ValueError"):
        result, _, _ = _outcome(text)
        assert _shape(_op(result)) == ("RAISE", (("exc", "ValueError"),), 1, None)


def test_another_callables_name_is_not_the_frames_own_and_is_unparsed():
    frame = Frame(("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group", "other"), "result")
    _unread(_outcome("other returns 'x'", frame)[0], "unparsed")


def test_raises_an_error_is_unparsed_over_the_whole_outcome():
    text = "raises an error"
    result, _, _ = _outcome(text)
    assert _unread(result, "unparsed").span == (0, len(text))


def test_a_prohibition_is_a_raise_of_sign_minus_one_with_the_sign_set_minus_one():
    for text in ("does not raise ValueError", "never raises ValueError", "must not raise ValueError", "do not raise ValueError", "never raise ValueError"):
        result, _, _ = _outcome(text)
        assert _shape(_op(result)) == ("RAISE", (("exc", "ValueError"),), -1, {-1})
        assert result.span == (0, len(text))


def test_a_prohibition_with_a_subject_is_the_same_op():
    result, _, _ = _outcome("the function never raises ValueError".replace("the function never raises", "age_group never raises"))
    assert _shape(_op(result)) == ("RAISE", (("exc", "ValueError"),), -1, {-1})


def test_does_not_raise_an_error_is_unparsed():
    _unread(_outcome("does not raise an error")[0], "unparsed")


def test_a_raise_on_a_frame_with_no_result_role_is_no_outcome():
    text = "the function raises ValueError"
    result, _, _ = _outcome(text, FRAME_NO_RESULT)
    assert _unread(result, "no_outcome").span == (0, len(text))


def test_a_return_on_a_frame_with_no_result_role_is_no_outcome():
    _unread(_outcome("the result is 'x'", FRAME_NO_RESULT)[0], "no_outcome")


def test_a_prohibition_on_a_frame_with_no_result_role_is_no_outcome():
    _unread(_outcome("never raises ValueError", FRAME_NO_RESULT)[0], "no_outcome")


def test_an_outcome_stops_before_a_comma_a_stop_and_a_linker_and_reports_the_index_after_it():
    for text, stop in (("the result is 'x', rest", ","), ("the result is 'x'. rest", "."), ("the result is 'x' if age is under 5", "if")):
        tokens = tokenize(text, FRAME)
        result, after = parse_outcome(tokens, 0, fixture_lexicon(), FRAME)
        assert isinstance(result, Op)
        assert tokens[after].text == stop


def test_an_outcome_is_read_from_the_start_index_given():
    tokens = tokenize("Otherwise, the result is 'x'.", FRAME)
    result, after = parse_outcome(tokens, 2, fixture_lexicon(), FRAME)
    assert _shape(_op(result)) == ("RETURN", (("lit", "x"),), 1, None)
    assert tokens[after].text == "."


def test_text_that_is_no_outcome_is_unread_and_a_word_outside_the_lexicon_is_named():
    _unread(_outcome("'x'")[0], "unparsed")
    text = "whatever 'x'"
    assert _unread(_outcome(text)[0], "unread_token").span == (0, len("whatever"))


def test_a_return_with_no_operand_is_unparsed():
    _unread(_outcome("the result is")[0], "unparsed")


def test_a_return_with_an_unknown_word_as_its_operand_is_an_unread_token():
    text = "the result is heft"
    assert _unread(_outcome(text)[0], "unread_token").span == (text.index("heft"), len(text))


def test_a_subject_entry_names_this_callable_before_any_outcome_entry():
    for text in ("the function never raises ValueError", "it does not raise ValueError", "the method never raises ValueError"):
        result, _, _ = _outcome(text)
        assert _shape(_op(result)) == ("RAISE", (("exc", "ValueError"),), -1, {-1})
        assert result.span == (0, len(text))
    result, _, _ = _outcome("the method returns 'child'")
    assert _shape(_op(result)) == ("RETURN", (("lit", "child"),), 1, None)


def test_a_subject_entry_with_no_outcome_after_it_is_no_outcome_start():
    _unread(_outcome("the function 'x'")[0], "unparsed")


def test_copulas_and_determiners_are_read_by_role_so_a_lexicon_without_them_does_not_read_them():
    bare = Lexicon(tuple(e for e in FIXTURE_ENTRIES if e.form not in (("a",), ("is",))))
    _unread(_condition("a negative age", lexicon=bare)[0], "unread_token")
    _unread(_condition("age is under 13", lexicon=bare)[0], "unread_token")


def test_a_copula_before_a_string_literal_reads_equality_by_the_copula_role():
    # Rohan's rule (lead's decision on the brief row "key is 'a'", Q1): a copula followed directly by a value is equality.
    result, _, _ = _condition("name is 'a'", FRAME_MIXED)
    assert _shape(_op(result)) == ("COMPARE", (("role", "name"), ("lit", "a")), 1, {0})


def test_a_copula_negated_before_a_literal_reads_not_equal_as_sign_minus_one():
    result, _, _ = _condition("name is not 'a'", FRAME_MIXED)
    assert _shape(_op(result)) == ("COMPARE", (("role", "name"), ("lit", "a")), -1, {0})


def test_a_copula_before_a_number_reads_equality_with_the_integer_role():
    result, _, _ = _condition("age is 13")
    assert _shape(_op(result)) == ("COMPARE", (("role", "age"), ("lit", 13)), 1, {0})


def test_a_copula_before_a_word_outside_the_lexicon_is_still_an_unread_token():
    result, _, _ = _condition("age is whatever")
    _unread(result, "unread_token")


def test_a_copula_before_a_comparator_still_reads_the_comparator():
    result, _, _ = _condition("age is under 13")
    assert _shape(_op(result)) == ("COMPARE", (("role", "age"), ("lit", 13)), 1, {-1})


# ---- 2R unit 4: references and determiners (the rows are in tests/test_gse_code_refer.py; these are the parse layer's) ----

def test_a_determiner_no_reference_follows_is_not_accounted_for_and_the_word_after_it_is_refused():
    from gse_code_fixtures import fixture_lexicon_second
    result, _, tokens = _condition("the weather is under 13", lexicon=fixture_lexicon_second())
    assert _unread(result, "unread_token").span == tokens[1].span


def test_a_result_reference_as_a_condition_subject_is_result_misplaced_over_the_reference():
    from gse_code_fixtures import fixture_lexicon_second
    frame = Frame(("m", "f"), "function", (("age", "int"), ("result", "int")), ("age",), ("f",), "result")
    result, _, _ = _condition("the output is under 13", frame, fixture_lexicon_second())
    assert _unread(result, "result_misplaced").span == (0, len("the output"))
