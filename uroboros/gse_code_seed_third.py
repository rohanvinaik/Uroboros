"""The third register's entries (docs/BUILD_SPEC.md, Phase 2M unit 15): the forms the state grammar of gse_code_state reads, in unit 7's format, in
the register `third`. Rohan, 2026-12-06: "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it
right/afresh". Each form is role-neutral (no word of any problem's domain) and has its own row in tests/test_gse_code_seed_third.py
(ENTRY_TESTS), read through gse_code.read with the seed and the third register named. Read by gse_code_seed.ENTRIES.

Sources: "curated:<role>" for a form the build chose. The register is "third" (design item 12).

The structural words (under, to, onto, into, first, stored, empty, anything) are read by their role (unit 14): container, destination,
ordinal, stored, empty_state, everything; "the number of" is quantity, and the membership forms (is stored, is present, is in; is absent, is not
stored, is not present, is not in) carry the labels MEMBER and ABSENT. "adds" is one entry: the grammar reads it as an increment on a counter role
and an adjoin on a set role. Not entered, left for the held-out evaluation to measure: "by", "changes nothing", "leaves ... unchanged", "without
removing it" (tests/test_gse_code_seed_third.py, NOT_ENTERED). The verb labels are unit 14's: HOLD, STORE, REMOVE, INCREMENT, ADJOIN, START, KEEP; ADD is the
arithmetic plus and is no state label (the lead's decision, 2026-12-08)."""

from uroboros.gse_code_lexicon import Entry, Operator

REGISTER = "third"


def _entries(words: str, operator: Operator, role: str) -> list[Entry]:
    return [Entry(tuple(form.strip().split()), operator, (f"curated:{role}",), REGISTER) for form in words.split(",")]


def _verb(words: str, label: str, role: str) -> list[Entry]:
    return _entries(words, Operator(label, 1, None, "prefix", role), role)


def _word(words: str, role: str) -> list[Entry]:
    return _entries(words, Operator(None, 0, None, None, role), role)


ENTRIES: list[Entry] = [
    *_verb("holds, contains", "HOLD", "holder"),
    *_verb("stores, puts, records", "STORE", "state_verb"),
    *_verb("removes, deletes, drops", "REMOVE", "state_verb"),
    *_verb("adds", "INCREMENT", "state_verb"),
    *_verb("appends", "STORE", "state_verb"),
    *_verb("starts, is created", "START", "initially"),
    *_verb("does not change", "KEEP", "state_verb"),
    *_word("under", "container"),
    *_word("to, onto, into", "destination"),
    *_word("first", "ordinal"),
    *_word("stored", "stored"),
    *_word("empty", "empty_state"),
    *_word("anything", "everything"),
    *_verb("is stored, is present, is in", "MEMBER", "membership"),
    *_verb("is absent, is not stored, is not present, is not in", "ABSENT", "membership"),
    *_word("the number of", "quantity"),
]
