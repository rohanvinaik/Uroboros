"""A reading checked against the examples (docs/BUILD_SPEC.md, 2C unit 5a; decision 10). Every proposed reading is checked against
the brief's examples before it is confirmed, deterministically: a reading that cannot give an example's stated outcome at its input
is refused, by name, with the example's lines. Rohan, 2026-12-05: "What they propose needs to be checked to ensure it does not
violate a requirement that has been established".

Frozen interface (2C unit 5a):
    SOURCE = "example_check": the code source of these findings (codes.TABLE).
    Finding(example_id, code, deciding, detail): frozen. code is one of codes.codes_of("example_check"): consistent,
        contradicts_example, bounded, unsupported_query, not_decidable, defeats_default. deciding is the ids of the prose obligations that
        decide it (for defeats_default, the ids of the frame defaults the example defeats).
    check(unit_obligations, examples, brief, ceiling) -> tuple[Finding, ...]: one per example the unit speaks to, in block order.
        unit_obligations are the unit's readings, proposed or known; examples are the compiled obligations of the brief
        (example_compiler), never part of unit_obligations. An example that no reading's scope reaches is skipped: it has no Finding.

A point example is checked by solver.decide on its body, over the readings and one extra premise that pins its inputs, with the
planner's domains. refuted is contradicts_example; bounded and unsupported_query are their own codes (the check is not settled, so
the readings are not passed); inconsistent is a collision among the readings, which is Phase 2S's, so it is consistent; every other
verdict is consistent. A history example is checked against each history reading over the same calls: the example's stated outcome
must be among the outcomes separators.outcomes_at gives that reading at the history probe; a raise expectation is checked by its
event and class. An expression obligation scoped to a method is checked against a history example (the lead's decision,
2026-12-06): one that reads only the method's parameters and result is evaluated at each call of the example that calls the method, False
is contradicts_example; one that reads a state role or an event is not_decidable, a named residual that is not consistent and does not
block confirmation. A reading is checked as known: the solver refuses a proposed premise, and the check is of what the reading says.

A history example of a class with a known abstract value (Phase 2M, unit 11, design items 9 and 10) is decided by state_model.simulate over
the readings, taken as known, with frame_default.defaults of them added: at each call with a stated outcome, the solver decides the stated
value (a return) or class (a raise) at the step's state and arguments; refuted is contradicts_example when its deciding premises (the step's
and those of the steps that reached the state) hold no frame default. When they hold one or more, the example defeats the default: they are
suspended together (frame_default.settle, origin "example"), the check is run again without them, and the finding is defeats_default naming
them, the readings standing (it does not block a unit's confirmation; contradicts_example does). A step whose before-state is open (an
earlier step was not pinned) is allowed and never contradicts: the finding is consistent with the detail "state open after <call>".
not_decidable stays for a reading that reads a role outside the abstract value or an event, and for a class with no known abstract value.
lift(examples, brief, premises, ceiling) -> tuple[Obligation, ...]: for each step with a stated outcome whose before-state the model
pins, one Obligation, authority brief, provenance the example's lines, scoped to the method: applicability the conjunction of
parameter == literal and before.role == state value, body result == value or result == raises(E). Its id is <example id>.<event>. Its
status is known when the floor determines the before-state (no frame default among the steps that reached it) and interpolated when
the before-state rests on a default (Phase 2L, unit 12, Q6 and the lead's decision, 2026-12-09: a conclusion carries its weakest
support; the source stays the brief, and it is never a frame default). A step whose before-state is not pinned (an earlier step was
not) is not lifted and its example stays a test.

Standard library and the project's own non-model modules only.
"""

from dataclasses import dataclass, replace
from typing import Callable as Function

from uroboros import frame_default, histories, obligations, separators, solver, state_model, state_outcome, values
from uroboros.abstract_value import RESERVED_EVENTS, AbstractValue, role_key
from uroboros.brief import Brief, Callable, line_of
from uroboros.evaluate import UNLISTED, evaluate
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.scope import Scope, Unit, applies
from uroboros.terms import AtEvent, Lit, Op, Role, at_events, free_roles

