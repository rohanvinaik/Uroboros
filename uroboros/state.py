"""The assembled state: every source's output, in one frozen value (docs/BUILD_SPEC.md, L7, the state.py row;
docs/SEMANTIC_COMPUTER.md, The controller: "Its inputs are the outputs of every source in the table below").

Frozen interface (L7, unit 4). State is a frozen value: every field is set by the caller, with no defaults. The helpers
are pure and read the state only.
    SpanReading(span_id, reader, checked, reviews, gse, abstention, rung, code_reading, clauses, reread). abstention is the reviewer's
        verdict on a reader's abstention (the proposal "this sentence states no requirement on the code"), None when the reader did not
        abstain or the abstention has not been judged (the lead's decision; Rohan, 2026-12-05: "anything that the small agent does
        should be checked"). 2C unit 20, the ladder (BUILD_SPEC, The reading of a span): rung is the rung the span stands on, or, when
        reread is True, the rung its next reading starts at (the rung below); code_reading is the deterministic reading that stands
        (the reader's at rung reader, the clauses' at rung clauses, the refused one beneath rung formula); clauses is the 4B's clauses
        result; reader, checked, reviews and gse are the formula rung's. A span whose reader is not None is formula-sourced.
    Confirmation(unit, digest, result, spans): one verdict on a unit's restatement at its digest (2C unit 20). result is a
        confirm.ConfirmResult: the confirmer's verdict, a writer fault of the confirmer (source "writer"), or, by the lead's decision of 2026-12-06,
        a finding of the example check that kept the confirmer from being called (source "example_check", the code the finding's);
        spans are the spans that verdict marked to be read again.
    RUNGS, next_rung(rung): reader to clauses, clauses to formula, formula to formula.
    pending_spans(state), reading_spans(state), units_due(state), unit_obligations(state, unit): below.
    Candidate(source, digest, compiled, attempt, observations, standings, verdicts, moves): an attempt at the candidate
        bytes, with its digest (admission.digest of its bytes).
    State(...): the fields are those of the L7 interface, in order.
    confirmed(state) -> tuple: obligations with status known or interpolated.
    unconfirmed_spans(state) -> tuple[str, ...]: span ids with no confirmed obligation and no confirmed abstention.
    pending_spans(state): the unconfirmed spans waiting for a confirmation and no reading: a proposed prose obligation, no known one,
        reread False and (for a formula-sourced span) a per-span review that confirmed an entry.
    reading_spans(state): unconfirmed_spans minus pending_spans, plus every span with reread True.
    units_due(state): the units (restatement.unit_key) of the proposed prose obligations, in first-appearance order, none of whose own
        spans waits to be read, with no Confirmation of code confirmed or abstained at the digest the unit's restatement has now.
    unit_obligations(state, unit): the unit's prose obligations (those whose provenance span is a brief span), in obligation order.
    abstained(reading) -> bool: the rung's own result is an abstention (the reader abstained; the clauses abstained; or a rung that
        reads code found the sentence non_bearing).
    abstention_settled(reading) -> bool: the reading abstained and the reviewer confirmed that the sentence states no requirement.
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

from uroboros import frame_default, obligations as obligations_module, state_model
from uroboros.obligations import Obligation
from uroboros.terms import AtEvent, Op, at_events

from uroboros import gse_code, observer, restatement
from uroboros.admission import Admission
from uroboros.bank_budget import AuthoredBound
from uroboros.brief import Brief
from uroboros.budget import Ceiling, Counters
from uroboros.checker import Checked
from uroboros.clauses import ClausesResult
from uroboros.confirm import ConfirmResult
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
RUNGS: tuple[str, ...] = ("reader", "clauses", "formula")
_DONE_CODES = ("confirmed", "abstained")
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
    rung: str = "reader"
    code_reading: gse_code.Reading | None = None
    clauses: ClausesResult | None = None
    reread: bool = False


@dataclass(frozen=True)
class Confirmation:
    unit: str
    digest: str
    result: ConfirmResult
    spans: tuple[str, ...]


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
    confirmations: tuple[Confirmation, ...]
    attributed: tuple[tuple[str, str | None], ...]  # each span's unit by gse_code.chosen_callable (None: none can be chosen), for units_due


def next_rung(rung: str) -> str:
    """The rung below: reader to clauses, clauses to formula, formula to formula (a rung is never lowered by next_move)."""
    return RUNGS[min(RUNGS.index(rung) + 1, len(RUNGS) - 1)]


def confirmed(state: State) -> tuple:
    return tuple(ob for ob in state.obligations if ob.status in CONFIRMED_STATUSES)


def abstained(reading: SpanReading) -> bool:
    """The rung's own result is an abstention: the formula reader abstained, the 4B's clauses abstained, or a rung that reads code
    found the sentence non_bearing (an abstention is the proposal "this sentence states no requirement on the code")."""
    if reading.reader is not None:
        return reading.reader.code == _ABSTAINED
    if reading.clauses is not None and reading.clauses.source == "clauses" and reading.clauses.code == _ABSTAINED:
        return True
    return reading.code_reading is not None and reading.code_reading.code == "non_bearing"


def abstention_settled(reading: SpanReading) -> bool:
    """The reading abstained and the reviewer confirmed the abstention: the sentence states no requirement on the code."""
    return (abstained(reading) and reading.abstention is not None
            and (reading.abstention.source, reading.abstention.code) == ("reviewer", "confirmed"))


def _proposing(state: State) -> dict[str, bool]:
    """span id -> whether every value its reading proposes is known now: a span that proposes an abstract value awaits its unit's confirmation
    as a span with a proposed obligation does (Phase 2M, unit 16)."""
    known = {value.id for value in state.brief.abstract}
    return {reading.span_id: all(value.id in known for value in reading.code_reading.values)
            for reading in state.readings if reading.code_reading is not None and reading.code_reading.values and not reading.reread}


def unconfirmed_spans(state: State) -> tuple[str, ...]:
    settled = {ob.provenance.span for ob in confirmed(state)}
    settled |= {(span.start, span.end) for span in state.brief.spans if _proposing(state).get(span.id) is True}
    abstained = {reading.span_id for reading in state.readings if abstention_settled(reading)}
    return tuple(
        span.id
        for span in state.brief.spans
        if (span.start, span.end) not in settled and span.id not in abstained
    )


def _prose_spans(state: State) -> dict[tuple[int, int], str]:
    return {(span.start, span.end): span.id for span in state.brief.spans}


def unit_obligations(state: State, unit: str) -> tuple:
    """The unit's prose obligations in obligation order: those whose provenance span is a brief span, whatever their status. An
    example's obligation (its span is a block's) and an answer's (no span) are not prose."""
    prose = _prose_spans(state)
    return tuple(ob for ob in state.obligations if ob.provenance.span in prose and restatement.unit_key(ob) == unit)


