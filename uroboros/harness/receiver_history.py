"""Read a finite public history before attempting a complete receiver model.

Only declarations and already supplied public histories shape the calls.
The reader settles some public outcomes and a fresh call reviews that exact
prefix. A finite warrant can guide repair while source coverage remains open.
"""

from __future__ import annotations

import hashlib
import json
from itertools import product

from . import (
    local_calls,
    premises,
    receiver_basis,
    receiver_effect_basis,
    receiver_effect_reading,
    receiver_keyed,
    receiver_program,
    receiver_semantic_authoring,
    semantic_contract,
    state_binding_authoring,
    state_contract,
    state_proposal,
)

FORMAT = "receiver_history/1"
_SCALAR = {"int": "integer", "str": "string", "bool": "boolean", "None": "null", "null": "null"}
_CHOICE = "receiver_history_choice"
_REVIEW = "receiver_history_review"


def _call(step):
    return {"method": step["method"], "args": step["args"], "kwargs": step.get("kwargs", {})}


def _identity(step):
    return state_contract._json(_call(step))


def _plain(step):
    return {**_call(step), **({"expect": step["expect"]} if "expect" in step else {})}


def _eligible(history):
    return all(set(step) <= {"method", "args", "kwargs", "expect", "source"} and "expect" in step for step in history["steps"])


def _outcome_sites(signatures):
    return {method: _SCALAR[returned] for method in signatures if not method.startswith("_")
            for _, returned in [receiver_keyed._signature(signatures, method)] if returned in _SCALAR}


def _known(histories, anchor, extra):
    sequence = [_identity(step) for step in [*anchor["steps"], *extra]]
    construct = anchor.get("construct", {"args": [], "kwargs": {}})
    for history in histories:
        if state_contract._json(history.get("construct", {"args": [], "kwargs": {}})) != state_contract._json(construct):
            continue
        steps = history["steps"][:len(sequence)]
        if len(steps) == len(sequence) and all("expect" in step for step in steps) and [_identity(step) for step in steps] == sequence:
            return True
    return False


def _basis_sequence(basis, histories, sites):
    question = basis.get("question")
    if not question:
        return None
    raw = [_call(step) for step in [*question["prefix"], question["call"]]]
    for index in range(len(raw) - 1, 0, -1):
        for number, history in enumerate(histories):
            if not _eligible(history) or history.get("construct", {}).get("args") or history.get("construct", {}).get("kwargs"):
                continue
            steps = history["steps"][:index]
            if [_identity(step) for step in steps] == [_identity(step) for step in raw[:index]] and all(
                step["method"] in sites for step in raw[index:]
            ):
                return number, index, raw[index:]
    return None


def _operands(value, kind):
    return type(value) is {"int": int, "str": str, "bool": bool, "null": type(None)}.get(kind)


def _values(histories):
    values = {}
    for history in histories:
        for step in history["steps"]:
            produced = step.get("expect", {}).get("return")
            if not isinstance(produced, list):
                produced = [produced]
            for item in [*step["args"], *step.get("kwargs", {}).values(), *produced]:
                if type(item) in {bool, int, str}:
                    values.setdefault(state_contract._json(item), item)
    return list(values.values())


def _novel_calls(method, signatures, values):
    params, _ = receiver_keyed._signature(signatures, method)
    signature = state_contract._signature(method, signatures[method])
    if len(signature.parameters) != len(params) + 1:
        return
    domains = [[value for value in values if _operands(value, kind)][:4] for kind in params.values()]
    for combination in product(*domains):
        call = {"method": method, "args": [], "kwargs": {}}
        for parameter, value in zip(list(signature.parameters.values())[1:], combination, strict=True):
            if parameter.kind == parameter.POSITIONAL_ONLY:
                call["args"].append(value)
            else:
                call["kwargs"][parameter.name] = value
        yield call


def _observed_calls(histories, sites):
    calls = {}
    for history in histories:
        for step in history["steps"]:
            if step["method"] in sites and "expect" in step and "return" in step["expect"]:
                calls.setdefault(_identity(step), _call(step))
    return list(calls.values())


