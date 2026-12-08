"""Tests for uroboros/op_effects.py: drop_effect, effect_on_refusal, reorder_effect, effect_target, return_phase,
repeat_policy (L3, unit 7). Effects act on histories only."""

import dataclasses
from typing import cast

from operator_fixtures import expression_obligation, history_obligation

from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.op_effects import OPERATORS
from uroboros.operators import Generated, Rival
from uroboros.terms import Lit, Op, Role

OPS = {op.name: op for op in OPERATORS}
SCOPE_PROV = history_obligation().scope, history_obligation().provenance


def _rival(g: Generated) -> Rival:
    return cast(Rival, g.rival)


def _obligation(g: Generated) -> Obligation:
    return cast(Obligation, _rival(g).rival)


def _history(calls, expects, oid="hx"):
    scope, provenance = SCOPE_PROV
    return HistoryObligation(oid, "required", History(tuple(calls), tuple(expects)), (), (), scope, "known", provenance)


def _ctor():
    return Call("e0", None, "DocStore", (), (), "store")


def _effects_history():
    """e1 put(k, 1) and e2 put(k, 2) are effect calls in a row; e3 get(k) reads v; e3 asserts v == 2."""
    calls = [
        _ctor(),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "put", (Lit("k"), Lit(2)), (), None),
        Call("e3", "store", "get", (Lit("k"),), (), "v"),
    ]
    expects = [Expect("e3", "assert", term=Op("eq", (Role("v", "int"), Lit(2))))]
    return _history(calls, expects)


def _codes(out):
    return [g.code for g in out]


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == [
        "drop_effect",
        "effect_on_refusal",
        "reorder_effect",
        "effect_target",
        "return_phase",
        "repeat_policy",
    ]
    assert all(op.family == "Effects, order and preservation" for op in OPERATORS)


def test_all_effect_operators_are_inapplicable_to_an_obligation():
    ob = expression_obligation()
    for op in OPERATORS:
        assert _codes(op.apply(ob, {})) == ["inapplicable"], op.name


def test_drop_effect_negates_the_later_assert_once_for_the_two_effect_calls():
    out = OPS["drop_effect"].apply(_effects_history(), {})
    assert _codes(out) == ["generated"]
    assert _rival(out[0]).site == "expect/0"
    assert cast(HistoryObligation, _obligation(out[0])).history.expects[0].term == Op("not", (Op("eq", (Role("v", "int"), Lit(2))),))


def test_drop_effect_is_inapplicable_without_an_effect_call_before_an_expectation():
    # the DocStore history has no effect call: every call has a result role
    assert _codes(OPS["drop_effect"].apply(history_obligation(), {})) == ["inapplicable"]


def test_effect_on_refusal_negates_expectations_after_a_call_under_a_raise():
    calls = [
        _ctor(),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "get", (Lit("k"),), (), "v"),
    ]
    expects = [
        Expect("e1", "raise", exception="ValueError"),
        Expect("e2", "assert", term=Op("eq", (Role("v", "int"), Lit(1)))),
    ]
    out = OPS["effect_on_refusal"].apply(_history(calls, expects), {})
    assert _codes(out) == ["generated"]
    assert _rival(out[0]).site == "expect/1"


def test_effect_on_refusal_is_inapplicable_without_a_raise():
    assert _codes(OPS["effect_on_refusal"].apply(_effects_history(), {})) == ["inapplicable"]


def test_reorder_effect_swaps_two_consecutive_effect_calls_and_keeps_their_events():
    out = OPS["reorder_effect"].apply(_effects_history(), {})
    assert _codes(out) == ["generated"]
    swapped = cast(HistoryObligation, _obligation(out[0])).history.calls
    assert [call.event for call in swapped] == ["e0", "e2", "e1", "e3"]
    assert _rival(out[0]).site == "calls/1"


