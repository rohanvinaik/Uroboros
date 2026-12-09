"""The report: the five quantities in place of one delivery rate (docs/SEMANTIC_COMPUTER.md, part 10, Report; docs/BUILD_SPEC.md,
L7, the report.py row and the Lead's decisions that route to it).

Rohan's words, the basis of the five quantities (SEMANTIC_COMPUTER, part 10): "Five quantities in place of one delivery rate
(Knowability II, Definition 6.3, transposed): H₀, the rival meanings in the universe; L, those resolved by structure; L_ind,
those the corpus resolver could resolve; H*, those still open; and I_ext, the teacher's queue, ordered by κ. Until the corpus
resolver exists, L_ind is reported `unmeasured`, never 0." Rohan, 2026-12-05, on unsupported operators: "The benefit of keeping
the information-theoretic basis for each operator and the claims they are able to make is both correctness/graceful
degredation allowing us to see what more needs to be built ...". `admissible` is reported apart from H*, never folded into L
(SEMANTIC_COMPUTER, the admissible paragraph; lead's decision, 2026-12-05).

Frozen interface (L7, report.py, the lead's brief):
    Report(h0, l, l_ind, h_star, i_ext, settled_by_teacher, admissible, equivalent, coverage, residuals, outcome, reason).
    report(state, outcome, reason) -> Report. Before any reading (state.sites empty) h0, l and h_star are "not read", never 0 or
        empty: absence and emptiness do not render alike (Communicating Determinism §9.5; the lead's decision). outcome is "delivered" or "handed_back"; reason is the hand-back reason, and
        "" when delivered. A handed_back outcome with no reason, or a delivered one with a reason, is a ValueError.
    render(report) -> str: the five quantities first, one per line with its name; then the outcome; then the lists.
    as_json(report) -> str.

Derivations (the lead's decisions, from the code table and the resolvers, not Rohan's words):
    Phase 2M, unit 16: the state facts (floor, defaults, suspended, unobserved, unreached, bounded_states, no_value), each present only where a class
        is declared, rendered after the two-sign regions in the order: no abstract value, the floor, each default in force with the tests that check
        it, each suspended one with its defeaters, each unobserved effect, each step left undecided, the bounded count; a default is never written as
        known. The outcome may be delivered_on_defaults.
    - h0: the generated rivals (operators.Generated with code "generated", point_outcome's included).
    - l: the resolutions settled_by_structure. resolvers.STRUCTURAL_STATES includes "equivalent", so an equivalent rival is
        counted here as well as listed in `equivalent`.
    - l_ind: "unmeasured" in this build; the corpus resolver is unbuilt. Never a number.
    - h_star: the rivals still open: a pending_teacher resolution, or a rival state no_separator or bounded.
    - out_of_scope: the rivals whose state is out_of_scope, reported apart from H* (kept for the unit whose scope it is, L8;
        lead's decision, 2026-12-05).
    - i_ext: questions.render of each pending question, with its kappa, in kappa order (state.pending_questions).
    - settled_by_teacher: (rival id, the answer's authority). answers: every answer given in the run, from state.answer_log, whatever
        became of its rivals: (the first line of the question's text, its rival ids, the letter, the choice, the authority); the section
        "settled by teacher" lists them first (lead's decision, 2026-12-05).
    - admissible: the rival states admissible; equivalent: the rival states equivalent.
    - coverage: every generated entry whose code is inapplicable, unsupported or bounded, kept whole.
    - survivors: each Detective survivor with its fate (detective_adapter.Fate: grounded_probe, question, outside_inputs or
        no_witness), so that a survivor resolved as a test, a question or out is visible (the lead's decision).
    - residuals: the named residuals: Detective's intent residuals (state.residuals), ambiguous and destructive form verdicts in the
        incumbent (a destructive one with the warrant of its declared fence),
        authored performance bounds unmeasured or exceeded, bounded rival states, no_separator rivals ("no separating
        history: <rival id>"), unfinished form moves (a constructive verdict still on the incumbent: "unfinished form move:
        <region> <family>"), and generated entries unsupported or bounded.
        An authored bound with no measurement pair is unmeasured (as next_move reads it).
"""

import json
from dataclasses import asdict, dataclass

from uroboros import codes, detective_adapter, questions, restatement, state_model
from uroboros.next_move import tests_for
from uroboros.obligations import Obligation
from uroboros.state import (State, confirmed, default_obligations, defaults_in_force, pending_questions, restated,
                            suspensions, unit_obligations, unobserved)