def _new_sequence(signatures, histories, sites):
    covered = {step["method"] for history in histories for step in history["steps"] if "expect" in step}
    values = _values(histories)
    observed = _observed_calls(histories, sites)
    for number, history in enumerate(histories):
        if not history["steps"] or not _eligible(history):
            continue
        for method in sites:
            if method in covered:
                continue
            for call in _novel_calls(method, signatures, values):
                return number, len(history["steps"]), [call]
        for call in observed:
            if not (call["args"] or call["kwargs"]):
                continue
            if not any(point["method"] != call["method"] for point in history["steps"]):
                continue
            if any(_identity(point) == _identity(call) for point in history["steps"]):
                return number, len(history["steps"]), [call]
    return None


def _postreads(sequence, histories, sites):
    trigger = sequence[0]
    target_values = {state_contract._json(item) for item in [*trigger["args"], *trigger["kwargs"].values()]}
    calls = _observed_calls(histories, sites)
    others = [call for call in calls if call["method"] != trigger["method"] and sites[call["method"]] != "null"]
    consumed = {(call["method"], _identity(call)) for call in sequence}
    # Prefer the same selector. Keep one different-selector control and
    # observations through distinct public methods when they are available.
    def same(call):
        return any(state_contract._json(item) in target_values for item in [*call["args"], *call["kwargs"].values()])

    scopes = {call["method"] for call in sequence[1:]}
    for call in sorted(others, key=lambda item: not same(item)):
        if call["method"] not in scopes:
            sequence.append(call)
            scopes.add(call["method"])
        if len(sequence) >= 3:
            break
    if target_values and len(sequence) < 4:
        for call in others:
            if (call["method"] in scopes and not same(call) and (call["args"] or call["kwargs"])
                    and (call["method"], _identity(call)) not in consumed and call not in sequence):
                sequence.append(call)
                break
    return sequence


def _effect_label(effect):
    op = effect["op"]
    if op == "identity":
        return "Leave the stored state unchanged."
    if op == "erase":
        return f"Remove the entry for {effect['key']}."
    term = effect["value"]
    if term["op"] == "arg":
        value = f"the supplied {term['arg']}"
    elif term["op"] == "literal":
        value = repr(term["value"])
    elif term["op"] in {"add", "subtract"}:
        direction = "plus" if term["op"] == "add" else "minus"
        value = f"the prior value {direction} {term.get('arg', term.get('value'))}"
    else:
        return None
    target = "the stored value" if op == "assign" else f"the entry for {effect['key']}"
    return f"Set {target} to {value}."


def _atomic_effect(catalog, signatures, basis, question):
    if not catalog:
        return None
    calls = [probe["call"] for probe in question["probe"].values()]
    method = calls[0]["method"]
    seen = {}
    for item in basis.get("candidates", {}).values():
        proposal = item["proposal"]
        for number, branch in enumerate(proposal["operations"][method]):
            label = _effect_label(branch["effect"])
            if not label:
                continue
            trimmed = {name: [{k: v for k, v in row.items() if k != "effect"}
                              if name == method and index == number else row for index, row in enumerate(rows)]
                       for name, rows in proposal["operations"].items()}
            token = state_contract._json([proposal["state"], method, number, trimmed])
            for other_label, other in seen.get(token, []):
                if other_label == label:
                    continue
                first, _ = receiver_program._normalize(other, catalog, signatures)
                second, _ = receiver_program._normalize(proposal, catalog, signatures)
                a, b = [receiver_basis._predict(program, signatures, question["given"], calls) for program in (first, second)]
                if a and b and None not in a and None not in b and state_contract._json(a) != state_contract._json(b):
                    return {"A": {"label": other_label, "expected": a}, "B": {"label": label, "expected": b}}
            seen.setdefault(token, []).append((label, proposal))
    return None


