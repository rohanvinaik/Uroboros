"""Seat a bounded mapping from unchanged prose to deterministic receiver operations.

The proposing seat names only declared methods, argument roles and original
source lines. A fresh review confirms the exact role sheet. Python candidates
never enter this authority boundary. A dissenting reviewer can propose a
trace against the rejected program. A source revision compares both readings
on that trace and independently reviews the exact argued distinction.
Predictions retain hypothetical standing even when the reading is confirmed.
"""

from __future__ import annotations

import hashlib
import json
import re

from . import (
    local_calls,
    premises,
    receiver_basis,
    receiver_coverage_recipe,
    receiver_effect_basis,
    receiver_effect_reading,
    receiver_history,
    receiver_intake,
    receiver_keyed,
    receiver_program,
    receiver_semantic_authoring,
    receiver_source_revision,
    semantic_contract,
    state_binding_authoring,
    state_contract,
    state_proposal,
)

SOURCE_TRIAL_PROTOCOL = "receiver_source_trial/2"
_LEGACY_SOURCE_REVISION_PROTOCOL = "receiver_source_revision/1"
_SCOPED_SOURCE_REVISION_PROTOCOL = "receiver_source_revision/2"
_PROSPECTIVE_SOURCE_REVISION_PROTOCOL = "receiver_source_revision/3"
_EFFECT_SOURCE_REVISION_PROTOCOL = "receiver_source_revision/4"
_BOUND_EFFECT_PROTOCOL = receiver_effect_basis.PROTOCOL
_TYPED_EFFECT_PROTOCOL = receiver_effect_reading.PROTOCOL
_BUDGETED_EFFECT_PROTOCOLS = (_BOUND_EFFECT_PROTOCOL, _TYPED_EFFECT_PROTOCOL)
_PROSPECTIVE_PROTOCOLS = (_PROSPECTIVE_SOURCE_REVISION_PROTOCOL, _EFFECT_SOURCE_REVISION_PROTOCOL,
                          *_BUDGETED_EFFECT_PROTOCOLS)
_SCOPED_CITATION_PROTOCOLS = (_SCOPED_SOURCE_REVISION_PROTOCOL, *_PROSPECTIVE_PROTOCOLS)
SOURCE_REVISION_PROTOCOL: str | None = _TYPED_EFFECT_PROTOCOL

_NS = "receiver_roles:"
_EFFECT_FIELDS = {
    "empty": (),
    "write": ("key", "value"),
    "replace": ("key",),
    "preserve": ("key",),
    "refuse": ("key", "exception"),
    "invalid": ("key", "exception"),
    "integer_guard": ("key", "exception", "boundary", "exact", "preserves"),
    "member": ("key",),
    "count": (),
    "value": ("key",),
    "absent": ("key", "exception"),
}
_DUPLICATE = {"replace", "preserve", "refuse"}


def _schema(catalog, signatures, intake=None, *, sourced_guards=False, guard_only=False, typed_references=False):
    lines = {"type": "integer", "enum": [row["line"] for row in catalog["clauses"]]}
    abstain = state_proposal._object({"decision": {"enum": ["abstain"]}, "reason": state_proposal._TEXT})
    if not lines["enum"]:
        return abstain
    names = {"type": "string", "maxLength": 80}
    public = [method for method in signatures if not method.startswith("_")]
    by_method = {method: list(state_contract._signature(method, signatures[method]).parameters)[1:] for method in public}
    effects = []
    for effect, keys in _EFFECT_FIELDS.items():
        if guard_only and effect != "integer_guard":
            continue
        methods = ["__init__"] if effect == "empty" and "__init__" in signatures else public if effect != "empty" else []
        if "key" in keys:
            methods = [method for method in methods if by_method.get(method)]
        if not methods:
            continue
        parameters = {"type": "string", "enum": sorted({role for method in methods for role in by_method.get(method, ())})}
        fields = {"key": parameters, "value": {"anyOf": [parameters, {"type": "null"}]}, "exception": names,
                  "boundary": {"enum": ["positive", "nonnegative"]}, "exact": {"type": "boolean"},
                  "preserves": {"type": "boolean"}}
        effects.append(state_proposal._object({
            "effect": {"enum": [effect]},
            "method": {"enum": methods},
            "lines": {"type": "array", "minItems": 1, "maxItems": 8, "items": lines},
            **{field: fields[field] for field in keys},
        }))
    routes = [abstain]
    if not guard_only and public and "__init__" in signatures:
        routes.insert(0, receiver_program.form(
            catalog, signatures, intake, sourced_guards=sourced_guards, typed_references=typed_references,
        ))
    if effects:
        routes.insert(0, state_proposal._object({
            "decision": {"enum": ["propose"]},
            "bindings": {"type": "array", "minItems": 1, "maxItems": len(effects), "items": {"anyOf": effects}},
            "non_normative": {"type": "array", "maxItems": 400, "items": lines},
            "open": {"type": "array", "maxItems": 400, "items": state_proposal._object({
                "line": lines, "reason": state_proposal._TEXT,
            })},
        }))
    return {"anyOf": routes}


def _law_args(effect, row):
    state = "shared_keyed_state"
    key, exception = row.get("key"), row.get("exception")
    if effect == "write":
        return [key, row["value"], state, True]
    if effect in {"replace", "preserve"}:
        return [key, state]
    if effect == "refuse":
        return [exception, key, state, state]
    if effect == "invalid":
        return [exception, key, state]
    if effect == "integer_guard":
        return [exception, key, row["exact"], row["boundary"], state if row["preserves"] else None]
    if effect in {"member", "value"}:
        return [key, state]
    if effect == "absent":
        return [exception, key, state]
    return [state]


def _laws(catalog, signatures, proposal):
    if not local_calls.matches(proposal, _schema(catalog, signatures)) or proposal["decision"] != "propose":
        raise ValueError("Expected one proposal in the binding form.")
    rows = {r["line"]: r for r in catalog["clauses"]}
    laws, sources = {}, set()
    for item in proposal["bindings"]:
        effect, method, numbers = (item[k] for k in ("effect", "method", "lines"))
        cited = [rows[n] for n in numbers]
        if effect in laws or len(set(numbers)) != len(numbers) or any(
            row["method"] not in (None, method) for row in cited
        ):
            raise ValueError("A binding repeated an effect or crossed a declared method scope.")
        parameters = list(state_contract._signature(method, signatures[method]).parameters)[1:]
        if any(item.get(role) is not None and item[role] not in parameters for role in ("key", "value")):
            raise ValueError("A binding did not name a formal parameter of its method.")
        exception = item.get("exception")
        if exception is not None and not exception.isidentifier():
            raise ValueError("A refusal must name an exception.")
        laws[effect] = {"source": {"scope": method, "clauses": cited}, "args": _law_args(effect, item)}
        sources.update(numbers)
    non_normative = set(proposal["non_normative"])
    open_lines = {row["line"] for row in proposal["open"]}
    if (
        len(non_normative) != len(proposal["non_normative"]) or len(open_lines) != len(proposal["open"])
        or non_normative & (sources | open_lines) or non_normative & {n for n, r in rows.items() if r["required"]}
        or sources | non_normative | open_lines != rows.keys()
    ):
        raise ValueError("Every catalogued clause needs a compatible source disposition.")
    return laws


def _prefix(history, index):
    return {**{k: history[k] for k in ("construct", "construct_source") if k in history},
            "steps": history["steps"][:index]}


def _guard_plan(prose, signatures, laws, authority, semantics):
    """Probe an explicit refusal on an already specified public prefix."""
    if set(laws) != {"integer_guard"}:
        return None
    law = laws["integer_guard"]
    method = law["source"]["scope"]
    exception, role, exact, boundary, preservation = law["args"]
    types, _ = receiver_keyed._signature(signatures, method)
    if types.get(role) != "int" or preservation:
        return None  # The guard-only abstraction has no reviewed state observer.
    signature = state_contract._signature(method, signatures[method])
    pos = list(signature.parameters).index(role) - 1
    cases = {"below": -1}
    if not law.get("integer_domain_only"):
        cases["wrong_type"] = "2"
    if boundary == "positive":
        cases["zero"] = 0
    if exact:
        cases["boolean"] = True
    for history in semantics["histories"]:
        for index, call in enumerate(history["steps"]):
            native_setup = (semantics.get("native_test_basis") and (call.get("source") or {}).get("kind") == "supplied_test"
                            and "expect" not in call)
            if call["method"] != method or not ("return" in call.get("expect", {}) or native_setup):
                continue
            bound = signature.bind(None, *call["args"], **call["kwargs"])
            actual = bound.arguments.get(role)
            if type(actual) is not int or actual < int(boundary == "positive"):
                continue
            prefix = _prefix(history, index)
            if not index and "construct" not in prefix:
                prefix.update(construct={"args": [], "kwargs": {}},
                              construct_source={"kind": "example_implicit_constructor", "call": call["source"]})
            traces = {}
            for name, value in cases.items():
                args, kwargs = list(call["args"]), dict(call["kwargs"])
                if role in kwargs:
                    kwargs[role] = value
                else:
                    args[pos] = value
                step = {"method": method, "args": args, "kwargs": kwargs, "expect": {"raises": exception}}
                traces[name] = {**prefix, "steps": [*prefix["steps"], step], "obligations": [
                    *([None] * index), {"operation": "guard", "law": "integer_guard", "cone": [method]},
                ]}
            return {
                "code": "receiver_keyed:ready", "authority": authority,
                "basis": semantic_contract._digest([prose, signatures, laws, authority, prefix, cases]),
                "relation": {"guard": method, "formal": role, "boundary": boundary, "valid_result": "unstated_by_guard"},
                "laws": laws, "traces": traces, "selected": list(cases),
                "comparisons": {k: [] for k in cases},
            }
    return None


def _compile(prose, signatures, laws, authority, semantics):
    if guard := _guard_plan(prose, signatures, laws, authority, semantics):
        return guard
    policy = set(laws) & _DUPLICATE
    if {"empty", "write"} <= laws.keys() and len(policy) == 1:
        return receiver_keyed.compile_laws(prose, signatures, laws, [], next(iter(policy)), authority=authority)
    return {"code": _NS + "unsupported", "detail": "No complete bounded keyed relation or guard on a specified prefix."}


def _ground(prose, signatures, catalog, proposal, authority, semantics):
    if proposal["decision"] == "program":
        return receiver_program.prepare(prose, signatures, catalog, proposal, authority)
    return _compile(prose, signatures, _laws(catalog, signatures, proposal), authority, semantics)


