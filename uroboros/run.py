"""The run loop: the facts of one build, the State assembled from them, and each move carried out (docs/SEMANTIC_COMPUTER.md,
The controller's moves and Rival resolution; docs/BUILD_SPEC.md, L7, the cli.py and run.py rows, Lead's decisions and Budgets).

Rohan's words behind it. Prompt 103: each source decides only its own part and the semantic computer composes them; nothing
here decides success. 2026-12-04: "while Uroboros is written as if driven directly by a human operator, the cheap hack/dirty
run I'm using right now is to have an LLM like you actually be the "human" driving it. That shouldn't actually change anything
about Urobros itself": the person is read from a stream, and an answer carries the authority the run was started with.
"A teacher answer is `known`, with the person, or the operator in their place, as authority" (BUILD_SPEC, Lead's decisions).

Frozen interface (L7, run.py; the lead's brief for the build loop):
    Instruments(propose, read_gse, read_code, clauses, confirm, write, observe, standing, grounded, votes, measure,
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
    - Reading is closure (Phase 2L, unit 14; docs/BUILD_SPEC.md, the rules for the loop). The `read` move takes the deterministic step for each span
      with no site facts (read_code, then reading_neighborhood.sites: the sites are facts of the run), asks the 4B only where L-S12 says (the
      clauses, then the formula proposal and GSE, for a site whose closure ends silent, abstain or certified_none; each reply and its candidates
      are facts), and audits each decided unit once (the confirmer: its confirmed and abstained are recorded and change nothing; its dissent is
      a Doubt). `assemble` closes every site on the facts, twice (first with no premise of source example, giving the base; then with all),
      memoized on the digest of its inputs. A resolved site's obligation is known at closure: the confirmer promotes nothing. An answer to a
      closure question is reading_premises.answer_premise with the run's authority; a rival's answer goes as built.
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
    - A brief conflict, a site that ends silent after the 4B was asked and a certified nothing routed hand_back have no letters: the text is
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
    reading_ask,
    reading_closure,
    reading_conflict,
    reading_doubts,
    reading_endings,
    reading_neighborhood,
    reading_premises,
    reading_proposals,
    reading_rulings,
    reading_tellings,
    reading_types,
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
from uroboros import gse_code_lexicon
from uroboros import terms, values
from uroboros.brief import roles_for
from uroboros.obligations import HistoryObligation, Obligation, Provenance, is_precondition
from uroboros.scope import Scope, Unit
from uroboros.python_compiler import Compiled
from uroboros.record import Record
from uroboros.render_enforcement import Enforcement
from uroboros.resolvers import Answer
from uroboros.state import Candidate, Confirmation, SiteReading, State, defaults_in_force, suspensions, values_of_unit
from uroboros.transition import COMPILER_ADMITTED, Attempt, Outcome, Transition

DELIVERED = "delivered"
DELIVERED_ON_DEFAULTS = "delivered_on_defaults"  # a delivery that rests on a frame default in force (Phase 2M, unit 16)
HANDED_BACK = "handed_back"
FIRST_LETTER = "A"
Path = tuple[str, ...]


@dataclass(frozen=True)
class Instruments:
    propose: Callable[..., Any]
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
    lexicon: Lexicon | None = None  # the lexicon the sites and their rulings read with (None: the seed); `read_code` carries its own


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
    sites: dict[str, tuple[reading_neighborhood.Site, ...]] = field(default_factory=dict)  # span id -> its sites, once the deterministic step took it
    read_codes: dict[str, gse_code.Reading] = field(default_factory=dict)  # span id -> the deterministic Reading (its values, its record)
    proposals: dict[str, list[reading_types.Candidate]] = field(default_factory=dict)  # site id -> the candidates the 4B's replies gave
    asked_proposers: dict[str, list[tuple[str, str, int]]] = field(default_factory=dict)  # site id -> (source, code, doubts then)
    doubts: tuple[reading_doubts.Doubt, ...] = ()  # the confirmer's dissents as doubts, in order, each once
    site_answers: list[tuple[str, str, bool, str, separators.Probe | None]] = field(default_factory=list)  # (site id, candidate key, yes, authority, probe)
    closing: tuple[str, "Closing"] | None = None  # the last (key, Closing) of _closing: pure in its inputs
    logged_closures: dict[str, str] = field(default_factory=dict)  # site id -> the digest of the closure entry last written for it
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
    closing = _closing(run)
    obligations = _obligations(run, closing)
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
        sites=closing.sites,
        facts_digest=closing.digest,
        obligations=obligations,
        generated=generated,
        plan=plan,
        rival_states=states,
        resolutions=resolutions,
        kappas=kappas,
        questions=closing.questions + asked,
        answers=answers,
        answered=tuple(run.answered) + closing.answered,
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
    return restatement.restate(unit, held, run.brief, values_of_unit(run.brief, unit))


def _outcomes(run: Run, obligations: tuple, generated: tuple) -> tuple:
    """The outcomes at each probe, pure in the obligations, the rivals and the ceiling: the last answer stands while they are equal."""
    key = (obligations, generated, run.options.ceiling.value, run.brief.abstract)
    if run.outcomed is not None and run.outcomed[0] == key:
        return run.outcomed[1]
    found = separators.outcomes_at(obligations, generated, run.brief, run.options.ceiling.value)
    run.outcomed = (key, found)
    return found


def _obligations(run: Run, closing: "Closing") -> tuple:
    """The prose obligations (the resolved sites' and the admitted readings of a collision, an answer's replacement standing in place of
    one), then the examples' obligations in block order (known, and never replaced), the examples a collision lifted, then run.added."""
    prose = tuple(run.replaced.get(ob.id, ob) for ob in closing.prose)
    examples = tuple(ob for item in run.examples for ob in item.obligations)
    held = prose + examples + closing.lifted + tuple(run.added)
    return held + _suspended_defaults(run, held, prose)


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


