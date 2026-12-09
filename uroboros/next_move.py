"""The controller's decision: next_move(state), a pure function returning one move (docs/SEMANTIC_COMPUTER.md, The
controller's moves, The move's data shape, The ladder of error kinds, What the writer sees and Rival resolution;
docs/BUILD_SPEC.md, L7, the next_move.py row, and Lead's decisions).

Rohan's words behind it. Prompt 103: nothing in the system decides success; the semantic computer composes the sources and
the controller decides the move. Prompt 100: "if an error is of the same type after an attempted fix, then that is
informative. it tells you that the fix failed. If the error type *changes* ... that tells you that you made *progress*";
2026-12-04: "the change in kind of error is quite important to include as a measure of "progeress"". Prompt 235: an
identical request with nothing changed forces a different move. Prompt 132: a candidate whose raw pass count rose can be
rejected. Thesis consequence 1: "Meaning is pinned before code exists." 2026-12-04: an LLM may be the "human" driving
Uroboros; that changes nothing here.

Frozen interface (L7, unit 7):
    Step(operator, site, rival_id, target, rival, description): the one named semantic step of a repair. target and rival
        are the two obligations, rendered by review.render_proposal; description is the Rival's one-line description.
    Move(kind, warrant, step, slots, tests, exclusions, context, residuals, spans, question, form_move, refusals, current): one value; both
        renderers derive only from its fields. current is ((slot path, the kept def text), ...) for each opened slot the kept
        source (the incumbent's, else the candidate's) defines (lead's decision, 2026-12-05); context stays the procedures not opened. kind is a controller code. warrant is the (source, code) pairs that decided
        it; a source is tabled in codes.py, or is Detective's pass-through (codes.DETECTIVE_PASSTHROUGH, whose code is
        Detective's own exit meaning, carried unchanged). A Move that names a code the table does not hold is a ValueError.
    next_move(state) -> Move. accepts(transition, last_move) -> bool. tests_for(state) -> tuple[observer.Test, ...].
    matched_step(state, observation) -> Step | None.
    considered(state) -> ((rule name, Move | None), ...): every rule of the order below, in order, with the move it returns on the
        state (None when not eligible); hand_back, the last, is eligible only when no rule before it is. next_move(state) is the
        first move of this list, from the same order. eligibility(state) -> tuple[Eligibility(rule, eligible, reason), ...]: the
        same list as the episode record's decision trace (docs/BUILD_SPEC.md, The episode record); an eligible rule's reason is its
        move's warrant, a rule that is not eligible gives the condition that failed, in terms of the state: each rule returns a Verdict,
        its move or None with that reason, from the one predicate that decides it. considered returns (rule, move, reason).

The order of eligibility is the lead's decision (shown to Rohan); the first eligible move wins:
    1 remeasure, 1b repeat (a repeated request forces a different move, prompt 235), 2 read, 3 ask, 4 construct, (construction budget exhausted: hand_back, lead's decision 2026-12-05),
    5 reconstruct, 5b rejection (a rejected candidate's ladder repair, before 6), 6 repair_prerequisite, 7 isolate, 8 repair,
    9 form_move,
    10 deliver, 11 hand_back (the last is also what is returned when nothing above is eligible).
Each is one small function returning a Move or None; _ORDER lists them.

Lead's decisions, not Rohan's rulings (each is also named where it acts):
    - remeasure: any observation unavailable, the writer reply unavailable, or a span's latest reader or reviewer result
      with source "writer" and code unavailable.
    - read: a span whose obligation's rivals were void for unsupported_query at every probe (state.unsupported), and, after the
      reading budget, the named residual "unsupported_query: <obligation id>"; a span not confirmed that has no reader result, whose reader abstained and whose abstention the reviewer did not confirm (a dissent from it is a reviewer dissent; a reviewer that abstained on it goes to ask; a confirmed one settles the span: Rohan, 2026-12-05, "anything that the small agent does should be checked"), whose latest review is dissent, or
      whose reader result is a writer-source reply_incomplete (lead's
      decision, 2026-12-05: read again; it counts as a non-progress re-proposal), or whose checked entries include a refusal (syntax, undeclared_call, unsupported_form, unlifted, type_mismatch) -- unless
      budget.reading_exhausted, when those spans go to ask.
      2C unit 20 (the ladder): a span a verdict marked reread is read (the rung below; its warrant is the verdict's code: the confirmer's
      class or the example check's finding); a clauses result that is a writer reply_incomplete is read again (with (code_reader, refused));
      and the units due (state.units_due: every span read and waiting only for its unit's confirmation) are confirmed by the same
      move, whose `units` name them (confirmation is part of read: no new move). A clauses result or a confirmer that is the unavailable
      writer is remeasure. The spans a read move names are those that need reading (the criteria above), then the due units' spans:
      not every state.reading_spans member, since a span whose reviewer abstained goes to ask, not to read (the lead's decision, 2026-12-06).
    - ask, in this order: plan.empty_target (the solver inconsistent: the brief conflicts at those histories; one line per set of
      obligations that allow no outcome, with one example input and the count of the others);
      plan.ruled_out (an obligation whose applicability only holds where a precondition says the function is never called:
      the solver inconsistent, handed back with its text); a Detective
      Residual (open intent at a survivor's input); the spans left after the reading budget; a span whose latest review
      abstained, or a unit whose confirmer abstained (no question: the run hands back with the reason "the confirmer could not decide
      whether the reading of <unit> says what the brief says"); after the reading budget a dissent's own text (confirm_acts.acts(...).text),
      an example check left undecided (its detail), or an unconfirmed unit; else the first of state.pending_questions (the highest kappa). A move built where questions.py builds one
      carries that Question; the others carry the text in residuals and the span ids in spans.
    - construct: no incumbent, no candidate, and no writer reply yet (the reply condition is added here, see the report):
      one slot per form-plan procedure, tests = tests_for(state).
    - reconstruct: a Compiled code not admitted on the candidate, or the writer reply is reply_incomplete or replied with
      missing slots. It reopens exactly the refused slots (Compiled.path) and the missing ones, as form-plan slots, and the
      Move's refusals carry (path, code, detail) of each refusal (lead's decision, 2026-12-05); after reply_incomplete only the
      first is reopened (the slot is narrowed).
    - repair_prerequisite: an observation prerequisite_failed or unreached.
    - isolate: the transition has some gained and some lost.
    - repair: a contradicted observation (matched_step names the step; when no structured rival matches, op_point's rival
      for that probe supplies it); or rung_down, lost without gained, or state.repeated. For those three the previous
      realization (the candidate's def at the owning slot, else the incumbent's) joins the exclusions and the incumbent is
      kept; when that realization is already excluded, nothing new can be excluded, and the move is hand_back. The repair
      opens only the slot of the procedure that owns the step's obligation: a slot whose path is the obligation's scope
      unit path.
    - form_move: every enrolled test passed on the incumbent, the incumbent has a form_moves.Move, and budget.form_exhausted
      is False: the first such move.
    - deliver: every enrolled test passed on the incumbent, no question with kappa > 0 pending, no constructive form move
      pending (one left when the form budget is exhausted is a named residual), every authored bound measured within_bound,
      and state.admission admitted.
    - hand_back: otherwise, with the reasons and the named residuals in residuals.
    - tests_for: for every recorded answer, the test of the chosen obligation at the question's probe (a residual's witness);
      for each rival whose rival state is refuted_by_authority, observed or unreached, and whose target is required or
      forbidden (a permitted or open obligation constrains nothing, so no test checks it), its target obligation and
      each probe of the plan's cover at which that rival fences (σ is the histories checked, so no probe outside the cover is
      enrolled); and each confirmed required or forbidden HistoryObligation at its
      witness grounding (the probe the planner makes first). Deduplicated by observer.test_id, in plan order.
    - matched_step: for a contradicted observation of the test (O, p), the first separation in plan order of a rival of O
      that separates at p, whose rival prediction at p contains the observed outcome and whose target prediction does not.
      An expression prediction contains a returned value that values.same as one of its listed values; a history
      prediction contains the outcome when its grounded expectations all hold on the observed events.
    - accepts: False when the transition has any lost (a protected obligation lost rejects the candidate, prompt 132) or its
      step is rung_down, or same_rung when last_move is repair; True otherwise, including with no incumbent.
    - same_rung after a repair (lead's decision, 2026-12-05): the transition step is same_rung and state.last_move is repair; it
      is then treated as rung_down, lost without gained and repeated are: the previous realization is excluded.
    - The owner of a HistoryObligation (lead's decision, 2026-12-05): its scope is a class or a module, so the repair and
      repair_prerequisite slots are the declared callables its history calls, in call order (a method by the class its
      receiver was constructed from; a constructor opens nothing of its own).
    - Authored bounds (lead's decision, 2026-12-05, BUILD_SPEC Lead's decisions): exceeds_bound counts as contradicted: repair,
      with a Step whose operator is "authored_bound" naming the bound's region and growth, opening the slot at the region.
      unmeasured (or no measurement yet, once there is an incumbent) is remeasure; still unmeasured when last_move was
      remeasure, it is hand_back with the named residual, never deliver.
    - Admission (lead's decision, 2026-12-05): the run loop (cli) computes state.admission for the incumbent's exact bytes on
      every step; next_move only reads it. An absent admission is a named blocker of deliver, never an admitted one.
    - The latest attempt is the candidate, else the incumbent; the base whose source is kept is the incumbent, else the
      candidate. Observations are read from the latest attempt.

UNLISTED in matched_step (lead's decision, 2026-12-05): a prediction's UNLISTED member is skipped, never read as "a value the
brief does not name", because the planner's domain of named values is private; erring toward op_point's rival is safe.
Measurements (lead's decision, 2026-12-05): state.measurements holds one (code, detail) pair per authored bound, in
state.authored order, as bank_budget.measure returns; deliver needs every code to be within_bound.

Standard library, and the package's own types.
"""

