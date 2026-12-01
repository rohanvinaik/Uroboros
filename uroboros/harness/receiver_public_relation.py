"""Ground reviewed finite receiver relations in existing public histories.

make offers a bounded question from declarations, exact setup and source
sites. seat/reconstruct compute typed consequences from independently reviewed
role bindings. checks is the separate runtime discharge on completed rows.
No stage reads a Python candidate or moves authority between source clauses.
Version 3 ranks compiled alternatives before independent review and retains
exact source conflicts alongside independently seated siblings.
"""

from __future__ import annotations

import re
from itertools import combinations, takewhile

from ..semantics.relational_contract import same_outcome
from . import (
    contract,
    premises,
    receiver_coverage,
    receiver_history,
    receiver_keyed,
    receiver_norms,
    receiver_public_candidates,
    receiver_public_reading,
    receiver_roles,
    receiver_semantic_authoring,
    receiver_source,
    semantic_contract,
    semantic_questions,
    state_contract,
    state_proposal,
)

FORMAT = "receiver_public_relation/1"
SCHEDULED = receiver_public_candidates.FORMAT
RANKED = "receiver_public_relation/3"
CURRENT = "receiver_public_relation/4"
RANKED_FORMATS = {RANKED, CURRENT}
CHOICE = "receiver_public_distinction"
REVIEW = "receiver_public_relation_review"
_VALUES = {"int": int, "str": str, "bool": bool}
_INTEGER_GUARD = re.compile(
    r"\s*Validate (?:that )?(?P<role>[^\W\d]\w*) is (?:an? )?(?P<boundary>non-?negative|positive) "
    r"int(?:eger)? \(not bool\); (?:else|otherwise) raise (?P<exception>[A-Z]\w*Error)\.", re.IGNORECASE,
)
_NATIVE_POSITIVE_GUARD = re.compile(
    r"\s*Validate (?:that )?(?P<role>[^\W\d]\w*) is (?:an? )?int(?:eger)? greater than zero "
    r"\(not (?:a )?bool\); (?:else|otherwise) raise (?P<exception>[A-Z]\w*Error)\.", re.IGNORECASE,
)
_NATIVE_INTEGER_DOMAIN_GUARD = re.compile(
    r"\s*If (?P<role>[^\W\d]\w*)\s*<=\s*0 \(or bool\), raise (?P<exception>[A-Z]\w*Error)\.",
    re.IGNORECASE,
)


class _Conflict(ValueError):
    """Exact supplied clauses and a worked judgement disagree."""

    def __init__(self, detail, *, worked_call):
        super().__init__(detail)
        self.worked_call = worked_call


def _typed(value):
    return semantic_contract._wire(value)


def _givens(history, stop):
    return {
        "construct": history.get("construct", {"args": [], "kwargs": {}}),
        "construct_source": history.get("construct_source", {"kind": "implicit_example_constructor"}),
        "steps": history["steps"][:stop],
    }


def _clauses(prose, catalog):
    lines = list(prose.splitlines(keepends=True))
    starts = [0]
    for line in lines:
        starts.append(starts[-1] + len(line))
    for row in catalog["clauses"]:
        number, text = row["line"], row["text"]
        start = 0
        for index, separator in enumerate((*re.finditer(r"(?<=[.;])\s+", text), None), 1):
            stop = separator.start() if separator else len(text)
            fragment = text[start:stop]
            if fragment.strip():
                yield {"id": f"R{number}.{index}", "line": number, "text": fragment,
                       "span": [starts[number - 1] + start, starts[number - 1] + stop], "method": row["method"]}
            start = separator.end() if separator else stop


def _reference_questions(prose, signatures, semantics, catalog):
    if not catalog:
        return
    outcomes = receiver_history._outcome_sites(signatures)
    histories = semantics["histories"]
    seen = {step["method"] for history in histories for step in history["steps"]}
    unseen = sorted(outcomes.keys() - seen)
    values = receiver_history._values(histories)
    issued = set()
    for history in histories:
        if not receiver_history._eligible(history):
            continue
        observations = {}
        for point, step in enumerate(history["steps"]):
            result = step["expect"].get("return")
            declared = outcomes.get(step["method"])
            if type(result) is not {"integer": int, "string": str, "boolean": bool}.get(declared):
                continue
            key = receiver_history._identity(step)
            row = observations.setdefault(key, {"call": receiver_history._call(step), "values": set()})
            row["values"].add(_typed(result))
            row.update(prior=point, sort=outcomes[step["method"]], value=result)
        if not any(len(row["values"]) > 1 for row in observations.values()):
            continue
        bounded = list(observations.values())[:12]
        readers = {f"read{point + 1}": {key: row[key] for key in ("call", "prior", "sort", "value")}
                   for point, row in enumerate(bounded)}
        for method in unseen:
            if method in issued:
                continue
            sources = [name for name, row in readers.items() if row["sort"] == outcomes[method]]
            if not any(row["sort"] == outcomes[method] and row["value"] != readers[name]["value"]
                       for name in sources for row in readers.values()):
                continue
            action = next(receiver_history._novel_calls(method, signatures, values), None)
            if action is None:
                continue
            issued.add(method)
            formals = {str(point): dict(state_contract._signature(step["method"], signatures[step["method"]]).bind(
                None, *step["args"], **step["kwargs"],
            ).arguments) for point, step in enumerate(history["steps"])}
            yield {"kind": "prior_read_effect", "given": _givens(history, len(history["steps"])), "formals": formals,
                   "action": action, "readers": readers, "result_roles": sources,
                   "clauses": list(_clauses(prose, catalog)),
                   "search": {"read_bound": 12, "omitted_reads": len(observations) - len(bounded),
                              "action_selection": "first bound prefix and call per action", "unexamined_methods": unseen}}


def _order_reader(signatures, histories, key_sort, method):
    result = {}
    for reader in signatures:
        parameters, returns = receiver_keyed._signature(signatures, reader)
        if (reader.startswith("_") or reader == method or parameters or returns != f"list[{key_sort}]"):
            continue
        for history in histories:
            for step in history["steps"]:
                value = step.get("expect", {}).get("return")
                if (step["method"] == reader and not step["args"] and not step["kwargs"]
                        and type(value) is list and len(value) >= 2
                        and all(type(item) is _VALUES[key_sort] for item in value)):
                    result[reader] = receiver_history._call(step)
                    break
    return result


def _membership_action(signatures, histories, method):
    params, returned = receiver_keyed._signature(signatures, method)
    parts = returned.split(" | ")
    if len(params) != 1 or len(parts) != 2 or "None" not in parts:
        return None
    role, key_sort = next(iter(params.items()))
    value_sort = next(part for part in parts if part != "None")
    if key_sort not in _VALUES or value_sort not in _VALUES:
        return None
    sign = state_contract._signature(method, signatures[method])
    hits, misses = [], []
    for history in histories:
        for index, step in enumerate(history["steps"]):
            if step["method"] != method or "return" not in step.get("expect", {}):
                continue
            value = step["expect"]["return"]
            key = sign.bind(None, *step["args"], **step["kwargs"]).arguments.get(role)
            if type(key) is not _VALUES[key_sort]:
                continue
            if value is None:
                misses.append((step, key))
            if type(value) is _VALUES[value_sort] and index >= 2 and receiver_history._eligible(_givens(history, index)):
                hits.append((_givens(history, index), step, key))
    if not (misses and hits):
        return None
    return role, key_sort, value_sort, hits[0], misses


