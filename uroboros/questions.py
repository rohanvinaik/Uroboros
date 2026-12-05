"""A question to the person: the separating history as concrete public calls, each reading's predicted outcome, asking
which the person wants (docs/SEMANTIC_COMPUTER.md, Rival resolution; docs/BUILD_SPEC.md, L4, unit 4).

Frozen interface (L4, unit 4):
    Reading(label, outcome): frozen dataclass. label "A" (the brief's reading as checked) or "B" (the rival reading).
    Question(probe, kappa, calls, observed, readings, rival_ids): frozen dataclass.
    calls_text(probe, obligation, brief) -> str: the separating history as concrete public calls, Python, one statement
        per line. An expression unit: the callable with its probe's inputs, as "<module>.<name>(<param>=<repr>, ...)"; a
        method: a comment naming the receiver ("# obj: an instance of <module>.<Class>"), then "obj.<method>(...)" (no
        constructor call is invented). A history unit: its calls, rendered by
        review.history_lines with the params replaced by the probe's values (terms.substitute), and no expectations; each
        call line ends with "  # e<n>", its event, so a raise or return can be matched to a call.
    observed_text(separation, index, outcome_roles) -> str: the call results' witness values at the separation's probe index,
        one "name = value" per line, "" if none. An expression unit's return role is excluded (it is the predicted outcome).
        A value nothing names is "a value the brief never names".
    expression_readings(separation, index) -> (Reading, Reading): each reading's return prediction at the probe index, by
        its kind: "returns one of ..." / "returns ..." / "allows no outcome for these calls" / "returns nothing (...)".
    history_observed(separation, index, obligation) -> str: the witness values of the result roles bound at calls strictly
        before the first event where the readings disagree (the observations that expectation is checked against).
    history_readings(separation, index, obligation) -> (Reading, Reading): at that first disagreeing event, each reading's
        expectation with the earlier observed values substituted; an equation role == t with t closed is evaluated to
        "role == value", otherwise the substituted term is rendered. A raise renders "raises X at <event>".
    render(question) -> str: the calls; then "If the calls return:" and the observed values (only when there are some);
        then "A: ..." and "B: ..."; then "Which do you want: A or B?".

    questions(plan, kappas, resolutions, generated, brief, obligations) -> tuple[Question, ...]: one question per probe with κ > 0,
        ordered by κ descending, ties in plan-separation order (kappas is resolvers.kappa's output, in that order).
        A question's rival_ids are the rivals with resolution pending_teacher that its probe separates, in plan order (exactly
        what κ counts); its readings are those of the first of them. generated is the tuple of operators.Generated the plan
        was made from: a history rival's obligation is looked up there by rival id. A rival whose calls differ from the
        target's (a reorder): the question's calls are the rival's sequence; A states nothing for these calls ("states
        nothing for the calls in this order"); B is the rival's first expectation, with the values observed before its event. Its calls are for a history unit (("history", id), whose
        HistoryObligation is among the obligations) or an expression unit. A kappas value that differs from the count of
        those rivals is a ValueError.

Standard library only.
"""

import dataclasses
from dataclasses import dataclass

from uroboros import evaluate, histories, resolvers, review, separators, terms
from uroboros.brief import Brief, roles_for
from uroboros.evaluate import UNLISTED
from uroboros.obligations import HistoryObligation
from uroboros.operators import Generated
from uroboros.proposal_expr import render_term

UNLISTED_TEXT = "a value the brief never names"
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


def calls_text(probe: separators.Probe, obligation, brief: Brief) -> str:
    """Branches on the probe's kind. A history probe needs its HistoryObligation; an expression probe needs none."""
    if probe.kind == "history":
        if not isinstance(obligation, HistoryObligation):
            raise ValueError("a history probe needs its history obligation")
        return _history_calls(obligation, probe)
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


def _history_calls(obligation: HistoryObligation, probe: separators.Probe) -> str:
    mapping: dict[str, terms.Term] = {name: terms.Lit(value) for name, value in probe.assignment}
    calls = tuple(_substituted(call, mapping) for call in obligation.history.calls)
    lines = review.history_lines(histories.History(calls, ()))
    if len(lines) != len(calls):
        raise ValueError("the history's calls and their lines differ in number")
    return "\n".join(f"{line}  # {call.event}" for line, call in zip(lines, calls))


def _substituted(call: histories.Call, mapping: dict[str, terms.Term]) -> histories.Call:
    return dataclasses.replace(
        call,
        args=tuple(terms.substitute(arg, mapping) for arg in call.args),
        kwargs=tuple((name, terms.substitute(value, mapping)) for name, value in call.kwargs),
    )


def observed_text(separation: separators.Separation, index: int, outcome_roles: frozenset[str] = frozenset()) -> str:
    """The call results' values under the disagreement at the probe index: a witness's names that are not the probe's
    inputs, not an expression unit's return role (outcome_roles: the outcome the readings predict, not an observed call
    result), and not role-at-event keys."""
    if index >= len(separation.witnesses):
        return ""
    inputs = {name for name, _value in separation.probes[index].assignment}
    lines = [f"{name} = {_value_text(value)}" for name, value in separation.witnesses[index]
             if "@" not in name and name not in inputs and name not in outcome_roles]
    return "\n".join(lines)


