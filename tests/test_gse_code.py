"""Tests for uroboros/gse_code.py (docs/BUILD_SPEC.md, 2C unit 15): the reader as one function, and the choice of the declared callable a
span is about. Every row of the unit's table is a test, on the fixture lexicon, `age: int` and `-> str` unless the row says."""

import dataclasses
import hashlib
import json

import pytest

from gse_code_fixtures import FIXTURE_ENTRIES, fixture_lexicon
from uroboros import codes, terms, values
from uroboros.brief import read_brief
from uroboros.gse_code import SOURCE, Reading, Refusal, chosen_callable, read, read_span
from uroboros.gse_code_lexicon import Lexicon
from uroboros.gse_code_tokens import Frame, frame_for
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit

FRAME = Frame(("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group",), "result")
NO_RETURN = Frame(("m", "age_group"), "function", (("age", "int"),), ("age",), ("age_group",), "")
AGE = terms.Role("age", "int")
RESULT = terms.Role("result", "str")
SCOPE = Scope(Unit("function", ("m", "age_group")))

SENTENCE = "If age is under 13, the result is 'child'."
TEEN = "If age is at least 13 and at most 19, the result is 'teen'."

BRIEF_TWO = '''
def age_group(age: int) -> str:
    return "child"

def cap(limit: int) -> str:
    return "x"
'''

BRIEF_SHARED = '''
def age_group(age: int) -> str:
    return "child"

def cap(age: int) -> str:
    return "x"
'''

BRIEF_CLASS = '''
class Store:
    def __init__(self, capacity: int):
        self.capacity = capacity

    def get(self, key: str) -> int:
        return 1
'''


def _lt(bound: int) -> terms.Op:
    return terms.Op("lt", (AGE, terms.Lit(bound)))


def _is(value: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(value)))


def _raises(name: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(values.Raised(name))))


def _not(term: terms.Term) -> terms.Op:
    return terms.Op("not", (term,))


def _read(text: str, frame: Frame = FRAME, lexicon: Lexicon | None = None) -> Reading:
    return read(text, frame, fixture_lexicon() if lexicon is None else lexicon, span=(0, len(text)), id_prefix="s1")


def _ob(number: int, body: terms.Term, applicability: terms.Term, text: str, sign: str = "required") -> Obligation:
    return Obligation(f"s1.{number}", sign, body, SCOPE, "proposed", Provenance("brief", (0, len(text))), applicability)


def _whys(reading: Reading) -> list[str]:
    return [r.why for r in reading.refused]


def test_a_condition_and_an_outcome_read_as_one_proposed_obligation_with_its_clause():
    reading = _read(SENTENCE)
    assert reading.code == "read"
    assert list(reading.obligations) == [_ob(1, _is("child"), _lt(13), SENTENCE)]
    assert [o.text for o in reading.origins] == [SENTENCE]
    assert reading.refused == () and reading.non_bearing == ()


def test_the_first_sentence_and_a_second_give_two_obligations():
    text = f"{SENTENCE} {TEEN}"
    reading = _read(text)
    assert reading.code == "read"
    assert len(reading.obligations) == 2


def test_an_otherwise_after_a_semicolon_is_the_complement_of_the_condition():
    reading = _read("If age is under 13, the result is 'child'; otherwise, the result is 'adult'.")
    assert reading.code == "read"
    assert len(reading.obligations) == 2
    assert reading.obligations[1].applicability == _not(_lt(13))


def test_an_otherwise_that_opens_its_own_sentence_is_refused_complement_scope():
    reading = _read("If age is under 13, the result is 'child'. Otherwise, the result is 'adult'.")
    assert reading.code == "refused"
    assert _whys(reading) == ["complement_scope"]
    assert reading.obligations == ()


def test_a_raise_under_a_condition_is_one_obligation_whose_body_is_the_raise():
    text = "The function raises ValueError when age is negative."
    reading = _read(text)
    assert reading.code == "read"
    assert list(reading.obligations) == [_ob(1, _raises("ValueError"), _lt(0), text)]