def _passed(reading: SpanReading | None) -> bool:
    """Nothing but the unit's confirmation is awaited: a formula-sourced span needs an entry its per-span reviewer confirmed."""
    if reading is None or reading.reader is None:
        return True
    return any(review.source == "reviewer" and review.code == "confirmed" for review in reading.reviews)


def pending_spans(state: State) -> tuple[str, ...]:
    prose = _prose_spans(state)
    readings = {reading.span_id: reading for reading in state.readings}
    proposed = {prose[ob.provenance.span] for ob in state.obligations if ob.provenance.span in prose and ob.status == "proposed"}
    known = {prose[ob.provenance.span] for ob in state.obligations if ob.provenance.span in prose and ob.status in CONFIRMED_STATUSES}
    proposing = _proposing(state)
    proposed |= {span_id for span_id, all_known in proposing.items() if not all_known}
    known |= {span_id for span_id, all_known in proposing.items() if all_known}
    return tuple(
        span.id
        for span in state.brief.spans
        if span.id in proposed and span.id not in known
        and not (span.id in readings and readings[span.id].reread) and _passed(readings.get(span.id))
    )


def reading_spans(state: State) -> tuple[str, ...]:
    waiting = set(unconfirmed_spans(state)) - set(pending_spans(state))
    reread = {reading.span_id for reading in state.readings if reading.reread}
    return tuple(span.id for span in state.brief.spans if span.id in waiting | reread)


def values_of_unit(brief: Brief, readings, unit: str) -> tuple:
    """The abstract values of the unit (restatement.unit_key of its class), known in the brief's declarations or proposed by the readings
    that stand, one for each id: what the unit's restatement renders and its confirmation promotes (Phase 2M, unit 16)."""
    found = {value.id: value for value in brief.abstract if ".".join(value.unit[:2]) == unit}
    for reading in readings:
        code = reading.code_reading
        for value in () if code is None else code.values:
            if ".".join(value.unit[:2]) == unit:
                found.setdefault(value.id, value)
    return tuple(found.values())


def restated(state: State, unit: str) -> restatement.Restatement:
    """The unit's restatement as it stands: its prose obligations and its abstract values."""
    return restatement.restate(unit, unit_obligations(state, unit), state.brief, values_of_unit(state.brief, state.readings, unit))


def confirmation_at(state: State, unit: str) -> Confirmation | None:
    """The last Confirmation of the unit at the digest its restatement has now, or None."""
    digest = restated(state, unit).digest
    found = [c for c in state.confirmations if c.unit == unit and c.digest == digest]
    return found[-1] if found else None