def _value_text(value: object) -> str:
    return UNLISTED_TEXT if value is UNLISTED else repr(value)


def expression_readings(separation: separators.Separation, index: int) -> tuple[Reading, Reading]:
    """The two readings' return predictions at the probe index, rendered by each prediction's kind."""
    target, rival = separation.target[index], separation.rival[index]
    return Reading("A", _prediction_text(target)), Reading("B", _prediction_text(rival))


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


def _disagreement(separation: separators.Separation, index: int) -> tuple[int, histories.Expect]:
    """The position of the first grounded expectation where the two readings differ, and the expectation there (the
    target's, or the rival's when the target has none at that position). ValueError when the expectations are equal."""
    target = separation.target[index].expects
    rival = separation.rival[index].expects
    for position in range(max(len(target), len(rival))):
        if position >= len(target) or position >= len(rival) or target[position] != rival[position]:
            return position, target[position] if position < len(target) else rival[position]
    raise ValueError("the two readings' expectations do not differ, so no event is in question")


def _earlier_results(obligation: HistoryObligation, event: str) -> frozenset[str]:
    """The result roles bound at calls strictly before event: the observations an expectation at event is checked against."""
    if event not in {call.event for call in obligation.history.calls}:
        raise ValueError(f"the event {event} is not in the history")
    names: set[str] = set()
    for call in obligation.history.calls:
        if call.event == event:
            break
        if call.result is not None:
            names.add(call.result)
    return frozenset(names)


def _earlier_witness(separation: separators.Separation, index: int, earlier: frozenset[str]) -> tuple[tuple[str, object], ...]:
    if index >= len(separation.witnesses):
        return ()
    return tuple((name, value) for name, value in separation.witnesses[index] if name in earlier)


def history_observed(separation: separators.Separation, index: int, obligation: HistoryObligation) -> str:
    """The earlier results' witness values at the event the readings first disagree at: "name = value" per line."""
    return _observed_before(separation, index, obligation, _disagreement(separation, index)[1].event)


def _observed_before(separation: separators.Separation, index: int, obligation: HistoryObligation, event: str) -> str:
    earlier = _earlier_witness(separation, index, _earlier_results(obligation, event))
    return "\n".join(f"{name} = {_value_text(value)}" for name, value in earlier)


def _env(separation: separators.Separation, index: int, obligation: HistoryObligation, event: str) -> dict[str, object]:
    """The observed values, by role, that substitute into an expectation at event (an unlisted value does not)."""
    earlier = _earlier_witness(separation, index, _earlier_results(obligation, event))
    return {name: value for name, value in earlier if value is not UNLISTED}


def history_readings(separation: separators.Separation, index: int, obligation: HistoryObligation) -> tuple[Reading, Reading]:
    """Each reading's expectation at the first event where the readings disagree, with the earlier observed values
    substituted. An equation role == t with t closed is evaluated to "role == value"; anything else is rendered as its term."""
    position, expect = _disagreement(separation, index)
    env = _env(separation, index, obligation, expect.event)
    target = separation.target[index].expects
    rival = separation.rival[index].expects
    return (Reading("A", _side_text(target, position, obligation, env)),
            Reading("B", _side_text(rival, position, obligation, env)))


def _side_text(expects: tuple[histories.Expect, ...], position: int, obligation: HistoryObligation,
               env: dict[str, object]) -> str:
    if position >= len(expects):
        return _NO_EXPECTATION
    expect = expects[position]
    if expect.kind == "raise":
        return _expect_text(expect)
    result = _result_of(obligation, expect.event)
    term = _term(expect)
    if expect.kind == "return":
        if result is None:
            return _expect_text(expect)
        term = terms.Op("eq", (terms.Role(result, ""), term))
    return _evaluated_or_rendered(term, env)


def _result_of(obligation: HistoryObligation, event: str) -> str | None:
    return next((call.result for call in obligation.history.calls if call.event == event), None)


def _evaluated_or_rendered(term: terms.Term, env: dict[str, object]) -> str:
    try:
        substituted = terms.substitute(term, {name: terms.Lit(value) for name, value in env.items()})
    except ValueError:
        substituted = term
    if isinstance(substituted, terms.Op) and substituted.name == "eq" and len(substituted.args) == 2:
        for role, other in (substituted.args, substituted.args[::-1]):
            if isinstance(role, terms.Role) and _closed(other):
                value = evaluate.evaluate(other, {})
                if not isinstance(value, evaluate.Undefined):
                    return f"{role.name} == {_value_text(value)}"
    return render_term(substituted)


def _closed(term: terms.Term) -> bool:
    return not (terms.free_roles(term) or terms.free_vars(term) or terms.at_events(term))


