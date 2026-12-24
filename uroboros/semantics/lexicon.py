"""uroboros.semantics.lexicon — L1, forms to decompositions over the CODE basis (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; ``position`` and ``role`` added with the integrator, 2026-11-12):

Entry       ``Entry(form, decomposition, operator, sources)``: ``form`` a tuple of lowercase words (multiword forms are
            first-class, e.g. ``("at", "least")``); ``decomposition`` ``{prime: Value}`` over ``basis``, word-scale
            meaning only, used for similarity and never read by the grammar; ``operator`` an ``Operator`` or None (a
            word the grammar reads as the word it is); ``sources`` a tuple of source ids (``"curated:<note>"``,
            ``"stdlib:<qualname>"``, ``"brief-reader"``, ``"gse:<entry id>"``). A hard source assertion is never
            overridden.
Operator    ``Operator(label, arity, signs, position, role)``, the entry's sentence-scale facts: ``label`` an
            ``operators.OPERATIONS`` key, or None for a word with a sentence role but no operation of its own (NOT
            stays a sign, never an operator); ``arity`` its operand count; ``signs`` a sign set: for a comparator or a
            sign word its disjunctive truth set (``frozenset({0, 1})`` for "at least"), for a range or inclusivity word
            the sign it adds to each end (``frozenset({0})``: SAME joins, the end is included; ``frozenset()``: it is
            not), else None (unstated); ``position`` where it stands: ``"prefix"`` · ``"postfix"`` · ``"infix"`` · None;
            ``role`` its role in the sentence (below), or None.
Lexicon     ``Lexicon(entries)``: ``lookup(words, start) -> (Entry, length) | None`` by longest match from ``start``;
            ``root() -> str`` the Merkle root over the entries' canonical JSON, changing iff an entry changes;
            ``basis`` the ``basis.FINGERPRINT`` it was built against.
REGISTERS                        the registers read beyond the first, in the order they land; ``registers(frame)``
                                 those a reading's frame names (``frame["registers"]``), every one built when it names
                                 none, the first register alone for ``()``.
seed() -> Lexicon                the shipped lexicon: the brief reader's register (comparators, postfix bounds, range
                                 links, signs, quantifiers, outcomes, connectives), the operators, and the datum and
                                 action words, each with its sources.

The roles, the first register's (``parse.role`` reads them, and only them):

    comparator      COMPARE, arity 2, ``signs`` the truth set; prefix before its constant ("at least 65"), postfix after
                    it ("65 or older"). "other than" is COMPARE {-1, +1}
    sign            SIGN, arity 1, ``signs`` its comparison with zero ("negative" {-1})
    range_link      BETWEEN, infix between two constants; ``signs`` {0} when it states both ends included ("through"),
                    None when it does not ("to", "-", "until")
    range_from      BETWEEN, prefix: a range whose link follows ("from 0 to 12")
    range_between   BETWEEN, prefix: a range linked by "and" ("between 0 and 12")
    inclusivity     no operation, postfix: ``signs`` {0} ("inclusive") or {} ("exclusive")
    quantifier      EVERY, EACH or ANY (adds nothing), or NO (refused)
    indefinite      no operation ("some", "something", "several"; refused)
    count           no operation ("both"; its number is the grammar's, since the lexicon holds no cardinal)
    complement      OTHERWISE, prefix: what the earlier rules leave ("anything else", "any other")
    outcome         RETURN or RAISE; prefix and arity 1 when it names its own subject ("the function raises"), infix
                    and arity 2 when it follows one ("is refused with")
    connective      IMPLIES (if, when), OTHERWISE (otherwise, else), AND, OR; UNLESS and EXCEPT, whose scope the first
                    register does not read ("only if" is UNLESS, "but" EXCEPT)
    then            no operation, prefix
    negation        no operation, prefix: "not", folded into its operand's sign

The first register is ported from ``uroboros.harness.brief.LEXICON``, one Entry per form, source ``brief-reader``.
The datum and action words follow (``curated:`` and ``stdlib:`` sources), with no operator. Every decomposition is
over code-basis/1, keyed by primes: a bipolar pole by its own name (``{"LESS": POSITIVE}``), a quantifier by
``basis.level("QUANTITY", level)``. A comparator decomposes into its truth set's relation poles: LESS, SAME and
GREATER are a comparison's three signs ("at most" is LESS with SAME), and "!=" is OTHER.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json

from uroboros.semantics import basis

# ── Shapes ───────────────────────────────────────────────────────────────────────────────────────────────────────────


@dataclasses.dataclass(frozen=True)
class Operator:
    label: str | None
    arity: int
    signs: frozenset | None = None
    position: str | None = None
    role: str | None = None


@dataclasses.dataclass(frozen=True)
class Entry:
    form: tuple
    decomposition: dict
    operator: Operator | None
    sources: tuple


POSITIONS = ("prefix", "postfix", "infix")
# The registers read beyond the first (the brief reader's), in the order they land (docs/ARCHITECTURE.md, item 11). A
# reading's frame may name the ones it reads (``frame["registers"]``); with none named it reads every one built, and
# with ``()`` it is the first register alone, exactly the brief reader.
REGISTERS = ("two_inputs", "domains", "arithmetic", "apply", "transforms", "discourse")


def registers(frame: dict) -> frozenset:
    """The registers a frame reads: those it names, or every one built (pure)."""
    named = frame.get("registers") if isinstance(frame, dict) else None
    return frozenset(REGISTERS if named is None else named)


def canonical(entry: Entry) -> str:
    """An entry's canonical JSON: sorted keys, sign sets as sorted lists (pure)."""
    op = entry.operator
    return json.dumps(
        {
            "form": list(entry.form),
            "decomposition": {prime: sorted(value) for prime, value in entry.decomposition.items()},
            "operator": None
            if op is None
            else {"label": op.label, "arity": op.arity, "signs": None if op.signs is None else sorted(op.signs), "position": op.position, "role": op.role},
            "sources": list(entry.sources),
        },
        sort_keys=True,
        separators=(",", ":"),
    )


