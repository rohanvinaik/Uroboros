"""Compile explicitly stated keyed-state laws to finite public experiments.

prepare(prose, signatures) reads exact method-scoped clauses, binds public roles
and composes abstract state changes and observations. It returns no reading when
the language does not apply and an open receipt for incompatible or incomplete
readings. This compiler never reads, writes, or runs a candidate implementation.
"""

from __future__ import annotations

import ast
import re

from . import (
    receiver_construction,
    receiver_effect_basis,
    receiver_inquiry,
    receiver_specification,
    semantic_contract,
    state_contract,
)

_ROLE = r"`?(\w+)`?"
_STATE = r"(?:the )?(registry|collection|set|mapping|keys|entries|items|records)"
_PRESENT = rf"(?:already exists|is already present|is already in {_STATE})"
_EXCEPTION = r"`?([A-Z]\w*Error)`?"
_CLAUSES = {
    "empty": (rf"(?:Start|Initialize) with an empty {_STATE}", rf"{_STATE} starts empty"),
    "write": (
        (rf"(?:Add|Insert|Store|Register) (?:the key )?{_ROLE}(?: with (?:the )?(?:value )?{_ROLE})? "
         rf"(?:in|into|to) {_STATE}( and return `?None`?)?"),
    ),
    "none": (r"Return `?None`?",),
    "refuse": (rf"Raise {_EXCEPTION} if (?:the key )?{_ROLE} {_PRESENT},? without changing {_STATE}",),
    "replace": (rf"Replace (?:the )?(?:existing |stored )?value if (?:the key )?{_ROLE} {_PRESENT}",),
    "preserve": (rf"(?:Do nothing|Keep the existing value) if (?:the key )?{_ROLE} {_PRESENT}",),
    "invalid": (rf"Raise {_EXCEPTION} if (?:the key )?{_ROLE} is (?:empty|an empty string),? without changing {_STATE}",),
    "integer_guard": (
        (rf"Raise {_EXCEPTION} if {_ROLE} is not (?:a|an) (exact )?(nonnegative|positive) integer"
         rf"(?:,? without changing {_STATE})?"),
    ),
    "member": (
        rf"Return whether (?:the key )?{_ROLE} (?:is in|is present in) {_STATE}",
        (rf"Return `?True`? (?:exactly )?(?:if|when) (?:the key )?{_ROLE} (?:is in|is present in) {_STATE}, "
         r"(?:and )?`?False`? otherwise"),
    ),
    "count": (rf"Return the size of {_STATE}",
              rf"Return the (?:number|count) of (?:distinct )?{_STATE}"),
    "value": (rf"Return the (?:stored )?value for {_ROLE} (?:in|from) {_STATE}",),
    "absent": (rf"Raise {_EXCEPTION} if (?:the key )?{_ROLE} (?:is absent|does not exist|is not in {_STATE})",),
}
_PATTERNS = [(name, re.compile(pattern + r"\.", re.IGNORECASE))
             for name, patterns in _CLAUSES.items() for pattern in patterns]
_SCALARS = {"str", "int"}
_CONSTRUCTOR = re.compile(r"^\s*-?\s*`?(__init__\([^)]*\))`?:\s*$")
_METADATA = re.compile(r"(?:Requirements|Worked examples?|Examples?):|Implement \w+ in \w+\.py(?: against \w+(?: in \w+\.py)?)?\.")
_DUPLICATE_MENTION = re.compile(r"\b(?:duplicate|already exists|already present|already in|existing value)\b", re.IGNORECASE)


