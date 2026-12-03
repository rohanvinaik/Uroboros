"""Bounded, source-only alternatives for a reviewed receiver opening.

Replay binds actual worked calls before comparing the typed transition language.
The intake neighborhood varies one declared choice at a time. Its survivors
and common public question are hypotheses until a source reading is reviewed.
Unvisited choices and unavailable public points do not refute a hypothesis.
"""

from __future__ import annotations

from collections import deque
from copy import deepcopy
from itertools import islice, product

from . import receiver_keyed, receiver_program, semantic_contract, state_contract

FORMAT = "receiver_intake/1"
_LIMIT = 120
_QUESTIONS = 192
_EXAMPLE_STEPS = 384


def _wire(value):
    return state_contract._json(value)


def _start(program):
    state = program["state"]
    return {} if state["kind"] == "keyed" else state["initial"]


def _call(program, signatures, step, *, literal_defaults=False):
    method = step["method"]
    if "projection" in step or method not in program["methods"]:
        raise ValueError("unsupported public observation")
    formals = program["methods"][method]["parameters"]
    if literal_defaults:
        arguments, ungrounded = state_contract.bind_public_arguments(
            method, signatures[method], step["args"], step.get("kwargs", {}),
        )
        if unresolved := [role for role in formals if role in ungrounded]:
            raise ValueError(f"Nonliteral or mutable default for {unresolved[0]}")
    else:
        sign = state_contract._signature(method, signatures[method])
        arguments = sign.bind(None, *step["args"], **step.get("kwargs", {})).arguments
    values = {name: arguments[name] for name in formals}
    outside = [name for name, sort in formals.items() if receiver_program._sort(values[name]) != sort]
    return method, values, outside


def replay(program, signatures, histories, *, literal_defaults=False, hypothetical=False, prior_operations=None,
           typed_expectations=False):
    """Audit literal judgments or predict public outcomes without treating proposed expectations as facts."""
    results = []
    if sum(len(history["steps"]) for history in histories) > _EXAMPLE_STEPS:
        return [{"standing": "unavailable", "reason": "example_step_bound", "limit": _EXAMPLE_STEPS}]
    for number, history in enumerate(histories):
        calls = []
        construct = history.get("construct", {})
        if construct.get("args") or construct.get("kwargs"):
            results.append({"row": f"history:{number}:init", "standing": "unavailable"})
            continue
        for index, step in enumerate(history["steps"]):
            identity = {"row": f"history:{number}:{index}", "source": step["source"]}
            try:
                calls.append(_call(program, signatures, step, literal_defaults=literal_defaults))
                _, predictions, links = receiver_program._history(
                    program, _start(program), calls, prior_operations=prior_operations,
                )
                if len(predictions) != len(calls) or "expect" not in predictions[-1]:
                    raise ValueError("The model leaves this reached point open.")
                prediction = predictions[-1]["expect"]
            except (KeyError, StopIteration, TypeError, ValueError) as error:
                results.append({**identity, "standing": "unavailable", "reason": str(error)})
                break
            expected = step.get("expect")
            if hypothetical:
                results.append({**identity, "standing": "predicted", "prediction": prediction,
                                "law": links[-1]["law"]})
                if "raises" in prediction and not (expected and "raises" in expected):
                    break
                continue
            if expected is None and "raises" not in prediction:
                continue
            if expected is None:
                results.append({**identity, "standing": "unavailable", "prediction": prediction})
                break
            verdict = (state_contract.outcome_verdict(prediction, expected) if typed_expectations else
                       "passed" if _wire(expected) == _wire(prediction) else "contradicted")
            results.append({**identity, "standing": "consistent" if verdict == "passed" else verdict,
                            "expected": expected, "prediction": prediction})
            if verdict != "passed":
                break
    return results


