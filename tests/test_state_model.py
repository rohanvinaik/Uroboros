"""Tests for uroboros/state_model.py: the reachable states, a history simulated, the observer methods (docs/BUILD_SPEC.md, Phase 2M, unit 8,
design item 10, M-S5 and M-S8)."""

import dataclasses
from typing import cast

import state_fixtures as f
from uroboros import state_model
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.terms import AtEvent, Lit, Op, Role

CEILING = 150
BRIEF = f.store_brief()
PREMISES = f.premises(BRIEF, *f.NAMED)
STORE = f.STORE
GET_DEFAULT, SIZE_DEFAULT = "frame:m.Store.get:values", "frame:m.Store.size:values"


def _d(joint) -> dict:
    return dict(cast(tuple, joint))


def _states(graph):
    return [dict(node.state)["values"] for node in graph.nodes]


def test_the_initial_node_is_the_constructors_post_state_with_no_witness():
    graph = state_model.reachable(BRIEF, PREMISES, STORE, CEILING)
    assert graph.nodes[0].state == (("values", {}),)
    assert graph.nodes[0].witness == () and graph.nodes[0].rests_on == ()


def test_a_state_a_put_reaches_has_that_put_as_its_witness():
    graph = state_model.reachable(BRIEF, PREMISES, STORE, CEILING)
    (node,) = [n for n in graph.nodes if dict(n.state)["values"] == {"a": 1}]
    assert node.witness == (("put", ("a", 1)),)
    assert len(graph.nodes) > 3


def test_a_drop_of_an_absent_key_is_not_pinned_so_it_reaches_no_node_and_is_named():
    graph = state_model.reachable(BRIEF, PREMISES, STORE, CEILING)
    assert all(successor is None for index, method, _args, successor in graph.edges if index == 0 and method == "drop")
    named = [entry for entry in graph.unreached if entry[0] == 0 and entry[1] == "drop"]
    assert named and all(isinstance(why, str) and why for _i, _m, _a, why in named)


def test_a_get_of_a_stored_key_returns_to_the_same_state():
    graph = state_model.reachable(BRIEF, PREMISES, STORE, CEILING)
    at = next(i for i, n in enumerate(graph.nodes) if dict(n.state)["values"] == {"a": 1})
    assert (at, "get", ("a",), at) in graph.edges
    assert GET_DEFAULT in graph.nodes[at].rests_on or graph.nodes[at].rests_on == ()


def test_a_small_ceiling_cuts_the_graph_and_says_so():
    graph = state_model.reachable(BRIEF, PREMISES, STORE, 20)
    assert graph.bounded is True


def test_reachable_twice_is_equal():
    assert state_model.reachable(BRIEF, PREMISES, STORE, 60) == state_model.reachable(BRIEF, PREMISES, STORE, 60)


def test_a_class_with_a_finite_state_is_reached_whole_and_not_bounded():
    declarations = """
class Flag:
    def __init__(self) -> None: ...
    def set(self) -> None: ...
    def clear(self) -> None: ...
    def is_set(self) -> bool: ...
"""
    flag = ("m", "Flag")
    value = AbstractValue("av", flag, (StateRole("on", "scalar", ("bool",)),), "known", f.SPAN)
    brief = dataclasses.replace(read_brief("A flag.", "m", declarations), abstract=(value,))
    on_before, on_after = AtEvent("on", "before"), AtEvent("on", "after")
    known = (f.ob("C", flag, "__init__", f.eq(on_after, Lit(False))), f.ob("S", flag, "set", f.eq(on_after, Lit(True))),
             f.ob("K", flag, "clear", f.eq(on_after, Lit(False))), f.ob("I", flag, "is_set", f.eq(Role("result", "bool"), on_before)))
    graph = state_model.reachable(brief, f.premises(brief, *known), flag, CEILING)
    assert [dict(n.state)["on"] for n in graph.nodes] == [False, True]
    assert graph.nodes[1].witness == (("set", ()),)
    assert graph.bounded is False


def test_a_counter_has_no_end_and_the_ceiling_cuts_it():
    declarations = """
class Tally:
    def __init__(self) -> None: ...
    def add(self, n: int) -> None: ...
    def value(self) -> int: ...
"""
    tally = ("m", "Tally")
    value = AbstractValue("av", tally, (StateRole("count", "counter", ()),), "known", f.SPAN)
    brief = dataclasses.replace(read_brief("A tally.", "m", declarations), abstract=(value,))
    before, after = AtEvent("count", "before"), AtEvent("count", "after")
    known = (f.ob("C", tally, "__init__", f.eq(after, Lit(0))),
             f.ob("A", tally, "add", f.eq(after, Op("add", (before, Role("n", "int"))))),
             f.ob("V", tally, "value", f.eq(Role("result", "int"), before)))
    graph = state_model.reachable(brief, f.premises(brief, *known), tally, 30)
    assert graph.bounded is True


# simulate

def test_simulate_runs_a_put_then_a_get_and_both_are_pinned():
    trace = state_model.simulate(BRIEF, PREMISES, STORE, (("put", ("a", 1)), ("get", ("a",))), CEILING)
    assert trace.complete is True and [step.pinned for step in trace.steps] == [True, True]
    assert _d(trace.steps[1].outcomes[0])["result"] == 1
    assert trace.steps[1].before == (("values", {"a": 1}),)
    assert trace.steps[0].after == (("values", {"a": 1}),)


def test_simulate_stops_at_a_step_that_is_not_pinned():
    trace = state_model.simulate(BRIEF, PREMISES, STORE, (("get", ("a",)), ("size", ())), CEILING)
    assert trace.complete is False and len(trace.steps) == 1
    assert trace.steps[0].pinned is False and trace.steps[0].after is None


def test_a_step_that_uses_a_default_says_so_and_still_gives_the_result():
    trace = state_model.simulate(BRIEF, PREMISES, STORE, (("put", ("a", 1)), ("size", ())), CEILING)
    assert trace.complete is True
    assert SIZE_DEFAULT in trace.steps[1].rests_on and _d(trace.steps[1].outcomes[0])["result"] == 1
    assert trace.steps[0].rests_on == ()


def test_simulate_takes_the_constructors_own_arguments_first():
    trace = state_model.simulate(BRIEF, PREMISES, STORE, (("__init__", ()), ("put", ("a", 1))), CEILING)
    assert trace.complete is True and len(trace.steps) == 1


# observers

def test_the_observers_of_the_map_are_the_methods_whose_result_reads_it():
    assert state_model.observers(BRIEF, PREMISES, STORE) == {"values": ("get", "size")}


def test_a_class_where_no_result_reads_the_state_has_no_observer():
    known = (f.C, f.P, f.D)
    assert state_model.observers(BRIEF, f.premises(BRIEF, *known), STORE) == {"values": ()}


def test_a_class_with_no_abstract_value_has_no_observers_and_no_nodes():
    bare = dataclasses.replace(BRIEF, abstract=())
    assert state_model.observers(bare, PREMISES, STORE) == {}
    assert state_model.reachable(bare, PREMISES, STORE, CEILING).nodes == ()
