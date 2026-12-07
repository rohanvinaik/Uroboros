"""Tests for uroboros/gse_code_sentence.py (docs/BUILD_SPEC.md, 2C unit 10): conditions and outcomes to statements, by the linkers `if`,
`when`, `otherwise`, `then` and a fronted condition. Every row of the unit's table is a test, on the fixture lexicon and `age: int`."""

import dataclasses

from gse_code_fixtures import fixture_lexicon
from uroboros.gse_code_lexicon import Lexicon
from uroboros.gse_code_parse import Atom, Op, Unread
from uroboros.gse_code_sentence import Clause, Linked, parse_sentence
from uroboros.gse_code_tokens import Frame, tokenize

FRAME = Frame(("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group",), "result")
CHILD = ("RETURN", (("lit", "child"),), 1, None)
UNDER_13 = ("COMPARE", (("role", "age"), ("lit", 13)), 1, {-1})
NEGATIVE = ("SIGN", (("role", "age"),), 1, {-1})
RAISE = ("RAISE", (("exc", "ValueError"),), 1, None)
NEVER_RAISE = ("RAISE", (("exc", "ValueError"),), -1, {-1})


def _read(text: str, frame: Frame = FRAME, lexicon: Lexicon | None = None):
    return parse_sentence(tokenize(text, frame), lexicon or fixture_lexicon(), frame)


def _atom(atom: Atom) -> tuple:
    kind = {"INPUT": "role", "EXCEPTION": "exc"}.get(atom.token.kind, "lit")
    return (kind, atom.token.value)


def _shape(op: Op) -> tuple:
    operands = tuple(_shape(x) if isinstance(x, Op) else _atom(x) for x in op.operands)
    return (op.label, operands, op.sign, None if op.signs is None else set(op.signs))


def _tree(node) -> tuple:
    """A sentence tree without spans: (linker, clauses), (kind, parts) or the shape of an Op."""
    if isinstance(node, Linked):
        return (node.linker, tuple(_tree(c) for c in node.clauses))
    if isinstance(node, Clause):
        return (node.kind, tuple(_tree(p) for p in node.parts))
    assert isinstance(node, Op)
    return _shape(node)


def _implies(condition: tuple, consequent: tuple) -> tuple:
    return ("IMPLIES", (("condition", (condition,)), ("consequent", (consequent,))))


def _unread(result, why: str) -> Unread:
    assert isinstance(result, Unread), result
    assert result.why == why
    return result


IMPLIES_CHILD = _implies(UNDER_13, CHILD)


# ---- the table of the spec ----

def test_if_a_condition_then_an_outcome_is_an_implies_of_a_condition_clause_and_a_consequent_clause():
    text = "If age is under 13, the result is 'child'."
    result = _read(text)
    assert _tree(result) == IMPLIES_CHILD
    assert isinstance(result, Linked)
    assert result.span == (0, len(text))
    assert [c.kind for c in result.clauses if isinstance(c, Clause)] == ["condition", "consequent"]


def test_the_clauses_carry_the_spans_of_their_own_words():
    text = "If age is under 13, the result is 'child'."
    result = _read(text)
    assert isinstance(result, Linked)
    condition, consequent = result.clauses
    assert isinstance(condition, Clause) and isinstance(consequent, Clause)
    assert text[condition.span[0]:condition.span[1]] == "age is under 13"
    assert text[consequent.span[0]:consequent.span[1]] == "the result is 'child'"


def test_an_outcome_if_a_condition_is_the_same_implies_with_the_clauses_in_the_same_roles():
    result = _read("The result is 'child' if age is under 13.")
    assert _tree(result) == IMPLIES_CHILD
    assert isinstance(result, Linked)
    condition, consequent = result.clauses
    text = "The result is 'child' if age is under 13."
    assert text[condition.span[0]:condition.span[1]] == "age is under 13"  # type: ignore[union-attr]
    assert text[consequent.span[0]:consequent.span[1]] == "The result is 'child'"  # type: ignore[union-attr]


def test_when_is_the_same_linker_as_if():
    assert _tree(_read("The result is 'child' when age is under 13.")) == IMPLIES_CHILD
    assert _tree(_read("When age is under 13, the result is 'child'.")) == IMPLIES_CHILD


def test_a_raise_when_a_condition_is_an_implies_whose_consequent_is_a_raise():
    assert _tree(_read("The function raises ValueError when age is negative.")) == _implies(NEGATIVE, RAISE)


