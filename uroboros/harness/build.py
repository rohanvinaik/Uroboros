"""One recorded brief-to-line build, with independent local confirmation.

``build(spec, out, model_key, *, chat=None, runner=None, target=None, ceiling=2,
inquiry_budget=2, taste=False, learning_memory_file=None, learning_budget=2, design_budget=0,
source_expressions=False, operation_frames=False) -> dict`` accepts either a framed brief
``{path, doc, functions: [{name, prose, inputs}], authored?: identity, semantic?: frame, form?: seat_form}`` or free
prose ``{path, prose}``. ``out`` must be a fresh directory. The existing local
wire owns model invocation and creates every local-call identity.

A free brief first receives a bounded structure proposal whose function prose
must be verbatim supporting text. With operation_frames enabled, the proposal
may select a supported semantic operation and cite its obligations. A distinct call reviews that structure against
the whole original. Semantic reading then derives proposed premises. Each
function's generated restatement is independently compared with the original
intent, through a fresh call which may confirm, dissent or abstain. A failed
literal dissent claim carries its checked basis to one fresh comparison of
the same authorized scope. Supplied
framed intent's fallback person identity records input provenance only; it never
records human review or confirmation. Free prose uses the actual proposer identity.

Confirmed drafts pass authoring.finalize before line.execute_line runs in local
mode, with the caller's repair ceiling, inquiry budget and optional taste flag.
An operator's seat form supplies the open scaffold and intent tests directly.
The independent review covers that exact form before the ordinary line gate.
With design_budget > 0, project.run owns bounded construction revisions around
that line. The API default zero preserves existing callers; the installed build
command defaults to two. Its checkpoint is out/project/project.json. This is a
single-module construction loop, not multi-module synthesis or intent revision.
The line owns code writing, inquiry, mutation measurement, admission and taste.
An authored semantic frame is kept out of framing and confirmation. After
finalization it adds declaration-bound obligations to the contract before
dispatch into the direct or bounded design route. The frame and plans are
retained in ``semantic.json``.
Stage 17: restored learning memory is validated before output or model calls;
the same file and bounded learning-question budget pass to the line. The default
budget is two questions per open function. Retained constraints apply at budget
zero, and the learner's exact deciders alone resolve candidate behavior.
This adapter does not judge a witness or turn a hypothesis into observed evidence.

The result carries outcome, stage, original, spec, author, calls, draft,
confirmations, finalized, line, residuals and artifact paths. Pre-line failures
are ``refused`` with named residuals; a line outcome is retained exactly. The
original brief, intermediate contracts, every local request/reply/identity and
the final build record are persisted under out. No dissent, missing premise,
unavailable call or unsupported reading becomes a successful build.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path

from . import (
    authoring,
    confirmation,
    contract,
    line,
    local_calls,
    module_source,
    premises,
    premises_review,
    repair,
)

REVIEW_FORM = {
    "type": "object",
    "properties": {
        "decision": {"enum": ["confirm", "dissent", "abstain"]},
        "reason": {"type": "string", "minLength": 1, "maxLength": 2000},
    },
    "required": ["decision", "reason"], "additionalProperties": False,
}

FRAME_REVIEW_FORM = copy.deepcopy(REVIEW_FORM)
FRAME_REVIEW_FORM["properties"]["objection"] = {
    "anyOf": [
        {
            "type": "object",
            "properties": {
                "kind": {"enum": ["structure"]},
                "source_excerpt": {"type": "string", "minLength": 1, "maxLength": 500},
                "proposal_excerpt": {"type": "string", "minLength": 1, "maxLength": 500},
            },
            "required": ["kind", "source_excerpt", "proposal_excerpt"],
            "additionalProperties": False,
        },
        {
            "type": "object",
            "properties": {
                "kind": {"enum": ["intent"]},
                "source_excerpt": {"type": "string", "minLength": 1, "maxLength": 500},
                "question": {"type": "string", "minLength": 1, "maxLength": 500},
            },
            "required": ["kind", "source_excerpt", "question"],
            "additionalProperties": False,
        },
    ],
}

FRAME_FORM = {
    "type": "object",
    "properties": {
        "outcome": {"enum": ["proposed", "abstain"]},
        "reason": {"type": "string", "minLength": 1, "maxLength": 2000},
        "doc": {"type": "string", "maxLength": 2000},
        "functions": {
            "type": "array", "maxItems": 16,
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "minLength": 1, "maxLength": 80},
                    "prose": {"type": "string", "minLength": 1, "maxLength": 16000},
                    "inputs": {"type": "object", "additionalProperties": {"enum": list(contract.PREMISE_TYPES)}},
                },
                "required": ["name", "prose", "inputs"], "additionalProperties": False,
            },
        },
    },
    "required": ["outcome", "reason", "doc", "functions"], "additionalProperties": False,
}


def _operation_form(kind: str, role: str, clauses: tuple[str, ...], **fields: dict) -> dict:
    return {
        "type": "object",
        "properties": {
            "kind": {"enum": [kind]},
            role: {"type": "string", "minLength": 1, "maxLength": 80},
            **fields,
            "clauses": {
                "type": "object",
                "properties": {clause: {"type": "string", "minLength": 1, "maxLength": 16000} for clause in clauses},
                "required": list(clauses), "additionalProperties": False,
            },
        },
        "required": ["kind", role, *fields, "clauses"], "additionalProperties": False,
    }


OPERATION_FRAME_FORM = copy.deepcopy(FRAME_FORM)

READING_REVISION_FORM = {
    "type": "object",
    "properties": {
        "outcome": {"enum": ["restated", "abstain"]},
        "reason": {"type": "string", "minLength": 1, "maxLength": 2000},
        "clauses": {
            "type": "array", "maxItems": 12,
            "items": {
                "type": "object",
                "properties": {
                    "source": {"type": "string", "minLength": 1, "maxLength": 2000},
                    "read_as": {"type": "string", "minLength": 1, "maxLength": 2000},
                },
                "required": ["source", "read_as"], "additionalProperties": False,
            },
        },
    },
    "required": ["outcome", "reason", "clauses"], "additionalProperties": False,
}
OPERATION_FRAME_FORM["properties"]["functions"]["items"]["properties"].update(
    returns={"enum": ["int", "str"]},
    operation={"anyOf": [
        _operation_form("least_sufficient_count", "quantity", ("cover", "minimal", "whole"),
                        capacity_per_unit={"type": "integer", "minimum": 1}),
        _operation_form("lower_median", "collection", ("below", "at_or_below", "kind", "empty", "state")),
    ]},
)


def _residual(code: str, detail: object, function: str | None = None) -> dict:
    return {"code": code, "detail": detail, **({"function": function} if function else {})}


def _write(folder: Path, name: str, value: object, result: dict) -> None:
    path = folder / f"{name}.json"
    path.write_text(json.dumps(value, ensure_ascii=False, indent=1, allow_nan=False) + "\n")
    result["artifacts"][name] = str(path)


def _finish(folder: Path | None, result: dict) -> dict:
    if folder is not None:
        result["artifacts"]["build"] = str(folder / "build.json")
        try:
            _write(folder, "build", result, result)
        except (OSError, TypeError, ValueError) as exc:
            result.update(outcome="refused", stage="artifacts")
            result["residuals"].append(_residual("build:artifact_error", {"error": type(exc).__name__, "detail": str(exc)}))
    return result


def _input_findings(spec: object, model_key: object, ceiling: object, inquiry_budget: object, taste: object,
                    source_expressions: object) -> list:
    if not isinstance(model_key, str) or model_key not in contract.MODELS:
        return [_residual("build:unknown_model", model_key)]
    if type(ceiling) is not int or ceiling < 1 or type(inquiry_budget) is not int or not 0 <= inquiry_budget <= 8 or type(taste) is not bool:
        return [_residual("build:options", "ceiling must be >= 1, inquiry_budget between 0 and 8, and taste a boolean")]
    if type(source_expressions) is not bool:
        return [_residual("build:options", "source_expressions must be a boolean")]
    if not isinstance(spec, dict):
        return [_residual("build:spec", "expected a framed brief or {path, prose}")]
    keys = set(spec)
    framed = {"path", "doc", "functions"}
    if keys not in ({"path", "prose", "interface"}, {"path", "prose"}) and not framed <= keys <= framed | {"authored", "semantic", "form"}:
        return [_residual("build:spec", "unsupported or missing brief fields")]
    if "form" in spec and "semantic" in spec:
        return [_residual("build:form:ambiguous_authority", "Use one authored form or public semantic attachment.")]
    if not authoring._path(spec.get("path")):
        return [_residual("authoring:path", "path must name a relative Python module")]
    if "prose" in spec and (not isinstance(spec["prose"], str) or not spec["prose"].strip() or len(spec["prose"]) > 64000):
        return [_residual("build:prose", "free prose must be nonempty and at most 64000 characters")]
    if "authored" in spec and not contract._identity_ok(spec["authored"]):
        return [_residual("build:author_identity", "authored must be a typed person/model identity")]
    return []


def _ask(folder: Path, result: dict, model_key: str, operation: str, prompt: dict, form: dict, chat, function: str | None = None) -> dict | None:
    """Keep the exact local wire record, including an unavailable call's own status."""
    try:
        call = local_calls.ask(model_key, json.dumps(prompt, ensure_ascii=False), form, operation, chat=chat)
    except Exception as exc:  # noqa: BLE001 — adapter faults are retained as named call evidence
        call = {"outcome": "error", "error": type(exc).__name__, "reason": str(exc), "value": None}
    result["calls"].append({"operation": operation, **({"function": function} if function else {}), **call})
    _write(folder, "calls", result["calls"], result)
    failure = call_failure(call, operation, function)
    if failure is not None:
        result["residuals"].append(failure)
        return None
    return call