def units_due(state: State) -> tuple[str, ...]:
    """The units with a proposed prose obligation, in first-appearance order, whose own spans are all settled (none waits to be read: a
    confirmation belongs to a unit, S7; the lead's decision, 2026-12-06), when no span that belongs to no unit yet is unsettled (unread,
    refused, or an abstention not yet judged: the lead's decision, 2026-12-06, after the acceptance), and that have no Confirmation of code confirmed or abstained at
    the digest their restatement has now."""
    prose = _prose_spans(state)
    waiting = set(reading_spans(state))
    blocked = _blocked(state, waiting)
    units = dict.fromkeys(restatement.unit_key(ob) for ob in state.obligations if ob.provenance.span in prose and ob.status == "proposed")
    units |= dict.fromkeys(".".join(value.unit[:2]) for reading in state.readings if reading.code_reading is not None and not reading.reread
                           for value in reading.code_reading.values if value.id not in {v.id for v in state.brief.abstract})
    due = []
    for unit in units:
        spans = {prose[ob.provenance.span] for ob in unit_obligations(state, unit)}
        if spans & waiting or blocked is None or unit in blocked:
            continue
        digest = restated(state, unit).digest
        if not any(c.unit == unit and c.digest == digest and c.result.code in _DONE_CODES for c in state.confirmations):
            due.append(unit)
    return tuple(due)


def _blocked(state: State, waiting: set[str]) -> frozenset[str] | None:
    """The units a waiting span with no obligation holds back, or None when such a span holds back every unit. Such a span (unread,
    refused, an abstention not yet confirmed) is not settled (the lead's decision, 2026-12-06, after the acceptance: a unit is due
    only when every span attributed to it has a reading or a confirmed abstention). It is attributed to the unit of the callable
    `gse_code.chosen_callable` picks for it (`State.attributed`, one derivation, the reader's own selection); where none can be chosen
    it is attributed to none, and holds back every unit. A waiting span that holds an obligation is its unit's own."""
    held = {ob.provenance.span for ob in state.obligations}
    attributed = dict(state.attributed)
    units: set[str] = set()
    for span in state.brief.spans:
        if span.id in waiting and (span.start, span.end) not in held:
            unit = attributed.get(span.id)
            if unit is None:
                return None
            units.add(unit)
    return frozenset(units)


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


# The floor and the defaults (Phase 2M, unit 16; docs/BUILD_SPEC.md, design items 6 to 9).

def default_obligations(state: State) -> tuple:
    """The frame defaults of the confirmed obligations: a pure function of the known set (frame_default.defaults)."""
    if state.brief is None or not state.brief.abstract:
        return ()
    known = tuple(ob for ob in confirmed(state) if isinstance(ob, Obligation)
                  and (not obligations_module.is_default(ob) or ob.sign == "open"))  # a suspended default (open) is left out of the defaults
    return frame_default.defaults(state.brief, known)


def suspensions(state: State) -> tuple[tuple[str, str], ...]:
    """(default id, what defeated it) for each default an example defeated, at the digest each unit's restatement has now: the example check's
    defeats_default findings, which did not block the confirmation."""
    found: dict[str, str] = {}
    for confirmation in state.confirmations:
        result = confirmation.result
        if result.source != "example_check" or result.code != "defeats_default":
            continue
        if confirmation.digest != restated(state, confirmation.unit).digest:
            continue
        for finding in result.reply if isinstance(result.reply, tuple) else ():
            for default_id in finding.deciding:
                found.setdefault(default_id, finding.detail)
    return tuple(found.items())


def defaults_in_force(state: State) -> tuple:
    """The defaults not suspended: what a delivery can rest on."""
    suspended = {default_id for default_id, _why in suspensions(state)}
    return tuple(ob for ob in default_obligations(state) if ob.id not in suspended)


def ending_of(state: State) -> str:
    """The ending of a delivered run: delivered_on_defaults when at least one frame default is in force for it, else delivered (the lead's
    decision, 2026-12-08, after Communicating Determinism sections 4 and 5)."""
    return "delivered_on_defaults" if defaults_in_force(state) else "delivered"


def unobserved(state: State, known_only: bool = False) -> tuple[tuple[str, str], ...]:
    """(method, role) for each effect obligation whose role no observer method reads: no history separates it from its rivals. known_only:
    only the effects stated with known authority (status known), not an interpolated one."""
    if state.brief is None:
        return ()
    known = tuple(ob for ob in confirmed(state) if isinstance(ob, Obligation))
    full = known + default_obligations(state)
    found = []
    for value in state.brief.abstract:
        seen = state_model.observers(state.brief, full, value.unit)
        for ob in known:
            for role, event in sorted(at_events(ob.body)):
                identity = ob.body == Op("eq", (AtEvent(role, "after"), AtEvent(role, "before")))
                if (event == "after" and (ob.status == "known" or not known_only) and ob.scope.unit.path[:-1] == value.unit and ob.scope.unit.path[-1] != "__init__" and not identity
                        and not seen.get(role) and (ob.scope.unit.path[-1], role) not in found):
                    found.append((ob.scope.unit.path[-1], role))
    return tuple(found)