SOURCE = "example_check"
_UNDECIDED = ("bounded", "unsupported_query")


@dataclass(frozen=True)
class Finding:
    example_id: str
    code: str
    deciding: tuple[str, ...]
    detail: str


def check(unit_obligations: tuple, examples: tuple, brief: Brief, ceiling: int) -> tuple[Finding, ...]:
    readings = tuple(_as_known(ob) for ob in unit_obligations)
    found = (_finding(example, readings, brief, ceiling) for example in examples)
    return tuple(finding for finding in found if finding is not None)


def _as_known(ob):
    return replace(ob, status="known") if ob.status == "proposed" else ob


def _finding(example, readings: tuple, brief: Brief, ceiling: int) -> Finding | None:
    if not any(_speaks_to(reading, example) for reading in readings):
        return None
    if isinstance(example, HistoryObligation):
        return _history_finding(example, readings, brief, ceiling)
    return _point_finding(example, readings, brief, ceiling)


def _speaks_to(reading, example) -> bool:
    """Whether the reading's scope reaches the example's unit (the solver's own rule: a scope applies to the units under it); a
    history example is also reached by a method obligation of its class, or of any class of its module."""
    return applies(reading.scope, example.scope.unit) or (isinstance(example, HistoryObligation) and _is_method_reading(reading, example))


def _lines(example, brief: Brief) -> str:
    start, end = example.provenance.span or (0, 0)
    first, last = line_of(brief.text, start), line_of(brief.text, end)
    return f"{first}" if first == last else f"{first} to {last}"


def _finding_of(example, brief: Brief, code: str, deciding: tuple[str, ...] = (), detail: str = "") -> Finding:
    lines = _lines(example, brief)
    if code == "contradicts_example":
        return Finding(example.id, code, deciding, f"contradicts the example at brief line {lines}")
    if code == "defeats_default":
        return Finding(example.id, code, deciding,
                       f"the example at brief line {lines} contradicts the readings only through the frame default {', '.join(deciding)}: "
                       "the default is suspended and the readings stand")
    if code == "consistent":
        return Finding(example.id, code, (), detail)
    if code == "not_decidable":
        return Finding(example.id, code, deciding, "not decidable from the example's calls")
    return Finding(example.id, code, (), f"the solver's {code}: the example at brief line {lines} is not checked")


# A point example.

def _point_finding(example: Obligation, readings: tuple, brief: Brief, ceiling: int) -> Finding | None:
    declared = _declared(brief, example)
    if declared is None:
        return None
    premises = tuple(ob for ob in readings if isinstance(ob, Obligation))
    pin = Obligation(_pin_id(premises, example), "required", example.applicability, example.scope, "known", example.provenance)
    held = premises + (pin,)
    context, domains = separators.expression_domains(brief, declared, held, (example,), _inputs(example), ceiling)
    decision = solver.decide(example.body, held, context, domains, ceiling)
    if decision.code == "refuted":
        return _finding_of(example, brief, "contradicts_example", tuple(i for i in decision.deciding if i != pin.id))
    if decision.code in _UNDECIDED:
        return _finding_of(example, brief, decision.code)
    return _finding_of(example, brief, "consistent")


def _declared(brief: Brief, example: Obligation) -> Callable | None:
    return next((c for c in brief.declarations.callables if c.path == example.scope.unit.path), None)


def _pin_id(premises: tuple, example: Obligation) -> str:
    taken = {ob.id for ob in premises} | {example.id, "query"}
    name = f"{example.id}_input"
    while name in taken:
        name += "_"
    return name


def _inputs(example: Obligation) -> dict[str, object]:
    """The example's inputs, from its applicability: a conjunction of role == literal."""
    parts = example.applicability.args if isinstance(example.applicability, Op) and example.applicability.name == "and" \
        else (example.applicability,)
    return {part.args[0].name: part.args[1].value for part in parts
            if isinstance(part, Op) and part.name == "eq" and isinstance(part.args[0], Role) and isinstance(part.args[1], Lit)}


# A history example.

