"""Tests for uroboros/gse_code_operators.py (docs/BUILD_SPEC.md, 2C unit 11): one pure function per operator label, to the intent
language's terms. Every row of unit 9's table that is stated as a term is a test, read through unit 9's parser on the fixture lexicon,
with `age: int`, `weight: int` and `result: str`. Rows that need a tree the parser never emits (an empty conjunction it refuses first,
an unmapped sign set) are built by hand, in the shape unit 9 emits."""

import pytest

from gse_code_fixtures import fixture_lexicon
from uroboros import terms, values
from uroboros.gse_code_lexicon import LABELS
from uroboros.gse_code_operators import OPERATIONS, evaluate
from uroboros.gse_code_parse import Atom, Op, Unread, parse_condition, parse_outcome
from uroboros.gse_code_tokens import Frame, Token, tokenize

FRAME = Frame(
    ("m", "age_group"), "function", (("age", "int"), ("weight", "int"), ("result", "str")), ("age", "weight"), ("age_group",), "result",
)
FRAME_ONE_INT = Frame(("m", "f"), "function", (("age", "int"), ("result", "str")), ("age",), ("f",), "result")
FRAME_NO_RESULT = Frame(("m", "Box"), "class", (("age", "int"),), ("age",), ("Box",), "")
ALL = frozenset({-1, 0, 1})


def _condition(text: str, frame: Frame = FRAME):
    tokens = tokenize(text, frame)
    tree, _ = parse_condition(tokens, 0, fixture_lexicon(), frame)
    return tree


def _outcome(text: str, frame: Frame = FRAME):
    tokens = tokenize(text, frame)
    tree, _ = parse_outcome(tokens, 0, fixture_lexicon(), frame)
    return tree


def _role(name: str, sort: str = "int") -> terms.Role:
    return terms.Role(name, sort)


def _lit(value) -> terms.Lit:
    return terms.Lit(value)


def _token(kind: str, value, text: str | None = None) -> Token:
    return Token(text if text is not None else str(value), kind, (0, 0), value)


def _atom_role(name: str) -> Atom:
    return Atom(_token("INPUT", name, name), None)


def _atom_num(value: int) -> Atom:
    return Atom(_token("NUMBER", value), None)


def _cmp(label: str, value: int, signs: frozenset, sign: int = 1, name: str = "age") -> Op:
    return Op(label, (_atom_role(name), _atom_num(value)), sign, (0, 0), signs)


def _ev(text: str, frame: Frame = FRAME):
    return evaluate(_condition(text, frame), frame)


# ---- the table of unit 9, as terms ----


def test_age_is_under_13_is_lt_of_the_role_and_the_literal():
    assert _ev("age is under 13") == terms.Op("lt", (_role("age"), _lit(13)))


def test_age_is_not_under_13_is_ge_because_the_sign_complements_the_set():
    tree = _condition("age is not under 13")
    assert isinstance(tree, Op) and tree.sign == -1
    assert _ev("age is not under 13") == terms.Op("ge", (_role("age"), _lit(13)))


def test_not_under_13_with_no_subject_is_the_same_ge():
    assert _ev("not under 13", FRAME_ONE_INT) == terms.Op("ge", (_role("age"), _lit(13)))


def test_at_least_13_and_at_most_19_is_an_and_of_ge_and_le():
    assert _ev("age is at least 13 and at most 19") == terms.Op(
        "and", (terms.Op("ge", (_role("age"), _lit(13))), terms.Op("le", (_role("age"), _lit(19)))),
    )


def test_from_0_through_12_is_and_of_ge_and_le_with_the_ends_included():
    assert _ev("age is from 0 through 12") == terms.Op(
        "and", (terms.Op("ge", (_role("age"), _lit(0))), terms.Op("le", (_role("age"), _lit(12)))),
    )


def test_from_0_through_12_negated_is_the_or_of_the_two_ends_outside():
    assert _ev("age is not from 0 through 12") == terms.Op(
        "or", (terms.Op("lt", (_role("age"), _lit(0))), terms.Op("gt", (_role("age"), _lit(12)))),
    )


def test_from_0_to_12_exclusive_negated_is_the_or_of_the_ends_including_the_bounds():
    assert _ev("age is not from 0 to 12 exclusive") == terms.Op(
        "or", (terms.Op("le", (_role("age"), _lit(0))), terms.Op("ge", (_role("age"), _lit(12)))),
    )


def test_from_0_to_12_exclusive_is_the_and_of_gt_and_lt():
    assert _ev("age is from 0 to 12 exclusive") == terms.Op(
        "and", (terms.Op("gt", (_role("age"), _lit(0))), terms.Op("lt", (_role("age"), _lit(12)))),
    )


def test_age_is_13_and_14_read_as_two_equal_comparisons_is_empty_over_the_integers():
    tree = Op("AND", (_cmp("COMPARE", 13, frozenset({0})), _cmp("COMPARE", 14, frozenset({0}))), 1, (0, 0), None)
    assert evaluate(tree, FRAME) == "empty_condition"


