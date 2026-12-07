"""Tests for uroboros/gse_code_seed_second.py (docs/BUILD_SPEC.md, 2R unit 9): the second register's entries. Every entry has a row in
ENTRY_TESTS: one sentence that uses the form, read by gse_code.read with the seed lexicon (both registers), and the obligations it gives
(or the non_bearing reading). Forms the build does not enter are listed in NOT_ENTERED, each read to a refusal whose text holds the word. The
rows are the entries' own: none is a row of units 4 to 8 nor a sentence of the 2026-12-07 held-out set (the lead's decision, unit 8)."""

import pytest

from uroboros import terms, values
from uroboros.gse_code import read
from uroboros.gse_code_lexicon import seed
from uroboros.gse_code_seed_second import ENTRIES as SECOND
from uroboros.gse_code_tokens import Frame
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit

REQ, FORBID = "required", "forbidden"
TRUE = terms.Lit(True)

BAND = Frame(("m", "band"), "function", (("n", "int"), ("result", "int")), ("n",), ("band",), "result")
PAY = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result")
GRADE = Frame(("m", "grade"), "function", (("mark", "int"), ("result", "str")), ("mark",), ("grade",), "result")
FRAMES = {"band": BAND, "pay": PAY, "grade": GRADE}


def _role(name: str, sort: str = "int") -> terms.Role:
    return terms.Role(name, sort)


def _lit(value) -> terms.Lit:
    return terms.Lit(value)


def _op(name: str, *args) -> terms.Op:
    return terms.Op(name, tuple(args))


def _raises(name: str) -> terms.Lit:
    return terms.Lit(values.Raised(name))


def _obs(text: str, frame: str, specs: tuple) -> tuple:
    scope = Scope(Unit("function", FRAMES[frame].path))
    return tuple(
        Obligation(f"s1.{number}", sign, body, scope, "proposed", Provenance("brief", (0, len(text))), applicability)
        for number, (sign, body, applicability) in enumerate(specs, start=1)
    )


def _read(text: str, frame: str):
    return read(text, FRAMES[frame], seed(), span=(0, len(text)), id_prefix="s1")


# ENTRY_TESTS rows: form -> (frame, sentence, expected). expected is a tuple of (sign, body, applicability), or "non_bearing".
ENTRY_TESTS: dict[str, tuple] = {
    "the": ("pay", "If the hours is under 10, the result is 5.",
            ((REQ, _op("eq", _role("result"), _lit(5)), _op("lt", _role("hours"), _lit(10))),)),
    "an": ("pay", "If an input hours is over 5, the result is 0.",
           ((REQ, _op("eq", _role("result"), _lit(0)), _op("gt", _role("hours"), _lit(5))),)),
    "result": ("band", "The result must be 7.", ((REQ, _op("eq", _role("result"), _lit(7)), TRUE),)),
    "output": ("band", "The output is at least 1.", ((REQ, _op("ge", _role("result"), _lit(1)), TRUE),)),
    "return value": ("pay", "The return value must not exceed rate.", ((FORBID, _op("gt", _role("result"), _role("rate")), TRUE),)),
    "returned value": ("pay", "The returned value must not exceed rate.", ((FORBID, _op("gt", _role("result"), _role("rate")), TRUE),)),
    "input": ("band", "If input n is under 5, the result is 0.",
              ((REQ, _op("eq", _role("result"), _lit(0)), _op("lt", _role("n"), _lit(5))),)),
    "must": ("band", "The result must be 7.", ((REQ, _op("eq", _role("result"), _lit(7)), TRUE),)),
    "should": ("band", "The result should be 5.", ((REQ, _op("eq", _role("result"), _lit(5)), TRUE),)),
    "shall": ("band", "The result shall be 5.", ((REQ, _op("eq", _role("result"), _lit(5)), TRUE),)),
    "will": ("band", "The result will be 5.", ((REQ, _op("eq", _role("result"), _lit(5)), TRUE),)),
    "always": ("pay", "Hours is always at least 1.", ((REQ, _op("ge", _role("hours"), _lit(1)), TRUE),)),
    "never": ("band", "The result is never above 100.", ((FORBID, _op("gt", _role("result"), _lit(100)), TRUE),)),
    "be": ("band", "The result must be positive.", ((REQ, _op("gt", _role("result"), _lit(0)), TRUE),)),
    "exceed": ("pay", "If hours exceed rate, the result is 1.",
               ((REQ, _op("eq", _role("result"), _lit(1)), _op("gt", _role("hours"), _role("rate"))),)),
    "exceeds": ("pay", "If hours exceeds rate, the result is 1.",
                ((REQ, _op("eq", _role("result"), _lit(1)), _op("gt", _role("hours"), _role("rate"))),)),
    "number": ("band", "The result is a positive number.", ((REQ, _op("gt", _role("result"), _lit(0)), TRUE),)),
    "the code": ("band", "The code must raise ValueError when n is negative.",
                 ((REQ, _op("eq", _role("result"), _raises("ValueError")), _op("lt", _role("n"), _lit(0))),)),
    "plus": ("band", "The result is n plus 1.", ((REQ, _op("eq", _role("result"), _op("add", _role("n"), _lit(1))), TRUE),)),
    "minus": ("band", "The result is n minus 1.", ((REQ, _op("eq", _role("result"), _op("sub", _role("n"), _lit(1))), TRUE),)),
    "times": ("band", "The result is n times 2.", ((REQ, _op("eq", _role("result"), _op("mul", _role("n"), _lit(2))), TRUE),)),
    "multiplied by": ("band", "The result is n multiplied by 2.", ((REQ, _op("eq", _role("result"), _op("mul", _role("n"), _lit(2))), TRUE),)),
    "divided by": ("band", "The result is n divided by 2.", ((REQ, _op("eq", _role("result"), _op("truediv", _role("n"), _lit(2))), TRUE),)),
    "rounded down": ("band", "The result is n divided by 2 rounded down.",
                     ((REQ, _op("eq", _role("result"), _op("floordiv", _role("n"), _lit(2))), TRUE),)),
    "the integer part of": ("band", "The result is the integer part of n divided by 2.",
                            ((REQ, _op("eq", _role("result"), _op("trunc", _op("truediv", _role("n"), _lit(2)))), TRUE),)),
}