DELIVERED = "delivered"
DELIVERED_ON_DEFAULTS = "delivered_on_defaults"
HANDED_BACK = "handed_back"
UNMEASURED = "unmeasured"
NOT_READ = "not read"
_GENERATED = "generated"
_COVERAGE_CODES = ("inapplicable", "unsupported", "bounded")
_RESIDUAL_GENERATED = ("unsupported", "bounded")
_OPEN_RIVAL_STATES = ("no_separator", "bounded")
_OUT_OF_SCOPE = "out_of_scope"
_CONSTRUCTIVE = "constructive"
_PENDING = "pending_teacher"
_SETTLED_STRUCTURE = "settled_by_structure"
_SETTLED_TEACHER = "settled_by_teacher"
_BOUND_NOT_MET = ("unmeasured", "exceeds_bound")


@dataclass(frozen=True)
class Report:
    h0: int | str
    l: int | str
    l_ind: str
    h_star: tuple[str, ...] | str
    out_of_scope: tuple[str, ...]
    i_ext: tuple[tuple[str, int], ...]
    settled_by_teacher: tuple[tuple[str, str], ...]
    admissible: tuple[str, ...]
    equivalent: tuple[str, ...]
    coverage: tuple[tuple[str, str, str, str], ...]
    residuals: tuple[str, ...]
    outcome: str
    reason: str
    survivors: tuple[tuple[str, str, str, str, str], ...] = ()
    answers: tuple[tuple[str, tuple[str, ...], str, str, str], ...] = ()
    regions: tuple[tuple[str, str, int], ...] | str = NOT_READ
    survivor_signs: tuple[tuple[str, str, int], ...] = ()
    settled_spans: tuple[tuple[str, str, str], ...] = ()
    floor: tuple[int, int] | None = None  # (regions warranted by known premises, regions resting on frame defaults), None with no state region
    defaults: tuple[tuple[str, int], ...] = ()  # (default id, the tests that check it), each default in force
    suspended: tuple[tuple[str, str], ...] = ()  # (default id, what defeated it)
    unobserved: tuple[tuple[str, str], ...] = ()  # (method, role): an effect no observer method reads
    unreached: tuple[tuple[str, str], ...] = ()  # (method, state): a step that leaves the next state undecided
    bounded_states: tuple[tuple[str, int], ...] = ()  # (class, states reached) where the ceiling cut the model
    no_value: tuple[str, ...] = ()  # the classes with no abstract value: absence is said, never an empty list
    closures: tuple[tuple[str, str, str, tuple[str, ...]], ...] = ()  # (site id, the sentence, the ending, the causes that decided it): Phase 2L
    doubts: tuple[tuple[str, str, str], ...] = ()  # (site id, the dissent's class, its quote): a doubt removes and confirms nothing


def report(state: State, outcome: str, reason: str) -> Report:
    _check_outcome(outcome, reason)
    return Report(
        h0=_h0(state) if state.sites else NOT_READ,
        l=_l(state) if state.sites else NOT_READ,
        l_ind=UNMEASURED,
        h_star=_h_star(state) if state.sites else NOT_READ,
        out_of_scope=_rival_ids(state, _OUT_OF_SCOPE),
        i_ext=_i_ext(state),
        settled_by_teacher=_settled_by_teacher(state),
        admissible=_rival_ids(state, "admissible"),
        equivalent=_rival_ids(state, "equivalent"),
        coverage=_coverage(state),
        residuals=_residuals(state),
        outcome=outcome,
        reason=reason,
        survivors=_survivors(state),
        answers=state.answer_log,
        regions=_regions(state) if state.sites else NOT_READ,
        survivor_signs=_survivor_signs(state),
        settled_spans=_settled_spans(state),
        closures=_closures(state),
        doubts=tuple((d.site_id, d.kind, d.quote) for reading in state.sites for d in reading.doubts),
        **_state_facts(state),
    )


