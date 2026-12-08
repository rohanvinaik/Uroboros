"""The fixture lexicon for the deterministic reader (docs/BUILD_SPEC.md, 2C unit 7). A test fixture, not Rohan's lexicon: the
shipped entries are unit 15a's (gse_code_seed.ENTRIES). No module of uroboros/ imports this file."""

from uroboros.gse_code_lexicon import Entry, Lexicon, Operator

SOURCE = "curated:fixture"


def _entry(form: str, role: str | None, label: str | None, arity: int, signs, position: str | None, sort: str | None = None) -> Entry:
    if signs is not None:
        signs = frozenset(signs)
    # A word with no role has no operator at all: absence is None, never an Operator of Nones. A type word has a role and a sort.
    bare = role is None and label is None and signs is None and position is None
    operator = None if bare else Operator(label, arity, signs, position, role, sort)
    return Entry(tuple(form.split()), operator, (SOURCE,))


FIXTURE_ENTRIES: tuple[Entry, ...] = (
    _entry("at least", "comparator", "COMPARE", 2, {0, 1}, "prefix"),
    _entry("at most", "comparator", "COMPARE", 2, {-1, 0}, "prefix"),
    _entry("less than", "comparator", "COMPARE", 2, {-1}, "prefix"),
    _entry("under", "comparator", "COMPARE", 2, {-1}, "prefix"),
    _entry("below", "comparator", "COMPARE", 2, {-1}, "prefix"),
    _entry("more than", "comparator", "COMPARE", 2, {1}, "prefix"),
    _entry("greater than", "comparator", "COMPARE", 2, {1}, "prefix"),
    _entry("over", "comparator", "COMPARE", 2, {1}, "prefix"),
    _entry("above", "comparator", "COMPARE", 2, {1}, "prefix"),
    _entry("equal to", "comparator", "COMPARE", 2, {0}, "prefix"),
    _entry("other than", "comparator", "COMPARE", 2, {-1, 1}, "prefix"),
    _entry("or older", "postfix_bound", "COMPARE", 2, {0, 1}, "postfix"),
    _entry("or more", "postfix_bound", "COMPARE", 2, {0, 1}, "postfix"),
    _entry("or fewer", "postfix_bound", "COMPARE", 2, {-1, 0}, "postfix"),
    _entry("or less", "postfix_bound", "COMPARE", 2, {-1, 0}, "postfix"),
    _entry("negative", "sign", "SIGN", 1, {-1}, None),
    _entry("positive", "sign", "SIGN", 1, {1}, None),
    _entry("nonnegative", "sign", "SIGN", 1, {0, 1}, None),
    _entry("through", "range_link", "BETWEEN", 3, {0}, "infix"),
    _entry("to", "range_link", "BETWEEN", 3, None, "infix"),
    _entry("from", "range_from", "BETWEEN", 3, None, "prefix"),
    _entry("between", "range_between", "BETWEEN", 3, None, "prefix"),
    _entry("inclusive", "inclusivity", None, 0, {0}, "postfix"),
    _entry("exclusive", "inclusivity", None, 0, set(), "postfix"),
    _entry("the result is", "outcome", "RETURN", 1, None, "prefix"),
    _entry("returns", "outcome", "RETURN", 1, None, "prefix"),
    _entry("it returns", "outcome", "RETURN", 1, None, "prefix"),
    _entry("raises", "outcome", "RAISE", 1, None, "prefix"),
    _entry("raise", "outcome", "RAISE", 1, None, "prefix"),
    _entry("it raises", "outcome", "RAISE", 1, None, "prefix"),
    _entry("the function raises", "outcome", "RAISE", 1, None, "prefix"),
    _entry("does not raise", "outcome", "RAISE", 1, {-1}, "prefix"),
    _entry("do not raise", "outcome", "RAISE", 1, {-1}, "prefix"),
    _entry("never raises", "outcome", "RAISE", 1, {-1}, "prefix"),
    _entry("never raise", "outcome", "RAISE", 1, {-1}, "prefix"),
    _entry("must not raise", "outcome", "RAISE", 1, {-1}, "prefix"),
    _entry("the function", "subject", None, 0, None, "prefix"),
    _entry("the method", "subject", None, 0, None, "prefix"),
    _entry("it", "subject", None, 0, None, "prefix"),
    _entry("is", "copula", None, 0, None, None),
    _entry("are", "copula", None, 0, None, None),
    _entry("a", "determiner", None, 0, None, None),
    _entry("an", "determiner", None, 0, None, None),
    _entry("the", "determiner", None, 0, None, None),
    _entry("if", "connective", "IMPLIES", 2, None, "infix"),
    _entry("when", "connective", "IMPLIES", 2, None, "infix"),
    _entry("and", "connective", "AND", 2, None, "infix"),
    _entry("or", "connective", "OR", 2, None, "infix"),
    _entry("otherwise", "complement", "OTHERWISE", 1, None, "prefix"),
    _entry("then", "then", None, 0, None, "prefix"),
    _entry("not", "negation", None, 0, None, "prefix"),
    _entry("integer", "type", None, 0, None, None, "int"),
    _entry("integers", "type", None, 0, None, None, "int"),
    _entry("an integer", "type", None, 0, None, None, "int"),
    _entry("string", "type", None, 0, None, None, "str"),
    _entry("strings", "type", None, 0, None, None, "str"),
    _entry("a string", "type", None, 0, None, None, "str"),
)


