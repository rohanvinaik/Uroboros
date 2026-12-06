"""The reader's emit layer (docs/BUILD_SPEC.md, 2C unit 14, L6 of the deterministic reader): committed claims to proposed obligations of the
current intent language, each with the clause it came from. A reading is never partial: when any claim is unresolved, nothing is emitted.

Frozen interface (2C unit 14, pure):
    Origin(obligation_id, start, end, text): frozen; the exact words of the text read that the obligation came from (its clause).
    Emitted(obligations, origins, refused, non_bearing): frozen; refused and non_bearing are (start, end, why) over exact spans of the text.
    emit(claims, text, frame, *, span, id_prefix, number_from=1) -> Emitted.

Each `rule` claim is one proposed obligation `<id_prefix>.<n>`, numbered from `number_from` in claim order, required or forbidden as its
sign says, scoped to the frame's callable, with provenance ("brief", span) and applicability the claim's condition.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros.gse_code_claims import Claim
from uroboros.gse_code_tokens import Frame
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit


@dataclass(frozen=True)
class Origin:
    obligation_id: str
    start: int
    end: int
    text: str


@dataclass(frozen=True)
class Emitted:
    obligations: tuple[Obligation, ...]
    origins: tuple[Origin, ...]
    refused: tuple[tuple[int, int, str], ...]
    non_bearing: tuple[tuple[int, int, str], ...]


def emit(claims: tuple[Claim, ...], text: str, frame: Frame, *, span: tuple[int, int], id_prefix: str, number_from: int = 1) -> Emitted:
    refused = tuple((claim.span[0], claim.span[1], claim.why) for claim in claims if claim.commitment == "unresolved")
    non_bearing = tuple((claim.span[0], claim.span[1], claim.why) for claim in claims if claim.commitment == "non_bearing")
    if refused:
        return Emitted((), (), refused, non_bearing)
    obligations: list[Obligation] = []
    origins: list[Origin] = []
    for claim in (claim for claim in claims if claim.commitment == "rule"):
        obligation_id = f"{id_prefix}.{number_from + len(obligations)}"
        obligations.append(_obligation(obligation_id, claim, frame, span))
        origins.append(Origin(obligation_id, claim.span[0], claim.span[1], text[claim.span[0]:claim.span[1]]))
    return Emitted(tuple(obligations), tuple(origins), (), non_bearing)


def _obligation(obligation_id: str, claim: Claim, frame: Frame, span: tuple[int, int]) -> Obligation:
    if claim.outcome is None or claim.condition is None:
        raise ValueError("a rule claim states an outcome under a condition (gse_code_claims)")
    return Obligation(
        obligation_id,
        claim.sign,
        claim.outcome,
        Scope(Unit(frame.kind, frame.path)),
        "proposed",
        Provenance("brief", span),
        applicability=claim.condition,
    )