def test_a_value_and_a_raise_read_as_two_obligations_the_second_a_raise():
    reading = _read("If age is under 13, the result is 'child'; if age is negative, it raises ValueError.")
    assert reading.code == "read"
    assert [o.body for o in reading.obligations] == [_is("child"), _raises("ValueError")]
    assert reading.obligations[1].applicability == _lt(0)


def test_an_otherwise_after_a_raise_is_the_complement_of_the_raise_condition():
    reading = _read("If age is negative, the function raises ValueError; otherwise, the result is 'adult'.")
    assert reading.code == "read"
    assert reading.obligations[1].applicability == _not(_lt(0))


def test_a_raise_with_no_condition_is_read_as_a_required_raise_under_lit_true():
    reading = _read("The function raises ValueError.")
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.sign == "required"
    assert ob.body == _raises("ValueError")
    assert ob.applicability == terms.Lit(True)


def test_a_never_raises_under_a_condition_is_forbidden_with_the_raise_as_body():
    text = "The function never raises ValueError when age is negative."
    reading = _read(text)
    assert reading.code == "read"
    assert list(reading.obligations) == [_ob(1, _raises("ValueError"), _lt(0), text, sign="forbidden")]


def test_a_never_raises_with_no_condition_is_forbidden_under_lit_true():
    reading = _read("The function never raises ValueError.")
    assert reading.code == "read"
    (ob,) = reading.obligations
    assert ob.sign == "forbidden"
    assert ob.body == _raises("ValueError")
    assert ob.applicability == terms.Lit(True)


def test_an_unlisted_exception_phrase_is_refused_unparsed():
    reading = _read("If age is negative, the function raises an error.")
    assert reading.code == "refused"
    assert _whys(reading) == ["unparsed"]


def test_a_raise_on_a_callable_with_no_declared_return_is_refused_no_outcome():
    reading = _read("If age is negative, the function raises ValueError.", frame=NO_RETURN)
    assert reading.code == "refused"
    assert _whys(reading) == ["no_outcome"]


def test_a_type_restatement_is_non_bearing():
    reading = _read("Age is an integer.")
    assert reading.code == "non_bearing"
    assert reading.obligations == ()


def test_an_unread_word_is_refused_unread_token_with_that_word_as_its_text():
    reading = _read("Whatever the age, the result is 'x'.")
    assert reading.code == "refused"
    assert [(r.why, r.text) for r in reading.refused] == [("unread_token", "Whatever")]


def test_an_empty_text_is_refused_no_rule_over_the_whole_text():
    reading = _read("")
    assert reading.code == "refused"
    assert reading.refused == (Refusal(0, 0, "", "no_rule"),)


def test_an_empty_lexicon_refuses_any_sentence():
    assert _read(SENTENCE, lexicon=Lexicon(())).code == "refused"


def test_every_refusal_text_is_the_slice_of_the_text_read():
    text = "Whatever the age, the result is 'x'. The function raises ValueError."
    reading = _read(text)
    assert reading.code == "refused"
    for refusal in reading.refused:
        assert refusal.text == text[refusal.start:refusal.end]


def test_the_trace_is_stable_for_the_same_text_and_lexicon_and_changes_with_the_lexicon():
    first = _read(SENTENCE)
    digest = hashlib.sha256(json.dumps(first.trace, sort_keys=True).encode()).hexdigest()
    again = hashlib.sha256(json.dumps(_read(SENTENCE).trace, sort_keys=True).encode()).hexdigest()
    assert digest == again
    changed = tuple(
        dataclasses.replace(entry, sources=("curated:changed",)) if entry.form == ("negative",) else entry
        for entry in FIXTURE_ENTRIES
    )
    assert first.trace != _read(SENTENCE, lexicon=Lexicon(changed)).trace


def test_a_span_naming_only_the_first_functions_input_is_the_first_functions_reading():
    brief = read_brief(SENTENCE, "m", BRIEF_TWO)
    reading = read_span(brief, brief.spans[0], fixture_lexicon())
    assert reading.code == "read"
    assert [o.scope for o in reading.obligations] == [Scope(Unit("function", ("m", "age_group")))]


