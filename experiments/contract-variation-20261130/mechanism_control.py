"""Run the isolated authored phase-repair control and independently grade selected bytes."""

import argparse
import ast
import contextlib
from datetime import UTC, datetime
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time

from variation import (CODE, ROOT, SCRIPTS, augment_grade, case_doc, check_capture_basis, check_source,
                       live_preflight, load, resolve_selected, run, run_live, serialized_model, sha,
                       study, verify, work_receipts, write)

MECHANISM = ROOT / os.environ.get("UROBOROS_MECHANISM_SET", "mechanism")
SEAL = {
    "mechanism": "aa8f6e470ec10026180ff4f793599ebb42a554401a0e39f3c82a3cc88de0563a",
    "mechanism-format-corrected": "f466e59250f139ef9e0ead8d02641c17a7828c224d1eaeb8e46bc627706b8756",
}[MECHANISM.name]


def validate_seal():
    assert sha(MECHANISM / "seal.json") == SEAL
    assert all(sha(MECHANISM / path) == digest for path, digest in load(MECHANISM / "seal.json").items())


def blind_cut(workspace, metadata, inputs, revision, runid, prepare_candidate=False, rename=False, drop_unused=False):
    sys.path.insert(0, str(CODE))
    from scripts.replay_corpus_decisions import _run_cli
    from uroboros.harness import model, receiver_constituents

    raw = workspace / "source-cut"
    raw.mkdir()
    staged = raw / "inputs"
    shutil.copytree(inputs, staged)
    argv = metadata["cli_args"] + ["--out", str(raw / "run")]
    requests = []
    trial = MECHANISM / "private" / "same-starter.py.txt"
    trial_source = trial.read_text()
    if rename:
        assert trial_source.count("prior =") == 1
        trial_source = trial_source.replace("prior =", "saved_scalar =")
    if drop_unused:
        capture_line = "        prior = self._strength\n"
        assert trial_source.count(capture_line) == 1
        trial_source = trial_source.replace(capture_line, "")
    receiver, = ast.parse(trial_source).body
    methods = {node.name: node for node in receiver.body}
    supplied = False

    def withheld(_endpoint, request, _timeout, _api):
        nonlocal supplied
        shape = request.get("format") or {}
        slots = (shape.get("properties", {}).get("bodies", {}) or {}).get("properties", {})
        if prepare_candidate and not supplied and slots:
            supplied = True
            reply = json.dumps({"bodies": {
                method: [receiver_constituents.encode_statement(node) for node in methods[method].body]
                for method in slots if method in methods
            }})
            requests.append({"request": request, "standing": "prepared_initial_candidate", "reply": reply})
            return reply, {"done_reason": "stop"}
        requests.append({"request": request, "standing": "withheld", "reply": None})
        raise model.TransportError("assisted compiler-only control withholds subsequent model replies")

    started = datetime.now(UTC).isoformat()
    with (contextlib.chdir(staged), (raw / "cli.log").open("w") as log,
          contextlib.redirect_stdout(log), contextlib.redirect_stderr(log)):
        exit_code = _run_cli(argv, withheld, MECHANISM / "private")
    write(raw / "invocation.json", {
        "status": "exited", "exit_code": exit_code, "argv": argv, "start_utc": started,
        "end_utc": datetime.now(UTC).isoformat(), "revision": revision, "mode": "replay",
        "control": "assisted_confirmed_semantic_phase", "model_inference": "withheld",
        "prepared_initial_candidate": supplied, "trial_sha256": sha(trial) if prepare_candidate else None,
        "local_rename": ["prior", "saved_scalar"] if rename else None,
        "removed_unused_local": "prior" if drop_unused else None,
    })
    write(raw / "replay_transport.json", requests)
    write(raw / "case.json", case_doc(workspace.name, metadata, staged, "replay", runid))
    bundle = workspace / "bundle"
    run("record_run.py", "pack", raw, "--case", raw / "case.json", "--out", bundle)
    return bundle