import ast
from dataclasses import dataclass

from uroboros import (budget, codes, confirm_acts, form_moves, graft, histories, observer, obligations, op_point, python_compiler,
                      restatement, review, separators, state_tests, values)
from uroboros.bank_budget import AuthoredBound
from uroboros.detective_adapter import Residual
from uroboros.evaluate import UNLISTED, Undefined, evaluate
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.operators import Generated
from uroboros.python_compiler import Slot
from uroboros.questions import Question, repair_question, triage_question
from uroboros.state import (
    Candidate,
    Confirmation,
    State,
    abstained,
    confirmation_at,
    confirmed,
    constructive_regions,
    pending_questions,
    pending_spans,
    refuted_on_incumbent,
    unconfirmed_spans,
    unit_obligations,
    units_due,
    unobserved,
)
from uroboros.terms import Lit, Op, Role, Term
from uroboros.transition import Transition

SOURCE = "controller"
READ = "read"
ASK = "ask"
CONSTRUCT = "construct"
REPAIR = "repair"
REPAIR_PREREQUISITE = "repair_prerequisite"
RECONSTRUCT = "reconstruct"
ISOLATE = "isolate"
REMEASURE = "remeasure"
FORM_MOVE = "form_move"
DELIVER = "deliver"
HAND_BACK = "hand_back"

Pair = tuple[str, str]
_REFUSALS = ("syntax", "undeclared_call", "unsupported_form", "unlifted", "type_mismatch")
_SETTLED_STATES = ("refuted_by_authority", "observed", "unreached")
_TESTED_SIGNS = ("required", "forbidden")
_REJECTING: tuple[Pair, ...] = (("comparator", "same_rung"), ("comparator", "rung_down"), ("comparator", "lost"), ("run_record", "repeated_request"))
_WITHIN_BOUND = "within_bound"


@dataclass(frozen=True)
class Step:
    operator: str
    site: str
    rival_id: str
    target: str
    rival: str
    description: str


@dataclass(frozen=True)
class Move:
    kind: str
    warrant: tuple[Pair, ...]
    step: Step | None
    slots: tuple[Slot, ...]
    tests: tuple[observer.Test, ...]
    exclusions: tuple[str, ...]
    context: tuple[str, ...]
    residuals: tuple[str, ...]
    spans: tuple[str, ...]
    question: Question | None
    form_move: form_moves.Move | None
    refusals: tuple[tuple[tuple[str, ...], str, str], ...]
    current: tuple[tuple[tuple[str, ...], str], ...] = ()
    units: tuple[str, ...] = ()

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.kind):
            raise ValueError(f"unknown controller code: {self.kind}")
        for source, code in self.warrant:
            if source != codes.DETECTIVE_PASSTHROUGH and not codes.is_code(source, code):
                raise ValueError(f"the warrant names a code the table does not hold: ({source}, {code})")


Verdict = tuple["Move | None", str]
"""What a rule returns: its move, or None with the condition that failed, in terms of the state (the episode record's reason)."""


def _no(reason: str) -> Verdict:
    return None, reason


def _yes(move: Move) -> Verdict:
    return move, ""


def _move(
    kind: str,
    warrant: tuple[Pair, ...] = (),
    *,
    step: Step | None = None,
    slots: tuple[Slot, ...] = (),
    tests: tuple[observer.Test, ...] = (),
    exclusions: tuple[str, ...] = (),
    context: tuple[str, ...] = (),
    residuals: tuple[str, ...] = (),
    spans: tuple[str, ...] = (),
    question: Question | None = None,
    form_move: form_moves.Move | None = None,
    refusals: tuple[tuple[tuple[str, ...], str, str], ...] = (),
    current: tuple[tuple[tuple[str, ...], str], ...] = (),
    units: tuple[str, ...] = (),
) -> Move:
    return Move(kind, _distinct(warrant), step, slots, tests, exclusions, context, residuals, spans, question, form_move, refusals, current,
                units)


def _distinct(items) -> tuple:
    found: list = []
    for item in items:
        if item not in found:
            found.append(item)
    return tuple(found)


# The state's own reading.

def _latest(state: State) -> Candidate | None:
    return state.candidate if state.candidate is not None else state.incumbent


def _base(state: State) -> Candidate | None:
    return state.incumbent if state.incumbent is not None else state.candidate


def _observations(state: State) -> tuple[observer.Observation, ...]:
    attempt = _latest(state)
    return () if attempt is None else attempt.observations


def _form_slots(state: State) -> tuple[Slot, ...]:
    return () if state.form_plan is None else tuple(procedure.slot for procedure in state.form_plan.procedures)


def _obligation(state: State, obligation_id: str):
    for obligation in state.obligations:
        if obligation.id == obligation_id:
            return obligation
    raise ValueError(f"no obligation {obligation_id}")


def _generated_by_rival(state: State) -> dict[str, Generated]:
    return {entry.rival.id: entry for entry in state.generated if entry.code == "generated" and entry.rival is not None}


def _probe_text(probe: separators.Probe) -> str:
    inputs = ", ".join(f"{name}={value!r}" for name, value in probe.assignment)
    return f"{'.'.join(probe.unit)}({inputs})"


def _spans_of(state: State, obligation_ids: tuple[str, ...]) -> tuple[str, ...]:
    wanted = {ob.provenance.span for ob in state.obligations if ob.id in obligation_ids and ob.provenance.span is not None}
    return tuple(span.id for span in state.brief.spans if (span.start, span.end) in wanted)


# tests_for.

def tests_for(state: State) -> tuple[observer.Test, ...]:
    found: dict[str, observer.Test] = {}
    for test in _rival_tests(state) + _witness_tests(state) + _example_tests(state) + _answered_tests(state):
        found.setdefault(test.id, test)
    return tuple(found.values())


def _rival_tests(state: State) -> tuple[observer.Test, ...]:
    if state.plan is None:
        return ()
    settled = {rival.rival_id for rival in state.rival_states if rival.code in _SETTLED_STATES}
    targets = {rival_id: entry.obligation_id for rival_id, entry in _generated_by_rival(state).items()}
    tests: list[observer.Test] = []
    for separation in state.plan.separations:
        if separation.code != "separating" or separation.rival_id not in settled:
            continue
        if separation.rival_id not in targets:
            raise ValueError(f"no generated rival {separation.rival_id} for its separation")
        target = _obligation(state, targets[separation.rival_id])
        if target.sign not in _TESTED_SIGNS or _is_input_condition(state, target):
            continue
        covered = [probe for probe in _fences(separation) if probe in state.plan.cover]
        for probe in covered:
            tests.append(_derived_test(state, probe) if probe.kind == "state" else observer.Test(observer.test_id(target, probe), target, probe))
    return tuple(tests)


def _derived_test(state: State, probe: separators.Probe, rivals: tuple[Generated, ...] | None = None) -> observer.Test:
    """The enrolled test of a probe of kind state: the history the model predicts for it (state_tests.derive), which the observer runs
    through the public calls of the class, with the probe of that history (Phase 2M, unit 12). The rivals it must separate are those whose
    separations name the probe."""
    if rivals is None:
        by_rival = _generated_by_rival(state)
        rivals = tuple(by_rival[sep.rival_id] for sep in (state.plan.separations if state.plan is not None else ())
                       if sep.code == "separating" and probe in sep.probes and sep.rival_id in by_rival)
    derived = state_tests.derive(state.brief, confirmed(state), probe.unit[:-1], probe, rivals, state.ceiling.value)
    made = derived.history_obligation
    return observer.Test(observer.test_id(made, derived.probe), made, derived.probe)