def test_a_span_naming_two_functions_different_inputs_is_unread_by_the_other_and_goes_down_the_ladder():
    # BUILD_SPEC unit 15, the corrected row (b): the other function's input is a word unread in this frame, so the span is refused
    # `unread_token` on that word and nothing is read from it.
    brief = read_brief("If age is under 13 and limit is over 5, the result is 'child'.", "m", BRIEF_TWO)
    reading = read_span(brief, brief.spans[0], fixture_lexicon())
    assert reading.code == "refused"
    assert [(r.why, r.text) for r in reading.refused] == [("unread_token", "limit")]
    assert reading.obligations == ()


def test_a_span_both_callables_read_is_subject_ambiguous():
    # `subject_ambiguous` is reached only when two callables read the span, which needs a shared input name in this fixture.
    brief = read_brief(SENTENCE, "m", BRIEF_SHARED)
    reading = read_span(brief, brief.spans[0], fixture_lexicon())
    assert reading.code == "refused"
    assert _whys(reading) == ["subject_ambiguous"]


def test_a_span_with_no_declared_callable_is_refused_no_rule_over_the_whole_span():
    brief = read_brief("Keep a key.", "m", "")
    span = brief.spans[0]
    reading = read_span(brief, span)
    assert reading.code == "refused"
    assert reading.refused == (Refusal(0, len(span.text), span.text, "no_rule"),)


def test_a_method_reads_a_span_naming_its_input_and_its_obligation_is_scoped_to_the_method():
    brief = read_brief("If key is 'a', get returns 1.", "m", BRIEF_CLASS)
    reading = read_span(brief, brief.spans[0], fixture_lexicon())
    assert reading.code == "read"
    assert [o.scope for o in reading.obligations] == [Scope(Unit("method", ("m", "Store", "get")))]


def test_a_class_constructor_parameter_in_a_span_with_an_outcome_is_refused_no_outcome():
    brief = read_brief("If capacity is negative, the result is 'a'.", "m", BRIEF_CLASS)
    reading = read_span(brief, brief.spans[0], fixture_lexicon())
    assert reading.code == "refused"
    assert _whys(reading) == ["no_outcome"]


def test_the_source_is_code_reader_and_each_reading_code_is_a_row_of_it():
    assert SOURCE == "code_reader"
    for code in ("read", "non_bearing", "refused"):
        assert codes.is_code(SOURCE, code)


MALFORMED = {
    "an unknown sort": Frame(("m", "age_group"), "function", (("age", "intt"), ("result", "str")), ("age",), ("age_group",), "result"),
    "a duplicate role": Frame(
        ("m", "age_group"), "function", (("age", "int"), ("age", "int"), ("result", "str")), ("age",), ("age_group",), "result",
    ),
    "a result role on a class, which has no declared return": Frame(
        ("m", "Store"), "class", (("age", "int"), ("result", "str")), ("age",), ("Store",), "result",
    ),
}


@pytest.mark.parametrize("name", sorted(MALFORMED))
def test_a_malformed_frame_is_the_callers_fault_and_raises_value_error(name):
    with pytest.raises(ValueError):
        read(SENTENCE, MALFORMED[name], fixture_lexicon(), span=(0, len(SENTENCE)), id_prefix="s1")


# BUILD_SPEC unit 15, the lead's decision of 2026-12-06 (approved by the lead for unit 16): chosen_callable is the callable read_span
# reads the span as; None when no single callable can be chosen.
def test_chosen_callable_of_a_span_naming_one_function_is_that_function():
    brief = read_brief(SENTENCE, "m", BRIEF_TWO)
    chosen = chosen_callable(brief, brief.spans[0], fixture_lexicon())
    assert chosen is not None and chosen.path == ("m", "age_group")


def test_chosen_callable_of_a_span_naming_two_functions_inputs_is_the_first_refused_callable():
    brief = read_brief("If age is under 13 and limit is over 5, the result is 'child'.", "m", BRIEF_TWO)
    chosen = chosen_callable(brief, brief.spans[0], fixture_lexicon())
    assert chosen is not None and chosen.path == ("m", "age_group")


