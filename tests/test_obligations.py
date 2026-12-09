"""Tests for uroboros/obligations.py: signs, statuses, authority and the weakest status (docs/INTENT_LANGUAGE.md)."""

from typing import Any

import dataclasses

import pytest

from uroboros import codes, obligations, resolvers, separators, solver
from uroboros.brief import read_brief
from uroboros.operators import Generated, Rival
from uroboros.solver import Domain
from uroboros.evaluate import UNLISTED, evaluate
from uroboros.values import Raised
from uroboros.histories import Call, History
from uroboros.obligations import (
    HistoryObligation,
    Obligation,
    Provenance,
    collision_region,
    is_precondition,
    weakest,
)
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
        _hob(status="interpolated", provenance=Provenance("brief", None))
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


# Phase 2S unit 3: the collision region R = not other[result := e] (SEMANTIC_COMPUTER, the two-sign partition).
NRES = Role("result", "int")
NN = Role("n", "int")
E5 = Op("sub", (NN, Lit(5)))
NOT_TRUE = Op("not", (Lit(True),))


def _prem(pid, body, sign="required", status="known", applicability: Term = Lit(True)):
    return Obligation(id=pid, sign=sign, body=body, scope=SCOPE, status=status,
                      provenance=Provenance("brief", (0, 10)), applicability=applicability)


A1 = _prem("a1", Op("eq", (NRES, E5)))


def _region(*members, witness=None, result=NRES):
    return collision_region(tuple(members), ("n",), result, {"n": 0} if witness is None else witness)


def test_region_for_a_pin_and_one_other_premise():
    a2 = _prem("a2", Op("ge", (NRES, Lit(0))))
    c = _region(A1, a2)
    assert c is not None
    assert c.pin.id == "a1"
    assert c is not None
    assert c.x == Op("or", (NOT_TRUE, Op("ge", (E5, Lit(0)))))
    assert c.r == Op("not", (c.x,))
    assert evaluate(c.r, {"n": 0}) is True
    assert evaluate(c.r, {"n": 9}) is False


def test_no_region_without_a_pinning_premise():
    assert _region(_prem("a1", Op("ge", (NRES, Lit(0)))), _prem("a2", Op("le", (NRES, Lit(-1))))) is None


def test_no_region_when_the_pin_value_reads_the_result():
    pin = _prem("a1", Op("eq", (NRES, Op("add", (NRES, Lit(1))))))
    assert _region(pin, _prem("a2", Op("ge", (NRES, Lit(0))))) is None


def test_no_region_with_one_member():
    assert _region(A1) is None


def test_no_region_when_the_pin_is_forbidden():
    pin = _prem("a1", Op("eq", (NRES, E5)), sign="forbidden")
    assert _region(pin, _prem("a2", Op("ge", (NRES, Lit(0))))) is None


def test_pin_may_be_the_value_on_either_side():
    a2 = _prem("a2", Op("ge", (NRES, Lit(0))))
    flipped = _region(_prem("a1", Op("eq", (E5, NRES))), a2)
    assert flipped is not None
    straight = _region(A1, a2)
    assert straight is not None
    assert flipped.x == straight.x


def test_no_region_when_the_witness_is_not_in_r():
    assert _region(A1, _prem("a2", Op("ge", (NRES, Lit(0)))), witness={"n": 9}) is None


def test_three_members_give_a_conjunction_and_no_nearest_value():
    sub = Op("or", (NOT_TRUE, Op("le", (E5, Lit(3)))))
    c = _region(A1, _prem("a2", Op("le", (NRES, Lit(3)))), _prem("a3", Op("le", (NRES, Lit(3)))),
                witness={"n": 20})
    assert c is not None
    assert c.x == Op("and", (sub, sub))
    assert c is not None
    assert c.nearest is None


def test_nearest_value_for_a_lower_bound_is_max():
    c = _region(A1, _prem("a2", Op("ge", (NRES, Lit(0)))))
    assert c is not None
    assert c.nearest == Op("max", (E5, Lit(0)))


