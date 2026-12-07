"""Tests for uroboros/gse_code_refer.py (docs/BUILD_SPEC.md, 2R unit 4): the references the reader takes (a parameter with an optional
determiner and "input", the result words, the callable's own name) and where a determiner is accounted for. Every row of the unit's table is a
test, on `fixture_lexicon_second()`, with `pay`: `def pay(hours: int, rate: int) -> int`. The row that needs an outcome headed by a result
reference ("the output is 5") is unit 5's (the lead, 2026-12-07); here its condition half is asserted through `parse_condition`."""

import pytest

from gse_code_fixtures import fixture_lexicon_second
from uroboros import terms
from uroboros.gse_code import Reading, read
from uroboros.gse_code_operators import evaluate
from uroboros.gse_code_parse import Atom, Op, Reader, Unread, parse_condition
from uroboros.gse_code_refer import Reference, determiner_before, input_reference, result_reference
from uroboros.gse_code_tokens import Frame, tokenize

PAY = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result")
PAY_BAND = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay", "band"), "result")
OUTPUT_PARAM = Frame(("m", "f"), "function", (("output", "int"), ("result", "int")), ("output",), ("f",), "result")
RESULT_PARAM = Frame(("m", "f"), "function", (("result", "int"), ("result_", "int")), ("result",), ("f",), "result_")
NO_RESULT = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int")), ("hours", "rate"), ("pay",), "")
HOURS = terms.Role("hours", "int")
RATE = terms.Role("rate", "int")
TRUE = terms.Lit(True)


def _reader(text: str, frame: Frame = PAY) -> Reader:
    return Reader(tokenize(text, frame), fixture_lexicon_second(), frame)


def _input(text: str, frame: Frame = PAY):
    reader = _reader(text, frame)
    return input_reference(reader, 0, len(reader.tokens))


def _result(text: str, frame: Frame = PAY):
    reader = _reader(text, frame)
    return result_reference(reader, 0, len(reader.tokens))


def _read(text: str, frame: Frame = PAY) -> Reading:
    return read(text, frame, fixture_lexicon_second(), span=(0, len(text)), id_prefix="s1")


def _is_result_atom(atom: Atom, role: str = "result") -> None:
    assert atom.token.kind == "INPUT" and atom.token.value == role


# ---- input_reference ----

def test_input_reference_takes_a_determiner_and_names_the_parameter():
    ref = _input("the hours")
    assert ref == Reference(Atom(tokenize("the hours", PAY)[1], None), 2, "input")


@pytest.mark.parametrize("text, after", [("the input hours", 3), ("an input hours", 3), ("input hours", 2), ("hours", 1)])
def test_input_reference_takes_the_whole_phrase_with_the_word_input(text, after):
    ref = _input(text)
    assert ref is not None and ref.kind == "input" and ref.next == after
    assert ref.atom.token.kind == "INPUT" and ref.atom.token.value == "hours" and ref.atom.entry is None


def test_input_reference_is_none_for_a_word_that_is_no_parameter():
    assert _input("the weather") is None
    assert _input("the result") is None


# ---- result_reference ----

@pytest.mark.parametrize("text, after", [("the result", 2), ("result", 1), ("the output", 2), ("output", 1), ("the return value", 3),
                                         ("return value", 2), ("the returned value", 3), ("returned value", 2)])
def test_result_reference_names_the_result_role(text, after):
    ref = _result(text)
    assert ref is not None and ref.kind == "result" and ref.next == after
    _is_result_atom(ref.atom)
    comparison = Op("COMPARE", (ref.atom, Atom(tokenize("1", PAY)[0], None)), 1, (0, 1), frozenset({1}))
    assert evaluate(comparison, PAY) == terms.Op("gt", (terms.Role("result", "int"), terms.Lit(1)))


def test_result_reference_takes_the_callables_own_name():
    ref = _result("pay")
    assert ref is not None and ref.kind == "callable" and ref.next == 1
    _is_result_atom(ref.atom)


