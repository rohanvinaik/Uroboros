"""uroboros.semantics.basis — L0, the CODE scale (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; any change to the basis's content is a versioned migration and
changes ``FINGERPRINT``):

BANKS       ``{bank name: (prime, ...)}``, eight banks. Every prime belongs to exactly one bank.
BIPOLAR     ``{dimension: (positive pole, negative pole)}``: one dimension whose poles are exact opposites
            (cosine -1), e.g. ``"IDENTITY": ("SAME", "OTHER")``, ``"MEMBERSHIP": ("INSIDE", "OUTSIDE")``,
            ``"ORDER": ("GREATER", "LESS")``, ``"OUTCOME": ("RETURN", "RAISE")``, ``"TRUTH": ("TRUE", "FALSE")``,
            ``"SEQUENCE": ("BEFORE", "AFTER")``, ``"END": ("FIRST", "LAST")``, ``"INCLUSION": ("WITH", "WITHOUT")``.
HIERARCHY   ``{scale: (level name, ...)}`` ordinal, middle-anchored (``"QUANTITY": ("NONE", ..., "ALL")``). A level is
            an ordinal, never a number: cardinal values are ``predicates.Literal`` leaves outside the vector.
Value       a ternary domain, a non-empty ``frozenset`` of ``{-1, 0, +1}``: a singleton is an assignment, ``{0}`` is
            asserted orthogonality, the full set is unknown; an empty intersection is a CONFLICT, never a value.
            ``UNKNOWN`` ``{-1, 0, +1}`` · ``POSITIVE`` ``{+1}`` · ``NEGATIVE`` ``{-1}`` · ``ORTHOGONAL`` ``{0}``.
VERSION     ``"code-basis/<n>"``; ``FINGERPRINT`` the sha256 of the canonical JSON of the basis.
STEPS       ``("HIER_1", "HIER_2", "HIER_3")``, the hierarchy's signed steps, primes of the QUANTITY bank.
PRIMES      ``frozenset`` of every prime in ``BANKS``: the only keys a decomposition may have.
N_BANKS · BANK_DIMS · DIMENSION · PARTITION   ``8`` · ``1024`` · ``8192`` · ``32`` dimensions per slot (a unipolar
            prime, or a bipolar dimension's pair of poles).
Conflict    ``ValueError``: two Values of one dimension with an empty intersection.

vector(decomposition) -> dict    sparse ternary vector ``{dimension index: -1 | +1}`` over a non-overlapping partition
                                 per prime (8 banks × 1024); a bipolar prime's poles share one partition with opposite
                                 signs. Only singleton values contribute.
similarity(a, b) -> float        cosine; used for similarity only, never to decide a truth.
meet(a, b) -> Value              the intersection of two Values; ``Conflict`` when it is empty.
level(scale, name) -> dict       a hierarchy level's decomposition ``{prime: Value}``, e.g. ``level("QUANTITY", "ALL")``;
                                 ValueError for an unknown scale or level. A level name is never a decomposition key.

code-basis/1, the content (a change to any of it is a migration: bump ``VERSION``; ``FINGERPRINT`` moves by itself).

The banks are the categories of program meaning a reader dispatches on, each a disjoint 1024-dimension slice:

    DATUM       what a scalar value is: VALUE (any value), NUMBER (an int or a float), NONE (Python's None).
    QUANTITY    how much, as an ordinal: QUANTITY, the hierarchy's base, and its steps HIER_1, HIER_2, HIER_3.
    RELATION    what a predicate tests between two terms: IDENTITY (SAME/OTHER, equality), ORDER (GREATER/LESS),
                MEMBERSHIP (INSIDE/OUTSIDE, in a collection or a range), INCLUSION (WITH/WITHOUT, include/exclude).
                A comparison's three signs are LESS, SAME and GREATER, so every comparator lies in this one bank.
    OUTCOME     how the function ends: OUTCOME (RETURN/RAISE, accept/refuse), the distinction the commitment gate
                turns on (a refusal is a negated obligation).
    TEXT        strings and their characters: TEXT, CHARACTER, DIGIT, LETTER, SPACE, and CASE (UPPER/LOWER).
    COLLECTION  containers, their parts and positions: COLLECTION, ELEMENT, KEY, PAIR, and the positional dimensions
                SEQUENCE (BEFORE/AFTER) and END (FIRST/LAST). A str is a sequence too: "the last character" is
                CHARACTER with LAST.
    ACTION      what code does: READ, MUTATE, CALL, TRANSFORM, SPLIT, JOIN, STRIP, SORT, MERGE, COUNT, SUM.
    LOGICAL     modality, condition, negation and truth: MUST, CAN, IF, NOT, and TRUTH (TRUE/FALSE).

The hierarchy. A level's decomposition is ``level(scale, name)``: the scale's base prime POSITIVE, then each step
signed toward the level's side of the middle, out to its distance, and ORTHOGONAL beyond it (GSE's middle-anchored
stack ``[+][+][QUANTITY]`` in ternary form: the step's index is GSE's stacking position, the value's sign is its
HIER_PLUS or HIER_MINUS). MIDDLE is the base alone. Asserting the unused steps ORTHOGONAL makes two different levels
conflict under ``meet`` rather than one narrowing to the other. A level's ordinal is its index in its tuple; never
compare levels by cosine (adjacent levels are nearest and the ends are opposed, but the stack is not strictly monotone).
The steps sit in QUANTITY, not LOGICAL as in GSE, because QUANTITY is this basis's only hierarchy: a quantifier's whole
vector lies in one bank. A second hierarchy is a migration that brings its own steps.

A level name is not a prime. The level NONE (no amount) and the datum prime NONE (Python's None) share a spelling;
a decomposition is keyed only by primes, so "no", "none" and "nothing" read as ``level("QUANTITY", "NONE")``.

No STRICTNESS hierarchy. Inclusivity is two-valued, with no middle and no degree, so it is not an ordinal; it is
whether SAME joins an ORDER pole, which ``predicates.Comparison.signs`` carries exactly (``>`` {+1}, ``>=`` {0, +1}),
as ``lexicon.Operator.signs`` does. A coordinate for it would put a truth condition into the geometry. The words
"inclusive" and "exclusive" decompose onto INCLUSION (WITH/WITHOUT).

The geometry. Every slot (a unipolar prime, or a bipolar dimension's shared pair of poles) owns ``PARTITION``
consecutive dimensions of its bank, in the order its first prime appears in the bank's tuple. Its signs are row
``2·slot + 1`` of the Sylvester–Hadamard matrix of order 1024 on those columns: an odd row on an aligned power-of-two
partition, so every pattern is exactly balanced. Disjoint supports make distinct slots exactly orthogonal, and a
negative pole is its positive pole negated. Unlike GSE, whose partition is ``1024 // primes in the bank``, the
partition is the same everywhere, so every prime has the same norm and counts equally in a cosine, whatever its bank.

The canonical JSON carries the version, the tables, the geometry, every prime's pattern and every level's
decomposition, so ``FINGERPRINT`` changes whenever anything that decides a vector changes.

The library transforms ``predicates.Apply`` names compose; the basis stays closed: ``len`` COUNT, ``strip`` STRIP,
``lower`` TRANSFORM with LOWER, ``split_first`` SPLIT with FIRST, ``sorted`` SORT, ``keys`` KEY, ``reversed``
TRANSFORM with AFTER (SEQUENCE's negative pole: order inverted).
"""

