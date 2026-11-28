"""Operator for the 2026-11-27 stress campaign: one fresh multi-module project and two progressive practice sittings.

freeze   write assignment.json (family and split assignments, instrument digests, named outcomes) before any model call.
prepare  zero-model preflight: assignment digests, public-input hygiene, grader self-check, CLI options, practice inputs.
launch   serialized live run. Refuses without a valid acceptance-go.json. Every local-model call happens under this command.
watch    poll for acceptance-go.json, then launch (from the exported tree the signal names, when it names one).
publish  pack verified bundles and compact receipts into experiments/stress-20261127/results/<label>/.

Live inference is the installed `uroboros` entry point only; this file transports files, records basis and grades.
Real non-delivery is recorded under its own outcome name. Nothing here edits the harness, seeds or authored solutions.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import runpy
import shutil
import signal
import subprocess
import sys
import tarfile
import time
from datetime import UTC, datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(HERE), str(ROOT / "scripts")]
import accept_convoy_toll as grader
import handoff_sittings
import record_run

from uroboros.harness import detective

CHECKOUT = Path.home() / "tools/Uroboros"
GO = (
    CHECKOUT / ".detective/campaigns/complete-project-build-20261127/acceptance-go.json"
)
ASSIGNMENT = HERE / "assignment.json"
OWNED = Path("/Users/rohanvinaik/Projects/SquishOS/ops/agents/bin/owned-run")
PRACTICE = Path.home() / "Projects/CodeSignal_Practice"
MODEL = "qwen3.5-4b"
OPTIONS = [
    "--design-budget",
    "2",
    "--ceiling",
    "2",
    "--inquiry-budget",
    "2",
    "--learning-budget",
    "2",
]
FORBIDDEN_IN_PUBLIC = (
    "accept_",
    "heldout",
    "reference",
    "toll_record.py",
    "convoy_toll.py",
)
PROJECT_TIMEOUT, SITTING_TIMEOUT = 3 * 3600, 4 * 3600
_TOOLS: dict = {}


def now() -> str:
    return datetime.now(UTC).isoformat()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n",
        encoding="utf-8",
    )


def load(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def tools() -> dict:
    """Snapshot helpers shared with the earlier project campaigns (metadata only; no generation)."""
    if not _TOOLS:
        _TOOLS.update(
            runpy.run_path(
                str(ROOT / "experiments/fresh-campaign-20261113/run_campaign.py")
            )
        )
    return _TOOLS


# ---- the frozen assignment ---------------------------------------------------------------------------------------


def frozen() -> dict:
    reference = {
        p.name: digest(p) for p in sorted((HERE / "heldout/reference").glob("*.py"))
    }
    return {
        "format": "stress-campaign-assignment/1",
        "campaign_id": "stress-20261127",
        "model_profile": MODEL,
        "project": {
            "run_id": "stress-20261127:convoy-toll",
            "project_id": "uroboros-stress-20261127",
            "family_id": "convoy-toll-records",
            "split": "evaluation",
            "why": "A family no earlier mechanism was built against. The brief's behaviour was checked to be expressible in the typed "
            "register (size, component, split_count, ascii_decimal, integer, product) before the freeze; nothing was tuned to it.",
            "brief": "convoy_toll.txt",
            "brief_sha256": digest(HERE / "convoy_toll.txt"),
            "organization": "convoy_toll.organization.json",
            "organization_sha256": digest(HERE / "convoy_toll.organization.json"),
            "grader": "accept_convoy_toll.py",
            "grader_sha256": digest(HERE / "accept_convoy_toll.py"),
            "reference_sha256": reference,
            "options": OPTIONS,
            "taste": "off (measured separately)",
            "placement": "disposable git target on main",
        },
        "sittings": [
            {
                "task": t,
                "family_id": t,
                "split": "development",
                "why": "Earlier sittings of this task shaped writer and observer mechanisms, so it cannot be held out. It measures progressive "
                "construction through the installed build, not generalization.",
            }
            for t in ("integer_container", "in_memory_database")
        ],
        "sittings_label": "stress-20261127:practice",
        "instruments": {
            n: digest(HERE / n) for n in ("campaign.py", "handoff_sittings.py")
        },
        "outcomes": {
            "project": [
                "delivered_restored_accepted",
                "delivered_acceptance_failed",
                "restore_mismatch",
                "restored_acceptance_failed",
                "unresolved:<code>",
                "refused:<code>",
                "instrument_error",
                "basis_changed",
            ],
            "placement": ["project:admitted", "<refusal code>", "not_reached"],
            "sitting": [
                "delivered_all_levels",
                "holdout_mismatch",
                "stopped_at_L<n>:<outcome>",
                "no_level_started",
            ],
        },
        "falsifiers": [
            "grader passes any named mutant or fails the reference (test_accept_convoy_toll.py)",
            "public inputs contain a reference, grader or held-out name (test_campaign.py)",
            "restored checkpoint bytes or historical result differ from the first run -> restore_mismatch",
            "a bundle fails record_run verify, or a grade is attached to bytes other than those it graded",
            "instrument, source or model digest changes between first and last observation -> basis_changed",
        ],
    }


def verify_assignment() -> list[str]:
    if not ASSIGNMENT.is_file():
        return ["assignment missing"]
    stored, current = (
        {k: v for k, v in load(ASSIGNMENT).items() if k != "frozen_at"},
        frozen(),
    )
    return [
        key
        for key in sorted(set(stored) | set(current))
        if stored.get(key) != current.get(key)
    ]


# ---- public inputs, target, signal -------------------------------------------------------------------------------


def public_inputs(dest: Path) -> list[str]:
    dest.mkdir(parents=True)
    shutil.copyfile(HERE / "convoy_toll.txt", dest / "brief.txt")
    shutil.copyfile(HERE / "convoy_toll.organization.json", dest / "organization.json")
    names = sorted(p.relative_to(dest).as_posix() for p in dest.rglob("*"))
    bad = [n for n in names if any(mark in n for mark in FORBIDDEN_IN_PUBLIC)]
    if bad or names != ["brief.txt", "organization.json"]:
        raise ValueError(f"campaign:public_inputs {names}")
    return names


def make_target(path: Path) -> str:
    path.mkdir(parents=True)

    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(path), *args], check=True, capture_output=True, text=True
        ).stdout.strip()

    git("init", "-b", "main")
    for key, value in (
        ("user.name", "Stress Target"),
        ("user.email", "target@example.invalid"),
        ("commit.gpgsign", "false"),
    ):
        git("config", key, value)
    (path / "README.md").write_text("disposable placement target\n")
    git("add", "-A")
    git("commit", "-m", "seed")
    return git("rev-parse", "HEAD")


def head(root: Path) -> str:
    return subprocess.run(
        ["git", "-C", str(root), "rev-parse", "HEAD"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout.strip()


def dirty(root: Path) -> list[str]:
    done = subprocess.run(
        ["git", "-C", str(root), "status", "--porcelain"],
        capture_output=True,
        text=True,
        check=False,
    )
    return [line for line in done.stdout.splitlines() if line.strip()]


def read_signal(path: Path) -> dict:
    """The gate owner's release. Only a JSON object counts. A named head, or export, must match the tree running this."""
    if not path.is_file():
        raise ValueError("campaign:no_acceptance_go")
    try:
        value = load(path)
    except ValueError as error:
        raise ValueError("campaign:acceptance_go_unreadable") from error
    if not isinstance(value, dict):
        raise ValueError("campaign:acceptance_go_unreadable")  # noqa: TRY004 - the same refusal code as unreadable JSON
    named = value.get("head") or value.get("commit")
    if named and not head(ROOT).startswith(str(named)):
        raise ValueError("campaign:go_head_mismatch")
    export = value.get("export")
    if export and Path(export).resolve() != ROOT:
        raise ValueError("campaign:go_names_another_export")
    return value


