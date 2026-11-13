"""One bounded local selection through the existing cassette wire.

``ask(model_key, prompt, form, operation, *, chat=None) -> dict`` returns outcome,
value, identity, the exact request and all call records. A fresh call identity is
created by the harness, never supplied by the model. The form is enforced during
decoding and checked again on return. The caller still discharges its semantic
warrant: admitted here means the reply has the requested shape, never that it is
true. No file, tool, or command capability is given to the model.
"""

from __future__ import annotations

import dataclasses
import json
import uuid

from . import contract, daemon
from .cassette import Slot, find_cassette
from .run import invoke, plan


def matches(value: object, form: dict) -> bool:
    """Validate the small JSON-schema vocabulary used by local orchestration seats."""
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
        return isinstance(value, str) and form.get("minLength", 0) <= len(value) <= form.get("maxLength", len(value))
    if kind == "integer":
        return type(value) is int and form.get("minimum", value) <= value <= form.get("maximum", value)
    if kind == "boolean":
        return type(value) is bool
    if kind == "null":
        return value is None
    return kind is None and "enum" in form


def ask(model_key: str, prompt: str, form: dict, operation: str, *, chat=None) -> dict:
    """Call a fresh local seat with one typed form and preserve its full evidence."""
    profile = contract.MODELS[model_key]
    base = daemon._seat(find_cassette("receiver"), profile)
    seat = dataclasses.replace(
        base, id=operation, label=operation,
        warrant="The caller checks the returned selection against its explicit contract.",
        options={**base.options, "num_predict": min(4096, profile.get("options", {}).get("num_predict", 2048))},
        slots=(Slot("answer", "form", source="runtime", allow_abstain=False),),
    )
    identity = {"kind": "model", "model": seat.model, "call": operation + ":" + uuid.uuid4().hex}
    request = plan(seat, {"record": prompt}, {"answer": form})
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