def call_failure(call, operation, function):
    """The typed hand-back for an unavailable or unattributed call."""
    if call.get("outcome") != "admitted":
        return _residual("build:call:" + str(call.get("outcome", "missing")), {"operation": operation, "reason": call.get("reason")}, function)
    identity = call.get("identity")
    if not isinstance(identity, dict) or not contract._identity_ok(identity) or identity["kind"] != "model":
        return _residual("build:call_identity", "a model call must carry its actual local identity", function)
    return None


def _frame_route(value, original, framed):
    """Interpret one review on the exact text it reviewed."""
    decision = value["decision"]
    objection = value.get("objection")
    if objection is None:
        return "accept_frame" if decision == "confirm" else f"review_{decision}"
    if decision == "confirm":
        return "conflicting_review"
    source = objection["source_excerpt"]
    if not source.strip() or source not in original["prose"]:
        return "unattested_objection"
    if objection["kind"] == "intent":
        return "ask_intent" if objection["question"].strip() else "unattested_objection"
    excerpt = objection["proposal_excerpt"]
    if not excerpt.strip() or excerpt not in json.dumps(framed, ensure_ascii=False):
        return "unattested_objection"
    return "revise_frame"


def _attest_frame(folder, result, model_key, previous, framed, author, chat, rejected):
    """Record one independently reviewed proposal and its permitted successor."""
    original = result["original"]
    call = _ask(folder, result, model_key, "build_frame_review", {
        "task": "Independently review the structural proposal against the full original brief. Set decision to "
                "confirm when it covers the intent and adds no requirements. If you find a correctable error, "
                "set decision to dissent and include a structure objection quoting exact prose and proposal excerpts. "
                "If a user choice changes behavior, set decision to abstain and give an intent objection with one "
                "question. Abstain without an objection only when you cannot reach a decision.",
        "original": original, "proposal": framed,
        "boundary": "This reviews structure only. It does not confirm generated premises or certify code.",
    }, FRAME_REVIEW_FORM, chat)
    if call is None:
        return None
    if any(premises.independence(actor, call["identity"]) != "known" for actor in (*previous, author)):
        result["residuals"].append(_residual("premises:not_independent", "A proposal requires a fresh independent review."))
        return None
    value = call["value"]
    action = _frame_route(value, original, framed)
    if action == "revise_frame" and rejected is not None:
        action = "revision_exhausted"
    receipt = {
        "action": action,
        "original_sha256": hashlib.sha256(repair.candidate_key(original).encode()).hexdigest(),
        "proposal_sha256": hashlib.sha256(repair.candidate_key(framed).encode()).hexdigest(),
        "proposal": framed, "author": author, "reviewer": call["identity"], "review": value,
    }
    if rejected is not None:
        receipt["revises"] = rejected["proposal_sha256"]
    result.setdefault("framing", []).append(receipt)
    _write(folder, "framing", result["framing"], result)
    return receipt


