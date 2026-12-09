"""The run loop: the facts of one build, the State assembled from them, and each move carried out (docs/SEMANTIC_COMPUTER.md,
The controller's moves and Rival resolution; docs/BUILD_SPEC.md, L7, the cli.py and run.py rows, Lead's decisions and Budgets).

Rohan's words behind it. Prompt 103: each source decides only its own part and the semantic computer composes them; nothing
here decides success. 2026-12-04: "while Uroboros is written as if driven directly by a human operator, the cheap hack/dirty
run I'm using right now is to have an LLM like you actually be the "human" driving it. That shouldn't actually change anything
about Urobros itself": the person is read from a stream, and an answer carries the authority the run was started with.
"A teacher answer is `known`, with the person, or the operator in their place, as authority" (BUILD_SPEC, Lead's decisions).

Frozen interface (L7, run.py; the lead's brief for the build loop):
    Instruments(propose, review, review_abstention, read_gse, read_code, clauses, confirm, write, observe, standing, grounded, votes, measure,
        lint_fixable, lint_fix, decompose): every source the loop calls, as a parameter object. cli.real_instruments() gives the real
        ones; a test gives fakes. read_code(brief, span, *, number_from) -> gse_code.Reading is the deterministic reader (2C unit 21);
        clauses(brief, span, *, num_predict, timeout, previous) -> ClausesResult is the 4B's clauses; confirm(brief, unit, restatement,
        *, num_predict, timeout) -> ConfirmResult is the unit's confirmer.
    Options(module, authority, ceiling, model_timeout, test_timeout, detective_deadline, detective).
    Run: the facts accumulated so far, private and mutable. A fresh State is assembled from them on each step.
        Run.examples: tuple[example_compiler.Compiled, ...] = (): the brief's compiled example blocks (2C unit 5). _obligations
        returns the prose obligations, then the examples' obligations in block order (known, never replaced by an answer), then
        run.added; a point example is a premise like any other, so the partition and op_repair see it.
    Finish(outcome, reason, state): outcome is "delivered" or "handed_back"; state is the State the last move was chosen on.
    assemble(run) -> State: pure in the facts. drive(run) -> Finish: assemble, next_move, record, carry out, until deliver or
        hand_back.
    jsonable(value): a value as JSON, for a record payload.

What the loop derives (the lead's decisions, not Rohan's rulings):
    - The ladder (2C unit 21; BUILD_SPEC, The reading of a span): _read_span walks a span down reader, clauses, formula, one rung when
      the rung refuses or is dissented from; every reading the reader or the clauses emit is proposed. A prose obligation is known
      when its unit's Confirmation at the digest the unit's restatement has now is `confirmed` and, for a formula-sourced
      obligation, the per-span reviewer confirmed that entry; else it stays proposed. An answer replaces an
      obligation by the rival's obligation (same id, status known, the answer's authority, the span kept).
    - A read move reads the spans that need it, then confirms the units then due, in the same move (no twelfth move). _confirm
      checks the unit's readings against the examples first (example_check): a contradiction sends the spans that decide it one rung
      down and the confirmer is not called; bounded and unsupported_query keep the readings proposed, name a residual and count
      against the reading budget; not_decidable is recorded and does not block.
    - Answers that no longer name an open_question rival (the replaced obligation's rivals were regenerated) stay in the record
      and are not passed to resolvers.resolve, which refuses them.
    - A rival's state is read per separation in the scope unit of its own target; a fence rival whose test ran on the incumbent is
      observed, or unreached when that observation was unreached.
    - Moves that issue a writer request add that move's own exclusions to the held ones when the request is issued; a rejected
      candidate stays in the state with its transition, so next_move itself names its realization as the one to exclude.
    - Detective's standing, the banks and the verdicts are read for a candidate that is accepted.
    - Admitted defs accumulate until every opened slot is admitted; an attempt that admits a slot not admitted before is progress.
    - A reply_incomplete is a writer-channel event, not a construction attempt (the lead's ruling): it counts as non-progress only
      when the request already held one slot.
    - A request identical to an earlier one with the state unchanged is not sent; it is a non-progress attempt of its phase.
    - The incumbent is observed on every enrolled test it has no observation of before the next move is chosen.
    - A Detective Residual is a question (questions.residual_question): A the candidate's outcome, B the mutant's. The answer adds
      a known required obligation with the run's authority: applicability the witness arguments, body result == the chosen
      outcome, which must round-trip as a literal, else the run hands back naming it.
    - An answered question's history is a test of the chosen obligation (state.answered; next_move.tests_for enrols it).
    - A question's answer settles the reading: the chosen reading's obligation is required, known, with the run's authority,
      the same id and the span kept; letter A does this for an open target too.
    - A brief conflict, the spans left after the reading budget and a reviewer that abstained have no letters: the text is
      printed and the run hands back with it as the reason, so the person revises the brief.
    - A question already answered in this run, asked again with the same words, hands back instead of asking again.

The episode record (episode.py; Run.episode, None when a test builds a Run without one): begin_step writes each step when its move is
chosen; an instrument call is written when its result is in the run's facts, with the State assembled from the facts then, so a
result joins the facts as it returns (a reading gains its reply, its GSE and each review one by one; an accepted candidate becomes
the incumbent with its observations, then its verdicts, moves, standing and measurements, one call each); a result that changes
no fact (a compile with every slot admitted, an isolate experiment that was dropped, a lint fix not yet observed) is a call with an
empty delta. The incumbent is observed on the tests a move enrolled inside that move's step, so a step's consequence is the State
the next step reads. _rivals_and_plan keeps its last answer while its inputs are equal; so does _outcomes (the partition's
ProbeOutcomes, Phase 2S unit 2), which assemble turns into State.partition.

Standard library and the package's own sources.
"""

import ast
import dataclasses
import json
import math
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, TextIO

from uroboros import (
    frame_default,
    admission,
    clauses as clauses_module,
    codes,
    confirm as confirm_module,
    confirm_acts,
    detective_adapter,
    budget,
    example_check,
    example_compiler,
    checker,
    episode as episodes,
    form_controller,
    form_moves,
    form_plan,
    graft,
    gse_code,
    next_move,
    observer,
    op_point,
    op_repair,
    partition,
    python_compiler,
    questions,
    reader,
    record,
    render_enforcement,
    render_request,
    resolvers,
    restatement,
    review,
    rival_state,
    rivals,
    separators,
    state,
    transition,
)
from uroboros.brief import Brief, Span
from uroboros.budget import Ceiling, Counters
from uroboros.detective_adapter import Fate, Residual
from uroboros.gse_code_lexicon import Lexicon
from uroboros import terms, values
from uroboros.brief import roles_for
from uroboros.obligations import HistoryObligation, Obligation, Provenance, is_precondition
from uroboros.scope import Scope, Unit
from uroboros.python_compiler import Compiled
from uroboros.record import Record
from uroboros.render_enforcement import Enforcement
from uroboros.resolvers import Answer
from uroboros.state import Candidate, Confirmation, SpanReading, State, defaults_in_force, suspensions, values_of_unit
from uroboros.transition import COMPILER_ADMITTED, Attempt, Outcome, Transition

DELIVERED = "delivered"
DELIVERED_ON_DEFAULTS = "delivered_on_defaults"  # a delivery that rests on a frame default in force (Phase 2M, unit 16)
HANDED_BACK = "handed_back"
FIRST_LETTER = "A"
Path = tuple[str, ...]


@dataclass(frozen=True)
class Instruments:
    propose: Callable[..., Any]
    review: Callable[..., Any]
    review_abstention: Callable[..., Any]
    read_gse: Callable[..., Any]
    read_code: Callable[..., Any]
    clauses: Callable[..., Any]
    confirm: Callable[..., Any]
    write: Callable[..., Any]
    observe: Callable[..., Any]
    standing: Callable[..., Any]
    grounded: Callable[..., Any]
    votes: Callable[..., Any]
    measure: Callable[..., Any]
    lint_fixable: Callable[[str, str], frozenset]
    lint_fix: Callable[[str, str], str | None]
    decompose: Callable[..., str | None]
    registers: tuple[str, ...] = ("first", "second")  # the registers the span's unit is chosen in, as `read_code` reads them
    lexicon: Lexicon | None = None  # the lexicon the clauses rung reads with (None: the seed); rung 1's `read_code` carries its own


@dataclass(frozen=True)
class Options:
    module: str
    authority: str
    ceiling: Ceiling
    model_timeout: float
    test_timeout: float
    detective_deadline: float
    detective: bool


@dataclass(frozen=True)
class Finish:
    outcome: str
    reason: str
    state: State


@dataclass
class Run:
    brief: Brief
    declarations_source: str
    options: Options
    instruments: Instruments
    record: Record
    stdin: TextIO
    stdout: TextIO
    readings: dict[str, SpanReading] = field(default_factory=dict)
    replaced: dict[str, Any] = field(default_factory=dict)
    added: list[Any] = field(default_factory=list)
    answered: list[tuple[str, separators.Probe]] = field(default_factory=list)
    answer_log: list[tuple[str, tuple[str, ...], str, str, str]] = field(default_factory=list)
    resolved: list[Residual] = field(default_factory=list)
    resolved_fates: list[detective_adapter.Fate] = field(default_factory=list)
    answers: list[Answer] = field(default_factory=list)
    asked: set[str] = field(default_factory=set)
    probes: list[separators.Probe] = field(default_factory=list)
    residuals: list[Residual] = field(default_factory=list)
    survivors: list[Fate] = field(default_factory=list)
    measurements: list[tuple[str, str]] = field(default_factory=list)
    incumbent: Candidate | None = None
    candidate: Candidate | None = None
    writer_reply: Any = None
    transition: Transition | None = None
    excluded: list[tuple[str, str]] = field(default_factory=list)
    counters: Counters = field(default_factory=Counters)
    repeated: bool = False
    last_move: str | None = None
    kept: dict[Path, str] = field(default_factory=dict)
    imports: list[str] = field(default_factory=list)  # the standard library imports the writer's replies carried outside their defs
    pending: dict[Path, python_compiler.Slot] = field(default_factory=dict)
    request: str = ""
    enforcement: Enforcement | None = None
    attempt: next_move.Move | None = None
    remeasured: list[str] = field(default_factory=list)
    typed: list[str] = field(default_factory=list)  # the raw lines read from the person for the question being asked
    episode: episodes.Episode | None = None
    examples: tuple[example_compiler.Compiled, ...] = ()  # the compiled example blocks of the brief (2C unit 5)
    planned: tuple[Any, Any] | None = None  # the last (inputs, result) of _rivals_and_plan: it is pure in its inputs
    outcomed: tuple[Any, Any] | None = None  # the last (key, outcomes) of _outcomes: pure in its inputs
    answer_conditions: set[str] = field(default_factory=set)  # ids of the input conditions an answer made ("R never occurs")
    confirmations: list[Confirmation] = field(default_factory=list)  # each unit's verdicts, in order (2C unit 21)
    attribution: tuple[tuple[str, str | None], ...] | None = None  # _attributed's answer, made once