def evidence(signatures, histories):
    """Find same-prefix, different-argument witnesses without deciding storage."""
    if not histories:
        return None
    points, witnesses = {}, []
    for number, history in enumerate(histories):
        prefix = [history.get("construct", {"args": [], "kwargs": {}})]
        for index, step in enumerate(history["steps"]):
            value = step.get("expect", {}).get("return")
            if value is not None and step["method"] in signatures:
                key = _wire(prefix), step["method"]
                location = f"history:{number}:{index}"
                args = [step.get("args", []), step.get("kwargs", {})]
                for other in points.get(key, ()):
                    if _wire(args) != _wire(other["arguments"]) and _wire(value) != _wire(other["return"]):
                        witnesses.append({"method": step["method"], "earlier": other,
                                          "later": {"row": location, "arguments": args, "return": value}})
                        break
                points.setdefault(key, []).append({"row": location, "arguments": args, "return": value})
            prefix.append(state_contract.step_identity(step))
    return {"format": FORMAT, "histories_sha256": semantic_contract._digest(histories),
            "different_arguments": witnesses[:32]}


def _terms(state, params, sort, *, effect=False):
    if sort not in receiver_program._TYPES:
        return []
    terms = [{"op": "literal", "value": value} for value in (False, True, None)
             if receiver_program._sort(value) == sort]
    terms += [{"op": kind, **({"arg": name} if keys else {})}
              for kind, keys in receiver_program._TERMS.items() if kind != "literal"
              for name in (params if keys else [None])]
    return [term for term in terms if receiver_program._term_sort(term, state, params, effect=effect) == sort]


def _effects(state, params):
    yield {"op": "identity"}
    terms = _terms(state, params, state["sort"], effect=True)
    if state["kind"] == "scalar":
        yield from ({"op": "assign", "value": term} for term in terms)
    else:
        for name, sort in params.items():
            if sort == state["key_sort"]:
                yield {"op": "erase", "key": name}
                yield from ({"op": "store", "key": name, "value": term} for term in terms)


def _alternatives(proposal, signatures, *, composed=False):
    state = proposal["state"]
    for method, branches in proposal["operations"].items():
        params, returned = receiver_keyed._signature(signatures, method)
        returned_sorts = ([sort for sort, kind in receiver_program._TYPES.items()
                           if kind in receiver_program._return_types(returned)] if composed
                          else ["null" if returned == "None" else returned])
        for index, branch in enumerate(branches):
            when = branch["when"]
            guards = []
            if when["op"] in {"present", "missing"}:
                guards = [{"op": op, "arg": arg} for op, arg in product(("present", "missing"), params)
                          if params[arg] == state.get("key_sort")]
            elif "limit" in when:
                guards = [dict(when, limit=when["limit"] + delta) for delta in (-1, 1)]
            elif when["op"] == "equal" and index == len(branches) - 2:
                guards = [dict(when, arg=name) for name in params]
            fields = {
                "outcome": [{"op": "return", "value": term} for sort in returned_sorts for term in _terms(state, params, sort)],
                "effect": list(_effects(state, params)), "when": guards,
            }
            for field, replacements in fields.items():
                for replacement in replacements:
                    if _wire(replacement) == _wire(branch[field]):
                        continue
                    candidate = deepcopy(proposal)
                    candidate["operations"][method][index][field] = replacement
                    yield candidate, [method, index, field]
                    item = replacement.get("value", {})
                    if (composed and field == "outcome" and item.get("op") in {"item", "new_item"}
                            and when["op"] == "always"):
                        scoped = deepcopy(proposal)
                        scoped["operations"][method].insert(index, {
                            **branch, "when": {"op": "present", "arg": item["arg"]}, "outcome": replacement,
                        })
                        yield scoped, [method, index, "guarded_outcome"]
            if index > 0 and any(receiver_program.shadowed(other["when"], when) for other in branches[:index]):
                candidate = deepcopy(proposal)
                candidate["operations"][method].pop(index)
                yield candidate, [method, index, "remove_shadowed_branch"]


