"""Draft-independent finite transition search over declared receiver calls.

Operations are assigned on their first reached public call. Each assignment
is propagated through every worked history before further choices are made.
Behavioral survivors carry no prose authority until their source is read.
"""

from __future__ import annotations

import re
from collections import deque
from itertools import product, zip_longest

from . import (
    receiver_intake,
    receiver_keyed,
    receiver_program,
    receiver_source,
    semantic_contract,
    state_contract,
)

FORMAT = "receiver_basis/1"
SOURCE_FORMAT = "receiver_basis/2"
CURRENT = "receiver_basis/3"
_NODES = 9000
_PER_STATE = 9
_VISIBLE = 12
_REACH = 512
_MATERIALIZE = 768
_LEADING_CALL = re.compile(r"^\s*[-*` ]*(?:[^\W\d]\w*\.)?([^\W\d]\w*)\s*\(")


def _unique(items):
    return list({state_contract._json(value): value for value in items}.values())


def _inputs(signatures, histories, *, allow_unseen=False):
    methods = {name: receiver_keyed._signature(signatures, name) for name in signatures if not name.startswith("_")}
    constructor = state_contract._signature("__init__", signatures["__init__"])
    if not 1 < len(methods) <= 4 or len(constructor.parameters) != 1:
        return None
    for method, (params, returned) in methods.items():
        signature = state_contract._signature(method, signatures[method])
        if len(signature.parameters) != len(params) + 1 or not set(params.values()) <= receiver_program._TYPES.keys():
            return None
        if returned not in receiver_program._TYPE_NAMES or len(params) > 3:
            return None
    bound, sample = [], {method: [] for method in methods}
    if sum(len(history["steps"]) for history in histories) > 48:
        return None
    for history in histories:
        construct = history.get("construct", {})
        if construct.get("args") or construct.get("kwargs"):
            return None
        steps = []
        for step in history["steps"]:
            method = step["method"]
            if method not in methods or "projection" in step:
                return None
            params, _ = methods[method]
            signature = state_contract._signature(method, signatures[method])
            actual = signature.bind(None, *step["args"], **step.get("kwargs", {})).arguments
            values = {name: actual[name] for name in params}
            outside = [name for name, value in values.items() if receiver_program._sort(value) != params[name]]
            call = method, values, outside
            expect = step.get("expect")
            if expect is not None and (set(expect) not in ({"raises"}, {"return"}) or
                                       "return" in expect and receiver_program._sort(expect["return"]) is None):
                return None
            steps.append((call, expect))
            sample[method].append((call, expect))
        bound.append(steps)
    if (allow_unseen or all(sample.values())) and any(expect for rows in sample.values() for _, expect in rows):
        return methods, bound, sample
    return None


def _states(methods, sample, initial_choices=()):
    seen = [verdict["return"] for rows in sample.values() for _, verdict in rows if verdict and "return" in verdict]
    formals = {sort for params, _ in methods.values() for sort in params.values()}
    sorts = formals | {receiver_program._sort(value) for value in seen} | {"null"}
    for sort in ("bool", "int", "str", "null"):
        if sort not in sorts:
            continue
        initials = _unique([value for value in [*initial_choices, *seen, False, True, 0, "", None]
                            if receiver_program._sort(value) == sort])
        for value in initials[:6]:
            yield {"kind": "scalar", "sort": sort, "initial": value}
    for key_sort in ("str", "int"):
        if key_sort in formals:
            for sort in ("null", "bool", "int", "str"):
                if sort in sorts:
                    yield {"kind": "keyed", "sort": sort, "key_sort": key_sort}


def _guards(state, params, rows):
    raised = any(expect and "raises" in expect for _, expect in rows)
    for name, sort in params.items():
        if state["kind"] == "keyed" and sort == state["key_sort"] and len(rows) > 1:
            yield {"op": "present", "arg": name}
            yield {"op": "missing", "arg": name}
        if sort == "int" and raised:
            sample_bounds = [values[name] + 1 for (_, values, _), expect in rows
                             if type(values[name]) is int and expect and "raises" in expect]
            for limit in dict.fromkeys([0, 1, *sample_bounds[:3]]):
                if abs(limit) <= 1_000_000:
                    yield {"op": "invalid_exact_int", "arg": name, "limit": limit}
                    yield {"op": "invalid_int", "arg": name, "limit": limit}