# The record.

def jsonable(value: Any) -> Any:
    """A value as JSON: dataclasses as objects, sets sorted, non-finite floats and anything else as their repr."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else repr(value)
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        return {f.name: jsonable(getattr(value, f.name)) for f in dataclasses.fields(value)}
    if isinstance(value, dict):
        return {str(key): jsonable(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [jsonable(item) for item in value]
    if isinstance(value, (set, frozenset)):
        return sorted((jsonable(item) for item in value), key=lambda item: json.dumps(item, sort_keys=True))
    return repr(value)


def _log(run: Run, entry_kind: str, /, **payload: Any) -> None:
    record.append(run.record, entry_kind, jsonable(payload))


def _dotted(path: Path) -> str:
    return ".".join(path)


# The episode record (episode.py): each instrument call is written when its result is in the run's facts, with the State
# assembled from the facts then; none of it is read back by the run, and a run with no episode writes nothing.

Called = tuple[str, dict, dict]


def _took(run: Run, instrument: str, inputs: dict, outputs: dict) -> State | None:
    """Write the call's entry; the State assembled after it, or None when the run keeps no episode."""
    if run.episode is None:
        return None
    after = assemble(run)
    episodes.call(run.episode, instrument, inputs, outputs, after, _facts(run))
    return after


def _facts(run: Run) -> dict:
    """The run's facts outside the State that steer its behaviour: the loop's own memory. Where a class has an abstract value (Phase 2M, unit 16),
    also the frame defaults in force and the suspended ones, which are pure in the known set, so that a learner reads the floor and the default
    as classes."""
    found = _loop_facts(run)
    if run.brief.abstract:
        current = assemble(run)
        found["defaults"] = [ob.id for ob in defaults_in_force(current)]
        found["suspended"] = [list(pair) for pair in suspensions(current)]
    return found


def _loop_facts(run: Run) -> dict:
    return {"remeasured": run.remeasured, "asked": sorted(run.asked), "kept": run.kept, "imports": run.imports, "pending": run.pending,
            "resolved": run.resolved, "resolved_fates": run.resolved_fates, "request": run.request,
            "attempt": None if run.attempt is None else run.attempt.kind}


def _reply_record(reply: Any) -> dict:
    """A model reply as it came back: its code, done_reason, token counts, error, the content unblanked, the thinking and the timings."""
    names = ("code", "done_reason", "prompt_tokens", "reply_tokens", "error", "content", "thinking", "timings")
    return {name: getattr(reply, name, None) for name in names}


def _took_called(run: Run, called: Called | None) -> None:
    if called is not None:
        _took(run, *called)


def _messages(reply: Any) -> Any:
    """The message list the model was sent, from the exact request payload; None when the reply carries none."""
    request = getattr(reply, "request", None)
    return request.get("messages") if isinstance(request, dict) else None


def _temperature(reply: Any) -> Any:
    """The temperature the model was sent, from the exact request payload; None when the reply carries none."""
    request = getattr(reply, "request", None)
    options = request.get("options") if isinstance(request, dict) else None
    return options.get("temperature") if isinstance(options, dict) else None


def _set_counters(run: Run, name: str, counters: Counters, progressed: bool) -> None:
    if run.episode is not None:
        episodes.note_counter(run.episode, name, getattr(run.counters, name), getattr(counters, name), progressed)
    run.counters = counters


# The facts as a State.

def assemble(run: Run) -> State:
    obligations = _obligations(run)
    confirmed = tuple(ob for ob in obligations if ob.status in state.CONFIRMED_STATUSES)
    generated, plan = _rivals_and_plan(run, obligations, confirmed)
    states = _rival_states(plan, generated, obligations, run.incumbent)
    answers = _live_answers(run.answers, states)
    resolutions = resolvers.resolve(states, answers)
    outcomes = _outcomes(run, obligations, generated)
    split = partition.partition(outcomes, plan, resolutions)
    kappas = resolvers.kappa(plan, states, resolutions)
    asked = questions.questions(plan, kappas, resolutions, generated, run.brief, obligations, ceiling=run.options.ceiling.value)
    return State(
        brief=run.brief,
        readings=tuple(run.readings[span.id] for span in run.brief.spans if span.id in run.readings),
        obligations=obligations,
        generated=generated,
        plan=plan,
        rival_states=states,
        resolutions=resolutions,
        kappas=kappas,
        questions=asked,
        answers=answers,
        answered=tuple(run.answered),
        answer_log=tuple(run.answer_log),
        form_plan=form_plan.plan_form(obligations, generated, plan, run.brief, {}),
        incumbent=run.incumbent,
        candidate=run.candidate,
        writer_reply=run.writer_reply,
        transition=run.transition,
        excluded=tuple(run.excluded),
        residuals=tuple(run.residuals),
        unsupported=plan.unsupported,
        authored=tuple(run.brief.declarations.bounds),
        measurements=tuple(run.measurements),
        counters=run.counters,
        ceiling=run.options.ceiling,
        repeated=run.repeated,
        admission=_admission(run.incumbent),
        last_move=run.last_move,
        survivors=tuple(run.survivors),
        partition=split,
        repairs=op_repair.repair_rivals(obligations, split.collisions, run.brief, run.options.ceiling.value),
        confirmations=tuple(run.confirmations),
        attributed=_attributed(run),
    )


def _attributed(run: Run) -> tuple[tuple[str, str | None], ...]:
    """Each span's unit: the callable gse_code.chosen_callable picks for it (the reader's own selection), cut to its first two names as
    restatement.unit_key cuts a scope path, None when none can be chosen. Pure in the brief and the lexicon: made once."""
    if run.attribution is None:
        found = []
        for span in run.brief.spans:
            chosen = gse_code.chosen_callable(run.brief, span, run.instruments.lexicon, run.instruments.registers)
            found.append((span.id, None if chosen is None else ".".join(chosen.path[:2])))
        run.attribution = tuple(found)
    return run.attribution


def _restate(run: Run, unit: str, held: tuple) -> Any:
    """The unit's restatement, with its abstract values (state.values_of_unit): the one derivation the digests of State and of the run share."""
    return restatement.restate(unit, held, run.brief, values_of_unit(run.brief, run.readings.values(), unit))


def _outcomes(run: Run, obligations: tuple, generated: tuple) -> tuple:
    """The outcomes at each probe, pure in the obligations, the rivals and the ceiling: the last answer stands while they are equal."""
    key = (obligations, generated, run.options.ceiling.value)
    if run.outcomed is not None and run.outcomed[0] == key:
        return run.outcomed[1]
    found = separators.outcomes_at(obligations, generated, run.brief, run.options.ceiling.value)
    run.outcomed = (key, found)
    return found


def _obligations(run: Run) -> tuple:
    """The prose obligations, then the examples' obligations in block order (known, and never replaced), then run.added. A prose
    obligation is known when its unit's Confirmation at the digest the unit's restatement has now is `confirmed` and, for an entry
    of the formula rung, its per-span reviewer confirmed it (BUILD_SPEC, Status); the restatement does not read the status, so
    its digest is the same before and after."""
    prose = _prose(run)
    confirmed_units = _confirmed_units(run, tuple(ob for ob, _passed in prose))
    settled = tuple(dataclasses.replace(ob, status="known") if passed and ob.status == "proposed" and restatement.unit_key(ob) in confirmed_units
                    else ob for ob, passed in prose)
    examples = tuple(ob for item in run.examples for ob in item.obligations)
    held = settled + examples + tuple(run.added)
    return held + _suspended_defaults(run, held, tuple(ob for ob, _passed in prose))


def _suspended_defaults(run: Run, held: tuple, prose: tuple) -> tuple:
    """The frame defaults an example defeated, as obligations with sign open (Phase 2M, unit 16; the lead's decision, 2026-12-08): a suspended
    default is no premise, so its role is open at the floor; it stays a target, so that rivals are made of it and the question is asked where
    one differs. The defeats_default findings of a unit at the digest its restatement has now."""
    if not run.brief.abstract or not run.confirmations:
        return ()
    ids: set[str] = set()
    for unit in dict.fromkeys(c.unit for c in run.confirmations if c.result.code == "defeats_default"):
        digest = _restate(run, unit, tuple(ob for ob in prose if restatement.unit_key(ob) == unit)).digest
        for c in run.confirmations:
            if c.unit == unit and c.digest == digest and c.result.code == "defeats_default" and isinstance(c.result.reply, tuple):
                ids.update(default_id for finding in c.result.reply for default_id in finding.deciding)
    known = tuple(ob for ob in held if isinstance(ob, Obligation) and ob.status in ("known", "interpolated"))
    return tuple(dataclasses.replace(ob, sign="open") for ob in frame_default.defaults(run.brief, known) if ob.id in ids)


def _prose(run: Run) -> list[tuple[Any, bool]]:
    """The prose obligations in obligation order, replaced ones as they stand, each with whether its own rung's check passed."""
    found: list[tuple[Any, bool]] = []
    for span in run.brief.spans:
        reading = run.readings.get(span.id)
        if reading is not None:
            found.extend(_span_obligations(reading))
    return [(run.replaced.get(ob.id, ob), passed) for ob, passed in found]


def _confirmed_units(run: Run, prose: tuple) -> frozenset[str]:
    """The units whose last Confirmation at their current digest is `confirmed`."""
    confirmed_units: set[str] = set()
    for unit in dict.fromkeys(restatement.unit_key(ob) for ob in prose):
        digest = _restate(run, unit, tuple(ob for ob in prose if restatement.unit_key(ob) == unit)).digest
        if any(c.unit == unit and c.digest == digest and c.result.code == "confirmed" for c in run.confirmations):
            confirmed_units.add(unit)
    return frozenset(confirmed_units)


def _span_obligations(reading: SpanReading) -> list[tuple[Any, bool]]:
    """The span's proposed obligations, each with whether its own rung's check passed: a reader's or the clauses' obligation has no
    check but its unit's confirmation; a formula entry passed when the checker admitted it and the per-span reviewer confirmed it."""
    if reading.reader is None:
        read = reading.code_reading
        return [(ob, True) for ob in read.obligations] if read is not None and read.code == "read" else []
    admitted = [checked for checked in reading.checked if checked.code == "admitted"]
    found = []
    for index, checked in enumerate(admitted):
        verdict = reading.reviews[index] if index < len(reading.reviews) else None
        passed = verdict is not None and verdict.source == "reviewer" and verdict.code == "confirmed"
        found.append((checked.obligation, passed))
    return found


