"""Tests for uroboros/restatement.py (docs/BUILD_SPEC.md, 2C unit 17): a unit's obligations in plain English, one derivation with the
per-span reviewer's renderer (review.render_proposal). Every row of the unit's table is a test, built on obligations and terms
directly, with no model."""

import dataclasses

import pytest

from uroboros import histories, terms, values
from uroboros.brief import read_brief
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.restatement import GLOSSARY, Restatement, digest_of, restate, unit_key, words
from uroboros.scope import Scope, Unit

ROLE = terms.Role
LIT = terms.Lit
OP = terms.Op

RESULT_INT = ROLE("result", "int")
PRICE = ROLE("price", "int")
PERCENT = ROLE("percent_off", "int")
AGE = ROLE("age", "int")
RESULT_STR = ROLE("result", "str")

BRIEF_SRC = '''
def discount_price(percent_off: int) -> int:
    return 0

def age_group(age: int) -> str:
    return "x"
'''

BRIEF_TEXT = "The result is never below zero. Percent off is at most 100. The function raises ValueError when age is negative."


def _brief():
    return read_brief(BRIEF_TEXT, "m", BRIEF_SRC)


def _span_of(brief, sentence: str) -> tuple[int, int]:
    start = brief.text.index(sentence)
    return start, start + len(sentence)


def _ob(obligation_id, sign, body, scope_path, *, applicability: terms.Term = LIT(True), span=None, authority="brief",
        kind="function"):
    return Obligation(obligation_id, sign, body, Scope(Unit(kind, scope_path)), "proposed",
                      Provenance(authority, span), applicability)


# words(term)

def test_words_puts_no_parentheses_on_the_root_and_parenthesizes_the_nested_sub_term():
    term = OP("eq", (RESULT_INT, OP("sub", (PRICE, LIT(5)))))
    assert words(term) == "result equals (price minus 5)"


@pytest.mark.parametrize("name, expected", [
    ("add", "price plus 5"), ("sub", "price minus 5"), ("mul", "price times 5"),
    ("truediv", "price divided by 5"), ("floordiv", "price divided by and rounded down 5"), ("mod", "price modulo 5"),
    ("eq", "price equals 5"), ("ne", "price differs from 5"), ("lt", "price is less than 5"),
    ("le", "price is at most 5"), ("gt", "price is greater than 5"), ("ge", "price is at least 5"),
    ("in", "price is among 5"), ("not_in", "price is not among 5"),
])
def test_binary_operators_read_in_words(name, expected):
    assert words(OP(name, (PRICE, LIT(5)))) == expected


@pytest.mark.parametrize("name, args, expected", [
    ("neg", (PRICE,), "minus price"),
    ("and", (ROLE("a", "bool"), ROLE("b", "bool")), "a and b"),
    ("or", (ROLE("a", "bool"), ROLE("b", "bool")), "a or b"),
    ("not", (ROLE("a", "bool"),), "not a"),
    ("ifelse", (ROLE("t", "bool"), LIT(1), LIT(2)), "if t then 1 otherwise 2"),
    ("getitem", (ROLE("xs", "list"), LIT(0)), "element 0 of xs"),
    ("len", (ROLE("xs", "list"),), "the length of xs"),
    ("abs", (PRICE,), "the absolute value of price"),
    ("sum", (ROLE("xs", "list"),), "the sum of xs"),
    ("sorted", (ROLE("xs", "list"),), "xs in order"),
    ("distinct", (ROLE("xs", "list"),), "the distinct values of xs"),
    ("min", (PRICE, LIT(5)), "the smallest of price, 5"),
    ("max", (PRICE, LIT(5)), "the largest of price, 5"),
    ("round", (PRICE, LIT(2)), "price rounded (to 2 places)"),
])
def test_every_other_operator_of_the_table_reads_in_words(name, args, expected):
    assert words(OP(name, args)) == expected


