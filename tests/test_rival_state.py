"""Tests for uroboros/rival_state.py: the typed state of each rival (L4, unit 2). Each case is a separation, its target
obligation and the context; the decision order is the one in the module docstring."""

import pytest

from uroboros import rival_state
from uroboros.obligations import Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.scope import Scope, Unit
from uroboros.separators import Plan, Separation
from uroboros.terms import Lit

SIZE = Unit("function", ("docs", "size"))
OTHER = Unit("function", ("docs", "pick"))


def obligation(sign="required", path=("docs", "size"), oid="o1"):
    return Obligation(oid, sign, Lit(True), Scope(Unit("function", path)), "known", Provenance("brief", (0, 5)))


def separation(code, direction=None, rival_id="r1"):
    return Separation(rival_id, code, direction, (), (), (), (), "")


def one(sep, target, observations=None, context=SIZE):
    return rival_state.state_of(sep, target, context, observations)


def test_a_settled_site_fence_is_refuted_by_authority():
    state = one(separation("separating", "fence"), obligation())
    assert state.code == "refuted_by_authority"
    assert state.open_site is False


def test_a_settled_site_narrowing_is_admissible_not_a_test():
    assert one(separation("separating", "narrowing"), obligation()).code == "admissible"


def test_an_open_site_separating_rival_is_an_open_question_whatever_the_direction():
    open_ob = obligation(sign="open")
    assert one(separation("separating", "fence"), open_ob).code == "open_question"
    narrowing = one(separation("separating", "narrowing"), open_ob)
    assert narrowing.code == "open_question"
    assert narrowing.open_site is True


def test_a_call_question_is_an_open_question_at_a_settled_site_too():
    state = one(separation("separating", "call_question"), obligation())
    assert (state.code, state.open_site) == ("open_question", False)
    assert one(separation("separating", "call_question"), obligation(sign="open")).code == "open_question"


def test_agreeing_is_equivalent_no_probe_is_no_separator_and_bounded_is_bounded():
    assert one(separation("agreeing"), obligation()).code == "equivalent"
    assert one(separation("no_probe"), obligation()).code == "no_separator"
    assert one(separation("bounded"), obligation()).code == "bounded"


def test_an_out_of_scope_target_is_out_of_scope_whatever_the_separation():
    state = one(separation("separating", "fence"), obligation(path=("docs", "pick")), context=SIZE)
    assert state.code == "out_of_scope"


def test_a_method_context_inside_a_class_scope_is_in_scope():
    class_ob = obligation(path=("docs", "KV"))
    state = one(separation("separating", "fence"), class_ob, context=Unit("method", ("docs", "KV", "get")))
    assert state.code == "refuted_by_authority"


def test_an_observation_of_a_fence_is_its_value_observed_or_unreached():
    sep = separation("separating", "fence", rival_id="r1")
    assert one(sep, obligation(), {"r1": "observed"}).code == "observed"
    assert one(sep, obligation(), {"r1": "unreached"}).code == "unreached"


def test_an_observation_with_another_value_is_a_value_error():
    sep = separation("separating", "fence", rival_id="r1")
    with pytest.raises(ValueError):
        one(sep, obligation(), {"r1": "contradicted"})


def test_an_observation_is_read_only_for_a_fence_at_a_settled_site():
    observed = {"r1": "observed"}
    assert one(separation("separating", "narrowing", "r1"), obligation(), observed).code == "admissible"
    assert one(separation("separating", "fence", "r1"), obligation(sign="open"), observed).code == "open_question"


def test_the_detail_names_the_separation_code_and_direction():
    state = one(separation("separating", "fence"), obligation())
    assert "separating" in state.detail and "fence" in state.detail
    assert "none" in one(separation("agreeing"), obligation()).detail


def test_a_state_code_outside_the_table_is_refused():
    with pytest.raises(ValueError):
        rival_state.RivalState("r1", "no_such_code", False, "")


def test_site_is_open_only_for_the_open_sign():
    assert rival_state.site_is_open(obligation(sign="open")) is True
    assert rival_state.site_is_open(obligation(sign="required")) is False
    assert rival_state.site_is_open(obligation(sign="forbidden")) is False


def generated_entry(rival_id, target_id):
    rival = Rival(rival_id, "hand", "test", target_id, "body", None, (), "by hand")
    return Generated("generated", "hand", target_id, rival, "by hand")


def test_states_pairs_each_separation_with_its_target_by_the_generated_entry():
    closed = obligation(oid="closed")
    opened = obligation(sign="open", oid="opened")
    generated = (generated_entry("a", "closed"), generated_entry("b", "opened"))
    plan = Plan((separation("separating", "fence", "a"), separation("separating", "narrowing", "b")), (), 0, True)
    out = rival_state.states(plan, generated, (closed, opened), SIZE)
    assert [s.code for s in out] == ["refuted_by_authority", "open_question"]
    assert [s.rival_id for s in out] == ["a", "b"]


def test_a_separation_with_no_generated_rival_is_a_value_error():
    plan = Plan((separation("separating", "fence", "missing"),), (), 0, True)
    with pytest.raises(ValueError):
        rival_state.states(plan, (), (obligation(),), SIZE)


def test_a_target_that_is_not_among_the_obligations_is_a_value_error():
    plan = Plan((separation("separating", "fence", "a"),), (), 0, True)
    with pytest.raises(ValueError):
        rival_state.states(plan, (generated_entry("a", "absent"),), (obligation(oid="closed"),), SIZE)


def test_the_plan_order_is_kept_and_observations_reach_each_rival():
    target = obligation(oid="closed")
    generated = (generated_entry("a", "closed"), generated_entry("b", "closed"))
    plan = Plan((separation("separating", "fence", "b"), separation("separating", "fence", "a")), (), 0, True)
    out = rival_state.states(plan, generated, (target,), SIZE, {"a": "observed"})
    assert [(s.rival_id, s.code) for s in out] == [("b", "refuted_by_authority"), ("a", "observed")]
