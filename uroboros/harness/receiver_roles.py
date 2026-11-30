"""Seat a bounded mapping from unchanged prose to deterministic receiver operations.

The proposing seat names only declared methods, argument roles and original
source lines. A fresh review confirms the exact role sheet. Python candidates
and model-authored histories never enter this authority boundary.
"""

from __future__ import annotations

import hashlib
import json

from . import (
    local_calls,
    premises,
    receiver_intake,
    receiver_keyed,
    receiver_program,
    receiver_semantic_authoring,
    semantic_contract,
    state_binding_authoring,
    state_contract,
    state_proposal,
)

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


def _schema(catalog, signatures, intake=None):
    lines = {"type": "integer", "enum": [row["line"] for row in catalog["clauses"]]}
    names = {"type": "string", "maxLength": 80}
    arguments = {n for method, signature in signatures.items()
                 for n in list(state_contract._signature(method, signature).parameters)[1:]}
    parameters = {"type": "string", "enum": sorted(arguments)}
    fields = {
        "key": parameters,
        "value": {"anyOf": [parameters, {"type": "null"}]},
        "exception": names,
        "boundary": {"enum": ["positive", "nonnegative"]},
        "exact": {"type": "boolean"},
        "preserves": {"type": "boolean"},
    }
    effects = [
        state_proposal._object({
            "effect": {"enum": [effect]},
            "method": {"enum": ["__init__"] if effect == "empty" else [
                name for name in signatures if not name.startswith("_")
            ]},
            "lines": {"type": "array", "minItems": 1, "maxItems": 8, "items": lines},
            **{field: fields[field] for field in keys},
        })
        for effect, keys in _EFFECT_FIELDS.items()
    ]
    return {"anyOf": [
        state_proposal._object({
            "decision": {"enum": ["propose"]},
            "bindings": {"type": "array", "minItems": 1, "maxItems": len(effects), "items": {"anyOf": effects}},
            "non_normative": {"type": "array", "maxItems": 400, "items": lines},
            "open": {"type": "array", "maxItems": 400, "items": state_proposal._object({
                "line": lines, "reason": state_proposal._TEXT,
            })},
        }),
        receiver_program.form(catalog, signatures, intake),
        state_proposal._object({"decision": {"enum": ["abstain"]}, "reason": state_proposal._TEXT}),
    ]}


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
    cases = {"below": -1, "wrong_type": "2"}
    if boundary == "positive":
        cases["zero"] = 0
    if exact:
        cases["boolean"] = True
    for history in semantics["histories"]:
        for index, call in enumerate(history["steps"]):
            if call["method"] != method or "return" not in call.get("expect", {}):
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