def _sheet(prose, signatures, catalog, proposal, semantics, intake=None, *, named_requirements=False):
    if proposal["decision"] == "program":
        state = proposal["state"]
        initial = repr(state["initial"]) if state["kind"] == "scalar" else "empty"
        lines = prose.splitlines()
        reading = [{"scope": "construction", "meaning": f"Initialize the {state['kind']} state to {initial}",
                    "clauses": [lines[n - 1] for n in state["lines"]]}]
        for name, branches in proposal["operations"].items():
            for branch in branches:
                reading.append({"scope": name if named_requirements else signatures[name], "when": branch["when"], "effect": branch["effect"],
                                "outcome": branch["outcome"], "clauses": [lines[n - 1] for n in branch["lines"]]})
        sheet = {
            "instructions": (
                "Decide if the proposed sequential transition laws follow from the given prose. Where an operation "
                "has no stated rejection rule, assume its arguments already have their declared types. An int "
                "annotation is a precondition here and does not require checking the type. For a scalar, add "
                "is prior state plus the named argument. Identity leaves state unchanged; current reads after the "
                "effect. Review the constructor and every operation. Confirm when each reading is supported. "
                "Dissent on a concrete discrepancy. Give one sentence naming the corresponding clause."
            ),
            "supplied_intent": prose, "reading": reading, "dispositions": {k: proposal[k] for k in ("open", "non_normative")},
            "proposal_sha256": semantic_contract._digest(proposal), "specified_histories": semantics["histories"],
        }
        if intake is not None:
            sheet["instructions"] += (
                " If dissent turns on a worked example, identify its row and the claimed expected outcome."
            )
            sheet["compiled_intake"] = intake
        if named_requirements:
            sheet["customer_requirements"] = {f"R{row['line']}": row["text"] for row in catalog["clauses"]}
        return sheet
    sheet = {
        "instructions": (
            "Independently check the exact binding against the unchanged intent and declarations. "
            "Confirm each operation, exception, preservation condition and formal role from its sources. "
            "Check whether any clause contains a further obligation this binding omits. "
            "Check the legal public prefix, without inferring a valid return from a refusal. "
            "Dissent on an unauthorized or missing binding, and abstain if you cannot settle it."
        ),
        "supplied_intent": prose, "declarations": signatures, "catalog": catalog,
        "binding": proposal, "specified_histories": semantics["histories"],
    }
    if named_requirements:
        sheet["customer_requirements"] = {f"R{row['line']}": row["text"] for row in catalog["clauses"]}
        sheet["public_operations"] = {method: list(receiver_keyed._signature(signatures, method)[0])
                                      for method in signatures if not method.startswith("_")}
        sheet.pop("catalog")
        sheet.pop("declarations")
    return sheet


def _digest_sheet(sheet):
    return hashlib.sha256(json.dumps(sheet, ensure_ascii=False).encode()).hexdigest()


def _source_question(prose, catalog, intake):
    """Render a finite contrast or one local choice, without exposing candidate code."""
    candidates = intake.get("candidates", {})
    if question := intake.get("question"):
        public = {"prefix": question["prefix"], "call": question["call"],
                  "choices": {key: item["expected"] for key, item in question["choices"].items()}}
        choices = {key: item["members"] for key, item in question["choices"].items()}
        instruction = "Which outcome does the original brief require after this public sequence?"
    elif len(candidates) == 1:
        token, item = next(iter(candidates.items()))
        if not item["site"]:
            return None
        site = item["site"]
        if site[0] == "state":
            value = item["proposal"]["state"]
        elif site[2] == "remove_shadowed_branch":
            value = {"action": "remove unreachable branch"}
        else:
            branch = item["proposal"]["operations"][site[0]][site[1]]
            value = {"guard": branch["when"], "lines": branch["lines"], "value": branch[site[2]]}
        public = {"choice": "reading:1", "site": site, "local_reading": value}
        choices = {"reading:1": [token]}
        instruction = "Does the original brief support this local change to the reading?"
    else:
        return None
    sheet = {
        "instructions": instruction + " Cite original clause lines. Answer open if the source leaves this undecided.",
        "supplied_intent": prose, "public_question": public,
        "worked_example_findings": intake["draft"],
    }
    schema = {"anyOf": [
        state_proposal._object({"decision": {"enum": ["choose"]}, "choice": {"enum": list(choices)},
                                "lines": {"type": "array", "minItems": 1, "maxItems": 8, "items": {
                                    "type": "integer", "enum": [row["line"] for row in catalog["clauses"]],
                                }}}),
        state_proposal._object({"decision": {"enum": ["open"]}, "reason": state_proposal._TEXT}),
    ]}
    return sheet, schema, choices


def _pick(intake, choices, value):
    if value["decision"] != "choose" or len(set(value["lines"])) != len(value["lines"]):
        return None
    members = choices[value["choice"]]
    return intake["candidates"][members[0]]["proposal"] if len(members) == 1 else None


def _basis_form(choices, lines, *, named=False):
    fields = {"decision": {"enum": ["choose"]}, "choice": {"enum": list(choices)}}
    if not named:
        fields["lines"] = {"type": "array", "minItems": 1, "maxItems": 8,
                           "items": {"type": "integer", "enum": sorted(lines)}}
    return {"anyOf": [state_proposal._object(fields),
                      state_proposal._object({"decision": {"enum": ["open", "outside"]}, "reason": state_proposal._TEXT})]}


def _customer_requirements(catalog, citations):
    return {f"R{row['line']}": row["text"] for row in catalog["clauses"] if row["line"] in citations}


def _term_text(term):
    op, arg = term["op"], term.get("arg")
    operand = term.get("value", arg)
    if op == "literal":
        return repr(term["value"])
    return {"arg": f"argument {arg}", "previous": "the value before this call",
            "current": "the value after this call", "item": f"the prior entry for {arg}",
            "new_item": f"the resulting entry for {arg}", "member": f"whether {arg} already has an entry",
            "size": "the resulting number of entries", "add": f"the prior value plus {operand}",
            "subtract": f"the prior value minus {operand}"}[op]


def _public_reading(proposal, *, legacy=False):
    state, operations = proposal["state"], proposal["operations"]
    opening = f"The starting value is {state['initial']!r}." if state["kind"] == "scalar" else "There are initially no entries."
    entry_values = any(branch[field].get("value", {}).get("op") in {"item", "new_item"}
                       for branches in operations.values() for branch in branches for field in ("effect", "outcome"))
    readings = {}
    for method, branches in operations.items():
        readings[method] = []
        for branch in branches:
            guard, effect, result = (branch[key] for key in ("when", "effect", "outcome"))
            op, arg = guard["op"], guard.get("arg")
            when = {"always": "Otherwise" if len(branches) > 1 else "On each call", "present": f"When {arg} already has an entry",
                    "missing": f"When {arg} has no entry"}.get(op)
            if when is None:
                sort = "exact integer" if op == "invalid_exact_int" else "integer"
                when = f"When {arg} is outside the {sort} domain or below {guard['limit']}"
            edit = {"identity": "leaves the existing values unchanged", "erase": f"removes the entry for {effect.get('key')}"}.get(effect["op"])
            if effect["op"] == "store" and not entry_values:
                edit = f"records an entry for {effect['key']}"
            if edit is None:
                target = "the value" if effect["op"] == "assign" else f"the entry for {effect['key']}"
                value = effect["value"]
                if effect["op"] == "assign" and value["op"] in {"add", "subtract"}:
                    operand = value.get("value", value.get("arg"))
                    edit = (f"adds {operand} to the running value" if value["op"] == "add" else
                            f"subtracts {operand} from the running value")
                else:
                    edit = f"sets {target} to {_term_text(value)}"
            returned = result.get("value", {})
            if returned.get("op") in {"current", "previous"} and effect["op"] == "identity":
                reading = ("returns the accumulated value left by the preceding calls and performs no update itself" if legacy
                           else "returns the current stored value left by preceding calls and makes no update")
                readings[method].append(f"{when}, {reading}.")
                continue
            elif returned:
                returned = _term_text(returned)
            outcome = (f"raises {result['exception']}" if result["op"] == "raise"
                       else f"returns {returned}")
            readings[method].append(f"{when}, {edit} and {outcome}.")
    return {"starting_behavior": opening, "methods": readings}


def _basis_sources(prose, signatures, catalog, intake, ask):
    sites = intake["source_sites"]
    scopes = {}
    context = [*sites["contextual"], *sites["unassigned"]]
    for name, linked in sites["linked"].items():
        allowed = sorted(set(linked + context))
        if not allowed:
            return None
        scopes[name] = {"type": "array", "minItems": 1, "maxItems": 8, "items": {"enum": allowed}}
    metadata = {"type": "array", "maxItems": len(sites["contextual"])}
    if sites["contextual"]:
        metadata["items"] = {"enum": sites["contextual"]}
    form = {"anyOf": [state_proposal._object({
        "decision": {"enum": ["bind"]}, "scopes": state_proposal._object(scopes),
        "metadata": metadata,
    }), state_proposal._object({"decision": {"enum": ["open", "outside"]}, "reason": state_proposal._TEXT})]}
    sheet = {"instructions": (
        "Assign the exact source lines supporting each public operation or initial behavior. "
        "A clause may support several scopes. Resolve references using the surrounding prose and declarations. "
        "Mark only non-behavioral context as metadata. Answer open if the source cannot be scoped. "
        "This question asks for source locations, without choosing behavior or Python."
    ), "supplied_intent": prose, "declarations": signatures, "potential_source_sites": sites}
    answer = ask(sheet, form)
    if answer["decision"] != "bind":
        return None
    assigned = {line for values in answer["scopes"].values() for line in values}
    metadata = set(answer["metadata"])
    required = {row["line"] for row in catalog["clauses"] if row["required"]}
    all_lines = {row["line"] for row in catalog["clauses"]}
    if assigned & metadata or assigned | metadata != all_lines or not required <= assigned:
        return None
    if any(len(set(lines)) != len(lines) for lines in answer["scopes"].values()) or len(metadata) != len(answer["metadata"]):
        return None
    return answer


def _requirement_scopes(signatures, catalog, intake, ask):
    sites = intake["source_sites"]
    loci = {scope: [] for scope in sites["linked"]}
    rows = {row["line"]: row for row in catalog["clauses"]}
    contexts = []
    undecided = []
    for line, row in rows.items():
        explicit = [scope for scope, lines in sites["linked"].items() if line in lines]
        if len(explicit) == 1:
            loci[explicit[0]].append(line)
        else:
            undecided.append((line, row, explicit))
    if len(undecided) > 8:
        return None
    operations = {"creation" if scope == "__init__" else scope: scope for scope in loci}
    for line, row, explicit in undecided:
        options = [key for key, scope in operations.items() if scope in explicit or not explicit]
        if not explicit and loci["__init__"] and len(options) > 1:
            options.remove("creation")
        if len(options) == 1:
            loci[operations[options[0]]].append(line)
            continue
        choices = [state_proposal._object({"decision": {"enum": ["bind"]},
                                         "operations": {"type": "array", "minItems": 1, "maxItems": len(options),
                                                        "items": {"enum": options}}}),
                   state_proposal._object({"decision": {"enum": ["open"]}, "reason": state_proposal._TEXT})]
        if not row["required"]:
            choices.append(state_proposal._object({"decision": {"enum": ["context"]}}))
        sheet = {"instructions": (
            "Which public operation does this customer's requirement describe? Choose its name. "
            "Choose several names only if the wording states a requirement for each. "
            "Choose context for background without a requirement, or open if you cannot tell."
        ), "requirement": {"id": f"R{line}", "text": row["text"]},
            "customer_request": {f"R{n}": prior["text"] for n, prior in rows.items()},
            "public_operations": {name: list(receiver_keyed._signature(signatures, scope)[0])
                                  for name, scope in operations.items() if name in options and scope != "__init__"}}
        if "creation" in options:
            sheet["public_operations"]["creation"] = []
        answer = ask(sheet, {"anyOf": choices})
        if answer["decision"] == "open":
            return None
        if answer["decision"] == "context":
            contexts.append(line)
        else:
            names = answer["operations"]
            if len(set(names)) != len(names):
                return None
            for name in names:
                loci[operations[name]].append(line)
    if any(not 0 < len(lines) <= 8 for lines in loci.values()):
        return None
    return {"scopes": {name: sorted(lines) for name, lines in loci.items()}, "metadata": contexts}


