"""Select public CLI observations from the confirmed entry point's teaching set.

examples(unit, function, *, return_type=None) takes the flat exported name.
For a declared int or str, each exact return in the full confirmed teaching
set is checked before the argv and selection limits. A contradiction retains
the deciding premise and argument. Ready requires at least
one premise-decided exact int or str return from a positional string call. A
rule or definition can decide the value. A refusal relation or rule can decide
an exact ValueError. Properties, effects, the other side of a refusal, and the
reference evaluator's skipped points contribute no expected value. No candidate
implementation is run here. Command arity is checked separately.

Up to three returns and two refusals are selected deterministically, preferring
new premises then new typed results in teaching order. Each case has argument,
kind, and value or name. Origins name the deciding premises alongside the
teaching digest. Omissions count the exclusions by category. A known unsupported
outcome on a representable argument refuses the unary int/text command contract.
"""

from __future__ import annotations

import ast
from collections import Counter

from . import contract, detective, premises, teaching

_LIMIT = {"returns": 3, "raises": 2}
_MAX_BYTES = 4096


def _read_case(test, row):
    call = row["call"]
    if len(call["args"]) != 1 or call["kwargs"]:
        return "invalid_teaching_case", None
    argument = ast.literal_eval(call["args"][0])
    if type(argument) is not str:
        return "invalid_teaching_case", None
    if "\0" in argument:
        return "unavailable_argv", None
    try:
        encoded = argument.encode("utf-8")
    except UnicodeEncodeError:
        return "unavailable_argv", None
    # Keep each receipt and each subprocess argument small across platforms.
    if len(encoded) > _MAX_BYTES:
        return "argument_budget", None
    if ("value" in row) == ("raises" in row):
        return "invalid_teaching_case", None
    if "raises" in row:
        if test["kind"] == "defines" or test.get("exception", row["raises"]) != row["raises"]:
            return "invalid_teaching_case", None
        if row["raises"] != "ValueError":
            return "incompatible_outcome", None
        return "decided", {"argument": argument, "kind": "raises", "name": "ValueError"}
    if test["kind"] == "refuses":
        return "invalid_teaching_case", None
    value = ast.literal_eval(row["value"])
    if type(value) not in (int, str):
        return "incompatible_outcome", None
    try:
        if len(str(value).encode("utf-8")) > _MAX_BYTES:
            return "result_budget", None
    except UnicodeEncodeError:
        return "incompatible_outcome", None
    return "decided", {"argument": argument, "kind": "returns", "value": value}


def _result(case):
    value = case["value"] if case["kind"] == "returns" else case["name"]
    return case["kind"], type(value), value


def _select(cases, origins):
    chosen = []
    for kind, limit in _LIMIT.items():
        available = [case for case in cases.values() if case["kind"] == kind]
        seen_premises, seen_results = set(), set()
        for _ in range(min(limit, len(available))):
            case = max(available, key=lambda c: (bool(set(origins[c["argument"]]) - seen_premises), _result(c) not in seen_results))
            available.remove(case)
            chosen.append(case)
            seen_premises.update(origins[case["argument"]])
            seen_results.add(_result(case))
    return chosen


def _receipt(taught, return_type=None):
    omissions = Counter()
    cases, origins = {}, {}
    finding = teaching.return_type_finding(taught, return_type)
    if finding is not None and finding["code"] != "teaching:return_type_unobserved":
        code = "project:examples_return_type_mismatch" if finding["code"] == "teaching:return_type_mismatch" else "project:examples_invalid_teaching_case"
        return {"outcome": "refused", "code": code, "cases": [], "origins": [], "omissions": {}, "refusal_evidence": "not_examined",
                "return_type": return_type, "digest": taught["digest"], "qualname": taught["qualname"], "finding": finding}
    for test in taught["tests"]:
        if test["kind"] not in ("refuses", "rule", "defines"):
            omissions["nondeciding_" + test["kind"]] += len(test["cases"])
            continue
        for row in test["cases"]:
            status, case = _read_case(test, row)
            if status != "decided":
                omissions[status] += 1
                continue
            argument = case["argument"]
            if argument in cases and _result(cases[argument]) != _result(case):
                omissions["conflicting_outcomes"] += 1
                continue
            cases[argument] = case
            deciding = origins.setdefault(argument, [])
            if test["premise"] not in deciding:
                deciding.append(test["premise"])
    chosen = _select(cases, origins)
    if len(cases) > len(chosen):
        omissions["selection_budget"] = len(cases) - len(chosen)
    for kind, skipped in taught["skipped"].items():
        if skipped:
            omissions["teaching_" + kind] = len(skipped)
    result = {
        "outcome": "ready", "code": "project:examples_ready", "digest": taught["digest"], "qualname": taught["qualname"],
        "cases": chosen, "origins": [{"argument": c["argument"], "premises": origins[c["argument"]]} for c in chosen],
        "omissions": dict(omissions), "refusal_evidence": "present" if any(c["kind"] == "raises" for c in chosen) else "none_usable",
    }
    if return_type is not None:
        result["return_type"] = return_type
    for reason in ("invalid_teaching_case", "conflicting_outcomes", "incompatible_outcome"):
        if omissions[reason]:
            return {**result, "outcome": "refused", "code": "project:examples_" + reason}
    if not any(case["kind"] == "returns" for case in chosen):
        return {**result, "outcome": "refused", "code": "project:examples_no_success"}
    return result


def examples(unit: dict, function: str, *, return_type: str | None = None) -> dict:
    """Derive bounded observations without reading the written implementation or external acceptance."""
    refused = {"outcome": "refused", "cases": [], "origins": [], "omissions": {}, "refusal_evidence": "not_examined"}
    if return_type not in (None, "int", "str"):
        return {**refused, "code": "project:examples_return_type"}
    found = [(q, node) for q, kind, node, _ in contract.elements(unit) if kind == "function" and node["function"] == function]
    if len(found) != 1:
        return {**refused, "code": "project:examples_entry"}
    qualname, node = found[0]
    args = premises.parameters(node)
    if args is None or len(args.posonlyargs + args.args) != 1 or args.vararg or args.kwarg or args.kwonlyargs or args.defaults:
        return {**refused, "code": "project:examples_signature"}
    parameter = (args.posonlyargs + args.args)[0].arg
    if (node.get("premises") or {}).get("inputs", {}).get(parameter) not in ("str", "any"):
        return {**refused, "code": "project:examples_input"}
    if detective.sandbox_state() != "sandboxed":
        return {**refused, "code": "project:sandbox_unavailable"}
    taught = teaching.derive(unit, qualname)
    if isinstance(taught, str):
        return {**refused, "code": "project:examples_teaching", "detail": taught}
    try:
        return _receipt(taught, return_type)
    except (KeyError, TypeError, ValueError, SyntaxError, RecursionError) as error:
        return {**refused, "code": "project:examples_invalid_teaching_case", "detail": str(error)}
