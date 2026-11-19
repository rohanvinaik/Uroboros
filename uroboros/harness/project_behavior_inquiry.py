"""Try a small Python experiment on one open project declaration.

The author chooses the function body and one or two literal calls. The ordinary
inquiry renderer checks the exact declared signature and the bounded Python
observer runs each call in isolation. The receipt identifies the proposal,
author, source and observer. Only the scoped design decision consumes it.
"""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

from . import authoring, detective, inquiry, inquiry_schema


def offer(current):
    """Use the authoring signature and the execution observer's supported frame."""
    name = current["name"]
    signature = authoring._signature(current["inputs"], current.get("returns"))
    frame = inquiry_schema.frame({"body": [{"function": name, "signature": signature}]}, name)
    if frame["status"] != "ready":
        return None
    fields = {
        "outcome": {"enum": ["experiment"]},
        "definition": inquiry_schema.string_form(prefix=frame["prefix"], maximum=inquiry_schema.MAX_DEFINITION),
        "calls": {"type": "array", "minItems": 1, "maxItems": 2, "items": inquiry_schema.string_form(
            prefix=name + "(", suffix=")", multiline=False, maximum=inquiry_schema.MAX_CALL,
        )},
    }
    return {"frame": frame, "form": {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False},
            "guidance": {
                "header": frame["header"],
                "task": "If a fact about Python affects this design decision, choose experiment before deciding. "
                        "Write the smallest function body that tests the question under this exact header. Choose one or two "
                        "literal calls to distinguish the possibilities. You will see what Python did and decide again. "
                        "Use a self-contained function. The observer accepts if, return, comparisons, and direct "
                        "raise ValueError(...). Only direct list.append, set.add and str.join are available as methods.",
            }}


def observe(offer, choice, basis, origin):
    """Record what Python did for each literal call or why the observer refused."""
    frame = offer["frame"]
    observations = []
    for call in choice["calls"]:
        rendered = inquiry_schema.render(frame, {"operation": "execute", "definition": choice["definition"], "call": call})
        row = {"call": call}
        if rendered["status"] == "rendered":
            source = rendered["source"]
            row.update(source=source, observation=inquiry._execute(source))
        else:
            row["observation"] = {"status": "refused", "code": rendered["code"]}
        observations.append(row)
    return {
        "standing": "design_experiment", "basis": basis, "function": frame["target"], "origin": origin,
        "definition": choice["definition"], "observations": observations,
        "runtime": {"implementation": sys.implementation.name, "version": sys.version, "executable": sys.executable,
                    "sandbox": detective.sandbox_state(), "policy": inquiry.POLICY,
                    "observer_sha256": hashlib.sha256(Path(inquiry.__file__).read_bytes()).hexdigest(),
                    "renderer_sha256": hashlib.sha256(Path(inquiry_schema.__file__).read_bytes()).hexdigest()},
    }


def feedback(record):
    """Keep complete observations on disk. Mark outcomes too large for the next question."""
    rows = []
    for row in record["observations"]:
        observation = row["observation"]
        encoded = json.dumps(observation, ensure_ascii=True).encode()
        if len(encoded) > 4096:
            observation = {"status": observation["status"], "detail": "Full observation exceeds the prompt budget.",
                           "bytes": len(encoded), "sha256": hashlib.sha256(encoded).hexdigest()}
        rows.append({"call": row["call"], "observation": observation})
    return {key: record[key] for key in ("standing", "basis", "function", "origin", "definition")} | {
        "observations": rows, "scope": "Each outcome applies to this definition and this call. Use the original brief for "
                                       "the intended behavior. Choose the scoped design decision now.",
    }
