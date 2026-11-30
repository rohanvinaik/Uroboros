"""Compile authored finite receiver protocols to ordinary semantic probes.

``synthesize(validated, experiments, limits=None)`` returns ``code``, ``probes``
and ``residuals``. Codes are ``semantic_synthesis:ready``, ``bounded`` and
``invalid``. Validate the entire catalog before considering any assignment.
Limits cap candidate assignments (4096), candidate probes (32), grounded
steps (4096), and aggregate guard evaluation steps (100000), via the keys
``assignments``, ``probes``, ``actions`` and ``steps`` respectively. A candidate
counts before guard filtering. Preflight exhaustion emits no partial catalog.
An inconclusive guard never authorizes its history. Synthesis neither predicts
the terminal return nor executes the protocol; the planner and worker do that.
"""

from __future__ import annotations

from copy import deepcopy
from heapq import heapify, heappop, heappush
from itertools import product
from keyword import iskeyword
from math import prod

from ..semantics import relational_contract, relational_eval
from . import state_contract

_NAMESPACE = "semantic_synthesis:"
_DEFAULTS = {"assignments": 4096, "probes": 32, "actions": 4096, "steps": 100000}
_CEILINGS = {"assignments": 65536, "probes": 128, "actions": 16384, "steps": 1000000}


def _require(condition, detail):
    if not condition:
        raise relational_contract._Invalid(detail)


def _fields(value, required, optional=()):
    return type(value) is dict and required <= value.keys() <= required | set(optional)


def _label(value):
    return type(value) is str and bool(value.strip())


def _names(values):
    return type(values) is list and all(_label(name) for name in values) and len(
        set(values)
    ) == len(values)


def _identifier(name):
    return type(name) is str and name.isidentifier() and not iskeyword(name)


def _arguments(call):
    args, kwargs = call.get("args", []), call.get("kwargs", {})
    _require(type(args) is list and type(kwargs) is dict, "Expected args list and kwargs object")
    return args, kwargs


def _action(action, roles, language):
    common = {"id", "requires"}
    _require(
        _fields(action, common | {"method", "args"}, {"kwargs", "capture", "when", "expect", "projection"})
        or _fields(action, common | {"action", "handle", "path", "value"}, {"when"}),
        "Invalid action fields",
    )
    name = action["id"]
    _require(_label(name) and _names(action["requires"]), "Invalid action ID or requires list")
    if "method" in action:
        method = action["method"]
        _require(
            _identifier(method) and not method.startswith("_"),
            f"Expected a public method at {name}",
        )
        _require("capture" not in action or _identifier(action["capture"]), f"Invalid capture at {name}")
        args, kwargs = _arguments(action)
        for term in (*args, *kwargs.values()):
            _require(
                _fields(term, {"literal"})
                or _fields(term, {"ref"}) and type(term["ref"]) is str and term["ref"] in roles,
                f"Expected a literal or a bound argument role at {name}",
            )
        if "expect" in action:
            outcome = action["expect"]
            _require(
                _fields(outcome, {state_contract.outcome_channel(action)})
                or _fields(outcome, {"raises"}) and _identifier(outcome["raises"]),
                f"Expected a literal outcome at {name}",
            )
    else:
        _require(_identifier(action["handle"]), f"Invalid handle at {name}")
    if "when" in action:
        # Guards query the whole contract, whereas argument refs must be bound
        # by this experiment. Check even unused guards, but evaluate only the
        # dependency closure under the actual assignment.
        try:
            language.predicate(action["when"])
        except relational_contract._Invalid as exc:
            raise relational_contract._Invalid(f"Invalid guard at {name}: {exc}") from exc
    return name


