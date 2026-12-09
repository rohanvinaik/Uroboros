"""A question to the person: the separating history as concrete public calls, each reading's predicted outcome, asking
which the person wants (docs/SEMANTIC_COMPUTER.md, Rival resolution; docs/BUILD_SPEC.md, L4, unit 4).

Frozen interface (L4, unit 4):
    Reading(label, outcome): frozen dataclass. label "A" is the brief's reading as checked; then one letter per distinct
        prediction among the question's rivals ("B", "C", ...), in plan order.
    Question(probe, kappa, calls, observed, readings, rival_ids, letters): frozen dataclass. letters maps each rival letter
        to the rival ids that share its prediction, as ((letter, (rival_id, ...)), ...).
    calls_text(probe, calls, brief) -> str: the probe's sequence as concrete public calls, Python, one statement per line.
        An expression probe: the callable with its inputs ("<module>.<name>(<param>=<repr>, ...)"; a method: a comment naming
        the receiver, then "obj.<method>(...)"). A history probe: the calls of the sequence (calls, the probe's own sequence)
        with the params replaced by the probe's values, each line ending "  # e<n>".
    observed_text(separation, index, outcome_roles) -> str: an expression question's call results under the disagreement at
        the probe index, one "name = value" per line ("" if none). An expression unit's return role is excluded.
    A call_question rival (an input condition's rival: it differs only in whether the function is ever called) is asked
        as "Is <f> ever called with <args>?": A the brief's reading's answer, "yes" or "no", the reading in brackets
        ("A: yes (low <= high)"; a reading that is not required shows its sign: forbidden "(not (low <= high))",
        permitted "(low <= high may or may not hold)"), and one letter per distinct rival answer-and-reading; answers_for is unchanged (the
        chosen reading becomes required and known, with the authority of the answer). A probe separated by both a
        call_question rival and an outcome rival gives two questions, the call first (the outcome only matters if the
        call happens), each with its own rivals and its own κ.
    expression_readings(...) and history readings are built inside questions(): a reading renders by its prediction's
        kind ("returns one of ..." / "returns ..." / "allows no outcome for these calls" / "returns nothing (...)") for an
        expression unit. For a history probe a reading describes the probe's sequence only when its calls are that sequence;
        otherwise it "states nothing for the calls in this order". At the first event where the describing readings disagree,
        each describing reading's expectation is rendered with the earlier observed values substituted: an equation
        role == t with t closed is evaluated to "role == value", otherwise the substituted term is rendered; a raise renders
        "raises X at <event>"; a missing expectation renders "no expectation".
    residual_question(residual, brief) -> Question: a Detective Residual as a question: A the candidate's outcome, B the mutant's.
    render(question) -> str: the calls; then "If the calls return:" and the observed values (only when there are some); then
        one "<label>: ..." line per reading; then "Which do you want: A, B or C?" listing the letters present.
    answers_for(question, letter, authority) -> tuple[resolvers.Answer, ...]: one Answer per rival id of the question. For
        "A" each is "target" (the brief's reading was picked); for a rival letter, "chosen" for its rival ids and "other" for
        the rest.
    questions(plan, kappas, resolutions, generated, brief, obligations) -> tuple[Question, ...]: one question per probe with
        κ > 0, ordered by κ descending, ties in plan-separation order (kappas is resolvers.kappa's output, in that order). A
        question's rival_ids are the pending_teacher rivals the probe separates, in plan order (exactly what κ counts).
        generated is the tuple of operators.Generated the plan was made from; a history rival's obligation is looked up there
        by rival id. A history probe's sequence is the probe's events: the target's calls, or a rival's where its calls differ.
        A kappas value that differs from the count of those rivals is a ValueError.

Unit 5 (Phase 2S), frozen interface additions:
    repair_question(repair, brief, obligations) -> Question: a collision at its witness; A the brief as written; one letter per
        repair rival in order (B yields fully, C gives way to the nearest value, D, E ...), its reading by its operator.
    triage_question(residual, brief) -> Question: "A: only <original>", "B: <mutant> is also acceptable"; B is acknowledged free.
    A premise with no span of the brief (one an answer added) is shown as its claim by render_term, then its id in brackets;
    it does not raise (the lead's decision, 2026-12-05; it replaces unit 5's "its id alone").

Standard library only.
"""

