"""Pure consumption of Detective's optional taste read (ARCHITECTURE item 15b).

Interface freeze, 2026-11-12:

``regions(record) -> dict | str`` reads the actual ``plan --json`` envelope. A
valid read is a mapping from qualname to an independent copy of its complete row,
including the original ``file::qualname`` region. An empty mapping is a completed
empty read; a named string reports malformed, refused or colliding input. No row
is silently discarded and no field is reconstructed from its prose.

``next_move(read) -> leave | ask | rewrite | report`` consumes a region. Only a
current pinned, measured region can ask or rewrite. A standing leave or a fenced
region is left alone. Actionable ambiguity asks a separate call; exact standing
proceed permits the rewrite. Funded moves and the owner's ``no_template`` guided
rewrite extension may proceed. Unpriced, over-budget, ungated, unread, unknown,
and contract-changing moves are reported. This decision never writes code.

``guidance(read) -> str`` renders the measured lens details and template evidence
for an ask or rewrite, without inventing norms, scores or observations. A region
with no actionable move produces no rewrite instruction.

``improvement(before, after, verification, certified,
interface_unchanged=True) -> str`` returns ``improved`` only when the verification
is PRESERVED, the new definition is certified, the declared interface is unchanged,
the reads are of the same measured pinned region, and the template is discharged
or the objection set strictly shrinks. No new objection is accepted. A named
template whose gate requires paired budget also needs refund or parity; missing,
unmeasurable, regressed or inadmissible payoff cannot qualify. Every other outcome
has a named code. Absence of an after-read is never evidence of improvement.

These functions use no model, engine, filesystem or process. The line owns the
one-question/one-rewrite budget, independent caller identity, receipt, remeasurement,
current certification, persistence and admission. Its certified baseline survives
every non-improvement. Taste never changes a correctness verdict or gates delivery.
"""

from __future__ import annotations

from copy import deepcopy

_VERDICTS = {"SILENT", "CONSTRUCTIVE", "AMBIGUOUS", "DESTRUCTIVE"}
_REOPENED = {"reopened_digest", "reopened_verdict"}
_REWRITE_REASONS = {"funded", "admissible", "no_template"}
_PRESERVATION_CODES = {
    "CHANGED": "behavior_changed",
    "UNREVIEWED": "behavior_unreviewed",
    "ABSTAIN": "verification_abstained",
    "INVALID_RECEIPT": "receipt_invalid",
    "STALE_RECEIPT": "receipt_stale",
    "BASIS_MOVED": "basis_moved",
    "POLICY_MOVED": "policy_moved",
}


def _qualname(region: object) -> str:
    """The function named by one CLI region, or an empty name for malformed input."""
    if not isinstance(region, str) or region.count("::") != 1:
        return ""
    path, _, name = region.partition("::")
    return name if path and name and all(part.isidentifier() for part in name.split(".")) else ""


def _read_error(read: object) -> str:
    """Name a malformed row without interpreting any of Detective's verdicts."""
    if not isinstance(read, dict) or not _qualname(read.get("region")):
        return "region_invalid"
    if any(not isinstance(read.get(key), str) or not read[key] for key in ("verdict", "reason", "status", "clean")):
        return "claim_missing"
    for key in ("template", "gate", "judgment"):
        if key not in read or (read[key] is not None and not isinstance(read[key], str)):
            return "claim_invalid"
    for key in ("move", "template_evidence", "next_command"):
        if key in read and read[key] is not None and not isinstance(read[key], str):
            return "claim_invalid"
    smells, unmeasured = read.get("smells"), read.get("unmeasured")
    if not isinstance(smells, list) or not isinstance(unmeasured, list):
        return "lenses_missing"
    names = []
    for smell in smells:
        if not isinstance(smell, dict) or not isinstance(smell.get("lens"), str) or not smell["lens"] or not isinstance(smell.get("detail"), str):
            return "lens_invalid"
        names.append(smell["lens"])
    if any(not isinstance(name, str) or not name for name in unmeasured):
        return "measurement_invalid"
    if len(names) != len(set(names)) or len(unmeasured) != len(set(unmeasured)):
        return "lens_duplicate"
    if set(names) & set(unmeasured):
        return "measurement_conflict"
    if read["clean"] == "clean" and (read["verdict"] != "SILENT" or names or unmeasured):
        return "claim_conflict"
    return ""


