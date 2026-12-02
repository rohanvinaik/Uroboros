"""Persistent bounded construction loop over the existing coding line.

Frozen API: run(source, out, model_key, *, design_budget=2, resume=False,
ceiling=2, inquiry_budget=2, taste=False, target=None, learning_memory_file=None,
learning_budget=2, repair_render="record", chat=None, runner=None) -> dict.
next_action(result) -> {action: done|propose|stop, code, ...}. Done requires
checked/admitted admission. A proposal becomes delivery only after a fresh whole
line and admission. There is no translation revision, helper synthesis or
multi-module composition in this increment.
configure_parser(parser) registers the single-unit CLI options. command(args,
model_key) prints only outcome/code, checkpoint path and valid latest line advice;
it returns 0 for done, 1 for unresolved, 2 for input/checkpoint refusal.

State format uroboros.construction/1 binds the absolute output root, original
source bytes, exact validated initial ledger bytes, options, Uroboros source and
model profile. Every completed attempt owns a controller-result.json equal to
its line.json and saved result; all attempt files, including selected/taste
artifacts, are hashed. Resume validates the full state and its references before
using it. It restores a completed result as historical, never a new measurement.
Interrupted attempts retain their numbered directories. Proposal entries spend
the design budget before the actual call, including calls interrupted in flight.
Completed proposals interrupted before snapshotting are applied from their saved
record without another model call. Construction snapshots and attempt order must
reconstruct the same ordered proposal history. Source bytes are read once per run.

Only the latest attempt-local round contract may authorize ordinary redesign.
A fixed-scaffold contradiction discovered before any play instead binds the
attempt's exact saved input and is recomputed before proposal and on resume;
it is never represented as a runtime observation or a fabricated round. Its parent
doc, premises/confirmation, domain, authored tests, dependencies and effective
signatures must equal the frozen authority. Function code and monotone appended
derived tests may vary; only design.apply may change the construction. Existing
legal added imports, objects or filled object cells are currently named
 design:unsupported_generated_state for redesign, not wrong intent. They do not
invalidate successful ordinary line delivery. Construction cycle identity uses
design.construction_key and ignores filled code. Every new construction runs the
whole coding line again. The initial learning ledger is snapshotted byte exactly;
subsequent ledgers are validated and remain subject to destination premise checks.

Checkpoint hashes detect evidence changes; they are not signatures or protection
against a party replacing every artifact and its receipt. Underlying model weights
and external engine versions are not pinned here. These mechanics establish no
model capability, gamma claim or measurement proxy for design quality.
"""

from __future__ import annotations

import argparse
import contextlib
import copy
import fcntl
import hashlib
import json
from pathlib import Path

from uroboros.harness import contract, design, learning, line, repair

FORMAT = "uroboros.construction/1"


def next_action(result: object) -> dict:
    """Consume every line outcome without interpreting unknown evidence as consent."""
    if not isinstance(result, dict) or not isinstance(result.get("outcome"), str):
        return {"action": "stop", "code": "design:invalid_line"}
    outcome = result["outcome"]
    if outcome == "done":
        admission = result.get("admission")
        if not isinstance(admission, dict) or admission.get("outcome") not in ("checked", "admitted"):
            return {"action": "stop", "code": "design:admission_unchecked"}
        return {"action": "done", "code": "done"}
    if outcome == "unresolved":
        if result.get("semantic_pending") == "semantic_public:observation_incomplete":
            return {"action": "stop", "code": result["semantic_pending"], "evidence": result.get("semantic_checks", [])}
        pending = result.get(contract.PUBLIC_AUTHORITY_PENDING)
        if isinstance(pending, dict) and isinstance(pending.get("code"), str):
            return {"action": "stop", "code": pending["code"], "evidence": pending}
    if outcome == "escalated":
        entries = result.get("escalated")
        if not isinstance(entries, list) or not entries:
            return {"action": "stop", "code": "design:invalid_escalation"}
        for entry in entries:
            if not isinstance(entry, dict) or not isinstance(entry.get("why"), str):
                return {"action": "stop", "code": "design:invalid_escalation"}
        # An independent intent/tool residual cannot be repaired by changing form.
        construction_reasons = ("decompose", "scaffold:fixed_unpack_contradiction", "scaffold:fixed_empty_path_contradiction")
        unresolved = [e for e in entries if e["why"] not in construction_reasons and not e["why"].startswith("blocked_by:")]
        if unresolved:
            checked = _checked_public_handback(result, unresolved)
            if checked:
                return {"action": "stop", "code": "project:semantic_probe_contradicted", "evidence": checked}
            return {"action": "stop", "code": "design:unresolved", "evidence": unresolved}
        candidates = [e for e in entries if e["why"] in construction_reasons and isinstance(e.get("function"), str) and e["function"]]
        if candidates:
            return {"action": "propose", "code": candidates[0]["why"], "function": candidates[0]["function"], "evidence": candidates[0]}
        return {"action": "stop", "code": "design:no_owner"}
    return {"action": "stop", "code": "line:" + outcome}


