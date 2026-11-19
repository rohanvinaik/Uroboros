"""Replay the sealed source reply, or measure one new fixed-definition request.

Run is explicit and checks the requested Git head, profile, endpoint and model
weight digest. It sends only the new source request, once. This is a targeted
representation test. The old AST/source probe and its archive stay unchanged.
No later AST fallback, certification or delivery is measured here.
"""

from __future__ import annotations

import argparse
import copy
import json
import tarfile
from pathlib import Path

import probe_writer as writer

from uroboros.harness import (
    budget,
    contract,
    model,
    repair,
    writer_repair,
    writer_source,
)

SOURCE_SHA256 = "0d1fc4b577e02647b58b8503c5cddd27608f903b05a1115b59d2262fd8f0f533"
ARCHIVE = Path(__file__).resolve().parent / "results/local4b-writer-source-01/evidence.tar.gz"


def _old_reply(archive):
    if writer.digest(archive.read_bytes()) != SOURCE_SHA256:
        raise ValueError("writer_definition:source_archive_changed")
    with tarfile.open(archive) as held:
        row = json.load(held.extractfile("campaign/source/writer-call.json"))
    return row["reply"]


def _plan(frozen):
    profile = contract.MODELS[writer.KEY]
    profile = {**profile, "options": {**profile["options"], **writer.OPTIONS},
               "context_limit": writer.OPTIONS["num_ctx"], "write_calibration": budget.profile_calibration(writer.KEY, profile)}
    unit, full = frozen["unit"], frozen["repair"]
    holes = contract._find(unit, writer.TARGET)[0]["ast_template"]["holes"]
    brief = writer_repair.project(full, holes)
    with model.temperature_policy(0):
        ordinary = contract.call_payload(unit, writer.TARGET, profile, "ollama", full, writer_brief=brief)
    planned = writer_source.plan(unit, writer.TARGET, profile, "ollama", brief, ordinary)
    if planned["code"] != "writer_source:ready" or not writer.same(planned["request"]["payload"]["options"], writer.OPTIONS):
        raise ValueError("writer_definition:plan_changed")
    return planned


def evaluate_source(basis, row, admitted_reply):
    """Separate the decoded source, the typed candidate and the continuation."""
    source = row["source_repair"]
    evaluated = writer.evaluate(basis, admitted_reply, source["code"])
    raw = row.get("reply")
    try:
        decoded = json.loads(raw)
        repair.candidate_key(decoded)
    except (TypeError, ValueError):
        evaluated["parsed_reply"] = False
    else:
        evaluated["parsed_reply"] = True
        if isinstance(decoded, dict) and isinstance(decoded.get("definition"), str):
            evaluated["definition_sha256"] = writer.digest(decoded["definition"].encode("utf-8", errors="surrogatepass"))
    candidate = source.get("typed_reply")
    checks = copy.deepcopy(source.get("witnesses", []))
    evaluated.update(typed_reply=candidate is not None, source_checks=checks)
    if isinstance(raw, str):
        evaluated["raw_reply_sha256"] = writer.digest(raw.encode("utf-8", errors="surrogatepass"))
    if candidate is not None:
        evaluated["typed_reply_sha256"] = writer.digest(repair.candidate_key(candidate).encode("utf-8"))
    if admitted_reply is None:
        executed = {check["call"]: check for check in checks if "observed" in check}
        for witness in evaluated["witnesses"]:
            got = executed.get(witness["call"])
            if got is not None:
                witness.update(got, status="contradicts" if got.get("verdict", "").startswith("contradicts:") else "observed")
    return evaluated


def _observe(frozen, planned, send, endpoint):
    rejected = {repair.candidate_key(reply) for reply in frozen["repair"]["rejected"]}
    entry, typed = writer_source.attempt(send, endpoint, "ollama", frozen["wire"]["timeout_seconds"],
                                         frozen["unit"], writer.TARGET, planned, rejected)
    result = evaluate_source(frozen, entry, typed)
    return {"row": entry, "evaluation": result}


