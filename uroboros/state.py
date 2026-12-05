"""The assembled state: every source's output, in one frozen value (docs/BUILD_SPEC.md, L7, the state.py row;
docs/SEMANTIC_COMPUTER.md, The controller: "Its inputs are the outputs of every source in the table below").

Frozen interface (L7, unit 4). State is a frozen value: every field is set by the caller, with no defaults. The helpers
are pure and read the state only.
    SpanReading(span_id, reader, checked, reviews, gse).
    Candidate(source, digest, compiled, attempt, observations, standings, verdicts, moves): an attempt at the candidate
        bytes, with its digest (admission.digest of its bytes).
    State(...): the fields are those of the L7 interface, in order.
    confirmed(state) -> tuple: obligations with status known or interpolated.
    unconfirmed_spans(state) -> tuple[str, ...]: span ids with no confirmed obligation and no reader abstention.
    pending_questions(state) -> tuple[Question, ...]: the questions with kappa > 0, highest kappa first.
    constructive_regions(state) -> int: the incumbent's verdicts with code constructive; 0 with no incumbent.

Derivations and the lead's decisions (not rulings of Rohan's):
    - A confirmed obligation confirms the span whose (start, end) equals its provenance span (checker.py sets
      Provenance("brief", (span.start, span.end))). An obligation with no span confirms none.
    - A span with no SpanReading at all is unconfirmed, as is one read with an abstained reader.
    - "κ order" is read as descending κ, the highest-κ question first, stable on ties.

Not built: refuted_on_incumbent. A rival is refuted on the incumbent when its separating test passed there; no module
maps a test to a rival (observer.Test and observer.Observation carry test ids and obligation ids only), so the helper
waits for that mapping (docs/BUILD_SPEC.md; the report to the lead).

Standard library and the source modules' types only.
"""

from dataclasses import dataclass

from uroboros.admission import Admission
from uroboros.bank_budget import AuthoredBound
from uroboros.brief import Brief
from uroboros.budget import Ceiling, Counters
from uroboros.checker import Checked
from uroboros.detective_adapter import Residual, Standing
from uroboros.form_controller import Verdict
from uroboros.form_moves import Move
from uroboros.form_plan import FormPlan
from uroboros.gse_reader import GseResult
from uroboros.observer import Observation
from uroboros.operators import Generated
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
    form_plan: FormPlan | None
    incumbent: Candidate | None
    candidate: Candidate | None
    writer_reply: WriterReply | None
    transition: Transition | None
    excluded: frozenset[str]
    residuals: tuple[Residual, ...]
    authored: tuple[AuthoredBound, ...]
    measurements: tuple[tuple[str, str], ...]
    counters: Counters
    ceiling: Ceiling
    repeated: bool
    admission: Admission | None


def confirmed(state: State) -> tuple:
    return tuple(ob for ob in state.obligations if ob.status in CONFIRMED_STATUSES)


def unconfirmed_spans(state: State) -> tuple[str, ...]:
    settled = {ob.provenance.span for ob in confirmed(state)}
    abstained = {
        reading.span_id
        for reading in state.readings
        if reading.reader is not None and reading.reader.code == _ABSTAINED
    }
    return tuple(
        span.id
        for span in state.brief.spans
        if (span.start, span.end) not in settled and span.id not in abstained
    )


def pending_questions(state: State) -> tuple[Question, ...]:
    open_questions = [question for question in state.questions if question.kappa > 0]
    return tuple(sorted(open_questions, key=lambda question: -question.kappa))


def constructive_regions(state: State) -> int:
    if state.incumbent is None:
        return 0
    return sum(1 for verdict in state.incumbent.verdicts if verdict.code == _CONSTRUCTIVE)