def _checked_public_handback(result, unresolved):
    """Retain a reached refutation on the terminal source for each stopping owner."""
    receipts = result.get("semantic_checks")
    if not isinstance(receipts, list) or not receipts or not isinstance(receipts[-1], dict):
        return []
    latest = receipts[-1]
    if not latest.get("source_sha256") or not latest.get("contract_digest") or latest.get("round") != result.get("played"):
        return []
    checked = []
    for entry in unresolved:
        findings = entry.get("public_findings")
        if not isinstance(findings, list) or not findings or not all(
            isinstance(row, dict) and row.get("status") == "contradicts"
            and all(row.get(key) == latest[key] for key in ("round", "source_sha256", "contract_digest"))
            for row in findings
        ):
            return []
        checked.extend(findings)
    return checked


def _hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _same(left, right) -> bool:
    return repair.candidate_key(left) == repair.candidate_key(right)


def _save(path: Path, value: object) -> None:
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def _load(path: Path):
    value = json.loads(path.read_text())
    repair.candidate_key(value)
    return value


def _digest(value) -> bool:
    return isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef")


def _local(folder: Path, relative, *, directory=False) -> Path:
    """A canonical owned path with no symlink component; existence is required."""
    if not isinstance(relative, str) or not relative:
        raise ValueError("design:artifact_path_invalid")
    part = Path(relative)
    if part.is_absolute() or part.as_posix() != relative or any(p in (".", "..") for p in part.parts):
        raise ValueError("design:artifact_path_invalid")
    path = folder / part
    if path == folder or not path.resolve().is_relative_to(folder) or any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(folder)):
        raise ValueError("design:artifact_path_invalid")
    if not (path.is_dir() if directory else path.is_file()):
        raise ValueError("design:artifact_missing")
    return path


def _owned_path(folder: Path, value, *, directory=False) -> Path:
    if not isinstance(value, str) or not value:
        raise ValueError("design:artifact_path_invalid")
    path = Path(value)
    if not path.is_absolute() or not path.is_relative_to(folder):
        raise ValueError("design:foreign_artifact")
    return _local(folder, path.relative_to(folder).as_posix(), directory=directory)


def _basis(source: bytes, model_key: str, budget: int, options: dict, initial: bytes | None) -> dict:
    package = Path(contract.__file__).resolve().parents[1]
    files = {str(p.relative_to(package)): _hash(p) for p in sorted(package.rglob("*.py"))}
    files["controller"] = _hash(Path(__file__))
    files["design"] = _hash(Path(design.__file__))
    return {"source": hashlib.sha256(source).hexdigest(), "model": model_key, "profile": contract.MODELS[model_key],
            "design_budget": budget, "options": options, "implementation": repair.candidate_key(files),
            "initial_learning": hashlib.sha256(initial).hexdigest() if initial is not None else None}


def _files(directory: Path) -> list[Path]:
    paths = []
    for path in sorted(directory.rglob("*")):
        if "__pycache__" in path.parts or ".git" in path.parts:
            continue
        if path.is_symlink():
            raise ValueError("design:artifact_path_invalid")
        if path.is_file():
            paths.append(path)
    return paths


def _retain_files(folder: Path, state: dict, directory: Path) -> None:
    for path in _files(directory):
        state["artifacts"][path.relative_to(folder).as_posix()] = _hash(path)


def _checked_file(folder: Path, state: dict, relative: str) -> Path:
    path = _local(folder, relative)
    if relative not in state["artifacts"] or _hash(path) != state["artifacts"][relative]:
        raise ValueError("design:checkpoint_evidence_changed")
    return path


def _effective_signature(node):
    held = (node.get("ast_template") or {}).get("signature")
    supplied = node.get("signature")
    if supplied is not None and held is not None and not _same(supplied, held):
        raise ValueError("design:authority_changed")
    signature = supplied if supplied is not None else held
    if contract._signature_verdict(signature) != "ok":
        raise ValueError("design:interface_unfixed")
    return signature


def _authority_pair(parent: dict, current: dict, *, construction=False) -> tuple[dict, dict]:
    """Project exactly allowed function changes, checking the monotone tests first."""
    if contract.contract_verdict(current) != "ok":
        raise ValueError("design:contract_invalid")
    before, after = copy.deepcopy(parent), copy.deepcopy(current)
    for value in (before, after):
        if value.get("added_imports") == []:
            value.pop("added_imports")
    old = {name: (kind, node) for name, kind, node, _ in contract.elements(before)}
    new = {name: (kind, node) for name, kind, node, _ in contract.elements(after)}
    for name, (kind, node) in old.items():
        other_kind, other = new.get(name, (None, None))
        if other_kind != kind:
            raise ValueError("design:authority_changed")
        if kind != "function":
            continue
        signature, written = _effective_signature(node), _effective_signature(other)
        if not _same(signature, written):
            raise ValueError("design:authority_changed")
        held = node["intent_test"].get("derived", [])
        added = other["intent_test"].get("derived", [])
        if not isinstance(added, list) or len(added) < len(held) or not _same(held, added[:len(held)]):
            raise ValueError("design:derived_tests_changed")
        for item in (node, other):
            item.pop("code", None)
            item["signature"] = signature
            item["intent_test"].pop("derived", None)
            if construction:
                item.pop("ast_template", None)
                item.pop("archetype", None)
    return before, after


