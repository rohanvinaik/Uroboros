"""Receiver evidence concerns bounded projections and never executes user hooks."""
import json
import struct

from uroboros.harness import receiver_changes as changes


class _Receiver:
    pass


def test_reports_storage_edits_and_retains_no_private_payload():
    receiver = _Receiver()
    receiver.flags = {"private-customer-token": [("secret@example.org", True)]}
    receiver.dropped = "sensitive before"
    receiver.stable = {-2, 5}
    before = changes.snapshot(receiver)
    receiver.flags["private-customer-token"][0] = ("secret@example.org", 1)
    del receiver.dropped
    receiver.created = frozenset()
    row = changes.difference(before, changes.snapshot(receiver))
    assert (row["created"], row["removed"], row["changed"], row["equal"]) == (["created"], ["dropped"], ["flags"], ["stable"])
    assert row["unobserved"] == []
    evidence = json.dumps(row, allow_nan=False)
    assert all(text not in evidence for text in ["private-customer-token", "sensitive before", "secret@example.org", hex(id(receiver))])


def test_typed_structure_signed_zero_and_float_payloads():
    receiver = _Receiver()
    receiver.magnitude = -0.0
    receiver.number = 1
    receiver.sequence = [1]
    receiver.group = {2}
    receiver.mapping = {"b": 2, "a": 1}
    receiver.nonfinite = struct.unpack(">d", bytes.fromhex("7ff8000000000007"))[0]
    before = changes.snapshot(receiver)
    receiver.magnitude = 0.0
    receiver.number = 1.0
    receiver.sequence = (1,)
    receiver.group = frozenset({2})
    receiver.mapping = {"a": 1, "b": 2}
    row = changes.difference(before, changes.snapshot(receiver))
    assert row["changed"] == ["group", "magnitude", "mapping", "number", "sequence"]
    assert row["equal"] == ["nonfinite"]


def test_hostile_state_values_cannot_invoke_any_user_code():
    calls = []

    def forbidden(*_args):
        calls.append("unexpected hook")
        raise AssertionError("user hook ran")

    class Meta(type):
        __eq__ = __hash__ = __getattribute__ = forbidden

    class Hostile(metaclass=Meta):
        __iter__ = __repr__ = __eq__ = __hash__ = __len__ = __getattribute__ = forbidden

    class Receiver:
        __getattribute__ = forbidden
        secret = property(forbidden)

    obj = Receiver()
    object.__setattr__(obj, "bad", Hostile())
    obj.unchanged = [1]
    before = changes.snapshot(obj)
    after = changes.snapshot(obj)
    record = changes.difference(before, after)
    assert record["equal"] == ["unchanged"]
    assert record["unobserved"] == [{"attribute": "bad", "before": "unsupported_type", "after": "unsupported_type"}]
    assert record["code"] == "receiver:partial"
    assert calls == []


def test_shadowed_dictionary_abstains_without_executing_getter():
    calls = []

    class Shadow(_Receiver):
        @property
        def __dict__(self):
            calls.append("getter")
            return {}

    obj = Shadow()
    obj.a = 1
    row = changes.difference(changes.snapshot(obj), changes.snapshot(obj))
    assert row["inventory_gaps"] == ["instance_dictionary_shadowed"]
    assert row["equal"] == [] and row["code"] == "receiver:partial" and not calls


def test_native_slots_survive_inheritance_and_uninitialised_storage():
    from enum import Enum

    class Slot:
        __slots__ = ("obsolete", "volume")

    class Derived(Slot):
        __slots__ = ("live",)

    obj = Derived()
    obj.volume = 0
    obj.obsolete = True
    before = changes.snapshot(obj)
    obj.live = "yes"
    del obj.obsolete
    obj.volume = False
    row = changes.difference(before, changes.snapshot(obj))
    assert (row["created"], row["removed"], row["changed"]) == (["live"], ["obsolete"], ["volume"])
    # Declared state can also include unsupported values like enum members.
    class Sign(Enum):
        OK = 1
    obj.live = Sign.OK
    assert changes.difference(before, changes.snapshot(obj))["created"] == ["live"]


def test_alias_cycles_oversized_payloads_and_unknown_receivers_are_qualified():
    obj = _Receiver()
    shared = [1]
    obj.pair = [shared, shared]
    obj.large = ["x" * (changes.MAX_SCALAR_BYTES + 1)]
    obj.loop = []
    obj.loop.append(obj.loop)
    obj.same1 = shared
    obj.same2 = shared
    before = changes.snapshot(obj)
    obj.same2 = shared.copy()
    row = changes.difference(before, changes.snapshot(obj))
    assert [v["attribute"] for v in row["unobserved"]] == ["large", "loop", "pair"]
    assert row["equal"] == ["same1", "same2"]
    assert "identity_and_alias_topology" in row["excluded"]
    assert changes.difference(None, before) == {"code": "receiver:invalid_snapshot"}


def test_incomplete_inventory_never_confuses_absence_with_missing_evidence():
    obj = _Receiver()
    for i in range(changes.MAX_ATTRIBUTES + 2):
        setattr(obj, f"k{i:02}", i)
    before = changes.snapshot(obj)
    del obj.k00
    after = changes.snapshot(obj)
    row = changes.difference(before, after)
    assert row["removed"] == [] and row["created"] == []
    assert {a["attribute"] for a in row["unobserved"]} == {"k00", f"k{changes.MAX_ATTRIBUTES:02}"}
    assert row["omitted_counts"]["equal"] == changes.MAX_ATTRIBUTES - 1 - changes.MAX_REPORTED