def _convert_shape(proposal, signatures):
    """Offer only shape changes with a complete typed translation of the draft."""
    state = proposal["state"]
    if state["kind"] != "scalar":
        if state["sort"] != "bool":
            return
        changed = deepcopy(proposal)
        changed["state"] = {k: v for k, v in state.items() if k != "key_sort"}
        changed["state"].update(kind="scalar", initial=False)
        for branches in changed["operations"].values():
            for branch in branches:
                effect, outcome = branch["effect"], branch["outcome"]
                if branch["when"]["op"] in {"present", "missing"} or effect["op"] == "erase":
                    return
                if effect["op"] == "store":
                    effect.pop("key")
                    effect["op"] = "assign"
                term = outcome.get("value", {})
                if term.get("op") in {"member", "item", "new_item"}:
                    outcome["value"] = {"op": "previous" if term["op"] == "item" else "current"}
        yield changed, ["state", "kind"]
        return
    for key_sort in ("str", "int"):
        changed = deepcopy(proposal)
        changed["state"] = {k: v for k, v in state.items() if k != "initial"}
        changed["state"].update(kind="keyed", key_sort=key_sort)
        valid = True
        for method, branches in changed["operations"].items():
            parameters, _ = receiver_keyed._signature(signatures, method)
            keys = [name for name, sort in parameters.items() if sort == key_sort]
            for branch in branches:
                slots = [(branch["effect"], "value"), (branch["outcome"], "value")]
                for node, field in slots:
                    term = node.get(field, {})
                    if term.get("op") in {"previous", "current"} and len(keys) == 1:
                        op = ("member" if state["sort"] == "bool" and node["op"] == "return"
                              and branch["effect"]["op"] == "identity"
                              else "item" if term["op"] == "previous" else "new_item")
                        node[field] = {"op": op, "arg": keys[0]}
                effect = branch["effect"]
                if effect["op"] == "assign":
                    if len(keys) != 1 or effect["value"] == {"op": "arg", "arg": keys[0]}:
                        valid = False
                        break
                    effect.update(op="store", key=keys[0])
        if valid:
            yield changed, ["state", "kind"]


def _opened(proposal, catalog, signatures, histories):
    program, _ = receiver_program._normalize(proposal, catalog, signatures)
    return program, replay(program, signatures, histories)


def _compatible(results):
    return all(row["standing"] == "consistent" for row in results) and bool(results)


def _public(step):
    return {k: v for k, v in step.items() if k != "source"}


def _question(programs, signatures, histories, *, accepts=None):
    """Find a common prefix whose next public consequence partitions survivors."""
    prefixes = [[]]
    for history in histories:
        if not history.get("construct", {}).get("args") and not history.get("construct", {}).get("kwargs"):
            prefixes.extend([list(map(_public, history["steps"][:i])) for i in range(1, len(history["steps"]) + 1)])
    reference = next(iter(programs.values()))
    actions = receiver_program._actions(reference)
    best, work = None, 0
    for prefix in sorted(prefixes, key=len):
        for method, values, _ in actions:
            if work >= _QUESTIONS:
                return best, work, True
            work += 1
            final = {"method": method, "args": list(values.values())}
            predictions = {}
            try:
                for identity, program in programs.items():
                    calls = [_call(program, signatures, step) for step in [*prefix, final]]
                    _, steps, _ = receiver_program._history(program, _start(program), calls)
                    if len(steps) != len(calls) or "expect" not in steps[-1] or any(
                        "expect" in step and _wire(step["expect"]) != _wire(predicted.get("expect"))
                        for step, predicted in zip(prefix, steps, strict=False)
                    ):
                        break
                    predictions[identity] = steps[-1]["expect"]
            except (KeyError, StopIteration, TypeError, ValueError):
                continue
            if len(predictions) != len(programs):
                continue
            groups = {}
            for identity, outcome in predictions.items():
                groups.setdefault(_wire(outcome), {"expected": outcome, "members": []})["members"].append(identity)
            if len(groups) <= 1 or accepts is not None and not accepts([*prefix, final]):
                continue
            score = sum(len(group["members"]) * (len(programs) - len(group["members"])) for group in groups.values())
            if best is None or score > best["score"]:
                best = {"prefix": prefix, "call": final, "score": score,
                        "choices": {f"reading:{n}": group for n, group in enumerate(groups.values(), 1)}}
    return best, work, False