from __future__ import annotations

import hashlib
import json
import math

VERSION = "code-basis/1"

N_BANKS = 8
BANK_DIMS = 1024
DIMENSION = N_BANKS * BANK_DIMS
PARTITION = 32  # dimensions per slot: 32 slots per bank

BANKS: dict = {
    "DATUM": ("VALUE", "NUMBER", "NONE"),
    "QUANTITY": ("QUANTITY", "HIER_1", "HIER_2", "HIER_3"),
    "RELATION": ("SAME", "OTHER", "GREATER", "LESS", "INSIDE", "OUTSIDE", "WITH", "WITHOUT"),
    "OUTCOME": ("RETURN", "RAISE"),
    "TEXT": ("TEXT", "CHARACTER", "DIGIT", "LETTER", "SPACE", "UPPER", "LOWER"),
    "COLLECTION": ("COLLECTION", "ELEMENT", "KEY", "PAIR", "BEFORE", "AFTER", "FIRST", "LAST"),
    "ACTION": ("READ", "MUTATE", "CALL", "TRANSFORM", "SPLIT", "JOIN", "STRIP", "SORT", "MERGE", "COUNT", "SUM"),
    "LOGICAL": ("MUST", "CAN", "IF", "NOT", "TRUE", "FALSE"),
}
BIPOLAR: dict = {
    "IDENTITY": ("SAME", "OTHER"),
    "ORDER": ("GREATER", "LESS"),
    "MEMBERSHIP": ("INSIDE", "OUTSIDE"),
    "INCLUSION": ("WITH", "WITHOUT"),
    "OUTCOME": ("RETURN", "RAISE"),
    "CASE": ("UPPER", "LOWER"),
    "SEQUENCE": ("BEFORE", "AFTER"),
    "END": ("FIRST", "LAST"),
    "TRUTH": ("TRUE", "FALSE"),
}
HIERARCHY: dict = {"QUANTITY": ("NONE", "FEW", "SOME", "MIDDLE", "MORE", "MANY", "ALL")}
STEPS = ("HIER_1", "HIER_2", "HIER_3")

