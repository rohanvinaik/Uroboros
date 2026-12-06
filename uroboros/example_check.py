"""A reading checked against the examples (docs/BUILD_SPEC.md, 2C unit 5a; decision 10). Every proposed reading is checked against
the brief's examples before it is confirmed, deterministically: a reading that cannot give an example's stated outcome at its input
is refused, by name, with the example's lines. Rohan, 2026-12-05: "What they propose needs to be checked to ensure it does not
violate a requirement that has been established".

Frozen interface (2C unit 5a):
    SOURCE = "example_check": the code source of these findings (codes.TABLE).
    Finding(example_id, code, deciding, detail): frozen. code is one of codes.codes_of("example_check"): consistent,
        contradicts_example, bounded, unsupported_query, not_decidable. deciding is the ids of the prose obligations that decide it.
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

Standard library and the project's own non-model modules only.
"""

from dataclasses import dataclass, replace

from uroboros import histories, obligations, separators, solver, values
from uroboros.brief import Brief, Callable, line_of
from uroboros.evaluate import UNLISTED, evaluate
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.operators import Generated, Rival
from uroboros.scope import applies
from uroboros.terms import Lit, Op, Role, at_events, free_roles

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


def _finding_of(example, brief: Brief, code: str, deciding: tuple[str, ...] = ()) -> Finding:
    lines = _lines(example, brief)
    if code == "contradicts_example":
        return Finding(example.id, code, deciding, f"contradicts the example at brief line {lines}")
    if code == "consistent":
        return Finding(example.id, code, (), "")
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
    verdicts = [(reading.id, verdict) for reading in readings
                if (verdict := _history_verdict(example, reading, brief, ceiling)) is not None]
    contradicting = tuple(oid for oid, verdict in verdicts if verdict == "contradicts_example")
    if contradicting:
        return _finding_of(example, brief, "contradicts_example", contradicting)
    for code in _UNDECIDED:
        if any(verdict == code for _oid, verdict in verdicts):
            return _finding_of(example, brief, code)
    residual = tuple(oid for oid, verdict in verdicts if verdict == "not_decidable")
    if residual:
        return _finding_of(example, brief, "not_decidable", residual)
    return _finding_of(example, brief, "consistent")


def _history_verdict(example: HistoryObligation, reading, brief: Brief, ceiling: int) -> str | None:
    """One reading's verdict on a history example, None when the reading is neither a history over its calls nor a method
    obligation the example calls."""
    if _comparable(example, reading):
        return _against(example, reading, brief, ceiling)
    if _is_method_reading(reading, example):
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
