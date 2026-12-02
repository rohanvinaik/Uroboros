"""Bounded evidence about stored receiver attributes during one sandboxed call.

snapshot(receiver) obtains the instance dictionary without invoking a Python
descriptor or the receiver's attribute lookup, and reads native member slots.
difference(before, after) reports names only. Equal means the two inspected
built-in value projections match. Computed attributes, external state, object
identity, alias relationships and concurrent mutation are outside that claim.
No part of this observation judges whether a change satisfies a specification.
scalar_state attests a complete projection of native scalar storage. Mutable
values, aliases and computed state carry no equality warrant.

public_projection measures one declared relation over post-call result and
held-handle endpoints. Its portable witness contains exact built-in kinds
and a digest of the scoped reading. Aliases use the partition of endpoint
positions in declaration order, with first occurrence labels. Identity is
measured only on live objects in the same history.
"""

from __future__ import annotations

import hashlib
import itertools
import math
import struct
import types
from typing import NamedTuple

MAX_ATTRIBUTES = 32
MAX_NAME = 80
MAX_ITEMS = 64
MAX_DEPTH = 8
MAX_NODES = 512
MAX_SCALAR_BYTES = 2048
MAX_BASES = 16
MAX_CLASS_MEMBERS = 256
MAX_REPORTED = 12


_MRO = type.__dict__["__mro__"].__get__
_CLASS_NAMESPACE = type.__dict__["__dict__"].__get__


class _Unknown(Exception):
    """An explicit gap in a single value projection."""


class _Snapshot(NamedTuple):
    values: dict
    gaps: tuple
    scalar: bool


def _fingerprint(tag, parts):
    """Length-delimit every part. Tags distinguish the exact Python built-ins."""
    digest = hashlib.sha256(tag)
    for part in parts:
        digest.update(len(part).to_bytes(4, "big"))
        digest.update(part)
    return digest.digest()


def _value(value, remaining, seen, depth=0):
    if remaining[0] <= 0 or depth > MAX_DEPTH:
        raise _Unknown("value_budget")
    remaining[0] -= 1
    kind = type(value)
    if value is None:
        return _fingerprint(b"none", ())
    if kind is bool:
        return _fingerprint(b"bool", (bytes((value,)),))
    if kind is int:
        width = (value.bit_length() + 8) // 8
        if width > MAX_SCALAR_BYTES:
            raise _Unknown("value_budget")
        return _fingerprint(b"int", (value.to_bytes(width, "big", signed=True),))
    if kind is float:
        return _fingerprint(b"float", (struct.pack(">d", value),))
    if kind is str or kind is bytes:
        if len(value) > MAX_SCALAR_BYTES:
            raise _Unknown("value_budget")
        data = value.encode("utf-8", "surrogatepass") if kind is str else value
        if len(data) > MAX_SCALAR_BYTES:
            raise _Unknown("value_budget")
        return _fingerprint(b"str" if kind is str else b"bytes", (data,))
    # Identity comparisons avoid invoking __eq__ or __hash__ on user metaclasses.
    if not any(kind is t for t in (list, tuple, set, frozenset, dict)):
        raise _Unknown("unsupported_type")
    if len(value) > MAX_ITEMS:
        raise _Unknown("value_budget")
    marker = id(value)
    if marker in seen:
        raise _Unknown("aliased_or_cyclic_value")
    seen.add(marker)
    if kind is dict:
        parts = (_value(item, remaining, seen, depth + 1) for pair in value.items() for item in pair)
        return _fingerprint(b"dict", parts)  # Iteration order is observable in Python.
    parts = (_value(item, remaining, seen, depth + 1) for item in value)
    if kind is set or kind is frozenset:
        return _fingerprint(b"set" if kind is set else b"frozenset", sorted(parts))
    return _fingerprint(b"tuple" if kind is tuple else b"list", parts)


def _instance_storage(receiver, namespaces):
    """Read only the native instance dictionary descriptor. Skip custom getters."""
    for base, namespace in namespaces:
        if namespace is None:
            return None, "class_inventory_budget"
        for name, member in namespace.items():
            if type(name) is not str or name != "__dict__":
                continue
            if type(member) is not types.GetSetDescriptorType or member.__objclass__ is not base or member.__name__ != "__dict__":
                return None, "instance_dictionary_shadowed"
            raw = types.GetSetDescriptorType.__get__(member, receiver)
            if type(raw) is not dict:
                return None, "instance_dictionary_unsupported"
            return raw, None
    return {}, None


