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
_ATTEMPT = re.compile(r"attempt_[0-9]+")
_PROBE = re.compile(r"probe_[0-9]+")
_RANK = re.compile(r"ranked_repair_[0-9]+")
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


def _same(left, right):
    # Wire equality preserves typed literals and argument-map order.
    return json.dumps(left, ensure_ascii=False) == json.dumps(right, ensure_ascii=False)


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

    def receiver_folder(self, scope, folder):
        parts = folder.relative_to(scope).parts
        return (
            len(parts) == 1 and (parts[0] in {"baseline", "coverage"}
                                 or _RUNTIME.fullmatch(parts[0]) or _RANK.fullmatch(parts[0]))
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
        if checked is None:
            return reviewed_recipe
        evidence = {"checked_action": [_ref(checked_path)]}
        _fields(evidence, checked_path, checked, {"reviewed_checks": "reviewed_checks"})
        subject = checked.get("checked_scope")
        if isinstance(subject, dict):
            named = _native_path(subject.get("path"))
            # Translate only a path belonging to this native build. Never open
            # the original absolute path and never search by source hash alone.
            anchor = build_path.parent if build_path and build_path.name == "build.json" else scope
            if named and named.is_relative_to(anchor):
                source = scope / named.relative_to(anchor)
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
        self.episode("receiver", scope, evidence)
        return reviewed_recipe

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
            for leaf in ("semantic_baseline.json", "semantic_coverage.json", "receiver_coverage.json")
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
        reviewed_recipe = self.receiver_coverage(scope, build, build_path, source_name)
        self.receiver_prerequisites(scope, events, add_event, build, source_name)
        self.receiver_rank(scope, events, add_event, build, build_path, source_name)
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
            key = probe.replace("~", "~0").replace("/", "~1")
            evidence["grounding"] = [_ref(path, "/witness_recipe/probes/" + key)]

    def receiver_rank(self, scope, events, add_event, build, build_path, source_name):
        """Index the compiler's own pre-observation warrant and checked transition.

        This is not a writer attempt. Follow the named native directory and
        verify both the candidate bytes and frozen runtime identity before
        referencing its observation.
        """
        repairs = build.get("compiled_repairs", [])
        if not isinstance(repairs, list):
            raise ValueError("expected compiled receiver repair receipts")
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
            add_event(folder, "semantic_question", 1).update(evidence)
            self.episode("receiver", scope, evidence, events[folder.as_posix(), "semantic_question", 1])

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
                        and _same(move.get("blocked_question_prerequisite"), witness)):
                    if ref := self.request_ref(event, json.dumps(move, ensure_ascii=False)):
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
        _fields(evidence, path, row, {"refusal": "construction_refusal", "construction_move": "construction_move"}, base)
        following = events.get((scope.as_posix(), "receiver_attempt", event["ordinal"] + 1))
        source = refusal.get("source_sha256")
        if not following or not isinstance(source, str) or source != row.get("baseline"):
            return
        for _, _, next_row in self.attempt_receipts(following):
            if next_row.get("baseline") == source:
                ref = self.construction_request(following, row, next_row, refusal)
                if ref:
                    evidence["next_request"] = [ref]

    def construction_request(self, event, row, next_row, refusal):
        action = row.get("next_action")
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
        ev = event["evidence"]
        for path, base, row in self.attempt_receipts(event):
            self.construction_form(scope, event, events, path, base, row)
            self.fixed_signature_form(scope, event, events, path, base, row)
            construction = row.get("construction")
            warrant = construction.get("warrant") if isinstance(construction, dict) else None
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