def _rivals_and_plan(run: Run, obligations: tuple, confirmed: tuple):
    """The rivals and the plan, pure in the obligations and the probes held: the last answer stands while they are equal, so a
    State assembled after every call of a step does not plan again for facts that did not change."""
    key = (obligations, tuple(run.probes), run.options.ceiling.value, run.brief.abstract)  # the abstract values: a promoted value is a new plan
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


# The closure of the sites (Phase 2L, unit 14; docs/BUILD_SPEC.md, the rules for the loop, 2 and 3).

@dataclass(frozen=True)
class Closing:
    """Every site of the run closed on the facts: the SiteReadings, the closure questions of the ask sites, the prose obligations (the resolved
    sites' and the readings a collision admits), the examples a collision lifted, the answers' histories, the closure of each site with no premise
    of source example (the base of L-S6), and the digest of the premises and candidates they were closed on."""

    sites: tuple[SiteReading, ...]
    questions: tuple[questions.Question, ...]
    prose: tuple
    lifted: tuple
    answered: tuple
    bases: dict[str, reading_types.Closed]
    digest: str


def _closing(run: Run) -> Closing:
    """The closing of the facts, pure in them: the last answer stands while the facts are equal, as _rivals_and_plan keeps its own."""
    key = _closing_key(run)
    if run.closing is not None and run.closing[0] == key:
        return run.closing[1]
    made = _close_sites(run, key)
    run.closing = (key, made)
    return made


def _closing_key(run: Run) -> str:
    """The digest of every fact a closure reads: the sites, the abstract values, the 4B's candidates, the doubts, the answers, the examples."""
    parts = (
        tuple((span.id, tuple(site.id for site in run.sites.get(span.id, ()))) for span in run.brief.spans),
        tuple((span_id, tuple(value.id for value in found.values)) for span_id, found in sorted(run.read_codes.items())),
        tuple((value.id, value.status) for value in run.brief.abstract),
        tuple((site_id, tuple((c.key, tuple(sorted(c.origins))) for c in found)) for site_id, found in sorted(run.proposals.items())),
        tuple((site_id, tuple(entries)) for site_id, entries in sorted(run.asked_proposers.items())),
        run.doubts,
        tuple(run.site_answers),
        tuple(ob.id for item in run.examples for ob in item.obligations),
        run.options.ceiling.value,
    )
    return record.digest(repr(parts))


def _closure_brief(run: Run) -> Brief:
    """The brief the sites are closed in: the known abstract values and every value a reading gave, the second taken as known so that the sorts
    and the examples decide the readings as the unit would stand (the lead's decision, 2026-12-08, as before)."""
    held = {".".join(value.unit) for value in run.brief.abstract}
    taken: list = []
    for found in run.read_codes.values():
        for value in found.values:
            if ".".join(value.unit) not in held:
                held.add(".".join(value.unit))
                taken.append(dataclasses.replace(value, status="known"))
    return dataclasses.replace(run.brief, abstract=run.brief.abstract + tuple(taken)) if taken else run.brief


def _lexicon_of(run: Run) -> Lexicon:
    return run.instruments.lexicon if run.instruments.lexicon is not None else gse_code_lexicon.seed()


def _hood(run: Run, site: reading_neighborhood.Site, brief: Brief, lexicon: Lexicon, ceiling: int) -> reading_neighborhood.Neighborhood:
    """The neighborhood of the site: the deterministic one (the ring its doubts allow) with the 4B's candidates merged in by key."""
    ring = reading_doubts.ring_for(run.doubts, site.id)
    narrow = reading_neighborhood.neighborhood(site, brief, lexicon, ceiling)
    found = narrow if ring == reading_neighborhood.RING_FAMILIES else _widened(
        narrow, reading_neighborhood.neighborhood(site, brief, lexicon, ceiling, ring))
    return reading_proposals.with_proposals(found, run.proposals.get(site.id, ()))