def test_chosen_callable_of_an_unread_span_whose_function_tokens_name_one_callable_is_that_callable_not_the_first_refused():
    """The lead's decision, 2026-12-06: where nothing reads the span, the one declared callable its FUNCTION tokens name is the
    callable (the reader and the unit gate share it), before the first-refused rule."""
    brief = read_brief("cap returns an unreadable thing.", "m", BRIEF_TWO)
    chosen = chosen_callable(brief, brief.spans[0], fixture_lexicon())
    assert chosen is not None and chosen.path == ("m", "cap")
    assert read_span(brief, brief.spans[0], fixture_lexicon()).code == "refused"
    two = read_brief("cap and age_group return unreadable things.", "m", BRIEF_TWO)
    assert chosen_callable(two, two.spans[0], fixture_lexicon()).path == ("m", "age_group")  # type: ignore[union-attr]


def test_chosen_callable_is_none_when_two_callables_read_the_span():
    brief = read_brief(SENTENCE, "m", BRIEF_SHARED)
    assert chosen_callable(brief, brief.spans[0], fixture_lexicon()) is None


def test_chosen_callable_is_none_when_no_callable_is_declared():
    brief = read_brief("Keep a key.", "m", "")
    assert chosen_callable(brief, brief.spans[0]) is None


def test_chosen_callable_is_the_first_callable_when_every_reading_is_non_bearing():
    brief = read_brief("Age is an integer.", "m", BRIEF_SHARED)
    chosen = chosen_callable(brief, brief.spans[0], fixture_lexicon())
    assert read_span(brief, brief.spans[0], fixture_lexicon()).code == "non_bearing"
    assert chosen is not None and chosen.path == ("m", "age_group")


def test_chosen_callable_is_the_callable_whose_reading_read_span_returns():
    brief = read_brief("If age is under 13 and limit is over 5, the result is 'child'.", "m", BRIEF_TWO)
    chosen = chosen_callable(brief, brief.spans[0], fixture_lexicon())
    assert chosen is not None
    assert read_span(brief, brief.spans[0], fixture_lexicon()) == read(
        brief.spans[0].text, frame_for(brief, chosen.path), fixture_lexicon(),
        span=(brief.spans[0].start, brief.spans[0].end), id_prefix=brief.spans[0].id)


# A declaration with a parameter that has no annotation has no sort for its role: the frame cannot be built, and the span is refused.

TALLY = "class Tally:\n    def post(self, name, amount: int) -> None: ...\n    def balance(self, name) -> int: ...\n"
TALLY_SENTENCE = "After posting 5 to ann on a new Tally, balance of ann returns 5."


def test_a_declaration_with_an_unannotated_parameter_makes_the_reader_refuse_the_span_with_frame_unbuilt():
    brief = read_brief(TALLY_SENTENCE, "tally", TALLY)
    span = brief.spans[0]
    reading = read_span(brief, span)
    assert reading.code == "refused" and reading.obligations == ()
    assert [r.why for r in reading.refused] == ["frame_unbuilt"] and reading.refused[0].text == span.text
    assert "name" in reading.trace["unbuilt_role"]


def test_the_callable_of_such_a_span_is_chosen_without_a_fault_and_its_clauses_are_refused_the_same_way():
    from uroboros.clauses import ClausesResult, Restated, read_clauses

    brief = read_brief(TALLY_SENTENCE, "tally", TALLY)
    span = brief.spans[0]
    assert chosen_callable(brief, span) is not None
    clauses = ClausesResult("clauses", "proposed", (Restated(span.text, "balance returns 5."),), None)
    assert [r.why for r in read_clauses(clauses, brief, span).refused] == ["frame_unbuilt"]


def test_a_malformed_frame_given_to_read_directly_is_still_the_callers_fault():
    with pytest.raises(ValueError):
        read("x", Frame(("m", "f"), "function", (("a", ""),), ("a",), ("f",), ""), span=(0, 1), id_prefix="s1")
