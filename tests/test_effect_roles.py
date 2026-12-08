"""Tests for uroboros/effect_roles.py: the roles of a method (its parameters, its result and the abstract value's roles), and the
checks of an effect obligation against them (docs/BUILD_SPEC.md, Phase 2M, unit 5, and M-S1)."""

import dataclasses

from uroboros import effect_roles
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role, Var

DECLARATIONS = """
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...

class Other:
    def get(self) -> int: ...

def other(a: int) -> int: ...
"""

STORE = ("m", "Store")
AV = AbstractValue("av1", STORE, (StateRole("values", "map", ("str", "int")),), "known", Provenance("brief", (0, 5)))


def _brief(*abstract):
    return dataclasses.replace(read_brief("A store.", "m", DECLARATIONS), abstract=tuple(abstract))


def _ob(path, body, applicability=Lit(True), kind="method"):
    return Obligation("o1", "required", body, Scope(Unit(kind, path)), "known", Provenance("brief", (0, 5)), applicability)


PUT = ("m", "Store", "put")
CONSTRUCTOR = ("m", "Store", "__init__")
FRAME = AtEvent("values", "after"), Op("put", (AtEvent("values", "before"), Role("key", "str"), Role("value", "int")))


def test_the_roles_of_put_hold_its_parameters_its_result_and_the_state():
    roles = effect_roles.roles_with_state(_brief(AV), PUT)
    assert roles == {"key": "str", "value": "int", "result": "none", "values": "dict"}


def test_the_roles_of_get_hold_its_result_and_the_state():
    assert effect_roles.roles_with_state(_brief(AV), ("m", "Store", "get")) == {"key": "str", "result": "int", "values": "dict"}


def test_the_constructor_holds_the_state_and_no_parameter():
    assert effect_roles.roles_with_state(_brief(AV), CONSTRUCTOR) == {"values": "dict"}


def test_a_path_of_no_class_has_the_roles_of_roles_for():
    assert effect_roles.roles_with_state(_brief(AV), ("m", "other")) == {"a": "int", "result": "int"}


def test_a_class_with_no_known_abstract_value_has_no_state_roles():
    assert effect_roles.roles_with_state(_brief(), PUT) == {"key": "str", "value": "int", "result": "none"}


def test_a_put_effect_is_admitted_at_put():
    ob = _ob(PUT, Op("eq", FRAME))
    assert effect_roles.check(ob, _brief(AV)) == ("admitted", "")


def test_the_same_effect_at_the_constructor_is_unsupported_for_before():
    ob = _ob(CONSTRUCTOR, Op("eq", FRAME))
    assert effect_roles.check(ob, _brief(AV))[0] == "unsupported_form"


def test_a_sort_mismatch_is_a_type_mismatch():
    ob = _ob(PUT, Op("eq", (AtEvent("values", "after"), Lit(5))))
    assert effect_roles.check(ob, _brief(AV))[0] == "type_mismatch"


def test_a_state_role_read_with_no_event_is_unsupported():
    ob = _ob(PUT, Op("eq", (Role("values", "dict"), Lit({}))))
    assert effect_roles.check(ob, _brief(AV))[0] == "unsupported_form"


def test_a_role_the_abstract_value_does_not_have_is_unsupported():
    ob = _ob(PUT, Op("eq", (AtEvent("nope", "after"), Lit({}))))
    assert effect_roles.check(ob, _brief(AV))[0] == "unsupported_form"


def test_a_pair_in_a_method_of_a_class_with_no_known_value_is_unsupported():
    ob = _ob(("m", "Other", "get"), Op("eq", (AtEvent("values", "after"), Lit({}))))
    assert effect_roles.check(ob, _brief())[0] == "unsupported_form"


def test_a_history_that_names_an_event_before_or_after_is_refused():
    history = History((Call("before", None, "put", (Lit("k"), Lit(1))),), (Expect("before", "return", Lit(None)),))
    ob = HistoryObligation("h1", "required", history, (), (), Scope(Unit("method", PUT)), "known", Provenance("brief", (0, 5)))
    assert effect_roles.check(ob, _brief(AV))[0] == "unsupported_form"


def test_a_history_with_ordinary_events_is_admitted():
    history = History((Call("e1", None, "put", (Lit("k"), Lit(1))),), (Expect("e1", "return", Lit(None)),))
    ob = HistoryObligation("h1", "required", history, (), (), Scope(Unit("method", PUT)), "known", Provenance("brief", (0, 5)))
    assert effect_roles.check(ob, _brief(AV)) == ("admitted", "")


def test_the_var_of_a_quantifier_is_not_a_state_read():
    ob = _ob(PUT, Op("eq", (Var("x"), Lit(1))))
    assert effect_roles.check(ob, _brief(AV)) == ("admitted", "")