import dataclasses
from dataclasses import dataclass

from uroboros import detective_adapter, evaluate, histories, op_repair, resolvers, restatement, review, separators, state_tests, terms, values
from uroboros.brief import Brief, roles_for
from uroboros.evaluate import UNLISTED
from uroboros.obligations import HistoryObligation, Obligation, claim
from uroboros.operators import Generated, Rival
from uroboros.proposal_expr import render_term

UNLISTED_TEXT = "a value the brief never names"
RAISES_TEXT = "raises"
_ALLOWS_NOTHING = "allows no outcome for these calls"
_NO_RETURN = "returns nothing (the call declares no return value)"
_NO_EXPECTATION = "no expectation"
_STATES_NOTHING = "states nothing for the calls in this order"


@dataclass(frozen=True)
class Reading:
    label: str
    outcome: str


@dataclass(frozen=True)
class Question:
    probe: separators.Probe
    kappa: int
    calls: str
    observed: str
    readings: tuple[Reading, ...]
    rival_ids: tuple[str, ...]
    letters: tuple[tuple[str, tuple[str, ...]], ...]
    peers: bool = False
    sentence: str = ""


# The calls.

def calls_text(probe: separators.Probe, calls: tuple[histories.Call, ...] | None, brief: Brief) -> str:
    """Branches on the probe's kind. A history probe needs its sequence's calls; an expression probe needs none; a state probe needs the
    calls of the history derived for it (state_tests.derive)."""
    if probe.kind == "history":
        if calls is None:
            raise ValueError("a history probe needs the calls of its sequence")
        return _history_calls(calls, probe)
    if probe.kind == "state":
        if calls is None:
            raise ValueError("a state probe needs the calls of its derived history")
        return _history_calls(calls, probe)
    if probe.kind == "expression":
        return _expression_calls(probe, brief)
    raise ValueError(f"unknown probe kind: {probe.kind}")


def _expression_calls(probe: separators.Probe, brief: Brief) -> str:
    declared = next((c for c in brief.declarations.callables if c.path == probe.unit), None)
    if declared is None:
        raise ValueError(f"the unit {'.'.join(probe.unit)} is not a declared callable")
    args = ", ".join(f"{name}={value!r}" for name, value in probe.assignment)
    if declared.kind == "method":
        return f"# obj: an instance of {'.'.join(probe.unit[:2])}\nobj.{probe.unit[2]}({args})"
    return f"{'.'.join(probe.unit)}({args})"


def _history_calls(calls: tuple[histories.Call, ...], probe: separators.Probe) -> str:
    mapping: dict[str, terms.Term] = {name: terms.Lit(value) for name, value in probe.assignment}
    substituted = tuple(_substituted(call, mapping) for call in calls)
    lines = review.history_lines(histories.History(substituted, ()))
    if len(lines) != len(calls):
        raise ValueError("the history's calls and their lines differ in number")
    return "\n".join(f"{line}  # {call.event}" for line, call in zip(lines, calls))


def _substituted(call: histories.Call, mapping: dict[str, terms.Term]) -> histories.Call:
    return dataclasses.replace(
        call,
        args=tuple(terms.substitute(arg, mapping) for arg in call.args),
        kwargs=tuple((name, terms.substitute(value, mapping)) for name, value in call.kwargs),
    )


# The observed values.

def observed_text(separation: separators.Separation, index: int, outcome_roles: frozenset[str] = frozenset()) -> str:
    """An expression question's call results under the disagreement at the probe index: a witness's names that are not the
    probe's inputs, not the outcome roles, and not role-at-event keys."""
    if index >= len(separation.witnesses):
        return ""
    inputs = {name for name, _value in separation.probes[index].assignment}
    lines = [f"{name} = {_value_text(value)}" for name, value in separation.witnesses[index]
             if "@" not in name and name not in inputs and name not in outcome_roles]
    return "\n".join(lines)


def _value_text(value: object) -> str:
    if value is UNLISTED:
        return UNLISTED_TEXT
    if values.is_raised(value):
        return f"{RAISES_TEXT} {value.exception}"
    return repr(value)