def _branches(state, params, returned, rows, exceptions=(), *, initializer_effect=False):
    terms = receiver_intake._terms(state, params, returned)
    if returned in {"int", "str"}:
        literal_results = _unique([expect["return"] for _, expect in rows if expect and "return" in expect
                                   and receiver_program._sort(expect["return"]) == returned])
        terms += [{"op": "literal", "value": value} for value in literal_results[:3]]
    outcomes = [{"op": "return", "value": term} for term in terms]
    observed = [expect["raises"] for _, expect in rows if expect and "raises" in expect and expect["raises"].isidentifier()]
    outcomes += [{"op": "raise", "exception": name} for name in dict.fromkeys([*exceptions, *observed])]
    effects = list(receiver_intake._effects(state, params))
    if initializer_effect and state["kind"] == "scalar" and state["sort"] in {"int", "str"}:
        effects.insert(1, {"op": "assign", "value": {"op": "literal", "value": state["initial"]}})
    for effect, outcome in product(effects, outcomes):
        term = outcome.get("value", {})
        # Canonicalize equivalent identity effects and reads under a fixed branch.
        if effect == {"op": "assign", "value": {"op": "previous"}}:
            continue
        if effect["op"] == "identity" and term.get("op") in {"previous", "new_item"}:
            continue
        if effect["op"] == "assign" and term.get("op") == "current" and effect["value"]["op"] in {"arg", "literal"}:
            continue
        yield {"effect": effect, "outcome": outcome}


def _observed(state, declaration, call, before, expect, branches):
    method, _, _ = call
    params, returned = declaration
    operation = {"parameters": params, "return_sort": returned,
                 "branches": [{"id": str(i), **branch} for i, branch in enumerate(branches)]}
    try:
        after, steps, _ = receiver_program._history({"state": state, "methods": {method: operation}}, before, [call])
    except (KeyError, StopIteration, TypeError, ValueError):
        return None
    outcome = steps[-1].get("expect")
    if expect is None and (not outcome or "raises" in outcome):
        return None
    if expect is not None and state_contract._json(outcome) != state_contract._json(expect):
        return None
    return {"after": after}


def _record_options(state, declaration, rows, call, before, expect, work):
    params, returned = declaration
    returned = "null" if returned == "None" else returned
    branches = list(_branches(state, params, returned, rows))
    always = {"op": "always"}
    for branch in branches:
        if not work.visit():
            return
        option = [{"when": always, **branch}]
        outcome = _observed(state, declaration, call, before, expect, option)
        if outcome is not None:
            yield option, outcome["after"]
    values = call[1]
    for guard in _guards(state, params, rows):
        applies = receiver_program._matches(guard, values, before)
        for change in branches:
            if not work.visit():
                return
            branch = {"when": guard if applies else always, **change}
            outcome = _observed(state, declaration, call, before, expect, [branch])
            if outcome is None:
                continue
            for sibling in branches:
                if not work.visit():
                    return
                if change == sibling:
                    continue
                if applies:
                    yield [branch, {"when": always, **sibling}], outcome["after"]
                else:
                    yield [{"when": guard, **sibling}, branch], outcome["after"]


class _Budget:
    def __init__(self, limit):
        self.limit = limit
        self.count = 0

    def visit(self):
        if self.count >= self.limit:
            return False
        self.count += 1
        return True


def _source_guards(state, dimensions, *, prefer_source=False):
    for dimension in dimensions:
        if dimension["kind"] == "membership" and state["kind"] == "keyed":
            order = ("missing", "present") if prefer_source and dimension["case"] == "missing" else ("present", "missing")
            yield from ({"op": op, "arg": dimension["arg"]} for op in order)
        if dimension["kind"] == "integer":
            yield from ({"op": op, "arg": dimension["arg"], "limit": limit}
                        for limit in dimension["limits"] if abs(limit) <= 1_000_000
                        for op in ("invalid_exact_int", "invalid_int"))