def _producer(prefix, key, key_sort, value_sort, signatures, clauses, *, allow_cited_group=False):
    """Propose the latest typed producer with one uniquely cited key/value binding."""
    for step in reversed(prefix):
        if step["expect"] != {"return": None}:
            continue
        method = step["method"]
        declaration = receiver_public_candidates.declaration if allow_cited_group else receiver_keyed._signature
        params, returns = declaration(signatures, method)
        if returns != "None":
            continue
        signature = state_contract._signature(method, signatures[method])
        values = signature.bind(None, *step["args"], **step["kwargs"]).arguments
        keys = [name for name in params if params[name] == key_sort and _typed(values.get(name)) == _typed(key)]
        payloads = [name for name in params if params[name] == value_sort and type(values.get(name)) is _VALUES[value_sort]]
        if len(keys) != 1 or len(payloads) != 1 or keys == payloads:
            continue
        sources = [row for row in clauses if row["method"] == method and all(
            re.search(rf"\b{re.escape(name)}\b", row["text"], re.IGNORECASE) for name in (*keys, *payloads)
        )]
        if len(sources) == 1:
            return {"call": step, "formal": payloads[0], "value": values[payloads[0]], "source": sources[0]}
        if allow_cited_group and sources:
            explicit = [row for row in sources if receiver_source.references(row["text"], signatures).get(method)]
            if len(explicit) == 1:
                return {"call": step, "formal": payloads[0], "value": values[payloads[0]],
                        "source": explicit[0], "corroborating_sources": [row for row in sources if row != explicit[0]]}
        return None
    return None


def _order_anchors(readers, histories, misses, sorts, signatures, clauses):
    """Find observed membership on different exact prefixes with one common key."""
    result = {}
    for name, reader in readers.items():
        witnessed = []
        for history in histories:
            for point, step in enumerate(history["steps"]):
                order = step.get("expect", {}).get("return")
                if (type(order) is list and receiver_history._call(step) == reader
                        and all(type(key) is _VALUES[sorts[0]] for key in order)
                        and receiver_history._eligible(_givens(history, point))):
                    witnessed.append((_givens(history, point), step, order))
        for missing, key in misses:
            for hit, hit_read, present in witnessed:
                if key not in present or len(present) < 2:
                    continue
                producer = _producer(hit["steps"], key, *sorts, signatures, clauses)
                if producer is None:
                    continue
                for miss, miss_read, absent in witnessed:
                    if key in absent or _typed(hit["construct"]) != _typed(miss["construct"]):
                        continue
                    ordinal = f"anchor{len(result) + 1}"
                    result[ordinal] = {"reader": name, "key": key, "action": missing,
                                       "positive": hit, "negative": miss,
                                       "hit_read": hit_read, "miss_read": miss_read,
                                       "producer": producer}
                    if len(result) == 8:
                        return result
    return result


def _ordered_questions(prose, signatures, semantics):
    coverage = receiver_coverage.prepare(prose, signatures, semantics)
    histories = semantics["histories"]
    for gap in coverage["limits"]:
        if gap["code"] != "receiver_coverage:unsupported_guard":
            continue
        method = gap["method"]
        candidate = _membership_action(signatures, histories, method)
        if candidate is None:
            continue
        role, key_sort, value_sort, (given, step, key), misses = candidate
        readers = _order_reader(signatures, histories, key_sort, method)
        if not readers:
            continue
        # The same action and same key are asked under two independently
        # reviewable prefixes. A null return does not prove membership.
        catalog = receiver_norms.catalog(prose, signatures, whole_clauses=True, include_context=True)
        if not catalog:
            continue
        clauses = list(_clauses(prose, catalog))
        anchors = _order_anchors(readers, histories, misses, (key_sort, value_sort), signatures, clauses)
        ordered = {}
        for call in given["steps"]:
            values = [value for value in (*call["args"], *call["kwargs"].values()) if type(value) is _VALUES[key_sort]]
            if len(values) == 1:
                ordered[_typed(values[0])] = values[0]
        if not anchors and (_typed(key) not in ordered or not 2 <= len(ordered) <= 8):
            continue
        setup = list(ordered.values())
        yield {"kind": "ordered_membership", "given": given, "action": step,
               "key": key, "formal": role, "key_sort": key_sort, "readers": readers,
               "order_hypotheses": {"setup_order": setup, "reverse_setup_order": setup[::-1]},
               "anchors": anchors, "gap": gap, "clauses": clauses}


def make(prose, signatures, semantics, catalog, *, version=FORMAT):
    if semantics["code"] != "state_contract:ready":
        return None
    ordered = list(_ordered_questions(prose, signatures, semantics))
    if version != FORMAT and catalog is not None:
        ordered.extend(receiver_public_candidates.questions(
            prose, signatures, semantics, catalog, list(_clauses(prose, catalog)), _givens, _producer,
            covered={question["action"]["method"] for question in ordered},
        ))
    questions = [*_reference_questions(prose, signatures, semantics, catalog), *ordered, *_integer_questions(
        prose, signatures, catalog, native=version != FORMAT and bool(semantics.get("native_test_basis")),
    )]
    if version == CURRENT:
        questions.extend({
            "kind": "literal_branch", "method": method, "formal": role, "argument": argument,
            "outcome": outcome, "source": {**source, "kind": "exact_literal_branch", "scope": method},
        } for method, role, argument, outcome, source in receiver_coverage.signed_branches(prose, signatures))
    return [{"format": version, **question} for question in questions] or None


def _integer_questions(prose, signatures, catalog, *, native=False):
    if catalog is None:
        return
    clauses = list(_clauses(prose, catalog))
    for row in catalog["clauses"]:
        method = row["method"]
        if method is None or method.startswith("_"):
            continue
        original = _INTEGER_GUARD.match(row["text"])
        domain_guard = _NATIVE_INTEGER_DOMAIN_GUARD.match(row["text"]) if native else None
        guard = original or domain_guard or (_NATIVE_POSITIVE_GUARD.match(row["text"]) if native else None)
        if guard is None:
            continue
        boundary = original["boundary"].replace("-", "").lower() if original else "positive"
        if receiver_keyed._signature(signatures, method)[0].get(guard["role"]) != "int":
            continue
        fragments = [clause for clause in clauses if clause["line"] == row["line"]]
        start = fragments[0]["span"][0]
        stop = start + guard.end()
        source = {"kind": "exact_argument_guard", "scope": method, "line": row["line"],
                  "span": [start, stop], "text": prose[start:stop]}
        yield {"kind": "argument_guard", "source": source, "formal": guard["role"],
               "exception": guard["exception"], "boundary": boundary,
               **({"integer_domain_only": True} if domain_guard else {}),
               "clauses": [clause for clause in clauses if not start <= clause["span"][0] < stop]}


