"""Tests for uroboros/abstract_value.py: a class's abstract value, its roles and their sorts, the solver's keys (docs/BUILD_SPEC.md, Phase 2M, unit 1; docs/INTENT_LANGUAGE.md, State and effects)."""

import pytest

from uroboros.abstract_value import (
    ABSTRACT_SORTS,
    RESERVED_EVENTS,
    AbstractValue,
    StateRole,
    constructor_path,
    role_key,
    state_roles,
)
from uroboros.obligations import Provenance


def test_the_sorts_and_the_reserved_events_are_the_spec_s():
    assert ABSTRACT_SORTS == ("map", "set", "sequence", "counter", "scalar")
    assert RESERVED_EVENTS == ("before", "after")


@pytest.mark.parametrize(
    ("role", "concrete"),
    [
        (StateRole("values", "map", ("str", "int")), "dict"),
        (StateRole("n", "counter", ()), "int"),
        (StateRole("q", "sequence", ("int",)), "list"),
        (StateRole("s", "set", ("str",)), "set"),
        (StateRole("x", "scalar", ("float",)), "float"),
    ],
)
def test_concrete_sort_of_each_abstract_sort(role, concrete):
    assert role.concrete == concrete


@pytest.mark.parametrize(
    "build",
    [
        lambda: StateRole("values", "map", ("str",)),  # arity
        lambda: StateRole("values", "tree", ()),  # unknown abstract sort
        lambda: StateRole("values", "map", ("str", "widget")),  # element sort outside values.SORTS
        lambda: StateRole("not an identifier", "counter", ()),  # not an identifier
    ],
)
def test_a_bad_state_role_is_refused(build):
    with pytest.raises(ValueError):
        build()


def _known(unit, roles):
    return AbstractValue("av1", unit, roles, "known", Provenance("brief", (0, 5)))


STORE = ("m", "Store")


def test_two_roles_of_one_name_are_refused():
    roles = (StateRole("values", "map", ("str", "int")), StateRole("values", "counter", ()))
    with pytest.raises(ValueError):
        _known(STORE, roles)


def test_a_role_named_before_is_refused():
    with pytest.raises(ValueError):
        _known(STORE, (StateRole("before", "counter", ()),))


def test_an_abstract_value_with_no_roles_is_refused():
    with pytest.raises(ValueError):
        _known(STORE, ())


def test_known_from_the_brief_with_no_span_is_refused():
    with pytest.raises(ValueError):
        AbstractValue("av1", STORE, (StateRole("values", "map", ("str", "int")),), "known", Provenance("brief", None))


def test_interpolated_with_authority_brief_is_refused():
    with pytest.raises(ValueError):
        AbstractValue("av1", STORE, (StateRole("values", "map", ("str", "int")),), "interpolated", Provenance("brief", None))


def test_state_roles_of_the_store_value():
    store = _known(STORE, (StateRole("values", "map", ("str", "int")),))
    assert state_roles(store) == {"values": "dict"}


def test_role_key_is_the_solver_s_key():
    assert role_key("values", "before") == "values@before"
    assert role_key("values", "after") == "values@after"
    with pytest.raises(ValueError):
        role_key("values", "later")


def test_constructor_path_is_the_class_path_and_init():
    assert constructor_path(("m", "Store")) == ("m", "Store", "__init__")
