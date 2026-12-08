"""Tests for uroboros/gse_code_claims.py (docs/BUILD_SPEC.md, 2C unit 12): claims, the commitment gate, the coverage gate and the names a
refusal can take. Every row of the unit's table is a test, on the fixture lexicon and `age: int`."""

import ast
import dataclasses
import pathlib

import pytest

from gse_code_fixtures import fixture_lexicon
from uroboros import terms, values
from uroboros.gse_code_claims import COMMITMENTS, WHYS, Claim, claims
from uroboros.gse_code_parse import Atom, Op
from uroboros.gse_code_sentence import Clause, Linked, parse_sentence
from uroboros.gse_code_tokens import Frame, tokenize

FRAME = Frame(("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group",), "result")
FRAME_NO_RESULT = Frame(("m", "age_group"), "function", (("age", "int"),), ("age",), ("age_group",), "")
AGE = terms.Role("age", "int")
RESULT = terms.Role("result", "str")
SOURCE_DIR = pathlib.Path(__file__).resolve().parent.parent / "uroboros"


def _lit(value: object) -> terms.Lit:
    return terms.Lit(value)


def _lt(bound: int) -> terms.Op:
    return terms.Op("lt", (AGE, _lit(bound)))


def _is(value: object) -> terms.Op:
    return terms.Op("eq", (RESULT, _lit(value)))


def _raises(name: str) -> terms.Op:
    return _is(values.Raised(name))


def _sentences(tokens: tuple) -> list[tuple]:
    """The tokens cut after each final stop: one group per sentence, as the entry will cut them."""
    groups: list[list] = [[]]
    for token in tokens:
        groups[-1].append(token)
        if token.kind == "PUNCT" and token.text == ".":
            groups.append([])
    return [tuple(g) for g in groups if g]


def _read(text: str, frame: Frame = FRAME) -> tuple[Claim, ...]:
    tokens = tokenize(text, frame)
    trees = tuple(parse_sentence(group, fixture_lexicon(), frame) for group in _sentences(tokens))
    return claims(trees, tokens, frame)


def _refusals(found: tuple[Claim, ...]) -> list[Claim]:
    """The claims that are not the coverage gate's: the refusals the layers below gave."""
    return [c for c in found if not (c.commitment == "unresolved" and c.why == "unread_token")]


def _unresolved(claim: Claim, why: str) -> None:
    assert claim.commitment == "unresolved"
    assert claim.why == why


# ---- the table of the spec ----

def test_if_under_13_the_result_is_child_is_one_rule_claim_over_the_sentence():
    text = "If age is under 13, the result is 'child'."
    (claim,) = _read(text)
    assert claim.commitment == "rule"
    assert claim.condition == _lt(13)
    assert claim.outcome == _is("child")
    assert claim.sign == "required"
    assert claim.span == (0, len(text))


def test_if_age_is_negative_the_function_raises_is_one_rule_claim_with_a_raise_outcome():
    text = "If age is negative, the function raises ValueError."
    (claim,) = _read(text)
    assert claim.commitment == "rule"
    assert claim.condition == _lt(0)
    assert claim.outcome == _raises("ValueError")
    assert claim.sign == "required"
    assert claim.span == (0, len(text))


def test_a_raise_with_no_condition_is_a_required_rule_claim_under_lit_true():
    text = "The function raises ValueError."
    (claim,) = _read(text)
    assert claim.commitment == "rule"
    assert claim.condition == _lit(True)
    assert claim.outcome == _raises("ValueError")
    assert claim.sign == "required"
    assert claim.span == (0, len(text))


def test_a_conditional_never_raises_is_a_rule_claim_of_sign_forbidden():
    (claim,) = _read("If age is negative, the function never raises ValueError.")
    assert claim.commitment == "rule"
    assert claim.sign == "forbidden"
    assert claim.condition == _lt(0)
    assert claim.outcome == _raises("ValueError")