def _frame(folder: Path, result: dict, model_key: str, chat, *, operation_frames: bool = False) -> tuple:
    original = result["original"]
    prompt = {
        "task": "Propose only the module's function names, parameter names and premise types. Do not implement code, write tests or add requirements.",
        "original": original,
        "constraints": [
            "Each function prose must be one exact contiguous excerpt of the original, with its complete supporting sentences.",
            "Cover the whole stated intent across the functions. Preserve uncertainty; abstain if framing requires an unstated requirement.",
            "At most 16 functions and 16 parameters per function. The caller fixes the output path.",
        ],
    }
    form = FRAME_FORM
    if operation_frames:
        form = OPERATION_FRAME_FORM
        prompt["task"] = ("Propose module and function declarations. When the brief supports an available semantic operation, "
                          "propose its roles and quote the supporting clauses. Do not implement code, write tests or add requirements.")
        prompt["constraints"].extend([
            "Omit operation to use ordinary prose framing when neither operation fits. Declare returns only when the brief supports it.",
            ("For least_sufficient_count, quantity names the single nonnegative int input and capacity_per_unit is the positive "
             "whole-number capacity per unit. Cite coverage for cover, using the fewest units for minimal, "
             "and the whole-number result for whole."),
            ("For lower_median, collection names the single list-of-integers input. Cite the lower-middle rank counting duplicates "
             "separately for below and at_or_below, the exact integer result for kind, ValueError on empty input for empty, "
             "and preserving input and order for state."),
            "Every clause must be a contiguous quotation from that function's prose and support the named obligation.",
        ])
    previous = ()
    rejected = None
    structural = module_source.structure(original["prose"])
    if structural:
        result["source_declarations"] = structural
    for attempt in range(2):
        operation = "build_frame_revision" if attempt else "build_frame"
        proposed = _ask(folder, result, model_key, operation, prompt, form, chat)
        if proposed is None:
            return None, None
        value, author = proposed["value"], proposed["identity"]
        if any(premises.independence(actor, author) != "known" for actor in previous):
            result["residuals"].append(_residual("premises:not_independent", "The reviser must use a fresh call."))
            return None, None
        if value["outcome"] != "proposed":
            result["residuals"].append(_residual("build:frame:abstain", value["reason"]))
            return None, None
        unique, duplicate = {}, []
        for index, function in enumerate(value["functions"]):
            key = repair.candidate_key(function), tuple(function["inputs"])
            if key in unique:
                duplicate.append({"index": index, "same_as": unique[key][0]})
            else:
                unique[key] = index, copy.deepcopy(function)
        if duplicate:
            result.setdefault("framing_duplicates", []).append({"proposer": author, "duplicates": duplicate})
        framed = {"path": original["path"], "doc": value["doc"],
                  "functions": [function for _, function in unique.values()]}
        if not framed["functions"] and len(structural) == 1 and structural[0]["path"] in (None, framed["path"]):
            framed["doc"] = framed["doc"] or f"Module {framed['path']}."
            framed["functions"] = [{**structural[0]["declaration"], "prose": original["prose"]}]
            result["structural_seed"] = structural[0]
        mismatched = _bind_source_declarations(framed, structural)
        if mismatched and not attempt:
            result.setdefault("framing_conflicts", []).append({"proposal": framed, "source": mismatched})
            previous = (author,)
            prompt = {**prompt, "rejected_proposal": framed, "source_declarations": structural,
                      "task": "Revise the declarations to preserve the exact signatures and path in the original."}
            continue
        if mismatched:
            result["residuals"].append(_residual("build:frame:source_conflict", mismatched))
            return None, None
        findings = authoring._spec_findings(framed, author)
        if not findings:
            for function in framed["functions"]:
                if function["prose"] not in original["prose"]:
                    findings.append(_residual("build:frame:unsupported_prose", "function prose is not a verbatim supporting excerpt", function["name"]))
                if len(function["inputs"]) > 16:
                    findings.append(_residual("build:frame:input_bound", "at most 16 parameters are admitted", function["name"]))
        if rejected is not None and framed["functions"] == rejected["proposal"]["functions"]:
            findings.append(_residual("build:frame:repeated_structure", rejected["proposal_sha256"]))
        result["residuals"].extend(findings)
        if findings:
            return None, None
        result["spec"] = framed
        _write(folder, "proposal", framed, result)
        review = _attest_frame(folder, result, model_key, previous, framed, author, chat, rejected)
        if review is None:
            return None, None
        action, value = review["action"], review["review"]
        if action == "accept_frame":
            return framed, author
        if action == "revise_frame":
            previous = (author, review["reviewer"])
            rejected = review
            prompt = {**prompt, "rejected_proposal": framed, "independent_objection": value,
                      "task": "Revise the proposal against the same original brief. Address the cited structural "
                              "objection and preserve the supported intent. A fresh call will review the revision. "
                              "Abstain if a user choice is required."}
            continue
        if action == "ask_intent":
            finding = _residual("build:frame:intent_open", value["objection"])
        elif action == "revision_exhausted":
            finding = _residual("build:frame:revision_exhausted", value)
        elif action in {"conflicting_review", "unattested_objection"}:
            finding = _residual("build:frame:" + action, value)
        else:
            finding = _residual("build:build_frame_review:" + value["decision"], value["reason"])
        result["residuals"].append(finding)
        return None, None
    return None, None