def _source_fill(state, declaration, rows, dimensions, option, index):
    params, returned = declaration
    exceptions = [name for row in dimensions for name in row["exceptions"]]
    changes = _branches(state, params, "null" if returned == "None" else returned, rows, exceptions,
                        initializer_effect=option[index]["when"]["op"] != "always")
    if exceptions and option[index]["when"]["op"] != "always":
        changes = sorted(changes, key=lambda change: change["outcome"]["op"] != "raise")
    for change in changes:
        yield [({**branch, **change} if i == index else branch) for i, branch in enumerate(option)]


def _source_options(state, declaration, rows, call, before, expect, work, dimensions, option):
    if option is None:
        viable = [item for item in dimensions if item["kind"] == "integer" or
                  declaration[0].get(item["arg"]) == state.get("key_sort")]
        options = ([{"when": guard}, {"when": {"op": "always"}}] for guard in _source_guards(state, viable))
    else:
        options = [option]
    for candidate in options:
        index = next(i for i, branch in enumerate(candidate) if receiver_program._matches(branch["when"], call[1], before))
        branch = candidate[index]
        variants = [candidate] if "effect" in branch else _source_fill(state, declaration, rows, dimensions, candidate, index)
        for proposed in variants:
            if not work.visit():
                return
            outcome = _observed(state, declaration, call, before, expect, [proposed[index]])
            if outcome is not None:
                yield proposed, outcome["after"]


def _search(state, methods, histories, sample, limit, dimensions=None, *, keep_partial=False):
    work = _Budget(limit)
    entries = [(i == 0, call, expect) for history in histories for i, (call, expect) in enumerate(history)]
    initial = receiver_intake._start({"state": state})

    def visit(index, before, chosen):
        while index < len(entries):
            reset, call, expect = entries[index]
            method = call[0]
            before = initial if reset else before
            if dimensions and method in dimensions:
                for option, after in _source_options(state, methods[method], sample[method], call, before, expect,
                                                      work, dimensions[method], chosen.get(method)):
                    yield from visit(index + 1, after, {**chosen, method: option})
                return
            if method not in chosen:
                for option, after in _record_options(state, methods[method], sample[method], call, before, expect, work):
                    yield from visit(index + 1, after, {**chosen, method: option})
                return
            outcome = _observed(state, methods[method], call, before, expect, chosen[method])
            if outcome is None:
                return
            before = outcome["after"]
            index += 1
        if keep_partial or _connected(chosen) or any("effect" not in branch for branches in chosen.values() for branch in branches):
            yield chosen

    results = []
    for ops in visit(0, initial, {}):
        results.append(ops)
        if len(results) > _PER_STATE:
            break
    return results[:_PER_STATE], work.count, len(results) > _PER_STATE or work.count >= limit


def _connected(operations):
    writes, reads = set(), set()
    for method, branches in operations.items():
        for branch in branches:
            if "effect" not in branch:
                continue
            if branch["effect"]["op"] != "identity":
                writes.add(method)
            if (branch["when"]["op"] in {"present", "missing"}
                    or branch["outcome"].get("value", {}).get("op") in {
                        "previous", "current", "item", "new_item", "member", "size", "add", "subtract",
                    }):
                reads.add(method)
    return bool(writes and reads and len(writes | reads) > 1)


def _source_sites(catalog, methods):
    sites = {name: [] for name in ("__init__", *methods)}
    spare = []
    for row in catalog["clauses"]:
        name = row["method"]
        if name is None and (call := _LEADING_CALL.match(row["text"])) and call[1] in methods:
            name = call[1]
        if name in methods or name == "__init__" or name is None:
            sites[name or "__init__"].append(row["line"])
        elif not row["required"]:
            spare.append(row["line"])
        else:
            return None
    if not all(0 < len(lines) <= 8 for lines in sites.values()):
        return None
    return sites, spare


def _rank(proposal):
    effects = [branch for branches in proposal["operations"].values() for branch in branches]
    return len(effects), sum(branch["effect"]["op"] != "identity" for branch in effects)


def _survivors(state, ops, sites, spare):
    return {"decision": "program", "state": {**state, "lines": sites["__init__"]},
            "operations": {name: [{**branch, "lines": sites[name]} for branch in branches]
                           for name, branches in ops.items()}, "non_normative": spare, "open": []}