def _basis_correction(prose, signatures, catalog, public, citations, ask, *, named):
    _, returned = receiver_keyed._signature(signatures, public["call"]["method"])
    kind = {"None": "null", "null": "null", "bool": "boolean", "int": "integer", "str": "string"}[returned]
    fields = {
        "decision": {"enum": ["correct"]},
        "expected": {"anyOf": [state_proposal._object({"return": {"type": kind}}),
                               state_proposal._object({"raises": {"type": "string", "maxLength": 80}})]},
    }
    if not named:
        fields["line"] = {"enum": sorted(citations)}
    form = {"anyOf": [state_proposal._object(fields),
                      state_proposal._object({"decision": {"enum": ["open"]}, "reason": state_proposal._TEXT})]}
    sheet = {"instructions": (
        "You reported that the choices missed a definite outcome. Give the exact result of this one public call "
        "and cite its source line. Answer open if a choice or a prerequisite remains unsettled."
    ), "supplied_intent": prose, "public_question": public, "source_sites": sorted(citations)}
    if named:
        sheet["instructions"] = ("Which exact result does the customer's request require for this public call? "
                                 "Choose open if any result or prerequisite is uncertain.")
        sheet.pop("source_sites")
        sheet["customer_requirements"] = _customer_requirements(catalog, citations)
    answer = ask(sheet, form)
    return answer["expected"] if answer["decision"] == "correct" else None


def _read_public_distinction(prose, signatures, catalog, candidates, question, ask, *, correction, strict=False, named=False):
    choices = question["choices"]
    example = candidates[next(iter(candidates))]["proposal"]
    scopes = {step["method"] for step in [*question["prefix"], question["call"]]}
    citations = {line for name in scopes for branch in example["operations"][name] for line in branch["lines"]}
    public = {"prefix": question["prefix"], "call": question["call"],
              "choices": {name: item["expected"] for name, item in choices.items()}}
    if question.get("dependent_prefix"):
        public["candidate_agreement"] = "The proposed laws agree on the last setup call. Its result is hypothetical."
    sheet = {"instructions": (
        "Which result does the original brief require on this exact public sequence? "
        "Choose its ID and cite a supporting source line. Answer open if the result is unsettled. "
        "Answer outside if the source gives a definite result missing from these choices."
    ), "supplied_intent": prose, "public_question": public, "source_sites": sorted(citations)}
    if named:
        sheet["instructions"] = ("Which result does the customer's request require on this exact public sequence? "
                                 "Choose its ID, open if uncertain, or outside if the request clearly gives a different result.")
        sheet.pop("source_sites")
        sheet["customer_requirements"] = _customer_requirements(catalog, citations)
    answer = ask(sheet, _basis_form(choices, citations, named=named))
    if answer["decision"] == "outside" and correction:
        corrected = _basis_correction(prose, signatures, catalog, public, citations, ask, named=named)
        if corrected is None:
            return None
        match = next((name for name, item in choices.items() if receiver_intake._wire(item["expected"]) ==
                      receiver_intake._wire(corrected)), None)
        if match is None:
            return None
        selected = match
    elif answer["decision"] != "choose" or strict and not named and len(set(answer["lines"])) != len(answer["lines"]):
        return None
    else:
        selected = answer["choice"]
    return choices[selected]["members"], public, answer, selected


def _basis_pick(prose, signatures, catalog, intake, ask, histories=()):
    """Use one public distinction, then read an exact remaining realization."""
    if intake.get("source_attribution_needed"):
        attribution = (_requirement_scopes(signatures, catalog, intake, ask) if intake["format"] == receiver_basis.CURRENT
                       else _basis_sources(prose, signatures, catalog, intake, ask))
        if attribution is None:
            return None
        intake = receiver_basis.reconsider(catalog, signatures, histories, attribution=attribution, policy=intake["format"])
    candidates = intake["candidates"]
    if not candidates:
        return None
    remaining = list(candidates)
    named = intake["format"] == receiver_basis.CURRENT
    if question := intake.get("question"):
        read = _read_public_distinction(prose, signatures, catalog, candidates, question, ask,
                                        correction=bool(intake.get("dimensions") or intake.get("unexamined")),
                                        strict=intake["format"] != receiver_basis.FORMAT, named=named)
        if read is None:
            return None
        remaining, public, answer, selected = read
        if refined := question.get("refinements", {}).get(selected):
            read = _read_public_distinction(prose, signatures, catalog, candidates, refined, ask,
                                            correction=True, strict=True, named=named)
            if read is None:
                return None
            remaining, public, answer, _ = read
        if len(remaining) == 1:
            return candidates[remaining[0]]["proposal"]
    choices = {f"program:{i}": candidates[token]["proposal"] for i, token in enumerate(remaining, 1)}
    readings = {}
    distinct = set()
    for key, proposal in choices.items():
        reading = _public_reading(proposal, legacy=intake["format"] == receiver_basis.FORMAT)
        token = semantic_contract._digest(reading)
        if token not in distinct:
            readings[key] = reading
            distinct.add(token)
    choices = {key: choices[key] for key in readings}
    sites = [{"line": row["line"], "method": row["method"], "text": row["text"]} for row in catalog["clauses"]]
    sheet = {"instructions": (
        "Which reading states what a caller can expect? Match the starting behavior and each method against the "
        "original prose. A reading describes what later calls can observe. A choice never specifies Python storage. "
        "When a method performs no update, this refers to that call only. It still reads the result of earlier updates. "
        "The checker already confirmed agreement with each exact worked example. "
        "Choose its ID and cite the supporting lines. Answer open if the prose leaves the behavior unsettled, "
        "or outside if it states a different behavior from every listed choice."
    ), "supplied_intent": prose, "declarations": signatures, "source_sites": sites,
        "program_choices": readings, "bounded_search": intake["capped"]}
    if intake["format"] != receiver_basis.FORMAT:
        sheet["given_histories"] = histories
        if intake.get("question"):
            sheet["source_question_reading"] = {"question": public, "answer": answer}
    citations = {row["line"] for row in sites}
    if named:
        sheet["instructions"] = ("Which reading states what a caller can expect under the customer's requirements? "
                                 "Check the starting behavior and each operation. Choose the ID, open if uncertain, "
                                 "or outside if the request clearly states different behavior.")
        sheet.pop("source_sites")
        sheet.pop("declarations")
        sheet["customer_requirements"] = _customer_requirements(catalog, citations)
        sheet["public_operations"] = {method: list(receiver_keyed._signature(signatures, method)[0])
                                      for method in signatures if not method.startswith("_")}
    answer = ask(sheet, _basis_form(choices, citations, named=named))
    if answer["decision"] != "choose" or not named and len(set(answer["lines"])) != len(answer["lines"]):
        return None
    return choices[answer["choice"]]


def _review_form(semantics):
    rows = [f"history:{n}:{i}" for n, history in enumerate(semantics["histories"])
            for i, step in enumerate(history["steps"]) if "expect" in step]
    if not rows:
        return state_proposal._REVIEW
    scalar = {"anyOf": [{"type": kind} for kind in ("null", "boolean", "integer", "string")]}
    return {"anyOf": [state_proposal._REVIEW, state_proposal._object({
        "decision": {"enum": ["dissent"]}, "reason": state_proposal._TEXT,
        "example": state_proposal._object({"row": {"enum": rows}, "expected": {"anyOf": [
            state_proposal._object({"return": scalar}),
            state_proposal._object({"raises": {"type": "string", "minLength": 1, "maxLength": 80}}),
        ]}}),
    })]}


def _native_trial_form(signatures, source_lines):
    """Use the native bounded public-call vocabulary on the declared methods."""
    wire = receiver_coverage_recipe
    outcome = {"anyOf": [
        wire._record({"return": wire._VALUE}),
        wire._record({"raises": {"type": "string", "minLength": 1, "maxLength": 80}}),
    ]}
    forms = []
    for method, header in signatures.items():
        if method.startswith("_"):
            continue
        params = list(state_contract._signature(method, header).parameters.values())[1:]
        positional = [p for p in params if p.kind in (p.POSITIONAL_ONLY, p.POSITIONAL_OR_KEYWORD)]
        required_args = sum(p.kind == p.POSITIONAL_ONLY and p.default is p.empty for p in positional)
        keywords = [p for p in params if p.kind in (p.KEYWORD_ONLY, p.POSITIONAL_OR_KEYWORD)]
        required_kwargs = {p.name: wire._VALUE for p in keywords if p.kind == p.KEYWORD_ONLY and p.default is p.empty}
        kwargs = {**wire._record(required_kwargs), "properties": {p.name: wire._VALUE for p in keywords}}
        required = {"method": {"enum": [method]}, "args": wire._array(wire._VALUE, len(positional), required_args),
                    "source_lines": source_lines}
        if required_kwargs:
            required["kwargs"] = kwargs
        forms.append(wire._record(required, **({} if required_kwargs else {"kwargs": kwargs}), expect=outcome))
    return wire._record({"steps": wire._array({"anyOf": forms}, 12, 1)})


def _sourced_review_form(semantics, catalog, signatures, prose, protocol=None):
    lines = {"type": "array", "minItems": 1, "maxItems": 8,
             "items": {"enum": [row["line"] for row in catalog["clauses"]]}}
    if protocol not in (None, SOURCE_TRIAL_PROTOCOL):
        raise ValueError("Unknown receiver source trial protocol")
    trace = (_native_trial_form(signatures, lines) if protocol else
             state_proposal._form(signatures, prose.splitlines())["anyOf"][0]["properties"]["histories"]["items"])
    return {"anyOf": [_review_form(semantics), *(state_proposal._object({
        "decision": {"enum": ["dissent"]}, "reason": state_proposal._TEXT,
        "finding": state_proposal._object({"lines": lines, **fields}),
    }) for fields in ({}, {"trace": trace}))]}


def _source_review_sheet(sheet, typed, *, protocol=None, signatures=None):
    if not typed:
        return sheet
    reviewed = {**sheet, "instructions": sheet["instructions"] + (
        " For a correctable mismatch, return a finding with the exact source line numbers and, when useful, "
        "one bounded hypothetical trace on declared operations. The trace is a proposed distinction. "
        "An expected result on that trace needs the cited original authority."
    )}
    if protocol:
        reviewed["trial_protocol"] = protocol
        reviewed["declarations"] = signatures
        reviewed["instructions"] += (
            " A proposed trace starts on the program's nullary constructor. Supply no constructor field. "
            "Each step uses args as a JSON array, optional kwargs as an object of declared keyword arguments, "
            "and optional expect with one return or raises. Use source_lines from the quoted request."
        )
    return reviewed


def _trial_history(prose, signatures, trace, protocol):
    if protocol:
        histories = receiver_source_revision.native_trial_histories(trace, prose.splitlines())
    else:
        histories, _ = state_proposal._translate([trace], prose.splitlines())
    return state_contract.derive("", signatures, histories, allow_single=True)