def _integer_plan(prose, signatures, semantics, question):
    authority = {"standing": "exact_scoped_source", "source_sha256": state_contract._digest(prose),
                 "format": FORMAT}
    law = {"source": question["source"], "args": [question["exception"], question["formal"],
                                                  True, question["boundary"], False]}
    if question.get("integer_domain_only"):
        law["integer_domain_only"] = True
    method = question["source"]["scope"]
    signature = state_contract._signature(method, signatures[method])
    limit = int(question["boundary"] == "positive")
    for history in semantics["histories"]:
        for step in history["steps"]:
            if step["method"] != method or "expect" not in step:
                continue
            bound = signature.bind(None, *step["args"], **step["kwargs"])
            if question["formal"] not in bound.arguments:
                continue
            value = bound.arguments[question["formal"]]
            if question.get("integer_domain_only") and type(value) not in {int, bool}:
                continue
            if ((type(value) is not int or value < limit)
                    and step["expect"] != {"raises": question["exception"]}):
                raise _Conflict(
                    f"The signed validation clause conflicts with the given call at {step['source']}.",
                    worked_call=step,
                )
    plan = receiver_roles._guard_plan(prose, signatures, {"integer_guard": law}, authority, semantics)
    if plan is not None:
        plan["relation"].update(public_experiment=True, format=FORMAT, kind="argument_guard",
                                open_clauses=question["clauses"])
    if plan and receiver_keyed.attach(plan, semantics, signatures)["code"] == "receiver_keyed:attached":
        return plan
    return None


def _literal_branch_plan(prose, signatures, semantics, question):
    method, role = question["method"], question["formal"]
    signature = state_contract._signature(method, signatures[method])
    source = question["source"]
    authority = {"standing": "exact_scoped_source", "source_sha256": state_contract._digest(prose), "format": CURRENT}
    trials = []
    for history in semantics["histories"]:
        for index, step in enumerate(history["steps"]):
            if step["method"] != method or "expect" not in step:
                continue
            given = _givens(history, index)
            if not receiver_history._eligible(given):
                continue
            bound = signature.bind(None, *step["args"], **step["kwargs"])
            if role not in bound.arguments:
                continue
            exact = _typed(bound.arguments[role]) == _typed(question["argument"])
            if exact and not same_outcome(step["expect"], question["outcome"]):
                raise _Conflict(f"The literal branch conflicts with the given call at {step['source']}.", worked_call=step)
            bound.arguments[role] = question["argument"]
            call = step if exact else {"method": method, "args": list(bound.args[1:]), "kwargs": bound.kwargs}
            trial = _trace(given, [({**call, "expect": question["outcome"]}, "literal_branch", [method])])
            trials.append((not exact, index, trial))
    if not trials:
        return None
    _, _, trace = min(trials, key=lambda item: item[:2])
    return {"code": "receiver_keyed:ready", "authority": authority,
            "basis": semantic_contract._digest([authority, question, trace]),
            "relation": {"public_experiment": True, "format": CURRENT, "kind": "literal_branch", "open_clauses": []},
            "laws": {"literal_branch": {"source": source}}, "traces": {"literal_branch": trace},
            "selected": ["literal_branch"], "comparisons": {"literal_branch": []}}


def _source(question, identity, allowed):
    row = next(row for row in question["clauses"] if row["id"] == identity)
    if row["method"] is not None and row["method"] not in allowed:
        raise ValueError("The citation is outside the public role's scope.")
    return row


def _expected(call, value):
    return {**call, "expect": {"return": value}}


def _trace(given, points):
    return {
        "construct": given["construct"], "construct_source": given["construct_source"],
        "steps": [*given["steps"], *({key: value for key, value in step.items() if key != "source"}
                                    if law is not None else step for step, law, _ in points)],
        "obligations": [None] * len(given["steps"]) + [
            {"operation": "public_relation", "law": law, "cone": cone} if law is not None else None
            for _, law, cone in points
        ],
    }


def _given_claims(signatures, question, answer, laws, traces):
    given = question["given"]
    steps = given["steps"]
    readers = question["readers"]
    authored, open_context = {}, {}
    for index, item in enumerate(answer.get("support", ()), 1):
        name = f"setup{index}"
        kind = item["kind"]
        if kind == "context":
            source = _source(question, item["clause"], set())
            open_context[source["id"]] = source
            continue
        if kind == "distinct":
            reads = [readers[slot] for slot in item["slots"]]
            if (len(reads) != 2 or _typed(reads[0]["value"]) == _typed(reads[1]["value"])):
                raise ValueError("Separate observables need two distinguishable worked values.")
            methods = {read["call"]["method"] for read in reads}
            laws[name] = _source(question, item["clause"], methods)
            site = {read["prior"] for read in reads}
            traces[name] = _trace({**given, "steps": []}, [
                (step, name, [step["method"]]) if point in site else (step, None, [])
                for point, step in enumerate(steps[:max(site) + 1])
            ])
            authored[name] = item
            continue
        if kind == "initial":
            reader = readers[item["slot"]]
            prior = steps[item["point"]]
            value = prior["expect"]["return"]
            if (receiver_history._identity(prior) != receiver_history._identity(reader["call"])
                    or type(value) is not type(reader["value"])):
                raise ValueError("An initial read must select a same-sort value from its exact public call.")
            call = _expected(reader["call"], value)
            method = call["method"]
            points = [(call, name, [method])]
            selected = {**given, "steps": []}
        else:
            point = item["point"]
            call = steps[point]
            method = call["method"]
            if kind == "argument":
                if point < 1 or "return" not in call["expect"]:
                    raise ValueError("An argument attribution needs a producer followed by the read.")
                prior = steps[point - 1]
                method = prior["method"]
                declaration = state_contract._signature(method, signatures[method])
                actual = declaration.bind(None, *prior["args"], **prior["kwargs"]).arguments[item["formal"]]
                original = next((step["expect"]["return"] for step in reversed(steps[:point - 1])
                                 if receiver_history._identity(step) == receiver_history._identity(call)
                                 and "return" in step["expect"]), actual)
                if (_typed(actual) != _typed(call["expect"]["return"]) or type(original) is not type(actual)
                        or _typed(original) == _typed(actual)):
                    raise ValueError("The argument and the previous value do not separate on this given read.")
            points = [(call, name, [method])]
            selected = {**given, "steps": steps[:point]}
        allowed = {method, "__init__"} if kind == "initial" else {method}
        laws[name] = _source(question, item["clause"], allowed)
        traces[name] = _trace(selected, points)
        authored[name] = item
    return authored, open_context


def _reference(question, answer):
    action = question["action"]
    readers = question["readers"]
    if answer["effect"] == "open":
        source = readers[answer["result_from"]]["value"]
        result = _source(question, answer["result_clause"], {action["method"]})
        return {"return_prior": result}, {"return_only": _trace(question["given"], [
            (_expected(action, source), "return_prior", [action["method"]]),
        ])}, {}
    selected, target = answer["result_from"], answer["target"]
    if selected == target:
        raise ValueError("The action must name a distinct target read.")
    given = question["given"]
    source, before = readers[selected]["value"], readers[target]["value"]
    if answer["effect"] == "copy" and type(source) is not type(before):
        raise ValueError("The source and target must have the same exact copy sort.")
    observer = _source(question, answer["target_observer_clause"], {readers[target]["call"]["method"]})
    result = _source(question, answer["result_clause"], {action["method"]})
    effect = _source(question, answer["effect_clause"], {action["method"]})
    after = source if answer["effect"] == "copy" else before
    laws = {"return_prior": result, "target_effect": effect, "target_control": observer}
    act = [(_expected(action, source), "return_prior", [action["method"]])]
    controls = []
    used = {target}
    for node in answer["preserved"]:
        slot = node["slot"]
        if slot in used or node["action_clause"] == node["observer_clause"]:
            raise ValueError("Preservation requires a distinct slot and an action premise separate from its observer.")
        used.add(slot)
        reading = readers[slot]
        law, control = "preserve_" + slot, "control_" + slot
        laws[law] = _source(question, node["action_clause"], {action["method"]})
        laws[control] = _source(question, node["observer_clause"], {reading["call"]["method"]})
        check = _expected(reading["call"], reading["value"])
        act.append((check, law, [action["method"]]))
        controls.append((check, control, [reading["call"]["method"]]))
    target_call = readers[target]["call"]
    traces = {
        "effect": _trace(given, [*act, (_expected(target_call, after), "target_effect", [action["method"]])]),
        "control": _trace(given, [*controls, (_expected(target_call, before), "target_control", [target_call["method"]])]),
    }
    rival = ({"effect": _expected(target_call, before if answer["effect"] == "copy" else source)}
             if type(source) is type(before) and _typed(source) != _typed(before) else {})
    return laws, traces, rival