def test_if_a_condition_it_raises_is_the_same():
    assert _tree(_read("If age is negative, it raises ValueError.")) == _implies(NEGATIVE, RAISE)


def test_a_raise_with_no_condition_is_a_statement_whose_outcome_is_the_raise():
    text = "The function raises ValueError."
    result = _read(text)
    assert isinstance(result, Clause)
    assert result.kind == "statement"
    assert _tree(result) == ("statement", (RAISE,))
    assert result.span == (0, len(text))


def test_a_prohibition_when_a_condition_is_an_implies_whose_consequent_is_a_negated_raise():
    assert _tree(_read("The function never raises ValueError when age is negative.")) == _implies(NEGATIVE, NEVER_RAISE)


def test_a_prohibition_with_no_condition_stands_as_a_statement():
    text = "The function never raises ValueError."
    result = _read(text)
    assert isinstance(result, Clause)
    assert result.kind == "statement"
    assert _tree(result) == ("statement", (NEVER_RAISE,))
    assert result.span == (0, len(text))


def test_a_fronted_condition_is_the_same_implies():
    assert _tree(_read("Age is under 13, the result is 'child'.")) == IMPLIES_CHILD


def test_otherwise_is_an_otherwise_linker_over_what_precedes():
    text = "Otherwise, the result is 'adult'."
    result = _read(text)
    assert _tree(result) == ("OTHERWISE", (("otherwise", (("RETURN", (("lit", "adult"),), 1, None),)),))
    assert isinstance(result, Linked)
    assert result.span == (0, len(text))


def test_an_outcome_with_no_condition_is_a_statement_whose_outcome_is_the_return():
    text = "The result is 'child'."
    result = _read(text)
    assert isinstance(result, Clause)
    assert result.kind == "statement"
    assert _tree(result) == ("statement", (CHILD,))
    assert result.span == (0, len(text))


def test_an_if_clause_with_no_outcome_is_antecedent_unattached():
    text = "If age is under 13."
    assert _unread(_read(text), "antecedent_unattached").span == (0, len("If age is under 13"))


def test_a_fronted_condition_with_no_outcome_is_antecedent_unattached():
    _unread(_read("Age is under 13."), "antecedent_unattached")


def test_two_if_clauses_on_one_outcome_are_antecedent_twice():
    text = "If age is under 13, if age is over 5, the result is 'x'."
    assert _unread(_read(text), "antecedent_twice").span == (0, text.index(", the result"))


def test_a_second_if_after_the_outcome_is_antecedent_twice_too():
    _unread(_read("If age is under 13, the result is 'x' if age is over 5."), "antecedent_twice")
    _unread(_read("The result is 'x' if age is under 13 if age is over 5."), "antecedent_twice")


def test_two_statements_joined_by_a_semicolon_are_an_and_of_two_implies():
    text = "If age is under 13, the result is 'child'; if age is over 12, the result is 'adult'."
    result = _read(text)
    over = ("COMPARE", (("role", "age"), ("lit", 12)), 1, {1})
    adult = ("RETURN", (("lit", "adult"),), 1, None)
    assert _tree(result) == ("AND", (IMPLIES_CHILD, _implies(over, adult)))
    assert isinstance(result, Linked)
    assert result.span == (0, len(text))


def test_a_word_outside_the_lexicon_is_an_unread_token_over_that_word():
    text = "If age is under 13, the result is 'child' whatever."
    assert _unread(_read(text), "unread_token").span == (text.index("whatever"), text.index("whatever") + len("whatever"))
    text = "If whatever age is under 13, the result is 'child'."
    assert _unread(_read(text), "unread_token").span == (3, 3 + len("whatever"))
    text = "Whatever the age, the result is 'x'."
    assert _unread(_read(text), "unread_token").span == (0, len("Whatever"))


# ---- the rules ----

def test_then_after_the_condition_is_a_linker_with_or_without_a_comma():
    assert _tree(_read("If age is under 13 then the result is 'child'.")) == IMPLIES_CHILD
    assert _tree(_read("If age is under 13, then the result is 'child'.")) == IMPLIES_CHILD


def test_a_condition_with_no_comma_before_the_outcome_is_still_split_at_the_outcome():
    assert _tree(_read("If age is under 13 the result is 'child'.")) == IMPLIES_CHILD


