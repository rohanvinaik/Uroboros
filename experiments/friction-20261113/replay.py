"""Freeze recorded live experiments, then replay without a model.

The corpus preserves every original inquiry episode from the three named local
campaign roots and every unobserved retained-rule check in writer journals.
Known scripted replay artifacts are inventoried but excluded. Repeated episodes
remain separate occurrences; experiment identities also permit unique counts.
Replay imports one explicit package tree, records its identity, and forbids model
generation. A returned value or exception is an observation, never admission.
No missing invocation, implementation, or answer is invented by this instrument.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from pathlib import Path
from unittest.mock import patch

ROOTS = (
    ".detective/autonomous-campaign",
    ".detective/learning-campaign",
    ".detective/fresh-campaign",
)
SCRIPTED = {".detective/fresh-campaign/append-source-replay-01/inquiry.json"}


def digest(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as output:
        output.write(json.dumps(value, indent=2, ensure_ascii=False) + "\n")


def context(selection):
    request = selection.get("request", {})
    payload = request.get("payload", request)
    for message in payload.get("messages", []):
        try:
            value = json.loads(message.get("content", ""))
        except (TypeError, ValueError):
            continue
        if isinstance(value, dict) and "contract" in value and "function" in value:
            return value["contract"], value["function"]
    return None, None


def freeze(root, destination):
    records, files, excluded = [], {}, []
    for relative in ROOTS:
        for path in sorted((root / relative).rglob("inquiry.json")):
            name = path.relative_to(root).as_posix()
            blob = path.read_bytes()
            files[name] = digest(blob)
            if name in SCRIPTED:
                excluded.append({"path": name, "reason": "scripted_replay_not_live_generation"})
                continue
            data = json.loads(blob)
            for index, episode in enumerate(data.get("episodes", [])):
                selection = episode.get("selection", {})
                proposal = selection.get("value")
                if not isinstance(proposal, dict) or proposal.get("operation") != "execute":
                    continue
                unit, target = context(selection)
                source = proposal["source"]
                records.append({
                    "kind": "inquiry", "path": name, "index": index,
                    "experiment": digest(source.encode()), "source": source,
                    "proposal": proposal, "identity": selection.get("identity"),
                    "original": episode.get("observation"),
                    "original_episode_status": episode.get("status"),
                    "unit": unit, "target": target,
                })
        for path in sorted((root / relative).rglob("calls.jsonl")):
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            for index, row in enumerate(rows):
                for ordinal, checked in enumerate((row.get("learning") or {}).get("checks", [])):
                    if not str(checked.get("check", "")).startswith("learning:unobserved"):
                        continue
                    name = path.relative_to(root).as_posix()
                    unit_path = path.with_name("contract.json")
                    unit = json.loads(unit_path.read_bytes())
                    reply = json.loads(row["reply"])
                    files[name] = digest(path.read_bytes())
                    files[unit_path.relative_to(root).as_posix()] = digest(unit_path.read_bytes())
                    identity = {"reply": reply, "target": row["qualname"], "call": checked["call"]}
                    records.append({
                        "kind": "learning", "path": name, "index": index, "check_index": ordinal,
                        "experiment": digest(canonical(identity).encode()),
                        "original": checked, "unit": unit, "target": row["qualname"],
                        "reply": reply, "call": checked["call"],
                    })
    counts = Counter(record["kind"] for record in records)
    failed = [r for r in records if r["kind"] == "inquiry" and
              (r["original"] or {}).get("status") not in ("returned", "raised")]
    report = {"format": 1, "roots": ROOTS, "files": files, "excluded": excluded,
              "records": records, "counts": dict(counts), "original_unobserved_inquiry": len(failed),
              "unique_unobserved_inquiry_sources": len({r["experiment"] for r in failed})}
    save(destination, report)
    print(json.dumps({key: report[key] for key in ("counts", "original_unobserved_inquiry", "unique_unobserved_inquiry_sources")}))


def represented(record):
    """Use only the production representation; a missing call remains missing."""
    from uroboros.harness import inquiry, inquiry_schema, observer_bindings

    migrated = inquiry_schema.migrate(record["unit"], record["target"], record["source"])
    if migrated["status"] != "migrated":
        return {"result": {"status": "excluded", "code": migrated["code"]}, "migration": migrated}
    prepared = observer_bindings.prepare(record["unit"], record["target"], migrated["rendered_source"])
    if prepared["status"] != "prepared":
        return {"result": prepared, "migration": migrated, "representation": prepared}
    return {"result": inquiry._execute(prepared["rendered_source"]),
            "migration": migrated, "representation": prepared}


def replay(corpus_path, package, destination, *, use_representation=False):
    def snapshot():
        return {str(path.relative_to(package)): digest(path.read_bytes())
                for path in sorted((package / "uroboros").rglob("*.py"))}

    before = snapshot()
    instrument = digest(Path(__file__).read_bytes())
    sys.path.insert(0, str(package.resolve()))
    from uroboros.harness import detective, inquiry, learning, model

    def engines():
        resolved = detective.engine()
        sources = {}
        for root in filter(None, resolved['pythonpath'].split(os.pathsep)):
            folder = Path(root).resolve()
            revision = subprocess.run(['git', '-C', str(folder), 'rev-parse', 'HEAD'],
                                      capture_output=True, text=True, check=False)
            sources[str(folder)] = {
                'head': revision.stdout.strip() if revision.returncode == 0 else None,
                'files': {str(path.relative_to(folder)): digest(path.read_bytes())
                          for name in ('Detective', 'Wesker')
                          for path in sorted((folder / name).rglob('*.py'))},
            }
        return {'resolved': resolved, 'sources': sources}

    engine_before = engines()

    corpus = json.loads(corpus_path.read_bytes())
    rows = []
    with patch.object(model, "chat", side_effect=AssertionError("replay:model_forbidden")):
        for record in corpus["records"]:
            extra = {}
            if record["kind"] == "inquiry":
                result = inquiry._execute(record["source"])
                if use_representation:
                    extra = {"raw_result": result, **represented(record)}
                    result = extra.pop("result")
            else:
                result = learning.observe(record["unit"], record["target"], record["reply"], record["call"])
            rows.append({"path": record["path"], "index": record["index"],
                         "check_index": record.get("check_index"), "kind": record["kind"],
                         "experiment": record["experiment"], "original": record["original"],
                         "result": result, **extra})
    source_files = {}
    for name, module in sorted(sys.modules.items()):
        filename = getattr(module, "__file__", None)
        if name.startswith("uroboros") and filename and filename.endswith(".py"):
            path = Path(filename).resolve()
            if not path.is_relative_to(package.resolve()):
                raise RuntimeError("replay:wrong_import_origin:" + name)
            source_files[str(path.relative_to(package.resolve()))] = digest(path.read_bytes())
    if snapshot() != before or digest(Path(__file__).read_bytes()) != instrument:
        raise RuntimeError("replay:source_changed")
    if engines() != engine_before:
        raise RuntimeError('replay:engine_changed')
    report = {"format": 1, "corpus_sha256": digest(corpus_path.read_bytes()),
              "instrument_sha256": instrument, "engines": engine_before, "engines_stable": True,
              "package": str(package.resolve()), "python": sys.version, "source_files": source_files,
              "implementation_files": before, "implementation_stable": True,
              "inquiry_policy": inquiry.POLICY, "represented": use_representation, "model_calls": 0, "records": rows,
              "by_kind_status": dict(Counter(f'{r["kind"]}:{r["result"]["status"]}' for r in rows))}
    save(destination, report)
    print(json.dumps({"receipt": str(destination), "by_kind_status": report["by_kind_status"]}))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    freeze_parser = commands.add_parser("freeze")
    freeze_parser.add_argument("--root", type=Path, required=True)
    replay_parser = commands.add_parser("replay")
    replay_parser.add_argument("--corpus", type=Path, required=True)
    replay_parser.add_argument("--package", type=Path, required=True)
    replay_parser.add_argument("--represented", action="store_true")
    for command in (freeze_parser, replay_parser):
        command.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if args.action == "freeze":
        freeze(args.root, args.out)
    else:
        replay(args.corpus, args.package, args.out, use_representation=args.represented)


if __name__ == "__main__":
    main()
