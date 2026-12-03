"""One bounded local selection through the existing cassette wire.

``ask(model_key, prompt, form, operation, *, chat=None) -> dict`` returns outcome,
value, identity, the exact request and all call records. A fresh call identity is
created by the harness, never supplied by the model. The form is enforced during
decoding and checked again on return. The caller still discharges its semantic
warrant: admitted here means the reply has the requested shape, never that it is
true. No file, tool, or command capability is given to the model.

The explicitly marked ``canonical-json/1`` inquiry pattern dialect is a wire
encoding for the verified Ollama llama.cpp converter, not a portable decoded
JSON-Schema pattern. Such forms refuse before transport on other APIs; ordinary
forms retain their existing routing. An Ollama API selection does not establish
the server's version: the pinned converter evidence remains the deployment
requirement, independently of this API guard.
"""

from __future__ import annotations

import dataclasses
import json
import re
import uuid

from . import contract, daemon, decisions, model, schema
from .cassette import Slot, find_cassette
from .run import Outcome, invoke, plan


def _wire_encodings(form):
    """Find explicit dialect markers throughout a nested decode form."""
    if not isinstance(form, dict):
        return []
    encodings = [form["x-uroboros-string-encoding"]] if "x-uroboros-string-encoding" in form else []
    fields = form.get("properties", {})
    children = list(fields.values()) if isinstance(fields, dict) else []
    children.extend(form.get(key) for key in ("items", "additionalProperties"))
    for key in ("anyOf", "allOf", "oneOf"):
        alternatives = form.get(key, [])
        if isinstance(alternatives, list):
            children.extend(alternatives)
    return encodings + [encoding for child in children for encoding in _wire_encodings(child)]


def matches(value: object, form: object) -> bool:
    """Validate the small JSON-schema vocabulary used by local orchestration seats."""
    if not isinstance(form, dict):
        return False
    if "anyOf" in form:
        alternatives = form["anyOf"]
        if not isinstance(alternatives, list) or not alternatives or not any(matches(value, choice) for choice in alternatives):
            return False
        if set(form) == {"anyOf"}:
            return True
    if "enum" in form:
        key = json.dumps(value, sort_keys=True, allow_nan=False)
        if key not in [json.dumps(item, sort_keys=True, allow_nan=False) for item in form["enum"]]:
            return False
    kind = form.get("type")
    if kind == "object":
        if not isinstance(value, dict) or not set(form.get("required", ())) <= value.keys():
            return False
        fields = form.get("properties", {})
        extra = form.get("additionalProperties", True)
        if extra is False and not value.keys() <= fields.keys():
            return False
        return all(matches(item, fields[name]) if name in fields else matches(item, extra) if isinstance(extra, dict) else True for name, item in value.items())
    if kind == "array":
        return isinstance(value, list) and form.get("minItems", 0) <= len(value) <= form.get("maxItems", len(value)) and all(matches(item, form.get("items", {})) for item in value)
    if kind == "string":
        if not isinstance(value, str) or not form.get("minLength", 0) <= len(value) <= form.get("maxLength", len(value)):
            return False
        encoded = form.get("x-uroboros-string-encoding")
        if encoded is not None and encoded != "canonical-json/1":
            return False
        text = json.dumps(value, ensure_ascii=False)[1:-1] if encoded else value
        if encoded:
            try:
                text.encode("utf-8")
            except UnicodeEncodeError:
                return False
        return "pattern" not in form or re.fullmatch(form["pattern"], text) is not None
    if kind == "integer":
        return type(value) is int and form.get("minimum", value) <= value <= form.get("maximum", value)
    if kind == "boolean":
        return type(value) is bool
    if kind == "null":
        return value is None
    return kind is None and "enum" in form


def matches_request(call, prompt, form):
    """Check every message and the enclosing schema of the local answer seat."""
    try:
        request = call["request"]
        payload = request["payload"]
        seat = find_cassette("receiver")
        messages = ([{"role": "system", "content": seat.system}] if seat.system else []) + [
            {"role": "user", "content": seat.template.format(record=prompt).rstrip()},
        ]
        answer = schema.cassette_schema([{"name": "answer", "kind": "form", "form": form}])
        expected, _ = model.request_payload(request["api"], payload["model"], messages, answer, {}, None, "")
        return all(json.dumps(payload.get(key), sort_keys=True, allow_nan=False)
                   == json.dumps(expected.get(key), sort_keys=True, allow_nan=False)
                   for key in ("messages", "format", "response_format"))
    except (IndexError, KeyError, TypeError, ValueError):
        return False


def ask(model_key: str, prompt: str, form: dict, operation: str, *, chat=None) -> dict:
    """Call a fresh local seat with one typed form and preserve its full evidence."""
    profile = contract.MODELS[model_key]
    base = daemon._seat(find_cassette("receiver"), profile)
    seat = dataclasses.replace(
        base, id=operation, label=operation,
        warrant="The caller checks the returned selection against its explicit contract.",
        # The seat's own allowance: the profile's, held to 4096. A profile with an output-headroom policy then has it
        # multiplied once when the request is planned (``run.plan``), so this stays the original amount.
        options={**base.options, "num_predict": min(4096, profile.get("options", {}).get("num_predict", 2048))},
        slots=(Slot("answer", "form", source="runtime", allow_abstain=False),),
    )
    identity = {"kind": "model", "model": seat.model, "call": operation + ":" + uuid.uuid4().hex}
    request = plan(seat, {"record": prompt}, {"answer": form})
    encodings = _wire_encodings(form)
    if encodings and (request["api"] != "ollama" or any(encoding != "canonical-json/1" for encoding in encodings)):
        refused = Outcome(cassette=seat.id, category=decisions.category_code(seat.category), seat=seat.seat,
                          status="refused", reason="local_calls:encoding_backend_unsupported", warrant=seat.warrant,
                          discharge=seat.discharge, model=seat.model, api=request["api"], endpoint=request["endpoint"])
        return {"outcome": refused.status, "reason": refused.reason, "value": None,
                "identity": identity, "request": request, "records": refused.to_dict()}
    outcome = invoke(seat, {"record": prompt}, {"answer": form}, chat=chat)
    value = outcome.values.get("answer")
    status = outcome.status
    try:
        valid = matches(value, form)
    except (TypeError, ValueError, RecursionError):
        valid = False
    if status == "admitted" and not valid:
        status = "schema_violation"
    return {
        "outcome": status, "reason": outcome.reason, "value": value if status == "admitted" else None,
        "identity": identity, "request": request, "records": outcome.to_dict(),
    }