def _history_finding(example: HistoryObligation, readings: tuple, brief: Brief, ceiling: int) -> Finding:
    modelled = _model_class(example, brief)
    verdicts = [(reading.id, verdict) for reading in readings
                if (verdict := _history_verdict(example, reading, brief, ceiling, modelled)) is not None]
    contradicting = tuple(oid for oid, verdict in verdicts if verdict == "contradicts_example")
    model = _model_verdict(example, readings, brief, ceiling, modelled) if modelled is not None else None
    if model is not None and model.code == "contradicts_example":
        contradicting += model.deciding
    if contradicting:
        return _finding_of(example, brief, "contradicts_example", contradicting)
    for code in _UNDECIDED:
        if any(verdict == code for _oid, verdict in verdicts) or (model is not None and model.code == code):
            return _finding_of(example, brief, code)
    if model is not None and model.code == "defeats_default":
        return _finding_of(example, brief, "defeats_default", model.deciding)
    residual = tuple(oid for oid, verdict in verdicts if verdict == "not_decidable")
    if residual:
        return _finding_of(example, brief, "not_decidable", residual)
    return _finding_of(example, brief, "consistent", (), "" if model is None else model.detail)


def _history_verdict(example: HistoryObligation, reading, brief: Brief, ceiling: int,
                     modelled: tuple[str, ...] | None = None) -> str | None:
    """One reading's verdict on a history example, None when the reading is neither a history over its calls nor a method
    obligation the example calls, or is a method obligation of a modelled class that reads only its state roles (the model decides it)."""
    if _comparable(example, reading):
        return _against(example, reading, brief, ceiling)
    if _is_method_reading(reading, example):
        if modelled is not None and _reads_state_only(reading, brief, modelled):
            return None
        return _method_verdict(example.history, reading, brief)
    return None


def _comparable(example: HistoryObligation, reading) -> bool:
    """A history reading over the example's calls (their result roles aside) and inputs, required or forbidden."""
    return (isinstance(reading, HistoryObligation) and reading.sign in ("required", "forbidden")
            and _shape(reading.history) == _shape(example.history) and reading.params == example.params
            and reading.grounding == example.grounding and applies(reading.scope, example.scope.unit))


def _shape(history: histories.History) -> tuple:
    """The calls with their result roles left out: a call that raises binds no result, and a reading that returns there does."""
    return tuple(replace(call, result=None) for call in history.calls)


def _against(example: HistoryObligation, reading: HistoryObligation, brief: Brief, ceiling: int) -> str:
    if _raise_conflict(example.history, reading.history):
        return "contradicts_example"
    stated = _stated(example.history)
    if not stated:
        return "consistent"
    entry = Generated("generated", SOURCE, reading.id,
                      Rival(f"{example.id}~", SOURCE, "example", reading.id, "", example, (), "the example"), "")
    for outcome in separators.outcomes_at((reading, example), (entry,), brief, ceiling):
        if outcome.probe.assignment == tuple(example.grounding):
            return _outcome_verdict(outcome, stated)
    return "consistent"


def _outcome_verdict(outcome: separators.ProbeOutcome, stated: dict[str, object]) -> str:
    """The reading's outcomes at the probe against the stated one. A reading that allows nothing is inconsistent among itself
    (Phase 2S's), and one that names no role the example states is silent on it: both are consistent."""
    if outcome.undecided in _UNDECIDED:
        return outcome.undecided
    if not outcome.allowed or not _compared(outcome, stated):
        return "consistent"
    return "consistent" if any(_shared(allowed, stated) for allowed in outcome.allowed) else "contradicts_example"


def _compared(outcome: separators.ProbeOutcome, stated: dict[str, object]) -> bool:
    """Whether the reading's outcomes name a role the example states: else the reading is silent on the example."""
    return any(role in stated for allowed in outcome.allowed for role, _value in _pairs(allowed))


def _pairs(allowed: object) -> tuple[tuple[str, object], ...]:
    """An allowed history outcome: the (role, value) pairs it assigns."""
    assert isinstance(allowed, tuple)
    return allowed


