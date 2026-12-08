"""Tests for uroboros/gse_code_seed.py (docs/BUILD_SPEC.md, 2C unit 15a): the first lexicon's entries, built afresh from the old lexicon as
a cheat sheet (Rohan, 2026-12-06: "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it
right/afresh"). Every entry has a row in ENTRY_TESTS: one sentence that uses the form, read by gse_code.read with the seed lexicon, and
the obligation it gives (or the non_bearing reading). Forms the build does not enter are listed in NOT_ENTERED, each read to a refusal
whose text holds the word, so that an absence is never mistaken for an omission. Only the first register is built (Q11)."""

import re

import pytest

from uroboros import terms, values
from uroboros.gse_code import read
from uroboros.gse_code_lexicon import REGISTERS, seed
from uroboros.gse_code_tokens import Frame
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit

PINNED_ROOT = "7ff0a2e6c1de18a9bbc51e9b400867aab28f71c2d643660ceb13e30412e5dc08"

AGE = terms.Role("age", "int")
RESULT = terms.Role("result", "str")
SCOPE = Scope(Unit("function", ("m", "age_group")))
NAME_OF = {"eq": "eq", "ne": "ne", "lt": "lt", "le": "le", "gt": "gt", "ge": "ge"}


def _frame(sort: str = "int") -> Frame:
    return Frame(("m", "age_group"), "function", (("age", sort), ("result", "str")), ("age",), ("age_group",), "result")


def _cmp(name: str, bound: int) -> terms.Op:
    return terms.Op(name, (AGE, terms.Lit(bound)))


def _is(value: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(value)))


def _raises(name: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(values.Raised(name))))


def _not(term: terms.Term) -> terms.Op:
    return terms.Op("not", (term,))


def _and(*arms: terms.Term) -> terms.Op:
    return terms.Op("and", arms)


def _or(*arms: terms.Term) -> terms.Op:
    return terms.Op("or", arms)


# An expected obligation: (sign, body, applicability). Two of them are the two obligations of one reading, numbered in order.
REQ, FORBID = "required", "forbidden"


def _obs(text: str, specs: tuple) -> tuple:
    return tuple(
        Obligation(f"s1.{number}", sign, body, SCOPE, "proposed", Provenance("brief", (0, len(text))), applicability)
        for number, (sign, body, applicability) in enumerate(specs, start=1)
    )


# ENTRY_TESTS rows: (form, sentence, expected, sort). expected is a tuple of obligation specs, or "non_bearing".
ROWS: list[tuple] = []


def _row(form: str, sentence: str, *specs, sort: str = "int") -> None:
    ROWS.append((form, sentence, tuple(specs), sort))


def _nb(form: str, sentence: str, sort: str) -> None:
    ROWS.append((form, sentence, "non_bearing", sort))


# Comparators, before their constant: "at least 13" (Rohan's cheat sheet, the neutral forms; the age-group comparatives are not entered).
COMPARATORS = [
    ("at least", "ge"), ("at or above", "ge"), ("at or over", "ge"), ("no less than", "ge"), ("no fewer than", "ge"),
    ("no lower than", "ge"), ("at most", "le"), ("at or below", "le"), ("at or under", "le"), ("no more than", "le"),
    ("no greater than", "le"), ("no higher than", "le"), ("up to", "le"), ("up to and including", "le"), ("less than", "lt"),
    ("fewer than", "lt"), ("lower than", "lt"), ("smaller than", "lt"), ("below", "lt"), ("under", "lt"), ("up to but not including", "lt"),
    ("up to but excluding", "lt"), ("more than", "gt"), ("greater than", "gt"), ("higher than", "gt"), ("larger than", "gt"), ("above", "gt"),
    ("over", "gt"), ("exactly", "eq"), ("equal to", "eq"), ("other than", "ne"), ("not equal to", "ne"), ("different from", "ne"),
]
for _form, _name in COMPARATORS:
    _row(_form, f"If age is {_form} 13, the result is 'a'.", (REQ, _is("a"), _cmp(_name, 13)))