def _is_input_condition(state: State, ob: Obligation | HistoryObligation) -> bool:
    """An input condition narrows the declared inputs and is not an obligation on the code, so it generates no test
    (Rohan, 2026-12-05, "Agreed"): its rivals are questions about whether the function is called there."""
    return isinstance(ob, Obligation) and obligations.is_precondition(ob, review.input_names(state.brief, ob))


def _fences(separation: separators.Separation) -> tuple[separators.Probe, ...]:
    directions = separation.directions
    if len(directions) != len(separation.probes):
        directions = (separation.direction or "",) * len(separation.probes)
    return tuple(probe for probe, direction in zip(separation.probes, directions) if direction == "fence")


def _answered_tests(state: State) -> tuple[observer.Test, ...]:
    """The history an answer settled is a test of the chosen obligation (SEMANTIC_COMPUTER, Rival resolution), at the question's
    probe; for a residual answer, its witness probe. Only a required or forbidden confirmed obligation of the probe's kind."""
    chosen = {ob.id: ob for ob in confirmed(state) if ob.sign in _TESTED_SIGNS and not _is_input_condition(state, ob)}
    tests = []
    for obligation_id, probe in state.answered:
        ob = chosen.get(obligation_id)
        if ob is not None and probe.kind == "state" and isinstance(ob, Obligation):
            tests.append(_derived_test(state, probe, ()))
        elif ob is not None and (probe.kind == "history") == isinstance(ob, HistoryObligation):
            tests.append(observer.Test(observer.test_id(ob, probe), ob, probe))
    return tuple(tests)


def _witness_tests(state: State) -> tuple[observer.Test, ...]:
    tests = []
    for ob in confirmed(state):
        if isinstance(ob, HistoryObligation) and ob.sign in _TESTED_SIGNS:
            probe = separators.Probe(("history", ob.id), tuple(ob.grounding), "history", histories.events(ob.history))
            tests.append(observer.Test(observer.test_id(ob, probe), ob, probe))
    return tuple(tests)


def _example_tests(state: State) -> tuple[observer.Test, ...]:
    """Every compiled point example is a test at its own grounding, whether or not it separates a rival (the lead's decision,
    2026-12-06; Rohan: the worked examples are checked histories). A history example is a witness test already."""
    blocks = {(block.start, block.end) for block in state.brief.examples}
    tests = []
    for ob in confirmed(state):
        if isinstance(ob, Obligation) and ob.provenance.span in blocks and ob.sign in _TESTED_SIGNS:
            assignment = _grounding(ob.applicability)
            if assignment is not None:
                probe = separators.Probe(ob.scope.unit.path, assignment, "expression", ())
                tests.append(observer.Test(observer.test_id(ob, probe), ob, probe))
    return tuple(tests)


def _grounding(applicability: Term) -> tuple[tuple[str, object], ...] | None:
    """The inputs a point example's applicability pins, in its order: `role == literal`, alone or conjoined; None otherwise."""
    conjuncts = applicability.args if isinstance(applicability, Op) and applicability.name == "and" else (applicability,)
    pinned = []
    for conjunct in conjuncts:
        if not (isinstance(conjunct, Op) and conjunct.name == "eq" and isinstance(conjunct.args[0], Role)
                and isinstance(conjunct.args[1], Lit)):
            return None
        pinned.append((conjunct.args[0].name, conjunct.args[1].value))
    return tuple(pinned)


def _test_for(state: State, test_id: str) -> observer.Test | None:
    return next((test for test in tests_for(state) if test.id == test_id), None)


def _unpassed(state: State) -> str | None:
    """None when every enrolled test has an observation on the incumbent and all of its observations passed (absence is not a
    pass); else the first fact that says otherwise."""
    tests = tests_for(state)
    if state.incumbent is None:
        return "there is no incumbent"
    if not tests:
        return "no test is enrolled"
    for test in tests:
        seen = [o for o in state.incumbent.observations if o.test_id == test.id]
        if not seen:
            return f"test {test.id} has no observation on the incumbent"
        bad = next((o for o in seen if o.code != observer.PASSED), None)
        if bad is not None:
            return f"test {test.id} has not passed on the incumbent ({bad.code})"
    return None


def _all_enrolled_passed(state: State) -> bool:
    return _unpassed(state) is None


# accepts.

def accepts(transition: Transition, last_move: str | None) -> bool:
    """Whether a candidate replaces the incumbent: not when any obligation is lost, nor when it went down the ladder, nor
    when it stayed on the same rung after a repair (lead's decision, 2026-12-05: after same_rung the incumbent is kept)."""
    if any(code == "lost" for _oid, code in transition.changes):
        return False
    if transition.step == "same_rung" and last_move == REPAIR:
        return False
    return transition.step != "rung_down"


# 1. remeasure.

def _remeasure(state: State) -> Verdict:
    unavailable = tuple(o for o in _observations(state) if o.code == observer.UNAVAILABLE)
    spans = _unavailable_spans(state)
    units = _unavailable_units(state)
    writer = state.writer_reply is not None and state.writer_reply.code == "unavailable"
    warrant: list[Pair] = []
    if unavailable:
        warrant.append(("observer", "unavailable"))
    if writer or spans or units:
        warrant.append(("writer", "unavailable"))
    unmeasured = _unmeasured_bounds(state)
    if unmeasured and state.last_move == REMEASURE:
        return _yes(_unmeasured_hand_back(unmeasured))
    if unmeasured:
        warrant.append(("budget_measurement", "unmeasured"))
    if not warrant:
        reply = "none" if state.writer_reply is None else state.writer_reply.code
        return _no(f"no instrument faulted on the latest attempt: {len(_observations(state))} observations, none unavailable; "
                   f"writer reply {reply}; no span's reader, clauses or reviewer and no unit's confirmer was the unavailable writer; "
                   f"{len(state.authored)} authored bound(s), none unmeasured")
    ids = {o.test_id for o in unavailable}
    return _yes(_move(REMEASURE, tuple(warrant), tests=tuple(t for t in tests_for(state) if t.id in ids), spans=spans, units=units,
                      residuals=tuple(_bound_text(bound, "unmeasured") for bound in unmeasured)))


def _bound_status(state: State) -> tuple[tuple[AuthoredBound, str], ...]:
    """Each authored bound with its measurement code: state.measurements holds one (code, detail) pair per authored bound, in
    order; a bound with no pair is unmeasured. With no incumbent there is no code to measure, so there are no bounds yet."""
    if state.incumbent is None:
        return ()
    return tuple((bound, state.measurements[i][0] if i < len(state.measurements) else "unmeasured")
                 for i, bound in enumerate(state.authored))


def _unmeasured_bounds(state: State) -> tuple[AuthoredBound, ...]:
    return tuple(bound for bound, code in _bound_status(state) if code == "unmeasured")


def _bound_text(bound: AuthoredBound, code: str) -> str:
    return f"the authored bound at {'.'.join(bound.region)} (growth no larger than {bound.max_growth}) is {code}"


def _unmeasured_hand_back(unmeasured: tuple[AuthoredBound, ...]) -> Move:
    """Still unmeasured after a remeasure: hand back with the named residual, never deliver (BUILD_SPEC, Budget measurement)."""
    return _move(HAND_BACK, (("budget_measurement", "unmeasured"),),
                 residuals=tuple(_bound_text(bound, "unmeasured after a remeasure") for bound in unmeasured))


def _unavailable_spans(state: State) -> tuple[str, ...]:
    found = []
    for reading in state.readings:
        latest_review = reading.reviews[-1] if reading.reviews else None
        if (_writer_down(reading.reader) or _writer_down(latest_review) or _writer_down(reading.abstention)
                or _writer_down(reading.clauses)):
            found.append(reading.span_id)
    return tuple(found)


def _unavailable_units(state: State) -> tuple[str, ...]:
    """The units whose confirmer was the unavailable writer at the digest they have now."""
    due = tuple(dict.fromkeys(c.unit for c in state.confirmations))
    return tuple(unit for unit in due if _faulted(confirmation_at(state, unit)))


def _faulted(found: Confirmation | None) -> bool:
    return found is not None and _writer_down(found.result)


def _writer_down(result) -> bool:
    return result is not None and result.source == "writer" and result.code == "unavailable"


# 2. read.

_DONE = ("confirmed", "abstained")
_FINDINGS = ("example_check",)


def _spans_needing_reading(state: State) -> dict[str, tuple[Pair, ...]]:
    settled = {ob.provenance.span for ob in confirmed(state)}
    readings = {reading.span_id: reading for reading in state.readings}
    found: dict[str, tuple[Pair, ...]] = {}
    for span in state.brief.spans:
        reading = readings.get(span.id)
        if (span.start, span.end) in settled and not (reading is not None and reading.reread):
            continue  # a settled span is read again only when a verdict marked it so (a dissent may name a span of a confirmed unit)
        reasons = _reading_need(reading, state)
        if reasons is not None:
            found[span.id] = reasons
    return found