def _reading(prose, signatures):
    clauses = receiver_inquiry._clauses(prose, signatures)
    if clauses is None:
        return None
    laws, residuals = {}, []
    lines = prose.splitlines()
    inferred_scope = None
    for clause in clauses:
        text = clause["text"]
        if not clause["scope"] and (ctor := _CONSTRUCTOR.fullmatch(lines[clause["line"] - 1])):
            header = ctor[1] + " -> None:"
            try:
                if state_contract._declaration(header, signatures):
                    inferred_scope = "__init__"
                    continue
            except state_contract._Refused:
                return None
        origin = {**clause, "text": lines[clause["line"] - 1]}
        if not origin["scope"] and inferred_scope and origin["text"][0].isspace():
            origin["scope"] = inferred_scope
        else:
            inferred_scope = None
        if origin["scope"] is None:
            if not (_METADATA.fullmatch(text) or text.startswith("|")
                    or state_contract._prose_step(text, clause["line"], False, signatures)):
                residuals.append({"code": "unsupported_unscoped_clause", "source": origin})
            continue
        for name, pattern in _PATTERNS:
            match = pattern.fullmatch(text)
            if match:
                if name in laws:
                    residuals.append({"code": "competing_clauses", "source": origin, "other": laws[name]["source"]})
                laws[name] = {"source": origin, "args": list(match.groups())}
                break
        else:
            residuals.append({"code": "unsupported_scoped_clause", "source": origin})
    policies = set(laws) & {"replace", "refuse", "preserve"}
    if "write" not in laws or not (policies or any(_DUPLICATE_MENTION.search(row["source"]["text"])
                                                  for row in residuals)):
        return None
    if "empty" not in laws or len(policies) != 1:
        residuals.append({"code": "unbound_or_competing_transition"})
    return laws, residuals, next(iter(sorted(policies)), "open")


def _signature(signatures, method):
    function = state_contract._function(method, signatures[method])
    shape = receiver_construction._signature(function)
    return (shape[1], ast.unparse(function.returns)) if shape and function.returns else ({}, "")


def _bind(laws, signatures, policy):
    scopes = {name: row["source"]["scope"] for name, row in laws.items()}
    writer = scopes["write"]
    key, value, state, returns = laws["write"]["args"]
    types, result = _signature(signatures, writer)
    if (writer.startswith("_") or scopes["empty"] != "__init__" or "__init__" not in signatures
            or len(state_contract._signature("__init__", signatures["__init__"]).parameters) != 1
            or laws["empty"]["args"][0] != state or types.keys() != ({key, value} if value else {key})
            or types[key] not in _SCALARS or value and types[value] not in _SCALARS or result != "None"
            or not (returns or scopes.get("none") == writer) or scopes.get("none", writer) != writer):
        return None
    duplicate = laws[policy]["args"]
    if policy == "refuse":
        _, repeated, guard_state, preserved = duplicate
        if preserved != state:
            return None
    else:
        repeated, guard_state = duplicate
    if scopes[policy] != writer or repeated != key or guard_state not in (None, state):
        return None
    invalid = laws.get("invalid")
    if invalid and (scopes["invalid"] != writer or invalid["args"][1:] != [key, state] or types[key] != "str"):
        return None
    integer_guard = laws.get("integer_guard")
    if integer_guard:
        error, role, exact, boundary, preserved = integer_guard["args"]
        if (scopes["integer_guard"] != writer or types.get(role) != "int"
                or preserved not in (None, state)):
            return None
        integer_guard = {"exception": error, "role": role, "minimum": int(boundary.lower() == "positive"),
                         "exact": bool(exact), "preservation": preserved is not None}
    readers = {}
    reads = {"member": "bool", "count": "int", "value": types.get(value)}
    for read, expected in reads.items():
        if read not in laws:
            continue
        method = scopes[read]
        params, returns = _signature(signatures, method)
        args = laws[read]["args"]
        if (method.startswith("_") or method == writer or method in readers.values() or args[-1] != state
                or params != ({} if read == "count" else {args[0]: types[key]}) or returns != expected):
            return None
        readers[read] = method
    absent = laws.get("absent")
    if (not readers or ("value" in readers) != bool(absent) or
            absent and (scopes["absent"] != readers["value"] or absent["args"][1] != laws["value"]["args"][0]
                        or absent["args"][2] not in (None, state))):
        return None
    return {"state": state, "writer": writer, "writer_parameters": list(types), "key": key, "value": value,
            "key_sort": types[key], "value_sort": types.get(value), "readers": readers, "duplicate": policy,
            "duplicate_exception": duplicate[0] if policy == "refuse" else None,
            "invalid_exception": invalid["args"][0] if invalid else None,
            "integer_guard": integer_guard,
            "missing_exception": absent["args"][0] if absent else None}


def _guard(relation, key, value):
    if relation["invalid_exception"] and key == "":
        return "invalid", relation["invalid_exception"]
    guard = relation["integer_guard"]
    if guard:
        operand = key if guard["role"] == relation["key"] else value
        integer = type(operand) is int if guard["exact"] else isinstance(operand, int)
        if not integer or operand < guard["minimum"]:
            return "integer_guard", guard["exception"]
    return None


