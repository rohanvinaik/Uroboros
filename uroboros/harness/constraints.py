"""Finite choice exclusions, preserving the correlations between AST cells.

``narrow(schema, rejected, limit=4096) -> (code, schema, observation)`` is pure.
The schema is a checked writer-reply schema from contract.call_schema. Only a
reply consisting entirely of finite choices can be exhaustively enumerated.
Whole rejected replies remove whole assignments; removing a label independently
would incorrectly forbid that label with different companions. The resulting
schema carries the surviving relation during decoding, and the fill repeat guard
checks the whole reply again. No hypothesis or absent evidence eliminates a row.

Codes: narrowed, unchanged, open_holes, unbounded, or no_remaining_choices. A
bounded search that cannot enumerate is unbounded, never empty. Observations
count only this explicitly enumerated family, not all possible Python programs.
Consumers: contract.call_payload; repair.candidate_key owns candidate identity.
"""

from __future__ import annotations

import copy
import itertools
import math

from .repair import candidate_key


def narrow(schema: dict, rejected: list, limit: int = 4096) -> tuple[str, dict, dict]:
    """Subtract exact rejected assignments and encode the remaining finite relation."""
    result = copy.deepcopy(schema)
    fields = result.get("properties", {})
    if "holes" in fields:
        return "open_holes", result, {"family": "open_ast"}
    choices = fields.get("choices", {}).get("properties", {})
    if not choices or set(fields) != {"choices"}:
        return "unchanged", result, {"family": "not_finite_choices"}
    if type(limit) is not int or limit < 1:
        raise ValueError("constraint_limit_invalid")
    if any(not isinstance(slot.get("enum"), list) or not slot["enum"] for slot in choices.values()):
        return "unbounded", result, {"family": "unsupported_schema"}
    total = math.prod(len(slot["enum"]) for slot in choices.values())
    if total > limit:
        return "unbounded", result, {"family": "finite_choices", "declared": total, "limit": limit}
    excluded = set()
    for reply in rejected:
        try:
            excluded.add(candidate_key(reply))
        except ValueError:
            continue  # malformed evidence has no eliminative authority
    names = list(choices)
    surviving = []
    for values in itertools.product(*(choices[name]["enum"] for name in names)):
        assignment = dict(zip(names, values, strict=True))
        if candidate_key({"choices": assignment}) not in excluded:
            surviving.append(assignment)
    observed = {"family": "finite_choices", "declared": total, "surviving": len(surviving), "eliminated": total - len(surviving)}
    if not surviving:
        return "no_remaining_choices", result, observed
    if len(surviving) == total:
        return "unchanged", result, observed
    if len(names) == 1:
        name = names[0]
        choices[name]["enum"] = [row[name] for row in surviving]
    else:
        fields["choices"] = {"anyOf": [
            {"type": "object", "properties": {name: {"enum": [row[name]]} for name in names},
             "required": names, "additionalProperties": False}
            for row in surviving
        ]}
    return "narrowed", result, observed