def _widened(narrow: reading_neighborhood.Neighborhood, wide: reading_neighborhood.Neighborhood) -> reading_neighborhood.Neighborhood:
    """The wide ring's neighborhood, where a candidate only the widening added has the origin `doubt` (a lone one is asked, never resolved)."""
    held = {c.key: c for c in narrow.candidates}
    found = tuple(c if c.obligation is None or c.key in held else dataclasses.replace(c, origins=frozenset({"doubt"}))
                  for c in wide.candidates)
    return dataclasses.replace(wide, candidates=found)


def _site_premises(run: Run, site: reading_neighborhood.Site, brief: Brief, lexicon: Lexicon, hood: reading_neighborhood.Neighborhood,
                   examples: tuple, with_examples: bool) -> list[reading_types.Premise]:
    """The premises of a site (rule 2 of unit 14), a pure function of the facts: the reader's complete reading (unless a doubt withdrew it) or the
    window's token rulings, the affirmation of a non_bearing site, the sorts, the person's answers, and, with the examples, one premise per
    example and the hypotheses the examples tell."""
    found: list[reading_types.Premise] = []
    non_bearing = site.detail.startswith("non_bearing")
    if site.reading is not None and not reading_doubts.withdrawn(run.doubts, site.id):
        found.append(reading_rulings.read_ruling(site.reading, site.id, brief))
    elif not non_bearing and site.frame is not None:
        found.extend(reading_rulings.rulings_of_tokens(site.tokens, site.window, lexicon, site.frame, site.id, site.condition))
    if non_bearing:
        found.append(reading_rulings.affirm_none(site.id, site.detail.split(": ", 1)[-1]))
    found.append(reading_premises.sort_premise(site.id))
    found.extend(_answer_premises(run, site, hood))
    if with_examples:
        found.extend(reading_premises.example_premise(example, site.id) for example in examples)
        if site.scope is not None:
            found.extend(reading_tellings.hypothesis_premises(reading_tellings.tellings(examples, brief, site.scope.unit.path), site.id))
    return found


def _answer_premises(run: Run, site: reading_neighborhood.Site, hood: reading_neighborhood.Neighborhood) -> list[reading_types.Premise]:
    """One answer premise for each answer given to the site, its candidate found again by key (the ids of a neighborhood move when the 4B's
    candidates join it); an answer whose candidate is no longer in the neighborhood rules nothing."""
    by_key = {c.key: c.id for c in hood.candidates}
    mine = [answer for answer in run.site_answers if answer[0] == site.id]
    return [reading_premises.answer_premise(site.id, number, by_key[key], authority, yes)
            for number, (_site, key, yes, authority, _probe) in enumerate(mine, 1) if key in by_key]


def _close_sites(run: Run, key: str) -> Closing:
    brief = _closure_brief(run)
    lexicon = _lexicon_of(run)
    ceiling = run.options.ceiling.value
    examples = tuple(ob for item in run.examples for ob in item.obligations)
    spans = {span.id: span for span in run.brief.spans}
    entries = [(spans[span.id], site, _hood(run, site, brief, lexicon, ceiling))
               for span in run.brief.spans for site in run.sites.get(span.id, ())]
    bases = {site.id: reading_closure.close(site.id, hood.candidates, _site_premises(run, site, brief, lexicon, hood, examples, False),
                                            reading_types.Snapshot(brief, examples, (), ceiling))
             for _span, site, hood in entries}
    base_known = _base_known(entries, bases)

    def step(known: dict[str, Any], changing: frozenset[str]) -> list:
        return [_close_site(run, span, site, hood, bases[site.id], known, brief, lexicon, examples, ceiling, site.id in changing)
                for span, site, hood in entries]

    def known_of(found: list) -> dict[str, Any]:
        return _base_known(entries, {item[0].site.id: item[0].closed for item in found})

    bound = 1 + sum(len(hood.candidates) for _span, _site, hood in entries)
    closed_sites = rounds(base_known, step, known_of, bound)
    readings = tuple(item[0] for item in closed_sites)
    return Closing(
        sites=readings,
        questions=tuple(q for item in closed_sites for q in item[1]),
        prose=_prose_with_admitted(readings, closed_sites, run.brief),
        lifted=_dedup(tuple(ob for item in closed_sites for ob in item[3])),
        answered=_answered_histories(run, readings),
        bases=bases,
        digest=key,
    )


def rounds(start: dict[str, Any], step: Callable[[dict[str, Any], frozenset[str]], list], known_of: Callable[[list], dict[str, Any]],
           bound: int) -> list:
    """Closure re-run to a fixed point (L-S6): each round closes every site reading the base and what the rounds before resolved (a site once resolved stays in the base, so the sets only
    grow and the rounds cannot flip each other); it stops when a
    round resolves the same (the fixed point) or after `bound` rounds, and then the sites still changing are closed once more with `bounded`."""
    known = start
    found = step(known, frozenset())
    for _ in range(bound):
        following = {**known, **known_of(found)}
        if following == known:
            return found
        known = following
        found = step(known, frozenset())
    following = {**known, **known_of(found)}
    changing = frozenset(site_id for site_id in following.keys() | known.keys() if following.get(site_id) != known.get(site_id))
    return step(known, changing) if changing else found