def make(signatures, semantics, basis, catalog=None):
    """Build a fixed public experiment, without asserting any new result."""
    histories = semantics["histories"]
    sites = _outcome_sites(signatures)
    picked = _basis_sequence(basis, histories, sites) or _new_sequence(signatures, histories, sites)
    if picked is None:
        return None
    number, stop, suffix = picked
    history = histories[number]
    anchor = {"steps": history["steps"][:stop], "construct": history.get("construct", {"args": [], "kwargs": {}})}
    if _known(histories, anchor, suffix):
        return None
    calls = _postreads(list(suffix), histories, sites)
    methods = {name: state_contract._signature(name, header) for name, header in signatures.items()}
    try:
        state_contract._construct(anchor, methods)
        for step in calls:
            state_contract._checked(step, FORMAT, methods)
    except state_contract._Refused:
        return None
    question = {"format": FORMAT, "anchor": {"history": number, "steps": stop}, "construct": anchor["construct"],
                "given": [_plain(step) for step in anchor["steps"]],
                "probe": {f"P{n}": {"call": step, "returned": sites[step["method"]]} for n, step in enumerate(calls, 1)}}
    if (not anchor["construct"]["args"] and not anchor["construct"].get("kwargs")
            and (atomic := _atomic_effect(catalog, signatures, basis, question))):
        question["effects"] = atomic
    return question


def _form(question):
    if "effects" in question:
        return {"anyOf": [state_proposal._object({"effect": {"enum": list(question["effects"])}}),
                          state_proposal._object({"open": state_proposal._TEXT})]}
    return state_proposal._object({"answers": state_proposal._object({
        name: {"anyOf": [state_proposal._object({"return": {"type": row["returned"]}}),
                         state_proposal._object({"raises": {"type": "string", "minLength": 1, "maxLength": 80}}),
                         state_proposal._object({"open": state_proposal._TEXT})]}
        for name, row in question["probe"].items()
    })})


def _question(prose, question):
    if "effects" in question:
        return {"instructions": (
            "According to the customer's request, what update does this one public call make after the given setup? "
            "Choose the effect ID, or answer open if neither reading follows."
        ), "customer_request": prose, "history": {"construct": question["construct"], "given": question["given"],
                                                     "call": next(iter(question["probe"].values()))["call"]},
            "effects": {identity: row["label"] for identity, row in question["effects"].items()}}
    return {"instructions": (
        "Read the customer's request. On the same new instance, make the given calls in order, then make the listed test calls. "
        "What does each test call return or raise on that exact sequence? Use open when the request leaves a result or call "
        "uncertain. Give only the public results."
    ), "customer_request": prose, "history": {k: question[k] for k in ("construct", "given", "probe")}}


def _history(question, value):
    if "effects" in question:
        if "open" in value:
            return []
        results = question["effects"][value["effect"]]["expected"]
        return [{**row["call"], "expect": answer} for row, answer in zip(question["probe"].values(), results, strict=True)]
    suffix = []
    for name, row in question["probe"].items():
        answer = value["answers"][name]
        if "open" in answer:
            break
        if "raises" in answer and not answer["raises"].isidentifier():
            return []
        suffix.append({**row["call"], "expect": answer})
    return suffix


def _review(prose, question, suffix):
    return {"instructions": (
        "Independently check the public history against the customer's unchanged request. Confirm only if each test call is "
        "allowed after exactly these preceding calls and each stated result follows. Where a test call raises, also check "
        "whether the next test call is legal on the same instance. Dissent on a concrete discrepancy and abstain if unsure."
    ), "customer_request": prose, "history": {"construct": question["construct"], "given": question["given"], "test": suffix}}