# ---- processes ---------------------------------------------------------------------------------------------------


def owned(label: str, argv: list, cwd: Path, stem: Path, timeout: float | None) -> dict:
    """Run under owned-run with recorded streams. A timeout sends SIGINT first so the child can write its record."""
    command = [str(OWNED), "--label", label, "--", *map(str, argv)]
    log = {"command": command, "started": now(), "timeout_seconds": timeout}
    began = time.monotonic()
    with (
        stem.with_suffix(".stdout").open("xb") as out,
        stem.with_suffix(".stderr").open("xb") as err,
    ):
        child = subprocess.Popen(
            command, cwd=cwd, stdin=subprocess.DEVNULL, stdout=out, stderr=err
        )
        try:
            code = child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            log["timed_out"] = True
            child.send_signal(signal.SIGINT)
            try:
                code = child.wait(timeout=120)
            except subprocess.TimeoutExpired:
                child.kill()
                code = child.wait()
    log.update(exit=code, finished=now(), seconds=round(time.monotonic() - began, 3))
    save(stem.with_suffix(".process.json"), log)
    return log


def last_json(path: Path):
    text = path.read_text(encoding="utf-8", errors="replace").strip()
    for candidate in (text, *reversed(text.splitlines())):
        try:
            value = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(value, dict):
            return value
    return None


