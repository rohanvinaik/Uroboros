"""Tests for uroboros/reading_coordinates.py: the eleven coordinates of a reading and the polarity test (docs/BUILD_SPEC.md,
Phase 2L, unit 1). The frames are the Phase 2L tables' Pantry, Ledger, clamp and f."""

import pytest

from uroboros import histories
from uroboros.brief import read_brief
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.reading_coordinates import BEARING, COORDINATES, POLARITIES, features_of, holds
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role, Term
from uroboros.values import Raised

SOURCE = '''
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...


class Ledger:
    entries: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, label: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...


def clamp(value: int, low: int, high: int) -> int:
    ...


def f(n: int) -> int:
    ...
'''

BRIEF = read_brief("", "m", SOURCE)
ALL_KEYS = frozenset(COORDINATES)
NAME = Role("name", "str")
AMOUNT = Role("amount", "int")
RESULT = Role("result", "int")
TRUE = Lit(True)


def _ob(body: Term, path: tuple[str, ...], kind: str = "method", applicability: Term = TRUE,
        sign: str = "required") -> Obligation:
    return Obligation(id="o1", sign=sign, body=body, scope=Scope(Unit(kind, path)), status="known",
                      provenance=Provenance("brief", (0, 10)), applicability=applicability)


# The Pantry reading P: after.quantities == put(before.quantities, name, amount), scoped to m.Pantry.add.
P_BODY = Op("eq", (AtEvent("quantities", "after"),
                   Op("put", (AtEvent("quantities", "before"), NAME, AMOUNT))))
P = _ob(P_BODY, ("m", "Pantry", "add"))


def _features(ob):
    return features_of(ob, BRIEF)


def test_the_coordinates_are_the_eleven_named_in_the_spec():
    assert COORDINATES == ("scope", "sign", "channel", "raises", "effect", "state_role", "mentions", "operator",
                           "condition", "literals", "binding")
    assert BEARING == ("channel", "effect", "raises")
    assert POLARITIES == ("has", "in", "not")


def test_pantry_channel_effect_and_state_role():
    features = _features(P)
    assert features["channel"] == {"state"}
    assert features["effect"] == {"store"}
    assert features["state_role"] == {"quantities"}


def test_pantry_mentions_are_the_roles_it_names_outside_the_state():
    assert _features(P)["mentions"] == {"role:name", "role:amount"}


def test_pantry_operators():
    assert _features(P)["operator"] == {"op:eq", "op:put"}


def test_pantry_binding_gives_each_leaf_by_path_and_index():
    assert _features(P)["binding"] == {
        "b:root:eq/0=at:quantities@after",
        "b:1:put/0=at:quantities@before",
        "b:1:put/1=role:name",
        "b:1:put/2=role:amount",
    }


def test_pantry_scope_and_sign():
    features = _features(P)
    assert features["scope"] == {"m.Pantry.add"}
    assert features["sign"] == {"required"}


def test_swapping_key_and_value_changes_only_binding():
    swapped_body = Op("eq", (AtEvent("quantities", "after"),
                             Op("put", (AtEvent("quantities", "before"), AMOUNT, NAME))))
    swapped = _ob(swapped_body, ("m", "Pantry", "add"))
    original, other = _features(P), _features(swapped)
    assert other["binding"] != original["binding"]
    assert {k: v for k, v in other.items() if k != "binding"} == {k: v for k, v in original.items() if k != "binding"}


def test_pantry_condition_literals_and_raises_are_empty_or_unconditional():
    features = _features(P)
    assert features["condition"] == {"unconditional"}
    assert features["literals"] == frozenset()
    assert features["raises"] == frozenset()


def test_ledger_count_reading_is_a_return_with_no_state():
    body = Op("eq", (RESULT, Op("getitem", (AtEvent("entries", "before"), Role("name", "str")))))
    features = _features(_ob(body, ("m", "Ledger", "count")))
    assert features["channel"] == {"return"}
    assert features["effect"] == frozenset()
    assert features["state_role"] == frozenset()
    assert features["mentions"] == {"role:name"}


def test_a_raise_under_a_condition_has_raise_channel_and_condition_coordinates():
    body = Op("eq", (RESULT, Lit(Raised("ValueError"))))
    applicability = Op("lt", (Role("n", "int"), Lit(0)))
    features = _features(_ob(body, ("m", "f"), kind="function", applicability=applicability))
    assert features["channel"] == {"raise"}
    assert features["raises"] == {"ValueError"}
    assert features["condition"] == {"role:n", "op:lt"}
    assert features["operator"] == {"op:eq", "op:lt"}
    assert features["literals"] == {"lit:raises(ValueError)", "lit:0"}


def test_a_precondition_of_a_callable_has_input_channel():
    body = Op("ge", (Role("high", "int"), Role("low", "int")))
    features = _features(_ob(body, ("m", "clamp"), kind="function"))
    assert features["channel"] == {"input"}


def test_none_has_every_coordinate_empty_and_exactly_the_coordinate_keys():
    features = features_of(None, BRIEF)
    assert set(features) == ALL_KEYS
    assert all(value == frozenset() for value in features.values())


def test_a_history_obligation_has_history_channel():
    history = histories.History(calls=(histories.Call(event="e1", receiver=None, name="add"),))
    ob = HistoryObligation(id="h1", sign="required", history=history, params=(), grounding=(),
                           scope=Scope(Unit("method", ("m", "Pantry", "add"))), status="known",
                           provenance=Provenance("brief", (0, 10)))
    assert _features(ob)["channel"] == {"history"}


def test_features_are_pure():
    assert _features(P) == _features(P)


def test_has_requires_every_atom_to_be_matched():
    assert holds("has", {"a", "b"}, {"a"}) is False
    assert holds("has", {"a"}, {"a", "b"}) is True


def test_in_requires_some_atom_to_be_matched():
    assert holds("in", {"a", "b"}, {"a"}) is True


def test_not_requires_no_atom_to_be_matched():
    assert holds("not", {"a", "b"}, {"c"}) is True
    assert holds("not", {"a", "b"}, {"a"}) is False


def test_a_wildcard_atom_matches_on_its_text_after_the_prefix_and_path():
    assert holds("has", {"*:ge/0=role:n"}, {"a:root:ge/0=role:n"}) is True
    assert holds("in", {"*:ge/0=role:n"}, {"b:1:ge/0=role:cap"}) is False


def test_an_unknown_polarity_is_a_value_error():
    with pytest.raises(ValueError):
        holds("some", {"a"}, {"a"})