def _shared(allowed: object, stated: dict[str, object]) -> bool:
    """Whether an allowed outcome agrees with the example's stated one on every role they both name."""
    pairs = [(value, stated[role]) for role, value in _pairs(allowed) if role in stated]
    return all(value is not UNLISTED and values.same(value, expected) for value, expected in pairs)


def _stated(history: histories.History) -> dict[str, object]:
    """The example's stated values, by result role: each assert of a role equal to a literal, each return expectation."""
    result_of = {call.event: call.result for call in history.calls}
    stated: dict[str, object] = {}
    for expect in history.expects:
        if expect.kind == "return" and isinstance(expect.term, Lit) and result_of.get(expect.event) is not None:
            stated[str(result_of[expect.event])] = expect.term.value
        elif expect.kind == "assert" and isinstance(expect.term, Op) and expect.term.name == "eq":
            left, right = expect.term.args
            if isinstance(left, Role) and isinstance(right, Lit):
                stated[left.name] = right.value
    return stated


def _raise_conflict(example: histories.History, reading: histories.History) -> bool:
    """A reading and the example that disagree about whether an event raises, or which class: the reading returns where the
    example raises, raises where it returns, or raises another class."""
    raised = {e.event: e.exception for e in example.expects if e.kind == "raise"}
    says = {e.event: e.exception for e in reading.expects if e.kind == "raise"}
    returns = {e.event for e in reading.expects if e.kind == "return"}
    returned = {e.event for e in example.expects if e.kind in ("return", "assert")}
    return (any(event in says and says[event] != exception for event, exception in raised.items())
            or any(event in returns for event in raised) or any(event in returned for event in says))


# A method obligation against a history example.

def _is_method_reading(reading, example: HistoryObligation) -> bool:
    """An expression obligation, required or forbidden, scoped to a method under the example's scope."""
    path, under = reading.scope.unit.path, example.scope.unit.path
    return (isinstance(reading, Obligation) and reading.sign in ("required", "forbidden") and reading.scope.unit.kind == "method"
            and path[:len(under)] == under and len(path) > len(under))


def _method_verdict(history: histories.History, reading: Obligation, brief: Brief) -> str | None:
    """contradicts_example when the claim is False at a call the example makes of the method; not_decidable when the claim reads
    a state role or an event, or a call's argument is not a literal; None when the example never calls the method; else consistent."""
    calls = _calls_of(history, reading.scope.unit.path)
    declared = next((c for c in brief.declarations.callables if c.path == reading.scope.unit.path), None)
    result = separators.result_role(brief, reading.scope.unit.path)
    if not calls or declared is None:
        return None
    claim = obligations.claim(reading)
    names = {param.name for param in declared.params} | ({result[0]} if result is not None else set())
    if at_events(claim) or not free_roles(claim) <= names:
        return "not_decidable"
    stated = _stated(history)
    verdicts = [_step_verdict(claim, call, history, declared, result[0] if result else None, stated) for call in calls]
    for wanted in ("contradicts_example", "not_decidable"):
        if wanted in verdicts:
            return wanted
    return "consistent"


def _calls_of(history: histories.History, path: tuple[str, ...]) -> tuple[histories.Call, ...]:
    """The calls of the method at path made on a receiver the history constructed of its class."""
    made = {call.result: call.name for call in history.calls if call.receiver is None and call.result is not None}
    return tuple(call for call in history.calls
                 if call.receiver is not None and made.get(call.receiver) == path[-2] and call.name == path[-1])


def _step_verdict(claim, call: histories.Call, history: histories.History, declared: Callable, result: str | None,
                  stated: dict[str, object]) -> str:
    env = _arguments(declared, call, free_roles(claim))
    if env is None:
        return "not_decidable"
    if result is not None and result in free_roles(claim):
        outcome = _outcome(history, call, stated)
        if outcome is None:
            return "consistent"
        env[result] = outcome[0]
    try:
        return "contradicts_example" if evaluate(claim, env) is False else "consistent"
    except ValueError:
        return "not_decidable"


