"""Verify a module's public writer handoff from native archived evidence.

``verify(read, rounds, *, current=False)`` accepts a relative artifact reader
and one construction's ordered round paths. It returns verified successor
links. It recomputes relative assertions and rival judgments from the exact
run source, contract, test and observer receipt. It does not run archived
Python or infer that an absent observation passed. Historical runs predating
the typed observer remain indexable. The current controller requires it when
applicable.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path, PurePosixPath

from . import contract, decisions, line, repair

_MODE = "pytest.public-call/1"
_CHANGED = "module:public_successor_evidence_changed"


def _assert(holds):
    if not holds:
        raise ValueError(_CHANGED)


def _same(left, right):
    return repair.candidate_key(left) == repair.candidate_key(right)


def _json(read, path):
    data = read(path)
    return json.loads(data) if data is not None else None


def _safe_source(path):
    source = PurePosixPath(path)
    _assert(not source.is_absolute() and ".." not in source.parts)
    return source


def _trusted_round(read, folder, receipt, *, current):
    _assert(PurePosixPath(receipt["round"]).name == folder.name)
    saved = _json(read, folder / "contract.json")
    if saved is None:
        _assert(receipt["source_sha256"] is None and not receipt["observer"]["outcomes"])
        return {}, {}
    path = _safe_source(saved["path"])
    tests = PurePosixPath("tests", f"test_{path.stem}.py")
    _assert(receipt["contract_digest"] == contract.contract_digest(saved)
            and receipt["source"] == str(path) and receipt["test_file"] == str(tests))
    for artifact, key, render in ((path, "source_sha256", contract.render_module),
                                  (tests, "test_sha256", contract.render_tests)):
        data = read(folder / artifact)
        if data is None:
            _assert(receipt[key] is None and not receipt["observer"]["outcomes"])
        else:
            _assert(receipt[key] == hashlib.sha256(data).hexdigest() and render(saved) == ("ok", data.decode()))
    observer = receipt["observer"]
    if current:
        _assert(observer["recorder_sha256"] == hashlib.sha256(line._FAILURE_RECORDER.encode()).hexdigest())
    checks = line.public_checks_from_contract(saved)
    items = {f"{tests}::{name}": item for check in checks for name, item in check["tests"].items()}
    _assert(set(observer["outcomes"]) <= items.keys())
    expected = []
    for check in checks:
        probe = check["probe"]
        standing = {}
        for name, item in check["tests"].items():
            outcome = observer["outcomes"].get(f"{tests}::{name}", {})
            standing[name] = line.public_test_standing(item, outcome)
            _assert(standing[name] != "inconsistent")
        expected.append({"probe": probe["id"], "basis": probe["basis"], "tests": standing})
    _assert(_same(receipt["checks"], expected))
    return line._public_findings(checks, receipt), saved


def _request(call):
    return json.JSONDecoder().raw_decode(call["request"]["messages"][0]["content"])[0]


def _native_assignment(origin, name, rejected):
    calls, saved, entered = origin
    reopened, basis, _ = contract.reissue(saved, name)
    for row in calls:
        if row.get("qualname") != name or row.get("fill") != "filled":
            continue
        candidate = line._writer_reply(row)
        if reopened not in ("reissued", "unwritten"):
            continue
        status, filled = contract.fill(basis, name, candidate)
        if status == "filled" and contract.contract_digest(filled) == contract.contract_digest(saved):
            _assert(any(_same(candidate, saved_item) for saved_item in rejected))
            return
    # Fixed code creates no writer assignment to exclude.
    _assert(not contract._find(entered, name)[0].get("ast_template") or not rejected)


def _wire(folder, call, entry, seen):
    entered = entry["contract"]["value"]
    name = call["qualname"]
    prompt = _request(call)
    checks = [item for check in line.public_checks_from_contract(entered)
              if check["probe"]["execution"]["name"] == name for item in check["tests"].values()]
    offered = [item for item in prompt["function"]["intent_test"].get("derived", ())
               if "semantic_probe" in item["witness"]]
    _assert(prompt["target"] == name and _same(offered, checks))
    repair_entry = entry["repairs"].get(name, {})
    claimed = repair_entry.get("public_checks") if repair_entry.get("basis") == entry["contract"]["digest"] else None
    _assert(_same(prompt.get("public_observations"), claimed))
    immediate = next(reversed(seen.values()))[0].get(name) if seen else None
    if immediate:
        _assert(_same(claimed, immediate))
    if not claimed:
        return None
    source = PurePosixPath(claimed[0]["round"]).name
    source_findings, origin = seen[source]
    _assert(source != folder.name and _same(claimed, source_findings[name]))
    rejected = repair_entry["rejected"]
    shown = prompt.get("excluded_assignments", prompt.get("repair", {}).get("rejected"))
    if rejected:
        _assert(_same(rejected, shown))
    _native_assignment(origin, name, rejected)
    if call.get("native_repeat") is not None:
        repeated = call["native_repeat"]
        reply = line._writer_reply(call)
        _assert(call["fill"] == decisions.REPEATED and repeated["basis"] == entry["contract"]["digest"]
                and repeated["candidate_key"] == repair.candidate_key(reply)
                and any(_same(reply, candidate) for candidate in rejected))
    return {"prior": source, "successor": folder.name, "function": name}


def verify(read, rounds, *, current=False, initial=None):
    """Recompute public successor warrants and compare them to the actual wire."""
    seen, links, observed = {}, [], []
    try:
        if not current and not any((_json(read, folder / "semantic-checks.json") or {}).get("observer", {}).get("mode") == _MODE
                                   for folder in rounds):
            return links
        for index, folder in enumerate(rounds):
            entry = _json(read, folder / "entry.json")
            raw_calls = read(folder / "calls.jsonl")
            calls = [] if raw_calls is None else [json.loads(row) for row in raw_calls.splitlines()]
            if entry is None:
                _assert(not calls and (not current or read(folder / "play.json") is None))
                continue
            entered = entry["contract"]["value"]
            _assert(entry["contract"]["digest"] == contract.contract_digest(entered))
            if index == 0 and initial is not None:
                _assert(_same(entered, initial))
            action = entry["action"]
            if action.get("step") == "reissue":
                revised = folder.parent / PurePosixPath(entry["contract"]["path"]).name
                _assert(_same(_json(read, revised), entered))
            checks = line.public_checks_from_contract(entered)
            if not checks:
                continue
            for call in calls:
                if link := _wire(folder, call, entry, seen):
                    links.append(link)
            receipt = _json(read, folder / "semantic-checks.json")
            if receipt is None and not current and index == len(rounds) - 1:
                continue
            _assert(receipt is not None and receipt["observer"]["mode"] == _MODE)
            findings, saved = _trusted_round(read, folder, receipt, current=current)
            seen[folder.name] = findings, (calls, saved, entered)
            observed.append(receipt)
        if observed:
            terminal = _json(read, rounds[0].parent / "line.json")
            if terminal is not None:
                _assert(_same(terminal.get("semantic_checks"), observed))
                if terminal["outcome"] == "done":
                    _assert(line.public_checks_complete(observed[-1]))
    except (KeyError, TypeError, ValueError, OSError, AttributeError) as error:
        raise ValueError(_CHANGED) from error
    return links


def verify_path(folder: Path, *, initial=None):
    """Verify the current controller's owned round directories."""
    def read(relative):
        path = folder / relative
        return path.read_bytes() if path.is_file() else None

    return verify(read, sorted(path.relative_to(folder) for path in folder.glob("round_*") if path.is_dir()),
                  current=True, initial=initial)
