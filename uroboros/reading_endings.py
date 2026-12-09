"""The four endings of a closed site (docs/BUILD_SPEC.md, Phase 2L, unit 4; design item 6). A closed site ends resolved,
ask, certified_none or abstain, with a code for each of the three kinds of abstention and for the bound. The check for a
certified nothing comes first (rule 1), then the bound (rule 2), then the survivors. Pure: no model, no clock."""

from dataclasses import dataclass

from uroboros import codes
from uroboros.reading_closure import status_of
from uroboros.reading_types import Closed, Premise

ENDINGS = ("resolved", "ask", "certified_none", "abstain")
VERDICTS = ("separating", "agreeing", "no_probe", "bounded")
PROPOSAL_ORIGINS = frozenset({"clauses", "formula", "gse", "doubt"})

_ENDING_OF_CODE = {
    "resolved": "resolved",
    "ask": "ask",
    "proposed_only": "ask",
    "certified_none": "certified_none",
    "abstain": "abstain",
    "silent": "abstain",
    "bounded": "abstain",
}


@dataclass(frozen=True)
class Ending:
    """A site's ending. code is a code of codes.codes_of("closure"); survivors are candidate ids; status is the
    survivor's status, None where no survivor is decided; detail is text."""

    code: str
    survivors: tuple[str, ...]
    status: str | None
    detail: str

    def __post_init__(self):
        if self.code not in codes.codes_of("closure"):
            raise ValueError(f"not a closure code: {self.code!r}")
        object.__setattr__(self, "survivors", tuple(self.survivors))


def ending_name(code: str) -> str:
    """The ending a closure code belongs to; ValueError for a code that is not a closure code."""
    if code not in _ENDING_OF_CODE:
        raise ValueError(f"not a closure code: {code!r}")
    return _ENDING_OF_CODE[code]


def ending_of(closed: Closed, verdicts: dict[str, str], bounded: bool) -> Ending:
    """The ending of a closed site (rules 0 to 6 of unit 4). verdicts maps each survivor but the first to its
    separation code against the first; bounded is whether the neighborhood was cut by the ceiling."""
    by_id = {c.id: c for c in closed.candidates}
    ordered = sorted(closed.survivors, key=lambda sid: (by_id[sid].key, sid))
    _check_verdicts(verdicts, closed.survivors, ordered)
    if not closed.survivors:
        return Ending("certified_none", (), None, "removed: " + "; ".join(
            f"{r.candidate_id} by {r.premise_id}: {r.cause}" for r in closed.removals))
    if bounded:
        return Ending("bounded", closed.survivors, None, "")
    agreeing = [sid for sid in closed.survivors if verdicts.get(sid) == "agreeing"]
    collapsed = tuple(sid for sid in closed.survivors if sid not in agreeing)
    equivalences = [f"{sid} equivalent to {ordered[0]}" for sid in sorted(agreeing, key=lambda s: by_id[s].key)]
    if len(collapsed) == 1:
        return _one_survivor(closed, collapsed[0], equivalences)
    if any(verdicts.get(sid) == "bounded" for sid in collapsed):
        return Ending("bounded", collapsed, None, "")
    if any(verdicts.get(sid) == "separating" for sid in collapsed):
        return Ending("ask", collapsed, None, _join([*equivalences, _withheld(closed)]))
    return Ending("abstain", collapsed, None, _join(["no_separator", *equivalences]))


def _one_survivor(closed: Closed, sid: str, equivalences: list[str]) -> Ending:
    """Rule 4: the lone collapsed survivor's ending, by the order (a) to (d)."""
    by_id = {c.id: c for c in closed.candidates}
    candidate = by_id[sid]
    if candidate.obligation is None:
        if sid in closed.affirmed:
            return Ending("resolved", (sid,), "known", _join(equivalences))
        return Ending("silent", (sid,), None, _join(equivalences))
    if candidate.origins <= PROPOSAL_ORIGINS and not _answered(closed, sid):
        text = f"stated by the 4B only; origins {', '.join(sorted(candidate.origins))}"
        return Ending("proposed_only", (sid,), None, _join([text, *equivalences, _withheld(closed)]))
    status = status_of(sid, closed)
    if status == "interpolated":
        defaults = sorted({r.premise_id for r in closed.removals if r.kind == "default"})
        text = f"rests on default {', '.join(defaults)}"
        return Ending("ask", closed.strict_survivors, None, _join([text, *equivalences, _withheld(closed)]))
    return Ending("resolved", (sid,), status, _join(equivalences))


def _answered(closed: Closed, sid: str) -> bool:
    """Whether a premise of source answer affirms the candidate."""
    return any(p.source == "answer" and sid in p.affirms for p in closed.premises)


def _withheld(closed: Closed) -> str:
    """The text naming the withheld default premises (distinct, sorted), or "" when there are none."""
    names = sorted({r.premise_id for r in closed.withheld})
    return f"withheld defaults: {', '.join(names)}" if names else ""


def _join(parts: list[str]) -> str:
    return "; ".join(part for part in parts if part)


def _check_verdicts(verdicts: dict[str, str], survivors: tuple[str, ...], ordered: list[str]) -> None:
    """Rule 0: the keys are exactly the survivors but the first (none when there are fewer than two survivors)."""
    for sid, verdict in verdicts.items():
        if verdict not in VERDICTS:
            raise ValueError(f"not a separation verdict: {verdict!r}")
    expected = set(ordered[1:]) if len(survivors) >= 2 else set()
    if set(verdicts) != expected:
        raise ValueError(f"verdicts must name exactly {sorted(expected)}, got {sorted(verdicts)}")