def _arguments(declared: Callable, call: histories.Call, wanted: frozenset[str]) -> dict[str, object] | None:
    """The literal arguments of the call, by parameter name, for the parameters the claim reads; None when one is not given as a literal."""
    positional = [param.name for param in declared.params if param.kind != "keyword_only"]
    given: dict[str, object] = dict(zip(positional, call.args))
    given.update(call.kwargs)
    env: dict[str, object] = {}
    for param in declared.params:
        if param.name not in wanted:
            continue
        argument = given.get(param.name)
        if not isinstance(argument, Lit):
            return None
        env[param.name] = argument.value
    return env


def _outcome(history: histories.History, call: histories.Call, stated: dict[str, object]) -> tuple[object] | None:
    """The call's stated outcome, boxed (a value may be None): a raise of the stated class, else the stated value of its result."""
    for expect in history.expects:
        if expect.event == call.event and expect.kind == "raise":
            return (values.Raised(expect.exception or ""),)
    if call.result is not None and call.result in stated:
        return (stated[call.result],)
    return None


# A history example of a class with an abstract value (Phase 2M, unit 11).

@dataclass(frozen=True)
class _Verdict:
    code: str
    deciding: tuple[str, ...]
    detail: str = ""


@dataclass(frozen=True)
class _Walk:
    refuted: tuple[str, ...]  # the deciding ids of the first refuted step, () when none
    undecided: str  # "bounded" or "unsupported_query" when a step's decision was cut
    opened: str  # "state open after <call>" when a stated outcome came after a step that was not pinned


def _value_of(brief: Brief, class_path: tuple[str, ...]) -> AbstractValue | None:
    return next((v for v in brief.abstract if v.unit == class_path and v.status == "known"), None)


def _model_class(example: HistoryObligation, brief: Brief) -> tuple[str, ...] | None:
    """The class path when the example's calls are of one class with a known abstract value, else None."""
    unit = example.scope.unit
    return unit.path if unit.kind == "class" and _value_of(brief, unit.path) is not None else None


def _reads_state_only(reading: Obligation, brief: Brief, class_path: tuple[str, ...]) -> bool:
    """A method obligation of the modelled class that reads state roles at before or after, and nothing but those, its parameters and its
    result: the model decides it. One that reads an event or a role outside the abstract value stays not_decidable."""
    value = _value_of(brief, class_path)
    path = reading.scope.unit.path
    if value is None or path[:-1] != class_path:
        return False
    events = at_events(obligations.claim(reading))
    state = {role.name for role in value.roles}
    if not events or any(role not in state or event not in RESERVED_EVENTS for role, event in events):
        return False
    declared = next((c for c in brief.declarations.callables if c.path == path), None)
    result = separators.result_role(brief, path)
    names = state | ({param.name for param in declared.params} if declared is not None else set()) | ({result[0]} if result else set())
    return free_roles(obligations.claim(reading)) <= names


def _literal_arguments(declared: Callable, call: histories.Call, grounding: dict[str, object]) -> tuple | None:
    """The call's arguments in the declared order of the parameters, each a literal (or a lifted role with its grounding); None when one
    is not, or a parameter is not given."""
    positional = [param.name for param in declared.params if param.kind != "keyword_only"]
    given: dict[str, object] = dict(zip(positional, call.args))
    given.update(call.kwargs)
    found = []
    for param in declared.params:
        term = given.get(param.name)
        if isinstance(term, Lit):
            found.append(term.value)
        elif isinstance(term, Role) and term.name in grounding:
            found.append(grounding[term.name])
        else:
            return None
    return tuple(found)


def _example_calls(example: HistoryObligation, brief: Brief, class_path: tuple[str, ...]) -> tuple[tuple[str, tuple, str], ...] | None:
    """The example's calls as (method, arguments, event), the constructor first as __init__; None when a call is not of the class or an
    argument is not a literal."""
    grounding = dict(example.grounding)
    found = []
    for call in example.history.calls:
        constructor = call.receiver is None and call.name == class_path[-1]
        path = class_path if constructor else class_path + (call.name,)
        declared = next((c for c in brief.declarations.callables if c.path == path), None)
        arguments = None if declared is None else _literal_arguments(declared, call, grounding)
        if arguments is None:
            return None
        found.append(("__init__" if constructor else call.name, arguments, call.event))
    return tuple(found)