def _dedup(found: tuple) -> tuple:
    seen: set[str] = set()
    return tuple(ob for ob in found if not (ob.id in seen or seen.add(ob.id)))


def _base_known(entries: list, bases: dict[str, reading_types.Closed]) -> dict[str, Any]:
    """The base (L-S6): the obligation of each site that the declarations, the deterministic rulings and the person's answers alone leave as its one
    survivor, numbered as the resolved obligations are. A site left with several survivors is not in it, so the base is the same in every order."""
    known: dict[str, Any] = {}
    counts: dict[str, int] = {}
    for span, site, hood in entries:
        closed = bases[site.id]
        if len(closed.survivors) > 1:
            continue
        ending = reading_endings.ending_of(closed, {}, hood.bounded)
        survivor = next((c for c in closed.candidates if ending.code == "resolved" and c.id == ending.survivors[0]), None)
        if survivor is None or survivor.obligation is None:
            continue
        counts[span.id] = counts.get(span.id, 0) + 1
        known[site.id] = reading_neighborhood.resolve_obligation(survivor, ending.status or "known", f"{span.id}.{counts[span.id]}", span)
    return known


def _close_site(run: Run, span: Span, site: reading_neighborhood.Site, hood: reading_neighborhood.Neighborhood, base: reading_types.Closed,
                base_known: dict[str, Any], brief: Brief, lexicon: Lexicon, examples: tuple, ceiling: int,
                changing: bool = False) -> tuple:
    """(the SiteReading, its closure questions, the admitted candidate of a collision, the examples that collision lifted)."""
    others = tuple(ob for site_id, ob in base_known.items() if site_id != site.id)
    snapshot = reading_types.Snapshot(brief, examples, others, ceiling)
    closed = reading_closure.close(site.id, hood.candidates, _site_premises(run, site, brief, lexicon, hood, examples, True), snapshot)
    by_id = {c.id: c for c in closed.candidates}
    survivors = tuple(by_id[sid] for sid in closed.survivors)
    undecided = reading_premises.undecided_examples(survivors, examples, snapshot) if examples and survivors else ()
    found, _bounded = reading_ask.verdicts(survivors, snapshot, snapshot.known) if len(survivors) >= 2 else ({}, False)
    ending = _represented(closed, reading_endings.ending_of(closed, found, hood.bounded or bool(undecided) or changing), found)
    conflict, admitted, lifted = (None, None, ())
    if ending.code == "certified_none":
        conflict, admitted, lifted = _conflict(span, site, closed, base, tuple(base_known.values()), brief, examples, ceiling)
    mine = tuple(doubt for doubt in run.doubts if doubt.site_id == site.id)
    asked = tuple(source if code == "asked" else f"{source}:{code}"
                  for source, code, count in run.asked_proposers.get(site.id, ()) if count == len(mine))
    reading = SiteReading(site, hood, closed, ending, asked, mine, conflict)
    return reading, _site_questions(span, closed, ending, conflict, base, snapshot), admitted, lifted


def _represented(closed: reading_types.Closed, ending: reading_endings.Ending, verdicts: dict[str, str]) -> reading_endings.Ending:
    """The equivalence collapse keeps the strongest origin (L-S11): the survivors the planner finds agreeing with the first are one class, and the
    class is represented by its member of a deterministic origin, so a candidate only the 4B or a doubt proposed never removes a known one. The
    first, by key, stands for the class unless it is the weaker; the rest of the ending is the rule's own."""
    if ending.code not in ("resolved", "proposed_only") or len(closed.survivors) < 2 or len(ending.survivors) != 1:
        return ending
    by_id = {c.id: c for c in closed.candidates}
    first = ending.survivors[0]
    strong = frozenset(reading_types.DETERMINISTIC_ORIGINS)
    members = [first] + sorted((sid for sid, code in verdicts.items() if code == "agreeing"), key=lambda sid: (by_id[sid].key, sid))
    stronger = [sid for sid in members if by_id[sid].obligation is not None and by_id[sid].origins & strong]
    if by_id[first].origins & strong or not stronger:
        return ending
    chosen = reading_endings.ending_of(dataclasses.replace(closed, survivors=(stronger[0],)), {}, False)
    return dataclasses.replace(chosen, detail="; ".join(part for part in (f"{first} equivalent to {stronger[0]}", chosen.detail) if part))


