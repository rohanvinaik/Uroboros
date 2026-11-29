"""Index native semantic evidence, not an inferred chronology or a new observer."""

import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath

_QUESTION = re.compile(r"semantic_question_([0-9]+)\.json")
_RUNTIME = re.compile(r"semantic_observations_[0-9]+")
_ROUND = re.compile(r"round_([0-9]+)")
_DESIGN = re.compile(r"design_([0-9]+)")
_PREPARATION = {
    "grounding": "seated",
    "plan": "plans",
    "variant_family": "family",
    "planned_actions": "question_decisions",
}


def _native_path(value):
    """Interpret a recorded POSIX spelling as text, never as a path to open."""
    if type(value) is not str or not value or "\\" in value or any(
        ord(ch) < 32 or ord(ch) == 127 for ch in value
    ):
        return None
    path = PurePosixPath(value)
    if path.as_posix() != value or ".." in path.parts or not path.name:
        return None
    return path


def _leaf(value):
    path = _native_path(value)
    return path is not None and path.parts == (value,)


def _fields(evidence, path, row, roles, base=""):
    for role, key in roles.items():
        if row.get(key) is not None:
            evidence[role] = [_ref(path, base + "/" + key)]


def _ref(path, pointer=""):
    return {"artifact": path.as_posix(), **({"pointer": pointer} if pointer else {})}


