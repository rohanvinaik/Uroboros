"""Run stock Uroboros on a progressive public-class brief and independently replay its selection.

The supplied practice checkout owns descriptions, visibility, unlocks and grades. The installed
Uroboros entry point owns the writer, retries and selection. The driver only transports files.
Run with --prepare to validate initial inputs without starting a model or reading a later level.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from uroboros.harness import detective

ROOT = Path(__file__).resolve().parents[2]
PROBLEMS = ("in_memory_database", "integer_container")


def save(path, value):
    temporary = path.with_suffix(".tmp")
    temporary.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def implementation_digest():
    value = hashlib.sha256()
    for path in sorted((ROOT / "uroboros").rglob("*.py")):
        value.update(str(path.relative_to(ROOT)).encode() + b"\0")
        value.update(path.read_bytes() + b"\0")
    return value.hexdigest()


def start_workspace(api, problem, folder):
    folder.mkdir(parents=True, exist_ok=False)
    api.WORKSPACES = folder / "workspaces"
    api.start(problem, fresh=True)
    return api.folder(problem)


def validate_locked(problem, ws, level):
    files = {problem.meta["interface_file"], "main.sh", "run_single_test.sh"}
    found = {p.name for p in (ws / "tests").glob("level_*_tests.py")}
    required = {f"level_{n}_tests.py" for n in range(1, level + 1)}
    if found != required:
        raise RuntimeError(f"Incorrect unlocked tests: {found}, expected {required}")
    expected = {ws / name: problem.root / "files" / name for name in files}
    expected.update(
        {
            ws / "tests" / f"level_{n}_tests.py": problem.level_tests(n)
            for n in range(1, level + 1)
        }
    )
    observed = {str(path.relative_to(ws)): digest(path) for path in expected}
    if any(digest(path) != digest(original) for path, original in expected.items()):
        raise RuntimeError("The locked materials differ from the practice bank.")
    return observed


def problem_inputs(problem, level, examples_text):
    parts = [
        problem.meta.get("instructions")
        or f"Your task is to implement {problem.meta['subject']}."
    ]
    active = ["__init__"]
    for number in range(1, level + 1):
        section = problem.level_section(number)
        for line in section.splitlines():
            if line.startswith("- `") and "`" in line[3:]:
                declaration = line.split("`", 2)[1]
                if "(self" in declaration:
                    fn = ast.parse(f"def {declaration}: pass").body[0]
                    if fn.name not in active:
                        active.append(fn.name)
        examples = examples_text(problem.level_examples(number))
        parts.append(
            f"## Level {number}\n\n" + section.replace("{{examples}}", examples)
        )
    if len(active) == 1:
        raise ValueError("No public method declaration in the unlocked requirements.")
    return "\n\n".join(parts), active


def prepare(problem, ws, level, episode, practice, attempts, examples_text):
    episode.mkdir()
    locked = validate_locked(problem, ws, level)
    prose, methods = problem_inputs(problem, level, examples_text)
    brief = episode / "brief.txt"
    brief.write_text(prose)
    interface = ws / problem.meta["interface_file"]
    current = ws / problem.meta["impl_file"]
    starter = episode / current.name
    shutil.copyfile(current, starter)
    command = [
        str(ROOT / ".venv/bin/uroboros"),
        "--model",
        "qwen3.5-4b",
        "build",
        str(brief),
        "--path",
        current.name,
        "--interface",
        str(interface),
        "--starter",
        str(starter),
        "--out",
        str(episode / "build"),
        "--interface-attempts",
        str(attempts),
        "--behavior-python",
        str(practice / ".venv/bin/python"),
    ]
    for name in methods:
        command.extend(["--method", name])
    for n in range(1, level + 1):
        command.extend(["--behavior-test", str(ws / "tests" / f"level_{n}_tests.py")])
    record = {
        "level": level,
        "command": command,
        "interface_sha256": digest(interface),
        "starter_sha256": digest(starter),
        "brief_sha256": digest(brief),
        "methods": methods,
        "locked_files": locked,
        "uroboros_python_sha256": implementation_digest(),
    }
    save(episode / "input.json", record)
    return record


def sandboxed_subprocess(command, folder, timeout):
    if detective.sandbox_state() != "sandboxed":
        raise RuntimeError("The grading sandbox is unavailable.")
    process = subprocess.run(
        detective.sandboxed(command, folder),
        capture_output=True,
        text=True,
        check=True,
        timeout=timeout,
    )
    return json.loads(process.stdout)


def grade(practice, problem, folder):
    code = """import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from app import runner, workspace
