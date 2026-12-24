"""The controlled-register brief reader (uroboros.harness.brief; docs/ARCHITECTURE.md, The build, item 10)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from tests.test_build_scenarios import BANDS_PREMISES
from uroboros.harness import brief, contract

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
AGE = {"age": "int"}
# Each example function's inputs, typed from its brief's prose and named as in its signature.
EXAMPLE_INPUTS = {
    "age_band": {"age": "int"},
    "parse_duration": {"text": "str"},
    "isbn_digit": {"ch": "str", "last": "bool"},
    "isbn_checksum": {"digits": "str"},
    "is_valid_isbn10": {"text": "str"},
    "percent_of": {"amount_cents": "int", "basis_points": "int"},
    "read_pair": {"line": "str"},
    "read_settings": {"text": "str"},
    "merge_ranges": {"ranges": "list"},
    "slugify": {"title": "str"},
    "excess_units": {"used": "int", "included": "int"},
    "total_cents": {"used": "int", "included": "int", "rate_cents": "int", "base_cents": "int"},
}


# ── Scaffolding ──────────────────────────────────────────────────────────────────────────────────────────────────


def example_functions() -> list:
    """Every example function entry, in file order."""
    return [node for path in sorted(EXAMPLES.glob("*.form.json")) for node in json.loads(path.read_text())["body"] if "function" in node]


def briefs() -> list:
    """``(function, prose)`` for every example function: the reader is given only the prose."""
    return [(node["function"], node["doc"]["prose"]) for node in example_functions()]


def prose_of(function: str) -> str:
    return next(prose for name, prose in briefs() if name == function)


def spans_exact(prose: str, inputs: dict) -> dict:
    """The full account, after checking that every span it names is an exact substring of the prose."""
    account = brief.reading(prose, inputs)
    assert all(item["span"] and item["span"] in prose for item in account["refused"] + account["non_bearing"]), account
    return account


def rules(prose: str, inputs: dict | None = None) -> list:
    """The ``(when, then)`` pairs a prose reads into; the reading must succeed, pass the contract's premises check, and
    put every outcome under a condition."""
    spans_exact(prose, inputs or AGE)
    status, premises = brief.read(prose, inputs or AGE)
    assert status == "read", premises
    assert contract._premises_ok(premises, set()) and all(rule["when"] for rule in premises["rules"])
    return [(rule["when"], rule["then"]) for rule in premises["rules"]]


def refusal(prose: str, inputs: dict | None = None) -> list:
    """The ``(span, why)`` pairs a prose is refused with; the reading must refuse."""
    spans_exact(prose, inputs or AGE)
    status, refused = brief.read(prose, inputs or AGE)
    assert status == "refused", refused
    return [(r["span"], r["why"]) for r in refused]


def kinds(prose: str, inputs: dict | None = None) -> list:
    return [(tok.kind, tok.cls, tok.text) for tok in brief._tokens(prose, inputs or AGE)]


# ── The age-band brief, and GSE's failing sentences ──────────────────────────────────────────────────────────────


def test_the_age_band_brief_reads_into_the_authors_five_rules_exactly():
    status, premises = brief.read(prose_of("age_band"), AGE)
    assert status == "read"
    assert premises == BANDS_PREMISES
    assert contract._premises_ok(premises, set())


def test_the_age_band_reading_sets_aside_only_its_heading_and_its_type_restatement_and_lists_them():
    account = brief.reading(prose_of("age_band"), AGE)
    assert account["outcome"] == "read" and account["refused"] == []
    assert account["non_bearing"] == [{"span": "Classify an age in whole years", "why": "heading"}, {"span": "Ages are ints", "why": "type_restatement"}]


def test_a_span_set_aside_as_non_bearing_never_contributes_a_rule():
    prose = prose_of("age_band")
    account = brief.reading(prose, AGE)
    clauses = [rule["clause"] for rule in account["premises"]["rules"]]
    for item in account["non_bearing"]:
        start = prose.index(item["span"])
        for clause in clauses:
            at = prose.index(clause)
            assert at + len(clause) <= start or start + len(item["span"]) <= at, (item, clause)
    stripped = prose.replace("Classify an age in whole years: ", "").replace(" Ages are ints.", "")
    assert brief.read(stripped, AGE) == ("read", account["premises"])
    assert refusal("0 is 'zero': 1 is 'one'.") == [("0 is 'zero'", "heading_bears")]


def test_an_if_clause_is_a_conditional_rule_never_a_fact():
    """GSE's failure on briefs: it committed the consequent of an if-clause as an unconditional fact."""
    assert rules("If the age is at most 12, the result is 'child'.") == [([["age", "<=", 12]], "returns:'child'")]
    assert rules("The result is 'child' if the age is at most 12.") == [([["age", "<=", 12]], "returns:'child'")]
    assert rules("If the age is at most 12 the result is 'child'.") == [([["age", "<=", 12]], "returns:'child'")]
    assert rules("At or below 12, the result is 'child'.") == [([["age", "<=", 12]], "returns:'child'")]


