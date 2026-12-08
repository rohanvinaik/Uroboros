"""Tests for uroboros/state_unit.py and the planner's routing of a state unit (docs/BUILD_SPEC.md, Phase 2M, unit 9, design items 5 and 10)."""

import dataclasses
from typing import cast

import state_fixtures as f
from uroboros import separators, state_unit
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.obligations import Obligation
from uroboros.operators import Generated, Rival
from uroboros.state_unit import StateUnit
from uroboros.terms import AtEvent, Lit, Op, Role, Term

CEILING = 150
BRIEF = f.store_brief()
PUT, SIZE, CONSTRUCTOR = f.STORE + ("put",), f.STORE + ("size",), f.STORE + ("__init__",)
STORES_NOTHING = f.eq(f.AFTER, f.BEFORE)
STORES_ZERO = f.eq(f.AFTER, Op("put", (f.BEFORE, f.KEY, Lit(0))))


def _before(probe: separators.Probe) -> dict:
    return cast(dict, dict(probe.assignment)["values@before"])


def _rival(target: Obligation, body: Term, number: int = 1) -> Generated:
    made = dataclasses.replace(target, id=f"{target.id}~{number}", body=body)
    rival = Rival(f"hand:{target.id}:body:{number}", "hand", "test", target.id, "body", made, (), "by hand")
    return Generated("generated", "hand", target.id, rival, "by hand")


def _unit(path, known=f.NAMED, ceiling=CEILING):
    return StateUnit(BRIEF, path, known, [], ceiling)


def test_the_probes_of_put_are_state_probes_one_per_node_key_and_value():
    probes, cut, why = _unit(PUT).probes()
    assert why == "" and probes and all(p.kind == "state" and p.unit == PUT for p in probes)
    first = probes[0]
    assert [name for name, _v in first.assignment] == ["key", "value", "values@before"]
    assert dict(first.assignment)["values@before"] == {}
    assert first.events == ("e1",)


def test_a_probe_at_a_witness_of_two_calls_has_three_events():
    probes, _cut, _why = _unit(PUT).probes()
    deep = [p for p in probes if len(_before(p)) == 2]
    assert deep and {p.events for p in deep} == {("e1", "e2", "e3")}


def test_the_constructors_probes_have_no_before_pair():
    probes, cut, why = _unit(CONSTRUCTOR).probes()
    assert cut is False and why == "" and len(probes) == 1
    assert probes[0].assignment == () and probes[0].kind == "state"


def test_a_rival_that_stores_nothing_is_separated_by_a_fence_where_put_changes_the_state():
    entry = _rival(f.P, STORES_NOTHING)
    planned = separators.plan(f.NAMED, (entry,), BRIEF, CEILING)
    (separation,) = planned.separations
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert all(p.kind == "state" for p in separation.probes)
    assert all(_before(p).get(dict(p.assignment)["key"]) != dict(p.assignment)["value"] for p in separation.probes)


def test_the_cover_is_the_fewest_state_probes_and_sigma_is_its_size():
    rivals = (_rival(f.P, STORES_NOTHING, 1), _rival(f.P, STORES_ZERO, 2))
    planned = separators.plan(f.NAMED, rivals, BRIEF, CEILING)
    assert [s.code for s in planned.separations] == ["separating", "separating"]
    assert planned.sigma == len(planned.cover) == 1
    assert planned.cover[0].kind == "state"


def test_the_prediction_of_a_state_probe_is_the_allowed_joint_outcomes():
    entry = _rival(f.P, STORES_NOTHING)
    (separation,) = separators.plan(f.NAMED, (entry,), BRIEF, CEILING).separations
    target, rival = separation.target[0], separation.rival[0]
    assert target.kind == "allows" and rival.kind == "allows"
    assert target.allowed != rival.allowed
    assert {dict(cast(tuple, joint))["result"] for joint in target.allowed} == {None}


def test_outcomes_at_gives_one_outcome_per_node_and_the_size_rests_on_its_default():
    entry = _rival(f.S, f.eq(f.RESULT, Op("add", (Op("len", (f.BEFORE,)), Lit(1)))))
    found = separators.outcomes_at(f.NAMED, (entry,), BRIEF, CEILING)
    assert found and all(o.probe.kind == "state" and o.probe.unit == SIZE for o in found)
    assert len({tuple(sorted(_before(o.probe).items())) for o in found}) == len(found)
    assert all(o.rests_on == ("frame:m.Store.size:values",) for o in found)


def test_a_rival_no_observer_separates_is_still_separating_in_the_planner():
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
    entry = _rival(known[3], f.eq(log_a, log_b))
    (separation,) = separators.plan(known, (entry,), brief, 120).separations
    assert separation.code == "separating"


def test_a_rival_only_a_deeper_state_separates_is_bounded_when_the_ceiling_cuts_the_probes():
    deeper = Op("ifelse", (Op("ge", (Op("len", (f.BEFORE,)), Lit(2))), STORES_NOTHING, f.P.body))
    entry = _rival(f.P, deeper)
    (separation,) = separators.plan(f.NAMED, (entry,), BRIEF, 40).separations
    assert separation.code == "bounded"


def test_predict_gives_one_prediction_per_reading_at_a_state_probe():
    probe = separators.Probe(PUT, (("key", "a"), ("value", 1), ("values@before", {})), "state", ("e1",))
    readings = ((f.P,), (dataclasses.replace(f.P, body=STORES_NOTHING),))
    predictions = separators.predict(readings, probe, BRIEF, 2000)
    assert [p.kind for p in predictions] == ["allows", "allows"]
    assert predictions[0].allowed != predictions[1].allowed


def test_is_state_is_true_of_a_method_of_a_class_with_a_known_value_only():
    assert state_unit.is_state(BRIEF, f.P) is True
    assert state_unit.is_state(dataclasses.replace(BRIEF, abstract=()), f.P) is False
