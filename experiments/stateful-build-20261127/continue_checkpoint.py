"""Continue one native sitting from its independently passed L3 selection.

--prior is the original task directory containing result.json and L1 through L3.
--prepare performs the full provenance check, independently regrades the frozen
selection through the ordinary unlocks, and writes the L4 invocation without inference.
It stops there with outcome "prepared" (exit 0): no build command is run and no L4 build
directory is created. Without it the same checks run and L4 then starts a live build.

--prior must be the original sitting in place. Its receipts record absolute paths for each
level's selected candidate and invocation, so a relocated archive extraction is refused.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import run


def read(path):
    return json.loads(path.read_bytes())


def require(condition, message):
    if not condition:
        raise ValueError(message)


def seconds(value):
    require(
        type(value) in (float, int) and math.isfinite(value) and value >= 0,
        "Missing or invalid recorded elapsed time.",
    )
    return value


def native_selection(episode, row, impl):
    """Bind the independent grading summary to the observed, locally selected candidate."""
    build = read(episode / "build/build.json")
    source = Path(build["selected"]).resolve(strict=True)
    require(
        source == Path(row["selected"]).resolve(strict=True)
        and source.parent.name == "candidate"
        and source.name == impl
        and source.parents[2] == (episode / "build").resolve()
        and re.fullmatch(r"attempt_[0-9]+", source.parents[1].name),
        "Selection is outside this level's native candidate directory.",
    )
    digest = run.digest(source)
    require(
        build["outcome"] == row["build_outcome"] == "checked_histories"
        and build["stage"] == row["build_stage"] == "interface_check"
        and build["selected_sha256"] == row["selected_sha256"] == digest
        and row["build_exit"] == 0
        and row["implementation_changed_during_build"] is False,
        "Native build and grading source receipts disagree.",
    )
    attempt_dir = source.parents[1]
    decision = read(attempt_dir / "decision.json")
    require(
        decision in build["attempts"]
        and decision["number"] == int(attempt_dir.name.split("_")[1])
        and decision["model"] == "qwen3.5:4b"
        and decision["candidate"] == digest
        and decision["selected"] is True
        and (attempt_dir / "request.json").is_file()
        and (attempt_dir / "reply.txt").is_file(),
        "Missing native 4B selection evidence.",
    )
    submission = read(episode / "submission.json")
    n = row["level"]
    require(
        row["outcome"] == "passed"
        and row["tests"] == submission["levels"]
        and row["score"] == submission["score"]
        and submission["opened_level"] == n + 1
        and run.all_unlocked_passed(submission, n),
        "Prior independent grade did not unlock the next level.",
    )
    return source


def checkpoint(prior, problem):
    summary = read(prior / "result.json")
    require(
        summary["mode"] == "native_build"
        and summary["task"] == problem.id
        and summary["profile"] == "qwen3.5-4b"
        and summary["passed_levels"] >= 3
        and summary["limit_minutes"] == problem.minutes
        and problem.level_count == 4,
        "Wrong native sitting, profile, clock, or passed level.",
    )
    rows = summary["levels"][:3]
    require([r["level"] for r in rows] == [1, 2, 3], "Missing prior level chain.")
    elapsed = seconds(summary["seconds"])
    build_seconds = sum(seconds(row["seconds"]) for row in rows)
    # Four rounded durations (three level intervals plus the total) allow two hundredths.
    require(elapsed + 0.02 >= build_seconds, "Contradictory prior clock receipts.")
    impl = problem.meta["impl_file"]
    previous = run.digest(problem.root / "files" / impl)
    receipts = {}
    for n, row in enumerate(rows, 1):
        episode = prior / f"L{n}"
        entry = read(episode / "input.json")
        require(
            entry["level"] == n
            and entry["starter_sha256"] == previous
            and run.digest(episode / impl) == previous,
            "Broken native starter chain.",
        )
        source = native_selection(episode, row, impl)
        previous = run.digest(source)
        receipts[f"L{n}"] = {
            name: run.digest(episode / name)
            for name in ("input.json", "build/build.json", "submission.json")
        }
    return source, {
        "sitting": str(prior),
        "source": str(source),
        "source_sha256": previous,
        "result_sha256": run.digest(prior / "result.json"),
        "level_receipts": receipts,
        "recorded_elapsed_seconds": elapsed,
        "level_1_to_3_build_seconds": round(build_seconds, 2),
    }


def verify_public(problem, workspace, level, prior, practice, examples_text):
    """Compare a formerly unlocked writer surface against today's independently unlocked input."""
    episode = prior / f"L{level}"
    entry = read(episode / "input.json")
    locked = run.validate_locked(problem, workspace, level)
    prose, methods = run.problem_inputs(problem, level, examples_text)
    require(
        locked == entry["locked_files"]
        and entry["interface_sha256"] == locked[problem.meta["interface_file"]]
        and (episode / "brief.txt").read_text() == prose
        and run.digest(episode / "brief.txt") == entry["brief_sha256"]
        and methods == entry["methods"],
        "Public files, declarations or prose changed since prior native sitting.",
    )
    impl = problem.meta["impl_file"]
    old_ws = prior / "workspaces" / problem.id
    command = [
        str(run.ROOT / ".venv/bin/uroboros"),
        "--model",
        "qwen3.5-4b",
        "build",
        str(episode / "brief.txt"),
        "--path",
        impl,
        "--interface",
        str(old_ws / problem.meta["interface_file"]),
        "--starter",
        str(episode / impl),
        "--out",
        str(episode / "build"),
        "--interface-attempts",
        "8",
        "--behavior-python",
        str(practice / ".venv/bin/python"),
    ]
    for method in methods:
        command.extend(["--method", method])
    for n in range(1, level + 1):
        command.extend(
            ["--behavior-test", str(old_ws / "tests" / f"level_{n}_tests.py")]
        )
    require(
        entry["command"] == command,
        "Prior invocation differs from native public-only policy.",
    )
    return locked


