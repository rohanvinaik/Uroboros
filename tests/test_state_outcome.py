"""Tests for uroboros/state_outcome.py: the joint outcome of a call at a state and arguments (docs/BUILD_SPEC.md, Phase 2M,
unit 7, design items 5 and 9)."""

import dataclasses
from typing import cast

import pytest

from uroboros import state_outcome
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.frame_default import defaults
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.evaluate import UNLISTED
from uroboros.terms import AtEvent, Lit, Op, Role, Term

DECLARATIONS = """
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...
    def drop(self, key: str) -> None: ...
    def size(self) -> int: ...

def note(s: str): ...
"""
STORE = ("m", "Store")
CEILING = 2000
BEFORE, AFTER = AtEvent("values", "before"), AtEvent("values", "after")
KEY, VALUE, RESULT = Role("key", "str"), Role("value", "int"), Role("result", "int")
AV = AbstractValue("av1", STORE, (StateRole("values", "map", ("str", "int")),), "known", Provenance("brief", (0, 5)))
BRIEF = dataclasses.replace(read_brief("A store.", "m", DECLARATIONS), abstract=(AV,))


def _ob(oid, method, body: Term, applicability: Term = Lit(True)):
    return Obligation(oid, "required", body, Scope(Unit("method", STORE + (method,))), "known", Provenance("brief", (0, 5)), applicability)


C = _ob("C", "__init__", Op("eq", (AFTER, Lit({}))))
P = _ob("P", "put", Op("eq", (AFTER, Op("put", (BEFORE, KEY, VALUE)))))
G = _ob("G", "get", Op("eq", (RESULT, Op("getitem", (BEFORE, KEY)))))
D = _ob("D", "drop", Op("eq", (AFTER, Op("delete", (BEFORE, KEY)))))
S = _ob("S", "size", Op("eq", (RESULT, Op("len", (BEFORE,)))))
KNOWN = (C, P, G, D, S)
PUT, GET, DROP, SIZE, CONSTRUCTOR = (STORE + (n,) for n in ("put", "get", "drop", "size", "__init__"))


def _premises(*known):
    return tuple(known) + defaults(BRIEF, tuple(known))


def _at(path, premises, *pairs, ceiling=CEILING):
    return state_outcome.outcome_at(BRIEF, premises, path, tuple(pairs), ceiling)


def _d(joint) -> dict:
    return dict(cast(tuple, joint))


def _results(outcome):
    return [_d(joint) for joint in outcome.allowed]


def test_the_constructor_has_one_coordinate_and_is_pinned_by_its_sentence():
    outcome = _at(CONSTRUCTOR, _premises(*KNOWN))
    assert outcome.allowed == ((("values@after", {}),),)
    assert outcome.deciding == ("C",)
    assert outcome.rests_on == () and outcome.suspended == ()


def test_put_at_an_empty_state_stores_the_value_and_returns_none():
    outcome = _at(PUT, _premises(*KNOWN), ("key", "a"), ("value", 1), ("values@before", {}))
    assert outcome.allowed == ((("result", None), ("values@after", {"a": 1})),)
    assert outcome.deciding == ("P",)
    assert outcome.probe.kind == "state" and outcome.probe.unit == PUT


def test_put_replaces_the_value_of_a_key_already_stored():
    outcome = _at(PUT, _premises(*KNOWN), ("key", "a"), ("value", 2), ("values@before", {"a": 1}))
    assert _results(outcome) == [{"result": None, "values@after": {"a": 2}}]


def test_get_reads_the_stored_value_and_rests_on_the_default_for_the_state():
    outcome = _at(GET, _premises(*KNOWN), ("key", "a"), ("values@before", {"a": 1}))
    assert outcome.allowed == ((("result", 1), ("values@after", {"a": 1})),)
    assert outcome.rests_on == ("frame:m.Store.get:values",)
    assert set(outcome.deciding) == {"G", "frame:m.Store.get:values"}


def test_get_of_an_absent_key_leaves_the_result_open_and_the_state_pinned_by_the_default():
    outcome = _at(GET, _premises(*KNOWN), ("key", "a"), ("values@before", {}))
    assert len(outcome.allowed) > 1
    assert {_d(joint)["values@after"] == {} for joint in outcome.allowed} == {True}
    assert UNLISTED in {_d(joint)["result"] for joint in outcome.allowed}
    assert outcome.rests_on == ("frame:m.Store.get:values",)


def test_size_reads_the_length_of_the_state():
    outcome = _at(SIZE, _premises(*KNOWN), ("values@before", {"a": 1}))
    assert {_d(joint)["result"] for joint in outcome.allowed} == {1}
    assert outcome.rests_on == ("frame:m.Store.size:values",)


def test_drop_of_an_absent_key_leaves_the_state_open_because_delete_is_undefined():
    outcome = _at(DROP, _premises(*KNOWN), ("key", "z"), ("values@before", {}))
    states = [_d(joint)["values@after"] for joint in outcome.allowed]
    assert len(states) > 1 and UNLISTED in states
    assert {_d(joint)["result"] for joint in outcome.allowed} == {None}


def test_a_second_premise_that_contradicts_the_effect_is_a_collision():
    other = _ob("Z", "put", Op("eq", (AFTER, Lit({}))))
    outcome = _at(PUT, _premises(*KNOWN, other), ("key", "a"), ("value", 1), ("values@before", {}))
    assert outcome.allowed == ()
    assert set(outcome.deciding) == {"P", "Z"}
    assert outcome.suspended == ()


def test_a_default_in_the_contradiction_is_suspended_and_the_outcome_decided_again():
    forced = _ob("K", "size", Op("eq", (AFTER, Lit({}))))
    premises = (S, forced) + defaults(BRIEF, (S,))
    outcome = _at(SIZE, premises, ("values@before", {"a": 1}))
    assert outcome.suspended == ("frame:m.Store.size:values",)
    assert [_d(joint) for joint in outcome.allowed] == [{"result": 1, "values@after": {}}]
    assert outcome.rests_on == ()


def test_a_product_beyond_the_ceiling_is_bounded():
    outcome = _at(PUT, _premises(*KNOWN), ("key", "a"), ("value", 1), ("values@before", {}), ceiling=3)
    assert outcome.undecided == "bounded" and outcome.allowed == ()


def test_a_precondition_false_at_the_probe_is_excluded_and_lifted():
    pre = _ob("pre", "put", Op("ge", (VALUE, Lit(0))))
    outcome = _at(PUT, _premises(*KNOWN, pre), ("key", "a"), ("value", -1), ("values@before", {}))
    assert outcome.excluded == ("pre",)
    assert _results(outcome) == [{"result": None, "values@after": {"a": -1}}]


def test_signs_are_read_over_the_joint_outcomes():
    outcome = _at(PUT, _premises(*KNOWN), ("key", "a"), ("value", 1), ("values@before", {}))
    assert dict(outcome.signs)["P"] == "positive"


def test_a_callable_with_no_result_and_no_abstract_value_has_no_outcome():
    with pytest.raises(ValueError):
        _at(("m", "note"), (), ("s", "x"))


def test_a_class_with_no_known_abstract_value_but_a_result_role_has_the_result_outcome():
    bare = dataclasses.replace(BRIEF, abstract=())
    premises = (G,)
    outcome = state_outcome.outcome_at(bare, premises, GET, (("key", "a"),), CEILING)
    assert all(set(_d(joint)) == {"result"} for joint in outcome.allowed)
