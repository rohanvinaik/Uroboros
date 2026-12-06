"""Tests for uroboros/gse_code_emit.py (docs/BUILD_SPEC.md, 2C unit 14, L6 of the deterministic reader): committed claims become proposed
obligations of the intent language, each with the clause it came from. A reading is never partial. Every row of the unit's table is a
test, on `age: int` and `-> str`."""

from uroboros import terms, values
from uroboros.gse_code_claims import Claim
from uroboros.gse_code_emit import Emitted, Origin, emit
from uroboros.gse_code_tokens import Frame
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit

FRAME = Frame(("m", "age_group"), "function", (("age", "int"), ("result", "str")), ("age",), ("age_group",), "result")
TEXT = "If age is under 13, the result is 'child'. If age is negative, the function raises ValueError."
AGE = terms.Role("age", "int")
RESULT = terms.Role("result", "str")
SPAN = (0, len(TEXT))


def _lt(bound: int) -> terms.Op:
    return terms.Op("lt", (AGE, terms.Lit(bound)))


def _is(value: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(value)))


def _raises(name: str) -> terms.Op:
    return terms.Op("eq", (RESULT, terms.Lit(values.Raised(name))))


def _rule(start: int, end: int, outcome: terms.Term, condition: terms.Term = terms.Lit(True), sign: str = "required") -> Claim:
    return Claim(condition, outcome, "rule", (start, end), "", sign)


def _obligation(oid: str, body: terms.Term, applicability: terms.Term, sign: str = "required") -> Obligation:
    return Obligation(oid, sign, body, Scope(Unit("function", ("m", "age_group"))), "proposed", Provenance("brief", SPAN), applicability)


FIRST_END = TEXT.index("'child'.") + len("'child'.")
SECOND_START = FIRST_END + 1


def test_one_rule_gives_one_required_proposed_obligation_with_its_clause_as_origin():
    claim = _rule(0, FIRST_END, _is("child"), _lt(13))
    emitted = emit((claim,), TEXT, FRAME, span=SPAN, id_prefix="s1")
    assert emitted.obligations == (_obligation("s1.1", _is("child"), _lt(13)),)
    assert emitted.origins == (Origin("s1.1", 0, FIRST_END, TEXT[:FIRST_END]),)
    assert emitted.refused == ()
    assert emitted.non_bearing == ()


def test_a_rule_whose_outcome_is_a_raise_gives_the_raise_as_its_body_and_its_condition_as_applicability():
    start = TEXT.index("If age is negative")
    claim = _rule(start, len(TEXT), _raises("ValueError"), _lt(0))
    emitted = emit((claim,), TEXT, FRAME, span=SPAN, id_prefix="s1")
    assert emitted.obligations == (_obligation("s1.1", _raises("ValueError"), _lt(0)),)
    assert emitted.origins[0].text == TEXT[start:]


def test_two_rules_give_ids_s1_1_and_s1_2_in_claim_order():
    claims = (_rule(0, FIRST_END, _is("child"), _lt(13)), _rule(SECOND_START, len(TEXT), _raises("ValueError"), _lt(0)))
    emitted = emit(claims, TEXT, FRAME, span=SPAN, id_prefix="s1")
    assert [ob.id for ob in emitted.obligations] == ["s1.1", "s1.2"]
    assert [o.obligation_id for o in emitted.origins] == ["s1.1", "s1.2"]


def test_number_from_starts_the_ids_at_that_number():
    claims = (_rule(0, FIRST_END, _is("child"), _lt(13)),)
    emitted = emit(claims, TEXT, FRAME, span=SPAN, id_prefix="s1", number_from=3)
    assert [ob.id for ob in emitted.obligations] == ["s1.3"]


def test_a_forbidden_rule_keeps_its_sign():
    start = TEXT.index("If age is negative")
    claim = _rule(start, len(TEXT), _raises("ValueError"), _lt(0), sign="forbidden")
    (ob,) = emit((claim,), TEXT, FRAME, span=SPAN, id_prefix="s1").obligations
    assert ob.sign == "forbidden"


def test_one_unresolved_claim_among_rules_gives_no_obligations_and_one_refused_entry():
    unresolved = Claim(None, None, "unresolved", (SECOND_START, len(TEXT)), "consequent_unattached")
    claims = (_rule(0, FIRST_END, _is("child"), _lt(13)), unresolved)
    emitted = emit(claims, TEXT, FRAME, span=SPAN, id_prefix="s1")
    assert emitted.obligations == ()
    assert emitted.origins == ()
    assert emitted.refused == ((SECOND_START, len(TEXT), "consequent_unattached"),)


def test_only_non_bearing_claims_give_no_obligations_and_one_non_bearing_entry():
    claim = Claim(None, None, "non_bearing", (0, FIRST_END), "heading")
    emitted = emit((claim,), TEXT, FRAME, span=SPAN, id_prefix="s1")
    assert emitted == Emitted((), (), (), ((0, FIRST_END, "heading"),))


def test_every_refused_span_is_an_exact_substring_of_the_text():
    second = TEXT.index("If age is negative")
    claims = (
        Claim(None, None, "unresolved", (0, 2), "unparsed"),
        Claim(None, None, "unresolved", (second, len(TEXT)), "unread_token"),
    )
    emitted = emit(claims, TEXT, FRAME, span=SPAN, id_prefix="s1")
    assert [TEXT[s:e] for s, e, _ in emitted.refused] == ["If", "If age is negative, the function raises ValueError."]
    assert [why for _s, _e, why in emitted.refused] == ["unparsed", "unread_token"]
