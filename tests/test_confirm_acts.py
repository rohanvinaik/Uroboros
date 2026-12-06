"""Tests for uroboros/confirm_acts.py (docs/BUILD_SPEC.md, 2C unit 19): what each class of dissent sends down the ladder, as a pure
function of the confirmer's result, the brief and the unit's obligations. Every row of the unit's table is a test."""

import pytest

from uroboros import histories, terms
from uroboros.brief import Brief, read_brief
from uroboros.confirm import CLASSES, Attested, ConfirmResult, Dissent
from uroboros.confirm_acts import FACT, Acts, acts
from uroboros.obligations import Obligation, Provenance
from uroboros.restatement import Line
from uroboros.scope import Scope, Unit

BRIEF_TEXT = "The result is never below zero. Percent off is at most 100. Price is an integer."
BRIEF_SRC = '''
def discount_price(percent_off: int) -> int:
    return 0
'''
S1 = "The result is never below zero."
S2 = "Percent off is at most 100."
S3 = "Price is an integer."
BRIEF_QUOTE = "Price is an integer."
RESTATEMENT_QUOTE = "never negative"


def _brief() -> Brief:
    brief = read_brief(BRIEF_TEXT, "m", BRIEF_SRC)
    assert [s.id for s in brief.spans] == ["s1", "s2", "s3"]
    return brief


def _obligation(brief: Brief, obligation_id: str, sentence: str) -> Obligation:
    start = brief.text.index(sentence)
    body = terms.Op("ge", (terms.Role("result", "int"), terms.Lit(0)))
    return Obligation(obligation_id, "required", body, Scope(Unit("function", ("m", "discount_price"))), "proposed",
                      Provenance("brief", (start, start + len(sentence))))


def _line(number: int, obligation_id: str) -> Line:
    return Line(f"L{number}", (obligation_id,), 0, 1)


def _result(code: str, *, spans=(), examples=(), lines=(), restatement_quote=None, brief_quote=None) -> ConfirmResult:
    dissent = Dissent(code, brief_quote, restatement_quote, "reason kept, never shown")
    attested = Attested(tuple(spans), tuple(examples), tuple(lines))
    return ConfirmResult("confirmer", code, "reason kept, never shown", dissent, attested, None)


def _s1_obligation_and_brief_in_s3_quote():
    brief = _brief()
    obligation = _obligation(brief, "s1.1", S1)
    return brief, obligation


# Each class's quotes, as the confirmer gives them (check_quotes: addition the restatement quote; omission the brief quote; the
# other three both). spans is the attested brief spans (the brief quote's prose spans).
CASES = {
    "addition": dict(spans=(), lines=True, rq=RESTATEMENT_QUOTE, bq=None),
    "omission": dict(spans=("s3",), lines=False, rq=None, bq=BRIEF_QUOTE),
    "contradiction": dict(spans=("s3",), lines=True, rq=RESTATEMENT_QUOTE, bq=BRIEF_QUOTE),
    "decided_but_open": dict(spans=("s3",), lines=True, rq=RESTATEMENT_QUOTE, bq=BRIEF_QUOTE),
    "open_but_decided": dict(spans=("s3",), lines=True, rq=RESTATEMENT_QUOTE, bq=BRIEF_QUOTE),
}


def _case_result(code: str) -> ConfirmResult:
    case = CASES[code]
    lines = (_line(1, "s1.1"),) if case["lines"] else ()
    return _result(code, spans=case["spans"], lines=lines, restatement_quote=case["rq"], brief_quote=case["bq"])


@pytest.mark.parametrize("code, expected", [
    ("addition", ("s1",)),
    ("omission", ("s3",)),
    ("contradiction", ("s1", "s3")),
    ("decided_but_open", ("s1",)),
    ("open_but_decided", ("s3",)),
])
def test_each_class_names_its_spans(code, expected):
    brief, obligation = _s1_obligation_and_brief_in_s3_quote()
    assert acts(_case_result(code), brief, (obligation,)).spans == expected


def test_the_spans_follow_the_brief_order_when_given_the_other_way_round():
    brief = _brief()
    obligations = (_obligation(brief, "s3.1", S3), _obligation(brief, "s1.1", S1))
    result = _result("contradiction", spans=("s3", "s1"), lines=(_line(1, "s1.1"),), restatement_quote=RESTATEMENT_QUOTE,
                     brief_quote=BRIEF_QUOTE)
    assert acts(result, brief, obligations).spans == ("s1", "s3")


