"""Pure inquiry diagnostics and exact refusal projections; no verdict or execution.

Stage 23 pass: represent already-validated deterministic tool refusals for the
request-schema compiler and provide a separately selected compact failure brief.
``inquiry.investigate`` is the intended production consumer; its owner integrates
these helpers. No helper imports the observer, invokes a model, edits evidence,
or claims that a schema was applied by a backend.

Frozen interfaces:

``repair_context(repair, mode='record') -> dict`` retains exactly the existing
``inquiry._repair_context`` projection by default, including its one-level
diagnosis projection. ``compact`` is an explicit, independent factor. It returns
``format``, ``diagnostics``, ``omissions`` and ``raw_evidence``. Diagnostics retain
the same allowed fields, with at most three list items, eight mapping entries,
512 characters per string and four nested containers. Oversized strings and
deeper values are omitted whole, never emitted as plausible truncated values.
Candidate code and rejected replies are represented only by explicit omission
records. Each omission names its original repair path, reason, serialized byte
count and SHA256; collection omissions also record item counts. Complete raw
repair remains caller-owned at ``inquiry.json`` / ``repair``. This is a prompt
projection, not a correctness judgment or an evidence replacement. Invalid modes
raise ``ValueError('inquiry_render:mode_invalid')``; malformed compact JSON or
non-object repair raises ``ValueError('inquiry_render:repair_invalid')``.

``request_feedback(validated_constraints, scope) -> dict | str`` consumes the
list that ``inquiry._knowledge`` has already revalidated with the current static
observer policy. A ready result has ``status``, ``scope``, exact ordered
``exclusions`` (operation/source pairs), aligned ``remedies`` (operation/code/
reason records), and plain-language ``guidance``. It never normalizes source,
merges operations, or invents behavioral exclusions. Empty input is ready with
empty lists. Scope must be a nonempty string; any stale row fails the entire
projection with ``inquiry_render:scope_changed``. Malformed input produces
``inquiry_render:scope_invalid`` or ``inquiry_render:constraints_invalid`` with
no partial exclusions. Only tool_constraint/refused rows are accepted here;
their deterministic standing still depends on upstream static revalidation.
Transient faults, resource limits and missing results must not enter that input.

The request-schema compiler owns encoding exact exclusions in the actual form
and verifying backend-supported constraints. These helpers do not use ``not``
or regular-expression assertions, and returning exclusions alone does not prove
decoding-time pruning. Tests distinguish baseline compatibility, explicit compact
omissions, source/operation/scope identity and refusal from unknown/retryable data.
Resource and model-capability payoffs are unmeasured.
"""

from __future__ import annotations

import copy
import hashlib

from uroboros.harness.repair import candidate_key

_FIELDS = (
    "judgment", "ending", "decision", "observations", "prior_code",
    "instruction", "witnesses", "basis", "rejected", "source_repair",
)
_MAX_ITEMS = 3
_MAX_FIELDS = 8
_MAX_TEXT = 512
_MAX_DEPTH = 4


def _omission(value, path, reason, omissions, *, retained=None):
    """Record the exact omitted JSON value without treating a partial value as evidence."""
    serialized = candidate_key(value).encode()
    record = {
        "path": list(path), "reason": reason, "bytes": len(serialized),
        "sha256": hashlib.sha256(serialized).hexdigest(),
    }
    if isinstance(value, (list, dict)):
        record["items"] = len(value)
    if retained is not None:
        record["retained_items"] = retained
    omissions.append(record)
    return {"omitted": len(omissions) - 1}


