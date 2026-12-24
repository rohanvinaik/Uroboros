"""Census of the repository's own qwen3.5:4b ``holes:body`` write calls, offline (no model, no search).

Question: does the repository already hold same-model, same-form, same-thinking, properly attributed body fills,
that is, a writer-authored body whose function reached a verified ``done`` fate, from the ordinary AST route (no source
bridge), with an empty or absent learning seed and a reply that stopped on its own, so that ``budget.calibrate`` may
size a reply from them? And what do the truncated attempts say?

It reads only git-tracked evidence under ``experiments/`` (archives, nested archives and loose receipts), pairs each
``calls.jsonl`` with the ``calibration.jsonl`` beside it (one row per call, same order), and counts each distinct call
once: a call is identified by the sha256 of its request, reply, output token count and fill, so the same sealed
archive copied into other folders is one call. Nothing is written except ``--out``.

    python experiments/stress-20261127/budget_owner_census.py --out budget-owner.census.json

A reply cap reached is a lower bound on the tokens that attempted continuation would have used; it is reported as that
and never as a calibration row, a failure of the algorithm, or evidence that a larger reply completes.
"""

from __future__ import annotations

import argparse
import collections
import hashlib
import io
import json
import os
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from uroboros.harness import budget

MODEL_WIRE, FORM = "qwen3.5:4b", "holes:body"
ARCHIVE_SUFFIXES = (".tar.gz", ".tgz", ".tar")
RECEIPTS = ("calls.jsonl", "calibration.jsonl")
MATCHED = "experiments/transfer-20261113/results/local4b-writer-01/evidence.tar.gz"


def lines(data):
    rows = []
    for line in data.decode("utf-8", "replace").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except ValueError:
                rows.append(None)
    return rows


def receipts(tar, container, depth=0):
    for member in tar:
        if not member.isfile():
            continue
        name = os.path.basename(member.name)
        if name in RECEIPTS:
            yield container, os.path.dirname(member.name), name, lines(tar.extractfile(member).read())
        elif depth < 2 and member.name.endswith(ARCHIVE_SUFFIXES):
            with tarfile.open(fileobj=io.BytesIO(tar.extractfile(member).read())) as inner:
                yield from receipts(inner, container + "!" + member.name, depth + 1)


def tracked():
    out = subprocess.run(["git", "ls-files", "-z", "experiments"], cwd=ROOT, capture_output=True, check=True).stdout
    return sorted(item for item in out.decode().split("\0") if item)


def gather():
    paired = collections.defaultdict(dict)
    for path in tracked():
        if path.endswith(ARCHIVE_SUFFIXES):
            with tarfile.open(ROOT / path) as tar:
                for container, folder, name, rows in receipts(tar, path):
                    paired[(container, folder)][name] = rows
        elif os.path.basename(path) in RECEIPTS:
            paired[(os.path.dirname(path), "")][os.path.basename(path)] = lines((ROOT / path).read_bytes())
    return paired


def identity(entry):
    telemetry = entry.get("telemetry") or {}
    blob = [entry.get("request"), entry.get("reply"), telemetry.get("output_tokens"), entry.get("fill")]
    return hashlib.sha256(json.dumps(blob, sort_keys=True, default=str).encode()).hexdigest()


def eligible(row, entry):
    """Why a call may not calibrate; an empty list means it may (the reasons are the contract's own words)."""
    why = []
    telemetry = entry.get("telemetry") or {}
    if row.get("fill") != "filled":
        why.append("fill_not_filled")
    if row.get("route") != "done" or row.get("correct") is not True:
        why.append("fate_not_verified_done")
    if row.get("thinking") is not False:
        why.append("thinking_not_false")
    if "source_repair" in entry or "source_expression" in entry:
        why.append("source_bridge")
    if telemetry.get("done_reason") != "stop":
        why.append("reply_not_stopped")
    learning = entry.get("learning")
    if isinstance(learning, dict) and learning.get("status") not in (None, "no_constraints"):
        why.append("learning_constrained")
    if "scripted" in json.dumps(telemetry):
        why.append("scripted")
    return why