class _Index:
    def __init__(self, raw, files, excluded, load):
        self.raw = raw
        self.load = load
        self.files = {
            Path(name): item for name, item in files.items() if name not in excluded
        }
        self.children = defaultdict(list)
        self.receiver_runtimes = defaultdict(list)
        for path in sorted(self.files):
            self.children[path.parent].append(path)
            if path.name == "observations.json" and _RUNTIME.fullmatch(path.parent.name):
                self.receiver_runtimes[path.parent.parent].append(path.parent)
        self.episodes = []

    def object(self, path):
        if path not in self.files:
            return None
        match self.load(self.raw / path):
            case dict() as row:
                return row
            case _:
                raise ValueError(f"expected object receipt: {path}")

    def episode(self, kind, scope, evidence, event=None):
        if evidence:
            row = {"kind": kind, "scope": scope.as_posix(), "evidence": evidence}
            if event is not None:
                row["event"] = event["id"]
            self.episodes.append(row)

    def matches(self, path, digest):
        return type(digest) is str and self.files.get(path, {}).get("sha256") == digest

    def receiver_runtime(self, evidence, folder, digest=None, source_name=None):
        path = folder / "observations.json"
        if self.object(path) is None:
            return False
        evidence["observation"] = [_ref(path)]
        paths = (
            [folder / source_name] if source_name is not None else self.children[folder]
        )
        sources = [p for p in paths if p.suffix == ".py" and self.matches(p, digest)]
        if len(sources) == 1:
            evidence["entering_source"] = [_ref(sources[0])]
        return True

    def receiver(self, scope, events, add_event):
        grounding = []
        for leaf in (
            "receiver_semantic_authoring.json",
            "receiver_semantic.json",
            "semantic_synthesis.json",
        ):
            path = scope / leaf
            if self.object(path) is not None:
                grounding.append(_ref(path))
        questions = self.receiver_questions(scope)
        runtimes = self.receiver_runtimes[scope]
        if not (questions or grounding or runtimes or any(
            scope / leaf in self.files
            for leaf in ("semantic_baseline.json", "semantic_coverage.json")
        )):
            return
        metadata = {"grounding": grounding} if grounding else {}
        contract = scope / "receiver_contract.json"
        if self.object(contract) is not None:
            metadata["contract"] = [_ref(contract)]
        self.episode("receiver", scope, metadata)

        build = self.object(scope / "build.json") or {}
        artifacts = build.get("artifacts")
        build_path = (
            _native_path(artifacts.get("build")) if isinstance(artifacts, dict) else None
        )
        original = build.get("original")
        frame = original.get("interface") if isinstance(original, dict) else None
        starter = frame.get("starter") if isinstance(frame, dict) else None
        starter_hash = (
            hashlib.sha256(starter.encode()).hexdigest() if isinstance(starter, str) else None
        )
        source_name = original.get("path") if isinstance(original, dict) else None
        if not _leaf(source_name):
            source_name = None
        for leaf, folder, digest in (
            ("semantic_baseline.json", scope / "baseline", starter_hash),
            ("semantic_coverage.json", scope / "coverage", None),
        ):
            path = scope / leaf
            if self.object(path) is None:
                continue
            evidence = {"checked_action": [_ref(path)]}
            if leaf == "semantic_coverage.json":
                coverage = scope / "receiver_inquiry.json"
                coverage_row = self.object(coverage)
                if coverage_row is not None:
                    evidence["coverage"] = [_ref(coverage)]
                    digest = coverage_row.get("source_sha256")
            self.receiver_runtime(evidence, folder, digest, source_name)
            self.episode("receiver", scope, evidence)

        seed_path = Path("baseline/observations.json")
        seed_spellings = {seed_path, scope / seed_path}
        if build_path is not None and build_path.name == "build.json":
            seed_spellings.add(build_path.parent / seed_path)
        associated = set()
        for ordinal, path, row in questions:
            plan = row.get("plan")
            if plan is not None and not isinstance(plan, dict):
                raise ValueError(f"expected object plan: {path}")
            if not plan:
                # Old seed receipts are evidence of seating, not replayable acts.
                self.episode("receiver", scope, {"grounding": [_ref(path)]})
                continue
            evidence = {"receipt": [_ref(path)]}
            _fields(
                evidence, path, row,
                {"plan": "plan", "question_action": "question", "checked_action": "checked",
                 "coverage": "coverage", "refusal": "refusal"},
            )
            digest = row.get("source_sha256")
            coverage = row.get("coverage")
            folder = None
            if "observations" in row:
                if ordinal == 1 and _native_path(row["observations"]) in seed_spellings:
                    folder = scope / seed_path.parent
            elif (
                isinstance(coverage, dict) and isinstance(digest, str)
                and coverage.get("source_sha256") == digest and row.get("refusal") is None
            ):
                folder = scope / f"semantic_observations_{ordinal:02d}"
            if folder is not None and self.receiver_runtime(evidence, folder, digest, source_name):
                associated.add(folder)
            add_event(scope, "semantic_question", ordinal).update(evidence)
            event = events[scope.as_posix(), "semantic_question", ordinal]
            self.episode("receiver", scope, evidence, event)

        for folder in runtimes:
            if folder not in associated:
                evidence = {}
                self.receiver_runtime(evidence, folder)
                self.episode("receiver", scope, evidence)

    def receiver_questions(self, scope):
        rows = {}
        for path in self.children[scope]:
            if match := _QUESTION.fullmatch(path.name):
                ordinal = int(match[1])
                if ordinal in rows:
                    raise ValueError(f"ambiguous semantic question ordinal: {path}")
                rows[ordinal] = (path, self.object(path))
        return [(n, *rows[n]) for n in sorted(rows)]

    def receiver_attempt(self, scope, event):
        ev = event["evidence"]
        for ref in ev.get("decision") or ev.get("build_decision", []):
            path = Path(ref["artifact"])
            row = self.object(path)
            base = ref.get("pointer", "")
            if base:
                row = row["attempts"][int(base.rsplit("/", 1)[1])]
            evidence = {}
            _fields(evidence, path, row, {"subsequent_action": "semantic_request"}, base)
            # The attempt says what it used, but does not name the question
            # whose answer supplied it. Keep the request action on this attempt.
            self.episode("receiver", scope, evidence, event)
            if row.get("semantic_decision") is not None:
                evidence = {"checked_action": [_ref(path, base + "/semantic_decision")]}
                for role, native in (
                    ("candidate_source", "candidate_source"),
                    ("observation", "candidate_observation"),
                ):
                    if native in ev:
                        evidence[role] = ev[native]
                self.episode("receiver", scope, evidence, event)
            if row.get("semantic_selected_subpatch") is not None:
                evidence = {
                    "checked_action": [_ref(path, base + "/semantic_selected_subpatch")]
                }
                selected = ev.get("selected_source", [])
                if len(selected) == 1:
                    folder = Path(selected[0]["artifact"]).parent
                    if re.fullmatch(r"probe_[0-9]+", folder.name):
                        evidence["candidate_source"] = selected
                        if native := ev.get(folder.name + "_observation"):
                            evidence["observation"] = native
                self.episode("receiver", scope, evidence, event)

    def module_plan(self, scope):
        path = scope / "semantic.json"
        row = self.object(path)
        if row is None or not isinstance(row.get("frame"), dict):
            return
        evidence = {"receipt": [_ref(path)]}
        _fields(
            evidence, path, row,
            {"contract": "frame", "lowering": "lowered", **_PREPARATION},
        )
        self.episode("module", scope, evidence)

    def module_line(self, scope, events, round_checks):
        native = {}
        for ordinal, receipt in sorted(round_checks):
            folder = receipt.parent
            item = self.object(receipt)
            native[folder] = item
            evidence = {"observation": [_ref(receipt)]}
            self.module_sources(evidence, folder, item)
            event = (
                events.get((scope.as_posix(), "line_round", ordinal))
                if folder != scope else None
            )
            self.episode("module", scope, evidence, event)
        self.module_terminal(scope, events, native)

    def module_terminal(self, scope, events, native):
        path = scope / "line.json"
        row = self.object(path)
        if row is None:
            return
        played = _native_path(row.get("played"))
        anchor = played.parent if played and _ROUND.fullmatch(played.name) else None
        for field, role in (("semantic_checks", "observation"), ("semantic_decisions", "checked_action")):
            if field not in row:
                continue
            if type(row[field]) is not list or any(type(item) is not dict for item in row[field]):
                raise ValueError(f"expected {field} receipt objects: {path}")
            for i, item in enumerate(row[field]):
                evidence = {role: [_ref(path, f"/{field}/{i}")]}
                event = None
                named = _native_path(item.get("round"))
                if named and (match := _ROUND.fullmatch(named.name)):
                    folder = scope / named.name
                    here = named == folder or (anchor is not None and named.parent == anchor)
                    if field == "semantic_checks" and folder in native and (
                        here or item["round"] == native[folder].get("round")
                    ):
                        # Use the round-local receipt alone, even if the terminal copy disagrees.
                        continue
                    if here:
                        candidate = events.get((scope.as_posix(), "line_round", int(match[1])))
                        if candidate is not None and folder in self.children:
                            event = candidate
                        if field == "semantic_checks":
                            self.module_sources(evidence, folder, item)
                self.episode("module", scope, evidence, event)

    def module_sources(self, evidence, folder, item):
        source = item.get("source")
        if _leaf(source) and source.endswith(".py"):
            path = folder / source
            if self.matches(path, item.get("source_sha256")):
                evidence["candidate_source"] = [_ref(path)]
        test = _native_path(item.get("test_file"))
        if test is not None and test.parts == ("tests", test.name) and test.suffix == ".py":
            path = folder / test
            if self.matches(path, item.get("test_sha256")):
                evidence["test_source"] = [_ref(path)]

    def project_design(self, scope, event):
        path = scope / "semantic.json"
        row = self.object(path)
        if row is not None:
            prepared = row.get("preparation")
            if isinstance(prepared, dict):
                base = "/preparation"
            else:
                base, prepared = "", row
            if any(key in prepared for key in _PREPARATION.values()):
                evidence = {"receipt": [_ref(path, base)]}
                _fields(evidence, path, prepared, _PREPARATION, base)
                self.episode("project", scope, evidence, event)
            if "measurements" in row:
                evidence = {"receipt": [_ref(path)], "observation": [_ref(path, "/measurements")]}
                files = row.get("files")
                delivery = scope / "delivery"
                paths = [p for p in self.children[delivery] if p.suffix == ".py"]
                if (isinstance(files, dict) and paths and {p.name for p in paths} == files.keys()
                        and all(self.matches(p, files[p.name]) for p in paths)
                        and row.get("source") == hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()):
                    evidence["candidate_source"] = [_ref(p) for p in paths]
                self.episode("project", scope, evidence, event)
        report = scope / "report.json"
        row = self.object(report)
        if row is not None:
            evidence = {}
            _fields(evidence, report, row, {"checked_action": "semantic_epoch"})
            self.episode("project", scope, evidence, event)


