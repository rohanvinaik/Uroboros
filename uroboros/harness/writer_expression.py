"""One optional first-write seat for a fixed ordinary expression slot.

``plan(unit, qualname, profile, api, ordinary)`` returns a named disposition or
``{code, request, form, hole}`` on ready. ``ordinary`` is the prepared AST writer
request. The expression seat preserves its intent and fixed scaffold.

``attempt(send, endpoint, api, timeout_s, unit, qualname, planned)`` returns the
exact call record and, after the existing bridge checks, an unverified ordinary
typed reply. Candidate execution and judgment belong to the ordinary line.
"""

from __future__ import annotations

import copy
import json

from . import contract, inquiry_schema, inquiry_slots, local_calls, model, writer_intent

READY = "writer_expression:ready"
TYPED = "writer_expression:typed"


def plan(unit: dict, qualname: str, profile: dict, api: str, ordinary: dict) -> dict:
    """Adapt a prepared first request for Ollama when one expression slot is open."""
    if api != "ollama":
        return {"code": "local_calls:encoding_backend_unsupported"}
    frame = inquiry_slots.frame(unit, qualname)
    if frame["status"] != "ready":
        return {"code": frame["code"]}
    if list(frame["holes"].values()) != ["expr"]:
        return {"code": "writer_expression:shape"}
    intent = writer_intent.project(unit, qualname)
    if intent is None:
        return {"code": "writer_expression:intent_unavailable"}
    try:
        request = copy.deepcopy(ordinary)
        payload = request["payload"]
        context = json.loads(payload["messages"][0]["content"])
    except (KeyError, IndexError, TypeError, ValueError):
        return {"code": "writer_expression:request_invalid"}
    if not isinstance(context, dict) or context.get("target") != qualname or not isinstance(context.get("function"), dict):
        return {"code": "writer_expression:request_invalid"}
    if "repair" in context:
        return {"code": "writer_expression:ineligible"}

    hole = next(iter(frame["holes"]))
    marker = next(iter(frame["markers"]))
    form = {
        "type": "object",
        "properties": {"expression": inquiry_schema.string_form(excluded=("",))},
        "required": ["expression"],
        "additionalProperties": False,
    }
    context.pop("constructors", None)
    context["function"]["writer_intent"] = intent
    context["reply"] = {
        "instruction": "Return one Python expression as the string expression. It replaces the marker in the fixed scaffold.",
        "hole": hole,
        "marker": marker,
        "scaffold": frame["preview"],
        "scope": frame["scopes"][hole],
    }
    payload["format"] = form
    payload["messages"][0]["content"] = json.dumps(context, ensure_ascii=False, indent=1)
    payload["options"], window = model.context_budget(api, payload["messages"], payload["options"], profile.get("context_limit"))
    if window and isinstance(window["num_ctx"], str):
        return {"code": window["num_ctx"]}
    if window is not None:
        request["context"] = window
    request["weight"] = contract.call_weight(context)
    request["write_budget"] = {
        **request["write_budget"],
        "form": "source_expression",
        "prompt_chars": len(payload["messages"][0]["content"]),
        "reservation": "ordinary_writer",
    }
    return {"code": READY, "request": request, "form": form, "hole": hole}


def attempt(send, endpoint: str, api: str, timeout_s: float, unit: dict, qualname: str, planned: dict) -> tuple[dict, dict | None]:
    """Send one planned request and convert its fragment through ordinary fill and policy."""
    entry, raw = contract._sent(send, endpoint, api, timeout_s, qualname, planned["request"])
    reply = None
    evidence: dict = {"hole": planned["hole"], "standing": "no_behavioral_judgment"}
    if "transport" in entry:
        code = "writer_expression:transport"
    elif "fill" in entry:
        code = entry["fill"]
    elif not local_calls.matches(raw, planned["form"]):
        code = "writer_expression:envelope"
    else:
        converted = inquiry_slots.render(unit, qualname, {planned["hole"]: raw["expression"]})
        code = converted["code"] if converted["status"] == "refused" else TYPED
        reply = converted["reply"]
        if reply is not None:
            evidence.update(standing="unverified_candidate", typed_reply=reply)
    entry.update(fill=code, source_expression={**evidence, "code": code})
    return entry, reply