def _rivals_and_plan(run: Run, obligations: tuple, confirmed: tuple):
    """The rivals and the plan, pure in the obligations and the probes held: the last answer stands while they are equal, so a
    State assembled after every call of a step does not plan again for facts that did not change."""
    key = (obligations, tuple(run.probes), run.options.ceiling.value)
    if run.planned is not None and run.planned[0] == key:
        return run.planned[1]
    found = _plan_rivals(run, obligations, confirmed)
    run.planned = (key, found)
    return found


def _plan_rivals(run: Run, obligations: tuple, confirmed: tuple):
    ceiling = run.options.ceiling.value
    varied = tuple(ob for ob in confirmed if not _answer_condition(run, ob))
    structured = rivals.generate(varied, run.brief)
    first = separators.plan(obligations, structured, run.brief, ceiling)
    probes = first.cover + tuple(run.probes)
    points = tuple(entry for entry in op_point.point_rivals(varied, probes, run.brief, ceiling) if entry.code == "generated")
    generated = structured + points
    return generated, separators.plan(obligations, generated, run.brief, ceiling)


def _answer_condition(run: Run, ob: Any) -> bool:
    """An input condition an answer made (the lead's decision, 2026-12-05): its region is exact by construction and the person
    has just chosen it, so operators do not vary it and it raises no question about calls."""
    return (isinstance(ob, Obligation) and ob.id in run.answer_conditions
            and is_precondition(ob, review.input_names(run.brief, ob)))


def _rival_states(plan: separators.Plan, generated: tuple, obligations: tuple, incumbent: Candidate | None) -> tuple:
    by_rival = {entry.rival.id: entry for entry in generated if entry.code == "generated" and entry.rival is not None}
    by_id = {ob.id: ob for ob in obligations}
    found = []
    for separation in plan.separations:
        entry = by_rival.get(separation.rival_id)
        if entry is None:
            raise ValueError(f"no generated rival {separation.rival_id} for its separation")
        target = by_id.get(entry.obligation_id)
        if target is None:
            raise ValueError(f"no obligation {entry.obligation_id} for a rival")
        seen = _seen_on(incumbent, target, separation)
        found.append(rival_state.state_of(separation, target, target.scope.unit, {separation.rival_id: seen} if seen else None))
    return tuple(found)


def _seen_on(incumbent: Candidate | None, target: Any, separation: separators.Separation) -> str | None:
    """observed when a fence test of the rival ran on the incumbent, unreached when that observation was unreached."""
    if incumbent is None or separation.code != "separating" or separation.direction != "fence":
        return None
    directions = separation.directions or (separation.direction,) * len(separation.probes)
    ids = {observer.test_id(target, probe) for probe, direction in zip(separation.probes, directions) if direction == "fence"}
    seen = [o for o in incumbent.observations if o.test_id in ids and o.code != observer.UNAVAILABLE]
    if not seen:
        return None
    return "unreached" if any(o.code == observer.UNREACHED for o in seen) else "observed"


def _live_answers(answers: list[Answer], states: tuple) -> tuple[Answer, ...]:
    open_ids = {s.rival_id for s in states if s.code == "open_question"}
    latest = {answer.rival_id: answer for answer in answers if answer.rival_id in open_ids}
    return tuple(latest.values())


def _admission(incumbent: Candidate | None):
    if incumbent is None:
        return None
    return admission.admit(incumbent.source.encode("utf-8"), incumbent.digest)


def _digest_of(source: str) -> str:
    return admission.digest(source.encode("utf-8"))


def _attempt(compile_code: str, observations: tuple) -> Attempt:
    return Attempt(compile_code, tuple(Outcome(o.test_id, o.obligation_id, o.code) for o in observations))


def start_from(run: Run, source: str) -> None:
    """The build starts from existing code (Phase 2S, unit 10): the source is the incumbent before the first move, with no
    attempt, observation, vote, standing or form move yet. It is not taken through _adopt: its tests are observed by _ready
    and its bounds remeasured, and the first accepted candidate replaces it. Its protection is per history, as any
    incumbent's is, once it is observed."""
    run.incumbent = Candidate(source, _digest_of(source), (), Attempt(COMPILER_ADMITTED, ()), (), (), (), ())
    _log(run, "start_from", digest=run.incumbent.digest, bytes=len(source.encode("utf-8")))


# The loop.

def _log_conflicts(run: Run, current: State, move: next_move.Move) -> None:
    """The hand-back groups the inputs where the obligations allow no outcome into one line each; the full list of inputs
    stays here, one "conflict" entry per set of obligations (the lead's decision)."""
    if move.kind != next_move.ASK or ("solver", "inconsistent") not in move.warrant or current.plan is None:
        return
    groups: dict[tuple[str, ...], list] = {}
    for probe, ids in current.plan.empty_target:
        groups.setdefault(tuple(ids), []).append({name: repr(value) for name, value in probe.assignment})
    for ids, inputs in groups.items():
        _log(run, "conflict", obligations=list(ids), inputs=inputs)


def drive(run: Run) -> Finish:
    current = _ready(run)
    while True:
        move = next_move.next_move(current)
        _begin_step(run, current, move)
        _log(run, "move", kind=move.kind, warrant=move.warrant, slots=[_dotted(s.path) for s in move.slots],
             spans=move.spans, units=move.units, residuals=move.residuals, exclusions=len(move.exclusions))
        _log_conflicts(run, current, move)
        run.repeated = False
        if move.kind != next_move.REMEASURE:
            run.remeasured = []
        done = _EXECUTORS[move.kind](run, current, move)
        run.last_move = move.kind
        # The incumbent is observed on the tests the move enrolled inside the step that enrolled them, so the next step reads a
        # State that is already whole and the step's consequence is the State that step leaves.
        current = assemble(run) if done is not None else _ready(run)
        _end_step(run, current)
        if done is not None:
            return done


def _begin_step(run: Run, current: State, move: next_move.Move) -> None:
    if run.episode is not None:
        episodes.begin_step(run.episode, current, move, next_move.eligibility(current), _facts(run))


def _end_step(run: Run, current: State) -> None:
    if run.episode is not None:
        episodes.end_step(run.episode, current, _facts(run))


def _ready(run: Run) -> State:
    """The state, with the incumbent observed on every enrolled test it has no observation of."""
    current = assemble(run)
    if run.incumbent is None:
        return current
    seen = {o.test_id for o in run.incumbent.observations}
    missing = tuple(test for test in next_move.tests_for(current) if test.id not in seen)
    if not missing:
        return current
    fresh = run.instruments.observe(run.incumbent.source, run.options.module, missing, run.brief,
                                    timeout=run.options.test_timeout)
    _log_observations(run, fresh)
    run.incumbent = _with_observations(run.incumbent, run.incumbent.observations + tuple(fresh))
    after = _took(run, "observer", {"source": run.incumbent.source, "module": run.options.module, "tests": missing,
                                    "timeout": run.options.test_timeout}, {"observations": tuple(fresh)})
    return after if after is not None else assemble(run)


def _with_observations(candidate: Candidate, observations: tuple) -> Candidate:
    return dataclasses.replace(candidate, observations=observations, attempt=_attempt(candidate.attempt.compile_code, observations))


def _log_observations(run: Run, observations) -> None:
    for o in observations:
        _log(run, "observation", test_id=o.test_id, obligation_id=o.obligation_id, code=o.code, detail=o.detail,
             events=o.events, memory_capped=o.memory_capped, violated=o.violated)


# read.

NO_CALLABLE = "no callable to read the clauses for"
_CONFIRMER_FAULT = "writer"


def _read(run: Run, current: State, move: next_move.Move) -> Finish | None:
    before = _confirmed_spans(current)
    spans = {span.id: span for span in run.brief.spans}
    again = any(span_id in run.readings for span_id in move.spans)
    pending = set(state.pending_spans(current))
    for span_id in _proposers_first(run, move.spans):
        if span_id not in pending:  # a pending span waits for its unit's confirmation, not for a reading
            _read_span(run, spans[span_id])
    _confirm_due(run)
    if again:  # the reading budget counts re-reads after the first reading (the lead's decision, 2026-12-05)
        progressed = _confirmed_spans(assemble(run)) > before
        _set_counters(run, "reading", budget.after_reading(run.counters, progressed), progressed)
    return None


def _proposers_first(run: Run, span_ids: tuple[str, ...]) -> list[str]:
    """The spans in the order they are read: where the third register is named and a class is declared, the spans whose deterministic reading
    proposes an abstract value come first, so that a method's sentence reads the roles a holding sentence later in the brief proposes (the lead's
    decision, 2026-12-08); otherwise the order given. Reading is pure, so a span is read here only to see whether it proposes."""
    if "third" not in run.instruments.registers or not any(c.kind == "class" for c in run.brief.declarations.callables):
        return list(span_ids)
    spans = {span.id: span for span in run.brief.spans}
    proposes = {span_id: bool(run.instruments.read_code(run.brief, spans[span_id], number_from=1).values) for span_id in span_ids}
    return sorted(span_ids, key=lambda span_id: not proposes[span_id])


def _confirm_due(run: Run) -> None:
    """The units due on the State assembled after the reading: a first reading and its confirmation are one read move."""
    for unit in state.units_due(assemble(run)):
        _confirm(run, unit)


def _confirmed_spans(current: State) -> int:
    settled = {ob.provenance.span for ob in state.confirmed(current)}
    abstained = {reading.span_id for reading in current.readings if state.abstention_settled(reading)}
    return sum(1 for span in current.brief.spans if (span.start, span.end) in settled or span.id in abstained)


def _allowance(messages: list[dict]) -> int:
    return budget.reply_allowance("".join(message["content"] for message in messages))


def _read_span(run: Run, span: Span) -> None:
    """Walk the span down the ladder from the rung it starts at (BUILD_SPEC, The reading of a span): the deterministic reader, then the
    4B's clauses read by it, then the 4B's formula proposal; an abstention at any rung is judged by the abstention check."""
    prior = run.readings.get(span.id)
    rung = "reader" if prior is None else prior.rung
    previous = _previous_lines(prior, run.confirmations, run.brief)
    refused: gse_code.Reading | None = None
    asked: Any = None
    reading: SpanReading | None = None
    if rung == "reader":
        reading, refused = _rung_reader(run, span)
        rung = "clauses"
    if reading is None and rung == "clauses":
        reading, refused, asked = _rung_clauses(run, span, previous, refused)
    if reading is None:
        _rung_formula(run, span, previous, refused, asked)
    current = run.readings[span.id]
    if state.abstained(current) and current.abstention is None:
        _judge_abstention(run, span)


def _judge_abstention(run: Run, span: Span) -> None:
    """The abstention check: confirmed settles the span, a dissent marks it read again one rung down, abstained goes to ask."""
    verdict = _review_abstention(run, span)
    if (verdict.source, verdict.code) == ("reviewer", "dissent"):
        _mark_reread(run, span.id)


def _mark_reread(run: Run, span_id: str) -> None:
    """The span is read again, one rung down: its next reading starts at the rung below the one it stands on."""
    reading = run.readings[span_id]
    run.readings[span_id] = dataclasses.replace(reading, reread=True, rung=state.next_rung(reading.rung))


