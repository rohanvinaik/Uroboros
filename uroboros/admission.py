"""Admission: delivery of the exact bytes (docs/SEMANTIC_COMPUTER.md, The controller's moves, deliver and hand_back, and
The source table, Admission; docs/BUILD_SPEC.md, L5, the admission.py row).

Frozen interface (L5, unit 4):
    Admission(code, digest, reasons): code is admitted or withheld, one of codes.codes_of("admission"). digest is the
        sha256 hex of the bytes offered. reasons are the reasons for withholding, in order.
    digest(source: bytes) -> str: sha256 hex.
    admit(source, observed_digest, withheld_reasons=()) -> Admission. Admitted iff digest(source) == observed_digest and
        withheld_reasons is empty. A digest mismatch adds the reason "the bytes offered differ from the bytes observed"
        after the withheld reasons, so the reasons keep their order.

Standard library only.
"""

import hashlib
from dataclasses import dataclass

from uroboros import codes

SOURCE = "admission"
MISMATCH_REASON = "the bytes offered differ from the bytes observed"


@dataclass(frozen=True)
class Admission:
    code: str
    digest: str
    reasons: tuple[str, ...]

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.code):
            raise ValueError(f"unknown admission code: {self.code}")


def digest(source: bytes) -> str:
    return hashlib.sha256(source).hexdigest()


def admit(source: bytes, observed_digest: str, withheld_reasons: tuple[str, ...] = ()) -> Admission:
    offered = digest(source)
    reasons = tuple(withheld_reasons)
    if offered != observed_digest:
        reasons += (MISMATCH_REASON,)
    code = "withheld" if reasons else "admitted"
    return Admission(code, offered, reasons)