def _without_generated(unit: dict, parent_names: set) -> dict:
    """Only identify a legal generated-state limitation, never adopt those changes."""
    value = copy.deepcopy(unit)
    value.pop("added_imports", None)
    for _name, kind, node, _ in contract.elements(value):
        if kind == "object":
            node.pop("value", None)
    def remove(node, kind, prefix=""):
        for field in ("objects", "body", "members", "functions"):
            if not isinstance(node.get(field), list):
                continue
            kept = []
            for child in node[field]:
                child_kind = contract._kind(child)
                name = prefix + child[child_kind]
                if child_kind == "object" and name not in parent_names and child.get("added_by"):
                    continue
                remove(child, child_kind, name + ".")
                kept.append(child)
            node[field] = kept
    remove(value, "module")
    return value


def _authority(parent: dict, current: dict, *, construction=False) -> None:
    before, after = _authority_pair(parent, current, construction=construction)
    if _same(before, after):
        return
    names = {name for name, _kind, _node, _ in contract.elements(parent)}
    if _same(_without_generated(before, names), _without_generated(after, names)):
        raise ValueError("design:unsupported_generated_state")
    raise ValueError("design:authority_changed")


def _delivery_authority(parent: dict, current: dict, *, construction=False) -> None:
    """Ordinary delivery may contain legal generated cells, never changed intent."""
    before, after = _authority_pair(parent, current, construction=construction)
    names = {name for name, _kind, _node, _ in contract.elements(parent)}
    if not _same(_without_generated(before, names), _without_generated(after, names)):
        raise ValueError("design:authority_changed")


def _delivery(folder: Path, state: dict, entry: dict) -> None:
    """Selected taste output must remain owned by this exact completed attempt."""
    result = entry["result"]
    if result.get("outcome") != "done":
        return
    if next_action(result)["action"] != "done":
        return
    attempt = _local(folder, entry["directory"], directory=True)
    played = _owned_path(attempt, result.get("played"), directory=True)
    selected = _owned_path(attempt, result.get("selected", str(played)), directory=True)
    taste = result.get("taste")
    if taste is not None:
        if not isinstance(taste, dict) or taste.get("selected") != str(selected):
            raise ValueError("design:selected_invalid")
        if selected != played and (not isinstance(taste.get("admission"), dict) or taste["admission"].get("outcome") not in ("checked", "admitted")):
            raise ValueError("design:selected_unchecked")
    elif selected != played:
        raise ValueError("design:selected_unchecked")
    for delivery in {played, selected}:
        saved = _checked_file(folder, state, (delivery / "contract.json").relative_to(folder).as_posix())
        unit = _load(saved)
        if contract.contract_verdict(unit) != "ok":
            raise ValueError("design:contract_invalid")
        original = _load(_checked_file(folder, state, "original.json"))
        authored = _load(_checked_file(folder, state, entry["contract"]))
        _delivery_authority(original, unit, construction=True)
        _delivery_authority(authored, unit)
        _checked_file(folder, state, (delivery / unit["path"]).relative_to(folder).as_posix())


def _completed(folder: Path, state: dict, entry: dict) -> None:
    attempt = _local(folder, entry["directory"], directory=True)
    result_file = entry["directory"] + "/controller-result.json"
    if entry.get("result_file") != result_file or not isinstance(entry.get("result"), dict):
        raise ValueError("design:checkpoint_invalid")
    saved = _load(_checked_file(folder, state, result_file))
    recorded = _load(_checked_file(folder, state, entry["directory"] + "/line.json"))
    if not _same(saved, entry["result"]) or not _same(recorded, saved):
        raise ValueError("design:line_evidence_changed")
    actual = {p.relative_to(folder).as_posix() for p in _files(attempt)}
    held = {name for name in state["artifacts"] if name.startswith(entry["directory"] + "/")}
    if actual != held:
        raise ValueError("design:checkpoint_evidence_changed")
    started = _load(_checked_file(folder, state, entry["contract"]))
    if line.public_checks_from_contract(started):
        from . import module_replay

        try:
            module_replay.verify_path(attempt, initial=started)
        except ValueError as error:
            raise ValueError("design:public_successor_evidence_changed") from error
    _delivery(folder, state, entry)


def _checkpoint_shape(folder: Path, state: dict, basis: dict) -> None:
    required = {"format", "root", "basis", "phase", "outcome", "current", "attempts", "proposals", "decisions", "residuals", "design_calls", "constructions", "artifacts"}
    allowed = required | {"code", "line", "learning_memory"}
    if not isinstance(state, dict) or not required <= set(state) <= allowed or state.get("format") != FORMAT:
        raise ValueError("design:checkpoint_invalid")
    if state["root"] != str(folder) or not _same(state["basis"], basis):
        raise ValueError("design:checkpoint_basis_changed")
    if state["phase"] not in ("ready", "running_line", "decide", "proposing", "finished"):
        raise ValueError("design:checkpoint_invalid")
    if any(not isinstance(state[key], list) for key in ("attempts", "proposals", "decisions", "residuals", "constructions")):
        raise ValueError("design:checkpoint_invalid")
    if type(state["design_calls"]) is not int or not 0 <= state["design_calls"] <= basis["design_budget"] or len(state["proposals"]) != state["design_calls"]:
        raise ValueError("design:checkpoint_invalid")
    keys = state["constructions"]
    if not keys or len(keys) > state["design_calls"] + 1 or not all(_digest(key) for key in keys) or len(set(keys)) != len(keys):
        raise ValueError("design:checkpoint_invalid")
    if state["current"] != f"contract_{len(keys)-1:02d}.json":
        raise ValueError("design:checkpoint_invalid")
    if not isinstance(state["artifacts"], dict) or not all(isinstance(key, str) and _digest(value) for key, value in state["artifacts"].items()):
        raise ValueError("design:checkpoint_invalid")
    if any(not isinstance(value, dict) or not isinstance(value.get("code"), str) for value in state["residuals"]):
        raise ValueError("design:checkpoint_invalid")
    if any(not isinstance(value, dict) or value.get("action") not in ("done", "stop", "propose") or not isinstance(value.get("code"), str) for value in state["decisions"]):
        raise ValueError("design:checkpoint_invalid")
    finished = state["phase"] == "finished"
    if finished and (state["outcome"] not in ("done", "unresolved") or not isinstance(state.get("code"), str)):
        raise ValueError("design:checkpoint_invalid")
    if not finished and (state["outcome"] != "running" or "code" in state):
        raise ValueError("design:checkpoint_invalid")


