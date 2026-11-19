"""Measure the live repair line on the sealed, independently confirmed control-13 unit.

--out creates a new evidence root. By default verify the archive and write the
original input and authority receipts. --replay-assembly forces both warranted
construction choices offline and independently tests the assembled files. A live run requires an exact
clean commit and the archived local model identity. The installed CLI runs under
the existing temperature-zero subprocess and wire recorder, with ordinary admission.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import runpy
import subprocess
import tarfile
from pathlib import Path

import run_project as campaign

from uroboros.harness import (
    contract,
    detective,
    inquiry_definition,
    inquiry_slots,
    module_layout,
    premises,
    project_integration,
)

ARCHIVE = campaign.HERE / "results/local4b-control-13/evidence.tar.gz"
SEALED = "0cb77ce0270ad52227b9570dc5997b865628c0706b7f5cdd5b3b0a3a1e46dc14"
UNIT = "19b15cb22a917f57c50b59516aeb4846b548850e6140bf33d61cc740018d5ad7"
DESIGN = "project/design_01/"
TRANSFER = campaign.HERE.parent / "transfer-20261113/run_transfer.py"


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _authority(unit, confirmations):
    names = contract.call_order(unit)
    if contract.contract_verdict(unit) != "ok" or names != ["charge", "charge_impl"]:
        raise ValueError("unit_probe:invalid_unit")
    if not isinstance(confirmations, list) or [row.get("function") for row in confirmations] != names:
        raise ValueError("unit_probe:missing_confirmation")
    result = {}
    for name, archived in zip(names, confirmations, strict=True):
        if premises.state(unit, name) != "known":
            raise ValueError("unit_probe:unconfirmed:" + name)
        compiled = premises.compile_premises(unit, name)
        confirmation = compiled["confirmation"]
        if (archived["outcome"] != "confirmed" or archived["identity"] != confirmation["confirmer"]
                or _sha(archived["restatement"].encode()) != confirmation["restatement"]):
            raise ValueError("unit_probe:archived_confirmation_changed:" + name)
        result[name] = {"author": compiled["authored"], **confirmation}
    return result


def prepare(out, *, assembly=False):
    if campaign.digest(ARCHIVE) != SEALED:
        raise ValueError("unit_probe:archive_changed")
    manifest = json.loads(ARCHIVE.with_name("manifest.json").read_bytes())
    if manifest["evidence_sha256"] != SEALED:
        raise ValueError("unit_probe:manifest_changed")
    with tarfile.open(ARCHIVE) as evidence:
        def read(name):
            record = evidence.extractfile("campaign/" + name)
            if record is None:
                raise ValueError("unit_probe:missing_member:" + name)
            data = record.read()
            if _sha(data) != manifest["files"][name]:
                raise ValueError("unit_probe:member_changed:" + name)
            return data

        data = read(DESIGN + "unit/contract_00.json")
        original = read(DESIGN + "contract.json")
        unit = json.loads(data)
        project = json.loads(read(DESIGN + "unit/project.json"))["basis"]
        if _sha(data) != UNIT or _sha(original) != project["source"] or json.loads(original) != unit:
            raise ValueError("unit_probe:contract_changed")
        options = project["options"]
        if options != {"ceiling": 2, "inquiry_budget": 2, "learning_budget": 2, "taste": False, "target": None,
                       "learning_memory_file": None, "repair_render": "record"}:
            raise ValueError("unit_probe:line_options_changed")
        authority = _authority(unit, json.loads(read(DESIGN + "confirmations.json")))
        basis = json.loads(read("basis-before.json"))
        writers = [json.loads(s) for s in read(DESIGN + "unit/attempt_00/round_00/calls.jsonl").splitlines()]
        if [row["qualname"] for row in writers] != list(authority):
            raise ValueError("unit_probe:writer_set_changed")
        if assembly:
            report = DESIGN + "report.json"
            audit = DESIGN + "unit/attempt_00/round_00/play.json"
            translation = json.loads(read(report))["translation"]
            failed = json.loads(read(audit))["detective"]["functions"]
            if (translation["code"] != "project:ready" or translation["identity"] != translation["confirmation_basis"]["translation"]
                    or any(failed[name]["ending"] != "audit:fix_failing_test" for name in authority)):
                raise ValueError("unit_probe:assembly_inputs_changed")
            inputs = {"layout": translation["layout"], "cli": translation["cli"], "whole_review": translation["confirmation_basis"],
                      "translation_sha256": manifest["files"][report], "audit_sha256": manifest["files"][audit],
                      "workload": {key: basis["experiment"][file] for key, file in
                                   (("brief", "stamp_rate.txt"), ("instrument", "accept_stamp.py"))}}
    (out / "contract.json").write_bytes(data)
    frozen = {"archive_sha256": SEALED, "contract_sha256": UNIT, "design_contract_sha256": _sha(original),
              "controller_member": DESIGN + "unit/contract_00.json", "authority": authority,
              "historical_revision": basis["revision"], "model": basis["model"], "line_options": options}
    if assembly:
        frozen["assembly_inputs"] = inputs
    campaign.save(out / "frozen.json", frozen)
    return frozen, writers


def _first_writers(historical, wire):
    first = {}
    for path, record in wire:
        # A fresh unseeded line starts with its ordinary writer calls. Detect
        # any retries from that prefix by function, before the first judgment.
        if not any(frame == {"module": "uroboros.harness.contract", "function": "_sent"}
                   for frame in record["callers"]):
            break
        context = json.loads(record["request"]["messages"][0]["content"])
        first.setdefault(context["target"], (path, record))
    comparisons = []
    for old in historical:
        name = old["qualname"]
        checks = {"wire": None, "messages_matched": None, "form_matched": None, "request_matched": None, "reply_matched": None}
        if name in first:
            path, record = first[name]
            request = record["request"]
            checks.update(wire=path, messages_matched=request["messages"] == old["request"]["messages"],
                          form_matched=request["format"] == old["request"]["format"], request_matched=request == old["request"],
                          reply_matched=record["content"] == old["reply"] if isinstance(record.get("content"), str) else None)
        comparisons.append({"function": name, **checks})
    return comparisons


def _inquiries(line, wire):
    results = []
    for src in sorted(line.glob("inquiry_*/inquiry.json")):
        inquiry = json.loads(src.read_bytes())
        choice_file = src.with_name("candidate.json")
        candidate = json.loads(choice_file.read_bytes()) if choice_file.is_file() else {}
        episodes = []
        for episode in inquiry["episodes"]:
            selection = episode["selection"]
            payload = selection.get("request", {}).get("payload")
            calls = [(name, r) for name, r in wire if payload and r["request"].get("messages") == payload["messages"]
                     and r["request"].get("format") == payload["format"]]
            # The actual requests, including decode retries, own exposure.
            shown = None
            if calls:
                opts = calls[0][1]["request"]["format"]["properties"]["answer"]["anyOf"]
                shown = sorted({b["properties"]["operation"]["enum"][0] for b in opts})
            prompt = json.loads(calls[0][1]["request"]["messages"][0]["content"]) if calls else {}
            episodes.append({"index": episode["index"], "function": prompt.get("function"),
                             "wire": [n for n, _ in calls], "offered_operations": shown,
                             "selected": selection.get("value"), "selection_outcome": selection["outcome"],
                             "status": episode["status"], "experiment": episode.get("observation"),
                             "construction_feedback": episode.get("construction_feedback"), "learning_feedback": episode.get("learning_feedback")})
        results.append({"receipt": str(src.relative_to(line)), "status": inquiry["status"],
                        "definition_offer": inquiry.get("definition_offer"), "episodes": episodes,
                        "candidate": {k: candidate.get(k) for k in ("status", "disposition", "provenance", "residuals")}})
    return results


def _selected(line, state):
    path, _ = campaign.TOOLS["selected_module"](line, "project_unit.py")
    role = "last_played_source"
    if state.get("outcome") == "done":
        adm = state.get("admission") or {}
        if (not path or not path.resolve().is_relative_to(line.resolve()) or adm.get("outcome") != "checked"
                or Path(adm.get("unit", "")).resolve() != path.parent.resolve()
                or json.loads((path.parent / "admission.json").read_bytes()) != adm):
            raise ValueError("unit_probe:admission_source_mismatch")
        role = "checked_unit"
    elif not path:
        path = next(iter(sorted(line.glob("round_*/project_unit.py"), reverse=True)), None)
        role = "last_rendered_source"
    if not path:
        return None
    if not path.resolve().is_relative_to(line.resolve()):
        raise ValueError("unit_probe:foreign_render")
    return {"role": role, "file": str(path.relative_to(line.parent)), "sha256": campaign.digest(path), "source": path.read_text()}


def _transport(records, capture):
    if not capture or capture.get("status") != "closed" or capture.get("calls_started") != len(records):
        raise ValueError("unit_probe:incomplete_capture")
    faults = []
    for path, rec in records:
        malformed_envelope = "raw_response" in rec and rec.get("error") in ("TypeError", "AttributeError")
        if rec.get("status") == "fault" and (rec.get("error") == "TransportError" or malformed_envelope):
            faults.append({"wire": path, "error": rec["error"], "detail": rec.get("detail"),
                           "response_received": "raw_response" in rec,
                           "kind": "invalid_response_envelope" if malformed_envelope else "transport_error"})
        elif rec.get("status") != "returned" or not isinstance(rec.get("raw_response"), dict) or not isinstance(rec.get("content"), str):
            raise ValueError("unit_probe:invalid_wire_record:" + path)
    return faults


def summarize(out, writers):
    line = out / "line"
    wire = [(str(p.relative_to(out)), json.loads(p.read_bytes())) for p in sorted((out / "process/wire").glob("call_*.json"))]
    terminal = line / "line.json"
    state = json.loads(terminal.read_bytes()) if terminal.is_file() else {}
    capture = out / "process/wire/capture.json"
    faults = _transport(wire, json.loads(capture.read_bytes()) if capture.is_file() else None)
    return {"model_calls": len(wire), "first_writers": _first_writers(writers, wire),
            "temperature_violations": [p for p, rec in wire if type(rec["request"]["options"].get("temperature")) not in (int, float)
                                       or rec["request"]["options"]["temperature"] != 0],
            "wire_faults": faults,
            "inquiries": _inquiries(line, wire), "line_outcome": state.get("outcome"),
            "escalated": state.get("escalated"), "admission": state.get("admission"), "code": _selected(line, state)}


def _terminal(result, process):
    outcome = result["line_outcome"]
    admission = result["admission"] or {}
    if process["status"] != "exited" or not result["model_calls"]:
        return "unit_probe:incomplete_measurement"
    if result["wire_faults"]:
        return "incomplete_transport"
    if process["exit_code"] != (0 if outcome == "done" else 1):
        return "unit_probe:incomplete_measurement"
    if outcome == "done" and admission.get("outcome") == "checked" and (result["code"] or {}).get("role") == "checked_unit":
        return "completed"
    if ((outcome == "escalated" and result["escalated"]) or outcome == "questions"
            or (outcome == "admission_failed" and admission.get("outcome") and admission["outcome"] != "checked")):
        return "completed"
    return "unit_probe:ungrounded_terminal"


def replay_assembly(out):
    out = out.resolve()
    out.mkdir(mode=0o700, parents=True)
    report = {"format": "uroboros.forced-unit-assembly/1", "status": "failed", "offers": {},
              "model_calls": 0, "selection": "forced_offline", "unit_admission": "unmeasured",
              "project_restore": "unmeasured", "autonomous_delivery": "unmeasured"}
    try:
        frozen, writers = prepare(out, assembly=True)
        inputs = frozen["assembly_inputs"]
        report.update(archive_sha256=SEALED, contract_sha256=UNIT, inputs=inputs,
                      revision=subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=campaign.ROOT, text=True).strip(),
                      probe_sha256=campaign.digest(Path(__file__)), source_sha256=campaign.TOOLS["source_snapshot"]()["sha256"])
        unit = filled = json.loads((out / "contract.json").read_bytes())
        for row in writers:
            name = row["qualname"]
            repair = {"judgment": "code_wrong", "basis": contract.contract_digest(unit), "rejected": [json.loads(row["reply"])]}
            offer = inquiry_definition.offer(unit, name, repair)
            report["offers"][name] = offer
            if offer["status"] != "offered":
                raise ValueError("unit_probe:offer_unavailable:" + name)
            parsed = inquiry_slots.render(unit, name, offer["holes"])
            if parsed["status"] != "rendered":
                raise ValueError("unit_probe:offer_render:" + name)
            status, filled = contract.fill(filled, name, parsed["reply"])
            if status != "filled":
                raise ValueError("unit_probe:offer_fill:" + status)
        status, source = contract.render_module(filled)
        if status != "ok":
            raise ValueError("unit_probe:module:" + status)
        delivery = out / "delivery"
        layout, cli = inputs["layout"], inputs["cli"]
        assembled = report["assembly"] = module_layout.materialize(filled, source, layout, cli, delivery)
        if assembled["outcome"] != "written":
            raise ValueError(assembled["code"])
        integrated = project_integration.check(filled, layout, cli, delivery)
        campaign.save(out / "integration.json", integrated)
        report["integration"] = integrated["code"]
        if integrated["outcome"] != "checked":
            raise ValueError(integrated["code"])
        measured = report["acceptance"] = campaign.acceptance(out, "forced", delivery, "accept_stamp.py")
        receipt = json.loads((out / "forced.acceptance.json").read_bytes())
        if (measured["exit"] != 0 or measured["outcome"] != "passed" or measured["checks"] != 25
                or receipt["sources"] != assembled["files"] or receipt["workload"] != inputs["workload"]
                or any(c["outcome"] != "passed" for c in receipt["checks"])):
            raise ValueError("unit_probe:forced_acceptance_failed")
        report["status"] = "assembly_replayed"
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as error:
        report["error"] = str(error)
    campaign.save(out / "replay.json", report)
    return report


def execute(out, expected_head=None):
    clean = not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=campaign.ROOT).strip()
    out = out.resolve()
    out.mkdir(mode=0o700, parents=True)
    frozen, writers = prepare(out)
    result = {"format": "uroboros.confirmed-unit-repair/1", "status": "prepared", "model_calls": 0,
              "contract_sha256": UNIT, "project_acceptance": "unmeasured"}
    campaign.save(out / "probe.json", result)
    if expected_head is None:
        return result
    try:
        before = campaign.basis("control")
        campaign.save(out / "basis-before.json", before)
        if (not clean or before["revision"] != expected_head or before["model"] != frozen["model"]
                or detective.sandbox_state() != "sandboxed"):
            raise ValueError("unit_probe:basis_changed")
        opts = frozen["line_options"]
        result.update(status="running", expected_head=expected_head)
        campaign.save(out / "probe.json", result)
        argv = [campaign.TOOLS["CLI"], "--model", frozen["model"]["profile_key"], "line", out / "contract.json",
                "--out", out / "line", "--mode", "local", "--ceiling", opts["ceiling"],
                "--inquiry-budget", opts["inquiry_budget"], "--learning-budget", opts["learning_budget"],
                "--repair-render", opts["repair_render"]]
        process = runpy.run_path(str(TRANSFER))["process"]("control-13-unit-repair", argv, out / "process")
        result.update(summarize(out, writers), process_status=process["status"], exit_code=process["exit_code"])
        after = campaign.basis("control")
        campaign.save(out / "basis-after.json", after)
        if after != before or result["temperature_violations"]:
            raise ValueError("unit_probe:basis_drift")
        terminal = _terminal(result, process)
        if terminal not in ("completed", "incomplete_transport"):
            raise ValueError(terminal)
        result["status"] = terminal
        if terminal == "incomplete_transport":
            result["attribution"] = "unavailable_due_to_recorded_transport_fault"
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as exc:
        result.update(status="instrument_error", error=str(exc))
    finally:
        result["model_calls"] = len(list((out / "process/wire").glob("call_*.json")))
        campaign.save(out / "probe.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--expected-head", help="Run one live unit line at this exact clean commit")
    mode.add_argument("--replay-assembly", action="store_true", help="Force the two archived repair choices and measure assembled behavior offline")
    args = parser.parse_args(argv)
    result = replay_assembly(args.out) if args.replay_assembly else execute(args.out, args.expected_head)
    print(json.dumps({k: result.get(k) for k in ("status", "line_outcome", "model_calls", "error")}))
    return int(result["status"] not in ("completed", "incomplete_transport", "prepared", "assembly_replayed"))


if __name__ == "__main__":
    raise SystemExit(main())
