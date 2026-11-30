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


def _schema(catalog, signatures):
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
        receiver_program.form(catalog, signatures),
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


def _sheet(prose, signatures, catalog, proposal, semantics):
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
        return {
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
        author_call, review_call = receipt["calls"]
        sheet = _sheet(prose, signatures, catalog, proposal, semantics)
        if (receipt["code"] != _NS + "ready" or proposal["open"] or authority["decision"] != "confirm"
                or premises.independence(authority["author"], authority["confirmer"]) != "known"
                or authority["sheet_sha256"] != _digest_sheet(sheet)
                or not _record_attests(author_call, "receiver_roles_propose", authority["author"], proposal)
                or not _record_attests(review_call, "receiver_roles_review", authority["confirmer"],
                                       {k: authority[k] for k in ("decision", "reason")})
                or json.dumps(sheet, ensure_ascii=False) not in review_call["request"]["payload"]["messages"][-1]["content"]):
            return None
        return _ground(prose, signatures, catalog, proposal, authority, semantics)
    except (IndexError, KeyError, TypeError, ValueError, state_contract._Refused):
        return None


def seat(prose, signatures, catalog, semantics, model_key, *, chat=None):
    """Propose roles, then independently review their exact source binding."""
    calls = []
    receipt = {"calls": calls}
    unbound = [row for row in catalog["clauses"] if "unbound_argument" in row]
    if unbound:
        return {**receipt, "code": _NS + "unbound_argument", "detail": unbound}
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
        }, _schema(catalog, signatures), chat)
        proposal = author["value"]
        receipt["proposal"] = proposal
        if proposal["decision"] == "abstain":
            return {**receipt, "code": _NS + "author_abstained", "detail": proposal["reason"]}
        if proposal["decision"] == "program":
            if not local_calls.matches(proposal, receiver_program.form(catalog, signatures)):
                return {**receipt, "code": _NS + "refused", "detail": "Invalid factored program role sheet."}
        else:
            _laws(catalog, signatures, proposal)
        if proposal["open"]:
            return {**receipt, "code": _NS + "unrepresented", "detail": proposal["open"]}
        sheet = _sheet(prose, signatures, catalog, proposal, semantics)
        reviewer = receiver_semantic_authoring._call(calls, model_key, "receiver_roles_review", sheet, state_proposal._REVIEW, chat)
        independence = premises.independence(author["identity"], reviewer["identity"])
        authority = {"author": author["identity"], "confirmer": reviewer["identity"],
                     "independence": independence, "sheet_sha256": _digest_sheet(sheet), **reviewer["value"]}
        receipt["authority"] = authority
        if independence != "known" or authority["decision"] != "confirm":
            return {**receipt, "code": _NS + "review_open", "detail": authority}
        plan = _ground(prose, signatures, catalog, proposal, authority, semantics)
        if plan["code"] != "receiver_keyed:ready":
            return {**receipt, "code": _NS + "grounding_open", "detail": plan}
        return {**receipt, "code": _NS + "ready", "plan": plan}
    except (ValueError, TypeError, KeyError, state_contract._Refused, state_proposal._CallFailed) as error:
        return {**receipt, "code": _NS + "refused", "detail": str(error)}