def test_a_prohibition_stands_without_a_condition_as_a_forbidden_rule_under_true():
    text = "The function never raises ValueError."
    (claim,) = _read(text)
    assert claim.commitment == "rule"
    assert claim.sign == "forbidden"
    assert claim.condition == _lit(True)
    assert claim.outcome == _raises("ValueError")
    assert claim.span == (0, len(text))


def test_a_heading_set_aside_is_non_bearing_with_why_heading():
    (claim,) = _read("Pricing rules:")
    assert claim.commitment == "non_bearing"
    assert claim.why == "heading"
    assert claim.condition is None and claim.outcome is None


def test_a_heading_before_a_read_list_is_non_bearing_and_the_list_is_read():
    text = "Pricing rules: If age is under 13, the result is 'child'."
    heading, rule = _read(text)
    assert (heading.commitment, heading.why, heading.span) == ("non_bearing", "heading", (0, 13))
    assert rule.commitment == "rule"
    assert rule.condition == _lt(13)
    assert rule.span == (15, len(text) - 1)      # the sentence's stop is a stop between statements, not a claim's


def test_whatever_is_unread_token_over_that_word_and_the_rest_of_its_sentence_is_accounted_for():
    found = _read("Whatever the age, the result is 'x'.")
    (claim,) = found
    _unresolved(claim, "unread_token")
    assert claim.span == (0, 8)


def test_a_refused_sentence_accounts_for_its_own_tokens_only():
    text = "Whatever the age, the result is 'x'. If age is under 13, the result is 'c'."
    refused, rule = _read(text)
    _unresolved(refused, "unread_token")
    assert rule.commitment == "rule"


def test_uncovered_tokens_are_one_unread_token_claim_per_maximal_run_and_a_stop_breaks_the_run():
    text = "If age is under 13, the result is 'c'. foo bar. baz, qux. ("
    tokens = tokenize(text, FRAME)
    first = parse_sentence(_sentences(tokens)[0], fixture_lexicon(), FRAME)
    found = claims((first,), tokens, FRAME)          # the trees leave everything after the first sentence out
    assert [text[c.span[0]:c.span[1]] for c in found[1:]] == ["foo bar", "baz", "qux", "("]
    assert all(c.commitment == "unresolved" and c.why == "unread_token" for c in found[1:])


# ---- a type restatement: set aside when it agrees with the declared sort, refused when it does not ----

def test_a_type_restatement_that_agrees_with_the_declared_sort_is_non_bearing():
    text = "Age is an integer."
    (claim,) = _read(text)
    assert (claim.commitment, claim.why, claim.span) == ("non_bearing", "type_restatement", (0, len(text)))
    assert claim.condition is None and claim.outcome is None


def test_a_type_restatement_that_disagrees_is_unresolved_type_mismatch():
    text = "Age is a string."
    (claim,) = _read(text)
    _unresolved(claim, "type_mismatch")
    assert claim.span == (0, len(text))


def test_a_negated_restatement_agrees_when_the_sorts_differ():
    (agrees,) = _read("Age is not a string.")
    assert (agrees.commitment, agrees.why) == ("non_bearing", "type_restatement")
    (disagrees,) = _read("Age is not an integer.")
    _unresolved(disagrees, "type_mismatch")


def test_a_type_restatement_beside_a_rule_leaves_the_rule_read():
    restated, rule = _read("Age is an integer; if age is under 13, the result is 'child'.")
    assert restated.why == "type_restatement" and rule.commitment == "rule"


def test_a_sentence_with_every_token_accounted_for_has_no_unread_token():
    found = _read("If age is under 13, the result is 'child'; if age is over 64, the result is 'old'.")
    assert [c.commitment for c in found] == ["rule", "rule"]
    assert not any(c.why == "unread_token" for c in found)


def test_no_trees_is_no_claims():
    assert claims((), (), FRAME) == ()


# ---- claims in order, and what each tree becomes ----

def test_claims_keep_the_order_of_the_text():
    text = "If age is under 13, the result is 'c'; if age is over 64, the result is 'o'."
    first, second = _read(text)
    assert first.condition == _lt(13) and second.condition == terms.Op("gt", (AGE, _lit(64)))
    assert first.span[1] <= second.span[0]