def _was_read(reading) -> bool:
    return reading.reader is not None or reading.code_reading is not None or reading.clauses is not None


def _reading_need(reading, state: State) -> tuple[Pair, ...] | None:
    """None when the span needs no reading; else why (no pairs when nothing has been read yet). A span a verdict marked reread needs
    reading whatever else it shows (2C unit 20): the rung below is read, and the verdict's own code is in the warrant."""
    if reading is None or not _was_read(reading):
        return ()
    pairs: list[Pair] = []
    if reading.reread:
        pairs.extend(_reread_pairs(reading, state))
    if abstained(reading):
        pairs.extend(_abstention_need(reading))
    if reading.reader is not None:
        pairs.extend(_formula_need(reading))
    if reading.clauses is not None and reading.clauses.source == "writer" and reading.clauses.code == "reply_incomplete":
        if reading.code_reading is not None and reading.code_reading.code == "refused":
            pairs.append(("code_reader", "refused"))
        pairs.append(("writer", "reply_incomplete"))
    if pairs or reading.reread:
        return _distinct(pairs)
    return None


def _formula_need(reading) -> list[Pair]:
    """The need of a formula-sourced reading, as before the ladder: a dissent, a reply_incomplete, a checker refusal."""
    pairs: list[Pair] = []
    if reading.reviews and reading.reviews[-1].source == "reviewer" and reading.reviews[-1].code == "dissent":
        pairs.append(("reviewer", "dissent"))
    if reading.reader.source == "writer" and reading.reader.code == "reply_incomplete":
        pairs.append(("writer", "reply_incomplete"))
    pairs.extend(("checker", checked.code) for checked in reading.checked if checked.code in _REFUSALS)
    return pairs


def _reread_pairs(reading, state: State) -> list[Pair]:
    """The code of the last verdict that named the span: the confirmer's class, or the example check's finding."""
    named = [c for c in state.confirmations if reading.span_id in c.spans and c.result.source in ("confirmer", *_FINDINGS)]
    return [(named[-1].result.source, named[-1].result.code)] if named else []


def _abstention_need(reading) -> list[Pair]:
    """A rung's abstention is a proposal the reviewer checks: confirmed settles the span (no need), a dissent reads it again as a
    dissent, a reviewer that abstained goes to ask (no need to read), and an abstention not checked (no verdict, or an instrument
    fault) is an abstained reader as before (at the rungs that read code, the code of that rung)."""
    verdict = reading.abstention
    if verdict is None or verdict.source != "reviewer":
        return [_abstention_pair(reading)]
    return [("reviewer", "dissent")] if verdict.code == "dissent" else []


def _abstention_pair(reading) -> Pair:
    if reading.reader is not None:
        return ("reader", "abstained")
    if reading.clauses is not None and reading.clauses.code == "abstained":
        return ("clauses", "abstained")
    return ("code_reader", "non_bearing")


def _reading_exhausted(state: State) -> bool:
    return budget.reading_exhausted(state.counters, len(unconfirmed_spans(state)))


def _unsupported_spans(state: State) -> dict[str, tuple[Pair, ...]]:
    """The spans of the obligations whose rivals were void for unsupported_query at every probe: read again (lead's decision)."""
    return {span_id: (("solver", "unsupported_query"),) for span_id in _spans_of(state, state.unsupported)}


def _due_pairs(state: State, units: tuple[str, ...]) -> list[Pair]:
    """Why a due unit is confirmed again: the code of its last verdict at the current digest (none: it was never confirmed)."""
    found = [confirmation_at(state, unit) for unit in units]
    return [(c.result.source, c.result.code) for c in found if c is not None]


def _unit_spans(state: State, units: tuple[str, ...]) -> tuple[str, ...]:
    """The pending spans of the units' obligations (the spans waiting for the units' confirmation), in the brief's order."""
    held = {ob.provenance.span for unit in units for ob in unit_obligations(state, unit)}
    waiting = set(pending_spans(state))
    return tuple(span.id for span in state.brief.spans if (span.start, span.end) in held and span.id in waiting)


def _read(state: State) -> Verdict:
    needing = {**_unsupported_spans(state), **_spans_needing_reading(state)}
    due = units_due(state)
    if not needing and not due:
        settled = len(state.brief.spans) - len(unconfirmed_spans(state))
        return _no(f"every span is confirmed or needs no reading and no unit is due: {settled} of {len(state.brief.spans)} spans "
                   f"confirmed, none refused, abstained, dissented or unsupported")
    if _reading_exhausted(state):
        return _no(f"the reading budget is exhausted ({state.counters.reading} non-progress re-reads, "
                   f"{len(unconfirmed_spans(state))} unconfirmed span(s)); {len(needing)} span(s) needing reading and {len(due)} unit(s) "
                   f"due go to ask")
    spans = tuple(dict.fromkeys((*needing, *_unit_spans(state, due))))
    warrant = tuple(pair for pairs in needing.values() for pair in pairs) + tuple(_due_pairs(state, due))
    return _yes(_move(READ, warrant, spans=spans, units=due))


# 3. ask.

def _ask(state: State) -> Verdict:
    reasons: list[str] = []
    for rule in (_ask_repair, _ask_conflict, _ask_ruled_out, _ask_residual, _ask_unread, _ask_abstained, _ask_question):
        move, reason = rule(state)
        if move is not None:
            return _yes(move)
        reasons.append(reason)
    return _no("; ".join(reasons))


def _ask_repair(state: State) -> Verdict:
    """A collision with a repair is asked its one repair question at the witness in R (Phase 2S, unit 6). A collision with no
    repair is _ask_conflict, which run hands back. DOF-zero regions are never asked: no rule reads them."""
    if not state.repairs:
        return _no("no collision has a repair: no pinning premise names one")
    repair = state.repairs[0]
    question = repair_question(repair, state.brief, state.obligations, state.ceiling.value)
    return _yes(_move(ASK, (("partition", "collision"),), question=question, spans=_spans_of(state, repair.group)))


def _ask_conflict(state: State) -> Verdict:
    """One line per set of obligations that allow no outcome, not one per input (the lead's decision): the sentences of
    the set, one example input, and how many other inputs conflict. The full list stays in the run record."""
    if state.plan is None:
        return _no("no conflict: there is no plan yet")
    if not state.plan.empty_target:
        return _no("no conflict: no obligations allow no outcome at any probe")
    groups: dict[tuple[str, ...], list[separators.Probe]] = {}
    for probe, ids in state.plan.empty_target:
        groups.setdefault(tuple(ids), []).append(probe)
    texts = tuple(_conflict_text(state, ids, probes) for ids, probes in groups.items())
    spans = _distinct(span for ids in groups for span in _spans_of(state, ids))
    return _yes(_move(ASK, (("solver", "inconsistent"),), residuals=texts, spans=spans))


def _conflict_text(state: State, ids: tuple[str, ...], probes: list[separators.Probe]) -> str:
    others = len(probes) - 1
    more = "" if not others else f" and {others} other input{'s' if others > 1 else ''}"
    sentences = ", ".join(_sentence(state, obligation_id) for obligation_id in ids)
    return f"the brief conflicts: the obligations {sentences} allow no outcome at {_probe_text(probes[0])}{more}"


def _ask_ruled_out(state: State) -> Verdict:
    """An obligation whose applicability only holds where a precondition says the function is never called (Rohan,
    2026-12-05, "Agreed, yes"): a conflict between the two, handed back like any brief conflict."""
    if state.plan is None or not state.plan.ruled_out:
        return _no("no obligation is ruled out by a precondition")
    by_id = {ob.id: ob for ob in state.obligations}
    texts = tuple(
        f"{_sentence(state, obligation_id)} applies only where {_sentence(state, precondition_id)} says "
        f"{by_id[obligation_id].scope.unit.path[-1]} is never called"
        for obligation_id, precondition_id in state.plan.ruled_out
    )
    spans = _distinct(span for pair in state.plan.ruled_out for span in _spans_of(state, pair))
    return _yes(_move(ASK, (("solver", "inconsistent"),), residuals=texts, spans=spans))


def _sentence(state: State, obligation_id: str) -> str:
    """The brief's own sentence the obligation came from, quoted, its id in brackets after it for the record."""
    ob = next((o for o in state.obligations if o.id == obligation_id), None)
    span = None if ob is None else next((s for s in state.brief.spans if (s.start, s.end) == ob.provenance.span), None)
    return f'"{span.text}" [{obligation_id}]' if span is not None else f"[{obligation_id}]"


def _ask_residual(state: State) -> Verdict:
    """A negative residual is asked its triage question, the first one's (Phase 2S, unit 6); a positive one carries no question
    here, and run asks it as residual_question."""
    if not state.residuals:
        return _no("no Detective residual is open")
    texts = tuple(_residual_text(residual) for residual in state.residuals)
    warrant = tuple(_residual_warrant(state, residual) for residual in state.residuals)
    negatives = [residual for residual in state.residuals if residual.sign == "negative"]
    question = triage_question(negatives[0], state.brief) if negatives else None
    return _yes(_move(ASK, warrant, residuals=texts, question=question))