def _apply(entries, operation, key, value, relation):
    """Apply a declared operation to one abstract event boundary."""
    if operation == "write":
        if rejected := _guard(relation, key, value):
            return {"raises": rejected[1]}
        present = key in entries
        policy = relation["duplicate"]
        if present and policy == "refuse":
            return {"raises": relation["duplicate_exception"]}
        if not present or policy == "replace":
            entries[key] = value
        return {"return": None}
    if operation == "member":
        return {"return": key in entries}
    if operation == "count":
        return {"return": len(entries)}
    if key in entries:
        return {"return": entries[key]}
    return {"raises": relation["missing_exception"]}


def _trace(actions, relation):
    entries, steps, obligations = {}, [], []
    for operation, key, value in actions:
        producers = [relation["writer"]] if any(item["operation"] == "write" for item in obligations) else []
        if operation == "write":
            method = relation["writer"]
            bound = {relation["key"]: key, relation["value"]: value}
            args = [bound[param] for param in relation["writer_parameters"]]
            guard = _guard(relation, key, value)
            law = guard[0] if guard else relation["duplicate"] if key in entries else "write"
            cone = [method]
        else:
            method = relation["readers"][operation]
            args = [] if operation == "count" else [key]
            law = "absent" if operation == "value" and key not in entries else operation
            cone = [*(producers or ["__init__"]), method]
        steps.append({"method": method, "args": args, "expect": _apply(entries, operation, key, value, relation)})
        obligations.append({"operation": operation, "law": law, "cone": cone})
    return {"steps": steps, "obligations": obligations}


def _observe(cases, prefix, readers, targets):
    """Project each stated read on its own copy of the same post-event state."""
    for observer in readers:
        for label, key in targets.items():
            cases[f"{label}:{observer}"] = [*prefix, (observer, key, None)]
            if observer == "count":
                break


def _experiments(relation):
    key, other = ("a", "b") if relation["key_sort"] == "str" else (2, 4)
    value, replacement = ("first", "second") if relation["value_sort"] == "str" else (3, 7)
    if relation["value"] is None:
        value = replacement = None
    write = ("write", key, value)
    repeat = ("write", key, replacement)
    cases = {}
    readers = relation["readers"]
    populated = [write, ("write", other, replacement)]
    _observe(cases, [write], readers, {"inserted": key, "different_key": other})
    _observe(cases, populated, readers, {"distinct_keys": other, "first_key_after_insert": key})
    _observe(cases, [write, repeat], readers, {"same_key": key})
    _observe(cases, [*populated, repeat], readers, {"target_key_after_repeat": key, "other_key_after_repeat": other})
    if relation["invalid_exception"]:
        _observe(cases, [write, ("write", "", replacement)], readers, {"invalid_key": "", "existing_key_after_invalid": key})
    _observe(cases, [], readers, {"fresh": key})
    alternatives = {"duplicate:" + policy: {**relation, "duplicate": policy,
                                            "duplicate_exception": relation["duplicate_exception"] or "ValueError"}
                    for policy in ("refuse", "replace", "preserve") if policy != relation["duplicate"]}
    if relation["invalid_exception"]:
        alternatives["ignore_invalid_guard"] = {**relation, "invalid_exception": None}
    guard = relation["integer_guard"]
    if guard:
        alternatives["change_integer_boundary"] = {**relation, "integer_guard": {**guard, "minimum": 1 - guard["minimum"]}}
        alternatives["omit_integer_guard"] = {**relation, "integer_guard": None}
        if guard["exact"]:
            alternatives["accept_boolean_integer"] = {**relation, "integer_guard": {**guard, "exact": False}}
        on_key = guard["role"] == relation["key"]
        for label, operand in (("below", -1), ("at_zero", 0), ("above", 1), ("boolean", True)):
            if label == "boolean" and not guard["exact"]:
                continue
            args = (operand, replacement) if on_key else (other, operand)
            action = ("write", *args)
            rejected = _guard(relation, *args)
            if rejected and not guard["preservation"]:
                cases["guard:" + label] = [write, action]
            else:
                targets = {"guard:" + label: args[0]}
                if rejected and on_key and type(args[0]) is not int:
                    targets.clear()
                if rejected:
                    targets["existing_key_after_guard:" + label] = key
                _observe(cases, [write, action], readers, targets)
    traces = {name: _trace(actions, relation) for name, actions in cases.items()}
    separated = {name: {rival for rival, changed in alternatives.items()
                        if _trace(actions, changed)["steps"] != traces[name]["steps"]}
                 for name, actions in cases.items()}
    found = set().union(*separated.values())
    cover = receiver_specification._cover(separated, found, separated, 2000)
    # Mandatory contract observations have their own standing. An exception
    # can distinguish a rival before any observation of preservation is made.
    required = list(cases)
    controls = [name for name, rivals in separated.items() if not rivals]
    return {"traces": traces, "cover": cover, "covered": sorted(found), "unseparated": sorted(alternatives.keys() - found),
            "control_histories": controls, "required_histories": required,
            "selected": list(dict.fromkeys([*required, *cover["chosen_histories"]])),
            "comparisons": {name: sorted(rivals) for name, rivals in separated.items()}}


