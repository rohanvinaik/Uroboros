"""One optional source seat for a fixed ordinary expression slot.

``plan(unit, qualname, profile, api, ordinary, *, repair=None, retry=None)`` returns a named disposition or
``{code, request, form, hole}`` on ready. ``ordinary`` is the prepared AST writer
request. A same-basis repair with a checked premise contradiction adds the
literal witness calls. Both forms preserve the intent and fixed scaffold.
``retry_after_repeat`` passes this line's native repeat and same-basis checked
prior observations to one reserved repair seat.

``attempt(send, endpoint, api, timeout_s, unit, qualname, planned, rejected)``
returns the exact call record and an ordinary typed reply after bridge checks.
A repair must also differ from prior rejected fills and satisfy its selected
witnesses before the ordinary line checks the candidate.
"""

from __future__ import annotations

import copy
import json

from . import (
    contract,
    detective,
    inquiry_schema,
    inquiry_slots,
    local_calls,
    model,
    writer_intent,
    writer_source,
)
from .repair import candidate_key

READY = "writer_expression:ready"
TYPED = "writer_expression:typed"


def retry_after_repeat(
    repeat: dict, repair: dict, diagnosis: dict, events: list[dict], qualname: str, prior_revision: dict | None,
) -> dict | None:
    """Authorize one seat only from a native repeat and this line's checked earlier fill."""
    if repeat["basis"] != repair["basis"]:
        return None
    measured = [
        event for event in events
        if event.get("status") == "retained" and event.get("function") == qualname and event.get("check") == "checked"
        and (event.get("origin") or {}).get("basis") == repeat["basis"] and event["origin"].get("kind") == "reissue"
        and event["judgment"]["verdict"].startswith("contradicts:")
    ]
    primary = [
        event for event in measured
        if event["origin"]["round"] == diagnosis.get("evidence_round")
        and candidate_key(event["origin"]["candidate"]) == repeat["candidate_key"]
    ]
    if not primary:
        return None
    witnesses = []
    for event in [*primary, *measured]:
        witness = {
            **event["record"], **event["judgment"],
            "evidence": {"round": event["origin"]["round"], "rule": event["rule"]},
        }
        if (witness not in witnesses and len(witnesses) < writer_source.MAX_WITNESSES
                and len(json.dumps([*witnesses, witness], ensure_ascii=True).encode()) <= 3072):
            witnesses.append(witness)
    if not witnesses or witnesses[0]["evidence"]["rule"] != primary[0]["rule"]:
        return None
    return {"repeat": repeat, "witnesses": witnesses, "previous_revision": prior_revision}


def plan(
    unit: dict, qualname: str, profile: dict, api: str, ordinary: dict, *,
    repair: dict | None = None, retry: dict | None = None,
) -> dict:
    """Adapt a prepared Ollama request when one expression slot is open."""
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
    calls = []
    if repair is None:
        if "repair" in context or retry is not None:
            return {"code": "writer_expression:ineligible"}
    else:
        shown = context.get("repair")
        if not isinstance(shown, dict) or repair.get("judgment") != "code_wrong":
            return {"code": "writer_expression:ineligible"}
        if repair.get("basis") != contract.contract_digest(unit):
            return {"code": "writer_expression:basis"}
        if detective.sandbox_state() != "sandboxed":
            return {"code": "writer_expression:sandbox_unavailable"}
        if retry is None:
            witnesses, displayed = repair.get("witnesses"), shown.get("witnesses")
        else:
            if retry["repeat"]["basis"] != repair["basis"]:
                return {"code": "writer_expression:basis"}
            witnesses = displayed = retry["witnesses"]
            shown["witnesses"] = witnesses
            shown["repeated_assignment"] = {
                "round": retry["repeat"]["round"],
                "standing": "refused_before_execution",
            }
            previous_revision = retry["previous_revision"]
            if previous_revision and len(json.dumps(previous_revision, ensure_ascii=True).encode()) <= 4096:
                shown["previous_revision"] = previous_revision
        if isinstance(witnesses, list) and isinstance(displayed, list):
            shared = [row for row in displayed[:writer_source.MAX_WITNESSES] if row in witnesses]
            calls = list(dict.fromkeys(writer_source._witnesses(unit, qualname, {"witnesses": shared})))
        if not calls:
            return {"code": "writer_expression:no_checked_witness"}
        shown["instruction"] = (
            "Revise only the open expression in the fixed scaffold. Use the checked witnesses "
            "and satisfy the confirmed obligations."
        )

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
    return {"code": READY, "request": request, "form": form, "hole": hole, **({"calls": calls} if calls else {})}


def attempt(send, endpoint: str, api: str, timeout_s: float, unit: dict, qualname: str, planned: dict,
            rejected: frozenset | set = frozenset()) -> tuple[dict, dict | None]:
    """Send and bridge one expression, rechecking selected witnesses on a retry."""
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
            if planned.get("calls"):
                if candidate_key(reply) in rejected:
                    code = "writer_expression:repeated"
                else:
                    checked, evidence["witnesses"] = writer_source._check(unit, qualname, reply, planned["calls"])
                    code, evidence["standing"] = {
                        "writer_source:checked": (TYPED, "witnesses_checked"),
                        "writer_source:contradicts": ("writer_expression:contradicts", "fresh_contradiction"),
                        "writer_source:unresolved": ("writer_expression:unresolved", "no_behavioral_judgment"),
                    }[checked]
    entry.update(fill=code, source_expression={**evidence, "code": code})
    return entry, reply if code == TYPED else None


def feedback(entry: dict, basis: str, round_name: str) -> dict:
    """Point the fallback writer to this rejection and its freshly checked distinctions."""
    evidence = entry["source_expression"]
    info = {key: evidence[key] for key in ("code", "standing", "hole")}
    info["basis"] = basis
    info["record"] = {"round": round_name, "file": "calls.jsonl", "function": entry["qualname"]}
    if evidence["standing"] == "fresh_contradiction":
        contradicted = [row for row in evidence["witnesses"] if row.get("verdict", "").startswith("contradicts:")]
        shown = []
        for row in contradicted:
            if len(json.dumps([*shown, row], ensure_ascii=True).encode()) <= 3072:
                shown.append(row)
        info["witnesses"] = shown
        info["omitted_witnesses"] = len(contradicted) - len(shown)
    return info