def _conflict(span: Span, site: reading_neighborhood.Site, closed: reading_types.Closed, base: reading_types.Closed, known: tuple, brief: Brief,
              examples: tuple, ceiling: int) -> tuple:
    """The certified nothing's conflict (unit 12): computed with the closure without the examples and the examples lifted over the reading that
    closure admits. A collision's admitted candidate and the examples it lifted are returned, for the run's obligations (rule 7)."""
    by_id = {c.id: c for c in base.candidates}
    admitted = by_id[base.survivors[0]] if len(base.survivors) == 1 else None
    lifted: tuple = ()
    ids: tuple[str, ...] = ()
    if admitted is not None and admitted.obligation is not None:
        stand_in = reading_neighborhood.resolve_obligation(admitted, "known", f"{site.id}.admitted", span)
        lifted = example_check.lift(examples, brief, known + (stand_in,), ceiling)
        ids = tuple(ob.id for ob in lifted) + tuple(ob.id for ob in examples if isinstance(ob, Obligation))
    conflict = reading_conflict.conflict_of(closed, base, ids)
    if conflict.route != "collision":
        return conflict, None, ()
    return conflict, admitted, lifted


def _site_questions(span: Span, closed: reading_types.Closed, ending: reading_endings.Ending, conflict: Any,
                    base: reading_types.Closed, snapshot: reading_types.Snapshot) -> tuple:
    """The closure questions of a site that asks: one per separating probe, as peers. A certified nothing routed `ask` is asked among the
    survivors of its closure without the examples."""
    if ending.code == "ask":
        return reading_ask.site_questions(closed, ending, snapshot, snapshot.known, span.text)
    if ending.code == "certified_none" and conflict is not None and conflict.route == "ask":
        among = reading_endings.Ending("ask", base.survivors, None, conflict.detail)
        return reading_ask.site_questions(base, among, snapshot, snapshot.known, span.text)
    return ()


def _prose_with_admitted(readings: tuple[SiteReading, ...], closed_sites: list, brief: Brief) -> tuple:
    """The resolved obligations of the sites, then the reading each collision admits, numbered on from the span's last resolved one."""
    resolved = state.resolved_obligations(readings, brief)
    counts: dict[str, int] = {}
    for ob in resolved:
        span_id = ob.id.rsplit(".", 1)[0]
        counts[span_id] = counts.get(span_id, 0) + 1
    spans = {span.id: span for span in brief.spans}
    found: list = []
    for reading, _questions, admitted, _lifted in closed_sites:
        if admitted is None:
            continue
        span_id = reading.site.span_id
        counts[span_id] = counts.get(span_id, 0) + 1
        found.append(reading_neighborhood.resolve_obligation(admitted, "known", f"{span_id}.{counts[span_id]}", spans[span_id]))
    return resolved + tuple(found)


def _answered_histories(run: Run, readings: tuple[SiteReading, ...]) -> tuple:
    """(the resolved obligation's id, the probe) for each answer that closed a site: the history the answer settled, which tests_for enrols."""
    with_obligation = [reading for reading in readings if reading.ending.code == "resolved"
                       and next(c for c in reading.closed.candidates if c.id == reading.ending.survivors[0]).obligation is not None]
    ids = {reading.site.id: ob.id for reading, ob in zip(with_obligation, state.resolved_obligations(readings, run.brief))}
    return tuple((ids[site_id], probe) for site_id, _key, yes, _authority, probe in run.site_answers
                 if yes and probe is not None and site_id in ids)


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
        _log_closures(run)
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


def _read(run: Run, current: State, move: next_move.Move) -> Finish | None:
    """The deterministic step for each span with no site facts, then the 4B's proposals where L-S12 says, then the audit of the units due."""
    spans = {span.id: span for span in run.brief.spans}
    taken = [_take_reading(run, spans[span_id]) for span_id in _proposers_first(run, move.spans) if span_id not in run.sites]
    _settle_values(run)
    for called in taken:  # the episode takes each reading once all of them are facts: a partial brief is not a state worth planning
        _took_called(run, called)
    for site_id in _sites_asking_the_4b(assemble(run), move.spans):
        _propose(run, site_id)
    _settle_values(run)
    _confirm_due(run)
    return None


def _sites_asking_the_4b(current: State, span_ids: tuple[str, ...]) -> tuple[str, ...]:
    return tuple(reading.site.id for reading in current.sites
                 if reading.site.span_id in span_ids and state.proposal_due(reading) is not None)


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
    """The units due on the State assembled after the reading: a first reading and its audit are one read move."""
    for unit in state.units_due(assemble(run)):
        _confirm(run, unit)


def _allowance(messages: list[dict]) -> int:
    return budget.reply_allowance("".join(message["content"] for message in messages))


def _take_reading(run: Run, span: Span) -> Called:
    """The deterministic step (rule 1): the deterministic reader reads the span whole or not, and its sites are the facts of the run. The
    call is returned for the episode to take."""
    brief = _with_proposals(run, span)
    result = run.instruments.read_code(brief, span, number_from=1)
    run.read_codes[span.id] = result
    run.sites[span.id] = reading_neighborhood.sites(brief, span, result, _lexicon_of(run), run.instruments.registers)
    _code_log(run, gse_code.SOURCE, span, result)
    return ("gse_code", {"span": span.id, "number_from": 1}, {"result": result})