def _residual_text(residual: Residual) -> str:
    """A negative residual's output is a perturbed output (Phase 2S, unit 6); a positive one's is a mutant."""
    mutant = "a perturbed output" if residual.sign == "negative" else "a mutant"
    return (f"no obligation speaks at {_probe_text(residual.probe)}: the original gives {residual.original}, "
            f"{mutant} gives {residual.mutant}")


def _residual_warrant(state: State, residual: Residual) -> Pair:
    base = _base(state)
    standings = () if base is None else base.standings
    meaning = next((s.exit_meaning for s in standings if s.function == residual.function), "")
    return (codes.DETECTIVE_PASSTHROUGH, meaning)


def _ask_unread(state: State) -> Verdict:
    needing = _spans_needing_reading(state)
    due = units_due(state)
    if not needing and not due:
        return _no("no span is left unconfirmed and no unit is due")
    if not _reading_exhausted(state):
        return _no(f"the reading budget is not exhausted ({state.counters.reading} non-progress re-reads)")
    said = {span_id: text for span_id, text in ((span_id, _verdict_text(state, span_id)) for span_id in needing) if text is not None}
    texts = tuple(dict.fromkeys(said.get(span_id, f"span {span_id}: not confirmed within the reading budget") for span_id in needing))
    texts += tuple(_unit_text(state, unit) for unit in due)
    warrant = tuple(pair for pairs in needing.values() for pair in pairs) + tuple(_due_pairs(state, due))
    spans = tuple(dict.fromkeys((*needing, *_unit_spans(state, due))))
    return _yes(_move(ASK, warrant, residuals=texts, spans=spans))


def _verdict_text(state: State, span_id: str) -> str | None:
    """What the last verdict at the unit's current digest that sent the span down says (2C unit 20, rule 4): a dissent's own text
    (confirm_acts), an example check's detail; None when no verdict names it."""
    named = [c for c in state.confirmations if span_id in c.spans and confirmation_at(state, c.unit) is c]
    if not named:
        return None
    last = named[-1]
    if last.result.source == "confirmer":
        return confirm_acts.acts(last.result, state.brief, unit_obligations(state, last.unit)).text
    return f"unit {last.unit}: {last.result.reason}"


def _unit_text(state: State, unit: str) -> str:
    """A unit the reading budget ended on without a confirmation: an example check left undecided names its residual."""
    last = confirmation_at(state, unit)
    if last is not None and last.result.source in _FINDINGS:
        return f"unit {unit}: {last.result.reason}"
    return f"unit {unit}: not confirmed within the reading budget"


def _ask_abstained(state: State) -> Verdict:
    settled = {ob.provenance.span for ob in confirmed(state)}
    spans = {span.id: (span.start, span.end) for span in state.brief.spans}
    found: list[str] = []
    texts: list[str] = []
    for reading in state.readings:
        if spans.get(reading.span_id) in settled:
            continue
        if reading.reviews and reading.reviews[-1].source == "reviewer" and reading.reviews[-1].code == "abstained":
            found.append(reading.span_id)
            texts.append(f"span {reading.span_id}: the reviewer abstained; the proposal stays proposed")
        elif _abstention_undecided(reading):
            found.append(reading.span_id)
            texts.append(f"span {reading.span_id}: the reviewer abstained on the reader's abstention; the span stays unsettled")
    warrant: list[Pair] = [("reviewer", "abstained")] if found else []
    units = _abstained_units(state)
    texts.extend(f"the confirmer could not decide whether the reading of {unit} says what the brief says" for unit in units)
    found.extend(_unit_spans(state, units))
    warrant.extend(("confirmer", "abstained") for _ in units)
    if not texts:
        return _no("no reviewer abstained on an unconfirmed span and no confirmer abstained on a unit")
    return _yes(_move(ASK, tuple(warrant), residuals=tuple(texts), spans=tuple(dict.fromkeys(found))))


def _abstained_units(state: State) -> tuple[str, ...]:
    """The units whose last Confirmation at the digest they have now is the confirmer's abstention."""
    units = dict.fromkeys(c.unit for c in state.confirmations)
    found = (confirmation_at(state, unit) for unit in units)
    return tuple(c.unit for c in found if c is not None and (c.result.source, c.result.code) == ("confirmer", "abstained")
                 and any(ob.status == "proposed" for ob in unit_obligations(state, c.unit)))


def _abstention_undecided(reading) -> bool:
    verdict = reading.abstention
    return (abstained(reading) and verdict is not None and (verdict.source, verdict.code) == ("reviewer", "abstained"))


def _ask_question(state: State) -> Verdict:
    pending = pending_questions(state)
    if not pending:
        return _no(f"no question has kappa > 0 ({len(state.questions)} question(s) held)")
    return _yes(_move(ASK, (("resolvers", "pending_teacher"),), question=pending[0]))


# Source text of the procedures.

def _definitions(source: str, module: str) -> dict[tuple[str, ...], tuple[str, str]]:
    """Path -> (realization key, def text) of each procedure of the source."""
    found = {}
    for path, node in graft.procedures(source, module).items():
        text = ast.get_source_segment(source, node)
        if text is None:
            raise ValueError(f"the def at {'.'.join(path)} has no source text")
        found[path] = (python_compiler.realization_key(node), text)
    return found


def _context(state: State, opened: tuple[Slot, ...]) -> tuple[str, ...]:
    """The kept source of every procedure the move does not open."""
    base = _base(state)
    if base is None:
        return ()
    taken = {slot.path for slot in opened}
    module = state.brief.declarations.module
    return tuple(text for path, (_key, text) in _definitions(base.source, module).items() if path not in taken)


def _current(state: State, opened: tuple[Slot, ...]) -> tuple[tuple[tuple[str, ...], str], ...]:
    """The kept def text of each opened slot the kept source defines (lead's decision, 2026-12-05)."""
    base = _base(state)
    if base is None:
        return ()
    defined = _definitions(base.source, state.brief.declarations.module)
    return tuple((slot.path, defined[slot.path][1]) for slot in opened if slot.path in defined)


Excluded = tuple[tuple[str, str], ...]


def _exclusions(state: State, extra: Excluded = ()) -> tuple[str, ...]:
    """The def text of each excluded realization (lead's decision, 2026-12-05: state.excluded holds (realization key, def
    source), so a move always carries the text), the new ones after the held ones, each realization once."""
    seen: dict[str, str] = {}
    for key, text in state.excluded + extra:
        seen.setdefault(key, text)
    return tuple(seen.values())


def _excluded_keys(state: State) -> frozenset[str]:
    return frozenset(key for key, _text in state.excluded)


def _owning_slots(state: State, obligation_ids: tuple[str, ...]) -> tuple[Slot, ...]:
    """The slots that own the obligations (lead's decision, 2026-12-05): an expression obligation's scope unit path; a
    HistoryObligation's scope is a class or a module, so its owners are the declared callables its history calls, in call
    order. Each path is listed once, in the order found."""
    paths: list[tuple[str, ...]] = []
    for oid in obligation_ids:
        obligation = next((ob for ob in state.obligations if ob.id == oid), None) or _derived_obligation(state, oid)
        found = _history_callees(state, obligation) if isinstance(obligation, HistoryObligation) else (tuple(obligation.scope.unit.path),)
        paths.extend(path for path in found if path not in paths)
    slots = _form_slots(state)
    return _with_init(state, tuple(slot for path in paths for slot in slots if slot.path == path))


def _derived_obligation(state: State, obligation_id: str):
    """The history derived for a state probe (state_tests.derive) that an enrolled test runs: it is no obligation of the State, and its
    owners are the callables its calls name."""
    for test in tests_for(state):
        if test.obligation.id == obligation_id:
            return test.obligation
    raise ValueError(f"no obligation {obligation_id}")


def _with_init(state: State, opened: tuple[Slot, ...]) -> tuple[Slot, ...]:
    """When a method of a class with no declared __init__ is opened, that class's __init__(self) slot is opened too, first."""
    inits = {slot.path[:2]: slot for slot in _form_slots(state) if len(slot.path) == 3 and slot.path[2] == "__init__"}
    added: list[Slot] = []
    for slot in opened:
        init = inits.get(slot.path[:2]) if len(slot.path) == 3 and slot.path[2] != "__init__" else None
        if init is not None and init not in opened and init not in added:
            added.append(init)
    return tuple(added) + opened


