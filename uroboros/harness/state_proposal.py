"""Independent local authoring of finite state witnesses when prose has no worked examples.

derive_from_prose(prose, signatures, model_key, chat=None) preserves the
state_contract.derive record. For uncovered prose, one local call proposes
source-cited concrete histories and a separate local call adjudicates the
binding to intent. The structural compiler checks calls, literals, shared
receiver ordering and consistency before the reviewer or writer sees them.
A reviewer can dissent or abstain. Neither call sees a candidate implementation.
"""

from __future__ import annotations

import hashlib
import json

from . import contract, local_calls, premises, state_contract


class _CallFailed(Exception):
    """A call-level outcome with its wire evidence retained in the receipt."""


def _object(fields):
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


_TEXT = {"type": "string", "minLength": 1, "maxLength": 1500}
_LITERAL = {"type": "string", "minLength": 1, "maxLength": 500}
_REVIEW = _object({"decision": {"enum": ["confirm", "dissent", "abstain"]}, "reason": _TEXT})


def _form(signatures, lines):
    step = _object(
        {
            "method": {"enum": [method for method in signatures if not method.startswith("_")]},
            "args_json": _LITERAL,
            "kwargs_json": _LITERAL,
            "expectation": {
                "anyOf": [
                    _object({"return_json": _LITERAL}),
                    _object({"raises": _TEXT}),
                    _object({"unspecified": {"enum": [True]}}),
                ]
            },
            "source_lines": {
                "type": "array",
                "minItems": 1,
                "maxItems": 8,
                "items": {"type": "integer", "minimum": 1, "maximum": len(lines)},
            },
        }
    )
    history = _object({"steps": {"type": "array", "minItems": 1, "maxItems": 16, "items": step}})
    if "__init__" in signatures:
        history["properties"]["construct"] = _object(
            {
                "args_json": _LITERAL,
                "kwargs_json": _LITERAL,
                "source_lines": step["properties"]["source_lines"],
            }
        )
    return {
        "anyOf": [
            _object(
                {
                    "decision": {"enum": ["propose"]},
                    "histories": {"type": "array", "minItems": 1, "maxItems": 8, "items": history},
                }
            ),
            _object({"decision": {"enum": ["abstain"]}, "reason": _TEXT}),
        ]
    }


def _call(calls, model_key, operation, prompt, form, chat):
    try:
        call = local_calls.ask(model_key, json.dumps(prompt, ensure_ascii=False), form, operation, chat=chat)
    except Exception as error:  # noqa: BLE001 — preserve a transport fault separately from a declined premise.
        call = {"outcome": "error", "reason": str(error), "exception": type(error).__name__}
    calls.append({"operation": operation, **call})
    return _admitted(call)


def _admitted(call):
    if call["outcome"] != "admitted":
        raise _CallFailed("call:" + call["outcome"], call.get("reason"))
    identity = call.get("identity")
    if not isinstance(identity, dict) or not contract._identity_ok(identity) or identity["kind"] != "model":
        raise _CallFailed("identity", "Model call lacks a recorded identity")
    return call


def _literal(text):
    """Use strict JSON; the standard decoder otherwise silently drops duplicate bindings."""

    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate_key")
        return result

    return json.loads(text, object_pairs_hook=unique)


def _source_clauses(proposed, lines):
    refs = proposed["source_lines"]
    if len(set(refs)) != len(refs) or not all(1 <= i <= len(lines) and lines[i - 1].strip() for i in refs):
        raise ValueError("source_line")
    return [{"line": i, "text": lines[i - 1]} for i in refs]


def _arguments(proposed):
    return {"args": _literal(proposed["args_json"]), "kwargs": _literal(proposed["kwargs_json"])}