def regions(record: object) -> dict | str:
    """Read all rows of a plan, preserving them; return a named failure, never a partial map.

    ``{}`` is reserved for a completed plan that explicitly reports zero regions.
    A future verdict remains in its row for ``next_move`` to report. Missing data,
    refusals, a count mismatch and duplicate qualified names are distinct endings.
    """
    if not isinstance(record, dict):
        return "plan_invalid"
    if record.get("verdict") == "REFUSED":
        reason = record.get("reason")
        return f"plan_refused:{reason}" if isinstance(reason, str) and reason else "plan_refused:unknown"
    if record.get("kind") != "plan":
        return "plan_invalid"
    funded, excluded, count = record.get("funded"), record.get("excluded"), record.get("regions")
    if not isinstance(funded, list) or not isinstance(excluded, list):
        return "plan_rows_missing"
    if isinstance(count, bool) or not isinstance(count, int) or count < 0:
        return "plan_count_invalid"
    if len(funded) + len(excluded) != count:
        return "plan_count_mismatch"
    found = {}
    for bucket, rows in (("funded", funded), ("excluded", excluded)):
        for read in rows:
            error = _read_error(read)
            if error:
                return f"plan_{error}"
            if (read["reason"] == "funded") != (bucket == "funded"):
                return "plan_bucket_conflict"
            name = _qualname(read["region"])
            if name in found:
                return "plan_qualname_collision"
            found[name] = deepcopy(read)
    return found


def _contract_change(read: dict) -> bool:
    """Whether Detective's named operation introduces a structural contract change."""
    gate = read.get("gate") or ""
    command = read.get("next_command") or ""
    return gate.startswith("decompose") or read.get("move") in {"extract", "extract_function", "decompose"} or (
        isinstance(command, str) and command.startswith("detective decompose ")
    )


def next_move(read: object) -> str:
    """Return ``leave``, ``ask``, ``rewrite`` or ``report`` without changing the row.

    Detective's reason is retained beside this move. Uroboros extends exactly the
    ``no_template`` case to a receipt-gated model rewrite; it does not reinterpret
    ``no_gate``, ``unpriced`` or ``over_budget`` as permission to proceed.
    """
    if not isinstance(read, dict) or _read_error(read):
        return "report"
    if read["status"] != "pinned" or read["unmeasured"] or read["clean"] == "unread":
        return "report"
    verdict, reason, judgment = read["verdict"], read["reason"], read["judgment"]
    if verdict not in _VERDICTS or read["clean"] not in {"clean", "not_clean"}:
        return "report"
    if verdict == "DESTRUCTIVE":
        return "leave" if reason == "fenced" else "report"
    if judgment == "leave":
        return "leave" if reason == "judged_leave" else "report"
    if verdict == "SILENT":
        return "leave" if reason == "silent" and read["clean"] == "clean" and not read["smells"] else "report"
    if not read["smells"] or read["clean"] != "not_clean" or _contract_change(read):
        return "report"
    if judgment not in {None, "", "proceed", *_REOPENED}:
        return "report"
    if verdict == "AMBIGUOUS" and judgment != "proceed":
        return "ask" if reason == "escalated" else "report"
    if reason not in _REWRITE_REASONS:
        return "report"
    if reason == "no_template":
        return "rewrite" if read["template"] is None and read["gate"] is None else "report"
    return "rewrite" if read["template"] and read["gate"] else "report"