def _reachable(program):
    needed = {branch["id"] for method in program["methods"].values() for branch in method["branches"]}
    actions = receiver_program._actions(program)
    initial = receiver_intake._start(program)
    queue = deque([initial])
    seen = {state_contract._json(initial)}
    count = 0
    while queue and count < _REACH:
        state = queue.popleft()
        for action in actions:
            if count >= _REACH:
                return "bounded"
            count += 1
            try:
                after, _, links = receiver_program._history(program, state, [action])
            except receiver_program._Inapplicable:
                continue
            except (KeyError, StopIteration, TypeError, ValueError):
                return "unsupported"
            needed.discard(links[0]["law"])
            key = state_contract._json(after)
            if key not in seen:
                seen.add(key)
                queue.append(after)
        if not needed:
            return "reached"
    return "bounded" if queue else "unreached"


def eligible(signatures, histories):
    try:
        named = unexamined(signatures, histories)
        typed = any(state_contract._function(method, signatures[method]).returns is not None for method in named)
        return _inputs(signatures, histories, allow_unseen=True) is not None or bool(typed and histories)
    except (KeyError, TypeError, ValueError, state_contract._Refused):
        return False


def unexamined(signatures, histories):
    observed = {step.get("method") for history in histories for step in history["steps"] if "expect" in step}
    return [method for method in signatures if not method.startswith("_") and method not in observed]


def disposition(signatures, initially_unexamined, histories, *, source_enabled):
    ungrounded = unexamined(signatures, histories)
    return {
        name: ("given" if name not in initially_unexamined else "grounded" if name not in ungrounded else
               "unexamined" if source_enabled else "outside_literal_scope")
        for name in signatures if not name.startswith("_")
    }


def _unseen_options(state, method, declaration, literals):
    params, returned = declaration
    returned = "null" if returned == "None" else returned
    choices = list(_branches(state, params, returned, [], initializer_effect=True))
    if state["kind"] != "scalar":
        return choices
    effects = list(receiver_intake._effects(state, params))
    terms = receiver_intake._terms(state, params, returned)
    for value in literals.get(method, ()):
        sort = receiver_program._sort(value)
        if sort == returned:
            terms.append({"op": "literal", "value": value})
        if sort == state["sort"]:
            effects.append({"op": "assign", "value": {"op": "literal", "value": value}})
        if sort == state["sort"] == "int" and value:
            effects.extend({"op": "assign", "value": {"op": op, "value": abs(value)}} for op in ("add", "subtract"))
    extra = [{"effect": effect, "outcome": {"op": "return", "value": term}} for effect, term in product(effects, terms)]
    return _unique([*choices, *extra])


def _pending_operations(state, operations, methods, dimensions):
    for name, (parameters, _) in methods.items():
        if name in operations:
            continue
        viable = [item for item in dimensions.get(name, ()) if item["kind"] == "integer" or
                  parameters.get(item["arg"]) == state.get("key_sort")]
        guards = list(_source_guards(state, viable, prefer_source=True))
        choices = [[{"when": guard}, {"when": {"op": "always"}}] for guard in guards] if guards else [[{"when": {"op": "always"}}]]
        for branches in choices:
            yield from _pending_operations(state, {**operations, name: branches}, methods, dimensions)
        return
    yield operations


def _materialize(state, operations, methods, sample, dimensions, budget, literals=None):
    for method, branches in operations.items():
        for index, branch in enumerate(branches):
            if "effect" in branch:
                continue
            if not sample[method] and literals is not None:
                changes = _unseen_options(state, method, methods[method], literals)
                if method in dimensions:
                    judged = _source_fill(state, methods[method], [], dimensions[method], branches, index)
                    changes = _unique([*(option[index] for option in judged), *changes])
                choices = [[{**item, **change} if at == index else item for at, item in enumerate(branches)] for change in changes]
            else:
                choices = _source_fill(state, methods[method], sample[method], dimensions[method], branches, index)
            for option in choices:
                if not budget.visit():
                    return
                if len(option) == 2 and all("effect" in item for item in option) and option[0]["effect"] == option[1]["effect"] and option[0]["outcome"] == option[1]["outcome"]:
                    continue
                yield from _materialize(state, {**operations, method: option}, methods, sample, dimensions, budget, literals)
            return
    if _connected(operations):
        yield operations


