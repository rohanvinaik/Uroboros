"""The assembled state: every source's output, in one frozen value (docs/BUILD_SPEC.md, L7, the state.py row;
docs/SEMANTIC_COMPUTER.md, The controller: "Its inputs are the outputs of every source in the table below").

Frozen interface (L7, unit 4). State is a frozen value: every field is set by the caller, with no defaults. The helpers
are pure and read the state only.
    SiteReading(site, neighborhood, closed, ending, proposals, doubts, conflict): one site of a span as the run closed it (Phase 2L, unit 14).
        site is the reading_neighborhood.Site; neighborhood its candidates (the 4B's proposals merged in); closed the reading_closure.Closed
        of all its premises; ending the reading_endings.Ending (resolved, ask, certified_none, abstain); proposals the 4B sources asked for
        this site so far, in order ("clauses", "formula"; a source whose writer faulted is named "<source>:<code>" and is the instrument's
        remeasure); doubts the reading_doubts.Doubt naming the site; conflict the reading_conflict.Conflict, only for certified_none.
        The deterministic reading, the rung and the reread flag of the earlier ladder are gone: a span is a set of sites, each decided by closure.
    site_obligations(state), decided(state, span_id), undecided_spans(state), units_due(state): below.
    Confirmation(unit, digest, result, spans): one verdict on a unit's restatement at its digest (2C unit 20). result is a
        confirm.ConfirmResult: the confirmer's verdict, a writer fault of the confirmer (source "writer"), or, by the lead's decision of 2026-12-06,
        a finding of the example check that kept the confirmer from being called (source "example_check", the code the finding's);
        spans are the spans that verdict marked to be read again.
    Candidate(source, digest, compiled, attempt, observations, standings, verdicts, moves): an attempt at the candidate
        bytes, with its digest (admission.digest of its bytes).
    State(...): the fields are those of the L7 interface, in order; State.sites replaces State.readings, and State.facts_digest is the digest
        of the premises and candidates the sites were closed on, so that a changed premise is a new reading.
    confirmed(state) -> tuple: obligations with status known or interpolated.
    site_obligations(state) -> tuple: the resolved obligations in site order, numbered <span id>.<n> (L-S1), each
        reading_neighborhood.resolve_obligation of the survivor at its status; a resolved NONE gives none.
    decided(state, span_id) -> bool: the span has been read and every site of it has the ending resolved (a resolved NONE counts), or
        certified_none routed to collision or ask. A span whose reading gave no site (a holding sentence that only proposes an abstract value) is
        read when the state's brief holds a value with that span as its provenance (the value is its reading).
    undecided_spans(state) -> tuple[str, ...]: the spans that are not decided, in brief order.
    units_due(state) -> tuple[str, ...]: the units of the resolved obligations and of the values the brief's sentences gave, in first-appearance
        order, whose spans are all decided and that have no Confirmation at the digest their restatement has now (the audit of L-S13: a Confirmation of
        any code holds, so a dissent is one call and never a loop).
    unit_obligations(state, unit): the unit's prose obligations (those whose provenance span is a brief span), in obligation order.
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
    - A span with no site facts at all is undecided, as is one with a site that ends ask, abstain, silent, bounded or certified_none
      routed hand_back (Phase 2L, unit 14).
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

from uroboros import observer, restatement
from uroboros.admission import Admission
from uroboros.bank_budget import AuthoredBound
from uroboros.brief import Brief
from uroboros.budget import Ceiling, Counters
from uroboros.confirm import ConfirmResult
from uroboros.detective_adapter import Fate, Residual, Standing
from uroboros.form_controller import Verdict
from uroboros.form_moves import Move
from uroboros.form_plan import FormPlan
from uroboros.observer import Observation
from uroboros.op_repair import Repair
from uroboros.operators import Generated
from uroboros.partition import Partition
from uroboros.python_compiler import Compiled
from uroboros.questions import Question
from uroboros.reading_conflict import Conflict
from uroboros.reading_doubts import Doubt
from uroboros.reading_endings import Ending
from uroboros.reading_neighborhood import Neighborhood, Site, resolve_obligation
from uroboros.reading_types import Closed
from uroboros.resolvers import Answer, Resolution
from uroboros.rival_state import RivalState
from uroboros.separators import Plan, Probe
from uroboros.transition import Attempt, Transition
from uroboros.writer import WriterReply

CONFIRMED_STATUSES = ("known", "interpolated")
_ROUTED = ("collision", "ask")
_CONSTRUCTIVE = "constructive"


@dataclass(frozen=True)
class SiteReading:
    site: Site
    neighborhood: Neighborhood
    closed: Closed
    ending: Ending
    proposals: tuple[str, ...]
    doubts: tuple[Doubt, ...]
    conflict: Conflict | None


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
    sites: tuple[SiteReading, ...]
    facts_digest: str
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


def confirmed(state: State) -> tuple:
    return tuple(ob for ob in state.obligations if ob.status in CONFIRMED_STATUSES)


def _resolved(reading: SiteReading) -> bool:
    return reading.ending.code == "resolved"


def _site_decided(reading: SiteReading) -> bool:
    """The site is resolved, or a certified nothing that the collision repair or a question will settle."""
    if _resolved(reading):
        return True
    return reading.ending.code == "certified_none" and reading.conflict is not None and reading.conflict.route in _ROUTED


def _span_of(brief: Brief, span_id: str):
    return next(span for span in brief.spans if span.id == span_id)


def resolved_obligations(sites: tuple[SiteReading, ...], brief: Brief) -> tuple:
    """The resolved obligations of the sites in site order, numbered <span id>.<n> from 1 over the span's resolved obligations (L-S1), each
    the survivor resolved at its status (reading_neighborhood.resolve_obligation); a resolved NONE gives none."""
    found: list = []
    counts: dict[str, int] = {}
    for reading in sites:
        if not _resolved(reading):
            continue
        by_id = {c.id: c for c in reading.closed.candidates}
        survivor = by_id[reading.ending.survivors[0]]
        if survivor.obligation is None:
            continue
        span_id = reading.site.span_id
        counts[span_id] = counts.get(span_id, 0) + 1
        found.append(resolve_obligation(survivor, reading.ending.status or "known", f"{span_id}.{counts[span_id]}",
                                        _span_of(brief, span_id)))
    return tuple(found)


def site_obligations(state: State) -> tuple:
    """The resolved obligations in site order (resolved_obligations of the state's sites)."""
    return resolved_obligations(state.sites, state.brief)


PROPOSERS: tuple[str, ...] = ("clauses", "formula")  # the 4B sources of L-S12, in the order they are asked
_ASKS_THE_4B = ("silent", "abstain")


def asked_sources(reading: SiteReading) -> tuple[str, ...]:
    """The 4B sources asked for the site (a source whose writer faulted is named "<source>:<code>" in proposals and is not counted)."""
    return tuple(entry for entry in reading.proposals if ":" not in entry)


def faulted_sources(reading: SiteReading) -> tuple[str, ...]:
    """The 4B sources whose writer faulted for the site: the instrument's remeasure."""
    return tuple(entry.split(":")[0] for entry in reading.proposals if ":" in entry)


def needs_proposal(reading: SiteReading) -> bool:
    """The closure without the 4B ends silent, abstain or certified_none (not routed to the collision), or, for a doubted site, bounded: a site that
    ends resolved or ask asks the 4B nothing, a proposal cannot narrow and an ask is the person's (L-S12)."""
    ending = reading.ending
    if ending.code in _ASKS_THE_4B:
        return True
    if ending.code == "certified_none":
        return reading.conflict is None or reading.conflict.route != "collision"
    return bool(reading.doubts) and ending.code == "bounded"


def proposal_due(reading: SiteReading) -> str | None:
    """The 4B source to ask next for the site, or None: the clauses first, then the formula proposal, each at most once per site (and once more
    per doubt). A source whose writer faulted is the instrument's remeasure, not a source to ask."""
    if faulted_sources(reading) or not needs_proposal(reading):
        return None
    asked = asked_sources(reading)
    return next((source for source in PROPOSERS if source not in asked), None)


def site_reading(state: State, site_id: str) -> SiteReading:
    return next(reading for reading in state.sites if reading.site.id == site_id)


def _value_spans(state: State) -> set[tuple[int, int]]:
    """The brief spans a value of the brief came from: the value is the reading of a span whose reading gave no site."""
    return {value.provenance.span for value in state.brief.abstract if value.provenance.span is not None}


def _read(state: State, span) -> bool:
    return any(reading.site.span_id == span.id for reading in state.sites) or (span.start, span.end) in _value_spans(state)


def decided(state: State, span_id: str) -> bool:
    span = _span_of(state.brief, span_id)
    mine = [reading for reading in state.sites if reading.site.span_id == span_id]
    return _read(state, span) and all(_site_decided(reading) for reading in mine)


def undecided_spans(state: State) -> tuple[str, ...]:
    return tuple(span.id for span in state.brief.spans if not decided(state, span.id))


def _prose_spans(state: State) -> dict[tuple[int, int], str]:
    return {(span.start, span.end): span.id for span in state.brief.spans}


def unit_obligations(state: State, unit: str) -> tuple:
    """The unit's prose obligations in obligation order: those whose provenance span is a brief span, whatever their status. An
    example's obligation (its span is a block's) and an answer's (no span) are not prose."""
    prose = _prose_spans(state)
    return tuple(ob for ob in state.obligations if ob.provenance.span in prose and restatement.unit_key(ob) == unit)


def values_of_unit(brief: Brief, unit: str) -> tuple:
    """The abstract values of the unit (restatement.unit_key of its class): the declared ones and those the brief's sentences gave, one for each
    id, that the unit's restatement renders (Phase 2M, unit 16)."""
    return tuple(value for value in brief.abstract if ".".join(value.unit[:2]) == unit)


def restated(state: State, unit: str) -> restatement.Restatement:
    """The unit's restatement as it stands: its prose obligations and its abstract values."""
    return restatement.restate(unit, unit_obligations(state, unit), state.brief, values_of_unit(state.brief, unit))


def confirmation_at(state: State, unit: str) -> Confirmation | None:
    """The last Confirmation of the unit at the digest its restatement has now, or None."""
    digest = restated(state, unit).digest
    found = [c for c in state.confirmations if c.unit == unit and c.digest == digest]
    return found[-1] if found else None


def _unit_of_value(value) -> str:
    return ".".join(value.unit[:2])


def _unit_spans(state: State, unit: str) -> set[str]:
    """The spans of the unit: those of its obligations, those whose sentences gave one of its values, and those attributed to it."""
    prose = _prose_spans(state)
    found = {prose[ob.provenance.span] for ob in unit_obligations(state, unit)}
    found |= {prose[value.provenance.span] for value in values_of_unit(state.brief, unit)
              if value.provenance.span in prose}
    found |= {span_id for span_id, attributed in state.attributed if attributed == unit}
    return found


def units_due(state: State) -> tuple[str, ...]:
    """The audit of L-S13: each unit of the resolved obligations (and of the values the sentences gave), in first-appearance order, whose spans are
    all decided and that has no Confirmation at the digest its restatement has now. A span that belongs to no unit (none can be chosen for it) and
    is not decided holds back every unit."""
    prose = _prose_spans(state)
    undecided = set(undecided_spans(state))
    attributed = dict(state.attributed)
    if any(attributed.get(span_id) is None for span_id in undecided):
        return ()
    units = dict.fromkeys(restatement.unit_key(ob) for ob in state.obligations if ob.provenance.span in prose)
    units |= dict.fromkeys(_unit_of_value(value) for value in state.brief.abstract if value.provenance.span in prose)
    due = []
    for unit in units:
        if _unit_spans(state, unit) & undecided:
            continue
        digest = restated(state, unit).digest
        if not any(c.unit == unit and c.digest == digest and c.result.source != "example_check" for c in state.confirmations):
            due.append(unit)
    return tuple(due)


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