def _earlier_results(calls: tuple[histories.Call, ...], event: str) -> frozenset[str]:
    """The result roles bound at calls strictly before event: the observations an expectation at event is checked against."""
    if event not in {call.event for call in calls}:
        raise ValueError(f"the event {event} is not in the sequence")
    names: set[str] = set()
    for call in calls:
        if call.event == event:
            break
        if call.result is not None:
            names.add(call.result)
    return frozenset(names)


def _observed_before(separation: separators.Separation, index: int, calls: tuple[histories.Call, ...],
                     event: str) -> tuple[tuple[str, object], ...]:
    earlier = _earlier_results(calls, event)
    if index >= len(separation.witnesses):
        return ()
    return tuple((name, value) for name, value in separation.witnesses[index] if name in earlier)


# Readings of an expression unit.

def _prediction_text(prediction: separators.Prediction) -> str:
    """Rendered by the prediction's kind: "allows", "allows_nothing" or "no_return" (each reads differently)."""
    if prediction.kind == "no_return":
        return _NO_RETURN
    if prediction.kind == "allows_nothing":
        return _ALLOWS_NOTHING
    if prediction.kind != "allows":
        raise ValueError(f"unknown prediction kind: {prediction.kind}")
    if not prediction.allowed:
        raise ValueError("an allows prediction names at least one value")
    if len(prediction.allowed) == 1:
        return f"returns {_value_text(prediction.allowed[0])}"
    return "returns one of " + ", ".join(_value_text(value) for value in prediction.allowed)


# Readings of a history sequence.

def _first_disagreement(describing: list[tuple[str, tuple[histories.Expect, ...]]]) -> tuple[int | None, str | None]:
    """The first position where the describing readings' expectations differ, and the event there; when they agree,
    position 0 of the first reading with an expectation. (None, None) when no reading has an expectation."""
    longest = max((len(expects) for _label, expects in describing), default=0)
    for position in range(longest):
        seen = [expects[position] if position < len(expects) else None for _label, expects in describing]
        if any(expect != seen[0] for expect in seen):
            event = next(expect.event for expect in seen if expect is not None)
            return position, event
    for _label, expects in describing:
        if expects:
            return 0, expects[0].event
    return None, None


def _result_of(calls: tuple[histories.Call, ...], event: str) -> str | None:
    return next((call.result for call in calls if call.event == event), None)


def _side_text(expects: tuple[histories.Expect, ...], position: int, calls: tuple[histories.Call, ...],
               env: dict[str, object]) -> str:
    if position >= len(expects):
        return _NO_EXPECTATION
    expect = expects[position]
    if expect.kind == "raise":
        return _expect_text(expect)
    term = _term(expect)
    result = _result_of(calls, expect.event)
    if expect.kind == "return":
        if result is None:
            return _expect_text(expect)
        term = terms.Op("eq", (terms.Role(result, ""), term))
    return _evaluated_or_rendered(term, env, result)


def _evaluated_or_rendered(term: terms.Term, env: dict[str, object], result: str | None) -> str:
    """The expectation with the observed values substituted. Closed (no role left): True states nothing about the
    event's result role, False allows no outcome for these calls, and an undefined value is rendered as its term. An
    equation role == t with t closed is evaluated to "role == value"."""
    try:
        substituted = terms.substitute(term, {name: terms.Lit(value) for name, value in env.items()})
    except ValueError:
        substituted = term
    if _closed(substituted):
        value = evaluate.evaluate(substituted, {})
        if value is True and result is not None:
            return f"states nothing about {result}"
        if value is False:
            return _ALLOWS_NOTHING
    if isinstance(substituted, terms.Op) and substituted.name == "eq" and len(substituted.args) == 2:
        for role, other in (substituted.args, substituted.args[::-1]):
            if isinstance(role, terms.Role) and _closed(other):
                value = evaluate.evaluate(other, {})
                if not isinstance(value, evaluate.Undefined):
                    return f"{role.name} == {_value_text(value)}"
    return _shown(substituted)


def _closed(term: terms.Term) -> bool:
    return not (terms.free_roles(term) or terms.free_vars(term) or terms.at_events(term))


