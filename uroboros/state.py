"""The assembled state: every source's output, in one frozen value (docs/BUILD_SPEC.md, L7, the state.py row;
docs/SEMANTIC_COMPUTER.md, The controller: "Its inputs are the outputs of every source in the table below").

Frozen interface (L7, unit 4). State is a frozen value: every field is set by the caller, with no defaults. The helpers
are pure and read the state only.
    SpanReading(span_id, reader, checked, reviews, gse, abstention). abstention is the reviewer's verdict on a reader's abstention
        (the proposal "this sentence states no requirement on the code"), None when the reader did not abstain or the abstention
        has not been judged (the lead's decision; Rohan, 2026-12-05: "anything that the small agent does should be checked").
    Candidate(source, digest, compiled, attempt, observations, standings, verdicts, moves): an attempt at the candidate
        bytes, with its digest (admission.digest of its bytes).
    State(...): the fields are those of the L7 interface, in order.
    confirmed(state) -> tuple: obligations with status known or interpolated.
    unconfirmed_spans(state) -> tuple[str, ...]: span ids with no confirmed obligation and no confirmed abstention.
    abstention_settled(reading) -> bool: the reader abstained and the reviewer confirmed that the sentence states no requirement.
    pending_questions(state) -> tuple[Question, ...]: the questions with kappa > 0, highest kappa first.
    constructive_regions(state) -> int: the incumbent's verdicts with code constructive; 0 with no incumbent.

answer_log: every answer given in the run, as (the first line of the question's text, the rival ids at the time of the answer, the
    letter, the choice, the authority); the report lists them whatever became of the rivals (lead's decision, 2026-12-05).
answered: (obligation id, probe) for each answered question: the history the answer settled, which tests_for enrols as a test of
    the chosen obligation (SEMANTIC_COMPUTER, Rival resolution; lead's decision, 2026-12-05). A residual answer's probe is its witness.
unsupported: the ids of the obligations whose rivals were all void for unsupported_query at every probe (the planner's
    Plan.unsupported); next_move reads their spans again, and names each a residual "unsupported_query: <id>" (lead's decision, 2026-12-05).
measurements: one (code, detail) pair per authored bound, in the order of state.authored, as bank_budget.measure returns it;
    code is within_bound, exceeds_bound or unmeasured (lead's decision, 2026-12-05).
excluded: the excluded realizations as (realization key, def source) pairs; the key is python_compiler.realization_key of the
    def, the source its text, so a move always carries the text (lead's decision, 2026-12-05).
last_move: the kind of the move issued before this state (a controller code), None at the first request. It is what makes
    "same_rung after a repair" decidable (lead's decision, 2026-12-05).
survivors: each Detective survivor's fate (detective_adapter.Fate), so that the report shows what became of it (lead's decision).
partition: the partition of each unit's outcomes at each probe (partition.Partition; Phase 2S, unit 2, the lead's decision).

Derivations and the lead's decisions (not rulings of Rohan's):
    - A confirmed obligation confirms the span whose (start, end) equals its provenance span (checker.py sets
      Provenance("brief", (span.start, span.end))). An obligation with no span confirms none.
    - A span with no SpanReading at all is unconfirmed, as is one read with an abstained reader whose abstention the reviewer did
      not confirm (a dissent, an abstention of the reviewer, an instrument fault, or no verdict yet).
    - "κ order" is descending κ, the highest-κ question first; ties in the order resolvers.kappa returns (lead's decision,
      2026-12-05).

refuted_on_incumbent(state) -> frozenset[str]: the rivals refuted on the incumbent. A fence rival is refuted at a probe
    where it fences whose test (observer.test_id of the target obligation and the probe) has a passed observation on the
    incumbent. A narrowing rival is never refuted (lead's decision, 2026-12-05).

Standard library and the source modules' types only.
"""

from dataclasses import dataclass

from uroboros import observer
from uroboros.admission import Admission
from uroboros.bank_budget import AuthoredBound
from uroboros.brief import Brief
from uroboros.budget import Ceiling, Counters
from uroboros.checker import Checked
from uroboros.detective_adapter import Fate, Residual, Standing
from uroboros.form_controller import Verdict
from uroboros.form_moves import Move
from uroboros.form_plan import FormPlan
from uroboros.gse_reader import GseResult
from uroboros.observer import Observation
from uroboros.op_repair import Repair
from uroboros.operators import Generated
from uroboros.partition import Partition
from uroboros.python_compiler import Compiled
from uroboros.questions import Question
from uroboros.reader import ReaderResult
from uroboros.resolvers import Answer, Resolution
from uroboros.review import ReviewResult
from uroboros.rival_state import RivalState
from uroboros.separators import Plan, Probe
from uroboros.transition import Attempt, Transition
from uroboros.writer import WriterReply