def _source_review_finding(prose, signatures, catalog, proposal, authority, *, protocol=None):
    """Attribute dissent to exact source and optionally compare its proposed trial."""
    if authority["decision"] != "dissent" or authority["independence"] != "known":
        return None
    rows = {row["line"]: row for row in catalog["clauses"]}
    reading = authority.get("finding", {})
    numbers = reading.get("lines")
    if numbers is None:
        cited = {int(number) for number in re.findall(r"\bR([0-9]+)\b", authority["reason"])}
        numbers = [number for number, row in rows.items() if number in cited
                   or row["text"].strip() and row["text"].strip() in authority["reason"]]
    if not numbers or len(set(numbers)) != len(numbers) or not set(numbers) <= rows.keys():
        return None
    source = [{"line": n, "text": rows[n]["text"]} for n in numbers]
    finding = {"standing": "independent_source_dissent", "source": source, "reason": authority["reason"],
               "reviewer": authority["confirmer"], "rejected_proposal": semantic_contract._digest(proposal)}
    if "trace" not in reading:
        return finding
    trial = {"standing": "proposed_only", "proposal": reading["trace"]}
    if protocol:
        trial["protocol"] = protocol
    try:
        seated = _trial_history(prose, signatures, trial["proposal"], protocol)
        if seated["outcome"] == "ready":
            program, _ = receiver_program._normalize(proposal, catalog, signatures)
            trial["comparison"] = receiver_intake.replay(
                program, signatures, seated["histories"], literal_defaults=protocol is not None and protocol == SOURCE_TRIAL_PROTOCOL,
            )
        else:
            trial["unavailable"] = seated["code"]
    except (KeyError, TypeError, ValueError, state_contract._Refused) as error:
        trial["unavailable"] = str(error)
    return {**finding, "trial": trial}


def _source_revision_review(sheet, form, finding, comparison, protocol):
    """Bind a fresh confirmation to the disputed point and its cited original clauses."""
    scope = None
    if comparison["standing"] == "distinguishes":
        scope = {"row": comparison["row"], "source_lines": [clause["line"] for clause in comparison["source"]],
                 "outcome": comparison["revised_outcome"]}
    elif comparison["direct_source"]:
        scope = {"basis": "direct_source", "source_lines": [
            change["clause"]["line"] for change in comparison["direct_source"]
        ]}
    negative_review = state_proposal._object({"decision": {"enum": ["dissent", "abstain"]},
                                             "reason": state_proposal._TEXT})
    branches = [negative_review, *form["anyOf"][1:]]
    if scope is not None:
        branches.append(state_proposal._object({
            "decision": {"enum": ["confirm"]}, "reason": state_proposal._TEXT,
            "source_resolution": state_proposal._object({key: {"enum": [value]} for key, value in scope.items()}),
        }))
    return {**sheet, "source_revision": {"protocol": protocol, "finding": finding,
                                         "comparison": comparison, "review_scope": scope},
            "instructions": sheet["instructions"] + (
                " Review the original cited clauses and the precise point of dissent. Predictions and any proposed "
                "expected result are hypothetical. When review_scope names a row, check that the cited original "
                "text warrants the revised outcome on that prefix. When its basis is direct_source, the comparison "
                "did not supply a scoped separator. Confirm only if the cited wording itself warrants the changed "
                "reading. Explain how the original wording resolves the cited dissent and copy review_scope "
                "into source_resolution for confirmation. "
                "Dissent or abstain if the clause does not warrant the proposed resolution."
            )}, {"anyOf": branches}


def _source_revision_sheet(prose, signatures, catalog, semantics, proposal, finding, *, protocol=None):
    sheet = {"instructions": (
        "Revise this reviewed source hypothesis against the original requirements. Preserve the given public outcomes. "
        "Use the compiler-checked operand form. The cited dissent is a source question. Any proposed trace and its "
        "comparison describe the rejected hypothesis and confer no intended outcome by themselves. "
        "Abstain if the cited distinction cannot be represented."
    ), "supplied_intent": prose, "declarations": signatures, "catalog": catalog,
        "literal_histories": semantics["histories"], "rejected_hypothesis": proposal, "source_finding": finding}
    if protocol:
        sheet["revision_protocol"] = protocol
        sheet["instructions"] += (
            " The compiler will compare the two readings on the same legal prefix before the fresh review. "
            "Correct the source relation that caused the discrepancy and keep the other supported clauses."
        )
    if protocol in _SCOPED_CITATION_PROTOCOLS:
        sheet["instructions"] += (
            " Cite source lines only within each constructor or method's allowed scope. "
            "List each applicable citation once."
        )
    return sheet


def _source_revision_form(catalog, signatures, semantics, protocol):
    evidence = receiver_intake.evidence(signatures, semantics["histories"])
    if protocol not in _SCOPED_CITATION_PROTOCOLS:
        return _schema(catalog, signatures, evidence, sourced_guards=True, typed_references=True)
    binding = receiver_program.form(catalog, signatures, evidence, sourced_guards=True, typed_references=True,
                                    scoped_citations=True)
    abstain = state_proposal._object({"decision": {"enum": ["abstain"]}, "reason": state_proposal._TEXT})
    return {"anyOf": [binding, abstain]}


def _revision_author_matches(author, sheet, form, proposal):
    if not (_record_attests(author, "receiver_roles_revise_source", author["identity"], proposal)
            and local_calls.matches(proposal, form)):
        return False
    if sheet.get("revision_protocol") in _SCOPED_CITATION_PROTOCOLS:
        return local_calls.matches_request(author, json.dumps(sheet, ensure_ascii=False), form)
    return (semantic_contract._wire(author["request"]["payload"]["format"]["properties"]["answer"])
            == semantic_contract._wire(form) and _request_contains(author, sheet))


def _revision_reading(reply, protocol):
    if protocol not in _SCOPED_CITATION_PROTOCOLS or reply["decision"] != "program":
        return reply

    def cited(row):
        return {**row, "lines": list(dict.fromkeys(row["lines"]))}

    return {**reply, "state": cited(reply["state"]), "operations": {
        method: [cited(row) for row in branches] for method, branches in reply["operations"].items()
    }}


def outstanding_source_finding(receipt):
    """Preserve the rejected reading for another source instrument without granting authority."""
    revision = receipt.get("source_revision")
    if revision is None or receipt["code"] == _NS + "ready":
        return None
    result = {"rejected_hypothesis": revision["prior"]["proposal"], "source_finding": revision["finding"],
              "revision_standing": receipt["code"], "remaining": receipt.get("remaining_source_finding")}
    if revision.get("protocol"):
        result["revision_comparison"] = revision.get("comparison")
    if inquiry := revision.get("inquiry"):
        question = inquiry["search"]["question"]
        result["prospective_question"] = {
            "standing": inquiry["decision"]["standing"], "question": question,
            "answer": inquiry["decision"].get("answer"),
        }
    return result


def reconstruct_outstanding_finding(prose, signatures, catalog, semantics, receipt):
    try:
        revision = receipt["source_revision"]
        if type(revision["before_calls"]) is not int or not 1 <= revision["before_calls"] < len(receipt["calls"]):
            return None
        prior = {**revision["prior"], "calls": receipt["calls"][:revision["before_calls"]]}
        finding = reconstruct(prose, signatures, catalog, semantics, prior, _dissent=True,
                              _exact_source_wires=_has_prospective_cuts(revision))
        if finding is None or semantic_contract._wire(finding) != semantic_contract._wire(revision["finding"]):
            return None
        if "protocol" in revision:
            if revision["protocol"] not in (*_SCOPED_CITATION_PROTOCOLS, _LEGACY_SOURCE_REVISION_PROTOCOL):
                return None
            if not _reconstruct_open_revision(prose, signatures, catalog, semantics, receipt, finding):
                return None
        return outstanding_source_finding(receipt)
    except (KeyError, TypeError, ValueError):
        return None
    return None


def _reconstruct_open_revision(prose, signatures, catalog, semantics, receipt, finding):
    revision = receipt["source_revision"]
    calls = receipt["calls"][revision["before_calls"]:]
    author, *reviews = calls
    protocol = revision["protocol"]
    form = _source_revision_form(catalog, signatures, semantics, protocol)
    original = revision["prior"]["proposal"]
    request = _source_revision_sheet(prose, signatures, catalog, semantics, original, finding, protocol=protocol)
    if author["outcome"] != "admitted":
        # The transport produced no admissible reading. Its raw records are
        # checked by the archive verifier, and it supplies no authority.
        return (not reviews and receipt["code"] == _NS + "refused" and "comparison" not in revision
                and author["operation"] == "receiver_roles_revise_source"
                and (protocol not in _SCOPED_CITATION_PROTOCOLS
                     or "request" not in author and author["outcome"] == "error"
                     or local_calls.matches_request(author, json.dumps(request, ensure_ascii=False), form)))
    if not _revision_author_matches(author, request, form, author["value"]):
        return False
    revised = _revision_reading(author["value"], protocol)
    if _prospective_needed(protocol, finding, original, revised, author):
        return _reconstruct_prospective(prose, signatures, catalog, semantics, receipt, finding, original, reviews)
    if "inquiry" in revision:
        return False
    if not _eligible_revision(finding, original, revised, author):
        return (not reviews and "comparison" not in revision and receipt["code"] == _NS + "review_open"
                and semantic_contract._wire(receipt["detail"]) == semantic_contract._wire(
                    {"finding": finding, "revision": revised},
                ))
    if semantic_contract._wire(receipt["proposal"]) != semantic_contract._wire(revised):
        return False
    try:
        program, _ = receiver_program._normalize(revised, catalog, signatures)
    except (KeyError, TypeError, ValueError, state_contract._Refused) as error:
        return (not reviews and "comparison" not in revision and receipt["code"] == _NS + "refused"
                and receipt["detail"] == str(error))
    audit = receiver_intake.replay(program, signatures, semantics["histories"])
    if semantic_contract._wire(audit) != semantic_contract._wire(receipt["example_check"]):
        return False
    if any(row["standing"] != "consistent" for row in audit):
        return (not reviews and "comparison" not in revision and receipt["code"] == _NS + "example_open"
                and semantic_contract._wire(audit) == semantic_contract._wire(receipt["detail"]))
    comparison = receiver_source_revision.compare(
        prose, signatures, catalog, finding, original, revised, legacy=protocol == _LEGACY_SOURCE_REVISION_PROTOCOL,
    )
    if semantic_contract._wire(comparison) != semantic_contract._wire(revision["comparison"]):
        return False
    if len(reviews) != 1:
        return False
    reviewer, = reviews
    sheet, review_form = _revision_review_request(prose, signatures, catalog, semantics, receipt, audit)
    if not _revision_review_request_matches(reviewer, sheet, review_form, protocol):
        return False
    if reviewer["outcome"] != "admitted":
        return receipt["code"] == _NS + "refused" and "remaining_source_finding" not in receipt
    authority = _review_authority(author, reviewer, sheet)
    remaining = _source_review_finding(prose, signatures, catalog, revised, authority,
                                       protocol=receipt.get("source_trial_protocol"))
    if (semantic_contract._wire(authority) != semantic_contract._wire(receipt["authority"])
            or not _record_attests(reviewer, "receiver_roles_review", authority["confirmer"], reviewer["value"])
            or not local_calls.matches(reviewer["value"], review_form)
            or semantic_contract._wire(remaining) != semantic_contract._wire(receipt.get("remaining_source_finding"))):
        return False
    if _review_confirmed(authority, receipt["calls"][:-2], reviewer):
        plan = _ground(prose, signatures, catalog, revised, authority, semantics)
        return (plan["code"] != "receiver_keyed:ready" and receipt["code"] == _NS + "grounding_open"
                and semantic_contract._wire(plan) == semantic_contract._wire(receipt["detail"]))
    return (receipt["code"] == _NS + "review_open"
            and semantic_contract._wire(authority) == semantic_contract._wire(receipt["detail"]))


