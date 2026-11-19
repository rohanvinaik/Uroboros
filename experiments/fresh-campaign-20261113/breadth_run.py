"""Run the frozen breadth workload once, after accepted live project restoration.

The prior campaign's owned supervisor, installed entry point and wire recorder
remain the execution path. The only model input is the selected brief. Held-out
checks run separately on checked selections. Freeze all source, engine, profile
and runtime identities before generation. Record cell-local failures and stop on
basis drift. This is one run per task, with no treatment arms.
"""

from __future__ import annotations

import argparse
import inspect
import json
import runpy
import subprocess
import sys
import urllib.request
from pathlib import Path

from uroboros.harness import detective, line, model

import breadth_prerequisite
import breadth_verify as verify
import run_campaign as pilot


def _basis(expected_head):
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=pilot.ROOT, text=True).strip()
    if head != expected_head:
        raise ValueError("breadth:head_changed")
    served = pilot.model_snapshot()
    with urllib.request.urlopen(served["endpoint"] + "/api/version", timeout=10) as response:
        server = json.load(response)
    if not isinstance(server, dict) or not isinstance(server.get("version"), str) or not server["version"]:
        raise ValueError("breadth:server_version")
    wrapped = pilot.CLI.read_bytes()
    tracked = verify.MANIFEST.relative_to(pilot.ROOT).as_posix()
    frozen_manifest = subprocess.check_output(["git", "show", f"{head}:{tracked}"], cwd=pilot.ROOT)
    if frozen_manifest != verify.MANIFEST.read_bytes():
        raise ValueError("breadth:manifest_not_at_head")
    return {"head": head, "model": served, "server": server, "source": pilot.source_snapshot(),
            "runtime": pilot.runtime_snapshot(), "entrypoint_sha256": verify.digest(wrapped),
            "entrypoint_body_sha256": verify.digest(wrapped.partition(b"\n")[2]),
            "production_sandbox": detective.sandbox_state(),
            "manifest_sha256": verify.digest(verify.MANIFEST.read_bytes())}


def _conditions(manifest, basis):
    frozen = manifest["conditions"]
    served = basis["model"]
    if (served["profile_key"] != frozen["model_key"] or served["digest"] != frozen["model_digest"]
            or verify.digest(json.dumps(served["profile"], sort_keys=True).encode()) != frozen["model_profile_sha256"]):
        raise ValueError("breadth:model_identity")
    default = inspect.signature(line.execute_line).parameters["repair_render"].default
    if default != frozen["build_repair_render_default"]:
        raise ValueError("breadth:build_repair_render")
    if basis["production_sandbox"] != "sandboxed":
        raise ValueError("breadth:production_sandbox")


def _stable(basis):
    verify.frozen()
    if _basis(basis["head"]) != basis:
        raise ValueError("breadth:runtime_or_evaluation_identity_changed")


def _argv(task, conditions, run):
    brief = verify.HERE / task["brief"]["path"]
    substitutions = {"brief": str(brief), "run": str(run)}
    return [str(pilot.CLI), *[part.format_map(substitutions) for part in conditions["arguments"][task["scope"]]]]


def _request_checks(process_folder, basis, temperature):
    logs = sorted((process_folder / "wire").glob("call_*.json"))
    served = basis["model"]
    for path in logs:
        call = verify.read(path)
        payload = call["request"]
        if (call["api"] != served["api"] or call["endpoint"] != served["endpoint"]
                or payload["model"] != served["profile"]["name"]
                or type(payload["options"].get("temperature")) not in (int, float)
                or payload["options"]["temperature"] != temperature):
            raise ValueError("breadth:wire_condition:" + path.name)
    return len(logs)


def _single_result(task, run, process):
    result = pilot.optional(run / "build.json")
    if not isinstance(result, dict):
        return {"outcome": "unrecorded", "admission": None}, None
    line_result = result.get("line") or {}
    admission = line_result.get("admission") or {}
    taste = line_result.get("taste") or {}
    if taste.get("outcome") == "improved":
        admission = taste.get("admission") or {}
    selected = line_result.get("selected") or line_result.get("played")
    status = admission.get("outcome")
    summary = {"outcome": result["outcome"], "stage": result["stage"], "admission": status,
               "line": line_result.get("outcome"), "residuals": result.get("residuals", [])}
    if process["exit_code"] != (0 if result["outcome"] == "done" else 1):
        raise ValueError("breadth:build_exit_mismatch")
    if result["outcome"] == "done":
        if status not in ("checked", "admitted") or not selected:
            raise ValueError("breadth:build_selection_unchecked")
        return summary, Path(selected) / (task["module"] + ".py")
    return summary, None


def _project_result(process, process_folder):
    with (process_folder / "stdout.txt").open() as stream:
        result = json.loads(stream.readline())
    expected = {"done": 0, "unresolved": 1, "refused": 2}
    if process["exit_code"] != expected.get(result.get("outcome")):
        raise ValueError("breadth:project_exit_mismatch")
    if result["outcome"] != "done":
        return {**result, "admission": None}, None
    if result.get("code") != "project:checked" or result.get("restored") is not False:
        raise ValueError("breadth:project_selection_unchecked")
    return {**result, "admission": "checked"}, Path(result["delivery"])