def _code_log(run: Run, source: str, span: Span, result: gse_code.Reading) -> None:
    _log(run, "reply", source=source, span=span.id, code=result.code, obligations=[ob.id for ob in result.obligations],
         refused=[(r.text, r.why) for r in result.refused], non_bearing=result.non_bearing)


def _rung_reader(run: Run, span: Span) -> tuple[SpanReading | None, gse_code.Reading | None]:
    """The deterministic reader reads the span (rung reader). read: proposed obligations; non_bearing: an abstention; refused: the
    next rung (no reading, the refused Reading kept for the record)."""
    result = run.instruments.read_code(_with_proposals(run, span), span, number_from=1)
    run.readings[span.id] = SpanReading(span.id, None, (), (), None, rung="reader", code_reading=result)
    _took(run, "gse_code", {"span": span.id, "number_from": 1}, {"result": result})
    _code_log(run, gse_code.SOURCE, span, result)
    return (None, result) if result.code == "refused" else (run.readings[span.id], None)


def _rung_clauses(run: Run, span: Span, previous: tuple[str, ...], refused: gse_code.Reading | None
                  ) -> tuple[SpanReading | None, gse_code.Reading | None, Any]:
    """The 4B's clauses, each read by the deterministic reader (rung clauses). A span with no callable to read it skips the rung and
    the record names the skip. proposed and read: proposed obligations; abstained, or every clause non_bearing: an abstention;
    unattested, or a clause refused: the next rung; a writer fault stands at this rung (the instrument's remeasure)."""
    if gse_code.chosen_callable(run.brief, span, None, run.instruments.registers) is None:
        _log(run, "reply", source=clauses_module.SOURCE, span=span.id, code="skipped", detail=NO_CALLABLE)
        return None, refused, None
    opts = run.options
    asked = clauses_module.clauses_messages(run.brief, span, previous=previous)
    result = run.instruments.clauses(run.brief, span, num_predict=_allowance(asked), timeout=opts.model_timeout, previous=previous)
    stands = SpanReading(span.id, None, (), (), None, rung="clauses", code_reading=refused, clauses=result)
    run.readings[span.id] = stands
    _took(run, "clauses", {"span": span.id, "num_predict": _allowance(asked), "timeout": opts.model_timeout, "previous": previous,
                           "messages": _messages(result.reply), "temperature": _temperature(result.reply)},
          {"result": result, "reply": _reply_record(result.reply)})
    _log(run, "reply", source=result.source, span=span.id, code=result.code, clauses=[(c.source, c.text) for c in result.clauses])
    if result.source == "writer" or result.code == "abstained":
        return stands, refused, result
    if result.code != "proposed":
        return None, refused, result
    read = clauses_module.read_clauses(result, run.brief, span, run.instruments.lexicon)
    run.readings[span.id] = dataclasses.replace(stands, code_reading=read)
    _took(run, "gse_code", {"span": span.id, "number_from": 1, "clauses": result.clauses}, {"result": read})
    _code_log(run, gse_code.SOURCE, span, read)
    return (None, read, result) if read.code == "refused" else (run.readings[span.id], refused, result)


def _rung_formula(run: Run, span: Span, previous: tuple[str, ...], refused: gse_code.Reading | None, clauses_result: Any) -> None:
    """The existing sequence, unchanged (rung formula): the 4B proposes, the checker checks, GSE reads, the per-span reviewer reviews each
    admitted entry. A span none of whose entries the reviewer confirmed, and the last of which it dissented from, is read again."""
    opts = run.options
    messages = reader.reader_messages(run.brief, span, previous=previous)
    proposed = run.instruments.propose(run.brief, span, num_predict=_allowance(messages), timeout=opts.model_timeout,
                                       previous=previous)
    checked = tuple(checker.check(entry, run.brief, number) for number, entry in enumerate(proposed.entries, start=1))
    run.readings[span.id] = SpanReading(span.id, proposed, checked, (), None, rung="formula", code_reading=refused, clauses=clauses_result)
    _took(run, "reader", {"span": span.id, "num_predict": _allowance(messages), "timeout": opts.model_timeout,
                          "previous": previous, "messages": _messages(proposed.reply),
                          "temperature": _temperature(proposed.reply)},
          {"result": proposed, "checked": checked, "reply": _reply_record(proposed.reply)})
    gse = run.instruments.read_gse(span.text, timeout=opts.model_timeout)
    run.readings[span.id] = dataclasses.replace(run.readings[span.id], gse=gse)
    _took(run, "gse", {"text": span.text, "timeout": opts.model_timeout}, {"result": gse})
    held: list[Any] = []
    for c in checked:
        if c.code == "admitted":
            held.append(_review_one(run, span, c, gse, tuple(held)))
    reviews = tuple(held)
    abstained = (proposed.source, proposed.code) == ("reader", "abstained")
    abstention = _review_abstention(run, span) if abstained else None
    if _dissented(reviews) or (abstention is not None and (abstention.source, abstention.code) == ("reviewer", "dissent")):
        _mark_reread(run, span.id)
    _log(run, "reply", source="reader", span=span.id, code=proposed.code, entries=proposed.entries,
         checked=[(c.code, c.detail) for c in checked], reviews=[(r.source, r.code, r.reason) for r in reviews],
         abstention=None if abstention is None else (abstention.source, abstention.code, abstention.reason),
         gse=(gse.code, gse.detail))


def _dissented(reviews: tuple) -> bool:
    """No entry was confirmed by the per-span reviewer and the last review is a dissent: the span is read again."""
    confirmed = any(r.source == "reviewer" and r.code == "confirmed" for r in reviews)
    return bool(reviews) and not confirmed and (reviews[-1].source, reviews[-1].code) == ("reviewer", "dissent")


def _review_abstention(run: Run, span: Span) -> Any:
    """A rung's abstention is the proposal "this sentence states no requirement on the code"; a fresh reviewer call checks it
    (Rohan, 2026-12-05: "anything that the small agent does should be checked"; the lead's decision). Its verdict joins the span's
    reading the moment it is returned."""
    opts = run.options
    asked = review.abstention_messages(run.brief, span)
    verdict = run.instruments.review_abstention(run.brief, span, timeout=opts.model_timeout, num_predict=_allowance(asked))
    run.readings[span.id] = dataclasses.replace(run.readings[span.id], abstention=verdict)
    _took(run, "reviewer", {"span": span.id, "obligation": None, "proposal": "this sentence states no requirement on the code",
                            "num_predict": _allowance(asked), "timeout": opts.model_timeout,
                            "messages": _messages(verdict.reply), "temperature": _temperature(verdict.reply)},
          {"result": verdict, "reply": _reply_record(verdict.reply)})
    _log(run, "reply", source="reviewer", span=span.id, code=verdict.code, abstention=True, reason=verdict.reason)
    return verdict


def _review_one(run: Run, span: Span, c: Any, gse: Any, held: tuple) -> Any:
    """One reviewer call on an admitted entry; its verdict joins the span's reading the moment it is returned."""
    opts = run.options
    asked = review.review_messages(run.brief, span, c.obligation, gse)
    verdict = run.instruments.review(run.brief, span, c.obligation, timeout=opts.model_timeout, gse=gse,
                                     num_predict=_allowance(asked))
    run.readings[span.id] = dataclasses.replace(run.readings[span.id], reviews=held + (verdict,))
    _took(run, "reviewer", {"span": span.id, "obligation": c.obligation, "num_predict": _allowance(asked),
                            "timeout": opts.model_timeout, "messages": _messages(verdict.reply),
                            "temperature": _temperature(verdict.reply)},
          {"result": verdict, "reply": _reply_record(verdict.reply)})
    return verdict


_ABSTENTION_FACT = "an independent check found that this sentence does state a requirement"


def _previous_lines(reading: SpanReading | None, confirmations: Any = (), brief: Brief | None = None) -> tuple[str, ...]:
    """The last reading's refusals and dissents, one line each, for the re-read (lead's decision on Rohan's ruling of
    2026-12-05). A checker refusal is shown in full; a reviewer's dissent only as a fact, never with its reason. A confirmer's
    dissent is shown as its fact alone (confirm_acts.FACT), the reason never; an example check's refusal is shown in full, being
    deterministic: the reading, the example's lines and the example."""
    if reading is None:
        return ()
    lines: list[str] = []
    if reading.reader is not None:
        lines.extend(_formula_lines(reading))
    elif reading.abstention is not None and (reading.abstention.source, reading.abstention.code) == ("reviewer", "dissent"):
        lines.append(_ABSTENTION_FACT)
    lines.extend(_verdict_lines(reading, confirmations, brief))
    return tuple(lines)


def _formula_lines(reading: SpanReading) -> list[str]:
    assert reading.reader is not None
    refused = [
        f"{_one_line(entry.body)} — refused: {checked.code}: {checked.detail}"
        for entry, checked in zip(reading.reader.entries, reading.checked) if checked.code != "admitted"
    ]
    admitted = [checked for checked in reading.checked if checked.code == "admitted"]
    abstention_dissent = ([_ABSTENTION_FACT] if reading.abstention is not None
               and (reading.abstention.source, reading.abstention.code) == ("reviewer", "dissent") else [])
    dissented = [
        f"{_proposal_text(checked.obligation)} — an independent check found that this does not say "
        "what the sentence says"
        for checked, verdict in zip(admitted, reading.reviews)
        if (verdict.source, verdict.code) == ("reviewer", "dissent")
    ]
    return refused + dissented + abstention_dissent


def _verdict_lines(reading: SpanReading, confirmations: Any, brief: Brief | None) -> list[str]:
    """What the last verdict that sent this span down adds to its next call (only for a span marked reread)."""
    named = [c for c in confirmations if reading.span_id in c.spans] if reading.reread else []
    if not named:
        return []
    last = named[-1]
    if last.result.source == "confirmer":
        return [confirm_acts.FACT]
    return _example_lines(reading, last, brief)


def _example_lines(reading: SpanReading, last: Confirmation, brief: Brief | None) -> list[str]:
    """One line per reading of this span that decided the contradicted example: the reading, the refusal in full, the example."""
    findings = last.result.reply if isinstance(last.result.reply, tuple) else ()
    deciding = {oid for finding in findings for oid in finding.deciding}
    held = _reading_obligations(reading)
    found = []
    for ob in held:
        if ob.id in deciding:
            example = "; ".join(_example_text(brief, f.example_id) for f in findings if ob.id in f.deciding)
            found.append(f"{_proposal_text(ob)} — refused: contradicts_example: {last.result.reason}: {example}")
    return found


def _example_text(brief: Brief | None, example_id: str) -> str:
    block = next((b for b in brief.examples if b.id == example_id.split(".")[0]), None) if brief is not None else None
    return _one_line(brief.text[block.start:block.end]) if block is not None and brief is not None else example_id


