#!/usr/bin/env python3
"""Collection, run on the laptop after the job: bring every node's run outputs home and write SUMMARY.md as RUN.md says.

    python3 collect.py [--nodes a,b]

Per node: one tarball made on the node (`runs/` of the staged checkout, and the work dir's `io/` and `questions/` as `runs/_io/`),
brought back with the fleet's `get` (sha256-verified) and unpacked under experiments/stress-20261205/ (`runs/` is ignored by git).
Then one SUMMARY.md line per manifest entry that has a result and no line yet, in RUN.md section 5's form:

    <task> | <level or -> | <exit code> | <last line printed> | questions: <asked>, guessed: <n> | <note>

and for the entries whose `needs` is L8: `<task> | - | not run | needs L8 | |` (the line is the same for both entries of a task, so it is written once per task). A line already in SUMMARY.md is not written twice.
Questions asked: the log's "Which do you want" lines less the lines that re-ask after a letter was refused (`is not one of`).
Guessed: the `guessed` lines of the entry's `.answered` file; their notes join the entry's note after `; `.
"""
from __future__ import annotations

import argparse
import json
import sys
import tarfile
import time
from pathlib import Path

import fleetcall
from config import MANIFEST, NODE_URO, NODE_WORK, NODES, RUNS, STRESS, SUMMARY

QUESTION = "Which do you want"


def bring(node: str, stamp: str) -> bool:
    remote = f"/tmp/uroboros-collect-{stamp}-{node}.tgz"
    scratch = f"/tmp/uroboros-collect-{stamp}-{node}"
    script = (
        f'set -e; mkdir -p {scratch}/runs/_io; '
        f'cp -R "$HOME/{NODE_URO}/experiments/stress-20261205/runs/." {scratch}/runs/ 2>/dev/null || true; '
        f'cp "$HOME/{NODE_WORK}/io/"* "$HOME/{NODE_WORK}/questions/"* {scratch}/runs/_io/ 2>/dev/null || true; '
        f'tar czf {remote} -C {scratch} runs && echo made'
    )
    code, out, err = fleetcall.run(node, script, timeout=600)
    if code != 0 or "made" not in out:
        print(f"{node}: could not pack ({code}) {err.strip()[:200]}", file=sys.stderr)
        return False
    local = Path("/tmp") / f"uroboros-collect-{stamp}-{node}.tgz"
    code, _, err = fleetcall.get(node, remote, str(local))
    if code != 0:
        print(f"{node}: could not fetch ({code}) {err.strip()[:200]}", file=sys.stderr)
        return False
    with tarfile.open(local) as tar:
        tar.extractall(STRESS, filter="data")
    print(f"{node}: collected into {RUNS}")
    return True


def counts(name: str) -> tuple:
    """(questions asked, guessed answers, notes of the guessed ones) for one entry, from the collected `_io` files."""
    io = RUNS / "_io"
    log = (io / f"{name}.log").read_text(errors="replace") if (io / f"{name}.log").exists() else ""
    asked = sum(1 for x in log.splitlines() if x.startswith(QUESTION)) - sum(1 for x in log.splitlines() if "is not one of" in x)
    answered = (io / f"{name}.answered").read_text().splitlines() if (io / f"{name}.answered").exists() else []
    guessed = [x for x in answered if x.split(" | ")[0].split()[-1:] == ["guessed"]]
    notes = [x.split(" | ", 1)[1] for x in guessed if " | " in x]
    return max(asked, 0), len(guessed), notes


def line_for(entry: dict) -> str | None:
    name = entry["out"].rsplit("/", 1)[-1]
    if entry["needs"] == "L8":
        return f"{entry['task']} | - | not run | needs L8 | |"
    result = RUNS / "_io" / f"{name}.result.json"
    if not result.exists():
        return None
    r = json.loads(result.read_text())
    asked, guessed, notes = counts(name)
    note = "; ".join(x for x in [r["note"], *notes] if x)
    return f"{entry['task']} | {entry['level'] or '-'} | {r['exit']} | {r['last_line']} | questions: {asked}, guessed: {guessed} | {note}".rstrip()


def write_summary() -> int:
    have = set(SUMMARY.read_text().splitlines())
    new, missing = [], []
    for entry in json.loads(MANIFEST.read_text()):
        line = line_for(entry)
        if line is None:
            missing.append(entry["out"].rsplit("/", 1)[-1])
        elif line not in have and line not in new:
            new.append(line)
    if new:
        with SUMMARY.open("a") as handle:
            handle.write("\n".join(new) + "\n")
    print(f"SUMMARY.md: {len(new)} lines written; {len(missing)} entries have no result yet" + (f": {', '.join(missing)}" if missing else ""))
    return 0


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(prog="collect.py")
    parser.add_argument("--nodes", default=",".join(NODES))
    args = parser.parse_args(argv)
    stamp = time.strftime("%Y%m%dT%H%M%S")
    RUNS.mkdir(parents=True, exist_ok=True)
    ok = [bring(n, stamp) for n in args.nodes.split(",") if n]
    write_summary()
    return 0 if all(ok) else 1


if __name__ == "__main__":
    sys.exit(main())
