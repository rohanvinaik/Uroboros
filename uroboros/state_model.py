"""The model of a class: the reachable states, a history simulated, and the observer methods (docs/BUILD_SPEC.md, Phase 2M, unit 8,
design item 10, M-S5 and M-S8; docs/INTENT_LANGUAGE.md, State and effects).

Frozen interface (Phase 2M, unit 8; pure):
    Node(state, witness, rests_on): frozen. state: ((role, value), ...) in the abstract value's role order; witness: ((method, args),
        ...) from construction (the constructor's own arguments first, as ("__init__", args), when it takes any); rests_on: the ids of
        the frame defaults the steps of the witness used.
    Graph(nodes, edges, bounded, unreached): frozen. edges: (node index, method, args, successor index or None). bounded: True when the
        ceiling cut it. unreached: (node index, method, args, why) for each step whose outcome is not pinned.
    reachable(brief, premises, path_of_class, ceiling) -> Graph
    Step(call, before, outcomes, pinned, after, rests_on): frozen. outcomes: the allowed joint outcomes; pinned: exactly one; after: the
        state after when pinned, else None.
    Trace(steps, complete): frozen. complete: True when every step was pinned.
    simulate(brief, premises, path_of_class, calls, ceiling) -> Trace: the ceiling is a fifth argument, which outcome_at needs and the
        instrument ceiling has no default (budget.py); the spec's frozen signature gives four, a deviation reported to the lead.
    observers(brief, premises, path_of_class) -> dict[str, tuple[str, ...]]: role -> the methods that observe it.
    input_domains(brief, premises, path) -> tuple[tuple[str, tuple], ...]: the planner's domain for each parameter of the callable.

A state is reachable only by a sequence of calls whose steps the premises pin (M-S5): one allowed joint outcome. A raise is an outcome, and
the state after a raised call is the pinned after. A step that is not pinned ends that path; the states beyond it are named, not guessed.
A node is the roles' values in role order, equal under values.same; its witness is the first found in breadth-first order, ties by the
order of the methods in the declarations and then of the arguments' domains. The number of steps examined is bounded by the ceiling.

A method observes a role (M-S8) when, among the obligations that apply to it, none names (role, "after") except eq(after.role, before.role)
or a frame default, and some obligation names (role, "before") and the result role. Found from the obligations' own terms, never from names.

Dependencies: abstract_value, brief, effect_roles, obligations, scope, separators, state_outcome, terms. Standard library only.
"""

from dataclasses import dataclass
from itertools import product

from uroboros import obligations, scope, state_outcome
from uroboros.abstract_value import AbstractValue, role_key
from uroboros.brief import Brief, Callable, Param
from uroboros.obligations import Obligation
from uroboros.scope import Unit
from uroboros.separators import ProbeOutcome, _deduplicated, _domain_values, _literals, result_role, value_key
from uroboros.terms import AtEvent, Op, at_events, free_roles


@dataclass(frozen=True)
class Node:
    state: tuple[tuple[str, object], ...]
    witness: tuple[tuple[str, tuple], ...]
    rests_on: tuple[str, ...]


@dataclass(frozen=True)
class Graph:
    nodes: tuple[Node, ...]
    edges: tuple[tuple[int, str, tuple, int | None], ...]
    bounded: bool
    unreached: tuple[tuple[int, str, tuple, str], ...]


@dataclass(frozen=True)
class Step:
    call: tuple[str, tuple]
    before: tuple[tuple[str, object], ...]
    outcomes: tuple[object, ...]
    pinned: bool
    after: tuple[tuple[str, object], ...] | None
    rests_on: tuple[str, ...]


@dataclass(frozen=True)
class Trace:
    steps: tuple[Step, ...]
    complete: bool


# The class.

def _value_of(brief: Brief, class_path: tuple[str, ...]) -> AbstractValue | None:
    return next((v for v in brief.abstract if v.unit == class_path and v.status == "known"), None)


def _callable(brief: Brief, path: tuple[str, ...]) -> Callable | None:
    return next((c for c in brief.declarations.callables if c.path == path), None)


def _methods(brief: Brief, class_path: tuple[str, ...]) -> tuple[tuple[str, ...], ...]:
    return tuple(c.path for c in brief.declarations.callables
                 if c.kind == "method" and c.path[:-1] == class_path and c.path[-1] != "__init__")


def _params(brief: Brief, path: tuple[str, ...]) -> tuple[Param, ...]:
    """The declared parameters of the method, or of the class's constructor for its __init__ path."""
    declared = _callable(brief, path[:-1] if path[-1:] == ("__init__",) else path)
    return declared.params if declared is not None else ()