def _ground(prose, signatures, semantics, question, suffix, authority, *, source_clauses=None,
            name="public_history", dependency=None, prediction=None, catalog=None, cited_outcomes=None):
    scope = question["anchor"]
    original = semantics["histories"][scope["history"]] if scope else {}
    prefix = original["steps"][:scope["steps"]] if scope else []
    source = {"kind": "independently_read_public_history", "source_sha256": hashlib.sha256(prose.encode()).hexdigest(),
              "authority": authority}
    if source_clauses is not None:
        source["clauses"] = source_clauses
    if dependency is not None:
        source["effect_diagnostic"] = dependency
        source["reviewed_outcome"] = suffix[-1]["expect"]
        source["forecast_comparison"] = prediction
    if cited_outcomes is not None:
        source["cited_outcomes"] = cited_outcomes
    cone_prefix = [] if name == "public_history" else prefix
    obligations = [None] * len(prefix) + [
        {"operation": "public_history", "law": name,
         "cone": list(dict.fromkeys(step["method"] for step in [*cone_prefix, *suffix[:index + 1]]))}
        if "expect" in item else None
        for index, item in enumerate(suffix)
    ]
    basis = [prose, signatures, question, suffix, authority]
    if dependency is not None:
        basis.append(dependency)
    plan = {"code": "receiver_keyed:ready", "basis": semantic_contract._digest(basis),
            "authority": authority, "relation": {"public_experiment": True}, "laws": {name: {"source": source}},
            "selected": [name], "comparisons": {name: []}, "traces": {name: {
                "steps": [*prefix, *suffix], "obligations": obligations, "construct": question["construct"],
                "construct_source": original.get("construct_source", source),
            }}}
    attached = receiver_keyed.attach(plan, semantics, signatures, catalog=catalog)
    if dependency is not None and attached["code"] == "state_contract:conflicting_history":
        return {"conflict": attached}
    return plan if attached["code"] == "receiver_keyed:attached" else None


def _prospective_question(prose, signatures, catalog, question):
    method = question["call"]["method"]
    methods = {"__init__", method, *(step["method"] for step in question["prefix"])}
    sources = {row["line"]: row["text"] for row in catalog["clauses"]
               if any(receiver_program._citation_applies(row, name) for name in methods)}
    line_list = {"type": "array", "minItems": 1, "maxItems": 8, "items": {"enum": list(sources)}}
    _, annotation = receiver_keyed._signature(signatures, method)
    returned = receiver_program._return_types(annotation)
    alternatives = [state_proposal._object({"raises": {"type": "string", "minLength": 1, "maxLength": 80}})]
    alternatives.extend(state_proposal._object({"return": {"type": kind}}) for kind, cls in (
        ("integer", int), ("boolean", bool), ("string", str), ("null", type(None)),
    ) if cls in returned)
    form = {"anyOf": [
        state_proposal._object({"decision": {"enum": ["choose"]}, "choice": {"enum": list(question["choices"])},
                                "lines": line_list}),
        state_proposal._object({"decision": {"enum": ["another"]}, "outcome": {"anyOf": alternatives},
                                "lines": line_list}),
        state_proposal._object({"decision": {"enum": ["open"]}, "reason": state_proposal._TEXT}),
    ]}
    public = {"construct": {"args": [], "kwargs": {}}, "prefix": question["prefix"], "call": question["call"],
              "choices": {name: group["expected"] for name, group in question["choices"].items()}}
    sheet = {"instructions": (
        "Read the original source for the public result on this exact ordered sequence. The choices are "
        "hypothetical predictions. Choose the source-supported result and cite its original clauses. If the "
        "source requires a different result, answer another with that result and its clauses. Answer open "
        "if the source permits several results or leaves the result or legality of a preceding call unsettled."
    ), "customer_request": prose, "public_question": public, "source_sites": sources}
    return sheet, form, sources


def _public_prefix(steps):
    return [{key: value for key, value in step.items() if key in {"method", "args", "kwargs", "expect"}}
            for step in steps]


def _effect_reading_sheet(sheet, signatures, question, sources, checked, adjudication):
    sheet["instructions"] = (
        "Read the earlier calls in order. Entries with expected results have already been confirmed. "
        "Read the cited effect and observer roles and answer for the separate next call. "
        "If the request requires one result, put that typed result in required with its clause IDs. "
        "If it explicitly permits multiple forecast results, cite each that is permitted and say if they exhaust "
        "the allowed results. The forecasts are hypotheses. If an unconfirmed setup call has unknown legality, "
        "give its one-based step using setup_open. If the source is insufficient or you cannot resolve the reading, "
        "use insufficient_source or abstain. A reason does not supply a result."
    )
    public = sheet["public_question"]
    public["forecasts"] = list(public.pop("choices").values())
    if adjudication is not None:
        sheet["adjudication"] = {"prior_standing": adjudication["standing"]}
        sheet["instructions"] += (
            " This independent adjudication follows an unsettled reading. Evaluate the finite forecasts against "
            "the original request and this same public prefix."
        )
    return receiver_effect_reading.form(signatures, question, sources, checked)


