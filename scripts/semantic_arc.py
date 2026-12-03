"""Index native semantic evidence, not an inferred chronology or a new observer.

Validate typed replies against their entering evidence before replaying the
checked progress and propagation that can constrain a later request.
"""

import ast
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path, PurePosixPath

_QUESTION = re.compile(r"semantic_question_([0-9]+)\.json")
_RUNTIME = re.compile(r"semantic_observations_[0-9]+")
_ROUND = re.compile(r"round_([0-9]+)")
_DESIGN = re.compile(r"design_([0-9]+)")
_ATTEMPT = re.compile(r"attempt_[0-9]+")
_PROBE = re.compile(r"probe_[0-9]+")
_RANK = re.compile(r"ranked_repair_[0-9]+")
_PROGRAM = re.compile(r"program_trial_[0-9]+")
_PHASE = re.compile(r"phase_trial_[0-9]+")
_OPENING = "compiled_opening"
_CLI_INVOCATION = re.compile(r"[0-9]{8}T[0-9]{12}Z-[0-9a-f]{8}")
# The first installed v5 study used the same closed schema with a different
# system instruction. Its capture records predate the headed-role feedback.
_EARLY_V5_PACKAGE = "65cf2bded96ee71759946008b2633a8ec06f278490c53510696958c002c69a68"
_V5_TRAILING_REFUSAL_DIGEST = {
    "79704f7d18d86558b5f35dd3babc4dcc1ba1ef7b2e826b072f670c70e2a19264",
    "d06229d06cca279d9928bb46a7d5e62712d2396a88e48f922cb308a699b7616a",
    "82c54807d104e55653fd92ef5e57eb0327fde65be511a9920a913f13edc91795",
}
_PYTHON_V6_INITIALIZER_INSTRUCTION = "839d47f502d576dc2572d5e75184c317c33408b4adfed7affbfd1a3d917598b5"
_EARLY_FINITE_ADMISSION = "707e8c0ea1451b60b3d958ee2d247e6b055e0585062da2f6b9868ca59afad239"
_EARLY_V5_INSTRUCTION = (
    'Use {"line":"<one full Python simple statement>"} for an assignment, call, return, raise or keyword. '
    'Write one unindented line. For a compound, put its whole Python clause or complete header in the named '
    'cell and fill the separate body array. Optional branches use an else array. '
    'A complete example is [{"if":"if amount <= 0:","body":[{"line":"raise ValueError()"}]},'
    '{"line":"self.total += amount"},{"line":"return self.total"}]. '
    'A loop can be {"for":"key, value in items.items()","body":[{"line":"total += value"}]}. '
    'A helper can use {"def":"def normalize(value):","body":[{"line":"return value.strip()"}]}. '
    'Keep try, handlers, finally and match cases in their named suite fields. '
    'Put any permitted module imports in imports.'
)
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


def _native_receiver_relative(value, anchor):
    """Relativize a native receiver source without touching the recorded filesystem."""
    path = _native_path(value)
    if path is None:
        return None
    if path.is_relative_to(anchor):
        return path.relative_to(anchor)

    path, anchor = _native_canonical(path), _native_canonical(anchor)
    return path.relative_to(anchor) if path.is_relative_to(anchor) else None


def _native_canonical(path):
    # Normalize the recorded macOS temporary alias without consulting the filesystem.
    if path.parts[:3] == ("/", "var", "folders"):
        return PurePosixPath("/private", *path.parts[1:])
    return path


def _capture_output(argv):
    if not isinstance(argv, list) or len(argv) < 2 or any(type(token) is not str for token in argv):
        return None
    command = 3 if argv[1] == "--model" else 2 if argv[1].startswith("--model=") else 1
    if command >= len(argv) or argv[command] != "build":
        return None
    start = command + 1
    outputs = []
    for index, argument in enumerate(argv[start:], start):
        if argument == "--out":
            outputs.append(argv[index + 1] if index + 1 < len(argv) else None)
        if argument.startswith("--out="):
            outputs.append(argument.removeprefix("--out="))
    return outputs[0] if len(outputs) == 1 else None


def _same(left, right):
    # Wire equality preserves typed literals and argument-map order.
    return json.dumps(left, ensure_ascii=False) == json.dumps(right, ensure_ascii=False)


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def _observed_point(point, rows):
    """Identify the prior observer row, not the dependent probe's result."""
    matched = [row for row in rows if isinstance(row, dict) and row.get("id") == point.get("row")]
    if len(matched) != 1 or point.get("standing") not in {"interrupted", "contradicted", "passed", "unjudged"}:
        return False
    row = matched[0]
    step = row.get("step")
    return (
        row.get("status") == point["standing"]
        and ("outcome" not in point or _same(point["outcome"], row.get("observed")))
        and ("expected" not in point or isinstance(step, dict) and _same(point["expected"], step.get("expect")))
    )


def _leaf(value):
    path = _native_path(value)
    return path is not None and path.parts == (value,)


def _fields(evidence, path, row, roles, base=""):
    for role, key in roles.items():
        if row.get(key) is not None:
            evidence[role] = [_ref(path, base + "/" + key)]


def _ref(path, pointer=""):
    return {"artifact": path.as_posix(), **({"pointer": pointer} if pointer else {})}


def _reasoning_instruction(warrant):
    from uroboros.harness import receiver_communication, receiver_reasoning

    if warrant.get("policy") in receiver_reasoning.TYPED_POLICIES:
        return receiver_communication.reasoning_instruction(warrant)
    return "Preserve all protected outcomes. The contract determines the public behavior.\n" + json.dumps(
        warrant.get("issued_findings", warrant["findings"]), ensure_ascii=False,
    )