# Forms the build does not enter (2R unit 9, the lead's reading): each read to a refusal whose text holds the word, or to a refusal of the
# sentence as a whole. "cannot" and the others are named by the spec as not read in this build.
NOT_ENTERED: list[tuple[str, str, str]] = [
    ("cannot", "band", "The result cannot be negative."),
    ("can't", "band", "The result can't be negative."),
    ("may", "band", "The result may be 5."),
    ("dividing", "band", "The code must raise ZeroDivisionError when dividing by zero."),
    ("starts", "band", "A StockRoom starts with no stock."),
    ("removes", "band", "drop removes a key."),
    ("stores", "band", "The class stores a value."),
    ("does not change anything", "band", "next_up does not change anything."),
    ("no", "band", "No result is 5."),
    ("a zero balance", "band", "If a zero n is under 5, the result is 1."),
]


def _forms() -> set[str]:
    return {" ".join(entry.form) for entry in SECOND}


def test_every_entry_of_the_second_register_is_in_that_register():
    assert SECOND and all(entry.register == "second" for entry in SECOND)


def test_every_form_of_the_entries_has_a_row_and_every_row_has_an_entry():
    assert _forms() == set(ENTRY_TESTS)


def test_no_not_entered_form_is_an_entry():
    assert not [form for form, _frame, _sentence in NOT_ENTERED if form in _forms()]


@pytest.mark.parametrize("form", sorted(ENTRY_TESTS))
def test_the_row_sentence_uses_its_form(form):
    _frame, sentence, _expected = ENTRY_TESTS[form]
    assert form in sentence.lower(), (form, sentence)


@pytest.mark.parametrize("form", sorted(ENTRY_TESTS))
def test_a_sentence_using_the_form_gives_its_obligations(form):
    frame, sentence, expected = ENTRY_TESTS[form]
    reading = _read(sentence, frame)
    assert reading.code == "read", (form, reading.refused)
    assert reading.refused == ()
    assert list(reading.obligations) == list(_obs(sentence, frame, expected)), form


@pytest.mark.parametrize("word, frame, sentence", NOT_ENTERED)
def test_a_form_not_read_in_this_build_is_refused(word, frame, sentence):
    reading = _read(sentence, frame)
    assert reading.code == "refused", (word, reading)
    assert reading.obligations == ()
    assert reading.refused, (word, reading)


def test_the_second_register_is_appended_to_the_first_in_the_seed():
    assert seed().entries[-len(SECOND):] == tuple(SECOND)