def _bind_source_declarations(framed, structural):
    """Carry exact annotations into the same independently reviewed frame."""
    mismatched = []
    for row in structural:
        candidates = [function for function in framed["functions"] if module_source.conforms(function, row)]
        if len(candidates) != 1 or row["path"] not in (None, framed["path"]):
            mismatched.append(row)
        elif "returns" in row["declaration"]:
            candidates[0]["returns"] = row["declaration"]["returns"]
    return mismatched


def _confirmed_project_review(result: dict, project: dict) -> bool:
    reviewer = project["reviewer"]
    calls = [call for call in result["calls"] if call.get("operation") == "project_translation_review"
             and call.get("identity") == reviewer and call.get("outcome") == "admitted"
             and (call.get("value") or {}).get("decision") == "confirm"]
    return len(calls) == 1 and all(premises.independence(author, reviewer) == "known" for author in project["authors"])


def _review_callable(folder, result, model_key, prompt, compiled, chat, project):
    """Keep one independent reconsideration for a quotation absent from its cited source."""
    qualname = compiled["qualname"]
    sources = confirmation.objection_sources(prompt["sheet"])
    form = confirmation.project_review_form(sources)
    earlier = [compiled["authored"], *project["authors"], project["reviewer"]]
    earlier.extend(row["identity"] for row in result["calls"] if row["operation"] == "build_confirm" and "identity" in row)
    for _ in range(2):
        call = _ask(folder, result, model_key, "build_confirm", prompt, form, chat, qualname)
        if call is None:
            return None
        if any(premises.independence(prior, call["identity"]) != "known" for prior in earlier):
            result["residuals"].append(_residual("premises:not_independent", "The callable reviewer must be a fresh call.", qualname))
            return None
        value = call["value"]
        if value["decision"] == "confirm":
            return call
        if value["decision"] == "abstain":
            result["residuals"].append(_residual("build:build_confirm:abstain", value["reason"], qualname))
            return None
        source, quote = value["source"], value["quote"]
        if confirmation.quote_present(quote, sources[source]):
            finding = _residual("build:build_confirm:dissent", value["reason"], qualname)
            result["residuals"].append({**finding, "source": source, "quote": quote})
            return None
        finding = {"function": qualname, "identity": call["identity"], "source": source, "quote": quote,
                   "code": "project:callable_quote_absent"}
        result.setdefault("unsupported_callable_objections", []).append(finding)
        earlier.append(call["identity"])
        prompt = {**prompt, "review_question": f"The previous excerpt did not occur in {source}. "
                  "Compare the original sheet afresh. You may confirm, cite a difference, or abstain."}
    result["residuals"].append(_residual("project:callable_review_unsupported_objection",
                                         "Two independent objections lacked an excerpt in their cited source.", qualname))
    return None


def _ordinary_review(folder, result, model_key, prompt, form, compiled, required, chat):
    """Route the exact reviewed scope through confirmation or one evidence-bound recheck."""
    qualname = compiled["qualname"]
    earlier = [compiled["authored"], *(row["identity"] for row in result["calls"] if "identity" in row)]
    for attempt in range(2):
        call = _ask(folder, result, model_key, "build_confirm", prompt, form, chat, qualname)
        if call is None:
            return None
        failure = independence_failure(earlier, call["identity"], qualname)
        if failure is not None:
            result["residuals"].append(failure)
            return None
        value = call["value"]
        action, checked = confirmation.ordinary_decision(prompt["sheet"], value, required, retry=bool(attempt))
        result.setdefault("premise_reviews", []).append(_premise_review_row(qualname, call, prompt, action, checked))
        _write(folder, "confirmation-reviews", result["premise_reviews"], result)
        if action == "confirm":
            return call
        if action == "recheck":
            earlier.append(call["identity"])
            prompt = confirmation.recheck(prompt, checked)
            continue
        result["residuals"].append(ordinary_refusal(action, qualname, value, checked, required))
        return None
    return None


def independence_failure(earlier, identity, qualname):
    if any(premises.independence(prior, identity) != "known" for prior in earlier):
        return _residual("premises:not_independent", "The premise reviewer must be a fresh call.", qualname)
    return None


def ordinary_refusal(action, qualname, value, grounding, required):
    codes = {"coverage_open": "build:confirmation:coverage_open",
             "objection_unresolved": "build:confirmation:unsupported_objection",
             "dissent": "build:build_confirm:dissent", "abstain": "build:build_confirm:abstain"}
    details = {"coverage_open": required, "objection_unresolved": grounding,
               "dissent": {"reason": value["reason"], "objection": value.get("objection"), "grounding": grounding},
               "abstain": value["reason"]}
    return _residual(codes[action], details[action], qualname)


def _premise_review_row(qualname, call, prompt, action, grounding):
    return {
        "function": qualname, "identity": call["identity"], "decision": call["value"]["decision"],
        "action": action, "sheet_sha256": hashlib.sha256(json.dumps(prompt["sheet"], ensure_ascii=False).encode()).hexdigest(),
        **({"grounding": grounding} if grounding is not None else {}),
    }