def _reading_obligations(reading: SpanReading) -> list:
    """The obligations a reading proposed, whichever rung it was read at."""
    return [ob for ob, _passed in _span_obligations(reading)]


def _one_line(text: str) -> str:
    return "; ".join(part.strip() for part in text.splitlines() if part.strip())


def _proposal_text(obligation: object) -> str:
    assert isinstance(obligation, (Obligation, HistoryObligation)), "an admitted entry carries an obligation"
    return _one_line(review.render_proposal(obligation))


# The confirmation (2C unit 21): the example check, then the unit's confirmer.

def _confirm(run: Run, unit: str) -> None:
    current = assemble(run)
    held = state.unit_obligations(current, unit)
    restated = _restate(run, unit, held)
    examples = tuple(ob for item in run.examples for ob in item.obligations)
    findings = example_check.check(held, examples, _as_confirmed(run, unit), run.options.ceiling.value)
    noted = tuple(f for f in findings if f.code != "consistent")
    for finding in (f for f in noted if f.code in ("not_decidable", "defeats_default")):  # named, and they do not block: State holds them for the report
        run.confirmations.append(Confirmation(unit, restated.digest, _verdict_of(finding.code, (finding,)), ()))
    if noted:
        _log(run, "reply", source=example_check.SOURCE, unit=unit, findings=[(f.example_id, f.code, f.deciding, f.detail) for f in noted])
    contradicted = tuple(f for f in findings if f.code == "contradicts_example")
    undecided = tuple(f for f in findings if f.code in ("bounded", "unsupported_query"))
    if contradicted:
        _contradicted(run, unit, restated, held, contradicted)
    elif undecided:
        _undecided(run, unit, restated, undecided)
    else:
        _confirmer(run, unit, restated, held)


def _verdict_of(code: str, findings: tuple) -> confirm_module.ConfirmResult:
    """A finding of the example check, in the shape of a verdict, so that State holds it (BUILD_SPEC, unit 20's reading)."""
    return confirm_module.ConfirmResult(example_check.SOURCE, code, "; ".join(f.detail for f in findings), None, None, findings)


def _contradicted(run: Run, unit: str, restated: Any, held: tuple, findings: tuple) -> None:
    """A reading that contradicts an example: the spans of the obligations that decide it are read again, one rung down; the
    confirmer is not called on this pass."""
    deciding = {oid for finding in findings for oid in finding.deciding}
    spans = _spans_of_obligations(run, tuple(ob for ob in held if ob.id in deciding))
    for span_id in spans:
        _mark_reread(run, span_id)
    _took_verdict(run, unit, restated, _verdict_of("contradicts_example", findings), spans)


def _undecided(run: Run, unit: str, restated: Any, findings: tuple) -> None:
    """bounded or unsupported_query: not a pass. The confirmer is not called, the readings stay proposed, no span is read again (the
    same readings would come back), the residual is named, and the unit stays due; the pass counts against the reading budget."""
    _took_verdict(run, unit, restated, _verdict_of(findings[0].code, findings), ())


def _spans_of_obligations(run: Run, obligations: tuple) -> tuple[str, ...]:
    held = {ob.provenance.span for ob in obligations}
    return tuple(span.id for span in run.brief.spans if (span.start, span.end) in held)


def _confirmer(run: Run, unit: str, restated: Any, held: tuple) -> None:
    opts = run.options
    asked = confirm_module.confirm_messages(run.brief, unit, restated)
    result = run.instruments.confirm(run.brief, unit, restated, num_predict=_allowance(asked), timeout=opts.model_timeout)
    spans: tuple[str, ...] = ()
    acts = None
    if result.code in confirm_module.CLASSES:
        acts = confirm_acts.acts(result, run.brief, held)
        spans = acts.spans
        for span_id in spans:
            _mark_reread(run, span_id)
    _took_verdict(run, unit, restated, result, spans, acts, call=(asked, result))


def _took_verdict(run: Run, unit: str, restated: Any, result: confirm_module.ConfirmResult, spans: tuple[str, ...], acts: Any = None,
                  call: tuple | None = None) -> None:
    """The verdict joins the run's facts, is written to the record as a `confirmation` entry (the unit, its digest, the code, the reason,
    the quotes, `broad`, the acts), and, for a model call, to the episode."""
    run.confirmations.append(Confirmation(unit, restated.digest, result, spans))
    if result.source == "confirmer" and result.code == "confirmed":
        _promote(run, unit)
    dissent, attested = result.dissent, result.attested
    _log(run, "confirmation", unit=unit, digest=restated.digest, source=result.source, code=result.code, reason=result.reason,
         brief_quote=None if dissent is None else dissent.brief_quote,
         restatement_quote=None if dissent is None else dissent.restatement_quote,
         broad=[] if attested is None else list(attested.broad), spans=list(spans), acts=acts)
    if call is not None:
        asked, reply = call
        opts = run.options
        _took(run, "confirmer", {"unit": unit, "digest": restated.digest, "num_predict": _allowance(asked), "timeout": opts.model_timeout,
                                 "messages": _messages(reply.reply), "temperature": _temperature(reply.reply)},
              {"result": reply, "reply": _reply_record(reply.reply)})
    else:
        _took(run, "example_check", {"unit": unit, "digest": restated.digest}, {"result": result})


def _with_proposals(run: Run, span: Span) -> Brief:
    """The brief a span is read in: the known abstract values and every value the other spans propose, alongside any known one of the class (an annotated class may still gain a role from a sentence; the
    spans of a unit are confirmed together, so a method's sentence reads the roles its class's holding sentence proposes; the lead's
    decision, 2026-12-08). The run's own brief keeps only the known ones."""
    held = {value.id for value in run.brief.abstract}
    proposed = tuple(value for other, reading in run.readings.items() if other != span.id and reading.code_reading is not None
                     for value in reading.code_reading.values if value.id not in held)
    return dataclasses.replace(run.brief, abstract=run.brief.abstract + proposed) if proposed else run.brief


def _as_confirmed(run: Run, unit: str) -> Brief:
    """The brief the example check reads a unit in: the abstract values its restatement holds taken as known, since its confirmation confirms
    them together with its sentences (the check decides the readings as the unit would stand once confirmed)."""
    held = {".".join(value.unit) for value in run.brief.abstract}
    taken = tuple(dataclasses.replace(value, status="known") for value in values_of_unit(run.brief, run.readings.values(), unit)
                  if ".".join(value.unit) not in held and value.status == "proposed")
    return dataclasses.replace(run.brief, abstract=run.brief.abstract + taken) if taken else run.brief


def _promote(run: Run, unit: str) -> None:
    """The unit's confirmation makes the abstract values its restatement held known (Phase 2M, unit 16): the declarations' own are already
    known; a proposed one becomes `known` in Brief.abstract, once for its class. The restatement's digest is the same either way."""
    held = {".".join(v.unit): v for v in run.brief.abstract}
    for value in values_of_unit(run.brief, run.readings.values(), unit):
        if value.status == "proposed" and ".".join(value.unit) not in held:
            run.brief = dataclasses.replace(run.brief, abstract=run.brief.abstract + (dataclasses.replace(value, status="known"),))


# ask.

def _ask(run: Run, current: State, move: next_move.Move) -> Finish | None:
    if move.question is not None and ("partition", "collision") in move.warrant:
        return _ask_repair(run, current, move.question)
    if current.residuals and any(src == codes.DETECTIVE_PASSTHROUGH for src, _ in move.warrant):
        return _ask_residual(run, current)
    if move.question is None:
        text = "\n".join(move.residuals)
        print(text, file=run.stdout, flush=True)
        return Finish(HANDED_BACK, "; ".join(move.residuals) or "an ask with nothing to ask", current)
    text = questions.render(move.question)
    digest = record.digest(text)
    if digest in run.asked:
        return Finish(HANDED_BACK, f"a question already answered in this run is open again, with the same words: {text}", current)
    _log(run, "question", text=text, kappa=move.question.kappa, rival_ids=move.question.rival_ids,
         letters=move.question.letters)
    letter = _letter(run, text, move.question)
    if letter is None:
        _took_person(run, text, move.question, None)
        return Finish(HANDED_BACK, "no answer", current)
    run.asked.add(digest)
    _take_answers(run, current, move.question, letter)
    _took_person(run, text, move.question, letter)
    return None


def _took_person(run: Run, text: str, question: questions.Question, letter: str | None) -> None:
    """The person's answer (or the operator's, as the run's authority says), once it is in the run's facts, with every raw line
    typed for it, the invalid ones too."""
    _took(run, "person", {"question": text, "letters": [FIRST_LETTER] + [name for name, _ in question.letters],
                          "authority": run.options.authority, "typed": tuple(run.typed)}, {"letter": letter})


def _ask_residual(run: Run, current: State) -> Finish | None:
    """A negative residual is asked its triage question, the first one's; a positive one its residual question (unit 8)."""
    negatives = [residual for residual in current.residuals if residual.sign == "negative"]
    residual = negatives[0] if negatives else current.residuals[0]
    question = questions.triage_question(residual, run.brief) if negatives else questions.residual_question(residual, run.brief)
    text = questions.render(question)
    digest = record.digest(text)
    if digest in run.asked:
        return Finish(HANDED_BACK, f"a question already answered in this run is open again, with the same words: {text}", current)
    _log(run, "question", text=text, kappa=1, rival_ids=[], letters=question.letters)
    letter = _letter(run, text, question)
    if letter is None:
        _took_person(run, text, question, None)
        return Finish(HANDED_BACK, "no answer", current)
    run.asked.add(digest)
    done = _take_residual_answer(run, current, residual, letter, text)
    _took_person(run, text, question, letter)
    return done


def _ask_repair(run: Run, current: State, question: questions.Question) -> Finish | None:
    """A collision's repair question: A keeps the brief as written and hands back; a letter takes that rival (unit 8)."""
    repair = next((r for r in current.repairs if _repair_rival_ids(r) == tuple(question.rival_ids)), None)
    if repair is None:
        return Finish(HANDED_BACK, "the repair question names no repair of this state", current)
    text = questions.render(question)
    digest = record.digest(text)
    if digest in run.asked:
        return Finish(HANDED_BACK, f"a question already answered in this run is open again, with the same words: {text}", current)
    _log(run, "question", text=text, kappa=question.kappa, rival_ids=question.rival_ids, letters=question.letters)
    letter = _letter(run, text, question)
    if letter is None:
        _took_person(run, text, question, None)
        return Finish(HANDED_BACK, "no answer", current)
    run.asked.add(digest)
    done = _take_repair_answer(run, current, repair, question, letter, text)
    _took_person(run, text, question, letter)
    return done


def _repair_rival_ids(repair: op_repair.Repair) -> tuple[str, ...]:
    """The rival ids a repair question carries, in its letter order (questions.repair_question)."""
    return tuple(generated.rival.id for generated in repair.rivals if generated.rival is not None)