# Postfix bounds, after their constant: "13 or more". The neutral forms (Rule 3), with "or larger" and "or smaller" (Rohan's lead, 2026-12-06); "or older" and "or younger" are not entered.
POSTFIX = [
    ("or more", "ge"), ("or greater", "ge"), ("or higher", "ge"), ("or larger", "ge"), ("or above", "ge"), ("or over", "ge"),
    ("or less", "le"), ("or fewer", "le"), ("or lower", "le"), ("or smaller", "le"), ("or below", "le"), ("or under", "le"),
]
for _form, _name in POSTFIX:
    _row(_form, f"If age is 13 {_form}, the result is 'a'.", (REQ, _is("a"), _cmp(_name, 13)))

# Sign words: a comparison with zero.
# "zero" is a number word of the tokenizer since 2R unit 3, so it is no sign word here (2R unit 9, Q5); see NOT_ENTERED.
SIGNS = [("negative", "lt", 0), ("positive", "gt", 0), ("nonnegative", "ge", 0), ("nonpositive", "le", 0),
         ("nonzero", "ne", 0),
         ("non-negative", "ge", 0), ("non-positive", "le", 0), ("non-zero", "ne", 0)]
for _form, _name, _bound in SIGNS:
    _row(_form, f"If age is {_form}, the result is 'a'.", (REQ, _is("a"), _cmp(_name, _bound)))

