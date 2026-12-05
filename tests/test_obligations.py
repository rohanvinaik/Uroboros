"""Tests for uroboros/obligations.py: signs, statuses, authority and the weakest status (docs/INTENT_LANGUAGE.md)."""

from typing import Any

import pytest

from uroboros import codes, obligations, separators
from uroboros.evaluate import UNLISTED
from uroboros.histories import Call, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance, is_precondition, weakest
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role, Term

SCOPE = Scope(Unit("method", ("store", "DocStore", "restore")))


def _ob(**over):
    fields: dict[str, Any] = dict(id="o1", sign="required", body=Lit(True), scope=SCOPE, status="known",
                  provenance=Provenance("brief", (0, 10)))
    fields.update(over)
    return Obligation(**fields)


def test_default_applicability_is_true():
    assert _ob().applicability == Lit(True)


def test_rejects_unknown_sign_status_and_authority():
    with pytest.raises(ValueError):
        _ob(sign="maybe")
    with pytest.raises(ValueError):
        _ob(status="guessed")
    with pytest.raises(ValueError):
        _ob(provenance=Provenance("model", None))


def test_interpolated_needs_the_person_or_operator():
    with pytest.raises(ValueError):
        _ob(status="interpolated", provenance=Provenance("brief", None))
    _ob(status="interpolated", provenance=Provenance("person", None))
    _ob(status="interpolated", provenance=Provenance("operator", None))


def test_proposed_from_brief_is_allowed_as_a_record():
    assert _ob(status="proposed").status == "proposed"


def test_weakest_orders_proposed_below_interpolated_below_known():
    assert weakest(("known", "interpolated")) == "interpolated"
    assert weakest(("known", "proposed", "interpolated")) == "proposed"
    assert weakest(("known",)) == "known"


def test_weakest_rejects_empty_and_unknown():
    with pytest.raises(ValueError):
        weakest(())
    with pytest.raises(ValueError):
        weakest(("certain",))


def test_obligation_body_can_be_any_term():
    assert _ob(body=Role("flag", "bool")).body == Role("flag", "bool")


def test_known_from_the_brief_needs_a_span_with_start_before_end():
    for bad in (None, (5, 5), (7, 3), (-1, 4)):
        with pytest.raises(ValueError):
            _ob(status="known", provenance=Provenance("brief", bad))
    _ob(status="known", provenance=Provenance("brief", (0, 1)))


def test_known_from_the_person_or_operator_needs_no_span():
    _ob(status="known", provenance=Provenance("person", None))
    _ob(status="known", provenance=Provenance("operator", None))


def test_proposed_and_interpolated_need_no_span():
    _ob(status="proposed", provenance=Provenance("brief", None))
    _ob(status="interpolated", provenance=Provenance("person", None))


# History obligations.

def _history():
    return History((Call("e1", None, "total", (Role("xs_e1", "list"),), (), "r"),), ())


def _hob(**over):
    fields: dict[str, Any] = dict(id="h1", sign="required", history=_history(), params=(("xs_e1", "list"),),
                  grounding=(("xs_e1", [1, 2]),), scope=SCOPE, status="known",
                  provenance=Provenance("brief", (0, 10)))
    fields.update(over)
    return HistoryObligation(**fields)


def test_history_obligation_holds_its_fields():
    assert _hob().grounding == (("xs_e1", [1, 2]),)


def test_history_obligation_same_validation_as_obligation():
    with pytest.raises(ValueError):
        _hob(sign="maybe")
    with pytest.raises(ValueError):
        _hob(status="guessed")
    with pytest.raises(ValueError):
        _hob(provenance=Provenance("model", None))
    with pytest.raises(ValueError):
        _hob(status="interpolated")
    with pytest.raises(ValueError):
        _hob(provenance=Provenance("brief", None))
    assert _hob(status="interpolated", provenance=Provenance("person", None)).status == "interpolated"


def test_history_obligation_grounding_names_must_match_params():
    with pytest.raises(ValueError):
        _hob(grounding=(("other", [1]),))
    with pytest.raises(ValueError):
        _hob(grounding=())


