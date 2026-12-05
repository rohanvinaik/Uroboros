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
        protected: the obligations with a protected pair: a (obligation, test) the incumbent passed whose test is also
            present for that obligation in the candidate (the same history and observer, SEMANTIC_COMPUTER part 9).
        rungs: (incumbent rung, candidate rung).
        reasons: for each preserved obligation, (obligation_id, "passed by the incumbent and the candidate on <test ids>").
    RUNGS: compiler_refusal 0 < prerequisite_failure 1 < behavioural_contradiction 2 < pass 3.
    rung(attempt) -> int | None: not admitted, 0; any outcome unavailable, None (an instrument fault gives no
        behaviour verdict); no outcomes at all, None (absence is not a pass: Communicating Determinism §9.5, the lead's
        decision); any prerequisite_failed or unreached, 1; any contradicted, 2; else 3.
    compare(incumbent, candidate, step_base=None) -> Transition. With no incumbent, the step is taken against step_base, the previous
        attempt (prompt 100: the ladder is the change between attempts); changes and protection stay against the incumbent only.
        With an incumbent, step_base is not read. An obligation passes in an attempt iff it has at least one outcome and
        all its outcomes are passed. Per obligation in either attempt:
        lost if any protected pair does not pass on the candidate; preserved if it has protected pairs, all of them pass
        on the candidate, and it passes there; gained if it passes on the candidate and not on the incumbent; else
        still_open. A new test added to an obligation does not remove the protection of its old ones.
        With no behaviour verdict on the candidate (rung None): changes (), step None.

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
    reasons: tuple[tuple[str, str], ...] = ()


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


def compare(incumbent: Attempt | None, candidate: Attempt, step_base: Attempt | None = None) -> Transition:
    candidate_rung = rung(candidate)
    if incumbent is None:
        base_rung = None if step_base is None else rung(step_base)
        if candidate_rung is None:
            return Transition((), None, frozenset(), (base_rung, None))
        ids = _obligation_ids(candidate)
        passing_now = _passing(candidate)
        changes = tuple((oid, "gained" if oid in passing_now else "still_open") for oid in sorted(ids))
        return Transition(changes, _step(base_rung, candidate_rung), frozenset(), (base_rung, candidate_rung))
    pairs = _protected_pairs(incumbent, candidate)
    protected = frozenset(oid for oid, _ in pairs)
    if candidate_rung is None:
        return Transition((), None, protected, (rung(incumbent), None))
    before = _passing(incumbent)
    after = _passing(candidate)
    ids = _obligation_ids(incumbent) | _obligation_ids(candidate)
    changes = tuple((oid, _change(oid, before, after, candidate, pairs)) for oid in sorted(ids))
    reasons = _reasons(changes, pairs)
    return Transition(changes, _step(rung(incumbent), candidate_rung), protected, (rung(incumbent), candidate_rung),
                      reasons)


def _reasons(changes: tuple[tuple[str, str], ...], pairs: frozenset[tuple[str, str]]) -> tuple[tuple[str, str], ...]:
    return tuple(
        (oid, "passed by the incumbent and the candidate on " + ", ".join(sorted(test for o, test in pairs if o == oid)))
        for oid, code in changes if code == "preserved"
    )


def _change(oid: str, before: frozenset[str], after: frozenset[str], candidate: Attempt,
            pairs: frozenset[tuple[str, str]]) -> str:
    tests = sorted(test for pair_oid, test in pairs if pair_oid == oid)
    if any(not _pair_passes(candidate, oid, test) for test in tests):
        return "lost"
    if tests and oid in after:
        return "preserved"
    if oid in after and oid not in before:
        return "gained"
    return "still_open"


def _step(incumbent_rung: int | None, candidate_rung: int | None) -> str | None:
    if incumbent_rung is None or candidate_rung is None:
        return None
    if candidate_rung > incumbent_rung:
        return "rung_up"
    if candidate_rung == incumbent_rung:
        return "same_rung"
    return "rung_down"


def _protected_pairs(incumbent: Attempt, candidate: Attempt) -> frozenset[tuple[str, str]]:
    present = _pairs(candidate)
    return frozenset(pair for pair in _pairs(incumbent) if pair in present and _pair_passes(incumbent, *pair))


def _pairs(attempt: Attempt) -> frozenset[tuple[str, str]]:
    return frozenset((outcome.obligation_id, outcome.test_id) for outcome in attempt.outcomes)


def _pair_passes(attempt: Attempt, oid: str, test: str) -> bool:
    outcomes = [o for o in attempt.outcomes if o.obligation_id == oid and o.test_id == test]
    return bool(outcomes) and all(outcome.code == "passed" for outcome in outcomes)


def _passing(attempt: Attempt) -> frozenset[str]:
    return frozenset(oid for oid in _obligation_ids(attempt) if _passes(attempt, oid))


def _passes(attempt: Attempt, oid: str) -> bool:
    outcomes = _outcomes_of(attempt, oid)
    return bool(outcomes) and all(outcome.code == "passed" for outcome in outcomes)


def _outcomes_of(attempt: Attempt, oid: str) -> tuple[Outcome, ...]:
    return tuple(outcome for outcome in attempt.outcomes if outcome.obligation_id == oid)


def _obligation_ids(attempt: Attempt) -> frozenset[str]:
    return frozenset(outcome.obligation_id for outcome in attempt.outcomes)