def _review_receipt(call: dict, restatement: str, view: str) -> dict:
    """What the confirmation's reviewer saw, bound to the admitted call: the view's hash, the canonical restatement's
    hash (the digest the confirmation records), and the hash of the exact wire content that call was given. The wire
    request itself stays in ``calls`` under the same identity."""
    try:
        wire = call["request"]["payload"]["messages"][0]["content"]
        wired = hashlib.sha256(wire.encode()).hexdigest()
    except (KeyError, IndexError, TypeError, AttributeError):
        wired = None
    return {"mode": premises_review.MODE, "view_sha256": hashlib.sha256(view.encode()).hexdigest(),
            "restatement_sha256": hashlib.sha256(restatement.encode()).hexdigest(), "wire_sha256": wired}


def _form_signature(node: dict, declaration: dict) -> bool:
    """Pin the public call frame even when the submitted form leaves all code open."""
    framed = authoring._signature(declaration["inputs"], declaration.get("returns"))
    if "ast_template" not in node:
        node["ast_template"] = {"signature": framed, "code": {"$slot": "body"}, "choices": {}, "holes": {"body": "body"}}
        return True
    bound = premises.parameters(node)
    signature = node["ast_template"].get("signature") or {}
    return (bound is not None and [arg.arg for arg in bound.args] == list(declaration["inputs"])
            and not (bound.posonlyargs or bound.kwonlyargs or bound.vararg or bound.kwarg or bound.defaults
                     or signature.get("decorator_list") or signature.get("type_params"))
            and ("returns" not in declaration or signature.get("returns") == framed["returns"]))


def _form_draft(spec: dict, author: dict, form: object) -> dict:
    """Seat an operator's open form against the same path and function declarations."""
    findings = authoring._spec_findings(spec, author)
    result = {"outcome": "refused", "contract": None, "residuals": findings, "readings": []}
    if findings:
        return result
    status, seated = contract.seat_contract(form)
    if status == "ok":
        status = contract.seat_verdict(seated, spec["path"], [], [])
    if status != "ok":
        findings.append(_residual("build:form:" + status, "The authored seat form could not be admitted."))
        return result
    declarations = {item["name"]: item for item in spec["functions"]}
    functions = contract.call_order(seated)
    if set(functions) != declarations.keys():
        findings.append(_residual("build:form:functions", "The form must target exactly the framed module functions."))
        return result
    for name in functions:
        node = contract._find(seated, name)[0]
        proposal = node.get("premises", {})
        declared = declarations[name]
        if proposal.get("inputs") != declared["inputs"] or proposal.get("status") != "proposed":
            findings.append(_residual("build:form:premises", "The form requires proposed premises for the framed inputs.", name))
        elif proposal.get("authored", author) != author:
            findings.append(_residual("build:form:author", "The form and brief declare different authors.", name))
        elif (node["doc"]["prose"] != declared["prose"]
              or "operation" in declared or node.get("writer_test_view") is not None
              or node["intent_test"].get("derived") or not _form_signature(node, declared)):
            findings.append(_residual("build:form:scope", "The form's scaffold and tests must agree with the framed declarations.", name))
        else:
            proposal["authored"] = author
    return result if findings else {**result, "outcome": "drafted", "contract": seated}


def _form_review(draft: dict, qualname: str, prompt: dict) -> str:
    """Send the exact authored scope and executable tests on the independent wire."""
    node = contract._find(draft, qualname)[0]
    scope = {
        "path": draft["path"], "domain": node.get("domain"), "doc": node["doc"],
        "scaffold": node.get("ast_template"), "module_imports": draft["imports"],
        "dependencies": contract.callees(draft).get(qualname, []),
        "test_imports": draft["test_imports"], "intent_test": node["intent_test"],
        "premises": {key: value for key, value in node["premises"].items() if key not in {"status", "authored"}},
    }
    digest = hashlib.sha256(repair.candidate_key(scope).encode()).hexdigest()
    prompt["sheet"]["authored_scope_and_tests"] = scope
    prompt["instructions"] += (
        " Review the supplied authored scope and executable tests alongside the restatement. "
        "Confirm only if both reflect the framed brief and the tests add no unstated requirements."
    )
    return digest


def ordinary_material(result, draft, compiled):
    """Reproduce the full ordinary comparison from its source and compiled draft."""
    original, spec = result["original"], result["spec"]
    qualname = compiled["qualname"]
    prompt = confirmation.request(original, spec, qualname, premises_review.view(compiled), view=True)
    if "source_links" in compiled:
        prompt["sheet"]["compiled_source_links"] = compiled["source_links"]
    scope_digest = _form_review(draft, qualname, prompt) if "form" in original else None
    required = _review_coverage(prompt, (result.get("reading_revision") or {}).get("coverage"))
    declaration = next(item for item in spec["functions"] if item["name"] == compiled["function"])
    citations = confirmation.intent_citations(original, spec, declaration)
    form = confirmation.ordinary_review(prompt, compiled, declaration, framed="prose" in original,
                                         citations=citations, required=required)
    return prompt, form, required, scope_digest