def _compact(value, path, depth, omissions):
    """Bound a diagnostic tree; omission records refer to the original repair paths."""
    if path[-1] in ("prior_code", "rejected"):
        return _omission(value, path, "candidate_representation", omissions)
    if isinstance(value, str):
        return _omission(value, path, "text_limit", omissions) if len(value) > _MAX_TEXT else value
    if not isinstance(value, (list, dict)):
        return value
    if value and depth >= _MAX_DEPTH:
        return _omission(value, path, "depth_limit", omissions)
    if isinstance(value, list):
        result = [_compact(item, (*path, index), depth + 1, omissions)
                  for index, item in enumerate(value[:_MAX_ITEMS])]
        if len(value) > _MAX_ITEMS:
            _omission(value[_MAX_ITEMS:], path, "list_items", omissions, retained=_MAX_ITEMS)
        return result
    if any(len(key) > _MAX_TEXT for key in value):
        return _omission(value, path, "mapping_key_limit", omissions)
    items = list(value.items())
    result = {key: _compact(item, (*path, key), depth + 1, omissions)
              for key, item in items[:_MAX_FIELDS]}
    if len(items) > _MAX_FIELDS:
        _omission(dict(items[_MAX_FIELDS:]), path, "mapping_items", omissions, retained=_MAX_FIELDS)
    return result


def repair_context(repair, mode="record") -> dict:
    """Project repair diagnostics; record is unchanged, compact is explicit and lossy."""
    if mode not in ("record", "compact"):
        raise ValueError("inquiry_render:mode_invalid")
    if not isinstance(repair, dict):
        raise ValueError("inquiry_render:repair_invalid")  # noqa: TRY004 - public named-refusal contract
    context = {key: copy.deepcopy(repair[key]) for key in _FIELDS if key in repair}
    diagnosis = repair.get("diagnosis")
    if isinstance(diagnosis, dict):
        context["diagnosis"] = {key: copy.deepcopy(diagnosis[key]) for key in _FIELDS if key in diagnosis}
    if mode == "record":
        return context
    try:
        candidate_key(repair)
    except ValueError:
        raise ValueError("inquiry_render:repair_invalid") from None
    omissions: list[dict] = []
    diagnostics = {}
    for key, value in context.items():
        if key == "diagnosis":
            diagnostics[key] = {name: _compact(item, ("repair", key, name), 0, omissions)
                                for name, item in value.items()}
        else:
            diagnostics[key] = _compact(value, ("repair", key), 0, omissions)
    return {
        "format": "uroboros.inquiry-failure-brief/1", "diagnostics": diagnostics,
        "omissions": omissions,
        "raw_evidence": {
            "file": "inquiry.json", "path": ["repair"],
            "note": "The caller retains the complete repair record here. This brief is a diagnostic projection, not a correctness judgment.",
        },
    }


def request_feedback(validated_constraints, scope) -> dict | str:
    """Project current static refusals for decoding; upstream owns policy revalidation."""
    if type(scope) is not str or not scope:
        return "inquiry_render:scope_invalid"
    if type(validated_constraints) is not list:
        return "inquiry_render:constraints_invalid"
    exclusions, remedies, seen = [], [], set()
    for row in validated_constraints:
        if type(row) is not dict:
            return "inquiry_render:constraints_invalid"
        if row.get("scope") != scope:
            return "inquiry_render:scope_changed"
        operation, source = row.get("operation"), row.get("source")
        observation, reason = row.get("observation"), row.get("feedback")
        if (row.get("standing") != "tool_constraint"
                or operation not in ("compile", "evaluate", "execute")
                or type(source) is not str or type(observation) is not dict
                or observation.get("status") != "refused"
                or type(observation.get("code")) is not str or not observation["code"]
                or type(reason) is not str or not reason):
            return "inquiry_render:constraints_invalid"
        code = observation["code"]
        if code.startswith("inquiry:runtime_") or code in ("inquiry:no_result", "inquiry:execution_syntax"):
            return "inquiry_render:constraints_invalid"
        key = (operation, source)
        if key in seen:
            return "inquiry_render:constraints_invalid"
        seen.add(key)
        exclusions.append({"operation": operation, "source": source})
        remedies.append({"operation": operation, "code": code, "reason": reason})
    guidance = ""
    if remedies:
        guidance = (
            "Each listed source was refused only for its exact operation under this scope. "
            "Change the source or operation using the corresponding remedy. These are tool limitations, "
            "not judgments about the intended algorithm. Runtime faults remain retryable.\n"
            + "\n".join(f"{index + 1}. {row['operation']} ({row['code']}): {row['reason']}"
                        for index, row in enumerate(remedies))
        )
    return {"status": "ready", "scope": scope, "exclusions": exclusions,
            "remedies": remedies, "guidance": guidance}
