"""Tests for uroboros/gse_code_outcome.py (docs/BUILD_SPEC.md, 2R unit 5): an outcome is a predicate whose subject is the result role. Every row of the
unit's table is a test, on `fixture_lexicon_second()`. The frames: `band`: `def band(n: int) -> int`; `grade`: `def grade(mark: int) -> str`;
`pay`: `def pay(hours: int, rate: int) -> int`; `fare`: `def fare(distance: int, stops: int) -> int`. The lead's rulings of 2026-12-07 are kept: the row
`Hours is at least 0.` is refused `antecedent_unattached` (the built reader's refusal of a fronted condition with no outcome; unit 5a's description)."""

import pytest

from gse_code_fixtures import fixture_lexicon, fixture_lexicon_second
from uroboros import terms, values
from uroboros.evaluate import UNLISTED, evaluate
from uroboros.gse_code import Reading, read
from uroboros.gse_code_outcome import parse_outcome_predicate, starts_outcome
from uroboros.gse_code_parse import Op, Reader, Unread
from uroboros.gse_code_tokens import Frame, tokenize
from uroboros.obligations import claim, sign_at

BAND = Frame(("m", "band"), "function", (("n", "int"), ("result", "int")), ("n",), ("band",), "result")
GRADE = Frame(("m", "grade"), "function", (("mark", "int"), ("result", "str")), ("mark",), ("grade",), "result")
PAY = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result")
FARE = Frame(("m", "fare"), "function", (("distance", "int"), ("stops", "int"), ("result", "int")), ("distance", "stops"), ("fare",), "result")
NO_RESULT = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int")), ("hours", "rate"), ("pay",), "")
TRUE = terms.Lit(True)
RESULT = terms.Role("result", "int")
N = terms.Role("n", "int")
HOURS = terms.Role("hours", "int")
RATE = terms.Role("rate", "int")
RAISES = terms.Lit(values.Raised("ValueError"))


def _op(name: str, *args) -> terms.Op:
    return terms.Op(name, tuple(args))


def _lit(value) -> terms.Lit:
    return terms.Lit(value)


def _read(text: str, frame: Frame = BAND, lexicon=None) -> Reading:
    return read(text, frame, lexicon or fixture_lexicon_second(), span=(0, len(text)), id_prefix="s1")


def _one(text: str, frame: Frame = BAND):
    reading = _read(text, frame)
    assert reading.code == "read", (text, reading.refused)
    (ob,) = reading.obligations
    return ob.sign, ob.applicability, ob.body


def _whys(reading: Reading) -> list[str]:
    return [r.why for r in reading.refused]


ROWS = [
    ("The result is at least 0.", BAND, "required", TRUE, _op("ge", RESULT, _lit(0))),
    ("The result is never below zero.", BAND, "forbidden", TRUE, _op("lt", RESULT, _lit(0))),
    ("The result must be at least 0.", BAND, "required", TRUE, _op("ge", RESULT, _lit(0))),
    ("The result must not be negative.", BAND, "forbidden", TRUE, _op("lt", RESULT, _lit(0))),
    ("The result must not exceed hours.", PAY, "forbidden", TRUE, _op("gt", RESULT, HOURS)),
    ("The output must never exceed 500.", PAY, "forbidden", TRUE, _op("gt", RESULT, _lit(500))),
    ("Result is no more than 500.", PAY, "required", TRUE, _op("le", RESULT, _lit(500))),
    ("If hours exceeds rate, the result is 1.", PAY, "required", _op("gt", HOURS, RATE), _op("eq", RESULT, _lit(1))),
    ("pay must not return a negative number.", PAY, "forbidden", TRUE, _op("lt", RESULT, _lit(0))),
    ("The result is a negative number.", BAND, "required", TRUE, _op("lt", RESULT, _lit(0))),
    ("The result is not 0.", BAND, "forbidden", TRUE, _op("eq", RESULT, _lit(0))),
    ("The result must not be 0.", BAND, "forbidden", TRUE, _op("eq", RESULT, _lit(0))),
    ("The result is from 0 through 10.", BAND, "required", TRUE, _op("and", _op("ge", RESULT, _lit(0)), _op("le", RESULT, _lit(10)))),
    ("The result is not from 0 through 10.", BAND, "forbidden", TRUE, _op("and", _op("ge", RESULT, _lit(0)), _op("le", RESULT, _lit(10)))),
    ("If n is not under 10, the result must not be 3.", BAND, "forbidden", _op("ge", N, _lit(10)), _op("eq", RESULT, _lit(3))),
    ("If mark is at least 50, result must be 'pass'.", GRADE, "required", _op("ge", terms.Role("mark", "int"), _lit(50)),
     _op("eq", terms.Role("result", "str"), _lit("pass"))),
    ("If the input mark is under 50, the output must be 'fail'.", GRADE, "required", _op("lt", terms.Role("mark", "int"), _lit(50)),
     _op("eq", terms.Role("result", "str"), _lit("fail"))),
    ("fare is 0 when distance is 0.", FARE, "required", _op("eq", terms.Role("distance", "int"), _lit(0)), _op("eq", RESULT, _lit(0))),
    ("The code must raise ValueError when hours is negative.", PAY, "required", _op("lt", HOURS, _lit(0)), _op("eq", RESULT, RAISES)),
    ("The code must never raise ValueError.", PAY, "forbidden", TRUE, _op("eq", RESULT, RAISES)),
    ("The function must not raise ValueError when hours is 5.", PAY, "forbidden", _op("eq", HOURS, _lit(5)), _op("eq", RESULT, RAISES)),
    ("The result should be 5.", BAND, "required", TRUE, _op("eq", RESULT, _lit(5))),
    ("The result shall be 5.", BAND, "required", TRUE, _op("eq", RESULT, _lit(5))),
    ("The result will be 5.", BAND, "required", TRUE, _op("eq", RESULT, _lit(5))),
    ("The result must be positive.", BAND, "required", TRUE, _op("gt", RESULT, _lit(0))),
    ("The return value must not exceed rate.", PAY, "forbidden", TRUE, _op("gt", RESULT, RATE)),
    ("The result is 5.", BAND, "required", TRUE, _op("eq", RESULT, _lit(5))),
    ("The result is 5 or more.", BAND, "required", TRUE, _op("ge", RESULT, _lit(5))),
]