def _ordered(question, answer):
    anchor = question["anchors"][answer["anchor"]] if "anchor" in answer else None
    action = anchor["action"] if anchor else question["action"]
    reader = question["readers"][answer["reader"]]
    key = anchor["key"] if anchor else question["key"]
    typed_key = _typed(key)
    if anchor and anchor["reader"] != answer["reader"]:
        raise ValueError("The public membership anchor belongs to a different reader.")
    hit, miss = ((anchor["hit_read"]["expect"]["return"], anchor["miss_read"]["expect"]["return"])
                 if anchor else (answer["before_hit"], answer["before_miss"]))
    hit_keys, miss_keys = list(map(_typed, hit)), list(map(_typed, miss))
    if (len(set(hit_keys)) != len(hit) or len(set(miss_keys)) != len(miss)
            or typed_key not in hit_keys or typed_key in miss_keys):
        raise ValueError("The plan lacks an observed present and absent member.")
    scope = {action["method"]}
    guard = _source(question, answer["guard_clause"], scope)
    hit_result = _source(question, answer["hit_clause"], scope)
    miss_result = _source(question, answer["miss_clause"], scope)
    if "gap" in question and guard["line"] != question["gap"]["source"]["line"]:
        raise ValueError("The membership citation must address the exact coverage gap.")
    observer = _source(question, answer["observer_clause"], {reader["method"]})
    call = receiver_history._call(action)
    prospective = question.get("prospective_branch", False)
    if prospective:
        hit_expect, miss_expect = anchor["positive_outcome"], anchor["negative_outcome"]
        if answer.get("hit_result_open"):
            hit_expect = None
        if miss_expect is None and answer.get("miss_returns_none"):
            miss_expect = {"return": None}
    else:
        hit_expect = {"return": anchor["producer"]["value"] if anchor else action["expect"]["return"]}
        miss_expect = {"return": None}
    hit_site = ({**call, "expect": hit_expect}, "hit_result", [action["method"]]) if hit_expect is not None else (
        {**call, "source": hit_result}, None, [],
    )
    miss_site = ({**call, "expect": miss_expect}, "miss_result", [action["method"]]) if miss_expect is not None else (
        {**call, "source": miss_result}, None, [],
    )
    other = [item for item in hit if _typed(item) != typed_key]
    operations = {"move_first": [key, *other], "move_last": [*other, key], "preserve": hit}
    effect = answer["effect"]["operation"]
    after = operations.get(effect)
    if after == hit and effect != "preserve":
        raise ValueError("The supplied hit does not separate this positioning effect from preservation.")
    effect_points = [] if after is None else [(_expected(reader, after), "hit_effect", [action["method"]])]
    relative = answer.get("relative_clause")
    if relative and (after is None or len(other) < 2):
        raise ValueError("Relative order needs two distinct controls besides the acted-on member.")
    augmentation = anchor.get("augmentation") if anchor else None
    setup = []
    if augmentation:
        producer_call = augmentation["call"]
        setup = [(producer_call, "expanded_setup", [producer_call["method"]])]
    given = anchor["positive"] if anchor else question["given"]
    absent = anchor["negative"] if anchor else {**given, "steps": []}
    traces = {
        "present": _trace(given, [
            *setup,
            (_expected(reader, hit), "membership", [reader["method"]]),
            hit_site,
            *effect_points,
        ]),
        "absent": _trace(absent, [
            (_expected(reader, miss), "membership", [reader["method"]]),
            *([miss_site] if not prospective or answer.get("miss_call_authorized") else []),
            *([(_expected(reader, miss), "miss_effect", [action["method"]])] if answer.get("miss_effect_clause") else []),
        ]),
        "control": _trace(given, [
            *setup,
            (_expected(reader, hit), "read_control", [reader["method"]]),
            (_expected(reader, hit), "read_control", [reader["method"]]),
        ]),
    }
    laws = {"membership": guard}
    if hit_expect is not None:
        laws["hit_result"] = hit_result
    if miss_expect is not None and (not prospective or answer.get("miss_call_authorized")):
        laws["miss_result"] = miss_result
    laws["read_control"] = observer
    if answer.get("miss_effect_clause"):
        laws["miss_effect"] = _source(question, answer["miss_effect_clause"], scope)
    if augmentation:
        source = _source(question, augmentation["source"]["id"], {augmentation["call"]["method"]})
        laws["expanded_setup"] = {**source, "worked_projection": augmentation["worked_projection"],
                                  "inserted_role": augmentation["key"]}
    if hit_expect is not None and anchor and anchor.get("producer"):
        producer = anchor["producer"]
        laws["hit_result"] = {**hit_result, "producer_premise": producer["source"],
                              "stored_value_from": receiver_history._call(producer["call"]),
                              "producing_formal": producer["formal"], "produced_value": producer["value"]}
        if producer.get("corroborating_sources"):
            laws["hit_result"]["producer_limits"] = producer["corroborating_sources"]
    if after is not None:
        laws["hit_effect"] = _source(question, answer["effect"]["clause"], scope)
        without_read = ((action, None, []) if question.get("format") == FORMAT and "anchors" not in question
                        else hit_site)
        traces["no_inserted_read"] = _trace(given, [*setup, without_read, *effect_points])
    if relative:
        laws["relative_order"] = _source(question, relative, scope)
        traces["relative_controls"] = _trace(given, [
            *setup,
            (_expected(reader, hit), "membership", [reader["method"]]),
            hit_site,
            (_expected(reader, after), "relative_order", [action["method"]]),
        ])
        swapped = iter([other[1], other[0], *other[2:]])
        operations["swap_other_members"] = [item if _typed(item) == typed_key else next(swapped) for item in after]
    if (answer.get("lookup_clause") and "hit_result" in laws and "miss_result" in laws
            and set(hit_expect) == {"return"} and hit_expect["return"] is not None and miss_expect == {"return": None}):
        source = _source(question, answer["lookup_clause"], scope)
        citations = [laws[law]["text"] for law in ("hit_result", "miss_result")]
        for name, expected, before, initial, extra in (
            ("lookup_present", hit_expect, hit, given, setup),
            ("lookup_absent", miss_expect, miss, absent, []),
        ):
            laws[name] = {**source, "subsumed_by": citations}
            traces[name] = _trace(initial, [
                *extra,
                (_expected(reader, before), "membership", [reader["method"]]),
                ({**call, "expect": expected}, name, [action["method"]]),
            ])
    alternatives = {name: _expected(reader, order) for name, order in operations.items()
                    if after is not None and order != after}
    return laws, traces, alternatives