def _counterexample(value, audit):
    example = value.get("example")
    if example is None:
        return None
    row = next((item for item in audit if item.get("row") == example["row"]), None)
    if not row or semantic_contract._wire(row.get("expected")) != semantic_contract._wire(example["expected"]):
        return {"standing": "unattested", "claim": example, "given": row}
    return {"standing": "attested" if row["standing"] == "contradicted" else "agrees_with_program",
            "claim": example, "given": row}


def _literal_recheck(sheet, counterexample, prior):
    return {**sheet, "instructions": (
        sheet["instructions"] + " A prior review claimed a discrepancy about a worked example. "
        "Recheck the original wording and documented expectation; that record remains the given evidence."
    ), "previous_review": {"identity": prior, "counterexample": counterexample}}


def _record_attests(call, operation, identity, value):
    answer = state_binding_authoring.load_json(call["records"]["records"][-1]["content"])
    return (
        call["operation"] == operation and call["outcome"] == "admitted" and call["identity"] == identity
        and semantic_contract._wire(call["value"]) == semantic_contract._wire(value)
        and semantic_contract._wire(answer) == semantic_contract._wire({"answer": value})
    )


def _reconstruct_basis(prose, signatures, catalog, histories, receipt, calls, authority):
    recorded = receipt["basis_intake"]
    basis = receiver_basis.reconsider(catalog, signatures, histories, legacy=recorded["format"] == receiver_basis.FORMAT,
                                     policy=recorded["format"])
    if semantic_contract._wire(basis) != semantic_contract._wire(recorded):
        raise ValueError("Unattested receiver basis.")
    if not calls:
        if basis["standing"] in {"outside_basis", "no_survivor"} or (
            basis["standing"] == "source_sites_open" and not basis.get("source_attribution_needed")
        ):
            return None, "outside"
        raise ValueError("Missing receiver basis calls.")
    remaining = iter(calls)

    def ask(sheet, form):
        call = next(remaining)
        value = call["value"]
        if (not local_calls.matches(value, form)
                or not _record_attests(call, "receiver_basis_choice", call["identity"], value)
                or not _request_contains(call, sheet)
                or premises.independence(call["identity"], authority["confirmer"]) != "known"):
            raise ValueError("Unattested receiver basis choice.")
        return value

    chosen = _basis_pick(prose, signatures, catalog, basis, ask, histories)
    if next(remaining, None) is not None:
        raise ValueError("Unexpected receiver basis calls.")
    last = calls[-1]["value"]["decision"]
    return chosen, "choose" if chosen is not None else "outside" if last == "correct" else last


def _draft_correction(prose, signatures, catalog, histories, proposal, finding):
    """Project an invalid source-role draft and the compiler refusal for one reread."""
    return {
        "instructions": (
            "Reread these exact receiver requirements. The earlier role program failed the compiler. "
            "Correct the cited state shape, guards, effects and outcomes in the same form, or abstain. "
            "A keyed state keeps independent keys. Read the selected key before erasing it when the "
            "return names its prior value. Use only exact types permitted by the declared signature. "
            "Keep each action's return and subsequent state effect separate. Invent neither requirements "
            "nor Python code."
        ),
        "supplied_intent": prose, "declarations": signatures, "catalog": catalog,
        "literal_histories": histories, "draft": proposal, "compiler": finding,
    }


def reconstruct(prose, signatures, catalog, semantics, receipt, *, _dissent=False, _exact_source_wires=False):
    """Recompile a reviewed binder on its exact source, independent of Python results."""
    if "public_history" in receipt:
        basis = receiver_basis.reconsider(catalog, signatures, semantics["histories"])
        if not _eligible_history(catalog, basis) or semantic_contract._wire(basis) != semantic_contract._wire(receipt.get("basis_intake")):
            return None
        public_calls = receipt["public_history"]["calls"]
        if semantic_contract._wire(public_calls) != semantic_contract._wire(receipt["calls"][:len(public_calls)]):
            return None
        plan = receiver_history.reconstruct(prose, signatures, semantics, basis, receipt["public_history"], catalog)
        if not plan:
            return None
        attached = receiver_keyed.attach(plan, semantics, signatures)
        narrowed = _public_survivors(basis, catalog, signatures, attached["semantics"])
        if narrowed != receipt.get("public_survivors"):
            return None
        completion = receipt.get("public_completion")
        if not completion:
            return plan
        if semantic_contract._wire(completion["calls"]) != semantic_contract._wire(receipt["calls"][len(public_calls):]):
            return None
        complete = reconstruct(prose, signatures, catalog, attached["semantics"], completion)
        return _combined_history(plan, complete, semantics, signatures) if complete else None
    if "guard_clause" in receipt:
        catalog = _guard_catalog(catalog, signatures)
        if catalog is None or catalog["clauses"][0]["line"] != receipt["guard_clause"]:
            return None
    if "source_revision" in receipt:
        return _reconstruct_source_revision(prose, signatures, catalog, semantics, receipt)
    try:
        authority, proposal = receipt["authority"], receipt["proposal"]
        calls = iter(receipt["calls"])
        basis_calls = []
        author_call = next(calls)
        while author_call["operation"] == "receiver_basis_choice":
            basis_calls.append(author_call)
            author_call = next(calls)
        tail = list(calls)
        if _exact_source_wires and not receipt.get("typed_program_form"):
            return None
        if receipt.get("typed_program_form"):
            evidence = receiver_intake.evidence(signatures, semantics["histories"])
            expected_form = _schema(catalog, signatures, evidence, sourced_guards=True, typed_references=True)
            program_calls = [author_call, *(call for call in tail if call["operation"] == "receiver_roles_revise")]
            if not all(local_calls.matches(call["value"], expected_form) and
                       semantic_contract._wire(call["request"]["payload"]["format"]["properties"]["answer"])
                       == semantic_contract._wire(expected_form) for call in program_calls):
                return None
            if (_exact_source_wires and author_call["operation"] == "receiver_roles_propose"
                    and not _source_request_matches(author_call, _program_proposal_sheet(
                        signatures, catalog, semantics, evidence,
                    ), expected_form, exact=True)):
                return None
        correction_call = None
        if tail and tail[0]["operation"] == "receiver_roles_revise":
            correction_call = tail.pop(0)
            original = author_call["value"]
            finding = receiver_intake.analyze(original, catalog, signatures, semantics["histories"])
            if (not any(row["standing"] == "inadmissible" for row in finding["draft"])
                    or semantic_contract._wire(finding) != semantic_contract._wire(receipt.get("rejected_draft"))
                    or not _record_attests(author_call, "receiver_roles_propose", author_call["identity"], original)
                    or not _source_request_matches(correction_call, _draft_correction(
                        prose, signatures, catalog, semantics["histories"], original, finding,
                    ), expected_form if _exact_source_wires else None, exact=_exact_source_wires)
                    or premises.independence(author_call["identity"], authority["confirmer"]) != "known"):
                return None
            author_call = correction_call
        if author_call["operation"] == "receiver_roles_review":
            tail.insert(0, author_call)
            author_call = basis_calls[0]
        *intermediate, review_call = tail
        original = author_call["value"]
        intake = receipt.get("intake")
        basis = receipt.get("basis_intake")
        first_review = intermediate.pop() if intermediate and intermediate[-1]["operation"] == "receiver_roles_review" else None
        admitted_basis = False
        if basis is not None:
            checked, disposition = _reconstruct_basis(prose, signatures, catalog, semantics["histories"],
                                                       receipt, basis_calls, authority)
            admitted_basis = disposition == "choose"
            if admitted_basis and (intermediate or semantic_contract._wire(checked) != semantic_contract._wire(proposal)
                                   or semantic_contract._wire(author_call["identity"]) != semantic_contract._wire(authority["author"])):
                return None
            if not admitted_basis and disposition != "outside":
                return None
        elif basis_calls:
            return None
        if not admitted_basis and intake is not None:
            checked = receiver_intake.analyze(original, catalog, signatures, semantics["histories"])
            if semantic_contract._wire(checked) != semantic_contract._wire(intake):
                return None
            if intermediate:
                choice_call, = intermediate
                posed = _source_question(prose, catalog, checked)
                if posed is None:
                    return None
                question, form, choices = posed
                value = choice_call["value"]
                if (not local_calls.matches(value, form)
                        or not _record_attests(choice_call, "receiver_roles_source_choice", choice_call["identity"], value)
                        or not _source_request_matches(choice_call, question, form, exact=_exact_source_wires)
                        or premises.independence(choice_call["identity"], authority["confirmer"]) != "known"
                        or semantic_contract._wire(_pick(checked, choices, value)) != semantic_contract._wire(proposal)):
                    return None
            elif semantic_contract._wire(original) != semantic_contract._wire(proposal):
                return None
        elif not admitted_basis and (intermediate or semantic_contract._wire(original) != semantic_contract._wire(proposal)):
            return None
        audit = receipt.get("example_check")
        if intake is not None or admitted_basis:
            program, _ = receiver_program._normalize(proposal, catalog, signatures)
            if semantic_contract._wire(receiver_intake.replay(program, signatures, semantics["histories"])) != semantic_contract._wire(audit):
                return None
        sheet = _sheet(prose, signatures, catalog, proposal, semantics, audit,
                       named_requirements=bool(basis and basis["format"] == receiver_basis.CURRENT))
        if not admitted_basis:
            _include_source_correction(sheet, basis_calls)
        typed_review = receipt.get("typed_program_form") and proposal["decision"] == "program"
        protocol = receipt.get("source_trial_protocol")
        sheet = _source_review_sheet(sheet, typed_review, protocol=protocol, signatures=signatures)
        review_form = _sourced_review_form(semantics, catalog, signatures, prose, protocol) if typed_review else None
        if first_review is not None:
            value = first_review["value"]
            counterexample = _counterexample(value, audit or [])
            if (value["decision"] != "dissent" or not counterexample or counterexample["standing"] == "attested"
                    or semantic_contract._wire(counterexample) != semantic_contract._wire(receipt.get("review_counterexample"))
                    or not _record_attests(first_review, "receiver_roles_review", first_review["identity"], value)
                    or not _source_request_matches(first_review, sheet, review_form, exact=_exact_source_wires)
                    or premises.independence(first_review["identity"], authority["confirmer"]) != "known"):
                return None
            sheet = _literal_recheck(sheet, counterexample, first_review["identity"])
        decision = "dissent" if _dissent else "confirm"
        code = "review_open" if _dissent else "ready"
        if (receipt["code"] != _NS + code or proposal["open"] or authority["decision"] != decision
                or premises.independence(authority["author"], authority["confirmer"]) != "known"
                or authority["sheet_sha256"] != _digest_sheet(sheet)
                or not admitted_basis and not _record_attests(
                    author_call, "receiver_roles_revise" if correction_call else "receiver_roles_propose",
                    authority["author"], original,
                )
                or not _record_attests(review_call, "receiver_roles_review", authority["confirmer"],
                                       {k: authority[k] for k in ("decision", "reason", "finding", "example") if k in authority})
                or not _source_request_matches(review_call, sheet, review_form, exact=_exact_source_wires)):
            return None
        if typed_review and semantic_contract._wire(
            review_call["request"]["payload"]["format"]["properties"]["answer"],
        ) != semantic_contract._wire(review_form):
            return None
        return _source_review_finding(prose, signatures, catalog, proposal, authority, protocol=protocol) if _dissent else _ground(
            prose, signatures, catalog, proposal, authority, semantics,
        )
    except (IndexError, KeyError, StopIteration, TypeError, ValueError, state_contract._Refused):
        return None


