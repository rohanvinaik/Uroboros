"""Keep the live selection, grades and recorded model exchanges needed for an offline build replay."""

import argparse
import hashlib
import json
import shutil
import tarfile
from pathlib import Path

from experience import index_bundle
from run import digest, save


def read(path):
    return json.loads(path.read_text())


def supplement(raw, output):
    """Bind original console logs, source inputs and observer snapshots to the existing archive."""
    primary = output / "live-evidence.tar.gz"
    identity = digest(primary)
    if identity != read(output / "index.json")["bundle_sha256"]:
        raise ValueError("Primary archive digest differs from its recorded identity.")
    with tarfile.open(primary) as saved:
        archived = set(saved.getnames())
        for name in archived:
            if hashlib.sha256(saved.extractfile(name).read()).hexdigest() != digest(
                raw / name
            ):
                raise ValueError(f"Archived evidence changed at {name}")
    files = set()
    for task in read(raw / "campaign.json"):
        folder = raw / task["task"]
        for row in task["levels"]:
            episode = folder / f"L{row['level']}"
            invocation = read(episode / "input.json")
            if digest(episode / "brief.txt") != invocation["brief_sha256"]:
                raise ValueError(f"Original brief changed at {episode}")
            if not (episode / "build.log").is_file():
                raise FileNotFoundError(episode / "build.log")
            files.update(
                path
                for path in episode.rglob("*")
                if path.is_file()
                and "__pycache__" not in path.parts
                and path.name != ".DS_Store"
            )
        files.update((folder / "replay").glob("level_*.json"))
    extra = sorted(
        path for path in files if path.relative_to(raw).as_posix() not in archived
    )
    bundle = output / "raw-run-files.tar.gz"
    with tarfile.open(bundle, "x:gz", compresslevel=9) as saved:
        for path in extra:
            saved.add(path, arcname=path.relative_to(raw), recursive=False)
    with tarfile.open(bundle) as saved:
        for path in extra:
            name = path.relative_to(raw).as_posix()
            if hashlib.sha256(saved.extractfile(name).read()).hexdigest() != digest(
                path
            ):
                raise ValueError(f"Supplement verification failed at {name}")
    save(
        output / "raw-run-files.json",
        {
            "primary_archive_sha256": identity,
            "supplement_sha256": digest(bundle),
            "supplement_bytes": bundle.stat().st_size,
            "files": [path.relative_to(raw).as_posix() for path in extra],
        },
    )


def archive(raw, output):
    output.mkdir(parents=True, exist_ok=False)
    entries = []
    files = [raw / "campaign.json"]
    for task in read(raw / "campaign.json"):
        pid = task["task"]
        folder = raw / pid
        files.extend([folder / "result.json"])
        target = output / pid
        target.mkdir()
        entry = {
            "task": pid,
            "seconds": task["seconds"],
            "passed_levels": task["passed_levels"],
            "outcome": task["outcome"],
            "levels": [],
        }
        for row in task["levels"]:
            episode = folder / f"L{row['level']}"
            native = episode / "build"
            built = read(native / "build.json")
            contract = read(native / "receiver_contract.json")
            decisions = []
            files.extend(
                [
                    episode / "input.json",
                    native / "build.json",
                    native / "brief.json",
                    native / "receiver_contract.json",
                    native / "baseline/observations.json",
                ]
            )
            # A capacity refusal may emit a budget or decomposition without calling a writer.
            for pattern in (
                "specification_complexity.json",
                "baseline/specification_complexity.json",
                "baseline/repair_guidance.json",
                "attempt_*/budget.json",
                "attempt_*/decomposition.json",
                "attempt_*/candidate/specification_complexity.json",
                "attempt_*/candidate/repair_guidance.json",
            ):
                files.extend(native.glob(pattern))
            for decision in sorted(native.glob("attempt_*/decision.json")):
                d = read(decision)
                decisions.append(
                    {
                        key: d[key]
                        for key in (
                            "number",
                            "code",
                            "selected",
                            "repeated",
                            "candidate",
                            "gained",
                            "lost",
                        )
                        if key in d
                    }
                )
                files.extend(
                    [
                        decision,
                        decision.parent / "request.json",
                    ]
                )
                if (reply := decision.parent / "reply.txt").is_file():
                    files.append(reply)
                candidate = decision.parent / "candidate"
                if candidate.is_dir():
                    files.extend(
                        [
                            candidate / built["original"]["path"],
                            candidate / "observations.json",
                        ]
                    )
            level = {
                "level": row["level"],
                "outcome": row["outcome"],
                "seconds": row["seconds"],
                "native_outcome": built["outcome"],
                "stage": built["stage"],
                "input_sha256": digest(native / "brief.json"),
                "histories": len(contract["semantics"]["histories"]),
                "observations_passed": built.get("observations_passed"),
                "attempts": decisions,
                "implementation_sha256": read(episode / "input.json")[
                    "uroboros_python_sha256"
                ],
                "changed_during_build": row["implementation_changed_during_build"],
                "residuals": [r["code"] for r in built["residuals"]],
            }
            if selected := built.get("selected"):
                source = Path(selected)
                assert (
                    digest(source) == row["selected_sha256"] == built["selected_sha256"]
                )
                files.append(source)
                level.update(
                    score=row["score"],
                    tests=row["tests"],
                    selected_sha256=digest(source),
                )
                files.append(episode / "submission.json")
                if row["level"] == task["passed_levels"]:
                    artifact = target / (source.name + ".txt")
                    shutil.copyfile(source, artifact)
                    entry["selected"] = {
                        "file": artifact.name,
                        "level": row["level"],
                        "sha256": digest(source),
                    }
            entry["levels"].append(level)
        if "replay" in task:
            files.append(folder / "replay/receipt.json")
            entry["fresh_replay"] = task["replay"]
        entries.append(entry)
        save(target / "receipt.json", entry)
    bundle = output / "live-evidence.tar.gz"
    with tarfile.open(bundle, "w:gz", compresslevel=9) as tf:
        for path in sorted(set(files)):
            tf.add(path, arcname=path.relative_to(raw), recursive=False)
    experience = index_bundle(bundle)
    experience["bundle"] = bundle.name
    save(
        output / "experience.json",
        {"format": "writer-experience-v1", "bundles": [experience]},
    )
    save(
        output / "index.json",
        {
            "tasks": [
                {
                    "task": e["task"],
                    "passed_levels": e["passed_levels"],
                    "seconds": e["seconds"],
                    "outcome": e["outcome"],
                }
                for e in entries
            ],
            "bundle_sha256": digest(bundle),
            "bundle_bytes": bundle.stat().st_size,
        },
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument(
        "--supplement-only",
        action="store_true",
        help="Append raw files to a previously recorded campaign.",
    )
    args = parser.parse_args()
    if not args.supplement_only:
        archive(args.campaign.resolve(), args.out)
    supplement(args.campaign.resolve(), args.out)
