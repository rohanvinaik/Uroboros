"""Pack a Uroboros run as data. Verify by recomputing its inventory and projection."""

import argparse
import fcntl
import hashlib
import itertools
import json
import os
import re
import shutil
import stat
import sys
import tempfile
from collections import defaultdict
from pathlib import Path, PurePosixPath

LEGACY = "uroboros-run-record-v1"
TRAJECTORY = "uroboros-run-record-v2"
FORMAT = "uroboros-run-record-v3"
_HISTORICAL_RECEIVER_PROJECTION = "receiver-progress/1"
RECEIVER_PROJECTION = "receiver-progress/2"
FIELDS = {
    "run_id",
    "project_id",
    "family_id",
    "split",
    "mode",
    "entrypoint",
    "inputs",
    "execution_roots",
    "provenance",
}


def _pairs(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON field")
    return result


def _invalid(value):
    raise ValueError(f"invalid JSON number {value}")


def _decode(data, location):
    try:
        return json.loads(data, object_pairs_hook=_pairs, parse_constant=_invalid)
    except (ValueError, UnicodeError, RecursionError) as exc:
        raise ValueError(f"{location}: {exc}") from exc


def _json(path):
    return _decode(path.read_bytes(), path)


def _relative(name, *, allow_root=False):
    return type(name) is str and (
        (allow_root and name == ".")
        or (
            name not in {"", "."}
            and not PurePosixPath(name).is_absolute()
            and ".." not in PurePosixPath(name).parts
            and PurePosixPath(name).as_posix() == name
            and "\\" not in name
            and all(ord(ch) >= 32 and ord(ch) != 127 for ch in name)
        )
    )


def _tree(root, destination=None):
    """Walk without following links; copy regular file bytes, including unrecognized files."""
    if not stat.S_ISDIR(root.lstat().st_mode):
        raise ValueError(f"expected a real directory: {root}")
    files, directories = {}, set()

    def failed(error):
        raise error

    for here, children, names, fd in os.fwalk(
        root, onerror=failed, follow_symlinks=False
    ):
        folder = Path(here).relative_to(root)
        directories.add(folder.as_posix())
        if destination:
            (destination / folder).mkdir(exist_ok=True)
        if any(not _relative(name) for name in [*children, *names]):
            raise ValueError(f"unsafe raw entry name under {folder}")
        for name in children:
            if not stat.S_ISDIR(
                os.stat(name, dir_fd=fd, follow_symlinks=False).st_mode
            ):
                raise ValueError(f"unsupported raw entry: {folder / name}")
        for name in names:
            relative = (folder / name).as_posix()
            before = os.stat(name, dir_fd=fd, follow_symlinks=False)
            if not stat.S_ISREG(before.st_mode):
                raise ValueError(f"unsupported raw entry: {relative}")
            handle = os.open(
                name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd
            )
            with os.fdopen(handle, "rb") as stream:
                opened = os.fstat(handle)
                if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(
                    before, opened
                ):
                    raise ValueError(f"raw entry changed: {relative}")
                digest, size = hashlib.sha256(), 0
                target = (destination / relative).open("xb") if destination else None
                try:
                    while block := stream.read(1 << 20):
                        digest.update(block)
                        size += len(block)
                        if target:
                            target.write(block)
                finally:
                    if target:
                        target.close()
                if (
                    os.fstat(handle).st_mtime_ns != opened.st_mtime_ns
                    or size != opened.st_size
                ):
                    raise ValueError(f"raw entry changed: {relative}")
            files[relative] = {"sha256": digest.hexdigest(), "bytes": size}
    return dict(sorted(files.items())), directories


def _case(case, files, raw, *, legacy=False):
    if type(case) is not dict or set(case) not in (
        FIELDS,
        FIELDS if legacy else FIELDS | {"evaluation"},
    ):
        raise ValueError("invalid case fields")
    if any(
        type(case[k]) is not str or not case[k].strip()
        for k in FIELDS - {"inputs", "execution_roots"}
    ):
        raise ValueError("case labels must be nonempty strings")
    for key, allowed in (
        ("mode", {"live", "scripted", "replay"}),
        ("split", {"development", "evaluation", "unassigned"}),
        ("entrypoint", {"build", "line", "project", "play"}),
    ):
        if case[key] not in allowed:
            raise ValueError(f"invalid case {key}")
    if type(case["inputs"]) is not list or not case["inputs"]:
        raise ValueError("case inputs must name raw files")
    for name in [*case["inputs"], case["provenance"]]:
        if not _relative(name) or name not in files:
            raise ValueError(f"case references missing raw file: {name!r}")
    if len(set(case["inputs"])) != len(case["inputs"]):
        raise ValueError("duplicate case inputs")
    roots = case["execution_roots"]
    if type(roots) is not list or not roots:
        raise ValueError("invalid execution roots")
    for i, name in enumerate(roots):
        if not isinstance(name, str) or not _relative(name, allow_root=True):
            raise ValueError("invalid execution root name")
        root = PurePosixPath(name)
        if any(
            root.is_relative_to(other) or PurePosixPath(other).is_relative_to(root)
            for other in roots[:i]
        ):
            raise ValueError("overlapping execution roots")
        if any((raw / path).is_file() for path in (root, *root.parents)):
            raise ValueError("execution root is not a directory")
    if "evaluation" in case:
        evaluation = case["evaluation"]
        if not isinstance(evaluation, dict) or set(evaluation) != {
            "receipt",
            "checker",
            "subjects",
        }:
            raise ValueError("evaluation requires receipt, checker and subjects")
        for field in ("checker", "receipt"):
            name = evaluation[field]
            if (
                not _relative(name)
                or name not in files
                or name in (*case["inputs"], case["provenance"])
                or any(Path(name).is_relative_to(root) for root in roots)
            ):
                raise ValueError(
                    "keep independent evaluation outside public inputs and execution roots"
                )
        if evaluation["checker"] == evaluation["receipt"]:
            raise ValueError("evaluation checker and result must differ")
        if not isinstance(_json(raw / evaluation["receipt"]), dict):
            raise ValueError("evaluation receipt must be a JSON object")
        grade = _json(raw / evaluation["receipt"])
        subjects = evaluation["subjects"]
        if not isinstance(subjects, dict) or not subjects:
            raise ValueError("evaluation requires the graded source identities")
        for name, digest in subjects.items():
            if (
                not _relative(name)
                or name not in files
                or files[name]["sha256"] != digest
                or not any(Path(name).is_relative_to(root) for root in roots)
            ):
                raise ValueError("graded source differs from execution artifact")
        if "source_sha256" in grade and grade["source_sha256"] not in subjects.values():
            raise ValueError("grader named a different source")
    if not isinstance(_json(raw / case["provenance"]), dict):
        raise ValueError("provenance must be a JSON object")  # noqa: TRY004 - invalid persisted schema


def _list(rows, location):
    if type(rows) is not list or any(type(row) is not dict for row in rows):
        raise ValueError(f"expected array of receipt objects: {location}")
    return rows


def _ordinal(value, location):
    if type(value) is not int or value < 0:
        raise ValueError(f"invalid ordinal in {location}")
    return value


def _ref(path, **parts):
    return {"artifact": path.as_posix(), **parts}


def _observation_id(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def _iterations(raw, files, directories, case, *, legacy=False, semantic=None):
    """Index native producer locations beneath the declared execution roots only."""
    roots = [Path(name) for name in case["execution_roots"]]
    if semantic is not None:
        if __package__:
            from . import premise_review_record
        else:
            import premise_review_record
        premise_review_record.require_native_build(raw, files, roots, case, _json)

    def producer(folder):
        for root in roots:
            if folder.is_relative_to(root):
                return all(
                    re.fullmatch(
                        r"(?:line|project|unit|(?:attempt|round|design|inquiry)_\d+)",
                        part,
                    )
                    for part in folder.relative_to(root).parts
                )
        return False

    excluded = {*case["inputs"], case["provenance"]}
    events = {}
    groups = defaultdict(list)

    def event(folder, kind, ordinal):
        scope = folder.as_posix()
        key = (scope, kind, ordinal)
        if key not in events:
            record = {
                "id": f"{scope}:{kind}:{ordinal}",
                "scope": scope,
                "kind": kind,
                "ordinal": ordinal,
                "evidence": {},
                "successor": None,
            }
            events[key] = record
            groups[(scope, kind)].append(record)
        return events[key]["evidence"]

    def present(evidence, role, path, *, object_receipt=False):
        if path.as_posix() in files and path.as_posix() not in excluded:
            if object_receipt and not isinstance(_json(raw / path), dict):
                raise ValueError(f"expected object receipt: {path}")
            evidence.setdefault(role, []).append(_ref(path))

    def fields(evidence, row, path, pointer, roles, **line):
        evidence.setdefault("receipt", []).append(
            _ref(path, **({"pointer": pointer} if pointer else {}), **line)
        )
        for role, key in roles.items():
            if key in row and row[key] is not None:
                evidence.setdefault(role, []).append(
                    _ref(path, pointer=pointer + "/" + key, **line)
                )

    def local_call(evidence, row, path, pointer):
        fields(
            evidence,
            row,
            path,
            pointer,
            {
                "request": "request",
                "value": "value",
                "decision": "outcome",
                "records": "records",
            },
        )
        dispatch = row.get("records")
        if isinstance(dispatch, dict) and "records" in dispatch:
            for j, attempt in enumerate(_list(dispatch["records"], path)):
                if type(attempt.get("content")) is str:
                    evidence.setdefault("reply", []).append(
                        _ref(path, pointer=f"{pointer}/records/records/{j}/content")
                    )

    def design_calls(rows, folder, path, base=""):
        for i, row in enumerate(_list(rows, path)):
            if not isinstance(row.get("operation"), str):
                raise ValueError(f"missing design call operation: {path} row {i}")  # noqa: TRY004 - invalid persisted schema
            evidence = event(folder, "design_call", i)
            local_call(evidence, row, path, f"{base}/{i}")

    receiver_scopes = set()
    semantic_receiver_scopes = set()
    progress_receiver_scopes = set()
    semantic_measurements = defaultdict(list)
    decisions = {}
    retained = {}
    for name in files:
        path = Path(name)
        folder = path.parent
        if (
            semantic is not None
            and name not in excluded
            and path.name == "observations.json"
            and re.fullmatch(r"coverage|compiled_opening|ranked_repair_[0-9]+|program_trial_[0-9]+|semantic_observations_[0-9]+", folder.name)
            and producer(folder.parent)
        ):
            semantic_measurements[folder.parent].append(folder)
        if not producer(folder) or name in excluded:
            continue
        if semantic is not None and folder in roots and (
            path.name in {"receiver_semantic.json", "semantic_baseline.json", "semantic_coverage.json"}
            or re.fullmatch(r"semantic_question_[0-9]+\.json", path.name)
        ):
            semantic_receiver_scopes.add(folder)
        if path.name == "build.json":
            data = _json(raw / path)
            if not isinstance(data, dict):
                raise ValueError(f"invalid build receipt: {path}")
            premise_links = {}
            if semantic is not None:
                premise_links = premise_review_record.verify(raw, folder, data, files, case, _json, _decode)
            if "attempts" in data:
                if semantic is not None and "receiver_progress_policy" in data:
                    progress_receiver_scopes.add(folder)
                receiver_scopes.add(folder)
                seen = set()
                for i, row in enumerate(_list(data["attempts"], path)):
                    n = _ordinal(row.get("number"), path)
                    if n in seen:
                        raise ValueError(f"duplicate attempt in {path}")
                    seen.add(n)
                    decisions[folder, n] = row
                    event(folder, "receiver_attempt", n).setdefault(
                        "build_decision", []
                    ).append(_ref(path, pointer=f"/attempts/{i}"))
            if "calls" in data:
                other = folder / "calls.json"
                if other.as_posix() in files and other.as_posix() not in excluded:
                    separate = _list(_json(raw / other), other)
                    combined = _list(data["calls"], path)
                    if any(a != b for a, b in zip(separate, combined, strict=False)):
                        raise ValueError(f"conflicting call receipts: {path}, {other}")
                design_calls(data["calls"], folder, path, "/calls")
                if semantic is not None:
                    sealed = {}
                    for i, row in enumerate(_list(data.get("framing", []), path)):
                        who = row.get("reviewer")
                        if isinstance(who, dict) and isinstance(who.get("call"), str):
                            sealed["build_frame_review", who["call"]] = (
                                "framing_decision", f"/framing/{i}"
                            )
                    revision = data.get("reading_revision", {})
                    author = revision.get("author", {}) if isinstance(revision, dict) else {}
                    if isinstance(author, dict) and isinstance(author.get("call"), str):
                        sealed["build_reading_revision", author["call"]] = (
                            "reading_decision", "/reading_revision"
                        )
                    for i, row in enumerate(data["calls"]):
                        identity = row.get("identity", {})
                        if not isinstance(identity, dict):
                            continue
                        key = (row["operation"], identity.get("call"))
                        if isinstance(key[1], str) and key in sealed:
                            role, pointer = sealed[key]
                            event(folder, "design_call", i).setdefault(role, []).append(
                                _ref(path, pointer=pointer)
                            )
                    for i, links in premise_links.items():
                        review = event(folder, "design_call", i)
                        for key, role, leaf in (
                            ("review", "premise_review", "confirmation-reviews.json"),
                            ("confirmation", "premise_confirmation", "confirmations.json"),
                        ):
                            if key in links:
                                review[role] = [_ref(folder / leaf, pointer=f"/{links[key]}")]
                        if "recheck" in links:
                            review["premise_recheck_request"] = [_ref(path, pointer=f"/calls/{links['recheck']}/request")]
        elif path.name == "receiver_contract.json":
            receiver_scopes.add(folder)
        elif path.name == "calls.json":
            design_calls(_json(raw / path), folder, path)
        elif path.name == "calls.jsonl":
            with (raw / path).open("rb") as source:
                for line, data in enumerate(source, 1):
                    row = _decode(data, f"{path} line {line}")
                    if not isinstance(row, dict) or not isinstance(
                        row.get("qualname"), str
                    ):
                        raise ValueError(f"invalid writer call in {path} line {line}")  # noqa: TRY004 - invalid persisted schema
                    fields(
                        event(folder, "writer_call", line - 1),
                        row,
                        path,
                        "",
                        {
                            "request": "request",
                            "reply": "reply",
                            "decision": "fill",
                            "transport": "transport",
                            "budget": "write_budget",
                            "telemetry": "telemetry",
                        },
                        line=line,
                    )
        elif path.name == "inquiry.json":
            data = _json(raw / path)
            seen = set()
            for i, row in enumerate(
                _list(data.get("episodes") if isinstance(data, dict) else None, path)
            ):
                n = _ordinal(row.get("index"), path)
                if n in seen:
                    raise ValueError(f"duplicate episode in {path}")
                seen.add(n)
                ev = event(folder, "inquiry_episode", n)
                fields(
                    ev,
                    row,
                    path,
                    f"/episodes/{i}",
                    {
                        "selection": "selection",
                        "observation": "observation",
                        "feedback": "feedback",
                        "status": "status",
                    },
                )
                if isinstance(row.get("selection"), dict):
                    local_call(ev, row["selection"], path, f"/episodes/{i}/selection")
        elif path.name == "line.json":
            data = _json(raw / path)
            _list(data.get("rounds") if isinstance(data, dict) else None, path)
        elif path.name == "project.json":
            data = _json(raw / path)
            if not isinstance(data, dict):
                raise ValueError(f"invalid project receipt: {path}")
            if data.get("format") == "uroboros.module-project/1":
                sealed = _list(data.get("sealed"), path)
                names = [
                    (item.get("directory"), f"/sealed/{i}")
                    for i, item in enumerate(sealed)
                ]
                if data.get("running") is not None:
                    names.append((data["running"], "/running"))
                for name, ptr in names:
                    match = (
                        re.fullmatch(r"design_(\d+)", name)
                        if type(name) is str
                        else None
                    )
                    if not match:
                        raise ValueError(f"invalid design directory: {path} {ptr}")
                    event(folder, "project_design", int(match[1])).setdefault(
                        "checkpoint", []
                    ).append(_ref(path, pointer=ptr))
            elif "proposals" in data:
                for i, proposal in enumerate(_list(data["proposals"], path)):
                    n = _ordinal(proposal.get("index"), path)
                    event(folder, "project_design", n).setdefault(
                        "checkpoint", []
                    ).append(_ref(path, pointer=f"/proposals/{i}"))
        elif match := re.fullmatch(r"proposal_(\d+)\.json", path.name):
            data = _json(raw / path)
            if not isinstance(data, dict) or data.get("outcome") not in {
                "proposed",
                "refused",
            }:
                raise ValueError(f"invalid proposal receipt: {path}")
            n = int(match[1])
            ev = event(folder, "project_design", n)
            present(ev, "proposal", path)
            if data.get("call") is not None:
                if not isinstance(data["call"], dict):
                    raise ValueError(f"invalid proposal call: {path}")
                local_call(event(path, "design_call", 0), data["call"], path, "/call")

    named_folders = set()

    def directory_order(name):
        folder = Path(name)
        match = re.fullmatch(r"(attempt|round|design)_(\d+)", folder.name)
        return (
            folder.parent.as_posix(),
            match[1] if match else "",
            int(match[2]) if match else -1,
            name,
        )

    def measurement_source(folder, source_hash, *, strict=False):
        if not isinstance(source_hash, str):
            return None
        sources = [
            p.relative_to(raw)
            for p in sorted((raw / folder).glob("*.py"))
            if files.get(p.relative_to(raw).as_posix(), {}).get("sha256") == source_hash
        ]
        if len(sources) != 1:
            return None
        if strict and sources[0].as_posix() in excluded:
            return None
        return sources[0]

    def matches_observation(folder, observation_id):
        observation = folder / "observations.json"
        return (
            isinstance(observation_id, str)
            and observation.as_posix() in files
            and observation.as_posix() not in excluded
            and observation_id == _observation_id(_json(raw / observation))
        )

    def semantic_parent(scope, nominal, source_hash, observation_id):
        if matches_observation(nominal, observation_id) and measurement_source(
            nominal, source_hash, strict=True
        ) is not None:
            return nominal
        matches = [
            path
            for path in semantic_measurements.get(scope, ())
            if (scope in progress_receiver_scopes or path.name.startswith("semantic_observations_"))
            and matches_observation(path, observation_id)
            and measurement_source(path, source_hash, strict=True) is not None
        ]
        return matches[0] if len(matches) == 1 else nominal

    def bound_measurement(evidence, role, folder, source_hash, *, observation_id=None, strict=False):
        source = measurement_source(folder, source_hash, strict=strict)
        if source is None:
            return None
        present(evidence, role + "_source", source)
        if strict and not matches_observation(folder, observation_id):
            # Expanded histories can observe the same source differently. A
            # source match alone establishes neither measurement nor guidance.
            return None
        present(evidence, role + "_observation", folder / "observations.json", object_receipt=True)
        for key, name in (
            ("sigma", "specification_complexity.json"),
            ("guidance", "repair_guidance.json"),
        ):
            path = folder / name
            if path.as_posix() in files and path.as_posix() not in excluded:
                record = _json(raw / path)
                if (
                    not isinstance(record, dict)
                    or record.get("source_sha256") != source_hash
                ):
                    raise ValueError(f"source digest differs: {path}")
                present(evidence, role + "_" + key, path)
        return folder

    for name in sorted(directories, key=directory_order):
        folder = Path(name)
        if not producer(folder) or folder in roots:
            continue
        match = re.fullmatch(r"(attempt|round|design)_(\d+)", folder.name)
        if not match:
            continue
        tag, n = match[1], int(match[2])
        key = (folder.parent, tag, n)
        if key in named_folders:
            raise ValueError(f"ambiguous iteration directory: {folder}")
        named_folders.add(key)
        if tag == "attempt" and (
            folder.parent in receiver_scopes
            or (folder / "request.json").as_posix() in files
        ):
            ev = event(folder.parent, "receiver_attempt", n)
            present(
                ev,
                "contract",
                folder.parent / "receiver_contract.json",
                object_receipt=True,
            )
            present(
                ev,
                "precode_sigma",
                folder.parent / "specification_complexity.json",
                object_receipt=True,
            )
            present(ev, "request", folder / "request.json", object_receipt=True)
            present(ev, "reply", folder / "reply.txt")
            decision = folder / "decision.json"
            entry = decisions.get((folder.parent, n), {})
            if decision.as_posix() in files and decision.as_posix() not in excluded:
                data = _json(raw / decision)
                if (
                    not isinstance(data, dict)
                    or _ordinal(data.get("number"), decision) != n
                ):
                    raise ValueError(f"attempt identity differs: {decision}")
                if folder.parent in progress_receiver_scopes and entry.get("receiver_progress") != data.get("receiver_progress"):
                    raise ValueError(f"conflicting progress receipts: {decision}")
                for k in (
                    ("baseline", "candidate", "selected")
                    if legacy
                    else (
                        "baseline",
                        "candidate",
                        "selected",
                        "experiment",
                        "transition",
                    )
                ):
                    if k in entry and k in data and entry[k] != data[k]:
                        raise ValueError(f"conflicting source or selection: {decision}")
                entry = {**entry, **data}
            present(ev, "decision", decision)
            budget = folder / "budget.json"
            if budget.as_posix() in files and budget.as_posix() not in excluded:
                data = _json(raw / budget)
                if not isinstance(data, dict):
                    raise ValueError(f"invalid budget receipt: {budget}")
                present(ev, "budget", budget)
                if "routing" in data:
                    ev["decomposition"] = [_ref(budget, pointer="/routing")]
            baseline = entry.get("baseline")
            parent = retained.get(folder.parent)
            if parent is None or parent[0] != baseline:
                prior = folder.parent / "baseline"
            else:
                prior = parent[1]
            proof = entry.get("transition")
            strict_baseline = semantic is not None and (
                folder.parent in semantic_receiver_scopes or "semantic_request" in entry
                or folder.parent in progress_receiver_scopes and "transition" in entry
            )
            observation_id = (
                proof.get("baseline_observation")
                if isinstance(proof, dict) and proof.get("baseline") == baseline
                else None
            )
            if strict_baseline:
                prior = semantic_parent(folder.parent, prior, baseline, observation_id)
            if folder.parent in progress_receiver_scopes and "behavioral_incumbent" in entry and n > 1:
                trial = decisions.get((folder.parent, n - 1), {}).get("prerequisite_trial", {})
                previous_candidate = folder.parent / f"attempt_{n - 1:02d}" / "candidate"
                if trial.get("after") == baseline and matches_observation(previous_candidate, observation_id):
                    prior = previous_candidate
            bound_measurement(
                ev, "baseline", prior, baseline,
                observation_id=observation_id, strict=strict_baseline,
            )
            move = entry.get("construction_move")
            fixed_signature_refusal = (
                entry.get("code") == "interface:signature_change"
                and isinstance(move, dict) and move.get("type") == "fixed_signature_cells"
                and move.get("behavior_authority") is False
            )
            if (semantic is not None and (isinstance(entry.get("construction_refusal"), dict) or fixed_signature_refusal)
                    and "behavioral_observation" in entry and entry["behavioral_observation"] is None):
                # A form refusal never produced a candidate. Stale files in a
                # candidate directory stay raw, not evidence of this attempt.
                if any(k in entry for k in ("candidate", "transition", "experiment", "selected")):
                    raise ValueError(f"construction refusal claims a candidate: {decision}")
                continue
            candidate = entry.get("candidate")
            measured = bound_measurement(
                ev, "candidate", folder / "candidate", candidate
            )
            if entry.get("selected") is True:
                if measured is None:
                    retained.pop(folder.parent, None)
                else:
                    retained[folder.parent] = candidate, measured
                    ev["selected_source"] = ev["candidate_source"].copy()
            elif entry.get("selected") is False and "baseline_source" in ev:
                ev["selected_source"] = ev["baseline_source"].copy()
            if not legacy and "experiment" in entry:
                experiment = entry["experiment"]
                if not isinstance(experiment, dict) or (
                    experiment.get("baseline"),
                    experiment.get("candidate"),
                ) != (baseline, candidate):
                    raise ValueError(f"experiment parent identities differ: {decision}")
                proof = entry.get("transition", {})
                winners = []
                for i, probe in enumerate(_list(experiment.get("probes"), decision), 1):
                    if probe.get("reused") or "transition" not in probe:
                        continue
                    tr = probe["transition"]
                    identity = probe.get("candidate")
                    if (
                        not isinstance(tr, dict)
                        or not identity
                        or (
                            tr.get("baseline"),
                            tr.get("candidate"),
                            tr.get("basis"),
                            tr.get("candidate_basis"),
                            tr.get("baseline_observation"),
                        )
                        != (
                            baseline,
                            identity,
                            proof.get("basis"),
                            proof.get("basis"),
                            proof.get("baseline_observation"),
                        )
                    ):
                        raise ValueError(f"probe basis differs: {decision} probe {i}")
                    pf = folder / f"probe_{i:02d}"
                    role = pf.name
                    bound = bound_measurement(ev, role, pf, identity)
                    obs = pf / "observations.json"
                    if bound is None or obs.as_posix() not in files:
                        raise ValueError(f"unbound probe measurement: {pf}")
                    digest = _observation_id(_json(raw / obs))
                    if tr.get("candidate_observation") != digest:
                        raise ValueError(f"observation digest differs: {obs}")
                    if probe.get("code") == "interface:probe_selected":
                        winners.append((identity, pf))
                if (
                    winners
                    or "selected" in experiment
                    or experiment.get("code") == "interface:probe_selected"
                ):
                    if (
                        len(winners) != 1
                        or experiment.get("selected") != winners[0][0]
                        or entry.get("selected") is not False
                        or experiment.get("code") != "interface:probe_selected"
                    ):
                        raise ValueError(f"conflicting probe selection: {decision}")
                    identity, pf = winners[0]
                    ev["selected_source"] = ev[pf.name + "_source"].copy()
                    retained[folder.parent] = identity, pf
            present(
                ev,
                "observation",
                folder / "candidate/observations.json",
                object_receipt=True,
            )
            for path in sorted((raw / folder / "candidate").glob("*.py")):
                present(ev, "candidate_file", path.relative_to(raw))
        elif tag == "round":
            ev = event(folder.parent, "line_round", n)
            for role, leaf in (
                ("decision", "play.json"),
                ("contract", "contract.json"),
                ("calls", "calls.jsonl"),
                ("handbacks", "handbacks.jsonl"),
                ("calibration", "calibration.jsonl"),
                ("learning", "learning.json"),
                ("learning_memory", "learning-memory.json"),
                ("possession", "possession.jsonl"),
            ):
                present(ev, role, folder / leaf, object_receipt=leaf.endswith(".json"))
            for role, leaf in (
                ("line_reference_sigma", "sigma.json"),
                ("line_repair_memory", "repair-memory.json"),
                ("line_learning_memory", "learning-memory.json"),
                ("line_learning_events", "learning-events.json"),
            ):
                present(ev, role, folder.parent / leaf)
        elif tag == "design":
            ev = event(folder.parent, "project_design", n)
            for role, leaf in (
                ("report", "report.json"),
                ("calls", "calls.json"),
                ("contract", "contract.json"),
                ("comparison", "design-learning.json"),
                ("integration", "integration.json"),
            ):
                present(ev, role, folder / leaf, object_receipt=leaf != "calls.json")
        if not legacy and tag == "round":
            present(
                ev, "admission_receipt", folder / "admission.json", object_receipt=True
            )
            present(ev, "taste_receipt", folder / "taste.json", object_receipt=True)
            present(ev, "entry", folder / "entry.json", object_receipt=True)
        if not legacy and tag == "design":
            present(ev, "assembly", folder / "assembly.json", object_receipt=True)
            dispute = folder / "source-dispute.json"
            if dispute.as_posix() in files and dispute.as_posix() not in excluded:
                value = _json(raw / dispute)
                report = _json(raw / folder / "report.json")
                if not isinstance(value, dict) or report.get("source_dispute") != value:
                    raise ValueError(f"unbound project source adjudication: {dispute}")
                present(ev, "source_dispute", dispute, object_receipt=True)
                if isinstance(value.get("call"), dict):
                    offset = len(_json(raw / folder / "calls.json"))
                    local_call(event(folder, "design_call", offset), value["call"], dispute, "/call")
                if report.get("design_memory") == "design-learning-memory.json":
                    present(ev, "committed_design_memory", folder / "design-learning-memory.json", object_receipt=True)
            present(
                ev, "placement_receipt", folder / "placement.json", object_receipt=True
            )
    if semantic is not None:
        if __package__:
            from .semantic_arc import project as project_semantic
        else:
            from semantic_arc import project as project_semantic
        semantic["episodes"] = project_semantic(
            raw, files, roots, excluded, producer, events, event, _json, provenance=Path(case["provenance"]),
            checked_receiver_replay="receiver_projection" in semantic,
            receiver_source_cuts=semantic.get("receiver_projection") == RECEIVER_PROJECTION,
        )
    for members in groups.values():
        ordered = sorted(members, key=lambda row: row["ordinal"])
        for current, following in itertools.pairwise(ordered):
            current["successor"] = following["id"]
    return [events[key] for key in sorted(events)]


def _record(raw, case, version=FORMAT, *, receiver_projection=RECEIVER_PROJECTION):
    files, directories = _tree(raw)
    _case(case, files, raw, legacy=version == LEGACY)
    semantic = {} if version == FORMAT else None
    if semantic is not None and receiver_projection is not None:
        semantic["receiver_projection"] = receiver_projection
    events = _iterations(
        raw, files, directories, case, legacy=version == LEGACY, semantic=semantic
    )
    result = {
        "format": version,
        "case": case,
        "artifacts": files,
        "iterations": events,
    }
    if version in (TRAJECTORY, FORMAT):
        if __package__:
            from .session_arc import project
        else:
            from session_arc import project
        trajectory_events = [e for e in events if e["kind"] != "semantic_question"]
        result["trajectory"] = project(raw, case, files, trajectory_events)
    if semantic is not None:
        result["semantic"] = semantic
    return result


def verify(bundle: Path):
    if not stat.S_ISDIR(bundle.lstat().st_mode):
        raise ValueError("bundle must be a real directory")
    if {p.name for p in bundle.iterdir()} != {"record.json", "case.json", "raw"}:
        raise ValueError("invalid bundle layout")
    for name in ("record.json", "case.json"):
        if not stat.S_ISREG((bundle / name).lstat().st_mode):
            raise ValueError(f"unsupported bundle entry: {name}")
    stored = _json(bundle / "record.json")
    if not isinstance(stored, dict) or stored.get("format") not in (FORMAT, TRAJECTORY, LEGACY):
        raise ValueError("unknown run record format")
    raw, case = bundle / "raw", _json(bundle / "case.json")
    version = stored["format"]
    semantics = stored.get("semantic")
    recorded_projection = semantics.get("receiver_projection") if isinstance(semantics, dict) else None
    if (isinstance(semantics, dict) and "receiver_projection" in semantics
            and recorded_projection not in (RECEIVER_PROJECTION, _HISTORICAL_RECEIVER_PROJECTION)):
        raise ValueError("unknown receiver projection policy")
    record = _record(raw, case, version)
    if version == FORMAT and recorded_projection != RECEIVER_PROJECTION:
        # Older indexes keep their own projection after current raw replay.
        record = _record(raw, case, version, receiver_projection=recorded_projection)
    if json.dumps(stored, sort_keys=True) != json.dumps(record, sort_keys=True):
        raise ValueError(
            "record differs from the verified case, inventory or iteration projection"
        )
    return record


def pack(raw: Path, case_path: Path, dest: Path):
    if not stat.S_ISDIR(raw.lstat().st_mode) or not stat.S_ISREG(
        case_path.lstat().st_mode
    ):
        raise ValueError("expected a real raw directory and case file")
    if dest.resolve().is_relative_to(raw.resolve()):
        raise ValueError("bundle destination is inside raw input")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent, prefix=".pack-") as scratch:
        bundle = Path(scratch) / "bundle"
        bundle.mkdir()
        _tree(raw, bundle / "raw")
        shutil.copyfile(case_path, bundle / "case.json")
        record = _record(bundle / "raw", _json(bundle / "case.json"))
        (bundle / "record.json").write_text(
            json.dumps(record, indent=2, sort_keys=True, allow_nan=False) + "\n"
        )
        directory = os.open(dest.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            fcntl.flock(directory, fcntl.LOCK_EX)
            if os.path.lexists(dest):
                raise ValueError("bundle destination already exists")
            bundle.rename(dest)
        finally:
            os.close(directory)
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="command")
    create = modes.add_parser("pack")
    create.add_argument("raw", type=Path)
    create.add_argument("--case", required=True, type=Path)
    create.add_argument("--out", required=True, type=Path)
    check = modes.add_parser("verify")
    check.add_argument("bundle", type=Path)
    before = modes.add_parser(
        "question", help="return only what was available at a recorded decision"
    )
    before.add_argument("bundle", type=Path)
    before.add_argument("--event", required=True)
    after = modes.add_parser(
        "outcome", help="return what a recorded decision produced; the answer side of question"
    )
    after.add_argument("bundle", type=Path)
    after.add_argument("--event", required=True)
    args = parser.parse_args()
    try:
        record = (
            pack(args.raw, args.case, args.out)
            if args.command == "pack"
            else verify(args.bundle)
        )
        if args.command in ("question", "outcome"):
            if __package__:
                from . import session_arc
            else:
                import session_arc
            print(
                json.dumps(
                    getattr(session_arc, args.command)(args.bundle, record, args.event),
                    ensure_ascii=False,
                    allow_nan=False,
                )
            )
            return 0
    except (OSError, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 1
    print(
        json.dumps(
            {
                "format": record["format"],
                "run_id": record["case"]["run_id"],
                "artifacts": len(record["artifacts"]),
                "iterations": len(record["iterations"]),
            }
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