def _history_callees(state: State, obligation: HistoryObligation) -> tuple[tuple[str, ...], ...]:
    """The path of each function or method a history calls, in call order. A method is named by the class its receiver was
    constructed from; a constructor call (a class) names no callable of its own."""
    module = state.brief.declarations.module
    made = {call.result: call.name for call in obligation.history.calls if call.receiver is None and call.result is not None}
    paths = []
    for call in obligation.history.calls:
        if call.receiver is None:
            paths.append((module, call.name))
        elif call.receiver in made:
            paths.append((module, made[call.receiver], call.name))
    return tuple(paths)


# 4. construct.

def _construct(state: State) -> Verdict:
    if state.incumbent is not None:
        return _no("an incumbent exists")
    if state.candidate is not None:
        return _no("a candidate exists")
    if state.writer_reply is not None:
        return _no(f"the writer has already replied ({state.writer_reply.code})")
    if state.form_plan is None:
        return _no("there is no form plan")
    warrant = tuple(("form_planner", procedure.code) for procedure in state.form_plan.procedures)
    return _yes(_move(CONSTRUCT, warrant, slots=_form_slots(state), tests=tests_for(state)))


# 5. reconstruct.

def _reconstruct(state: State) -> Verdict:
    refusals = _refusals(state)
    reply = state.writer_reply
    incomplete = reply is not None and reply.code == "reply_incomplete"
    missing = set(reply.missing) if reply is not None else set()
    if not (refusals or incomplete or missing):
        shown = "none" if reply is None else reply.code
        return _no(f"the compiler refused no slot ({len(state.candidate.compiled) if state.candidate else 0} compiled), "
                   f"the writer reply is {shown} and left no slot missing")
    wanted = {path for path, _code, _detail in refusals} | missing
    slots = tuple(slot for slot in _form_slots(state) if slot.path in wanted)
    if not slots:
        return _no("the refused or missing slots match no slot of the form plan")
    warrant = [("compiler", code) for _path, code, _detail in refusals]
    if incomplete:
        slots = _narrowed(state, slots)
        warrant.append(("writer", "reply_incomplete"))
    elif missing:
        warrant.append(("writer", "replied"))
    if not incomplete:
        slots = _not_init_alone(state, slots)
    return _yes(_move(RECONSTRUCT, tuple(warrant), slots=slots, tests=tests_for(state), exclusions=_exclusions(state),
                      context=_context(state, slots), refusals=refusals, current=_current(state, slots)))


def _narrowed(state: State, slots: tuple[Slot, ...]) -> tuple[Slot, ...]:
    """The first slot; an __init__ is never narrowed to alone but together with the first method of its class, so the writer has a
    method to write state for (the lead's decision, 2026-12-05)."""
    first = slots[0]
    if len(first.path) != 3 or first.path[2] != "__init__":
        return (first,)
    methods = [s for s in _form_slots(state) if s.path[:2] == first.path[:2] and len(s.path) == 3 and s.path[2] != "__init__"]
    wanted = [s for s in methods if s in slots]
    return (first,) + tuple((wanted or methods)[:1])


def _not_init_alone(state: State, slots: tuple[Slot, ...]) -> tuple[Slot, ...]:
    """A reconstruct never opens a class's __init__ without a method of that class: when none of its methods is among the slots,
    the first method of the class is opened with it (the lead's decision, 2026-12-05, as for narrowing)."""
    extra: list[Slot] = []
    for slot in slots:
        if len(slot.path) != 3 or slot.path[2] != "__init__":
            continue
        if any(s.path[:2] == slot.path[:2] and s.path[2] != "__init__" for s in slots if len(s.path) == 3):
            continue
        methods = [s for s in _form_slots(state) if s.path[:2] == slot.path[:2] and len(s.path) == 3 and s.path[2] != "__init__"]
        extra.extend(methods[:1])
    return slots + tuple(extra)


def _refusals(state: State) -> tuple[tuple[tuple[str, ...], str, str], ...]:
    """(slot path, code, detail) of each reply the compiler refused, so the writer sees why (lead's decision, 2026-12-05)."""
    if state.candidate is None:
        return ()
    return tuple((c.path, c.code, c.detail) for c in state.candidate.compiled if c.code != "admitted")


# 6. repair_prerequisite.

def _repeat(state: State) -> Verdict:
    """A repeated request forces a different move whatever the move kind (prompt 235): the rejecting repair with the
    candidate's realization excluded, or hand_back when nothing new can be excluded."""
    if not state.repeated:
        return _no("the last request was not a repeat of an earlier one with the state unchanged")
    found = _repair_step(state)
    if found is not None and found[1]:
        return _yes(_repair_rejecting(state, _repair_triggers(state), found[0], found[1]))
    return _yes(_move(HAND_BACK, (("run_record", "repeated_request"),),
                      residuals=("repeated request with nothing new to exclude",) + _named_residuals(state)))


def _rejection_status(state: State) -> tuple[bool, str]:
    """Whether the candidate is rejected by the ladder and is not an isolate case (gained and lost together), and the fact that
    decides it."""
    transition = state.transition
    if transition is None:
        return False, "no candidate was compared with the incumbent (there is no transition)"
    if state.candidate is None:
        return False, "there is no candidate"
    if accepts(transition, state.last_move):
        return False, f"the candidate's transition (step {transition.step}) is accepted"
    codes_seen = {code for _oid, code in transition.changes}
    if {"gained", "lost"} <= codes_seen:
        return False, "the candidate gained and lost obligations together, which isolate takes"
    return True, f"the candidate's transition (step {transition.step}) is rejected"


def _rejected(state: State) -> bool:
    return _rejection_status(state)[0]


def _rejection(state: State) -> Verdict:
    """A rejected candidate outranks a prerequisite repair (lead's decision): the ladder path runs, the previous realization
    excluded, or hand_back when nothing new can be excluded."""
    rejected, why = _rejection_status(state)
    return _repair(state) if rejected else _no(why)


def _repair_prerequisite(state: State) -> Verdict:
    if _rejected(state):
        return _no("a rejected candidate is repaired first (rejection)")
    failing = tuple(o for o in _observations(state) if o.code in (observer.PREREQUISITE_FAILED, observer.UNREACHED))
    if not failing:
        return _no(f"no observation of the latest attempt is prerequisite_failed or unreached ({len(_observations(state))} observations)")
    slots = _owning_slots(state, tuple(o.obligation_id for o in failing))
    if not slots:
        return _no("a prerequisite failed, but no procedure owns the failing obligations")
    ids = {o.test_id for o in failing}
    return _yes(_move(REPAIR_PREREQUISITE, tuple(("observer", o.code) for o in failing), slots=slots,
                      tests=tuple(t for t in tests_for(state) if t.id in ids), exclusions=_exclusions(state),
                      context=_context(state, slots), current=_current(state, slots)))


# 7. isolate.

def _isolate(state: State) -> Verdict:
    transition = state.transition
    if transition is None or state.incumbent is None or state.candidate is None:
        return _no("there is no incumbent and rejected candidate with a transition to isolate")
    changes = {code for _oid, code in transition.changes}
    if not {"gained", "lost"} <= changes:
        return _no(f"the transition's changes are {sorted(changes) or 'none'}, not both gained and lost")
    module = state.brief.declarations.module
    edited = set(graft.changed(state.incumbent.source, state.candidate.source, module))
    slots = _with_init(state, tuple(slot for slot in _form_slots(state) if slot.path in edited))
    return _yes(_move(ISOLATE, (("comparator", "gained"), ("comparator", "lost")), slots=slots, tests=tests_for(state),
                      current=_current(state, slots)))


# 8. repair.

def _repair_triggers(state: State) -> tuple[Pair, ...]:
    triggers: list[Pair] = []
    if any(o.code == observer.CONTRADICTED for o in _observations(state)):
        triggers.append(("observer", "contradicted"))
    if _exceeded_bounds(state):
        triggers.append(("budget_measurement", "exceeds_bound"))
    triggers.extend(_ladder_triggers(state.transition, state.last_move))
    if state.repeated:
        triggers.append(("run_record", "repeated_request"))
    return tuple(triggers)


def _ladder_triggers(transition: Transition | None, last_move: str | None) -> tuple[Pair, ...]:
    if transition is None:
        return ()
    codes_seen = {code for _oid, code in transition.changes}
    found: list[Pair] = []
    if transition.step == "same_rung" and last_move == REPAIR:
        found.append(("comparator", "same_rung"))
    if transition.step == "rung_down":
        found.append(("comparator", "rung_down"))
    if "lost" in codes_seen and "gained" not in codes_seen:
        found.append(("comparator", "lost"))
    return tuple(found)