def _handoff(out, frozen, live, helper):
    if live["evaluation"]["route"] != "filled":
        return
    typed = live["row"]["source_repair"]["typed_reply"]
    status, selected = contract.fill(frozen["unit"], writer.TARGET, typed)
    if status != "filled":
        raise ValueError("writer_definition:handoff_fill_changed")
    candidate, memory = out / "candidate-contract.json", out / "initial-learning.json"
    helper.save(candidate, selected)
    helper.save(memory, frozen["memory"])
    helper.save(out / "admission-handoff.json", {
        "function": writer.TARGET, "module": selected["path"],
        "basis": contract.contract_digest(frozen["unit"]),
        "files": {path.name: writer.digest(path.read_bytes()) for path in (candidate, memory, out / "live.json")},
        "status": "ready_for_line", "admission": "unmeasured", "independent_acceptance": "unmeasured",
    })


def execute(out, archive=ARCHIVE, expected_head=None):
    frozen = writer.inputs()
    planned = _plan(frozen)
    old = _old_reply(archive)
    out.mkdir(parents=True, exist_ok=False)
    transfer, helper = writer.instruments()
    result = {"format": "uroboros.writer-definition-probe/1", "source_archive": SOURCE_SHA256,
              "repair_archive": writer.ARCHIVE_SHA256, "model_calls": 0, "scope": __doc__}
    try:
        helper.save(out / "request.json", planned["request"]["payload"])
        helper.save(out / "historical-witnesses.json", writer.baseline(frozen))
        raw = json.loads(old)
        legacy = _observe(frozen, planned, lambda *_: (old, {"done_reason": "stop"}), frozen["model"]["endpoint"])
        moved = json.dumps({"definition": raw["holes"]["body"]})
        changed_annotation = _observe(frozen, planned, lambda *_: (moved, {"done_reason": "stop"}), frozen["model"]["endpoint"])
        _, _, body = raw["holes"]["body"].partition("\n")
        fixed_header = json.dumps({"definition": planned["header"][:-4] + body})
        f_string = _observe(frozen, planned, lambda *_: (fixed_header, {"done_reason": "stop"}), frozen["model"]["endpoint"])
        if (legacy["evaluation"]["route"] != "writer_source:envelope"
                or changed_annotation["evaluation"]["route"] != "writer_source:signature_envelope"
                or not f_string["evaluation"]["route"].startswith("writer_source:execution_policy:")):
            raise ValueError("writer_definition:historical_reply_changed")
        helper.save(out / "historical-replay.json", {
            "legacy": legacy, "changed_annotation": changed_annotation, "counterfactual_exact_header": f_string,
        })
        result["status"] = "replayed"
        if expected_head is not None:
            before = writer._environment(transfer, helper)
            historical = frozen["model"]
            live_model = before["model"]
            if (before["head"] != expected_head or any(not writer.same(live_model[key], historical[key])
                    for key in ("profile_key", "api", "endpoint", "digest"))):
                raise ValueError("writer_definition:environment_changed")
            helper.save(out / "environment.json", before)
            result["status"] = "running"
            with helper.capture_wire(out / "wire"):
                live = _observe(frozen, planned, model.chat, live_model["endpoint"])
            if not writer.same(before, writer._environment(transfer, helper)):
                raise ValueError("writer_definition:environment_drift")
            helper.save(out / "live.json", live)
            _handoff(out, frozen, live, helper)
            result.update(status="completed", conversion=live["row"]["source_repair"]["code"], route=live["evaluation"]["route"])
        return result
    finally:
        result["model_calls"] = sum(1 for _ in (out / "wire").glob("call_*.json"))
        helper.save(out / "probe.json", result)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source-archive", type=Path, default=ARCHIVE)
    parser.add_argument("--run-at-head", help="Send one live request at this exact commit. Omit for replay only.")
    args = parser.parse_args(argv)
    result = execute(args.out, args.source_archive, args.run_at_head)
    print(json.dumps({"status": result["status"], "model_calls": result["model_calls"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
