"""Revise only semantic refusals of a previously reviewed project declaration.

``prepare`` verifies the sealed summary against the old proposal, the fresh
interface form and fresh authoring residuals. ``revise`` asks at most one local
question per refused function, bounded by the project declaration limit. It
returns a candidate, a request for a new design, or a named stop. The caller
must review any changed project independently and author it again.
"""

from __future__ import annotations

import copy
import hashlib

from uroboros.semantics import read

from . import authoring, build, local_calls, premises, project_behavior, repair

MAX_REVISION_CALLS = 8
_OPERATION = "project_behavior_revision"
_REASON = {"type": "string", "minLength": 1, "maxLength": 600}
_RESULT = {"enum": ["int", "str"]}


def _identity(choice: dict) -> str:
    return hashlib.sha256(repair.candidate_key(choice).encode()).hexdigest()


def prepare(brief: str, previous: list, form: dict, declarations) -> dict | None:
    """Recompute the failed semantic read before selecting scoped questions."""
    if not previous:
        return None
    summary = previous[-1]
    basis = summary.get("behavior_basis")
    if summary.get("code") != "project:semantic_residual" or not isinstance(basis, dict):
        return None
    if set(basis) != {"choice", "proposer", "reviewer"}:
        return None
    choice = basis["choice"]
    if not isinstance(choice, dict) or choice.get("outcome") != "proposed" or not local_calls.matches(choice, form):
        return None
    if _identity(choice) != summary.get("identity") or premises.independence(basis["proposer"], basis["reviewer"]) != "known":
        return None
    binds, functions, layout, cli = declarations(choice)
    if binds["outcome"] != "ready" or functions != summary.get("functions") or layout != summary.get("layout") or cli != summary.get("cli"):
        return None
    spec = {"path": "project_unit.py", "doc": brief, "functions": functions}
    draft = authoring.draft(spec, basis["proposer"])
    findings = draft["residuals"]
    if draft["outcome"] != "refused" or not findings or findings != summary.get("residuals"):
        return None
    if any(not finding["code"].startswith("semantics:") or "function" not in finding for finding in findings):
        return None
    open_names = {finding["function"] for finding in findings}
    # Helpers precede callers in this question order so their new declared
    # result types are available in later questions.
    targets = [row["name"] for row in [*functions[1:], functions[0]] if row["name"] in open_names]
    if not 1 <= len(targets) <= MAX_REVISION_CALLS:
        return None
    return {"identity": summary["identity"], "choice": choice, "functions": functions,
            "targets": targets, "residuals": findings, "prior_identities": [basis["proposer"], basis["reviewer"]]}


def _object(fields: dict) -> dict:
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _replace_domain(field: dict, parameters: list, helpers: list) -> dict:
    variant = copy.deepcopy(field)
    items = variant["items"]["anyOf"]
    scoped = []
    for item in items:
        operation = item["properties"]["kind"]["enum"][0]
        if operation == "parameter":
            item["properties"]["name"] = {"enum": parameters}
        if operation == "call":
            if not helpers:
                continue
            item["properties"]["name"] = {"enum": helpers}
        scoped.append(item)
    variant["items"]["anyOf"] = scoped
    return variant


def _form(current: dict, functions: dict) -> dict:
    parameters = list(current["inputs"])
    helpers = [name for name in functions if name != current["name"]]
    alternatives = []
    for item in project_behavior.schema()["anyOf"]:
        properties = item["properties"]
        for field in ("steps", "condition"):
            if field in properties:
                properties[field] = _replace_domain(properties[field], parameters, helpers)
        if properties["kind"]["enum"] == ["delegate"]:
            if not helpers:
                continue
            properties["helper"], properties["parameter"] = {"enum": helpers}, {"enum": parameters}
        alternatives.append(item)
    fields = {"outcome": {"enum": ["replace"]}, "behavior": {"anyOf": alternatives}}
    if "returns" not in current:
        fields["return_type"] = _RESULT
    return {"anyOf": [_object(fields), _object({"outcome": {"enum": ["redesign", "abstain"]}, "reason": _REASON})]}


def _question(brief: str, basis: dict, current: dict, functions: dict, guide: dict) -> dict:
    name = current["name"]
    declarations = [{"name": row["name"], "inputs": row["inputs"], "return_type": row.get("returns")} for row in functions.values()]
    return {
        "task": "Revise only this function's executable behavior. Keep the reviewed names, ordered parameters, input types, module owners and command interface. Add the result type if this helper had none. Use the whole original brief for intended behavior. The reader's refusals identify unread statements and supply no correct result. Choose redesign if these declarations cannot express the brief or abstain to stop.",
        "original": brief, "function": current, "declarations": declarations,
        "scope": {"parameter_names": list(current["inputs"]),
                  "call_arities": {row["name"]: len(row["inputs"]) for row in declarations if row["name"] != name}},
        "residuals": [finding for finding in basis["residuals"] if finding["function"] == name],
        "grammar": guide,
    }


def _compile(basis: dict, replacements: dict, functions: dict) -> tuple:
    choice = copy.deepcopy(basis["choice"])
    choice["outcome"] = "behavior_revision"
    traces, residuals = {}, []
    for row in [choice["public"], *choice["helpers"]]:
        name = row["name"]
        if name not in replacements:
            continue
        selected = replacements[name]
        declaration = functions[name]
        compiled = project_behavior.compile_behavior(selected["behavior"], function=name, functions=functions)
        traces[name] = compiled["trace"]
        if compiled["outcome"] != "rendered":
            residuals.extend(compiled["residuals"])
            continue
        prose = compiled["prose"]
        reading = read(prose, {"inputs": declaration["inputs"], "functions": list(functions)})
        if reading.premises is None:
            residuals.extend({"code": "semantics:" + span["why"], "detail": span, "function": name} for span in reading.refused)
            continue
        row.update(prose=prose, return_type=declaration["returns"])
    return choice, traces, residuals


def revise(brief, basis, directory, result, model_key, chat, guide):
    """Acquire one answer per open function and retain every local decision."""
    replacements, identities = {}, []
    functions = {row["name"]: dict(row) for row in basis["functions"]}
    result["behavior_revision"] = {"basis": basis["identity"], "targets": basis["targets"], "call_budget": MAX_REVISION_CALLS}
    for name in basis["targets"]:
        current = functions[name]
        call = build._ask(directory, result, model_key, _OPERATION, _question(brief, basis, current, functions, guide),
                          _form(current, functions), chat, name)
        if call is None:
            return {"outcome": "refused", "code": result["residuals"][-1]["code"]}
        identity = call["identity"]
        if any(premises.independence(other, identity) != "known" for other in [*basis["prior_identities"], *identities]):
            code = "project:behavior_revision_reused_identity"
            result["residuals"].append({"code": code, "detail": identity, "function": name})
            return {"outcome": "refused", "code": code}
        identities.append(identity)
        value = call["value"]
        if value["outcome"] != "replace":
            result["behavior_revision"].update(decision=value["outcome"], reason=value["reason"])
            return {"outcome": value["outcome"], "reason": value["reason"]}
        if "return_type" in value:
            current["returns"] = value["return_type"]
        replacements[name] = value
    choice, traces, findings = _compile(basis, replacements, functions)
    build._write(directory, "behavior-revision", {
        "basis": basis["identity"], "replacements": replacements, "traces": traces, "residuals": findings,
    }, result)
    if findings:
        result["residuals"].extend(findings)
        return {"outcome": "refused", "code": "project:semantic_residual"}
    return {"outcome": "replaced", "choice": choice, "traces": traces, "identities": identities}