def _expect_text(expect: histories.Expect) -> str:
    if expect.kind == "raise":
        return f"raises {expect.exception} at {expect.event}"
    return f"{expect.event} returns {render_term(_term(expect))}"


def _term(expect: histories.Expect) -> terms.Term:
    if expect.term is None:
        raise ValueError(f"the {expect.kind} at {expect.event} has no term")
    return expect.term


def render(question: Question) -> str:
    lines = [question.calls]
    if question.observed:
        lines += ["If the calls return:", question.observed]
    lines += [f"{reading.label}: {reading.outcome}" for reading in question.readings]
    lines.append("Which do you want: A or B?")
    return "\n".join(lines)


def questions(plan: separators.Plan, kappas: tuple[tuple[separators.Probe, int], ...],
              resolutions: tuple[resolvers.Resolution, ...], generated: tuple[Generated, ...], brief: Brief,
              obligations: tuple) -> tuple[Question, ...]:
    pending = {r.rival_id for r in resolutions if r.code == "pending_teacher"}
    ranked = sorted(((i, probe, k) for i, (probe, k) in enumerate(kappas) if k > 0), key=lambda t: (-t[2], t[0]))
    return tuple(_question(plan, probe, k, pending, generated, brief, obligations) for _i, probe, k in ranked)


def _question(plan: separators.Plan, probe: separators.Probe, kappa: int, pending: set[str],
              generated: tuple[Generated, ...], brief: Brief, obligations: tuple) -> Question:
    separated = [(sep, sep.probes.index(probe)) for sep in plan.separations
                 if sep.rival_id in pending and probe in sep.probes]
    if len(separated) != kappa:
        raise ValueError(f"κ of {'.'.join(map(str, probe.unit))} is {kappa}, but {len(separated)} pending rivals are separated")
    first, index = separated[0]
    rival_ids = tuple(sep.rival_id for sep, _i in separated)
    if probe.kind != "history":
        return Question(probe, kappa, calls_text(probe, None, brief),
                        observed_text(first, index, _outcome_roles(probe, brief, False)),
                        expression_readings(first, index), rival_ids)
    target = _history_of(probe, obligations)
    rival = _rival_obligation(generated, first.rival_id)
    if rival.history.calls != target.history.calls:
        return _reordered(probe, kappa, first, index, rival, brief, rival_ids)
    return Question(probe, kappa, calls_text(probe, target, brief), history_observed(first, index, target),
                    history_readings(first, index, target), rival_ids)


def _reordered(probe: separators.Probe, kappa: int, separation: separators.Separation, index: int,
               rival: HistoryObligation, brief: Brief, rival_ids: tuple[str, ...]) -> Question:
    """A rival with other calls than the target's: the question's calls are the rival's call sequence. A reading constrains
    nothing on a call sequence it does not describe, so A states nothing for these calls; B is the rival's first expectation,
    with the values observed before its event."""
    expects = separation.rival[index].expects
    if not expects:
        observed, readings = "", (Reading("A", _STATES_NOTHING), Reading("B", _NO_EXPECTATION))
    else:
        event = expects[0].event
        observed = _observed_before(separation, index, rival, event)
        readings = (Reading("A", _STATES_NOTHING),
                    Reading("B", _side_text(expects, 0, rival, _env(separation, index, rival, event))))
    return Question(probe, kappa, calls_text(probe, rival, brief), observed, readings, rival_ids)


def _rival_obligation(generated: tuple[Generated, ...], rival_id: str) -> HistoryObligation:
    """The rival's obligation from the generated entries the plan was made from (the one source of truth)."""
    for entry in generated:
        if entry.code == "generated" and entry.rival is not None and entry.rival.id == rival_id:
            if not isinstance(entry.rival.rival, HistoryObligation):
                raise ValueError(f"the rival {rival_id} of a history probe is not a history")
            return entry.rival.rival
    raise ValueError(f"no generated rival {rival_id} for a history question")


def _observed(separation: separators.Separation, index: int, probe: separators.Probe, brief: Brief,
              ob: HistoryObligation | None) -> str:
    if ob is not None:
        return history_observed(separation, index, ob)
    return observed_text(separation, index, _outcome_roles(probe, brief, False))


def _readings(separation: separators.Separation, index: int, ob: HistoryObligation | None) -> tuple[Reading, Reading]:
    if ob is not None:
        return history_readings(separation, index, ob)
    return expression_readings(separation, index)


def _outcome_roles(probe: separators.Probe, brief: Brief, history: bool) -> frozenset[str]:
    """An expression unit's return role: the roles_for entry that is not an input. A history has none."""
    if history:
        return frozenset()
    inputs = {name for name, _value in probe.assignment}
    declared = roles_for(brief.declarations, probe.unit)
    return frozenset(name for name in declared if name not in inputs)


def _history_of(probe: separators.Probe, obligations: tuple) -> HistoryObligation:
    for ob in obligations:
        if isinstance(ob, HistoryObligation) and ob.id == probe.unit[1]:
            return ob
    raise ValueError(f"no history obligation {probe.unit[1]} for a history probe")