def guidance(read: object) -> str:
    """Render only supplied evidence and the bounded operation for an actionable region."""
    if not isinstance(read, dict) or next_move(read) not in {"ask", "rewrite"}:
        return ""
    lines = [
        f"Improve {_qualname(read['region'])} in its existing open AST cells using the evidence below.",
        "Preserve all required and forbidden behavior, the function signature, imports, declared functions and dependencies.",
    ]
    if read["template"]:
        move = read.get("move")
        operation = move.replace("_", " ") if isinstance(move, str) and move else read["template"]
        lines.append(f"The recognized opportunity is {operation}.")
        evidence = read.get("template_evidence")
        if isinstance(evidence, str) and evidence:
            lines.append(f"Evidence: {evidence}")
    lines.extend(f"{smell['lens']}: {smell['detail']}" for smell in read["smells"])
    if "paired budget" in (read["gate"] or ""):
        lines.append("The rewrite must also pass the paired opcode budget check.")
    lines.append("Return only the requested AST reply.")
    return "\n".join(lines)


def _budget_outcome(read: dict, verification: dict) -> str:
    """Consume the required paired payoff when this recognized template names that gate."""
    if not read["template"] or "paired budget" not in (read["gate"] or ""):
        return ""
    if "budget" not in verification:
        return "budget_missing"
    budget = verification["budget"]
    if not isinstance(budget, dict):
        return "budget_invalid"
    disposition = budget.get("disposition")
    if disposition in ("refund", "parity"):
        return ""
    if disposition in ("regression", "unmeasurable", "inadmissible"):
        return f"budget_{disposition}"
    return "budget_unknown"


def improvement(before: object, after: object, verification: object, certified: object, interface_unchanged: object = True) -> str:
    """Decide whether to keep a candidate; every other code keeps the certified baseline.

    The preservation verdict is consumed before the after-read: a failed rewrite
    need not have been measured for taste, and missing taste evidence must not hide
    a known behavioral change. The caller's ``certified`` names a certificate for
    the NEW definition; this function cannot establish that identity itself.
    """
    if before is None:
        return "before_missing"
    if not isinstance(before, dict) or _read_error(before):
        return "before_invalid"
    if not isinstance(interface_unchanged, bool):
        return "interface_unverified"
    if not interface_unchanged or _contract_change(before):
        return "contract_change"
    if not isinstance(verification, dict):
        return "verification_unavailable"
    verdict = verification.get("verdict")
    if verdict != "PRESERVED":
        return _PRESERVATION_CODES.get(verdict, "verification_unknown") if isinstance(verdict, str) else "verification_unavailable"
    if not isinstance(certified, bool):
        return "certification_unavailable"
    if not certified:
        return "not_certified"
    if after is None:
        return "after_missing"
    if not isinstance(after, dict) or _read_error(after):
        return "after_invalid"
    if before["region"] != after["region"]:
        return "region_changed"
    if before["status"] != "pinned":
        return "before_not_pinned"
    if after["status"] != "pinned":
        return "after_not_pinned"
    if before["unmeasured"] or before["clean"] == "unread":
        return "before_unmeasured"
    if after["unmeasured"] or after["clean"] == "unread":
        return "after_unmeasured"
    if before["verdict"] not in {"CONSTRUCTIVE", "AMBIGUOUS"} or before["clean"] != "not_clean":
        return "no_improvement_basis"
    if before["judgment"] == "leave":
        return "taste_declined"
    if before["verdict"] == "AMBIGUOUS" and before["judgment"] != "proceed":
        return "judgment_required"
    if before["reason"] not in _REWRITE_REASONS:
        return f"before_excluded:{before['reason']}"
    if before["template"] and not before["gate"]:
        return "gate_missing"
    if after["verdict"] not in _VERDICTS or after["clean"] not in {"clean", "not_clean"}:
        return "after_unknown"
    if after["verdict"] == "DESTRUCTIVE" or after["reason"] == "fenced":
        return "taste_fenced"
    budget = _budget_outcome(before, verification)
    if budget:
        return budget
    old_objections = {smell["lens"] for smell in before["smells"]}
    new_objections = {smell["lens"] for smell in after["smells"]}
    if not old_objections:
        return "no_objection"
    if new_objections - old_objections:
        return "new_objection"
    if before["template"]:
        # The CLI reports only its first recognized template. Another first match
        # cannot establish that the old recognizer no longer fires.
        return "improved" if after["template"] is None else "template_not_discharged"
    return "improved" if new_objections < old_objections else "not_improved"