def census():
    paired = gather()
    calls, skipped = {}, collections.Counter()
    for (container, folder), found in sorted(paired.items()):
        rows, entries = found.get("calibration.jsonl"), found.get("calls.jsonl")
        if entries is None or rows is None or len(rows) != len(entries):
            skipped["unpaired" if entries is not None else "no_calls"] += 1
            continue
        for index, (row, entry) in enumerate(zip(rows, entries)):
            if not (isinstance(row, dict) and isinstance(entry, dict)):
                continue
            if row.get("form") != FORM or (entry.get("request") or {}).get("model") != MODEL_WIRE:
                continue
            kept = calls.setdefault(identity(entry), {"row": row, "entry": entry, "seen": []})
            kept["seen"].append(f"{container}::{folder}#{index}")
    fills, lower_bounds, eligible_calls = collections.Counter(), collections.Counter(), []
    for digest, kept in sorted(calls.items()):
        row, entry = kept["row"], kept["entry"]
        telemetry, plan = entry.get("telemetry") or {}, entry.get("write_budget") or {}
        fills[(row.get("fill"), row.get("route"), telemetry.get("done_reason"))] += 1
        if telemetry.get("done_reason") == "length":
            lower_bounds[(plan.get("num_predict"), plan.get("truncated_at"))] += 1
        why = eligible(row, entry)
        if not why:
            eligible_calls.append({
                "call_sha256": digest, "copies": len(kept["seen"]), "first_seen": kept["seen"][0],
                "qualname": row["qualname"], "score": row["score"], "prompt_chars": row["prompt_chars"],
                "prompt_tokens": row["prompt_tokens"], "output_tokens": row["output_tokens"],
                "num_predict": plan.get("num_predict"), "ending": row.get("ending"), "sigma": row.get("sigma"),
                "sigma_reference": row.get("sigma_reference"), "sigma_regime": row.get("sigma_regime"),
                "route_by": row.get("route_by"), "row": row,
            })
    return calls, fills, lower_bounds, eligible_calls, skipped


def matched_arms():
    with tarfile.open(ROOT / MATCHED) as tar:
        arms = {}
        for arm in ("record", "compact"):
            call = json.load(tar.extractfile(f"campaign/{arm}/writer-call.json"))
            plan, telemetry = call["write_budget"], call["telemetry"]
            arms[arm] = {
                "score": plan["score"], "prompt_chars": plan["prompt_chars"], "num_predict": plan["num_predict"],
                "source": plan["source"], "reason": plan["reason"], "form": plan["form"], "thinking": plan["thinking"],
                "window": call["context"]["num_ctx"], "done_reason": telemetry["done_reason"], "fill": call["fill"],
                "output_tokens": telemetry["output_tokens"], "prompt_tokens": telemetry["prompt_tokens"],
            }
    return arms


def hypothetical(eligible_calls, arms):
    """What the production sizing would reserve if the eligible rows were shipped as holes:body calibration."""
    rows = [item["row"] for item in eligible_calls]
    stats = budget.calibrate(rows, budget.DEFAULT_MARGIN)
    out = {"calibrate": stats, "margin": budget.DEFAULT_MARGIN, "arms": {}}
    if not isinstance(stats, dict) or stats["plain"] is None:
        return out
    low, high = min(r["score"] for r in rows), max(r["score"] for r in rows)
    for name, arm in arms.items():
        cap = budget.write_cap(arm["score"], arm["prompt_chars"], {
            "tokens_per_point": stats["plain"], "chars_per_token": stats["chars_per_token"],
            "window": arm["window"], "overhead_tokens": 1024})
        out["arms"][name] = {
            "cap": cap, "calibration_score_range": [low, high], "extrapolated_score": not low <= arm["score"] <= high,
            "spent_without_completing": arm["output_tokens"],
            "cap_is_below_tokens_already_spent": isinstance(cap, dict) and cap["num_predict"] < arm["output_tokens"],
        }
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", required=True)
    args = parser.parse_args(argv)
    calls, fills, lower_bounds, eligible_calls, skipped = census()
    arms = matched_arms()
    report = {
        "format": "uroboros.body-budget-census/1",
        "scope": f"git-tracked experiments/ evidence; model {MODEL_WIRE}; form {FORM}; distinct calls by request+reply+tokens+fill",
        "distinct_calls": len(calls),
        "copies_of_distinct_calls": sum(len(kept["seen"]) for kept in calls.values()),
        "unpaired_receipt_folders": dict(skipped),
        "outcomes": [{"fill": a, "route": b, "done_reason": c, "calls": n} for (a, b, c), n in sorted(fills.items(), key=str)],
        "length_stops": [{"num_predict": a, "truncated_at": b, "calls": n} for (a, b), n in sorted(lower_bounds.items(), key=str)],
        "eligible": [{k: v for k, v in item.items() if k != "row"} for item in eligible_calls],
        "matched_experiment_arms": arms,
        "if_eligible_rows_were_shipped": hypothetical(eligible_calls, arms),
    }
    Path(args.out).write_text(json.dumps(report, indent=1, sort_keys=True, default=str) + "\n")
    print(json.dumps({k: report[k] for k in ("distinct_calls", "copies_of_distinct_calls", "unpaired_receipt_folders")}, sort_keys=True))
    print("eligible distinct calls:", len(eligible_calls))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
