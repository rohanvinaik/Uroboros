"""Tests for uroboros/histories.py: calls, expectations, events and state at an event (docs/INTENT_LANGUAGE.md)."""

from typing import Any

import pytest

from uroboros.histories import Call, Expect, History, bound_at, events
from uroboros.terms import AtEvent, Lit, Op, Role


def _store_history(**over):
    # The example from the rulings: s.put("k", 1); n = s.size(); s.remove("k"); with raises(KeyError): s.get("k");
    # assert s.size() == n - 1
    calls = (
        Call("e0", None, "DocStore", result="s"),
        Call("e1", "s", "put", (Lit("k"), Lit(1))),
        Call("e2", "s", "size", result="n"),
        Call("e3", "s", "remove", (Lit("k"),)),
        Call("e4", "s", "get", (Lit("k"),)),
    )
    fields: dict[str, Any] = dict(calls=calls, expects=(
        Expect("e4", "raise", exception="KeyError"),
        Expect("e3", "assert", term=Op("eq", (Role("size_after", "int"), Op("sub", (Role("n", "int"), Lit(1)))))),
    ))
    fields.update(over)
    return History(**fields)


def test_events_and_bound_at():
    h = _store_history()
    assert events(h) == ("e0", "e1", "e2", "e3", "e4")
    assert bound_at(h) == {"s": "e0", "n": "e2"}


def test_duplicate_events_are_rejected():
    with pytest.raises(ValueError):
        History((Call("e1", None, "f"), Call("e1", None, "g")))


def test_duplicate_result_roles_are_rejected():
    with pytest.raises(ValueError):
        History((Call("e1", None, "f", result="x"), Call("e2", None, "g", result="x")))


def test_receiver_must_be_bound_by_an_earlier_call():
    with pytest.raises(ValueError):
        History((Call("e1", "s", "size"),))
    with pytest.raises(ValueError):
        History((Call("e1", "s", "size", result="s"), Call("e2", "s", "size")))


def test_receiver_bound_earlier_is_accepted():
    History((Call("e1", None, "make", result="s"), Call("e2", "s", "size")))


def test_expectation_naming_unknown_event_is_rejected():
    with pytest.raises(ValueError):
        History((Call("e1", None, "f"),), (Expect("e9", "raise", exception="KeyError"),))


def test_expectation_field_combinations():
    with pytest.raises(ValueError):
        Expect("e1", "raise", term=Lit(1), exception="KeyError")
    with pytest.raises(ValueError):
        Expect("e1", "raise")
    with pytest.raises(ValueError):
        Expect("e1", "return")
    with pytest.raises(ValueError):
        Expect("e1", "return", term=Lit(1), exception="KeyError")
    with pytest.raises(ValueError):
        Expect("e1", "guess", term=Lit(1))


def test_assert_may_not_use_a_role_bound_only_at_a_later_event():
    calls = (Call("e1", None, "f"), Call("e2", None, "g", result="late"))
    with pytest.raises(ValueError):
        History(calls, (Expect("e1", "assert", term=Op("eq", (Role("late", "int"), Lit(1)))),))


def test_assert_may_use_a_role_bound_at_its_own_event_or_earlier():
    calls = (Call("e1", None, "f", result="early"), Call("e2", None, "g", result="same"))
    History(calls, (Expect("e2", "assert", term=Op("eq", (Role("early", "int"), Role("same", "int")))),))


def test_argument_may_not_use_a_role_bound_at_or_after_its_call():
    with pytest.raises(ValueError, match="put"):
        History((Call("e1", None, "f"), Call("e2", None, "put", (Role("late", "int"),), result="late")))
    with pytest.raises(ValueError, match="put"):
        History((Call("e1", None, "put", (Role("self", "int"),), result="self"),))


def test_argument_may_use_a_role_bound_earlier_or_a_declared_input():
    History((Call("e1", None, "make", result="s"),
             Call("e2", "s", "put", (Role("earlier", "int"), Role("declared_input", "int")),
                  kwargs=(("k", Role("earlier", "int")),))))


def test_return_term_may_not_use_a_role_bound_only_at_a_later_event():
    calls = (Call("e1", None, "f"), Call("e2", None, "g", result="late"))
    with pytest.raises(ValueError, match="return at e1"):
        History(calls, (Expect("e1", "return", term=Role("late", "int")),))
    History(calls, (Expect("e2", "return", term=Role("late", "int")),))


def test_kwarg_may_not_use_a_role_bound_at_or_after_its_call():
    with pytest.raises(ValueError, match="put"):
        History((Call("e1", None, "put", kwargs=(("k", Role("late", "int")),)),
                 Call("e2", None, "g", result="late")))


def test_at_event_in_an_expectation_must_name_a_known_event_not_later_than_the_expectation():
    calls = (Call("e1", None, "f", result="r"), Call("e2", None, "g"))
    with pytest.raises(ValueError, match="unknown event"):
        History(calls, (Expect("e2", "assert", term=Op("eq", (AtEvent("r", "e9"), Lit(1)))),))
    with pytest.raises(ValueError, match="later event"):
        History(calls, (Expect("e1", "assert", term=Op("eq", (AtEvent("r", "e2"), Lit(1)))),))
    with pytest.raises(ValueError, match="later event"):
        History(calls, (Expect("e1", "return", term=AtEvent("r", "e2")),))
    History(calls, (Expect("e2", "assert", term=Op("eq", (AtEvent("r", "e1"), Lit(1)))),
                    Expect("e1", "assert", term=Op("eq", (AtEvent("r", "e1"), Lit(1))))))


def test_at_event_in_a_call_must_name_a_known_event_before_that_call():
    with pytest.raises(ValueError, match="unknown event"):
        History((Call("e1", None, "f"), Call("e2", None, "g", (AtEvent("r", "e9"),))))
    with pytest.raises(ValueError, match="not before it"):
        History((Call("e1", None, "f"), Call("e2", None, "g", (AtEvent("r", "e2"),))))
    with pytest.raises(ValueError, match="not before it"):
        History((Call("e1", None, "f", kwargs=(("k", AtEvent("r", "e2")),)), Call("e2", None, "g")))
    History((Call("e1", None, "f"), Call("e2", None, "g", (AtEvent("r", "e1"),))))


def test_a_return_expectation_may_read_the_result_role_of_its_own_event():
    History((Call("e1", None, "f", result="r"),), (Expect("e1", "return", term=Role("r", "int")),))
