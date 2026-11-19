"""Replay one exact AST fallback, with an explicit opt-in to one live decision.

The source reply is always archived. The optional live call sends only the
ordinary next AST request, with the original writer profile and witnesses.
"""

from __future__ import annotations

import argparse
import json
import tarfile
from pathlib import Path
from unittest.mock import patch

import probe_writer as writer

from uroboros.harness import contract, model

_RESULTS = Path(__file__).resolve().parent / "results"
_LIVE = _RESULTS / "local4b-writer-definition-01" / "evidence.tar.gz"
_LITERAL = _RESULTS / "local4b-writer-definition-literal-diagnostic-01" / "evidence.tar.gz"
_ARCHIVES = {
    _LIVE: "44955023fa693f37fa17494f4cf606df7e7fb135df9c7adc5284f13695108cfb",
    _LITERAL: "b031b954f0b8d11245002dc17bab7c0a95d968be84bb3da540da6fc724e8f082",
}


def _member(path, name):
    if writer.digest(path.read_bytes()) != _ARCHIVES[path]:
        raise ValueError("writer_source_handoff:archive_changed")
    with tarfile.open(path) as archive:
        member = archive.extractfile(name)
        if member is None:
            raise ValueError("writer_source_handoff:member_missing")
        return json.load(member)


def _source(kind):
    live = _member(_LIVE, "campaign/live.json")
    literal = _member(_LITERAL, "campaign/replay.json")
    original = json.loads(live["row"]["reply"])["definition"]
    if writer.digest(original.encode()) != literal["original_sha256"] or original != literal["source"]:
        raise ValueError("writer_source_handoff:archived_source_changed")
    return live["row"]["reply"] if kind == "syntax" else json.dumps({"definition": literal["altered"]})


def replay(frozen, raw, folder):
    """Use production play with scripted transport to capture the exact AST request."""
    folder.mkdir()
    unit = folder / "contract.json"
    unit.write_text(json.dumps(frozen["unit"]))
    profile = contract.MODELS[writer.KEY]
    configured = {**profile, "options": {**profile["options"], **writer.OPTIONS}, "context_limit": writer.OPTIONS["num_ctx"]}
    requests = []

    def chat(_endpoint, payload, _timeout, api):
        if len(requests) >= 2 or api != "ollama":
            raise ValueError("writer_source_handoff:unexpected_route")
        requests.append(payload)
        return (raw if len(requests) == 1 else "{"), {"done_reason": "stop"}

    def no_audit(*_args):
        raise ValueError("writer_source_handoff:unexpected_audit")

    out = folder / "play"
    with patch.dict(contract.MODELS, {writer.KEY: configured}), model.temperature_policy(0):
        contract.play(unit, out, writer.KEY, chat=chat, runner=no_audit, repairs={writer.TARGET: frozen["repair"]},
                      learning_memory=json.loads(json.dumps(frozen["memory"])), learning_budget=0, compact_writer=True)
    if len(requests) != 2:
        raise ValueError("writer_source_handoff:fallback_unavailable")
    first, second = [json.loads(row) for row in (out / "calls.jsonl").read_text().splitlines()]
    handoff = json.loads(requests[1]["messages"][0]["content"])["repair"]["source_repair"]
    source = json.loads(raw)["definition"]
    if handoff["source"]["sha256"] != writer.digest(source.encode()) or handoff["basis"] != contract.contract_digest(frozen["unit"]):
        raise ValueError("writer_source_handoff:source_binding_changed")
    if requests[1]["options"] != writer.OPTIONS or second["request"] != requests[1]:
        raise ValueError("writer_source_handoff:profile_changed")
    return requests[1], first, handoff


def execute(out, kind, expected_head=None):
    frozen = writer.inputs()
    raw = _source(kind)
    out.mkdir(parents=True, exist_ok=False)
    request, source_row, handoff = replay(frozen, raw, out / "offline")
    baseline = writer.baseline(frozen)
    transfer, helper = writer.instruments()
    report = {"format": "uroboros.writer-source-handoff-probe/1", "arm": kind, "model_calls": 0,
              "source_archive_sha256": writer.digest(_LIVE.read_bytes()), "literal_archive_sha256": writer.digest(_LITERAL.read_bytes()),
              "repair_archive_sha256": writer.ARCHIVE_SHA256, "source_handoff": handoff, "status": "replayed"}
    helper.save(out / "request.json", request)
    helper.save(out / "archived-witness-checks.json", baseline)
    if expected_head is not None:
        before = writer._environment(transfer, helper)
        archived = frozen["model"]
        observed = before["model"]
        if before["head"] != expected_head or any(not writer.same(observed[key], archived[key]) for key in ("profile_key", "api", "endpoint", "digest")):
            raise ValueError("writer_source_handoff:environment_changed")
        helper.save(out / "environment.json", before)
        planned = {"weight": 0, "ignored": [], "write_budget": {"num_predict": request["options"]["num_predict"]}, "payload": request}
        with helper.capture_wire(out / "wire"):
            row, reply = contract._sent(model.chat, archived["endpoint"], "ollama", frozen["wire"]["timeout_seconds"], writer.TARGET, planned)
        if not writer.same(before, writer._environment(transfer, helper)):
            raise ValueError("writer_source_handoff:environment_drift")
        evaluation_frozen = frozen
        source_result = source_row["source_repair"]
        if source_result["code"] == "writer_source:contradicts":
            full = {**frozen["repair"], "rejected": [*frozen["repair"]["rejected"], source_result["typed_reply"]]}
            evaluation_frozen = {**frozen, "repair": full}
        decision = row.get("fill") or ("transport" if "transport" in row else "parsed")
        helper.save(out / "live.json", {"row": row, "evaluation": writer.evaluate(evaluation_frozen, reply, decision)})
        report.update(model_calls=1, status="completed")
    helper.save(out / "probe.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm", choices=("syntax", "literal"), default="syntax")
    parser.add_argument("--run-at-head", help="Send one local AST request only at this exact Git head.")
    options = parser.parse_args()
    result = execute(options.out, options.arm, options.run_at_head)
    print(json.dumps({"status": result["status"], "model_calls": result["model_calls"]}))


if __name__ == "__main__":
    main()