def _repair(state: State) -> Verdict:
    triggers = _repair_triggers(state)
    if not triggers:
        step_code = "none" if state.transition is None else state.transition.step
        return _no(f"nothing calls for a repair: no observation contradicted ({len(_observations(state))} observations), "
                   f"no authored bound exceeded, no rejecting transition (step {step_code}), no repeated request")
    found = _repair_step(state)
    named = ", ".join(f"{source} {code}" for source, code in triggers)
    if found is None:
        return _no(f"a repair is called for ({named}), but no step can be named")
    step, slots = found
    if not slots:
        return _no(f"a repair is called for ({named}), but no procedure owns the step")
    if not any(trigger in _REJECTING for trigger in triggers):
        return _yes(_move(REPAIR, triggers, step=step, slots=slots, tests=tests_for(state), exclusions=_exclusions(state),
                          context=_context(state, slots), current=_current(state, slots)))
    return _yes(_repair_rejecting(state, triggers, step, slots))


def _repair_rejecting(state: State, triggers: tuple[Pair, ...], step: Step, slots: tuple[Slot, ...]) -> Move:
    """A rejected candidate: the incumbent is kept, the previous realization is excluded; none new to exclude is hand_back."""
    held = _excluded_keys(state)
    fresh = tuple((key, text) for key, text in _previous_defs(state, slots) if key not in held)
    if not fresh:
        return _move(HAND_BACK, triggers, step=step, residuals=("nothing new can be excluded: the previous realization is "
                                                               "already excluded, or none is held",) + _named_residuals(state))
    return _move(REPAIR, triggers, step=step, slots=slots, tests=tests_for(state), exclusions=_exclusions(state, fresh),
                 context=_context(state, slots), current=_current(state, slots))


def _previous_defs(state: State, slots: tuple[Slot, ...]) -> Excluded:
    """The (realization key, def text) of the owning slots' defs: the candidate's, else the incumbent's."""
    module = state.brief.declarations.module
    for attempt in (state.candidate, state.incumbent):
        if attempt is None:
            continue
        held = _definitions(attempt.source, module)
        found = tuple(held[slot.path] for slot in slots if slot.path in held)
        if found:
            return found
    return ()


def _repair_step(state: State) -> tuple[Step, tuple[Slot, ...]] | None:
    """The step and the slots that own it: the first contradicted observation, of the latest attempt and then of the
    incumbent, that matched_step or op_point's rival can name, with the slots of its obligation; else an exceeded authored
    bound (lead's decision, 2026-12-05: exceeds_bound counts as contradicted), with the slot at its region."""
    attempts = _distinct(a for a in (_latest(state), state.incumbent) if a is not None)
    for attempt in attempts:
        for observation in attempt.observations:
            if observation.code != observer.CONTRADICTED:
                continue
            step = matched_step(state, observation) or _point_step(state, observation)
            if step is not None:
                return step, _owning_slots(state, (observation.obligation_id,))
    return _bound_step(state)


def _exceeded_bounds(state: State) -> tuple[AuthoredBound, ...]:
    return tuple(bound for bound, code in _bound_status(state) if code == "exceeds_bound")


def _bound_step(state: State) -> tuple[Step, tuple[Slot, ...]] | None:
    exceeded = _exceeded_bounds(state)
    if not exceeded:
        return None
    bound = exceeded[0]
    index = state.authored.index(bound)
    region = ".".join(bound.region)
    step = Step("authored_bound", region, f"bound:{region}", f"growth no larger than {bound.max_growth}",
                f"measured: {state.measurements[index][1]}",
                f"the authored performance bound at {region} (growth no larger than {bound.max_growth}) is exceeded")
    return step, _with_init(state, tuple(slot for slot in _form_slots(state) if slot.path == tuple(bound.region)))


# matched_step.

def matched_step(state: State, observation: observer.Observation) -> Step | None:
    test = _test_for(state, observation.test_id)
    if test is None or state.plan is None:
        return None
    generated = _generated_by_rival(state)
    for separation in state.plan.separations:
        entry = generated.get(separation.rival_id)
        if separation.code != "separating" or entry is None or entry.obligation_id != test.obligation.id:
            continue
        index = _probe_index(separation, test)
        if index is None:
            continue
        if _contains(test, observation, separation.rival[index]) and not _contains(test, observation, separation.target[index]):
            return _step(state, entry)
    return None


def _probe_index(separation: separators.Separation, test: observer.Test) -> int | None:
    for index, probe in enumerate(separation.probes):
        if observer.test_id(test.obligation, probe) == test.id:
            return index
    return None


def _contains(test: observer.Test, observation: observer.Observation, prediction: separators.Prediction) -> bool:
    if isinstance(test.obligation, HistoryObligation):
        return _history_holds(test.obligation, test.probe, observation, prediction)
    return _value_allowed(observation, prediction)


def _value_allowed(observation: observer.Observation, prediction: separators.Prediction) -> bool:
    """An expression prediction contains a returned value the same as one of its listed values. UNLISTED is not read: the
    planner's domain of named values is private, so a value is never taken as 'not named'."""
    if not observation.events:
        return False
    event = observation.events[0]
    if event.channel != "return" or not event.literal:
        return False
    return any(_same(event.value, listed) for listed in prediction.allowed if listed is not UNLISTED)


def _same(left: object, right: object) -> bool:
    try:
        return values.same(left, right)
    except ValueError:
        return False


def _history_holds(obligation: HistoryObligation, probe: separators.Probe, observation: observer.Observation,
                   prediction: separators.Prediction) -> bool:
    """Every grounded expectation of the prediction holds on the observed events; a prediction with none holds nothing."""
    if not prediction.expects:
        return False
    by_event = {event.event: event for event in observation.events}
    role_of = {event: role for role, event in histories.bound_at(obligation.history).items()}
    return all(_expect_holds(expect, by_event, observation.events, role_of, probe) for expect in prediction.expects)


def _expect_holds(expect: histories.Expect, by_event: dict, events, role_of: dict, probe: separators.Probe) -> bool:
    event = by_event.get(expect.event)
    if event is None:
        return False
    if expect.kind == "raise":
        return event.channel == "raise" and event.value == expect.exception
    env = _env_at(events, role_of, probe, expect.event)
    if expect.kind == "return":
        wanted = evaluate(expect.term, env)
        return event.channel == "return" and event.literal and not isinstance(wanted, Undefined) and _same(event.value, wanted)
    return evaluate(expect.term, env) is True


def _env_at(events, role_of: dict, probe: separators.Probe, event_name: str) -> dict:
    env = dict(probe.assignment)
    for event in events:
        if event.channel == "return" and event.literal and event.event in role_of:
            env[role_of[event.event]] = event.value
        if event.event == event_name:
            break
    return env


def _step(state: State, entry: Generated) -> Step:
    rival = entry.rival
    if rival is None:
        raise ValueError("a step needs a generated rival")
    if not isinstance(rival.rival, (Obligation, HistoryObligation)):
        raise ValueError(f"the rival {rival.id} is not an obligation")
    target = _obligation(state, entry.obligation_id)
    return Step(rival.operator, rival.site, rival.id,
                review.render_proposal(target, review.input_names(state.brief, target)),
                review.render_proposal(rival.rival, review.input_names(state.brief, rival.rival)), rival.description)


def _point_step(state: State, observation: observer.Observation) -> Step | None:
    """op_point's rival at the observation's input: every changed outcome on a grounded history matches some rival. For an
    expression test, the point rival at the probe's input. For a history test (lead's decision, 2026-12-05), the point rival
    at the first violated expectation, site point/<event>/<index>."""
    test = _test_for(state, observation.test_id)
    if test is None:
        return None
    site = _violated_site(test, observation)
    if test.probe.kind != "expression" and site is None:
        return None
    for entry in op_point.point_rivals((test.obligation,), (test.probe,), state.brief):
        if entry.code == "generated" and entry.rival is not None and (site is None or entry.rival.site == site):
            return _step(state, entry)
    return None


def _violated_site(test: observer.Test, observation: observer.Observation) -> str | None:
    if not isinstance(test.obligation, HistoryObligation) or not observation.violated:
        return None
    index = observation.violated[0]
    return f"point/{test.obligation.history.expects[index].event}/{index}"


# 9. form_move.

def _form_move(state: State) -> Verdict:
    incumbent = state.incumbent
    if incumbent is None:
        return _no("there is no incumbent")
    if not incumbent.moves:
        return _no("the incumbent has no form move")
    if _form_exhausted(state):
        return _no(f"the form budget is exhausted ({state.counters.form} non-progress form moves, "
                   f"{constructive_regions(state)} constructive region(s))")
    unpassed = _unpassed(state)
    if unpassed is not None:
        return _no(f"form waits for the tests: {unpassed}")
    chosen = incumbent.moves[0]
    region = tuple(chosen.region)
    slots = _with_init(state, tuple(slot for slot in _form_slots(state) if slot.path[: len(region)] == region))
    return _yes(_move(FORM_MOVE, (("form_controller", "constructive"),), slots=slots, tests=tests_for(state),
                      exclusions=_exclusions(state), context=_context(state, slots), form_move=chosen,
                      current=_current(state, slots)))


def _form_exhausted(state: State) -> bool:
    return budget.form_exhausted(state.counters, constructive_regions(state))


