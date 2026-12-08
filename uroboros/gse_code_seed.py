"""The first lexicon's entries (docs/BUILD_SPEC.md, 2C unit 15a): the forms the reader ships with, in the format of unit 7. Rohan,
2026-12-06: "You can bootstrap from the old one, use it as a "cheat sheet", but the point is to build it right/afresh. So, both,
essentially". The old lexicon (`git show d0973f54:uroboros/semantics/lexicon.py`) chose which forms to cover; each entry here is derived
for the intent language as it is now, and each has its own test in tests/test_gse_code_seed.py (ENTRY_TESTS). The first register is these
entries; the second (2R unit 9, Rohan's "yes please", 2026-12-07) is gse_code_seed_second.ENTRIES, appended here; the third (Phase 2M, unit 15) is gse_code_seed_third.ENTRIES, appended after it. Read by gse_code_lexicon.seed().

Sources: "curated:<role>" for a form the build chose; "stdlib:builtins.<sort>" for a type word (the sort it stands for)."""

from uroboros.gse_code_lexicon import Entry, Operator
from uroboros.gse_code_seed_second import ENTRIES as SECOND_ENTRIES
from uroboros.gse_code_seed_third import ENTRIES as THIRD_ENTRIES

SIGN_SETS = {"lt": frozenset({-1}), "le": frozenset({-1, 0}), "gt": frozenset({1}), "ge": frozenset({0, 1}),
             "eq": frozenset({0}), "ne": frozenset({-1, 1})}
BOTH_ENDS = frozenset({0})
NO_ENDS = frozenset()


def _forms(words: str) -> list[tuple[str, ...]]:
    return [tuple(form.split()) for form in words.split(",")]


def _entries(words: str, operator: Operator, source: str) -> list[Entry]:
    return [Entry(form, operator, (source,)) for form in _forms(words)]


def _comparators(words: str, signs: str, position: str, role: str) -> list[Entry]:
    operator = Operator("COMPARE", 2, SIGN_SETS[signs], position, role)
    return _entries(words, operator, f"curated:{role}")


COMPARATORS: list[Entry] = [
    *_comparators("at least, at or above, at or over, no less than, no fewer than, no lower than", "ge", "prefix", "comparator"),
    *_comparators("at most, at or below, at or under, no more than, no greater than, no higher than, up to, up to and including", "le", "prefix", "comparator"),
    *_comparators("less than, fewer than, lower than, smaller than, below, under, up to but not including, up to but excluding", "lt", "prefix", "comparator"),
    *_comparators("more than, greater than, higher than, larger than, above, over", "gt", "prefix", "comparator"),
    *_comparators("exactly, equal to", "eq", "prefix", "comparator"),
    *_comparators("other than, not equal to, different from", "ne", "prefix", "comparator"),
]

POSTFIX_BOUNDS: list[Entry] = [
    *_comparators("or more, or greater, or higher, or larger, or above, or over", "ge", "postfix", "postfix_bound"),
    *_comparators("or less, or fewer, or lower, or smaller, or below, or under", "le", "postfix", "postfix_bound"),
]

SIGNS: list[Entry] = [
    *_entries("negative", Operator("SIGN", 1, SIGN_SETS["lt"], None, "sign"), "curated:sign"),
    *_entries("positive", Operator("SIGN", 1, SIGN_SETS["gt"], None, "sign"), "curated:sign"),
    *_entries("nonnegative", Operator("SIGN", 1, SIGN_SETS["ge"], None, "sign"), "curated:sign"),
    *_entries("nonpositive", Operator("SIGN", 1, SIGN_SETS["le"], None, "sign"), "curated:sign"),
    *_entries("nonzero", Operator("SIGN", 1, SIGN_SETS["ne"], None, "sign"), "curated:sign"),
    *_entries("non-negative", Operator("SIGN", 1, SIGN_SETS["ge"], None, "sign"), "curated:sign"),
    *_entries("non-positive", Operator("SIGN", 1, SIGN_SETS["le"], None, "sign"), "curated:sign"),
    *_entries("non-zero", Operator("SIGN", 1, SIGN_SETS["ne"], None, "sign"), "curated:sign"),
]

