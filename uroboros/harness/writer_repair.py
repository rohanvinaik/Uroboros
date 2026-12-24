"""Compact presentation of a substantive writer repair, version 1.

project(repair, holes) returns a JSON brief for the writer. It carries the current
decision, the available checked witnesses, and a source rendering of the latest
rejected assignment. Bounded fields are admitted as complete JSON values. Counts
identify evidence omitted from a field, and a content digest identifies the full
input. capture(folder, repair, holes) saves those exact bytes beside the wire logs
and returns the same brief. Both functions consume the full post-planning repair.
Neither changes a rejection, grants an observer verdict, or selects a candidate.
"""

import hashlib
import json
from pathlib import Path

from . import revision_evidence
from .line import _rejected_cells


def _record_bytes(repair: dict) -> bytes:
    encoded = json.dumps(repair, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return encoded.encode("utf-8", errors="backslashreplace")


def _fits(value: object, limit: int) -> bool:
    """Bound a complete displayed value, rejecting strings with unpaired surrogates."""
    try:
        return len(json.dumps(value, ensure_ascii=False, indent=1).encode("utf-8")) <= limit
    except UnicodeEncodeError:
        return False


def _project(repair: dict, holes: dict, data: bytes) -> dict:
    digest = hashlib.sha256(data).hexdigest()
    brief = {
        "format": "uroboros.writer-repair/1",
        "record": {"file": f"writer-repair-{digest}.json", "sha256": digest, "bytes": len(data)},
    }
    omitted = {}

    def keep(name: str, value: object, limit: int) -> None:
        if value is None:
            return
        if _fits(value, limit):
            brief[name] = value
        else:
            omitted[name] = 1

    for key, limit in (("judgment", 128), ("ending", 256), ("basis", 80), ("instruction", 768)):
        keep(key, repair.get(key), limit)

    diagnosis = repair.get("diagnosis") if isinstance(repair.get("diagnosis"), dict) else repair
    if diagnosis is not repair:
        keep("previous_ending", diagnosis.get("ending"), 256)
    origin = repair.get("origin") or {}
    if isinstance(origin, dict) and origin:
        keep("origin", {key: origin[key] for key in ("judgment", "ending") if key in origin}, 512)
    keep("decision", diagnosis.get("decision"), 512)
    keep("observations", diagnosis.get("observations") or None, 1024)
    test_rerun = diagnosis.get("test_rerun")
    if isinstance(test_rerun, dict):
        keep("test_rerun", test_rerun, 4096)
        if "test_rerun" not in brief:
            keep("test_rerun_status", test_rerun.get("status"), 256)
    failure = diagnosis.get("fill_failure")
    if isinstance(failure, dict):
        keep("fill", failure.get("fill"), 256)
    source_repair = repair.get("source_repair")
    if isinstance(source_repair, dict) and source_repair.get("basis") == repair.get("basis"):
        keep("source_repair", source_repair, 8192)
    expression_attempt = repair.get("expression_attempt")
    if isinstance(expression_attempt, dict) and expression_attempt.get("basis") == repair.get("basis"):
        keep("expression_attempt", expression_attempt, 4096)
    keep("revision_evidence", revision_evidence.display(repair), 4096)

    witnesses = repair.get("witnesses") or diagnosis.get("witnesses") or []
    shown = []
    if isinstance(witnesses, list):
        for row in witnesses:
            if isinstance(row, dict) and len(shown) < 8 and _fits([*shown, row], 3072):
                shown.append(row)
        if len(shown) < len(witnesses):
            omitted["witnesses"] = len(witnesses) - len(shown)
    else:
        omitted["witnesses_field"] = 1
    if shown:
        brief["witnesses"] = shown

    rejected = repair.get("rejected") or []
    if isinstance(rejected, list) and rejected:
        cells = _rejected_cells(rejected[-1], holes)
        if cells:
            keep("latest_rejected_cells", [{"cell": name, "source": source} for name, source in cells], 2048)
        count = len(rejected) - int("latest_rejected_cells" in brief)
        if count:
            omitted["rejected_assignments"] = count
    elif not rejected:
        keep("prior_code", diagnosis.get("prior_code"), 2048)
    else:
        omitted["rejected_field"] = 1
    if omitted:
        brief["omitted"] = omitted
    return brief


def project(repair: dict, holes: dict) -> dict:
    """Project a repair without performing I/O; the caller retains the full record."""
    return _project(repair, holes, _record_bytes(repair))


def capture(folder: Path, repair: dict, holes: dict) -> dict:
    """Persist the digest-addressed source of the writer's brief in its play round."""
    data = _record_bytes(repair)
    brief = _project(repair, holes, data)
    (folder / brief["record"]["file"]).write_bytes(data)
    return brief