def _code_log(run: Run, source: str, span: Span, result: gse_code.Reading) -> None:
    _log(run, "reply", source=source, span=span.id, code=result.code, obligations=[ob.id for ob in result.obligations],
         refused=[(r.text, r.why) for r in result.refused], non_bearing=result.non_bearing)


def _with_proposals(run: Run, span: Span) -> Brief:
    """The brief a span is read in: the known abstract values and every value the other spans propose, alongside any known one of the class (an annotated class may still gain a role from a sentence; the
    spans of a unit are read together, so a method's sentence reads the roles its class's holding sentence proposes; the lead's
    decision, 2026-12-08). The run's own brief keeps only the known ones."""
    held = {value.id for value in run.brief.abstract}
    proposed = tuple(value for other, found in run.read_codes.items() if other != span.id
                     for value in found.values if value.id not in held)
    return dataclasses.replace(run.brief, abstract=run.brief.abstract + proposed) if proposed else run.brief


def _settle_values(run: Run) -> None:
    """A reading's abstract values are known when every site of its span is resolved known (the reader read the holding sentence whole, a
    strict source; the confirmer no longer promotes them), proposed before. Once for its class, in the run's brief."""
    current = assemble(run)
    held = {".".join(value.unit) for value in run.brief.abstract}
    for span in run.brief.spans:
        found = run.read_codes.get(span.id)
        mine = [reading for reading in current.sites if reading.site.span_id == span.id]
        if found is None or not all(r.ending.code == "resolved" and r.ending.status == "known" for r in mine):
            continue
        for value in found.values:
            if ".".join(value.unit) not in held:
                held.add(".".join(value.unit))
                run.brief = dataclasses.replace(run.brief, abstract=run.brief.abstract + (dataclasses.replace(value, status="known"),))


# The 4B's proposals (L-S12): it proposes candidates and ranks them, and is asked for nothing else.

def _propose(run: Run, site_id: str) -> None:
    """Ask the 4B for the site, the clauses and then the formula proposal, each only while the site still needs it (state.proposal_due)."""
    while True:
        current = assemble(run)
        reading = state.site_reading(current, site_id)
        source = state.proposal_due(reading)
        if source is None:
            return
        span = next(span for span in run.brief.spans if span.id == reading.site.span_id)
        before = len(run.asked_proposers.get(site_id, ()))
        (_ask_clauses if source == "clauses" else _ask_formula)(run, reading.site, span)
        if len(run.asked_proposers.get(site_id, ())) == before or state.faulted_sources(state.site_reading(assemble(run), site_id)):
            return


def _noted(run: Run, site: reading_neighborhood.Site, source: str, code: str) -> None:
    """The source was asked for the site at the number of doubts it has now; code is `asked`, or the code of the writer's fault."""
    count = sum(1 for doubt in run.doubts if doubt.site_id == site.id)
    run.asked_proposers.setdefault(site.id, []).append((source, code, count))


def _add_candidates(run: Run, site: reading_neighborhood.Site, source: str, found: tuple[reading_types.Candidate, ...]) -> None:
    run.proposals.setdefault(site.id, []).extend(found)
    _log(run, "proposal", site=site.id, source=source, candidates=[c.key for c in found])


def _ask_clauses(run: Run, site: reading_neighborhood.Site, span: Span) -> None:
    """The 4B's clauses, each read by the deterministic reader; a candidate for each obligation they give. A span with no callable to read it
    for skips the source and the record names the skip. A writer fault stands at this source (the instrument's remeasure)."""
    if gse_code.chosen_callable(run.brief, span, run.instruments.lexicon, run.instruments.registers) is None:
        _log(run, "reply", source=clauses_module.SOURCE, span=span.id, code="skipped", detail=NO_CALLABLE)
        _noted(run, site, "clauses", "asked")
        return
    opts = run.options
    asked = clauses_module.clauses_messages(run.brief, span)
    result = run.instruments.clauses(run.brief, span, num_predict=_allowance(asked), timeout=opts.model_timeout, previous=())
    _noted(run, site, "clauses", "asked" if result.source != "writer" else result.code)
    _took(run, "clauses", {"span": span.id, "num_predict": _allowance(asked), "timeout": opts.model_timeout, "previous": (),
                           "messages": _messages(result.reply), "temperature": _temperature(result.reply)},
          {"result": result, "reply": _reply_record(result.reply)})
    _log(run, "reply", source=result.source, span=span.id, code=result.code, clauses=[(c.source, c.text) for c in result.clauses])
    if result.source == "writer" or result.code != "proposed":
        return
    read = clauses_module.read_clauses(result, run.brief, span, run.instruments.lexicon)
    _took(run, "gse_code", {"span": span.id, "number_from": 1, "clauses": result.clauses}, {"result": read})
    _code_log(run, gse_code.SOURCE, span, read)
    _add_candidates(run, site, "clauses", reading_proposals.from_clauses(read, site, run.brief))