def test_a_second_sentence_follows_the_first_in_the_order_of_the_text():
    text = "If age is under 13, the result is 'c'. If age is over 64, the result is 'o'."
    first, second = _read(text)
    assert first.outcome == _is("c") and second.outcome == _is("o")
    assert first.span == (0, 38) and second.span[0] == 39


def test_an_otherwise_is_unresolved_consequent_unattached_with_its_outcome_set():
    (claim,) = _read("Otherwise, the result is 'adult'.")
    _unresolved(claim, "consequent_unattached")
    assert claim.condition is None
    assert claim.outcome == _is("adult")


def test_an_antecedent_with_no_outcome_passes_its_refusal_through_over_its_span():
    (claim,) = _read("If age is under 13.")
    _unresolved(claim, "antecedent_unattached")


def test_two_antecedents_on_one_outcome_pass_through_as_antecedent_twice():
    (claim,) = _refusals(_read("If age is under 13 if age is over 5, the result is 'x'."))
    _unresolved(claim, "antecedent_twice")


def test_a_condition_the_operators_refuse_is_unresolved_over_the_whole_statement_with_their_name():
    """A tree built by hand: a comparison whose sign set is not one of the six named sets, which unit 11 refuses `unparsed`."""
    text = "If age is odd, the result is 'x'."
    tokens = tokenize(text, FRAME)
    age, odd, child = (Atom(tokens[1], None), Atom(tokens[3], None), Atom(tokens[8], None))
    condition = Op("COMPARE", (age, odd), 1, (3, 13), frozenset({-1, 0, 1}))
    outcome = Op("RETURN", (child,), 1, (15, 32), None)
    tree = Linked("IMPLIES", (Clause("condition", (condition,), (3, 13)), Clause("consequent", (outcome,), (15, 32))), (0, 33))
    found = claims((tree,), tokens, FRAME)
    assert len(found) == 1
    _unresolved(found[0], "unparsed")
    assert found[0].span == (0, 33)
    assert found[0].condition is None and found[0].outcome is None


def test_a_condition_the_parser_refuses_passes_its_own_name_through():
    # Since the copula reads equality (unit 9, the lead's decision Q1), "age is 13" is a comparison and the refusal narrows to "14".
    (claim,) = _refusals(_read("If age is 13 and 14, the result is 'x'."))
    _unresolved(claim, "unparsed")
    assert claim.span == (17, 19)


def test_an_outcome_on_a_callable_with_no_result_role_is_no_outcome():
    text = "If age is negative, the function raises ValueError."
    (claim,) = _refusals(_read(text, FRAME_NO_RESULT))     # unit 9 refuses the outcome; the claim keeps its name and span
    _unresolved(claim, "no_outcome")
    assert claim.span == (20, len(text) - 1)


def test_a_token_no_claim_accounted_for_makes_an_unread_token_claim_over_that_token():
    text = "If age is under 13, the result is 'child'. ("
    tokens = tokenize(text, FRAME)
    first = parse_sentence(_sentences(tokens)[0], fixture_lexicon(), FRAME)
    found = claims((first,), tokens, FRAME)           # the trees leave the last token out
    assert [c.commitment for c in found] == ["rule", "unresolved"]
    _unresolved(found[1], "unread_token")
    assert found[1].span == (43, 44)


def test_the_punctuation_between_statements_is_not_an_unread_token():
    found = _read("If age is under 13, the result is 'c'; if age is over 64, the result is 'o'.")
    assert [c.why for c in found] == ["", ""]


# ---- the interface ----

def test_the_commitments_are_the_four_the_spec_names():
    assert COMMITMENTS == ("obligation", "rule", "non_bearing", "unresolved", "state")


def test_a_claim_is_frozen_and_its_sign_defaults_to_required():
    claim = Claim(None, None, "unresolved", (0, 1), "no_rule")
    assert claim.sign == "required"
    with pytest.raises(dataclasses.FrozenInstanceError):
        claim.sign = "forbidden"  # type: ignore[misc]