def _attributes(receiver):
    """Collect bounded raw storage without evaluating properties or class hooks."""
    attributes = {}
    gaps = set()
    namespaces = []
    ancestry = _MRO(type(receiver))
    if len(ancestry) > MAX_BASES:
        gaps.add("class_inventory_budget")
    for base in ancestry[:MAX_BASES]:
        namespace = _CLASS_NAMESPACE(base)
        if len(namespace) > MAX_CLASS_MEMBERS:
            namespace = None
            gaps.add("class_inventory_budget")
        namespaces.append((base, namespace))

    data, reason = _instance_storage(receiver, namespaces)
    if reason:
        gaps.add(reason)
    if data is not None:
        if len(data) > MAX_ATTRIBUTES:
            gaps.add("attribute_budget")
        for name, value in itertools.islice(data.items(), MAX_ATTRIBUTES):
            if type(name) is str and len(name) <= MAX_NAME and name.isidentifier():
                attributes[name] = (value, None)
            else:
                gaps.add("unsupported_attribute_name")

    for base, namespace in namespaces:
        if namespace is None:
            continue
        for name, member in namespace.items():
            if type(member) is not types.MemberDescriptorType or member.__objclass__ is not base:
                continue
            if type(name) is not str or len(name) > MAX_NAME or not name.isidentifier():
                gaps.add("unsupported_attribute_name")
                continue
            if member.__name__ != name:
                continue  # A second binding of a native slot descriptor is not new storage.
            try:
                value = types.MemberDescriptorType.__get__(member, receiver)
            except AttributeError:
                continue  # An uninitialised slot has no stored value.
            if name in attributes:
                attributes[name] = (None, "ambiguous_storage")
            elif len(attributes) < MAX_ATTRIBUTES:
                attributes[name] = (value, None)
            else:
                gaps.add("attribute_budget")
    return attributes, tuple(sorted(gaps))


def snapshot(receiver):
    """Opaque immutable-by-convention snapshot. Do not persist across calls or receivers."""
    try:
        attributes, gaps = _attributes(receiver)
    except (AttributeError, RuntimeError, TypeError, ValueError, OSError):
        return _Snapshot({}, ("storage_unavailable",), False)
    values = {}
    remaining = [MAX_NODES]
    for name in sorted(attributes):
        value, reason = attributes[name]
        digest = None
        if reason is None:
            try:
                digest = _value(value, remaining, set())
            except _Unknown as error:
                reason = error.args[0]
            except (RuntimeError, ValueError, OverflowError, RecursionError):
                reason = "value_unavailable"
        values[name] = (digest, reason)
    scalar = all(any(type(value) is kind for kind in (type(None), bool, int, float, str, bytes))
                 for value, _ in attributes.values())
    return _Snapshot(values, gaps, scalar)


def scalar_state(value):
    if type(value) is not _Snapshot or not value.scalar or value.gaps:
        return None
    if any(digest is None or reason for digest, reason in value.values.values()):
        return None
    return {name: digest.hex() for name, (digest, _) in value.values.items()}


def returned_fields(receiver, value, class_names):
    """Attest exact native storage roots matching the live return under plain dispatch."""
    attributes, gaps = _attributes(receiver)
    if gaps:
        raise _Unknown("projection_inventory_incomplete")
    return sorted(name for name, (stored, gap) in attributes.items()
                  if gap is None and name not in class_names and stored is value)


def _kind(value):
    kind = type(value)
    for supported in (type(None), bool, int, float, str, bytes, list, tuple, dict, set, frozenset):
        if kind is supported:
            return supported.__name__
    raise _Unknown("projection_unsupported_type")


def _bounded_items(value):
    kind = _kind(value)
    if kind not in {"list", "tuple", "dict", "set", "frozenset"}:
        raise _Unknown("projection_unsupported_container")
    if len(value) > MAX_ITEMS:
        raise _Unknown("projection_value_budget")
    return value


def _endpoint(target, value, handles):
    if target["root"] == "handle":
        if target["handle"] not in handles:
            raise _Unknown("projection_missing_handle")
        value = handles[target["handle"]]
    for key in target.get("path", ()):
        _bounded_items(value)
        kind = type(value)
        if (kind is list or kind is tuple) and type(key) is int:
            try:
                value = value[key]
            except IndexError as error:
                raise _Unknown("projection_missing_path") from error
        elif kind is dict and type(key) is str:
            # Scan exact string keys. Lookup by hash can invoke a hostile key
            # even if the key in this authored path is a plain string.
            for found, child in value.items():
                if type(found) is str and found == key:
                    value = child
                    break
            else:
                if any(type(found) is not str for found in value):
                    raise _Unknown("projection_unsupported_key")
                raise _Unknown("projection_missing_path")
        else:
            raise _Unknown("projection_unsupported_path")
    return value


