"""Draft-independent finite transition search over declared receiver calls.

Operations are assigned on their first reached public call. Each assignment
is propagated through every worked history before further choices are made.
Behavioral survivors carry no prose authority until their source is read.
"""

from __future__ import annotations

import re
from collections import deque
from itertools import product

from . import (
    receiver_intake,
    receiver_keyed,
    receiver_program,
    semantic_contract,
    state_contract,
)

FORMAT = "receiver_basis/1"
_NODES = 9000
_PER_STATE = 9
_VISIBLE = 12
_REACH = 512
_LEADING_CALL = re.compile(r"^\s*[-*` ]*(?:[^\W\d]\w*\.)?([^\W\d]\w*)\s*\(")


def _unique(items):
    return list({state_contract._json(value): value for value in items}.values())


def _inputs(signatures, histories):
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
    return (methods, bound, sample) if all(sample.values()) and any(expect for rows in sample.values() for _, expect in rows) else None


def _states(methods, sample):
    seen = [verdict["return"] for rows in sample.values() for _, verdict in rows if verdict and "return" in verdict]
    formals = {sort for params, _ in methods.values() for sort in params.values()}
    sorts = formals | {receiver_program._sort(value) for value in seen} | {"null"}
    for sort in ("bool", "int", "str", "null"):
        if sort not in sorts:
            continue
        initials = _unique([value for value in [*seen, False, True, 0, "", None] if receiver_program._sort(value) == sort])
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


def _branches(state, params, returned, rows):
    terms = receiver_intake._terms(state, params, returned)
    if returned in {"int", "str"}:
        literal_results = _unique([expect["return"] for _, expect in rows if expect and "return" in expect
                                   and receiver_program._sort(expect["return"]) == returned])
        terms += [{"op": "literal", "value": value} for value in literal_results[:3]]
    outcomes = [{"op": "return", "value": term} for term in terms]
    outcomes += [{"op": "raise", "exception": name} for name in dict.fromkeys(
        expect["raises"] for _, expect in rows if expect and "raises" in expect and expect["raises"].isidentifier()
    )]
    for effect, outcome in product(receiver_intake._effects(state, params), outcomes):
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


def _search(state, methods, histories, sample, limit):
    work = _Budget(limit)
    entries = [(i == 0, call, expect) for history in histories for i, (call, expect) in enumerate(history)]
    initial = receiver_intake._start({"state": state})

    def visit(index, before, chosen):
        while index < len(entries):
            reset, call, expect = entries[index]
            method = call[0]
            before = initial if reset else before
            if method not in chosen:
                for option, after in _record_options(state, methods[method], sample[method], call, before, expect, work):
                    yield from visit(index + 1, after, {**chosen, method: option})
                return
            outcome = _observed(state, methods[method], call, before, expect, chosen[method])
            if outcome is None:
                return
            before = outcome["after"]
            index += 1
        if _connected(chosen):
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


def reconsider(catalog, signatures, histories):
    """Collect independently searched and replayed candidates on one public basis."""
    record = {"format": FORMAT, "basis": semantic_contract._digest([catalog, signatures, histories]),
              "candidates": {}, "work": 0, "capped": False}
    try:
        inputs = _inputs(signatures, histories)
    except (KeyError, TypeError, ValueError, state_contract._Refused):
        inputs = None
    if inputs is None:
        return {**record, "standing": "outside_basis"}
    methods, bound, sample = inputs
    # Source site binding follows the behavioral search. Clauses contribute no values or transitions.
    states = list(_states(methods, sample))
    pools = []
    for state in states:
        found, cost, capped = _search(state, methods, bound, sample, _NODES // len(states))
        record["work"] += cost
        record["capped"] |= capped
        if found:
            pools.append((state, found))
    linked = _source_sites(catalog, methods)
    if not pools or linked is None:
        return {**record, "standing": "no_survivor" if not pools else "source_sites_open"}
    sites, spare = linked
    candidates, programs = record["candidates"], {}
    proposals = sorted((_survivors(state, ops, sites, spare) for state, ops_set in pools for ops in ops_set), key=_rank)
    # Seed each supported shape, and then fill the remaining window by structural size.
    by_shape = {}
    for proposal in proposals:
        state = proposal["state"]
        by_shape.setdefault((state["kind"], state.get("key_sort"), state["sort"]), proposal)
    ordered = _unique([*by_shape.values(), *proposals])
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
        programs[token] = program
        candidates[token] = {"proposal": proposal, "checks": audit}
    if len(programs) > 1:
        question, count, capped = receiver_intake._question(programs, signatures, histories)
        record.update(question=question, question_work=count, question_capped=capped)
    return {**record, "standing": "choices" if candidates else "no_survivor"}