def prospective(prose, signatures, catalog, semantics, search, ask, prior_reviewers, *, anchor=None,
                deduplicate_citations=False, bind_effect=False, typed_reading=False, adjudication=None):
    """Confirm the exact asked history while leaving all whole-model readings open."""
    question = search["question"]
    if question is None:
        return {"standing": search["standing"]}
    sheet, form, sources = _prospective_question(prose, signatures, catalog, question)
    given = []
    dependency = None
    if anchor is not None:
        given = semantics["histories"][anchor["history"]]["steps"][:anchor["steps"]]
        if bind_effect:
            recorded = question.get("dependency")
            current_history = {**semantics["histories"][anchor["history"]], "steps": given}
            dependency = recorded and receiver_effect_basis.current(recorded, signatures, catalog, current_history, question)
            if not dependency:
                return {"standing": "stale_effect_basis"}
            sheet["source_roles"] = receiver_effect_basis.reader_roles(dependency)
        sheet["public_question"]["prefix"] = [
            *_public_prefix(given), *question["prefix"][len(given):],
        ]
        sheet["public_question"]["checked_prefix_steps"] = len(given)
        sheet["instructions"] = (
            "Read the ordered public prefix from the first call to the last. A prefix entry with an expected result "
            "is already confirmed. Other prefix entries describe setup with no asserted result. Answer only for the "
            "next call, shown separately. The choices are hypothetical. Choose the result required by the source or "
            "give another result with its original clause IDs. Answer open if the source leaves the result or the "
            "legality of setup unsettled."
        )
        if dependency is not None:
            sheet["instructions"] += (
                " Read both source roles for this comparison. The effect role marks the earlier event whose "
                "state change is in question. The observer role marks where that change can be seen."
            )
    operation = "receiver_history_prospective_choice"
    if typed_reading:
        form = _effect_reading_sheet(sheet, signatures, question, sources, len(given), adjudication)
        operation = receiver_effect_reading.ADJUDICATION if adjudication else receiver_effect_reading.CHOICE
    try:
        author = ask(operation, sheet, form)
        answer = author["value"]
        if any(premises.independence(identity, author["identity"]) != "known" for identity in prior_reviewers):
            return {"standing": "choice_independence_open", "answer": answer}
        judgment = None
        if typed_reading:
            judgment = receiver_effect_reading.judgment(answer, question, sources)
            if "expect" not in judgment:
                return {**judgment, "answer": answer}
            outcome = judgment["expect"]
            if adjudication and "judgment" in adjudication and (
                not receiver_effect_reading.same_expectation(adjudication["judgment"]["expect"], outcome)
            ):
                return {"standing": "adjudication_disagrees", "answer": answer, "judgment": judgment}
            lines = list(dict.fromkeys(clause["line"] for member in judgment["cited_outcomes"]
                                       for clause in member["clauses"]))
            selected = {"members": judgment["compatible_hypotheses"]}
        else:
            if answer["decision"] == "open":
                return {"standing": "answer_open", "answer": answer}
            lines = list(dict.fromkeys(answer["lines"]))
            if not deduplicate_citations and len(lines) != len(answer["lines"]):
                return {"standing": "citation_open", "answer": answer}
            selected = question["choices"].get(answer.get("choice"), {})
            outcome = selected.get("expected", answer.get("outcome"))
            if "raises" in outcome and not outcome["raises"].isidentifier():
                return {"standing": "answer_open", "answer": answer}
        clauses = [{"line": line, "text": sources[line]} for line in lines]
        prefix = [{**step, "source": {"kind": "reviewed_public_setup", "clauses": clauses}}
                  for step in question["prefix"][len(given):]]
        suffix = [*prefix, {**question["call"], "expect": outcome}]
        scope = {"anchor": anchor, "construct": sheet["public_question"]["construct"], "given": given}
        if anchor is None:
            review = {**_review(prose, scope, suffix), "source_clauses": clauses,
                      "hypothesis_status": (
                          "The proposal asserts only the last result on this legal public prefix. Confirm only if the "
                          "cited source requires that result and the setup is permitted."
                      )}
        else:
            review = {
                "instructions": (
                    "Independently check the proposed result of the next call on this exact ordered public prefix. "
                    "Prefix entries with an expected result are already confirmed. Other prefix entries are setup "
                    "with no asserted result. Confirm only if the new result follows from the cited source and the "
                    "setup is legal. Dissent on a discrepancy or abstain if unsure."
                ),
                "customer_request": prose,
                "public_history": {"construct": scope["construct"], "prefix": _public_prefix([*given, *prefix]),
                                   "checked_prefix_steps": len(given), "next": suffix[-1]},
                "source_clauses": clauses,
            }
            if dependency is not None:
                review["source_roles"] = receiver_effect_basis.reader_roles(dependency)
                review["role_clauses"] = {str(line): sources[line] for group in review["source_roles"]
                                          for role in group.values() for line in role["clauses"]
                                          if line not in lines}
        review_operation = "receiver_history_prospective_review"
        if judgment is not None:
            review["instructions"] = str(review["instructions"]) + (
                " Confirm each cited result is warranted. If an allowed set is claimed exhaustive, confirm the "
                "source rules out other results here. A partial set makes no claim about results outside it."
            )
            review["cited_outcomes"] = judgment["cited_outcomes"]
            if adjudication:
                review["adjudication"] = {"prior_standing": adjudication["standing"]}
                review_operation = receiver_effect_reading.ADJUDICATION_REVIEW
        reviewer = ask(review_operation, review, state_proposal._REVIEW)
        authority = _authority(prose, author, reviewer, review)
        if authority is None or any(premises.independence(identity, reviewer["identity"]) != "known"
                                    for identity in prior_reviewers):
            standing = "review_open"
            if bind_effect and reviewer["value"]["decision"] in {"abstain", "dissent"}:
                standing = "review_" + reviewer["value"]["decision"]
            return {"standing": standing, "answer": answer, **({"judgment": judgment} if judgment else {})}
        prediction = None
        if judgment is not None:
            prediction = judgment["forecast"]
            if adjudication:
                authority["warrant"] = "independently_reviewed_effect_adjudication"
        elif dependency is not None:
            selected = next((group for group in question["choices"].values()
                             if semantic_contract._wire(group["expected"]) == semantic_contract._wire(outcome)), {})
            prediction = "compatible" if selected else "outside_forecasts"
        plan = _ground(prose, signatures, semantics, scope, suffix, authority, source_clauses=clauses,
                       name="public_history" if anchor is None else f"public_history:{anchor['history']}",
                       dependency=dependency, prediction=prediction, catalog=catalog,
                       cited_outcomes=judgment["cited_outcomes"] if judgment else None)
    except state_proposal._CallFailed as error:
        return {"standing": "instrument_unavailable" if bind_effect else "unavailable", "detail": str(error)}
    except (KeyError, TypeError, ValueError) as error:
        return {"standing": "unavailable", "detail": str(error)}
    if plan is None:
        return {"standing": "grounding_open", "answer": answer}
    if "conflict" in plan:
        return {"standing": "conflicting_authorized_outcomes", "answer": answer, **plan}
    result = {"standing": "finite_confirmation", "answer": answer, "plan": plan,
            "compatible_hypotheses": list(selected.get("members", ())),
            "unresolved_hypotheses": [*question["unavailable"], *search["unresolved"]]}
    if dependency is not None:
        result["diagnostic_prediction"] = prediction
    if judgment is not None:
        result["judgment"] = judgment
        result["unresolved_hypotheses"].extend(judgment["outside_scope"])
    return result