def reachable_question(programs, signatures, histories, original, source_laws):
    """Explore jointly reachable public prefixes without assuming any model's prediction."""
    known = {tuple(_wire(state_contract.step_identity(step)) for step in history["steps"][:index + 1])
             for history in histories if not any(history.get("construct", {}).values())
             for index, step in enumerate(history["steps"]) if "expect" in step}
    actions = {}
    for program in programs.values():
        for method, values, _ in receiver_program._actions(program):
            call = {"method": method, "args": list(values.values()), "kwargs": {}}
            actions.setdefault(_wire(call), call)
    initial = {identity: _start(program) for identity, program in programs.items()}
    anchored = frozenset(identity for identity, laws in source_laws.items() if "initial" in laws)
    frontier = deque([((), initial, anchored)])
    visited, work, best, best_rank = {_wire([initial, sorted(anchored)])}, 0, None, None
    limit = min(receiver_program._MAX_EDGES, _QUESTIONS * receiver_program._MAX_STEPS * 2)
    bounds = {"edge_limit": limit, "depth_limit": receiver_program._MAX_STEPS}
    while frontier:
        prefix, before, prior_support = frontier.popleft()
        for call in actions.values():
            if work >= limit:
                return best, {**bounds, "edges": work, "states": len(visited), "bounded": True}
            sequence = (*prefix, call)
            work += 1
            states, groups, continuing, support = {}, {}, [], set(prior_support)
            for identity, prior_state in before.items():
                try:
                    program = programs[identity]
                    bound = _call(program, signatures, call, literal_defaults=True)
                    state, outcomes, links = receiver_program._history(program, prior_state, [bound])
                    if not outcomes or "expect" not in outcomes[0]:
                        continue
                except (KeyError, StopIteration, TypeError, ValueError):
                    continue
                outcome = outcomes[-1]["expect"]
                states[identity] = state
                if links[0]["law"] in source_laws.get(identity, ()):
                    support.add(identity)
                groups.setdefault(_wire(outcome), {"expected": outcome, "members": []})["members"].append(identity)
                if "return" in outcome:
                    continuing.append(identity)
            if original not in states:
                continue
            observed = tuple(_wire(state_contract.step_identity(step)) for step in sequence)
            incumbent = next(group for group in groups.values() if original in group["members"])
            scoped = {identity for identity in states if identity in support} | {original}
            if not scoped.issubset(incumbent["members"]) and observed not in known:
                sizes = [len(scoped.intersection(group["members"])) for group in groups.values()]
                score = sum(size * (len(scoped) - size) for size in sizes)
                rank = (score, -len(sequence))
                if best_rank is None or rank > best_rank:
                    best_rank = rank
                    best = {"prefix": list(prefix), "call": call, "score": score,
                            "choices": {f"reading:{n}": group for n, group in enumerate(groups.values(), 1)},
                            "unavailable": [identity for identity in programs if identity not in states],
                            "scoped": sorted(scoped)}
            if len(sequence) >= receiver_program._MAX_STEPS or original not in continuing or len(continuing) <= 1:
                continue
            next_states = {identity: states[identity] for identity in continuing}
            retained_support = frozenset(support.intersection(next_states))
            key = _wire([next_states, sorted(retained_support)])
            if key not in visited:
                visited.add(key)
                frontier.append((sequence, next_states, retained_support))
    return best, {**bounds, "edges": work, "states": len(visited), "bounded": False}