# 10. deliver.

def _delivery_blockers(state: State) -> tuple[str, ...]:
    """The conditions of deliver that are not met; deliver is eligible when there are none."""
    blockers: list[str] = []
    if not _all_enrolled_passed(state):
        blockers.append("an enrolled test has not passed on the incumbent")
    if pending_questions(state):
        blockers.append("a question with kappa > 0 is pending")
    if _pending_form_moves(state):
        blockers.append("a constructive form move is pending")
    blockers.extend(_bound_blockers(state))
    blockers.extend(f"unobserved: {method} changes {role}; no observer method reads it, so no test can check the effect the brief states"
                    for method, role in unobserved(state, known_only=True))
    blockers.extend(_admission_blockers(state))
    return tuple(blockers)


def _pending_form_moves(state: State) -> tuple[form_moves.Move, ...]:
    if state.incumbent is None or _form_exhausted(state):
        return ()
    return state.incumbent.moves


def _bound_blockers(state: State) -> tuple[str, ...]:
    return tuple(_bound_text(bound, code) for bound, code in _bound_status(state) if code != _WITHIN_BOUND)


def _admission_blockers(state: State) -> tuple[str, ...]:
    if state.admission is None:
        return ("admission has not been made for the incumbent",)
    if state.admission.code != "admitted":
        return tuple(f"admission withheld: {reason}" for reason in state.admission.reasons) or ("admission withheld",)
    return ()


def _deliver(state: State) -> Verdict:
    blockers = _delivery_blockers(state)
    if blockers:
        unpassed = _unpassed(state)
        detail = tuple(f"{text} ({unpassed})" if text.startswith("an enrolled test") and unpassed else text for text in blockers)
        return _no("; ".join(detail))
    return _yes(_move(DELIVER, (("admission", "admitted"),), residuals=_named_residuals(state)))


def _named_residuals(state: State) -> tuple[str, ...]:
    """What is carried unsettled: ambiguous form verdicts, form moves left by the budget, bounded and unseparated rivals,
    and operators that were unsupported or bounded."""
    found: list[str] = []
    if state.incumbent is not None:
        found.extend(f"form: {v.family} at {'.'.join(v.region)} is ambiguous: {v.detail}"
                     for v in state.incumbent.verdicts if v.code == "ambiguous")
        if _form_exhausted(state):
            found.extend(f"form move not carried out (form budget exhausted): {m.family} at {'.'.join(m.region)}"
                         for m in state.incumbent.moves)
    if state.plan is not None:
        found.extend(f"bounded: rival {rival_id} may need more histories than sigma counts" for rival_id in state.plan.uncovered)
    found.extend(f"rival {r.rival_id}: {r.code}: {r.detail}" for r in state.rival_states if r.code in ("bounded", "no_separator"))
    found.extend(f"unsupported_query: {obligation_id}" for obligation_id in state.unsupported)
    found.extend(_resolved_text(s) for s in state.survivors if s.fate == "resolved_by_person")
    found.extend(f"survivor {'.'.join(s.function)} {s.mutant_id}: Detective gave a witness the declarations cannot express"
                 for s in state.survivors if s.fate == "witness_inexpressible")
    if state.plan is not None:
        found.extend(f"not decided whether {_sentence(state, obligation_id)} is ruled out: the probe enumeration was cut "
                     "by the ceiling" for obligation_id in state.plan.ruled_out_undecided)
    found.extend(f"{g.operator} at {g.obligation_id}: {g.code}: {g.detail}" for g in state.generated
                 if g.code in ("unsupported", "bounded"))
    found.extend(f"partition: bounded at {_probe_text(region.probe)} ({region.detail})"
                 for region in state.partition.regions if region.code == "bounded")
    return tuple(found)


def _resolved_text(fate) -> str:
    witness = ", ".join(f"{name}={value!r}" for name, value in fate.witness or ())
    return f"{'.'.join(fate.function)} at {witness}: the chosen behaviour (the candidate's) is not expressible as an obligation"


# 11. hand_back.

def _construction_budget(state: State) -> tuple[bool, str]:
    """Whether the construction budget is exhausted, with the counts that say so."""
    if state.plan is None:
        return False, "there is no plan, so no sigma remaining"
    remaining, _exact = budget.sigma_remaining(state.plan, refuted_on_incumbent(state), state.ceiling.value)
    exhausted = budget.construction_exhausted(state.counters, remaining)
    return exhausted, f"{state.counters.construction} consecutive non-progress attempts against sigma remaining {remaining}"


def _construction_exhausted(state: State) -> bool:
    return _construction_budget(state)[0]


def _hand_back(state: State) -> Move:
    warrant: list[Pair] = []
    reasons: list[str] = []
    if state.admission is not None and state.admission.code == "withheld":
        warrant.append(("admission", "withheld"))
    if _construction_exhausted(state):
        reasons.append(f"construction is exhausted: {state.counters.construction} consecutive non-progress attempts")
    triggers = _repair_triggers(state)
    if triggers:
        warrant.extend(triggers)
        reasons.append("a repair is called for, but no step and owning procedure can be named")
    if _prerequisite_failures(state):
        reasons.append("a prerequisite failed, but no owning procedure can be named")
    reasons.extend(_delivery_blockers(state))
    return _move(HAND_BACK, tuple(warrant), residuals=tuple(reasons or ["no move is eligible"]) + _named_residuals(state))


def _prerequisite_failures(state: State) -> bool:
    return any(o.code in (observer.PREREQUISITE_FAILED, observer.UNREACHED) for o in _observations(state))


# The order.

def _construction_stop(state: State) -> Verdict:
    """The run reaches its boundary when a budget is exhausted (SEMANTIC_COMPUTER, the controller's moves; lead's decision,
    2026-12-05): with the construction budget exhausted, a move of the construction phase (reconstruct, repair_prerequisite,
    isolate, repair) is hand_back instead. Reading and asking have their own budgets; form_move and deliver are not preempted."""
    exhausted, counts = _construction_budget(state)
    if not exhausted:
        return _no(f"the construction budget is not exhausted ({counts})")
    if any(rule(state)[0] is not None for rule in _CONSTRUCTION_PHASE):
        return _yes(_hand_back(state))
    return _no(f"the construction budget is exhausted ({counts}), but no move of the construction phase is called for")


_CONSTRUCTION_PHASE = (_reconstruct, _rejection, _repair_prerequisite, _isolate, _repair)

_ORDER = (
    _remeasure,
    _repeat,
    _read,
    _ask,
    _construct,
    _construction_stop,
    _reconstruct,
    _rejection,
    _repair_prerequisite,
    _isolate,
    _repair,
    _form_move,
    _deliver,
)


def next_move(state: State) -> Move:
    """The one next move: the first eligible in _ORDER, else hand_back with its reasons."""
    for rule in _ORDER:
        move, _reason = rule(state)
        if move is not None:
            return move
    return _hand_back(state)


# The eligibility trace: the same rules, each judged on the state (the episode record's decision entry).

@dataclass(frozen=True)
class Eligibility:
    rule: str
    eligible: bool
    reason: str


_PREEMPTED = "an earlier rule is eligible"


def _hand_back_rule(state: State) -> Verdict:
    return _yes(_hand_back(state))


_hand_back_rule.__name__ = "_hand_back"
_RULES = _ORDER + (_hand_back_rule,)


def _rule_name(rule) -> str:
    return rule.__name__.lstrip("_")


def considered(state: State) -> tuple[tuple[str, Move | None, str], ...]:
    """Every rule of the order, in order, with the move it returns on the state, or None and the condition that failed. The
    reason of a rule that is eligible is empty (its move's warrant says why). hand_back, the last, is eligible only when no rule
    before it is. next_move is the first move of this list, derived from the same _ORDER; the predicate that decides each rule
    is the one that gives its reason."""
    found: list[tuple[str, Move | None, str]] = []
    settled = False
    for rule in _RULES:
        name = _rule_name(rule)
        move, reason = (None, _PREEMPTED) if settled and rule is _hand_back_rule else rule(state)
        settled = settled or move is not None
        found.append((name, move, reason))
    return tuple(found)


def eligibility(state: State) -> tuple[Eligibility, ...]:
    """Each rule of the order with whether it is eligible on the state and why: an eligible rule's reason is its move's warrant (and
    its residuals); a rule that is not eligible gives the condition that failed, in terms of the state."""
    return tuple(Eligibility(name, move is not None, _eligible_reason(move) if move is not None else reason)
                 for name, move, reason in considered(state))


def _eligible_reason(move: Move) -> str:
    warrant = "; ".join(f"{source} {code}" for source, code in move.warrant) or "no warrant named"
    residuals = f" (residuals: {'; '.join(move.residuals)})" if move.residuals else ""
    return f"{move.kind}: {warrant}{residuals}"
