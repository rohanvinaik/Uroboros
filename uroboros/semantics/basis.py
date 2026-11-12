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
VERSION     ``"code-basis/<n>"``; ``FINGERPRINT`` the sha256 of the canonical JSON of the basis.

vector(decomposition) -> dict    sparse ternary vector ``{dimension index: -1 | +1}`` over a non-overlapping partition
                                 per prime (8 banks × 1024); a bipolar prime's poles share one partition with opposite
                                 signs. Only singleton values contribute.
similarity(a, b) -> float        cosine; used for similarity only, never to decide a truth.
"""

from __future__ import annotations

VERSION = "code-basis/1"
BANKS: dict = {}
BIPOLAR: dict = {}
HIERARCHY: dict = {}
FINGERPRINT = ""


def vector(decomposition: dict) -> dict:
    """The sparse ternary vector of a decomposition ``{prime: Value}``."""
    raise NotImplementedError


def similarity(a: dict, b: dict) -> float:
    """Cosine of two sparse ternary vectors."""
    raise NotImplementedError