def prepare(prose, signatures):
    reading = _reading(prose, signatures)
    if reading is None:
        return None
    return compile_laws(prose, signatures, *reading)


def compile_laws(prose, signatures, laws, residuals, policy, *, authority="exact_scoped_source"):
    """Use the same bounded transition compiler for exact and independently reviewed laws."""
    relation = _bind(laws, signatures, policy) if not residuals else None
    if relation is None:
        return {"code": "receiver_keyed:open", "laws": laws,
                "residuals": residuals or [{"code": "unbound_typed_roles"}]}
    basis_parts = [prose, signatures, laws, relation]
    if authority != "exact_scoped_source":
        basis_parts.append(authority)
    basis = semantic_contract._digest(basis_parts)
    return {"code": "receiver_keyed:ready", "basis": basis, "authority": authority,
            "laws": laws, "relation": relation, **_experiments(relation)}


def attach(plan, semantics, signatures, *, catalog=None):
    """Extend the ordinary checked-history contract, preserving any supplied examples."""
    methods = {name: state_contract._signature(name, header) for name, header in signatures.items()}
    links, rebound = {}, {}
    try:
        for name in plan["selected"]:
            trace = plan["traces"][name]
            number = len(semantics["histories"])
            pairs = []
            for index, (step, obligation) in enumerate(zip(trace["steps"], trace["obligations"], strict=True)):
                if obligation is None:
                    pairs.append(({k: v for k, v in step.items() if k != "source"}, step["source"]))
                    continue
                row = f"history:{number}:{index}"
                source = plan["laws"][obligation["law"]]["source"]
                if "effect_diagnostic" in source:
                    if catalog is None:
                        return {"code": "receiver_keyed:effect_basis_unavailable", "detail": {"law": obligation["law"]}}
                    dependency = receiver_effect_basis.attached(source["effect_diagnostic"], signatures,
                                                                semantics["histories"], trace, index, catalog=catalog)
                    if (dependency is None or semantic_contract._wire(source.get("reviewed_outcome"))
                            != semantic_contract._wire(step.get("expect"))):
                        return {"code": "receiver_keyed:stale_effect_basis", "detail": {"law": obligation["law"]}}
                    if (not receiver_effect_basis.outcome_members(source, step["expect"])
                            or not receiver_effect_basis.outcome_sources(source["clauses"], catalog, trace["steps"][:index + 1])):
                        return {"code": "receiver_keyed:stale_outcome_basis", "detail": {"law": obligation["law"]}}
                    if semantic_contract._wire(dependency) != semantic_contract._wire(source["effect_diagnostic"]):
                        source = {**source, "effect_diagnostic": dependency}
                        rebound[obligation["law"]] = {**plan["laws"][obligation["law"]], "source": source}
                links[row] = {**obligation, "history": name,
                              "source": source}
                pairs.append((step, {"kind": "keyed_relation", "basis": plan["basis"], **links[row]}))
            item = {"steps": pairs}
            if "construct" in trace:
                item.update(construct=trace["construct"], construct_source=trace["construct_source"])
            semantics = receiver_inquiry._extend(semantics, item, methods, signatures)
    except state_contract._Refused as exc:
        return {"code": exc.code, "detail": str(exc)}
    result = {"code": "receiver_keyed:attached", "semantics": dict(semantics, outcome="ready", code="state_contract:ready"),
              "links": links}
    if rebound:
        result["rebound_plan"] = {**plan, "laws": {**plan["laws"], **rebound},
                                  "basis": semantic_contract._digest([plan["basis"], rebound])}
    return result