def test_reorder_effect_is_blocked_by_an_expectation_between_the_calls():
    history = _effects_history()
    expects = history.history.expects + (Expect("e1", "assert", term=Op("eq", (Lit(1), Lit(1)))),)
    assert _codes(OPS["reorder_effect"].apply(dataclasses.replace(history, history=History(history.history.calls, expects)), {})) == ["inapplicable"]


def test_repeat_policy_negates_expectations_after_a_repeated_call():
    calls = [
        _ctor(),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e3", "store", "get", (Lit("k"),), (), "v"),
    ]
    expects = [Expect("e3", "assert", term=Op("eq", (Role("v", "int"), Lit(1))))]
    out = OPS["repeat_policy"].apply(_history(calls, expects), {})
    assert _codes(out) == ["generated"]
    assert cast(HistoryObligation, _obligation(out[0])).history.expects[0].term == Op("not", (Op("eq", (Role("v", "int"), Lit(1))),))


def test_return_expectation_negates_to_an_assert_that_the_result_is_not_the_value():
    calls = [_ctor(), Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None), Call("e2", "store", "size", (), (), "n")]
    expects = [Expect("e2", "return", term=Lit(1))]
    out = OPS["drop_effect"].apply(_history(calls, expects), {"n": "int"})
    assert _codes(out) == ["generated"]
    assert _rival(out[0]).site == "expect/0"
    new = cast(HistoryObligation, _obligation(out[0])).history.expects[0]
    assert new == Expect("e2", "assert", term=Op("not", (Op("eq", (Role("n", "int"), Lit(1))),)))


def test_return_expectation_of_a_call_without_a_result_role_stays_unsupported():
    calls = [_ctor(), Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None), Call("e2", "store", "put", (Lit("k"), Lit(2)), (), None)]
    expects = [Expect("e2", "return", term=Lit(None))]
    out = OPS["drop_effect"].apply(_history(calls, expects), {})
    assert _codes(out) == ["unsupported"]
    assert "no result role" in out[0].detail


def test_return_expectation_without_a_sort_for_its_result_stays_unsupported():
    calls = [_ctor(), Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None), Call("e2", "store", "size", (), (), "n")]
    expects = [Expect("e2", "return", term=Lit(1))]
    out = OPS["drop_effect"].apply(_history(calls, expects), {})
    assert _codes(out) == ["unsupported"]
    assert "no sort" in out[0].detail


def test_effect_target_and_return_phase_are_unsupported_on_histories_with_their_reason():
    for name in ("effect_target", "return_phase"):
        out = OPS[name].apply(_effects_history(), {})
        assert _codes(out) == ["unsupported"]
        assert out[0].detail.startswith("needs a stated relation over regions / call boundaries")


def test_drop_effect_removes_a_raise_expectation_after_an_effect_call():
    calls = [
        _ctor(),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "get", (Lit("k"),), (), None),
    ]
    expects = [Expect("e2", "raise", exception="KeyError")]
    out = OPS["drop_effect"].apply(_history(calls, expects), {})
    assert _codes(out) == ["generated"]
    assert _rival(out[0]).site == "expect/0"
    assert cast(HistoryObligation, _obligation(out[0])).history.expects == ()


def test_repeat_policy_is_inapplicable_to_a_different_receiver_and_to_different_arguments():
    ctor_other = Call("e0b", None, "Other", (), (), "other")
    other_receiver = [
        _ctor(),
        ctor_other,
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "other", "put", (Lit("k"), Lit(1)), (), None),
    ]
    expects = [Expect("e2", "assert", term=Lit(True))]
    assert _codes(OPS["repeat_policy"].apply(_history(other_receiver, expects), {})) == ["inapplicable"]
    other_args = [
        _ctor(),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "put", (Lit("k"), Lit(2)), (), None),
    ]
    assert _codes(OPS["repeat_policy"].apply(_history(other_args, [Expect("e2", "assert", term=Lit(True))]), {})) == [
        "inapplicable"
    ]


