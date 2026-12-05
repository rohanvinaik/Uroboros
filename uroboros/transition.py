"""The transition comparator: compares two attempts by obligation identity and by the ladder of error kinds
(docs/SEMANTIC_COMPUTER.md, Part 9 and The ladder of error kinds; docs/BUILD_SPEC.md, L5, the transition.py row).

Rulings: 2026-11-21 (prompt 100): a change of kind of error is progress, a repeat of the same kind is a failed fix;
2026-12-04: the change in kind of error is a measure of progress. 2026-11-27 (prompt 132): a candidate may be rejected
though its raw pass count rose.

Frozen interface (L5, unit 2):
    Outcome(test_id, obligation_id, code): code is one of codes.codes_of("observer").
    Attempt(compile_code, outcomes): compile_code is one of codes.codes_of("compiler").
    Transition(changes, step, protected, rungs):
        changes: (obligation_id, comparator code) pairs, sorted by id; codes gained, preserved, lost, still_open.
        step: rung_up, same_rung or rung_down; None when there is no incumbent or either rung is undefined.
        protected: the obligations the incumbent passes on the candidate's comparison basis.
        rungs: (incumbent rung, candidate rung).
    RUNGS: compiler_refusal 0 < prerequisite_failure 1 < behavioural_contradiction 2 < pass 3.
    rung(attempt) -> int | None: not admitted, 0; any outcome unavailable, None (an instrument fault gives no
        behaviour verdict); no outcomes at all, None (absence is not a pass: Communicating Determinism §9.5, the lead's
        decision); any prerequisite_failed or unreached, 1; any contradicted, 2; else 3.
    compare(incumbent, candidate) -> Transition. An obligation passes in an attempt iff it has at least one outcome and
        all its outcomes are passed. Its comparison basis is the set of its test ids. Per obligation in either attempt:
        passes on the candidate and not on the incumbent: gained; protected and passes on the candidate: preserved;
        protected and not passing on the candidate: lost; otherwise still_open.

Standard library only.
"""

from dataclasses import dataclass

from uroboros import codes

COMPILER_ADMITTED = "admitted"
RUNGS: dict[str, int] = {"compiler_refusal": 0, "prerequisite_failure": 1, "behavioural_contradiction": 2, "pass": 3}
_PREREQUISITE_CODES = frozenset({"prerequisite_failed", "unreached"})


@dataclass(frozen=True)
class Outcome:
    test_id: str
    obligation_id: str
    code: str

    def __post_init__(self):
        if not codes.is_code("observer", self.code):
            raise ValueError(f"unknown observer code: {self.code}")


@dataclass(frozen=True)
class Attempt:
    compile_code: str
    outcomes: tuple[Outcome, ...]


@dataclass(frozen=True)
class Transition:
    changes: tuple[tuple[str, str], ...]
    step: str | None
    protected: frozenset[str]
    rungs: tuple[int | None, int | None]


def rung(attempt: Attempt) -> int | None:
    if attempt.compile_code != COMPILER_ADMITTED:
        return RUNGS["compiler_refusal"]
    seen = {outcome.code for outcome in attempt.outcomes}
    if not seen:
        return None
    if "unavailable" in seen:
        return None
    if seen & _PREREQUISITE_CODES:
        return RUNGS["prerequisite_failure"]
    if "contradicted" in seen:
        return RUNGS["behavioural_contradiction"]
    return RUNGS["pass"]


def compare(incumbent: Attempt | None, candidate: Attempt) -> Transition:
    candidate_rung = rung(candidate)
    if incumbent is None:
        if candidate_rung is None:
            return Transition((), None, frozenset(), (None, None))
        ids = _obligation_ids(candidate)
        passing_now = _passing(candidate)
        changes = tuple((oid, "gained" if oid in passing_now else "still_open") for oid in sorted(ids))
        return Transition(changes, None, frozenset(), (None, candidate_rung))
    protected = _protected(incumbent, candidate)
    if candidate_rung is None:
        return Transition((), None, protected, (rung(incumbent), None))
    before = _passing(incumbent)
    after = _passing(candidate)
    ids = _obligation_ids(incumbent) | _obligation_ids(candidate)
    changes = tuple((oid, _change(oid, before, after, protected)) for oid in sorted(ids))
    return Transition(changes, _step(rung(incumbent), candidate_rung), protected, (rung(incumbent), candidate_rung))


def _change(oid: str, before: frozenset[str], after: frozenset[str], protected: frozenset[str]) -> str:
    if oid in after and oid not in before:
        return "gained"
    if oid in protected:
        return "preserved" if oid in after else "lost"
    return "still_open"


def _step(incumbent_rung: int | None, candidate_rung: int | None) -> str | None:
    if incumbent_rung is None or candidate_rung is None:
        return None
    if candidate_rung > incumbent_rung:
        return "rung_up"
    if candidate_rung == incumbent_rung:
        return "same_rung"
    return "rung_down"


def _protected(incumbent: Attempt, candidate: Attempt) -> frozenset[str]:
    return frozenset(
        oid for oid in _passing(incumbent) if _basis(incumbent, oid) == _basis(candidate, oid)
    )


def _passing(attempt: Attempt) -> frozenset[str]:
    return frozenset(oid for oid in _obligation_ids(attempt) if _passes(attempt, oid))


def _passes(attempt: Attempt, oid: str) -> bool:
    outcomes = _outcomes_of(attempt, oid)
    return bool(outcomes) and all(outcome.code == "passed" for outcome in outcomes)


def _basis(attempt: Attempt, oid: str) -> frozenset[str]:
    return frozenset(outcome.test_id for outcome in _outcomes_of(attempt, oid))


def _outcomes_of(attempt: Attempt, oid: str) -> tuple[Outcome, ...]:
    return tuple(outcome for outcome in attempt.outcomes if outcome.obligation_id == oid)


def _obligation_ids(attempt: Attempt) -> frozenset[str]:
    return frozenset(outcome.obligation_id for outcome in attempt.outcomes)