def _ordered_actions(actions, names, captures):
    """Validate every dependency and certify handle production transitively."""
    followers = [[] for _ in actions]
    pending = [len(action["requires"]) for action in actions]
    for index, action in enumerate(actions):
        for name in action["requires"]:
            _require(name in names, f"Unknown dependency {name!r} at {action['id']}")
            followers[names[name]].append(index)
    ready = [index for index, count in enumerate(pending) if not count]
    heapify(ready)
    inherited = [0] * len(actions)
    order = []
    while ready:
        index = heappop(ready)
        action = actions[index]
        handles = inherited[index]
        if "action" in action:
            handle = action["handle"]
            producer = captures.get(handle)
            _require(
                producer is not None and bool(handles & (1 << producer)),
                f"Handle {handle!r} is not produced by a dependency of {action['id']}",
            )
            try:
                state_contract.check_handle_step(_raw_action(action), {handle})
            except state_contract._Refused as exc:
                raise relational_contract._Invalid(f"{exc} at {action['id']}") from exc
        if "projection" in action:
            available = {name for name, producer in captures.items() if handles & (1 << producer)}
            try:
                projection = state_contract.check_projection({"event": action["id"], **action}, available)
                if "projected" in action.get("expect", {}):
                    state_contract.check_projection_outcome(
                        action["expect"]["projected"], projection
                    )
            except state_contract._Refused as exc:
                raise relational_contract._Invalid(f"{exc} at {action['id']}") from exc
        if "capture" in action:
            handles |= 1 << index
        order.append(index)
        for dependent in followers[index]:
            inherited[dependent] |= handles
            pending[dependent] -= 1
            if not pending[dependent]:
                heappush(ready, dependent)
    _require(len(order) == len(actions), "Cyclic action dependencies")
    return order


def _protocol(experiment, language):
    _require(
        _fields(experiment, {"id", "roles", "output", "actions", "observe"}, {"construct"})
        and _label(experiment["id"]),
        "Invalid experiment fields or ID",
    )
    roles, output, observe = (experiment[key] for key in ("roles", "output", "observe"))
    _require(_names(roles) and all(role in language.names for role in roles), "Invalid experiment roles")
    _require(
        type(output) is str and output in language.names and output not in roles,
        "Expected a declared unbound output role",
    )
    if "construct" in experiment:
        constructor = experiment["construct"]
        _require(_fields(constructor, set(), {"args", "kwargs"}), "Invalid literal constructor")
        _arguments(constructor)
    actions, names, captures = experiment["actions"], {}, {}
    _require(type(actions) is list and bool(actions), "Expected nonempty actions")
    role_set = set(roles)
    for index, action in enumerate(actions):
        name = _action(action, role_set, language)
        _require(name not in names, f"Duplicate action ID {name!r}")
        names[name] = index
        if "capture" in action:
            capture = action["capture"]
            _require(capture not in captures, f"Duplicate capture {capture!r}")
            captures[capture] = index
    _require(
        type(observe) is str and observe in names and "method" in actions[names[observe]],
        "Observe must name a public call",
    )
    _require("expect" not in actions[names[observe]], "The observed output comes from the contract")
    domains = [language.domains[language.names[role]] for role in roles]
    return _observed_closure(actions, names, captures, observe), domains


def _observed_closure(actions, names, captures, observe):
    order = _ordered_actions(actions, names, captures)
    closure = {names[observe]}
    for index in reversed(order):
        if index in closure:
            closure.update(names[name] for name in actions[index]["requires"])
    return [actions[index] for index in order if index in closure]


def observed_actions(experiment):
    """Map grounded step positions to actions in an already validated experiment.

    Authoring uses this same dependency closure for source links. A compound
    public observation uses an earlier call's literal expect and the derived
    final result; the expect does not introduce a new terminal output channel.
    """
    actions = experiment["actions"]
    names = {action["id"]: i for i, action in enumerate(actions)}
    captures = {action["capture"]: i for i, action in enumerate(actions) if "capture" in action}
    return _observed_closure(actions, names, captures, experiment["observe"])


def _raw_action(action):
    return {key: action[key] for key in ("action", "handle", "path", "value")}