def fixture_lexicon() -> Lexicon:
    return Lexicon(FIXTURE_ENTRIES)


# 2R unit 2 (docs/BUILD_SPEC.md, Phase 2R): the second register's fixture. Its forms are the real forms of unit 9's table (the lead's
# ruling of 2026-12-07: one second-register fixture, the rows of units 4 to 6 read through it), with the fixture source. "the" and "an"
# are the fixture's first-register determiners already. One row, at least, for each new role and each new label.
SECOND_SOURCE = "curated:fixture-second"


def _second_entry(form: str, label: str | None, arity: int, signs, position: str | None, role: str | None) -> Entry:
    if signs is not None:
        signs = frozenset(signs)
    operator = None if role is None and label is None else Operator(label, arity, signs, position, role)
    return Entry(tuple(form.split()), operator, (SECOND_SOURCE,), register="second")


def _second_forms(forms: str, label: str | None, arity: int, signs, position: str | None, role: str) -> tuple[Entry, ...]:
    return tuple(_second_entry(form.strip(), label, arity, signs, position, role) for form in forms.split(","))


FIXTURE_ENTRIES_SECOND: tuple[Entry, ...] = (
    *_second_forms("result, output, return value, returned value", None, 0, None, "prefix", "result_ref"),
    *_second_forms("input", None, 0, None, "prefix", "input_marker"),
    *_second_forms("must, should, shall, will, always", None, 0, None, "prefix", "modal"),
    *_second_forms("never", None, 0, None, "prefix", "outcome_negation"),
    *_second_forms("be", None, 0, None, None, "copula"),
    *_second_forms("return", "RETURN", 1, None, "prefix", "outcome"),
    *_second_forms("no more than", "COMPARE", 2, {-1, 0}, "prefix", "comparator"),
    *_second_forms("exceed, exceeds", "COMPARE", 2, {1}, "prefix", "verb_comparator"),
    *_second_forms("number", None, 0, None, None, "noun"),
    *_second_forms("the code", None, 0, None, "prefix", "subject"),
    *_second_forms("plus", "ADD", 2, None, "infix", "arithmetic"),
    *_second_forms("minus", "SUB", 2, None, "infix", "arithmetic"),
    *_second_forms("times, multiplied by", "MUL", 2, None, "infix", "arithmetic"),
    *_second_forms("divided by", "DIV", 2, None, "infix", "arithmetic"),
    *_second_forms("rounded down", "ROUND_DOWN", 1, None, "postfix", "rounding"),
    *_second_forms("the integer part of", "INT_PART", 1, None, "prefix", "rounding"),
)


def fixture_lexicon_second() -> Lexicon:
    return Lexicon(FIXTURE_ENTRIES + FIXTURE_ENTRIES_SECOND)


# 2M unit 14 (docs/BUILD_SPEC.md, Phase 2M): the third register's fixture. Its forms are the mechanism's test forms, not unit 15's entries:
# one row for each new role and each new label (the lead's decision, 2026-12-08: ADJOIN and INCREMENT, ADD staying arithmetic plus).
THIRD_SOURCE = "curated:fixture-third"


def _third(form: str, label: str, role: str) -> Entry:
    return Entry(tuple(form.split()), Operator(label, 1, None, "prefix", role), (THIRD_SOURCE,), register="third")


FIXTURE_ENTRIES_THIRD: tuple[Entry, ...] = (
    _third("holds", "HOLD", "holder"),
    _third("stores", "STORE", "state_verb"),
    _third("appends", "STORE", "state_verb"),
    _third("removes", "REMOVE", "state_verb"),
    _third("adds", "INCREMENT", "state_verb"),
    _third("starts", "START", "initially"),
    _third("does not change", "KEEP", "state_verb"),
    # The structural words of its sentences, read by role (the reader hard-codes no English word).
    *(Entry((word,), Operator(None, 0, None, None, role), (THIRD_SOURCE,), register="third") for word, role in (
        ("under", "container"), ("to", "destination"), ("onto", "destination"), ("into", "destination"), ("first", "ordinal"),
        ("stored", "stored"), ("empty", "empty_state"), ("anything", "everything"), ("the number of", "quantity"))),
    _third("is stored", "MEMBER", "membership"),
    _third("is absent", "ABSENT", "membership"),
)


def fixture_lexicon_third() -> Lexicon:
    return Lexicon(FIXTURE_ENTRIES + FIXTURE_ENTRIES_THIRD)
