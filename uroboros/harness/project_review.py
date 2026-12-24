"""Independently review a project proposal with a grounded objection form.

review(folder, result, model_key, prompt, author, chat) returns the recorded
independent confirmation, or None with a typed residual. A dissent names an
exact brief excerpt and a surface-specific witness. The gate checks that the
witness addresses the disclosed project and agrees with fixed interface facts.
For behavioral obligations the resulting judgment remains the reviewer's
reading of the cited prose. This seat never executes witnesses, supplies new
premises or certifies behavior. One fresh review can replace an unsupported
objection. The retry carries the verifier findings. The original reply stays
in the call and result records.
"""

from __future__ import annotations

import json

from uroboros.semantics.read import read

from . import authoring, build, contract, inquiry_schema, local_calls, premises, repair

_OPERATION = "project_translation_review"
_REASON = {"type": "string", "minLength": 1, "maxLength": 600}
_QUOTE = {"type": "string", "minLength": 1, "maxLength": 300}
_NAME = {"type": "string", "pattern": "^[A-Za-z][A-Za-z0-9_]{0,63}$"}
_STRING = {"type": "string", "maxLength": 256}
_FIELD_TEXT = {"type": "string", "maxLength": 2001}
_FIELDS = {
    "return_type": "Use the exact single declared type.",
    "implementation": "Use the qualified owner of the implementation.",
    "module_separation": "Use same_module or separate_modules for the public import and its implementation.",
    "public_import": "Use the rendered from-import declaration.",
    "positional_arguments": "Use the printed decimal argument count.",
    "success_stdout": "Use the rendered success stdout description.",
    "success_suffix": "Use the exact suffix, including its newline.",
    "error_stderr": "Use the exact configured error stderr, including its newline.",
    "error_exit": "Use the printed decimal exit status.",
}
_REVIEW_GUIDE = (
    "Use confirm, dissent or abstain. For dissent, quote one exact contiguous excerpt from the original "
    "brief and give one concrete witness. Add quotation marks only if they occur in the brief. "
    "Describe the expected behavior and the discrepancy separately. "
    "Python calls take one string, and the supplied argv arguments are literal OS argument strings after the "
    "module name. An empty string is a valid argument. Use proposal_quote to cite the exact helper or public "
    "prose governing the behavior in dispute. For a composed proposal, quote rendered_functions. "
    "For a missing import, name its module and exported function. Use a Python call or argv for exceptions and exits. "
    "For a fixed interface discrepancy, name the field and give its exact actual value, then state the "
    "required value in expected. For a helper dependency, name the caller and callee and use present or absent "
    "for the declared direction. Use abstain to identify an unresolved distinction if you cannot ground an objection."
)


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def _objection(surface, witness, expected=_REASON):
    return _object({"surface": {"enum": [surface]}, "brief_quote": _QUOTE, "witness": _object(witness),
                    "expected": expected, "discrepancy": _REASON})


def _review_form(field_text):
    return {"anyOf": [
        _object({"decision": {"enum": ["confirm", "abstain"]}, "reason": _REASON}),
        _object({"decision": {"enum": ["dissent"]}, "reason": _REASON, "objection": {"anyOf": [
            _objection("python_call", {"function": _NAME, "argument": _STRING, "proposal_quote": _QUOTE}),
            _objection("argv", {"module": _NAME, "arguments": {"type": "array", "items": _STRING, "maxItems": 8},
                                "proposal_quote": _QUOTE}),
            _objection("public_import", {"module": _NAME, "name": _NAME}),
            _objection("structural", {"field": {"enum": list(_FIELDS)}, "actual": field_text}, field_text),
            _objection("structural", {"field": {"enum": ["helper_dependency"]}, "caller": _NAME, "callee": _NAME,
                                      "actual": {"enum": ["present", "absent"]}}, {"enum": ["present", "absent"]}),
        ]}}),
    ]}


REVIEW_FORM = _review_form(_FIELD_TEXT)
# The native converter drops plain maxLength above 2,000. CLI errors can
# contain 2,000 text characters followed by the emitted newline.
_OLLAMA_REVIEW_FORM = _review_form(inquiry_schema.string_form(maximum=2001))