def _confirm(folder: Path, result: dict, draft: dict, model_key: str, chat, *, project: dict | None = None) -> dict | None:
    if project is not None and not _confirmed_project_review(result, project):
        result["residuals"].append(_residual("project:confirmation_review_unverified", "Callable review requires independent whole-project confirmation."))
        return None
    if project is None:
        result["premise_review_protocol"] = confirmation.ORDINARY_POLICY
    confirmed = draft
    for qualname in contract.call_order(draft):
        compiled = premises.compile_premises(confirmed, qualname)
        if isinstance(compiled, str):
            result["residuals"].append(_residual(compiled, "the proposed premises did not compile", qualname))
            return None
        restatement = premises.restatement(compiled)  # the canonical text premises.digest hashes; never shown for review
        view = premises_review.view(compiled)
        scope_digest = None
        if project is None:
            prompt, form, required, scope_digest = ordinary_material(result, draft, compiled)
            review = _ordinary_review(folder, result, model_key, prompt, form, compiled, required, chat)
            attribution = "independent local comparison with supplied intent"
        else:
            prompt = confirmation.project_request(result["spec"], qualname, view, project, view=True)
            review = _review_callable(folder, result, model_key, prompt, compiled, chat, project)
            attribution = "independent local comparison with approved project callable"
        if review is None:
            return None
        status, updated = premises.confirm(confirmed, qualname, attribution, review["identity"])
        receipt = _review_receipt(review, restatement, view)
        if scope_digest is not None:
            receipt["authored_scope_and_tests_sha256"] = scope_digest
        result["confirmations"].append({"function": qualname, "outcome": status, "identity": review["identity"], "restatement": restatement,
                                        "reason": review["value"]["reason"], "review": receipt})
        _write(folder, "confirmations", result["confirmations"], result)
        if status != "confirmed":
            result["residuals"].append(_residual(status, "premise confirmation was not admitted", qualname))
            return None
        confirmed = updated
        _write(folder, "confirmed", confirmed, result)
    return confirmed


def _review_coverage(prompt, coverage):
    if coverage is None:
        return []
    prompt["sheet"]["source_coverage"] = coverage
    required = [span["id"] for link in coverage["behavioral"] for span in link["spans"]]
    return required if len(required) > 1 else []


def _construction(folder, result, model_key, chat, runner, target, ceiling, inquiry_budget, taste,
                  learning_memory_file, learning_budget, design_budget, *, source_expressions):
    """Use the durable controller only after the original brief is finalized."""
    from . import project

    result["stage"] = "project"
    state = project.run(Path(result["artifacts"]["contract"]), folder / "project", model_key,
                        chat=chat, runner=runner, target=target, ceiling=ceiling, inquiry_budget=inquiry_budget,
                        taste=taste, learning_memory_file=learning_memory_file, learning_budget=learning_budget,
                        design_budget=design_budget, source_expressions=source_expressions)
    result["project"] = state
    result["line"] = state.get("line")
    result["outcome"] = state["outcome"]
    checkpoint = folder / "project" / "project.json"
    if checkpoint.is_file():
        result["artifacts"]["project"] = str(checkpoint)
    attempts = state.get("attempts", [])
    if attempts and attempts[-1].get("status") == "completed":
        result["artifacts"]["line"] = str(folder / "project" / attempts[-1]["directory"] / "line.json")
    if state["outcome"] != "done":
        result["residuals"].append(_residual(state.get("code", "project:unresolved"), state.get("residuals", [])))
    return result


def _public_contract(folder, result, unit):
    """Attach declaration-bound authored obligations before construction."""
    from . import semantic_public

    result["stage"] = "semantic"
    frame = result["original"]["semantic"]
    prepared = semantic_public.prepare(frame, line.public_declarations(unit), mode="call")
    receipt = {"frame": frame, **prepared}
    if prepared["code"] != "semantic_public:ready":
        _write(folder, "semantic", receipt, result)
        result["residuals"].extend(prepared["residuals"])
        return None
    unit, checks, residuals = line.with_public_checks(unit, _construction_checks(prepared))
    receipt["lowered"] = checks
    if prepared["pending"] is not None:
        unit = {**unit, contract.PUBLIC_AUTHORITY_PENDING: {
            "basis": prepared["authority_basis"], "code": prepared["pending"],
            "findings": [row for row in prepared["residuals"] if row["code"] in semantic_public.PENDING_CODES],
        }}
    verdict = contract.contract_verdict(unit)
    if verdict != "ok":
        residuals.append(_residual("semantic_public:derived_contract", verdict))
    if residuals:
        receipt.update(code="semantic_public:unavailable", residuals=[*prepared["residuals"], *residuals])
    _write(folder, "semantic", receipt, result)
    result["residuals"].extend(receipt["residuals"])
    if residuals:
        return None
    _write(folder, "contract", unit, result)
    return unit, checks, prepared["pending"]


def _construction_checks(prepared, authority=None):
    """Issue the planner's selected calls first, with all normative checks held."""
    ordered = [plan["selected"]["id"] for plan in prepared["plans"] if plan["selected"] is not None]
    first = {name: index for index, name in enumerate(ordered)}
    comparisons = {row["probe"]: row for row in prepared["plans"][0]["comparisons"]}
    checks = []
    for item in prepared["checks"]:
        supports = [support["probe"] for support in item["supports"]]
        probe = min(supports, key=lambda name: first.get(name, len(first)))
        experiment = {"probe": probe, "order": first.get(probe), "rivals": comparisons[probe]["rivals"]}
        check = {**item, "experiment": experiment}
        if authority is not None:
            check["native_authority"] = authority
        checks.append(check)
    return {**prepared, "checks": sorted(checks, key=lambda row: first.get(row["experiment"]["probe"], len(first)))}


