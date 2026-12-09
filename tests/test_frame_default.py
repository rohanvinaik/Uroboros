"""Tests for uroboros/frame_default.py: the defaults as a pure function of the known set, and their suspension together
(docs/BUILD_SPEC.md, Phase 2M, unit 6, design items 6 and 9)."""

import dataclasses

import pytest

from uroboros import codes, frame_default
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.frame_default import Settled, Suspension, code_of, defaults, settle
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role, Term

DECLARATIONS = """
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...
    def drop(self, key: str) -> None: ...
    def size(self) -> int: ...
"""
STORE = ("m", "Store")
BRIEF_PROVENANCE = Provenance("brief", (0, 5))
VALUES = StateRole("values", "map", ("str", "int"))
COUNT = StateRole("count", "counter", ())
BEFORE, AFTER = AtEvent("values", "before"), AtEvent("values", "after")
KEY, VALUE = Role("key", "str"), Role("value", "int")


def _value(*roles, status="known"):
    return AbstractValue("av1", STORE, tuple(roles), status, BRIEF_PROVENANCE)


def _brief(*abstract):
    return dataclasses.replace(read_brief("A store.", "m", DECLARATIONS), abstract=tuple(abstract))


def _ob(oid, method, body, applicability: Term = Lit(True), sign="required", status="known", kind="method"):
    path = STORE if kind == "class" else STORE + (method,)
    return Obligation(oid, sign, body, Scope(Unit(kind, path)), status, BRIEF_PROVENANCE, applicability)


P = _ob("P", "put", Op("eq", (AFTER, Op("put", (BEFORE, KEY, VALUE)))))
G = _ob("G", "get", Op("eq", (Role("result", "int"), Op("getitem", (BEFORE, KEY)))))
D = _ob("D", "drop", Op("eq", (AFTER, Op("delete", (BEFORE, KEY)))))
S = _ob("S", "size", Op("eq", (Role("result", "int"), Op("len", (BEFORE,)))))
ALL = (P, G, D, S)
NONNEGATIVE = Op("ge", (VALUE, Lit(0)))
POINTWISE_BODY = Op("eq", (Op("getitem", (AFTER, KEY)), VALUE))


def _ids(found):
    return [ob.id for ob in found]


def test_a_default_for_each_method_whose_sentences_leave_the_role_unsaid():
    found = defaults(_brief(_value(VALUES)), ALL)
    assert _ids(found) == ["frame:m.Store.get:values", "frame:m.Store.size:values"]


def test_a_default_has_the_shape_the_design_gives():
    (get, _size) = defaults(_brief(_value(VALUES)), ALL)
    assert (get.sign, get.status, get.provenance) == ("required", "interpolated", Provenance("frame_default", None))
    assert get.body == Op("eq", (AFTER, BEFORE))
    assert get.applicability == Lit(True)
    assert get.scope == Scope(Unit("method", ("m", "Store", "get")))


def test_nothing_known_gives_a_default_for_each_method_but_the_constructor():
    found = defaults(_brief(_value(VALUES)), ())
    assert _ids(found) == [f"frame:m.Store.{name}:values" for name in ("put", "get", "drop", "size")]


def test_a_pointwise_effect_has_no_gap_default_and_a_pointwise_default():
    pointwise = _ob("W", "put", POINTWISE_BODY)
    found = defaults(_brief(_value(VALUES)), (pointwise,))
    assert "frame:m.Store.put:values" not in _ids(found)
    (default,) = [ob for ob in found if ob.id == "frame:m.Store.put:values:pointwise:W"]
    assert default.body == Op("eq", (Op("delete", (AFTER, KEY)),
                                     Op("ifelse", (Op("in", (KEY, BEFORE)), Op("delete", (BEFORE, KEY)), BEFORE))))
    assert default.applicability == Lit(True)
    assert (default.status, default.provenance) == ("interpolated", Provenance("frame_default", None))


def test_a_pointwise_effect_under_a_condition_has_a_gap_default_where_the_condition_fails():
    pointwise = _ob("W", "put", POINTWISE_BODY, NONNEGATIVE)
    found = {ob.id: ob for ob in defaults(_brief(_value(VALUES)), (pointwise,))}
    assert found["frame:m.Store.put:values"].applicability == Op("not", (NONNEGATIVE,))
    assert found["frame:m.Store.put:values:pointwise:W"].applicability == NONNEGATIVE