def test_reorder_effect_is_inapplicable_when_a_call_bears_a_result():
    calls = [
        _ctor(),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "get", (Lit("k"),), (), "v"),
    ]
    assert _codes(OPS["reorder_effect"].apply(_history(calls, []), {})) == ["inapplicable"]


# Over state (Phase 2M, unit 13): drop_effect and repeat_policy over an effect obligation.

def _roles(ob):
    from uroboros.operators import role_table
    import state_fixtures as f
    return role_table(ob, f.store_brief())


def _state_rivals(name, ob):
    return [g for g in OPS[name].apply(ob, _roles(ob))]


def test_drop_effect_on_an_effect_gives_the_identity():
    import state_fixtures as f
    (made,) = _state_rivals("drop_effect", f.P)
    assert made.code == "generated" and _obligation(made).body == f.eq(f.AFTER, f.BEFORE)
    assert _rival(made).footprint == ("later_read",)


def test_drop_effect_is_inapplicable_to_an_identity_and_to_a_constructors_effect():
    import state_fixtures as f
    from uroboros.frame_default import defaults
    default = defaults(f.store_brief(), ())[0]
    assert [g.code for g in _state_rivals("drop_effect", default)] == ["inapplicable"]
    assert [g.code for g in _state_rivals("drop_effect", f.C)] == ["inapplicable"]


def test_repeat_policy_on_put_keeps_or_accumulates_and_names_refuse_unsupported():
    import state_fixtures as f
    out = _state_rivals("repeat_policy", f.P)
    bodies = [_obligation(g).body for g in out if g.code == "generated"]
    present = Op("in", (f.KEY, f.BEFORE))
    keep = f.eq(f.AFTER, Op("ifelse", (present, f.BEFORE, f.P.body.args[1])))  # type: ignore[union-attr]
    accumulate = f.eq(f.AFTER, Op("put", (f.BEFORE, f.KEY, Op("ifelse", (present, Op("add", (Op("getitem", (f.BEFORE, f.KEY)), f.VALUE)), f.VALUE)))))
    assert bodies == [keep, accumulate]
    unsupported = [g for g in out if g.code == "unsupported"]
    assert len(unsupported) == 1 and "needs a raise alongside the effect" in unsupported[0].detail


def test_repeat_policy_on_append_keeps_only_and_on_adjoin_is_inapplicable():
    import state_fixtures as f
    from uroboros.terms import AtEvent
    before, after, item = AtEvent("waiting", "before"), AtEvent("waiting", "after"), Role("item", "int")
    pushed = f.ob("A", ("m", "Line"), "push", f.eq(after, Op("append", (before, item))))
    out = OPS["repeat_policy"].apply(pushed, {"item": "int", "waiting": "list"})
    generated = [g for g in out if g.code == "generated"]
    assert len(generated) == 1 and _obligation(generated[0]).body == f.eq(after, Op("ifelse", (Op("in", (item, before)), before, Op("append", (before, item)))))
    added = f.ob("B", ("m", "Bag"), "add", f.eq(AtEvent("s", "after"), Op("adjoin", (AtEvent("s", "before"), item))))
    assert [g.code for g in OPS["repeat_policy"].apply(added, {"item": "int", "s": "set"})] == ["inapplicable"]


# The operators over state that need the unit's other obligations (Phase 2M, unit 13; the lead's decision, 2026-12-08).

def _ctx(brief, *known):
    from uroboros.operators import Context
    return Context(tuple(known), brief)


def _apply(name, ob, brief, *known):
    from uroboros.operators import role_table
    return OPS[name].apply(ob, role_table(ob, brief), _ctx(brief, *known))


def _brief_of(declarations, cls, *roles):
    from uroboros.abstract_value import AbstractValue, StateRole
    from uroboros.brief import read_brief
    import state_fixtures as f
    value = AbstractValue("av", cls, tuple(StateRole(*r) for r in roles), "known", f.SPAN)
    return dataclasses.replace(read_brief("A class.", "m", declarations), abstract=(value,))


