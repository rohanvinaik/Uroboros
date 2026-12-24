"""Run a frozen brief once through the installed project command and restore.

Use the repository interpreter: run_project.py --out NEW_DIRECTORY. The first
invocation receives only its brief. The default span workload exercises parsing
and validation. --workload control tests the supported stamp-rate arithmetic
and public interface. Resume runs the identical installed command
with --resume inside Detective's network-denied sandbox. Acceptance receipts
live outside the controller tree and are never fed to either invocation.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import runpy
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from uroboros.harness import detective

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OPTIONS = ["--design-budget", "2", "--ceiling", "2", "--inquiry-budget", "2", "--learning-budget", "2"]
TOOLS = runpy.run_path(str(HERE.parent / "fresh-campaign-20261113" / "run_campaign.py"))
WORKLOADS = {"span": ("brief.txt", "accept_span.py"), "control": ("stamp_rate.txt", "accept_stamp.py")}


def now():
    return datetime.now(UTC).isoformat()


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False) + "\n")


def basis(workload="span"):
    model = TOOLS["model_snapshot"]()  # Local Ollama metadata only.
    implementation = TOOLS["source_snapshot"]()
    git = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, capture_output=True, check=False)
    instruments = set(WORKLOADS[workload]) | {"run_project.py", "accept_span.py"}
    return {"model": model, "source": implementation, "runtime": TOOLS["runtime_snapshot"](),
            "revision": git.stdout.strip() if git.returncode == 0 else None,
            "experiment": {name: digest(HERE / name) for name in sorted(instruments)},
            "entrypoint": digest(TOOLS["CLI"])}


def invoke(root, stage, argv):
    owned = [str(TOOLS["OWNED"]), "--label", "stage20-" + stage, "--", *map(str, argv)]
    log = {"command": owned, "started": now()}
    save(root / (stage + ".process.json"), log)
    started = time.monotonic()
    with (root / (stage + ".stdout")).open("xb") as stdout, (root / (stage + ".stderr")).open("xb") as stderr:
        done = subprocess.run(owned, cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, check=False)
    log.update(exit=done.returncode, finished=now(), seconds=round(time.monotonic() - started, 3))
    save(root / (stage + ".process.json"), log)
    return log


def controller_result(root, stage, argv):
    process = invoke(root, stage, argv)
    result = json.loads((root / (stage + ".stdout")).read_bytes())
    expected = {"done": 0, "unresolved": 1, "refused": 2}
    if not isinstance(result, dict) or process["exit"] != expected.get(result.get("outcome")):
        raise ValueError("campaign:controller_exit_mismatch")
    return result


def evidence(project, checkpoint):
    rows = []
    for seal in checkpoint["sealed"]:
        folder = project / seal["directory"]
        report = json.loads((folder / "report.json").read_bytes())
        translation = report.get("translation", {})
        calls = []
        for call in translation.get("calls", []):
            records = TOOLS["call_records"](call)
            calls.append({"operation": call["operation"], "identity": call.get("identity"), "outcome": call["outcome"],
                          "attempts": [{"status": rec.get("status"), "telemetry": rec.get("telemetry")} for rec in records]})
        lines = {p.name: TOOLS["line_metrics"](p) for p in sorted((folder / "unit").glob("attempt_*")) if p.is_dir()}
        rows.append({"design": folder.name, "decision": report["code"], "outcome": report["outcome"],
                     "stage": translation.get("stage"), "translation_calls": calls, "line": lines,
                     "unit": report.get("unit"), "parent": report.get("parent"), "assembly": report.get("assembly", {}).get("code"),
                     "integration": report.get("integration", {}).get("code")})
    return rows


def acceptance(root, stage, delivery, verifier="accept_span.py"):
    receipt = root / (stage + ".acceptance.json")
    argv = [sys.executable, HERE / verifier, "check", delivery, "--receipt", receipt]
    if stage == "restored":
        argv += ["--resume-of", root / "first.acceptance.json"]
    process = invoke(root, stage + "-acceptance", argv)
    measured = json.loads(receipt.read_bytes())
    return {"outcome": measured["outcome"], "code": measured.get("code"), "checks": len(measured["checks"]),
            "resume": measured.get("resume"), "exit": process["exit"], "receipt_sha256": digest(receipt)}


def run(root, report, workload="span"):
    if detective.sandbox_state() != "sandboxed":
        raise ValueError("campaign:sandbox_unavailable")
    brief, verifier = WORKLOADS[workload]
    initial = basis(workload)
    save(root / "basis-before.json", initial)
    project = root / "project"
    argv = [str(TOOLS["CLI"]), "--model", "qwen3.5-4b", "project", "--from-brief", str(HERE / brief), "--out", str(project), *OPTIONS]
    report.update(model_digest=initial["model"]["digest"], source_sha256=initial["source"]["sha256"], command=argv)
    first = report["first"] = controller_result(root, "first", argv)
    if first["outcome"] not in ("done", "unresolved"):
        raise ValueError("campaign:no_terminal_project")
    checkpoint = project / "project.json"
    before = checkpoint.read_bytes()
    (root / "first.checkpoint.json").write_bytes(before)
    report["designs"] = evidence(project, json.loads(before))
    if first["outcome"] == "done":
        report["acceptance"]["first"] = acceptance(root, "first", first["delivery"], verifier)
    restored_argv = detective.sandboxed([*argv, "--resume"], project)
    if restored_argv[0] != detective.SANDBOX_EXEC:
        raise ValueError("campaign:sandbox_unavailable")
    second = report["restored"] = controller_result(root, "restored", restored_argv)
    after = checkpoint.read_bytes()
    (root / "restored.checkpoint.json").write_bytes(after)
    report["restoration"] = {
        "historical_result": second == {**first, "restored": True} and first.get("restored") is False,
        "checkpoint_unchanged": before == after, "network": "denied",
        "first_sha256": hashlib.sha256(before).hexdigest(), "restored_sha256": hashlib.sha256(after).hexdigest(),
    }
    if first["outcome"] == second["outcome"] == "done":
        report["acceptance"]["restored"] = acceptance(root, "restored", second["delivery"], verifier)
    final = basis(workload)
    save(root / "basis-after.json", final)
    report["basis_stable"] = initial == final
    restoration = report["restoration"]
    if not (restoration["historical_result"] and restoration["checkpoint_unchanged"]):
        return "restoration_failed"
    if not report["basis_stable"]:
        return "basis_changed"
    if first["outcome"] == "unresolved":
        return "unresolved_restored"
    accepted = report["acceptance"]["restored"]
    return "delivered_and_restored" if accepted["exit"] == 0 and accepted["resume"] == "resume:matched" else "independent_acceptance_failed"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="fresh campaign evidence directory")
    parser.add_argument("--workload", choices=WORKLOADS, default="span")
    args = parser.parse_args(argv)
    root = args.out.resolve()
    root.mkdir(mode=0o700, parents=True)  # refuse reuse before writing any evidence
    report = {"format": "uroboros.stage20-campaign/1", "started": now(), "outcome": "interrupted",
              "acceptance": {"first": {"outcome": "unmeasured"}, "restored": {"outcome": "unmeasured"}},
              "cost_scope": "Translation call records and per-attempt line telemetry only. Missing or partial counters do not measure total generation cost."}
    if args.workload == "control":
        report["workload"] = "stamp_rate_supported_semantics_control"
    save(root / "campaign.json", report)
    try:
        report["outcome"] = run(root, report, args.workload)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        report.update(outcome="instrument_error", detail=str(error))
    finally:
        report["finished"] = now()
        save(root / "campaign.json", report)
    print(json.dumps({"outcome": report["outcome"], "receipt": str(root / "campaign.json")}))
    return 0 if report["outcome"] in ("delivered_and_restored", "unresolved_restored") else 1


if __name__ == "__main__":
    raise SystemExit(main())