def _structural_issue(witness, expected, prompt):
    field = witness["field"]
    if field == "helper_dependency":
        return _dependency_issue(witness, expected, prompt)
    interface, reading = prompt["public_interface"], prompt["interface_reading"]
    proposal = prompt["proposal"]
    separate = proposal["public"]["implementation_module"] != proposal["command"]["module"]
    actual = {
        "return_type": interface["return_type"],
        "implementation": interface["implementation"],
        "module_separation": "separate_modules" if separate else "same_module",
        "public_import": interface["import"],
        "positional_arguments": str(interface["positional_arguments"]),
        "success_stdout": interface["on_return"]["stdout"],
        "success_suffix": interface["on_return"]["stdout_suffix"],
        "error_stderr": interface["on_invalid_arity_or_ValueError"]["stderr"],
        "error_exit": str(interface["on_invalid_arity_or_ValueError"]["exit"]),
    }[field]
    if witness["actual"] != actual:
        return "The reported actual value disagrees with the rendered interface."
    if expected == actual:
        return "The stated requirement and the rendered value agree."
    if field == "module_separation" and expected not in ("same_module", "separate_modules"):
        return "State whether the public and implementation modules must be the same or separate."
    if field == "return_type" and reading.get("status") == "identified" and reading.get("return_type") != expected:
        return "The stated required type disagrees with the brief's explicit Python declaration."
    if (field == "public_import" and reading.get("status") == "identified"
            and expected != f"from {reading['module']} import {reading['name']}"):
        return "The stated required import disagrees with the brief's explicit Python declaration."
    return None


def _functions(prompt):
    if "rendered_functions" in prompt:
        return prompt["rendered_functions"]
    proposal = prompt["proposal"]
    public = proposal["public"]
    return [{**public, "inputs": {public["parameter"]: "str"}},
            *[{**row, "inputs": {arg["name"]: arg["type"] for arg in row["inputs"]}} for row in proposal["helpers"]]]


def _dependency_issue(witness, expected, prompt):
    declarations = {row["name"]: row for row in _functions(prompt)}
    caller, callee = witness["caller"], witness["callee"]
    if caller not in declarations:
        return "Name a declared caller for the helper dependency."
    expression_calls = prompt.get("expression_helper_calls", {})
    if caller in expression_calls:
        applied = callee in expression_calls[caller]
    elif callee in declarations:
        row = declarations[caller]
        reading = read(row["prose"], {"inputs": row["inputs"], "functions": list(declarations)})
        if reading.premises is None:
            return "The proposed caller could not be read completely, so its dependency is unresolved."
        applied = any(callee in authoring._applied(claim.predicate) for claim in reading.claims)
    else:
        applied = False
    actual = "present" if applied else "absent"
    if witness["actual"] != actual:
        return "The reported dependency disagrees with the declared applications."
    if expected == actual:
        return "The stated requirement and the declared dependency agree."
    return None


def _import_issue(witness, proposal):
    public = proposal["public"]
    binding = witness["module"], witness["name"]
    actual = {(proposal["command"]["module"], public["name"]), (public["implementation_module"], public["name"])}
    actual.update((helper["implementation_module"], helper["name"]) for helper in proposal["helpers"])
    if binding in actual:
        return f"The proposal already declares from {binding[0]} import {binding[1]}."
    return None


def _behavior_issue(surface, witness, prompt):
    proposal = prompt["proposal"]
    public = proposal["public"]
    if surface == "python_call" and witness["function"] != public["name"]:
        return "Name the declared public function in the call."
    if surface == "argv":
        if witness["module"] != proposal["command"]["module"]:
            return "Name the declared command module in argv."
        if any("\x00" in argument for argument in witness["arguments"]):
            return "An OS argument cannot contain a NUL character."
        try:
            for argument in witness["arguments"]:
                argument.encode("utf-8")
        except UnicodeEncodeError:
            return "Use command arguments which can be represented as UTF-8."
    quote = witness["proposal_quote"]
    if not quote.strip() or not any(quote in row["prose"] for row in _functions(prompt)):
        return "Quote the relevant public or helper behavior exactly as proposed."
    return None