def _predict(program, signatures, prefix, calls):
    raw = [*prefix, *calls]
    try:
        events = [receiver_intake._call(program, signatures, step) for step in raw]
        _, steps, _ = receiver_program._history(program, receiver_intake._start(program), events)
    except (KeyError, StopIteration, TypeError, ValueError):
        return None
    if len(steps) != len(raw) or any(
        "expect" in point and state_contract._json(point["expect"]) != state_contract._json(outcome.get("expect"))
        for point, outcome in zip(prefix, steps, strict=False)
    ):
        return None
    return [step.get("expect") for step in steps[len(prefix):]]


def _partitions(programs, signatures, prefix, calls):
    points = {identity: _predict(program, signatures, prefix, calls) for identity, program in programs.items()}
    if any(not point or None in point for point in points.values()):
        return None
    if len(calls) == 2:
        first = _unique([point[0] for point in points.values()])
        if len(first) != 1:
            return None
        prefix = [*prefix, {**calls[0], "expect": first[0]}]
    groups = {}
    for identity, prediction in points.items():
        outcome = prediction[-1]
        groups.setdefault(state_contract._json(outcome), {"expected": outcome, "members": []})["members"].append(identity)
    if len(groups) < 2:
        return None
    return {"prefix": prefix, "call": calls[-1], "choices": {f"reading:{n}": group for n, group in enumerate(groups.values(), 1)},
            "dependent_prefix": len(calls) == 2}


def _rare_question(programs, signatures, histories, dimensions):
    """Look for a same-prefix contrast at a sourced guard or its later observer."""
    items = list(programs.values())
    candidates = _unique([receiver_intake._public(step) for history in histories for step in history["steps"]] + [
        {"method": method, "args": list(values.values())}
        for program in items for method, values, _ in receiver_program._actions(program)
    ])
    # Candidate continuations carry raw calls; original judgments stay on the known prefix.
    candidates = _unique([{k: v for k, v in step.items() if k in {"method", "args", "kwargs"}} for step in candidates])
    prefixes = _unique([[receiver_intake._public(step) for step in history["steps"][:n]]
                        for history in histories for n in range(len(history["steps"]) + 1)])
    prefixes.sort(key=len)
    work = _Budget(_REACH)
    for prefix in prefixes:
        for trigger in candidates:
            if trigger["method"] not in dimensions:
                continue
            roles = dimensions[trigger["method"]]
            if all(role.get("case") == "repeat" for role in roles) and not _repeated(items[0], signatures, prefix, trigger, roles):
                continue
            if all(role["kind"] == "integer" for role in roles) and not any(step["method"] == trigger["method"] for step in prefix):
                continue
            if not work.visit():
                return None, work.count, True
            if question := _partitions(programs, signatures, prefix, [trigger]):
                refinements = _refinements(programs, signatures, question, candidates, work)
                if refinements:
                    question["refinements"] = refinements
                return question, work.count, False
            if not prefix or not any(step["method"] == trigger["method"] for step in prefix):
                continue
            for observe in candidates:
                if observe["method"] == trigger["method"]:
                    continue
                if not work.visit():
                    return None, work.count, True
                if question := _partitions(programs, signatures, prefix, [trigger, observe]):
                    return question, work.count, False
    return None, work.count, False


def _refinements(programs, signatures, question, candidates, work):
    refinements = {}
    for choice, group in question["choices"].items():
        if len(group["members"]) < 2:
            continue
        selected = {token: programs[token] for token in group["members"]}
        for observe in candidates:
            if observe["method"] == question["call"]["method"]:
                continue
            if not work.visit():
                return refinements
            if refined := _partitions(selected, signatures, question["prefix"], [question["call"], observe]):
                refinements[choice] = refined
                break
    return refinements


