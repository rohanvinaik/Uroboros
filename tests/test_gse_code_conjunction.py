"""Tests for the conjoined conditions, `then` and a trailing `when` (docs/BUILD_SPEC.md, 2R unit 8): pinned rows, no grammar of its own.
The unit's table is read through `gse_code.read` on `fixture_lexicon_second()`. Frames: `pay`: `def pay(hours: int, rate: int) -> int`;
`fare`: `def fare(distance: int, stops: int) -> int`. The sentence of the 2026-12-07 held-out set of the 4B's clause "If X is zero and Y is zero
then <callable name> is zero." is not pinned here (the lead's decision): the row for it uses a fresh sentence of the same shape, with other
roles and numbers (`fare`, `distance`, `stops`)."""

from gse_code_fixtures import fixture_lexicon_second
from uroboros import terms, values
from uroboros.gse_code import read
from uroboros.gse_code_tokens import Frame

PAY = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result")
FARE = Frame(
    ("m", "fare"), "function", (("distance", "int"), ("stops", "int"), ("result", "int")), ("distance", "stops"), ("fare",), "result",
)


def _read(text: str, frame: Frame):
    return read(text, frame, fixture_lexicon_second(), span=(0, len(text)), id_prefix="s1")


def _role(name: str, sort: str = "int") -> terms.Role:
    return terms.Role(name, sort)


def _lit(value) -> terms.Lit:
    return terms.Lit(value)


def _op(name: str, *args) -> terms.Op:
    return terms.Op(name, tuple(args))


def _one(text: str, frame: Frame):
    reading = _read(text, frame)
    assert reading.code == "read", (text, reading.refused)
    (ob,) = reading.obligations
    return ob


def test_if_hours_under_10_and_rate_over_5_is_a_conjunction_of_the_two_comparisons():
    ob = _one("If hours is under 10 and rate is over 5, the result is 0.", PAY)
    assert ob.applicability == _op("and", _op("lt", _role("hours"), _lit(10)), _op("gt", _role("rate"), _lit(5)))
    assert ob.body == _op("eq", _role("result"), _lit(0))


def test_if_then_with_a_conjoined_condition_of_two_equalities():
    ob = _one("If distance is 0 and stops is 0 then the result is 0.", FARE)
    assert ob.applicability == _op("and", _op("eq", _role("distance"), _lit(0)), _op("eq", _role("stops"), _lit(0)))
    assert ob.body == _op("eq", _role("result"), _lit(0))


def test_a_fronted_if_with_then_and_number_words_reads_the_callable_name_as_the_result():
    ob = _one("If distance is one and stops is three then fare is five.", FARE)
    assert ob.applicability == _op("and", _op("eq", _role("distance"), _lit(1)), _op("eq", _role("stops"), _lit(3)))
    assert ob.body == _op("eq", _role("result"), _lit(5))


def test_a_trailing_when_with_a_conjoined_condition():
    ob = _one("The result is 0 when distance is 1 and stops is 2.", FARE)
    assert ob.applicability == _op("and", _op("eq", _role("distance"), _lit(1)), _op("eq", _role("stops"), _lit(2)))
    assert ob.body == _op("eq", _role("result"), _lit(0))


def test_a_callable_name_outcome_with_a_disjoined_trailing_when():
    ob = _one("fare is 0 when distance is 1 or stops is 2.", FARE)
    assert ob.applicability == _op("or", _op("eq", _role("distance"), _lit(1)), _op("eq", _role("stops"), _lit(2)))
    assert ob.body == _op("eq", _role("result"), _lit(0))


def test_a_modal_raise_under_a_disjoined_condition_of_two_negative_tests():
    ob = _one("The code must raise ValueError when distance is negative or stops is negative.", FARE)
    assert ob.applicability == _op("or", _op("lt", _role("distance"), _lit(0)), _op("lt", _role("stops"), _lit(0)))
    assert ob.body == _op("eq", _role("result"), _lit(values.Raised("ValueError")))


def test_a_comma_before_then_is_read_and_the_condition_is_the_single_comparison():
    ob = _one("If distance is 1, then the result is 0.", FARE)
    assert ob.applicability == _op("eq", _role("distance"), _lit(1))
    assert ob.body == _op("eq", _role("result"), _lit(0))


def test_a_mixed_and_or_condition_is_refused_and_or_mixed():
    reading = _read("If distance is under 3 and over 1 or equal to 5, the result is 0.", FARE)
    assert reading.code == "refused"
    assert [r.why for r in reading.refused] == ["and_or_mixed"]


def test_a_sentence_with_a_second_clause_after_then_is_refused_whole_and_never_partly_read():
    text = "If distance is 1 and stops is 2, then the result is 0 and distance is 3."
    reading = _read(text, FARE)
    assert reading.code == "refused"
    assert reading.obligations == ()


def test_a_condition_naming_no_role_is_refused_unread_token():
    reading = _read("If distance is 1 and f is 2", FARE)
    assert reading.code == "refused"
    assert [r.why for r in reading.refused] == ["unread_token"]