CONFIRMED_STATUSES = ("known", "interpolated")
_ABSTAINED = "abstained"
_CONSTRUCTIVE = "constructive"


@dataclass(frozen=True)
class SpanReading:
    span_id: str
    reader: ReaderResult | None
    checked: tuple[Checked, ...]
    reviews: tuple[ReviewResult, ...]
    gse: GseResult | None
    abstention: ReviewResult | None = None


@dataclass(frozen=True)
class Candidate:
    source: str
    digest: str
    compiled: tuple[Compiled, ...]
    attempt: Attempt
    observations: tuple[Observation, ...]
    standings: tuple[Standing, ...]
    verdicts: tuple[Verdict, ...]
    moves: tuple[Move, ...]


@dataclass(frozen=True)
class State:
    brief: Brief
    readings: tuple[SpanReading, ...]
    obligations: tuple
    generated: tuple[Generated, ...]
    plan: Plan | None
    rival_states: tuple[RivalState, ...]
    resolutions: tuple[Resolution, ...]
    kappas: tuple[tuple[Probe, int], ...]
    questions: tuple[Question, ...]
    answers: tuple[Answer, ...]
    answered: tuple[tuple[str, Probe], ...]
    answer_log: tuple[tuple[str, tuple[str, ...], str, str, str], ...]
    form_plan: FormPlan | None
    incumbent: Candidate | None
    candidate: Candidate | None
    writer_reply: WriterReply | None
    transition: Transition | None
    excluded: tuple[tuple[str, str], ...]
    residuals: tuple[Residual, ...]
    unsupported: tuple[str, ...]
    authored: tuple[AuthoredBound, ...]
    measurements: tuple[tuple[str, str], ...]
    counters: Counters
    ceiling: Ceiling
    repeated: bool
    admission: Admission | None
    last_move: str | None
    survivors: tuple[Fate, ...]
    partition: Partition
    repairs: tuple[Repair, ...]


def confirmed(state: State) -> tuple:
    return tuple(ob for ob in state.obligations if ob.status in CONFIRMED_STATUSES)


def abstention_settled(reading: SpanReading) -> bool:
    """The reader abstained and the reviewer confirmed the abstention: the sentence states no requirement on the code."""
    return (reading.reader is not None and reading.reader.code == _ABSTAINED and reading.abstention is not None
            and (reading.abstention.source, reading.abstention.code) == ("reviewer", "confirmed"))


def unconfirmed_spans(state: State) -> tuple[str, ...]:
    settled = {ob.provenance.span for ob in confirmed(state)}
    abstained = {reading.span_id for reading in state.readings if abstention_settled(reading)}
    return tuple(
        span.id
        for span in state.brief.spans
        if (span.start, span.end) not in settled and span.id not in abstained
    )


def pending_questions(state: State) -> tuple[Question, ...]:
    order = [probe for probe, _ in state.kappas]

    def position(question: Question) -> int:
        return next((i for i, probe in enumerate(order) if probe == question.probe), len(order))

    open_questions = [question for question in state.questions if question.kappa > 0]
    return tuple(sorted(open_questions, key=lambda question: (-question.kappa, position(question))))


def refuted_on_incumbent(state: State) -> frozenset[str]:
    """The rivals whose separating test passed on the incumbent: a fence rival, at a probe where it fences, whose test
    (observer.test_id of its target obligation and that probe) has a passed observation. A narrowing rival is never
    refuted: no test kills it."""
    if state.incumbent is None or state.plan is None:
        return frozenset()
    passed = {observation.test_id for observation in state.incumbent.observations if observation.code == observer.PASSED}
    targets = {
        entry.rival.id: entry.obligation_id
        for entry in state.generated
        if entry.code == "generated" and entry.rival is not None
    }
    by_id = {ob.id: ob for ob in state.obligations}
    refuted: set[str] = set()
    for separation in state.plan.separations:
        if separation.code != "separating":
            continue
        if separation.rival_id not in targets:
            raise ValueError(f"no generated rival {separation.rival_id} for its separation")
        target = by_id.get(targets[separation.rival_id])
        if target is None:
            raise ValueError(f"no obligation {targets[separation.rival_id]} for rival {separation.rival_id}")
        for probe, direction in zip(separation.probes, separation.directions):
            if direction == "fence" and observer.test_id(target, probe) in passed:
                refuted.add(separation.rival_id)
                break
    return frozenset(refuted)


def constructive_regions(state: State) -> int:
    if state.incumbent is None:
        return 0
    return sum(1 for verdict in state.incumbent.verdicts if verdict.code == _CONSTRUCTIVE)
