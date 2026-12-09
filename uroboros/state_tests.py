"""A state probe as a test (docs/BUILD_SPEC.md, Phase 2M, unit 12, design item 10, M-S7; docs/INTENT_LANGUAGE.md, State and effects).

The enrolled test of a probe of kind state is a history the model predicts, which the observer runs through the public calls of the class:
the constructor, the witness calls of the probe's node, the call under test, and the observation calls that separate the target from each
pending rival; the expectations are the model's, none where the model does not pin.

Frozen interface (Phase 2M, unit 12; pure):
    Derived(history_obligation, probe, unobserved): frozen. history_obligation: the HistoryObligation the observer runs; probe: its probe
        (kind "history", unit ("history", id), the events of its calls); unobserved: the ids of the rivals no observation separates.
    derive(brief, premises, path_of_class, probe, rivals, ceiling) -> Derived
        premises: the known and interpolated Obligations of the class (the frame defaults are added here, of each reading); rivals: the
        operators.Generated entries of the rivals the test is to separate (each names its target obligation and carries the rival one).

The history. Its first call is the constructor (event e0, with the constructor's own arguments), then the witness calls (e1, ...), then the
call under test, so the events of the probe are the history's; then the observation calls: the observer methods of the roles whose
after-state is pinned, with arguments from the planner's domain, the smallest set such that, for each pending rival, some call has a
predicted result the rival does not entail (a minimum cover, as σ is, within the ceiling). A rival the call under test's own result
separates needs none. A rival no observation call separates is in unobserved: an effect no observer method reads cannot be separated from
its rivals by any history, which is Knowability II's non-injective oracle on R x S, named.
A return expectation is made where a result is pinned and its sort is not none, a raise expectation where a raise is pinned (a witness
step's included). status is the weakest of the deciding premises of the probe's outcome and of the witness's steps, and provenance that of
the first of the premises of that status in id order (a default's is ("frame_default", None)). The id is state:<method path>:<the first 12
hex digits of the sha256 of the probe's key>.

Dependencies: frame_default, histories, obligations, scope, separators, state_model, state_outcome, values. Standard library only.
"""

import hashlib
from dataclasses import dataclass
from itertools import product
from typing import cast

from uroboros import frame_default, histories, obligations, state_model, state_outcome, values
from uroboros.abstract_value import AbstractValue, role_key
from uroboros.brief import Brief, Callable
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.operators import Generated
from uroboros.scope import Scope, Unit
from uroboros.separators import Budget, Probe, probe_key, result_role, unit_cover, value_key
from uroboros.terms import Lit

RECEIVER = "obj"
_KNOWN = ("known", "interpolated")
Calls = tuple[tuple[str, tuple], ...]
State = tuple[tuple[str, object], ...]


@dataclass(frozen=True)
class Derived:
    history_obligation: HistoryObligation
    probe: Probe
    unobserved: tuple[str, ...]


@dataclass(frozen=True)
class _Plan:
    brief: Brief
    class_path: tuple[str, ...]
    value: AbstractValue
    ceiling: int
    known: tuple[Obligation, ...]
    full: tuple[Obligation, ...]


def derive(brief: Brief, premises: tuple, path_of_class: tuple[str, ...], probe: Probe, rivals: tuple[Generated, ...],
           ceiling: int) -> Derived:
    value = next((v for v in brief.abstract if v.unit == path_of_class and v.status == "known"), None)
    if value is None:
        raise ValueError(f"{'.'.join(path_of_class)} has no known abstract value")
    known = _known(premises)
    plan = _Plan(brief, path_of_class, value, ceiling, known, known + frame_default.defaults(brief, known))
    base = _base_calls(plan, probe)
    readings = _readings(plan, rivals)
    chosen, unobserved = _observations(plan, base, readings)
    calls = base + chosen
    history = _history(plan, calls, _expectations(plan, calls))
    status, provenance = _standing(plan, base)
    ident = f"state:{'.'.join(probe.unit)}:{hashlib.sha256(repr(probe_key(probe)).encode('utf-8')).hexdigest()[:12]}"
    made = HistoryObligation(ident, "required", history, (), (), Scope(Unit("class", path_of_class)), status, provenance)
    return Derived(made, Probe(("history", ident), (), "history", histories.events(history)), unobserved)


def _known(premises: tuple) -> tuple[Obligation, ...]:
    return tuple(ob for ob in premises if isinstance(ob, Obligation) and ob.status in _KNOWN
                 and (not obligations.is_default(ob) or ob.sign == "open" or "~" in ob.id))  # a suspended default stays, to be left out of the defaults