def _objection_issues(objection, prompt):
    quote = objection["brief_quote"]
    issues = []
    if not quote.strip() or quote not in prompt["original"]:
        issues.append("Quote the original obligation exactly, without adding quotation marks.")
    surface, witness = objection["surface"], objection["witness"]
    expected, discrepancy = objection["expected"], objection["discrepancy"].strip()
    if not discrepancy or (surface != "structural" and (not expected.strip() or expected.strip() == discrepancy)):
        issues.append("State a concrete requirement and a distinct discrepancy.")
    if surface == "structural":
        surface_issue = _structural_issue(witness, expected, prompt)
    elif surface == "public_import":
        surface_issue = _import_issue(witness, prompt["proposal"])
    else:
        surface_issue = _behavior_issue(surface, witness, prompt)
    if surface_issue:
        issues.append(surface_issue)
    return issues


def _request(prompt, detail=""):
    request = {**prompt, "objection_guide": _REVIEW_GUIDE, "structural_fields": _FIELDS}
    if detail:
        request["review_question"] = f"{detail} Can you ground a discrepancy, confirm, or abstain on this proposal?"
    return request


def recorded_prompt(call):
    """Recover a model request only when its operation, author and admitted raw answer agree."""
    try:
        operation, identity, wire, records = call["operation"], call["identity"], call["request"], call["records"]
        last = records["records"][-1]
        answer = {"answer": call["value"]}
        [message] = wire["payload"]["messages"]
        if (call["outcome"] != "admitted" or records["status"] != "admitted" or last["move"] != "accept"
                or last["admission"] != "admitted" or wire["cassette"] != operation or records["cassette"] != operation
                or not contract._identity_ok(identity) or identity["kind"] != "model"
                or not identity["call"].startswith(operation + ":") or identity["model"] != wire["payload"]["model"]
                or identity["model"] != records["model"] or message["role"] != "user"
                or repair.candidate_key(records["values"]) != repair.candidate_key(answer)
                or repair.candidate_key(json.loads(last["content"])) != repair.candidate_key(answer)
                or not local_calls.matches(answer, wire["payload"]["format"])):
            return None
        return json.loads(message["content"])
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        return None


def replay_confirmation(calls, prompt, authors, unsupported):
    """Verify the recorded review sequence on a freshly rendered whole design."""
    if not 1 <= len(calls) <= 2:
        return None
    prior = list(authors)
    objections = []
    detail = ""
    for index, call in enumerate(calls):
        if call.get("operation") != _OPERATION or repair.candidate_key(recorded_prompt(call)) != repair.candidate_key(_request(prompt, detail)):
            return None
        if any(premises.independence(author, call["identity"]) != "known" for author in prior):
            return None
        value = call["value"]
        if value.get("decision") == "confirm":
            return call if index == len(calls) - 1 and objections == unsupported else None
        if value.get("decision") != "dissent" or not (issues := _objection_issues(value["objection"], prompt)):
            return None
        prior.append(call["identity"])
        detail = " ".join(issues)
        objections.append({"detail": detail, "findings": issues, "objection": value["objection"], "identity": call["identity"]})
    return None


def review(folder, result, model_key, prompt, author, chat):
    """Admit only a fresh explicit confirmation or retain a grounded residual."""
    form = _OLLAMA_REVIEW_FORM if contract.MODELS[model_key].get("api") == "ollama" else REVIEW_FORM
    prior = None
    detail = ""
    for _ in range(2):
        call = build._ask(folder, result, model_key, _OPERATION, _request(prompt, detail), form, chat)
        if call is None:
            return None
        identity = call["identity"]
        for other in (author,) if prior is None else (author, prior):
            status = premises.independence(other, identity)
            if status != "known":
                result["residuals"].append(build._residual(status, "A proposal or review cannot confirm itself."))
                return None
        value = call["value"]
        if value["decision"] == "confirm":
            return call
        if value["decision"] == "abstain":
            result["residuals"].append(build._residual(f"build:{_OPERATION}:abstain", value["reason"]))
            return None
        objection = value["objection"]
        issues = _objection_issues(objection, prompt)
        if not issues:
            result["residuals"].append({**build._residual(f"build:{_OPERATION}:dissent", value["reason"]),
                                        "objection": objection})
            return None
        detail = " ".join(issues)
        unsupported = {"detail": detail, "findings": issues, "objection": objection, "identity": identity}
        result.setdefault("unsupported_objections", []).append(unsupported)
        prior = identity
    result["residuals"].append(build._residual(f"project:{_OPERATION}:unsupported_objection", detail))
    return None