RANGES: list[Entry] = [
    *_entries("through, thru", Operator("BETWEEN", 3, BOTH_ENDS, "infix", "range_link"), "curated:range_link"),
    *_entries("to, until, till", Operator("BETWEEN", 3, None, "infix", "range_link"), "curated:range_link"),
    *_entries("from", Operator("BETWEEN", 3, None, "prefix", "range_from"), "curated:range_from"),
    *_entries("between", Operator("BETWEEN", 3, None, "prefix", "range_between"), "curated:range_between"),
    *_entries("inclusive, both inclusive", Operator(None, 0, BOTH_ENDS, "postfix", "inclusivity"), "curated:inclusivity"),
    *_entries("exclusive, both exclusive", Operator(None, 0, NO_ENDS, "postfix", "inclusivity"), "curated:inclusivity"),
]

OUTCOMES: list[Entry] = [
    *_entries("the result is, returns, return, it returns, the function returns",
              Operator("RETURN", 1, None, "prefix", "outcome"), "curated:outcome"),
    *_entries("raises, raise, it raises, the function raises",
              Operator("RAISE", 1, None, "prefix", "outcome"), "curated:outcome"),
    *_entries("does not raise, do not raise, never raises, never raise, must not raise",
              Operator("RAISE", 1, SIGN_SETS["lt"], "prefix", "outcome"), "curated:outcome"),
]

SUBJECTS: list[Entry] = _entries("the function, the method, it", Operator(None, 0, None, "prefix", "subject"), "curated:subject")
COPULAS: list[Entry] = _entries("is, are", Operator(None, 0, None, None, "copula"), "curated:copula")
DETERMINERS: list[Entry] = _entries("a", Operator(None, 0, None, None, "determiner"), "curated:determiner")

CONNECTIVES: list[Entry] = [
    *_entries("if, when, whenever", Operator("IMPLIES", 2, None, "infix", "connective"), "curated:connective"),
    *_entries("and", Operator("AND", 2, None, "infix", "connective"), "curated:connective"),
    *_entries("or", Operator("OR", 2, None, "infix", "connective"), "curated:connective"),
]

COMPLEMENTS: list[Entry] = _entries("otherwise, anything else, any other, everything else",
                                    Operator("OTHERWISE", 1, None, "prefix", "complement"), "curated:complement")
THEN: list[Entry] = _entries("then", Operator(None, 0, None, "prefix", "then"), "curated:then")
NEGATION: list[Entry] = _entries("not", Operator(None, 0, None, "prefix", "negation"), "curated:negation")


def _types() -> list[Entry]:
    nouns = (
        ("integer", "int"), ("string", "str"), ("boolean", "bool"), ("float", "float"), ("list", "list"), ("tuple", "tuple"),
        ("dict", "dict"), ("set", "set"), ("frozenset", "frozenset"),
    )
    entries: list[Entry] = []
    for noun, sort in nouns:
        operator = Operator(None, 0, None, None, "type", sort)
        article = "an" if noun[0] in "aeiou" else "a"
        for form in (noun, noun + "s", f"{article} {noun}"):
            entries.append(Entry(tuple(form.split()), operator, (f"stdlib:builtins.{sort}",)))
    return entries


TYPES: list[Entry] = _types()

ENTRIES: tuple[Entry, ...] = (
    *COMPARATORS, *POSTFIX_BOUNDS, *SIGNS, *RANGES, *OUTCOMES, *SUBJECTS, *COPULAS, *DETERMINERS, *CONNECTIVES,
    *COMPLEMENTS, *THEN, *NEGATION, *TYPES,
    *SECOND_ENTRIES, *THIRD_ENTRIES,
)