class _Index:
    def __init__(self, raw, files, excluded, load, *, provenance=None, checked_receiver_replay=True,
                 receiver_source_cuts=True):
        self.raw = raw
        self.load = load
        self.provenance = provenance
        self.checked_receiver_replay = checked_receiver_replay
        self.receiver_source_cuts = receiver_source_cuts
        self.inventory = files
        self.files = {
            Path(name): item for name, item in files.items() if name not in excluded
        }
        self.children = defaultdict(list)
        self.receiver_runtimes = defaultdict(list)
        self.receiver_propagation = {}
        self.receiver_warrants = defaultdict(dict)
        self.receiver_issued = defaultdict(set)
        self.receiver_writer_requests = {}
        self.receiver_refusals = {}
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

    def receiver_folder(self, scope, folder):
        parts = folder.relative_to(scope).parts
        return (
            len(parts) == 1 and (parts[0] in {"baseline", "coverage"}
                                 or parts[0] == _OPENING
                                 or _RUNTIME.fullmatch(parts[0]) or _RANK.fullmatch(parts[0])
                                 or _PROGRAM.fullmatch(parts[0]) or _PHASE.fullmatch(parts[0]))
            or len(parts) == 2 and _ATTEMPT.fullmatch(parts[0])
            and (parts[1] == "candidate" or _PROBE.fullmatch(parts[1]))
        )

    def receiver_observer(self, evidence, scope, build):
        hashes = build.get("observer_sha256")
        names = ("interface_observer.py", "receiver_changes.py")
        if isinstance(hashes, dict) and all(
            self.matches(scope / "observer" / name, hashes.get(name)) for name in names
        ):
            evidence["observer"] = [_ref(scope / "observer" / name) for name in names]

    def receiver_captured_anchor(self, expected, source_name):
        if self.provenance is None:
            return False, None
        row = self.load(self.raw / self.provenance)
        if row.get("format") == "uroboros-run-provenance-v1":
            output = _capture_output(row.get("argv"))
        elif row.get("format") == "uroboros-invocation/1" and row.get("command") == "build":
            options = row.get("options")
            output = options.get("out") if isinstance(options, dict) and options.get("path") == source_name else None
        else:
            return False, None
        cwd, output = _native_path(row.get("cwd")), _native_path(output)
        if row.get("status") == "exited" and cwd is not None and cwd.is_absolute() and output == expected:
            return True, _native_canonical(cwd / expected)
        return True, None

    def receiver_journal_anchors(self, scope, build, source_name, expected):
        """Find exited CLI invocations with the matching copied public inputs."""
        journal = scope.with_name(scope.name + ".invocations") if scope.name else Path(".invocations")
        spec = build["original"]
        frame = spec["interface"]
        if not isinstance(spec.get("prose"), str) or not isinstance(frame.get("source"), str):
            return set()
        digests = {"input": hashlib.sha256(spec["prose"].encode()).hexdigest(),
                   "interface": hashlib.sha256(frame["source"].encode()).hexdigest()}
        if frame["module"] is not None:
            digests["starter"] = hashlib.sha256(frame["starter"].encode()).hexdigest()
        anchors = set()
        for path in self.files:
            if (path.name != "invocation.json" or path.parent.parent != journal
                    or not _CLI_INVOCATION.fullmatch(path.parent.name)):
                continue
            row = self.object(path)
            if (row.get("format") != "uroboros-invocation/1" or row.get("id") != path.parent.name
                    or row.get("command") != "build" or row.get("status") != "exited"
                    or row.get("exit_code") != (0 if build.get("outcome") == "checked_histories" else 1)):
                continue
            options, cwd = row.get("options"), _native_path(row.get("cwd"))
            if (not isinstance(options, dict) or options.get("path") != source_name
                    or _native_path(options.get("out")) != expected or cwd is None or not cwd.is_absolute()):
                continue
            inputs = row.get("inputs")
            if not isinstance(inputs, list) or any(not isinstance(item, dict) for item in inputs):
                continue
            for field, digest in digests.items():
                matching = [item for item in inputs if item.get("field") == field]
                if (len(matching) != 1 or matching[0].get("status") != "captured"
                        or matching[0].get("copy") != "inputs/" + field or matching[0].get("sha256") != digest
                        or not self.matches(path.parent / "inputs" / field, digest)):
                    break
            else:
                anchors.add(_native_canonical(cwd / expected))
        return anchors

    def receiver_baseline_anchors(self, scope, build, source_name, expected):
        """Identify the native starter from its archived Python and observer receipt."""
        frame = build["original"]["interface"]
        starter = frame.get("starter")
        if not isinstance(starter, str):
            return None
        baseline = scope / "baseline"
        digest = hashlib.sha256(starter.encode()).hexdigest()
        proof = {}
        self.receiver_observer(proof, scope, build)
        runtime = self.object(baseline / "observations.json") or {}
        execution = runtime.get("receiver_execution")
        rows = runtime.get("rows")
        if (not self.matches(baseline / source_name, digest) or "observer" not in proof
                or runtime.get("code") != "interface:observed" or not isinstance(execution, dict)
                or not isinstance(rows, list)
                or execution.get("source_sha256") != digest
                or execution.get("observer_sha256") != build["observer_sha256"]):
            return None
        try:
            declarations = {
                f"{cls.name}.{method.name}": method.decorator_list[0].lineno if method.decorator_list else method.lineno
                for cls in ast.parse(starter).body if isinstance(cls, ast.ClassDef)
                for method in cls.body if isinstance(method, ast.FunctionDef)
            }
        except (SyntaxError, RecursionError, ValueError):
            return None
        roots = set()
        for row in rows:
            position = row.get("method_position") if isinstance(row, dict) else None
            if not isinstance(position, dict):
                continue
            name, line = position.get("qualname"), position.get("line")
            origin = _native_path(position.get("path"))
            if (type(name) is not str or type(line) is not int or declarations.get(name) != line or origin is None
                    or not origin.is_absolute() or origin.name != source_name):
                continue
            native = _native_canonical(origin)
            if native.parent.name != "baseline" or native.parent.parent.parts[-len(expected.parts):] != expected.parts:
                return None
            roots.add(native.parent.parent)
        return roots

    def receiver_absolute_anchor(self, scope, build, build_path, source_name):
        if build_path is None or build_path.name != "build.json":
            return None
        expected = build_path.parent
        if build_path.is_absolute():
            return expected
        brief = scope / "brief.json"
        original = build.get("original")
        if (not expected.parts or not _leaf(source_name) or not isinstance(original, dict)
                or not isinstance(original.get("interface"), dict)
                or _native_path(build["artifacts"].get("brief")) != build_path.with_name("brief.json")
                or brief.as_posix() not in self.inventory or not _same(self.load(self.raw / brief), original)):
            return None
        captured, anchor = self.receiver_captured_anchor(expected, source_name)
        observed = self.receiver_baseline_anchors(scope, build, source_name, expected)
        if observed is None or len(observed) > 1:
            return None
        if captured:
            return anchor if not observed or observed == {anchor} else None
        witnesses = observed | self.receiver_journal_anchors(scope, build, source_name, expected)
        return next(iter(witnesses)) if len(witnesses) == 1 else None

    def receiver_selected_relative(self, value, scope, build, build_path, source_name):
        path = _native_path(value)
        if path is not None and path.is_absolute():
            anchor = self.receiver_absolute_anchor(scope, build, build_path, source_name)
            return _native_receiver_relative(value, anchor) if anchor is not None else None
        anchor = build_path.parent if build_path and build_path.name == "build.json" else scope
        return _native_receiver_relative(value, anchor)

    def receiver_coverage(self, scope, build, build_path, source_name):
        path = scope / "receiver_coverage.json"
        coverage = self.object(path)
        if coverage is None:
            return
        evidence = {"coverage": [_ref(path)]}
        review_path = scope / "receiver_semantic_authoring.json"
        review = self.object(review_path) or {}
        needed, reviewed = coverage.get("review_needed"), review.get("coverage")
        cited = review.get("source")
        if (isinstance(needed, dict) and isinstance(reviewed, dict) and isinstance(cited, dict)
                and isinstance(needed.get("basis"), str) and needed["basis"] == reviewed.get("basis")
                and isinstance(cited.get("sha256"), str) and cited["sha256"] == needed.get("source_sha256")):
            # This links the review, including dissent, not a claim of confirmation.
            _fields(evidence, review_path, review, {"authority": "authority"})
            authority = review.get("authority")
            if (isinstance(reviewed.get("witnesses"), list)
                    and review.get("code") == "receiver_semantic_authoring:ready"
                    and isinstance(authority, dict) and authority.get("independence") == "known"
                    and authority.get("standing") == "independent_model_confirmation"):
                evidence["reviewed_witnesses"] = [_ref(review_path, "/coverage/witnesses")]
        self.episode("receiver", scope, evidence)
        recipe = review.get("witness_recipe")
        reviewed_recipe = (recipe if "reviewed_witnesses" in evidence and isinstance(recipe, dict)
                           and recipe.get("protocol") == "receiver.coverage.witness/1"
                           and recipe.get("basis") == reviewed["basis"] else None)

        checked_path = scope / "receiver_coverage_checked.json"
        checked = self.object(checked_path)
        policy = self.progress_policy(scope, build)
        if policy and build.get("outcome") == "checked_histories" and checked is None:
            raise ValueError(f"missing receiver delivery evidence: {scope}")
        if checked is None:
            return reviewed_recipe
        relation = (self.object(scope / "receiver_keyed_obligations.json") is not None
                    or (self.object(scope / "receiver_semantic_opening.json") or {}).get("code") == "receiver_semantic:opening_ready")
        if policy and relation and build.get("outcome") == "checked_histories":
            selected = self.receiver_selected_relative(build.get("selected"), scope, build, build_path, source_name)
            if selected is None:
                raise ValueError(f"unbound receiver relation delivery: {scope}")
            if selected.name != source_name or not self.receiver_folder(scope, (scope / selected).parent):
                raise ValueError(f"invalid receiver relation delivery path: {scope}")
        evidence = {"checked_action": [_ref(checked_path)]}
        _fields(evidence, checked_path, checked, {"reviewed_checks": "reviewed_checks"})
        subject = checked.get("checked_scope")
        if isinstance(subject, dict):
            # Translate only a path belonging to this native build. Never open
            # the original absolute path and never search by source hash alone.
            relative = self.receiver_selected_relative(subject.get("path"), scope, build, build_path, source_name)
            if relative is not None:
                source = scope / relative
                if (source.name == source_name and self.receiver_folder(scope, source.parent)
                        and self.matches(source, subject.get("source_sha256"))):
                    evidence["candidate_source"] = [_ref(source)]
                    obs = source.parent / "observations.json"
                    runtime = self.object(obs) or {}
                    rows = runtime.get("rows")
                    if runtime.get("code") == "interface:observed" and isinstance(rows, list):
                        passed = sorted(row["id"] for row in rows if isinstance(row, dict)
                                        and isinstance(row.get("id"), str) and row.get("status") == "passed")
                        execution = runtime.get("semantic_execution")
                        if passed == subject.get("passed_ids") and (
                            execution is None and scope / "receiver_semantic.json" not in self.files
                            or isinstance(execution, dict) and all(
                                execution.get(key) == subject.get(field)
                                for key, field in (("source", "source_sha256"), ("behavior_basis", "behavior_basis"))
                            )
                        ):
                            evidence["observation"] = [_ref(obs)]
                            self.receiver_observer(evidence, scope, build)
        if policy:
            self.check_progress_delivery(scope, build, policy, checked, checked_path, evidence)
        self.episode("receiver", scope, evidence)
        return reviewed_recipe

    def receiver(self, scope, events, add_event):
        grounding = []
        for leaf in (
            "receiver_semantic_authoring.json",
            "receiver_semantic.json",
            "receiver_semantic_opening.json",
            "receiver_public_target_question.json",
            "receiver_keyed.json",
            "receiver_keyed_obligations.json",
            "receiver_norms.json",
            "receiver_roles.json",
            "receiver_public_relation.json",
            "receiver_test_intake.json",
            "semantic_synthesis.json",
        ):
            path = scope / leaf
            if self.object(path) is not None:
                grounding.append(_ref(path))
        questions = self.receiver_questions(scope)
        runtimes = self.receiver_runtimes[scope]
        build = self.object(scope / "build.json") or {}
        self.receiver_source_revision(scope, build, events, add_event)
        if not (questions or grounding or runtimes or any(
            scope / leaf in self.files
            for leaf in ("semantic_baseline.json", "semantic_coverage.json", "receiver_coverage.json",
                         "receiver_construction.json")
        )):
            return
        metadata = {"grounding": grounding} if grounding else {}
        contract = scope / "receiver_contract.json"
        if self.object(contract) is not None:
            metadata["contract"] = [_ref(contract)]
        self.episode("receiver", scope, metadata)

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
        reviewed_recipe = self.receiver_coverage(scope, build, build_path, source_name)
        self.receiver_prerequisites(scope, events, add_event, build, source_name)
        self.receiver_rank(scope, events, add_event, build, build_path, source_name)
        self.receiver_program_trials(scope, events, add_event, build, build_path, source_name)
        self.receiver_phase_trials(scope, events, add_event, build, build_path, source_name)
        self.receiver_opening(scope, events, add_event, build, build_path, source_name)
        self.receiver_relation_opening(scope, events, add_event, build, build_path, source_name)
        self.receiver_native_test_check(scope, build, build_path, source_name)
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
            self.verify_enrolled_question(scope, build, row, path)
            evidence = {"receipt": [_ref(path)]}
            _fields(
                evidence, path, row,
                {"plan": "plan", "question_action": "question", "checked_action": "checked",
                 "coverage": "coverage", "refusal": "refusal"},
            )
            if reviewed_recipe:
                self.recipe_grounding(evidence, scope, plan, reviewed_recipe)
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

    def verify_enrolled_question(self, scope, build, row, path):
        """Verify a planner-selected receipt executes the independently composed prefix."""
        from uroboros.harness import interface_shape, receiver_semantic

        sole = self.object(scope / "receiver_public_target_question.json")
        recorded = row.get("enrolled_probe")
        if sole is None:
            if recorded is not None:
                raise ValueError(f"receiver question lacks enrolled target authority: {path}")
            return
        [target] = sole["checks"]
        selected = receiver_semantic.enrolled_selection(row["plan"], target["probe"])
        if selected is None:
            if recorded is not None:
                raise ValueError(f"receiver question enrolled a different point: {path}")
            return
        frame = build["original"]["interface"]
        shape = interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"],
                                                  active=frame.get("methods"))
        self.relation_opening(scope, build, shape)
        lowered = receiver_semantic.coverage({"selected": selected}, {"histories": []}, shape["signatures"],
                                             allow_single=True)
        if recorded is None or not _same(recorded, selected) or lowered["code"] != receiver_semantic.HISTORY:
            raise ValueError(f"receiver question differs from enrolled target: {path}")
        coverage = row.get("coverage")
        if coverage is not None and not _same(coverage.get("checks"), lowered["checks"]):
            raise ValueError(f"receiver question executed a different enrolled history: {path}")
        checked = row.get("checked") or {}
        if (checked.get("code") == "semantic_epoch:ready"
                and not _same(checked.get("enrolled_checks"), receiver_semantic.enrolled_checks(lowered["checks"][0]["history"]))):
            raise ValueError(f"receiver question omitted its checked source grounds: {path}")
        if "observations" in row:
            contract = self.object(scope / "receiver_contract.json") or {}
            if not any(_same(actual, lowered["checks"][0]["history"])
                       for actual in contract.get("semantics", {}).get("histories", [])):
                raise ValueError(f"receiver seeded question omitted its enrolled history: {path}")

    def recipe_grounding(self, evidence, scope, plan, recipe):
        """The selected reviewed reading, not the author or review wire."""
        selected, probes = plan.get("selected"), recipe.get("probes")
        probe = selected.get("id") if isinstance(selected, dict) else None
        if not isinstance(probe, str) or not isinstance(probes, dict) or probe not in probes:
            return
        path = scope / "receiver_semantic_authoring.json"
        review = self.object(path)
        sealed = (self.object(scope / "receiver_semantic.json") or {}).get("seated")
        document = review.get("document")
        if (isinstance(sealed, dict) and isinstance(document, dict)
                and isinstance(document.get("authority"), dict)
                and sealed.get("authority") == document["authority"]
                and sealed.get("basis") == plan.get("basis")
                and any(w.get("probe") == probe for case in review["coverage"]["witnesses"]
                        for w in case.get("witnesses", []))):
            origin = probes[probe]
            if isinstance(origin, dict) and "plan" in origin and not self.call_sheet_grounding(scope, selected, origin, recipe):
                return
            key = probe.replace("~", "~0").replace("/", "~1")
            evidence["grounding"] = [_ref(path, "/witness_recipe/probes/" + key)]

    def call_sheet_grounding(self, scope, selected, origin, recipe):
        """Project a selected plan only if it joins the catalog and exact executable sheet."""
        from uroboros.harness import receiver_coverage, semantic_contract

        catalog = (self.object(scope / "receiver_coverage.json") or {}).get("call_planning")
        sheet = origin.get("call_sheet")
        if not (isinstance(catalog, dict) and catalog.get("protocol") == "receiver.coverage.plan/1"
                and isinstance(sheet, dict) and sheet.get("id") == origin["plan"]
                and sheet.get("basis") == catalog.get("basis") == recipe.get("basis")
                and any(_same(sheet, candidate) for candidate in catalog.get("plans", []))):
            return False
        if sheet["id"] != "plan:" + semantic_contract._digest({k: v for k, v in sheet.items() if k != "id"}):
            return False
        try:
            execution = selected["execution"]
            history = execution["history"]
            terminal, contrast = sheet["observed_point"], sheet["contrast_point"]
            if not (_same(execution["point"], terminal) and _same(origin["observed_point"], terminal)
                    and _same(origin["required_point"], sheet["required_point"])
                    and _same(origin["contrast"]["point"], contrast)
                    and 0 <= contrast < sheet["required_point"] < terminal == len(sheet["steps"]) - 1):
                return False
            for index, (call, point, outcome) in enumerate(zip(history["steps"], sheet["steps"], origin["outcomes"], strict=True)):
                prefix = semantic_contract._digest(receiver_coverage._prefix(history, index))
                compiler_outcome = point["outcome"]
                if compiler_outcome["standing"] == "awaiting_authorized_value":
                    answer = outcome["answer"]
                    if (outcome["standing"] != "proposed_awaiting_independent_review"
                            or not _same(index, answer["point"]) or "expect" in outcome):
                        return False
                    asserted = {"return": answer["return"]}
                else:
                    if (outcome.keys() != compiler_outcome.keys() | {"point", "prefix"}
                            or any(not _same(outcome[key], value) for key, value in compiler_outcome.items())):
                        return False
                    asserted = compiler_outcome.get("expect")
                expected = {"return": selected["expected"]} if index == terminal else call.get("expect")
                if not (_same(index, point["point"]) and _same(index, outcome["point"])
                        and prefix == point["prefix"] == outcome["prefix"]
                        and _same(expected, asserted)):
                    return False
                if index in (terminal, contrast):
                    record = origin if index == terminal else origin["contrast"]
                    if record["prefix"] != prefix or not _same({"return": record["expected"]}, asserted):
                        return False
        except (KeyError, TypeError, ValueError):
            return False
        return True

    def receiver_rank(self, scope, events, add_event, build, build_path, source_name):
        """Index the compiler's own pre-observation warrant and checked transition.

        This is not a writer attempt. Follow the named native directory and
        verify both the candidate bytes and frozen runtime identity before
        referencing its observation.
        """
        repairs = build.get("compiled_repairs", [])
        if not isinstance(repairs, list):
            raise ValueError("expected compiled receiver repair receipts")  # noqa: TRY004 - malformed record
        anchor = build_path.parent if build_path and build_path.name == "build.json" else scope
        seen = set()
        for row in repairs:
            if not isinstance(row, dict) or row.get("action") != "observe_compiled_rank_operand":
                continue
            name = _native_path(row.get("directory"))
            if (name is None or name.parent != anchor or not _RANK.fullmatch(name.name)):
                continue
            folder = scope / name.name
            path = folder / "decision.json"
            warrant, transition = row.get("warrant"), row.get("transition")
            if not (isinstance(warrant, dict) and isinstance(transition, dict)
                    and warrant.get("type") == "checked_event_relative_rank_binding"
                    and _same(self.object(path), row)):
                continue
            if folder in seen:
                raise ValueError(f"duplicate compiled receiver repair: {folder}")
            seen.add(folder)
            evidence = {"receipt": [_ref(path)], "plan": [_ref(path, "/warrant")],
                        "checked_action": [_ref(path, "/transition")]}
            candidate = folder / source_name if source_name else None
            digest = warrant.get("candidate_sha256")
            if candidate is not None and self.matches(candidate, digest) and digest == transition.get("candidate"):
                evidence["candidate_source"] = [_ref(candidate)]
                observation = folder / "observations.json"
                runtime = self.object(observation)
                if runtime is not None:
                    execution = runtime.get("receiver_execution")
                    if (isinstance(execution, dict) and execution.get("source_sha256") == digest
                            and execution.get("observer_sha256") == build.get("observer_sha256")
                            and transition.get("candidate_observation") == hashlib.sha256(
                                json.dumps(runtime, sort_keys=True, ensure_ascii=False).encode()
                            ).hexdigest()):
                        self.receiver_observer(evidence, scope, build)
                        if "observer" in evidence:
                            evidence["observation"] = [_ref(observation)]
            policy = self.progress_policy(scope, build)
            if policy:
                self.check_progress_rank(scope, build, policy, row, path, evidence)
            add_event(folder, "semantic_question", 1).update(evidence)
            self.episode("receiver", scope, evidence, events[folder.as_posix(), "semantic_question", 1])

    def receiver_opening(self, scope, events, add_event, build, build_path, source_name):
        """Index a compiled AST plan before observation and independently bind its result."""
        from uroboros.harness import semantic_contract

        row = build.get("compiled_opening")
        if not isinstance(row, dict) or row.get("action") != "observe_compiled_receiver_opening":
            return
        anchor = build_path.parent if build_path and build_path.name == "build.json" else scope
        folder = scope / _OPENING
        path, authority_path = folder / "decision.json", scope / "receiver_construction.json"
        authority = self.object(authority_path) or {}
        warrant, transition = row.get("warrant"), row.get("transition")
        original = build.get("original", {})
        frame = original.get("interface", {})
        if not (isinstance(frame, dict) and source_name and _native_path(row.get("directory")) == anchor / _OPENING
                and _same(self.object(path), row) and isinstance(warrant, dict) and isinstance(transition, dict)
                and warrant.get("type") == "source_linked_finite_relation"
                and authority.get("code") == "receiver_construction:grounded"
                and authority.get("authority_sha256") == warrant.get("authority_sha256")
                and authority["authority_sha256"] == semantic_contract._digest({
                    k: v for k, v in authority.items() if k not in {"authority_sha256", "seat"}
                })
                and all(_same(authority.get(k), warrant.get(k)) for k in (
                    "prose_sha256", "interface_sha256", "source_sha256", "declarations_sha256",
                    "roles", "dependencies", "open_cells", "scope",
                ))
                and all(isinstance(text, str) and hashlib.sha256(text.encode()).hexdigest() == warrant.get(key)
                        for key, text in (("prose_sha256", original.get("prose")),
                                          ("interface_sha256", frame.get("source")),
                                          ("source_sha256", frame.get("starter"))))):
            return
        source, basis = warrant.get("source_sha256"), warrant.get("behavior_basis")
        entering, baseline = scope / "baseline" / source_name, scope / "baseline" / "observations.json"
        prior = self.object(baseline)
        if not (self.matches(entering, source) and isinstance(prior, dict)
                and isinstance(basis, str) and basis
                and self.opening_execution(prior, source, basis, build)
                and _same(prior["semantic_execution"], warrant.get("baseline_execution"))):
            return
        evidence = {"receipt": [_ref(path)], "plan": [_ref(path, "/warrant")],
                    "grounding": [_ref(authority_path)], "entering_source": [_ref(entering)],
                    "prior_observation": [_ref(baseline)]}
        self.receiver_observer(evidence, scope, build)
        if "observer" not in evidence:
            return
        candidate, observation = folder / source_name, folder / "observations.json"
        digest, runtime = warrant.get("candidate_sha256"), self.object(observation)
        if (self.matches(candidate, digest) and isinstance(runtime, dict)
                and self.opening_execution(runtime, digest, basis, build)
                and runtime["receiver_execution"].get("histories_sha256")
                == prior["receiver_execution"].get("histories_sha256")
                and (transition.get("baseline"), transition.get("candidate"), transition.get("basis"),
                     transition.get("candidate_basis"), transition.get("baseline_observation"),
                     transition.get("candidate_observation")) == (
                         source, digest, basis, basis, _digest(prior), _digest(runtime)
                )):
            evidence.update(candidate_source=[_ref(candidate)], observation=[_ref(observation)],
                            checked_action=[_ref(path, "/transition")])
        add_event(folder, "semantic_question", 1).update(evidence)
        self.episode("receiver", scope, evidence, events[folder.as_posix(), "semantic_question", 1])

    def receiver_program_trials(self, scope, events, add_event, build, build_path, source_name):
        """Reconstruct the typed hypothesis, then check its measured selection independently."""
        from uroboros.harness import interface_build, receiver_program_python

        rows = build.get("compiled_programs", ())
        if not rows:
            return
        anchor = build_path.parent if build_path and build_path.name == "build.json" else scope
        policy = self.progress_policy(scope, build)
        plan = self.object(scope / "receiver_keyed.json")
        if not (policy and plan and _leaf(source_name)):
            raise ValueError(f"Missing compiled receiver authority: {scope}")
        seen = set()
        for number, row in enumerate(rows, 1):
            warrant, transition = row["warrant"], row["transition"]
            directory = f"program_trial_{number:02d}"
            folder = scope / directory
            receipt = folder / "decision.json"
            relative = _native_receiver_relative(row["baseline_path"], anchor)
            before_source, after_source = (scope / relative if relative else None), folder / source_name
            if (not before_source or before_source.name != source_name or not self.receiver_folder(scope, before_source.parent)
                    or _native_receiver_relative(row["directory"], anchor) != PurePosixPath(directory)
                    or not _same(self.object(receipt), row) or not self.matches(before_source, warrant["source_sha256"])
                    or not self.matches(after_source, warrant["candidate_sha256"])):
                raise ValueError(f"Unbound compiled receiver trial: {receipt}")
            before_path, after_path = (item.with_name("observations.json") for item in (before_source, after_source))
            prior, measured = self.object(before_path), self.object(after_path)
            before, after = (before_source, before_path, prior), (after_source, after_path, measured)
            contract, histories, observer, basis = self.progress_histories(scope, build, policy, before, warrant["source_sha256"])
            _, authority, links = self.relation_opening(scope, build, contract["interface"])
            observer_basis = interface_build._transition_basis(
                self.receiver_basis_spec(scope, build), contract["interface"], [], policy["interpreter"], observer,
                semantic_basis=authority, legacy=policy["legacy_basis"],
            )
            seen.update(item["candidate"] for item in build["attempts"] if "candidate" in item and item["number"] < row["before_attempt"])
            proposed = receiver_program_python.prepare(
                plan, links, build["original"]["interface"], (self.raw / before_source).read_text(),
                prior, histories, observer, observer_basis, basis, seen,
            )
            if not proposed or not _same(proposed["warrant"], warrant):
                raise ValueError(f"Compiled receiver trial differs from its grounded program: {receipt}")
            progress = self.check_progress(scope, build, policy, before, after, transition, row["receiver_progress"])
            keep = bool(links.keys() & set(progress.get("completed_prefix_gains", ()))) and (
                progress["preserved"] and interface_build._keeps_obligations(
                    measured, set(prior["test_inventory"]), interface_build._disposition(prior)[0],
                ))
            if row["selected"] is not keep:
                raise ValueError(f"Compiled receiver trial selection disagrees with observation: {receipt}")
            seen.add(warrant["candidate_sha256"])
            evidence = {"receipt": [_ref(receipt)], "plan": [_ref(receipt, "/warrant")],
                        "entering_source": [_ref(before_source)], "prior_observation": [_ref(before_path)],
                        "candidate_source": [_ref(after_source)], "observation": [_ref(after_path)],
                        "checked_action": [_ref(receipt, "/transition")]}
            self.receiver_observer(evidence, scope, build)
            add_event(folder, "semantic_question", 1).update(evidence)
            self.episode("receiver", scope, evidence, events[folder.as_posix(), "semantic_question", 1])

    def receiver_phase_trials(self, scope, events, add_event, build, build_path, source_name):
        """Rebuild each measured phase trial from its exact incumbent and proposal."""
        from uroboros.harness import (
            interface_build,
            receiver_phase_repair,
            receiver_semantic,
        )

        rows = build.get("compiled_phases", [])
        directories = {path.parent for path in self.files if path.parent.parent == scope and _PHASE.fullmatch(path.parent.name)}
        if not isinstance(rows, list) or len(rows) > receiver_phase_repair.LIMIT or len(directories) != len(rows):
            raise ValueError(f"Unbound compiled receiver phase trials: {scope}")
        anchor = build_path.parent if build_path and build_path.name == "build.json" else scope
        delivered = _native_receiver_relative(build.get("selected"), anchor)
        if delivered and _PHASE.fullmatch(delivered.parts[0]) and not any(
            row.get("selected") is True
            and _native_receiver_relative(row["directory"], anchor) == delivered.parent
            and row.get("warrant", {}).get("candidate") == build.get("selected_sha256") for row in rows
        ):
            raise ValueError(f"Unbound compiled receiver phase delivery: {scope}")
        if not rows:
            return
        seen = set()
        attempts = {row["number"]: row for row in build["attempts"]}
        for number, row in enumerate(rows, 1):
            warrant = row["warrant"]
            name = f"phase_trial_{number:02d}"
            trial = scope / name
            receipt = trial / "decision.json"
            if (row["action"] != receiver_phase_repair.ACTION or not _leaf(source_name)
                    or not _same(self.object(receipt), row)
                    or _native_receiver_relative(row["directory"], anchor) != PurePosixPath(name)):
                raise ValueError(f"Unbound compiled receiver phase trial: {receipt}")
            source_roles = (("incumbent", row["incumbent_path"]), ("proposal", row["proposal_path"]),
                            ("candidate", row["directory"] + "/" + source_name))
            measurements = {}
            for role, absolute in source_roles:
                relative = _native_receiver_relative(absolute, anchor)
                source = scope / relative if relative else None
                if (source is None or source.name != source_name or not self.receiver_folder(scope, source.parent)
                        or source.parent == trial and role != "candidate" or not self.matches(source, warrant[role])):
                    raise ValueError(f"Unbound compiled phase source: {receipt} ({role})")
                observation = source.with_name("observations.json")
                runtime = self.object(observation)
                if runtime is None:
                    raise ValueError(f"Missing compiled phase observation: {observation}")
                self.progress_workspace(build, source)
                measurements[role] = source, observation, runtime
            before, proposal, after = (measurements[role] for role in ("incumbent", "proposal", "candidate"))
            attempt = row["attempt"]
            if type(attempt) is not int or attempt < 1 or type(row["after_attempt"]) is not bool:
                raise ValueError(f"Invalid compiled phase origin: {receipt}")
            if row["after_attempt"]:
                previous = attempts.get(attempt, {})
                parent = scope / f"attempt_{attempt:02d}"
                native = self.object(parent / "decision.json") or {}
                if (proposal[0].parent != parent / "candidate" or previous.get("candidate") != warrant["proposal"]
                        or previous.get("baseline") != warrant["incumbent"] or previous.get("selected") is not False
                        or not _same(native, previous)):
                    raise ValueError(f"Compiled phase proposal did not follow its checked writer attempt: {receipt}")
            elif before[0] != proposal[0]:
                raise ValueError(f"Compiled phase proposal differs from the incumbent: {receipt}")
            known_policy = self.progress_policy(scope, build)
            if (type(row["interpreter"]) is not str or not row["interpreter"]
                    or known_policy is not None and row["interpreter"] != known_policy["interpreter"]):
                raise ValueError(f"Unbound compiled phase interpreter: {receipt}")
            policy = {"interpreter": row["interpreter"], "legacy_basis": False}
            contract, histories, observer, basis = self.progress_histories(scope, build, policy, before, warrant["incumbent"])
            _, authority, _ = self.relation_opening(scope, build, contract["interface"])
            semantic = (self.object(scope / "receiver_semantic.json") or {}).get("seated")
            observer_basis = interface_build._transition_basis(
                self.receiver_basis_spec(scope, build), contract["interface"], [], policy["interpreter"], observer,
                semantic_basis=authority or (semantic or {}).get("basis"),
            )
            seen.update(a["candidate"] for n, a in attempts.items() if "candidate" in a
                        and (n < attempt or n == attempt and row["after_attempt"]))
            replay = receiver_phase_repair.prepare(
                build["original"]["interface"], contract["interface"], (self.raw / before[0]).read_text(),
                (self.raw / proposal[0]).read_text(), before[2], proposal[2], histories, observer, basis, observer_basis, seen,
            )
            if not replay or not _same(replay["warrant"], warrant):
                raise ValueError(f"Compiled phase differs from its checked proposal: {receipt}")
            transition, progress, selected = receiver_phase_repair.compare(before[2], after[2], warrant, histories)
            if selected and semantic is not None:
                shared = row.get("semantic_decision") or {}
                observed = shared.get("evidence", {}).get("rows", [])
                prior = receiver_semantic._rows(
                    before[2], {"histories": histories}, basis, semantic["probes"],
                    normative_prefix=build.get("receiver_prefix_policy") == receiver_semantic.PREFIX_POLICY,
                )
                known = {point["id"] for point in prior}
                prior.extend(point for point in observed if point["id"] not in known and point["standing"] == "unreached")
                synthetic = {"baseline": warrant["incumbent"], "candidate": warrant["candidate"], "transition": transition,
                             "semantic_request": {"evidence": {"adopted": warrant["incumbent"], "basis": semantic["basis"],
                                                              "rows": prior}}}
                adopted = self.shared_receiver_adoption(scope, synthetic, shared, before[2], after[2], histories)
                if adopted is None:
                    raise ValueError(f"Compiled phase semantic decision differs from observation: {receipt}")
                selected = adopted
            if (not _same(row["transition"], transition) or not _same(row["receiver_progress"], progress)
                    or row["selected"] is not selected):
                raise ValueError(f"Compiled phase selection differs from observation: {receipt}")
            seen.add(warrant["candidate"])
            evidence = {"receipt": [_ref(receipt)], "plan": [_ref(receipt, "/warrant")],
                        "entering_source": [_ref(before[0])], "prior_observation": [_ref(before[1])],
                        "proposal_source": [_ref(proposal[0])], "proposal_observation": [_ref(proposal[1])],
                        "candidate_source": [_ref(after[0])], "observation": [_ref(after[1])],
                        "checked_action": [_ref(receipt, "/transition")]}
            self.receiver_observer(evidence, scope, build)
            add_event(trial, "semantic_question", 1).update(evidence)
            self.episode("receiver", scope, evidence, events[trial.as_posix(), "semantic_question", 1])

    def opening_execution(self, runtime, source, basis, build):
        measured = runtime.get("semantic_execution")
        checked = runtime.get("receiver_execution")
        return (
            runtime.get("code") == "interface:observed" and isinstance(measured, dict) and isinstance(checked, dict)
            and measured.get("source") == checked.get("source_sha256") == source
            and measured.get("behavior_basis") == basis
            and checked.get("observer_sha256") == build.get("observer_sha256")
        )

    def receiver_relation_opening(self, scope, events, add_event, build, build_path, source_name):
        """Attach the pre-runtime relation separately from its selected-source check."""
        from uroboros.harness import (
            interface_build,
            interface_shape,
            receiver_progress,
            receiver_public_relation,
            receiver_semantic,
        )

        keyed = scope / "receiver_keyed_obligations.json"
        reviewed = scope / "receiver_semantic_opening.json"
        if self.object(keyed) is None and (self.object(reviewed) or {}).get("code") != "receiver_semantic:opening_ready":
            return
        policy = self.progress_policy(scope, build)
        if not policy:
            return
        grounded = scope / "receiver_keyed.json" if self.object(keyed) is not None else reviewed
        entering = scope / "receiver_opening_request.json"
        evidence = {"receipt": [_ref(entering)], "plan": [_ref(grounded)], "grounding": [_ref(grounded)]}
        self.receiver_observer(evidence, scope, build)
        spec = build["original"]
        frame = spec["interface"]
        shape = interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"], active=frame.get("methods"))
        semantics, authority, links = self.relation_opening(scope, build, shape)
        observer = build.get("observer_sha256")
        basis = interface_build._transition_basis(
            self.receiver_basis_spec(scope, build), shape, semantics["histories"], policy["interpreter"], observer, semantic_basis=authority,
            legacy=policy["legacy_basis"],
        )
        starter = hashlib.sha256(frame["starter"].encode()).hexdigest()
        source = scope / "baseline" / source_name if source_name else None
        request = {"source_sha256": starter, "behavior_basis": basis, "authority": authority}
        if not (source is not None and self.matches(source, starter) and "observer" in evidence and authority and links
                and _same(self.object(entering), request)):
            raise ValueError(f"unbound pre-runtime receiver opening request: {scope}")
        execution = (self.object(source.parent / "observations.json") or {}).get("semantic_execution")
        observer_basis = interface_build._transition_basis(
            self.receiver_basis_spec(scope, build), shape, [], policy["interpreter"], observer,
            semantic_basis=authority, legacy=policy["legacy_basis"],
        )
        if not _same(execution, receiver_semantic.execution_receipt(starter, observer_basis, basis, semantics["histories"])):
            raise ValueError(f"unbound pre-runtime receiver opening execution: {scope}")
        evidence["entering_source"] = [_ref(source)]
        public_receipt = self.object(scope / "receiver_public_relation.json")
        public_path = scope / "receiver_public_relation_checked.json"
        public_checked = self.object(public_path)
        target_opening = self.object(scope / "receiver_semantic_opening.json") or {}
        target_path = scope / "receiver_public_targets_checked.json"
        targets = self.object(target_path)
        public_approved = public_receipt is not None and public_receipt["code"] == "receiver_public_relation:ready"
        delivered = build["outcome"] == "checked_histories"
        if (delivered and target_opening.get("policy") == receiver_semantic.TARGET_POLICY and targets is None):
            raise ValueError(f"missing independently enrolled receiver targets: {scope}")
        if public_approved and delivered and public_checked is None:
            raise ValueError(f"missing finite public clause evidence: {scope}")
        if delivered or public_checked is not None or targets is not None:
            path = scope / "receiver_opening_checked.json"
            checked = self.object(path)
            selected = self.receiver_selected_relative(
                build.get("selected") if delivered else build.get("receiver_partial_source", {}).get("path"),
                scope, build, build_path, source_name,
            )
            if not (selected and checked):
                raise ValueError(f"unbound receiver relation delivery: {scope}")
            source = scope / selected
            if source.name != source_name or not self.receiver_folder(scope, source.parent):
                raise ValueError(f"invalid receiver relation delivery path: {scope}")
            digest = build["selected_sha256"] if delivered else build["receiver_partial_source"]["source_sha256"]
            observation = source.parent / "observations.json"
            runtime = self.object(observation) or {}
            if not self.matches(source, digest) or not self.opening_execution(runtime, digest, checked["behavior_basis"], build):
                raise ValueError(f"unbound receiver relation observation: {scope}")
            self.progress_workspace(build, source)
            contract, histories, observer, basis = self.progress_histories(
                scope, build, policy, (source, observation, runtime), digest,
            )
            projection = receiver_progress.project(runtime, digest, histories, observer)
            conflicts = public_receipt["plan"]["relation"].get("conflicts") if public_approved else None
            conflict_baseline = (
                not delivered and bool(conflicts) and not build.get("attempts")
                and selected.parts[0] == "baseline" and digest == starter
                and _same(build.get("receiver_source_conflicts"), conflicts)
                and _same(build.get("residuals"), [{"code": "receiver_public_relation:conflict", "detail": conflicts}])
            )
            partial_target = (
                not delivered and targets is not None
                and any(item.get("code") == "interface:coverage_unavailable" for item in build.get("residuals", ()))
                and interface_build._unavailable_public_observation(runtime) is not None
            )
            if (projection is None or not (conflict_baseline or partial_target or (
                    interface_build._disposition(runtime)[1] and receiver_progress.ready(projection, histories)
            )) or not _same(checked, {
                "authority": authority, "source_sha256": digest, "behavior_basis": basis,
                "obligations": sorted(links.keys() & projection["completed_steps"]),
                "protected": sorted(projection["completed"] | projection["tests"]), "observer_sha256": observer,
            })):
                raise ValueError(f"receiver relation delivery differs from its observations: {scope}")
            evidence.update(candidate_source=[_ref(source)], observation=[_ref(observation)], checked_action=[_ref(path)])
            self.receiver_observer(evidence, scope, build)
            if targets is not None:
                if target_opening.get("policy") != receiver_semantic.TARGET_POLICY:
                    raise ValueError(f"receiver target checks have no enrolled basis: {scope}")
                target_links = receiver_semantic.opening_links(target_opening, histories)
                if not _same(targets, receiver_semantic.checked_targets(
                    target_links, projection, runtime, histories, target_opening["plan"]["basis"], digest, basis, observer,
                )):
                    raise ValueError(f"receiver target checks differ from the exact observation: {scope}")
                evidence["checked_action"].append(_ref(target_path))
            if public_checked is not None:
                if not public_approved:
                    raise ValueError(f"finite public clause evidence has no reviewed basis: {scope}")
                from uroboros.harness import receiver_inquiry, receiver_public_trial

                plan = public_receipt["plan"]
                completed = projection["completed"]
                public_expected = receiver_public_relation.checks(plan, links, completed)
                public_expected.update(source_sha256=digest, behavior_basis=basis)
                if public_receipt["format"] == receiver_public_relation.CURRENT:
                    public_expected["checked_trials"] = receiver_public_trial.checked(
                        plan, links, runtime, histories, projection,
                    )
                prose, signatures = spec["prose"], shape["signatures"]
                inquiry = receiver_inquiry.plan(prose, signatures, contract["semantics"])
                public_expected["residual"] = receiver_public_relation.residual(
                    prose, signatures, contract["semantics"], inquiry, public_expected, plan, histories, completed,
                )
                residual = public_expected["residual"]
                if (not _same(public_checked, public_expected)
                        or delivered and residual is not None and not self.finite_source_residual(scope, build, residual)):
                    raise ValueError(f"finite public clause standing differs from checked histories: {scope}")
                evidence["checked_action"].append(_ref(public_path))
        add_event(scope, "semantic_question", 1).update(evidence)
        self.episode("receiver", scope, evidence, events[scope.as_posix(), "semantic_question", 1])

    def receiver_questions(self, scope):
        rows = {}
        for path in self.children[scope]:
            if match := _QUESTION.fullmatch(path.name):
                ordinal = int(match[1])
                if ordinal in rows:
                    raise ValueError(f"ambiguous semantic question ordinal: {path}")
                rows[ordinal] = (path, self.object(path))
        return [(n, *rows[n]) for n in sorted(rows)]

    def attempt_receipts(self, event):
        ev = event["evidence"]
        for ref in ev.get("decision") or ev.get("build_decision", []):
            path = Path(ref["artifact"])
            row = self.object(path)
            base = ref.get("pointer", "")
            yield path, base, row["attempts"][int(base.rsplit("/", 1)[1])] if base else row

    def request_ref(self, event, text):
        for ref in event["evidence"].get("request", []):
            request = self.object(Path(ref["artifact"])) or {}
            messages = request.get("messages")
            if isinstance(messages, list) and any(
                isinstance(msg, dict) and isinstance(msg.get("content"), str)
                and text in msg["content"] for msg in messages
            ):
                return ref
        return None

    def prerequisite_request(self, scope, events, block, witness, basis):
        for (name, kind, _), event in sorted(events.items()):
            if name != scope.as_posix() or kind != "receiver_attempt":
                continue
            for _, _, row in self.attempt_receipts(event):
                construction = row.get("construction")
                move = construction.get("warrant") if isinstance(construction, dict) else None
                if (isinstance(move, dict) and move.get("type") == "checked_receiver_relation"
                        and row.get("baseline") == move.get("source_sha256") == block["source"]
                        and move.get("behavior_basis") == basis and move.get("key") == block["key"]
                        and _same(move.get("blocked_question_prerequisite"), witness)
                        and (ref := self.request_ref(event, json.dumps(move, ensure_ascii=False)))):
                    return ref
        return None

    def receiver_prerequisites(self, scope, events, add_event, build, source_name):
        seat_path = scope / "receiver_semantic.json"
        seated = (self.object(seat_path) or {}).get("seated")
        if not isinstance(seated, dict) or not isinstance(seated.get("probes"), list):
            return
        for path in sorted(self.files):
            folder = path.parent
            if (path.name != "semantic_remaining.json" or not folder.is_relative_to(scope)
                    or not self.receiver_folder(scope, folder)):
                continue
            row = self.object(path)
            plan = row.get("plan")
            block = plan.get("receiver_prerequisite") if isinstance(plan, dict) else None
            if not (isinstance(block, dict) and plan.get("selected") is None
                    and isinstance(block.get("probe"), str) and plan.get("basis") == seated.get("basis")
                    and isinstance(plan.get("basis"), str)):
                continue
            admitted = [i for i, probe in enumerate(seated["probes"]) if isinstance(probe, dict)
                        and probe.get("id") == block["probe"] and probe.get("mode") == "receiver"]
            if len(admitted) != 1:
                continue
            evidence = {"receipt": [_ref(path)], "plan": [_ref(path, "/plan")],
                        "admitted_probe": [_ref(seat_path, f"/seated/probes/{admitted[0]}")]}
            _fields(evidence, path, row, {"question_action": "question"})
            self.blocked_prefix(evidence, path, row, block, scope, build, source_name, events)
            # This is a local planner receipt, not another executed or numbered probe.
            add_event(folder, "semantic_question", 0).update(evidence)
            self.episode("receiver", scope, evidence, events[folder.as_posix(), "semantic_question", 0])

    def blocked_prefix(self, evidence, path, row, block, scope, build, source_name, events):
        decision = row.get("question")
        proof = decision.get("evidence") if isinstance(decision, dict) else None
        if not (isinstance(proof, dict) and decision.get("code") == "semantic_epoch:ready"
                and proof.get("reason") == "blocked_receiver_prerequisite"
                and proof.get("basis") == row["plan"]["basis"]
                and _same(proof.get("receiver_prerequisite"), block)):
            return
        evidence["blocked_prefix"] = [_ref(path, "/question/evidence/receiver_prerequisite")]
        source = path.parent / source_name if source_name is not None else None
        obs = path.parent / "observations.json"
        digest, basis = row.get("source_sha256"), row.get("behavior_basis")
        if source is None or not self.matches(source, digest) or digest != block.get("source"):
            return
        evidence["entering_source"] = [_ref(source)]
        runtime = self.object(obs) or {}
        execution = runtime.get("semantic_execution")
        if not (runtime.get("code") == "interface:observed" and isinstance(execution, dict)
                and isinstance(basis, str) and execution.get("source") == digest
                and isinstance(block.get("observer"), str) and execution.get("observer") == block["observer"]
                and execution.get("behavior_basis") == basis):
            return
        points, rows = block.get("rows"), runtime.get("rows")
        if not isinstance(points, list) or not isinstance(rows, list):
            return
        supported = [p for p in points if isinstance(p, dict) and p.get("key") == block.get("key")
                     and p.get("behavior_basis") == basis and _observed_point(p, rows)]
        if not supported:
            return
        evidence["prior_observation"] = [_ref(obs)]
        self.receiver_observer(evidence, scope, build)
        witness = proof.get("witness")
        if (decision.get("action") == "repair_prerequisite" and isinstance(witness, dict)
                and any(_same(witness, p) for p in supported)
                and (ref := self.prerequisite_request(scope, events, block, witness, basis))):
            evidence["next_request"] = [ref]

    def construction_form(self, scope, event, events, path, base, row):
        refusal = row.get("construction_refusal")
        if not (isinstance(refusal, dict) and "behavioral_observation" in row
                and row["behavioral_observation"] is None):
            return
        evidence = event["evidence"]
        if refusal.get("code") == "construction:checked_rejected_ast":
            includes_exclusions = ("exclusion_ids" in refusal or row.get("wire_construction", {}).get("exclusions")
                                   or self.receiver_propagation.get(scope, {}).get("exclusions"))
            if includes_exclusions and not self.checked_rejected_fill(scope, event, row, refusal):
                return
        if row.get("binding_refusal") is not None:
            patch = self.typed_receiver_reply(scope, event, row)
            if (patch is None or any(not _same(patch.get(key), refusal.get(key)) for key in (
                "code", "proposal_sha256", "site",
            ))):
                return
        _fields(evidence, path, row, {"refusal": "construction_refusal", "construction_move": "construction_move"}, base)
        if refusal.get("standing") == "checked_construction_only" and not self.typed_request(scope, event, row):
            return
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        source = refusal.get("source_sha256")
        if not following or not isinstance(source, str) or source != row.get("baseline"):
            return
        for next_path, next_base, next_row in self.attempt_receipts(following):
            if next_row.get("baseline") == source:
                ref = self.construction_request(scope, following, row, next_row, refusal)
                if ref:
                    evidence["next_request"] = [ref]
                    if refusal.get("standing") == "checked_construction_only":
                        constraints = following["evidence"].setdefault("checked_refusals", [])
                        for index, applied in enumerate(next_row.get("checked_refusals", [])):
                            if _same(refusal, applied):
                                constraint = _ref(next_path, next_base + f"/checked_refusals/{index}")
                                if constraint not in constraints:
                                    constraints.append(constraint)

    def checked_rejected_fill(self, scope, event, row, refusal):
        from uroboros.harness import receiver_reasoning

        try:
            patch = self.typed_receiver_reply(scope, event, row)
            if (patch is None or any(not _same(patch.get(key), refusal.get(key)) for key in (
                    "code", "proposal_sha256", "exclusion_ids", "detail",
            ))):
                return False
            key = (scope, refusal["source_sha256"], refusal["behavior_basis"], refusal["proposal_sha256"])
            if self.receiver_refusals.get(key) != refusal.get("prior_attempt"):
                return False
            move = row.get("repair_move", {})
            if "repeated_rejection" in move and not self.checked_mixed_origin(scope, event, refusal, move):
                return False
            retry = row.get("reasoning_retry")
            if retry is not None:
                warrant = row["construction"]["warrant"]
                contract = self.object(scope / "receiver_contract.json")["interface"]
                issued = self.typed_request(scope, event, row)
                spent = self.receiver_issued[scope] | {receiver_reasoning.issued_key(warrant)}
                expected, _ = receiver_reasoning.next_move(warrant, issued[2], contract, spent)
                if not _same(expected, retry):
                    return False
                if expected["code"] == "receiver_reasoning:construct" and _same(row["repair_move"]["warrant"], expected):
                    self.receiver_warrants[scope][expected["decision_sha256"]] = expected
            self.receiver_refusals[key] = event["ordinal"]
            return True
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, SyntaxError):
            return False

    def checked_mixed_origin(self, scope, event, refusal, move):
        repeated = move["repeated_rejection"]
        number = repeated["prior_attempt"]
        if type(number) is not int or not 0 < number < event["ordinal"]:
            return False
        origin = self.object(scope / f"attempt_{number:02d}" / "decision.json") or {}
        proof = origin.get("transition", {})
        if (origin.get("selected") is not False or proof.get("code") != "interface:probe_mixed"
                or proof["candidate"] != repeated["candidate_sha256"]):
            return False
        exclusions = self.receiver_propagation.get(scope, {}).get("exclusions", {})
        return any(
            (item := exclusions.get(key)) is not None
            and item["rejected_source_sha256"] == proof["candidate"]
            and item["candidate_observation"] == proof["candidate_observation"]
            and item["baseline_observation"] == proof["baseline_observation"]
            for key in refusal["exclusion_ids"]
        )

    def construction_request(self, scope, event, row, next_row, refusal):
        action = row.get("next_action")
        if refusal.get("standing") == "checked_construction_only":
            return self.typed_refusal_successor(scope, event, row, next_row, refusal)
        if action in {"correct_statement_placement", "reissue_scoped_cell"}:
            site = refusal.get("site")
            if (isinstance(site, dict) and self.request_ref(event, repr(site))):
                return self.request_ref(event, "The statement is not admitted inside a method.")
        elif action == "construct_module_binding":
            move, construction = row.get("construction_move"), next_row.get("construction")
            if not (isinstance(move, dict) and move.get("type") == "checked_construction_form"
                    and move.get("behavior_authority") is False and _same(move.get("refusal"), refusal)
                    and isinstance(construction, dict) and _same(construction.get("warrant"), move)
                    and construction.get("source_sha256") == refusal["source_sha256"]):
                return None
            binding = move.get("binding")
            statement = binding.get("statement") if isinstance(binding, dict) else None
            if isinstance(statement, str) and statement:
                return self.request_ref(event, f"The editor supplies this binding at module scope: {statement}.")
        return None

    def typed_request(self, scope, event, row, *, allowed_sources=None):
        from uroboros.harness import (
            interface_budget,
            interface_calls,
            receiver_ast,
            receiver_communication,
            receiver_reasoning,
            receiver_test_intake,
        )

        wire = row.get("wire_construction")
        if not isinstance(wire, dict) or wire.get("source_sha256") != row.get("baseline"):
            return None
        build = self.object(scope / "build.json") or {}
        original = build.get("original", {})
        frame, leaf = original.get("interface"), original.get("path")
        if not isinstance(frame, dict) or not _leaf(leaf):
            return None
        for source_path, digest in self.typed_sources(scope, leaf, wire["source_sha256"]):
            if allowed_sources is not None and source_path not in allowed_sources:
                continue
            if not self.prior_receiver_source(scope, event, source_path):
                continue
            source = (self.raw / source_path).read_text(encoding="utf-8")
            route = row.get("construction")
            basis = wire.get("behavior_basis")
            if not isinstance(basis, str) or not basis:
                return None
            warrant = route.get("warrant", {}) if route else {}
            versioned = warrant.get("propagation") is not None
            if versioned and (wire.get("reasoning_decision_sha256") != warrant.get("decision_sha256")
                              or not _same(self.receiver_warrants[scope].get(warrant.get("decision_sha256")), warrant)):
                return None
            if versioned and self.request_ref(event, _reasoning_instruction(warrant)) is None:
                return None
            reasoning_policy = build.get("receiver_reasoning_policy")
            checked_realization = reasoning_policy in receiver_reasoning.TYPED_POLICIES
            complete_request = reasoning_policy == receiver_reasoning.POLICY
            if checked_realization and not self.receiver_wire_basis(scope, source_path, digest, basis):
                continue
            exclusions = self.wire_exclusions(scope, source_path, digest, basis)
            if not _same(wire.get("exclusions", []), exclusions):
                continue
            version = self.typed_version(wire)
            rendering = wire.get("rendering", {})
            if not isinstance(rendering, dict):
                return None
            observer_path = scope / "observer" / "interface_observer.py"
            if version == receiver_ast.CURRENT_VERSION and observer_path in self.files:
                observer_source = (self.raw / observer_path).read_text()
                if (f'WRITER_CONTEXT_RECEIPT = "{receiver_communication.COMPLETE_REQUEST}"' in observer_source
                        and not complete_request):
                    return None
                feedback_policy = (receiver_communication.REPAIR_FEEDBACK if
                    f'REPAIR_FEEDBACK_RECEIPT = "{receiver_communication.REPAIR_FEEDBACK}"' in observer_source else None)
                if rendering.get("repair_feedback") != feedback_policy:
                    return None
            if complete_request:
                combined = next((item for item in build.get("attempts", ()) if item.get("number") == event["ordinal"]), {})
                if (rendering.get("complete_request") != receiver_communication.COMPLETE_REQUEST
                        or rendering.get("entering_source") != source_path.parent.relative_to(scope).as_posix()
                        or any(not _same(combined.get(key), row.get(key)) for key in (
                            "baseline", "wire_construction", "construction", "checked_refusals", "semantic_request",
                        ))
                        or not self.receiver_writer_input(scope, build)):
                    continue
            elif "complete_request" in rendering or "entering_source" in rendering:
                return None
            if rendering.get("checked_realization") != (
                receiver_communication.CHECKED_REALIZATION if checked_realization else None
            ):
                return None
            layout = wire.get("layout_policy")
            if layout not in (None, receiver_ast.PUBLIC_LAYOUT):
                return None
            try:
                plan = receiver_ast.plan(frame, source, {**route, "behavior_basis": basis} if route else None,
                                         basis, exclusions=exclusions, version=version,
                                         body_text=rendering.get("policy") != receiver_communication.CHECKED_REPAIR
                                         and not wire.get("scope_body_retry"),
                                         public_layout=layout is not None)
                if plan.get("layout_policy") != layout:
                    return None
                plan = self.typed_python_plan(scope, event, row, frame, source, plan, exclusions)
            except (KeyError, TypeError, ValueError, SyntaxError):
                return None
            if any(not _same(wire.get(k), plan.get(k)) for k in (
                "scope", "headers", "site", "source_sha256", "fixed_module_import",
            )):
                continue
            if versioned and not _same(wire.get("required_bodies", []), plan["required_bodies"]):
                continue
            expected_form = interface_budget.ast_form(
                site=plan["site"] is not None, scoped=route is not None, version=version,
            )
            if wire.get("form") == expected_form:
                expected_schema, schema_sha256 = plan["schema"], receiver_ast.schema_sha256
            elif wire.get("form") == expected_form.removesuffix("-v2") + "-v1":
                expected_schema = receiver_ast.archived_v1_schema(plan)
                schema_sha256 = receiver_ast.archived_v1_schema_sha256
            else:
                return None
            expected_digest = schema_sha256(expected_schema)
            if wire.get("schema_sha256") != expected_digest:
                return None
            identity = {key: plan[key] for key in ("source_sha256", "behavior_basis", "scope", "site")}
            natural = rendering.get("policy") == interface_calls.NATURAL_OPENING
            focused = rendering.get("policy") == receiver_communication.CHECKED_REPAIR
            opening = rendering.get("policy") == interface_calls.PUBLIC_OPENING
            public = opening or rendering.get("policy") == interface_calls.PUBLIC_WRITER
            if (rendering and not (natural or focused or public)
                    or public and version != receiver_ast.CURRENT_VERSION
                    or opening and (route is not None or not receiver_ast.python_surface(plan)
                                    or not plan["schema"]["helpers"])
                    or version == receiver_ast.CURRENT_VERSION and not rendering):
                return None
            intake = self.object(scope / "receiver_test_intake.json")
            native_ref = None
            if intake is not None:
                shape = self.receiver_native_test_authority(scope, build)
                measured = self.object(source_path.with_name("observations.json"))
                if (natural or focused or measured is None or wire.get("test_intake_basis") != intake["basis"]):
                    return None
                self.progress_workspace(build, source_path)
                native_ref = self.request_ref(event, receiver_test_intake.MESSAGE + json.dumps(
                    receiver_test_intake.guidance(intake, measured), ensure_ascii=False,
                ))
                if native_ref is None:
                    return None
                if warrant.get("type") == receiver_test_intake.TRIAL:
                    build_path = _native_path(build.get("artifacts", {}).get("build"))
                    anchor = self.receiver_absolute_anchor(scope, build, build_path, leaf)
                    if anchor is None:
                        return None
                    native_source = anchor / source_path.relative_to(scope)
                    trials = receiver_test_intake.contradicted(intake, measured, source, native_source, shape, basis)
                    if not any(_same(warrant, trial["warrant"]) and plan["scope"] == [trial["method"]] for trial in trials):
                        return None
                    if self.request_ref(event, receiver_test_intake.TRIAL_MESSAGE + json.dumps(
                        warrant, ensure_ascii=False,
                    )) != native_ref:
                        return None
            elif "test_intake_basis" in wire:
                return None
            if not (natural or focused or public) and self.request_ref(
                event, "AST construction identity:\n" + json.dumps(identity, ensure_ascii=False),
            ) is None:
                return None
            expected_projection = receiver_communication.exclusion_instruction(plan) if checked_realization else ""
            for ref in event["evidence"].get("request", []):
                request = self.object(Path(ref["artifact"])) or {}
                if checked_realization:
                    messages = request.get("messages", [])
                    if not messages or messages[-1].get("role") != "user":
                        continue
                    user = messages[-1]["content"]
                    if (expected_projection and not user.endswith("\n\n" + expected_projection)
                            or not expected_projection
                            and f"\n\n{receiver_communication.REALIZATION_HEADING}\nEditable " in user
                            or versioned and _reasoning_instruction(warrant) not in user):
                        continue
                response = request.get("response_format")
                wrapped = response.get("json_schema") if isinstance(response, dict) else None
                schema = request.get("format") or (wrapped.get("schema") if isinstance(wrapped, dict) else None)
                if complete_request and not self.receiver_response_format(request, receiver_ast.response_schema(plan)):
                    continue
                if natural:
                    if schema is None and self.natural_opening_wire(
                        scope, event, row, plan, build, source_path, source, request, Path(ref["artifact"]),
                    ):
                        return ref, source_path, source, digest
                    continue
                if focused:
                    if schema is None and self.focused_repair_wire(
                        scope, event, row, plan, build, source_path, source, request, Path(ref["artifact"]),
                    ):
                        return ref, source_path, source, digest
                    continue
                if public:
                    if complete_request:
                        if (self.complete_receiver_messages(scope, event, row, plan, build, source_path, source, request)
                                and self.rendering_request(row, request, Path(ref["artifact"]))):
                            return ref, source_path, source, digest
                        continue
                    body_plan = plan.get("body_plan")
                    system = interface_calls.scoped_body_instruction(body_plan) if body_plan else plan["instruction"]
                    if opening:
                        system = interface_calls.OPEN_CLASS_INSTRUCTION
                        excluded = interface_calls.checked_exclusion_text(plan)
                        if excluded and self.request_ref(event, "\n" + excluded + "\n") != ref:
                            continue
                    messages = request.get("messages", [])
                    if (schema != receiver_ast.response_schema(plan)
                            or not messages or messages[0] != {"role": "system", "content": system}
                            or not self.rendering_request(row, request, Path(ref["artifact"]))
                            or (native_ref is not None and native_ref != ref)
                            or self.request_ref(event, f"Current editable module:\n{source}\n\n") != ref):
                        continue
                    if plan["site"] is not None and self.request_ref(
                        event, "\nReplace this expression: " + ast.unparse(receiver_ast.site_incumbent(plan)) + "\n",
                    ) != ref:
                        continue
                    return ref, source_path, source, digest
                if ((schema is None if receiver_ast.python_surface(plan)
                     else schema == expected_schema and schema_sha256(schema) == expected_digest)
                        and (native_ref is None or native_ref == ref)
                        and (not (exclusions or version >= receiver_ast.LEAF_VERSION)
                             or self.request_ref(event, plan["instruction"]) == ref
                             or version == 5
                             and self.early_v5_instruction(scope, request, plan["instruction"])
                             or version == 6
                             and self.early_v6_instruction(scope, request, plan))
                        and self.request_ref(event, f"Current editable module:\n{source}\n\n") == ref):
                    return ref, source_path, source, digest
        return None

    def receiver_writer_input(self, scope, build):
        """Bind the normalized brief to its native intake and available CLI inputs."""
        spec = build["original"]
        brief = scope / "brief.json"
        if brief.as_posix() not in self.inventory or not _same(spec, self.load(self.raw / brief)):
            return False
        journal = scope.with_name(scope.name + ".invocations") if scope.name else Path(".invocations")
        for path in self.files:
            if path.parent.parent != journal or path.name != "invocation.json":
                continue
            receipt = self.object(path)
            if receipt.get("command") != "build" or receipt.get("status") != "exited":
                continue
            options = receipt["options"]
            captured = {item["field"]: item for item in receipt.get("inputs", ()) if item.get("status") == "captured"}
            frame = spec["interface"]
            expected = {"input": spec["prose"]} if options.get("path") else {}
            expected.update({field: frame[key] for field, key in (("interface", "source"), ("starter", "starter"))
                             if options.get(field)})
            for field, value in expected.items():
                item = captured.get(field)
                copied = path.parent / f"inputs/{field}"
                if (item is None or item.get("copy") != f"inputs/{field}" or not self.matches(copied, item["sha256"])
                        or (self.raw / copied).read_text() != value):
                    return False
            if not options.get("path") and "input" in captured:
                authored = self.object(path.parent / captured["input"]["copy"])
                if not isinstance(authored, dict) or any(
                    key not in spec or not _same(value, spec[key])
                    for key, value in authored.items() if key != "interface" or not options.get("interface")
                ):
                    return False
        return True

    @staticmethod
    def receiver_response_format(request, schema):
        """Require the complete response-format envelope for the actual transport."""
        if schema is None:
            return "format" not in request and "response_format" not in request
        if request.get("stream") is True:
            return "response_format" not in request and _same(request.get("format"), schema)
        return "format" not in request and _same(request.get("response_format"), {
            "type": "json_schema", "json_schema": {"name": "answer", "strict": True, "schema": schema},
        })

    def receiver_writer_opening(self, scope, semantics):
        from uroboros.harness import receiver_semantic

        keyed = self.object(scope / "receiver_keyed.json")
        links = self.object(scope / "receiver_keyed_obligations.json")
        view = None
        if keyed is not None and links is not None:
            view = {key: keyed[key] for key in ("authority", "basis", "relation", "laws", "selected", "comparisons")}
            view["observation_links"] = links
        opening = self.object(scope / "receiver_semantic_opening.json") or {}
        reviewed = None
        if opening.get("code") == "receiver_semantic:opening_ready":
            sealed = self.object(scope / "receiver_semantic.json")
            reviewed = receiver_semantic.opening_view(sealed["seated"], {**opening, "semantics": semantics})
        return view or reviewed, reviewed

    def complete_receiver_messages(self, scope, event, row, plan, build, source_path, source, request):
        """Regenerate the complete system and user messages from native inputs and checked receipts."""
        from uroboros.harness import (
            interface_build,
            interface_calls,
            interface_repair,
            interface_shape,
            interface_transition,
            receiver_semantic,
            receiver_specification,
            receiver_test_intake,
            state_contract,
        )

        spec = build["original"]
        digest, basis = plan["source_sha256"], plan["behavior_basis"]
        path = source_path.with_name("observations.json")
        measured = self.object(path)
        if measured is None:
            return False
        observer = build["observer_sha256"]
        policy = self.progress_policy(scope, build)
        self.progress_workspace(build, source_path)
        if policy is not None:
            contract, histories, observer, checked_basis = self.progress_histories(
                scope, build, policy, (source_path, path, measured), digest,
            )
            if basis != checked_basis:
                return False
        else:
            contract = self.object(scope / "receiver_contract.json")
            frame = spec["interface"]
            shape = interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"],
                                                      active=frame.get("methods"))
            proof = {}
            self.receiver_observer(proof, scope, build)
            if not proof or not _same(contract.get("interface"), shape):
                return False
            histories = self.reasoning_histories(scope, contract, (source_path, path, measured), digest, observer)
            if histories is None:
                return False
        initial = contract["semantics"]
        effects, _ = state_contract._effect_index(histories)
        semantics = {**initial, "histories": histories, "observable_effects": effects}
        shape = contract["interface"]
        whole = receiver_specification.measure(histories, measured, source_sha256=digest)
        prior = [self.object(scope / f"attempt_{number:02d}" / "decision.json") or {}
                 for number in range(1, event["ordinal"])]
        root = Path(row["directory"]).parent
        repair_feedback = bool(row["wire_construction"]["rendering"].get("repair_feedback"))
        preceding = (prior or [None])[-1]
        if repair_feedback and preceding and preceding.get("baseline") == digest:
            earlier_wire = preceding.get("wire_construction") or {}
            refused = preceding.get("construction_refusal") or preceding
            if earlier_wire.get("behavior_basis") == basis and interface_build.writer_import_feedback(refused):
                earlier = scope / f"attempt_{preceding['number']:02d}"
                event_before = {"ordinal": preceding["number"], "evidence": {
                    "request": [_ref(earlier / "request.json")], "reply": [_ref(earlier / "reply.txt")],
                }}
                decoded = self.typed_receiver_reply(scope, event_before, preceding)
                if decoded is None or any(not _same(decoded.get(key), refused.get(key)) for key in ("code", "reason")):
                    return False
        rejected = interface_build.writer_observed_trial(prior, digest, basis)
        if rejected is not None:
            trial_source = scope / f"attempt_{rejected['number']:02d}" / "candidate" / spec["path"]
            trial = self.object(trial_source.with_name("observations.json"))
            transition = rejected["transition"]
            self.progress_workspace(build, trial_source)
            if (trial is None or not self.matches(trial_source, rejected["candidate"])
                    or trial["code"] == "interface:observed"
                    and not interface_repair._exact_execution(trial, rejected["candidate"], histories, observer)
                    or not _same(transition, interface_transition.compare(
                        measured, trial, baseline=digest, candidate=rejected["candidate"],
                        basis=basis, candidate_basis=basis, scope=transition["scope"],
                    ))):
                return False
            trial_guide = self.object(trial_source.with_name("repair_guidance.json"))
            if trial_guide is not None and (trial_guide["source_sha256"] != rejected["candidate"]
                                            or Path(trial_guide["source_path"]) != root / trial_source.relative_to(scope)):
                return False
            rejected = rejected, trial, trial_guide
        guide = self.object(source_path.with_name("repair_guidance.json"))
        if guide is not None and (guide["source_sha256"] != digest
                                  or Path(guide["source_path"]) != root / source_path.relative_to(scope)):
            return False
        warrant = plan["warrant"]
        feedback = interface_build.writer_observation_feedback(
            semantics, measured, digest, basis, whole, run_root=root, guidance=guide, rejected=rejected, warrant=warrant,
            preceding=preceding, repair_feedback=repair_feedback,
        )
        active = interface_build._binding_witnesses(measured, semantics, digest, basis)
        probes = [probe for attempt in prior for probe in attempt.get("experiment", {}).get("probes", ())
                  if not probe.get("reused") and "transition" in probe]
        constraints = [item for item in interface_transition.Learning(probes).constraints(digest) if item["basis"] == basis]
        refusals = row.get("checked_refusals", [])
        if any(not any(_same(refusal, item.get("construction_refusal")) for item in prior) for refusal in refusals):
            return False
        opening, reviewed = self.receiver_writer_opening(scope, initial)
        intake = self.object(scope / "receiver_test_intake.json")
        native = receiver_test_intake.guidance(intake, measured) if intake is not None else None
        additional = interface_build.writer_additional(
            warrant, constraints, refusals, opening, reviewed, native, build["receiver_reasoning_policy"],
        )
        semantic_request = row.get("semantic_request")
        target = self.object(scope / "receiver_public_target_question.json")
        enrolled = None
        if target and semantic_request and semantic_request["code"] == "semantic_epoch:ready":
            [check] = target["checks"]
            probe = check["probe"]["id"]
            history = next((item for item in histories if receiver_semantic._is_probe(item)
                            and item["steps"][-1]["source"]["probe"] == probe), None)
            if history is not None:
                enrolled = receiver_semantic.enrolled_checks(history)
        if semantic_request and "enrolled_checks" in semantic_request and not _same(semantic_request["enrolled_checks"], enrolled):
            return False
        if enrolled is not None:
            semantic_request = {**semantic_request, "enrolled_checks": enrolled}
        draft = interface_build._message(
            spec, shape, semantics, source,
            feedback + interface_build._binding_feedback(active) + additional
            + interface_build._semantic_feedback(semantic_request),
            plan=plan,
        )
        route = row.get("construction")
        method = route.get("method") if route else None
        measure = (whole if method is None else receiver_specification.measure(
            histories, measured, source_sha256=digest, method=method,
        ))
        rendering = row["wire_construction"]["rendering"]["policy"]
        return request.get("messages") == interface_calls.writer_messages(
            draft, shape["class_name"], measure, route, plan, rendering=rendering,
            group=bool(route) and method is None, method=method,
        )

    def natural_opening_wire(self, scope, event, row, plan, build, source_path, source, request, request_path):
        """Regenerate the public opening from its exact entering source and observer."""
        from uroboros.harness import (
            interface_build,
            interface_calls,
            interface_repair,
            receiver_ast,
            receiver_communication,
            receiver_specification,
        )

        spec = build["original"]
        frame = spec["interface"]
        contract = self.object(scope / "receiver_contract.json") or {}
        shape, semantics = contract.get("interface"), contract.get("semantics")
        observation = self.object(source_path.with_name("observations.json"))
        guidance = self.object(source_path.with_name("repair_guidance.json"))
        if (not receiver_ast.python_surface(plan) or source_path.parent != scope / "baseline"
                or source != frame["starter"] or row.get("construction") is not None
                or row.get("opening_authority") is not None or row.get("checked_refusals")
                or plan.get("python_repair") or plan.get("exclusions") or plan.get("warrant")
                or shape is None or semantics is None or observation is None or guidance is None
                or frame.keys() & {"semantic", "derive_receiver_semantics", "state_bindings", "derive_state_bindings"}
                or not interface_repair._exact_execution(observation, plan["source_sha256"], semantics["histories"],
                                                          build["observer_sha256"])
                or not interface_calls.ordinary_opening_epoch(row.get("semantic_request"), observation, plan["source_sha256"])):
            return False
        if any((prior := self.object(scope / f"attempt_{number:02d}" / "decision.json")) is None
               or prior.get("code") != "interface:reply_incomplete"
               for number in range(1, event["ordinal"])):
            return False
        if policy := self.progress_policy(scope, build):
            _, histories, _, basis = self.progress_histories(
                scope, build, policy, (source_path, source_path.with_name("observations.json"), observation),
                plan["source_sha256"],
            )
            if not _same(histories, semantics["histories"]) or basis != plan["behavior_basis"]:
                return False
        measurement = receiver_specification.measure(semantics["histories"], observation, source_sha256=plan["source_sha256"])
        rendering = row["wire_construction"]["rendering"]
        root = None
        if rendering.get("diagnostics") == receiver_communication.RUN_RELATIVE:
            root = Path(row["directory"]).parent
            if Path(guidance.get("source_path", "")) != root / "baseline" / spec["path"]:
                return False
        elif "diagnostics" in rendering:
            return False
        messages = interface_build.natural_opening_messages(
            spec, shape, semantics, source, observation, measurement, guidance, run_root=root,
        )
        return (request.get("messages") == interface_calls.basis_message(messages, shape["class_name"], measurement)
                and self.rendering_request(row, request, request_path))

    def rendering_request(self, row, request, path):
        from uroboros.harness import interface_calls

        wire = row["wire_construction"]
        budget = self.object(path.with_name("budget.json")) or {}
        return (wire["rendering"]["request_sha256"] == interface_calls.request_sha256(request)
                and budget.get("write_budget", {}).get("form") == wire["form"]
                and (request.get("options") is None or request["options"] == budget.get("options")))

    def focused_repair_wire(self, scope, event, row, plan, build, source_path, source, request, path):
        """Reproduce the displayed delta from the earlier real reply and its checked basis."""
        from uroboros.harness import (
            interface_build,
            interface_calls,
            receiver_communication,
            receiver_specification,
            state_contract,
        )

        spec = build["original"]
        stated = row["wire_construction"]["rendering"].get("focus")
        if not isinstance(stated, dict):
            return False
        attempts = [self.object(scope / f"attempt_{n:02d}" / "decision.json") or {}
                    for n in range(1, event["ordinal"])]
        origin = interface_build._communication_origin(attempts)
        if (origin is None or origin.get("number") != stated.get("attempt") or plan.get("python_repair")
                or row.get("opening_authority") is not None or plan["site"] is not None
                or (row.get("semantic_request") or {}).get("construction_requirement")):
            return False
        directory = scope / f"attempt_{origin['number']:02d}"
        prior_request, prior_reply = directory / "request.json", directory / "reply.txt"
        if prior_request not in self.files or prior_reply not in self.files:
            return False
        predecessor = {"ordinal": origin["number"],
                       "evidence": {"request": [_ref(prior_request)], "reply": [_ref(prior_reply)]}}
        prior_issued = self.receiver_writer_requests.get((scope, origin["number"]))
        if prior_issued is not None and prior_issued[1] != source_path:
            return False
        decoded = self.typed_receiver_reply(scope, predecessor, origin, allowed_sources={source_path},
                                            issued=prior_issued)
        if decoded is None:
            return False
        observation = source_path.with_name("observations.json")
        measured = self.object(observation)
        policy = self.progress_policy(scope, build)
        if measured is None or policy is None:
            return False
        contract, histories, observer, basis = self.progress_histories(
            scope, build, policy, (source_path, observation, measured), plan["source_sha256"],
        )
        if basis != plan["behavior_basis"]:
            return False
        rejected = None
        if origin.get("code") == "construction:no_op":
            if decoded["code"] != origin["code"] or decoded.get("proposal_sha256") != stated.get("no_op_ast_sha256"):
                return False
        else:
            candidate = directory / "candidate" / spec["path"]
            after = self.object(candidate.with_name("observations.json"))
            if after is None or decoded.get("source") is None or not self.matches(candidate, origin.get("candidate")):
                return False
            rejected_source = (self.raw / candidate).read_text(encoding="utf-8")
            if decoded["source"] != rejected_source:
                return False
            rejected = rejected_source, after
        route = row["construction"]
        computed = receiver_communication.project(source, histories, measured, observer, basis, route, origin,
                                                  rejected=rejected)
        if computed is None or not _same(computed, stated):
            return False
        shape = contract["interface"]
        effects, _ = state_contract._effect_index(histories)
        semantics = {**contract["semantics"], "histories": histories, "observable_effects": effects}
        messages = interface_build.focused_repair_messages(
            spec, shape, semantics, source, computed,
            plan=plan if row["wire_construction"]["rendering"].get("complete_request") else None,
        )
        measurement = receiver_specification.measure(
            histories, measured, source_sha256=plan["source_sha256"], method=route.get("method"),
        )
        scoped = interface_calls.scoped_repair_messages(messages, shape["class_name"], plan, measurement)
        return (request.get("messages") == receiver_communication.with_exclusions(scoped, plan)
                and self.rendering_request(row, request, path))

    def typed_python_plan(self, scope, event, row, frame, source, plan, exclusions):
        """Rebuild a narrowed wire from the actual prior proposal and refusal."""
        from uroboros.harness import receiver_ast

        wire = row["wire_construction"]
        if retry := wire.get("scope_body_retry"):
            return self.scoped_receiver_body_retry(scope, event, row, frame, source, plan, retry)
        repair = wire.get("python_repair")
        if repair is None:
            return plan
        ordinal = repair["attempt"]
        if type(ordinal) is not int or not 0 < ordinal < event["ordinal"]:
            raise ValueError("The retained proposal must identify an earlier attempt.")
        directory = scope / f"attempt_{ordinal:02d}"
        prior = self.object(directory / "decision.json")
        build = self.object(scope / "build.json") or {}
        combined = next((item for item in build.get("attempts", []) if item.get("number") == ordinal), {})
        prior_wire = prior.get("wire_construction", {}) if prior else {}
        reply = directory / "reply.txt"
        request = directory / "request.json"
        if (reply not in self.files or request not in self.files or not prior
                or prior_wire.get("python_repair") or prior.get("next_action") != "revise_unresolved_python_methods"
                or prior.get("behavioral_observation", ...) is not None
                or not _same(repair, prior.get("python_repair")) or not _same(repair, combined.get("python_repair"))
                or not _same(row.get("construction"), prior.get("construction"))
                or not _same(prior_wire.get("exclusions", []), exclusions)):
            raise ValueError("The retained proposal has no checked prior construction.")
        original = {"ordinal": ordinal, "evidence": {"request": [_ref(request)]}}
        issued = self.typed_request(scope, original, prior)
        if issued is None or issued[2] != source:
            raise ValueError("The narrowed reply is for a different retained source.")
        raw = (self.raw / reply).read_bytes().decode("utf-8")
        patch = receiver_ast.decode(frame, source, raw, plan, basis=plan["behavior_basis"])
        refusal = prior.get("construction_refusal", {})
        if (patch["outcome"] != "refused" or prior.get("code") != patch["code"]
                or any(not _same(refusal.get(key), patch.get(key)) for key in ("code", "site", "proposal_sha256"))
                or not _same(repair, receiver_ast.python_repair(frame, source, raw, plan, patch, ordinal))):
            raise ValueError("The retained proposal does not reproduce its checked refusal and siblings.")
        return receiver_ast.continue_python(plan, repair)

    def scoped_receiver_body_retry(self, scope, event, row, frame, source, plan, retry):
        """Recheck the preceding refusal before changing to the scoped body language."""
        from uroboros.harness import receiver_ast

        build = self.object(scope / "build.json") or {}
        ordinal = retry.get("attempt")
        if (build.get("receiver_scope_projection") != receiver_ast.SCOPE_PROJECTION
                or type(ordinal) is not int or not 0 < ordinal < event["ordinal"]):
            raise ValueError("A scoped body retry requires an earlier native scope refusal.")
        directory = scope / f"attempt_{ordinal:02d}"
        prior = self.object(directory / "decision.json") or {}
        request, reply = directory / "request.json", directory / "reply.txt"
        if (request not in self.files or reply not in self.files
                or prior.get("next_action") != "construct_scoped_body_after_refusal"
                or prior.get("behavioral_observation", ...) is not None
                or not _same(prior.get("construction"), row.get("construction"))):
            raise ValueError("The scoped body retry has no checked prior construction.")
        prior_event = {"ordinal": ordinal, "evidence": {"request": [_ref(request)]}}
        issued = self.typed_request(scope, prior_event, prior)
        raw = (self.raw / reply).read_bytes().decode("utf-8")
        patch = receiver_ast.decode(frame, source, raw, plan, basis=plan["behavior_basis"])
        refusal = prior.get("construction_refusal", {})
        if (issued is None or issued[2] != source
                or any(not _same(refusal.get(key), value) for key, value in patch.items() if key != "outcome")
                or not _same(retry, receiver_ast.scope_body_retry(plan, patch, ordinal))
                or receiver_ast.project_scope(frame, source, raw, plan, patch) is not None):
            raise ValueError("The issued body retry does not reproduce its original refusal.")
        shape = self.object(scope / "receiver_contract.json")["interface"]
        changed = receiver_ast.scoped_body_plan(source, shape["class_name"], plan, retry)
        if changed is None:
            raise ValueError("The body retry extends beyond the admitted receiver grammar.")
        return changed

    def early_v5_instruction(self, scope, request, instruction):
        """Match the exact earlier system message only on the recorded installed study."""
        from uroboros.harness import receiver_constituents

        current = receiver_constituents.INSTRUCTION
        if current not in instruction:
            return False
        study = self.object(scope.parent / "study.json") or {}
        conditions = study.get("conditions")
        if (study.get("format") != "uroboros-study/1" or not isinstance(conditions, dict)
                or conditions.get("uroboros_source_sha256") != _EARLY_V5_PACKAGE):
            return False
        if self.provenance != scope.parent / "invocation.json":
            return False
        # Provenance is deliberately outside the evidence index. This read
        # identifies the issuer and never projects the invocation as evidence.
        invocation = self.load(self.raw / self.provenance)
        if not isinstance(invocation, dict) or invocation.get("study_conditions") != "study.json":
            return False
        try:
            if any(invocation[endpoint]["packages"]["uroboros"]["python_source_sha256"] != _EARLY_V5_PACKAGE
                   for endpoint in ("basis_before", "basis_after")):
                return False
        except (KeyError, TypeError):
            return False
        messages = request.get("messages", [])
        if not isinstance(messages, list):
            return False
        system = [item.get("content") for item in messages if isinstance(item, dict) and item.get("role") == "system"]
        return system == [instruction.replace(current, _EARLY_V5_INSTRUCTION, 1)]

    def captured_package(self, scope):
        """Identify the archived issuer from its stable before/after inventory."""
        if self.provenance != scope.parent / "invocation.json":
            return None
        invocation = self.load(self.raw / self.provenance)
        try:
            before, after = (invocation[key]["packages"]["uroboros"]["python_source_sha256"]
                             for key in ("basis_before", "basis_after"))
            return before if type(before) is str and before == after else None
        except (KeyError, TypeError):
            return None

    def early_v6_instruction(self, scope, request, plan):
        if self.captured_package(scope) != _PYTHON_V6_INITIALIZER_INSTRUCTION:
            return False
        messages = request.get("messages", [])
        system = [item.get("content") for item in messages if isinstance(item, dict) and item.get("role") == "system"]
        instruction = plan["instruction"].replace(
            "Keep the declared parameter names and signatures.",
            "Include __init__ if needed and keep the declared parameter names and signatures.", 1,
        ).replace(" Define only these methods: " + ", ".join(plan["scope"]) + ".", "", 1)
        return system == [instruction]

    @staticmethod
    def typed_version(wire):
        from uroboros.harness import receiver_ast

        form = wire.get("form")
        if isinstance(form, str):
            for version in (*receiver_ast.RECORDED_VERSIONS, receiver_ast.CURRENT_VERSION):
                if form.endswith(f"-v{version}"):
                    return version
        return receiver_ast.ARCHIVED_VERSION

    def prior_receiver_source(self, scope, event, source):
        parts = source.relative_to(scope).parts
        if _ATTEMPT.fullmatch(parts[0]):
            return int(parts[0].rsplit("_", 1)[1]) < event["ordinal"]
        if _RANK.fullmatch(parts[0]):
            return int(parts[0].rsplit("_", 1)[1]) <= event["ordinal"]
        return True

    def receiver_wire_basis(self, scope, source_path, source, basis):
        """Bind live construction to its measured basis before filtering exclusions."""
        runtime = self.object(source_path.with_name("observations.json"))
        if runtime is None:
            return False
        execution = runtime.get("semantic_execution")
        if execution is not None:
            return execution.get("source") == source and execution.get("behavior_basis") == basis
        observation = _digest(runtime)
        return all(
            item["context"]["behavior_basis"] == basis
            for item in self.receiver_propagation.get(scope, {}).get("exclusions", {}).values()
            if item["source_sha256"] == source and item["baseline_observation"] == observation
        )

    def wire_exclusions(self, scope, source_path, source, basis):
        runtime = self.object(source_path.with_name("observations.json"))
        observation = _digest(runtime) if runtime is not None else None
        return [
            {"id": key, **item}
            for key, item in self.receiver_propagation.get(scope, {}).get("exclusions", {}).items()
            if (item["source_sha256"] == source and item["context"]["behavior_basis"] == basis
                and item["baseline_observation"] == observation)
        ]

    def typed_receiver_reply(self, scope, event, row, *, allowed_sources=None, issued=None):
        from uroboros.harness import receiver_ast, receiver_communication

        issued = issued or self.typed_request(scope, event, row, allowed_sources=allowed_sources)
        replies = event["evidence"].get("reply", [])
        if issued is None or len(replies) != 1:
            return None
        reply = Path(replies[0]["artifact"])
        if reply.parent != Path(issued[0]["artifact"]).parent or reply.name != "reply.txt":
            return None
        frame = self.object(scope / "build.json")["original"]["interface"]
        wire, route = row["wire_construction"], row.get("construction")
        basis = wire["behavior_basis"]
        plan = receiver_ast.plan(frame, issued[2], {**route, "behavior_basis": basis} if route else None,
                                 basis, exclusions=wire.get("exclusions", []), version=self.typed_version(wire),
                                 body_text=wire.get("rendering", {}).get("policy") !=
                                 receiver_communication.CHECKED_REPAIR and not wire.get("scope_body_retry"),
                                 public_layout=wire.get("layout_policy") is not None)
        plan = self.typed_python_plan(scope, event, row, frame, issued[2], plan, wire.get("exclusions", []))
        if "scope_projection" in row:
            raw = (self.raw / reply).read_bytes().decode("utf-8")
            original = receiver_ast.decode(frame, issued[2], raw, plan, basis=basis)
            isolated = receiver_ast.project_scope(frame, issued[2], raw, plan, original)
            projected = reply.with_name("scope_projection.py")
            if (isolated is None or projected not in self.files or not _same(isolated[2], row["scope_projection"])
                    or (self.raw / projected).read_text() != isolated[1]):
                return None
            return isolated[0]
        if "inline_normalization" in row:
            raw = (self.raw / reply).read_bytes().decode("utf-8")
            result = receiver_ast.recover_inline(frame, issued[2], raw, plan, basis=basis)
            normalized = reply.with_name("normalized_reply.json")
            if result is None:
                return None
            receipt = result[2]
            if self.captured_package(scope) in _V5_TRAILING_REFUSAL_DIGEST:
                original = receipt["original_refusal"]
                receipt = {**receipt, "original_refusal": {
                    **{key: value for key, value in original.items() if key != "proposal_sha256"},
                    "proposal_sha256": original["proposal_sha256"],
                }}
            if (normalized not in self.files or not _same(row["inline_normalization"], receipt)
                    or (self.raw / normalized).read_bytes().decode("utf-8") != result[1]):
                return None
            return result[0]
        return receiver_ast.decode(frame, issued[2], (self.raw / reply).read_text(), plan, basis=basis)

    def verify_scope_projection(self, scope, event, path, base, row, issued):
        """Recheck the refused reply, isolated assembly and distinct observed candidate."""
        from uroboros.harness import interface_repair, receiver_ast

        build = self.object(scope / "build.json") or {}
        summary = next((item for item in build.get("attempts", ()) if item.get("number") == event["ordinal"]), {})
        native, combined = row.get("scope_projection"), summary.get("scope_projection")
        directory = scope / f"attempt_{event['ordinal']:02d}"
        projected = directory / "scope_projection.py"
        if native is None and combined is None and projected not in self.files:
            if build.get("receiver_scope_projection") == receiver_ast.SCOPE_PROJECTION and row.get("candidate") and issued:
                decoded = self.typed_receiver_reply(scope, event, row, issued=issued)
                if decoded is None or decoded.get("code") == "construction:scope":
                    raise ValueError(f"Receiver scope refusal has no checked projection: {path}")
            return
        if (build.get("receiver_scope_projection") != receiver_ast.SCOPE_PROJECTION
                or native is None or not _same(native, combined) or issued is None or row.get("construction_refusal")):
            raise ValueError(f"Unbound receiver scope projection: {path}")
        decoded = self.typed_receiver_reply(scope, event, row, issued=issued)
        candidate = directory / "candidate" / build["original"]["path"]
        measurement_path = candidate.with_name("observations.json")
        measured = self.object(measurement_path)
        if (decoded is None or decoded["outcome"] != "written" or decoded["methods"] != row.get("methods")
                or native["candidate_sha256"] != row.get("candidate") or not self.matches(candidate, row["candidate"])
                or not self.matches(candidate, hashlib.sha256(decoded["source"].encode()).hexdigest())
                or measured is None or native["original_behavioral_observation"] is not None):
            raise ValueError(f"Receiver scope projection differs from the observed candidate: {path}")
        contract = self.object(scope / "receiver_contract.json")
        observer = build["observer_sha256"]
        histories = self.reasoning_histories(
            scope, contract, (candidate, measurement_path, measured), row["candidate"], observer,
        )
        if measured["code"] == "interface:observed" and (
            histories is None or not interface_repair._exact_execution(measured, row["candidate"], histories, observer)
        ):
            raise ValueError(f"Receiver scope projection has no exact execution receipt: {path}")
        evidence = event["evidence"]
        evidence["scope_projection"] = [_ref(path, base + "/scope_projection")]
        evidence["projected_reply"] = [_ref(projected)]

    def verify_inline_attempt(self, scope, event, path, base, row):
        """Check both normalization copies against the actual original and normalized replies."""
        build = self.object(scope / "build.json") or {}
        summary = next((item for item in build.get("attempts", ()) if item.get("number") == event["ordinal"]), {})
        native, combined = row.get("inline_normalization"), summary.get("inline_normalization")
        directory = scope / f"attempt_{event['ordinal']:02d}"
        normalized = directory / "normalized_reply.json"
        if native is None and combined is None and normalized not in self.files:
            return
        patch = self.typed_receiver_reply(scope, event, row)
        if not (native is not None and _same(native, combined) and patch is not None):
            raise ValueError(f"Unbound inline normalization: {path}")
        if patch["outcome"] == "written":
            source = directory / "candidate" / build["original"]["path"]
            digest = hashlib.sha256(patch["source"].encode()).hexdigest()
            if row.get("candidate") != digest or not self.matches(source, digest):
                raise ValueError(f"Inline normalization differs from the observed candidate: {path}")
        elif row.get("code") != patch["code"] or row.get("behavioral_observation", ...) is not None:
            raise ValueError(f"Inline normalization differs from the checked refusal: {path}")
        event["evidence"]["inline_normalization"] = [_ref(path, base + "/inline_normalization")]
        event["evidence"]["normalized_reply"] = [_ref(normalized)]

    def typed_sources(self, scope, leaf, digest):
        for path in self.files:
            if (path.name == leaf and path.is_relative_to(scope) and self.receiver_folder(scope, path.parent)
                    and self.matches(path, digest)):
                yield path, digest

    def typed_refusal_successor(self, scope, event, row, child, refusal):
        prior, wire = row.get("wire_construction"), child.get("wire_construction")
        if not isinstance(prior, dict) or not isinstance(wire, dict):
            return None
        if (refusal.get("attempt") != row.get("number") or refusal.get("code") != row.get("code")
                or any(not _same(refusal.get(a), prior.get(b)) for a, b in (
                    ("source_sha256", "source_sha256"), ("behavior_basis", "behavior_basis"),
                    ("scope", "scope"), ("slot", "site"), ("schema_sha256", "schema_sha256"),
                )) or wire.get("behavior_basis") != prior.get("behavior_basis")):
            return None
        move = row.get("repair_move", {})
        action = row.get("next_action")
        if action in {"revise_typed_fill", "revise_without_checked_rejected_ast"}:
            if ({k: v for k, v in prior.items() if k != "rendering"}
                    != {k: v for k, v in wire.items() if k != "rendering"}):
                return None
        elif action == "revise_unresolved_python_methods":
            if not _same(row.get("python_repair"), wire.get("python_repair")):
                return None
        elif action == "construct_scoped_body_after_refusal":
            retry = wire.get("scope_body_retry", {})
            if retry.get("attempt") != row.get("number") or retry.get("proposal_sha256") != refusal.get("proposal_sha256"):
                return None
        elif action == "reissue_broad_with_checked_exclusions":
            if (refusal.get("code") != "construction:checked_rejected_ast" or child.get("construction") is not None
                    or not _same(wire.get("exclusions"), prior.get("exclusions"))):
                return None
        elif action == "construct_scoped_repair":
            if (move.get("scope") != wire.get("scope") or move.get("basis") != wire.get("behavior_basis")
                    or move.get("source_sha256") != wire.get("source_sha256")
                    or move.get("warrant") != child.get("construction", {}).get("warrant")):
                return None
        elif action == "construct_module_binding":
            binding_refusal = row.get("binding_refusal")
            warrant = row.get("construction_move", {})
            if (not isinstance(binding_refusal, dict) or warrant.get("type") != "checked_construction_form"
                    or not _same(binding_refusal, warrant.get("refusal"))
                    or not _same(warrant, child.get("construction", {}).get("warrant"))
                    or not _same(warrant.get("binding"), wire.get("fixed_module_import"))
                    or not _same(refusal.get("site"), binding_refusal.get("site"))
                    or refusal.get("source_sha256") != binding_refusal.get("source_sha256")
                    or refusal.get("behavior_basis") != binding_refusal.get("basis")
                    or not self.typed_request(scope, event, child)):
                return None
        else:
            return None
        if (not any(_same(refusal, item) for item in child.get("checked_refusals", []))
                or not (issued := self.typed_request(scope, event, child))):
            return None
        focus = wire.get("rendering", {}).get("focus", {})
        if refusal["code"] == "construction:no_op" and focus.get("attempt") == row["number"]:
            return issued[0]
        return issued[0] if self.request_ref(event, json.dumps(refusal, ensure_ascii=False)) == issued[0] else None

    def typed_binding(self, scope, event, row, warrant, issued):
        from uroboros.harness import interface_shape, receiver_ast

        wire = row["wire_construction"]
        if (warrant.get("type") != "checked_binding_prerequisite" or warrant.get("source_sha256") != issued[3]
                or warrant.get("behavior_basis") != wire.get("behavior_basis")
                or warrant.get("slot") != wire.get("site") or wire.get("scope") != [warrant.get("method")]):
            return False
        for source_path, _ in self.typed_sources(scope, issued[1].name, issued[3]):
            observed = self.object(source_path.parent / "observations.json") or {}
            execution = observed.get("receiver_execution", {})
            if (execution.get("source_sha256") != issued[3]
                    or execution.get("observer_sha256") != warrant.get("observer_sha256")):
                continue
            for point in observed.get("rows", []):
                if (point.get("id") != warrant.get("row") or point.get("status") != "contradicted"
                        or point.get("undefined_load") != warrant.get("site") or point.get("observed") != {"raises": "NameError"}
                        or hashlib.sha256(json.dumps(point, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
                        != warrant.get("observation_sha256")):
                    continue
                try:
                    _, cls = interface_shape._module(issued[2])
                    fn = interface_shape._members(cls, interface=False)[warrant["method"]]
                    actual = receiver_ast.binding_slot(fn.body, warrant["site"])
                except (KeyError, ValueError, SyntaxError, interface_shape._Refusal):
                    continue
                if actual and actual == wire["site"]:
                    return self.request_ref(event, json.dumps(warrant, ensure_ascii=False)) == issued[0]
        return False

    def typed_trial(self, scope, event, events, path, base, row):
        from uroboros.harness import receiver_ast

        trial = row.get("prerequisite_trial")
        if (not isinstance(trial, dict) or trial.get("standing") != "checked_trial_only"
                or row.get("next_action") != "continue_binding_trial" or row.get("selected") is not False
                or row.get("gained") != [] or row.get("lost") != []
                or trial.get("before") != row.get("baseline") or trial.get("after") != row.get("candidate")):
            return
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        if following is None:
            return
        wire = row.get("wire_construction", {})
        edit = trial.get("binding_edit")
        if self.typed_version(wire) >= receiver_ast.OPCODE_VERSION:
            filled = self.typed_receiver_reply(scope, event, row)
            prior = self.typed_request(scope, event, row)
            if (not prior or not filled or filled.get("outcome") != "written"
                    or not _same(filled.get("binding_edit"), edit)
                    or hashlib.sha256(filled["source"].encode()).hexdigest() != trial["after"]):
                return
        elif edit is not None:
            return
        for _, _, child in self.attempt_receipts(following):
            warrant = child.get("construction", {}).get("warrant", {})
            if (child.get("behavioral_incumbent") != trial.get("behavioral_incumbent")
                    or child.get("baseline") != trial.get("after") or warrant.get("trial") != trial
                    or trial.get("next_slot") != warrant.get("slot") or trial.get("protected") != warrant.get("protected")
                    or trial.get("observation_sha256") != warrant.get("observation_sha256")
                    or trial.get("behavior_basis") != warrant.get("behavior_basis")
                    or not (issued := self.typed_request(scope, following, child))
                    or not self.typed_binding(scope, following, child, warrant, issued)):
                continue
            if edit is not None and not receiver_ast.disjoint_binding_trial(
                prior[2], filled["source"], row["construction"]["warrant"], warrant, edit,
            ):
                continue
            event["evidence"]["prerequisite_trial"] = [_ref(path, base + "/prerequisite_trial")]
            event["evidence"]["next_request"] = [issued[0]]

    def obstruction_row(self, row, warrant, build, folder, source_name):
        """Bind the failed call to its non-selected trial and public prefix."""
        trial, followup = warrant.get("trial"), row.get("binding_followup")
        transition = row.get("transition")
        previous = row.get("construction", {}).get("warrant", {})
        if not (all(isinstance(item, dict) for item in (trial, followup, transition, previous))
                and trial.get("standing") == "checked_trial_only" and trial.get("adopted") is False
                and row.get("selected") is False and row.get("gained") == row.get("lost") == []
                and previous.get("type") == "checked_binding_prerequisite"
                and trial.get("old_slot") == previous.get("slot") and trial.get("old_site") == previous.get("site")
                and followup.get("execution") == "different_exception"
                and followup.get("after") == warrant.get("observed") == {"raises": "TypeError"}
                and followup.get("effect", {}).get("status") == "contradicted"
                and all(_same(followup.get(k), warrant.get(k)) for k in ("row", "behavior_basis", "observer_sha256"))
                and all(_same(previous.get(k), warrant.get(k)) for k in (
                    "row", "method", "construct", "prefix", "protected", "expected",
                ))
                and row.get("baseline") == trial.get("base_source_sha256") == followup.get("before_source_sha256")
                == transition.get("baseline") == previous.get("source_sha256")
                and row.get("candidate") == trial.get("source_sha256") == followup.get("source_sha256")
                == transition.get("candidate")
                and transition.get("basis") == transition.get("candidate_basis") == warrant.get("behavior_basis")):
            return None
        candidate = folder / "candidate" / source_name
        runtime_path = candidate.with_name("observations.json")
        runtime = self.object(runtime_path) or {}
        execution = runtime.get("receiver_execution", {})
        proof, blocked = warrant.get("proof", {}), warrant.get("blocked_call", {})
        module = proof.get("module") if isinstance(proof, dict) else None
        if not (_leaf(module) and isinstance(blocked, dict) and isinstance(execution, dict)):
            return None
        support = module + ".py"
        if not (self.matches(candidate, trial["source_sha256"]) and runtime.get("code") == "interface:observed"
                and self.matches(candidate.with_name(support), proof.get("support_sha256"))
                and execution.get("source_sha256") == trial["source_sha256"]
                and execution.get("observer_sha256") == warrant["observer_sha256"] == build.get("observer_sha256")
                and transition.get("candidate_observation") == _digest(runtime)):
            return None
        prefix, points = warrant.get("prefix"), runtime.get("rows")
        if not (isinstance(prefix, list) and prefix and isinstance(points, list)
                and all(isinstance(point, dict) for point in points)):
            return None
        public = {point.get("id"): (i, point) for i, point in enumerate(points)}
        history, _, step = warrant["row"].rpartition(":")
        if (len(public) != len(points) or step != str(len(prefix) - 1)
                or any(public.get(f"{history}:{i}", (None, {}))[1].get("step") != call
                       or public.get(f"{history}:{i}", (None, {}))[1].get("prefix_length") != i + 1
                       for i, call in enumerate(prefix))
                or any(public.get(key, (None, {}))[1].get("status") != "passed" for key in warrant["protected"])):
            return None
        i, point = public[warrant["row"]]
        call = point.get("failed_call", {})
        directory = _native_path(row.get("directory"))
        if (point.get("status") == "contradicted" and point.get("observed") == warrant["observed"]
                and point["step"].get("expect") == warrant.get("expected") != warrant["observed"]
                and _digest(point) == trial.get("observation_sha256")
                and call.get("exception") == "TypeError" and call.get("opname") == blocked.get("opname") == "CALL"
                and call.get("qualname") == f"{warrant['class_name']}.{warrant['method']}"
                and directory is not None and directory.name == folder.name
                and _native_path(call.get("path")) == directory / "candidate" / source_name
                and all(call.get(k) == blocked.get("span", {}).get(k) for k in (
                    "line", "column", "end_line", "end_column",
                ))):
            return _ref(runtime_path, f"/rows/{i}")
        return None

    def typed_call_obstruction(self, scope, event, events, path, base, row):
        move = row.get("repair_move")
        warrant = move.get("warrant") if isinstance(move, dict) else None
        if not (row.get("next_action") == "construct_scoped_repair" and isinstance(warrant, dict)
                and warrant.get("type") == "checked_call_obstruction" and warrant.get("behavior_authority") is False
                and move.get("scope") == [warrant.get("method")] and move.get("basis") == warrant.get("behavior_basis")
                and move.get("source_sha256") == warrant.get("source_sha256")):
            return
        build = self.object(scope / "build.json") or {}
        source_name = build.get("original", {}).get("path")
        if not _leaf(source_name):
            return
        folder = scope / f"attempt_{event['ordinal']:02d}"
        point = self.obstruction_row(row, warrant, build, folder, source_name)
        proof = {}
        self.receiver_observer(proof, scope, build)
        if point is None or "observer" not in proof:
            return
        evidence = event["evidence"]
        evidence["repair_move"] = [_ref(path, base + "/repair_move")]
        evidence["obstruction_observation"] = [point]
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        if following is None:
            return
        retained = {scope / "baseline" / source_name}
        for (name, kind, n), earlier in events.items():
            if name == scope.as_posix() and kind == "receiver_attempt" and n < event["ordinal"]:
                retained.update(Path(ref["artifact"]) for ref in earlier["evidence"].get("selected_source", []))
        source = warrant["source_sha256"]
        if source != row.get("behavioral_incumbent", row.get("baseline")):
            return
        for child_path, child_base, child in self.attempt_receipts(following):
            construction, wire = child.get("construction", {}), child.get("wire_construction", {})
            if not (_same(construction.get("warrant"), warrant) and child.get("baseline") == source
                    and wire.get("scope") == move["scope"] and wire.get("behavior_basis") == move["basis"]
                    and wire.get("site") is None
                    and (issued := self.typed_request(scope, following, child, allowed_sources=retained))
                    and self.request_ref(following, json.dumps(warrant, ensure_ascii=False)) == issued[0]):
                continue
            evidence["next_request"] = [issued[0]]
            following["evidence"]["construction_warrant"] = [_ref(child_path, child_base + "/construction/warrant")]

    def reasoning_measurement(self, scope, evidence, role, leaf, native_root, source, observation):
        sources = evidence.get(role + "_source", [])
        measurements = evidence.get(role + "_observation", [])
        if len(sources) != 1 or len(measurements) != 1:
            return None
        selected, measured = (Path(refs[0]["artifact"]) for refs in (sources, measurements))
        if (not selected.is_relative_to(scope) or selected.name != leaf
                or measured != selected.with_name("observations.json") or not self.matches(selected, source)):
            return None
        runtime = self.object(measured)
        if runtime is not None and _digest(runtime) == observation:
            return selected, measured, runtime, (native_root / selected.relative_to(scope)).as_posix()
        return None

    def reasoning_points(self, findings, active, trial, histories):
        from uroboros.harness import (
            interface_repair,
            interface_shape,
            receiver_reasoning,
        )

        refs = []
        for finding in findings:
            observers, member_site = (), None
            match finding:
                case {"kind": "state_collision", "producer_no_op": producer, "obligations": [left, right]}:
                    source, points, observers = active, (producer, left, right), (left, right)
                case {"kind": "missing_receiver_member", "case": point, "site": site} if active != trial:
                    if site.get("path") != trial[3]:
                        return []
                    source, points, member_site = trial, (point,), site
                case _:
                    return []
            selected, measurement, runtime, native_source = source
            indexed = {point["id"]: n for n, point in enumerate(runtime["rows"])}
            measured = []
            for point in points:
                joined = interface_repair._prefix_row(runtime, point["row"], histories)
                if joined is None:
                    return []
                observed, construct, prefix = joined
                if not _same(point, {"row": observed["id"], "observation_sha256": _digest(observed),
                                     "construct": construct, "prefix": prefix, "observed": observed["observed"],
                                     "expected": prefix[-1].get("expect")}):
                    return []
                if point in observers and observed.get("method_position", {}).get("path") != native_source:
                    return []
                if member_site is not None and not _same(observed.get("missing_receiver_member"), member_site):
                    return []
                measured.append(observed)
                refs.append(_ref(measurement, f"/rows/{indexed[observed['id']]}"))
            if observers:
                producer, before, after = measured
                state = finding["projection"]["digests"]
                if (not _same(producer.get("scalar_state"), {"before": state, "after": state})
                        or any(not _same(row.get("scalar_state", {}).get("before"), state) for row in (before, after))):
                    return []
                try:
                    _, cls = interface_shape._module((self.raw / selected).read_text())
                    method = interface_shape._members(cls, interface=False).get(finding["producer"])
                except (OSError, interface_shape._Refusal):
                    return []
                if (method is None or producer["step"]["method"] != method.name
                        or (proof := receiver_reasoning.producer_proof(
                            method, cls.name, native_source, producer.get("method_position"),
                        )) is None or not _same(proof, finding.get("producer_proof"))):
                    return []
        return refs

    def reasoning_basis(self, scope, event, row, warrant, *, historical=False, probe=None):
        from uroboros.harness import (
            interface_repair,
            interface_transition,
            receiver_ast,
        )

        build = self.object(scope / "build.json") or {}
        leaf = build.get("original", {}).get("path")
        native = _native_path(row.get("directory"))
        transition = row.get("transition", {})
        evidence = dict(event["evidence"])
        if not (_leaf(leaf) and native is not None and native.name == f"attempt_{event['ordinal']:02d}"
                and warrant.get("candidate_adopted") is row.get("selected")
                and type(row.get("selected")) is bool and warrant.get("behavior_basis") == transition.get("basis")):
            return None
        if not _same(warrant["transition"], {key: transition[key] for key in (
            "baseline", "candidate", "basis", "baseline_observation", "candidate_observation", "gained", "lost", "code",
        )}):
            return None
        candidate_role = probe[0] if probe else "candidate"
        baseline, candidate = (
            self.reasoning_measurement(scope, evidence, artifact, leaf, native.parent,
                                       row[role], transition[role + "_observation"])
            for role, artifact in (("baseline", "baseline"), ("candidate", candidate_role))
        )
        if baseline is None or candidate is None or candidate[0] != scope / native.name / candidate_role / leaf:
            return None
        active = candidate if row["selected"] else baseline
        rejected_ast = None if row["selected"] else receiver_ast.source_ast_sha256((self.raw / candidate[0]).read_text())
        role = "candidate" if row["selected"] else "baseline"
        if ((not historical and evidence.get("selected_source") != [_ref(active[0])])
                or warrant["source_sha256"] != row[role]
                or warrant["observation_sha256"] != transition[role + "_observation"]
                or ("propagation" not in warrant and warrant["rejected_ast_sha256"] != rejected_ast)
                or warrant["protected"] != sorted(r["id"] for r in active[2]["rows"] if r["status"] == "passed")):
            return None
        proof = {}
        self.receiver_observer(proof, scope, build)
        observer, basis = warrant["observer_sha256"], warrant["behavior_basis"]
        contract = self.object(scope / "receiver_contract.json") or {}
        histories = self.reasoning_histories(scope, contract, baseline, row["baseline"], observer)
        if not (proof and observer == build.get("observer_sha256") and isinstance(histories, list)
                and interface_repair._exact_execution(baseline[2], row["baseline"], histories, observer)
                and interface_repair._exact_execution(candidate[2], row["candidate"], histories, observer)
                and _same(transition, interface_transition.compare(
                    baseline[2], candidate[2], baseline=row["baseline"], candidate=row["candidate"],
                    basis=basis, candidate_basis=basis, scope=transition["scope"],
                ))):
            return None
        if "propagation" in warrant:
            return self.propagated_reasoning(scope, event, row, warrant, baseline, candidate, active,
                                             histories, contract, proof["observer"], probe=probe)
        points = self.reasoning_points(warrant["findings"], active, candidate, histories)
        return (active[0], points, proof["observer"]) if points else None

    def reasoning_histories(self, scope, contract, baseline, source, observer):
        from uroboros.harness import interface_repair

        initial = contract.get("semantics", {}).get("histories")
        if not isinstance(initial, list):
            return None
        if interface_repair._exact_execution(baseline[2], source, initial, observer):
            return initial
        coverage = [(scope / "coverage", self.object(scope / "receiver_inquiry.json"))]
        coverage.extend(
            (scope / f"semantic_observations_{number:02d}", entry.get("coverage"))
            for number, _, entry in self.receiver_questions(scope)
            if isinstance(entry.get("checked"), dict) and entry["checked"].get("code") == "semantic_epoch:ready"
        )
        histories = list(initial)
        for folder, item in sorted(coverage, key=lambda pair: (pair[1] or {}).get("history_count", {}).get("before", -1)):
            if (not isinstance(item, dict) or item.get("status") not in {"passed", "contradicted"}
                    or item.get("history_count", {}).get("before") != len(histories)):
                continue
            extension = [*histories, *(check["history"] for check in item["checks"])]
            measured = self.object(folder / "observations.json") or {}
            if (len(extension) != item["history_count"]["after"]
                    or not interface_repair._exact_execution(measured, item["source_sha256"], extension, observer)):
                continue
            histories = extension
            if interface_repair._exact_execution(baseline[2], source, histories, observer):
                return histories
        return None

    def receiver_native_test_check(self, scope, build, build_path, source_name):
        from uroboros.harness import (
            interface_build,
            receiver_progress,
            receiver_test_intake,
        )

        intake = self.object(scope / "receiver_test_intake.json")
        path = scope / "receiver_test_intake_checked.json"
        checked = self.object(path)
        if intake is None:
            if checked is not None:
                raise ValueError(f"receiver test result without supplied assertions: {scope}")
            return
        self.receiver_native_test_authority(scope, build)
        delivered = build.get("outcome") == "checked_histories"
        if checked is None:
            if delivered:
                raise ValueError(f"missing supplied receiver assertion check: {scope}")
            return
        partial = build.get("receiver_partial_source", {})
        relative = self.receiver_selected_relative(
            build.get("selected") if delivered else partial.get("path"), scope, build, build_path, source_name,
        )
        source = scope / relative if relative is not None else None
        digest = build.get("selected_sha256") if delivered else partial.get("source_sha256")
        policy = self.progress_policy(scope, build)
        if (source is None or source.name != source_name or not self.receiver_folder(scope, source.parent)
                or not self.matches(source, digest) or not policy):
            raise ValueError(f"unbound supplied receiver assertion check: {scope}")
        observation = source.with_name("observations.json")
        runtime = self.object(observation)
        self.progress_workspace(build, source)
        _, histories, observer, basis = self.progress_histories(scope, build, policy, (source, observation, runtime), digest)
        projection = receiver_progress.project(runtime, digest, histories, observer)
        if not interface_build._disposition(runtime)[1] or not receiver_progress.ready(projection, histories):
            raise ValueError(f"supplied receiver assertions lack a checked observation: {scope}")
        expected = {**receiver_test_intake.guidance(intake, runtime), "source_sha256": digest, "behavior_basis": basis}
        if not _same(checked, expected):
            raise ValueError(f"supplied receiver assertions differ from checked observation: {scope}")
        self.episode("receiver", scope, {"checked_action": [_ref(path)], "candidate_source": [_ref(source)],
                                         "observation": [_ref(observation)]})

    def receiver_native_test_authority(self, scope, build):
        from uroboros.harness import interface_shape

        frame = build["original"]["interface"]
        shape = interface_shape.inspect_interface(
            frame["source"], frame["starter"], frame["module"], active=frame.get("methods"),
        )
        self.supplied_receiver_histories(scope, build, shape)
        return shape

    def supplied_receiver_histories(self, scope, build, shape):
        from uroboros.harness import (
            interface_build,
            receiver_construction,
            receiver_norms,
            receiver_test_intake,
            state_contract,
        )

        spec = build["original"]
        prose, signatures = spec["prose"], shape["signatures"]
        norms = self.object(scope / "receiver_norms.json")
        if norms is not None and not _same(norms, receiver_norms.catalog(
            prose, signatures, whole_clauses=norms.get("format") in {"receiver_norms/2", "receiver_norms/3"},
            include_context=norms.get("format") == "receiver_norms/3",
        )):
            raise ValueError(f"receiver norms differ from supplied prose and declarations: {scope}")
        frame = spec["interface"]
        histories = frame.get("histories")
        compiled = build.get("compiled_opening")
        if compiled is not None:
            opening = receiver_construction.prepare(prose, frame, shape, spec["path"])
            if (opening is None or opening["code"] != "receiver_construction:grounded"
                    or not _same(opening, self.object(scope / "receiver_construction.json"))
                    or opening["authority_sha256"] != compiled.get("warrant", {}).get("authority_sha256")):
                raise ValueError(f"receiver compiler authority differs from the supplied clauses: {scope}")
            histories = [*(histories or []), *(item["history"] for item in opening["checks"])]
        semantics = state_contract.derive(
            prose, signatures, histories, norm_lines=norms["excluded"] if norms else (),
            allow_single=norms is not None,
        )
        intake = self.object(scope / "receiver_test_intake.json")
        if intake is not None:
            frame = spec["interface"]
            if frame.keys() & {"histories", "semantic", "derive_receiver_semantics", "state_bindings", "derive_state_bindings"}:
                raise ValueError(f"supplied receiver assertions replaced explicit authority: {scope}")
            expected = receiver_test_intake.prepare(spec, shape, semantics, norms=norms)
            if not _same(intake, expected):
                raise ValueError(f"supplied receiver assertions differ from original tests: {scope}")
            semantics = intake["semantics"]
        elif (self.finite_admission(scope, build)
              and spec["interface"].get("tests")
              and semantics["code"] in {"state_contract:no_evidence", "state_contract:no_cross_call_observation"}):
            literal = state_contract.derive(
                prose, signatures, spec["interface"].get("histories"), norm_lines=norms["excluded"] if norms else (),
                allow_single=True,
            )
            semantics = interface_build.supplied_test_contract(literal, signatures) if (
                literal["code"] == "state_contract:no_evidence"
            ) else literal
        return semantics, norms

    def receiver_source_revision(self, scope, build, events, add_event):
        from uroboros.harness import interface_shape, receiver_roles, state_proposal

        roles = self.object(scope / "receiver_roles.json")
        contract = self.object(scope / "receiver_contract.json") or {}
        fallback_semantics = contract.get("semantics", {})
        fallback = next(iter(fallback_semantics.get("calls", ())), None)
        if roles is None:
            if (build.get("artifacts", {}).get("receiver_roles")
                    or fallback and "revision_comparison" in self.receiver_call_message(fallback)):
                raise ValueError(f"receiver source revision lacks its registered role receipt: {scope}")
            return
        revision = roles.get("source_revision")
        # Older requests can have a source revision without a paired wire.
        paired = any(call["operation"] == "receiver_roles_revise_source"
                     and '"revision_protocol":' in self.receiver_call_message(call)
                     for call in roles.get("calls", ()))
        if revision is None or "protocol" not in revision:
            if paired or fallback and "revision_comparison" in self.receiver_call_message(fallback):
                raise ValueError(f"receiver source revision lost its paired decision: {scope}")
            return
        spec = build["original"]
        frame = spec["interface"]
        shape = interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"],
                                                 active=frame.get("methods"))
        semantics, norms = self.supplied_receiver_histories(scope, build, shape)
        if revision.get("protocol") in receiver_roles._BUDGETED_EFFECT_PROTOCOLS:
            budget = build.get("receiver_inquiry_budget")
            journal = scope.with_name(scope.name + ".invocations") if scope.name else Path(".invocations")
            output = _native_path(build.get("artifacts", {}).get("brief"))
            recorded_budgets = []
            for artifact in self.files:
                if artifact.name != "invocation.json" or artifact.parent.parent != journal:
                    continue
                native = self.object(artifact)
                if (native.get("format") != "uroboros-invocation/1" or native.get("command") != "build"
                        or native.get("status") != "exited"):
                    continue
                options = native.get("options")
                if output and isinstance(options, dict) and _native_path(options.get("out")) == output.parent:
                    recorded_budgets.append(options.get("inquiry_budget"))
            if (type(budget) is not int or not 0 <= budget <= 8
                    or roles.get("continuation_budget") != budget or revision.get("continuation_budget") != budget
                    or any(value != budget for value in recorded_budgets)):
                raise ValueError(f"receiver source revision differs from its inquiry budget: {scope}")
        inputs = spec["prose"], shape["signatures"], norms, semantics, roles
        if roles["code"] == "receiver_roles:ready":
            plan = receiver_roles.reconstruct(*inputs)
            if plan is None or not _same(plan, roles.get("plan")):
                raise ValueError(f"receiver source revision differs from its scoped review: {scope}")
            if ("inquiry" in revision and build.get("outcome") == "checked_histories"
                    and not self.finite_source_residual(scope, build, roles.get("coverage_residual"))):
                raise ValueError(f"receiver prospective history delivery omits its open source clauses: {scope}")
        else:
            prior_source = receiver_roles.reconstruct_outstanding_finding(*inputs)
            if prior_source is None:
                raise ValueError(f"receiver source revision differs from its open disposition: {scope}")
            needs_author = fallback_semantics.get("code") in {
                "state_proposal:author_abstained", "state_proposal:review_abstain", "state_proposal:review_dissent",
                "state_proposal:independence",
            }
            if (needs_author and fallback is None) or (fallback is not None and not (
                state_proposal.matches_early_history_return(fallback_semantics) and (
                fallback.get("outcome") == "error" and "request" not in fallback
                or state_proposal.matches_history_author_request(
                    fallback, spec["prose"], shape["signatures"], prior_source,
                )
                )
            )):
                raise ValueError(f"receiver fallback request differs from the open source question: {scope}")

        if receiver_roles._has_prospective_cuts(revision):
            if not self.receiver_source_cuts:
                raise ValueError(f"receiver source inquiry requires its v3 call projection: {scope}")
            self.receiver_source_calls(scope, roles, events, add_event)

    def receiver_source_calls(self, scope, roles, events, add_event):
        """Index the fully replayed source calls in their native order."""
        path = scope / "receiver_roles.json"
        calls = roles["calls"]
        for index, call in enumerate(calls):
            pointer = f"/calls/{index}"
            if call["operation"] == "receiver_basis_choice":
                # Earlier basis seats still have historical request checks.
                self.episode("receiver", scope, {"unindexed_source_call": [_ref(path, pointer)]})
                continue
            evidence = {"receipt": [_ref(path, pointer)]}
            _fields(evidence, path, call, {"request": "request", "value": "value", "records": "records"}, pointer)
            if index + 1 < len(calls):
                if "request" in calls[index + 1]:
                    evidence["next_request"] = [_ref(path, f"/calls/{index + 1}/request")]
            else:
                evidence["checked_action"] = [_ref(path, "/source_revision/inquiry")]
                if roles["code"] == "receiver_roles:ready":
                    writers = [event for (name, kind, _), event in events.items()
                               if name == scope.as_posix() and kind == "receiver_attempt"
                               and event["evidence"].get("request")]
                    if writers:
                        evidence["next_request"] = min(writers, key=lambda event: event["ordinal"])["evidence"]["request"]
            add_event(scope, "receiver_source_call", index).update(evidence)
            self.episode("receiver", scope, evidence, events[scope.as_posix(), "receiver_source_call", index])

    def receiver_call_message(self, call):
        payload = call.get("request", {}).get("payload", {})
        return (payload.get("messages") or [{}])[-1].get("content", "")

    def relation_opening(self, scope, build, shape):
        from uroboros.harness import (
            receiver_coverage,
            receiver_inquiry,
            receiver_keyed,
            receiver_public_relation,
            receiver_roles,
            receiver_semantic,
            receiver_semantic_authoring,
            semantic_contract,
            state_contract,
        )

        spec = build["original"]
        prose, signatures = spec["prose"], shape["signatures"]
        semantics, norms = self.supplied_receiver_histories(scope, build, shape)
        links = self.object(scope / "receiver_keyed_obligations.json")
        keyed_basis = None
        if links is not None:
            roles = self.object(scope / "receiver_roles.json")
            public = self.object(scope / "receiver_public_relation.json")
            if (roles and roles.get("public_history") and not roles.get("public_completion")
                    and build.get("outcome") == "checked_histories"
                    and not self.finite_source_residual(scope, build, roles.get("coverage_residual"))):
                raise ValueError(f"receiver delivery exceeds its confirmed finite history: {scope}")
            if public is not None and public.get("code") == "receiver_public_relation:ready":
                plan = receiver_public_relation.reconstruct(prose, signatures, semantics, norms, public)
            else:
                plan = (receiver_roles.reconstruct(prose, signatures, norms, semantics, roles)
                        if roles is not None else receiver_keyed.prepare(prose, signatures))
            if plan is None or not _same(plan, self.object(scope / "receiver_keyed.json")):
                raise ValueError(f"receiver keyed grounding differs from original authority: {scope}")
            attached = receiver_keyed.attach(plan, semantics, signatures, catalog=norms)
            if not _same(attached.get("links"), links):
                raise ValueError(f"receiver keyed obligations differ from grounded histories: {scope}")
            semantics, keyed_basis = attached["semantics"], plan["basis"]
        reviewed = self.object(scope / "receiver_semantic_opening.json") or {}
        sole = self.object(scope / "receiver_public_target_question.json")
        if sole is not None:
            document = spec["interface"].get("semantic")
            if document is None:
                receipt = self.object(scope / "receiver_semantic_authoring.json") or {}
                if receiver_semantic_authoring.reconstruct(prose, signatures, receipt) is None:
                    raise ValueError(f"unattested receiver target question source: {scope}")
                document = receipt["document"]
            prepared = receiver_semantic.prepare(document, signatures)
            if prepared.get("code") != receiver_semantic.READY:
                raise ValueError(f"unseated receiver target question: {scope}")
            session = receiver_semantic.Session(prepared["seated"], prepared["family"])
            if semantics["code"] == "state_contract:no_cross_call_observation":
                semantics = state_contract.derive(prose, signatures, spec["interface"].get("histories"), allow_single=True)
            candidate = receiver_semantic.target_opening(session, semantics, signatures)
            if (not receiver_semantic.sole_separating_target(candidate, session)
                    or not _same(sole, {key: value for key, value in candidate.items() if key != "semantics"})):
                raise ValueError(f"receiver target question differs from enrolled authority: {scope}")
            seeded = self.object(scope / "semantic_question_01.json") or {}
            if "observations" in seeded:
                session.enrolled_target = candidate["checks"][0]["probe"]
                lowered, selected = session.lower_question(
                    seeded["plan"], {"histories": [], "basis": session.seated["basis"]}, signatures,
                )
                if selected is None or lowered["code"] != receiver_semantic.HISTORY:
                    raise ValueError(f"seeded receiver question lacks its enrolled check: {scope}")
                return dict(lowered["semantics"], outcome="ready", code="state_contract:ready"), session.seated["basis"], None
        if reviewed.get("code") != "receiver_semantic:opening_ready":
            return semantics, keyed_basis, links
        target_policy = reviewed.get("policy") == receiver_semantic.TARGET_POLICY
        if "authored_required" in reviewed or target_policy and "semantic" in spec["interface"]:
            prepared = receiver_semantic.prepare(spec["interface"]["semantic"], signatures)
            if prepared.get("code") != receiver_semantic.READY or not _same(prepared, self.object(scope / "receiver_semantic.json")):
                raise ValueError(f"authored receiver semantic opening differs from original contract: {scope}")
            seat = receiver_semantic.Session(prepared["seated"], prepared["family"])
            initial_only = receiver_semantic.authored_single_needed(seat, semantics)
            if semantics["code"] == "state_contract:no_cross_call_observation":
                semantics = state_contract.derive(prose, signatures, spec["interface"].get("histories"), allow_single=True)
            opening = (receiver_semantic.target_opening(seat, semantics, signatures) if target_policy else
                       receiver_semantic.authored_opening(seat, semantics, signatures, initial_only=initial_only))
            if opening is None or not _same(reviewed, {k: v for k, v in opening.items() if k != "semantics"}):
                raise ValueError(f"authored receiver semantic opening differs from required histories: {scope}")
            semantics = dict(opening["semantics"], outcome="ready", code="state_contract:ready")
            return semantics, seat.seated["basis"], receiver_semantic.opening_links(opening, semantics["histories"])
        receipt = self.object(scope / "receiver_semantic_authoring.json") or {}
        authority = receipt.get("authority", {})
        label = "receiver_semantic_authoring:independent_model_confirmation:" + semantic_contract._digest(authority)
        if (receipt.get("code") != "receiver_semantic_authoring:ready" or authority.get("independence") != "known"
                or authority.get("decision") != "confirm" or receipt["document"]["authority"].get("source") != label
                or receipt["source"]["sha256"] != hashlib.sha256(prose.encode()).hexdigest()):
            raise ValueError(f"unbound receiver semantic opening authority: {scope}")
        if target_policy:
            coverage = self.object(scope / "receiver_coverage.json")
            if coverage is not None and not _same(coverage, receiver_coverage.prepare(
                prose, signatures, semantics, derived=receiver_inquiry.plan(prose, signatures, semantics),
                typed_outcomes=True,
            )):
                raise ValueError(f"receiver target review changed the public inputs or source coverage: {scope}")
            if receiver_semantic_authoring.reconstruct(
                prose, signatures, receipt, coverage=coverage, independent=coverage is not None,
                norm_lines=norms["excluded"] if norms else (),
            ) is None:
                raise ValueError(f"receiver target source review differs from the issued forms: {scope}")
        prepared = receiver_semantic.prepare(receipt["document"], signatures)
        if prepared.get("code") != receiver_semantic.READY or not _same(prepared, self.object(scope / "receiver_semantic.json")):
            raise ValueError(f"receiver semantic opening differs from confirmed contract: {scope}")
        seat = receiver_semantic.Session(prepared["seated"], prepared["family"])
        required = [witness["probe"] for case in receipt.get("coverage", {}).get("witnesses", ())
                    for witness in case["witnesses"]]
        opening = (
            receiver_semantic.target_opening(seat, semantics, signatures,
                                             reviewed_cases=receipt.get("coverage", {}).get("witnesses", ()))
            if target_policy else receiver_semantic.opening(seat, semantics, signatures, required=required)
        )
        if not _same(reviewed, {k: v for k, v in opening.items() if k != "semantics"}):
            raise ValueError(f"receiver semantic opening differs from planned histories: {scope}")
        semantics = dict(opening["semantics"], outcome="ready", code="state_contract:ready")
        return semantics, keyed_basis or seat.seated["basis"], (
            links if links is not None else receiver_semantic.opening_links(opening, semantics["histories"])
        )

    def progress_histories(self, scope, build, policy, baseline, source):
        from uroboros.harness import (
            interface_build,
            interface_shape,
            receiver_basis,
            receiver_roles,
            state_contract,
            state_proposal,
        )

        proof = {}
        self.receiver_observer(proof, scope, build)
        if not proof:
            raise ValueError(f"unbound receiver progress observer: {scope}")
        spec = build["original"]
        frame = spec["interface"]
        contract = self.object(scope / "receiver_contract.json") or {}
        shape = interface_shape.inspect_interface(
            frame["source"], frame["starter"], frame["module"], active=frame.get("methods"),
        )
        semantics, authority, _ = self.relation_opening(scope, build, shape)
        if semantics["code"] == "state_contract:no_evidence" and "histories" not in frame:
            norms = self.object(scope / "receiver_norms.json")
            roles = self.object(scope / "receiver_roles.json") or {}
            prior_source = None
            if "source_revision" in roles:
                prior_source = receiver_roles.reconstruct_outstanding_finding(
                    spec["prose"], shape["signatures"], norms, semantics, roles,
                )
                if prior_source is None:
                    raise ValueError(f"fallback receiver history lacks its reviewed source question: {scope}")
            semantics = state_proposal.reconstruct(
                spec["prose"], shape["signatures"], contract.get("semantics", {}),
                norm_lines=norms["excluded"] if norms and build.get("receiver_obligation_policy") else (),
                prior_source=prior_source,
            )
        expected = {"interface": shape, "semantics": semantics}
        if self.finite_admission(scope, build):
            expected["admission_policy"] = interface_build.ORDINARY_FINITE
        roles = self.object(scope / "receiver_roles.json") or {}
        if "method_disposition" in contract or roles.get("basis_intake", {}).get("format") == receiver_basis.CURRENT:
            norms = self.object(scope / "receiver_norms.json")
            signatures = shape["signatures"]
            given = state_contract.derive(spec["prose"], signatures, frame.get("histories"),
                                          norm_lines=norms["excluded"] if norms else (), allow_single=norms is not None)
            initial = receiver_basis.unexamined(signatures, given["histories"])
            expected["method_disposition"] = receiver_basis.disposition(
                signatures, initial, semantics["histories"], source_enabled=norms is not None,
            )
        if not _same(contract, expected):
            raise ValueError(f"receiver progress contract differs from the supplied declaration: {scope}")
        observer = build["observer_sha256"]
        histories = self.reasoning_histories(scope, contract, baseline, source, observer)
        if histories is None:
            raise ValueError(f"unbound receiver progress histories: {scope}")
        if self.finite_admission(scope, build) and baseline[2].get("receiver_admission") != interface_build.admission_stamp(
            spec, histories, source, observer,
        ):
            raise ValueError(f"unbound finite receiver admission observation: {scope}")
        seated = (self.object(scope / "receiver_semantic.json") or {}).get("seated", {})
        basis = interface_build._transition_basis(
            self.receiver_basis_spec(scope, build), shape, histories, policy["interpreter"], observer,
            semantic_basis=authority or seated.get("basis"),
            legacy=policy["legacy_basis"],
        )
        return contract, histories, observer, basis

    def check_progress(self, scope, build, policy, baseline, candidate, transition, stated, *, attempt=None):
        from uroboros.harness import (
            interface_build,
            interface_transition,
            receiver_progress,
        )

        for measured in (baseline, candidate):
            self.progress_workspace(build, measured[0])
        _, histories, observer, basis = self.progress_histories(scope, build, policy, baseline, transition["baseline"])
        before, after = baseline[2], candidate[2]
        computed = interface_transition.compare(
            before, after, baseline=transition["baseline"], candidate=transition["candidate"],
            basis=basis, candidate_basis=basis, scope=transition["scope"],
        )
        expected = receiver_progress.compare(before, after, computed, histories, observer, policy=policy["id"])
        if not _same(transition, computed) or not _same(stated, expected):
            raise ValueError(f"receiver progress differs from the checked observations: {candidate[0]}")
        compiled = build.get("compiled_opening") or {}
        if (attempt is not None and policy["id"] == receiver_progress.CURRENT and compiled.get("selected")
                and compiled["warrant"].get("open_cells")):
            opening = self.object(scope / "receiver_construction.json")
            _, unmet = interface_build._compiled_controls(after, histories, opening)
            if not _same(attempt.get("compiled_controls_unmet"), sorted(unmet)) or unmet and attempt.get("selected"):
                raise ValueError(f"receiver selection forgoes a compiler-enrolled control: {candidate[0]}")
        return expected

    def progress_workspace(self, build, source):
        frame = build["original"]["interface"]
        inputs = {source.parent / "tests" / name: text for name, text in frame.get("tests", {}).items()}
        if frame["module"] is not None:
            inputs[source.with_name(frame["module"] + ".py")] = frame["source"]
        expected_tests = {path for path in inputs if path.parent.name == "tests"}
        present_tests = set(self.children[source.parent / "tests"])
        if expected_tests != present_tests or any(
            not self.matches(path, hashlib.sha256(text.encode()).hexdigest()) for path, text in inputs.items()
        ):
            raise ValueError(f"receiver measurement input differs from its declaration: {source}")

    def check_progress_rank(self, scope, build, policy, row, path, evidence):
        transition = row["transition"]
        leaf = build["original"]["path"]
        prior = []
        for source in self.files:
            if (source.name != leaf or not source.is_relative_to(scope) or source.parent == scope
                    or not self.receiver_folder(scope, source.parent) or source.parent == path.parent
                    or not self.matches(source, transition["baseline"])):
                continue
            runtime = self.object(source.with_name("observations.json"))
            if runtime is not None and _digest(runtime) == transition["baseline_observation"]:
                prior.append((source, source.with_name("observations.json"), runtime))
        # Identical reobservations support the same comparison. Include only one exact receipt.
        candidate = path.parent / leaf
        observation = candidate.with_name("observations.json")
        measured = self.object(observation)
        if not prior or not self.matches(candidate, transition["candidate"]) or measured is None:
            raise ValueError(f"unbound compiled receiver progress: {path}")
        result = self.check_progress(scope, build, policy, prior[0], (candidate, observation, measured),
                                     transition, row.get("receiver_progress"))
        if row.get("selected") is True and not (result["progress"] and result["preserved"]):
            raise ValueError(f"compiled receiver selection forgoes a protected observation: {path}")
        evidence["receiver_progress"] = [_ref(path, "/receiver_progress")]

    def check_progress_delivery(self, scope, build, policy, checked, path, evidence):
        from uroboros.harness import (
            interface_build,
            receiver_coverage,
            receiver_inquiry,
            receiver_progress,
            receiver_semantic,
        )

        if (not _same(checked, build.get("receiver_coverage_status"))
                or not evidence.get("observation") or not evidence.get("candidate_source")):
            raise ValueError(f"unbound receiver delivery evidence: {path}")
        source = Path(evidence["candidate_source"][0]["artifact"])
        self.progress_workspace(build, source)
        observation = Path(evidence["observation"][0]["artifact"])
        runtime = self.object(observation)
        digest = checked["checked_scope"]["source_sha256"]
        contract, histories, observer, basis = self.progress_histories(
            scope, build, policy, (source, observation, runtime), digest,
        )
        projection = receiver_progress.project(runtime, digest, histories, observer)
        if (checked["checked_scope"]["behavior_basis"] != basis or not interface_build._disposition(runtime)[1]
                or not receiver_progress.ready(projection, histories) or projection is None):
            raise ValueError(f"receiver delivery lacks a completed observation: {path}")
        semantics = contract["semantics"]
        signatures = contract["interface"]["signatures"]
        prose = build["original"]["prose"]
        inquiry = receiver_inquiry.plan(prose, signatures, semantics)
        coverage = receiver_coverage.prepare(prose, signatures, semantics, derived=inquiry)
        guards = receiver_coverage.checked_repeated_guards(coverage, histories, signatures, projection["completed"])
        residual = checked.get("residual")
        authoring = self.object(scope / "receiver_semantic_authoring.json") or {}
        if authoring.get("witness_recipe", {}).get("protocol") == "receiver.coverage.witness/2":
            sealed = self.object(scope / "receiver_semantic.json")
            session = receiver_semantic.Session(sealed["seated"], sealed["family"])
            observations = projection["completed"] | projection["tests"]
            expected = interface_build._reviewed_checks(authoring, session, semantics, observations)
            if not _same(checked.get("reviewed_checks"), expected):
                raise ValueError(f"receiver channel review differs from runtime observations: {path}")
            native_coverage = self.object(scope / "receiver_coverage.json")
            unresolved = receiver_coverage.missing_reviewed_channels(
                native_coverage["review_needed"], authoring["coverage"]["witnesses"],
            )
            if unresolved and not _same(residual, {"code": "interface:receiver_coverage_open", "detail": unresolved}):
                raise ValueError(f"receiver delivery omitted an open channel: {path}")
        if isinstance(residual, dict) and residual.get("code") == "interface:receiver_coverage_reading_open":
            reading = self.object(scope / "receiver_semantic_authoring.json") or {}
            if not coverage.get("review_needed") or reading.get("code") != residual.get("detail", {}).get("reader"):
                raise ValueError(f"unbound optional receiver coverage reading: {path}")
        finite = self.finite_source_residual(scope, build, residual, coverage)
        if (not _same(checked.get("repeated_key_guards"), guards)
                or build.get("outcome") == "checked_histories" and (
                    not finite and (any(guard["standing"] != "checked" for guard in guards) or residual is not None)
                    or build.get("selected") != checked["checked_scope"]["path"] or build.get("selected_sha256") != digest
                )):
            raise ValueError(f"receiver guard standing differs from the checked histories: {path}")
        evidence["checked_repeated_guards"] = [_ref(path, "/repeated_key_guards")]

    def finite_admission(self, scope, build):
        from uroboros.harness import interface_build, receiver_ast

        frame = build.get("original", {}).get("interface", {})
        return (
            build.get("receiver_admission_policy") == interface_build.ORDINARY_FINITE
            and (self.object(scope / "receiver_contract.json") or {}).get("admission_policy") == interface_build.ORDINARY_FINITE
            and not frame.keys() & {"semantic", "derive_receiver_semantics", "state_bindings", "derive_state_bindings"}
            and all(self.typed_version(row.get("wire_construction") or {}) == receiver_ast.CURRENT_VERSION
                    for row in build.get("attempts", ()))
        )

    def finite_source_residual(self, scope, build, residual, coverage=None):
        from uroboros.harness import interface_build, receiver_ast

        legacy = (
            self.captured_package(scope) == _EARLY_FINITE_ADMISSION
            and build.get("receiver_admission_policy") == interface_build.ORDINARY_FINITE
            and (self.object(scope / "receiver_contract.json") or {}).get("admission_policy") is None
            and not build.get("original", {}).get("interface", {}).keys()
                    & {"semantic", "derive_receiver_semantics", "state_bindings", "derive_state_bindings"}
            and all(self.typed_version(row.get("wire_construction") or {}) == receiver_ast.CURRENT_VERSION
                    for row in build.get("attempts", ()))
        )
        return (
            (self.finite_admission(scope, build) or legacy) and isinstance(residual, dict)
            and interface_build.unmeasured_source(residual, coverage)
            and any(_same(row, residual) for row in build.get("receiver_unmeasured", ()))
        )

    def receiver_basis_spec(self, scope, build):
        if self.finite_admission(scope, build):
            return {**build["original"], "_receiver_admission": build["receiver_admission_policy"]}
        return build["original"]

    def progress_policy(self, scope, build):
        from uroboros.harness import receiver_progress, receiver_semantic

        policy = build.get("receiver_progress_policy")
        if "receiver_progress_policy" in build and not (
            isinstance(policy, dict) and policy.get("id") in (receiver_progress.POLICY, receiver_progress.CURRENT)
            and type(policy.get("interpreter")) is str and bool(policy["interpreter"])
            and type(policy.get("legacy_basis")) is bool
            and (policy["id"] != receiver_progress.CURRENT or (
                not policy["legacy_basis"] and build.get("receiver_prefix_policy") == receiver_semantic.PREFIX_POLICY
            ))
            and any(self.object(scope / leaf) is not None for leaf in (
                "receiver_coverage.json", "receiver_keyed_obligations.json", "receiver_semantic_opening.json",
                *({"receiver_semantic.json"} if "receiver_prefix_policy" in build else ()),
            ))
        ):
            raise ValueError(f"invalid receiver progress policy: {scope}")
        return policy

    def checked_opening_attempt(self, scope, event, path, base, row, issued):
        """Revalidate both native warrant copies against the issued wire and retained observer row."""
        from uroboros.harness import (
            interface_build,
            receiver_construction,
            receiver_progress,
            receiver_public_relation,
            receiver_public_trial,
            receiver_semantic,
        )

        build = self.object(scope / "build.json") or {}
        recorded = next((item for item in build.get("attempts", ()) if item.get("number") == event["ordinal"]), {})
        construction = row.get("construction", {})
        native = construction.get("warrant", {})
        combined = recorded.get("construction", {}).get("warrant", {})
        if "checked_opening_relation" not in {native.get("type"), combined.get("type")}:
            return
        policy = self.progress_policy(scope, build)
        message = "Resolve this checked public obligation within the opened scope:\n" + json.dumps(native, ensure_ascii=False)
        if not (issued and policy and _same(native, combined) and self.request_ref(event, message) == issued[0]
                and row.get("opening_authority") == native.get("basis")
                and construction.get("scope") == native.get("scope") == row["wire_construction"].get("scope")):
            raise ValueError(f"unbound checked receiver opening successor: {path}")
        source_file, source = issued[1], row["baseline"]
        if (policy["id"] == receiver_progress.CURRENT and source_file.parent == scope / "baseline"
                and not native.get("protected") and receiver_construction.empty_shell(build["original"]["interface"])):
            raise ValueError(f"checked receiver opening scopes an unimplemented shell: {path}")
        observation_path = source_file.with_name("observations.json")
        observed = self.object(observation_path) or {}
        shape, histories, observer, basis = self.progress_histories(
            scope, build, policy, (source_file, observation_path, observed), source,
        )
        _, authority, links = self.relation_opening(scope, build, shape["interface"])
        observer_basis = interface_build._transition_basis(
            self.receiver_basis_spec(scope, build), shape["interface"], [], policy["interpreter"], observer,
            semantic_basis=authority, legacy=policy["legacy_basis"],
        )
        companion = native["basis"] != authority
        if companion:
            opening = self.object(scope / "receiver_semantic_opening.json") or {}
            if (opening.get("policy") != receiver_semantic.TARGET_POLICY
                    or opening.get("plan", {}).get("basis") != native["basis"]):
                raise ValueError(f"checked receiver opening has no companion authority: {path}")
            links = receiver_semantic.opening_links(opening, histories)
        row_id = native.get("row")
        selected = {key: link for key, link in (links or {}).items()
                    if key == row_id or f"{key.rsplit(':', 1)[0]}:init" == row_id}
        public = self.object(scope / "receiver_public_relation.json") or {}
        public_plan = public.get("plan") if not companion and public.get("format") == receiver_public_relation.CURRENT else None
        spent = {receiver_public_trial.issued_key(warrant) for attempt in build["attempts"]
                 if attempt["number"] < event["ordinal"]
                 and "public_site" in (warrant := attempt.get("construction", {}).get("warrant", {}))}
        verified = receiver_progress.reached(
            links if public_plan is not None else selected, observed, source, histories, observer, basis, native["basis"],
            observer_basis=observer_basis, public_plan=public_plan, tried_public=spent,
        )
        if not (_same(verified, native) and row["wire_construction"].get("behavior_basis") == basis):
            raise ValueError(f"checked receiver opening successor differs from its observation: {path}")
        position = next(i for i, observation in enumerate(observed["rows"]) if observation["id"] == row_id)
        evidence = event["evidence"]
        evidence["construction_warrant"] = [_ref(path, base + "/construction/warrant")]
        evidence["opening_observation"] = [_ref(observation_path, f"/rows/{position}")]

    def checked_target_request(self, scope, event, path, issued):
        """Rebuild the target view and verify it was delivered to the actual writer."""
        from uroboros.harness import interface_shape, receiver_semantic

        opening = self.object(scope / "receiver_semantic_opening.json") or {}
        if opening.get("policy") != receiver_semantic.TARGET_POLICY:
            return
        build = self.object(scope / "build.json")
        frame = build["original"]["interface"]
        shape = interface_shape.inspect_interface(
            frame["source"], frame["starter"], frame["module"], active=frame.get("methods"),
        )
        semantics, _, _ = self.relation_opening(scope, build, shape)
        sealed = self.object(scope / "receiver_semantic.json")
        view = receiver_semantic.opening_view(sealed["seated"], {**opening, "semantics": semantics})
        companion = self.object(scope / "receiver_keyed_obligations.json") is not None
        marker = receiver_semantic.COMPANION_REQUEST if companion else receiver_semantic.PRIMARY_REQUEST
        if self.request_ref(event, marker + json.dumps(view, ensure_ascii=False)) != issued[0]:
            raise ValueError(f"receiver target grounds differ from the issued writer request: {path}")

    def check_progress_attempt(self, scope, event, events, path, base, row, issued):
        from uroboros.harness import interface_build, receiver_progress

        build = self.object(scope / "build.json") or {}
        policy = self.progress_policy(scope, build)
        if policy is None:
            if isinstance(row.get("receiver_progress"), dict) and "policy" in row["receiver_progress"]:
                raise ValueError(f"missing receiver progress policy: {path}")
            return
        transition = row.get("transition")
        if not isinstance(transition, dict):
            if "receiver_progress" in row:
                raise ValueError(f"progress without an observed candidate: {path}")
            return
        evidence = event["evidence"]
        leaf = build["original"]["path"]
        native = _native_path(row["directory"])
        baseline, candidate = (
            self.reasoning_measurement(scope, evidence, role, leaf, native.parent,
                                       row[role], transition[role + "_observation"])
            for role in ("baseline", "candidate")
        )
        focused = row.get("wire_construction", {}).get("rendering", {}).get("focus")
        if (baseline is None or candidate is None or candidate[0].parent != scope / native.name / "candidate"
                or (not issued or issued[1] != baseline[0] if focused else
                    self.request_ref(event, f"Current editable module:\n{(self.raw / baseline[0]).read_text()}\n\n") is None)):
            raise ValueError(f"unbound receiver progress sources: {path}")
        expected = self.check_progress(
            scope, build, policy, baseline, candidate, transition, row.get("receiver_progress"), attempt=row,
        )
        if (policy["id"] == receiver_progress.CURRENT and "experiment" in row
                and not (expected["progress"] and receiver_progress.checked_loss(expected))):
            raise ValueError(f"receiver experiment lacks a checked gain and loss: {path}")
        evidence["receiver_progress"] = [_ref(path, base + "/receiver_progress")]
        active = baseline
        before = baseline[2]
        passes, _ = interface_build._disposition(before)
        inventory = set(before["test_inventory"])
        if row.get("selected") is True:
            if not (expected["progress"] and expected["preserved"]
                    and interface_build._keeps_obligations(candidate[2], inventory, passes)):
                raise ValueError(f"receiver selection forgoes a protected observation: {path}")
            active = candidate
        if row.get("prerequisite_trial") and not expected["preserved"]:
            raise ValueError(f"receiver trial forgoes a protected observation: {path}")
        for i, probe in enumerate(row.get("experiment", {}).get("probes", ()), 1):
            proof = probe.get("transition")
            if not isinstance(proof, dict):
                continue
            location = _native_path(probe.get("path"))
            if not location or not location.is_relative_to(native.parent):
                raise ValueError(f"invalid receiver progress probe: {path}")
            source = scope / location.relative_to(native.parent)
            runtime = self.object(source.with_name("observations.json"))
            if (not self.receiver_folder(scope, source.parent) or source.name != leaf or runtime is None
                    or not self.matches(source, proof["candidate"]) or (not probe.get("reused")
                    and source != scope / native.name / f"probe_{i:02d}" / leaf)
                    or not self.prior_receiver_source(scope, event, source) and probe.get("reused")):
                raise ValueError(f"unbound receiver progress probe: {path}")
            measured = source, source.with_name("observations.json"), runtime
            checked = self.check_progress(scope, build, policy, baseline, measured, proof, probe.get("receiver_progress"))
            evidence.setdefault("receiver_probe_progress", []).append(_ref(path, f"{base}/experiment/probes/{i - 1}/receiver_progress"))
            if probe.get("code") == "interface:probe_selected":
                if not (checked["progress"] and checked["preserved"] and interface_build._keeps_obligations(
                    runtime, inventory, passes,
                )):
                    raise ValueError(f"receiver subpatch forgoes a protected observation: {path}")
                active = measured
        if evidence.get("selected_source") != [_ref(active[0])]:
            raise ValueError(f"receiver progress disagrees with recorded selection: {path}")
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        if following is None or row.get("prerequisite_trial"):
            return
        basis = expected["behavior_basis"]
        for _, _, child in self.attempt_receipts(following):
            wire = child.get("wire_construction")
            child_transition = child.get("transition", {})
            if (not isinstance(wire, dict) or wire.get("behavior_basis") != basis
                    or not isinstance(child_transition, dict) or child_transition.get("basis", basis) != basis
                    or not self.matches(active[0], child.get("baseline"))):
                continue
            issued = self.typed_request(scope, following, child, allowed_sources={active[0]})
            if issued is not None:
                evidence["receiver_progress_next_request"] = [issued[0]]

    def propagated_reasoning(self, scope, event, row, warrant, baseline, candidate, active,
                             histories, contract, observer_refs, *, probe=None):
        from uroboros.harness import (
            interface_build,
            interface_shape,
            receiver_reasoning,
        )

        prior_source, trial_source = ((self.raw / point[0]).read_text() for point in (baseline, candidate))
        native_build = self.object(scope / "build.json")
        frame = native_build["original"]["interface"]
        if native_build.get("receiver_reasoning_policy") != warrant.get("policy"):
            return None
        shape = interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"],
                                                  active=frame.get("methods"))
        if not _same(shape, contract["interface"]):
            return None
        if probe:
            if not self.proper_replacement(event, frame, shape, prior_source, trial_source, row, probe):
                return None
        else:
            candidate_patch = self.typed_receiver_reply(scope, event, row, allowed_sources={baseline[0]})
            if (not candidate_patch or candidate_patch.get("source") != trial_source
                    or candidate_patch.get("methods") != row["transition"]["scope"]):
                return None
        protected = interface_build._disposition(baseline[2])[0]
        ordinary_kept = interface_build._keeps_obligations(candidate[2], set(baseline[2]["test_inventory"]), protected)
        policy = self.progress_policy(scope, native_build) if self.checked_receiver_replay else None
        if policy is not None:
            stated = (probe[1] if probe else row).get("receiver_progress")
            progress = self.check_progress(scope, native_build, policy, baseline, candidate, row["transition"], stated)
            ordinary_kept &= progress["progress"] and progress["preserved"]
        shared = row.get("semantic_decision")
        if shared is not None:
            adopted = self.shared_receiver_adoption(scope, row, shared, baseline[2], candidate[2], histories)
            if adopted is None:
                return None
            ordinary_kept &= adopted
        if row["selected"] != ordinary_kept:
            return None
        expected, _ = receiver_reasoning.derive_checked(
            prior_source, trial_source, baseline[2], candidate[2], row["transition"],
            shape=shape, histories=histories, basis=warrant["behavior_basis"], observer=warrant["observer_sha256"],
            incumbent_path=baseline[3], candidate_path=candidate[3], adopted=row["selected"],
            previous=self.receiver_propagation.get(scope), issued=self.receiver_issued[scope],
            incoming=row.get("construction", {}).get("warrant") if not probe else None,
            policy=warrant.get("policy"),
        )
        if not _same(expected, warrant):
            return None
        self.receiver_propagation[scope] = expected["propagation"]
        points = self.propagation_points(expected, active, candidate)
        return active[0], points, observer_refs

    def shared_receiver_adoption(self, scope, row, shared, before, after, histories):
        from uroboros.harness import receiver_semantic, semantic_epoch

        evidence = {key: value for key, value in shared.get("evidence", {}).items() if key != "behavioral_delta"}
        epoch = shared.get("epoch", {})
        if (shared.get("code") != "semantic_epoch:ready" or not epoch.get("history")
                or not _same(epoch["history"][-1], evidence)
                or evidence.get("candidate") != row["candidate"] or evidence.get("incumbent") != row["baseline"]
                or evidence.get("digest") != semantic_epoch._history_digest(evidence)):
            return None
        seat = self.object(scope / "receiver_semantic.json")["seated"]
        prior = row["semantic_request"]["evidence"]
        basis, observer = row["transition"]["basis"], evidence["observer"]
        if prior.get("adopted") != row["baseline"] or prior.get("basis") != seat["basis"]:
            return None
        indexed = []
        for identity, receipt, stated in ((row["baseline"], before, prior["rows"]),
                                          (row["candidate"], after, evidence["rows"])):
            exact = receiver_semantic.execution_receipt(identity, observer, basis, histories)
            if not _same(exact, receipt.get("semantic_execution")):
                return None
            build = self.object(scope / "build.json") or {}
            known = receiver_semantic._rows(
                receipt, {"histories": histories}, basis, seat["probes"],
                normative_prefix=build.get("receiver_prefix_policy") == receiver_semantic.PREFIX_POLICY,
            )
            present = {row["id"]: row for row in stated}
            if (len(present) != len(stated) or any(not _same(present.get(row["id"]), row) for row in known)
                    or any(row["standing"] != "unreached" or "witness" in row
                           for key, row in present.items() if key not in {item["id"] for item in known})):
                return None
            indexed.append(present)
        first, second = indexed
        if first.keys() != second.keys():
            return None
        changes = semantic_epoch._changes(first, second)
        action, reason, obligations, adopted = semantic_epoch._next(
            {"source": row["baseline"]}, {"source": row["candidate"]}, second, changes,
        )
        if (evidence["action"], evidence["reason"], evidence["obligations"], evidence["adopted"]) != (
            action, reason, obligations, row["candidate"] if adopted else row["baseline"],
        ):
            return None
        return adopted

    def proper_replacement(self, event, frame, shape, prior, source, row, probe):
        from uroboros.harness import interface_shape, interface_transition

        _, native = probe
        sources = event["evidence"].get("candidate_source", [])
        if len(sources) != 1:
            return False
        rejected = (self.raw / sources[0]["artifact"]).read_text()
        definitions, _ = interface_transition._replacements(prior, rejected, shape["class_name"])
        methods = row["transition"]["scope"]
        if (not definitions or not methods or not set(methods) < definitions.keys()
                or methods != native.get("methods") or row["transition"]["code"] != "interface:probe_gain"):
            return False
        patch = interface_shape.apply_patch(
            frame["source"], prior, frame["module"],
            "\n\n".join(definitions[name] for name in methods), frame.get("methods"),
        )
        return patch.get("source") == source

    def subpatch_reasoning(self, scope, event, row, warrant):
        experiment = row["experiment"]
        indexed = [(f"probe_{index:02d}", probe) for index, probe in enumerate(experiment["probes"], 1)
                   if probe.get("code") == "interface:probe_selected" and not probe.get("reused")]
        if len(indexed) != 1:
            return None
        probe = indexed[0]
        parent, selected = row["rejected_candidate_reasoning"], probe[1]
        prior = self.receiver_propagation.get(scope, {})
        if not self.reasoning_basis(scope, event, row, parent, historical=True):
            return None
        candidate = {**row, "candidate": selected["candidate"], "transition": selected["transition"], "selected": True,
                     "semantic_decision": row.get("semantic_selected_subpatch")}
        checked = self.reasoning_basis(scope, event, candidate, warrant, probe=probe)
        if checked is None:
            self.receiver_propagation[scope] = prior
        return checked

    def propagation_points(self, warrant, active, candidate):
        known = {source[2]["receiver_execution"]["source_sha256"]: source for source in (active, candidate)}
        refs = []
        for claim in warrant["propagation"]["claims"]:
            for keys in claim["live_support_sets"]:
                for key in keys:
                    support = warrant["propagation"]["supports"][key]
                    if support["kind"] != "checked_occurrence":
                        continue
                    _, measurement, runtime, _ = known[support["source"]]
                    rows = {row["id"]: index for index, row in enumerate(runtime["rows"])}
                    ref = _ref(measurement, f"/rows/{rows[support['point']['row']]}")
                    if ref not in refs:
                        refs.append(ref)
        for move in warrant["alternatives"]:
            guard = move.get("preconditions")
            if guard is not None:
                _, measurement, runtime, _ = candidate
                row = guard["rejected_control"]["row"]
                index = next(i for i, item in enumerate(runtime["rows"]) if item["id"] == row)
                ref = _ref(measurement, f"/rows/{index}")
                if ref not in refs:
                    refs.append(ref)
        return refs

    def checked_reasoning(self, scope, event, events, path, base, row):
        warrant = row.get("receiver_reasoning")
        move = row.get("repair_move")
        if not isinstance(warrant, dict) or warrant.get("type") != "checked_receiver_reasoning":
            return
        versioned = "propagation" in warrant
        constructed = (row.get("next_action") == "construct_scoped_repair"
                       and warrant.get("code") == "receiver_reasoning:construct" and isinstance(move, dict)
                       and _same(warrant, move.get("warrant")))
        if not versioned and not constructed:
            return
        try:
            selected = warrant["selected"]
            if constructed and (warrant["decision_sha256"] != _digest({k: v for k, v in warrant.items() if k != "decision_sha256"})
                    or selected["standing"] != "eligible" or selected["scope"] != move["scope"]
                    or warrant["source_sha256"] != move["source_sha256"]
                    or warrant["behavior_basis"] != move["basis"]):
                return
            subpatch = "rejected_candidate_reasoning" in row
            checked = (self.subpatch_reasoning(scope, event, row, warrant) if subpatch
                       else self.reasoning_basis(scope, event, row, warrant))
        except (AttributeError, IndexError, KeyError, TypeError, ValueError, SyntaxError):
            return
        if checked is None:
            return
        retained, points, observer = checked
        evidence = event["evidence"]
        evidence.update(receiver_reasoning=[_ref(path, base + "/receiver_reasoning")], reasoning_observation=points,
                        observer=observer)
        if subpatch:
            evidence["rejected_candidate_reasoning"] = [_ref(path, base + "/rejected_candidate_reasoning")]
        if not constructed:
            return
        if versioned:
            self.receiver_warrants[scope][warrant["decision_sha256"]] = warrant
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        if following is None:
            return
        sent = _reasoning_instruction(warrant)
        for child_path, child_base, child in self.attempt_receipts(following):
            construction, wire = child.get("construction", {}), child.get("wire_construction", {})
            if (isinstance(construction, dict) and isinstance(wire, dict)
                    and _same(construction.get("warrant"), warrant) and child.get("baseline") == move["source_sha256"]
                    and wire.get("scope") == move["scope"] and wire.get("behavior_basis") == move["basis"]
                    and _same(wire.get("site"), selected.get("replacement", {}).get("slot"))
                    and _same(wire.get("required_bodies", []), selected["required_bodies"])
                    and (issued := self.typed_request(scope, following, child, allowed_sources={retained}))
                    and self.request_ref(following, sent) == issued[0]):
                evidence["next_request"] = [issued[0]]
                following["evidence"]["construction_warrant"] = [_ref(child_path, child_base + "/construction/warrant")]

    def fixed_signature_form(self, scope, event, events, path, base, row):
        move = row.get("construction_move")
        if not (row.get("code") == "interface:signature_change"
                and row.get("next_action") == "construct_fixed_signatures"
                and "behavioral_observation" in row and row["behavioral_observation"] is None
                and isinstance(move, dict) and move.get("type") == "fixed_signature_cells"
                and move.get("behavior_authority") is False and isinstance(move.get("refusal"), dict)):
            return
        evidence = event["evidence"]
        evidence["refusal"] = [_ref(path, base + "/construction_move/refusal")]
        evidence["construction_move"] = [_ref(path, base + "/construction_move")]
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        if following is None:
            return
        for _, _, child in self.attempt_receipts(following):
            construct = child.get("construction")
            if (isinstance(construct, dict) and _same(construct.get("warrant"), move)
                    and child.get("baseline") == row.get("baseline") == construct.get("source_sha256")
                    and (ref := self.request_ref(following, "The editor owns all method declarations."))):
                evidence["next_request"] = [ref]

    def receiver_attempt(self, scope, event, events):
        from uroboros.harness import receiver_reasoning

        ev = event["evidence"]
        for path, base, row in self.attempt_receipts(event):
            self.construction_form(scope, event, events, path, base, row)
            self.fixed_signature_form(scope, event, events, path, base, row)
            construction = row.get("construction")
            warrant = construction.get("warrant") if isinstance(construction, dict) else None
            issued = self.typed_request(scope, event, row)
            if row.get("wire_construction", {}).get("python_repair") is not None and issued is None:
                raise ValueError(f"Unbound retained receiver proposal: {path}")
            rendering = row.get("wire_construction", {}).get("rendering")
            if rendering is not None and issued is None:
                if rendering.get("complete_request"):
                    requests = event["evidence"].get("request", [])
                    if requests:
                        self.checked_target_request(scope, event, path, (requests[0],))
                    self.checked_opening_attempt(scope, event, path, base, row, None)
                raise ValueError(f"Unbound receiver request rendering: {path}")
            if issued:
                self.checked_target_request(scope, event, path, issued)
                self.receiver_writer_requests[(scope, event["ordinal"])] = issued
                ev["wire_construction"] = [_ref(path, base + "/wire_construction")]
                focus = (rendering or {}).get("focus")
                if focus is not None:
                    predecessor = events.get((scope.as_posix(), "receiver_attempt", focus["attempt"]))
                    if predecessor is not None:
                        predecessor["evidence"].setdefault("next_request", [issued[0]])
                if isinstance(warrant, dict) and "propagation" in warrant:
                    self.receiver_issued[scope].add(receiver_reasoning.issued_key(warrant))
                if isinstance(warrant, dict) and self.typed_binding(scope, event, row, warrant, issued):
                    ev["construction_warrant"] = [_ref(path, base + "/construction/warrant")]
                    self.typed_trial(scope, event, events, path, base, row)
                    self.typed_call_obstruction(scope, event, events, path, base, row)
            if self.checked_receiver_replay:
                self.verify_inline_attempt(scope, event, path, base, row)
            self.verify_scope_projection(scope, event, path, base, row, issued)
            self.checked_reasoning(scope, event, events, path, base, row)
            self.check_progress_attempt(scope, event, events, path, base, row, issued)
            self.checked_opening_attempt(scope, event, path, base, row, issued)
            if not self.checked_receiver_replay:
                self.verify_inline_attempt(scope, event, path, base, row)
            if (isinstance(warrant, dict)
                    and warrant.get("type") in {"fixed_signature_cells", "checked_binding_prerequisite"}
                    and row.get("baseline") == construction.get("source_sha256")
                    and self.request_ref(event, "The editor owns all method declarations.")):
                ev["construction_warrant"] = [_ref(path, base + "/construction/warrant")]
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
        if row is None:
            return
        if row.get("route") == "confirmed_module_premises":
            for index, reading in enumerate(row["functions"]):
                base = f"/functions/{index}"
                evidence = {"receipt": [_ref(path, base)]}
                _fields(evidence, path, reading, {"contract": "frame", "lowering": "lowered"}, base=base)
                self.episode("module", scope, evidence)
            return
        if not isinstance(row.get("frame"), dict):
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
        if native:
            from uroboros.harness import module_replay

            def read(relative):
                return (self.raw / relative).read_bytes() if relative in self.files else None

            rounds = sorted({path.parent for path in self.files if path.name == "entry.json"
                             and path.parent.parent == scope and _ROUND.fullmatch(path.parent.name)} | native.keys())
            if scope not in rounds:
                for link in module_replay.verify(read, rounds):
                    successor = scope / link["successor"]
                    ordinal = int(_ROUND.fullmatch(successor.name)[1])
                    self.episode("module", scope, {
                        "observation": [_ref(scope / link["prior"] / "semantic-checks.json")],
                        "issued_request": [_ref(successor / "calls.jsonl")],
                    }, events.get((scope.as_posix(), "line_round", ordinal)))

    def module_terminal(self, scope, events, native):
        path = scope / "line.json"
        row = self.object(path)
        if row is None:
            return
        played = _native_path(row.get("played"))
        anchor = played.parent if played and _ROUND.fullmatch(played.name) else None
        for field, role in (
            ("semantic_checks", "observation"), ("semantic_decisions", "checked_action"),
            ("construction_decisions", "plan"),
        ):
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


def project(raw, files, roots, excluded, producer, events, add_event, load, *, provenance,
            checked_receiver_replay=True, receiver_source_cuts=True):
    """Project scoped native paths using only the verified inventory and event IDs."""
    index = _Index(raw, files, excluded, load, provenance=provenance,
                   checked_receiver_replay=checked_receiver_replay, receiver_source_cuts=receiver_source_cuts)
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
            index.receiver_attempt(scope, event, events)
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