def _declared(plan: _Plan, method: str) -> Callable | None:
    path = plan.class_path if method == "__init__" else plan.class_path + (method,)
    return next((c for c in plan.brief.declarations.callables if c.path == path), None)


def _named(plan: _Plan, method: str, args: tuple) -> tuple[tuple[str, object], ...]:
    declared = _declared(plan, method)
    return () if declared is None else tuple((param.name, held) for param, held in zip(declared.params, args))


def _before(state: State | None) -> tuple[tuple[str, object], ...]:
    return () if state is None else tuple((role_key(role, "before"), held) for role, held in state)


def _after_state(plan: _Plan, joint: object) -> State:
    found = dict(cast(tuple, joint))
    return tuple((role.name, found[role_key(role.name, "after")]) for role in plan.value.roles)


# The calls.

def _base_calls(plan: _Plan, probe: Probe) -> Calls:
    """The constructor, the witness of the probe's node, and the call under test."""
    given = dict(probe.assignment)
    method = probe.unit[-1]
    if method == "__init__":
        return (("__init__", tuple(given[p.name] for p in (_declared(plan, "__init__").params if _declared(plan, "__init__") else ()))),)  # type: ignore[union-attr]
    wanted = tuple((role.name, value_key(given[role_key(role.name, "before")])) for role in plan.value.roles)
    graph = state_model.reachable(plan.brief, plan.full, plan.class_path, plan.ceiling)
    node = next((n for n in graph.nodes if tuple((r, value_key(v)) for r, v in n.state) == wanted), None)
    if node is None:
        raise ValueError("the state of the probe is not reachable by calls the premises pin within the ceiling")
    witness = node.witness if node.witness and node.witness[0][0] == "__init__" else (("__init__", ()),) + node.witness
    return witness + ((method, tuple(given[p.name] for p in (_declared(plan, method).params if _declared(plan, method) else ()))),)  # type: ignore[union-attr]


# What a call returns, run from construction under a reading.

def _results(plan: _Plan, premises: tuple[Obligation, ...], calls: Calls) -> tuple[object, ...] | None:
    """The allowed results of the last call, run from construction under the premises; None when an earlier step is not pinned (the
    result is then open), () when the call has no result role."""
    methods = [c for c in calls if c[0] != "__init__"]
    if not methods:
        return ()
    trace = state_model.simulate(plan.brief, premises, plan.class_path, calls, plan.ceiling)
    if len(trace.steps) < len(methods):
        return None
    out = []
    for joint in trace.steps[-1].outcomes:
        found = dict(cast(tuple, joint))
        if "result" in found:
            out.append(found["result"])
    return tuple(out)


def _separates(target: object, allowed: tuple[object, ...] | None) -> bool:
    """Whether the rival's allowed results are not exactly the target's pinned result: a realization of the rival can differ."""
    if allowed is None:
        return True
    return bool(allowed) and not all(_same(item, target) for item in allowed)


def _same(left: object, right: object) -> bool:
    try:
        return values.same(left, right)
    except ValueError:
        return left is right


# The rivals' readings.

def _readings(plan: _Plan, rivals: tuple[Generated, ...]) -> list[tuple[str, tuple[Obligation, ...]]]:
    """(rival id, the premises of the rival's reading): the known set with the target replaced by the rival, and the defaults of that set."""
    found = []
    for entry in rivals:
        if entry.rival is None or not isinstance(entry.rival.rival, Obligation):
            continue
        swapped = tuple(entry.rival.rival if ob.id == entry.obligation_id else ob for ob in plan.known)
        found.append((entry.rival.id, swapped + frame_default.defaults(plan.brief, swapped)))
    return found


# The observations.

def _observations(plan: _Plan, base: Calls, readings: list) -> tuple[Calls, tuple[str, ...]]:
    own = _results(plan, plan.full, base)
    pinned = own is not None and len(own) == 1
    needing = [(rid, prem) for rid, prem in readings if not (pinned and _separates(own[0], _results(plan, prem, base)))]  # type: ignore[index]
    if not needing:
        return (), ()
    final = _end_state(plan, base)
    candidates = _candidates(plan, final)
    targets = [_results(plan, plan.full, base + (candidate,)) for candidate in candidates]
    separated = []
    for _rid, prem in needing:
        separated.append(tuple(i for i, (candidate, target) in enumerate(zip(candidates, targets))
                               if target is not None and len(target) == 1 and _separates(target[0], _results(plan, prem, base + (candidate,)))))
    unobserved = tuple(needing[i][0] for i, found in enumerate(separated) if not found)
    live = [found for found in separated if found]
    if not live:
        return (), unobserved
    indexes, _exact = unit_cover(live, Budget(plan.ceiling))
    return tuple(candidates[i] for i in sorted(indexes)), unobserved