def _expect_text(expect: histories.Expect) -> str:
    if expect.kind == "raise":
        return f"raises {expect.exception} at {expect.event}"
    return f"{expect.event} returns {_shown(_term(expect))}"


def _term(expect: histories.Expect) -> terms.Term:
    if expect.term is None:
        raise ValueError(f"the {expect.kind} at {expect.event} has no term")
    return expect.term


# The question.

def residual_question(residual, brief: Brief) -> Question:
    """A Detective intent residual as a question (the lead's decision, 2026-12-05): the call at the witness input; A is the
    candidate's outcome, B the mutant's. It carries no rivals (kappa 1, rival_ids empty)."""
    readings = (Reading("A", residual.original), Reading("B", residual.mutant))
    return Question(residual.probe, 1, calls_text(residual.probe, None, brief), "", readings, (), (("B", ()),))


# The collision's repair question and the triage question (Phase 2S, unit 5).

_ANY_VALUE = "any value the other sentences allow (the writer chooses)"


def repair_question(repair: op_repair.Repair, brief: Brief, obligations: tuple, ceiling: int | None = None) -> Question:
    """A collision asked at its witness in R. A is the brief as written, which allows no outcome for these calls; then one
    letter per repair rival, in the order of repair.rivals, each with its operator's reading (the lead's decision). At a state probe
    (Phase 2M, the lead's decision, 2026-12-08) the calls are the history derived for the probe, which needs the instrument ceiling, and
    each reading's outcome is worded as a state outcome."""
    by_id = {ob.id: ob for ob in obligations}
    group = ", ".join(_premise_text(by_id[oid], brief) for oid in repair.group)
    readings = [Reading("A", f"the brief as written, {group}, {_ALLOWS_NOTHING}")]
    letters: list[tuple[str, tuple[str, ...]]] = []
    for index, generated in enumerate(repair.rivals):
        letter = chr(ord("B") + index)
        readings.append(Reading(letter, _repair_outcome(repair, index, by_id, brief)))
        letters.append((letter, (_repair_rival(generated).id,)))
    rival_ids = tuple(_repair_rival(generated).id for generated in repair.rivals)
    return Question(repair.witness, repair.kappa, _repair_calls(repair, brief, obligations, ceiling), "", tuple(readings),
                    rival_ids, tuple(letters))


def _repair_calls(repair: op_repair.Repair, brief: Brief, obligations: tuple, ceiling: int | None) -> str:
    if repair.witness.kind != "state":
        return calls_text(repair.witness, None, brief)
    if ceiling is None:
        raise ValueError("a repair question over a state probe needs the instrument ceiling")
    derived = state_tests.derive(brief, obligations, repair.witness.unit[:-1], repair.witness, (), ceiling)
    return calls_text(repair.witness, derived.history_obligation.history.calls, brief)


def _repair_text(repair: op_repair.Repair, prediction: separators.Prediction) -> str:
    return _state_outcome_text(prediction) if repair.witness.kind == "state" else _prediction_text(prediction)


def _repair_rival(generated: Generated) -> Rival:
    """A repair rival is a generated rival: its Rival is never None."""
    if generated.rival is None:
        raise ValueError("a repair rival carries its Rival")
    return generated.rival


def _premise_text(ob: Obligation, brief: Brief) -> str:
    """The premise's span text in double quotes, then its id in brackets. A premise with no span of the brief (one an
    answer added, which has no span) is its claim rendered by render_term, then its id in brackets (the lead's decision,
    2026-12-05, Phase 2S unit 6 prerequisite): it does not raise."""
    span = ob.provenance.span
    entry = next((s for s in brief.spans if span is not None and (s.start, s.end) == span), None)
    if entry is None:
        return f"{_claim_text(ob)} [{ob.id}]"
    return f'"{entry.text}" [{ob.id}]'


def _claim_text(ob: Obligation) -> str:
    """The claim as the person reads it (the lead's decision, 2026-12-05)."""
    return _shown(claim(ob))


def _raises_for_the_person(exception: str) -> str:
    return f"{RAISES_TEXT} {exception}"


