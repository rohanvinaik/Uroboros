"""Seat authored or independently reviewed state-relative bindings before code.

``seat`` returns None on the ordinary receiver route. Otherwise it returns the
scoped compiler result (or a refusal), attributed authority, and the exact local
call receipts. A valid draft or a runtime observation is not confirmation.
"""

from __future__ import annotations

import hashlib
import json

from . import premises, state_bindings, state_proposal

_PROPOSE = {
    "anyOf": [
        state_proposal._object(
            {
                "decision": {"enum": ["propose"]},
                "binding_json": {"type": "string", "minLength": 1, "maxLength": 12000},
            }
        ),
        state_proposal._object(
            {"decision": {"enum": ["abstain"]}, "reason": state_proposal._TEXT}
        ),
    ],
}

_GRAMMAR = """Return binding_json as one strict JSON object, not a code block. Do not repeat keys or add fields.
Contract: {"format":"uroboros.state-bindings/1","histories":[HISTORY,...]}.
HISTORY: {"id":NAME,"cases":[{NAME:JSON,...},...],"steps":[STEP,...]} with optional literal
"construct": {"args":[JSON,...],"kwargs":{NAME:JSON,...}}. Each case starts a fresh receiver.
STEP: {"id":NAME,"method":PUBLIC_METHOD,"args":[TERM,...],"kwargs":{NAME:TERM,...},"source_lines":[LINE,...]}
with optional "bindings":[BINDING,...] and optional "expect": {"return":TERM} or {"raises":EXCEPTION_NAME}.
BINDING: {"id":NAME,"subject":TEXT,"phase":"before" or "after","value":TERM,"source_lines":[LINE,...]}.
NAMEs are identifiers. Cite nonblank 1-based source lines. Name the state role in subject, not a private field.
TERM is exactly {"literal":JSON}, {"case":NAME}, {"ref":NAME}, or {"op":OP,"args":[TERM,...]}.
OP is add, sub or lt (two integer operands, not Boolean), or if (Boolean condition, then term, else term; lazy).
Arguments and expectations may use earlier bindings or this event's before bindings. After bindings are for
later events. Ground each binding in literals, case values or available bindings, never in candidate outputs.
Only in a return term, {"ref":NAME,"alternatives":[NAME,...]} marks rival readings. Each rival replaces only
that reference, with the same scope and exact type in every case, including inactive branches. Keep all calls
and other obligations fixed. Choose legal cases that distinguish plausible rivals and preserve typed values.
Do not invent behavior. Omit unsettled expectations and abstain if the source does not warrant the relation."""


def load_json(text):
    """Do not let the decoder silently erase a declaration or admit non-JSON constants."""

    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError("duplicate JSON key in state bindings")
        return result

    def invalid(token):
        raise ValueError(f"non-JSON value in state bindings: {token}")

    try:
        return json.loads(text, object_pairs_hook=unique, parse_constant=invalid)
    except RecursionError as error:
        raise ValueError("state binding JSON is too deeply nested") from error


def option_error(frame):
    if "derive_state_bindings" in frame:
        if "state_bindings" in frame:
            return "interface:state_binding_options"
        if type(frame["derive_state_bindings"]) is not bool:
            return "interface:derive_state_bindings"
    return None


def _refused(code, detail, calls, **evidence):
    return {
        **evidence,
        "outcome": "refused",
        "code": "state_binding_authoring:" + code,
        "detail": detail,
        "calls": calls,
    }


def seat(frame, prose, signatures, model_key, chat=None):
    """Compile the input, or compile and independently review an opt-in prose proposal."""
    error = option_error(frame)
    if error:
        return {"outcome": "refused", "code": error, "calls": []}
    if "state_bindings" in frame:
        compiled = state_bindings.compile_bindings(
            prose, signatures, frame["state_bindings"]
        )
        return {
            **compiled,
            "scope": "declared_state_binding_cases",
            "calls": [],
            "authority": {
                "standing": "authored_input",
                "source": "interface.state_bindings",
            },
        }
    if frame.get("derive_state_bindings") is not True:
        return None

    calls = []
    authority = {"standing": "no_confirmed_proposal"}
    evidence = {"authority": authority}
    prompt = {
        "instructions": "Propose a source-linked state binding contract for these supplied methods.\n"
        + _GRAMMAR,
        "supplied_lines": [
            {"line": n, "text": line} for n, line in enumerate(prose.splitlines(), 1)
        ],
        "declared_methods": signatures,
    }
    try:
        author = state_proposal._call(
            calls, model_key, "state_binding_propose", prompt, _PROPOSE, chat
        )
        authority["author"] = author["identity"]
        if author["value"]["decision"] == "abstain":
            authority["standing"] = "author_abstained"
            return _refused(
                "author_abstained", author["value"]["reason"], calls, **evidence
            )
        authority["standing"] = "unconfirmed_model_proposal"
        draft = load_json(author["value"]["binding_json"])
        compiled = state_bindings.compile_bindings(prose, signatures, draft)
        if compiled["outcome"] != "ready":
            return {**compiled, "calls": calls, "authority": authority}
        evidence["compiler"] = compiled
        sheet = {
            "instructions": (
                "Independently judge the exact compiled contract against the supplied intent and declarations. "
                "Check each binding's source and event boundary, every full target history (including types "
                "and call domain), and the declared reference alternatives and their standing. The alternatives "
                "are rival readings, not additional obligations. Dissent if the target invents or contradicts "
                "behavior or its citations don't warrant it; abstain if material intent remains open. "
                "Confirm only the scoped contract, not any Python implementation."
            ),
            "supplied_intent": prose,
            "declared_methods": signatures,
            "contract": compiled["contract"],
            "histories": compiled["histories"],
            "witnesses": compiled["witnesses"],
            "policy": compiled["policy"],
        }
        # Hash the same serialized sheet that state_proposal._call hands to the local seat.
        authority["sheet_sha256"] = hashlib.sha256(
            json.dumps(sheet, ensure_ascii=False).encode()
        ).hexdigest()
        reviewer = state_proposal._call(
            calls,
            model_key,
            "state_binding_review",
            sheet,
            state_proposal._REVIEW,
            chat,
        )
        independence = premises.independence(author["identity"], reviewer["identity"])
        review = reviewer["value"]
        authority.update(
            confirmer=reviewer["identity"], independence=independence, **review
        )
        if independence != "known":
            return _refused("independence", independence, calls, **evidence)
        if review["decision"] != "confirm":
            authority["standing"] = "review_" + review["decision"]
            return _refused(authority["standing"], review["reason"], calls, **evidence)
        authority["standing"] = "independent_model_confirmation"
        return {
            **compiled,
            "scope": "declared_state_binding_cases",
            "calls": calls,
            "authority": authority,
        }
    except state_proposal._CallFailed as error:
        return _refused(*error.args, calls, **evidence)
    except (ValueError, TypeError, KeyError, RecursionError) as error:
        return _refused("invalid_proposal", str(error), calls, **evidence)