# ---- named outcomes ----------------------------------------------------------------------------------------------


def classify_project(
    first: dict | None, restoration: dict, accepted: dict, restored_accepted: dict
) -> str:
    if first is None or first.get("outcome") not in ("done", "unresolved", "refused"):
        return "instrument_error"
    if not first.get(
        "delivery"
    ):  # a checked assembly survives a refused placement: delivery decides, not the outcome word
        if restoration and not (
            restoration.get("historical_result")
            and restoration.get("checkpoint_unchanged")
        ):
            return "restore_mismatch"
        return f"{first['outcome']}:{first.get('code')}"
    if accepted.get("outcome") != "passed":
        return "delivered_acceptance_failed"
    if not (
        restoration.get("historical_result") and restoration.get("checkpoint_unchanged")
    ):
        return "restore_mismatch"
    if (
        restored_accepted.get("outcome") != "passed"
        or restored_accepted.get("resume") != "resume:matched"
    ):
        return "restored_acceptance_failed"
    return "delivered_restored_accepted"


def classify_sitting(result: dict) -> str:
    rows = result.get("levels", [])
    if not rows:
        return "no_level_started"
    last = rows[-1]
    holdout = (result.get("replay") or {}).get("holdout")
    if result.get("passed_levels") == 4 and last.get("outcome") == "passed":
        return (
            "delivered_all_levels"
            if holdout and holdout.get("mismatches") == 0
            else "holdout_mismatch"
        )
    return f"stopped_at_L{last['level']}:{last['outcome']}"


# ---- prepare -----------------------------------------------------------------------------------------------------


def frozen_replay(out: Path, practice: Path) -> dict:
    """Replay the archived frozen Integer Container sitting on this tree with inference disabled (recorded replies only)."""
    evidence = out / "frozen-evidence"
    evidence.mkdir()
    archive = ROOT / "experiments/stateful-build-20261127/results/frozen"
    for name in ("live-evidence", "raw-run-files"):
        with tarfile.open(archive / f"{name}.tar.gz") as saved:
            saved.extractall(evidence, filter="data")
    command = ["nice", "-n", "10", ROOT / ".venv/bin/python", "-B", ROOT / "experiments/stateful-build-20261127/replay_build.py",
               "--practice", practice, "--campaign", evidence, "--out", out / "frozen-replay", "--task", "integer_container", "--changed-policy"]  # fmt: skip
    run = owned("campaign-owner-replay", command, ROOT, out / "frozen-replay-run", 1800)
    receipt = out / "frozen-replay" / "replay.json"
    levels = (
        load(receipt)["tasks"].get("integer_container", []) if receipt.is_file() else []
    )
    last = levels[-1] if levels else {}
    holdout = (last.get("verification") or {}).get("holdout")
    drift = (
        load(receipt).get("implementation_drift_during_replay")
        if receipt.is_file()
        else None
    )
    scores = [row.get("external_score") for row in levels]
    ok = (
        run["exit"] == 0
        and scores == [100, 200, 300, 400]
        and not any(row.get("additional_requests") for row in levels)
        and drift is False
        and bool(holdout)
        and holdout.get("mismatches") == 0
    )
    return {"ok": ok, "exit": run["exit"], "seconds": run["seconds"], "levels": len(levels),
            "same_selection": [row.get("same_selection") for row in levels], "external_scores": scores,
            "additional_requests": [row.get("additional_requests") for row in levels],
            "holdout": holdout, "implementation_drift": drift}  # fmt: skip