def test_the_pointwise_form_is_read_in_either_order():
    pointwise = _ob("W", "put", Op("eq", (VALUE, Op("getitem", (AFTER, KEY)))))
    assert "frame:m.Store.put:values:pointwise:W" in _ids(defaults(_brief(_value(VALUES)), (pointwise,)))


def test_a_pointwise_form_that_is_not_required_has_no_pointwise_default():
    forbidden = _ob("W", "put", POINTWISE_BODY, sign="forbidden")
    assert not [i for i in _ids(defaults(_brief(_value(VALUES)), (forbidden,))) if "pointwise" in i]


def test_a_whole_value_effect_under_a_condition_has_a_gap_default_where_the_condition_fails():
    conditional = _ob("P", "put", P.body, NONNEGATIVE)
    found = {ob.id: ob for ob in defaults(_brief(_value(VALUES)), (conditional,))}
    assert found["frame:m.Store.put:values"].applicability == Op("not", (NONNEGATIVE,))
    assert not [i for i in found if "pointwise" in i]


def test_a_role_an_applicability_names_counts_as_named():
    # The applicability reads after.values; the body does not. The role is named, so the gap default is no longer
    # unconditional: it holds where that applicability does not.
    guard = Op("eq", (AFTER, Op("put", (BEFORE, KEY, VALUE))))
    precondition = _ob("A", "put", Op("ge", (VALUE, Lit(0))), guard)
    found = {ob.id: ob for ob in defaults(_brief(_value(VALUES)), (precondition,))}
    assert found["frame:m.Store.put:values"].applicability == Op("not", (guard,))


def test_a_forbidden_obligation_naming_the_role_under_true_leaves_no_gap_default():
    forbidden = _ob("F", "put", Op("eq", (AFTER, Op("put", (BEFORE, KEY, VALUE)))), sign="forbidden")
    assert "frame:m.Store.put:values" not in _ids(defaults(_brief(_value(VALUES)), (forbidden,)))


def test_a_class_scoped_obligation_covers_each_method_of_the_class():
    wholly = _ob("C", "", Op("eq", (AFTER, BEFORE)), kind="class")
    assert _ids(defaults(_brief(_value(VALUES)), (wholly,))) == []


def test_a_proposed_obligation_is_ignored_and_a_proposed_abstract_value_gives_none():
    proposed = _ob("P", "put", P.body, status="proposed")
    assert "frame:m.Store.put:values" in _ids(defaults(_brief(_value(VALUES)), (proposed,)))
    assert defaults(_brief(_value(VALUES, status="proposed")), ()) == ()


def test_a_default_given_among_the_known_is_ignored():
    mistaken = Obligation("frame:m.Store.put:values", "required", Op("eq", (AFTER, BEFORE)), Scope(Unit("method", STORE + ("put",))),
                          "interpolated", Provenance("frame_default", None))
    assert _ids(defaults(_brief(_value(VALUES)), (mistaken,))) == _ids(defaults(_brief(_value(VALUES)), ()))


def test_two_roles_and_a_sentence_for_one_gives_a_default_for_the_other():
    count_before = AtEvent("count", "before")
    only_values = _ob("P", "put", P.body)
    found = defaults(_brief(_value(VALUES, COUNT)), (only_values,))
    put_defaults = [ob.id for ob in found if ob.id.startswith("frame:m.Store.put:")]
    assert put_defaults == ["frame:m.Store.put:count"]
    assert next(ob for ob in found if ob.id == "frame:m.Store.put:count").body == Op("eq", (AtEvent("count", "after"), count_before))


def test_the_order_is_the_declarations_for_methods_and_the_values_for_roles():
    found = defaults(_brief(_value(COUNT, VALUES)), ())
    assert _ids(found)[:4] == ["frame:m.Store.put:count", "frame:m.Store.put:values",
                               "frame:m.Store.get:count", "frame:m.Store.get:values"]


def test_defaults_are_a_pure_function_of_the_known_set():
    brief = _brief(_value(VALUES))
    known = (_ob("W", "put", POINTWISE_BODY, NONNEGATIVE), _ob("X", "put", POINTWISE_BODY, Op("lt", (VALUE, Lit(0)))), G, D)
    assert defaults(brief, known) == defaults(brief, known)
    assert defaults(brief, known) == defaults(brief, tuple(reversed(known)))
    assert known == (known[0], known[1], G, D)


def test_a_class_with_no_abstract_value_has_no_defaults():
    assert defaults(_brief(), ALL) == ()