def test_effect_on_refusal_keeps_the_effect_off_a_call_the_method_refuses():
    import state_fixtures as f
    from uroboros.values import Raised
    under = Op("lt", (f.VALUE, Lit(0)))
    refusal = f.store_ob("R", "put", f.eq(Role("result", "none"), Lit(Raised("ValueError"))), under)
    (made,) = _apply("effect_on_refusal", f.P, f.store_brief(), f.P, refusal)
    assert made.code == "generated" and _obligation(made).applicability == Op("not", (under,))
    conditioned = dataclasses.replace(f.P, applicability=Op("ge", (f.KEY, Lit("")))) if False else f.store_ob("P2", "put", f.P.body, Op("gt", (f.VALUE, Lit(5))))
    (again,) = _apply("effect_on_refusal", conditioned, f.store_brief(), conditioned, refusal)
    assert _obligation(again).applicability == Op("and", (Op("gt", (f.VALUE, Lit(5))), Op("not", (under,))))


def test_effect_on_refusal_is_inapplicable_with_no_raise_obligation_of_the_method():
    import state_fixtures as f
    assert [g.code for g in _apply("effect_on_refusal", f.P, f.store_brief(), f.P, f.G)] == ["inapplicable"]


def test_effect_target_is_inapplicable_where_nothing_else_has_the_sort():
    import state_fixtures as f
    assert [g.code for g in _apply("effect_target", f.P, f.store_brief(), f.P)] == ["inapplicable"]


def test_effect_target_retargets_to_another_role_of_the_same_abstract_sort_and_to_another_parameter_of_the_key_sort():
    import state_fixtures as f
    from uroboros.terms import AtEvent
    declarations = "class Two:\n    def drop(self, key: str, other_key: str) -> None: ...\n"
    brief = _brief_of(declarations, ("m", "Two"), ("values", "map", ("str", "int")), ("other", "map", ("str", "int")))
    drop = f.ob("D", ("m", "Two"), "drop", f.eq(f.AFTER, Op("delete", (f.BEFORE, f.KEY))))
    made = _apply("effect_target", drop, brief, drop)
    bodies = [_obligation(g).body for g in made if g.code == "generated"]
    other_key = Role("other_key", "str")
    on_other = f.eq(AtEvent("other", "after"), Op("delete", (AtEvent("other", "before"), f.KEY)))
    assert f.eq(f.AFTER, Op("delete", (f.BEFORE, other_key))) in bodies and on_other in bodies and len(bodies) == 2


def test_return_phase_reads_the_result_after_the_effect_where_the_method_has_one():
    import state_fixtures as f
    declarations = "class Cell:\n    def swap(self, key: str, value: int) -> int: ...\n"
    brief = _brief_of(declarations, ("m", "Cell"), ("values", "map", ("str", "int")))
    effect = f.ob("E", ("m", "Cell"), "swap", f.eq(f.AFTER, Op("put", (f.BEFORE, f.KEY, f.VALUE))))
    old = f.ob("O", ("m", "Cell"), "swap", f.eq(f.RESULT, Op("getitem", (f.BEFORE, f.KEY))))
    (made,) = _apply("return_phase", old, brief, effect, old)
    assert _obligation(made).body == f.eq(f.RESULT, Op("getitem", (f.AFTER, f.KEY)))
    assert [g.code for g in _apply("return_phase", f.G, f.store_brief(), f.G)] == ["inapplicable"]


def test_the_generator_gives_the_contextual_operators_the_unit_s_other_obligations():
    import state_fixtures as f
    from uroboros.values import Raised
    from uroboros.rivals import generate
    refusal = f.store_ob("R", "put", f.eq(Role("result", "none"), Lit(Raised("ValueError"))), Op("lt", (f.VALUE, Lit(0))))
    made = generate((f.P, refusal), f.store_brief())
    assert [cast(Rival, g.rival).site for g in made if g.operator == "effect_on_refusal" and g.code == "generated" and g.obligation_id == "P"] == ["applicability"]