def _shown(term: terms.Term) -> str:
    """The term as the person reads it: render_term of _person_term, one walk, with a raise written `raises E` as an
    outcome is (render_term keeps `raises(E)`, a display that is not Python, by default)."""
    return render_term(_person_term(term), _raises_for_the_person)


def _person_term(term: terms.Term) -> terms.Term:
    """The term with each implication whose antecedent is `not True` replaced by its consequent, so that an obligation with
    applicability True reads as its body (or its negation): the wrapper obligations.claim adds is not shown to the person."""
    if isinstance(term, terms.Apply):
        return terms.Apply(term.relation, tuple(_person_term(arg) for arg in term.args))
    if not isinstance(term, terms.Op):
        return term
    args = tuple(_person_term(arg) for arg in term.args)
    if term.name == "or" and len(args) == 2 and args[0] == terms.Op("not", (terms.Lit(True),)):
        return args[1]
    return terms.Op(term.name, args)


def _repair_outcome(repair: op_repair.Repair, index: int, by_id: dict, brief: Brief) -> str:
    """The reading of one repair rival, by its operator. The prediction is predictions[1 + index]."""
    rival = _repair_rival(repair.rivals[index])
    prediction = repair.predictions[1 + index]
    region = _shown(repair.region)
    if rival.operator == op_repair.YIELD:
        many = prediction.kind == "allows" and len(prediction.allowed) > 1
        outcome = _ANY_VALUE if many else _repair_text(repair, prediction)
        return f"{_premise_text(by_id[rival.obligation_id], brief)} does not apply where {region}; {outcome}"
    if rival.operator == op_repair.NEAREST:
        return (f"{_premise_text(by_id[rival.obligation_id], brief)} gives way to the nearest value the other sentences "
                f"allow where {region}; {_repair_text(repair, prediction)}")
    if rival.operator == op_repair.EXCLUDE:
        return f"{_shown(repair.requirement)} always holds, so these calls are never made"
    raise ValueError(f"unknown repair operator: {rival.operator}")


def triage_question(residual: detective_adapter.Residual, brief: Brief) -> Question:
    """A negative survivor asked "A: only y; B: y' is also acceptable". B is acknowledged free: it has no rival and no
    obligation, and it never pins the mutant's value. The caller routes the residual; this does not read its sign."""
    readings = (Reading("A", f"only {residual.original}"), Reading("B", f"{residual.mutant} is also acceptable"))
    return Question(residual.probe, 1, calls_text(residual.probe, None, brief), "", readings, (), (("B", ()),))


PEER_YES = "yes, this is what it means"
PEER_NO = "no"


def is_confirmation(question: Question) -> bool:
    """A peer question that asks whether the 4B's one reading is what the sentence means (Phase 2L, unit 11)."""
    return question.peers and tuple(r.outcome for r in question.readings) == (PEER_YES, PEER_NO)


def _peer_first_line(question: Question) -> str:
    """The first line of a peer question: no line of it says which reading is the brief's."""
    if is_confirmation(question):
        return f'The sentence "{question.sentence}" was read by the 4B only, as:'
    return f'The sentence "{question.sentence}" can mean:'


def render(question: Question) -> str:
    lines = [_peer_first_line(question), question.calls] if question.peers else [question.calls]
    if question.observed:
        lines += ["If the calls return:", question.observed]
    lines += [f"{reading.label}: {reading.outcome}" for reading in question.readings]
    labels = [reading.label for reading in question.readings]
    lines.append(f"Which do you want: {_choice_text(labels)}?")
    return "\n".join(lines)


def _choice_text(labels: list[str]) -> str:
    if len(labels) == 1:
        return labels[0]
    return ", ".join(labels[:-1]) + " or " + labels[-1]


def answers_for(question: Question, letter: str, authority: str) -> tuple[resolvers.Answer, ...]:
    """The person's choice as one Answer per rival id of the question. "A" picks the brief's reading: every rival is
    "target". A rival letter picks that letter's rivals: "chosen" for them, "other" for the rest."""
    if question.peers:
        raise ValueError("a peer question has no rival answers: use reading_ask.choice_of and reading_premises.answer_premise")
    labels = [reading.label for reading in question.readings]
    if letter not in labels:
        raise ValueError(f"{letter} is not a reading of this question")
    if letter == "A":
        choices = {rival_id: "target" for rival_id in question.rival_ids}
    else:
        members = dict(question.letters)[letter]
        choices = {rival_id: "chosen" if rival_id in members else "other" for rival_id in question.rival_ids}
    return tuple(resolvers.Answer(rival_id, choices[rival_id], authority) for rival_id in question.rival_ids)