def _pending_channels(question, answer, laws):
    """Keep an untested consequence distinct from a checked compound fragment."""
    if not question.get("prospective_branch"):
        return []
    pending = []
    for reference, law, matcher in (
        ("hit_clause", "hit_result", r"\breturns?\s+.+?(?=\s+and\s+|[.;]|$)"),
        ("miss_clause", "miss_result", r"\breturns?\s+.+?(?=\s+and\s+|[.;]|$)"),
    ):
        if law in laws or law == "miss_result" and not answer.get("miss_call_authorized"):
            continue
        source = next(row for row in question["clauses"] if row["id"] == answer[reference])
        match = re.search(matcher, source["text"], re.IGNORECASE)
        if match and any(row["id"] == source["id"] for row in laws.values()):
            offset = source["span"][0]
            pending.append({**source, "id": f"{source['id']}:{law}", "text": match[0],
                            "span": [offset + match.start(), offset + match.end()]})
    return pending


def _plan(prose, signatures, semantics, question, answer, authority):
    if answer["decision"] == "open":
        return None
    if question["kind"] == "prior_read_effect":
        laws, traces, alternatives = _reference(question, answer)
    else:
        laws, traces, alternatives = _ordered(question, answer)
    support, context = _given_claims(signatures, question, answer, laws, traces)
    current = question.get("format") in RANKED_FORMATS
    used = {source["id"] for source in laws.values()}
    if not current:
        used.update(context)
    gap = question.get("gap")
    same_line = [row for row in question["clauses"] if gap and row["line"] == gap["source"]["line"]]
    sources = [row for row in question["clauses"] if row["id"] in question.get("source_sites", ())] if question.get(
        "prospective_branch",
    ) else question["clauses"]
    open_clauses = [row for row in (same_line if gap else sources) if row["id"] not in used
                    and not (current and receiver_public_reading.context_phrase(row["text"]))]
    open_clauses.extend(_pending_channels(question, answer, laws))
    replaced_gap = gap and not open_clauses and answer["effect"]["operation"] != "open"
    exact_laws = {name: {"source": {**source, "kind": "reviewed_public_clause", "authority": authority}}
                  for name, source in laws.items()}
    plan = {
        "code": "receiver_keyed:ready", "basis": semantic_contract._digest([prose, signatures, question, answer, authority]),
        "authority": authority,
        "relation": {"public_experiment": True, "format": FORMAT, "kind": question["kind"], "binding": answer,
                     "open_clauses": open_clauses, "alternatives": alternatives, "setup": support, "context": context,
                     **({"coverage_gap": gap} if replaced_gap else {})},
        "laws": exact_laws, "selected": list(traces), "traces": traces,
        "comparisons": {name: list(alternatives) if name in {"effect", "present"} else [] for name in traces},
    }
    attached = receiver_keyed.attach(plan, semantics, signatures)
    return plan if attached["code"] == "receiver_keyed:attached" else None


def _review(prose, signatures, question, plan):
    if question["format"] == CURRENT:
        return receiver_public_reading.review_sheet(signatures, question, plan)

    def call(step):
        return {key: value for key, value in step.items() if key in {"method", "args", "kwargs", "expect"}}

    authored = {row["id"]: row for row in question["clauses"]}
    choice = plan["relation"]["binding"]
    claims = []
    if question["kind"] == "prior_read_effect":
        result = question["readers"][choice["result_from"]]
        claims.append({"the call": call(question["action"]), "returns the value from": call(result["call"]),
                       "quoted premise": authored[choice["result_clause"]]["text"]})
        if choice["effect"] != "open":
            target = question["readers"][choice["target"]]
            after = result["value"] if choice["effect"] == "copy" else target["value"]
            claims.append({"the same call makes this later read": call(target["call"]),
                           "return": after, "previous value": target["value"],
                           "quoted effect premise": authored[choice["effect_clause"]]["text"],
                           "quoted observer premise": authored[choice["target_observer_clause"]]["text"]})
        for entry in choice.get("preserved", ()):
            target = question["readers"][entry["slot"]]
            claims.append({"the same call preserves the value from": call(target["call"]),
                           "quoted action premise": authored[entry["action_clause"]]["text"],
                           "quoted observer premise": authored[entry["observer_clause"]]["text"]})
    else:
        for name, law in plan["laws"].items():
            source = law["source"]
            claim = {"quoted premise": source["text"]}
            if question.get("prospective_branch"):
                claim["public claim"] = {
                    "membership": "The ordered read shows whether this exact argument is a member.",
                    "hit_result": "The call returns this value for the present argument.",
                    "miss_result": "The call returns this value for the absent argument.",
                    "read_control": "Two consecutive reads preserve this public order.",
                    "hit_effect": "The call changes the position of this exact member as shown.",
                    "miss_effect": "The call for an absent member leaves the public order unchanged.",
                    "expanded_setup": "The independently worked producer can add this fresh member after the "
                                      "given setup, at the projected position shown.",
                    "relative_order": "The acted-on member can move while the other distinct members keep their order.",
                    "lookup_present": "The introduction names the same present-key return, with the same scope.",
                    "lookup_absent": "The introduction leaves the missing-key case to the same return policy.",
                }[name]
            if "subsumed_by" in source:
                claim["the two stated return cases"] = source["subsumed_by"]
            if "worked_projection" in source:
                claim.update({"worked insertion projection": call(source["worked_projection"]),
                              "fresh inserted member": source["inserted_role"]})
            if "producer_premise" in source:
                claim.update({"the stored value": source["produced_value"],
                              "comes from the argument to": call(source["stored_value_from"]),
                              "quoted producer premise": source["producer_premise"]["text"]})
                if "producer_limits" in source:
                    claim["other clauses about that producing call"] = [row["text"] for row in source["producer_limits"]]
            claims.append(claim)

    return {
        "instructions": (
            "Check the proposed public relation against the customer's own words, before any code exists. Confirm "
            "exactly the relation and legal finite histories if supported. Original worked outcomes and explicit "
            "literal facts are fixed premises. Review the proposed use of those facts, without changing them or "
            "requiring Python. Counterfactuals are comparisons only. Dissent on a concrete conflict and abstain only "
            "if the original words leave a proposed relation open."
        ),
        "customer_request": prose, "declarations": list(signatures.values()), "proposed_reading": claims,
        "histories": [{"constructor": trace["construct"], "calls": [call(step) for step in trace["steps"]]}
                      for trace in plan["traces"].values()],
        "counterfactuals": [call(step) for step in plan["relation"]["alternatives"].values()],
        "additional_setup_premises": [authored[item["clause"]]["text"] for item in plan["relation"]["setup"].values()],
        "background_phrases": [row["text"] for row in plan["relation"]["context"].values()],
    }


def _authority(prose, proposals, confirmer, sheet):
    authors = [call["identity"] for call in proposals]
    identity = confirmer["identity"]
    if (confirmer["value"]["decision"] != "confirm" or not contract._identity_ok(identity)
            or not all(premises.independence(author, identity) == "known" for author in authors)):
        return None
    return {"standing": "independent_model_confirmation", "authors": authors, "confirmer": identity,
            "proposal": "scoped_public_relations", "source_sha256": state_contract._digest(prose),
            "sheet_sha256": semantic_contract._digest(sheet), "reason": confirmer["value"]["reason"]}


def _archived_review(prose, signatures, question, plan):
    """Render the original /1 review sheet for attested historical replay."""
    relation = plan["relation"]
    return {
        "instructions": (
            "Check the customer's contract before any Python exists. Use only the original words. Confirm if "
            "the cited phrases require the listed behavior on these legal public calls. The given calls are setup. "
            "An alternative is shown for contrast and is not asserted. A missing implementation is not a reason to "
            "abstain. Dissent on a concrete source or history error, and abstain on a genuinely open premise."
        ),
        "customer_request": prose, "declarations": signatures, "kind": question["kind"], "binding": relation["binding"],
        "clauses": {law: entry["source"] for law, entry in plan["laws"].items()},
        "histories": {name: {key: trace[key] for key in ("construct", "steps")}
                      for name, trace in plan["traces"].items()},
        "counterfactuals": relation["alternatives"], "setup_attribution": relation["setup"],
        "non_normative": relation["context"], "unresolved": relation["open_clauses"],
    }