def _merkle(leaves: list) -> str:
    """The Merkle root of hex leaf digests: pairs hashed upward, an odd one carried up unchanged (pure)."""
    level = leaves or [hashlib.sha256(b"").hexdigest()]
    while len(level) > 1:
        level = [hashlib.sha256((level[k] + level[k + 1]).encode()).hexdigest() if k + 1 < len(level) else level[k] for k in range(0, len(level), 2)]
    return level[0]


class Lexicon:
    """Entries indexed by their first word, longest form first; a form appears once."""

    def __init__(self, entries: list):
        self.entries = tuple(entries)
        self.basis = basis.FINGERPRINT
        self._first: dict = {}
        seen: set = set()
        for entry in self.entries:
            form = entry.form
            if not (isinstance(form, tuple) and form and all(isinstance(w, str) and w and w == w.lower() for w in form)):
                raise ValueError(f"lexicon: bad form {form!r}")
            if form in seen:
                raise ValueError(f"lexicon: {form!r} listed twice")
            if entry.operator is not None and entry.operator.position not in (*POSITIONS, None):
                raise ValueError(f"lexicon: {form!r}: position {entry.operator.position!r}")
            seen.add(form)
            self._first.setdefault(form[0], []).append(entry)
        for listed in self._first.values():
            listed.sort(key=lambda e: -len(e.form))

    def lookup(self, words: list, start: int) -> tuple | None:
        """The longest entry whose form is ``words[start:]``'s prefix, as ``(entry, length)``. ``words`` holds each
        token's lexical key (a lowercased word or a mark), or None where no form may match."""
        if start >= len(words) or words[start] is None:
            return None
        for entry in self._first.get(words[start], []):
            n = len(entry.form)
            if tuple(words[start : start + n]) == entry.form:
                return entry, n
        return None

    def root(self) -> str:
        """The Merkle root over the entries' canonical JSON, in form order."""
        leaves = sorted((tuple(e.form), hashlib.sha256(canonical(e).encode()).hexdigest()) for e in self.entries)
        return _merkle([digest for _, digest in leaves])


# ── The seed ─────────────────────────────────────────────────────────────────────────────────────────────────────────

P = basis.POSITIVE
SOURCE = ("brief-reader",)
# A truth set's decomposition: LESS, SAME and GREATER are a comparison's three signs, so a comparator lies in RELATION.
# "!=" is OTHER, since LESS and GREATER are opposite poles of ORDER and would conflict.
_RELATION = {
    frozenset({-1}): {"LESS": P},
    frozenset({-1, 0}): {"LESS": P, "SAME": P},
    frozenset({1}): {"GREATER": P},
    frozenset({0, 1}): {"GREATER": P, "SAME": P},
    frozenset({0}): {"SAME": P},
    frozenset({-1, 1}): {"OTHER": P},
}
INCLUDED, EXCLUDED = frozenset({0}), frozenset()  # an end with SAME joined, an end without it


def _s(*values: int) -> frozenset:
    return frozenset(values)


def _compare(signs: frozenset, position: str) -> tuple:
    return Operator("COMPARE", 2, signs, position, "comparator"), dict(_RELATION[signs])