def questions(plan: separators.Plan, kappas: tuple[tuple[separators.Probe, int], ...],
              resolutions: tuple[resolvers.Resolution, ...], generated: tuple[Generated, ...], brief: Brief,
              obligations: tuple, ceiling: int | None = None) -> tuple[Question, ...]:
    """ceiling is the instrument ceiling, which a question over a state probe needs to derive its history (a state probe with none is a
    ValueError); every other question is made without it."""
    pending = {r.rival_id for r in resolutions if r.code == "pending_teacher"}
    ranked = sorted(((i, probe, k) for i, (probe, k) in enumerate(kappas) if k > 0), key=lambda t: (-t[2], t[0]))
    return tuple(q for _i, probe, k in ranked
                 for q in _questions_at(plan, probe, k, pending, generated, brief, obligations, ceiling))


def _questions_at(plan: separators.Plan, probe: separators.Probe, kappa: int, pending: set[str],
                  generated: tuple[Generated, ...], brief: Brief, obligations: tuple, ceiling: int | None = None) -> tuple[Question, ...]:
    separated = [(sep, sep.probes.index(probe)) for sep in plan.separations
                 if sep.rival_id in pending and probe in sep.probes]
    if len(separated) != kappa:
        raise ValueError(f"κ of {'.'.join(map(str, probe.unit))} is {kappa}, but {len(separated)} pending rivals are separated")
    if probe.kind == "history":
        ids = tuple(sep.rival_id for sep, _i in separated)
        return (_history_question(probe, kappa, separated, ids, generated, brief, obligations),)
    if probe.kind == "state":
        ids = tuple(sep.rival_id for sep, _i in separated)
        return (_state_question(probe, kappa, separated, ids, generated, brief, obligations, ceiling),)
    called = [pair for pair in separated if _is_call(*pair)]
    outcome = [pair for pair in separated if not _is_call(*pair)]
    asked: list[Question] = []
    if called:
        ids = tuple(sep.rival_id for sep, _i in called)
        asked.append(_call_question(probe, len(called), called, ids, generated, brief, obligations))
    if outcome:
        ids = tuple(sep.rival_id for sep, _i in outcome)
        asked.append(_expression_question(probe, len(outcome), outcome, ids, brief))
    return tuple(asked)


def _is_call(separation: separators.Separation, index: int) -> bool:
    return index < len(separation.directions) and separation.directions[index] == "call_question"


def _call_question(probe: separators.Probe, kappa: int, separated: list, rival_ids: tuple[str, ...],
                   generated: tuple[Generated, ...], brief: Brief, obligations: tuple) -> Question:
    """An input condition's rivals differ only in whether the function is ever called at these inputs: "Is <f> ever
    called with <args>?". A is the brief's reading's answer, "yes" or "no", with the reading in brackets; each distinct
    rival answer-and-reading gets the next letter. It carries only the call_question rivals: a probe that
    other rivals separate too gives a second question for those (the lead's decision)."""
    asked = [(sep, i) for sep, i in separated if _is_call(sep, i)]
    by_rival = {e.rival.id: e for e in generated if e.code == "generated" and e.rival is not None}
    target = next(ob for ob in obligations if ob.id == by_rival[asked[0][0].rival_id].obligation_id)
    readings, letters = _assemble(
        _called_text(asked[0][0].target[asked[0][1]], target.body, target.sign),
        [(sep.rival_id, _called_text(sep.rival[i], _rival_of(by_rival, sep).body, _rival_of(by_rival, sep).sign))
         for sep, i in asked])
    return Question(probe, kappa, _call_text(probe, brief), "", readings, rival_ids, letters)


def _call_text(probe: separators.Probe, brief: Brief) -> str:
    call = _expression_calls(probe, brief).split("\n")[-1]
    return f"Is {call.split('(')[0]} ever called with {call.split('(', 1)[1][:-1]}?"


