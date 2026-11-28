"""Turn each sitting written by experiments/stateful-build-20261127/run.py into a verified v2 run-record bundle.

Usage: python handoff_sittings.py CAMPAIGN_DIR OUT_DIR --label NAME --split {development,evaluation,unassigned}
                                  [--family-prefix PREFIX] [--practice CHECKOUT]

This is a mechanical adapter over scripts/record_run.py (pack, then verify). It neither runs nor changes the writer, the
driver or the grader. For each sitting (CAMPAIGN_DIR/<task>/ with result.json) it stages, per level: brief.txt, input.json,
the starter source, build.log and the whole native build/ tree. That tree already holds brief.json, which carries the
interface source, the unlocked tests and the starter exactly as the writer received them, so no practice file is copied.
The sitting folder is not claimed to be public: result.json, submission.json and replay/ are never copied wholesale.

Grades enter only as an attributed evaluation kept outside the public inputs and execution roots, and only for a level
whose selected source bytes equal the graded claim and sit inside that level's build/ (found by relative path inside the
build, which also holds after the tree is moved). Otherwise the grade is withheld and recorded as unattributed with its
reason. A stopped, refused or unscored sitting yields a bundle with no evaluation: a stop is a result, not a missing file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import record_run

FORMAT = "stress-sitting-handoff/1"
PROJECT = "uroboros-stateful-build-20261127"
IGNORE = shutil.ignore_patterns("__pycache__", ".DS_Store")
# Row outcomes decided before any grade existed; any other outcome comes from a submitted, graded source.
PRE_GRADE = {"prepared", "build_receipt_missing", "build_stopped", "time_limit"}
CHECKER_FILES = (
    ROOT / "experiments/stateful-build-20261127/holdout.py",
    ROOT / "experiments/stateful-build-20261127/run.py",
)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )


def stage_level(episode: Path, dest: Path, number: int):
    """Copy a level's public materials and native tree. Returns (input names, original command)."""
    invocation = read(episode / "input.json")
    brief = episode / "brief.txt"
    if sha(brief) != invocation["brief_sha256"]:
        raise ValueError(f"original brief changed at {episode}")
    dest.mkdir(parents=True)
    command = invocation.get("command", [])
    names = ["brief.txt", "input.json"]
    if "--path" in command[:-1]:
        starter = command[command.index("--path") + 1]
        if (episode / starter).is_file() and starter not in names:
            names.append(starter)
    for name in names:
        shutil.copyfile(episode / name, dest / name)
    if (episode / "build.log").is_file():
        shutil.copyfile(episode / "build.log", dest / "build.log")
    if (episode / "build").is_dir():
        shutil.copytree(episode / "build", dest / "build", symlinks=True, ignore=IGNORE)
    return [f"L{number}/{name}" for name in names], command


def relative_to_build(selected: str, episode: Path, built: dict) -> Path | None:
    """The selected path inside this level's build, at its present or (when recorded) its original location."""
    bases = [episode / "build"]
    recorded = built.get("artifacts", {}).get("build")
    if isinstance(recorded, str) and recorded:
        bases.append(Path(recorded).parent)
    for base in bases:
        try:
            return Path(selected).resolve().relative_to(base.resolve())
        except (OSError, ValueError):
            continue
    return None


def attribute(episode: Path, raw: Path, row: dict) -> dict | None:
    """None when this level was never graded; otherwise an attributed grade or a withheld one with its reason."""
    if "score" not in row:
        return None
    number = row["level"]
    submission = episode / "submission.json"
    if not submission.is_file():
        return {
            "level": number,
            "attributed": False,
            "reason": "submission receipt missing",
        }
    receipt = episode / "build" / "build.json"
    built = read(receipt) if receipt.is_file() else {}
    selected = built.get("selected")
    if not isinstance(selected, str):
        return {
            "level": number,
            "attributed": False,
            "reason": "no selected source in native receipt",
        }
    relative = relative_to_build(selected, episode, built)
    if relative is None:
        return {
            "level": number,
            "attributed": False,
            "reason": "selected source is outside this level build",
        }
    name = f"L{number}/build/{relative.as_posix()}"
    if not (raw / name).is_file():
        return {
            "level": number,
            "attributed": False,
            "reason": "selected source not staged",
        }
    actual = sha(raw / name)
    if {row.get("selected_sha256"), built.get("selected_sha256")} != {actual}:
        return {
            "level": number,
            "attributed": False,
            "reason": "selected source digest differs from the graded claim",
        }
    return {
        "level": number,
        "attributed": True,
        "source": name,
        "source_sha256": actual,
        "scope": "tests unlocked at this level when it was submitted",
        "submission": read(submission),
    }


