"""Review one proposed project translation against the original prose brief.

translate(brief, directory, model_key, previous, chat) returns the recorded
proposal, local judgments, exact semantic residuals and finalized unit if any.
Helpers may have new names and contracts. Independent review binds the entire
translation, including the CLI and the relationships between helpers, to the
original brief on every attempt. The ordinary compiler and authoring gate then
check each function. No acceptance cases or reference implementation enter a
request. This first project interface supports a flat unary string command.

The decode form declares one public callable with its name, parameter,
implementation module and prose, an independent command module and error
convention, and zero to seven other helpers. The public parameter is always
str. The command exports and calls the public declaration by its own name.
The reviewer receives these concrete bindings and the command's observable
behavior before judging the entire translation. A dissent is preserved for the
next attempt. Only declared, semantically read helper calls form graph edges.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

from . import authoring, build, contract, module_layout, repair


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


NAME = {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,63}$"}
TEXT = {"type": "string", "minLength": 1, "maxLength": 2000}
ARG = _object({"name": NAME, "type": {"enum": list(contract.PREMISE_TYPES)}})
PUBLIC = _object({"name": NAME, "parameter": NAME, "implementation_module": NAME, "prose": TEXT})
HELPER = _object({"name": NAME, "implementation_module": NAME, "inputs": {"type": "array", "items": ARG, "minItems": 1, "maxItems": 8}, "prose": TEXT})
COMMAND = _object({"module": NAME, "error_text": TEXT, "error_exit": {"type": "integer", "minimum": 1, "maximum": 125}})
FORM = {"anyOf": [
    _object({"outcome": {"enum": ["proposed"]}, "public": PUBLIC, "command": COMMAND,
             "helpers": {"type": "array", "items": HELPER, "maxItems": 7}}),
    _object({"outcome": {"enum": ["abstain"]}, "reason": TEXT}),
]}


def _declarations(choice):
    public = choice["public"]
    rows = [{**public, "inputs": [{"name": public["parameter"], "type": "str"}]}, *choice["helpers"]]
    names = {row["name"] for row in rows}
    functions, layout = [], {}
    cli = {**choice["command"], "function": public["name"]}
    for row in rows:
        inputs = {arg["name"]: arg["type"] for arg in row["inputs"]}
        if len(inputs) != len(row["inputs"]) or row["name"] in layout:
            return {"outcome": "refused", "code": "project:duplicate_binding", "detail": row["name"]}, [], {}, cli
        functions.append({"name": row["name"], "prose": row["prose"], "inputs": inputs})
        layout[row["name"]] = row["implementation_module"]
    checked = module_layout.check_bindings(layout, cli)
    if checked["outcome"] == "ready":
        for row in functions:
            for parameter in row["inputs"]:
                if not module_layout._name(parameter):
                    return {"outcome": "refused", "code": "layout:parameter_name", "detail": parameter}, functions, layout, cli
                if parameter in names:
                    return {"outcome": "refused", "code": "layout:shadowed_function", "detail": parameter}, functions, layout, cli
    return checked, functions, layout, cli


def _public_interface(public, cli):
    name, parameter, module = public["name"], public["parameter"], cli["module"]
    return {
        "import": f"from {module} import {name}", "implementation": f"{public['implementation_module']}.{name}",
        "python_call": f"{name}({parameter})", "parameter_type": "str", "result_types": ["int", "str"],
        "command": ["python", "-m", module, f"<{parameter}>"], "positional_arguments": 1,
        "on_return": {"stdout": "the returned integer in decimal or the returned text", "stdout_suffix": "\n",
                      "stderr": "", "exit": 0},
        "on_invalid_arity_or_ValueError": {"stdout": "", "stderr": cli["error_text"] + "\n", "exit": cli["error_exit"]},
        "direct_python_exception": "A ValueError raised by the implementation propagates to the Python caller.",
    }


def translate(brief: str, directory: Path, model_key: str, previous: list, chat=None, *, taste=False) -> dict:

    result = {"stage": "proposal", "original": {"prose": brief}, "calls": [], "artifacts": {},
              "confirmations": [], "residuals": [], "code": "project:proposal_unavailable"}
    request = {
        "task": "Design the project from the original brief. Specify each helper in precise executable prose, including refusals, boundary behavior and how its callers use it. Use declared names in prose. Choose simple local module names. Do not write Python bodies.",
        "brief": brief,
        "interface": "Declare the exported callable once in public, with its one string parameter and the module that implements it. command.module is the public import and the python -m name. Use the module named by the original brief for that interface, even when the reusable implementation belongs in another module. The command exports the same callable, invokes it with one string, and handles printing and process exits. List any other functions in helpers. All two or three flat modules must be reachable from the command. Invalid arity or ValueError writes error_text and a newline to stderr with error_exit. Abstain if the brief is incompatible.",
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
    bindings, functions, layout, cli = _declarations(choice)
    spec = {"path": "project_unit.py", "doc": brief, "functions": functions}
    encoded = repair.candidate_key(choice)
    identity = hashlib.sha256(encoded.encode()).hexdigest()
    result.update(spec=spec, layout=layout, cli=cli, identity=identity, stage="translation_review")
    if any(item.get("identity") == identity for item in previous):
        result["code"] = "project:repeated_translation"
        return result
    if bindings["outcome"] != "ready":
        result.update(stage="layout", code=bindings["code"], residuals=[bindings])
        return result
    review = build._review(directory, result, model_key, "project_translation_review", {
        "task": "Independently compare this proposal and its rendered public interface with the entire original brief. Check behavior, exceptions, input alphabet, boundaries, public interfaces and effects. Confirm only if the assembled design covers the brief. On dissent, give one concrete Python call, command argv, or public import. State what the brief requires there, what the proposal permits, and the missing case if relevant.",
        "original": brief, "proposal": choice, "public_interface": _public_interface(choice["public"], cli),
    }, call["identity"], chat)
    if review is None:
        result["code"] = result["residuals"][-1]["code"]
        return result
    draft = authoring.draft(spec, call["identity"])
    build._write(directory, "draft", draft, result)
    if draft["outcome"] != "drafted":
        result.update(stage="draft", code="project:semantic_residual", residuals=draft["residuals"])
        return result
    graph = module_layout.check_edges(draft["contract"], layout, cli)
    if graph["outcome"] != "ready":
        result.update(stage="layout", code=graph["code"], residuals=[graph])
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
    checked = module_layout.check_layout(finalized["contract"], layout, cli)
    if checked["outcome"] != "ready":
        result.update(stage="layout", code=checked["code"], residuals=[checked])
        return result
    build._write(directory, "contract", finalized["contract"], result)
    result.update(stage="construction", code="project:ready", layout_check=checked)
    return result