def _sheet(prose, signatures, catalog, proposal, semantics, intake=None):
    if proposal["decision"] == "program":
        state = proposal["state"]
        initial = repr(state["initial"]) if state["kind"] == "scalar" else "empty"
        lines = prose.splitlines()
        reading = [{"scope": "construction", "meaning": f"Initialize the {state['kind']} state to {initial}",
                    "clauses": [lines[n - 1] for n in state["lines"]]}]
        for name, branches in proposal["operations"].items():
            for branch in branches:
                reading.append({"scope": signatures[name], "when": branch["when"], "effect": branch["effect"],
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
        return sheet
    return {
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


def reconstruct(prose, signatures, catalog, semantics, receipt):
    """Recompile a reviewed binder on its exact source, independent of Python results."""
    try:
        authority, proposal = receipt["authority"], receipt["proposal"]
        author_call, *intermediate, review_call = receipt["calls"]
        original = author_call["value"]
        intake = receipt.get("intake")
        first_review = intermediate.pop() if intermediate and intermediate[-1]["operation"] == "receiver_roles_review" else None
        if intake is not None:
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
                        or not _request_contains(choice_call, question)
                        or premises.independence(choice_call["identity"], authority["confirmer"]) != "known"
                        or semantic_contract._wire(_pick(checked, choices, value)) != semantic_contract._wire(proposal)):
                    return None
            elif semantic_contract._wire(original) != semantic_contract._wire(proposal):
                return None
        elif intermediate or semantic_contract._wire(original) != semantic_contract._wire(proposal):
            return None
        audit = receipt.get("example_check")
        if intake is not None:
            program, _ = receiver_program._normalize(proposal, catalog, signatures)
            if semantic_contract._wire(receiver_intake.replay(program, signatures, semantics["histories"])) != semantic_contract._wire(audit):
                return None
        sheet = _sheet(prose, signatures, catalog, proposal, semantics, audit)
        if first_review is not None:
            value = first_review["value"]
            counterexample = _counterexample(value, audit or [])
            if (value["decision"] != "dissent" or not counterexample or counterexample["standing"] == "attested"
                    or semantic_contract._wire(counterexample) != semantic_contract._wire(receipt.get("review_counterexample"))
                    or not _record_attests(first_review, "receiver_roles_review", first_review["identity"], value)
                    or not _request_contains(first_review, sheet)
                    or premises.independence(first_review["identity"], authority["confirmer"]) != "known"):
                return None
            sheet = _literal_recheck(sheet, counterexample, first_review["identity"])
        if (receipt["code"] != _NS + "ready" or proposal["open"] or authority["decision"] != "confirm"
                or premises.independence(authority["author"], authority["confirmer"]) != "known"
                or authority["sheet_sha256"] != _digest_sheet(sheet)
                or not _record_attests(author_call, "receiver_roles_propose", authority["author"], original)
                or not _record_attests(review_call, "receiver_roles_review", authority["confirmer"],
                                       {k: authority[k] for k in ("decision", "reason")})
                or not _request_contains(review_call, sheet)):
            return None
        return _ground(prose, signatures, catalog, proposal, authority, semantics)
    except (IndexError, KeyError, TypeError, ValueError, state_contract._Refused):
        return None


def _request_contains(call, sheet):
    return json.dumps(sheet, ensure_ascii=False) in call["request"]["payload"]["messages"][-1]["content"]


def seat(prose, signatures, catalog, semantics, model_key, *, chat=None):
    """Propose roles, then independently review their exact source binding."""
    calls = []
    receipt = {"calls": calls}
    unbound = [row for row in catalog["clauses"] if "unbound_argument" in row]
    if unbound:
        return {**receipt, "code": _NS + "unbound_argument", "detail": unbound}
    evidence = receiver_intake.evidence(signatures, semantics["histories"])
    try:
        author = receiver_semantic_authoring._call(calls, model_key, "receiver_roles_propose", {
            "instructions": (
                "Bind the stated roles to methods and source line numbers. Prefer decision=program for a complete state program. "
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
            "literal_histories": semantics["histories"],
            "prospective_evidence": evidence,
        }, _schema(catalog, signatures, evidence), chat)
        proposal = author["value"]
        receipt["proposal"] = proposal
        if proposal["decision"] == "abstain":
            return {**receipt, "code": _NS + "author_abstained", "detail": proposal["reason"]}
        if proposal["decision"] == "program":
            if not local_calls.matches(proposal, receiver_program.form(catalog, signatures, evidence)):
                return {**receipt, "code": _NS + "refused", "detail": "Invalid factored program role sheet."}
        else:
            _laws(catalog, signatures, proposal)
        if proposal["open"]:
            return {**receipt, "code": _NS + "unrepresented", "detail": proposal["open"]}
        chooser = None
        audit = None
        if proposal["decision"] == "program":
            intake = receiver_intake.analyze(proposal, catalog, signatures, semantics["histories"])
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
        sheet = _sheet(prose, signatures, catalog, proposal, semantics, audit)
        review_form = _review_form(semantics) if audit is not None else state_proposal._REVIEW
        reviewer = receiver_semantic_authoring._call(calls, model_key, "receiver_roles_review", sheet, review_form, chat)
        if counterexample := _counterexample(reviewer["value"], audit or []):
            receipt["review_counterexample"] = counterexample
            if reviewer["value"]["decision"] == "dissent" and counterexample["standing"] != "attested":
                prior = reviewer["identity"]
                sheet = _literal_recheck(sheet, counterexample, prior)
                reviewer = receiver_semantic_authoring._call(
                    calls, model_key, "receiver_roles_review", sheet, review_form, chat,
                )
                if premises.independence(prior, reviewer["identity"]) != "known":
                    return {**receipt, "code": _NS + "review_open", "detail": "The recheck lacks an independent identity."}
        independence = premises.independence(author["identity"], reviewer["identity"])
        authority = {"author": author["identity"], "confirmer": reviewer["identity"],
                     "independence": independence, "sheet_sha256": _digest_sheet(sheet), **reviewer["value"]}
        receipt["authority"] = authority
        if (independence != "known" or authority["decision"] != "confirm"
                or chooser is not None and premises.independence(chooser["identity"], reviewer["identity"]) != "known"):
            return {**receipt, "code": _NS + "review_open", "detail": authority}
        plan = _ground(prose, signatures, catalog, proposal, authority, semantics)
        if plan["code"] != "receiver_keyed:ready":
            return {**receipt, "code": _NS + "grounding_open", "detail": plan}
        return {**receipt, "code": _NS + "ready", "plan": plan}
    except (ValueError, TypeError, KeyError, state_contract._Refused, state_proposal._CallFailed) as error:
        return {**receipt, "code": _NS + "refused", "detail": str(error)}