def _take_repair_answer(run: Run, current: State, repair: op_repair.Repair, question: questions.Question, letter: str,
                        text: str) -> Finish | None:
    choice = "target" if letter == FIRST_LETTER else "chosen"
    run.answer_log.append((text.splitlines()[0], tuple(question.rival_ids), letter, choice, run.options.authority))
    _log(run, "answer", authority=run.options.authority, rival_ids=list(question.rival_ids), choice=choice, letter=letter)
    if letter == FIRST_LETTER:
        return Finish(HANDED_BACK, f"the person kept the brief as written, which allows no outcome for: {question.calls}", current)
    _settle_repair(run, current, repair, letter)
    return None


def _settle_repair(run: Run, current: State, repair: op_repair.Repair, letter: str) -> None:
    """The chosen edit becomes a known obligation with the run's authority: a yield replaces its premise (the span kept); the
    exclusion "R never occurs" is added with no span, id p<n>.1."""
    generated = repair.rivals[ord(letter) - ord("B")]
    rival = generated.rival
    assert rival is not None and isinstance(rival.rival, Obligation), "a repair rival carries its obligation"
    authority = run.options.authority
    if generated.operator == op_repair.EXCLUDE:
        condition = dataclasses.replace(rival.rival, id=f"p{len(run.added) + 1}.1", status="known",
                                        provenance=Provenance(authority, None))
        run.added.append(condition)
        run.answer_conditions.add(condition.id)
        return
    original = next(ob for ob in current.obligations if ob.id == rival.obligation_id)
    _replace(run, rival.obligation_id, dataclasses.replace(
        rival.rival, id=rival.obligation_id, status="known", provenance=Provenance(authority, original.provenance.span)))


def _take_residual_answer(run: Run, current: State, residual: Residual, letter: str, text: str) -> Finish | None:
    chosen = residual.original if letter == FIRST_LETTER else residual.mutant
    run.answer_log.append((text.splitlines()[0], (f"residual:{'.'.join(residual.function)}",), letter, chosen, run.options.authority))
    _log(run, "answer", authority=run.options.authority, rival_ids=[f"residual:{'.'.join(residual.function)}"], choice=chosen,
         letter=letter)
    if residual.sign == "negative" and letter != FIRST_LETTER:
        _resolve(run, residual, "acknowledged_free")  # B: acknowledged free, no obligation, never a pin of the mutant's value
        return None
    try:
        value = ast.literal_eval(chosen)
        values.sort_of(value)
    except (ValueError, SyntaxError, TypeError):
        if letter == FIRST_LETTER:
            _resolve(run, residual, "resolved_by_person")  # the candidate's behaviour stays as it is, named a residual
            return None
        return Finish(HANDED_BACK, f"the chosen outcome {chosen} does not round-trip as a literal", current)
    run.added.append(_chosen_obligation(run, residual, value, len(run.added) + 1))
    run.answered.append((run.added[-1].id, residual.probe))
    run.residuals.remove(residual)
    return None


def _resolve(run: Run, residual: Residual, fate_name: str) -> None:
    """The survivor is resolved by the person: resolved_by_person when the candidate's outcome cannot be written as an obligation
    (the lead's decision, 2026-12-05), acknowledged_free when B of a triage question is chosen (unit 8). The residual leaves the
    questions, and the report names the fate."""
    fate = detective_adapter.Fate(residual.function, "", "", residual.probe.assignment, fate_name, None)
    run.resolved.append(residual)
    run.resolved_fates.append(fate)
    run.residuals.remove(residual)
    _mark_resolved(run)


def _mark_resolved(run: Run) -> None:
    """Each resolved survivor replaces any survivor of the same callable and witness, so a later standing keeps it, with the
    fate it was resolved with."""
    for fate in run.resolved_fates:
        same = [s for s in run.survivors if s.function == fate.function and s.witness == fate.witness]
        mutant = same[0] if same else fate
        run.survivors[:] = [s for s in run.survivors if s not in same] + [dataclasses.replace(mutant, fate=fate.fate)]


def _chosen_obligation(run: Run, residual, value: Any, number: int) -> Obligation:
    roles = roles_for(run.brief.declarations, residual.function)
    returned = next(name for name in roles if name not in dict(residual.probe.assignment))
    applies = [terms.Op("eq", (terms.Role(name, roles[name]), terms.Lit(given))) for name, given in residual.probe.assignment]
    when = applies[0] if len(applies) == 1 else terms.Op("and", tuple(applies))
    declared = next(c for c in run.brief.declarations.callables if c.path == residual.function)
    body = terms.Op("eq", (terms.Role(returned, roles[returned]), terms.Lit(value)))
    return Obligation(f"q{number}.1", "required", body, Scope(Unit(declared.kind, residual.function)), "known",
                      Provenance(run.options.authority, None), when)


def _letter(run: Run, text: str, question: questions.Question) -> str | None:
    valid = (FIRST_LETTER,) + tuple(letter for letter, _ in question.letters)
    run.typed = []
    while True:
        print(text, file=run.stdout, flush=True)
        line = run.stdin.readline()
        if line == "":
            return None
        run.typed.append(line)
        letter = line.strip().upper()
        if letter in valid:
            return letter
        print(f"{letter!r} is not one of {', '.join(valid)}", file=run.stdout, flush=True)


def _take_answers(run: Run, current: State, question: questions.Question, letter: str) -> None:
    given = questions.answers_for(question, letter, run.options.authority)
    for answer in given:
        _log(run, "answer", authority=answer.authority, rival_ids=[answer.rival_id], choice=answer.choice, letter=letter)
    run.answers.extend(given)
    run.answer_log.append((questions.render(question).splitlines()[0], tuple(question.rival_ids), letter,
                           "target" if letter == FIRST_LETTER else "chosen", run.options.authority))
    _settle_reading(run, current, question, letter)
    targets = dict.fromkeys(e.obligation_id for e in current.generated
                            if e.code == "generated" and e.rival is not None and e.rival.id in question.rival_ids)
    run.answered.extend((target_id, question.probe) for target_id in targets)


def _settle_reading(run: Run, current: State, question: questions.Question, letter: str) -> None:
    """The answer settles the reading: the chosen reading's obligation is required, known, with the run's authority."""
    by_rival = {e.rival.id: e for e in current.generated if e.code == "generated" and e.rival is not None}
    by_id = {ob.id: ob for ob in current.obligations}
    chosen: dict[str, Any] = {}
    for rival_id in () if letter == FIRST_LETTER else dict(question.letters)[letter]:
        if rival_id in by_rival:
            chosen.setdefault(by_rival[rival_id].obligation_id, by_rival[rival_id].rival.rival)  # type: ignore[union-attr]
    for target_id in dict.fromkeys(by_rival[r].obligation_id for r in question.rival_ids if r in by_rival):
        target = by_id[target_id]
        reading = chosen.get(target_id, target)
        if letter == FIRST_LETTER and target.sign != "open":
            continue
        _replace(run, target_id, dataclasses.replace(reading, id=target_id, sign="required", status="known",
                                                     provenance=Provenance(run.options.authority, target.provenance.span)))


def _replace(run: Run, obligation_id: str, replacement: Any) -> None:
    """A teacher's answer replaces a reading with its own (known, the answer's authority). The unit's restatement no longer holds
    that reading, so its digest changes; the unit's other readings were confirmed and the answer does not unconfirm them, so each
    confirmation of the unit at the old digest is carried to the new one, in the record (the worker's reading, not yet ruled on; it is what keeps
    an answer from sending the unit back to its confirmer)."""
    before = _unit_digests(run)
    run.replaced[obligation_id] = replacement
    after = _unit_digests(run)
    for unit, old in before.items():
        new = after.get(unit)
        if new is None or new == old:
            continue
        for held in [c for c in run.confirmations if c.unit == unit and c.digest == old and c.result.code == "confirmed"]:
            run.confirmations.append(Confirmation(unit, new, held.result, ()))
            _log(run, "confirmation", unit=unit, digest=new, source="answer", code="carried",
                 reason=f"the answer replaced the reading {obligation_id}; the confirmation at {old} stands for the rest of the unit",
                 brief_quote=None, restatement_quote=None, broad=[], spans=[], acts=None)


def _unit_digests(run: Run) -> dict[str, str]:
    """Each unit's digest now: its prose obligations, replaced ones as they stand, in obligation order."""
    prose = tuple(ob for ob, _passed in _prose(run))
    return {unit: _restate(run, unit, tuple(ob for ob in prose if restatement.unit_key(ob) == unit)).digest
            for unit in dict.fromkeys(restatement.unit_key(ob) for ob in prose)}


# The writer: construct, reconstruct, repair, repair_prerequisite and a form move whose mechanism is a request.

def _write(run: Run, current: State, move: next_move.Move) -> Finish | None:
    _begin_attempt(run, move)
    enforcement = render_enforcement.enforce(move, run.options.module, run.brief)
    request = render_request.request(move, run.options.module, run.brief)
    request_digest, state_digest = record.digest(request), _state_digest(run, current)
    if record.is_repeated(run.record, request_digest, state_digest):
        _log(run, "request", request_digest=request_digest, state_digest=state_digest, repeated=True, kind=move.kind)
        if run.episode is not None:
            episodes.note_unsent(run.episode, request, request_digest, state_digest, move.kind)
        run.repeated = True
        _count(run, move, False)
        return None
    _hold_exclusions(run, move)
    _log(run, "request", request_digest=request_digest, state_digest=state_digest, request=request, kind=move.kind,
         enforcement=_enforcement_payload(enforcement))
    run.request, run.enforcement = request, enforcement
    return _send(run, move, enforcement, request)


def _slots_allowance(move: next_move.Move, module: str, brief: Brief) -> int:
    """The writer's reply allowance: the text of the opened slots (the kept def when there is one, else the header) and their
    checks only, never the context or the exclusions."""
    kept = dict(move.current)
    shown = "\n".join(kept.get(slot.path, slot.header) for slot in move.slots)
    checks = "\n".join(source for _id, source in render_enforcement.histories_as_python(move, module, brief))
    return budget.reply_allowance(shown + "\n" + checks)


def _begin_attempt(run: Run, move: next_move.Move) -> None:
    run.attempt = move
    if move.kind != next_move.RECONSTRUCT or not run.pending:
        run.kept.clear()
        run.imports.clear()
        run.pending = {slot.path: slot for slot in move.slots}


def _state_digest(run: Run, current: State) -> str:
    ids = sorted(ob.id for ob in state.confirmed(current))
    return record.digest(json.dumps([run.incumbent.digest if run.incumbent else "", ids, len(run.answers)]))


def _enforcement_payload(enforcement: Enforcement) -> dict:
    return {"slots": [_dotted(s.path) for s in enforcement.slots], "excluded": sorted(enforcement.excluded),
            "tests": [t.id for t in enforcement.tests], "step": enforcement.step, "refusals": enforcement.refusals,
            "pytest_source": enforcement.pytest_source}