from app.problems import load
workspace.WORKSPACES = Path(sys.argv[2])
p = load(sys.argv[3])
print(json.dumps(runner.submit(p, workspace.load_state(p))))
"""
    return sandboxed_subprocess(
        [
            str(practice / ".venv/bin/python"),
            "-B",
            "-c",
            code,
            str(practice),
            str(folder / "workspaces"),
            problem.id,
        ],
        folder,
        20,
    )


def all_unlocked_passed(grade, level):
    rows = grade["levels"]
    return (
        not grade["verdict"]
        and [r["level"] for r in rows] == list(range(1, level + 1))
        and all(r["passed"] == r["total"] and r["total"] > 0 for r in rows)
    )


def replay(practice, api, problem, folder, frozen, passed_levels):
    ws = start_workspace(api, problem, folder)
    source = ws / problem.meta["impl_file"]
    shutil.copyfile(frozen, source)
    record = {"source_sha256": digest(source), "levels": []}
    for n in range(1, passed_levels + 1):
        locked = validate_locked(problem, ws, n)
        checked = grade(practice, problem, folder)
        save(folder / f"level_{n}.json", checked)
        validate_locked(problem, ws, checked["opened_level"] or n)
        record["levels"].append(
            {
                "level": n,
                "score": checked["score"],
                "tests": checked["levels"],
                "locked_files": locked,
            }
        )
        if not all_unlocked_passed(checked, n):
            raise RuntimeError(f"Frozen source failed a previously passed level {n}.")
    if digest(source) != record["source_sha256"]:
        raise RuntimeError("Frozen source changed during replay.")
    if passed_levels == problem.level_count:
        checker = Path(__file__).with_name("holdout.py")
        record["holdout"] = sandboxed_subprocess(
            [
                str(practice / ".venv/bin/python"),
                "-B",
                str(checker),
                problem.id,
                str(ws),
                str(problem.root / "solution" / "solution.py"),
                problem.meta["impl_class"],
                str(source),
            ],
            folder,
            30,
        )
    save(folder / "receipt.json", record)
    return record


def one_level(
    practice, api, problem, ws, level, episode, args, examples_text, deadline
):
    if api.load_state(problem)["level"] != level:
        raise RuntimeError(
            "Replica unlock state disagrees with the build being requested."
        )
    entry = prepare(problem, ws, level, episode, practice, args.attempts, examples_text)
    if args.prepare:
        return {"outcome": "prepared", "level": level}
    begin = time.monotonic()
    with (episode / "build.log").open("w") as log:
        process = subprocess.run(
            entry["command"],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            timeout=max(0, deadline - begin),
            check=False,
        )
    basis_changed = implementation_digest() != entry["uroboros_python_sha256"]
    row = {
        "level": level,
        "seconds": round(time.monotonic() - begin, 2),
        "build_exit": process.returncode,
        "implementation_changed_during_build": basis_changed,
    }
    receipt = episode / "build" / "build.json"
    if not receipt.is_file():
        return {**row, "outcome": "build_receipt_missing"}
    build = json.loads(receipt.read_text())
    row.update(build_outcome=build["outcome"], build_stage=build["stage"])
    if process.returncode or build["outcome"] != "checked_histories":
        return {**row, "outcome": "build_stopped"}
    selected = Path(build["selected"]).resolve(strict=True)
    if (
        not selected.is_relative_to((episode / "build").resolve())
        or not selected.is_file()
    ):
        raise ValueError("Selected source must be a file in the current build.")
    impl = ws / problem.meta["impl_file"]
    if digest(impl) != entry["starter_sha256"]:
        raise RuntimeError("Build modified the assessment workspace implementation.")
    validate_locked(problem, ws, level)
    shutil.copyfile(selected, impl)
    row.update(selected=str(selected), selected_sha256=digest(impl))
    submission = grade(practice, problem, episode.parent)
    save(episode / "submission.json", submission)
    validate_locked(problem, ws, submission["opened_level"] or level)
    if digest(impl) != row["selected_sha256"]:
        raise RuntimeError("Submission bytes changed during grading.")
    passed = all_unlocked_passed(submission, level)
    row.update(
        score=submission["score"],
        tests=submission["levels"],
        verdict=submission["verdict"],
    )
    if time.monotonic() > deadline:
        return {**row, "outcome": "deadline"}
    if not passed:
        return {**row, "outcome": "external_grade_failed"}
    if level == problem.level_count and not submission["all_done"]:
        raise RuntimeError("The grader did not record the final level.")
    return {**row, "outcome": "passed"}


def sit(practice, api, problem, folder, args, examples_text):
    ws = start_workspace(api, problem, folder)
    started = time.monotonic()
    deadline = started + 60 * problem.minutes
    summary = {
        "task": problem.id,
        "profile": "qwen3.5-4b",
        "passed_levels": 0,
        "levels": [],
        "limit_minutes": problem.minutes,
        "mode": "prepare" if args.prepare else "native_build",
        "git_head": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
        ).strip(),
    }
    frozen = None
    previous_digest = digest(problem.root / "files" / problem.meta["impl_file"])
    for n in range(1, problem.level_count + 1):
        if digest(ws / problem.meta["impl_file"]) != previous_digest:
            raise RuntimeError(
                "Starter is neither the original stub nor the previously selected bytes."
            )
        try:
            row = one_level(
                practice,
                api,
                problem,
                ws,
                n,
                folder / f"L{n}",
                args,
                examples_text,
                deadline,
            )
        except subprocess.TimeoutExpired:
            row = {"level": n, "outcome": "time_limit"}
        summary["levels"].append(row)
        summary["seconds"] = round(time.monotonic() - started, 2)
        summary["outcome"] = row["outcome"]
        if row["outcome"] == "passed":
            summary["passed_levels"] = n
            frozen = Path(row["selected"])
            previous_digest = row["selected_sha256"]
        save(folder / "result.json", summary)
        print(
            problem.id,
            n,
            row["outcome"],
            row.get("score"),
            summary["seconds"],
            flush=True,
        )
        if row["outcome"] != "passed":
            break
    if frozen:
        summary["replay"] = replay(
            practice, api, problem, folder / "replay", frozen, summary["passed_levels"]
        )
        save(folder / "result.json", summary)
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--practice", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--task", choices=PROBLEMS, action="append")
    parser.add_argument("--attempts", type=int, default=8)
    parser.add_argument("--prepare", action="store_true")
    args = parser.parse_args()
    practice = args.practice.resolve(strict=True)
    sys.path.insert(0, str(practice))
    from app import workspace
    from app.problems import load
    from tools.blind_kit import examples_text

    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    summaries = []
    for pid in args.task or PROBLEMS:
        summaries.append(
            sit(practice, workspace, load(pid), out / pid, args, examples_text)
        )
        save(out / "campaign.json", summaries)
    return (
        0
        if args.prepare
        or all(
            r["passed_levels"] == len(load(r["task"]).meta["levels"]) for r in summaries
        )
        else 1
    )


if __name__ == "__main__":
    sys.exit(main())