def _request_contains(call, sheet):
    return json.dumps(sheet, ensure_ascii=False) in call["request"]["payload"]["messages"][-1]["content"]


def _source_request_matches(call, sheet, form, *, exact):
    if exact:
        return local_calls.matches_request(call, json.dumps(sheet, ensure_ascii=False), form)
    return _request_contains(call, sheet)


def _request_matches(call, sheet, form):
    payload = call["request"]["payload"]
    return (payload["messages"][-1]["content"] == json.dumps(sheet, ensure_ascii=False)
            and semantic_contract._wire(payload["format"]["properties"]["answer"]) == semantic_contract._wire(form))


def _revision_review_request_matches(call, sheet, form, protocol):
    if protocol in _SCOPED_CITATION_PROTOCOLS:
        return local_calls.matches_request(call, json.dumps(sheet, ensure_ascii=False), form)
    return _request_matches(call, sheet, form)


def _revision_review_request(prose, signatures, catalog, semantics, receipt, audit):
    protocol = receipt.get("source_trial_protocol")
    sheet = _source_review_sheet(_sheet(
        prose, signatures, catalog, receipt["proposal"], semantics, audit,
        named_requirements=receipt.get("basis_intake", {}).get("format") == receiver_basis.CURRENT,
    ), True, protocol=protocol, signatures=signatures)
    form = _sourced_review_form(semantics, catalog, signatures, prose, protocol)
    revision = receipt["source_revision"]
    if revision.get("protocol"):
        return _source_revision_review(sheet, form, revision["finding"], revision["comparison"], revision["protocol"])
    return sheet, form


def _reconstruct_source_revision(prose, signatures, catalog, semantics, receipt):
    try:
        revision = receipt["source_revision"]
        if "inquiry" in revision:
            offset = revision["before_calls"]
            if (revision["protocol"] not in _PROSPECTIVE_PROTOCOLS or type(offset) is not int
                    or not 1 <= offset < len(receipt["calls"])):
                return None
            prior = {**revision["prior"], "calls": receipt["calls"][:offset]}
            finding = reconstruct(prose, signatures, catalog, semantics, prior, _dissent=True,
                                  _exact_source_wires=_has_prospective_cuts(revision))
            if (finding is not None and semantic_contract._wire(finding) == semantic_contract._wire(revision["finding"])
                    and _reconstruct_open_revision(prose, signatures, catalog, semantics, receipt, finding)):
                return receipt.get("plan")
            return None
        if type(revision["before_calls"]) is not int or revision["before_calls"] != len(receipt["calls"]) - 2:
            return None
        prior = {**revision["prior"], "calls": receipt["calls"][:-2]}
        protocol = receipt.get("source_trial_protocol")
        revision_protocol = revision.get("protocol")
        if protocol != prior.get("source_trial_protocol") or revision_protocol not in (
            None, _LEGACY_SOURCE_REVISION_PROTOCOL, *_SCOPED_CITATION_PROTOCOLS,
        ):
            return None
        finding = reconstruct(prose, signatures, catalog, semantics, prior, _dissent=True)
        if finding is None or semantic_contract._wire(finding) != semantic_contract._wire(revision["finding"]):
            return None
        author, reviewer = receipt["calls"][-2:]
        proposal, authority = receipt["proposal"], receipt["authority"]
        form = _source_revision_form(catalog, signatures, semantics, revision_protocol)
        if (receipt["code"] != _NS + "ready" or authority["decision"] != "confirm"
                or author["identity"] != authority["author"]
                or not _revision_author_matches(author, _source_revision_sheet(
                    prose, signatures, catalog, semantics, prior["proposal"], finding, protocol=revision_protocol,
                ), form, author["value"])
                or semantic_contract._wire(_revision_reading(author["value"], revision_protocol))
                != semantic_contract._wire(proposal)
                or not _eligible_revision(finding, prior["proposal"], proposal, author)):
            return None
        program, _ = receiver_program._normalize(proposal, catalog, signatures)
        audit = receiver_intake.replay(program, signatures, semantics["histories"])
        if (semantic_contract._wire(audit) != semantic_contract._wire(receipt["example_check"])
                or any(row["standing"] != "consistent" for row in audit)):
            return None
        if revision_protocol:
            comparison = receiver_source_revision.compare(
                prose, signatures, catalog, finding, prior["proposal"], proposal,
                legacy=revision_protocol == _LEGACY_SOURCE_REVISION_PROTOCOL,
            )
            if semantic_contract._wire(comparison) != semantic_contract._wire(revision["comparison"]):
                return None
        sheet, review_form = _revision_review_request(prose, signatures, catalog, semantics, receipt, audit)
        answer = {k: authority[k] for k in ("decision", "reason", "source_resolution") if k in authority}
        if (semantic_contract._wire(authority) != semantic_contract._wire(_review_authority(author, reviewer, sheet))
                or authority["independence"] != "known"
                or any(premises.independence(call["identity"], reviewer["identity"]) != "known"
                       for call in receipt["calls"][:-1])
                or not _record_attests(reviewer, "receiver_roles_review", authority["confirmer"], answer)
                or not local_calls.matches(answer, review_form)
                or not _revision_review_request_matches(reviewer, sheet, review_form, revision_protocol)):
            return None
        return _ground(prose, signatures, catalog, proposal, authority, semantics)
    except (IndexError, KeyError, TypeError, ValueError, state_contract._Refused):
        return None


def _include_source_correction(sheet, calls):
    if calls and calls[-1]["operation"] == "receiver_basis_choice" and calls[-1]["value"]["decision"] == "correct":
        call = calls[-1]
        question = json.loads(call["request"]["payload"]["messages"][-1]["content"])
        sheet["unrepresented_source_reading"] = {"public_question": question["public_question"],
                                                "proposed_result": call["value"]["expected"]}
        sheet["instructions"] += " Independently check the proposed result for the cited public sequence."


def _review_and_ground(prose, signatures, catalog, proposal, semantics, audit, receipt, model_key, chat, author, choosers,
                       *, allow_revision=True):
    calls = receipt["calls"]
    sheet = _sheet(prose, signatures, catalog, proposal, semantics, audit,
                   named_requirements=receipt.get("basis_intake", {}).get("format") == receiver_basis.CURRENT)
    if author.get("operation", "receiver_roles_propose") in {"receiver_roles_propose", "receiver_roles_revise"}:
        _include_source_correction(sheet, [call for call in choosers if call.get("operation") == "receiver_basis_choice"])
    typed = receipt.get("typed_program_form") and proposal["decision"] == "program"
    protocol = receipt.get("source_trial_protocol")
    sheet = _source_review_sheet(sheet, typed, protocol=protocol, signatures=signatures)
    review_form = (_sourced_review_form(semantics, catalog, signatures, prose, protocol) if typed else
                   _review_form(semantics) if audit is not None else state_proposal._REVIEW)
    revision = receipt.get("source_revision", {})
    if revision.get("protocol"):
        sheet, review_form = _source_revision_review(
            sheet, review_form, revision["finding"], revision["comparison"], revision["protocol"],
        )
    reviewer = receiver_semantic_authoring._call(calls, model_key, "receiver_roles_review", sheet, review_form, chat)
    if counterexample := _counterexample(reviewer["value"], audit or []):
        receipt["review_counterexample"] = counterexample
        if allow_revision and reviewer["value"]["decision"] == "dissent" and counterexample["standing"] != "attested":
            prior = reviewer["identity"]
            sheet = _literal_recheck(sheet, counterexample, prior)
            reviewer = receiver_semantic_authoring._call(
                calls, model_key, "receiver_roles_review", sheet, review_form, chat,
            )
            if premises.independence(prior, reviewer["identity"]) != "known":
                return {**receipt, "code": _NS + "review_open", "detail": "The recheck lacks an independent identity."}
    authority = _review_authority(author, reviewer, sheet)
    receipt["authority"] = authority
    if typed and (finding := _source_review_finding(
        prose, signatures, catalog, proposal, authority, protocol=protocol,
    )) is not None:
        if allow_revision:
            return _revise_source(prose, signatures, catalog, proposal, semantics, receipt, model_key, chat, finding)
        receipt["remaining_source_finding"] = finding
    if not _review_confirmed(authority, choosers, reviewer):
        return {**receipt, "code": _NS + "review_open", "detail": authority}
    plan = _ground(prose, signatures, catalog, proposal, authority, semantics)
    if plan["code"] != "receiver_keyed:ready":
        return {**receipt, "code": _NS + "grounding_open", "detail": plan}
    return {**receipt, "code": _NS + "ready", "plan": plan}


def _review_authority(author, reviewer, sheet):
    return {"author": author["identity"], "confirmer": reviewer["identity"],
            "independence": premises.independence(author["identity"], reviewer["identity"]),
            "sheet_sha256": _digest_sheet(sheet), **reviewer["value"]}


def _review_confirmed(authority, choosers, reviewer):
    return (authority["independence"] == "known" and authority["decision"] == "confirm"
            and all(premises.independence(call["identity"], reviewer["identity"]) == "known" for call in choosers))


def _eligible_revision(finding, original, revised, author):
    return (revised["decision"] == "program" and not revised["open"]
            and semantic_contract._wire(revised) != semantic_contract._wire(original)
            and premises.independence(finding["reviewer"], author["identity"]) == "known")


def _prospective_needed(protocol, finding, original, revised, author):
    return (protocol in _PROSPECTIVE_PROTOCOLS
            and semantic_contract._wire(revised) == semantic_contract._wire(original)
            and premises.independence(finding["reviewer"], author["identity"]) == "known")


def _has_prospective_cuts(revision):
    return revision.get("protocol") in {_EFFECT_SOURCE_REVISION_PROTOCOL, *_BUDGETED_EFFECT_PROTOCOLS} and "inquiry" in revision