UNKNOWN = frozenset({-1, 0, 1})
POSITIVE = frozenset({1})
NEGATIVE = frozenset({-1})
ORTHOGONAL = frozenset({0})


class Conflict(ValueError):
    """Two domains of one dimension whose intersection is empty: a conflict, never a value."""


# ── Value ────────────────────────────────────────────────────────────────────────────────────────────────────────


def _value(value) -> frozenset:
    """``value`` as a Value, or ValueError: a non-empty frozenset of the ints -1, 0 and +1 (pure)."""
    if not isinstance(value, frozenset) or not value or any(type(v) is not int for v in value) or not value <= UNKNOWN:
        raise ValueError(f"{value!r} is not a Value: a non-empty frozenset of -1, 0 and +1")
    return frozenset(value)


def meet(a, b) -> frozenset:
    """The intersection of two Values (pure); Conflict when it is empty."""
    both = _value(a) & _value(b)
    if not both:
        raise Conflict(f"{sorted(a)} and {sorted(b)} have no value in common")
    return both


# ── The basis as a pure function of its tables ───────────────────────────────────────────────────────────────────


def _check(banks: dict, bipolar: dict, hierarchy: dict, steps: tuple) -> None:
    """ValueError unless the tables form a basis (pure): eight banks; every prime in exactly one; a dimension's poles
    two primes of one bank, each a pole of no other dimension; each bank within its slots; each scale's base a prime,
    its levels distinct, odd in number and no wider than the steps, which are primes."""
    primes = [prime for members in banks.values() for prime in members]
    if len(banks) != N_BANKS:
        raise ValueError(f"{len(banks)} banks; the basis has {N_BANKS}")
    if len(set(primes)) != len(primes):
        raise ValueError(f"primes in more than one place: {sorted({p for p in primes if primes.count(p) > 1})}")
    home = {prime: name for name, members in banks.items() for prime in members}
    poles = [pole for pair in bipolar.values() for pole in pair]
    if len(set(poles)) != len(poles) or any(len(pair) != 2 for pair in bipolar.values()):
        raise ValueError("a bipolar dimension has two poles, and a prime is a pole of at most one dimension")
    for dimension, pair in bipolar.items():
        if any(pole not in home for pole in pair) or home[pair[0]] != home[pair[1]]:
            raise ValueError(f"{dimension}'s poles {pair} are not two primes of one bank")
    for name, slots in _slots(banks, bipolar).items():
        if len(slots) > BANK_DIMS // PARTITION:
            raise ValueError(f"{name} has {len(slots)} slots; a bank holds {BANK_DIMS // PARTITION}")
    if any(step not in home for step in steps):
        raise ValueError(f"the hierarchy steps {steps} are not all primes")
    for scale, levels in hierarchy.items():
        if scale not in home or len(set(levels)) != len(levels) or len(levels) % 2 == 0 or len(levels) // 2 > len(steps):
            raise ValueError(f"{scale}: the base must be a prime and its levels distinct, odd in number, at most "
                             f"{2 * len(steps) + 1}")


def _slots(banks: dict, bipolar: dict) -> dict:
    """``{bank name: [slot key, ...]}`` (pure): a slot keyed by its prime, or by a bipolar dimension's positive pole,
    in the order its first prime appears in the bank."""
    positive = {pole: pair[0] for pair in bipolar.values() for pole in pair}
    return {name: list(dict.fromkeys(positive.get(prime, prime) for prime in members)) for name, members in banks.items()}


def _layout(banks: dict, bipolar: dict) -> dict:
    """``{prime: (bank index, slot index, pole sign)}`` (pure); a negative pole has sign -1, every other prime +1."""
    sign = {pole: s for pair in bipolar.values() for pole, s in zip(pair, (1, -1))}
    positive = {pole: pair[0] for pair in bipolar.values() for pole in pair}
    layout = {}
    for index, (name, slots) in enumerate(_slots(banks, bipolar).items()):
        for prime in banks[name]:
            layout[prime] = (index, slots.index(positive.get(prime, prime)), sign.get(prime, 1))
    return layout