def _attests(call, operation, prompt, form):
    if not receiver_history._attests(call, operation, prompt, form):
        return False
    payload = call["request"]["payload"]
    wrapper = payload.get("response_format", {}).get("json_schema", {})
    schema = payload.get("format") or wrapper.get("schema")
    return schema == state_proposal._object({"answer": form})


def _trials(prose, signatures, semantics, question, offers):
    """Compile the chosen relation on each eligible witness, then rank trials."""
    options, refusals = [], []
    for offer in offers:
        try:
            plan = _plan(prose, signatures, semantics, question, offer, "proposed")
        except ValueError as error:
            refusals.append({"binding": offer, "code": "ineligible_relation", "detail": str(error)})
            continue
        if plan is not None:
            options.append((offer, plan))
        else:
            refusals.append({"binding": offer, "code": "ineligible_history"})

    def support(option):
        anchor = question.get("anchors", {}).get(option[0].get("anchor"), {})
        exact_hit = anchor.get("positive_outcome") is not None and anchor.get("producer") is None
        return anchor.get("augmentation") is not None, not exact_hit

    candidates, trials = {}, {}
    for index, (offer, plan) in enumerate(sorted(options, key=support), 1):
        effects = plan["relation"]["alternatives"]
        point = "present" if question["kind"] == "ordered_membership" else "effect"
        trace = plan["traces"].get(point)
        name = f"trial{index}"
        candidates[name] = offer, plan
        trials[name] = {"target": trace["steps"][-1].get("expect") if trace else None,
                        "rivals": {variant: step["expect"] for variant, step in effects.items()},
                        "prefix_sha256": semantic_contract._digest([
                            trace["construct"], [state_contract.step_identity(step) for step in trace["steps"]],
                        ]) if trace else None}
    selection = semantic_questions.finite_trial_order(trials)
    selection["trials"] = trials
    selection["refusals"] = refusals
    return ((name, *candidates[name]) for name in selection["ordered"]), selection


def _scheduled_trials(prose, signatures, semantics, question, ask, sections):
    current = question["format"] in RANKED_FORMATS
    offers = receiver_public_reading.offers(prose, question, ask, staged=current)
    if not current:
        for offer in offers:
            yield {}, offer, _plan(prose, signatures, semantics, question, offer, "proposed")
        return
    for batch in (takewhile(lambda offer: offer is not None, offers), offers):
        candidates, catalog = _trials(prose, signatures, semantics, question, batch)
        if catalog["trials"] or catalog["refusals"]:
            sections.append(catalog)
            for name, offer, plan in candidates:
                yield {"section": len(sections), "trial": name}, offer, plan


def _scheduled(prose, signatures, semantics, question, invoke):
    """Try distinct finite experiments after abstention, retaining each disposition."""
    attempts, proposals, seen, reviewed = [], [], set(), set()

    def ask(prompt, form):
        response = invoke(CHOICE, prompt, form)
        proposals.append(response)
        return response["value"]

    sections = []
    selection = {"selection": sections} if question["format"] in RANKED_FORMATS else {}
    for trial, offer, proposed in _scheduled_trials(prose, signatures, semantics, question, ask, sections):
        if proposed is None:
            continue
        basis = semantic_contract._digest({
            "scope": sorted(row["source"]["span"] for row in proposed["laws"].values()),
            "histories": [[trace["construct"], [receiver_history._plain(step) for step in trace["steps"]]]
                          for trace in proposed["traces"].values()],
        })
        if basis in seen:
            continue
        seen.add(basis)
        sheet = _review(prose, signatures, question, proposed)
        expected = None
        form = state_proposal._REVIEW
        if question["format"] == CURRENT:
            sheet, expected, form = receiver_public_reading.review_bindings(question, proposed, sheet)
            source_question = semantic_contract._digest(sheet)
            if source_question in reviewed:
                continue
            reviewed.add(source_question)
        confirmer = invoke(REVIEW, sheet, form)
        decision = confirmer["value"]["decision"]
        attempt = {"public_basis_sha256": basis, "review": confirmer["value"], **trial}
        attempts.append(attempt)
        if expected is not None and decision == "confirm" and confirmer["value"].get("bindings") != expected:
            attempt["code"] = "receiver_public_relation:review_scope_mismatch"
            continue
        authority = _authority(prose, proposals, confirmer, sheet)
        if authority:
            admitted = _plan(prose, signatures, semantics, question, offer, authority)
            return {"code": "receiver_public_relation:ready", "plan": admitted, "attempts": attempts, **selection}
        if decision != "abstain":
            break
    return {"code": "receiver_public_relation:review_open" if attempts else "receiver_public_relation:open",
            "attempts": attempts, **selection}


def _seat_one(prose, signatures, semantics, question, model_key, chat):
    calls = []
    receipt = {"format": question.get("format", FORMAT), "question": question, "calls": calls}
    try:
        exact = {"argument_guard": _integer_plan, "literal_branch": _literal_branch_plan}
        if question["kind"] in exact:
            plan = exact[question["kind"]](prose, signatures, semantics, question)
            return ({**receipt, "code": "receiver_public_relation:ready", "plan": plan} if plan else
                    {**receipt, "code": "receiver_public_relation:open"})
        if receipt["format"] in {SCHEDULED, *RANKED_FORMATS}:
            def invoke(operation, prompt, form):
                return receiver_semantic_authoring._call(calls, model_key, operation, prompt, form, chat)

            return {**receipt, **_scheduled(prose, signatures, semantics, question, invoke)}

        def ask(prompt, form):
            return receiver_semantic_authoring._call(calls, model_key, CHOICE, prompt, form, chat)["value"]

        offer = receiver_public_reading.binding(prose, question, ask)
        proposed = _plan(prose, signatures, semantics, question, offer, "proposed") if offer else None
        if proposed is None:
            return {**receipt, "code": "receiver_public_relation:open"}
        sheet = _review(prose, signatures, question, proposed)
        confirmer = receiver_semantic_authoring._call(calls, model_key, REVIEW, sheet, state_proposal._REVIEW, chat)
        authority = _authority(prose, calls[:-1], confirmer, sheet)
        if authority is None:
            return {**receipt, "code": "receiver_public_relation:review_open", "detail": confirmer["value"]}
        plan = _plan(prose, signatures, semantics, question, offer, authority)
        return {**receipt, "code": "receiver_public_relation:ready", "plan": plan}
    except _Conflict as error:
        exact = {"worked_call": error.worked_call} if receipt["format"] in RANKED_FORMATS else {}
        return {**receipt, "code": "receiver_public_relation:conflict", "detail": str(error), **exact}
    except (KeyError, TypeError, ValueError, StopIteration, state_proposal._CallFailed) as error:
        return {**receipt, "code": "receiver_public_relation:unavailable", "detail": str(error)}