def _stated_outcomes(example: HistoryObligation) -> dict[str, tuple[str, object]]:
    """By event: ("return", value) or ("raise", class name), for each call of a receiver that the example states an outcome of."""
    history = example.history
    stated = _stated(history)
    found: dict[str, tuple[str, object]] = {}
    for expect in history.expects:
        if expect.kind == "raise":
            found[expect.event] = ("raise", expect.exception or "")
    for call in history.calls:
        if call.receiver is not None and call.event not in found and call.result is not None and call.result in stated:
            found[call.event] = ("return", stated[call.result])
    return found


def _named_arguments(brief: Brief, path: tuple[str, ...], args: tuple) -> tuple[tuple[str, object], ...]:
    declared = next((c for c in brief.declarations.callables if c.path == (path[:-1] if path[-1] == "__init__" else path)), None)
    return () if declared is None else tuple((param.name, value) for param, value in zip(declared.params, args))


def _before_pairs(state: tuple[tuple[str, object], ...]) -> tuple[tuple[str, object], ...]:
    return tuple((role_key(role, "before"), held) for role, held in state)


def _walk(premises: tuple[Obligation, ...], brief: Brief, ceiling: int, class_path: tuple[str, ...],
          calls: tuple[tuple[str, tuple, str], ...], stated: dict[str, tuple[str, object]]) -> _Walk:
    """Run the example's calls through the model; the first step whose stated outcome the solver refutes gives the deciding premises of the
    refutation and of the steps that reached its state."""
    trace = state_model.simulate(brief, premises, class_path, tuple((method, args) for method, args, _event in calls), ceiling)
    constructor = state_outcome.outcome_at(brief, premises, class_path + ("__init__",),
                                           _named_arguments(brief, class_path + ("__init__",), calls[0][1]), ceiling)
    reached = set(constructor.deciding)
    for index, (method, args, event) in enumerate(calls[1:]):
        if index >= len(trace.steps):
            break
        step = trace.steps[index]
        path = class_path + (method,)
        assignment = _named_arguments(brief, path, args) + _before_pairs(step.before)
        if event in stated:
            decision = _decide_stated(premises, brief, ceiling, path, assignment, stated[event])
            if decision is not None and decision.code == "refuted":
                return _Walk(tuple(sorted(set(decision.deciding) | reached)), "", "")
            if decision is not None and decision.code in _UNDECIDED:
                return _Walk((), decision.code, "")
        reached |= set(state_outcome.outcome_at(brief, premises, path, assignment, ceiling).deciding)
    return _Walk((), "", _open_text(trace, calls, stated))


def _open_text(trace: state_model.Trace, calls: tuple[tuple[str, tuple, str], ...], stated: dict[str, tuple[str, object]]) -> str:
    """"state open after <call>" when a call after the last step the model could pin states an outcome: it is allowed, never contradicted."""
    beyond = calls[1 + len(trace.steps):]
    if trace.complete or not any(event in stated for _method, _args, event in beyond):
        return ""
    return f"state open after {trace.steps[-1].call[0] if trace.steps else 'construction'}"


def _decide_stated(premises: tuple[Obligation, ...], brief: Brief, ceiling: int, path: tuple[str, ...],
                   assignment: tuple[tuple[str, object], ...], outcome: tuple[str, object]) -> solver.Decision | None:
    result = separators.result_role(brief, path)
    if result is None:
        return None
    value = values.Raised(str(outcome[1])) if outcome[0] == "raise" else outcome[1]
    context, domains = state_outcome.domains_at(brief, premises, path, assignment, ceiling)
    return solver.decide(Op("eq", (Role(result[0], result[1]), Lit(value))), premises, context, domains, ceiling)