def _sign(signs: frozenset) -> tuple:
    return Operator("SIGN", 1, signs, "prefix", "sign"), dict(_RELATION[signs])


_ALL, _NONE, _SOME = basis.level("QUANTITY", "ALL"), basis.level("QUANTITY", "NONE"), basis.level("QUANTITY", "SOME")
_INSIDE = {"INSIDE": P}  # a range: membership between its ends

# (operator, decomposition, forms): one Entry per form. Mirrors brief.LEXICON, in its order.
_REGISTER: list = [
    # Comparators: an operator before its constant ("at most 12").
    (*_compare(_s(-1), "prefix"), "below", "under", "less than", "fewer than", "younger than", "lower than", "smaller than", "up to but not including", "up to but excluding", "<"),
    (*_compare(_s(-1, 0), "prefix"), "at most", "at or below", "at or under", "no more than", "no greater than", "no higher than", "no older than", "up to", "up to and including", "<="),
    (*_compare(_s(1), "prefix"), "above", "over", "more than", "greater than", "older than", "higher than", "larger than", ">"),
    (*_compare(_s(0, 1), "prefix"), "at least", "at or above", "at or over", "no less than", "no fewer than", "no younger than", "no lower than", ">="),
    (*_compare(_s(0), "prefix"), "exactly", "equal to", "=="),
    (*_compare(_s(-1, 1), "prefix"), "other than", "not equal to", "different from", "!="),
    # Postfix bounds: a bound after its constant ("65 or older").
    (*_compare(_s(0, 1), "postfix"), "or older", "or more", "or above", "or greater", "or higher", "or over", "or larger"),
    (*_compare(_s(-1, 0), "postfix"), "or younger", "or less", "or fewer", "or below", "or lower", "or under", "or smaller"),
    # Range forms. Only "through" states its ends included; the others need an inclusivity word after.
    (Operator("BETWEEN", 3, INCLUDED, "infix", "range_link"), _INSIDE, "through", "thru"),
    (Operator("BETWEEN", 3, None, "infix", "range_link"), _INSIDE, "to", "-", "until", "till"),
    (Operator("BETWEEN", 3, None, "prefix", "range_between"), _INSIDE, "between"),
    (Operator("BETWEEN", 3, None, "prefix", "range_from"), _INSIDE, "from"),
    (Operator(None, 0, INCLUDED, "postfix", "inclusivity"), {"WITH": P}, "inclusive", "both inclusive"),
    (Operator(None, 0, EXCLUDED, "postfix", "inclusivity"), {"WITHOUT": P}, "exclusive"),
    # Sign words: a comparison with zero.
    (*_sign(_s(-1)), "negative"),
    (*_sign(_s(1)), "positive"),
    (*_sign(_s(0, 1)), "nonnegative", "non-negative"),
    (*_sign(_s(-1, 0)), "nonpositive", "non-positive"),
    (*_sign(_s(0)), "zero"),
    (*_sign(_s(-1, 1)), "nonzero", "non-zero"),
    # Quantifiers: "every" adds nothing; a complement is what the earlier rules leave; the rest refuse.
    (Operator("ANY", 1, None, "prefix", "quantifier"), _ALL, "any"),
    (Operator("EVERY", 1, None, "prefix", "quantifier"), _ALL, "every", "all"),
    (Operator("EACH", 1, None, "prefix", "quantifier"), _ALL, "each"),
    (Operator("OTHERWISE", 1, None, "prefix", "complement"), {**_ALL, "OTHER": P}, "any other", "every other", "all other", "anything else", "everything else"),
    (Operator("NO", 1, None, "prefix", "quantifier"), _NONE, "no", "none", "nothing", "nobody"),
    (Operator(None, 0, None, "prefix", "indefinite"), _SOME, "some", "something", "several"),
    (Operator(None, 0, None, "prefix", "count"), _ALL, "both"),
    # Outcomes: infix and arity 2 after its subject ("is refused with"), prefix and arity 1 naming its own.
    (Operator("RAISE", 2, None, "infix", "outcome"), {"RAISE": P}, "is refused with", "are refused with", "is rejected with", "are rejected with", "is refused", "are refused", "is rejected", "are rejected"),
    (Operator("RAISE", 1, None, "prefix", "outcome"), {"RAISE": P}, "raises", "raise", "it raises", "the function raises"),
    (Operator("RETURN", 1, None, "prefix", "outcome"), {"RETURN": P}, "the result is", "returns", "return", "it returns", "the function returns"),
    # Connectives: clause linkers. UNLESS and EXCEPT mark the ones whose scope this register does not read.
    (Operator("IMPLIES", 2, None, None, "connective"), {"IF": P}, "if", "when", "whenever"),
    (Operator("OTHERWISE", 1, None, None, "connective"), {"IF": P, "OTHER": P}, "otherwise", "else", "in every other case", "in all other cases"),
    (Operator("AND", 2, None, "infix", "connective"), {}, "and"),
    (Operator("OR", 2, None, "infix", "connective"), {}, "or"),
    (Operator(None, 0, None, "prefix", "then"), {"IF": P}, "then"),
    (Operator(None, 0, None, "prefix", "negation"), {"NOT": P}, "not"),
    (Operator("UNLESS", 2, None, None, "connective"), {"IF": P, "NOT": P}, "unless", "only", "only when", "only if"),
    (Operator("EXCEPT", 2, None, None, "connective"), {"WITHOUT": P}, "except", "except when", "except that", "but", "but only when", "but only if"),
]

