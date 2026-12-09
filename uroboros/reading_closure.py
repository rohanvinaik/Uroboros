"""The closure of a site (docs/BUILD_SPEC.md, Phase 2L, unit 3; design item 5; L-S6 and L-S7). Premises narrow a site's
candidates to a fixed point, independent of order: the strict level first, then the default level (which narrows only
to a single survivor, and is otherwise held in `withheld`), then the proposal premises, which never remove and are
shown as alternatives. Every removal is recorded with its cause; a survivor's status is the weakest of its supports."""

from uroboros import obligations
from uroboros.reading_types import (
    DETERMINISTIC_ORIGINS,
    STATUS_OF_KIND,
    Alternative,
    Candidate,
    Closed,
    Premise,
    Removal,
    Snapshot,
)


def origin_status(candidate: Candidate, affirmed_by_answer: bool = False) -> str:
    """known if the candidate has a deterministic origin or a person's answer affirms it; else proposed (a candidate
    only the 4B or a formula proposed)."""
    if affirmed_by_answer or candidate.origins & frozenset(DETERMINISTIC_ORIGINS):
        return "known"
    return "proposed"


def status_of(survivor_id: str, closed: Closed) -> str:
    """The status of a survivor of a closed site (L-S7)."""
    for sid, status in closed.statuses:
        if sid == survivor_id:
            return status
    raise ValueError(f"{survivor_id} is not a survivor of {closed.site_id}")


def close(site_id: str, candidates, premises, snapshot: Snapshot) -> Closed:
    """The closure of one site. A pure function of the sets of candidates and premises and the snapshot: every ordering
    of the inputs gives an equal Closed."""
    ordered = _candidates_in_id_order(candidates)
    held, duplicates = _held(premises)
    strict = [p for p in held if p.kind == "strict"]
    default = [p for p in held if p.kind == "default"]
    proposal = [p for p in held if p.kind == "proposal"]

    strict_removals = _apply(strict, ordered, snapshot)
    strict_survivors = _kept(ordered, strict_removals)
    survivors, effective_default, withheld, suspended = _default_level(default, strict_survivors, snapshot)

    removals = strict_removals + effective_default
    statuses = tuple((c.id, _status(c, removals, held)) for c in survivors)
    alternatives = tuple(
        Alternative(p.id, tuple(c.id for c in survivors if _cause(p, c, snapshot) is None)) for p in proposal)
    affirmed = tuple(sorted({cid for p in held for cid in p.affirms}))
    return Closed(
        site_id=site_id,
        candidates=ordered,
        premises=tuple(held),
        removals=tuple(removals),
        survivors=tuple(c.id for c in survivors),
        strict_survivors=tuple(c.id for c in strict_survivors),
        statuses=statuses,
        alternatives=alternatives,
        duplicates=tuple(duplicates),
        suspended=tuple(suspended),
        affirmed=affirmed,
        withheld=tuple(withheld),
    )


def _default_level(default, strict_survivors, snapshot):
    """(survivors, the default removals that took effect, withheld, suspended). The default level is applied only when
    the strict level left some; it narrows only when it leaves exactly one candidate (rule 5)."""
    if not strict_survivors:
        return [], [], [], []
    removals = _apply(default, strict_survivors, snapshot)
    left = _kept(strict_survivors, removals)
    if len(left) == 1:
        return left, removals, [], []
    if not left:
        suspended = sorted({r.premise_id for r in removals})
        return strict_survivors, [], removals, suspended
    return strict_survivors, [], removals, []


def _candidates_in_id_order(candidates) -> tuple[Candidate, ...]:
    ordered = tuple(sorted(candidates, key=lambda c: c.id))
    ids = [c.id for c in ordered]
    if len(set(ids)) != len(ids):
        raise ValueError(f"candidate ids must be distinct: {ids}")
    return ordered


def _held(premises) -> tuple[list[Premise], list[str]]:
    """The premises that count, in id order, and the ids of those dropped for repeating a (source, identity)."""
    ordered = sorted(premises, key=lambda p: p.id)
    ids = [p.id for p in ordered]
    if len(set(ids)) != len(ids):
        raise ValueError(f"premise ids must be distinct: {ids}")
    seen: set[tuple[str, object]] = set()
    held: list[Premise] = []
    duplicates: list[str] = []
    for premise in ordered:
        key = (premise.source, premise.identity)
        if key in seen:
            duplicates.append(premise.id)
            continue
        seen.add(key)
        held.append(premise)
    return held, sorted(duplicates)


def _cause(premise: Premise, candidate: Candidate, snapshot: Snapshot) -> str | None:
    cause = premise.test(candidate, snapshot)
    if cause is not None and not isinstance(cause, str):
        raise TypeError(f"a premise's test gives None or a cause (str), got {type(cause).__name__}")
    return cause


def _apply(premises, candidates, snapshot: Snapshot) -> list[Removal]:
    """Every removal the premises make of the candidates, in (premise id, candidate id) order."""
    removals: list[Removal] = []
    for premise in premises:
        for candidate in candidates:
            cause = _cause(premise, candidate, snapshot)
            if cause is not None:
                removals.append(Removal(candidate.id, premise.id, premise.source, premise.kind, cause))
    return removals


def _kept(candidates, removals) -> list[Candidate]:
    gone = {r.candidate_id for r in removals}
    return [c for c in candidates if c.id not in gone]


def _status(survivor: Candidate, removals: list[Removal], held: list[Premise]) -> str:
    """The weakest of the survivor's origin status and, for each removed candidate, its strongest removal (L-S7)."""
    answered = any(p.source == "answer" and survivor.id in p.affirms for p in held)
    parts = [origin_status(survivor, affirmed_by_answer=answered)]
    for removed in sorted({r.candidate_id for r in removals}):
        kinds = [STATUS_OF_KIND[r.kind] for r in removals if r.candidate_id == removed]
        parts.append(max(kinds, key=obligations.STATUSES.index))
    return obligations.weakest(tuple(parts))