def _hold_exclusions(run: Run, move: next_move.Move) -> None:
    held = {key for key, _text in run.excluded}
    for text in move.exclusions:
        key = render_enforcement.realization(text)
        if key not in held:
            run.excluded.append((key, text))
            held.add(key)


def _send(run: Run, move: next_move.Move, enforcement: Enforcement, request: str) -> Finish | None:
    reply = run.instruments.write(request, enforcement.slots, num_predict=_slots_allowance(move, run.options.module, run.brief),
                                  timeout=run.options.model_timeout)
    return _take_reply(run, move, enforcement, reply)


def _took_writer(run: Run, move: next_move.Move, enforcement: Enforcement, reply: Any) -> None:
    _took(run, "writer", {"request": run.request, "slots": [_dotted(slot.path) for slot in enforcement.slots],
                          "num_predict": _slots_allowance(move, run.options.module, run.brief),
                          "timeout": run.options.model_timeout, "messages": _messages(reply.reply),
                          "temperature": _temperature(reply.reply),
                          "enforcement": enforcement}, {"result": reply, "reply": _reply_record(reply.reply)})


def _took_compile(run: Run, enforcement: Enforcement, reply: Any, compiled: tuple[Compiled, ...],
                  judged: python_compiler.Judged) -> None:
    _took(run, "compiler", {"defs": reply.defs, "slots": [_dotted(slot.path) for slot in enforcement.slots],
                            "excluded": sorted(enforcement.excluded), "duplicates": reply.duplicates, "outside": reply.outside},
          {"compiled": compiled, "judged": judged})


def _take_reply(run: Run, move: next_move.Move, enforcement: Enforcement, reply) -> Finish | None:
    run.writer_reply = reply
    _log(run, "reply", source="writer", code=reply.code, text=reply.text, defs=[path for path, _text in reply.defs],
         missing=reply.missing)
    if reply.code != "replied":
        run.candidate = None
        if reply.code == "reply_incomplete" and len(enforcement.slots) == 1:
            _count(run, move, False)  # narrowing is the remedy; with one slot left there is nothing to narrow
        _took_writer(run, move, enforcement, reply)
        return None
    _took_writer(run, move, enforcement, reply)
    compiled, judged = _compile(run, reply, enforcement)
    fresh = any(c.code == "admitted" and c.path not in run.kept for c in compiled)
    run.kept.update({c.path: c.source for c in compiled if c.code == "admitted" and c.source is not None})
    run.pending = {path: slot for path, slot in run.pending.items() if path not in run.kept}
    if run.pending or any(c.code != "admitted" for c in compiled):
        _refused(run, move, enforcement, compiled, fresh)
        _took_compile(run, enforcement, reply, compiled, judged)
        return None
    source = _module_source(run, run.kept)
    run.kept.clear()
    run.imports.clear()
    _took_compile(run, enforcement, reply, compiled, judged)
    return _observe_and_settle(run, move, enforcement, source, compiled)


def _compile(run: Run, reply, enforcement: Enforcement) -> tuple[tuple[Compiled, ...], python_compiler.Judged]:
    """Each slot's def compiled, and what the reply held outside the slot defs judged: a standard library import is kept (held for the
    module's top), anything else is refused where a def uses it and dropped, and recorded, where none does (Rohan, 2026-12-05:
    "anything that the small agent does should be checked"; the lead's decision)."""
    found, judged = python_compiler.compile_slots(dict(reply.defs), enforcement.slots, enforcement.excluded, reply.duplicates,
                                                  reply.outside)
    for c in found:
        _log(run, "compile", path=_dotted(c.path), code=c.code, detail=c.detail)
    run.imports.extend(text for text in judged.imports if text not in run.imports)
    if judged.imports or judged.dropped:
        _log(run, "outside", imports=list(judged.imports), dropped=[list(item) for item in judged.dropped])
    return found, judged


def _refused(run: Run, move: next_move.Move, enforcement: Enforcement, compiled: tuple[Compiled, ...], fresh: bool) -> None:
    """Some slot was refused or is still to be written: the candidate holds what was admitted, the refusals, and each slot
    still unwritten as refused (an empty reply for it)."""
    asked = {c.path for c in compiled}
    unwritten = tuple(python_compiler.compile_reply("", slot, enforcement.excluded)
                      for path, slot in run.pending.items() if path not in asked)
    held = compiled + unwritten
    source = _module_source(run, run.kept)
    refusal = next(c.code for c in held if c.code != "admitted")
    run.candidate = Candidate(source, _digest_of(source), held, Attempt(refusal, ()), (), (), (), ())
    run.transition = None
    _count(run, move, fresh)  # a slot admitted that was not before is a step up for that slot (the lead's ruling)


def _module_source(run: Run, defs: dict[Path, str]) -> str:
    base = run.incumbent.source if run.incumbent is not None else run.declarations_source
    if not defs:
        return base
    return graft.add_imports(graft.graft(base, _defs_module(defs), run.options.module, tuple(defs)), tuple(run.imports))


def _defs_module(defs: dict[Path, str]) -> str:
    """The admitted defs as one module: a method inside a class block of its class."""
    parts: list[str] = []
    classes: dict[str, list[str]] = {}
    for path, text in defs.items():
        if len(path) == 2:
            parts.append(text)
        else:
            classes.setdefault(path[1], []).append(_indented(text))
    parts.extend(f"class {name}:\n" + "\n".join(texts) for name, texts in classes.items())
    return "\n\n".join(parts) + "\n"


def _indented(text: str) -> str:
    return "\n".join(f"    {line}" if line else line for line in text.splitlines())


# Observe a candidate, compare it, and accept or keep it.

def _observe_and_settle(run: Run, move: next_move.Move, enforcement: Enforcement, source: str,
                        compiled: tuple[Compiled, ...]) -> None:
    observations = tuple(run.instruments.observe(source, run.options.module, enforcement.tests, run.brief,
                                                 timeout=run.options.test_timeout))
    _log_observations(run, observations)
    candidate = Candidate(source, _digest_of(source), compiled, _attempt("admitted", observations), observations, (), (), ())
    _settle(run, candidate, ("observer", {"source": source, "module": run.options.module, "tests": enforcement.tests,
                                          "timeout": run.options.test_timeout}, {"observations": observations}))


def _settle(run: Run, candidate: Candidate, called: Called | None = None) -> None:
    """Take the observed candidate into the run: adopted as the incumbent, or kept as the rejected candidate. called is the
    observer call that produced its observations, written once they are in the facts."""
    move = run.attempt
    assert move is not None
    if any(o.code == observer.UNAVAILABLE for o in candidate.observations):
        run.candidate, run.transition = candidate, None
        _took_called(run, called)
        return
    prior = run.incumbent.attempt if run.incumbent is not None else None
    previous = run.candidate.attempt if run.candidate is not None else None
    changed = transition.compare(prior, candidate.attempt, step_base=previous)
    accepted = next_move.accepts(changed, move.kind)
    if run.episode is not None:
        episodes.note_transition(run.episode, changed, accepted)
    if accepted:
        _adopt(run, candidate, changed, called)
    else:
        run.candidate, run.transition = candidate, changed
        _took_called(run, called)
    if move.kind != next_move.ISOLATE:
        _count(run, move, _progressed(run, move, changed, accepted))


def _progressed(run: Run, move: next_move.Move, changed: Transition, accepted: bool) -> bool:
    if move.kind == next_move.FORM_MOVE:
        return accepted and not _still_constructive(run.incumbent, move)
    return changed.step == "rung_up" or any(code == "gained" for _id, code in changed.changes)


def _still_constructive(incumbent: Candidate | None, move: next_move.Move) -> bool:
    chosen = move.form_move
    if incumbent is None or chosen is None:
        return False
    return any((m.region, m.family) == (chosen.region, chosen.family) for m in incumbent.moves)


def _count(run: Run, move: next_move.Move, progressed: bool) -> None:
    if move.kind == next_move.FORM_MOVE:
        _set_counters(run, "form", budget.after_form(run.counters, progressed), progressed)
    else:
        _set_counters(run, "construction", budget.after_construction(run.counters, progressed), progressed)


def _adopt(run: Run, candidate: Candidate, changed: Transition, called: Called | None = None) -> None:
    """The candidate becomes the incumbent, with Detective's standing, the banks' votes, the verdicts and the form moves. Each
    result joins the incumbent as it returns, so each call's entry shows the State its result made: the observations first (called
    is the observer call that made them), then the votes with the verdicts, the lint finding with the moves, the standing, the
    survivors, each bound's measurement, and admission."""
    previous = run.incumbent.source if run.incumbent else None
    behaviour_preserved = not any(code == "lost" for _id, code in changed.changes) and not any(
        o.code == observer.CONTRADICTED for o in candidate.observations)
    run.incumbent, run.candidate, run.transition = candidate, None, None
    run.kept.clear()
    run.imports.clear()
    run.pending = {}
    _took_called(run, called)
    _vote(run, previous, candidate, behaviour_preserved)
    _find_moves(run, candidate)
    _stand(run, candidate)
    _measure_bounds(run, range(len(run.brief.declarations.bounds)))
    held = _admission(run.incumbent)
    assert held is not None
    _log(run, "admission", code=held.code, digest=held.digest, reasons=held.reasons)
    _took(run, "admission", {"digest": run.incumbent.digest}, {"admission": held})


def _vote(run: Run, previous: str | None, candidate: Candidate, behaviour_preserved: bool) -> None:
    opts = run.options
    votes = run.instruments.votes(previous, candidate.source, opts.module, behaviour_preserved=behaviour_preserved,
                                  timeout=opts.test_timeout)
    fences = tuple(form_controller.Fence(region, family, warrant) for region, family, warrant in run.brief.declarations.fences)
    verdicts = form_controller.verdicts(votes, fences)
    run.incumbent = dataclasses.replace(candidate, verdicts=verdicts)
    _took(run, "votes", {"incumbent_source": previous, "candidate_source": candidate.source, "module": opts.module,
                         "behaviour_preserved": behaviour_preserved, "timeout": opts.test_timeout, "fences": fences},
          {"votes": votes, "verdicts": verdicts})


def _find_moves(run: Run, candidate: Candidate) -> None:
    assert run.incumbent is not None
    fixable = run.instruments.lint_fixable(candidate.source, run.options.module)
    moves = form_moves.moves(run.incumbent.verdicts, fixable)
    run.incumbent = dataclasses.replace(run.incumbent, moves=moves)
    _took(run, "lint", {"source": candidate.source, "module": run.options.module}, {"fixable": fixable, "moves": moves})