def _state_facts(state: State) -> dict:
    """The floor, the defaults, the suspensions and what the model leaves open (Phase 2M, unit 16; design items 7 to 10): nothing for a
    brief with no class, and for a class with no abstract value only that it has none."""
    if state.brief is None:
        return {}
    classes = tuple(c.path for c in state.brief.declarations.callables if c.kind == "class")
    valued = {value.unit for value in state.brief.abstract}
    facts: dict = {"no_value": tuple(".".join(path) for path in classes if path not in valued)}
    if not valued:
        return facts
    regions = [region for region in state.partition.regions if region.probe.kind == "state"]
    if regions:
        facts["floor"] = (sum(1 for r in regions if r.rests_on == ()), sum(1 for r in regions if r.rests_on != ()))
    facts["defaults"] = tuple((ob.id, _checked_by(state, ob.id)) for ob in defaults_in_force(state))
    facts["suspended"] = suspensions(state)
    facts["unobserved"] = unobserved(state)
    facts.update(_model_facts(state))
    return facts


def _checked_by(state: State, default_id: str) -> int:
    """The enrolled tests that check the default: the histories derived for its method (state_tests: state:<method path>:<digest>)."""
    method = default_id.split(":")[1]
    return sum(1 for test in tests_for(state) if test.obligation.id.startswith(f"state:{method}:"))


def _model_facts(state: State) -> dict:
    """The steps the model leaves undecided and the classes whose states the ceiling cut: from the reachable states of each class."""
    known = tuple(ob for ob in confirmed(state) if isinstance(ob, Obligation))
    full = known + default_obligations(state)
    unreached: list[tuple[str, str]] = []
    bounded: list[tuple[str, int]] = []
    for value in state.brief.abstract:  # type: ignore[union-attr]
        graph = state_model.reachable(state.brief, full, value.unit, state.ceiling.value)  # type: ignore[arg-type]
        for node, method, _args, _why in graph.unreached:
            if node >= 0 and (method, repr(graph.nodes[node].state)) not in unreached:
                unreached.append((method, repr(graph.nodes[node].state)))
        if graph.bounded:
            bounded.append((".".join(value.unit), len(graph.nodes)))
    return {"unreached": tuple(unreached), "bounded_states": tuple(bounded)}


def _state_lines(report: Report) -> list[str]:
    lines = [f"state: {unit}: no abstract value" for unit in report.no_value]
    if report.floor is not None:
        lines.append(f"floor: {report.floor[0]} regions warranted by known premises; {report.floor[1]} rest on frame defaults")
    lines += [f"frame default {ident}: standing, checked by {k} tests" for ident, k in report.defaults]
    lines += [f"frame default {ident}: suspended by {why}" for ident, why in report.suspended]
    lines += [f"unobserved: {method} changes {role}; no observer method reads it" for method, role in report.unobserved]
    lines += [f"state: {method} at {where} leaves the next state undecided; states beyond it are not reached"
              for method, where in report.unreached]
    lines += [f"bounded: {unit}: {n} states reached, cut by the ceiling" for unit, n in report.bounded_states]
    return lines


def _settled_spans(state: State) -> tuple[tuple[str, str, str], ...]:
    """(span id, the sentence, the reader's reason) for each site the reader found no requirement in and the closure resolved to NONE: settled
    with no obligation, the sentence states no requirement on the code."""
    texts = {} if state.brief is None else {span.id: span.text for span in state.brief.spans}
    return tuple((reading.site.span_id, texts.get(reading.site.span_id, ""), reading.site.detail)
                 for reading in state.sites if reading.ending.code == "resolved" and reading.site.detail.startswith("non_bearing"))


_RESIDUAL_ENDINGS = ("abstain", "silent", "proposed_only", "bounded")


def _site_residuals(state: State) -> tuple[str, ...]:
    """The sites that end abstain, silent, proposed_only or bounded, named, with what each rests on; what only the 4B proposed is known by
    nothing. A default's removals that took no effect are named too: they did not narrow."""
    found: list[str] = []
    for reading in state.sites:
        ending = reading.ending
        if ending.code in _RESIDUAL_ENDINGS:
            found.append(f"site {reading.site.id}: {ending.code}" + (f": {ending.detail}" if ending.detail else ""))
        if reading.closed.withheld:
            names = sorted({r.premise_id for r in reading.closed.withheld})
            found.append(f"site {reading.site.id}: default(s) {', '.join(names)} did not narrow (they left two or more readings, or none)")
    return tuple(found)


