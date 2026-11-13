"""One post-fix split_escaped inquiry-2 diagnostic; see PLAN.md.

Import/help perform no processes or endpoint calls. The gated expected source
HEAD is supplied at execution. Source change from the original campaign is
explicit; model/runtime/environment comparison retains its reviewed exception.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
COMPARATOR = HERE.parent / "retained-followup/run_retained.py"
COMPARATOR_SHA = "1c802c76ab34f7591a7142cd5d13e6a20e3b309e18cf9fe667101a28034f91c9"
COMPARED = ROOT / ".detective/fresh-campaign/local4b-followup-01/basis.json"
BASIS_SHA = "6db2bcfe0f254103d2aee1a82055e34a23be0491c596f4b9f0c5fa156e00b966"
TASK = "split_escaped"


def helpers():
    if hashlib.sha256(COMPARATOR.read_bytes()).hexdigest() != COMPARATOR_SHA:
        raise ValueError("postfix:comparator_changed")
    spec = importlib.util.spec_from_file_location("_postfix_comparator", COMPARATOR)
    if spec is None or spec.loader is None:
        raise ValueError("postfix:helper_unavailable")
    retained = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(retained)
    return retained.followup(), retained


def source_head(value):
    if not isinstance(value, str) or len(value) != 40 or set(value) - set("0123456789abcdef"):
        raise argparse.ArgumentTypeError("expected a full 40-character lowercase commit hash")
    return value


def check_head(base, helper, out, phase, expected):
    logs = out / "git" / phase
    measured = base.process(helper, "postfix-head-" + phase, ["git", "-C", ROOT, "rev-parse", "HEAD"], logs, timeout=30)
    if measured["status"] != "exited" or measured["exit_code"] != 0:
        raise ValueError("postfix:head_unavailable")
    actual = (logs / "stdout.txt").read_text().strip()
    if actual != expected:
        raise ValueError("postfix:head_drift")
    status = base.process(helper, "postfix-status-" + phase, ["git", "-C", ROOT, "status", "--short"],
                          out / "git" / (phase + "-status"), timeout=30)
    if status["status"] != "exited" or status["exit_code"] != 0:
        raise ValueError("postfix:status_unavailable")
    return actual


def compare_original(base, retained, old, current):
    """Only source/files may differ by design; preserve actual receipts separately."""
    comparable = {**current, "implementation": old["implementation"], "files": old["files"]}
    result = retained.compare_original(base, old, comparable)
    previous, present = old["implementation"], current["implementation"]
    old_files, new_files = previous.get("files", {}), present.get("files", {})
    return {**result, "source_change": {
        "declared": True, "changed": base.key(previous) != base.key(present),
        "previous_sha256": previous.get("sha256"), "current_sha256": present.get("sha256"),
        "changed_files": sorted(name for name in set(old_files) | set(new_files) if old_files.get(name) != new_files.get(name)),
        "scope": "The expected gated HEAD and current content fingerprint replace old-source equality; fixed inputs stay independently checked.",
    }}


def snapshot(base, helper, inputs, out, head):
    actual = base.snapshot(helper, inputs)
    files = [Path(__file__), HERE / "PLAN.md", out / "PLAN.md", COMPARATOR, COMPARED]
    actual["postfix"] = {"head": head, "files": {str(path): base.digest(path) for path in files}}
    return actual


def drift(base, before, after):
    changed = base.drift(before, after)
    if base.key(before["postfix"]) != base.key(after["postfix"]):
        changed.append("postfix")
    return changed


def run(out, expected_head):
    expected_head = source_head(expected_head)
    base, retained = helpers()
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    report = {"format": "uroboros.local4b-postfix/1", "status": "preflight", "task": TASK,
              "expected_head": expected_head, "model": base.MODEL, "seed": None, "runs": []}
    try:
        if base.digest(COMPARED) != BASIS_SHA:
            raise ValueError("postfix:compared_basis_changed")
        old = base.read(COMPARED)
        helper = base.instrument()
        inputs = base.fixed_inputs(helper, out)
        (out / "PLAN.md").write_bytes((HERE / "PLAN.md").read_bytes())
        base.save(out / "inputs.json", inputs)
        base.preflight(helper, out)
        head = check_head(base, helper, out, "before", expected_head)
        before = snapshot(base, helper, inputs, out, head)
        comparison = compare_original(base, retained, old, before)
        base.save(out / "basis.before.json", before)
        base.save(out / "comparison.json", comparison)
        report["comparison"] = comparison
        if comparison["drift"]:
            raise ValueError("postfix:original_basis_drift:" + ",".join(comparison["drift"]))
        report["status"] = "running"
        base.save(out / "postfix.json", report)
        project = out / "project"
        options = {**base.OPTIONS, "inquiry_budget": 2}
        argv = [helper.CLI, "--model", base.MODEL, "project", inputs[TASK]["copy"], "--out", project,
                "--design-budget", "2", "--ceiling", "2", "--inquiry-budget", "2", "--learning-budget", "0",
                "--repair-render", "record", "--taste"]
        execution = base.process(helper, "postfix-split-inquiry-2", argv, out / "process")
        selection = base.selected_delivery(project, inputs[TASK]["sha256"], options, helper.contract.contract_verdict) if execution["status"] == "exited" and execution["exit_code"] == 0 else {"status": "unavailable", "code": "postfix:project_not_successful"}
        entry = {"task": TASK, "inquiry_budget": 2, "options": options, "process": execution,
                 "selection": selection, "wire": base.wire_summary(out / "process"),
                 "observations": base.observations(helper, project)}
        entry["acceptance"] = base.accept(helper, TASK, selection, out / "acceptance")
        report["runs"].append(entry)
        base.save(out / "postfix.json", report)
        head = check_head(base, helper, out, "after", expected_head)
        after = snapshot(base, helper, inputs, out, head)
        base.save(out / "basis.after.json", after)
        entry["drift"] = drift(base, before, after)
        base.save(out / "result.json", entry)
        if entry["drift"]:
            raise ValueError("postfix:basis_drift:" + ",".join(entry["drift"]))
        report["status"] = "completed"
    except BaseException as error:
        code = str(error)
        report.update(status="interrupted" if isinstance(error, (KeyboardInterrupt, SystemExit)) else
                      "drifted" if "drift" in code or code.endswith("_changed") else "refused",
                      code=code if code.startswith(("postfix:", "retained:", "followup:")) else "postfix:unavailable",
                      error=type(error).__name__, detail=code)
    base.save(out / "postfix.json", report)
    print(json.dumps({"status": report["status"], "code": report.get("code"), "runs": len(report["runs"]),
                      "receipt": str(out / "postfix.json")}))
    return 0 if report["status"] == "completed" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-head", type=source_head, required=True)
    args = parser.parse_args()
    return run(args.out, args.expected_head)


if __name__ == "__main__":
    raise SystemExit(main())
