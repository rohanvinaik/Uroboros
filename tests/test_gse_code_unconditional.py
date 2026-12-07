"""Tests for Phase 2R unit 1 (docs/BUILD_SPEC.md, 2R unit 1): an outcome with no condition is a rule claim under `Lit(True)`. Every row of
the unit's table is a test, on the fixture lexicon and `band`: `def band(n: int) -> int`."""

from gse_code_fixtures import fixture_lexicon
from uroboros import terms, values
from uroboros.gse_code import Reading, read
from uroboros.gse_code_tokens import Frame

BAND = Frame(("m", "band"), "function", (("n", "int"), ("result", "int")), ("n",), ("band",), "result")
N = terms.Role("n", "int")
RESULT = terms.Role("result", "int")
TRUE = terms.Lit(True)


def _read(text: str) -> Reading:
    return read(text, BAND, fixture_lexicon(), span=(0, len(text)), id_prefix="s1")


def _is(value: object) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(value)))


def _lt(bound: int) -> terms.Op:
    return terms.Op("lt", (N, terms.Lit(bound)))


def _whys(reading: Reading) -> list[str]:
    return [r.why for r in reading.refused]


def test_an_unconditional_result_is_a_required_rule_under_lit_true():
    reading = _read("The result is 5.")
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.id == "s1.1"
    assert ob.sign == "required"
    assert ob.body == _is(5)
    assert ob.applicability == TRUE


def test_an_unconditional_raise_is_a_required_raise_under_lit_true():
    reading = _read("The function raises ValueError.")
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.sign == "required"
    assert ob.body == _is(values.Raised("ValueError"))
    assert ob.applicability == TRUE


def test_a_never_raises_with_no_condition_is_unchanged_forbidden_under_lit_true():
    reading = _read("The function never raises ValueError.")
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.sign == "forbidden"
    assert ob.body == _is(values.Raised("ValueError"))
    assert ob.applicability == TRUE


def test_a_conditional_and_an_unconditional_outcome_are_two_obligations_the_second_under_lit_true():
    reading = _read("If n is under 10, the result is 5; the result is 7.")
    assert reading.code == "read"
    first, second = reading.obligations
    assert (first.body, first.applicability) == (_is(5), _lt(10))
    assert (second.body, second.applicability) == (_is(7), TRUE)


def test_an_otherwise_after_a_condition_is_unchanged_the_complement():
    reading = _read("If n is under 10, the result is 5; otherwise, the result is 7.")
    assert reading.code == "read"
    assert reading.obligations[1].applicability == terms.Op("not", (_lt(10),))


def test_an_otherwise_after_an_unconditional_rule_is_complement_empty():
    reading = _read("The result is 5; otherwise, the result is 7.")
    assert reading.code == "refused"
    assert _whys(reading) == ["complement_empty"]


def test_an_otherwise_with_no_rule_before_it_is_unchanged_complement_scope():
    reading = _read("Otherwise, the result is 5.")
    assert reading.code == "refused"
    assert _whys(reading) == ["complement_scope"]


def test_an_outcome_with_nothing_to_say_is_unparsed():
    reading = _read("The result is.")
    assert reading.code == "refused"
    assert _whys(reading) == ["unparsed"]


def test_a_description_is_unread_token_over_its_first_word():
    reading = _read("Results are cached.")
    assert reading.code == "refused"
    assert _whys(reading) == ["unread_token"]
    assert reading.refused[0].text == "Results"


def test_a_type_restatement_is_unchanged_non_bearing():
    reading = _read("N is an integer.")
    assert reading.code == "non_bearing"
    assert reading.obligations == ()


def test_an_outcome_followed_by_an_unread_word_is_never_partly_read():
    reading = _read("The result is 5 frobbed.")
    assert reading.code == "refused"
    assert _whys(reading) == ["unread_token"]
    assert reading.refused[0].text == "frobbed"