def _closures(state: State) -> tuple[tuple[str, str, str, tuple[str, ...]], ...]:
    """Per site, in span order: the sentence, the ending, and the removals that decided it grouped by source and cause (how many candidates each
    took out), then what rests on a proposal; never a score."""
    texts = {} if state.brief is None else {span.id: span.text for span in state.brief.spans}
    found = []
    for reading in state.sites:
        counts: dict[tuple[str, str], int] = {}
        for removal in reading.closed.removals:
            counts[(removal.source, removal.cause)] = counts.get((removal.source, removal.cause), 0) + 1
        causes = [f"{n} removed by {source}: {cause}" for (source, cause), n in counts.items()]
        if reading.ending.code == "proposed_only":
            causes.append("stated by the 4B only; nothing is known by it")
        found.append((reading.site.id, texts.get(reading.site.span_id, ""), reading.ending.code, tuple(causes)))
    return tuple(found)


def _regions(state: State) -> tuple[tuple[str, str, int], ...]:
    """(unit, code, n) for each unit with a partition region, in order of first appearance, each partition code in table
    order; zero rows are kept, since absence is not emptiness (Phase 2S, unit 9)."""
    units: dict[tuple[str, ...], list] = {}
    for region in state.partition.regions:
        units.setdefault(region.probe.unit, []).append(region)
    return tuple(
        (".".join(unit), code, sum(1 for region in members if region.code == code))
        for unit, members in units.items()
        for code in codes.codes_of("partition")
    )


def _survivor_signs(state: State) -> tuple[tuple[str, str, int], ...]:
    """(sign, fate, n) for each distinct pair over the survivors: positive before negative, and within a sign by the order of
    detective_adapter.FATES; only pairs with n > 0 (Phase 2S, unit 9)."""
    pairs = [(detective_adapter.sign_of(s.category), s.fate) for s in state.survivors]
    signs = ("positive", "negative")
    ordered = sorted(set(pairs), key=lambda pair: (signs.index(pair[0]), detective_adapter.FATES.index(pair[1])))
    return tuple((sign, fate, pairs.count((sign, fate))) for sign, fate in ordered)


def _probe_text(probe) -> str:
    """The probe as the unit and its assignment: m.f(n=0). A probe is named this way only in this module (lead's
    choice, Phase 2S unit 9; the spec does not give the text)."""
    return f"{'.'.join(probe.unit)}({', '.join(f'{name}={value!r}' for name, value in probe.assignment)})"


def _check_outcome(outcome: str, reason: str) -> None:
    if outcome not in (DELIVERED, DELIVERED_ON_DEFAULTS, HANDED_BACK):
        raise ValueError(f"unknown outcome: {outcome}")
    if outcome == HANDED_BACK and not reason:
        raise ValueError("a handed_back report needs its reason")
    if outcome in (DELIVERED, DELIVERED_ON_DEFAULTS) and reason:
        raise ValueError("a delivered report has no reason")


def _h0(state: State) -> int:
    return sum(1 for entry in state.generated if entry.code == _GENERATED)


def _l(state: State) -> int:
    return sum(1 for resolution in state.resolutions if resolution.code == _SETTLED_STRUCTURE)


def _h_star(state: State) -> tuple[str, ...]:
    pending = {resolution.rival_id for resolution in state.resolutions if resolution.code == _PENDING}
    return tuple(
        rival.rival_id
        for rival in state.rival_states
        if rival.rival_id in pending or rival.code in _OPEN_RIVAL_STATES
    )


def _i_ext(state: State) -> tuple[tuple[str, int], ...]:
    return tuple((questions.render(question), question.kappa) for question in pending_questions(state))


def _settled_by_teacher(state: State) -> tuple[tuple[str, str], ...]:
    return tuple(
        (resolution.rival_id, resolution.answer.authority)
        for resolution in state.resolutions
        if resolution.code == _SETTLED_TEACHER and resolution.answer is not None
    )


def _rival_ids(state: State, code: str) -> tuple[str, ...]:
    return tuple(rival.rival_id for rival in state.rival_states if rival.code == code)


def _coverage(state: State) -> tuple[tuple[str, str, str, str], ...]:
    return tuple(
        (entry.operator, entry.obligation_id, entry.code, entry.detail)
        for entry in state.generated
        if entry.code in _COVERAGE_CODES
    )