@pytest.mark.parametrize("name", ["floor", "ceil", "round_half_up", "fmod"])
def test_an_l3_internal_operator_is_a_value_error_naming_it(name):
    args = (PRICE, LIT(2)) if name == "fmod" else (PRICE,)
    with pytest.raises(ValueError, match=name):
        words(OP(name, args))


# 2R unit 7a (docs/BUILD_SPEC.md, Phase 2R): trunc, the integer part of a division, has its words.

def test_the_integer_part_of_a_division_reads_in_words_with_the_division_parenthesized():
    term = OP("trunc", (OP("truediv", (PRICE, LIT(2))),))
    assert words(term) == "the integer part of (price divided by 2)"


def test_a_result_equal_to_the_integer_part_has_that_line_and_no_trunc_call():
    text = words(OP("eq", (RESULT_INT, OP("trunc", (OP("truediv", (PRICE, LIT(2))),)))), "result")
    assert text == "result equals the integer part of (price divided by 2)"
    assert "trunc(" not in text


def test_the_floordiv_line_is_unchanged_by_the_trunc_rendering():
    assert words(OP("floordiv", (PRICE, LIT(2)))) == "price divided by and rounded down 2"


def test_a_raise_equal_to_the_result_role_reads_as_the_call_raises_and_its_negation_does_not():
    assert words(OP("eq", (RESULT_STR, LIT(values.Raised("ValueError")))), "result") == "the call raises ValueError"
    assert words(OP("eq", (LIT(values.Raised("ValueError")), RESULT_STR)), "result") == "the call raises ValueError"
    assert words(OP("ne", (RESULT_STR, LIT(values.Raised("ValueError")))), "result") == "the call does not raise ValueError"


def test_a_parameter_compared_with_a_raise_reads_as_a_raise_of_its_class_not_as_the_call_raising():
    body = OP("eq", (AGE, LIT(values.Raised("ValueError"))))
    assert words(body, "result") == "age equals a raise of ValueError"
    assert words(body, None) == "age equals a raise of ValueError"


def test_an_apply_reads_as_the_relation_and_its_arguments_in_words():
    assert words(terms.Apply("ok", (PRICE, LIT(5)))) == "ok(price, 5)"


def test_a_parameter_raise_obligation_is_worded_by_the_restatement_as_a_raise_of_its_class():
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    ob = _ob("s1.1", "required", OP("eq", (AGE, LIT(values.Raised("ValueError")))), ("m", "age_group"), span=span)
    # a body that names only the inputs is a precondition (an assumption), worded by the same rule
    assert "assumes age equals a raise of ValueError. Calls outside it are not decided." in restate("m.age_group", (ob,), brief).text


def test_a_raised_literal_anywhere_else_reads_as_a_raise_of_it():
    assert words(LIT(values.Raised("E"))) == "a raise of E"


def test_a_role_at_an_event_reads_as_the_role_as_of_the_event():
    assert words(terms.AtEvent("price", "e2")) == "price as of e2"


# restate(...)

def test_a_required_obligation_with_an_applicability_is_one_numbered_line_with_its_brief_words():
    brief = read_brief("The result is never below zero.", "m", BRIEF_SRC)
    span = _span_of(brief, "The result is never below zero.")
    ob = _ob("s5.1", "required", OP("ge", (RESULT_INT, LIT(0))), ("m", "discount_price", "price_after"),
             applicability=OP("ge", (PERCENT, LIT(0))), span=span, kind="method")
    restatement = restate("m.discount_price", (ob,), brief)
    assert restatement.lines[0].obligation_ids == ("s5.1",)
    assert ('1. [s5.1] For m.discount_price.price_after, where percent_off is at least 0, it must hold that result is at least 0. '
            'The brief: "The result is never below zero."') in restatement.text