def _usable(premises: tuple) -> tuple[Obligation, ...]:
    return tuple(ob for ob in premises if isinstance(ob, Obligation) and ob.status in ("known", "interpolated"))


# The domains of the inputs.

def input_domains(brief: Brief, premises: tuple, path: tuple[str, ...]) -> tuple[tuple[str, tuple], ...]:
    """The planner's domain for each parameter of the callable: the named values of its sort in the premises that speak of its class, then
    fresh values as many as the callable has parameters of that sort."""
    params = _params(brief, path)
    class_path = path[:-1]
    term_list = [t for ob in _usable(premises) if _of_class(ob, class_path) for t in (ob.body, ob.applicability)]
    named = _deduplicated(_literals(term_list))
    wanted = {sort: sum(1 for p in params if p.sort == sort) for sort in {p.sort for p in params}}
    return tuple((p.name, _domain_values(p.sort, named, wanted[p.sort], p.annotation)) for p in params)


def _of_class(ob: Obligation, class_path: tuple[str, ...]) -> bool:
    """Whether the obligation speaks of the class: scoped within it, or to a unit that contains it (the module). The values the class's
    sentences and examples name are the vocabulary of every method's domains, so a state one call reaches can be the state of the next."""
    return ob.scope.unit.path[:len(class_path)] == class_path or scope.applies(ob.scope, Unit("class", class_path))


def _assignments(brief: Brief, premises: tuple, path: tuple[str, ...]):
    domains = input_domains(brief, premises, path)
    for combo in product(*(values for _name, values in domains)):
        yield tuple(zip((name for name, _values in domains), combo))


# The outcome of one call.

def _before_pairs(value: AbstractValue, state: tuple[tuple[str, object], ...]) -> tuple[tuple[str, object], ...]:
    return tuple((role_key(role, "before"), held) for role, held in state)


def _after_state(value: AbstractValue, joint: tuple) -> tuple[tuple[str, object], ...]:
    found = dict(joint)
    return tuple((role.name, found[role_key(role.name, "after")]) for role in value.roles)


def _outcome(brief: Brief, premises: tuple, value: AbstractValue, path: tuple[str, ...], args: tuple[tuple[str, object], ...],
             state: tuple[tuple[str, object], ...] | None, ceiling: int) -> ProbeOutcome:
    before = () if state is None else _before_pairs(value, state)
    return state_outcome.outcome_at(brief, premises, path, args + before, ceiling)


def _pinned(outcome: ProbeOutcome) -> bool:
    return len(outcome.allowed) == 1 and not outcome.undecided


def _why(outcome: ProbeOutcome) -> str:
    if outcome.undecided:
        return outcome.undecided
    return "no outcome is allowed" if not outcome.allowed else f"{len(outcome.allowed)} outcomes are allowed"


def _state_key(state: tuple[tuple[str, object], ...]) -> tuple:
    return tuple((role, value_key(held)) for role, held in state)


# The reachable states.

def reachable(brief: Brief, premises: tuple, path_of_class: tuple[str, ...], ceiling: int) -> Graph:
    """Every state reachable by pinned steps from the constructor's post-state, with the shortest witness of each."""
    value = _value_of(brief, path_of_class)
    if value is None:
        return Graph((), (), False, ())
    known = _usable(premises)
    constructor = path_of_class + ("__init__",)
    nodes: list[Node] = []
    index: dict[tuple, int] = {}
    unreached: list[tuple[int, str, tuple, str]] = []
    cut = False
    for args in _assignments(brief, known, constructor):
        outcome = _outcome(brief, known, value, constructor, args, None, ceiling)
        if not _pinned(outcome):
            unreached.append((-1, "__init__", tuple(v for _n, v in args), _why(outcome)))
            cut = cut or outcome.undecided == "bounded"
            continue
        state = _after_state(value, outcome.allowed[0])  # type: ignore[arg-type]
        witness = (("__init__", tuple(v for _n, v in args)),) if args else ()
        if _state_key(state) not in index:
            index[_state_key(state)] = len(nodes)
            nodes.append(Node(state, witness, outcome.rests_on))
    edges: list[tuple[int, str, tuple, int | None]] = []
    bounded = _expand(brief, known, value, path_of_class, ceiling, nodes, index, edges, unreached)
    return Graph(tuple(nodes), tuple(edges), bounded or cut or any(why == "bounded" for _i, _m, _a, why in unreached), tuple(unreached))