def combine_prospective(plans):
    """Keep the independent authority and observation cone of every checked row."""
    if len(plans) == 1:
        return plans[0]
    return {**plans[0], "basis": semantic_contract._digest([plan["basis"] for plan in plans]),
            "authority": {"standing": "independently_read_public_histories",
                          "reviews": [plan["authority"] for plan in plans]},
            "selected": [name for plan in plans for name in plan["selected"]],
            **{key: {name: value for plan in plans for name, value in plan[key].items()}
               for key in ("laws", "traces", "comparisons")}}


def _authority(prose, author, reviewer, sheet):
    if reviewer["value"]["decision"] != "confirm" or premises.independence(author["identity"], reviewer["identity"]) != "known":
        return None
    return {"standing": "independent_model_confirmation", "author": author["identity"], "confirmer": reviewer["identity"],
            "source_sha256": hashlib.sha256(prose.encode()).hexdigest(), "sheet_sha256": semantic_contract._digest(sheet),
            "reason": reviewer["value"]["reason"]}


def seat(prose, signatures, semantics, question, model_key, chat):
    calls = []
    receipt = {"format": FORMAT, "question": question, "calls": calls}
    try:
        author = receiver_semantic_authoring._call(calls, model_key, _CHOICE, _question(prose, question), _form(question), chat)
        suffix = _history(question, author["value"])
        if not suffix:
            return {**receipt, "code": "receiver_history:open"}
        sheet = _review(prose, question, suffix)
        reviewer = receiver_semantic_authoring._call(calls, model_key, _REVIEW, sheet, state_proposal._REVIEW, chat)
        authority = _authority(prose, author, reviewer, sheet)
        plan = _ground(prose, signatures, semantics, question, suffix, authority) if authority else None
        return {**receipt, "code": "receiver_history:ready", "plan": plan} if plan else {**receipt, "code": "receiver_history:open"}
    except (KeyError, TypeError, ValueError, state_proposal._CallFailed) as error:
        return {**receipt, "code": "receiver_history:unavailable", "detail": str(error)}