def test_a_forbidden_permitted_and_open_obligation_each_have_their_statement():
    brief = _brief()
    body = OP("lt", (RESULT_INT, LIT(0)))
    span = _span_of(brief, "The result is never below zero.")
    forbidden = _ob("s1.1", "forbidden", body, ("m", "discount_price"), span=span)
    permitted = _ob("s1.2", "permitted", body, ("m", "discount_price"), span=span)
    open_ = _ob("s1.3", "open", body, ("m", "discount_price"), span=span)
    text = restate("m.discount_price", (forbidden, permitted, open_), brief).text
    assert "it must never hold that result is less than 0." in text
    assert "it may hold that result is less than 0. This requires nothing." in text
    assert "this is left undecided: result is less than 0. This requires nothing." in text


def test_a_precondition_is_an_assumption_and_says_no_must_hold():
    brief = _brief()
    span = _span_of(brief, "Percent off is at most 100.")
    body = OP("and", (OP("ge", (PERCENT, LIT(0))), OP("le", (PERCENT, LIT(100)))))
    ob = _ob("s2.1", "required", body, ("m", "discount_price"), span=span)
    text = restate("m.discount_price", (ob,), brief).text
    assert "1. [s2.1] For m.discount_price, assumes (percent_off is at least 0) and (percent_off is at most 100). " in text
    numbered = [line for line in text.split("\n") if line.startswith("1. [s2.1]")]
    assert len(numbered) == 1 and "must hold" not in numbered[0]


def test_a_forbidden_precondition_assumes_not_the_body():
    brief = _brief()
    span = _span_of(brief, "Percent off is at most 100.")
    ob = _ob("s2.1", "forbidden", OP("gt", (PERCENT, LIT(100))), ("m", "discount_price"), span=span)
    text = restate("m.discount_price", (ob,), brief).text
    assert "assumes not percent_off is greater than 100. Calls outside it are not decided." in text


def test_a_history_obligation_states_its_calls_in_order_its_witness_and_its_expectations():
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    call = histories.Call("e1", None, "age_group", args=(LIT(-1),), result="r")
    history = histories.History((call,), (histories.Expect("e1", "raise", exception="ValueError"),))
    ob = HistoryObligation("s3.1", "required", history, (("age", "int"),), (("age", 3),), Scope(Unit("function", ("m", "age_group"))),
                           "proposed", Provenance("brief", span))
    text = restate("m.age_group", (ob,), brief).text
    assert ("1. [s3.1] For m.age_group, for any age (int) (the brief's example used age = 3), must happen: the calls in order "
            "e1: r = age_group(-1) give: e1 raises ValueError. The brief: \"The function raises ValueError when age is negative.\"") in text


def _history_obligation(sign: str, span):
    history = histories.History((histories.Call("e1", None, "age_group", args=(LIT(-1),), result="r"),),
                                (histories.Expect("e1", "raise", exception="ValueError"),))
    return HistoryObligation("s3.1", sign, history, (), (), Scope(Unit("function", ("m", "age_group"))), "proposed",
                             Provenance("brief", span))


@pytest.mark.parametrize("sign, phrase, tail", [
    ("forbidden", "must never happen", ""),
    ("permitted", "may happen", " This requires nothing."),
    ("open", "is left undecided", " This requires nothing."),
])
def test_a_history_states_its_sign_as_the_other_statements_do(sign, phrase, tail):
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    text = restate("m.age_group", (_history_obligation(sign, span),), brief).text
    assert f"For m.age_group, {phrase}: the calls in order e1: r = age_group(-1) give: e1 raises ValueError.{tail}" in text


def test_a_forbidden_history_never_reads_as_a_plain_statement():
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    text = restate("m.age_group", (_history_obligation("forbidden", span),), brief).text
    assert "For m.age_group, must happen" not in text


def test_a_raise_obligation_with_a_negative_applicability_is_the_call_raises_row():
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    ob = _ob("s1.1", "required", OP("eq", (RESULT_STR, LIT(values.Raised("ValueError")))), ("m", "age_group"),
             applicability=OP("lt", (AGE, LIT(0))), span=span, kind="function")
    text = restate("m.age_group", (ob,), brief).text
    assert ('1. [s1.1] For m.age_group, where age is less than 0, it must hold that the call raises ValueError. '
            'The brief: "The function raises ValueError when age is negative."') in text


