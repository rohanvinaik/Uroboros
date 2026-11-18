"""Review one proposed project translation against the original prose brief.

translate(brief, directory, model_key, previous, chat) returns the recorded
proposal, local judgments, exact semantic residuals and finalized unit if any.
Helpers may have new names and contracts. Independent review binds the entire
translation, including the CLI and the relationships between helpers, to the
original brief on every attempt. The ordinary compiler and authoring gate then
check each function. No acceptance cases or reference implementation enter a
request. This first project interface supports a flat unary string command.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import authoring, build, contract, repair


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


NAME = {"type": "string", "pattern": "[A-Za-z][A-Za-z0-9_]{0,63}"}
TEXT = {"type": "string", "minLength": 1, "maxLength": 2000}
ARG = _object({"name": NAME, "type": {"enum": list(contract.PREMISE_TYPES)}})
FUNCTION = _object({"name": NAME, "module": NAME, "inputs": {"type": "array", "items": ARG, "minItems": 1, "maxItems": 8}, "prose": TEXT})
CLI = _object({"module": NAME, "function": NAME, "error_text": TEXT, "error_exit": {"type": "integer", "minimum": 1, "maximum": 125}})
FORM = {"anyOf": [
    _object({"outcome": {"enum": ["proposed"]}, "functions": {"type": "array", "items": FUNCTION, "minItems": 1, "maxItems": 8}, "cli": CLI}),
    _object({"outcome": {"enum": ["abstain"]}, "reason": TEXT}),
]}


def translate(brief: str, directory: Path, model_key: str, previous: list, chat=None, *, taste=False) -> dict:
    from . import module_layout

    result = {"stage": "proposal", "original": {"prose": brief}, "calls": [], "artifacts": {},
              "confirmations": [], "residuals": [], "code": "project:proposal_unavailable"}
    request = {
        "task": "Design the project from the original brief. Specify each helper in precise executable prose, including refusals, boundary behavior and how its callers use it. Use declared names in prose. Choose simple local module names. Do not write Python bodies.",
        "brief": brief,
        "interface": "Two or three flat modules. python -m MODULE takes one string, calls FUNCTION, prints its result and a newline. Invalid arity or ValueError writes error_text and a newline to stderr with error_exit. The entry module exports FUNCTION. Abstain if the brief is incompatible.",
        "reader": "Use simple sentences, for example 'Return x plus 7.' or 'Return scale(x) times n.' Parameter names must match the declarations. Preserve every obligation even where the semantic reader may have to abstain.",
        "previous_attempts": previous,
    }
    if taste:
        request["design_guidance"] = (
            "Keep printing and process exit at the command boundary. Give each helper a responsibility "
            "that can be checked through its inputs and result. Inspect shared state and the number "
            "of interfaces a change would affect. These are design preferences."
        )
    call = build._ask(directory, result, model_key, "project_translation", request, FORM, chat)
    if call is None:
        return result
    choice = call["value"]
    if choice["outcome"] == "abstain":
        result.update(code="project:translation_abstained", residuals=[{"code": "project:translation_abstained", "detail": choice["reason"]}])
        return result
    functions, layout = [], {}
    for row in choice["functions"]:
        inputs = {arg["name"]: arg["type"] for arg in row["inputs"]}
        if len(inputs) != len(row["inputs"]) or row["name"] in layout:
            result.update(code="project:duplicate_binding", residuals=[{"code": "project:duplicate_binding", "detail": row["name"]}])
            return result
        functions.append({"name": row["name"], "prose": row["prose"], "inputs": inputs})
        layout[row["name"]] = row["module"]
    spec = {"path": "project_unit.py", "doc": brief, "functions": functions}
    encoded = repair.candidate_key({"functions": functions, "layout": layout, "cli": choice["cli"]})
    identity = hashlib.sha256(encoded.encode()).hexdigest()
    result.update(spec=spec, layout=layout, cli=choice["cli"], identity=identity, stage="translation_review")
    if any(item.get("identity") == identity for item in previous):
        result["code"] = "project:repeated_translation"
        return result
    review = build._review(directory, result, model_key, "project_translation_review", {
        "task": "Independently compare this proposed division of responsibilities and CLI with the entire original brief. Check all behavior, exceptions, input alphabet, boundaries, public interfaces and effects. Confirm only if the assembled design covers the brief. Identify an exact missing or conflicting obligation on dissent.",
        "original": brief, "proposal": choice, "cli_convention": request["interface"],
    }, call["identity"], chat)
    if review is None:
        result["code"] = result["residuals"][-1]["code"]
        return result
    draft = authoring.draft(spec, call["identity"])
    build._write(directory, "draft", draft, result)
    if draft["outcome"] != "drafted":
        result.update(stage="draft", code="project:semantic_residual", residuals=draft["residuals"])
        return result
    # Each helper is reviewed against its approved specification in the context
    # of the whole translation. The earlier independent review binds that spec
    # to the original. Keeping both sheets avoids attributing the whole CLI to
    # an individual helper.
    confirmation = {**result, "original": spec}
    unit = build._confirm(directory, confirmation, draft["contract"], model_key, chat)
    if unit is None:
        result.update(stage="confirmation", code=result["residuals"][-1]["code"])
        return result
    finalized = authoring.finalize(unit)
    build._write(directory, "finalized", finalized, result)
    if finalized["outcome"] != "written":
        result.update(stage="finalization", code="project:authoring_residual", residuals=finalized["residuals"])
        return result
    checked = module_layout.check_layout(finalized["contract"], layout, choice["cli"])
    if checked["outcome"] != "ready":
        result.update(stage="layout", code=checked["code"], residuals=[checked])
        return result
    build._write(directory, "contract", finalized["contract"], result)
    result.update(stage="construction", code="project:ready", layout_check=checked)
    return result
