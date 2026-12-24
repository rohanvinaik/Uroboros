"""Run the primary fresh-recipient memory/inquiry study after live project clearance.

Plan validates forms, archived input mappings, independent case separation and
all instrument bytes offline. Run gives one independent local confirmation to
each proposed contract. Dissent, abstention, faults and mismatched wire evidence
make that recipient's cells ineligible. The historical scheduler and controlled
inquiry observation path then run the same bounded six-cell comparison.
"""

from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path

import controlled_inputs as historical
import fresh_controlled_inputs as fresh
import fresh_exposure as exposure
import run_controlled as shared
import run_transfer as transfer

from uroboros.harness import contract, premises


def plan(head):
    if len(head) != 40 or any(c not in "0123456789abcdef" for c in head):
        raise ValueError("controlled:head_invalid")
    verifier = shared._fresh("breadth_verify")
    verifier.frozen()
    manifest, files, memories, preflight = fresh.preflight()
    exposure_receipt = transfer.read(exposure.RECEIPT)
    for path in (
        Path(__file__), Path(fresh.__file__), Path(shared.__file__), Path(historical.__file__),
        Path(shared.observed.__file__), Path(transfer.__file__), historical.ARCHIVE, historical.FIXTURES,
        historical.PACKAGE / "prepare_fresh_controlled.py", historical.PACKAGE / "prepare_fixtures.py",
        historical.PACKAGE / "donor_readiness.py", historical.PACKAGE / "environment_policy.py",
        historical.PACKAGE / "fixtures/acceptance/acceptance.py", historical.FRESH / "followup/run_followup.py",
        verifier.MANIFEST,
    ):
        files[str(path.resolve())] = transfer.digest(path)
    return {"format": "uroboros.controlled-study/1", "study": "inquiry", "cohort": manifest["cohort"],
            "manifest": str(fresh.FIXTURES), "expected_head": head, "model": transfer.MODEL,
            "temperature": transfer.TEMPERATURE, "options": dict(historical.COMMON), "design_budget": 2,
            "timeout_seconds": transfer.LIMIT, "files": files, "preflight": preflight,
            "exposure": {"receipt_sha256": transfer.digest(exposure.RECEIPT), "model": exposure_receipt["tokenizer"],
                         "matches": exposure_receipt["comparison"]},
            "seed_sha256": {":".join(key): shared._sha(value) for key, value in memories.items()},
            "confirmation_order": list(manifest["tasks"]), "cells": historical.inquiry_cells(manifest["families"]),
            "model_calls": 0}


def confirm(held, plan_file, basis, stage, runner):
    receipts, ready = {}, {}
    stage.mkdir(parents=True)
    journal = stage / "confirmations.json"
    plan_hash = transfer.digest(plan_file)
    for task in held["confirmation_order"]:
        shared._check_basis(runner, basis, held, plan_file, plan_hash)
        receipts[task] = {"status": "running"}
        transfer.save(journal, receipts)
        folder = stage / "confirmations" / task
        try:
            row = transfer._confirmation_cell(held, task, stage)
            receipts[task] = row
            runner._request_checks(folder, basis, held["temperature"])
            receipt = row["confirmation"]
            if receipt["status"] != "confirmed":
                continue
            path = Path(receipt["contract"])
            unit = transfer.read(path)
            measured = row["wire"]["all_call_counters"]
            if (contract.contract_verdict(unit) != "ok" or premises.state(unit, task) != "known"
                    or not row["wire"]["calls"] or row["wire"]["by_status"] != {"returned": row["wire"]["calls"]}
                    or any(measured[key]["measured_calls"] == 0 or measured[key]["sum"] <= 0
                           for key in ("prompt_tokens", "output_tokens"))
                    or transfer.digest(path) != receipt["contract_sha256"]):
                raise ValueError("controlled:fresh_confirmation_unverified")
            ready[task] = {"path": str(path), "sha256": receipt["contract_sha256"]}
        except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
            receipts[task].update(status="fault", detail=str(error))
        finally:
            receipts[task]["wire_costs"] = shared.observed.wire_evidence(folder / "wire")
            transfer.save(journal, receipts)
            shared._check_basis(runner, basis, held, plan_file, plan_hash)
    return ready, journal