def _prospective_result(prose, signatures, catalog, semantics, receipt, finding, original, ask):
    search = receiver_source_revision.prospective(signatures, catalog, semantics["histories"], finding, original)
    cutoff = receipt["source_revision"]["before_calls"] + 1
    reviewers = [call["identity"] for call in receipt["calls"][:cutoff]]

    def tracked(operation, sheet, form):
        call = ask(operation, sheet, form)
        readers.append(call["identity"])
        return call

    readers = []
    protocol = receipt["source_revision"]["protocol"]
    current = protocol in {_EFFECT_SOURCE_REVISION_PROTOCOL, *_BUDGETED_EFFECT_PROTOCOLS}
    read = receiver_history.prospective(
        prose, signatures, catalog, semantics, search, tracked, reviewers, deduplicate_citations=current,
    )
    inquiry = {"search": search, "decision": read}
    if current and read.get("plan"):
        basis = receiver_source_revision.effect_basis(signatures, catalog, original, search)
        if protocol in _BUDGETED_EFFECT_PROTOCOLS:
            inquiry["continuation"] = _continue_bound_effect(
                prose, signatures, catalog, semantics, tracked, reviewers, readers, read["plan"], basis,
                receipt["source_revision"]["continuation_budget"], typed_reading=protocol == _TYPED_EFFECT_PROTOCOL,
            )
        else:
            inquiry["continuation"] = _continue_effect(
                prose, signatures, catalog, semantics, tracked, reviewers, readers, read["plan"], basis,
            )
    return inquiry


def _continue_effect(prose, signatures, catalog, semantics, ask, reviewers, readers, first, basis):
    plans, rounds = [first], []
    while True:
        previous = plans[-1]
        # A confirmed continuation strictly extends the last ordered sequence.
        # The receiver program's finite depth bounds the number of approvals.
        semantics = receiver_keyed.attach(previous, semantics, signatures)["semantics"]
        index = len(semantics["histories"]) - 1
        anchor = {"history": index, "steps": len(semantics["histories"][index]["steps"])}
        search, basis = receiver_source_revision.effect(signatures, catalog, semantics["histories"], previous, basis)
        decision = receiver_history.prospective(
            prose, signatures, catalog, semantics, search, ask, [*reviewers, *readers],
            anchor=anchor, deduplicate_citations=True,
        )
        rounds.append({"search": search, "decision": decision})
        if "plan" not in decision:
            return {"rounds": rounds, "standing": decision["standing"],
                    "plan": receiver_history.combine_prospective(plans)}
        plans.append(decision["plan"])


def _continue_bound_effect(prose, signatures, catalog, semantics, ask, reviewers, readers, first, basis, budget, *,
                           typed_reading=False):
    if type(budget) is not int or not 0 <= budget <= 8:
        raise ValueError("Invalid receiver continuation question budget.")
    plans, rounds, work, calls = [first], [], 0, 0

    def finish(standing):
        return {"rounds": rounds, "standing": standing, "plan": receiver_history.combine_prospective(plans),
                "budget": {"questions": budget, "charged": work, "calls": calls, "call_limit": 2 * budget}}

    def charged(operation, sheet, form):
        nonlocal calls
        calls += 1
        return ask(operation, sheet, form)

    def read(experiment, anchor, adjudication=None):
        nonlocal work
        work += 1
        decision = receiver_history.prospective(
            prose, signatures, catalog, semantics, experiment, charged, [*reviewers, *readers],
            anchor=anchor, deduplicate_citations=True, bind_effect=True,
            typed_reading=typed_reading, adjudication=adjudication,
        )
        item = {"search": experiment, "decision": decision}
        rounds.append(item)
        if adjudication is not None:
            item["adjudication_of"] = semantic_contract._digest(experiment["question"]["dependency"]["context"])
        return item

    while True:
        previous = plans[-1]
        semantics = receiver_keyed.attach(previous, semantics, signatures, catalog=catalog)["semantics"]
        index = len(semantics["histories"]) - 1
        anchor = {"history": index, "steps": len(semantics["histories"][index]["steps"])}
        search, viable = receiver_source_revision.effect(
            signatures, catalog, semantics["histories"], previous, basis, scoped=True,
            typed_expectations=typed_reading,
        )
        choices = search["search"].get("alternatives", [])
        if not choices:
            rounds.append({"search": search, "decision": {"standing": search["standing"]}})
            return finish(search["standing"])
        if work >= budget:
            rounds.append({"search": search, "decision": {"standing": "question_budget_reached"}})
            return finish("question_budget_reached")
        undecided = []
        for choice in choices:
            if work >= budget:
                return finish("question_budget_reached")
            item = read({**search, "question": choice}, anchor)
            decision = item["decision"]
            if "plan" in decision:
                plans.append(decision["plan"])
                basis = viable
                break
            open_standings = receiver_effect_reading.OPEN if typed_reading else {"answer_open", "review_abstain"}
            if decision["standing"] not in open_standings:
                return finish(decision["standing"])
            item["excluded_experiment"] = semantic_contract._digest(choice["dependency"]["context"])
            undecided.append(item)
        else:
            if not typed_reading or not undecided:
                return finish("informative_questions_exhausted")
            if work >= budget:
                return finish("question_budget_reached")
            item = undecided[0]
            judgment = read(item["search"], anchor, adjudication=item["decision"])["decision"]
            if "plan" not in judgment:
                return finish(judgment["standing"])
            plans.append(judgment["plan"])
            basis = viable


def _prospective_plan(inquiry):
    return inquiry.get("continuation", inquiry["decision"]).get("plan")


def _prospective_coverage(catalog, signatures, semantics, plan, inquiry=None):
    attached = receiver_keyed.attach(plan, semantics, signatures, catalog=catalog)["semantics"]
    detail = {"unexamined_methods": receiver_basis.unexamined(signatures, attached["histories"]),
              "unreviewed": [row["line"] for row in catalog["clauses"]],
              "scope": "finite_prospective_history"}
    continuation = (inquiry or {}).get("continuation", {})
    if "budget" in continuation:
        detail["continuation"] = {"standing": continuation["standing"], "budget": continuation["budget"],
                                  "unsettled": [
                                      {"experiment": item["excluded_experiment"], "standing": item["decision"]["standing"]}
                                      for item in continuation["rounds"] if "excluded_experiment" in item
                                  ]}
    return {"code": "interface:receiver_source_coverage_open", "detail": detail}


class _UnattestedInquiry(RuntimeError):
    pass


def _reconstruct_prospective(prose, signatures, catalog, semantics, receipt, finding, original, recorded):
    calls = iter(recorded)

    def ask(operation, sheet, form):
        call = next(calls, {})
        if call.get("operation") != operation:
            raise _UnattestedInquiry
        if call.get("outcome") == "error" and "request" not in call:
            if (call.keys() != {"operation", "outcome", "reason", "exception"}
                    or type(call["reason"]) is not str or type(call["exception"]) is not str):
                raise _UnattestedInquiry
        elif not local_calls.matches_request(call, json.dumps(sheet, ensure_ascii=False), form):
            raise _UnattestedInquiry
        receiver_semantic_authoring._exact_answer(state_proposal._admitted(call), operation)
        if not local_calls.matches(call["value"], form):
            raise _UnattestedInquiry
        return call

    try:
        expected = _prospective_result(prose, signatures, catalog, semantics, receipt, finding, original, ask)
        if (next(calls, None) is not None
                or semantic_contract._wire(expected) != semantic_contract._wire(receipt["source_revision"]["inquiry"])):
            return False
        if plan := _prospective_plan(expected):
            recovery = _prospective_coverage(catalog, signatures, semantics, plan, expected)
            return (receipt["code"] == _NS + "ready"
                    and semantic_contract._wire(plan) == semantic_contract._wire(receipt["plan"])
                    and semantic_contract._wire(plan["authority"]) == semantic_contract._wire(receipt["authority"])
                    and semantic_contract._wire(recovery) == semantic_contract._wire(receipt["coverage_residual"]))
        return (receipt["code"] == _NS + "review_open"
                and semantic_contract._wire(receipt["detail"]) == semantic_contract._wire(expected["decision"]))
    except (KeyError, TypeError, ValueError, _UnattestedInquiry):
        return False


def _revise_source(prose, signatures, catalog, proposal, semantics, receipt, model_key, chat, finding):
    """Give a bounded source reread the rejected hypothesis and its attributed finding."""
    calls = receipt["calls"]
    previous = {**{k: v for k, v in receipt.items() if k != "calls"}, "code": _NS + "review_open"}
    receipt["source_revision"] = {"prior": previous, "finding": finding, "before_calls": len(calls)}
    if SOURCE_REVISION_PROTOCOL:
        receipt["source_revision"]["protocol"] = SOURCE_REVISION_PROTOCOL
    if SOURCE_REVISION_PROTOCOL in _BUDGETED_EFFECT_PROTOCOLS:
        receipt["source_revision"]["continuation_budget"] = receipt["continuation_budget"]
    form = _source_revision_form(catalog, signatures, semantics, SOURCE_REVISION_PROTOCOL)
    author = receiver_semantic_authoring._call(
        calls, model_key, "receiver_roles_revise_source",
        _source_revision_sheet(prose, signatures, catalog, semantics, proposal, finding,
                               protocol=SOURCE_REVISION_PROTOCOL), form, chat,
    )
    revised = _revision_reading(author["value"], SOURCE_REVISION_PROTOCOL)
    if _prospective_needed(SOURCE_REVISION_PROTOCOL, finding, proposal, revised, author):
        def ask(operation, sheet, schema):
            return receiver_semantic_authoring._call(calls, model_key, operation, sheet, schema, chat)

        inquiry = _prospective_result(prose, signatures, catalog, semantics, receipt, finding, proposal, ask)
        receipt["source_revision"]["inquiry"] = inquiry
        if plan := _prospective_plan(inquiry):
            return {**receipt, "code": _NS + "ready", "plan": plan, "authority": plan["authority"],
                    "coverage_residual": _prospective_coverage(catalog, signatures, semantics, plan, inquiry)}
        return {**receipt, "code": _NS + "review_open", "detail": inquiry["decision"]}
    if not _eligible_revision(finding, proposal, revised, author):
        return {**receipt, "code": _NS + "review_open", "detail": {"finding": finding, "revision": revised}}
    receipt["proposal"] = revised
    program, _ = receiver_program._normalize(revised, catalog, signatures)
    audit = receiver_intake.replay(program, signatures, semantics["histories"])
    receipt["example_check"] = audit
    if any(row["standing"] != "consistent" for row in audit):
        return {**receipt, "code": _NS + "example_open", "detail": audit}
    if SOURCE_REVISION_PROTOCOL:
        comparison = receiver_source_revision.compare(
            prose, signatures, catalog, finding, proposal, revised,
            legacy=SOURCE_REVISION_PROTOCOL == _LEGACY_SOURCE_REVISION_PROTOCOL,
        )
        receipt["source_revision"]["comparison"] = comparison
    return _review_and_ground(prose, signatures, catalog, revised, semantics, audit, receipt, model_key, chat, author,
                              calls[:-1], allow_revision=False)