def _rival_of(by_rival: dict, separation: separators.Separation):
    return by_rival[separation.rival_id].rival.rival


def _bracketed(text: str) -> str:
    """The reading in brackets: render_term already brackets a comparison."""
    return text if text.startswith("(") and text.endswith(")") else f"({text})"


def _called_text(prediction: separators.Prediction, body: terms.Term, sign: str = "required") -> str:
    """"yes" where the reading allows the call, "no" where it never calls there, with the reading in brackets and its
    sign when it is not required: forbidden "(not (low <= high))", permitted "(low <= high may or may not hold)"."""
    answer = "yes" if prediction.kind == "allows" else "no"
    return f"{answer} {_signed(_bracketed(_shown(body)), sign)}"


def _signed(bracketed: str, sign: str) -> str:
    """The reading's text with its sign (the lead's decision): no two letters render identically unless they mean the same."""
    if sign == "forbidden":
        return f"(not {bracketed})"
    if sign == "permitted":
        return f"({bracketed[1:-1]} may or may not hold)"
    return bracketed


def _expression_question(probe: separators.Probe, kappa: int, separated: list, rival_ids: tuple[str, ...],
                         brief: Brief) -> Question:
    first, index = separated[0]
    readings, letters = _assemble(_prediction_text(first.target[index]),
                                  [(sep.rival_id, _prediction_text(sep.rival[i])) for sep, i in separated])
    return Question(probe, kappa, calls_text(probe, None, brief),
                    observed_text(first, index, _outcome_roles(probe, brief)), readings, rival_ids, letters)


def _assemble(target_text: str, rival_texts: list[tuple[str, str]]) -> tuple[tuple[Reading, ...], tuple]:
    """The readings and letters: A is the brief's reading; each distinct rendered outcome among the rivals gets the next
    letter (B, C, ...), in plan order. A rival whose outcome renders as A's joins no letter (it stays in rival_ids)."""
    order: list[str] = []
    members: dict[str, list[str]] = {}
    for rival_id, text in rival_texts:
        if text == target_text:
            continue
        if text not in members:
            order.append(text)
            members[text] = []
        members[text].append(rival_id)
    letters = [chr(ord("B") + n) for n in range(len(order))]
    readings = (Reading("A", target_text),) + tuple(Reading(letter, text) for letter, text in zip(letters, order))
    return readings, tuple((letter, tuple(members[text])) for letter, text in zip(letters, order))


def _state_question(probe: separators.Probe, kappa: int, separated: list, rival_ids: tuple[str, ...],
                    generated: tuple[Generated, ...], brief: Brief, obligations: tuple, ceiling: int | None) -> Question:
    """A state region asked as the history derived for its probe (the constructor, the witness, the call, the observations that separate
    the readings) and each reading's predicted outcome, the state worded by restatement.words (Phase 2M, unit 12)."""
    if ceiling is None:
        raise ValueError("a question over a state probe needs the instrument ceiling")
    by_rival = {e.rival.id: e for e in generated if e.code == "generated" and e.rival is not None}
    entries = tuple(by_rival[sep.rival_id] for sep, _i in separated)
    derived = state_tests.derive(brief, obligations, probe.unit[:-1], probe, entries, ceiling)
    first, index = separated[0]
    readings, letters = _assemble(_state_outcome_text(first.target[index]),
                                  [(sep.rival_id, _state_outcome_text(sep.rival[i])) for sep, i in separated])
    return Question(probe, kappa, calls_text(probe, derived.history_obligation.history.calls, brief), "", readings, rival_ids, letters)


def _state_outcome_text(prediction: separators.Prediction) -> str:
    """A reading's predicted outcome at a state probe: the state after the call, in words, and what the call returns or raises."""
    if prediction.kind == "allows_nothing":
        return _ALLOWS_NOTHING
    if not prediction.allowed:
        raise ValueError("an allows prediction names at least one outcome")
    texts = [_joint_text(joint) for joint in prediction.allowed]
    return texts[0] if len(texts) == 1 else "allows one of: " + " | ".join(texts)


