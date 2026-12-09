"""The reader's lexicon (docs/BUILD_SPEC.md, 2C unit 7): forms to entries, after GSE's lexicon lookup. The longest form at a
position wins; multiword forms are first-class; a word's operator metadata is its label, arity, sign set and position. No
word-scale decomposition: nothing in this phase reads one. The labels and roles are what the intent language can state.

Frozen interface (2C unit 7, pure):
    POSITIONS, LABELS, ROLES, REGISTERS: the closed sets below. The third register (Phase 2M, unit 14) adds the labels HOLD, STORE, REMOVE,
        ADJOIN (a set's adjoin), INCREMENT (a counter's increment), START and KEEP, and the roles state_verb, holder and initially, and the structural words of its sentences: container (under), destination (to), ordinal (first), stored, empty_state (empty), everything (anything), membership (is stored, is absent: the labels MEMBER and ABSENT) and quantity (the number of); ADD stays
        arithmetic plus (the lead's decision, 2026-12-08).
    Operator(label, arity, signs, position, role, sort=None): frozen. label is one of LABELS or None; signs is a frozenset of {-1, 0, 1} or
        None; sort is a name of values.SORTS or None: a type word (role "type") names the sort it stands for ("integer" is "int").
    Entry(form, operator, sources, register="first"): frozen. form is a tuple of lowercase words; operator may be None.
    Lexicon(entries): ValueError for two entries with one form and register, a label, role, sign, position or register outside its
        set, or a source id with no known prefix.
    Lexicon.lookup(words, start, registers) -> (Entry, length) | None: the longest form at start within the registers named.
    Lexicon.lookup_all(words, start, registers) -> (entries, length) | None: every entry of that longest form within the registers
        (2L unit 5a: a token whose surface has several entries is ambiguous).
    Lexicon.root() -> str: the Merkle root over canonical(entry), in form order (then register): leaves are sha256 of the canonical
        text, a pair is sha256 of its two hex digests joined, an odd one is carried up; the empty lexicon's root is sha256(b"").
    canonical(entry) -> str: sorted-key JSON; sign sets as sorted lists.
    seed() -> Lexicon: the shipped entries (gse_code_seed.ENTRIES, empty until unit 15a).
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass

from uroboros import values

POSITIONS: tuple[str, ...] = ("prefix", "postfix", "infix")
LABELS: tuple[str, ...] = ("COMPARE", "BETWEEN", "SIGN", "RETURN", "RAISE", "IMPLIES", "OTHERWISE", "AND", "OR",
                        "ADD", "SUB", "MUL", "DIV", "ROUND_DOWN", "INT_PART",
                        "HOLD", "STORE", "REMOVE", "ADJOIN", "INCREMENT", "START", "KEEP", "MEMBER", "ABSENT")
ROLES: tuple[str, ...] = (
    "comparator", "postfix_bound", "sign", "range_link", "range_from", "range_between", "inclusivity", "outcome", "connective",
    "complement", "then", "negation", "type", "subject", "copula", "determiner",
    "modal", "result_ref", "input_marker", "outcome_negation", "verb_comparator", "noun", "arithmetic", "rounding",
    "state_verb", "holder", "initially",
    "container", "destination", "ordinal", "stored", "empty_state", "everything", "membership", "quantity",
)
REGISTERS: tuple[str, ...] = ("first", "second", "third")
SOURCE_PREFIXES: tuple[str, ...] = ("curated:", "stdlib:", "brief-reader", "gse:")
SIGNS: frozenset[int] = frozenset({-1, 0, 1})


@dataclass(frozen=True)
class Operator:
    label: str | None
    arity: int
    signs: frozenset[int] | None
    position: str | None
    role: str | None
    sort: str | None = None


@dataclass(frozen=True)
class Entry:
    form: tuple[str, ...]
    operator: Operator | None
    sources: tuple[str, ...]
    register: str = "first"


@dataclass(frozen=True)
class Lexicon:
    entries: tuple[Entry, ...]

    def __post_init__(self) -> None:
        seen: set[tuple[tuple[str, ...], str]] = set()
        for entry in self.entries:
            _check_entry(entry)
            key = (entry.form, entry.register)
            if key in seen:
                raise ValueError(f"two entries for the form {' '.join(entry.form)!r} in register {entry.register!r}")
            seen.add(key)

    def lookup(self, words: tuple[str, ...], start: int, registers: tuple[str, ...]) -> tuple[Entry, int] | None:
        best: tuple[Entry, int] | None = None
        for entry in self.entries:
            if entry.register not in registers:
                continue
            length = len(entry.form)
            if tuple(words[start:start + length]) != entry.form:
                continue
            if best is None or length > best[1]:
                best = (entry, length)
        return best

    def lookup_all(self, words: tuple[str, ...], start: int, registers: tuple[str, ...]) -> tuple[tuple[Entry, ...], int] | None:
        """Every entry of the longest form at start within the registers named (2L unit 5a: an ambiguous token has several)."""
        found = self.lookup(words, start, registers)
        if found is None:
            return None
        length = found[1]
        entries = tuple(e for e in self.entries if e.register in registers and len(e.form) == length
                        and tuple(words[start:start + length]) == e.form)
        return entries, length

    def root(self) -> str:
        ordered = sorted(self.entries, key=lambda e: (e.form, e.register))
        level = [_digest(canonical(entry)) for entry in ordered]
        if not level:
            return _digest("")
        while len(level) > 1:
            paired = [_digest(level[i] + level[i + 1]) for i in range(0, len(level) - 1, 2)]
            if len(level) % 2:
                paired.append(level[-1])
            level = paired
        return level[0]


def canonical(entry: Entry) -> str:
    operator = entry.operator
    if operator is None:
        operator_data = None
    else:
        operator_data = {
            "label": operator.label,
            "arity": operator.arity,
            "signs": None if operator.signs is None else sorted(operator.signs),
            "position": operator.position,
            "role": operator.role,
            "sort": operator.sort,
        }
    data = {
        "form": list(entry.form),
        "operator": operator_data,
        "sources": list(entry.sources),
        "register": entry.register,
    }
    return json.dumps(data, sort_keys=True, separators=(",", ":"))


def seed() -> Lexicon:
    from uroboros import gse_code_seed

    return Lexicon(gse_code_seed.ENTRIES)


def _digest(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _check_entry(entry: Entry) -> None:
    if entry.register not in REGISTERS:
        raise ValueError(f"register {entry.register!r} is not one of {REGISTERS}")
    for source in entry.sources:
        if not source.startswith(SOURCE_PREFIXES):
            raise ValueError(f"source {source!r} has no known prefix")
    operator = entry.operator
    if operator is None:
        return
    if operator.label is not None and operator.label not in LABELS:
        raise ValueError(f"label {operator.label!r} is not one of {LABELS}")
    if operator.role is not None and operator.role not in ROLES:
        raise ValueError(f"role {operator.role!r} is not one of {ROLES}")
    if operator.position is not None and operator.position not in POSITIONS:
        raise ValueError(f"position {operator.position!r} is not one of {POSITIONS}")
    if operator.sort is not None and operator.sort not in values.SORTS:
        raise ValueError(f"sort {operator.sort!r} is not one of {values.SORTS}")
    if operator.signs is not None and not operator.signs <= SIGNS:
        raise ValueError(f"signs {sorted(operator.signs)} are outside {sorted(SIGNS)}")