def _reconstruct_scheduled(prose, signatures, semantics, question, receipt):
    recorded = iter(receipt["calls"])

    def invoke(operation, prompt, form):
        call = next(recorded)
        if not _attests(call, operation, prompt, form):
            raise ValueError("Unattested public relation call.")
        return call

    rebuilt = _scheduled(prose, signatures, semantics, question, invoke)
    fields = {key: receipt[key] for key in ("code", "plan", "attempts", "selection") if key in receipt}
    return next(recorded, None) is None and _typed(rebuilt) == _typed(fields)


def _reconstruct_one(prose, signatures, semantics, question, receipt):
    """Recompute the exact questions, answers, review and derived histories."""
    try:
        if (receipt["format"] != question.get("format", FORMAT) or receipt["code"] != "receiver_public_relation:ready"
                or _typed(question) != _typed(receipt["question"])):
            return None
        if question["kind"] in {"argument_guard", "literal_branch"}:
            rebuilt = _seat_one(prose, signatures, semantics, question, None, None)
            return receipt["plan"] if _typed(rebuilt) == _typed(receipt) else None
        if receipt["format"] in {SCHEDULED, *RANKED_FORMATS}:
            return receipt["plan"] if _reconstruct_scheduled(prose, signatures, semantics, question, receipt) else None
        *proposals, confirmer = receipt["calls"]
        recorded = iter(proposals)

        def ask(prompt, form):
            call = next(recorded)
            if not _attests(call, CHOICE, prompt, form):
                raise ValueError("Unattested public distinction.")
            return call["value"]

        offer = receiver_public_reading.binding(prose, question, ask)
        if offer is None or next(recorded, None) is not None:
            return None
        proposed = _plan(prose, signatures, semantics, question, offer, "proposed")
        sheet = _review(prose, signatures, question, proposed)
        if not _attests(confirmer, REVIEW, sheet, state_proposal._REVIEW):
            if "support" in offer:
                offer = {**offer, "support": [
                    {"kind": "context", "clause": item["clause"]} if item["kind"] == "distinct" else item
                    for item in offer["support"]
                ]}
            proposed = _plan(prose, signatures, semantics, question, offer, "proposed")
            sheet = _archived_review(prose, signatures, question, proposed)
            if not _attests(confirmer, REVIEW, sheet, state_proposal._REVIEW):
                return None
        authority = _authority(prose, proposals, confirmer, sheet)
        plan = _plan(prose, signatures, semantics, question, offer, authority) if authority else None
        return plan if plan and _typed(plan) == _typed(receipt["plan"]) else None
    except (IndexError, KeyError, TypeError, ValueError, StopIteration):
        return None


def _merge(records):
    laws, traces, comparisons, operators = {}, {}, {}, {}
    exact_trials = {}
    for ordinal, reading in records:
        plan = reading["plan"]
        relation = plan["relation"]
        prefix = f"relation{ordinal}:"
        laws.update((prefix + name, source) for name, source in plan["laws"].items())
        for name in plan["selected"]:
            trace = plan["traces"][name]
            enrolled = {**trace, "obligations": [
                {**row, "law": prefix + row["law"]} if row is not None else None for row in trace["obligations"]
            ]}
            if (reading["format"] == CURRENT and plan["authority"].get("standing") == "exact_scoped_source"
                    and not plan["comparisons"][name]):
                identity = (semantic_questions.execution_keys(trace, len(trace["steps"]) - 1)[-1],
                            state_contract._json([step.get("expect") for step in trace["steps"]]),
                            state_contract._json([row and row["cone"] for row in enrolled["obligations"]]))
                held = exact_trials.setdefault(identity, enrolled)
                if held is not enrolled:
                    for primary, support in zip(held["obligations"], enrolled["obligations"], strict=True):
                        if support is not None:
                            primary.setdefault("supporting_laws", []).append(support["law"])
                    continue
            traces[prefix + name] = enrolled
            comparisons[prefix + name] = plan["comparisons"][name]
        operators[prefix[:-1]] = {"authority": plan["authority"], "basis": plan["basis"], **relation}
    return {"laws": laws, "traces": traces, "selected": list(traces), "comparisons": comparisons}, operators


def _exact_conflicts(readings):
    return [{"source": reading["question"]["source"], "detail": reading["detail"],
             "worked_call": reading["worked_call"]}
            for reading in readings if "worked_call" in reading]


def _signed_points(plan):
    points = {}
    for name in plan["selected"]:
        trace = plan["traces"][name]
        keys = semantic_questions.execution_keys(trace, len(trace["steps"]) - 1)[1:]
        for key, step, law in zip(keys, trace["steps"], trace["obligations"], strict=True):
            if law is not None and "expect" in step:
                points[key] = {"expect": step["expect"], "source": plan["laws"][law["law"]]["source"]}
    return points


def _declared_scope(question):
    if question["kind"] == "literal_branch":
        return question["method"], question["formal"], question["outcome"]
    if question["kind"] == "argument_guard":
        return question["source"]["scope"], question["formal"], {"raises": question["exception"]}
    return None


def _rejects(guard, argument):
    if guard.get("integer_domain_only") and type(argument) not in {int, bool}:
        return False
    return type(argument) is not int or argument < int(guard["boundary"] == "positive")


def _declared_overlap(left, right):
    a, b = _declared_scope(left), _declared_scope(right)
    if a is None or b is None or a[:2] != b[:2] or same_outcome(a[2], b[2]):
        return None
    literals = [question for question in (left, right) if question["kind"] == "literal_branch"]
    if len(literals) == 2:
        if _typed(left["argument"]) != _typed(right["argument"]):
            return None
        witness = left["argument"]
    elif len(literals) == 1:
        branch, = literals
        guard = right if branch is left else left
        witness = branch["argument"]
        if not _rejects(guard, witness):
            return None
    else:
        witness = -1
    return {"scope": a[0], "formal": a[1], "overlap": witness,
            "left": {"source": left["source"], "expect": a[2]},
            "right": {"source": right["source"], "expect": b[2]}}


def _competing_points(approved):
    excluded, conflicts = {}, []
    for left, right in combinations(approved, 2):
        a, b = (_signed_points(item[1]["plan"]) for item in (left, right))
        mismatch = next((key for key in a if key in b and not same_outcome(a[key]["expect"], b[key]["expect"])), None)
        if mismatch is None:
            continue
        exact_left, exact_right = (item[1]["plan"]["authority"].get("standing") == "exact_scoped_source"
                                   for item in (left, right))
        if exact_left and exact_right:
            conflicts.append({"prefix_sha256": mismatch, "left": a[mismatch], "right": b[mismatch]})
        for ordinal, reject in ((left[0], not exact_left or exact_right), (right[0], not exact_right or exact_left)):
            if reject:
                excluded[ordinal] = "receiver_public_relation:competing"
    return excluded, conflicts


def _joined_readings(readings, semantics, signatures):
    assessed = list(enumerate(readings, 1))
    approved = [(number, row) for number, row in assessed if "plan" in row]
    excluded, point_conflicts = _competing_points(approved)
    declared_conflicts = []
    for left, right in combinations(assessed, 2):
        conflict = _declared_overlap(left[1]["question"], right[1]["question"])
        if conflict is not None:
            declared_conflicts.append(conflict)
            excluded.update(dict.fromkeys((left[0], right[0]), "receiver_public_relation:competing"))
    accepted = []
    for number, row in approved:
        if number in excluded:
            continue
        possible = [*accepted, (number, row)]
        merged, _ = _merge(possible)
        merged["basis"] = semantic_contract._digest([item["plan"]["basis"] for _, item in possible])
        attached = receiver_keyed.attach(merged, semantics, signatures)
        if attached["code"] == "receiver_keyed:attached":
            accepted = possible
        else:
            excluded[number] = attached["code"]
    def source_pair(conflict):
        return frozenset(semantic_contract._digest(conflict[key]["source"]) for key in ("left", "right"))

    declared = {source_pair(conflict) for conflict in declared_conflicts}
    return accepted, excluded, [*declared_conflicts, *(row for row in point_conflicts if source_pair(row) not in declared)]