def test_a_range_that_nothing_satisfies_over_the_integers_is_empty():
    tree = Op("AND", (_cmp("COMPARE", 13, frozenset({1})), _cmp("COMPARE", 14, frozenset({-1}))), 1, (0, 0), None)
    assert evaluate(tree, FRAME) == "empty_condition"


def test_a_conjunction_over_two_inputs_is_not_decided_empty():
    tree = Op("AND", (_cmp("COMPARE", 13, frozenset({1})), _cmp("COMPARE", 14, frozenset({-1}), name="weight")), 1, (0, 0), None)
    assert evaluate(tree, FRAME) == terms.Op("and", (terms.Op("gt", (_role("age"), _lit(13))), terms.Op("lt", (_role("weight"), _lit(14)))))


def test_an_or_is_never_decided_empty_here():
    assert _ev("age is under 13 or over 13") == terms.Op(
        "or", (terms.Op("lt", (_role("age"), _lit(13))), terms.Op("gt", (_role("age"), _lit(13)))),
    )


def test_the_result_is_child_is_eq_of_the_result_role_and_the_literal():
    assert evaluate(_outcome("the result is 'child'"), FRAME) == terms.Op("eq", (_role("result", "str"), _lit("child")))


def test_raises_ValueError_is_eq_of_the_result_role_and_the_raised_literal():
    assert evaluate(_outcome("raises ValueError"), FRAME) == terms.Op(
        "eq", (_role("result", "str"), _lit(values.Raised("ValueError"))),
    )


def test_never_raises_ValueError_is_the_same_term_with_the_sign_kept_on_the_tree():
    tree = _outcome("never raises ValueError")
    assert isinstance(tree, Op) and tree.sign == -1
    assert evaluate(tree, FRAME) == terms.Op("eq", (_role("result", "str"), _lit(values.Raised("ValueError"))))


def test_a_raise_on_a_frame_with_no_result_role_is_no_outcome():
    assert evaluate(_outcome("raises ValueError", FRAME_NO_RESULT), FRAME_NO_RESULT) == "no_outcome"


def test_a_raise_node_on_a_frame_with_no_result_role_is_no_outcome_before_the_operation_runs():
    tree = Op("RAISE", (Atom(_token("EXCEPTION", "ValueError"), None),), 1, (0, 0), None)
    assert evaluate(tree, FRAME_NO_RESULT) == "no_outcome"


def test_positive_is_gt_of_the_role_and_zero():
    assert _ev("positive", FRAME_ONE_INT) == terms.Op("gt", (_role("age"), _lit(0)))


def test_a_negative_age_is_lt_of_the_role_and_zero():
    assert _ev("a negative age") == terms.Op("lt", (_role("age"), _lit(0)))


def test_nonnegative_is_ge_of_the_role_and_zero():
    assert _ev("nonnegative", FRAME_ONE_INT) == terms.Op("ge", (_role("age"), _lit(0)))


def test_age_is_not_positive_is_le_because_the_sign_complements_the_sign_set():
    assert _ev("age is not positive") == terms.Op("le", (_role("age"), _lit(0)))


def test_another_role_is_an_operand_the_language_can_state():
    assert _ev("age is under weight") == terms.Op("lt", (_role("age"), _role("weight")))


def test_a_decimal_literal_becomes_the_float_its_source_text_gives():
    assert _ev("age is above 1.5") == terms.Op("gt", (_role("age"), _lit(1.5)))
    assert _ev("age is above 0.1") == terms.Op("gt", (_role("age"), _lit(0.1)))


def test_an_unread_tree_is_its_refusal_name():
    assert evaluate(_condition("age is under heft"), FRAME) == "unread_token"


def test_a_label_outside_operations_is_a_value_error():
    tree = Op("IMPLIES", (_cmp("COMPARE", 13, frozenset({-1})),), 1, (0, 0), None)
    with pytest.raises(ValueError):
        evaluate(tree, FRAME)


# ---- rules the table does not state ----


def test_a_compare_whose_complement_is_empty_is_empty_condition():
    assert evaluate(_cmp("COMPARE", 13, ALL, sign=-1), FRAME) == "empty_condition"
    assert evaluate(_cmp("COMPARE", 13, frozenset(), sign=-1), FRAME) == "empty_condition"


def test_a_sign_set_that_is_not_one_of_the_six_is_unparsed():
    assert evaluate(_cmp("COMPARE", 13, frozenset(), sign=1), FRAME) == "unparsed"
    assert evaluate(_cmp("COMPARE", 13, ALL, sign=1), FRAME) == "unparsed"


def test_a_range_with_no_sign_set_is_range_unspecified():
    tree = Op("BETWEEN", (_atom_role("age"), _atom_num(0), _atom_num(12)), 1, (0, 0), None)
    assert evaluate(tree, FRAME) == "range_unspecified"


def test_operations_keys_are_labels_the_lexicon_names():
    assert set(OPERATIONS) == {"COMPARE", "BETWEEN", "SIGN", "RETURN", "RAISE", "AND", "OR"}
    assert set(OPERATIONS) <= set(LABELS)