def test_precondition_names_roles_in_applicability_and_body_and_all_of_them_are_inputs():
    n = Role("n", "int")
    only_inputs = _ob(body=Op("gt", (n, Lit(1))))
    assert is_precondition(only_inputs, ["n"]) is True
    assert is_precondition(only_inputs, []) is False  # n is not a declared input
    assert is_precondition(_ob(body=Op("eq", (Role("result", "int"), n))), ["n"]) is False  # mentions the result
    assert is_precondition(_ob(body=Lit(True)), ["n"]) is False  # names no role
    assert is_precondition(_ob(body=Lit(True), applicability=Op("gt", (n, Lit(1)))), ["n"]) is True
    assert is_precondition(_ob(sign="open", body=Op("gt", (n, Lit(1)))), ["n"]) is False  # open is no constraint
    assert is_precondition(_ob(sign="permitted", body=Op("gt", (n, Lit(1)))), ["n"]) is False


def test_an_expression_reading_a_role_at_an_event_is_never_a_precondition():
    n = Role("n", "int")
    assert is_precondition(_ob(body=Op("gt", (AtEvent("n", "e1"), Lit(1)))), ["n"]) is False  # state after a call
    assert is_precondition(_ob(body=Op("gt", (n, Lit(1)))), ["n"]) is True
    assert is_precondition(_ob(body=Lit(True), applicability=Op("gt", (AtEvent("n", "e1"), Lit(1)))), ["n"]) is False


# Unit 1 of Phase 2S (docs/BUILD_SPEC.md, Phase 2S, unit 1): a premise's sign at an input, computed.

N = Role("n", "int")
RESULT = Role("result", "int")
DOMAIN = (-1, 0, 1, 2, UNLISTED)


def _probe(**env):
    return separators.Probe(unit=("f",), assignment=tuple(env.items()), kind="expression", events=())


def _signed(sign, body, applicability: Term = Lit(True)):
    return _ob(sign=sign, body=body, applicability=applicability)


def test_claim_moved_to_obligations_and_separators_delegates():
    for ob in (
        _signed("required", Op("eq", (RESULT, Lit(1)))),
        _signed("forbidden", Op("eq", (RESULT, Lit(1)))),
        _signed("permitted", Lit(False)),
    ):
        assert separators.claim(ob) == obligations.claim(ob)


@pytest.mark.parametrize(
    ("ob", "expected"),
    [
        (_signed("required", Op("eq", (RESULT, Op("add", (N, Lit(1)))))), "positive"),
        (_signed("required", Op("ge", (RESULT, Lit(0)))), "negative"),
        (_signed("required", Op("in", (RESULT, Lit((1, 2))))), "negative"),
        (_signed("forbidden", Op("eq", (RESULT, Lit(1)))), "negative"),
        (_signed("required", Op("eq", (RESULT, N)), applicability=Op("gt", (N, Lit(100)))), "silent"),
        (_signed("permitted", Op("eq", (RESULT, Lit(5)))), "silent"),
        (_signed("open", Op("gt", (RESULT, N))), "silent"),
        (_signed("required", Op("ge", (N, Lit(5)))), "negative"),
    ],
)
def test_sign_at_on_the_probe_n_equals_zero(ob, expected):
    assert obligations.sign_at(ob, _probe(n=0), DOMAIN) == expected


def test_sign_at_with_a_plain_assignment_and_no_probe():
    ob = _signed("required", Op("eq", (RESULT, Op("add", (N, Lit(1))))))
    assert obligations.sign_at(ob, None, DOMAIN, {"n": 0}) == "positive"


def test_sign_at_one_outcome_domain_is_silent():
    ob = _signed("required", Op("eq", (RESULT, Op("add", (N, Lit(1))))))
    assert obligations.sign_at(ob, _probe(n=0), (1,)) == "silent"


def test_sign_at_two_unbound_roles_is_a_value_error():
    ob = _signed("required", Op("eq", (RESULT, Role("other", "int"))))
    with pytest.raises(ValueError, match="more than one outcome role"):
        obligations.sign_at(ob, _probe(n=0), DOMAIN)


def test_sign_over_joint_outcomes():
    a, b = Role("a", "int"), Role("b", "int")
    outcomes: tuple[dict[str, object], ...] = ({"a": 0, "b": 0}, {"a": 0, "b": 1}, {"a": 1, "b": 0}, {"a": 1, "b": 1})
    assert obligations.sign_over(Op("eq", (a, b)), {}, outcomes) == "negative"
    assert obligations.sign_over(Op("and", (Op("eq", (a, Lit(0))), Op("eq", (b, Lit(1))))), {}, outcomes) == "positive"
    assert obligations.sign_over(Op("ge", (a, Lit(0))), {}, outcomes) == "silent"
    assert obligations.sign_over(Op("eq", (a, b)), {}, ()) == "silent"


def test_sign_codes_are_the_three_of_the_table():
    assert codes.codes_of("sign") == ("positive", "negative", "silent")
