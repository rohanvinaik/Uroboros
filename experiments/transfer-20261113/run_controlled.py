"""Preregister and run either matching study on the installed project entry.

The inquiry study uses archived, independently confirmed recipients and observed
donor seeds. The guidance study uses fixed prose projects from the breadth
workload. Its two arms differ only in initial project guidance. Late taste is
enabled in both. Each study has fixed cell order, bounded independent processes,
unchanged wire/learning capture, and held-out post-delivery acceptance.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import json
import subprocess
import sys
from pathlib import Path

import controlled_inputs as inputs
import controlled_observations as observed
import run_transfer as transfer

from uroboros.harness import contract, learning


def _fresh(module_name):
    previous = sys.path.copy()
    sys.path.insert(0, str(inputs.FRESH))
    try:
        return importlib.import_module(module_name)
    finally:
        sys.path[:] = previous


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _history(path, cases, breadth):
    result = transfer.read(path)
    if result.get("format") != "uroboros.breadth-campaign/1" or result.get("status") not in (
        "complete", "complete_with_faults",
    ):
        raise ValueError("controlled:breadth_not_finished")
    basis = transfer.read(path.parent / "basis.json")
    verifier = _fresh("breadth_verify")
    if basis["manifest_sha256"] != transfer.digest(verifier.MANIFEST):
        raise ValueError("controlled:breadth_manifest_changed")
    tasks = {item["task"]: item for item in breadth["tasks"]}
    history = {}
    for name in dict.fromkeys(cell["task"] for cell in cases):
        row = result["cells"][name]
        if row["scope"] != tasks[name]["scope"] or row["status"] not in ("observed", "fault"):
            raise ValueError("controlled:prior_cell_unobserved:" + name)
        history[name] = {key: row[key] for key in ("status", "controller", "acceptance", "cost") if key in row}
    return history


def plan(study, expected_head, breadth_report=None):
    if len(expected_head) != 40 or any(character not in "0123456789abcdef" for character in expected_head):
        raise ValueError("controlled:head_invalid")
    verifier = _fresh("breadth_verify")
    breadth, _ = verifier.frozen()
    fixtures, files = transfer.fixtures(inputs.FIXTURES)
    files.update({str(path): transfer.digest(path) for path in (
        Path(__file__).resolve(), Path(inputs.__file__).resolve(), inputs.ARCHIVE,
        Path(observed.__file__).resolve(),
        inputs.PACKAGE / "donor_readiness.py", inputs.PACKAGE / "run_transfer.py",
        inputs.PACKAGE / "environment_policy.py", inputs.FRESH / "followup/run_followup.py", verifier.MANIFEST,
    )})
    if study == "inquiry":
        tasks = inputs.inquiry_cells(fixtures["families"])
        archived, readiness, historical = inputs.archived(fixtures["families"])
        members = {":".join(key) if isinstance(key, tuple) else key: {"sha256": _sha(value), "bytes": len(value)}
                   for key, value in archived.items()}
        sizes = {family: {arm: len(archived[family, arm]) for arm in inputs.SEEDS} for family in fixtures["families"]}
        history = {"archive_sha256": inputs.ARCHIVE_SHA256, "prior_cells": historical,
                   "frozen_members": members, "seed_file_bytes": sizes, "readiness": readiness}
    elif study == "guidance":
        if breadth_report is None:
            raise ValueError("controlled:breadth_report_required")
        tasks = inputs.guidance_cells(breadth)
        path = Path(breadth_report).resolve()
        files[str(path)] = transfer.digest(path)
        files[str(path.parent / "basis.json")] = transfer.digest(path.parent / "basis.json")
        history = {"report": str(path), "prior_tasks": _history(path, tasks, breadth)}
    else:
        raise ValueError("controlled:unknown_study")
    return {"format": "uroboros.controlled-study/1", "study": study, "expected_head": expected_head,
            "model": transfer.MODEL, "temperature": transfer.TEMPERATURE, "options": dict(inputs.COMMON),
            "design_budget": 2, "timeout_seconds": transfer.LIMIT,
            "files": files, "history": history, "cells": tasks, "model_calls": 0}


def _argv(brief, run, cell, *, memory=None):
    helper = transfer.instruments()[0]
    argv = [helper.CLI, "--model", transfer.MODEL, "project"]
    if "project_guidance" in cell:
        argv += ["--from-brief", brief, "--project-guidance", cell["project_guidance"]]
    else:
        argv.append(brief)
    argv.extend(("--out", run, "--design-budget", "2", "--ceiling", "2",
                 "--inquiry-budget", str(cell["inquiry_budget"]), "--learning-budget", "2",
                 "--repair-render", "record", "--taste"))
    if memory is not None:
        argv.extend(("--learning-memory", memory))
    return argv


def _options(run, cell, *, memory=None):
    checkpoint = run / "project.json"
    if not checkpoint.is_file():
        return "unobserved"
    basis = transfer.read(checkpoint)["basis"]
    wanted = {**inputs.COMMON, "inquiry_budget": cell["inquiry_budget"]}
    current = basis["options"]
    if (any(current.get(key) != value for key, value in wanted.items()) or basis["design_budget"] != 2
            or basis["initial_learning"] != (transfer.digest(memory) if memory else None)):
        raise ValueError("controlled:checkpoint_condition")
    if "project_guidance" in cell and basis.get("project_guidance") is not (cell["project_guidance"] == "on"):
        raise ValueError("controlled:checkpoint_guidance")
    return "matched"


def _learning_activity(run):
    return {name: [{"file": str(path), "record": transfer.read(path)} for path in sorted(run.rglob(name))]
            for name in ("learning-events.json", "learning.json")}


def _unit_outcome(process, folder):
    with (folder / "stdout.txt").open() as stream:
        result = json.loads(stream.readline())
    expected = {"done": 0, "unresolved": 1, "refused": 2}
    if expected.get(result.get("outcome")) != process["exit_code"] or result.get("restored") is not False:
        raise ValueError("controlled:unit_exit_mismatch")
    return result


def _inquiry(cell, folder, archived, timeout, *, manifest=inputs.FIXTURES):
    task = cell["task"]
    source = folder / "confirmed.contract.json"
    seed = folder / "seed.json"
    source.write_bytes(archived[task])
    seed.write_bytes(archived[cell["family"], cell["seed"]])
    mapped = learning.points(learning.validate(transfer.read(seed)), transfer.read(source), task)
    wanted = 0 if cell["seed"] == "empty" else 3
    if len(mapped) != wanted:
        raise ValueError("controlled:mapped_seed_parity")
    run = folder / "project"
    process = transfer.process("controlled-inquiry-" + task, _argv(source, run, cell, memory=seed),
                               folder / "process", timeout=timeout)
    _, delivery, _ = transfer.instruments()
    options = {**inputs.COMMON, "inquiry_budget": cell["inquiry_budget"], "target": None,
               "learning_memory_file": str(seed.resolve())}
    wire = transfer.wire_metrics(folder / "process/wire", mapped)
    if process["status"] == "exited":
        controller = _unit_outcome(process, folder / "process")
    else:
        controller = {"outcome": "unmeasured"}
    selection = delivery.selected_delivery(run.resolve(), transfer.digest(source), options, contract.contract_verdict)
    if controller["outcome"] == "done" and selection["status"] != "selected":
        raise ValueError("controlled:delivery_unchecked")
    measurement = transfer.observations(run, folder / "process/learning-checks")
    acceptance = transfer.acceptance(manifest, task, selection, folder / "acceptance")
    identities = {"contract": transfer.digest(source), "seed": transfer.digest(seed)}
    if identities != {"contract": _sha(archived[task]), "seed": _sha(archived[cell["family"], cell["seed"]])}:
        raise ValueError("controlled:cell_inputs_changed")
    return {"process": process, "controller": controller, "selection": selection, "observations": measurement, "wire": wire,
            "active_learning_records": _learning_activity(run),
            "acceptance": acceptance, "mapped_seed_calls": mapped, "initial_inputs": identities,
            "seed_file_bytes": len(archived[cell["family"], cell["seed"]]),
            "checkpoint_condition": _options(run, cell, memory=seed)}


def _guidance(cell, folder, breadth, timeout):
    runner = _fresh("breadth_run")
    task = next(row for row in breadth["tasks"] if row["task"] == cell["task"])
    source = inputs.FRESH / task["brief"]["path"]
    run = folder / "project"
    process = transfer.process("controlled-guidance-" + task["task"], _argv(source, run, cell),
                               folder / "process", timeout=timeout)
    if process["status"] == "exited":
        controller, selected = runner._project_result(process, folder / "process")
        acceptance = runner._accept(task, selected, run, folder)
    else:
        controller, acceptance = {"outcome": "unmeasured"}, {"outcome": "no_code"}
    designs = [{"file": str(path), **{key: item.get(key) for key in ("outcome", "code", "stage", "translation", "assembly", "integration")}}
               for path in sorted(run.glob("design_*/report.json")) for item in (transfer.read(path),)]
    offers = observed.guidance_offers(folder / "process/wire", cell["project_guidance"])
    return {"process": process, "controller": controller, "acceptance": acceptance, "designs": designs,
            "wire": transfer.wire_metrics(folder / "process/wire"),
            "checkpoint_condition": _options(run, cell),
            "first_design": observed.first_design(run), "post_certification": observed.post_certification(run),
            "translation_offers": offers}


def _guidance_pairs(cells):
    result = {}
    for task in inputs.GUIDANCE_TASKS:
        records = {cell["project_guidance"]: cell["translation_offers"][0] for cell in cells
                   if cell["task"] == task and cell["status"] == "observed" and cell.get("translation_offers")}
        ready = set(records) == set(inputs.GUIDANCE)
        common = {row["request_without_guidance_sha256"] for row in records.values()} if ready else set()
        result[task] = {"status": "matched" if len(common) == 1 else "mismatched" if ready else "unmeasured",
                        "arms": records}
    return result


def _cell_status(result):
    process, wire = result["process"], result["wire"]
    offers = result.get("translation_offers")
    if process["status"] != "exited" or set(wire["by_status"]) - {"returned"} or result["acceptance"]["outcome"] == "unresolved":
        return "fault"
    if result["checkpoint_condition"] != "matched" or not wire["calls"]:
        return "unmeasured"
    if offers is not None:
        if not offers:
            return "unmeasured"
        if offers[0]["prior_designs"] != 0 or any(row["status"] != "matched" for row in offers):
            return "condition_invalid"
    return "observed"


def _finish(report):
    cells = report["cells"]
    if report["study"] == "guidance":
        report["matched_initial_translation"] = _guidance_pairs(cells)
    pairs = report.get("matched_initial_translation", {})
    counts = {status: sum(row["status"] == status for row in cells)
              for status in ("observed", "unmeasured", "condition_invalid", "fault", "ineligible", "not_started", "interrupted")}
    counts.update(scheduled=len(cells), process_receipts=sum("process" in row for row in cells),
                  process_terminated=sum(row.get("process", {}).get("exit_code") is not None for row in cells))
    report["completion"] = {**counts, "all_ran": counts["process_terminated"] == len(cells),
                            "all_valid": counts["observed"] == len(cells) and all(row["status"] == "matched" for row in pairs.values())}
    if report["status"] != "interrupted":
        if counts["condition_invalid"] or any(row["status"] == "mismatched" for row in pairs.values()):
            report["status"] = "completed_condition_invalid"
        elif counts["fault"]:
            report["status"] = "completed_with_faults"
        elif report["completion"]["all_valid"]:
            report["status"] = "completed_valid"
        else:
            report["status"] = "completed_unmeasured"


def _verify_plan(held):
    history = held["history"].get("report")
    if plan(held["study"], held["expected_head"], history) != held:
        raise ValueError("controlled:plan_changed")


def _check_basis(runner, basis, held, plan_file, plan_hash):
    runner._stable(basis)
    if transfer.digest(plan_file) != plan_hash or any(transfer.digest(path) != digest for path, digest in held["files"].items()):
        raise ValueError("controlled:instrument_drift")


def _execute_cell(runner, basis, held, cell, folder, launch):
    folder.mkdir()
    process_folder = folder / "process"
    try:
        result = launch(cell, folder)
        cell.update(result)
        if result.get("status") == "ineligible":
            return
        runner._request_checks(process_folder, basis, held["temperature"])
        cell["status"] = _cell_status(result)
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        code = str(error)
        invalid = code.startswith(("controlled:checkpoint_", "breadth:wire_condition:", "controlled:cell_inputs_changed",
                                   "controlled:mapped_seed_parity"))
        cell.update(status="condition_invalid" if invalid else "fault", detail=code)
        process = process_folder / "process.json"
        if process.is_file():
            cell["process"] = transfer.read(process)
    try:
        cell["wire_costs"] = observed.wire_evidence(process_folder / "wire")
    except (OSError, ValueError, TypeError, KeyError) as error:
        cell.update(status="fault", wire_costs=None, wire_cost_fault=str(error))


def run(plan_file, prerequisite, out):
    held = transfer.read(plan_file)
    _verify_plan(held)
    verifier = _fresh("breadth_verify")
    runner = _fresh("breadth_run")
    basis = runner._basis(held["expected_head"])
    breadth, _ = verifier.frozen()
    runner._conditions(breadth, basis)
    readiness = _fresh("breadth_prerequisite").verify(prerequisite, basis, held["temperature"])
    archived = (inputs.archived(transfer.read(inputs.FIXTURES)["families"])[0] if held["study"] == "inquiry" else {})
    def launch(cell, folder):
        timeout = held["timeout_seconds"]
        if held["study"] == "inquiry":
            return _inquiry(cell, folder, archived, timeout)
        return _guidance(cell, folder, breadth, timeout)

    return run_cells(plan_file, held, basis, readiness, out, launch)


def run_cells(plan_file, held, basis, readiness, out, launch):
    """Schedule isolated cells once; use the same condition checks and receipts per cohort."""
    runner = _fresh("breadth_run")
    plan_hash = transfer.digest(plan_file)
    out.mkdir(parents=True)
    transfer.save(out / "basis.json", basis)
    transfer.save(out / "plan.json", held)
    report: dict = {"format": "uroboros.controlled-study-run/1", "status": "running", "study": held["study"],
                    "plan_sha256": plan_hash, "prerequisite": readiness, "active": None,
                    "cells": [{**cell, "status": "not_started"} for cell in held["cells"]]}
    if "cohort" in held:
        report["cohort"] = held["cohort"]
    receipt = out / "study.json"
    transfer.save(receipt, report)
    try:
        for cell in report["cells"]:
            folder = out / f"{cell['index']:02d}-{cell['task']}"
            report["active"] = cell["index"]
            transfer.save(receipt, report)
            _check_basis(runner, basis, held, plan_file, plan_hash)
            cell["status"] = "running"
            transfer.save(receipt, report)
            _execute_cell(runner, basis, held, cell, folder, launch)
            _check_basis(runner, basis, held, plan_file, plan_hash)
            report["active"] = None
            transfer.save(receipt, report)
    except BaseException as error:
        report.update(status="interrupted", error=type(error).__name__, detail=str(error))
        active = report["active"]
        if isinstance(active, int):
            report["cells"][active]["status"] = "interrupted"
        raise
    finally:
        _finish(report)
        transfer.save(receipt, report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser("plan")
    prepare.add_argument("study", choices=("inquiry", "guidance"))
    prepare.add_argument("--expected-head", required=True)
    prepare.add_argument("--breadth-report", type=Path)
    prepare.add_argument("--out", type=Path, required=True)
    execute = actions.add_parser("run")
    execute.add_argument("--plan", type=Path, required=True)
    execute.add_argument("--prerequisite", type=Path, required=True)
    execute.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            frozen = plan(args.study, args.expected_head, args.breadth_report)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x") as record:
                json.dump(frozen, record, indent=2)
                record.write("\n")
            print(json.dumps({"status": "frozen", "study": args.study, "cells": len(frozen["cells"]), "model_calls": 0}))
            return 0
        result = run(args.plan.resolve(), args.prerequisite, args.out.resolve())
        print(json.dumps({"status": result["status"]}))
        return int(result["status"] != "completed_valid")
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused", "code": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