def _repeated(program, signatures, prefix, trigger, dimensions):
    method, args, _ = receiver_intake._call(program, signatures, trigger)
    for step in prefix:
        if step["method"] != method:
            continue
        _, earlier, _ = receiver_intake._call(program, signatures, step)
        if any(state_contract._json(earlier[row["arg"]]) == state_contract._json(args[row["arg"]]) for row in dimensions):
            return True
    return False


def _focus_actions(program, histories):
    given = [{k: v for k, v in step.items() if k in {"method", "args", "kwargs"}}
             for history in histories for step in history["steps"]]
    values = _unique([value for step in given for value in [*step["args"], *step.get("kwargs", {}).values()]])
    controls, trials = [], []
    for method, args, _ in receiver_program._actions(program):
        trials.append({"method": method, "args": list(args.values())})
        formals = program["methods"][method]["parameters"]
        for name, sort in formals.items():
            for value in [item for item in values if receiver_program._sort(item) == sort][:3]:
                controls.append({"method": method, "args": list({**args, name: value}.values())})
    return _unique([*given, *controls, *trials])


def _observer_priority(program, action):
    branches = program["methods"][action["method"]]["branches"]
    return not all(branch["effect"]["op"] == "identity" for branch in branches)


def _focus_probes(reference, histories, focus):
    calls = _focus_actions(reference, histories)
    prefixes = _unique([[receiver_intake._public(step) for step in history["steps"][:n]]
                        for history in histories for n in range(len(history["steps"]), -1, -1)])
    prefixes.sort(key=lambda prefix: 0 if prefix else 1)
    for method in focus:
        targets = [call for call in calls if call["method"] == method][:12]
        observers = sorted((call for call in calls if call["method"] != method
                            and reference["methods"][call["method"]]["return_sort"] not in {"None", "null"}),
                           key=lambda action: _observer_priority(reference, action))
        for prefix in prefixes[:8]:
            for target in targets:
                yield prefix, [target]
                for observe in observers[:8]:
                    yield prefix, [target, observe]


def _focus_question(programs, signatures, histories, focus):
    reference = next(iter(programs.values()))
    work = _Budget(_REACH)
    fallthrough = None
    for prefix, calls in _focus_probes(reference, histories, focus):
        if not work.visit():
            return fallthrough, work.count, True
        question = _partitions(programs, signatures, prefix, calls)
        if question is None:
            continue
        if len(calls) == 1:
            actions = sorted(_focus_actions(reference, histories), key=lambda action: _observer_priority(reference, action))
            refinements = _refinements(programs, signatures, question, actions, work)
            if refinements:
                question["refinements"] = refinements
            return question, work.count, work.count >= _REACH
        if fallthrough is None:
            fallthrough = question
    return fallthrough, work.count, False