def _measure_bounds(run: Run, indexes) -> None:
    """Each authored bound measured on the incumbent by the budget bank: the latest (code, detail) per bound is kept, and
    each measurement is recorded (region, code, detail)."""
    assert run.incumbent is not None
    bounds = run.brief.declarations.bounds
    run.measurements[:] = run.measurements[:len(bounds)] + [("unmeasured", "not measured yet")] * (len(bounds) - len(run.measurements))
    for index in indexes:
        bound = bounds[index]
        code, detail = run.instruments.measure(bound, run.incumbent.source, run.options.module, timeout=run.options.test_timeout)
        run.measurements[index] = (code, detail)
        _log(run, "measurement", region=_dotted(bound.region), max_growth=bound.max_growth, code=code, detail=detail)
        _took(run, "measure", {"region": _dotted(bound.region), "max_growth": bound.max_growth, "source": run.incumbent.source,
                               "module": run.options.module, "timeout": run.options.test_timeout},
              {"code": code, "detail": detail})


def _stand(run: Run, candidate: Candidate) -> None:
    opts = run.options
    assert run.incumbent is not None
    if not opts.detective or run.enforcement is None:
        return
    paths = tuple(c.path for c in run.brief.declarations.callables if c.kind in ("function", "method"))
    standings = tuple(run.instruments.standing(candidate.source, opts.module, run.enforcement.pytest_source, paths,
                                               deadline=opts.detective_deadline))
    run.incumbent = dataclasses.replace(run.incumbent, standings=standings)
    for s in standings:
        _log(run, "standing", function=_dotted(s.function), exit_code=s.exit_code, exit_meaning=s.exit_meaning,
             causes=s.causes, survivors=len(s.survivors), detail=s.detail)
    _took(run, "standing", {"source": candidate.source, "module": opts.module, "pytest_source": run.enforcement.pytest_source,
                            "functions": paths, "deadline": opts.detective_deadline}, {"standings": standings})
    held = tuple(ob for ob in _obligations(run) if ob.status in state.CONFIRMED_STATUSES)
    probes, residuals, fates = run.instruments.grounded(standings, run.brief, held)
    run.survivors[:] = fates
    _mark_resolved(run)
    for fate in fates:
        _log(run, "survivor", function=_dotted(fate.function), mutant_id=fate.mutant_id, category=fate.category,
             witness=None if fate.witness is None else {name: repr(value) for name, value in fate.witness},
             witness_text=fate.witness_text, fate=fate.fate)
    run.probes.extend(p for p in probes if p not in run.probes)
    run.residuals.extend(r for r in residuals if r not in run.residuals and r not in run.resolved)
    _took(run, "grounded", {"standings": standings, "obligations": held}, {"probes": probes, "residuals": residuals, "fates": fates})


# isolate.

def _isolate(run: Run, current: State, move: next_move.Move) -> Finish | None:
    assert run.incumbent is not None and run.candidate is not None and current.transition is not None
    run.attempt = move
    opts = run.options
    tried = run.candidate
    edited = [_dotted(path) for path in graft.changed(run.incumbent.source, tried.source, opts.module)]
    for paths, source in graft.experiments(run.incumbent.source, tried.source, opts.module):
        observations = tuple(run.instruments.observe(source, opts.module, move.tests, run.brief, timeout=opts.test_timeout))
        _log_observations(run, observations)
        changed = transition.compare(run.incumbent.attempt, _attempt("admitted", observations))
        codes_seen = {code for _id, code in changed.changes}
        won = "gained" in codes_seen and "lost" not in codes_seen
        called: Called = ("observer", {"source": source, "module": opts.module, "tests": move.tests, "timeout": opts.test_timeout,
                                       "grafted": [_dotted(path) for path in paths], "changed": edited},
                          {"observations": observations, "transition": _summary(changed), "dropped": not won,
                           "reason": None if won else _dropped_because(changed, codes_seen)})
        if won:
            run.enforcement = render_enforcement.enforce(move, opts.module, run.brief)
            _settle(run, Candidate(source, _digest_of(source), (), _attempt("admitted", observations), observations, (), (), ()),
                    called)
            return None
        _took_called(run, called)  # this experiment was judged and dropped: its result changes nothing in the run
    _exclude_changed(run, run.incumbent.source, tried.source)
    run.transition = None
    return None


def _summary(changed: Transition) -> dict:
    return episodes.summary(changed)


def _dropped_because(changed: Transition, codes_seen: set[str]) -> str:
    """Why an isolate experiment was dropped: it lost an obligation, or gained none."""
    lost = sorted(oid for oid, code in changed.changes if code == "lost")
    if "lost" in codes_seen:
        return f"it lost {', '.join(lost)}"
    return "it gained no obligation"


def _exclude_changed(run: Run, incumbent: str, candidate: str) -> None:
    held = {key for key, _text in run.excluded}
    module = run.options.module
    nodes = graft.procedures(candidate, module)
    for path in graft.changed(incumbent, candidate, module):
        text = ast.get_source_segment(candidate, nodes[path])
        key = python_compiler.realization_key(nodes[path])
        if text is not None and key not in held:
            run.excluded.append((key, text))
            held.add(key)


# form moves with a mechanism of their own.

def _form_move(run: Run, current: State, move: next_move.Move) -> Finish | None:
    assert move.form_move is not None
    mechanism = move.form_move.mechanism
    if mechanism == form_moves.WRITER_REQUEST:
        return _write(run, current, move)
    run.attempt = move
    enforcement = render_enforcement.enforce(move, run.options.module, run.brief)
    run.enforcement = enforcement
    assert run.incumbent is not None
    source = _transformed(run, move, enforcement, run.incumbent.source)
    _log(run, "move", kind=move.kind, mechanism=mechanism, region=move.form_move.region, changed=source is not None
         and source != run.incumbent.source)
    if source is None or source == run.incumbent.source:
        _count(run, move, False)
        return None
    _observe_and_settle(run, move, enforcement, source, ())
    return None


def _transformed(run: Run, move: next_move.Move, enforcement: Enforcement, source: str) -> str | None:
    chosen = move.form_move
    assert chosen is not None
    if chosen.mechanism == form_moves.LINTER_FIX:
        fixed = run.instruments.lint_fix(source, run.options.module)
        _took(run, "lint_fix", {"source": source, "module": run.options.module}, {"source": fixed})
        return fixed
    if chosen.mechanism == form_moves.DETECTIVE_TRANSFORM:
        decomposed = run.instruments.decompose(source, run.options.module, chosen.region, enforcement.pytest_source,
                                               deadline=run.options.detective_deadline)
        _took(run, "decompose", {"source": source, "module": run.options.module, "region": chosen.region,
                                 "pytest_source": enforcement.pytest_source, "deadline": run.options.detective_deadline},
              {"source": decomposed})
        return decomposed
    raise ValueError(f"no mechanism {chosen.mechanism}")


# remeasure.

def _faulted(run: Run, move: next_move.Move) -> tuple[str, ...]:
    """The instruments that faulted, named: the observer, the writer, and the reader or reviewer of a span."""
    found: list[str] = []
    if ("observer", "unavailable") in move.warrant:
        found.append("observer")
    if run.writer_reply is not None and run.writer_reply.code == "unavailable":
        found.append("writer")
    if move.units:
        found.append("confirmer")
    for span_id in move.spans:
        reading = run.readings.get(span_id)
        if reading is not None and reading.clauses is not None and (reading.clauses.source, reading.clauses.code) == ("writer", "unavailable"):
            found.append("clauses")
        elif reading is not None and reading.reader is not None and (reading.reader.source, reading.reader.code) == ("writer", "unavailable"):
            found.append("reader")
        elif reading is not None and reading.reviews and (reading.reviews[-1].source, reading.reviews[-1].code) == ("writer", "unavailable"):
            found.append("reviewer")
        elif reading is not None and reading.abstention is not None and (reading.abstention.source, reading.abstention.code) == ("writer", "unavailable"):
            found.append("reviewer")
    return tuple(dict.fromkeys(found))


def _remeasure(run: Run, current: State, move: next_move.Move) -> Finish | None:
    """Each faulted instrument is remeasured once; one that faults again right after its own remeasure is a hand back."""
    faulted = _faulted(run, move)
    again = [name for name in faulted if name in run.remeasured]
    if again:
        return Finish(HANDED_BACK, f"an instrument is still unavailable after a remeasure of it: {', '.join(again)}", current)
    run.remeasured = list(faulted)
    _log(run, "move", kind=move.kind, remeasured=list(faulted))
    for span in (s for s in run.brief.spans if s.id in move.spans):
        _read_span(run, span)
    for unit in move.units:
        _confirm(run, unit)
    if "writer" in faulted and run.enforcement is not None and run.attempt is not None:
        return _send(run, run.attempt, run.enforcement, run.request)
    _reobserve(run, move)
    _remeasure_bounds(run)
    return None


def _remeasure_bounds(run: Run) -> None:
    """The bounds still unmeasured on the incumbent are measured again, once per remeasure."""
    if run.incumbent is not None:
        _measure_bounds(run, [i for i, (code, _d) in enumerate(run.measurements) if code == "unmeasured"])


def _reobserve(run: Run, move: next_move.Move) -> None:
    target = run.candidate if run.candidate is not None else run.incumbent
    if target is None:
        return
    unavailable = {o.test_id for o in target.observations if o.code == observer.UNAVAILABLE}
    tests = tuple(test for test in move.tests if test.id in unavailable)
    if not tests:
        return
    fresh = {o.test_id: o for o in run.instruments.observe(target.source, run.options.module, tests, run.brief,
                                                           timeout=run.options.test_timeout)}
    _log_observations(run, tuple(fresh.values()))
    merged = tuple(fresh.get(o.test_id, o) if o.test_id in unavailable else o for o in target.observations)
    updated = _with_observations(target, merged)
    called: Called = ("observer", {"source": target.source, "module": run.options.module, "tests": tests,
                                   "timeout": run.options.test_timeout}, {"observations": tuple(fresh.values())})
    if target is run.incumbent:
        run.incumbent = updated
        _took_called(run, called)
        return
    run.candidate = None
    _settle(run, updated, called)


# deliver and hand_back.

def _deliver(run: Run, current: State, move: next_move.Move) -> Finish | None:
    return Finish(DELIVERED, "", current)


def _hand_back(run: Run, current: State, move: next_move.Move) -> Finish | None:
    reason = "; ".join(move.residuals) or "; ".join(f"{source} {code}" for source, code in move.warrant) or "no move is eligible"
    return Finish(HANDED_BACK, reason, current)


_EXECUTORS: dict[str, Callable[[Run, State, next_move.Move], Finish | None]] = {
    next_move.READ: _read,
    next_move.ASK: _ask,
    next_move.CONSTRUCT: _write,
    next_move.RECONSTRUCT: _write,
    next_move.REPAIR: _write,
    next_move.REPAIR_PREREQUISITE: _write,
    next_move.ISOLATE: _isolate,
    next_move.REMEASURE: _remeasure,
    next_move.FORM_MOVE: _form_move,
    next_move.DELIVER: _deliver,
    next_move.HAND_BACK: _hand_back,
}