def _checkpoint_attempts(folder: Path, state: dict) -> None:
    completed = []
    for index, entry in enumerate(state["attempts"]):
        if not isinstance(entry, dict) or entry.get("index") != index or type(entry.get("index")) is not int or entry.get("directory") != f"attempt_{index:02d}":
            raise ValueError("design:checkpoint_invalid")
        if entry.get("contract") not in {f"contract_{i:02d}.json" for i in range(len(state["constructions"]))} or entry.get("status") not in ("running", "interrupted", "completed"):
            raise ValueError("design:checkpoint_invalid")
        base = {"index", "contract", "status", "directory"}
        if entry["status"] == "completed":
            if set(entry) != base | {"result", "result_file"}:
                raise ValueError("design:checkpoint_invalid")
            _completed(folder, state, entry)
            completed.append(entry)
        elif set(entry) != base or (entry["status"] == "running" and (index != len(state["attempts"])-1 or state["phase"] != "running_line")):
            raise ValueError("design:checkpoint_invalid")
    if state["phase"] == "running_line" and (not state["attempts"] or state["attempts"][-1]["status"] != "running"):
        raise ValueError("design:checkpoint_invalid")
    if "line" in state and (not completed or not _same(state["line"], completed[-1]["result"])):
        raise ValueError("design:line_evidence_changed")
    if state["phase"] in ("decide", "proposing", "finished") and (not completed or state["attempts"][-1]["status"] != "completed" or "line" not in state):
        raise ValueError("design:checkpoint_invalid")
    if state["phase"] == "finished" and (state["outcome"] == "done") != (state["code"] == "done"):
        raise ValueError("design:checkpoint_invalid")
    if state.get("code") == "done" and next_action(state["line"])["action"] != "done":
        raise ValueError("design:admission_unchecked")


def _checkpoint_proposals(folder: Path, state: dict) -> None:
    previous_attempt = -1
    for index, entry in enumerate(state["proposals"]):
        fields = {"index", "function", "attempt", "status", "file", "outcome"}
        if not isinstance(entry, dict) or set(entry) != fields or type(entry["index"]) is not int or entry["index"] != index:
            raise ValueError("design:checkpoint_invalid")
        attempt = entry["attempt"]
        if type(attempt) is not int or not 0 <= attempt < len(state["attempts"]) or state["attempts"][attempt]["status"] != "completed":
            raise ValueError("design:checkpoint_invalid")
        if attempt < previous_attempt:
            raise ValueError("design:checkpoint_chronology")
        previous_attempt = attempt
        if not isinstance(entry["function"], str) or not entry["function"] or entry["status"] not in ("running", "interrupted", "completed"):
            raise ValueError("design:checkpoint_invalid")
        if entry["status"] == "completed":
            if entry["file"] != f"proposal_{index:02d}.json":
                raise ValueError("design:checkpoint_invalid")
            value = _load(_checked_file(folder, state, entry["file"]))
            if not isinstance(value, dict) or value.get("outcome") != entry["outcome"] or entry["outcome"] not in ("proposed", "refused"):
                raise ValueError("design:checkpoint_invalid")
        elif entry["file"] is not None or entry["outcome"] is not None or (entry["status"] == "running" and (index != len(state["proposals"])-1 or state["phase"] != "proposing")):
            raise ValueError("design:checkpoint_invalid")
    if state["phase"] == "proposing" and (not state["proposals"] or state["proposals"][-1]["status"] != "running"):
        raise ValueError("design:checkpoint_invalid")