def _expand(brief: Brief, known: tuple[Obligation, ...], value: AbstractValue, class_path: tuple[str, ...], ceiling: int,
            nodes: list[Node], index: dict[tuple, int], edges: list, unreached: list) -> bool:
    examined = 0
    cursor = 0
    while cursor < len(nodes):
        node = nodes[cursor]
        for path in _methods(brief, class_path):
            for args in _assignments(brief, known, path):
                if examined >= ceiling:
                    return True
                examined += 1
                _step(brief, known, value, path, args, cursor, node, ceiling, nodes, index, edges, unreached)
        cursor += 1
    return False


def _step(brief: Brief, known: tuple[Obligation, ...], value: AbstractValue, path: tuple[str, ...], args: tuple, cursor: int,
          node: Node, ceiling: int, nodes: list[Node], index: dict[tuple, int], edges: list, unreached: list) -> None:
    given = tuple(v for _n, v in args)
    outcome = _outcome(brief, known, value, path, args, node.state, ceiling)
    if not _pinned(outcome):
        edges.append((cursor, path[-1], given, None))
        unreached.append((cursor, path[-1], given, _why(outcome)))
        return
    state = _after_state(value, outcome.allowed[0])  # type: ignore[arg-type]
    key = _state_key(state)
    if key not in index:
        index[key] = len(nodes)
        used = tuple(sorted(set(node.rests_on) | set(outcome.rests_on)))
        nodes.append(Node(state, node.witness + ((path[-1], given),), used))
    edges.append((cursor, path[-1], given, index[key]))


# A history simulated.

def simulate(brief: Brief, premises: tuple, path_of_class: tuple[str, ...], calls: tuple[tuple[str, tuple], ...],
             ceiling: int) -> Trace:
    """The calls run from the constructor's post-state, each step decided by outcome_at at the current state and the call's literal
    arguments. The trace stops at the first step that is not pinned."""
    value = _value_of(brief, path_of_class)
    if value is None:
        return Trace((), False)
    known = _usable(premises)
    constructor = path_of_class + ("__init__",)
    given = calls[0][1] if calls and calls[0][0] == "__init__" else ()
    rest = calls[1:] if calls and calls[0][0] == "__init__" else calls
    initial = _outcome(brief, known, value, constructor, _named(brief, constructor, given), None, ceiling)
    if not _pinned(initial):
        return Trace((), False)
    state = _after_state(value, initial.allowed[0])  # type: ignore[arg-type]
    steps: list[Step] = []
    for method, args in rest:
        path = path_of_class + (method,)
        outcome = _outcome(brief, known, value, path, _named(brief, path, args), state, ceiling)
        pinned = _pinned(outcome)
        after = _after_state(value, outcome.allowed[0]) if pinned else None  # type: ignore[arg-type]
        steps.append(Step((method, args), state, outcome.allowed, pinned, after, outcome.rests_on))
        if after is None:
            return Trace(tuple(steps), False)
        state = after
    return Trace(tuple(steps), True)


def _named(brief: Brief, path: tuple[str, ...], args: tuple) -> tuple[tuple[str, object], ...]:
    params = _params(brief, path)
    return tuple((p.name, v) for p, v in zip(params, args))


# The observer methods.

def observers(brief: Brief, premises: tuple, path_of_class: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
    """For each role of the class's abstract value, the methods that observe it (M-S8)."""
    value = _value_of(brief, path_of_class)
    if value is None:
        return {}
    known = _usable(premises)
    return {role.name: tuple(path[-1] for path in _methods(brief, path_of_class)
                             if _observes(brief, known, path, role.name)) for role in value.roles}


def _observes(brief: Brief, known: tuple[Obligation, ...], path: tuple[str, ...], role: str) -> bool:
    result = result_role(brief, path)
    if result is None:
        return False
    mine = [ob for ob in known if scope.applies(ob.scope, Unit("method", path))]
    if any(_changes(ob, role) for ob in mine):
        return False
    return any(_reads_result(ob, role, result[0]) for ob in mine)


def _changes(ob: Obligation, role: str) -> bool:
    """Whether the obligation names (role, "after") other than as the identity eq(after.role, before.role), or as a frame default."""
    if (role, "after") not in at_events(ob.body) | at_events(ob.applicability):
        return False
    return not (obligations.is_default(ob) or _identity(ob, role))


def _identity(ob: Obligation, role: str) -> bool:
    pair = {AtEvent(role, "after"), AtEvent(role, "before")}
    return isinstance(ob.body, Op) and ob.body.name == "eq" and len(ob.body.args) == 2 and set(ob.body.args) == pair \
        and (role, "after") not in at_events(ob.applicability)


def _reads_result(ob: Obligation, role: str, result: str) -> bool:
    events = at_events(ob.body) | at_events(ob.applicability)
    names = free_roles(ob.body) | free_roles(ob.applicability)
    return (role, "before") in events and result in names
