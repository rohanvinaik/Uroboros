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