def _residuals(state: State) -> tuple[str, ...]:
    return (
        tuple(_intent_text(residual) for residual in state.residuals)
        + _ambiguous_texts(state)
        + _destructive_texts(state)
        + _bound_texts(state)
        + _unfinished_texts(state)
        + tuple(f"rival {r.rival_id}: bounded: {r.detail}" for r in state.rival_states if r.code == "bounded")
        + tuple(f"no separating history: {r.rival_id}" for r in state.rival_states if r.code == "no_separator")
        + tuple(_operator_text(entry) for entry in state.generated if entry.code in _RESIDUAL_GENERATED)
        + tuple(f"unsupported_query: {obligation_id}" for obligation_id in state.unsupported)
        + tuple(_resolved_text(s) for s in state.survivors if s.fate == "resolved_by_person")
        + tuple(f"partition: bounded at {_probe_text(r.probe)} ({r.detail})"
                for r in state.partition.regions if r.code == "bounded")
        + _two_sign_unbuilt_texts(state)
        + _example_check_texts(state)
        + _site_residuals(state)
    )


_CHECK_BLOCKS = ("bounded", "unsupported_query", "contradicts_example")


def _example_check_texts(state: State) -> tuple[str, ...]:
    """What the example check could not establish, with the unit and the detail (Communicating Determinism, section 9 item 4): at the
    digest each unit has now, a bounded, unsupported_query or contradicts_example finding that stands, and a not_decidable one, which
    did not block the confirmation (2C unit 21)."""
    if not state.confirmations:
        return ()
    found = []
    for unit in dict.fromkeys(c.unit for c in state.confirmations):
        here = [c for c in state.confirmations if c.unit == unit and c.digest == restated(state, unit).digest and c.result.source == "example_check"]
        found.extend(f"example check not decidable (did not block): unit {unit}: {c.result.reason}" for c in here if c.result.code == "not_decidable")
        blocking = [c for c in here if c.result.code in _CHECK_BLOCKS]
        if blocking and not any(c.result.source == "confirmer" and c.result.code == "confirmed"
                                for c in state.confirmations if c.unit == unit and c.digest == blocking[-1].digest):
            found.append(f"example check {blocking[-1].result.code}: unit {unit}: {blocking[-1].result.reason}")
    return tuple(found)


def _two_sign_unbuilt_texts(state: State) -> tuple[str, ...]:
    """Each mu-minus operator the incumbent's standings leave unbuilt, once each (Phase 2S, unit 9)."""
    if state.incumbent is None:
        return ()
    rows = dict.fromkeys(row for standing in state.incumbent.standings for row in standing.unbuilt)
    return tuple(f"two-sign: mu-minus operator {key} is {text}" for key, text in rows)


def _intent_text(residual) -> str:
    return (f"intent: no obligation speaks at {'.'.join(residual.function)}: the original gives {residual.original}, "
            f"a mutant gives {residual.mutant}")


def _destructive_texts(state: State) -> tuple[str, ...]:
    """Each destructive form verdict with its warrant: the declared fence that blocks the family for the region."""
    if state.incumbent is None:
        return ()
    return tuple(
        f"form: {verdict.family} at {'.'.join(verdict.region)} is destructive: {'; '.join(verdict.fences)}"
        for verdict in state.incumbent.verdicts
        if verdict.code == "destructive"
    )


def _ambiguous_texts(state: State) -> tuple[str, ...]:
    if state.incumbent is None:
        return ()
    return tuple(
        f"form: {verdict.family} at {'.'.join(verdict.region)} is ambiguous: {verdict.detail}"
        for verdict in state.incumbent.verdicts
        if verdict.code == "ambiguous"
    )


def _unfinished_texts(state: State) -> tuple[str, ...]:
    """A constructive verdict still on the incumbent when the run ends: its form move was not carried out (lead's
    decision, 2026-12-05)."""
    if state.incumbent is None:
        return ()
    return tuple(
        f"unfinished form move: {'.'.join(verdict.region)} {verdict.family}"
        for verdict in state.incumbent.verdicts
        if verdict.code == _CONSTRUCTIVE
    )


def _bound_texts(state: State) -> tuple[str, ...]:
    texts = []
    for index, bound in enumerate(state.authored):
        code, detail = state.measurements[index] if index < len(state.measurements) else (UNMEASURED, "")
        if code in _BOUND_NOT_MET:
            texts.append(f"authored bound at {'.'.join(bound.region)} (growth no larger than {bound.max_growth}): "
                         f"{code}: {detail}")
    return tuple(texts)


def _operator_text(entry) -> str:
    return f"{entry.operator} at {entry.obligation_id}: {entry.code}: {entry.detail}"