def _ordinary_semantics(folder, result, unit, *, attached=()):
    """Carry a supported finite hypothesis from independent review into construction."""
    from . import semantic_public

    records, pending, applicable = [], [], []
    declarations = line.public_declarations(unit)
    for reading in result["finalized"].get("public_frames", ()):
        if reading["code"] != "module_semantics:framed":
            records.append(reading)
            continue
        if reading["function"] in attached:
            records.append({**reading, "enrollment": "native_tests_and_authored_public_frame"})
            continue
        prepared = semantic_public.prepare(reading["frame"], declarations, mode="call")
        receipt = {**reading, "plan": prepared}
        records.append(receipt)
        if prepared["pending"]:
            pending.extend(row for row in prepared["residuals"] if row["code"] in semantic_public.PENDING_CODES)
        if prepared["code"] != "semantic_public:ready":
            continue
        selected = next((plan["selected"]["id"] for plan in prepared["plans"] if plan["selected"] is not None), None)
        unit, lowered, residuals = line.with_public_checks(unit, _construction_checks(prepared, reading["authority"]))
        receipt.update(selected=selected, lowered=lowered, lowering_residuals=residuals)
        applicable.extend(lowered)
        pending.extend(residuals)
    if pending:
        prior = unit.get(contract.PUBLIC_AUTHORITY_PENDING)
        basis = hashlib.sha256(repair.candidate_key([prior, records]).encode()).hexdigest()
        findings = [*(prior["findings"] if prior else ()), *pending]
        unit[contract.PUBLIC_AUTHORITY_PENDING] = {"basis": basis, "code": findings[0]["code"], "findings": findings}
    key = "native-semantic" if attached else "semantic"
    _write(folder, key, {"route": "confirmed_module_premises", "functions": records}, result)
    return unit, applicable


def _revise_reading(folder, result, model_key, chat):
    """Give one source-linked restatement to the ordinary reader, under fresh authorship."""
    spec, original, refused = result["spec"], result["original"], result["draft"]
    findings = refused["residuals"]
    if (
        ("prose" not in original and not result.get("source_coverage")) or len(spec["functions"]) != 1
        or "operation" in spec["functions"][0]
        or not findings or any(not item["code"].startswith("semantics:") for item in findings)
    ):
        return None
    function = spec["functions"][0]
    prose = function["prose"]
    _, spans, structure = module_source.behavioral(function, spec["path"])
    structural_ids = {row["id"] for row in structure}
    required = [row for row in spans if row["id"] not in structural_ids]
    call = _ask(folder, result, model_key, "build_reading_revision", {
        "task": "Restate the one function's stated requirements in short executable clauses. Cite exact source "
                "sentences for every clause. Use forms such as 'Return x plus 7.' or "
                "'Refuse with ValueError when: x < 0.'. For a return with two stated branches use "
                "'Return typed result: 1 if x < 0 else 0' with both branches and the exact comparison. "
                "If a typed reading needs a domain, put 'Input domain: CONDITION' or "
                "'All declared inputs are admitted.' before the typed return. Use the fixed parameters. Preserve each stated domain, "
                "requirement, prohibition and allowed outcome. The reader findings describe what it could compile. "
                "Use the original wording for authority. Abstain if the clauses would require a new decision "
                "about intended behavior.",
        "original": original, "declaration": function, "source_clauses_in_order": required,
        "already_bound_structure": structure, "reader_findings": findings,
    }, READING_REVISION_FORM, chat, function["name"])
    if call is None:
        return None
    value = call["value"]
    receipt = {"code": "build:reading_revision:abstain", "prior_draft": refused,
               "author": call["identity"], "proposal": value}
    draft = None
    if value["outcome"] == "restated":
        links = module_source.attest(prose, required, value["clauses"])
        if not links:
            receipt["code"] = "build:reading_revision:unattested"
        else:
            rendered = "\n".join(item["read_as"] for item in links)
            draft = authoring.draft(spec, call["identity"], reading_prose={function["name"]: rendered},
                                   source_links={function["name"]: links})
            receipt["candidate_draft"] = draft
            receipt["code"] = "build:reading_revision:" + draft["outcome"]
            receipt["coverage"] = {"structural": structure, "behavioral": links}
            if draft["outcome"] == "drafted":
                compiled = premises.compile_premises(draft["contract"], function["name"])
                missing = links if isinstance(compiled, str) else module_source.loses_branch(links, compiled)
                if missing:
                    receipt["code"] = "build:reading_revision:missing_alternative"
                    receipt["unresolved_clause_links"] = missing
                    draft = None
    _write(folder, "reading-revision", receipt, result)
    result["reading_revision"] = receipt
    if draft is None or draft["outcome"] != "drafted":
        result["residuals"].append(_residual(receipt["code"], "The restatement did not produce a compiled draft."))
        return None
    return draft