def _ask_formula(run: Run, site: reading_neighborhood.Site, span: Span) -> None:
    """The 4B's formula proposal, each entry checked by the checker, and GSE called with it; a candidate for each admitted entry (GSE gives
    none, the lead's decision of 2026-12-09). A writer fault stands at this source."""
    opts = run.options
    messages = reader.reader_messages(run.brief, span)
    proposed = run.instruments.propose(run.brief, span, num_predict=_allowance(messages), timeout=opts.model_timeout, previous=())
    checked = tuple(checker.check(entry, run.brief, number) for number, entry in enumerate(proposed.entries, start=1))
    _noted(run, site, "formula", "asked" if proposed.source != "writer" else proposed.code)
    _took(run, "reader", {"span": span.id, "num_predict": _allowance(messages), "timeout": opts.model_timeout, "previous": (),
                          "messages": _messages(proposed.reply), "temperature": _temperature(proposed.reply)},
          {"result": proposed, "checked": checked, "reply": _reply_record(proposed.reply)})
    _log(run, "reply", source="reader", span=span.id, code=proposed.code, entries=proposed.entries,
         checked=[(c.code, c.detail) for c in checked])
    if proposed.source == "writer":
        return
    gse = run.instruments.read_gse(span.text, timeout=opts.model_timeout)
    _took(run, "gse", {"text": span.text, "timeout": opts.model_timeout}, {"result": gse})
    _log(run, "reply", source="gse", span=span.id, code=gse.code, detail=gse.detail)
    _add_candidates(run, site, "formula",
                    reading_proposals.from_formula(checked, site, run.brief) + reading_proposals.from_gse(gse, site, run.brief))


# The audit (L-S13): the confirmer reads each decided unit once; its dissent is a doubt and it promotes nothing.

def _confirm(run: Run, unit: str) -> None:
    current = assemble(run)
    held = state.unit_obligations(current, unit)
    restated = _restate(run, unit, held)
    examples = tuple(ob for item in run.examples for ob in item.obligations)
    findings = example_check.check(held, examples, run.brief, run.options.ceiling.value)
    noted = tuple(f for f in findings if f.code in ("not_decidable", "defeats_default"))
    for finding in noted:  # named, and they do not block: State holds them for the report and for the suspended defaults
        run.confirmations.append(Confirmation(unit, restated.digest, _verdict_of(finding.code, (finding,)), ()))
    if noted:
        _log(run, "reply", source=example_check.SOURCE, unit=unit, findings=[(f.example_id, f.code, f.deciding, f.detail) for f in noted])
    _confirmer(run, unit, restated, held)


def _verdict_of(code: str, findings: tuple) -> confirm_module.ConfirmResult:
    """A finding of the example check, in the shape of a verdict, so that State holds it (BUILD_SPEC, unit 20's reading)."""
    return confirm_module.ConfirmResult(example_check.SOURCE, code, "; ".join(f.detail for f in findings), None, None, findings)


def _confirmer(run: Run, unit: str, restated: Any, held: tuple) -> None:
    opts = run.options
    asked = confirm_module.confirm_messages(run.brief, unit, restated)
    result = run.instruments.confirm(run.brief, unit, restated, num_predict=_allowance(asked), timeout=opts.model_timeout)
    spans: tuple[str, ...] = ()
    acts = None
    if result.code in confirm_module.CLASSES:
        acts = confirm_acts.acts(result, run.brief, held)
        spans = acts.spans
        _doubt(run, result, held)
    _took_verdict(run, unit, restated, result, spans, acts, call=(asked, result))


def _doubt(run: Run, result: confirm_module.ConfirmResult, held: tuple) -> None:
    """The dissent as a doubt (unit 13): one for each site of the spans it names, each once; it removes and confirms nothing."""
    every = tuple(site for span in run.brief.spans for site in run.sites.get(span.id, ()))
    for found in reading_doubts.doubts_of(result, run.brief, held, every):
        if found not in run.doubts:
            run.doubts = run.doubts + (found,)
            _log(run, "doubt", site=found.site_id, kind=found.kind, quote=found.quote)


def _took_verdict(run: Run, unit: str, restated: Any, result: confirm_module.ConfirmResult, spans: tuple[str, ...], acts: Any = None,
                  call: tuple | None = None) -> None:
    """The verdict joins the run's facts, is written to the record as a `confirmation` entry (the unit, its digest, the code, the reason,
    the quotes, `broad`, the acts), and, for a model call, to the episode."""
    run.confirmations.append(Confirmation(unit, restated.digest, result, spans))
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


# The record of the closures: one `closure` entry for each site whenever its closure changes.

def _log_closures(run: Run) -> None:
    for reading in assemble(run).sites:
        payload = _closure_payload(reading)
        digest = record.digest(repr(payload))
        if run.logged_closures.get(reading.site.id) != digest:
            run.logged_closures[reading.site.id] = digest
            _log(run, "closure", **payload)


