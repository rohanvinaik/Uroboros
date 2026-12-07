"""Tests for uroboros/gse_code_tokens.py (docs/BUILD_SPEC.md, 2C unit 8): prose to typed tokens with exact spans. The frame is
built by hand where a test needs one, and from a brief's declarations where it needs frame_for."""

from fractions import Fraction

import pytest

from uroboros.brief import read_brief
from uroboros.gse_code_tokens import KINDS, Frame, Token, frame_for, tokenize

FRAME = Frame(
    ("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group",), "result",
)

SOURCE = '''
class MinStack:
    def __init__(self):
        self.items = []

    def push(self, value: int) -> None:
        self.items.append(value)

def age_group(age: int) -> str:
    return "child"
'''


def _tokens(text: str, frame: Frame = FRAME) -> tuple[Token, ...]:
    return tokenize(text, frame)


def _pairs(text: str, frame: Frame = FRAME) -> list[tuple[str, str]]:
    return [(token.kind, token.text) for token in _tokens(text, frame)]


def test_the_kinds_are_the_nine_named_in_the_spec():
    assert KINDS == ("WORD", "NUMBER", "STRING", "BOOL", "NONE", "EXCEPTION", "INPUT", "FUNCTION", "PUNCT")


def test_if_age_is_under_thirteen_reads_the_words_the_input_the_number_and_the_stop():
    tokens = _tokens("If age is under 13.")
    assert [(t.kind, t.text) for t in tokens] == [
        ("WORD", "If"), ("INPUT", "age"), ("WORD", "is"), ("WORD", "under"), ("NUMBER", "13"), ("PUNCT", "."),
    ]
    assert tokens[0].value == "if"
    assert tokens[1].value == "age"
    assert tokens[4].value == 13


def test_a_capitalised_plural_of_an_input_is_an_input_and_a_decimal_is_an_exact_fraction():
    tokens = _tokens("Ages are below 5.0")
    assert [(t.kind, t.text) for t in tokens] == [
        ("INPUT", "Ages"), ("WORD", "are"), ("WORD", "below"), ("NUMBER", "5.0"),
    ]
    assert tokens[0].value == "age"
    assert tokens[3].value == Fraction(5)
    assert isinstance(tokens[3].value, Fraction)


def test_a_quoted_string_is_read_with_its_value_and_no_quotes():
    tokens = _tokens("the result is 'child'")
    assert [(t.kind, t.text) for t in tokens] == [
        ("WORD", "the"), ("WORD", "result"), ("WORD", "is"), ("STRING", "'child'"),
    ]
    assert tokens[3].value == "child"


def test_a_possessive_apostrophe_is_part_of_the_word_and_never_opens_a_string():
    assert _pairs("it's -5") == [("WORD", "it's"), ("NUMBER", "-5")]


def test_a_hyphen_inside_a_word_keeps_the_word_whole():
    assert _pairs("x-5") == [("WORD", "x-5")]


def test_a_built_in_exception_is_an_exception_token_with_its_name():
    tokens = _tokens("raises ValueError")
    assert [(t.kind, t.text) for t in tokens] == [("WORD", "raises"), ("EXCEPTION", "ValueError")]
    assert tokens[1].value == "ValueError"


def test_true_or_none_reads_a_bool_a_word_and_none():
    assert _pairs("True or None") == [("BOOL", "True"), ("WORD", "or"), ("NONE", "None")]


def test_a_declared_function_followed_by_a_call_is_a_function_token_then_the_punctuation_and_the_number():
    assert _pairs("age_group(3)") == [
        ("FUNCTION", "age_group"), ("PUNCT", "("), ("NUMBER", "3"), ("PUNCT", ")"),
    ]


def test_two_character_operators_are_one_token():
    assert _pairs("a <= b") == [("WORD", "a"), ("PUNCT", "<="), ("WORD", "b")]


def test_every_token_text_is_the_slice_of_its_span_and_the_spans_cover_no_overlap():
    text = "If age is under 13, the result is 'child' and it's -5; x-5 <= Ages."
    tokens = _tokens(text)
    last_end = 0
    for token in tokens:
        assert token.text == text[token.span[0]:token.span[1]]
        assert token.span[0] >= last_end
        last_end = token.span[1]


def test_an_unclosed_quote_is_a_punct_token():
    assert _pairs("'child") == [("PUNCT", "'"), ("WORD", "child")]


def test_a_negative_number_after_a_word_with_a_space_is_one_number():
    assert _pairs("under -5") == [("WORD", "under"), ("NUMBER", "-5")]