def _json_state(value, remaining, depth=0):
    if remaining[0] <= 0 or depth > MAX_DEPTH:
        raise _Unknown("projection_value_budget")
    remaining[0] -= 1
    kind = _kind(value)
    if kind in {"NoneType", "bool", "int", "str"} or kind == "float" and math.isfinite(value):
        _value(value, [1], set())
        return value
    if kind == "list":
        return [_json_state(child, remaining, depth + 1) for child in _bounded_items(value)]
    if kind == "dict":
        out = {}
        for key, child in _bounded_items(value).items():
            if type(key) is not str:
                raise _Unknown("projection_unsupported_key")
            _value(key, remaining, set())
            out[key] = _json_state(child, remaining, depth + 1)
        return out
    raise _Unknown("projection_unsupported_state")


def _member_positions(items, query, remaining):
    wanted = _value(query, remaining, set())
    matches, gap = [], None
    for index, item in enumerate(items):
        if type(item) is not type(query):
            continue
        try:
            if _value(item, remaining, set()) == wanted:
                matches.append(index)
        except _Unknown as error:
            gap = error
    return matches, gap


def _selection(relation, projection, value):
    items = _bounded_items(value)
    if relation == "member":
        matches, gap = _member_positions(items, projection["item"], [MAX_NODES])
        if gap is not None and not matches:
            raise gap
        return bool(matches)
    if type(value) is set or type(value) is frozenset:
        raise _Unknown("projection_unordered_container")
    if relation == "order":
        return _json_state(list(items), [MAX_NODES])
    first, first_gap = _member_positions(items, projection["first"], [MAX_NODES])
    second, second_gap = _member_positions(items, projection["second"], [MAX_NODES])
    if first_gap or second_gap:
        raise first_gap or second_gap
    if len(first) > 1 or len(second) > 1:
        raise _Unknown("projection_ambiguous_order")
    return bool(first and second and first[0] < second[0])


def _alias_partition(values):
    representatives, partition = [], []
    for value in values:
        if _kind(value) not in {"list", "tuple", "dict", "set", "frozenset"}:
            raise _Unknown("projection_unsupported_identity")
        label = next((index for index, held in enumerate(representatives) if held is value), None)
        if label is None:
            label = len(representatives)
            representatives.append(value)
        partition.append(label)
    return partition


def _normalized_reading(value):
    """Match the exact JSON value comparison while retaining sequence order."""
    if type(value) is dict:
        return {key: _normalized_reading(value[key]) for key in sorted(value)}
    if type(value) is list:
        return [_normalized_reading(child) for child in value]
    return value


def public_projection(projection, value, handles):
    """Return (reading, dependencies) or raise a bounded observer gap."""
    relation = projection["relation"]
    if relation == "aliases":
        targets = projection["targets"]
    elif relation == "same_identity":
        targets = [projection["target"], projection["other"]]
    else:
        targets = [projection["target"]]
    values = [_endpoint(target, value, handles) for target in targets]
    dependencies = {"endpoint_kinds": [_kind(endpoint) for endpoint in values]}
    if relation in {"same_identity", "aliases"}:
        partition = _alias_partition(values)
        dependencies["alias_partition"] = partition
        reading = partition if relation == "aliases" else partition == [0, 0]
    elif relation == "state":
        reading = _json_state(values[0], [MAX_NODES])
    else:
        reading = _selection(relation, projection, values[0])
    dependencies["reading_sha256"] = _value(_normalized_reading(reading), [MAX_NODES], set()).hex()
    return reading, dependencies


def difference(before, after):
    """A name in equal refers only to its supported, bounded value projection."""
    if type(before) is not _Snapshot or type(after) is not _Snapshot:
        return {"code": "receiver:invalid_snapshot"}
    result = {key: [] for key in ("created", "removed", "changed", "equal", "unobserved")}
    for name in sorted(before.values.keys() | after.values.keys()):
        if name not in before.values or name not in after.values:
            present_before = name in before.values
            unseen = after if present_before else before
            if unseen.gaps:
                result["unobserved"].append({"attribute": name, "reason": "inventory_incomplete"})
            else:
                result["removed" if present_before else "created"].append(name)
                visible = before if present_before else after
                reason = visible.values[name][1]
                if reason:
                    side = "before" if present_before else "after"
                    result["unobserved"].append({"attribute": name, side: reason})
            continue
        old, old_reason = before.values[name]
        new, new_reason = after.values[name]
        if old_reason or new_reason:
            result["unobserved"].append({"attribute": name, "before": old_reason, "after": new_reason})
        else:
            result["equal" if old == new else "changed"].append(name)
    gaps = sorted(set(before.gaps) | set(after.gaps))
    omitted = {k: len(v) - MAX_REPORTED for k, v in result.items() if len(v) > MAX_REPORTED}
    code = "receiver:partial" if gaps or omitted or result["unobserved"] else "receiver:compared"
    return {"code": code, "scope": "stored_attributes_builtin_values", "comparison": "tagged_sha256",
            "excluded": ["identity_and_alias_topology", "computed_and_external_state"],
            **{k: v[:MAX_REPORTED] for k, v in result.items()}, "inventory_gaps": gaps, "omitted_counts": omitted}