_BOOL = {"VALUE": P, "TRUE": frozenset({-1, 1})}  # a value whose truth is one of the two poles
# The datum and action words: no operator, so the grammar reads each as the word it is; they bear on similarity only.
# (decomposition, source, forms).
_WORDS: list = [
    ({"VALUE": P}, "curated:datum", "value", "values", "input", "inputs", "argument", "arguments", "parameter", "parameters"),
    ({"VALUE": P, "RETURN": P}, "curated:datum", "result"),
    ({"NUMBER": P}, "curated:datum", "number", "numbers", "int", "ints", "integer", "integers", "float", "floats", "amount"),
    (_BOOL, "curated:datum", "bool", "bools", "boolean", "booleans"),
    ({"TEXT": P}, "curated:datum", "str", "strs", "string", "strings", "text", "title", "line", "lines"),
    ({"CHARACTER": P}, "curated:datum", "character", "characters", "char"),
    ({"DIGIT": P}, "curated:datum", "digit", "digits"),
    ({"LETTER": P}, "curated:datum", "letter", "letters"),
    ({"SPACE": P}, "curated:datum", "space", "spaces", "whitespace"),
    ({"COLLECTION": P}, "curated:datum", "list", "lists", "collection", "tuple", "tuples"),
    ({"COLLECTION": P, "KEY": P}, "curated:datum", "dict", "dicts", "mapping"),
    ({"ELEMENT": P}, "curated:datum", "element", "elements", "item", "items", "part", "parts"),
    ({"KEY": P}, "stdlib:dict.keys", "key", "keys"),
    ({"PAIR": P}, "curated:datum", "pair", "pairs"),
    ({"FIRST": P}, "curated:datum", "first", "start", "starts"),
    ({"LAST": P}, "curated:datum", "last", "end", "ends"),
    ({"READ": P}, "curated:action", "read", "reads", "parse", "parses"),
    ({"MUTATE": P}, "curated:action", "modified", "modify", "modifies", "change", "changes", "removes", "remove"),
    ({"CALL": P}, "curated:action", "call", "calls", "computes", "compute"),
    ({"TRANSFORM": P}, "curated:action", "convert", "converts", "become", "becomes"),
    ({"SPLIT": P}, "stdlib:str.split", "split", "splits"),
    ({"JOIN": P}, "stdlib:str.join", "join", "joins", "joined"),
    ({"STRIP": P}, "stdlib:str.strip", "strip", "strips", "stripped"),
    ({"SORT": P}, "stdlib:sorted", "sort", "sorts", "sorted"),
    ({"TRANSFORM": P, "AFTER": P}, "stdlib:reversed", "reversed", "reverse"),
    ({"MERGE": P}, "curated:action", "merge", "merges", "merged"),
    ({"COUNT": P}, "stdlib:len", "count", "length"),
    ({"SUM": P}, "stdlib:sum", "sum", "total"),
    ({"TRANSFORM": P, "LOWER": P}, "stdlib:str.lower", "lowercase", "lower-case"),
    ({"TRANSFORM": P, "UPPER": P}, "stdlib:str.upper", "uppercase", "upper-case"),
]


def register() -> list:
    """The first register's entries, one per form, in the brief reader's order (pure)."""
    return [Entry(tuple(form.split(" ")), dict(decomposition), operator, SOURCE) for operator, decomposition, *forms in _REGISTER for form in forms]


def words() -> list:
    """The datum and action words' entries, one per form (pure)."""
    return [Entry((form,), dict(decomposition), None, (source,)) for decomposition, source, *forms in _WORDS for form in forms]


def seed() -> Lexicon:
    """The shipped lexicon: the register, then the datum and action words."""
    return Lexicon(register() + words())