def test_nearest_value_for_an_upper_bound_is_min():
    c = _region(A1, _prem("a2", Op("le", (NRES, Lit(3)))), witness={"n": 20})
    assert c is not None
    assert c.nearest == Op("min", (E5, Lit(3)))


def test_nearest_value_for_a_strict_lower_bound_on_an_int_steps_by_one():
    c = _region(A1, _prem("a2", Op("gt", (NRES, Lit(0)))))
    assert c is not None
    assert c.nearest == Op("max", (E5, Op("add", (Lit(0), Lit(1)))))


def test_nearest_value_for_a_strict_upper_bound_on_an_int_steps_by_one():
    c = _region(A1, _prem("a2", Op("lt", (NRES, Lit(4)))), witness={"n": 9})
    assert c is not None
    assert c.nearest == Op("min", (E5, Op("sub", (Lit(4), Lit(1)))))


def test_nearest_value_reads_a_bound_written_the_other_way_round():
    c = _region(A1, _prem("a2", Op("le", (Lit(0), NRES))))
    assert c is not None
    assert c.nearest == Op("max", (E5, Lit(0)))


def test_no_nearest_value_for_a_strict_bound_on_a_float_result():
    flo = Role("result", "float")
    pin = _prem("a1", Op("eq", (flo, E5)))
    c = _region(pin, _prem("a2", Op("gt", (flo, Lit(0)))), result=flo)
    assert c is not None
    assert c.nearest is None


def test_no_nearest_value_when_the_other_premise_has_an_applicability():
    c = _region(A1, _prem("a2", Op("ge", (NRES, Lit(0))), applicability=Op("gt", (NN, Lit(0)))), witness={"n": 1})
    assert c is not None
    assert c.nearest is None


def test_no_nearest_value_for_a_membership_bound():
    c = _region(A1, _prem("a2", Op("in", (NRES, Lit((1, 2))))))
    assert c is not None
    assert c.nearest is None


def test_no_nearest_value_when_the_bound_reads_the_result():
    c = _region(A1, _prem("a2", Op("gt", (NRES, Op("add", (NRES, Lit(0)))))))
    assert c is not None
    assert c.nearest is None


RAISE_RESULT = Role("result", "int")
RAISE_AGE = Role("age", "int")
RAISE_E = Lit(Raised("E"))
RAISE_DOMAIN = (0, 1, Raised("E"), UNLISTED)


def test_a_conditional_raise_is_positive_where_it_is_the_one_allowed_outcome():
    ob = _ob(sign="required", applicability=Op("lt", (RAISE_AGE, Lit(0))), body=Op("eq", (RAISE_RESULT, RAISE_E)))
    assert obligations.sign_at(ob, None, RAISE_DOMAIN, {"age": -1}) == "positive"
    assert obligations.sign_at(ob, None, RAISE_DOMAIN, {"age": 5}) == "silent"


def test_a_value_claim_is_silent_over_a_raise_and_unlisted():
    ob = _ob(sign="required", body=Op("ge", (RAISE_RESULT, Lit(0))))
    assert obligations.sign_at(ob, None, RAISE_DOMAIN, {}) == "silent"


def test_a_forbidden_raise_is_negative_over_the_domain():
    ob = _ob(sign="forbidden", body=Op("eq", (RAISE_RESULT, RAISE_E)))
    assert obligations.sign_at(ob, None, RAISE_DOMAIN, {}) == "negative"


def test_a_pin_to_a_raise_collides_with_a_value_bound_with_no_nearest():
    pin = _ob(id="p", sign="required", applicability=Op("lt", (RAISE_AGE, Lit(0))), body=Op("eq", (RAISE_RESULT, RAISE_E)))
    other = _ob(id="o", sign="required", applicability=Op("lt", (RAISE_AGE, Lit(0))), body=Op("eq", (RAISE_RESULT, Lit(0))))
    found = collision_region((pin, other), ("age",), RAISE_RESULT, {"age": -1})
    assert found is not None
    assert found.nearest is None


def test_a_raise_body_is_never_a_precondition():
    ob = _ob(sign="required", body=Op("eq", (RAISE_RESULT, RAISE_E)))
    assert is_precondition(ob, ("age",)) is False


