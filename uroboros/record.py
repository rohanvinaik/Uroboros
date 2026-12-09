"""The run record: the return path, a JSONL file per run (docs/BUILD_SPEC.md, L7, the record.py row; docs/SEMANTIC_COMPUTER.md,
The source table, Run record, and The controller's moves, repeated_request; rulings, prompt 235 and the 2026-12-04
answers on authority).

Frozen interface (L7, unit 3):
    Entry(seq, kind, payload): kind is one of KINDS; payload is a JSON object.
    Record(path, entries): path is the run.jsonl file; entries are in append order.
    open_record(directory) -> Record: creates directory/run.jsonl. An existing non-empty run.jsonl is refused with
        FileExistsError: a record is never overwritten.
    append(record, kind, payload) -> Entry: validates first, then writes one JSON line and flushes. A refused payload
        writes nothing. The payload is kept as its JSON form, so memory matches the file.
    digest(text) -> str: the sha256 hex of the UTF-8 text.
    is_repeated(record, request_digest, state_digest) -> bool: True iff an earlier "request" entry has the same
        request_digest and state_digest. Call it before appending the current request, or the current request matches
        itself.
    answers(record) -> tuple[dict, ...]: every "answer" payload, in order.

Lead's decisions (not rulings of Rohan's):
    - A "request" payload must carry string request_digest and state_digest (is_repeated reads them).
    - An "answer" payload must carry authority, "person" or "operator" (the teacher's authority, SEMANTIC_COMPUTER, The
      teacher), and rival_ids, a non-empty list of strings: the rivals it settles. Else append refuses it with ValueError.
    - seq is the 0-based index in the record.

Standard library only.
"""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

KINDS: tuple[str, ...] = (
    "ceiling",
    "examples",
    "move",
    "confirmation",
    "closure",
    "proposal",
    "doubt",
    "request",
    "reply",
    "compile",
    "outside",
    "observation",
    "standing",
    "survivor",
    "conflict",
    "measurement",
    "question",
    "answer",
    "admission",
    "start_from",
    "fault",
)
AUTHORITIES: tuple[str, ...] = ("person", "operator")
FILE_NAME = "run.jsonl"


@dataclass(frozen=True)
class Entry:
    seq: int
    kind: str
    payload: dict


@dataclass
class Record:
    path: Path
    entries: list[Entry]


def open_record(directory: Path) -> Record:
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / FILE_NAME
    if path.exists() and path.stat().st_size > 0:
        raise FileExistsError(f"a run record already exists at {path}; a record is never overwritten")
    path.touch(exist_ok=True)
    return Record(path, [])


def append(record: Record, kind: str, payload: dict) -> Entry:
    if kind not in KINDS:
        raise ValueError(f"unknown record kind: {kind}")
    _validate(kind, payload)
    seq = len(record.entries)
    line = json.dumps({"seq": seq, "kind": kind, "payload": payload}, sort_keys=True)
    entry = Entry(seq, kind, json.loads(line)["payload"])
    with record.path.open("a", encoding="utf-8") as handle:
        handle.write(line + "\n")
        handle.flush()
    record.entries.append(entry)
    return entry


def _validate(kind: str, payload: dict) -> None:
    if not isinstance(payload, dict):
        raise ValueError(f"a {kind} payload is a JSON object, got {type(payload).__name__}")
    if kind == "request":
        _require_strings(payload, ("request_digest", "state_digest"), kind)
    if kind == "answer":
        _validate_answer(payload)


def _require_strings(payload: dict, keys: tuple[str, ...], kind: str) -> None:
    for key in keys:
        if not isinstance(payload.get(key), str):
            raise ValueError(f"a {kind} payload needs a string {key}")


def _validate_answer(payload: dict) -> None:
    if payload.get("authority") not in AUTHORITIES:
        raise ValueError(f"an answer's authority is one of {AUTHORITIES}, got {payload.get('authority')!r}")
    rival_ids = payload.get("rival_ids")
    if not isinstance(rival_ids, list) or not rival_ids or not all(isinstance(r, str) for r in rival_ids):
        raise ValueError("an answer names the rival ids it settles: a non-empty list of strings")


def digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def is_repeated(record: Record, request_digest: str, state_digest: str) -> bool:
    return any(
        entry.kind == "request"
        and entry.payload["request_digest"] == request_digest
        and entry.payload["state_digest"] == state_digest
        for entry in record.entries
    )


def answers(record: Record) -> tuple[dict, ...]:
    return tuple(entry.payload for entry in record.entries if entry.kind == "answer")