def effect_question(hypotheses, signatures, histories, prefix, pairs, *, distinct=False):
    """Partition forecasts from unchanged continuations of one checked event."""
    depth = receiver_program._MAX_STEPS - len(prefix)
    bounds = {"depth_limit": receiver_program._MAX_STEPS, "edge_limit": _QUESTIONS}
    known = {tuple(_wire(state_contract.step_identity(step, include_event=False))
                   for step in history["steps"][:index + 1])
             for history in histories if not any(history.get("construct", {}).values())
             for index, step in enumerate(history["steps"]) if "expect" in step}
    actions = {_wire(step): step for step in prefix}
    for program, _ in hypotheses.values():
        for method, values, _ in receiver_program._actions(program):
            call = {"method": method, "args": list(values.values()), "kwargs": {}}
            actions.setdefault(_wire(call), call)
    frontier: deque[tuple[tuple[dict, ...], dict]] = deque(
        [((), {identity: state for identity, (_, state) in hypotheses.items()})],
    )
    visited, work, best, best_rank = set(), 0, None, None
    alternatives = {}

    def result(bounded):
        trace = {**bounds, "edges": work, "bounded": bounded}
        if distinct:
            ranked = sorted(alternatives.values(), key=lambda entry: entry[0], reverse=True)
            trace["alternatives"] = [question for _, question in ranked]
        return best, trace

    while frontier and depth > 0:
        path, states = frontier.popleft()
        for call in actions.values():
            if work >= _QUESTIONS:
                return result(True)
            work += 1
            suffix = (*path, call)
            predictions, successors, reached = {}, {}, {}
            for identity, state in states.items():
                program, _ = hypotheses[identity]
                try:
                    after, steps, links = receiver_program._history(
                        program, state, [_call(program, signatures, call, literal_defaults=True)],
                    )
                except (KeyError, StopIteration, TypeError, ValueError):
                    continue
                if "expect" not in steps[0]:
                    continue
                predictions[identity] = steps[0]["expect"]
                reached[identity] = links[0]["law"]
                if "return" in steps[0]["expect"]:
                    successors[identity] = after
            separated = [[left, right] for left, right in pairs if left in predictions and right in predictions
                         and _wire(predictions[left]) != _wire(predictions[right])]
            sequence = [*prefix, *suffix]
            observed = tuple(_wire(state_contract.step_identity(step, include_event=False)) for step in sequence)
            score = len(separated)
            rank = (score, -len(suffix))
            if separated and observed not in known and (distinct or best_rank is None or rank > best_rank):
                groups = {}
                for identity, outcome in predictions.items():
                    groups.setdefault(_wire(outcome), {"expected": outcome, "members": []})["members"].append(identity)
                question = {"prefix": sequence[:-1], "call": call, "score": score,
                            "choices": {f"reading:{n}": group for n, group in enumerate(groups.values(), 1)},
                            "unavailable": [identity for identity in hypotheses if identity not in predictions],
                            "separates_effects": separated}
                if distinct:
                    question["observer_laws"] = reached
                    role = _wire([call["method"], sorted({law for pair in separated for hyp in pair
                                                         for law in [reached[hyp]]})])
                    if role not in alternatives or rank > alternatives[role][0]:
                        alternatives[role] = (rank, question)
                if best_rank is None or rank > best_rank:
                    best_rank, best = rank, question
            if len(suffix) >= depth or not any(a in successors and b in successors for a, b in pairs):
                continue
            key = _wire(successors)
            if distinct or key not in visited:
                visited.add(key)
                frontier.append((suffix, successors))
    return result(False)


def analyze(proposal, catalog, signatures, histories, *, force=False):
    """Replay a draft and, for a concrete conflict, search a bounded local version space."""
    try:
        draft, original = _opened(proposal, catalog, signatures, histories)
    except (KeyError, StopIteration, TypeError, ValueError) as error:
        draft = None
        original = [{"standing": "inadmissible", "reason": str(error)}]
    record = {"format": FORMAT, "draft": original}
    fault = any(row["standing"] in {"contradicted", "inadmissible"} for row in original)
    if not histories:
        return record
    surviving, unresolved, programs, work = {}, {}, {}, 0
    if _compatible(original) and draft is not None:
        token = semantic_contract._digest(draft)
        surviving[token] = {"proposal": proposal, "site": [], "checks": original}
        programs[token] = draft
    family = _convert_shape(proposal, signatures)
    neighborhood = (item for mode in (family, _alternatives(proposal, signatures) if fault or force else ())
                    for item in mode)
    candidates = list(islice(neighborhood, _LIMIT + 1))
    for candidate, site in candidates[:_LIMIT]:
        work += 1
        try:
            program, findings = _opened(candidate, catalog, signatures, histories)
        except (KeyError, StopIteration, TypeError, ValueError):
            continue
        if _compatible(findings):
            token = semantic_contract._digest(program)
            surviving[token] = {"proposal": candidate, "site": site, "checks": findings}
            programs[token] = program
        elif not any(row["standing"] == "contradicted" for row in findings):
            token = semantic_contract._digest(program)
            unresolved[token] = {"proposal": candidate, "site": site, "checks": findings}
    if fault or force or len(surviving) > 1:
        record.update(candidates=surviving, capped=len(candidates) > _LIMIT, work=work)
    if unresolved:
        record["unresolved"] = unresolved
    if 1 < len(surviving) <= 8:
        try:
            question, count, bounded = _question(programs, signatures, histories)
        except (KeyError, StopIteration, TypeError, ValueError):
            question, count, bounded = None, 0, True
        record.update(question=question, question_work=count, question_bounded=bounded)
    return record