def _translate(histories, lines):
    structured, sources = [], []
    for history in histories:
        steps, origins = [], []
        for proposed in history["steps"]:
            step = {"method": proposed["method"], **_arguments(proposed)}
            expectation = proposed["expectation"]
            if "return_json" in expectation:
                step["expect"] = {"return": _literal(expectation["return_json"])}
            elif "raises" in expectation:
                step["expect"] = {"raises": expectation["raises"]}
            steps.append(step)
            origins.append(_source_clauses(proposed, lines))
        entry = {"steps": steps}
        construct_origins = None
        if "construct" in history:
            entry["construct"] = _arguments(history["construct"])
            construct_origins = _source_clauses(history["construct"], lines)
        structured.append(entry)
        sources.append((origins, construct_origins))
    return structured, sources


def _refused(code, detail, calls):
    return {"outcome": "refused", "code": "state_proposal:" + code, "detail": detail, "calls": calls, "histories": []}


def _compile(prose, signatures, author, *, norm_lines=()):
    histories, sources = _translate(author["value"]["histories"], prose.splitlines())
    result = state_contract.derive(prose, signatures, histories, norm_lines=norm_lines)
    if result["outcome"] == "ready":
        for history, (origins, constructor) in zip(result["histories"][-len(sources) :], sources, strict=True):
            if constructor is not None:
                history["construct_source"] = {"kind": "proposed_from_prose", "clauses": constructor}
            for step, clauses in zip(history["steps"], origins, strict=True):
                step["source"] = {"kind": "proposed_from_prose", "clauses": clauses}
    return result


def _review_sheet(prose, signatures, result):
    return {
        "instructions": (
            "Independently compare these finite receiver histories with the supplied requirements. "
            "Each history starts with a fresh instance and subsequent calls use that instance. "
            "For every step check that its cited lines apply, its inputs are in the stated domain, "
            "and its exact response or exception follows after the full preceding history. "
            "Unspecified returns supply no value. Check that the histories exercise the stated "
            "observable changes across calls. Dissent on invented or contradictory obligations or omissions of "
            "stated behavior. Abstain when material interpretation remains unresolved. Judge only the "
            "supplied specification and histories; this review confers no claim about an implementation."
        ),
        "supplied_intent": prose,
        "declared_methods": signatures,
        "histories": result["histories"],
    }


def _confirmed(result, calls, sheet):
    author, reviewer = calls
    authority = hashlib.sha256(json.dumps(sheet, ensure_ascii=True, separators=(",", ":")).encode()).hexdigest()
    return {
        **result,
        "calls": calls,
        "authority": {
            "standing": "independent_model_confirmation",
            "author": author["identity"],
            "confirmer": reviewer["identity"],
            "sheet_sha256": authority,
            "reason": reviewer["value"]["reason"],
        },
    }


def reconstruct(prose, signatures, recorded, *, norm_lines=(), prior_source=None):
    """Compile the recorded author value and bind the independent review to its exact sheet."""
    try:
        calls = recorded["calls"]
        author, reviewer = calls
        if (author["operation"] != "state_history_propose" or reviewer["operation"] != "state_history_review"
                or any(c["outcome"] != "admitted" or not contract._identity_ok(c["identity"]) for c in calls)
                or premises.independence(author["identity"], reviewer["identity"]) != "known"
                or not local_calls.matches(author["value"], _form(signatures, prose.splitlines()))
                or not local_calls.matches(reviewer["value"], _REVIEW)
                or author["value"]["decision"] != "propose" or reviewer["value"]["decision"] != "confirm"):
            return None
        if prior_source is not None and json.loads(
            author["request"]["payload"]["messages"][-1]["content"],
        ).get("rejected_source_reading") != prior_source:
            return None
        result = _compile(prose, signatures, author, norm_lines=norm_lines)
        if result["outcome"] != "ready":
            return None
        sheet = _review_sheet(prose, signatures, result)
        if not any(json.dumps(sheet, ensure_ascii=False) in msg.get("content", "")
                   for msg in reviewer["request"]["payload"]["messages"]):
            return None
        return _confirmed(result, calls, sheet)
    except (KeyError, TypeError, ValueError, AttributeError, RecursionError):
        return None