def test_a_consequent_with_no_readable_condition_is_refused_and_commits_nothing():
    assert refusal("The result is 'child'.") == [("The result is 'child'", "consequent_unattached")]
    assert refusal("If the age is at most 12.") == [("If the age is at most 12", "antecedent_unattached")]
    assert refusal("If nothing is left, the title is refused with ValueError.", {"title": "str"}) == [("nothing is left", "quantifier")]
    assert refusal("It returns False.", {"text": "str"}) == [("It returns False", "consequent_unattached")]


def test_a_refused_sentence_refuses_the_whole_brief():
    status, refused = brief.read(prose_of("age_band") + " Ages above 150 may be refused.", AGE)
    assert status == "refused" and refused == [{"span": "Ages above 150 may be refused", "why": "modal"}]
    assert brief.reading(prose_of("age_band") + " Ages above 150 may be refused.", AGE)["premises"] is None


# ── Lexicon classes ──────────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("phrase", "op"),
    [("below 13", "<"), ("under 13", "<"), ("less than 13", "<"), ("younger than 13", "<"), ("up to but not including 13", "<"),
     ("at most 13", "<="), ("at or below 13", "<="), ("no more than 13", "<="), ("up to 13", "<="),
     ("above 13", ">"), ("over 13", ">"), ("more than 13", ">"), ("greater than 13", ">"), ("older than 13", ">"),
     ("at least 13", ">="), ("at or above 13", ">="), ("no less than 13", ">="),
     ("exactly 13", "=="), ("other than 13", "!="), ("not equal to 13", "!=")],
)
def test_comparator_gives_its_operator_with_the_stated_inclusivity(phrase, op):
    assert rules(f"If the age is {phrase}, the result is 'x'.") == [([["age", op, 13]], "returns:'x'")]


@pytest.mark.parametrize(("phrase", "op"), [("65 or older", ">="), ("65 or more", ">="), ("65 or above", ">="), ("65 or younger", "<="), ("65 or less", "<="), ("65 or below", "<=")])
def test_postfix_bound_is_inclusive(phrase, op):
    assert rules(f"{phrase} is 'x'.") == [([["age", op, 65]], "returns:'x'")]


def test_a_postfix_form_followed_by_a_constant_is_or_and_a_comparator():
    assert rules("If age is under 0 or over 150, it is refused with ValueError.") == [([["age", "<", 0]], "raises:ValueError"), ([["age", ">", 150]], "raises:ValueError")]