def _step(action, bindings, named):
    if "action" in action:
        return deepcopy(_raw_action(action))

    def ground(term):
        return deepcopy(term["literal"] if "literal" in term else bindings[term["ref"]])

    args, kwargs = _arguments(action)
    step = {
        "method": action["method"],
        "args": [ground(term) for term in args],
        "kwargs": {name: ground(term) for name, term in kwargs.items()},
    }
    if "capture" in action:
        step["capture"] = action["capture"]
    if "projection" in action:
        step["projection"] = deepcopy(action["projection"])
    if named and ("capture" in action or "projection" in action):
        step["event"] = action["id"]
    if "expect" in action:
        step["expect"] = deepcopy(action["expect"])
    return step


def _receipt(code, probes=None, residuals=None, **finding):
    return {
        "code": _NAMESPACE + code,
        "probes": [] if probes is None else probes,
        "residuals": [{"code": _NAMESPACE + code, **finding}] if residuals is None else residuals,
        **({"detail": finding["detail"]} if "detail" in finding else {}),
    }


def _synthesize(validated, experiments, limits):
    basis, language = relational_eval._language(validated)
    experiments = relational_contract._wire(experiments)
    _require(type(experiments) is list, "Expected an ordered list of experiments")
    limits = {} if limits is None else relational_contract._wire(limits)
    _require(
        type(limits) is dict and limits.keys() <= _DEFAULTS.keys()
        and all(type(n) is int and n >= 0 for n in limits.values()),
        "Expected nonnegative synthesis limits",
    )
    caps = {name: min(limits.get(name, default), _CEILINGS[name]) for name, default in _DEFAULTS.items()}
    catalog, seen = [], set()
    for experiment in experiments:
        actions, domains = _protocol(experiment, language)
        name = experiment["id"]
        _require(name not in seen, f"Duplicate experiment ID {name!r}")
        seen.add(name)
        catalog.append((experiment, actions, domains, prod(map(len, domains))))
    candidates = sum(count for _, _, _, count in catalog)
    action_count = sum(count * len(actions) for _, actions, _, count in catalog)
    for key, work in (("assignments", candidates), ("probes", candidates), ("actions", action_count)):
        if work > caps[key]:
            return _receipt("bounded", limit=key, required=work, maximum=caps[key])

    fact_id = "semantic_synthesis:binding"
    used = {name for name, _ in language.obligations}
    while fact_id in used:
        fact_id += ":"
    steps_left = caps["steps"]
    probes, residuals = [], []
    bounded = False
    for experiment, actions, domains, _ in catalog:
        for values in product(*domains):
            bindings = dict(zip(experiment["roles"], values, strict=True))
            name = experiment["id"]
            identity = f"{name}:{relational_contract._digest(bindings)}"
            facts = [{"id": fact_id, "basis": basis, "bindings": bindings}]
            for action in actions:
                if "when" not in action:
                    continue
                result = relational_eval.evaluate(validated, facts, action["when"], {"steps": steps_left})
                steps_left -= result["work"]["steps"]
                code = result["code"]
                if code == "semantic_eval:entailed":
                    continue
                bounded |= code == "semantic_eval:bounded"
                residuals.append({
                    "code": _NAMESPACE + "guard_" + code.removeprefix("semantic_eval:"),
                    "experiment": name,
                    "probe": identity,
                    "bind": bindings,
                    "action": action["id"],
                    "reason": code,
                })
                break
            else:
                named = any("projection" in action for action in actions)
                history = {"steps": [_step(action, bindings, named) for action in actions]}
                if "construct" in experiment:
                    history["construct"] = deepcopy(experiment["construct"])
                probes.append({
                    "id": identity,
                    "mode": "receiver",
                    "bind": bindings,
                    "output": experiment["output"],
                    "execution": {"history": history, "point": len(actions) - 1},
                })
    return _receipt("bounded" if bounded else "ready", probes, residuals)


def synthesize(validated, experiments, limits=None):
    """Ground the observed dependency closure under each allowed finite binding."""
    try:
        return _synthesize(validated, experiments, limits)
    except relational_contract._Invalid as exc:
        return _receipt("invalid", detail=str(exc))