def _attests(call, operation, request, form):
    answer = state_binding_authoring.load_json(call["records"]["records"][-1]["content"])
    return (call["operation"] == operation and call["outcome"] == "admitted"
            and local_calls.matches(call["value"], form)
            and state_contract._json(answer) == state_contract._json({"answer": call["value"]})
            and json.dumps(request, ensure_ascii=False) == call["request"]["payload"]["messages"][-1]["content"])


def reconstruct(prose, signatures, semantics, basis, receipt, catalog=None):
    try:
        author, reviewer = receipt["calls"]
        question = make(signatures, semantics, basis, catalog)
        if (receipt["format"] != FORMAT or receipt["code"] != "receiver_history:ready"
                or question is None or state_contract._json(question) != state_contract._json(receipt["question"])
                or not _attests(author, _CHOICE, _question(prose, question), _form(question))):
            return None
        suffix = _history(question, author["value"])
        sheet = _review(prose, question, suffix)
        if not suffix or not _attests(reviewer, _REVIEW, sheet, state_proposal._REVIEW):
            return None
        authority = _authority(prose, author, reviewer, sheet)
        plan = _ground(prose, signatures, semantics, question, suffix, authority) if authority else None
        return plan if plan and state_contract._json(plan) == state_contract._json(receipt["plan"]) else None
    except (KeyError, TypeError, ValueError, IndexError, state_contract._Refused):
        return None


def combine(public, complete):
    """Retain confirmed pointwise evidence when a complete program is also confirmed."""
    return {**complete, "basis": semantic_contract._digest([public["basis"], complete["basis"]]),
            "authority": {"public_history": public["authority"], "program": complete["authority"]},
            "laws": {**public["laws"], **complete["laws"]}, "traces": {**public["traces"], **complete["traces"]},
            "selected": [*public["selected"], *complete["selected"]],
            "comparisons": {**public["comparisons"], **complete["comparisons"]}}