def test_a_brief_quote_only_in_an_example_names_every_span_that_holds_an_obligation_of_the_unit():
    brief = _brief()
    obligations = (_obligation(brief, "s1.1", S1), _obligation(brief, "s2.1", S2))
    result = _result("omission", spans=(), examples=("x1",), brief_quote="discount_price(5)")
    assert acts(result, brief, obligations).spans == ("s1", "s2")


def test_obligations_are_the_ids_of_the_attested_lines_in_order():
    brief = _brief()
    obligations = (_obligation(brief, "s1.1", S1), _obligation(brief, "s2.1", S2))
    result = _result("contradiction", spans=("s3",), lines=(_line(1, "s2.1"), _line(2, "s1.1")),
                     restatement_quote=RESTATEMENT_QUOTE, brief_quote=BRIEF_QUOTE)
    assert acts(result, brief, obligations).obligations == ("s2.1", "s1.1")


@pytest.mark.parametrize("code, expected", [
    ("addition", 'the confirmer found a statement the brief does not make (s1.1): "never negative"'),
    ("omission", 'the confirmer found something the brief states that the reading lacks: "Price is an integer."'),
    ("contradiction", 'the confirmer found a statement that contradicts the brief (s1.1): "never negative" against "Price is an integer."'),
    ("decided_but_open", 'the confirmer found a statement that decides what the brief leaves open (s1.1): "never negative"'),
    ("open_but_decided", 'the confirmer found that the reading leaves open what the brief decides: "Price is an integer."'),
])
def test_each_class_text_holds_its_ids_and_quotes(code, expected):
    brief, obligation = _s1_obligation_and_brief_in_s3_quote()
    assert acts(_case_result(code), brief, (obligation,)).text == expected


def test_the_fact_is_the_fixed_sentence_and_holds_no_quote():
    assert FACT == "an independent check of the whole brief found that this reading does not say what the brief says"
    assert '"' not in FACT


def test_the_fact_is_the_only_thing_the_act_names_of_the_dissent_and_no_reason_is_shown():
    brief = _brief()
    result = _result("omission", spans=("s3",), brief_quote=BRIEF_QUOTE)
    out = acts(result, brief, ())
    assert out.fact == FACT
    assert "reason kept" not in out.text
    assert isinstance(out, Acts)


def test_a_confirmed_result_is_a_value_error():
    brief = _brief()
    result = ConfirmResult("confirmer", "confirmed", "ok", None, None, None)
    with pytest.raises(ValueError):
        acts(result, brief, ())


@pytest.mark.parametrize("code", ["abstained", "unattested"])
def test_the_other_non_class_codes_are_value_errors(code):
    brief = _brief()
    result = ConfirmResult("confirmer", code, "", None, None, None)
    with pytest.raises(ValueError):
        acts(result, brief, ())


def test_an_attested_line_whose_obligation_is_not_given_is_a_value_error():
    brief = _brief()
    result = _result("addition", lines=(_line(1, "s9.9"),), restatement_quote=RESTATEMENT_QUOTE)
    with pytest.raises(ValueError):
        acts(result, brief, ())


def test_every_class_is_a_class_of_the_confirmer():
    assert set(CLASSES) == {"addition", "omission", "contradiction", "decided_but_open", "open_but_decided"}


def test_a_history_obligation_is_found_by_its_id_and_its_span_too():
    brief = _brief()
    start = brief.text.index(S1)
    history = histories.History((histories.Call("e1", None, "discount_price", args=(terms.Lit(5),), result="r"),))
    from uroboros.obligations import HistoryObligation
    ob = HistoryObligation("s1.1", "required", history, (("percent_off", "int"),), (("percent_off", 5),),
                           Scope(Unit("function", ("m", "discount_price"))), "proposed",
                           Provenance("brief", (start, start + len(S1))))
    result = _result("addition", lines=(_line(1, "s1.1"),), restatement_quote=RESTATEMENT_QUOTE)
    assert acts(result, brief, (ob,)).spans == ("s1",)