def _end_state(plan: _Plan, base: Calls) -> State | None:
    """The state after the base calls under the premises, None when a step is not pinned."""
    trace = state_model.simulate(plan.brief, plan.full, plan.class_path, base, plan.ceiling)
    if not trace.complete:
        return None
    if trace.steps:
        return trace.steps[-1].after
    constructor = state_outcome.outcome_at(plan.brief, plan.full, plan.class_path + ("__init__",),
                                           _named(plan, "__init__", base[0][1]), plan.ceiling)
    return _after_state(plan, constructor.allowed[0]) if len(constructor.allowed) == 1 else None


def _candidates(plan: _Plan, final: State | None) -> list[tuple[str, tuple]]:
    """The observation calls: each observer method of a role, with each assignment of its parameters from the planner's domain."""
    if final is None:
        return []
    found: list[tuple[str, tuple]] = []
    seen: set[str] = set()
    observing = state_model.observers(plan.brief, plan.full, plan.class_path)
    for role in plan.value.roles:
        for method in observing.get(role.name, ()):
            if method in seen:
                continue
            seen.add(method)
            domains = state_model.input_domains(plan.brief, plan.full, plan.class_path + (method,))
            combos = product(*(held for _name, held in domains)) if domains else iter([()])
            found.extend((method, combo) for combo in combos)
    return found


# The expectations and the history.

def _expectations(plan: _Plan, calls: Calls) -> dict[str, tuple[str, object]]:
    """By event: ("return", value) or ("raise", class) for each pinned step of a method call whose result is not none."""
    trace = state_model.simulate(plan.brief, plan.full, plan.class_path, calls, plan.ceiling)
    found: dict[str, tuple[str, object]] = {}
    for number, (call, step) in enumerate(zip(calls[1:], trace.steps), start=1):
        joint = dict(cast(tuple, step.outcomes[0])) if len(step.outcomes) == 1 else {}
        if "result" not in joint:
            continue
        held = joint["result"]
        sort = (result_role(plan.brief, plan.class_path + (call[0],)) or ("", ""))[1]
        if values.is_raised(held):
            found[f"e{number}"] = ("raise", held.exception)
        elif sort not in ("", "none"):
            found[f"e{number}"] = ("return", held)
    return found


def _history(plan: _Plan, calls: Calls, expects: dict[str, tuple[str, object]]) -> histories.History:
    made: list[histories.Call] = []
    for number, (method, args) in enumerate(calls):
        event = f"e{number}"
        given = tuple(Lit(arg) for arg in args)
        if method == "__init__":
            made.append(histories.Call(event, None, plan.class_path[-1], given, (), RECEIVER))
        else:
            returns = event in expects and expects[event][0] == "return"
            made.append(histories.Call(event, RECEIVER, method, given, (), f"_r{number}" if returns else None))
    out: list[histories.Expect] = []
    for call in made:
        if call.event not in expects:
            continue
        kind, held = expects[call.event]
        if kind == "raise":
            out.append(histories.Expect(call.event, "raise", exception=str(held)))
        else:
            out.append(histories.Expect(call.event, "return", term=Lit(held)))
    return histories.History(tuple(made), tuple(out))


# The standing.

def _standing(plan: _Plan, base: Calls) -> tuple[str, Provenance]:
    """The weakest status of the deciding premises of the probe's outcome and of the witness's steps; the provenance of the first of the
    premises of that status in id order."""
    by_id = {ob.id: ob for ob in plan.full}
    ids: set[str] = set()
    state: State | None = None
    for method, args in base:
        path = plan.class_path + (method,)
        before = () if method == "__init__" else _before(state)
        outcome = state_outcome.outcome_at(plan.brief, plan.full, path, _named(plan, method, args) + before, plan.ceiling)
        ids |= set(outcome.deciding)
        if len(outcome.allowed) != 1:
            break
        state = _after_state(plan, outcome.allowed[0])
    members = [by_id[i] for i in sorted(ids) if i in by_id]
    if not members:
        raise ValueError("no premise decides the probe: it has no test")
    weakest = obligations.weakest(tuple(ob.status for ob in members))
    return weakest, next(ob for ob in members if ob.status == weakest).provenance