def _run(folder: Path, result: dict, model_key: str, chat, runner, target, ceiling: int, inquiry_budget: int, taste: bool,
         learning_memory_file=None, learning_budget=2, design_budget=0, *, source_expressions=False, operation_frames=False) -> dict:
    original = result["original"]
    if "prose" in original:
        result["stage"] = "framing"
        spec, author = _frame(folder, result, model_key, chat, operation_frames=operation_frames)
        if spec is None:
            return result
        by = "local structural proposal; not confirmation"
    else:
        spec = {key: copy.deepcopy(value) for key, value in original.items() if key not in ("authored", "semantic", "form")}
        digest = hashlib.sha256(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        author = original.get("authored", {"kind": "person", "model": None, "call": "supplied-brief:" + digest})
        by = "supplied intent; not a human confirmation"
    result.update(spec=spec, author={"identity": author, "by": by}, stage="draft")
    authored_form = "form" in original
    reading_prose = {}
    for function in spec["functions"] if not authoring._spec_findings(spec, author) else ():
        if "prose" not in original and not authored_form:
            conflicting = _bind_source_declarations({**spec, "functions": [function]}, module_source.structure(function["prose"]))
            if conflicting:
                result["residuals"].append(_residual("build:frame:source_conflict", conflicting, function["name"]))
                return result
        behavioral, spans, structure = module_source.behavioral(function, spec["path"])
        if structure:
            result.setdefault("source_coverage", {})[function["name"]] = {"clauses": spans, "structural": structure}
            reading_prose[function["name"]] = behavioral
    result["draft"] = (_form_draft(spec, author, original["form"]) if authored_form
                       else authoring.draft(spec, author, reading_prose=reading_prose))
    _write(folder, "draft", result["draft"], result)
    if result["draft"]["outcome"] != "drafted":
        revised = None if authored_form else _revise_reading(folder, result, model_key, chat)
        if revised is None:
            result["residuals"].extend(result["draft"]["residuals"])
            return result
        result["draft"] = revised
        _write(folder, "draft", revised, result)
    result["stage"] = "confirmation"
    confirmed = _confirm(folder, result, result["draft"]["contract"], model_key, chat)
    if confirmed is None:
        return result
    result["stage"] = "finalization"
    result["finalized"] = (
        {"outcome": "written", "contract": confirmed, "residuals": []} if authored_form
        else authoring.finalize(confirmed, derive_public=True)
    )
    _write(folder, "finalized", result["finalized"], result)
    if result["finalized"]["outcome"] != "written":
        result["residuals"].extend(result["finalized"]["residuals"])
        return result
    unit = result["finalized"]["contract"]
    line_options = {}
    pending = None
    if "semantic" in original:
        public = _public_contract(folder, result, unit)
        if public is None:
            return result
        unit, checks, pending = public
        attached = {check["probe"]["execution"]["name"] for check in checks}
        unit, native = _ordinary_semantics(folder, result, unit, attached=attached)
        line_options["public_checks"] = [*checks, *native]
    else:
        if not authored_form:
            unit, _native = _ordinary_semantics(folder, result, unit)
    _write(folder, "contract", unit, result)
    if design_budget:
        return _construction(folder, result, model_key, chat, runner, target, ceiling, inquiry_budget, taste,
                             learning_memory_file, learning_budget, design_budget, source_expressions=source_expressions)
    result["stage"] = "line"
    result["line"] = line.execute_line(
        Path(result["artifacts"]["contract"]), folder / "line", model_key, "local", ceiling,
        contract_writer="operator" if authored_form else "local brief author", target=target if pending is None else None, chat=chat, runner=runner,
        inquiry_budget=inquiry_budget, taste=taste,
        learning_memory_file=learning_memory_file, learning_budget=learning_budget, source_expressions=source_expressions,
        **line_options,
    )
    played = result["line"]
    if not isinstance(played, dict) or not isinstance(played.get("outcome"), str):
        result["residuals"].append(_residual("build:line_result", played))
        return result
    result["outcome"] = played["outcome"]
    if (folder / "line" / "line.json").exists():
        result["artifacts"]["line"] = str(folder / "line" / "line.json")
    if played["outcome"] != "done":
        result["residuals"].append(_residual("line:" + played["outcome"], played))
    elif pending is not None:
        result["outcome"] = "unresolved"
    return result


def build(spec, out, model_key, *, chat=None, runner=None, target=None, ceiling=2, inquiry_budget=2, taste=False,
          learning_memory_file=None, learning_budget=2, design_budget=0, source_expressions=False, operation_frames=False,
          interface_attempts=8, behavior_python=None) -> dict:
    """Persist a brief, independently confirm its derived premises, then run the line."""
    result = {
        "outcome": "refused", "stage": "input", "original": None, "spec": None,
        "author": None, "calls": [], "draft": None, "confirmations": [],
        "finalized": None, "line": None, "residuals": [], "artifacts": {},
    }
    try:
        repair.candidate_key(spec)
    except ValueError as exc:
        result["residuals"].append(_residual("build:json", str(exc)))
        return result
    result["original"] = copy.deepcopy(spec)
    result["residuals"] = _input_findings(spec, model_key, ceiling, inquiry_budget, taste, source_expressions)
    if type(operation_frames) is not bool:
        result["residuals"].append(_residual("build:operation_frames", "operation_frames must be a boolean"))
    if type(learning_budget) is not int or not 0 <= learning_budget <= 8:
        result["residuals"].append(_residual("build:learning_budget", "learning_budget must be an integer from 0 to 8"))
    if type(design_budget) is not int or not 0 <= design_budget <= 8:
        result["residuals"].append(_residual("build:design_budget", "design_budget must be an integer from 0 to 8"))
    elif isinstance(spec, dict) and "form" in spec and design_budget:
        result["residuals"].append(_residual("build:form:design_budget", "Use --design-budget 0 for an authored seat form."))
    if learning_memory_file is not None:
        from . import learning

        try:
            learning.validate(json.loads(Path(learning_memory_file).read_text()))
        except (OSError, ValueError, TypeError):
            result["residuals"].append(_residual("learning_memory_invalid", str(learning_memory_file)))
    if result["residuals"]:
        return result
    try:
        folder = Path(out)
        if "interface" in spec:
            folder = folder.resolve()
        folder.mkdir(parents=True)
    except FileExistsError:
        result.update(outcome="out_exists", stage="output")
        result["residuals"].append(_residual("build:out_exists", str(out)))
        return result
    except (OSError, TypeError, ValueError) as exc:
        result.update(stage="output")
        result["residuals"].append(_residual("build:output", {"error": type(exc).__name__, "detail": str(exc)}))
        return result
    try:
        _write(folder, "brief", result["original"], result)
        if "interface" in spec:
            from . import interface_build

            result["stage"] = "interface_contract"
            if target or taste or learning_memory_file or source_expressions or operation_frames:
                result["residuals"].append(_residual("interface:unsupported_option", "git placement, taste, transferred memory and expression/operation frames require the module line"))
            else:
                result["receiver_inquiry_budget"] = inquiry_budget
                interface_build.run(folder, result, model_key, chat, interface_attempts, behavior_python)
        else:
            result = _run(folder, result, model_key, chat, runner, target, ceiling, inquiry_budget, taste,
                          learning_memory_file, learning_budget, design_budget, source_expressions=source_expressions,
                          operation_frames=operation_frames)
    except Exception as exc:  # noqa: BLE001 — the public build boundary preserves a failed stage's record
        result["outcome"] = "refused"
        result["residuals"].append(_residual("build:" + result["stage"] + ":error", {"error": type(exc).__name__, "detail": str(exc)}))
    return _finish(folder, result)