def project(raw, files, roots, excluded, producer, events, add_event, load):
    """Project scoped native paths using only the verified inventory and event IDs."""
    index = _Index(raw, files, excluded, load)
    for scope in sorted(roots):
        index.receiver(scope, events, add_event)
        index.module_plan(scope)
        path = scope / "revision.json"
        revision = index.object(path)
        if revision and revision.get("format") == "uroboros.project-diagnostic-revision/1":
            evidence = {"receipt": [_ref(path)]}
            _fields(evidence, path, revision, {"contract": "change", "checked_action": "code"})
            if "integration" in revision.get("checks", {}):
                evidence["observation"] = [_ref(path, "/checks/integration")]
            index.episode("project", scope, evidence)
    line_scopes = {*roots, *(root / "line" for root in roots)}
    project_scopes = {*roots, *(root / "project" for root in roots)}
    for (name, kind, _), event in sorted(events.items()):
        scope = Path(name)
        if kind == "receiver_attempt":
            index.receiver_attempt(scope, event)
        elif kind == "line_round":
            line_scopes.add(scope)
        elif kind == "project_design":
            project_scopes.add(scope)
    round_checks = defaultdict(list)
    for path in index.files:
        folder = path.parent
        if (path.name == "semantic-checks.json" and (match := _ROUND.fullmatch(folder.name))
                and producer(folder)):
            scope = folder if folder in roots else folder.parent
            round_checks[scope].append((int(match[1]), path))
    for scope in sorted(line_scopes | round_checks.keys()):
        index.module_line(scope, events, round_checks[scope])
    for scope in sorted(project_scopes):
        path = scope / "semantic-contract.json"
        if index.object(path) is not None:
            index.episode("project", scope, {"contract": [_ref(path)]})
    designs = {
        path.parent for path in index.files
        if path.name in {"semantic.json", "report.json"}
        and _DESIGN.fullmatch(path.parent.name) and producer(path.parent)
    }
    for scope in sorted(designs, key=lambda p: (p.parent, int(_DESIGN.fullmatch(p.name)[1]), p.name)):
        ordinal = int(_DESIGN.fullmatch(scope.name)[1])
        event = (
            events.get((scope.parent.as_posix(), "project_design", ordinal))
            if scope not in roots else None
        )
        index.project_design(scope, event)
    return index.episodes