def test_the_same_raise_made_forbidden_says_it_must_never_hold():
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    ob = _ob("s1.1", "forbidden", OP("eq", (RESULT_STR, LIT(values.Raised("ValueError")))), ("m", "age_group"),
             applicability=OP("lt", (AGE, LIT(0))), span=span, kind="function")
    assert "it must never hold that the call raises ValueError." in restate("m.age_group", (ob,), brief).text


def test_a_ne_raise_body_reads_as_the_call_does_not_raise():
    brief = _brief()
    span = _span_of(brief, "The function raises ValueError when age is negative.")
    ob = _ob("s1.1", "required", OP("ne", (RESULT_STR, LIT(values.Raised("ValueError")))), ("m", "age_group"), span=span)
    assert "it must hold that the call does not raise ValueError." in restate("m.age_group", (ob,), brief).text


def test_an_answer_made_obligation_has_no_statement_and_the_text_says_there_are_none():
    brief = _brief()
    span = _span_of(brief, "Percent off is at most 100.")
    ob = _ob("s2.1", "required", OP("ge", (PERCENT, LIT(0))), ("m", "discount_price"), span=span, authority="person")
    text = restate("m.discount_price", (ob,), brief).text
    assert "There are no statements." in text
    assert "Nothing else is decided. Where no statement applies, the brief is read as saying nothing." in text


def test_an_obligation_with_no_span_has_no_statement():
    brief = _brief()
    ob = _ob("s2.1", "required", OP("ge", (PERCENT, LIT(0))), ("m", "discount_price"), span=None)
    assert "There are no statements." in restate("m.discount_price", (ob,), brief).text


def test_no_obligation_says_there_are_no_statements_and_the_closing_line():
    brief = _brief()
    text = restate("m.discount_price", (), brief).text
    assert "There are no statements." in text
    assert text.endswith("Nothing else is decided. Where no statement applies, the brief is read as saying nothing.")


def test_the_glossary_holds_the_line_for_the_call_raises():
    assert any(line.startswith('- "the call raises E" is that the call ends by raising') for line in GLOSSARY)


def test_the_header_names_the_unit_and_its_declared_callables():
    brief = _brief()
    text = restate("m.discount_price", (), brief).text
    assert text.startswith("Callable: m.discount_price\nDeclared:\ndef discount_price(percent_off: int) -> int: ...\n")


def test_the_digest_is_equal_for_equal_obligations_and_different_when_one_statement_changes():
    brief = _brief()
    span = _span_of(brief, "Percent off is at most 100.")
    ob = _ob("s2.1", "required", OP("ge", (PERCENT, LIT(0))), ("m", "discount_price"), span=span)
    first = restate("m.discount_price", (ob,), brief)
    assert first.digest == restate("m.discount_price", (ob,), brief).digest == digest_of(first.text)
    changed = dataclasses.replace(ob, body=OP("ge", (PERCENT, LIT(1))))
    assert restate("m.discount_price", (changed,), brief).digest != first.digest


def test_every_line_starts_with_its_number_at_its_offsets():
    brief = _brief()
    span = _span_of(brief, "Percent off is at most 100.")
    obs = (_ob("s2.1", "required", OP("ge", (PERCENT, LIT(0))), ("m", "discount_price"), span=span),
           _ob("s2.2", "forbidden", OP("gt", (PERCENT, LIT(100))), ("m", "discount_price"), span=span))
    restatement: Restatement = restate("m.discount_price", obs, brief)
    assert [line.id for line in restatement.lines] == ["L1", "L2"]
    for number, line in enumerate(restatement.lines, start=1):
        assert restatement.text[line.start:line.end].startswith(f"{number}. ")


def test_unit_key_is_the_scope_path_cut_to_its_first_two_names_dotted():
    def key(path):
        return unit_key(_ob("x", "required", LIT(True), path))
    assert key(("m", "f")) == "m.f"
    assert key(("m", "C", "push")) == "m.C"
    assert key(("m",)) == "m"