def test_result_reference_is_none_for_another_declared_callable():
    assert _result("band", PAY_BAND) is None


def test_a_declared_parameter_wins_over_a_result_word():
    assert _result("the output", OUTPUT_PARAM) is None
    ref = _input("the output", OUTPUT_PARAM)
    assert ref is not None and ref.atom.token.value == "output"


def test_a_parameter_named_result_moves_the_result_role_to_result_underscore():
    ref = _result("the output", RESULT_PARAM)
    assert ref is not None
    _is_result_atom(ref.atom, "result_")
    assert _result("result", RESULT_PARAM) is None
    assert _input("result", RESULT_PARAM) is not None


def test_a_frame_with_no_result_role_has_no_result_reference():
    assert _result("the result", NO_RESULT) is None
    assert _result("pay", NO_RESULT) is None


# ---- determiner_before ----

def test_determiner_before_passes_a_determiner_only_when_a_reference_follows():
    reader = _reader("the hours")
    assert determiner_before(reader, 0, 2) == 1
    reader = _reader("the weather")
    assert determiner_before(reader, 0, 2) == 0
    reader = _reader("the result")
    assert determiner_before(reader, 0, 2) == 1
    reader = _reader("hours")
    assert determiner_before(reader, 0, 1) == 0


# ---- conditions ----

def _condition(text: str, frame: Frame):
    tokens = tokenize(text, frame)
    tree, after = parse_condition(tokens, 0, fixture_lexicon_second(), frame)
    return tree, after, tokens


def test_the_condition_half_of_the_output_row_reads_the_parameter_named_result():
    tree, after, tokens = _condition("result is under 10", RESULT_PARAM)
    assert isinstance(tree, Op) and after == len(tokens)
    assert evaluate(tree, RESULT_PARAM) == terms.Op("lt", (terms.Role("result", "int"), terms.Lit(10)))


def test_a_determiner_before_the_subject_reads():
    reading = _read("If the hours is under 10, the result is 5.")
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.applicability == terms.Op("lt", (HOURS, terms.Lit(10)))


def test_a_determiner_before_an_operand_reads():
    reading = _read("If hours is under the rate, the result is 5.")
    assert reading.code == "read"
    assert reading.obligations[0].applicability == terms.Op("lt", (HOURS, RATE))


def test_the_input_phrase_reads_as_the_parameter():
    reading = _read("If the input hours is over 5, the result is 0.")
    assert reading.code == "read"
    assert reading.obligations[0].applicability == terms.Op("gt", (HOURS, terms.Lit(5)))


def test_a_determiner_before_an_unread_word_is_refused_on_the_word():
    reading = _read("If the weather is bad, the result is 5.")
    assert reading.code == "refused"
    assert [(r.why, r.text) for r in reading.refused] == [("unread_token", "weather")]


@pytest.mark.parametrize("text, shown", [
    ("If the output is under 10, the result is 5.", "the output"),
    ("If pay is under 10, the result is 5.", "pay"),
    ("If hours is under the result, the result is 5.", "the result"),
    ("If hours is under pay, the result is 5.", "pay"),
])
def test_a_result_reference_in_a_condition_or_as_an_operand_is_result_misplaced(text, shown):
    reading = _read(text)
    assert reading.code == "refused"
    assert "result_misplaced" in [r.why for r in reading.refused]


def test_a_result_misplaced_refusal_is_over_the_reference():
    tree, _, tokens = _condition("the output is under 10", PAY)
    assert isinstance(tree, Unread) and tree.why == "result_misplaced"
    assert "the output is under 10"[tree.span[0]:tree.span[1]] == "the output"


def test_a_callable_with_no_result_role_refuses_an_outcome_no_outcome():
    reading = _read("If hours is under 10, the result is 5.", NO_RESULT)
    assert reading.code == "refused" and [r.why for r in reading.refused] == ["no_outcome"]
