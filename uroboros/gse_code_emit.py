"""The reader's emit layer (docs/BUILD_SPEC.md, 2C unit 14, L6 of the deterministic reader): committed claims to proposed obligations of the
current intent language, each with the clause it came from. A reading is never partial: when any claim is unresolved, nothing is emitted.

Frozen interface (2C unit 14, pure):
    Origin(obligation_id, start, end, text): frozen; the exact words of the text read that the obligation came from (its clause).
    Emitted(obligations, origins, refused, non_bearing): frozen; refused and non_bearing are (start, end, why) over exact spans of the text.
    emit(claims, text, frame, *, span, id_prefix, number_from=1) -> Emitted. Emitted.values (Phase 2M, unit 14): the one proposed AbstractValue
        of the class the span's holding sentences read (id <id_prefix>.state), () when none; a state claim's obligations are required, proposed,
        scoped to the method (to the class's constructor for the initial state).

Each `rule` claim is one proposed obligation `<id_prefix>.<n>`, numbered from `number_from` in claim order, required or forbidden as its
sign says, scoped to the frame's callable, with provenance ("brief", span) and applicability the claim's condition.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros.abstract_value import AbstractValue
from uroboros.gse_code_claims import Claim
from uroboros.gse_code_tokens import Frame
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit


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
    values: tuple[AbstractValue, ...] = ()  # the abstract values the span proposes (Phase 2M, unit 14): proposed, with the span


def emit(claims: tuple[Claim, ...], text: str, frame: Frame, *, span: tuple[int, int], id_prefix: str, number_from: int = 1) -> Emitted:
    refused = tuple((claim.span[0], claim.span[1], claim.why) for claim in claims if claim.commitment == "unresolved")
    non_bearing = tuple((claim.span[0], claim.span[1], claim.why) for claim in claims if claim.commitment == "non_bearing")
    if refused:
        return Emitted((), (), refused, non_bearing)
    obligations: list[Obligation] = []
    origins: list[Origin] = []
    roles: list = []
    for claim in (claim for claim in claims if claim.commitment in ("rule", "state")):
        if claim.commitment == "state":
            _state(claim, text, frame, span, id_prefix, number_from, obligations, origins, roles)
            continue
        obligation_id = f"{id_prefix}.{number_from + len(obligations)}"
        obligations.append(_obligation(obligation_id, claim, frame, span))
        origins.append(Origin(obligation_id, claim.span[0], claim.span[1], text[claim.span[0]:claim.span[1]]))
    proposed = (AbstractValue(f"{id_prefix}.state", frame.path, tuple(roles), "proposed", Provenance("brief", span)),) if roles else ()
    return Emitted(tuple(obligations), tuple(origins), (), non_bearing, proposed)


def _state(claim: Claim, text: str, frame: Frame, span: tuple[int, int], id_prefix: str, number_from: int,
           obligations: list[Obligation], origins: list[Origin], roles: list) -> None:
    """The obligations of a state sentence, proposed, scoped to the method (to the constructor for a class's), and its abstract roles."""
    for item in claim.state:
        if item.kind == "value":
            roles.append(item.role)
        elif item.kind == "obligation":
            obligation_id = f"{id_prefix}.{number_from + len(obligations)}"
            path = frame.path + ("__init__",) if item.scope == "constructor" else frame.path
            assert item.body is not None
            obligations.append(Obligation(obligation_id, "required", item.body, Scope(Unit("method", path)), "proposed",
                                          Provenance("brief", span), item.applicability if item.applicability is not None else Lit(True)))
            origins.append(Origin(obligation_id, claim.span[0], claim.span[1], text[claim.span[0]:claim.span[1]]))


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