def _first_writer(result, expected):
    rows = [row for row in result["wire"]["records"] if row["writer"]]
    if not rows:
        return {"status": "unobserved", "expected": expected}
    path = rows[0]["file"]
    raw = transfer.read(path)
    actual = exposure._wire_identity(raw["request"])
    exact = all(expected[key] == value for key, value in actual.items())
    return {"status": "matched" if exact else "different", "wire": path, "expected": expected,
            "observed": actual, "server_prompt_tokens": raw.get("raw_response", {}).get("prompt_eval_count")}


def run(plan_file, prerequisite, out):
    held = transfer.read(plan_file)
    if plan(held["expected_head"]) != held:
        raise ValueError("controlled:fresh_plan_changed")
    verifier = shared._fresh("breadth_verify")
    runner = shared._fresh("breadth_run")
    basis = runner._basis(held["expected_head"])
    breadth, _ = verifier.frozen()
    runner._conditions(breadth, basis)
    project = shared._fresh("breadth_prerequisite").verify(prerequisite, basis, held["temperature"])
    _, _, memories, _ = fresh.preflight()
    out.mkdir(parents=True)
    transfer.save(out / "plan.json", held)
    transfer.save(out / "basis.json", basis)
    try:
        ready, journal = confirm(held, plan_file, basis, out / "preparation", runner)
    except BaseException as error:
        transfer.save(out / "preparation-interrupted.json", {"error": type(error).__name__, "detail": str(error)})
        raise

    def launch(cell, folder):
        name = cell["task"]
        if name not in ready:
            return {"status": "ineligible", "detail": "controlled:fresh_recipient_unconfirmed"}
        path = Path(ready[name]["path"])
        candidate = path.read_bytes()
        if shared._sha(candidate) != ready[name]["sha256"]:
            raise ValueError("controlled:cell_inputs_changed")
        expected = held["exposure"]["matches"][name][cell["seed"]]
        memory = json.loads(memories[cell["family"], cell["seed"]])
        first_request, _ = exposure._request(json.loads(candidate), name, memory)
        projected = exposure._wire_identity(first_request)
        if any(expected[key] != value for key, value in projected.items()):
            raise ValueError("controlled:cell_inputs_changed:confirmed_first_writer_projection")
        result = shared._inquiry(cell, folder, {**memories, name: candidate}, held["timeout_seconds"], manifest=fresh.FIXTURES)
        result["first_writer_exposure"] = _first_writer(result, expected)
        if result["first_writer_exposure"]["status"] == "different":
            transfer.save(folder / "first-writer-exposure-mismatch.json", result)
            raise ValueError("controlled:cell_inputs_changed:first_writer_exposure")
        return result

    readiness = {"project": project, "confirmations": {"receipt": str(journal), "sha256": transfer.digest(journal), "ready": ready}}
    cell_root = out / "recipients"
    report = shared.run_cells(plan_file, held, basis, readiness, cell_root, launch)
    for cell in report["cells"]:
        if cell["status"] == "observed" and cell["first_writer_exposure"]["status"] == "unobserved":
            cell["status"] = "unmeasured"
    shared._finish(report)
    transfer.save(cell_root / "study.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    prepare = actions.add_parser("plan")
    prepare.add_argument("--expected-head", required=True)
    prepare.add_argument("--out", required=True, type=Path)
    execute = actions.add_parser("run")
    execute.add_argument("--plan", required=True, type=Path)
    execute.add_argument("--prerequisite", required=True, type=Path)
    execute.add_argument("--out", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            held = plan(args.expected_head)
            args.out.parent.mkdir(parents=True, exist_ok=True)
            with args.out.open("x") as record:
                json.dump(held, record, indent=2)
                record.write("\n")
            print(json.dumps({"status": "frozen", "cohort": held["cohort"], "cells": len(held["cells"]), "model_calls": 0}))
            return 0
        result = run(args.plan.resolve(), args.prerequisite, args.out.resolve())
        print(json.dumps({"status": result["status"], "cohort": result["cohort"]}))
        return int(result["status"] != "completed_valid")
    except (OSError, ValueError, TypeError, KeyError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused", "code": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