def test_the_whys_are_the_names_of_the_spec_in_its_order():
    assert WHYS == (
        "no_rule", "no_outcome", "unread_token", "unparsed", "antecedent_unattached", "consequent_unattached", "antecedent_twice",
        "range_unspecified", "empty_condition", "and_or_mixed", "type_mismatch", "subject_unread", "subject_ambiguous",
        "complement_scope", "complement_of_unread", "complement_empty", "after_complement", "frame_unbuilt", "result_misplaced",
        "arith_chain", "rounding_unread", "role_ambiguous",
    )
    assert len(set(WHYS)) == len(WHYS)


# ---- every refusal name the built layers use is a name of WHYS ----

def _strings(node: ast.AST) -> set[str]:
    """The string constants an expression can take: a constant, or either arm of a conditional expression."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.IfExp):
        return _strings(node.body) | _strings(node.orelse)
    return set()


def _claims_layer_names(node: ast.Call) -> set[str]:
    """The names the claims layer hands out: the first argument of `_refused`, and the why of a `Claim` of commitment `unresolved`."""
    name = getattr(node.func, "id", None)
    if name == "_refused" and node.args:
        return _strings(node.args[0])
    if name == "Claim" and len(node.args) >= 5 and _strings(node.args[2]) == {"unresolved"}:
        return _strings(node.args[4])
    return set()


def _refusal_names(module: str) -> set[str]:
    """The names a module hands out as a refusal: the second argument of each Unread, and each string a function of the module
    returns (the operators return a refusal name as a string)."""
    tree = ast.parse((SOURCE_DIR / f"{module}.py").read_text())
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "Unread" and len(node.args) == 2:
            found |= _strings(node.args[1])
        if module == "gse_code_claims" and isinstance(node, ast.Call):
            found |= _claims_layer_names(node)
        if isinstance(node, ast.Return) and node.value is not None and module == "gse_code_operators":
            found |= _strings(node.value)
    return found


@pytest.mark.parametrize("module", ["gse_code_parse", "gse_code_sentence", "gse_code_operators", "gse_code_claims", "gse_code_refer", "gse_code_outcome", "gse_code_arith"])
def test_every_refusal_name_a_built_layer_uses_is_in_whys(module):
    found = _refusal_names(module)
    assert found, f"no refusal name found in {module}: the collector is wrong"
    assert found <= set(WHYS), sorted(found - set(WHYS))


def test_the_collected_names_are_the_ones_the_layers_are_known_to_use():
    found = set().union(*(_refusal_names(m) for m in ("gse_code_parse", "gse_code_sentence", "gse_code_operators", "gse_code_claims", "gse_code_refer", "gse_code_outcome", "gse_code_arith")))
    assert {"unread_token", "unparsed", "empty_condition", "range_unspecified", "no_outcome", "and_or_mixed",
            "consequent_unattached", "type_mismatch", "subject_unread", "subject_ambiguous", "result_misplaced", "arith_chain", "rounding_unread"} <= found


# ---- 2R unit 5a: a precondition clause is a rule claim under Lit(True) ----

def test_a_precondition_clause_is_a_rule_claim_under_lit_true_forbidden_when_negated():
    from gse_code_fixtures import fixture_lexicon_second
    frame = Frame(("m", "pay"), "function", (("hours", "int"), ("result", "int")), ("hours",), ("pay",), "result")
    hours = terms.Role("hours", "int")
    for text, sign, body in (("Hours must be at least 0.", "required", terms.Op("ge", (hours, _lit(0)))),
                             ("Hours must not be negative.", "forbidden", terms.Op("lt", (hours, _lit(0))))):
        tokens = tokenize(text, frame)
        tree = parse_sentence(tokens, fixture_lexicon_second(), frame)
        assert isinstance(tree, Clause) and tree.kind == "precondition"
        (claim,) = claims((tree,), tokens, frame)
        assert (claim.commitment, claim.condition, claim.outcome, claim.sign) == ("rule", _lit(True), body, sign)