# Suspension.

def _premise(oid, default=False):
    provenance = Provenance("frame_default", None) if default else BRIEF_PROVENANCE
    return Obligation(oid, "required", Lit(True), Scope(Unit("method", STORE + ("put",))),
                      "interpolated" if default else "known", provenance)


def _deciding(table):
    """A deciding_of that answers by which premises are present: table is a list of (ids that must be present, the ids)."""
    def run(premises):
        present = {ob.id for ob in premises}
        for needs, ids in table:
            if set(needs) <= present:
                return ids
        return ()
    return run


def test_settle_removes_the_default_of_a_contradiction_and_keeps_the_other_premise():
    premises = (_premise("a"), _premise("frame:1", True))
    settled = settle(premises, _deciding([(("frame:1", "a"), ("frame:1", "a"))]), "premises")
    assert [ob.id for ob in settled.premises] == ["a"]
    assert settled.suspended == (Suspension("frame:1", ("a",), "premises"),)


def test_settle_removes_every_default_of_the_set_in_one_step_and_prefers_none():
    premises = (_premise("frame:1", True), _premise("a"), _premise("frame:2", True))
    forward = settle(premises, _deciding([(("frame:1", "frame:2", "a"), ("frame:1", "frame:2", "a"))]), "example")
    backward = settle(tuple(reversed(premises)), _deciding([(("frame:1", "frame:2", "a"), ("frame:1", "frame:2", "a"))]), "example")
    assert [ob.id for ob in forward.premises] == ["a"] == [ob.id for ob in backward.premises]
    assert forward.suspended == (Suspension("frame:1", ("a", "frame:2"), "example"),
                                 Suspension("frame:2", ("a", "frame:1"), "example"))
    assert {s.default_id for s in backward.suspended} == {"frame:1", "frame:2"}


def test_a_contradiction_that_holds_no_default_is_returned_unchanged():
    premises = (_premise("a"), _premise("b"), _premise("frame:1", True))
    settled = settle(premises, _deciding([(("a", "b"), ("a", "b"))]), "premises")
    assert settled == Settled(premises, ())


def test_a_second_contradiction_after_the_first_removal_suspends_another_in_a_second_round():
    premises = (_premise("frame:1", True), _premise("frame:2", True), _premise("a"), _premise("b"))
    table = [(("frame:1", "a"), ("frame:1", "a")), (("frame:2", "b"), ("frame:2", "b"))]
    settled = settle(premises, _deciding(table), "answer")
    assert [ob.id for ob in settled.premises] == ["a", "b"]
    assert [(s.default_id, s.defeaters) for s in settled.suspended] == [("frame:1", ("a",)), ("frame:2", ("b",))]
    assert {s.origin for s in settled.suspended} == {"answer"}


def test_settle_does_not_mutate_its_premises():
    premises = (_premise("a"), _premise("frame:1", True))
    settle(premises, _deciding([(("frame:1", "a"), ("frame:1", "a"))]), "premises")
    assert [ob.id for ob in premises] == ["a", "frame:1"]


def test_an_unknown_origin_is_refused():
    with pytest.raises(ValueError):
        Suspension("frame:1", (), "guess")
    with pytest.raises(ValueError):
        settle((), lambda premises: (), "guess")


def test_code_of_says_suspended_or_standing():
    settled = Settled((), (Suspension("frame:1", ("a",), "premises"),))
    assert code_of("frame:1", settled) == "suspended"
    assert code_of("frame:2", settled) == "standing"


def test_the_codes_of_the_source_are_in_the_table():
    assert frame_default.SOURCE == "frame_default"
    assert codes.codes_of("frame_default") == ("standing", "suspended", "delivered_on_defaults")
    assert codes.is_code("frame_default", code_of("frame:1", Settled((), ())))


def test_a_suspended_default_and_a_rival_made_of_it_leave_the_default_out_of_the_recomputed_ones():
    brief = _brief(_value(VALUES))
    suspended = dataclasses.replace(defaults(brief, ())[1], sign="open")  # the default of get
    assert "frame:m.Store.get:values" not in _ids(defaults(brief, (suspended,)))
    rival = dataclasses.replace(suspended, id=suspended.id + "~1", sign="required")
    assert "frame:m.Store.get:values" not in _ids(defaults(brief, (rival,)))
    assert "frame:m.Store.size:values" in _ids(defaults(brief, (suspended,)))
