#!/usr/bin/env python3
"""The answering side, run on the laptop: see the questions the builds on the nodes are waiting on, and answer them.

    python3 answers.py list [--nodes a,b]
    python3 answers.py answer <node> <entry> <letter> [--guessed] [--note TEXT]

`list` shows, per node, every pending question (`questions/<entry>.pending` in the node's work dir), with its task, its level and
the path of that task's intent.md in this checkout. `answer` appends the letter to the entry's answers file on that node, removes
the pending file, and records the answer in `questions/<entry>.answered` (the letter, and `guessed` when RUN.md section 4 rule 4
decided it, with the note), which collect.py counts for SUMMARY.md. Choosing the letter is RUN.md section 4, unchanged.

Everything goes through the fleet's own `run`. Standard library only.
"""
from __future__ import annotations

import argparse
import json
import re
import shlex
import sys

import fleetcall
from config import MANIFEST, NODE_WORK, NODES, ROOT

LIST_SCRIPT = (
    'cd "$HOME/%s/questions" 2>/dev/null || exit 0; '
    'for f in $(ls *.pending 2>/dev/null); do echo "=== ${f%%.pending}"; cat "$f"; done'
) % NODE_WORK


def entries() -> dict:
    """Manifest entries by entry name (the out directory's last component)."""
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    return {e["out"].rsplit("/", 1)[-1]: e for e in manifest}


def parse_list(text: str) -> list:
    """[(entry name, question text)] from the list script's output."""
    found, name, body = [], None, []
    for line in text.splitlines():
        if line.startswith("=== "):
            if name:
                found.append((name, "\n".join(body)))
            name, body = line[4:].strip(), []
        elif name:
            body.append(line)
    if name:
        found.append((name, "\n".join(body)))
    return found


def cmd_list(nodes: list) -> int:
    known, shown, worst = entries(), 0, 0
    for node in nodes:
        code, out, err = fleetcall.run(node, LIST_SCRIPT)
        if code != 0:
            print(f"{node}: could not read ({code}) {err.strip()[:200]}", file=sys.stderr)
            worst = 1
            continue
        for name, question in parse_list(out):
            entry = known.get(name)
            where = f"task {entry['task']}, level {entry['level'] or '-'}, intent: {ROOT / entry['intent']}" if entry else "not in the manifest"
            print(f"##### {node} / {name}   ({where})\n{question}\n")
            shown += 1
    print(f"{shown} pending")
    return worst


def answer_script(entry: str, letter: str, guessed: bool, note: str) -> str:
    record = letter + (" guessed" if guessed else "") + (f" | {note}" if note else "")
    base = f'"$HOME/{NODE_WORK}/questions/{entry}'
    return f"echo {letter} >> {base}.answers\" && rm -f {base}.pending\" && echo {shlex.quote(record)} >> {base}.answered\""


def cmd_answer(node: str, entry: str, letter: str, guessed: bool, note: str) -> int:
    if entry not in entries():
        print(f"{entry}: not an entry of the manifest", file=sys.stderr)
        return 2
    if not re.fullmatch(r"[A-Z]", letter):
        print(f"{letter!r}: a letter A to Z", file=sys.stderr)
        return 2
    code, out, err = fleetcall.run(node, answer_script(entry, letter, guessed, note))
    print(f"{node} / {entry}: {letter} " + ("appended" if code == 0 else f"FAILED ({code}) {err.strip()[:200]}"))
    return 0 if code == 0 else 1


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(prog="answers.py")
    sub = parser.add_subparsers(dest="cmd", required=True)
    lister = sub.add_parser("list")
    lister.add_argument("--nodes", default=",".join(NODES))
    answer = sub.add_parser("answer")
    answer.add_argument("node")
    answer.add_argument("entry")
    answer.add_argument("letter")
    answer.add_argument("--guessed", action="store_true", help="the letter was chosen by RUN.md section 4 rule 4 (intent.md does not settle it)")
    answer.add_argument("--note", default="")
    args = parser.parse_args(argv)
    if args.cmd == "list":
        return cmd_list([n for n in args.nodes.split(",") if n])
    return cmd_answer(args.node, args.entry, args.letter, args.guessed, args.note)


if __name__ == "__main__":
    sys.exit(main())