def _checkpoint_chronology(folder: Path, state: dict) -> None:
    """Reconstruct every construction transition from its completed line/proposal."""
    number = 0
    grouped = {}
    for proposal in state["proposals"]:
        grouped.setdefault(proposal["attempt"], []).append(proposal)
    for attempt in state["attempts"]:
        if attempt["contract"] != f"contract_{number:02d}.json":
            raise ValueError("design:checkpoint_chronology")
        proposals = grouped.get(attempt["index"], [])
        if not proposals:
            continue
        action = next_action(attempt["result"])
        current = _played_contract(folder, state, attempt)
        for entry in proposals:
            if action["action"] != "propose" or entry["function"] != action["function"]:
                raise ValueError("design:checkpoint_chronology")
            if entry["status"] != "completed":
                continue
            proposed = _load(_checked_file(folder, state, entry["file"]))
            code, revised = _revision(current, proposed, entry["function"], state["constructions"][:number + 1])
            final_entry = entry["index"] == len(state["proposals"]) - 1 and attempt["index"] == len(state["attempts"]) - 1
            if code != "revised":
                if not final_entry or state["phase"] not in ("decide", "finished") or state["phase"] == "finished" and state["code"] != code:
                    raise ValueError("design:checkpoint_chronology")
                continue
            identity = design.construction_key(revised)
            if number + 1 == len(state["constructions"]):
                if not final_entry or state["phase"] != "decide":
                    raise ValueError("design:checkpoint_chronology")
                continue  # persisted proposal; the snapshot was not committed yet
            number += 1
            snapshot = _load(_checked_file(folder, state, f"contract_{number:02d}.json"))
            if state["constructions"][number] != identity or not _same(snapshot, revised) or entry is not proposals[-1]:
                raise ValueError("design:checkpoint_chronology")
    if number != len(state["constructions"]) - 1:
        raise ValueError("design:checkpoint_chronology")


def _restore(folder: Path, basis: dict) -> dict:
    state = _load(_local(folder, "project.json"))
    _checkpoint_shape(folder, state, basis)
    roots = {"original.json", "learning-original.json"} | {f"contract_{i:02d}.json" for i in range(len(state["constructions"]))} | {f"proposal_{i:02d}.json" for i in range(state["design_calls"])}
    directories = {f"attempt_{i:02d}" for i in range(len(state["attempts"]))}
    for relative in state["artifacts"]:
        path = Path(relative)
        if relative not in roots and (len(path.parts) < 2 or path.parts[0] not in directories):
            raise ValueError("design:checkpoint_invalid")
        _checked_file(folder, state, relative)
    original_path = _checked_file(folder, state, "original.json")
    if _hash(original_path) != basis["source"]:
        raise ValueError("design:checkpoint_evidence_changed")
    original = _load(original_path)
    for index, identity in enumerate(state["constructions"]):
        current = _load(_checked_file(folder, state, f"contract_{index:02d}.json"))
        if design.construction_key(current) != identity or (index == 0 and not _same(original, current)):
            raise ValueError("design:checkpoint_evidence_changed")
        if index:
            _authority(original, current, construction=True)
    if basis["initial_learning"] is not None:
        initial = _checked_file(folder, state, "learning-original.json")
        if _hash(initial) != basis["initial_learning"]:
            raise ValueError("design:checkpoint_evidence_changed")
        learning.validate(_load(initial))
    if "learning_memory" in state:
        memory = state["learning_memory"]
        if not isinstance(memory, str) or (memory != "learning-original.json" and memory not in {f"attempt_{i:02d}/learning-memory.json" for i in range(len(state["attempts"]))}):
            raise ValueError("design:checkpoint_invalid")
        learning.validate(_load(_checked_file(folder, state, memory)))
    elif basis["initial_learning"] is not None:
        raise ValueError("design:checkpoint_invalid")
    _checkpoint_attempts(folder, state)
    _checkpoint_proposals(folder, state)
    _checkpoint_chronology(folder, state)
    return state


def _finish(folder: Path, state: dict, code: str) -> dict:
    state.update(phase="finished", outcome="done" if code == "done" else "unresolved", code=code)
    _save(folder / "project.json", state)
    return state


def _snapshot(folder: Path, state: dict, number: int, current: dict) -> Path:
    path = folder / f"contract_{number:02d}.json"
    if path.exists() and (path.is_symlink() or not _same(_load(path), current)):
        raise ValueError("design:checkpoint_evidence_changed")
    _save(path, current)
    state["artifacts"][path.name] = _hash(path)
    state["current"] = path.name
    return path


def _played_contract(folder: Path, state: dict, entry: dict | None = None) -> dict:
    """Require the latest round, or a freshly verified pre-play scaffold refusal."""
    entry = state["attempts"][-1] if entry is None else entry
    _completed(folder, state, entry)
    destination = _local(folder, entry["directory"], directory=True)
    rounds = [path for path in destination.iterdir() if path.is_dir() and path.name.startswith("round_") and path.name[6:].isdigit()]
    if entry["result"].get("played") is None:
        return _preflight_contract(folder, state, entry, rounds)
    played = _owned_path(destination, entry["result"].get("played"), directory=True)
    if not rounds or played != max(rounds, key=lambda p: int(p.name[6:])):
        raise ValueError("design:latest_snapshot_missing")
    path = _checked_file(folder, state, (played / "contract.json").relative_to(folder).as_posix())
    current = _load(path)
    original = _load(_checked_file(folder, state, "original.json"))
    authored = _load(_checked_file(folder, state, entry["contract"]))
    _authority(original, current, construction=True)
    _authority(authored, current)
    return current