def test_statements_may_be_joined_by_a_comma_and_by_and():
    text = "If age is under 13, the result is 'child', if age is over 12, the result is 'adult'."
    result = _read(text)
    assert isinstance(result, Linked) and result.linker == "AND" and len(result.clauses) == 2
    result = _read("If age is under 13, the result is 'child' and if age is over 12, the result is 'adult'.")
    assert isinstance(result, Linked) and result.linker == "AND" and len(result.clauses) == 2


def test_a_statement_list_with_otherwise_is_an_and_of_an_implies_and_an_otherwise():
    result = _read("If age is under 13, the result is 'child'; otherwise, the result is 'adult'.")
    assert isinstance(result, Linked) and result.linker == "AND"
    assert [c.linker for c in result.clauses if isinstance(c, Linked)] == ["IMPLIES", "OTHERWISE"]


def test_three_statements_are_one_flat_and():
    text = "If age is under 13, the result is 'a'; if age is over 12, the result is 'b'; otherwise, the result is 'c'."
    result = _read(text)
    assert isinstance(result, Linked) and result.linker == "AND" and len(result.clauses) == 3


def test_the_condition_may_hold_an_and_and_the_and_is_not_a_statement_join():
    result = _read("If age is at least 13 and at most 19, the result is 'teen'.")
    assert isinstance(result, Linked) and result.linker == "IMPLIES"
    condition = result.clauses[0]
    assert isinstance(condition, Clause) and isinstance(condition.parts[0], Op)
    assert condition.parts[0].label == "AND"


def test_a_sentence_without_the_final_stop_reads_the_same():
    assert _tree(_read("If age is under 13, the result is 'child'")) == IMPLIES_CHILD


def test_an_unreadable_condition_passes_its_own_name_through_and_never_a_partial_reading():
    _unread(_read("If age is between 0 and 12, the result is 'child'."), "range_unspecified")
    _unread(_read("If age is under 'x', the result is 'child'."), "type_mismatch")
    _unread(_read("If age is under 13 and over 5 or equal to 2, the result is 'child'."), "and_or_mixed")


def test_an_unreadable_outcome_passes_its_own_name_through():
    _unread(_read("If age is under 13, the result is 5."), "type_mismatch")
    _unread(_read("If age is under 13, it raises an error."), "unparsed")


def test_one_bad_statement_makes_the_whole_sentence_unread():
    _unread(_read("If age is under 13, the result is 'child'; if age is over 12, the result is 5."), "type_mismatch")


def test_a_raise_on_a_frame_with_no_result_role_is_no_outcome():
    frame = Frame(("m", "Box"), "class", (("age", "int"),), ("age",), ("Box",), "")
    _unread(_read("If age is negative, it raises ValueError.", frame), "no_outcome")


def test_a_heading_before_a_colon_is_a_heading_clause():
    text = "Pricing rules:"
    result = _read(text)
    assert isinstance(result, Clause) and result.kind == "heading"
    assert result.span == (0, len("Pricing rules"))


def test_a_heading_before_statements_is_the_first_clause_of_an_and():
    result = _read("Pricing rules: if age is under 13, the result is 'child'.")
    assert isinstance(result, Linked) and result.linker == "AND"
    head, statement = result.clauses
    assert isinstance(head, Clause) and head.kind == "heading"
    assert _tree(statement) == IMPLIES_CHILD


def test_a_colon_after_words_that_bear_something_is_not_a_heading():
    _unread(_read("If age is under 13: the result is 'child'."), "unparsed")


def test_nothing_to_read_is_unparsed():
    _unread(_read(""), "unparsed")
    _unread(parse_sentence((), fixture_lexicon(), FRAME), "unparsed")


def test_text_after_the_final_stop_is_unparsed():
    _unread(_read("If age is under 13, the result is 'child'. 'x'"), "unparsed")


def test_a_separator_with_no_statement_after_it_is_unparsed():
    _unread(_read("If age is under 13, the result is 'child';"), "unparsed")


def test_the_trees_are_frozen_and_equal_by_value():
    first = _read("If age is under 13, the result is 'child'.")
    second = _read("If age is under 13, the result is 'child'.")
    assert first == second
    assert isinstance(first, Linked)
    try:
        dataclasses.replace(first, linker="AND").linker = "OR"  # type: ignore[misc]
    except dataclasses.FrozenInstanceError:
        pass
    else:
        raise AssertionError("Linked is not frozen")