def _pattern(bank: int, slot: int) -> tuple:
    """``((dimension index, ±1), ...)`` of a slot (pure): row ``2·slot + 1`` of the Sylvester–Hadamard matrix of order
    ``BANK_DIMS``, ``(-1) ** popcount(row & column)``, on the slot's ``PARTITION`` columns of its bank."""
    row, start = 2 * slot + 1, slot * PARTITION
    return tuple((bank * BANK_DIMS + column, -1 if (row & column).bit_count() % 2 else 1)
                 for column in range(start, start + PARTITION))


def _level(hierarchy: dict, steps: tuple, scale: str, name: str) -> dict:
    """The decomposition of level ``name`` of ``scale`` (pure); ValueError for an unknown scale or level."""
    levels = hierarchy.get(scale, ())
    if name not in levels:
        raise ValueError(f"{name!r} is not a level of the hierarchy {scale!r}")
    offset = levels.index(name) - len(levels) // 2
    side = POSITIVE if offset > 0 else NEGATIVE
    return {scale: POSITIVE, **{step: side if i < abs(offset) else ORTHOGONAL for i, step in enumerate(steps)}}


def _canonical(version: str, banks: dict, bipolar: dict, hierarchy: dict, steps: tuple) -> str:
    """The canonical JSON of a basis (pure): its version, tables and geometry, each prime's pattern and each level's
    decomposition. Lists keep the orders that decide the layout."""
    layout = _layout(banks, bipolar)
    basis = {
        "version": version,
        "geometry": {"banks": N_BANKS, "bank_dims": BANK_DIMS, "partition": PARTITION},
        "banks": [[name, list(members)] for name, members in banks.items()],
        "bipolar": [[dimension, *pair] for dimension, pair in bipolar.items()],
        "hierarchy": [[scale, list(levels)] for scale, levels in hierarchy.items()],
        "steps": list(steps),
        "patterns": [[prime, [[i, s * pole] for i, s in _pattern(bank, slot)]] for prime, (bank, slot, pole) in layout.items()],
        "levels": [[scale, name, [[prime, sorted(value)] for prime, value in _level(hierarchy, steps, scale, name).items()]]
                   for scale, levels in hierarchy.items() for name in levels],
    }
    return json.dumps(basis, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def _fingerprint(version: str, banks: dict, bipolar: dict, hierarchy: dict, steps: tuple) -> str:
    """The sha256 of a basis's canonical JSON, after checking the tables (pure)."""
    _check(banks, bipolar, hierarchy, steps)
    return hashlib.sha256(_canonical(version, banks, bipolar, hierarchy, steps).encode("ascii")).hexdigest()


FINGERPRINT = _fingerprint(VERSION, BANKS, BIPOLAR, HIERARCHY, STEPS)
_LAYOUT = _layout(BANKS, BIPOLAR)
_PATTERNS = {(bank, slot): _pattern(bank, slot) for bank, slot, _ in _LAYOUT.values()}
PRIMES = frozenset(_LAYOUT)


# ── The public operations ────────────────────────────────────────────────────────────────────────────────────────


def level(scale: str, name: str) -> dict:
    """The decomposition ``{prime: Value}`` of a hierarchy level, e.g. ``level("QUANTITY", "ALL")``."""
    return _level(HIERARCHY, STEPS, scale, name)


def vector(decomposition: dict) -> dict:
    """The sparse ternary vector of a decomposition ``{prime: Value}``, by ascending dimension index.

    A negative pole's Value is read on its positive pole with its signs flipped, and the Values a decomposition gives
    one slot meet: Conflict when they share no value. A slot whose Value is a nonzero singleton contributes its
    pattern with that sign; ``{0}``, the unknown domain and any other set contribute nothing. A key that is not a
    prime is a ValueError: the basis is closed."""
    domains: dict = {}
    for prime, value in decomposition.items():
        if prime not in _LAYOUT:
            raise ValueError(f"{prime!r} is not a prime of {VERSION}")
        bank, slot, pole = _LAYOUT[prime]
        oriented = frozenset(pole * v for v in _value(value))
        try:
            domains[bank, slot] = meet(domains.get((bank, slot), UNKNOWN), oriented)
        except Conflict as error:
            raise Conflict(f"{prime}: {error}") from None
    signed = {}
    for key, domain in domains.items():
        if len(domain) == 1 and (sign := next(iter(domain))):
            signed.update((index, sign * s) for index, s in _PATTERNS[key])
    return dict(sorted(signed.items()))


def similarity(a: dict, b: dict) -> float:
    """Cosine of two sparse ternary vectors; 0.0 when either is empty. Integer dot and norms, so 0 and ±1 are exact."""
    dot = sum(v * b.get(index, 0) for index, v in a.items())
    norms = sum(v * v for v in a.values()) * sum(v * v for v in b.values())
    return dot / math.sqrt(norms) if norms else 0.0