def _compose(readings, semantics, signatures):
    approved = [(ordinal, reading) for ordinal, reading in enumerate(readings, 1) if "plan" in reading]
    version = readings[0]["format"]
    if version == CURRENT:
        accepted, competing, conflicts = _joined_readings(readings, semantics, signatures)
    else:
        competing, conflicts = {}, []
        for left, right in combinations(approved, 2):
            pair, _ = _merge((left, right))
            pair["basis"] = semantic_contract._digest([left[1]["plan"]["basis"], right[1]["plan"]["basis"]])
            if receiver_keyed.attach(pair, semantics, signatures)["code"] != "receiver_keyed:attached":
                competing.update(dict.fromkeys((left[0], right[0]), "receiver_public_relation:competing"))
        accepted = [(ordinal, reading) for ordinal, reading in approved if ordinal not in competing]
    if not accepted:
        return None
    plan, operators = _merge(accepted)
    claims = [entry["source"] for entry in plan["laws"].values()]
    if version not in RANKED_FORMATS:
        claims.extend(row for operator in operators.values() for row in operator.get("context", {}).values())
    resolved = {row["id"] for row in claims if "id" in row}
    literal_spans = [row["span"] for row in claims if row.get("kind") in {"exact_argument_guard", "exact_literal_branch"}]
    pending = {row["id"]: row for operator in operators.values() for row in operator["open_clauses"]}
    remaining = [row for identity, row in pending.items() if identity not in resolved
                 and not (version in RANKED_FORMATS and receiver_public_reading.context_phrase(row["text"])) and not any(
        start <= row["span"][0] and row["span"][1] <= stop for start, stop in literal_spans
    )]
    gaps = [operator["coverage_gap"] for operator in operators.values() if "coverage_gap" in operator]
    exact_conflicts = [reading for reading in readings
                       if version in RANKED_FORMATS and reading["code"] == "receiver_public_relation:conflict"]
    open_readings = [{"ordinal": ordinal, "kind": reading["question"]["kind"],
                      "source": reading["question"].get("source") or reading["question"].get("gap")
                      or reading["question"].get("action"),
                      "code": competing.get(ordinal, reading["code"])}
                     for ordinal, reading in enumerate(readings, 1)
                     if (ordinal in competing or "plan" not in reading) and reading not in exact_conflicts]
    authority = {"format": version, "bindings": {name: row["authority"] for name, row in operators.items()}}
    conflicts.extend(_exact_conflicts(exact_conflicts))
    conflict_data = {"conflicts": conflicts} if conflicts else {}
    plan.update(code="receiver_keyed:ready", authority=authority,
                basis=semantic_contract._digest([authority, operators, remaining, open_readings,
                                                 *([conflict_data] if conflict_data else [])]),
                relation={"format": version, "public_experiment": True, "operators": operators,
                          "open_clauses": remaining, "covered_gaps": gaps, "open_readings": open_readings,
                          **conflict_data})
    return plan if receiver_keyed.attach(plan, semantics, signatures)["code"] == "receiver_keyed:attached" else None


def seat(prose, signatures, semantics, questions, model_key, chat):
    readings = [_seat_one(prose, signatures, semantics, question, model_key, chat) for question in questions]
    plan = _compose(readings, semantics, signatures)
    receipt = {"format": questions[0].get("format", FORMAT), "readings": readings}
    conflicts = [item["detail"] for item in readings if item["code"] == "receiver_public_relation:conflict"]
    paired = (_joined_readings(readings, semantics, signatures)[2]
              if not plan and receipt["format"] == CURRENT else [])
    if not plan and (conflicts or paired):
        return {**receipt, "code": "receiver_public_relation:conflict",
                "detail": [*paired, *(_exact_conflicts(readings) or conflicts)]}
    return ({**receipt, "code": "receiver_public_relation:ready", "plan": plan} if plan else
            {**receipt, "code": "receiver_public_relation:open"})


def reconstruct(prose, signatures, semantics, catalog, receipt):
    """Recompute every admitted operator independently and join its exact clauses."""
    try:
        if receipt["format"] not in {FORMAT, SCHEDULED, *RANKED_FORMATS} or receipt["code"] != "receiver_public_relation:ready":
            return None
        questions = make(prose, signatures, semantics, catalog, version=receipt["format"])
        readings = receipt["readings"]
        for question, reading in zip(questions, readings, strict=True):
            if (receipt["format"] == FORMAT and question["kind"] == "ordered_membership"
                    and "anchors" not in reading["question"]):
                question = {key: value for key, value in question.items() if key != "anchors"}
            if (reading["format"] != receipt["format"] or _typed(question) != _typed(reading["question"])
                    or "plan" in reading and _reconstruct_one(prose, signatures, semantics, question, reading) is None):
                return None
            if (reading["format"] in {SCHEDULED, *RANKED_FORMATS} and "attempts" in reading and "plan" not in reading
                    and not _reconstruct_scheduled(prose, signatures, semantics, question, reading)):
                return None
            if question["kind"] in {"argument_guard", "literal_branch"} and "plan" not in reading and _typed(
                _seat_one(prose, signatures, semantics, question, None, None),
            ) != _typed(reading):
                return None
        plan = _compose(readings, semantics, signatures)
        return plan if plan and _typed(plan) == _typed(receipt["plan"]) else None
    except (KeyError, TypeError, ValueError, StopIteration):
        return None


def checks(plan, links, completed):
    """Discharge only reached linked rows, with both branch channels enrolled."""
    rows = {law: [] for law in plan["laws"]}
    for row, link in links.items():
        for law in (link["law"], *link.get("supporting_laws", ())):
            if law in rows:
                rows[law].append(row)
    return {
        "format": FORMAT, "basis": plan["basis"],
        "clauses": {law: {"source": plan["laws"][law]["source"], "rows": ids,
                           "standing": "checked" if ids and set(ids) <= completed else "unobserved"}
                    for law, ids in rows.items()},
        "open_clauses": plan["relation"]["open_clauses"],
    }


def residual(prose, signatures, semantics, inquiry, checked, plan, histories, completed):
    if conflicts := plan["relation"].get("conflicts"):
        return {"code": "receiver_public_relation:conflict", "detail": conflicts}
    unobserved = [name for name, row in checked["clauses"].items() if row["standing"] != "checked"]
    if unobserved:
        return {"code": "interface:public_relation_unobserved", "detail": unobserved}
    coverage = receiver_coverage.prepare(prose, signatures, semantics, derived=inquiry)
    repeated = receiver_coverage.checked_repeated_guards(coverage, histories, signatures, completed)
    gaps = plan["relation"]["covered_gaps"]
    pending = [item for item in receiver_coverage.pending(coverage) if item not in gaps]
    pending.extend(item for item in repeated if item["standing"] != "checked")
    pending.extend(coverage.get("review_needed", {}).get("obligations", ()))
    pending.extend(checked["open_clauses"])
    pending.extend(plan["relation"]["open_readings"])
    if pending:
        return {"code": "interface:receiver_source_coverage_open", "detail": pending}
    return None