@pytest.mark.parametrize("text, frame, sign, applicability, body", ROWS, ids=[row[0] for row in ROWS])
def test_the_table_rows(text, frame, sign, applicability, body):
    assert _one(text, frame) == (sign, applicability, body)


def test_a_negated_outcome_is_the_forbidden_form_and_evaluates_as_the_complement_comparison():
    domain = (-2, -1, 0, 1, 2, values.Raised("ValueError"), UNLISTED)
    ge = _read("The result is at least 0.").obligations[0]
    lt = _read("The result is never below zero.").obligations[0]
    assert ge.sign == "required" and lt.sign == "forbidden"
    assert sign_at(ge, None, domain, {}) == sign_at(lt, None, domain, {})
    for value in domain:
        assert evaluate(claim(ge), {"result": value}) == evaluate(claim(lt), {"result": value})


@pytest.mark.parametrize("text, code, why", [
    ("The result is an integer.", "non_bearing", None),
    ("The result is a string.", "refused", "type_mismatch"),
    ("The result is never.", "refused", "unparsed"),
    ("The result never must be 5.", "refused", "unparsed"),
    ("The result must never not be 5.", "refused", "unparsed"),
    ("It must be 5.", "refused", "unparsed"),
    ("Hours is at least 0.", "refused", "antecedent_unattached"),
    ("The result is 'a'.", "refused", "type_mismatch"),
])
def test_the_refusals(text, code, why):
    frame = PAY if text.startswith("Hours") else BAND
    reading = _read(text, frame)
    assert reading.code == code
    if why is not None:
        assert _whys(reading) == [why]


def test_a_word_the_lexicon_does_not_hold_is_the_refusal():
    reading = _read("The result cannot be negative.")
    assert [(r.why, r.text) for r in reading.refused] == [("unread_token", "cannot")]
    reading = _read("The code must raise ZeroDivisionError when dividing by zero.", PAY)
    assert [(r.why, r.text) for r in reading.refused] == [("unread_token", "dividing")]


def test_an_outcome_on_a_callable_with_no_result_role_is_no_outcome():
    assert _whys(_read("The result is at least 0.", NO_RESULT)) == ["no_outcome"]


def test_the_rule_fires_from_the_second_registers_entries():
    assert _read("The result is at least 0.", BAND, fixture_lexicon()).code == "refused"


def test_a_raise_with_a_modal_is_a_negated_raise_on_the_op():
    tokens = tokenize("The code must never raise ValueError.", PAY)
    tree, after = parse_outcome_predicate(Reader(tokens, fixture_lexicon_second(), PAY), 0)
    assert isinstance(tree, Op) and tree.label == "RAISE" and tree.sign == -1 and tree.signs == frozenset({-1})
    assert after == len(tokens) - 1


def test_a_negated_outcome_keeps_sign_minus_one_on_the_op():
    tokens = tokenize("The result must not exceed hours", PAY)
    tree, after = parse_outcome_predicate(Reader(tokens, fixture_lexicon_second(), PAY), 0)
    assert isinstance(tree, Op) and tree.label == "COMPARE" and tree.sign == -1 and tree.signs == frozenset({1})
    assert after == len(tokens)


def test_a_failed_outcome_is_an_unread():
    tokens = tokenize("The result is never", BAND)
    tree, _ = parse_outcome_predicate(Reader(tokens, fixture_lexicon_second(), BAND), 0)
    assert isinstance(tree, Unread) and tree.why == "unparsed"


@pytest.mark.parametrize("text, expected", [
    ("The result is 5", True), ("the output must be 5", True), ("pay returns 5", True), ("The code must raise ValueError", True),
    ("It returns 5", True), ("The result", False), ("the hours is 5", False), ("It must be 5", False), ("hours is 5", False),
])
def test_starts_outcome(text, expected):
    reader = Reader(tokenize(text, PAY), fixture_lexicon_second(), PAY)
    assert starts_outcome(reader, 0) is expected