def _seat_basis(prose, signatures, catalog, semantics, model_key, chat, receipt, basis):
    calls = receipt["calls"]
    receipt["basis_intake"] = basis

    def ask(sheet, schema):
        return receiver_semantic_authoring._call(calls, model_key, "receiver_basis_choice", sheet, schema, chat)["value"]

    proposal = _basis_pick(prose, signatures, catalog, basis, ask, semantics["histories"])
    if proposal is None:
        if calls and calls[-1]["value"]["decision"] in {"outside", "correct"}:
            return None
        return {**receipt, "code": _NS + "intake_open", "detail": calls[-1]["value"] if calls else basis}
    receipt["proposal"] = proposal
    _, audit = receiver_intake._opened(proposal, catalog, signatures, semantics["histories"])
    receipt["example_check"] = audit
    preview = _ground(prose, signatures, catalog, proposal, "unconfirmed", semantics)
    if preview["code"] != "receiver_keyed:ready":
        return {**receipt, "code": _NS + "grounding_open", "detail": preview}
    author, *others = calls
    return _review_and_ground(prose, signatures, catalog, proposal, semantics, audit, receipt,
                              model_key, chat, author, others)


def _eligible_history(catalog, basis):
    return basis["format"] == receiver_basis.CURRENT and (
        catalog["format"] == "receiver_norms/3" or basis.get("source_attribution_needed") and basis.get("question")
    )


def _public_survivors(basis, catalog, signatures, semantics):
    retained = []
    for token, candidate in basis.get("candidates", {}).items():
        _, audit = receiver_intake._opened(candidate["proposal"], catalog, signatures, semantics["histories"])
        if receiver_intake._compatible(audit):
            retained.append(token)
    return retained


def _combined_history(public, complete, semantics, signatures):
    combined = receiver_history.combine(public, complete)
    checked = receiver_keyed.attach(combined, semantics, signatures)
    if checked["code"] != "receiver_keyed:attached" or receiver_basis.unexamined(signatures, checked["semantics"]["histories"]):
        return None
    return combined


def _seat_history(prose, signatures, catalog, semantics, model_key, chat, receipt, basis, question, *,
                  scoped_only=False, revise_draft=False):
    reading = receiver_history.seat(prose, signatures, semantics, question, model_key, chat)
    receipt.update(public_history=reading, calls=list(reading["calls"]))
    if reading["code"] != "receiver_history:ready":
        return {**receipt, "code": _NS + "intake_open", "detail": reading["code"]}
    plan = reading["plan"]
    attached = receiver_keyed.attach(plan, semantics, signatures)["semantics"]
    narrowed = _public_survivors(basis, catalog, signatures, attached)
    receipt["public_survivors"] = narrowed
    if narrowed or basis["standing"] == "choices":
        completion = seat(prose, signatures, catalog, attached, model_key, chat=chat,
                          history_first=False, scoped_only=scoped_only, revise_draft=revise_draft)
        receipt["calls"].extend(completion["calls"])
        complete = completion.get("plan", {})
        if complete and (combined := _combined_history(plan, complete, semantics, signatures)):
            return {**receipt, "code": _NS + "ready", "public_completion": completion,
                    "authority": complete["authority"], "plan": combined}
        receipt["completion_standing"] = completion["code"]
    return {**receipt, "code": _NS + "ready", "plan": plan,
            "coverage_residual": {"code": "interface:receiver_source_coverage_open",
                                  "detail": {"unexamined_methods": receiver_basis.unexamined(signatures, attached["histories"]),
                                             "unreviewed": [row["line"] for row in catalog["clauses"]]}}}


def _guard_catalog(catalog, signatures):
    clauses = []
    for row in catalog["clauses"]:
        method = row["method"]
        words = row["text"].lower().split()
        if (row["required"] and method in signatures and "integer" in {word.strip(".;,:") for word in words}
                and any(word in {"raise", "raises"} for word in words)):
            types, _ = receiver_keyed._signature(signatures, method)
            if "int" in types.values():
                clauses.append(row)
    return {**catalog, "clauses": clauses} if len(clauses) == 1 else None


def _program_proposal_sheet(signatures, catalog, semantics, evidence):
    return {
        "instructions": (
            "Bind the stated roles to methods and numbered requirements from the customer's request. "
            "Numbers in a lines field are the numeric parts of the requirement IDs, such as 3 for R3. "
            "Prefer decision=program for a complete state program. "
            "Choose scalar with a literal initial value, or keyed for an initially empty map with typed keys and values. "
            "Fill the operations map at every named public method. Each method has its own branch array. "
            "Use one always branch per method unless the brief explicitly states a condition that changes the effect or result. "
            "A parameter annotation alone never authorizes an invalid-input branch. Do not invent validation or an exception. "
            "When a guard is stated, put it before the unconditional last branch. "
            "Pick its effect separately from its outward outcome. identity preserves state, assign updates a scalar, "
            "store or erase updates the selected key. Return may be a literal, an argument or a typed state read. "
            "previous/item read before the effect, current/new_item read after. member reads before and size reads after. "
            "A nullary scalar read uses identity effect and returns the current term. "
            "For a scalar int, add/subtract combines the previous state with the named int argument. "
            "invalid_exact_int rejects bool and values below limit. invalid_int uses the ordinary int type and limit. "
            "A named exception alone never grants permission to assert the post-state. Use open for an unsettled branch. "
            "For a standalone refusal without a whole state program, decision=propose can bind integer_guard on its operand; "
            "exact excludes bool and preserves needs explicit authority. "
            "Use non_normative only for metadata. Use open for any significant clause beyond the language or unresolved choice. "
            "You supply no examples, expected results, candidate code, or alternative policies."
        ),
        "declarations": signatures,
        "catalog": catalog,
        "customer_requirements": {f"R{row['line']}": row["text"] for row in catalog["clauses"]},
        "literal_histories": semantics["histories"],
        "prospective_evidence": evidence,
    }


def seat(prose, signatures, catalog, semantics, model_key, *, chat=None, history_first=True, scoped_only=False,
         revise_draft=False, continuation_budget=2):
    """Propose roles, then independently review their exact source binding."""
    calls = []
    receipt = {"calls": calls}
    if SOURCE_REVISION_PROTOCOL in _BUDGETED_EFFECT_PROTOCOLS:
        receipt["continuation_budget"] = continuation_budget
    unbound = [row for row in catalog["clauses"] if "unbound_argument" in row]
    if unbound:
        return {**receipt, "code": _NS + "unbound_argument", "detail": unbound}
    evidence = receiver_intake.evidence(signatures, semantics["histories"])
    try:
        basis = receiver_basis.reconsider(catalog, signatures, semantics["histories"])
        if basis["format"] == receiver_basis.CURRENT:
            receipt["basis_intake"] = basis
        if history_first and _eligible_history(catalog, basis) and (question := receiver_history.make(signatures, semantics, basis, catalog)):
            return _seat_history(prose, signatures, catalog, semantics, model_key, chat, receipt, basis, question,
                                 scoped_only=scoped_only, revise_draft=revise_draft)
        if basis["standing"] == "choices" or basis["standing"] == "source_sites_open" and basis.get("source_attribution_needed"):
            result = _seat_basis(prose, signatures, catalog, semantics, model_key, chat, receipt, basis)
            if result is not None:
                return result
        if scoped_only:
            guard = _guard_catalog(catalog, signatures) if not calls else None
            if guard is not None:
                receipt.pop("basis_intake", None)
                clause, = guard["clauses"]
                receipt["guard_clause"] = clause["line"]
                author = receiver_semantic_authoring._call(calls, model_key, "receiver_roles_propose", {
                    "instructions": "Bind the quoted integer refusal to its declared argument, or abstain. "
                                    "Only the stated exception and input domain are in scope.",
                    "declarations": signatures, "catalog": guard, "literal_histories": semantics["histories"],
                }, _schema(guard, signatures, guard_only=True), chat)
                proposal = author["value"]
                receipt["proposal"] = proposal
                if proposal["decision"] == "propose" and not proposal["open"]:
                    _laws(guard, signatures, proposal)
                    return _review_and_ground(prose, signatures, guard, proposal, semantics, None, receipt,
                                              model_key, chat, author, [])
            return {**receipt, "code": _NS + "unrepresented", "detail": catalog["clauses"]}
        basis_calls = list(calls)
        program_form = _schema(catalog, signatures, evidence, sourced_guards=True, typed_references=revise_draft)
        if revise_draft:
            receipt["typed_program_form"] = True
            receipt["source_trial_protocol"] = SOURCE_TRIAL_PROTOCOL
        author = receiver_semantic_authoring._call(
            calls, model_key, "receiver_roles_propose",
            _program_proposal_sheet(signatures, catalog, semantics, evidence), program_form, chat,
        )
        proposal = author["value"]
        receipt["proposal"] = proposal
        if proposal["decision"] == "abstain":
            return {**receipt, "code": _NS + "author_abstained", "detail": proposal["reason"]}
        if proposal["decision"] == "program":
            if not local_calls.matches(proposal, receiver_program.form(
                catalog, signatures, evidence, sourced_guards=True, typed_references=revise_draft,
            )):
                return {**receipt, "code": _NS + "refused", "detail": "Invalid factored program role sheet."}
        else:
            _laws(catalog, signatures, proposal)
        if proposal["open"]:
            return {**receipt, "code": _NS + "unrepresented", "detail": proposal["open"]}
        chooser = None
        audit = None
        if proposal["decision"] == "program":
            intake = receiver_intake.analyze(proposal, catalog, signatures, semantics["histories"])
            if revise_draft and any(row["standing"] == "inadmissible" for row in intake["draft"]):
                receipt["rejected_draft"] = intake
                prior = author
                author = receiver_semantic_authoring._call(
                    calls, model_key, "receiver_roles_revise",
                    _draft_correction(prose, signatures, catalog, semantics["histories"], proposal, intake),
                    program_form, chat,
                )
                proposal = author["value"]
                receipt["proposal"] = proposal
                if proposal["decision"] != "program" or proposal["open"]:
                    return {**receipt, "code": _NS + "intake_open", "detail": proposal}
                intake = receiver_intake.analyze(proposal, catalog, signatures, semantics["histories"])
                basis_calls.append(prior)
            receipt["intake"] = intake
            inconsistent = any(row["standing"] in {"contradicted", "inadmissible"} for row in intake["draft"])
            if (posed := _source_question(prose, catalog, intake)) is not None:
                question, schema, choices = posed
                chooser = receiver_semantic_authoring._call(
                    calls, model_key, "receiver_roles_source_choice", question, schema, chat,
                )
                revised = _pick(intake, choices, chooser["value"])
                if revised is None:
                    return {**receipt, "code": _NS + "intake_open", "detail": chooser["value"]}
                proposal = revised
                receipt["proposal"] = revised
            elif inconsistent or len(intake.get("candidates", {})) > 1:
                return {**receipt, "code": _NS + "intake_open", "detail": intake}
            program, _ = receiver_program._normalize(proposal, catalog, signatures)
            audit = receiver_intake.replay(program, signatures, semantics["histories"])
            receipt["example_check"] = audit
            if any(row["standing"] != "consistent" for row in audit):
                return {**receipt, "code": _NS + "example_open", "detail": audit}
            preview = _ground(prose, signatures, catalog, proposal, "unconfirmed", semantics)
            if preview["code"] != "receiver_keyed:ready":
                return {**receipt, "code": _NS + "grounding_open", "detail": preview}
        return _review_and_ground(prose, signatures, catalog, proposal, semantics, audit, receipt,
                                  model_key, chat, author, [*basis_calls, *([chooser] if chooser else [])])
    except (ValueError, TypeError, KeyError, state_contract._Refused, state_proposal._CallFailed) as error:
        return {**receipt, "code": _NS + "refused", "detail": str(error)}