def continuation(practice, api, problem, prior, out, args, examples_text):
    began = time.monotonic()
    source, origin = checkpoint(prior, problem)
    deadline = began + 60 * problem.minutes - origin["recorded_elapsed_seconds"]
    require(deadline > time.monotonic(), "Original sitting exhausted its clock.")
    workspace = run.start_workspace(api, problem, out)
    impl = workspace / problem.meta["impl_file"]
    require(
        run.digest(impl) == run.digest(problem.root / "files" / impl.name),
        "New workspace did not start with the public stub.",
    )
    shutil.copyfile(source, impl)
    report = {
        "mode": "checkpoint_continuation",
        "task": problem.id,
        "profile": "qwen3.5-4b",
        "attempts": 8,
        "prior": origin,
        "limit_minutes": problem.minutes,
        "unlocks": [],
        "levels": [],
        "uroboros_python_sha256": run.implementation_digest(),
    }

    def persist():
        elapsed = time.monotonic() - began
        report["new_elapsed_seconds"] = round(elapsed, 2)
        report["charged_seconds"] = round(
            elapsed + origin["recorded_elapsed_seconds"], 2
        )
        run.save(out / "result.json", report)

    for n in range(1, 4):
        require(
            api.load_state(problem)["level"] == n
            and run.digest(impl) == origin["source_sha256"],
            "Checkpoint bytes or unlock state changed.",
        )
        locked = verify_public(problem, workspace, n, prior, practice, examples_text)
        result = run.grade(practice, problem, out)
        run.save(out / f"unlock_{n}.json", result)
        require(
            run.all_unlocked_passed(result, n)
            and result["opened_level"] == n + 1
            and run.digest(impl) == origin["source_sha256"],
            "Exact frozen selection failed independent regrade.",
        )
        report["unlocks"].append(
            {
                "level": n,
                "source_sha256": run.digest(impl),
                "locked_files": locked,
                "tests": result["levels"],
            }
        )
        persist()
    if time.monotonic() >= deadline:
        row = {"level": 4, "outcome": "time_limit_before_build"}
    else:
        try:
            row = run.one_level(
                practice,
                api,
                problem,
                workspace,
                4,
                out / "L4",
                args,
                examples_text,
                deadline,
            )
        except subprocess.TimeoutExpired:
            row = {"level": 4, "outcome": "time_limit"}
    report["levels"].append(row)
    report["outcome"] = row["outcome"]
    persist()
    if row["outcome"] == "passed":
        # As in the cold driver, independent frozen replay and held-out checks happen after submission.
        report["elapsed_through_submission_seconds"] = report["charged_seconds"]
        report["replay"] = run.replay(
            practice, api, problem, out / "replay", Path(row["selected"]), 4
        )
        persist()
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--practice", type=Path, required=True)
    parser.add_argument("--prior", type=Path, required=True)
    parser.add_argument("--task", choices=run.PROBLEMS, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    args.attempts = 8
    practice = args.practice.resolve(strict=True)
    sys.path.insert(0, str(practice))
    from app import workspace
    from app.problems import load
    from tools.blind_kit import examples_text

    report = continuation(
        practice,
        workspace,
        load(args.task),
        args.prior.resolve(strict=True),
        args.out.resolve(),
        args,
        examples_text,
    )
    print(
        json.dumps(
            {
                "mode": report["mode"],
                "task": args.task,
                "outcome": report["outcome"],
                "result": str(args.out / "result.json"),
            }
        )
    )
    return 0 if report["outcome"] in ("prepared", "passed") else 1


if __name__ == "__main__":
    sys.exit(main())