def test_a_prohibition_with_and_without_a_subject_entry():
    assert _tree(_read("Never raises ValueError when age is negative.")) == _implies(NEGATIVE, NEVER_RAISE)
    assert _tree(_read("Never raises ValueError.")) == ("statement", (NEVER_RAISE,))
    assert _tree(_read("If age is negative, it does not raise ValueError.")) == _implies(NEGATIVE, NEVER_RAISE)
    assert _tree(_read("The method never raises ValueError.")) == ("statement", (NEVER_RAISE,))


# ---- a type restatement: "<role> is/are <type>" (unit 10 follow-up: the lexicon's copula, negation and type roles, with the type's sort) ----

def _type_clause(role: str, form: str, sign: int = 1) -> tuple:
    return ("type", (("TYPE", (("role", role), ("lit", form)), sign, None),))


def test_a_role_is_an_integer_is_a_type_clause_over_the_role_and_the_type_word():
    tree = _read("Age is an integer.")
    assert _tree(tree) == _type_clause("age", "an integer")
    assert isinstance(tree, Clause) and tree.span == (0, 18)


def test_a_role_is_a_string_is_a_type_clause_whose_type_entry_names_its_sort():
    tree = _read("Age is a string.")
    assert _tree(tree) == _type_clause("age", "a string")
    assert isinstance(tree, Clause)
    op = tree.parts[0]
    assert isinstance(op, Op) and op.operands[1].entry.operator.sort == "str"  # type: ignore[union-attr]


def test_a_plural_role_and_are_read_the_same():
    assert _tree(_read("Ages are integers.")) == _type_clause("age", "integers")


def test_a_negated_type_restatement_carries_the_sign_minus_one():
    assert _tree(_read("Age is not an integer.")) == _type_clause("age", "an integer", -1)


def test_a_type_clause_joins_statements_like_any_other():
    tree = _read("Age is an integer; if age is under 13, the result is 'child'.")
    assert isinstance(tree, Linked) and tree.linker == "AND"
    assert _tree(tree) == ("AND", (_type_clause("age", "an integer"), _implies(UNDER_13, CHILD)))


def test_a_comparison_is_not_a_type_restatement():
    assert _tree(_read("If age is under 13, the result is 'child'.")) == _implies(UNDER_13, CHILD)


def test_a_word_after_a_type_restatement_is_unread():
    _unread(_read("Age is an integer banana."), "unread_token")


# ---- 2R unit 5: a type restatement of the result or of the callable's own name ----

def test_a_type_restatement_of_the_result_is_a_type_clause_over_the_result_role():
    from gse_code_fixtures import fixture_lexicon_second
    frame = Frame(("m", "band"), "function", (("n", "int"), ("result", "int")), ("n",), ("band",), "result")
    for text in ("The result is an integer.", "band is an integer."):
        tree = parse_sentence(tokenize(text, frame), fixture_lexicon_second(), frame)
        assert isinstance(tree, Clause) and tree.kind == "type"
        (op,) = tree.parts
        assert op.label == "TYPE" and op.operands[0].token.value == "result"


# ---- 2R unit 5a: a modal input-only sentence is a required precondition (docs/BUILD_SPEC.md; `fixture_lexicon_second()`; frame `pay`) ----

import pytest  # noqa: E402

from gse_code_fixtures import fixture_lexicon_second  # noqa: E402
from uroboros import obligations, terms  # noqa: E402
from uroboros.gse_code import read  # noqa: E402

PAY = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result")
PAY_HOURS = terms.Role("hours", "int")
PAY_RATE = terms.Role("rate", "int")
PAY_TRUE = terms.Lit(True)


def _pay(text: str, frame: Frame = PAY):
    return read(text, frame, fixture_lexicon_second(), span=(0, len(text)), id_prefix="s1")