def _joint_text(joint: object) -> str:
    assert isinstance(joint, tuple)
    parts: list[str] = []
    for key, value in joint:
        if "@" in key:
            parts.append(f"{restatement.words(terms.AtEvent(key.split('@')[0], 'after'))} is {_value_text(value)}")
        elif values.is_raised(value):
            parts.append(f"{RAISES_TEXT} {value.exception}")
        elif value is not None:
            parts.append(f"returns {_value_text(value)}")
    return "; ".join(parts) or "changes nothing and returns nothing"


def _history_question(probe: separators.Probe, kappa: int, separated: list, rival_ids: tuple[str, ...],
                      generated: tuple[Generated, ...], brief: Brief, obligations: tuple) -> Question:
    target = _history_of(probe, obligations)
    sequence = _sequence(probe, target, generated, rival_ids)
    first, index = separated[0]
    entries = [("A", target.history.calls, first.target[index].expects)] + [
        (sep.rival_id, _rival_obligation(generated, sep.rival_id).history.calls, sep.rival[i].expects)
        for sep, i in separated]
    describing = [(label, expects) for label, calls, expects in entries if calls == sequence]
    position, event = _first_disagreement(describing)
    env = _env(first, index, sequence, event)
    texts = [(label, _history_reading(calls, expects, sequence, position, env)) for label, calls, expects in entries]
    readings, letters = _assemble(texts[0][1], texts[1:])
    observed = _observed_text(first, index, sequence, event)
    return Question(probe, kappa, calls_text(probe, sequence, brief), observed, readings, rival_ids, letters)


def _history_reading(calls: tuple[histories.Call, ...], expects: tuple[histories.Expect, ...],
                     sequence: tuple[histories.Call, ...], position: int | None, env: dict[str, object]) -> str:
    if calls != sequence:
        return _STATES_NOTHING
    if position is None:
        return _NO_EXPECTATION
    return _side_text(expects, position, sequence, env)


def _sequence(probe: separators.Probe, target: HistoryObligation, generated: tuple[Generated, ...],
              rival_ids: tuple[str, ...]) -> tuple[histories.Call, ...]:
    """The calls of the probe's own sequence: the target's, or a rival's, as the probe's events say."""
    if probe.events == tuple(call.event for call in target.history.calls):
        return target.history.calls
    for rival_id in rival_ids:
        calls = _rival_obligation(generated, rival_id).history.calls
        if probe.events == tuple(call.event for call in calls):
            return calls
    raise ValueError("no sequence of this question has the probe's events")


def _env(separation: separators.Separation, index: int, calls: tuple[histories.Call, ...],
         event: str | None) -> dict[str, object]:
    """The observed values, by role, that substitute into an expectation at event (an unlisted value does not)."""
    if event is None:
        return {}
    return {name: value for name, value in _observed_before(separation, index, calls, event) if value is not UNLISTED}


def _observed_text(separation: separators.Separation, index: int, calls: tuple[histories.Call, ...],
                   event: str | None) -> str:
    if event is None:
        return ""
    return "\n".join(f"{name} = {_value_text(value)}"
                     for name, value in _observed_before(separation, index, calls, event))


def _outcome_roles(probe: separators.Probe, brief: Brief) -> frozenset[str]:
    """An expression unit's return role: the roles_for entry that is not an input."""
    inputs = {name for name, _value in probe.assignment}
    return frozenset(name for name in roles_for(brief.declarations, probe.unit) if name not in inputs)


def _history_of(probe: separators.Probe, obligations: tuple) -> HistoryObligation:
    for ob in obligations:
        if isinstance(ob, HistoryObligation) and ob.id == probe.unit[1]:
            return ob
    raise ValueError(f"no history obligation {probe.unit[1]} for a history probe")


def _rival_obligation(generated: tuple[Generated, ...], rival_id: str) -> HistoryObligation:
    """The rival's obligation from the generated entries the plan was made from (the one source of truth)."""
    for entry in generated:
        if entry.code == "generated" and entry.rival is not None and entry.rival.id == rival_id:
            if not isinstance(entry.rival.rival, HistoryObligation):
                raise ValueError(f"the rival {rival_id} of a history probe is not a history")
            return entry.rival.rival
    raise ValueError(f"no generated rival {rival_id} for a history question")