def _closure_payload(reading: SiteReading) -> dict:
    """A site's closure as a record entry: the candidates counted, every removal as (premise id, candidate id, source, kind, cause), the withheld
    ones in the same form (a default's removals that took no effect), the survivors and their statuses, the ending and its detail, the
    alternatives, the doubts and what the 4B was asked."""
    closed = reading.closed

    def removal(r: reading_types.Removal) -> tuple:
        return (r.premise_id, r.candidate_id, r.source, r.kind, r.cause)

    return dict(site=reading.site.id, span=reading.site.span_id, candidates=len(closed.candidates), bounded=reading.neighborhood.bounded,
                removals=[removal(r) for r in closed.removals], withheld=[removal(r) for r in closed.withheld],
                survivors=list(closed.survivors), statuses=[list(pair) for pair in closed.statuses], ending=reading.ending.code,
                detail=reading.ending.detail, alternatives=[(a.premise_id, list(a.survivors)) for a in closed.alternatives],
                conflict=None if reading.conflict is None else (reading.conflict.route, reading.conflict.detail),
                proposals=list(reading.proposals), doubts=[(d.kind, d.quote) for d in reading.doubts])


# ask.

def _ask(run: Run, current: State, move: next_move.Move) -> Finish | None:
    if move.question is not None and move.question.peers:
        return _ask_peers(run, current, move.question)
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


def _ask_peers(run: Run, current: State, question: questions.Question) -> Finish | None:
    """A closure question of a site (unit 11): the survivors as peers, or one proposal asked yes or no. The answer is a premise of the site
    (reading_premises.answer_premise, the run's authority); the site closes again on it."""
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
    _take_peer_answer(run, current, question, letter, text)
    _took_person(run, text, question, letter)
    return None


def _site_of(candidate_id: str) -> str:
    """The site a candidate id names: <site id>.c<j>."""
    return candidate_id.rsplit(".c", 1)[0]


def _take_peer_answer(run: Run, current: State, question: questions.Question, letter: str, text: str) -> None:
    site_id = _site_of(question.rival_ids[0])
    reading = state.site_reading(current, site_id)
    closed = _closing(run).bases[site_id] if reading.ending.code == "certified_none" else reading.closed
    chosen = reading_ask.choice_of(question, letter, closed)
    candidate = next(c for c in reading.closed.candidates if c.id == chosen)
    yes = letter == FIRST_LETTER if questions.is_confirmation(question) else True
    run.site_answers.append((site_id, candidate.key, yes, run.options.authority, question.probe))
    _log(run, "answer", authority=run.options.authority, rival_ids=[chosen], choice=chosen, letter=letter, text=text, site=site_id,
         candidate=candidate.key, yes=yes)
    run.answer_log.append((text.splitlines()[0], tuple(question.rival_ids), letter, chosen, run.options.authority))
    _settle_values(run)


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
    prose = tuple(run.replaced.get(ob.id, ob) for ob in _closing(run).prose)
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
    held = tuple(ob for ob in _obligations(run, _closing(run)) if ob.status in state.CONFIRMED_STATUSES)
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
    """The instruments that faulted, named: the observer, the writer, the confirmer, and the 4B source (clauses or formula) of a span's site."""
    found: list[str] = []
    if ("observer", "unavailable") in move.warrant:
        found.append("observer")
    if run.writer_reply is not None and run.writer_reply.code == "unavailable":
        found.append("writer")
    if move.units:
        found.append("confirmer")
    current = assemble(run)
    for reading in current.sites:
        if reading.site.span_id in move.spans:
            found.extend(state.faulted_sources(reading))
    return tuple(dict.fromkeys(found))


def _remeasure(run: Run, current: State, move: next_move.Move) -> Finish | None:
    """Each faulted instrument is remeasured once; one that faults again right after its own remeasure is a hand back."""
    faulted = _faulted(run, move)
    again = [name for name in faulted if name in run.remeasured]
    if again:
        return Finish(HANDED_BACK, f"an instrument is still unavailable after a remeasure of it: {', '.join(again)}", current)
    run.remeasured = list(faulted)
    _log(run, "move", kind=move.kind, remeasured=list(faulted))
    _remeasure_proposers(run, move.spans)
    for unit in move.units:
        _confirm(run, unit)
    if "writer" in faulted and run.enforcement is not None and run.attempt is not None:
        return _send(run, run.attempt, run.enforcement, run.request)
    _reobserve(run, move)
    _remeasure_bounds(run)
    return None


def _remeasure_proposers(run: Run, span_ids: tuple[str, ...]) -> None:
    """The 4B sources whose writer faulted for a site of the spans are asked again, once: the fault is forgotten and the source is due again."""
    for reading in assemble(run).sites:
        if reading.site.span_id not in span_ids or not state.faulted_sources(reading):
            continue
        site_id = reading.site.id
        run.asked_proposers[site_id] = [entry for entry in run.asked_proposers.get(site_id, ()) if entry[1] == "asked"]
        _propose(run, site_id)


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
