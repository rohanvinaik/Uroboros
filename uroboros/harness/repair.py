"""Candidate-scoped repair memory; pure, with no correctness or routing decisions.

Frozen interfaces for ``docs/AUTONOMOUS_BUILD.md``:

``candidate_key(candidate) -> str``
    The identity shared by repair memory and the caller's repeat guard. Two whole JSON
    replies are identical exactly when these keys match. Object-key order is immaterial;
    list order, every cell, and scalar types participate. In particular ``True``, ``1``,
    and ``1.0`` differ, as do ``-0.0`` and ``0.0``. Only built-in JSON values are accepted;
    tuples, non-string keys, nonfinite floats, subclasses, and cycles are refused. This
    is reply identity, not Python equality, semantic program equivalence, or the
    predicate-domain projection owned by ``semantics.predicates.canonical``.

``remember(memory, basis, candidate, record) -> dict``
    Return independent memory containing this candidate's latest substantive record.
    ``memory`` is ``None``, ``{}``, or a memory this module returned. ``basis`` is an
    opaque nonempty string supplied by the caller; it covers the contract and dependency
    state while excluding the target's generated cells. ``candidate`` is the whole JSON
    reply. ``record`` is a JSON object with a nonempty string ``ending``.
    Changing basis clears the old records. ``bad_reply:repeated`` never replaces a
    substantive record and never creates one. The caller retains that current routing
    event separately.

``recall(memory, basis, candidate) -> dict | None``
    Return an independent copy of the substantive record for this exact whole candidate
    and basis, or ``None`` when no such record exists. Identity is ``candidate_key``.

``rejected_candidates(memory, basis) -> list`` validates restored memory and returns
    only candidates whose recorded judgment is code_wrong. An unresolved terminal
    observation can be retained without becoming an exclusion.

The serializable memory shape is ``{"format": "uroboros.repair-memory/1", "basis":
str, "records": {canonical_candidate_json: repair_record}}``. Values are deep-copied
on input and output. Nothing interprets observations, missing fields, witnesses, or
measurement availability; every recorded field keeps the meaning its producer gave it.
The line owns persistence and rendering. Derived intent tests remain the contract's
accumulated executable constraints.

Contract breaches raise ``ValueError`` with a named code: ``repair_basis_invalid``,
``repair_candidate_invalid``, ``repair_record_invalid``, or ``repair_memory_invalid``.
Malformed same-basis memory is never treated as empty. Memory under another basis is
discarded without making a claim about its records.
"""

from __future__ import annotations

import copy
import json
import math
from typing import Literal, TypedDict, cast

from .decisions import REPEATED

FORMAT: Literal["uroboros.repair-memory/1"] = "uroboros.repair-memory/1"

type JSONValue = None | bool | int | float | str | list[JSONValue] | dict[str, JSONValue]
type RepairRecord = dict[str, JSONValue]


class RepairMemory(TypedDict):
    """The persisted envelope; record contents retain their producer's JSON schema."""

    format: Literal["uroboros.repair-memory/1"]
    basis: str
    records: dict[str, RepairRecord]


def _json_value(value: object) -> bool:
    """Whether a candidate consists of JSON values without implicit tuple/key coercion."""
    if value is None or type(value) in (str, bool, int):
        return True
    if type(value) is float:
        return math.isfinite(value)
    if type(value) is list:
        return all(_json_value(item) for item in value)
    if type(value) is dict:
        return all(type(key) is str and _json_value(item) for key, item in value.items())
    return False


def candidate_key(candidate: object) -> str:
    """Canonical identity of the entire reply, preserving JSON types and array order."""
    try:
        if not _json_value(candidate):
            raise ValueError("not_json")
        return json.dumps(candidate, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise ValueError("repair_candidate_invalid") from None


def _basis(basis: str) -> None:
    """Reject an absent identity before it can authorize evidence reuse."""
    if not isinstance(basis, str) or not basis:
        raise ValueError("repair_basis_invalid")


def _record(record: object, error: str) -> RepairRecord:
    """Validate only the JSON envelope and named ending, never the evidence's meaning."""
    try:
        if type(record) is not dict or not _json_value(record):
            raise ValueError("not_json_object")
        ending = record.get("ending")
        if type(ending) is not str or not ending:
            raise ValueError("no_ending")
        # Check the persistence boundary too (for example, an integer beyond the
        # interpreter's configured decimal serialization limit is not persistable).
        json.dumps(record, allow_nan=False)
    except (TypeError, ValueError, RecursionError):
        raise ValueError(error) from None
    return cast(RepairRecord, record)


def _records(memory: object, basis: str) -> dict[str, RepairRecord]:
    """Read same-basis substantive records; unrelated memory supplies no observations."""
    if memory is None:
        return {}
    if type(memory) is not dict:
        raise ValueError("repair_memory_invalid")
    if not memory:
        return {}
    if memory.get("basis") != basis:
        return {}
    records = memory.get("records")
    if memory.get("format") != FORMAT or type(records) is not dict:
        raise ValueError("repair_memory_invalid")
    for key, record in records.items():
        if type(key) is not str:
            raise ValueError("repair_memory_invalid")
        if _record(record, "repair_memory_invalid")["ending"] == REPEATED:
            raise ValueError("repair_memory_invalid")
        try:
            if candidate_key(json.loads(key)) != key:
                raise ValueError("not_canonical")
        except (TypeError, ValueError, RecursionError):
            raise ValueError("repair_memory_invalid") from None
    return cast(dict[str, RepairRecord], records)


def remember(memory: object, basis: str, candidate: object, record: object) -> RepairMemory:
    """Retain this exact candidate's substantive evidence without changing either input."""
    _basis(basis)
    key = candidate_key(candidate)
    checked = _record(record, "repair_record_invalid")
    records = copy.deepcopy(_records(memory, basis))
    if checked["ending"] != REPEATED:
        records[key] = copy.deepcopy(checked)
    return {"format": FORMAT, "basis": basis, "records": records}


def recall(memory: object, basis: str, candidate: object) -> RepairRecord | None:
    """Return only this candidate's recorded diagnosis, independently copied, or absence."""
    _basis(basis)
    key = candidate_key(candidate)
    return copy.deepcopy(_records(memory, basis).get(key))


def rejected_candidates(memory: object, basis: str) -> list:
    """Restore warranted exclusions only; unknown diagnoses remove no candidates."""
    _basis(basis)
    return [json.loads(key) for key, record in _records(memory, basis).items() if record.get("judgment") == "code_wrong"]