def _preflight_contract(folder: Path, state: dict, entry: dict, rounds: list) -> dict:
    """Re-establish the exact fixed-path warrant; no missing-round fallback."""
    result = entry["result"]
    path = _checked_file(folder, state, entry["contract"])
    if rounds or result.get("rounds") != [] or result.get("outcome") != "escalated" or result.get("contract") != str(path):
        raise ValueError("design:preflight_evidence_invalid")
    current = _load(path)
    findings = line.premises_unready(current)
    if not findings or any(row.get("why") not in ("scaffold:fixed_unpack_contradiction", "scaffold:fixed_empty_path_contradiction") for row in findings):
        raise ValueError("design:preflight_warrant_unavailable")
    entries = result.get("escalated")
    if (not isinstance(entries, list) or any(not isinstance(row, dict) for row in entries)
            or not _same(findings, [{key: row.get(key) for key in ("function", "why", "detail")} for row in entries])):
        raise ValueError("design:preflight_evidence_changed")
    original = _load(_checked_file(folder, state, "original.json"))
    _authority(original, current, construction=True)
    return current


def _attempt(folder: Path, state: dict, model_key: str, options: dict, chat, runner) -> dict:
    number = len(state["attempts"])
    destination = folder / f"attempt_{number:02d}"
    entry = {"index": number, "contract": state["current"], "status": "running", "directory": destination.name}
    state["attempts"].append(entry)
    state["phase"] = "running_line"
    _save(folder / "project.json", state)
    line_options = dict(options)
    line_options["target"] = Path(options["target"]) if options["target"] is not None else None
    line_options["learning_memory_file"] = _checked_file(folder, state, state["learning_memory"]) if "learning_memory" in state else None
    result = line.execute_line(_checked_file(folder, state, state["current"]), destination, model_key, "local",
                               line_options.pop("ceiling"), chat=chat, runner=runner, **line_options)
    if not isinstance(result, dict):
        raise TypeError("design:invalid_line")
    result_path = destination / "controller-result.json"
    if not destination.is_dir() or result_path.exists():
        raise ValueError("design:line_artifact_missing")
    _save(result_path, result)
    entry.update(status="completed", result=copy.deepcopy(result), result_file=result_path.relative_to(folder).as_posix())
    _retain_files(folder, state, destination)
    _completed(folder, state, entry)
    state["line"] = copy.deepcopy(result)
    memory = destination / "learning-memory.json"
    if memory.is_file():
        learning.validate(_load(memory))
        state["learning_memory"] = memory.relative_to(folder).as_posix()
    state["phase"] = "decide"
    _save(folder / "project.json", state)
    return result


def _proposal_authority(current: dict, revised: dict, target: str) -> None:
    _authority(current, revised, construction=True)
    before, after = copy.deepcopy(current), copy.deepcopy(revised)
    for value in (before, after):
        node, kind, _ = contract._find(value, target)
        if kind != "function":
            raise ValueError("design:unknown_target")
        for field in design.CHANGED_FIELDS:
            node.pop(field, None)
    if not _same(before, after):
        raise ValueError("design:authority_changed")
    node = contract._find(revised, target)[0]
    if node.get("signature") is not None or node.get("code") is not None or not isinstance(node.get("ast_template"), dict):
        raise ValueError("design:proposal_not_unwritten")


def _revision(current, proposed, target, constructions):
    """Derive a proposal's disposition without making calls or changing state."""
    try:
        if proposed["outcome"] != "proposed":
            residuals = proposed.get("residuals", [])
            if not isinstance(residuals, list) or any(not isinstance(r, dict) or not isinstance(r.get("code"), str) for r in residuals):
                return "design:proposal_invalid", None
            return "design:proposal_refused", None
        revised = proposed.get("contract")
        identity = design.construction_key(revised)
        if identity in constructions:
            return "design:repeated_construction", None
        _proposal_authority(current, revised, target)
        return "revised", revised
    except (ValueError, TypeError, KeyError, RecursionError) as error:
        return str(error) if str(error).startswith("design:") else "design:proposal_invalid", None


def _apply_saved_proposal(folder: Path, state: dict) -> str:
    entry = state["proposals"][-1]
    proposed = _load(_checked_file(folder, state, entry["file"]))
    current = _played_contract(folder, state)
    code, revised = _revision(current, proposed, entry["function"], state["constructions"])
    if code == "design:proposal_refused":
        state["residuals"].extend(proposed.get("residuals", []))
    if code != "revised":
        return code
    number = len(state["constructions"])
    _snapshot(folder, state, number, revised)
    state["constructions"].append(design.construction_key(revised))
    state["phase"] = "ready"
    _save(folder / "project.json", state)
    return "revised"


def _revise(folder: Path, state: dict, action: dict, model_key: str, chat) -> str:
    if state["design_calls"] >= state["basis"]["design_budget"]:
        return "design:budget"
    current = _played_contract(folder, state)
    number = state["design_calls"]
    entry = {"index": number, "function": action["function"], "attempt": len(state["attempts"])-1,
             "status": "running", "file": None, "outcome": None}
    state["proposals"].append(entry)
    state["design_calls"] += 1
    state["phase"] = "proposing"
    _save(folder / "project.json", state)
    proposed = design.propose(current, action["function"], action["evidence"], model_key, chat=chat)
    if not isinstance(proposed, dict) or proposed.get("outcome") not in ("proposed", "refused"):
        raise ValueError("design:proposal_invalid")
    path = folder / f"proposal_{number:02d}.json"
    _save(path, proposed)
    state["artifacts"][path.name] = _hash(path)
    entry.update(status="completed", file=path.name, outcome=proposed["outcome"])
    state["phase"] = "decide"
    _save(folder / "project.json", state)
    return _apply_saved_proposal(folder, state)