def render(report: Report) -> str:
    lines = [
        f"H0: {report.h0}",
        f"L: {report.l}",
        f"L_ind: {report.l_ind}",
        f"H*: {report.h_star if isinstance(report.h_star, str) else len(report.h_star)}",
        f"I_ext: {len(report.i_ext)}",
        f"outcome: {report.outcome}",
        f"reason: {report.reason or 'none'}",
    ]
    lines += _two_sign_region_lines(report.regions)
    lines += _state_lines(report)
    lines += [f"H* (still open): {NOT_READ}"] if isinstance(report.h_star, str) else _section("H* (still open)", report.h_star)
    lines += _section("out_of_scope (kept for L8)", report.out_of_scope)
    lines += _section("teacher's queue (I_ext), by kappa", [f"kappa {k}:\n{text}" for text, k in report.i_ext])
    lines += _section("settled by teacher", _teacher_lines(report))
    lines += _section("admissible (apart from H*)", report.admissible)
    lines += _section("equivalent (out)", report.equivalent)
    lines += _section("coverage", [_coverage_text(row) for row in report.coverage])
    lines += _section("residuals", report.residuals)
    lines += _section("survivors (Detective), by fate", [_survivor_text(row) for row in report.survivors])
    lines += _section("survivors by sign and fate", [f"{sign} {fate}: {n}" for sign, fate, n in report.survivor_signs])
    lines += _section("settled: states no requirement",
                      [f'{span_id}: "{text}" | {reason}' for span_id, text, reason in report.settled_spans])
    lines += _section("reading (sites, by span)", [_closure_text(row) for row in report.closures])
    lines += _section("doubts (the confirmer's dissent; a doubt removes and confirms nothing)",
                      [f"{site}: {kind}: {quote}" for site, kind, quote in report.doubts])
    return "\n".join(lines)


def _closure_text(row: tuple[str, str, str, tuple[str, ...]]) -> str:
    site, sentence, ending, causes = row
    return "\n".join([f'{site}: "{sentence}": {ending}'] + [f"  {cause}" for cause in causes])


def _two_sign_region_lines(regions) -> list[str]:
    """One line per unit: its regions by code, zeros included; or "not read" before any reading (Phase 2S, unit 9)."""
    if isinstance(regions, str):
        return [f"two-sign regions: {regions}"]
    units: dict[str, list[str]] = {}
    for unit, code, n in regions:
        units.setdefault(unit, []).append(f"{code} {n}")
    return [f"two-sign regions of {unit}: {', '.join(parts)}" for unit, parts in units.items()]


def _survivors(state: State) -> tuple[tuple[str, str, str, str, str], ...]:
    """Each Detective survivor and what became of it: (function, mutant id, category, witness, fate)."""
    return tuple(
        (".".join(s.function), s.mutant_id, s.category,
         _witness_text(s), s.fate)
        for s in state.survivors
    )


def _resolved_text(fate) -> str:
    return f"{'.'.join(fate.function)} at {_witness_text(fate)}: the chosen behaviour (the candidate's) is not expressible as an obligation"


def _witness_text(fate) -> str:
    """The witness as role=value pairs; Detective's raw arguments when they could not be expressed; "none" when it gave none."""
    if fate.witness is not None:
        return ", ".join(f"{name}={value!r}" for name, value in fate.witness)
    return "none" if fate.witness_text is None else f"arguments {fate.witness_text}"


def _survivor_text(row: tuple[str, str, str, str, str]) -> str:
    function, mutant_id, category, witness, fate = row
    return f"{function} {mutant_id} ({category}) at {witness}: {fate}"


def _teacher_lines(report: Report) -> list[str]:
    """Every answer given, with its question, rivals, letter, choice and authority; then a rival still settled by an answer the
    log does not name."""
    lines = [f"{first} | rivals {', '.join(rivals)} | letter {letter} | choice {choice} | {authority}"
             for first, rivals, letter, choice, authority in report.answers]
    named = {rival for _first, rivals, *_rest in report.answers for rival in rivals}
    return lines + [f"{rid}: {authority}" for rid, authority in report.settled_by_teacher if rid not in named]


def _coverage_text(row: tuple[str, str, str, str]) -> str:
    operator, obligation, code, detail = row
    return f"{operator} at {obligation}: {code}" + (f" ({detail})" if detail else "")


def _section(title: str, items) -> list[str]:
    if not items:
        return [f"{title}: none"]
    lines = [f"{title}:"]
    for item in items:
        lines += [f"  {line}" for line in str(item).split("\n")]
    return lines


def as_json(report: Report) -> str:
    return json.dumps(asdict(report), ensure_ascii=False, indent=2)