def prepare(out: Path, practice: Path, sittings: bool, replay: bool = False) -> dict:
    out.mkdir(parents=True)
    checks: dict = {"assignment_differences": verify_assignment()}
    names = public_inputs(out / "public-inputs")
    checks["public_inputs"] = names
    reference = HERE / "heldout/reference"
    receipt = out / "reference.acceptance.json"
    checks["reference_accepted"] = (
        grader.main(["check", str(reference), "--receipt", str(receipt)]) == 0
    )
    checks["observations"] = grader.description()["observations"]
    help_text = subprocess.run(
        [str(ROOT / ".venv/bin/uroboros"), "project", "--help"],
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    checks["project_options"] = {
        name: name in help_text
        for name in ("--organization", "--target", "--from-brief", "--resume")
    }
    checks["sandbox"] = detective.sandbox_state()
    checks["git_head"], checks["dirty_entries"] = head(ROOT), len(dirty(ROOT))
    checks["load_average"] = os.getloadavg()
    inventory = (
        subprocess.run(
            ["ollama", "list"], capture_output=True, text=True, timeout=10, check=False
        )
        if shutil.which("ollama")
        else None
    )
    checks["ollama_inventory"] = (
        "unavailable"
        if inventory is None or inventory.returncode
        else ("qwen3.5:4b" in inventory.stdout)
    )
    if sittings:
        run = owned(
            "campaign-owner-prepare",
            [
                ROOT / ".venv/bin/python",
                "-B",
                ROOT / "experiments/stateful-build-20261127/run.py",
                "--practice",
                practice,
                "--out",
                out / "prepare-sittings",
                "--prepare",
            ],
            ROOT,
            out / "prepare-sittings-run",
            900,
        )
        checks["sittings_prepare_exit"] = run["exit"]
    if replay:
        checks["frozen_replay"] = frozen_replay(out, practice)
    checks["ready"] = (
        not checks["assignment_differences"]
        and checks["reference_accepted"]
        and all(checks["project_options"].values())
        and checks["sandbox"] == "sandboxed"
        and checks.get("sittings_prepare_exit", 0) == 0
        and checks.get("frozen_replay", {}).get("ok", True)
    )
    save(out / "preflight.json", checks)
    return checks


# ---- launch ------------------------------------------------------------------------------------------------------


def design_evidence(project: Path) -> list[dict]:
    rows = []
    try:
        checkpoint = load(project / "project.json")
        for seal in checkpoint["sealed"]:
            folder = project / seal["directory"]
            report = load(folder / "report.json")
            translation = report.get("translation", {})
            calls = [
                {
                    "operation": c["operation"],
                    "outcome": c["outcome"],
                    "attempts": [
                        {"status": r.get("status"), "telemetry": r.get("telemetry")}
                        for r in tools()["call_records"](c)
                    ],
                }
                for c in translation.get("calls", [])
            ]
            rows.append(
                {
                    "design": folder.name,
                    "decision": report.get("code"),
                    "outcome": report.get("outcome"),
                    "stage": translation.get("stage"),
                    "translation_calls": calls,
                    "assembly": report.get("assembly", {}).get("code"),
                    "integration": report.get("integration", {}).get("code"),
                }
            )
    except (OSError, ValueError, KeyError, TypeError) as error:
        rows.append({"unavailable": str(error)})
    return rows


def graded_project_bundle(
    out: Path, bundle: Path, delivery: Path, evidence: dict
) -> dict:
    """Augment the verified before-state under a new bundle name; the original bundle stays exactly as captured."""
    raw = out / "project-graded-raw"
    shutil.copytree(bundle / "raw", raw)
    evaluation = raw / "evaluation"
    evaluation.mkdir()
    shutil.copyfile(
        HERE / "accept_convoy_toll.py", evaluation / "accept_convoy_toll.py"
    )
    save(evaluation / "acceptance.json", evidence)
    save(
        evaluation / "checker.json",
        {
            "grader": "accept_convoy_toll.py (bundled)",
            "grader_sha256": digest(HERE / "accept_convoy_toll.py"),
            "workload": grader.description(),
            "reference": "held out; digests only, in assignment.json",
            "standing": "run after generation, outside every model call",
        },
    )
    shutil.copyfile(ASSIGNMENT, evaluation / "assignment.json")
    live = (out / "project-bundle.capture" / "run").resolve()
    subjects = {}
    for path in sorted(delivery.glob("*.py")):
        if not path.name.startswith("test_"):
            subjects["run/" + path.resolve().relative_to(live).as_posix()] = digest(
                path
            )
    case = load(bundle / "case.json")
    case["evaluation"] = {
        "receipt": "evaluation/acceptance.json",
        "checker": "evaluation/checker.json",
        "subjects": subjects,
    }
    case_path = out / "project-graded.case.json"
    save(case_path, case)
    record = record_run.pack(raw, case_path, out / "project-bundle-graded")
    return {
        "artifacts": len(record["artifacts"]),
        "iterations": len(record["iterations"]),
        "subjects": len(subjects),
    }


def run_project(out: Path, report: dict) -> None:
    public, target = out / "public-inputs", out / "target"
    public_inputs(public)
    report["target_seed"] = make_target(target)
    bundle = out / "project-bundle"
    capture = bundle.with_name(bundle.name + ".capture")
    run_id = load(ASSIGNMENT)["project"]["run_id"]
    argv = [
        ROOT / ".venv/bin/python",
        ROOT / "scripts/capture_run.py",
        "--inputs",
        public,
        "--out",
        bundle,
        "--run-id",
        run_id,
        "--project-id",
        "uroboros-stress-20261127",
        "--family-id",
        "convoy-toll-records",
        "--split",
        "evaluation",
        "--",
        "--model",
        MODEL,
        "project",
        "--from-brief",
        "brief.txt",
        "--organization",
        "organization.json",
        "--target",
        target,
        *OPTIONS,
    ]
    report["project"] = stage = {"command": [str(a) for a in argv]}
    stage["process"] = owned(
        "campaign-owner-project", argv, ROOT, out / "project", PROJECT_TIMEOUT
    )
    first = (
        last_json(capture / "stdout.log")
        if (capture / "stdout.log").is_file()
        else None
    )
    stage["first"] = first
    try:
        stage["bundle"] = {"verified": bool(record_run.verify(bundle))}
    except (OSError, ValueError) as error:
        stage["bundle"] = {"verified": False, "error": str(error)}
    run_dir = capture / "run"
    stage["designs"] = design_evidence(run_dir) if run_dir.is_dir() else []
    evaluations = out / "evaluation"
    evaluations.mkdir()
    accepted, restored_accepted, restoration = (
        {"outcome": "unmeasured"},
        {"outcome": "unmeasured"},
        {},
    )
    if first and (run_dir / "project.json").is_file():
        delivered = bool(first.get("delivery"))
        if delivered:
            stage["acceptance_first"] = accepted = _accept(
                Path(first["delivery"]), evaluations / "first.acceptance.json"
            )
        restored_bundle = out / "project-bundle-restored"
        resume = [
            ROOT / ".venv/bin/python", ROOT / "scripts/capture_run.py", "--inputs", public, "--out", restored_bundle,
            "--run-id", run_id + ":restore", "--project-id", "uroboros-stress-20261127", "--family-id", "convoy-toll-records",
            "--split", "evaluation", "--resume-from", bundle, "--resume-at", run_dir.resolve(), "--",
            "--model", MODEL, "project", "--from-brief", "brief.txt", "--organization", "organization.json", "--target", target,
            *OPTIONS, "--resume",
        ]  # fmt: skip
        wrapped = detective.sandboxed(
            [str(a) for a in resume], out
        )  # network denied; writes only under the campaign folder
        if wrapped[0] != detective.SANDBOX_EXEC:
            raise ValueError("campaign:sandbox_unavailable")
        stage["restore_process"] = owned(
            "campaign-owner-restore", wrapped, ROOT, out / "restored", 1800
        )
        again = restored_bundle.with_name(restored_bundle.name + ".capture")
        second = (
            last_json(again / "stdout.log")
            if (again / "stdout.log").is_file()
            else None
        )
        try:
            restore_verified = bool(record_run.verify(restored_bundle))
        except (OSError, ValueError) as error:
            restore_verified = False
            stage["restore_bundle_error"] = str(error)
        before, after = (
            bundle / "raw/run/project.json",
            restored_bundle / "raw/run/project.json",
        )
        restoration = {
            "historical_result": second == {**first, "restored": True} and first.get("restored") is False,
            "checkpoint_unchanged": after.is_file() and before.read_bytes() == after.read_bytes(),
            "network": "denied", "restored_result": second, "bundle_verified": restore_verified,
            "checkpoint_sha256": digest(before),
        }  # fmt: skip
        if second and second.get("delivery"):
            stage["acceptance_restored"] = restored_accepted = _accept(
                Path(second["delivery"]),
                evaluations / "restored.acceptance.json",
                evaluations / "first.acceptance.json",
            )
        stage["restoration"] = restoration
        if delivered:
            stage["graded_bundle"] = graded_project_bundle(
                out,
                bundle,
                Path(first["delivery"]),
                {
                    "first": load(evaluations / "first.acceptance.json"),
                    "restoration": restoration,
                    "restored": load(evaluations / "restored.acceptance.json")
                    if (evaluations / "restored.acceptance.json").is_file()
                    else None,
                },
            )
            stage["placement"] = (
                {
                    "code": first.get("code"),
                    "commit": first.get("commit"),
                    "receipt": first.get("placement"),
                }
                if "placement" in first
                else {"code": "not_reached"}
            )
        else:
            stage["placement"] = {"code": "not_reached"}
    else:
        stage["placement"] = {"code": "not_reached"}
    stage["outcome"] = classify_project(first, restoration, accepted, restored_accepted)


def _accept(delivery: Path, receipt: Path, resume_of: Path | None = None) -> dict:
    argv = ["check", str(delivery), "--receipt", str(receipt)] + (
        ["--resume-of", str(resume_of)] if resume_of else []
    )
    code = grader.main(argv)
    result = load(receipt)
    return {
        "outcome": result["outcome"],
        "code": result.get("code"),
        "resume": result.get("resume"),
        "exit": code,
        "checks": len(result["checks"]),
        "combined_sha256": result.get("combined_sha256"),
        "receipt_sha256": digest(receipt),
    }


def run_sittings(out: Path, report: dict, practice: Path) -> None:
    assignment = load(ASSIGNMENT)
    folder = out / "practice"
    argv = [
        ROOT / ".venv/bin/python",
        "-B",
        ROOT / "experiments/stateful-build-20261127/run.py",
        "--practice",
        practice,
        "--out",
        folder,
    ]
    report["sittings"] = stage = {"command": [str(a) for a in argv]}
    stage["process"] = owned(
        "campaign-owner-sittings", argv, ROOT, out / "practice-run", SITTING_TIMEOUT
    )
    stage["tasks"] = {}
    for item in assignment["sittings"]:
        result = folder / item["task"] / "result.json"
        stage["tasks"][item["task"]] = (
            classify_sitting(load(result)) if result.is_file() else "no_level_started"
        )
    if (folder / "campaign.json").is_file():
        stage["handoff_exit"] = handoff_sittings.main(
            [
                str(folder),
                str(out / "practice-bundles"),
                "--label",
                assignment["sittings_label"],
                "--split",
                "development",
                "--practice",
                str(practice),
            ]
        )


def basis(label: str) -> dict:
    t = tools()
    return {
        "label": label,
        "model": t["model_snapshot"](),
        "source": t["source_snapshot"](),
        "runtime": t["runtime_snapshot"](),
        "git_head": head(ROOT),
        "assignment_sha256": digest(ASSIGNMENT),
    }


def launch(out: Path, go: Path, practice: Path, allow_dirty: bool, only: str) -> int:
    report: dict = {
        "format": "stress-campaign-run/1",
        "started": now(),
        "outcome": "interrupted",
        "campaign_id": "stress-20261127",
    }
    out.mkdir(parents=True)
    try:
        lock = os.open(out / "launch.lock", os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return 3
    os.close(lock)
    save(out / "campaign.json", report)
    try:
        changed = verify_assignment()
        if changed:
            raise ValueError("campaign:assignment_changed " + ",".join(changed))
        report["go"] = {
            "path": str(go),
            "sha256": digest(go) if go.is_file() else None,
            "content": read_signal(go),
        }
        report["dirty_entries"] = dirty(ROOT)
        if report["dirty_entries"] and not allow_dirty:
            raise ValueError("campaign:tree_not_clean")
        if detective.sandbox_state() != "sandboxed":
            raise ValueError("campaign:sandbox_unavailable")
        report["load_average_at_launch"] = os.getloadavg()
        initial = basis("before")
        save(out / "basis-before.json", initial)
        report["model_digest"], report["source_sha256"] = (
            initial["model"]["digest"],
            initial["source"]["sha256"],
        )
        # One task's instrument fault must not cancel the others: each stage records its own error and the run continues.
        stages = {
            "project": lambda: run_project(out, report),
            "sittings": lambda: run_sittings(out, report, practice),
        }
        for name, stage in stages.items():
            if only in ("all", name):
                try:
                    stage()
                except (
                    OSError,
                    ValueError,
                    KeyError,
                    TypeError,
                    subprocess.SubprocessError,
                ) as error:
                    report.setdefault(name, {}).update(
                        outcome="instrument_error", detail=str(error)
                    )
                    report.setdefault("stage_errors", {})[name] = str(error)
        final = basis("after")
        save(out / "basis-after.json", final)
        report["basis_stable"] = {
            k: initial[k] == final[k]
            for k in ("model", "source", "runtime", "git_head", "assignment_sha256")
        }
        if not all(report["basis_stable"].values()):
            report["outcome"] = "basis_changed"
        else:
            report["outcome"] = (
                "stage_error" if report.get("stage_errors") else "complete"
            )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as error:
        report.update(outcome="instrument_error", detail=str(error))
    finally:
        report["finished"] = now()
        save(out / "campaign.json", report)
    print(
        json.dumps(
            {
                "outcome": report["outcome"],
                "receipt": str(out / "campaign.json"),
                "project": report.get("project", {}).get("outcome"),
                "sittings": report.get("sittings", {}).get("tasks"),
            }
        )
    )
    return 0 if report["outcome"] == "complete" else 1


def watch(out: Path, go: Path, practice: Path, poll: float, allow_dirty: bool) -> int:
    while True:
        try:
            read_signal(go)
        except ValueError as error:
            if str(error) == "campaign:no_acceptance_go":
                time.sleep(poll)
                continue
            if str(error) == "campaign:go_names_another_export":
                export = Path(load(go)["export"])
                argv = [
                    str(export / ".venv/bin/python"),
                    str(export / "experiments/stress-20261127/campaign.py"),
                    "launch",
                    "--out",
                    str(out),
                    "--go",
                    str(go),
                    "--practice",
                    str(practice),
                ] + (["--allow-dirty"] if allow_dirty else [])
                os.execv(argv[0], argv)
            print(json.dumps({"watch": "refused", "code": str(error)}))
            return 2
        return launch(out, go, practice, allow_dirty, "all")


# ---- publish -----------------------------------------------------------------------------------------------------


def publish(out: Path, dest: Path) -> dict:
    dest.mkdir(parents=True)
    manifest: dict = {
        "format": "stress-campaign-results/1",
        "source": str(out),
        "files": {},
    }
    bundles = [
        p for p in sorted(out.iterdir()) if p.is_dir() and (p / "record.json").is_file()
    ]
    bundles += [
        q
        for parent in sorted(out.glob("practice-bundles"))
        for q in sorted(parent.iterdir())
        if (q / "record.json").is_file()
    ]
    for bundle in bundles:
        record_run.verify(bundle)
        name = f"{bundle.parent.name + '-' if bundle.parent != out else ''}{bundle.name}-corpus-v2.tar.gz"
        with tarfile.open(dest / name, "w:gz", compresslevel=9) as archive:
            archive.add(bundle, arcname="bundle")
        manifest["files"][name] = digest(dest / name)
    for source in [
        out / "campaign.json",
        out / "preflight.json",
        out / "basis-before.json",
        out / "basis-after.json",
        *sorted((out / "evaluation").glob("*.json")),
    ]:
        if source.is_file():
            shutil.copyfile(source, dest / source.name)
            manifest["files"][source.name] = digest(dest / source.name)
    save(dest / "manifest.json", manifest)
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("freeze")
    for name in ("prepare", "launch", "watch", "publish"):
        sub = modes.add_parser(name)
        sub.add_argument("--out", type=Path, required=True)
        if name != "publish":
            sub.add_argument("--practice", type=Path, default=PRACTICE)
        if name == "prepare":
            sub.add_argument("--no-sittings", action="store_true")
            sub.add_argument(
                "--no-replay",
                action="store_true",
                help="skip the inference-disabled replay of the archived frozen sitting",
            )
        if name in ("launch", "watch"):
            sub.add_argument("--go", type=Path, default=GO)
            sub.add_argument("--allow-dirty", action="store_true")
        if name == "launch":
            sub.add_argument(
                "--only", choices=("all", "project", "sittings"), default="all"
            )
        if name == "watch":
            sub.add_argument("--poll", type=float, default=60)
        if name == "publish":
            sub.add_argument("--dest", type=Path, required=True)
    args = parser.parse_args(argv)
    if args.command == "freeze":
        save(ASSIGNMENT, {**frozen(), "frozen_at": now()})
        print(json.dumps({"assignment": str(ASSIGNMENT), "sha256": digest(ASSIGNMENT)}))
        return 0
    if args.command == "prepare":
        result = prepare(
            args.out.resolve(),
            args.practice.resolve(),
            not args.no_sittings,
            not args.no_replay,
        )
        print(
            json.dumps(
                {
                    "ready": result["ready"],
                    "receipt": str(args.out.resolve() / "preflight.json"),
                }
            )
        )
        return 0 if result["ready"] else 1
    if args.command == "launch":
        return launch(
            args.out.resolve(),
            args.go.resolve(),
            args.practice.resolve(),
            args.allow_dirty,
            args.only,
        )
    if args.command == "watch":
        return watch(
            args.out.resolve(),
            args.go.resolve(),
            args.practice.resolve(),
            args.poll,
            args.allow_dirty,
        )
    print(
        json.dumps(publish(args.out.resolve(), args.dest.resolve())["files"], indent=2)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