def _drive(folder: Path, state: dict, model_key: str, options: dict, chat, runner) -> dict:
    if state["phase"] == "finished":
        return {**state, "restored": True}
    if state["phase"] == "running_line":
        entry = state["attempts"][-1]
        entry["status"] = "interrupted"
        directory = folder / entry["directory"]
        if directory.exists():
            _retain_files(folder, state, directory)
        state["phase"] = "ready"
        _save(folder / "project.json", state)
    if state["phase"] == "proposing":
        state["proposals"][-1]["status"] = "interrupted"
        state["residuals"].append({"code": "design:interrupted_proposal"})
        state["phase"] = "decide"
        _save(folder / "project.json", state)
    elif state["phase"] == "decide" and state["proposals"] and state["proposals"][-1]["status"] == "completed" and state["proposals"][-1]["attempt"] == len(state["attempts"]) - 1:
        code = _apply_saved_proposal(folder, state)
        if code != "revised":
            return _finish(folder, state, code)
    while True:
        result = _attempt(folder, state, model_key, options, chat, runner) if state["phase"] == "ready" else state["line"]
        action = next_action(result)
        state["decisions"].append(action)
        if action["action"] != "propose":
            return _finish(folder, state, action["code"])
        try:
            code = _revise(folder, state, action, model_key, chat)
        except (OSError, ValueError, TypeError, KeyError) as error:
            code = str(error) if str(error).startswith("design:") else "design:proposal_unavailable"
            if state["phase"] == "proposing":
                state["proposals"][-1]["status"] = "interrupted"
                state["phase"] = "decide"
            state["residuals"].append({"code": code, "detail": str(error)})
        if code != "revised":
            return _finish(folder, state, code)


@contextlib.contextmanager
def _lease(folder: Path):
    with (folder / ".controller.lock").open("a") as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def _options_ok(model_key, design_budget, resume, ceiling, inquiry_budget, learning_budget, taste, repair_render,
                source_expressions):
    return (isinstance(model_key, str) and model_key in contract.MODELS
            and type(design_budget) is int and 0 <= design_budget <= 8 and type(resume) is bool
            and type(ceiling) is int and ceiling >= 1
            and type(inquiry_budget) is int and 0 <= inquiry_budget <= 8
            and type(learning_budget) is int and 0 <= learning_budget <= 8
            and type(taste) is bool and type(source_expressions) is bool
            and isinstance(repair_render, str) and repair_render in line.REPAIR_RENDERS)


def run(source, out, model_key, *, design_budget=2, resume=False, ceiling=2,
        inquiry_budget=2, taste=False, target=None, learning_memory_file=None,
        learning_budget=2, repair_render="record", source_expressions=False, chat=None, runner=None) -> dict:
    """Run or resume bounded construction revisions through the real coding line."""
    if not _options_ok(model_key, design_budget, resume, ceiling, inquiry_budget, learning_budget, taste, repair_render,
                       source_expressions):
        return {"outcome": "refused", "code": "design:options"}
    try:
        source, folder = Path(source).resolve(), Path(out).resolve()
        options = {"ceiling": ceiling, "inquiry_budget": inquiry_budget, "taste": taste,
                   "target": str(Path(target).resolve()) if target is not None else None,
                   "learning_memory_file": str(Path(learning_memory_file).resolve()) if learning_memory_file is not None else None,
                   "learning_budget": learning_budget, "repair_render": repair_render, "source_expressions": source_expressions}
        initial = Path(learning_memory_file).read_bytes() if learning_memory_file is not None else None
        if initial is not None:
            learning.validate(json.loads(initial))
        source_bytes = source.read_bytes()
        basis = _basis(source_bytes, model_key, design_budget, options, initial)
        original = json.loads(source_bytes)
        repair.candidate_key(original)
        status = contract.contract_verdict(original)
        if status != "ok":
            return {"outcome": "refused", "code": status}
        if not resume:
            folder.mkdir(parents=True, exist_ok=False)
        elif not folder.is_dir():
            return {"outcome": "refused", "code": "design:checkpoint_missing"}
        with _lease(folder):
            if resume:
                state = _restore(folder, basis)
            else:
                state = {"format": FORMAT, "root": str(folder), "basis": basis, "phase": "ready", "outcome": "running",
                         "current": "", "attempts": [], "proposals": [], "decisions": [], "residuals": [],
                         "design_calls": 0, "constructions": [design.construction_key(original)], "artifacts": {}}
                saved = folder / "original.json"
                saved.write_bytes(source_bytes)
                state["artifacts"][saved.name] = _hash(saved)
                if initial is not None:
                    saved = folder / "learning-original.json"
                    saved.write_bytes(initial)
                    state["artifacts"][saved.name] = _hash(saved)
                    state["learning_memory"] = saved.name
                _snapshot(folder, state, 0, original)
                _save(folder / "project.json", state)
            return _drive(folder, state, model_key, options, chat, runner)
    except FileExistsError:
        return {"outcome": "refused", "code": "design:out_exists"}
    except BlockingIOError:
        return {"outcome": "refused", "code": "design:busy"}
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as error:
        code = str(error) if str(error).startswith("design:") else "design:invalid_or_unavailable"
        return {"outcome": "refused", "code": code, "detail": str(error)}


def _positive(value):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        raise argparse.ArgumentTypeError("must be a positive integer") from None
    if parsed < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return parsed