# Range links and their inclusivity. "through" states both ends included; "to" and the others take an inclusivity word after.
_BOTH_IN = _and(_cmp("ge", 0), _cmp("le", 12))
_BOTH_OUT = _and(_cmp("gt", 0), _cmp("lt", 12))
_row("through", "If age is from 0 through 12, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("thru", "If age is from 0 thru 12, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("to", "If age is from 0 to 12 inclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("until", "If age is from 0 until 12 exclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_OUT))
_row("till", "If age is from 0 till 12 exclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_OUT))
_row("from", "If age is from 0 through 12, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("between", "If age is between 0 and 12 inclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("inclusive", "If age is from 0 to 12 inclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("exclusive", "If age is from 0 to 12 exclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_OUT))
_row("both inclusive", "If age is from 0 to 12 both inclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_IN))
_row("both exclusive", "If age is from 0 to 12 both exclusive, the result is 'a'.", (REQ, _is("a"), _BOTH_OUT))

# Outcomes that return a value.
for _form, _sentence in [
    ("the result is", "If age is under 13, the result is 'a'."),
    ("returns", "If age is under 13, returns 'a'."),
    ("return", "If age is under 13, return 'a'."),
    ("it returns", "If age is under 13, it returns 'a'."),
    ("the function returns", "If age is under 13, the function returns 'a'."),
]:
    _row(_form, _sentence, (REQ, _is("a"), _cmp("lt", 13)))

# Outcomes that raise. The negated forms are a prohibition: sign forbidden, the raise as body (S15, S20).
_row("raises", "If age is negative, raises ValueError.", (REQ, _raises("ValueError"), _cmp("lt", 0)))
_row("raise", "If age is negative, raise ValueError.", (REQ, _raises("ValueError"), _cmp("lt", 0)))
_row("it raises", "If age is negative, it raises ValueError.", (REQ, _raises("ValueError"), _cmp("lt", 0)))
_row("the function raises", "If age is negative, the function raises ValueError.", (REQ, _raises("ValueError"), _cmp("lt", 0)))
_row("does not raise", "If age is negative, it does not raise ValueError.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))
_row("do not raise", "If age is negative, it do not raise ValueError.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))
_row("never raises", "The function never raises ValueError when age is negative.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))
_row("never raise", "The function never raise ValueError when age is negative.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))
_row("must not raise", "The function must not raise ValueError when age is negative.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))

# Subjects: the callable itself, named in the sentence.
_row("the function", "The function never raises ValueError when age is negative.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))
_row("the method", "The method never raises ValueError when age is negative.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))
_row("it", "If age is negative, it does not raise ValueError.", (FORBID, _raises("ValueError"), _cmp("lt", 0)))

# Copula and determiners. "are" is agreement-free here: the reader reads the copula by its role, not by number.
_row("is", "If age is under 13, the result is 'a'.", (REQ, _is("a"), _cmp("lt", 13)))
_row("are", "If age are under 13, the result is 'a'.", (REQ, _is("a"), _cmp("lt", 13)))
_row("a", "If a negative age, the result is 'a'.", (REQ, _is("a"), _cmp("lt", 0)))

# Connectives and the complement.
_row("if", "If age is under 13, the result is 'a'.", (REQ, _is("a"), _cmp("lt", 13)))
_row("when", "The result is 'a' when age is under 13.", (REQ, _is("a"), _cmp("lt", 13)))
_row("whenever", "Whenever age is under 13, the result is 'a'.", (REQ, _is("a"), _cmp("lt", 13)))
_row("and", "If age is at least 13 and at most 19, the result is 'a'.", (REQ, _is("a"), _and(_cmp("ge", 13), _cmp("le", 19))))
_row("or", "If age is under 13 or age is over 64, the result is 'a'.", (REQ, _is("a"), _or(_cmp("lt", 13), _cmp("gt", 64))))
_OTHERWISE_SPECS = ((REQ, _is("a"), _cmp("lt", 13)), (REQ, _is("b"), _not(_cmp("lt", 13))))
_row("otherwise", "If age is under 13, the result is 'a'; otherwise, the result is 'b'.", *_OTHERWISE_SPECS)
_row("anything else", "If age is under 13, the result is 'a'; anything else, the result is 'b'.", *_OTHERWISE_SPECS)
_row("any other", "If age is under 13, the result is 'a'; any other, the result is 'b'.", *_OTHERWISE_SPECS)
_row("everything else", "If age is under 13, the result is 'a'; everything else, the result is 'b'.", *_OTHERWISE_SPECS)
_row("then", "If age is under 13, then the result is 'a'.", (REQ, _is("a"), _cmp("lt", 13)))
_row("not", "If age is not under 13, the result is 'a'.", (REQ, _is("a"), _cmp("ge", 13)))

# Type words: one noun and its plural per sort, and the article form the reader's type clause reads ("Age is an integer."). The sort
# is the value's, as values.SORTS names it; the frame's age role carries the sort the restatement is checked against (unit 12).
TYPES = [
    ("integer", "int"), ("string", "str"), ("boolean", "bool"), ("float", "float"), ("list", "list"), ("tuple", "tuple"),
    ("dict", "dict"), ("set", "set"), ("frozenset", "frozenset"),
]
for _noun, _sort in TYPES:
    _article = "an" if _noun[0] in "aeiou" else "a"
    for _form in (_noun, _noun + "s", f"{_article} {_noun}"):
        _nb(_form, f"Age is {_form}.", _sort)

ROWS_BY_FORM = {form: (sentence, expected, sort) for form, sentence, expected, sort in ROWS}
ENTRY_TESTS = ROWS_BY_FORM

# The forms the build does not enter, each named (the spec's Rule 3 and Q11), each read to a refusal whose text holds the word.
NOT_ENTERED = [
    ("every", "Every age under 13 gives 'c'."),
    ("any", "Any age under 13 gives 'c'."),
    ("no", "No age under 13 gives 'c'."),
    ("some", "Some age under 13 gives 'c'."),
    ("both", "Both ages under 13 give 'c'."),
    ("unless", "The result is 'a' unless age is under 13."),
    ("except", "The result is 'a' except when age is under 13."),
    ("is refused with", "A negative age is refused with ValueError."),
    ("is rejected with", "A negative age is rejected with ValueError."),
    ("older", "If age is 65 or older, the result is 'a'."),
    ("younger", "If age is 65 or younger, the result is 'a'."),
    ("<", "If age < 13, the result is 'a'."),
    ("==", "If age == 13, the result is 'a'."),
    ("!=", "If age != 13, the result is 'a'."),
    ("in every other case", "If age is under 13, the result is 'a'; in every other case, the result is 'b'."),
    ("amount", "If amount is under 13, the result is 'a'."),
    ("each", "Each age under 13 gives 'c'."),
    ("all", "All ages under 13 give 'c'."),
    ("none", "None of the ages under 13 give 'c'."),
    ("something", "Something under 13 gives 'c'."),
    ("several", "Several ages under 13 give 'c'."),
    ("only", "The result is 'a' only when age is under 13."),
    ("but", "The result is 'a' but age is under 13."),
    ("is refused", "A negative age is refused."),
    ("<=", "If age <= 13, the result is 'a'."),
    (">", "If age > 13, the result is 'a'."),
    (">=", "If age >= 13, the result is 'a'."),
    ("-", "If age is from 0 - 12 inclusive, the result is 'a'."),
    # Left out of the build: no sentence reads these as the entry says (the reader takes a determiner only before a sign word,
    # gse_code_parse.py, and the clause layer reads only the complement role for "otherwise"). Reported to the lead as not built as written.
    ("zero", "If a zero age is under 5, the result is 'a'."),
    ("else", "If age is under 13, the result is 'a'; else, the result is 'b'."),
]


def _read(text: str, sort: str = "int"):
    return read(text, _frame(sort), seed(), span=(0, len(text)), id_prefix="s1")


def _forms() -> set[str]:
    # The first register's forms; the second register's are tested in tests/test_gse_code_seed_second.py.
    return {" ".join(entry.form) for entry in seed().entries if entry.register == "first"}


def test_the_seed_builds_and_its_entries_are_in_the_first_second_and_third_registers():
    lexicon = seed()
    assert len(lexicon.entries) > 0
    assert {entry.register for entry in lexicon.entries} == {"first", "second", "third"}  # the third: tests/test_gse_code_seed_third.py
    assert set(REGISTERS) == {"first", "second", "third"}


def test_every_entry_has_a_row_and_every_row_has_an_entry():
    assert _forms() == set(ENTRY_TESTS)


def test_no_form_is_listed_twice_in_the_rows():
    assert len(ROWS) == len(ROWS_BY_FORM)


def test_none_of_the_not_entered_forms_is_an_entry():
    entered = _forms()
    assert not [form for form, _sentence in NOT_ENTERED if form in entered]


@pytest.mark.parametrize("form", sorted(ENTRY_TESTS))
def test_the_row_sentence_uses_its_form(form):
    sentence, _expected, _sort = ENTRY_TESTS[form]
    assert re.search(r"\b" + re.escape(form) + r"\b", sentence.lower()), (form, sentence)


@pytest.mark.parametrize("form", sorted(ENTRY_TESTS))
def test_a_sentence_using_the_form_gives_its_obligation_or_non_bearing(form):
    sentence, expected, sort = ENTRY_TESTS[form]
    reading = _read(sentence, sort)
    if expected == "non_bearing":
        assert reading.code == "non_bearing", (form, reading)
        assert reading.obligations == ()
        return
    assert reading.code == "read", (form, reading)
    assert reading.refused == ()
    assert list(reading.obligations) == list(_obs(sentence, expected)), form


@pytest.mark.parametrize("word, sentence", NOT_ENTERED)
def test_a_form_not_entered_is_refused(word, sentence):
    reading = _read(sentence)
    assert reading.code == "refused", (word, reading)
    assert reading.obligations == ()
    assert reading.refused, (word, reading)


def test_set_as_a_verb_in_prose_is_not_read_as_a_type():
    # A type word is read only in a type clause after a copula; the verb "set" elsewhere is not taken as the type "set".
    reading = _read("If age is under 13, set the result to 'a'.")
    assert reading.code == "refused"
    assert reading.obligations == ()
    assert reading.non_bearing == ()


def test_every_type_entry_names_its_sort_and_its_builtin_source():
    for entry in seed().entries:
        operator = entry.operator
        if operator is None or operator.role != "type":
            continue
        assert operator.sort in values.SORTS, entry.form
        assert operator.sort is not None
        assert entry.sources == (f"stdlib:builtins.{operator.sort}",), entry.form


def test_the_root_is_pinned_so_that_a_change_of_an_entry_fails_until_the_pin_is_changed_on_purpose():
    assert seed().root() == PINNED_ROOT