def _history_question(lines, signatures, prior_source):
    proposal = {
        "instructions": (
            "Translate the supplied requirements into finite call histories for a fresh instance per history. "
            "When the receiver requires constructor arguments, include construct and the source lines defining its initial state. "
            "Choose concrete legal arguments. Every expected return or exception must follow from the cited source lines "
            "after the preceding calls. Where the return is open use unspecified. Include outcomes after earlier calls "
            "that distinguish receiver states. Do not invent effects, private fields or behavior. "
            "Cite the original 1-based line numbers that settle each step. Use abstain when the words do not settle a history. "
            "Encode positional arguments as a JSON array string and keyword arguments as a JSON object string. "
            "Encode an exact returned value as a JSON value string; null and false are distinct."
        ),
        "supplied_lines": [{"line": i, "text": line} for i, line in enumerate(lines, 1)],
        "declared_methods": signatures,
    }
    if prior_source is not None:
        proposal["rejected_source_reading"] = prior_source
        proposal["instructions"] += (
            " Use the earlier rejected source reading to locate the open issue. Any proposed trial "
            "needs its own original source authority before it can supply an expectation."
        )
    return proposal


def matches_history_author_request(call, prose, signatures, prior_source):
    """Rebuild the finite-history request even when its author declined."""
    lines = prose.splitlines()
    return (call.get("operation") == "state_history_propose" and local_calls.matches_request(
        call, json.dumps(_history_question(lines, signatures, prior_source), ensure_ascii=False), _form(signatures, lines),
    ))


def matches_early_history_return(recorded):
    """Distinguish an authored abstention from a call that never reached transport."""
    calls = recorded.get("calls", ())
    if not calls:
        return recorded["code"] != "state_proposal:author_abstained"
    author = calls[0]
    if author.get("outcome") == "error" and "request" not in author:
        return (author.get("operation") == "state_history_propose"
                and recorded == _refused("call:error", author.get("reason"), calls) and len(calls) == 1)
    if recorded["code"] != "state_proposal:author_abstained":
        return True
    try:
        reply = _literal(author["records"]["records"][-1]["content"])
        abstain = _object({"decision": {"enum": ["abstain"]}, "reason": _TEXT})
        return (len(calls) == 1 and author["outcome"] == "admitted" and local_calls.matches(author["value"], abstain)
                and reply == {"answer": author["value"]}
                and recorded == _refused("author_abstained", author["value"]["reason"], calls))
    except (IndexError, KeyError, TypeError, ValueError):
        return False


def derive_from_prose(prose: str, signatures: dict[str, str], model_key: str, chat=None, *, norm_lines=(),
                      prior_source=None) -> dict:
    """Return a compiled, independently reviewed finite contract or the exact refusal standing."""
    baseline = state_contract.derive(prose, signatures, norm_lines=norm_lines)
    calls = []
    if baseline["code"] != "state_contract:no_evidence":
        return {**baseline, "calls": calls}
    if model_key not in contract.MODELS:
        return _refused("unknown_model", model_key, calls)
    if not prose.strip():
        return _refused("no_source", "No supplied requirements", calls)
    lines = prose.splitlines()
    proposal = _history_question(lines, signatures, prior_source)
    try:
        author = _call(calls, model_key, "state_history_propose", proposal, _form(signatures, lines), chat)
        if author["value"]["decision"] != "propose":
            return _refused("author_abstained", author["value"]["reason"], calls)
        result = _compile(prose, signatures, author, norm_lines=norm_lines)
        if result["outcome"] != "ready":
            return {**result, "calls": calls}
        sheet = _review_sheet(prose, signatures, result)
        reviewer = _call(calls, model_key, "state_history_review", sheet, _REVIEW, chat)
        independence = premises.independence(author["identity"], reviewer["identity"])
        if independence != "known":
            return _refused("independence", independence, calls)
        review = reviewer["value"]
        if review["decision"] != "confirm":
            return _refused("review_" + review["decision"], review["reason"], calls)
        return _confirmed(result, calls, sheet)
    except _CallFailed as error:
        return _refused(*error.args, calls)
    except (ValueError, TypeError, KeyError, RecursionError) as error:
        return _refused("invalid_proposal", str(error), calls)
