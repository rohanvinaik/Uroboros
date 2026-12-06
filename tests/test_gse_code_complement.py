"""Tests for uroboros/gse_code_complement.py (docs/BUILD_SPEC.md, 2C unit 13): "otherwise" means what the earlier rules of its own
sentence leave. Every row of the unit's table is a test, on the fixture lexicon and `age: int`."""

from gse_code_fixtures import fixture_lexicon
from uroboros import terms
from uroboros.gse_code_claims import Claim, claims
from uroboros.gse_code_complement import resolve
from uroboros.gse_code_parse import Atom, Op
from uroboros.gse_code_sentence import Clause, Linked, parse_sentence
from uroboros.gse_code_tokens import Frame, tokenize

FRAME = Frame(("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group",), "result")
FRAME_TWO = Frame(
    ("m", "f"), "function", (("age", "int"), ("limit", "int"), ("result", "str")), ("age", "limit"), ("f",), "result",
)
AGE = terms.Role("age", "int")
RESULT = terms.Role("result", "str")


def _lt(bound: int) -> terms.Op:
    return terms.Op("lt", (AGE, terms.Lit(bound)))


def _gt(bound: int) -> terms.Op:
    return terms.Op("gt", (AGE, terms.Lit(bound)))


def _is(value: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(value)))


def _not(*conditions: terms.Term) -> terms.Op:
    body = conditions[0] if len(conditions) == 1 else terms.Op("or", conditions)
    return terms.Op("not", (body,))


def _sentences(tokens: tuple) -> list[tuple]:
    groups: list[list] = [[]]
    for token in tokens:
        groups[-1].append(token)
        if token.kind == "PUNCT" and token.text == ".":
            groups.append([])
    return [tuple(g) for g in groups if g]


def _trees(text: str, frame: Frame = FRAME) -> tuple[tuple, tuple]:
    tokens = tokenize(text, frame)
    return tokens, tuple(parse_sentence(group, fixture_lexicon(), frame) for group in _sentences(tokens))


def _resolved(text: str, frame: Frame = FRAME) -> tuple[Claim, ...]:
    tokens, trees = _trees(text, frame)
    return resolve(claims(trees, tokens, frame), trees, frame)


def _unresolved(claim: Claim, why: str) -> None:
    assert claim.commitment == "unresolved"
    assert claim.why == why


# ---- the table of the spec ----

def test_otherwise_after_one_rule_is_the_not_of_its_condition():
    first, second = _resolved("If age is under 13, the result is 'child'; otherwise, the result is 'adult'.")
    assert second.commitment == "rule"
    assert second.condition == _not(_lt(13))
    assert second.outcome == _is("adult")
    assert second.sign == "required"
    assert first.commitment == "rule"


def test_otherwise_after_two_rules_is_the_not_of_the_or_of_their_conditions():
    *_, last = _resolved(
        "If age is under 13, the result is 'c'; if age is over 64, the result is 'o'; otherwise, the result is 'a'.",
    )
    assert last.commitment == "rule"
    assert last.condition == _not(_lt(13), _gt(64))
    assert last.outcome == _is("a")


def test_an_otherwise_alone_is_complement_scope():
    (claim,) = _resolved("Otherwise, the result is 'adult'.")
    _unresolved(claim, "complement_scope")


def test_an_otherwise_in_a_second_sentence_is_complement_scope_and_the_first_is_untouched():
    first, second = _resolved("If age is under 13, the result is 'c'. Otherwise, the result is 'a'.")
    assert first.commitment == "rule" and first.condition == _lt(13)
    _unresolved(second, "complement_scope")


def test_a_refused_statement_before_otherwise_in_its_sentence_is_complement_of_unread():
    """The refusal comes from the operators, past the parser: a comparison whose sign set is none of the six named sets."""
    text = "If age is odd, the result is 'x'; otherwise, the result is 'y'."
    tokens = tokenize(text, FRAME)
    age, odd, x, y = (Atom(tokens[1], None), Atom(tokens[3], None), Atom(tokens[8], None), Atom(tokens[14], None))
    condition = Op("COMPARE", (age, odd), 1, (3, 13), frozenset({-1, 0, 1}))
    first = Linked("IMPLIES", (
        Clause("condition", (condition,), (3, 13)), Clause("consequent", (Op("RETURN", (x,), 1, (15, 32), None),), (15, 32)),
    ), (0, 32))
    otherwise = Linked("OTHERWISE", (Clause("otherwise", (Op("RETURN", (y,), 1, (47, 62), None),), (34, 62)),), (34, 62))
    tree = Linked("AND", (first, otherwise), (0, 63))
    found = claims((tree,), tokens, FRAME)
    assert found[0].why == "unparsed"
    resolved = resolve(found, (tree,), FRAME)
    assert len(resolved) == 2
    _unresolved(resolved[0], "unparsed")
    _unresolved(resolved[1], "complement_of_unread")


def test_earlier_conditions_that_cover_every_int_are_complement_empty():
    *_, last = _resolved(
        "If age is under 13, the result is 'c'; if age is at least 13, the result is 'a'; otherwise, the result is 'x'.",
    )
    _unresolved(last, "complement_empty")


def test_a_statement_after_otherwise_in_the_sentence_is_after_complement():
    found = _resolved("If age is under 13, the result is 'c'; otherwise, the result is 'a'; if age is over 64, the result is 'o'.")
    first, otherwise, last = found
    assert first.commitment == "rule" and last.commitment == "rule"      # the statement after is itself read
    _unresolved(otherwise, "after_complement")                              # the otherwise before it is what is refused
    assert otherwise.outcome == _is("a")


# ---- what else the layer does and does not touch ----

def test_a_claim_that_is_not_an_otherwise_is_returned_as_it_was():
    text = "If age is under 13, the result is 'c'; if age is over 64, the result is 'o'."
    tokens, trees = _trees(text)
    before = claims(trees, tokens, FRAME)
    assert resolve(before, trees, FRAME) == before


def test_no_claims_is_no_claims():
    assert resolve((), (), FRAME) == ()


def test_a_heading_is_not_a_rule_before_the_otherwise():
    found = _resolved("Pricing rules: otherwise, the result is 'a'.")
    assert [c.commitment for c in found] == ["non_bearing", "unresolved"]
    assert found[1].why == "complement_scope"


def test_the_complement_of_a_forbidden_rule_is_taken_over_its_condition_too():
    *_, last = _resolved("If age is negative, the function never raises ValueError; otherwise, the result is 'a'.")
    assert last.commitment == "rule"
    assert last.condition == _not(_lt(0))


def test_a_prohibition_without_a_condition_covers_every_input_so_its_complement_is_empty():
    *_, last = _resolved("The function never raises ValueError; otherwise, the result is 'a'.")
    _unresolved(last, "complement_empty")


def test_a_complement_over_two_roles_is_not_decided_empty():
    text = "If age is under limit, the result is 'c'; otherwise, the result is 'a'."
    tokens, trees = _trees(text, FRAME_TWO)
    found = resolve(claims(trees, tokens, FRAME_TWO), trees, FRAME_TWO)
    assert [c.commitment for c in found] == ["rule", "rule"]


def test_the_resolved_claim_keeps_its_span_and_its_outcome():
    text = "If age is under 13, the result is 'child'; otherwise, the result is 'adult'."
    before = _trees(text)
    unresolved = claims(before[1], before[0], FRAME)[1]
    after = _resolved(text)[1]
    assert (after.span, after.outcome) == (unresolved.span, unresolved.outcome)
