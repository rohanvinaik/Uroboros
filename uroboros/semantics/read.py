"""uroboros.semantics.read — the platform's entry (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator):

Reading     ``Reading(premises, domain, frame, claims, refused, non_bearing, trace)``: ``emit``'s parts, the claims, and
            ``trace`` ``{"basis": FINGERPRINT, "lexicon": root, "tokens": n, "trees": [...]}`` so a reading is
            reproducible and its hash is stable.
read(prose, frame, lexicon=None) -> Reading   tokenize → parse → claims → emit; ``lexicon`` defaults to ``seed()``. A
                                             reading is never partial: ``refused`` non-empty means ``premises`` None.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class Reading:
    premises: dict | None
    domain: str | None
    frame: dict
    claims: tuple
    refused: tuple
    non_bearing: tuple
    trace: dict


def read(prose: str, frame: dict, lexicon: object = None) -> Reading:
    raise NotImplementedError