def test_a_minus_after_an_open_bracket_is_punctuation_and_the_number_stands_alone():
    assert _pairs("(-5)") == [("PUNCT", "("), ("PUNCT", "-"), ("NUMBER", "5"), ("PUNCT", ")")]


def test_a_word_is_lowercased_in_its_value_and_kept_as_written_in_its_text():
    tokens = _tokens("Under")
    assert tokens[0].text == "Under"
    assert tokens[0].value == "under"


def test_an_input_name_is_the_parameter_name_in_its_value():
    tokens = _tokens("age")
    assert tokens[0].kind == "INPUT"
    assert tokens[0].value == "age"


def test_the_frame_for_a_method_has_its_parameters_and_its_result_role():
    brief = read_brief("If value is 1.", "m", SOURCE)
    frame = frame_for(brief, ("m", "MinStack", "push"))
    assert frame.path == ("m", "MinStack", "push")
    assert frame.kind == "method"
    assert frame.roles == (("value", "int"), ("result", "none"))
    assert frame.inputs == ("value",)
    assert frame.result_role == "result"
    assert "push" in frame.callables
    assert "age_group" in frame.callables
    assert "MinStack" in frame.callables


def test_the_frame_for_a_class_has_no_result_role():
    brief = read_brief("It is 1.", "m", SOURCE)
    frame = frame_for(brief, ("m", "MinStack"))
    assert frame.kind == "class"
    assert frame.result_role == ""
    assert frame.inputs == ()


def test_the_frame_for_an_undeclared_path_is_a_key_error():
    brief = read_brief("It is 1.", "m", SOURCE)
    with pytest.raises(KeyError):
        frame_for(brief, ("m", "Missing"))


def test_a_method_frame_reads_the_method_name_as_a_function_token():
    brief = read_brief("It is 1.", "m", SOURCE)
    frame = frame_for(brief, ("m", "MinStack", "push"))
    assert _pairs("push(1)", frame) == [("FUNCTION", "push"), ("PUNCT", "("), ("NUMBER", "1"), ("PUNCT", ")")]


def test_tokenize_is_deterministic_for_the_same_text_and_frame():
    text = "If age is under 13."
    assert _tokens(text) == _tokens(text)


# 2R unit 3: number words are NUMBER tokens; Frame.registers defaults to both registers (docs/BUILD_SPEC.md, Phase 2R, unit 3).
PAY = Frame(
    ("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result",
)
TWO_PARAM = Frame(("m", "f"), "function", (("two", "int"), ("result", "int")), ("two",), ("f",), "result")


def test_a_number_word_is_a_number_token_with_its_integer_value_and_the_word_as_written():
    tokens = _tokens("If hours is zero", PAY)
    assert [(t.kind, t.text) for t in tokens] == [
        ("WORD", "If"), ("INPUT", "hours"), ("WORD", "is"), ("NUMBER", "zero"),
    ]
    assert tokens[3].value == 0


def test_a_number_word_is_read_case_insensitively():
    tokens = _tokens("divided by Two", PAY)
    assert [(t.kind, t.text) for t in tokens] == [("WORD", "divided"), ("WORD", "by"), ("NUMBER", "Two")]
    assert tokens[2].value == 2


def test_a_hyphenated_word_containing_a_number_word_stays_one_word():
    assert _pairs("one-time", PAY) == [("WORD", "one-time")]


def test_a_word_that_only_contains_a_number_word_stays_one_word():
    assert _pairs("tens", PAY) == [("WORD", "tens")]
    assert _pairs("none", PAY) == [("WORD", "none")]
    assert _pairs("someone", PAY) == [("WORD", "someone")]


def test_no_one_reads_a_word_then_a_number_token_with_value_one():
    tokens = _tokens("no one", PAY)
    assert [(t.kind, t.text) for t in tokens] == [("WORD", "no"), ("NUMBER", "one")]
    assert tokens[1].value == 1


def test_a_parameter_named_like_a_number_word_is_an_input_first():
    tokens = _tokens("two is one", TWO_PARAM)
    assert [(t.kind, t.text) for t in tokens] == [("INPUT", "two"), ("WORD", "is"), ("NUMBER", "one")]
    assert tokens[0].value == "two"


def test_a_frame_built_with_no_registers_names_both_registers():
    assert PAY.registers == ("first", "second")


def test_every_token_span_is_the_text_read_at_its_span():
    text = "If hours is zero, the result is Two; no one-time one."
    for token in _tokens(text, PAY):
        assert token.text == text[token.span[0]:token.span[1]]