class _ProjectOutput(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        if getattr(namespace, "revise_diagnostic", None) is not None:
            namespace.revision_out = values
        else:
            namespace.out = values


class _DiagnosticFile(argparse.Action):
    def __call__(self, parser, namespace, values, option_string=None):
        # The generic invocation journal writes beside args.out *before* dispatch.
        # A revision owns its evidence and must validate its destination against
        # the read-only parent before anything writes there, in either flag order.
        namespace.revise_diagnostic = values
        if namespace.out is not None:
            namespace.revision_out, namespace.out = namespace.out, None


def configure_parser(parser) -> None:
    """Configure ordinary construction and the separate checked diagnostic revision."""
    parser.add_argument("contract", metavar="SOURCE_OR_PARENT_RUN", type=Path)
    parser.add_argument("--from-brief", action="store_true",
                        help="propose, review, build and check a multi-module command from a prose file")
    parser.add_argument("--revise-diagnostic", type=Path, metavar="FILE", action=_DiagnosticFile,
                        help="check a completed prose project with an authored error_text and/or error_exit change")
    parser.add_argument("--out", type=Path, action=_ProjectOutput, required=True)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--design-budget", type=int, choices=range(9), default=2)
    parser.add_argument("--ceiling", type=_positive, default=2)
    parser.add_argument("--inquiry-budget", type=int, choices=range(9), default=2)
    parser.add_argument("--learning-budget", type=int, choices=range(9), default=2)
    parser.add_argument("--learning-memory", type=Path)
    parser.add_argument("--repair-render", choices=line.REPAIR_RENDERS, default="record")
    parser.add_argument("--source-expressions", action="store_true",
                        help="offer eligible first fills and witnessed repairs as Python expressions")
    parser.add_argument("--taste", action="store_true")
    parser.add_argument("--project-guidance", choices=("on", "off"),
                        help="show design guidance to the prose-project proposer (defaults to --taste)")
    parser.add_argument("--target", type=Path)
    parser.add_argument("--organization", type=Path,
                        help="structural organization authority (only with --from-brief)")
    parser.add_argument("--semantic-contract", type=Path, metavar="FILE",
                        help="authored semantic contract (only with --from-brief)")


def _diagnostic_command(args) -> int:
    from . import module_project

    conflicts = {"from_brief": False, "resume": False, "target": None, "project_guidance": None,
                 "organization": None, "semantic_contract": None, "learning_memory": None,
                 "taste": False, "source_expressions": False, "design_budget": 2, "ceiling": 2,
                 "inquiry_budget": 2, "learning_budget": 2, "repair_render": "record"}
    if any(getattr(args, key, default) != default for key, default in conflicts.items()):
        result = {"outcome": "refused", "code": "project:diagnostic_options"}
    else:
        result = module_project.revise_diagnostic(args.contract, args.revise_diagnostic,
                                                  getattr(args, "revision_out", args.out))
    print(json.dumps({key: result[key] for key in ("outcome", "code", "revision", "delivery") if key in result}))
    return {"done": 0, "refused": 2, "unobserved": 1}[result["outcome"]]


def command(args, model_key) -> int:
    """Print a compact result, retaining the full evidence in its own record."""
    if getattr(args, "revise_diagnostic", None) is not None:
        return _diagnostic_command(args)
    execute = run
    guidance = getattr(args, "project_guidance", None)
    organization = getattr(args, "organization", None)
    semantic = getattr(args, "semantic_contract", None)
    from_brief = getattr(args, "from_brief", False)
    project_options = {}
    if from_brief:
        from . import module_project

        execute = module_project.run
        if guidance is not None:
            project_options["project_guidance"] = guidance == "on"
        if organization is not None:
            project_options["organization_file"] = organization
        if semantic is not None:
            project_options["semantic_file"] = semantic
    elif guidance is not None:
        print(json.dumps({"outcome": "refused", "code": "project:guidance_requires_brief"}))
        return 2
    elif organization is not None:
        print(json.dumps({"outcome": "refused", "code": "project:organization_requires_brief"}))
        return 2
    elif semantic is not None:
        print(json.dumps({"outcome": "refused", "code": "project:semantic_contract_requires_brief"}))
        return 2
    result = execute(args.contract, args.out, model_key, design_budget=args.design_budget,
                 resume=args.resume, ceiling=args.ceiling, inquiry_budget=args.inquiry_budget,
                 learning_budget=args.learning_budget, learning_memory_file=args.learning_memory,
                 repair_render=args.repair_render, taste=args.taste, target=args.target,
                 source_expressions=args.source_expressions, **project_options)
    print(json.dumps({"outcome": result.get("outcome"), "code": result.get("code"),
                      "restored": result.get("restored", False),
                      "checkpoint": str(Path(args.out).resolve() / "project.json"),
                      **{key: result[key] for key in ("delivery", "placement", "commit") if key in result}}, ensure_ascii=False))
    latest = result.get("line")
    if isinstance(latest, dict) and next_action(latest)["code"] not in ("design:invalid_line", "design:invalid_escalation", "design:admission_unchecked"):
        try:
            print(line.do_this(latest))
        except (TypeError, KeyError, AttributeError):
            print("DO THIS: inspect the retained line record; advice shape was invalid")
    return 0 if result.get("outcome") == "done" else 1 if result.get("outcome") == "unresolved" else 2
