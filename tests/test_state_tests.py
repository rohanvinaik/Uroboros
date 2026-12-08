"""Tests for uroboros/state_tests.py: a state probe as a history the model predicts (docs/BUILD_SPEC.md, Phase 2M, unit 12, design item 10,
M-S7)."""

import dataclasses
from typing import cast

import state_fixtures as f
from uroboros import state_tests
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.operators import Generated, Rival
from uroboros.separators import Probe
from uroboros.terms import AtEvent, Lit, Op, Role

CEILING = 150
BRIEF = f.store_brief()
STORE = f.STORE
PUT, SIZE = STORE + ("put",), STORE + ("size",)
STORES_NOTHING = f.eq(f.AFTER, f.BEFORE)
STORES_UNDER_B = f.eq(f.AFTER, Op("put", (f.BEFORE, Lit("b"), f.VALUE)))


def _rival(target, body, number=1):
    made = dataclasses.replace(target, id=f"{target.id}~{number}", body=body)
    rival = Rival(f"hand:{target.id}:body:{number}", "hand", "test", target.id, "body", made, (), "by hand")
    return Generated("generated", "hand", target.id, rival, "by hand")


def _put(before, key="a", value=1, events=("e1",)):
    return Probe(PUT, (("key", key), ("value", value), ("values@before", before)), "state", events)


def _derive(probe, rivals=(), known=f.NAMED, brief=BRIEF, cls=STORE, ceiling=CEILING):
    return state_tests.derive(brief, known, cls, probe, tuple(rivals), ceiling)


def _calls(derived):
    return [(c.event, c.name, tuple(a.value for a in c.args)) for c in derived.history_obligation.history.calls]  # type: ignore[attr-defined]


def _expects(derived):
    return [(e.event, e.kind, getattr(e.term, "value", None), e.exception) for e in derived.history_obligation.history.expects]


def test_a_put_that_a_rival_does_not_make_is_observed_by_a_get_of_the_key():
    derived = _derive(_put({}), (_rival(f.P, STORES_NOTHING),))
    assert _calls(derived) == [("e0", "Store", ()), ("e1", "put", ("a", 1)), ("e2", "get", ("a",))]
    assert _expects(derived) == [("e2", "return", 1, None)]
    assert derived.unobserved == ()
    assert (derived.probe.kind, derived.probe.unit[0]) == ("history", "history")
    assert derived.probe.events == ("e0", "e1", "e2")


def test_the_smallest_set_of_observations_separates_both_rivals():
    rivals = (_rival(f.P, STORES_NOTHING, 1), _rival(f.P, STORES_UNDER_B, 2))
    derived = _derive(_put({}), rivals)
    observed = [call for call in _calls(derived) if call[0] not in ("e0", "e1")]
    assert len(observed) == 1 and derived.unobserved == ()


def test_a_derived_history_with_no_rival_has_no_observation():
    derived = _derive(_put({}))
    assert [name for _e, name, _a in _calls(derived)] == ["Store", "put"] and derived.unobserved == ()


def test_a_role_no_observer_reads_leaves_its_rival_unobserved_and_gets_no_observation_call():
    declarations = """
class Stash:
    def __init__(self) -> None: ...
    def add(self, x: int) -> None: ...
    def count(self) -> int: ...
"""
    stash = ("m", "Stash")
    value = AbstractValue("av", stash, (StateRole("items", "sequence", ("int",)), StateRole("log", "sequence", ("int",))), "known", f.SPAN)
    brief = dataclasses.replace(read_brief("A stash.", "m", declarations), abstract=(value,))
    items_b, items_a = AtEvent("items", "before"), AtEvent("items", "after")
    log_b, log_a = AtEvent("log", "before"), AtEvent("log", "after")
    x = Role("x", "int")
    known = (f.ob("C1", stash, "__init__", f.eq(items_a, Lit([]))), f.ob("C2", stash, "__init__", f.eq(log_a, Lit([]))),
             f.ob("A1", stash, "add", f.eq(items_a, Op("append", (items_b, x)))),
             f.ob("L", stash, "add", f.eq(log_a, Op("append", (log_b, x)))),
             f.ob("K", stash, "count", f.eq(Role("result", "int"), Op("len", (items_b,)))))
    rival = _rival(known[3], f.eq(log_a, log_b))
    probe = Probe(stash + ("add",), (("x", 0), ("items@before", []), ("log@before", [])), "state", ("e1",))
    derived = state_tests.derive(brief, known, stash, probe, (rival,), 300)
    assert derived.unobserved == (rival.rival.id,)  # type: ignore[union-attr]
    assert [name for _e, name, _a in _calls(derived)] == ["Stash", "add"]


def test_a_probe_through_a_witness_of_two_calls_runs_the_calls_in_order_with_the_probes_events():
    probes = _put({"a": 1, "b": 2}, "s0", 0, ("e1", "e2", "e3"))
    derived = _derive(probes, (_rival(f.P, STORES_NOTHING),))
    names = _calls(derived)
    assert [name for _e, name, _a in names[:4]] == ["Store", "put", "put", "put"]
    assert derived.history_obligation.history.calls[1].args != derived.history_obligation.history.calls[2].args
    assert derived.probe.events[1:4] == probes.events


def test_a_default_among_the_deciding_premises_makes_the_test_interpolated_by_the_default():
    probe = Probe(SIZE, (("values@before", {"a": 1}),), "state", ("e1", "e2"))
    derived = _derive(probe)
    ob = derived.history_obligation
    assert (ob.status, ob.provenance.authority, ob.provenance.span) == ("interpolated", "frame_default", None)
    assert _expects(derived) == [("e2", "return", 1, None)]


def test_a_test_whose_premises_are_all_known_is_known():
    derived = _derive(_put({}))
    assert derived.history_obligation.status == "known" and derived.history_obligation.provenance.authority == "brief"


def test_the_id_is_the_method_and_a_digest_of_the_probe_and_derive_twice_is_equal():
    one, two = _derive(_put({})), _derive(_put({}))
    assert one == two
    assert one.history_obligation.id.startswith("state:m.Store.put:") and len(one.history_obligation.id.split(":")[-1]) == 12


def test_a_raise_the_model_pins_is_a_raise_expectation():
    raising = f.store_ob("R", "get", f.eq(f.RESULT, f.Lit(__import__("uroboros.values", fromlist=["Raised"]).Raised("KeyError"))),
                         Op("not", (Op("in", (f.KEY, f.BEFORE)),)))
    probe = Probe(STORE + ("get",), (("key", "a"), ("values@before", {})), "state", ("e1",))
    derived = _derive(probe, known=f.NAMED + (raising,))
    assert _expects(derived) == [("e1", "raise", None, "KeyError")]
    assert cast(object, derived.history_obligation.history.calls[1].result) is None