def _model_verdict(example: HistoryObligation, readings: tuple, brief: Brief, ceiling: int, class_path: tuple[str, ...]) -> _Verdict:
    known = tuple(ob for ob in readings if isinstance(ob, Obligation) and ob.status in ("known", "interpolated")
                  and not obligations.is_default(ob))
    reads = tuple(ob.id for ob in known if at_events(ob.body) | at_events(ob.applicability))
    calls = _example_calls(example, brief, class_path)
    if calls is None or not calls or calls[0][0] != "__init__":
        return _Verdict("not_decidable", reads)
    premises = known + frame_default.defaults(brief, known)
    stated = _stated_outcomes(example)

    def refuted(current: tuple[Obligation, ...]) -> tuple[str, ...]:
        return _walk(current, brief, ceiling, class_path, calls, stated).refuted

    settled = frame_default.settle(premises, refuted, "example")
    final = _walk(settled.premises, brief, ceiling, class_path, calls, stated)
    if final.refuted:
        return _Verdict("contradicts_example", final.refuted)
    if final.undecided:
        return _Verdict(final.undecided, ())
    if settled.suspended:
        return _Verdict("defeats_default", tuple(s.default_id for s in settled.suspended))
    return _Verdict("consistent", (), final.opened)


# The examples lifted to premises (M-S10).

def lift(examples: tuple, brief: Brief, premises: tuple, ceiling: int) -> tuple[Obligation, ...]:
    """The point premises of a history example: one for each step with a stated outcome whose before-state the model pins. Known where the
    floor determines it (reached by steps that used no frame default), interpolated where it rests on a default (Phase 2L, unit 12)."""
    known = tuple(ob for ob in premises if isinstance(ob, Obligation) and ob.status in ("known", "interpolated")
                  and not obligations.is_default(ob))
    full = known + frame_default.defaults(brief, known)
    found: list[Obligation] = []
    for example in examples:
        class_path = _model_class(example, brief) if isinstance(example, HistoryObligation) else None
        calls = None if class_path is None else _example_calls(example, brief, class_path)
        if class_path is not None and calls and calls[0][0] == "__init__":
            found.extend(_lifted(example, brief, full, ceiling, class_path, calls))
    return tuple(found)


def _lifted(example: HistoryObligation, brief: Brief, premises: tuple[Obligation, ...], ceiling: int, class_path: tuple[str, ...],
            calls: tuple[tuple[str, tuple, str], ...]) -> list[Obligation]:
    trace = state_model.simulate(brief, premises, class_path, tuple((method, args) for method, args, _event in calls), ceiling)
    stated = _stated_outcomes(example)
    used: set[str] = set()
    found: list[Obligation] = []
    for (method, args, event), step in zip(calls[1:], trace.steps):
        if event in stated:
            made = _lifted_obligation(example, brief, class_path + (method,), args, event, step.before, stated[event])
            if made is not None:
                found.append(made if not used else replace(made, status="interpolated"))
        used |= set(step.rests_on)
        if not step.pinned:
            break
    return found


def _lifted_obligation(example: HistoryObligation, brief: Brief, path: tuple[str, ...], args: tuple, event: str,
                       state: tuple[tuple[str, object], ...], outcome: tuple[str, object]) -> Obligation | None:
    declared = next((c for c in brief.declarations.callables if c.path == path), None)
    result = separators.result_role(brief, path)
    if declared is None or result is None or example.provenance.span is None:
        return None
    conjuncts = tuple(Op("eq", (Role(param.name, param.sort), Lit(value))) for param, value in zip(declared.params, args)) \
        + tuple(Op("eq", (AtEvent(role, "before"), Lit(held))) for role, held in state)
    applicability = Lit(True) if not conjuncts else conjuncts[0] if len(conjuncts) == 1 else Op("and", conjuncts)
    value = values.Raised(str(outcome[1])) if outcome[0] == "raise" else outcome[1]
    body = Op("eq", (Role(result[0], result[1]), Lit(value)))
    return Obligation(f"{example.id}.{event}", "required", body, Scope(Unit("method", path)), "known",
                      Provenance("brief", example.provenance.span), applicability)