@pytest.mark.parametrize("text, sign, body", [
    ("Hours must be at least 0.", "required", terms.Op("ge", (PAY_HOURS, terms.Lit(0)))),
    ("Hours is always at least 1.", "required", terms.Op("ge", (PAY_HOURS, terms.Lit(1)))),
    ("The input rate should not be negative.", "forbidden", terms.Op("lt", (PAY_RATE, terms.Lit(0)))),
    ("Hours must never be 0.", "forbidden", terms.Op("eq", (PAY_HOURS, terms.Lit(0)))),
    ("Hours must be under rate.", "required", terms.Op("lt", (PAY_HOURS, PAY_RATE))),
])
def test_a_modal_input_only_sentence_is_a_precondition(text, sign, body):
    reading = _pay(text)
    assert reading.code == "read", reading.refused
    (ob,) = reading.obligations
    assert (ob.sign, ob.applicability, ob.body) == (sign, PAY_TRUE, body)
    assert obligations.is_precondition(ob, ("hours", "rate"))


def test_a_precondition_is_a_precondition_clause_over_one_op():
    tree = parse_sentence(tokenize("Hours must be at least 0.", PAY), fixture_lexicon_second(), PAY)
    assert isinstance(tree, Clause) and tree.kind == "precondition"
    (op,) = tree.parts
    assert op.label == "COMPARE" and op.sign == 1


@pytest.mark.parametrize("text, why", [
    ("Hours is at least 0.", "antecedent_unattached"),   # no modal: a description (the built refusal of a fronted condition with no outcome)
    ("Hours must not not be 0.", "unparsed"),
    ("Hours must be.", "unparsed"),
])
def test_a_description_or_a_misplaced_negation_is_refused(text, why):
    reading = _pay(text)
    assert reading.code == "refused"
    assert [r.why for r in reading.refused] == [why]


def test_the_result_with_a_modal_is_the_outcome_of_unit_5_not_a_precondition():
    reading = _pay("The result must be at least 0.")
    (ob,) = reading.obligations
    assert ob.body == terms.Op("ge", (terms.Role("result", "int"), terms.Lit(0)))
    assert not obligations.is_precondition(ob, ("hours", "rate"))


def test_two_preconditions_joined_by_and_or_a_comma_are_two_obligations():
    expected = [("required", PAY_TRUE, terms.Op("ge", (PAY_HOURS, terms.Lit(0)))), ("required", PAY_TRUE, terms.Op("ge", (PAY_RATE, terms.Lit(1))))]
    for text in ("Hours must be at least 0 and rate must be at least 1.", "Hours must be at least 0, rate must be at least 1."):
        reading = _pay(text)
        assert reading.code == "read", reading.refused
        assert [(o.sign, o.applicability, o.body) for o in reading.obligations] == expected


def test_statements_joined_by_and_or_a_comma_after_a_condition_are_each_under_it():
    """The lead's ruling of 2026-12-07: two statements joined by `and` (or a comma) are two claims, each under the sentence's condition."""
    under = terms.Op("lt", (PAY_HOURS, terms.Lit(10)))
    result = terms.Role("result", "int")
    for text in ("If hours is under 10, the result is 5 and the result is 6.", "If hours is under 10, the result is 5, the result is 6."):
        reading = _pay(text)
        assert reading.code == "read", reading.refused
        assert [(o.applicability, o.body) for o in reading.obligations] == [
            (under, terms.Op("eq", (result, terms.Lit(5)))), (under, terms.Op("eq", (result, terms.Lit(6))))]


def test_a_semicolon_does_not_carry_the_condition_and_a_statement_with_its_own_condition_keeps_it():
    under = terms.Op("lt", (PAY_HOURS, terms.Lit(10)))
    reading = _pay("If hours is under 10, the result is 5; the result is 6.")
    assert [o.applicability for o in reading.obligations] == [under, PAY_TRUE]
    reading = _pay("If hours is under 10, the result is 5 and the result is 6 when rate is 1.")
    assert [o.applicability for o in reading.obligations] == [under, terms.Op("eq", (PAY_RATE, terms.Lit(1)))]


def test_the_parameter_named_result_is_the_subject_and_the_body_is_on_the_result_role():
    """The row of unit 4 that needs an outcome headed by a result reference (the lead, 2026-12-07)."""
    frame = Frame(("m", "f"), "function", (("result", "int"), ("result_", "int")), ("result",), ("f",), "result_")
    reading = _pay("If result is under 10, the output is 5.", frame)
    assert reading.code == "read", reading.refused
    (ob,) = reading.obligations
    assert ob.applicability == terms.Op("lt", (terms.Role("result", "int"), terms.Lit(10)))
    assert ob.body == terms.Op("eq", (terms.Role("result_", "int"), terms.Lit(5)))