# The authority frame_default (docs/BUILD_SPEC.md, Phase 2M, unit 4; INTENT_LANGUAGE.md, rule 2 and State and effects).


def _default(status="interpolated", span=None, authority="frame_default", body=None):
    return Obligation("frame:m.S.put:values", "required", body if body is not None else Lit(True), SCOPE, status,
                      Provenance(authority, span))


def test_a_frame_default_is_a_valid_interpolated_obligation_with_no_span():
    assert _default().status == "interpolated"


@pytest.mark.parametrize("status", ["known", "proposed"])
def test_a_frame_default_is_refused_unless_interpolated(status):
    with pytest.raises(ValueError):
        _default(status=status)


def test_a_frame_default_with_a_span_is_refused():
    with pytest.raises(ValueError):
        _default(span=(0, 5))


@pytest.mark.parametrize("authority", ["person", "operator"])
def test_interpolated_with_the_person_or_the_operator_is_valid_as_before(authority):
    assert _default(authority=authority, span=None).provenance.authority == authority


def test_interpolated_with_the_brief_and_no_span_is_still_refused():
    with pytest.raises(ValueError):
        _default(authority="brief", span=None)


@pytest.mark.parametrize("span", [(0, 0), (3, 2), (-1, 4)])
def test_interpolated_with_the_brief_and_a_span_that_is_not_half_open_is_refused(span):
    with pytest.raises(ValueError):
        _default(authority="brief", span=span)


def test_interpolated_with_the_brief_and_a_span_is_valid_a_premise_resting_on_a_default():
    made = _default(authority="brief", span=(0, 5))
    assert (made.status, made.provenance) == ("interpolated", Provenance("brief", (0, 5)))
    assert not obligations.is_default(made)
    assert _hob(status="interpolated").status == "interpolated"


@pytest.mark.parametrize("status,span", [("known", None), ("proposed", None), ("interpolated", (0, 5))])
def test_the_frame_default_rules_are_unchanged_by_the_brief_interpolated_pair(status, span):
    with pytest.raises(ValueError):
        _default(status=status, span=span)


def test_is_default_is_true_only_for_the_frame_default():
    assert obligations.is_default(_default())
    assert not obligations.is_default(_default(authority="person"))
    assert not obligations.is_default(_ob())
    assert not obligations.is_default(_hob())


def test_the_authorities_are_the_four_of_the_spec():
    assert obligations.AUTHORITIES == ("brief", "person", "operator", "frame_default")


def test_answers_are_still_given_only_by_the_person_or_the_operator():
    assert resolvers.ANSWER_AUTHORITIES == ("person", "operator")


def test_a_default_is_decided_as_an_interpolated_premise():
    domains = {"x": Domain((0, 1, 2), closed=True)}
    premise = Obligation("frame:m.S.put:x", "required", Op("eq", (Role("x", "int"), Lit(2))), SCOPE, "interpolated",
                         Provenance("frame_default", None))
    decision = solver.decide(Op("eq", (Role("x", "int"), Lit(2))), (premise,), SCOPE.unit, domains, 100)
    assert decision.code == "entailed"
    assert decision.status == "interpolated"


def test_weakest_of_a_known_and_a_default_is_interpolated():
    assert weakest(("known", "interpolated")) == "interpolated"


def test_the_separator_planner_takes_a_default_in_its_unit_s_target_set():
    brief = read_brief("A size.", "docs", "def size(n: int) -> int: ...\n")
    scope = Scope(Unit("function", ("docs", "size")))
    target = Obligation("frame:docs.size:n", "required", Op("eq", (Role("result", "int"), Role("n", "int"))), scope,
                        "interpolated", Provenance("frame_default", None))
    rival_ob = dataclasses.replace(target, body=Op("eq", (Role("result", "int"), Lit(0))), id="frame:docs.size:n~1")
    rival = Rival("hand:frame:docs.size:n:body:1", "hand", "test", target.id, "body", rival_ob, (), "by hand")
    plan = separators.plan((target,), (Generated("generated", "hand", target.id, rival, "by hand"),), brief, 1000)
    assert [separation.code for separation in plan.separations] == ["separating"]