def reconsider(catalog, signatures, histories, *, legacy=False, attribution=None, policy=None):
    """Collect independently searched and replayed candidates on one public basis."""
    current = not legacy and catalog.get("format") in {"receiver_norms/2", "receiver_norms/3"}
    expanded = current and policy != SOURCE_FORMAT
    record = {"format": CURRENT if expanded else SOURCE_FORMAT if current else FORMAT,
              "basis": semantic_contract._digest([catalog, signatures, histories]),
              "candidates": {}, "work": 0, "capped": False}
    if expanded:
        record["unexamined"] = unexamined(signatures, histories)
    try:
        inputs = _inputs(signatures, histories, allow_unseen=expanded)
    except (KeyError, TypeError, ValueError, state_contract._Refused):
        inputs = None
    if inputs is None:
        return {**record, "standing": "outside_basis"}
    methods, bound, sample = inputs
    unseen = unexamined(signatures, histories) if expanded else []
    source = receiver_source.sites(catalog, signatures, methods) if current else None
    if source is not None and attribution is not None:
        source = {"linked": attribution["scopes"], "contextual": attribution["metadata"],
                  "unassigned": [], "missing": [], "shared": []}
    dimensions = receiver_source.dimensions(catalog, signatures, source) if source else {}
    literals = receiver_source.literals(catalog, source) if unseen and source else None
    if source is not None:
        record.update(source_sites=source, dimensions=dimensions)
        if attribution is None and (source["unassigned"] or source["contextual"] or source["shared"]):
            record["source_attribution_needed"] = True
    initial_choices = (literals or {}).get("__init__", [])
    states = list(_states(methods, sample, initial_choices))
    pools = []
    for state in states:
        found, cost, capped = _search(state, methods, bound, sample, _NODES // len(states), dimensions,
                                     keep_partial=bool(unseen))
        record["work"] += cost
        record["capped"] |= capped
        if found:
            pools.append((state, found))
    linked = _source_sites(catalog, methods) if source is None else _provisional_source(source)
    if not pools or linked is None:
        if pools and current:
            record["behavioral_survivors"] = [{"state": state, "operations": ops} for state, choices in pools for ops in choices]
        return {**record, "standing": "no_survivor" if not pools else "source_sites_open"}
    sites, spare = linked
    candidates, programs = record["candidates"], {}
    material = _Budget(_MATERIALIZE)
    if dimensions:
        record["latent_sites"] = [{"state": state, "operations": ops} for state, choices in pools for ops in choices
                                  if any("effect" not in branch for branches in ops.values() for branch in branches)]
    def complete(state, choices):
        for operations in choices:
            pending = _pending_operations(state, operations, methods, dimensions) if unseen else [operations]
            for ops in pending:
                for filled in _materialize(state, ops, methods, sample, dimensions, material, literals):
                    yield _survivors(state, filled, sites, spare)

    streams = [complete(state, choices) for state, choices in pools]
    completed = (item for row in zip_longest(*streams) for item in row if item is not None) if unseen else (
        item for stream in streams for item in stream
    )
    proposals = sorted(completed,
                       key=lambda item: (bool(initial_choices and item["state"].get("initial") not in initial_choices), _rank(item)))
    if dimensions or unseen:
        record["materialization_work"] = material.count
        record["capped"] |= material.count >= _MATERIALIZE
    # Seed each supported shape, and then fill the remaining window by structural size.
    by_shape = {}
    for proposal in proposals:
        state = proposal["state"]
        by_shape.setdefault((state["kind"], state.get("key_sort"), state["sort"]), proposal)
    ordered = _unique([*by_shape.values(), *proposals])
    fingerprints, probes = set(), None
    for proposal in ordered:
        if len(candidates) >= _VISIBLE:
            record["capped"] = True
            break
        try:
            program, audit = receiver_intake._opened(proposal, catalog, signatures, histories)
        except (KeyError, StopIteration, TypeError, ValueError):
            continue
        if not receiver_intake._compatible(audit):
            continue
        token = semantic_contract._digest(proposal)
        reached = _reachable(program)
        if reached != "reached":
            record["capped"] |= reached == "bounded"
            record.setdefault("unresolved", {})[token] = {"proposal": proposal, "standing": reached}
            continue
        focus = unseen or (list(dimensions) if expanded else [])
        if focus:
            if probes is None:
                probes = list(_focus_probes(program, histories, focus))[:48]
            fingerprint = semantic_contract._digest([_predict(program, signatures, prefix, calls) for prefix, calls in probes])
            if fingerprint in fingerprints:
                continue
            fingerprints.add(fingerprint)
        programs[token] = program
        candidates[token] = {"proposal": proposal, "checks": audit}
    if len(programs) > 1:
        question, count, capped = _focus_question(programs, signatures, histories, unseen) if unseen else (None, 0, False)
        if question is None and dimensions:
            question, spent, limited = _rare_question(programs, signatures, histories, dimensions)
            count, capped = count + spent, capped or limited
        if question is None:
            question, ordinary_count, ordinary_capped = receiver_intake._question(programs, signatures, histories)
            count, capped = count + ordinary_count, capped or ordinary_capped
        record.update(question=question, question_work=count, question_capped=capped)
    return {**record, "standing": "choices" if candidates else "no_survivor"}


def _provisional_source(source):
    linked = source["linked"]
    contextual = [*source["unassigned"], *source["contextual"]]
    if any(len(lines) > 8 for lines in linked.values()) or not contextual and source["missing"]:
        return None
    sites = {name: list(lines) or [contextual[0]] for name, lines in linked.items()}
    cited = {line for nums in sites.values() for line in nums}
    if source["unassigned"] and set(source["unassigned"]) - cited:
        return None
    return sites, [line for line in contextual if line not in cited]
