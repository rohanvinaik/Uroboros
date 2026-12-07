"""The second register's entries (docs/BUILD_SPEC.md, 2R unit 9): the forms the measurements of 2026-12-07 show missing, in unit 7's format, in
the register `second`. Rohan, 2026-12-06: "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it
right/afresh". The old lexicon is a cheat sheet for which forms exist; none is copied. Each form is role-neutral (design item 11) and has its own
row in tests/test_gse_code_seed_second.py (ENTRY_TESTS), read through gse_code.read with the seed. Read by gse_code_seed.ENTRIES.

Sources: "curated:<role>" for a form the build chose. The register is "second" (design item 10)."""

from uroboros.gse_code_lexicon import Entry, Operator

REGISTER = "second"


def _entries(words: str, operator: Operator, role: str) -> list[Entry]:
    return [Entry(tuple(form.strip().split()), operator, (f"curated:{role}",), REGISTER) for form in words.split(",")]


ENTRIES: list[Entry] = [
    *_entries("the, an", Operator(None, 0, None, None, "determiner"), "determiner"),
    *_entries("result, output, return value, returned value", Operator(None, 0, None, "prefix", "result_ref"), "result_ref"),
    *_entries("input", Operator(None, 0, None, "prefix", "input_marker"), "input_marker"),
    *_entries("must, should, shall, will, always", Operator(None, 0, None, "prefix", "modal"), "modal"),
    *_entries("never", Operator(None, 0, None, "prefix", "outcome_negation"), "outcome_negation"),
    *_entries("be", Operator(None, 0, None, None, "copula"), "copula"),
    *_entries("exceed, exceeds", Operator("COMPARE", 2, frozenset({1}), "prefix", "verb_comparator"), "verb_comparator"),
    *_entries("number", Operator(None, 0, None, None, "noun"), "noun"),
    *_entries("the code", Operator(None, 0, None, "prefix", "subject"), "subject"),
    *_entries("plus", Operator("ADD", 2, None, "infix", "arithmetic"), "arithmetic"),
    *_entries("minus", Operator("SUB", 2, None, "infix", "arithmetic"), "arithmetic"),
    *_entries("times, multiplied by", Operator("MUL", 2, None, "infix", "arithmetic"), "arithmetic"),
    *_entries("divided by", Operator("DIV", 2, None, "infix", "arithmetic"), "arithmetic"),
    *_entries("rounded down", Operator("ROUND_DOWN", 1, None, "postfix", "rounding"), "rounding"),
    *_entries("the integer part of", Operator("INT_PART", 1, None, "prefix", "rounding"), "rounding"),
]