def _accept(task, selected, run, folder):
    if selected is None:
        return {"outcome": "no_code"}
    if not selected.resolve().is_relative_to(run.resolve()):
        raise ValueError("breadth:external_selection")
    receipt = folder / "acceptance.json"
    process = pilot.run_owned("breadth-accept-" + task["task"],
                              [pilot.PYTHON, "-B", verify.__file__, "check", task["task"],
                               selected, "--receipt", receipt], folder / "acceptance-process")
    if process["status"] != "exited" or not receipt.is_file():
        return {"outcome": "unresolved", "process": process}
    result = verify.read(receipt)
    if process["exit_code"] != int(result["outcome"] != "passed"):
        raise ValueError("breadth:acceptance_exit_mismatch")
    counts = {}
    for check in result["checks"]:
        per = counts.setdefault(check["interface"], {})
        name = check["outcome"]
        per[name] = per.get(name, 0) + 1
    return {"outcome": result["outcome"], "sources": result["sources"], "checks_by_interface": counts,
            "receipt_sha256": verify.digest(receipt.read_bytes()), "process": process}


def _cell(task, conditions, basis, folder, row):
    run = folder / "run"
    process_folder = folder / "generation-process"
    argv = _argv(task, conditions, run)
    wrapped = [pilot.PYTHON, "-B", __file__, "_cli", "--wire-dir", process_folder / "wire",
               "--temperature", str(conditions["temperature"]), "--", *argv[1:]]
    process = pilot.run_owned("breadth-" + task["task"], wrapped, process_folder, conditions["timeout_seconds"])
    row.update(process=process, installed_argv=argv)
    row["model_calls_started"] = _request_checks(process_folder, basis, conditions["temperature"])
    row["cost"] = _cost(process, row["model_calls_started"])
    if process["status"] != "exited":
        raise ValueError("breadth:process:" + process["status"])
    if task["scope"] == "single_unit":
        outcome, selection = _single_result(task, run, process)
    else:
        outcome, selection = _project_result(process, process_folder)
    row["controller"] = outcome
    if outcome["outcome"] == "unrecorded":
        raise ValueError("breadth:controller_unrecorded")
    row["acceptance"] = _accept(task, selection, run, folder)
    row["status"] = "observed"


def _cost(process, total):
    telemetry = process.get("wire", {}).get("telemetry", {})
    result = {}
    for key in ("prompt_tokens", "output_tokens", "eval_ms", "total_ms", "load_ms"):
        missing = telemetry.get("missing", {}).get(key, total)
        measured = total - missing
        result[key] = {"sum": telemetry.get(key) if measured else None, "measured_calls": measured,
                       "missing_calls": missing}
    return result


def run(out, prerequisite, expected_head):
    manifest, _ = verify.frozen()
    out.mkdir(parents=True)
    path = out / "campaign.json"
    tasks = manifest["tasks"]
    state = {"format": "uroboros.breadth-campaign/1", "status": "preflight", "active": None,
             "started": pilot.now(), "cells": {task["task"]: {"status": "not_started", "scope": task["scope"]} for task in tasks}}
    pilot.save(path, state)
    try:
        if not verify.sandbox_ready():
            raise ValueError("breadth:sandbox_unavailable")
        basis = _basis(expected_head)
        _conditions(manifest, basis)
        state["prerequisite"] = breadth_prerequisite.verify(prerequisite, basis, manifest["conditions"]["temperature"])
        pilot.save(out / "basis.json", basis)
        state["status"] = "running"
        for task in tasks:
            name = task["task"]
            row = state["cells"][name]
            state["active"] = name
            pilot.save(path, state)
            _stable(basis)
            row["status"] = "running"
            pilot.save(path, state)
            try:
                _cell(task, manifest["conditions"], basis, out / name, row)
            except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
                row.update(status="fault", error=type(error).__name__, detail=str(error))
                pilot.save(path, state)
            _stable(basis)
            state["active"] = None
            pilot.save(path, state)
        state["status"] = ("complete_with_faults" if any(row["status"] == "fault" for row in state["cells"].values())
                           else "complete")
    except BaseException as error:
        state.update(status="interrupted" if state["active"] else "refused", error=type(error).__name__, detail=str(error))
        if state["active"]:
            state["cells"][state["active"]]["status"] = "interrupted"
        raise
    finally:
        state["finished"] = pilot.now()
        pilot.save(path, state)
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    run_cmd = actions.add_parser("run")
    run_cmd.add_argument("--out", type=Path, required=True)
    run_cmd.add_argument("--prerequisite", type=Path, required=True)
    run_cmd.add_argument("--expected-head", required=True)
    cli = actions.add_parser("_cli")
    cli.add_argument("--wire-dir", type=Path, required=True)
    cli.add_argument("--temperature", type=int, required=True)
    cli.add_argument("arguments", nargs=argparse.REMAINDER)
    args = parser.parse_args(argv)
    if args.action == "_cli":
        arguments = args.arguments[1:] if args.arguments[:1] == ["--"] else args.arguments
        sys.argv = [str(pilot.CLI), *arguments]
        with model.temperature_policy(args.temperature), pilot.capture_wire(args.wire_dir):
            runpy.run_path(str(pilot.CLI), run_name="__main__")
        return 0
    try:
        result = run(args.out.resolve(), args.prerequisite, args.expected_head)
        print(json.dumps({"status": result["status"], "out": str(args.out.resolve())}))
        return int(result["status"] != "complete")
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused_or_interrupted", "code": str(error), "out": str(args.out.resolve())}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