def evaluation(
    summary: dict, graded: list[dict], raw: Path, practice: Path | None
) -> dict:
    """Write the grader's receipt and checker description beside the staged tree; return the case's evaluation entry."""
    replay = summary.get("replay")
    final = next(
        (g for g in graded if g["level"] == summary.get("passed_levels")), None
    )
    if replay is None:
        fresh = None
    elif (
        final
        and final["attributed"]
        and replay.get("source_sha256") == final["source_sha256"]
    ):
        fresh = {
            "attributed": True,
            "source_sha256": final["source_sha256"],
            "scope": "fresh replay of this exact source; the holdout comparison applies only to it",
            "record": replay,
        }
    else:
        fresh = {
            "attributed": False,
            "reason": "replay source does not match an attributed final source",
        }
    write(
        raw / "evaluation" / "receipt.json",
        {
            "format": "stateful-build-evaluation/1",
            "issuer": "practice checkout grader (app.runner.submit) invoked by run.py; holdout comparison by holdout.py",
            "levels": [
                g
                if g["attributed"]
                else {k: g[k] for k in ("level", "attributed", "reason")}
                for g in graded
            ],
            "fresh_replay": fresh,
        },
    )
    instruments = {}
    for path in CHECKER_FILES:
        shutil.copyfile(path, raw / "evaluation" / path.name)
        instruments[path.name] = sha(path)
    checker = {
        "grader": "app.runner.submit in the practice checkout, run in the sandbox by run.py",
        "instruments_bundled": instruments,
        "reference_standing": "the practice reference solution is not bundled; its digest is in the holdout record",
        "standing": "operator-run grader; hidden practice material is not part of this bundle",
    }
    if practice is not None:
        runner = practice / "app" / "runner.py"
        checker["practice_runner_sha256"] = (
            sha(runner) if runner.is_file() else "unavailable"
        )
    write(raw / "evaluation" / "checker.json", checker)
    subjects = {g["source"]: g["source_sha256"] for g in graded if g["attributed"]}
    return {
        "receipt": "evaluation/receipt.json",
        "checker": "evaluation/checker.json",
        "subjects": subjects,
    }


def convert(
    sitting: Path,
    out: Path,
    label: str,
    split: str,
    family: str | None = None,
    practice: Path | None = None,
) -> dict:
    summary = read(sitting / "result.json")
    if summary.get("mode") != "native_build":
        raise ValueError(f"{sitting}: not a native_build sitting")
    task, rows = summary["task"], summary["levels"]
    if not rows:
        raise ValueError(f"{sitting}: no level was started")
    with tempfile.TemporaryDirectory(prefix=".handoff-") as scratch:
        raw = Path(scratch) / "raw"
        raw.mkdir()
        inputs, roots, graded = [], [], []
        for row in rows:
            n = row["level"]
            got, _command = stage_level(sitting / f"L{n}", raw / f"L{n}", n)
            inputs += got
            roots.append(f"L{n}/build")
            record = attribute(sitting / f"L{n}", raw, row)
            if record:
                graded.append(record)
        withheld = [
            {"level": g["level"], "reason": g["reason"]}
            for g in graded
            if not g["attributed"]
        ]
        write(
            raw / "handoff" / "provenance.json",
            {
                "format": FORMAT,
                "task": task,
                "profile": summary.get("profile"),
                "mode": summary["mode"],
                "git_head": summary.get("git_head"),
                "limit_minutes": summary.get("limit_minutes"),
                "source_campaign_folder": str(sitting.resolve()),
                "result_json_sha256": sha(sitting / "result.json"),
                "public_note": "Only the listed files were copied; the source folder is not claimed public.",
                "levels": [
                    {
                        "level": r["level"],
                        "seconds": r.get("seconds"),
                        "build_exit": r.get("build_exit"),
                        "build_outcome": r.get("build_outcome"),
                        "build_stage": r.get("build_stage"),
                        "implementation_changed_during_build": r.get(
                            "implementation_changed_during_build"
                        ),
                        "status": r["outcome"]
                        if r["outcome"] in PRE_GRADE
                        else "selected_source_submitted",
                    }
                    for r in rows
                ],
                "grades_withheld_unattributed": withheld,
                "copied_files": sorted(
                    p.relative_to(raw).as_posix() for p in raw.rglob("*") if p.is_file()
                ),
            },
        )
        case = {
            "run_id": f"{label}:{task}",
            "project_id": PROJECT,
            "family_id": family or task,
            "split": split,
            "mode": "live",
            "entrypoint": "build",
            "inputs": inputs,
            "execution_roots": roots,
            "provenance": "handoff/provenance.json",
        }
        if any(g["attributed"] for g in graded):
            case["evaluation"] = evaluation(summary, graded, raw, practice)
        case_path = Path(scratch) / "case.json"
        write(case_path, case)
        record_run.pack(raw, case_path, out / task)
    return record_run.verify(out / task)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("campaign", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--label",
        required=True,
        help="unique run label, assigned before the outcome is known",
    )
    parser.add_argument(
        "--split", required=True, choices=["development", "evaluation", "unassigned"]
    )
    parser.add_argument(
        "--practice",
        type=Path,
        help="practice checkout, only to record its runner digest",
    )
    args = parser.parse_args(argv)
    campaign = args.campaign.resolve(strict=True)
    sittings = sorted(p for p in campaign.iterdir() if (p / "result.json").is_file())
    if not sittings:
        print("no sittings with result.json", file=sys.stderr)
        return 1
    failed = False
    for sitting in sittings:
        try:
            record = convert(
                sitting,
                args.out.resolve(),
                args.label,
                args.split,
                practice=args.practice,
            )
        except (OSError, ValueError, KeyError) as exc:
            print(f"{sitting.name}: {exc}", file=sys.stderr)
            failed = True
            continue
        print(
            json.dumps(
                {
                    "task": sitting.name,
                    "run_id": record["case"]["run_id"],
                    "artifacts": len(record["artifacts"]),
                    "iterations": len(record["iterations"]),
                    "evaluated": "evaluation" in record["case"],
                }
            )
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