def test_range_link_through_is_inclusive_and_the_others_refuse_unless_inclusivity_is_stated():
    assert rules("0 through 12 is 'child'.") == [([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'")]
    assert refusal("0 to 12 is 'child'.") == [("0 to 12", "range_unspecified")]
    assert refusal("0-12 is 'child'.") == [("0-12", "range_unspecified")]
    assert refusal("If age is between 0 and 12, the result is 'child'.") == [("age is between 0 and 12", "range_unspecified")]
    assert refusal("0 to 12 exclusive is 'child'.") == [("0 to 12 exclusive", "range_unspecified")]
    assert refusal("'0' through '9' is 'digit'.", {"ch": "str"}) == [("'0' through '9'", "range_not_numeric")]
    assert refusal("12 through 0 is 'child'.") == [("12 through 0", "empty_range")]


def test_inclusivity_completes_a_range_link_that_does_not_state_its_own():
    assert rules("0 to 12 inclusive is 'child'.") == [([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'")]
    assert rules("If age is between 0 and 12 inclusive, the result is 'child'.") == [([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'")]
    assert rules("From 0 through 12 the result is 'child'.") == [([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'")]


@pytest.mark.parametrize(("word", "op"), [("negative", "<"), ("positive", ">"), ("nonnegative", ">="), ("non-negative", ">="), ("non-positive", "<="), ("zero", "=="), ("nonzero", "!=")])
def test_sign_is_a_comparison_with_zero(word, op):
    assert rules(f"A {word} age is refused with ValueError.") == [([["age", op, 0]], "raises:ValueError")]
    assert rules(f"If the age is {word}, the result is 'x'.") == [([["age", op, 0]], "returns:'x'")]


def test_quantifiers_every_adds_nothing_complement_is_exact_and_none_or_some_refuse():
    assert rules("Any age over 150 is refused with ValueError.") == [([["age", ">", 150]], "raises:ValueError")]
    assert rules("0 through 12 is 'child', and anything else is 'other'.") == [
        ([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'"),
        ([["age", "<=", -1]], "returns:'other'"),
        ([["age", ">=", 13]], "returns:'other'"),
    ]
    assert refusal("No age is refused with ValueError.") == [("No age", "quantifier")]
    assert refusal("Some age is refused with ValueError.") == [("Some age", "quantifier")]


@pytest.mark.parametrize(
    ("sentence", "then"),
    [("If age is 5, the result is 'five'.", "returns:'five'"), ("If age is 5, it returns 5.", "returns:5"), ("If age is 5, return True.", "returns:True"),
     ("If age is 5, it is None.", "returns:None"), ("If age is 5, the result is zero.", "returns:0"), ("If age is 5, the result is -1.5.", "returns:-1.5"),
     ("If age is 5, raise ValueError.", "raises:ValueError"), ("If age is 5, it raises a KeyError.", "raises:KeyError"),
     ("If age is 5, it is refused with ValueError.", "raises:ValueError"), ("If age is 5, the age is rejected with TypeError.", "raises:TypeError"),
     ("Age 5 is refused with ValueError.", "raises:ValueError"), ("5 is \"five\".", "returns:'five'")],
)
def test_outcome_forms(sentence, then):
    assert rules(sentence) == [([["age", "==", 5]], then)]


def test_outcomes_outside_the_register_refuse():
    assert refusal("If age is 5, the result is the sum.") == [("the sum", "outcome_not_literal")]
    assert refusal("If age is 5, it is refused.") == [("it is refused", "exception_unnamed")]
    assert refusal("If age is 5, it is refused with an error.") == [("an error", "exception_unnamed")]
    assert refusal("5 is not 'five'.") == [("not 'five'", "negated_outcome")]


def test_connectives():
    assert rules("If age is at least 13 and at most 19, the result is 'teen'.") == [([["age", ">=", 13], ["age", "<=", 19]], "returns:'teen'")]
    assert rules("When age is 0 or 1, the result is 'small'.") == [([["age", "==", 0]], "returns:'small'"), ([["age", "==", 1]], "returns:'small'")]
    assert rules("If age is not negative, the result is 'ok'.") == [([["age", ">=", 0]], "returns:'ok'")]
    assert refusal("If age is 0 or 1 and 2, the result is 'x'.") == [("age is 0 or 1 and 2", "and_or_mixed")]
    assert refusal("Unless age is 0, the result is 'x'.") == [("Unless age is 0", "connective")]
    assert refusal("If age is 5, the result is 10 but only when age is 6.") == [("but only when age is 6", "connective")]


def test_lexicon_entries_have_the_frozen_shape_and_no_form_is_listed_twice():
    classes = {"COMPARATOR", "POSTFIX_BOUND", "RANGE_LINK", "INCLUSIVITY", "SIGN", "QUANTIFIER", "OUTCOME", "CONNECTIVE"}
    forms = []
    for entry in brief.LEXICON:
        assert set(entry) == {"forms", "class", "denotes"} and entry["class"] in classes and isinstance(entry["denotes"], dict)
        assert entry["forms"] and all(isinstance(form, list) and form and all(isinstance(w, str) and w for w in form) for form in entry["forms"])
        forms += [tuple(form) for form in entry["forms"]]
    assert len(forms) == len(set(forms))
    assert {entry["class"] for entry in brief.LEXICON} == classes


# ── The tokenizer ────────────────────────────────────────────────────────────────────────────────────────────────


def test_tokens_keep_numerals_negatives_literals_exceptions_and_inputs_with_exact_offsets():
    prose = "If ch is 'X' and last is True, the result's value is -12 or 0.5; raise ValueError."
    toks = brief._tokens(prose, {"ch": "str", "last": "bool"})
    assert all(prose[t.start : t.end] == t.text for t in toks)
    got = [(t.kind, t.value) for t in toks if t.kind in ("num", "str", "lit", "exc", "param")]
    assert got == [("param", "ch"), ("str", "X"), ("param", "last"), ("lit", True), ("num", -12), ("num", 0.5), ("exc", "ValueError")]
    assert ("punct", "", "'") in kinds(prose, {"ch": "str", "last": "bool"})  # a possessive never opens a quoted literal


def test_multiword_operators_are_merged_by_longest_match():
    assert [k for k in kinds("up to but not including 5 or older at most") if k[0] == "op"] == [("op", "COMPARATOR", "up to but not including"), ("op", "POSTFIX_BOUND", "or older"), ("op", "COMPARATOR", "at most")]
    assert ("word", "", "ISBN-10") in kinds("an ISBN-10 digit")
    assert ("op", "RANGE_LINK", "-") in kinds("0-9")


# ── Segmentation ─────────────────────────────────────────────────────────────────────────────────────────────────


def test_segmentation_by_commas_semicolons_and_and_and_copula_lists():
    expected = [([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'"), ([["age", ">=", 13], ["age", "<=", 19]], "returns:'teen'")]
    for joined in ("0 through 12 is 'child', 13 through 19 is 'teen'.", "0 through 12 is 'child'; 13 through 19 is 'teen'.", "0 through 12 is 'child' and 13 through 19 is 'teen'.", "0 through 12 is 'child', and 13 through 19 is 'teen'.", "0 through 12 is 'child'. 13 through 19 is 'teen'."):
        assert rules(joined) == expected, joined


def test_a_subject_list_closed_by_or_is_one_rule_per_item_and_an_and_list_refuses():
    assert rules("0, 1, or 2 is 'small'.") == [([["age", "==", v]], "returns:'small'") for v in (0, 1, 2)]
    assert refusal("13 and 14 are 'teen'.") == [("13 and 14", "empty_condition")]


def test_otherwise_is_the_exact_complement_of_the_rules_before_it():
    assert rules("If the age is at most 12, the result is 'child'. Otherwise, the result is 'adult'.") == [([["age", "<=", 12]], "returns:'child'"), ([["age", ">=", 13]], "returns:'adult'")]
    two = {"ch": "str", "last": "bool"}
    assert rules("If ch is 'X' and last is True, the result is 10. Otherwise, it is refused with ValueError.", two) == [
        ([["ch", "==", "X"], ["last", "==", True]], "returns:10"),
        ([["ch", "!=", "X"]], "raises:ValueError"),
        ([["last", "==", False]], "raises:ValueError"),
    ]


def test_an_otherwise_is_decided_at_every_value_exactly_once():
    prose = "A negative age is refused with ValueError, 0 through 12 is 'child', 65 or older is 'senior', otherwise the result is 'adult'."
    status, premises = brief.read(prose, AGE)
    assert status == "read"
    ops = {"<": int.__lt__, "<=": int.__le__, ">": int.__gt__, ">=": int.__ge__, "==": int.__eq__, "!=": int.__ne__}
    for age in range(-3, 80):
        fired = [r["then"] for r in premises["rules"] if all(ops[op](age, c) for _, op, c in r["when"])]
        assert len(fired) == 1, (age, fired)


def test_a_statement_after_a_complement_refuses_since_the_complement_already_covered_it():
    later = ("65 or older is 'senior'", "after_complement")
    assert refusal("0 through 12 is 'child', anything else is 'adult', and 65 or older is 'senior'.") == [later]
    assert refusal("0 through 12 is 'child'. Anything else is 'adult'. 65 or older is 'senior'.") == [later]
    assert refusal("If age is 0, the result is 0. Otherwise, the result is 1. Otherwise, the result is 2.") == [("Otherwise, the result is 2", "complement_scope")]
    assert refusal("If age is 0, the result is 0, otherwise the result is 1, otherwise the result is 2.") == [("otherwise the result is 2", "complement_empty")]


def test_an_otherwise_whose_scope_is_ambiguous_unread_or_absent_refuses():
    assert refusal("Otherwise, the result is 'adult'.") == [("Otherwise, the result is 'adult'", "complement_scope")]
    two_back = "A negative age is refused with ValueError. 0 through 12 is 'child'. Otherwise, the result is 'adult'."
    assert refusal(two_back) == [("Otherwise, the result is 'adult'", "complement_scope")]
    assert ("Anything else", "complement_of_unread") in refusal("0 to 12 is 'child'. Anything else is 'adult'.")


# ── Refusals ─────────────────────────────────────────────────────────────────────────────────────────────────────


def test_a_comparison_between_two_inputs_is_refused_naming_its_span():
    assert refusal("At or below the allowance the result is zero.", {"used": "int", "included": "int"}) == [("At or below the allowance", "operand_not_constant")]
    assert refusal("If used is above included, the result is 1.", {"used": "int", "included": "int"}) == [("used is above included", "operand_not_constant")]


@pytest.mark.parametrize(
    ("prose", "inputs", "expected"),
    [("0 through 12 is 'child'.", {"age": "int", "used": "int"}, [("0 through 12", "subject_ambiguous")]),
     ("0 through 12 is 'child'.", {"name": "str"}, [("0 through 12", "subject_type")]),
     ("If name is 5, the result is 1.", {"name": "str"}, [("name is 5", "constant_type")]),
     ("If name is above 'a', the result is 1.", {"name": "str"}, [("name is above 'a'", "constant_type")]),
     ("If ranges is 5, the result is 1.", {"ranges": "list"}, [("ranges is 5", "input_not_scalar")]),
     ("If age is 12.5, the result is 1.", AGE, [("age is 12.5", "empty_condition")]),
     ("If age is not 0 through 12, the result is 1.", AGE, [("age is not 0 through 12", "negated_range")]),
     ("A pair with start greater than end is refused with ValueError.", {"ranges": "list"}, [("A pair with start greater than end", "subject_unread")]),
     ("If age is 5 (in years), the result is 1.", AGE, [("(in years)", "parenthetical")]),
     ("Is the age 5?", AGE, [("Is the age 5", "question")]),
     ("Ages must be ints.", AGE, [("Ages must be ints", "modal")]),
     ("Both inputs are nonnegative integers.", {"used": "int", "included": "int"}, [("Both inputs are nonnegative integers", "domain")]),
     ("Ages are strings.", AGE, [("Ages are strings", "type_mismatch")]),
     ("Both inputs are integers.", AGE, [("Both inputs are integers", "subject_count")]),
     ("Classify ages under 13: 0 is 'zero'.", AGE, [("Classify ages under 13", "heading_bears")]),
     ("Classify an age:", AGE, [("Classify an age", "heading_without_list")]),
     ("Classify an age.", AGE, [("Classify an age", "no_outcome")]),
     ("0 through 12 years is 'child'.", AGE, [("years", "unread")]),
     ("Ages are ints.", AGE, [("Ages are ints.", "no_rule")])],
)
def test_refusal_codes(prose, inputs, expected):
    assert refusal(prose, inputs) == expected


def test_the_coverage_gate_refuses_any_inserted_word_in_the_read_part_of_the_brief():
    """Every token must be read, set aside, or in a refused statement: one unknown word anywhere after the heading
    refuses the brief, so no grammar path can skip a word silently."""
    prose = prose_of("age_band")
    toks = brief._tokens(prose, AGE)
    colon = next(t.end for t in toks if t.text == ":")
    for tok in toks:
        if tok.start < colon:
            continue
        for at in (tok.start, tok.end):
            changed = prose[:at] + " zork " + prose[at:]
            assert brief.read(changed, AGE)[0] == "refused", changed


def test_malformed_inputs_are_the_callers_fault():
    for inputs in ({}, {"age": "Optional[int]"}, {"1age": "int"}, {"age": {"enum": []}}, []):
        with pytest.raises(ValueError):
            brief.read("0 through 12 is 'child'.", inputs)


def test_enumerated_inputs_read_only_their_members():
    colour = {"colour": {"enum": ["red", "green"]}}
    assert rules("'red' is 1.", colour) == [([["colour", "==", "red"]], "returns:1")]
    assert refusal("'blue' is 1.", colour) == [("'blue'", "constant_type")]


# ── The eight example briefs ─────────────────────────────────────────────────────────────────────────────────────


def test_the_example_signatures_match_the_inputs_used_here():
    assert [name for name, _ in briefs()] == list(EXAMPLE_INPUTS)
    for node in example_functions():
        if "ast_template" in node:  # an archetype entry carries its parameters elsewhere
            assert [a["arg"] for a in node["ast_template"]["signature"]["args"]["args"]] == list(EXAMPLE_INPUTS[node["function"]])


def test_on_the_eight_examples_only_the_age_bands_read_and_every_reading_is_sound():
    outcomes = {}
    for name, prose in briefs():
        account = brief.reading(prose, EXAMPLE_INPUTS[name])
        assert brief.reading(prose, EXAMPLE_INPUTS[name]) == account  # deterministic
        assert all(r["span"] and r["span"] in prose for r in account["refused"] + account["non_bearing"])
        if account["outcome"] == "read":
            assert contract._premises_ok(account["premises"], set())
            assert all(rule["when"] for rule in account["premises"]["rules"])
        outcomes[name] = account["outcome"]
    assert outcomes == {name: "read" if name == "age_band" else "refused" for name in EXAMPLE_INPUTS}


def test_the_billing_brief_refuses_the_allowance_comparison_and_the_domain():
    assert refusal(prose_of("excess_units"), EXAMPLE_INPUTS["excess_units"]) == [
        ("the number of used units above the included allowance", "outcome_not_literal"),
        ("At or below the allowance", "operand_not_constant"),
        ("Both inputs are nonnegative integers", "domain"),
    ]


def test_the_isbn_and_slug_briefs_refuse_where_their_conditions_are_not_on_the_inputs():
    assert refusal(prose_of("isbn_digit"), EXAMPLE_INPUTS["isbn_digit"]) == [("'0' through '9'", "range_not_numeric"), ("(uppercase only)", "parenthetical"), ("Any other character", "subject_unread")]
    assert ("nothing is left", "quantifier") in refusal(prose_of("slugify"), EXAMPLE_INPUTS["slugify"])
    assert ("It returns False", "consequent_unattached") in refusal(prose_of("is_valid_isbn10"), EXAMPLE_INPUTS["is_valid_isbn10"])


# ── GSE's probe: the twelve sentences GSE misread, and four it read correctly ─────────────────────────────────────
# Recorded by probe-gse (2026-11-12) against GSE 0539a02. Each is pinned to the reader's intended reading or to a named
# refusal; none may yield an outcome without a condition, which was GSE's worst failure (it committed consequents of
# conditionals as unconditional facts in sentences 3, 7, 8, 9 and 11).

BILL = {"used": "int", "included": "int"}
INCOME = {"income": "int", "allowance": "int"}
GSE_MISREAD = [
    ("0 through 12 is 'child', 13 through 19 is 'teen', 20 through 64 is 'adult', and 65 or older is 'senior'.", AGE,
     ("read", [([["age", ">=", 0], ["age", "<=", 12]], "returns:'child'"), ([["age", ">=", 13], ["age", "<=", 19]], "returns:'teen'"),
               ([["age", ">=", 20], ["age", "<=", 64]], "returns:'adult'"), ([["age", ">=", 65]], "returns:'senior'")])),
    ("A negative age is refused with ValueError.", AGE, ("read", [([["age", "<", 0]], "raises:ValueError")])),
    ("At or below the allowance the result is zero.", BILL, ("refused", [("At or below the allowance", "operand_not_constant")])),
    ("Each side is stripped of surrounding spaces.", {"line": "str"}, ("refused", [("Each side is stripped of surrounding spaces", "no_outcome")])),
    ("Ranges that overlap, or that meet end-to-start, are merged into one.", {"ranges": "list"}, ("refused", [("Ranges that overlap, or that meet end-to-start, are merged into one", "no_outcome")])),
    ("If the age is less than 0, the function raises ValueError.", AGE, ("read", [([["age", "<", 0]], "raises:ValueError")])),
    ("If the age is greater than 64, the result is 'senior'.", AGE, ("read", [([["age", ">", 64]], "returns:'senior'")])),
    ("If the age is at most 12, the result is 'child'.", AGE, ("read", [([["age", "<=", 12]], "returns:'child'")])),
    ("If the income is not greater than the allowance, the result is 0.", INCOME, ("refused", [("the income is not greater than the allowance", "operand_not_constant")])),
    ("The age is at least 13.", AGE, ("refused", [("The age is at least 13", "no_outcome")])),
    ("The result is zero when the income is below the allowance.", INCOME, ("refused", [("the income is below the allowance", "operand_not_constant")])),
    ("Only positive ages are accepted.", AGE, ("refused", [("Only positive ages are accepted", "connective")])),
]
GSE_READ = [
    ("If the age is negative, the function raises ValueError.", AGE, ("read", [([["age", "<", 0]], "raises:ValueError")])),
    ("The result is not negative.", AGE, ("refused", [("not negative", "negated_outcome")])),
    ("The function strips the spaces from each side.", {"line": "str"}, ("refused", [("The function strips the spaces from each side", "no_outcome")])),
    ("The function refuses a negative age.", AGE, ("refused", [("The function refuses a negative age", "no_outcome")])),
]


@pytest.mark.parametrize(("sentence", "inputs", "expected"), GSE_MISREAD + GSE_READ, ids=[f"gse{i}" for i in range(1, 17)])
def test_gse_probe_sentences_read_as_intended_or_refuse_by_name(sentence, inputs, expected):
    kind, want = expected
    assert (rules(sentence, inputs) if kind == "read" else refusal(sentence, inputs)) == want


def test_an_outcome_beyond_float_range_is_refused_not_crashed_on():
    """A decimal outcome too large for a float renders as ``inf``, which is no Python literal: the reader refuses it
    as ``outcome_not_literal``, naming the span, rather than raising. The platform's reader does the same (parity)."""
    big = "9" * 400 + ".5"
    got = brief.reading(f"0 through 12 is {big}.", {"age": "int"})
    assert got["outcome"] == "refused" and got["refused"] == [{"span": big, "why": "outcome_not_literal"}]