def independent_grade(cell, candidate):
    check = MECHANISM / "private" / "grade.py"
    with tempfile.TemporaryDirectory(prefix="mechanism-grade-") as work:
        source = Path(work) / candidate.name
        source.write_bytes(candidate.read_bytes())
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(check), cell, str(source)],
            cwd=work, env={"PATH": "", "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True,
            text=True, timeout=15,
        )
        if result.returncode:
            return {"standing": "grader_execution_failure", "exit": result.returncode,
                    "stdout": result.stdout, "stderr": result.stderr}
        grade = json.loads(result.stdout)
        assert grade["source_sha256"] == sha(source) == sha(candidate)
        return {"standing": "graded_selected", **grade}


def exercise(output, mode, revision, cell, metadata, study_path):
    check_source(revision)
    receipt = output / f"{cell}.json"
    if receipt.exists():
        verify(Path(load(receipt)["bundle"]))
        return
    tag = f"{cell}-{datetime.now().strftime('%Y%m%d%H%M%S%f')}"
    workspace = output / tag
    workspace.mkdir()
    inputs = MECHANISM / "public" / cell
    runid = f"phase-{MECHANISM.name}-{revision[:12]}-{mode}-{tag}"
    start = time.monotonic()
    if mode in ("replay", "candidate", "candidate-rename", "candidate-simple"):
        bundle = blind_cut(workspace, metadata, inputs, revision, runid,
                           prepare_candidate=mode != "replay", rename=mode == "candidate-rename",
                           drop_unused=mode == "candidate-simple")
    else:
        bundle = workspace / "bundle"
        launch = run_live(bundle, metadata, inputs, study_path, runid)
        (workspace / "capture.log").write_text(launch.stdout + launch.stderr)
    before = verify(bundle)
    raw = bundle / "raw"
    inv = load(raw / "invocation.json")
    if mode == "live":
        check_capture_basis(inv, revision)
    native = raw / "run"
    build_file = native / "build.json"
    build = load(build_file) if build_file.is_file() else {}
    result = {
        "cell": cell, "mode": mode, "revision": revision,
        "standing": "assisted_confirmed_semantic_phase", "seal_sha256": SEAL,
        "bundle": str(bundle), "record_sha256": sha(bundle / "record.json"),
        "elapsed_s": round(time.monotonic() - start, 3),
        "outcome": build.get("outcome"), "exit_code": inv["exit_code"], "residuals": build.get("residuals"),
        "compiled_repairs": build.get("compiled_repairs"), "compiled_phases": build.get("compiled_phases"),
        "costs": work_receipts(native, build),
    }
    if inv["exit_code"] == 0 and build.get("outcome") == "checked_histories":
        candidate = resolve_selected(bundle, build, inv)
        grader = independent_grade(cell, candidate)
        result.update(selected=str(candidate), selected_sha256=sha(candidate), grade=grader)
        if grader["standing"] == "graded_selected":
            result["graded_bundle"] = augment_grade(bundle, candidate, MECHANISM / "private" / "grade.py", grader)
    else:
        result["grade"] = {"standing": "no_checked_delivery"}
    assert before == verify(bundle)
    write(receipt, result)
    print(cell, result["outcome"], len(result["compiled_phases"] or []), result["grade"].get("passed"), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("check-seal", "replay", "candidate", "candidate-rename", "candidate-simple", "live"))
    parser.add_argument("--revision")
    args = parser.parse_args()
    validate_seal()
    if args.mode == "check-seal":
        print(SEAL)
        return
    check_source(args.revision)
    if args.mode == "live":
        live_preflight(args.revision)
    folder = ROOT / "measurements" / args.revision[:12] / MECHANISM.name / args.mode
    folder.mkdir(parents=True, exist_ok=True)
    study_path = folder / "study.json"
    study(study_path, args.revision, "assisted-confirmed-semantic-phase-control", seal_sha256=SEAL)
    with (serialized_model() if args.mode == "live" else contextlib.nullcontext()):
        for cell, metadata in load(MECHANISM / "private" / "cells.json").items():
            exercise(folder, args.mode, args.revision, cell, metadata, study_path)


if __name__ == "__main__":
    main()
