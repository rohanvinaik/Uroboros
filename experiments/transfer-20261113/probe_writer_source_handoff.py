"""Replay the next writer request, with an explicit opt-in to one live decision.

The first source reply is always archived. The default fallback is the ordinary
AST request. The definition arm binds the response representation to the existing
source observer and keeps the source failure, checked witnesses and options.
"""

from __future__ import annotations

import argparse
import json
import tarfile
from pathlib import Path
from unittest.mock import patch

import probe_writer as writer
import probe_writer_definition as definition

from uroboros.harness import contract, model, repair, writer_repair, writer_source

_RESULTS = Path(__file__).resolve().parent / "results"
_LIVE = _RESULTS / "local4b-writer-definition-01" / "evidence.tar.gz"
_LITERAL = _RESULTS / "local4b-writer-definition-literal-diagnostic-01" / "evidence.tar.gz"
_FALLBACK = _RESULTS / "local4b-writer-source-handoff-01" / "evidence.tar.gz"
_SECOND = _RESULTS / "local4b-writer-second-definition-01" / "evidence.tar.gz"
_CYCLE = _RESULTS / "local4b-writer-behavioral-definition-01" / "evidence.tar.gz"
_ARCHIVES = {
    _LIVE: "44955023fa693f37fa17494f4cf606df7e7fb135df9c7adc5284f13695108cfb",
    _LITERAL: "b031b954f0b8d11245002dc17bab7c0a95d968be84bb3da540da6fc724e8f082",
    _FALLBACK: "bde1f2dfd18a5be15951e6805e34b4d3bb3184959b6f3f61bff632ae51db8cc1",
    _SECOND: "bc2bad15a57468dcc85fe87a9093a3f23cb3d0a6ca9765cfc8a51203cea5fc27",
    _CYCLE: "e5b095136dad799373fd05454a355c2f94642c67ef4a8669c66d8a7ab152ab83",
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


def _definition_request(frozen, ordinary, *, source_history=()):
    unit = frozen["unit"]
    holes = contract._find(unit, writer.TARGET)[0]["ast_template"]["holes"]
    brief = writer_repair.project(frozen["repair"], holes)
    profile = {**contract.MODELS[writer.KEY], "context_limit": writer.OPTIONS["num_ctx"]}
    wrapper = {"payload": ordinary, "ignored": [], "write_budget": {"num_predict": ordinary["options"]["num_predict"]}}
    planned = writer_source.plan(unit, writer.TARGET, profile, "ollama", brief, wrapper, source_history=source_history)
    if planned["code"] != "writer_source:ready":
        raise ValueError("writer_source_handoff:definition_unavailable:" + planned["code"])
    source_payload = planned["request"]["payload"]
    if ({key: value for key, value in source_payload.items() if key not in {"messages", "format"}}
            != {key: value for key, value in ordinary.items() if key not in {"messages", "format"}}):
        raise ValueError("writer_source_handoff:definition_options_changed")
    contexts = [json.loads(payload["messages"][0]["content"]) for payload in (ordinary, source_payload)]
    for context in contexts:
        context.pop("constructors", None)
        context.pop("reply")
        context["repair"].pop("instruction")
    if contexts[0] != contexts[1]:
        raise ValueError("writer_source_handoff:definition_evidence_changed")
    return planned


def _observe(frozen, request, source_plan, source_row, endpoint, *, send=None):
    rejected = list(frozen["repair"]["rejected"])
    prior = source_row["source_repair"]
    if prior["code"] == "writer_source:contradicts":
        rejected.append(prior["typed_reply"])
    timeout = frozen["wire"]["timeout_seconds"]
    send = model.chat if send is None else send
    basis = {**frozen, "repair": {**frozen["repair"], "rejected": rejected}}
    if source_plan is None:
        planned = {"weight": 0, "ignored": [], "write_budget": {"num_predict": request["options"]["num_predict"]}, "payload": request}
        row, reply = contract._sent(send, endpoint, "ollama", timeout, writer.TARGET, planned)
        decision = row.get("fill") or ("transport" if "transport" in row else "parsed")
        evaluated = writer.evaluate(basis, reply, decision)
    else:
        row, reply = writer_source.attempt(send, endpoint, "ollama", timeout, frozen["unit"], writer.TARGET,
                                           source_plan, {repair.candidate_key(value) for value in rejected})
        evaluated = definition.evaluate_source(basis, row, reply)
    return {"row": row, "evaluation": evaluated}


def _behavioral_input(frozen, folder):
    """Bind the actual second-definition wire and reproduce its controlled request."""
    stored = _member(_SECOND, "campaign/live.json")["row"]
    wire = _member(_SECOND, "campaign/wire/call_0000.json")
    request = _member(_SECOND, "campaign/request.json")
    if (request != wire["request"] or request != stored["request"]
            or wire["content"] != stored["reply"] or wire["content"] != wire["raw_response"]["message"]["content"]
            or wire["telemetry"] != stored["telemetry"] or wire["telemetry"].get("done_reason") != "stop"
            or wire["api"] != "ollama" or wire["endpoint"] != frozen["model"]["endpoint"]
            or wire["timeout_seconds"] != frozen["wire"]["timeout_seconds"] or request["options"] != writer.OPTIONS):
        raise ValueError("writer_source_handoff:behavioral_wire_changed")
    ordinary, _, _ = replay(frozen, _source("syntax"), folder)
    if (ordinary != _member(_FALLBACK, "campaign/request.json")
            or _definition_request(frozen, ordinary)["request"]["payload"] != request):
        raise ValueError("writer_source_handoff:behavioral_control_changed")
    return wire, stored


def _without_handoff(request):
    content = json.loads(request["messages"][0]["content"])
    del content["repair"]["source_repair"]
    return {**request, "messages": [{**request["messages"][0], "content": content}]}


def _behavioral_evidence(frozen, source_plan, handoff, replayed, archived, wire):
    """Require the exact newly contradicted candidate, both checks and repeat guard."""
    observed = replayed["source_repair"]
    evidence = definition.evaluate_source(frozen, replayed, None)
    checks = evidence["source_checks"]
    request = source_plan["request"]["payload"]
    if (_without_handoff(request) != _without_handoff(wire["request"])
            or observed != archived["source_repair"] or handoff.get("witnesses") != checks
            or evidence["route"] != "writer_source:contradicts" or not evidence["parsed_reply"] or not evidence["typed_reply"]
            or len(checks) != 2 or [row["call"] for row in checks] != source_plan["calls"]
            or any("observed" not in row or not row["verdict"].startswith("contradicts:") for row in checks)):
        raise ValueError("writer_source_handoff:behavioral_evidence_changed")

    def echo(_endpoint, payload, _timeout, _api):
        if payload != request:
            raise ValueError("writer_source_handoff:behavioral_repeat_request_changed")
        return wire["content"], wire["telemetry"]

    repeated = _observe(frozen, request, source_plan, replayed, wire["endpoint"], send=echo)["evaluation"]
    if (repeated["route"] != "writer_source:repeated" or repeated["source_checks"]
            or repeated["typed_reply_sha256"] != evidence["typed_reply_sha256"]):
        raise ValueError("writer_source_handoff:behavioral_repeat_changed")
    return {"archive_sha256": _ARCHIVES[_SECOND], "wire": "campaign/wire/call_0000.json",
            "prior": evidence, "exact_repeat": repeated}


def _prune_measured_cycle(frozen, ordinary, source_plan, source_row):
    """Vary only the grammar at the decision that reproduced the first source."""
    control = _member(_CYCLE, "campaign/wire/call_0000.json")
    old = _member(_LIVE, "campaign/live.json")["row"]
    measured = source_plan["request"]["payload"]
    if (control["request"] != measured or control["raw_response"]["message"]["content"] != control["content"]
            or json.loads(control["content"]) != json.loads(old["reply"])):
        raise ValueError("writer_source_handoff:cycle_control_changed")
    basis = contract.contract_digest(frozen["unit"])
    history = [writer_source.history_row(row, basis, writer.TARGET) for row in (old, source_row)]
    plan = _definition_request(frozen, ordinary, source_history=history)
    payload = plan["request"]["payload"]
    if (not all(history) or {entry["sha256"] for entry in plan.get("source_exclusions", [])} != {row["sha256"] for row in history}
            or payload == measured or {**payload, "format": measured["format"]} != measured):
        raise ValueError("writer_source_handoff:cycle_exclusion_changed")
    return plan


def execute(out, kind, expected_head=None, *, representation="ast", prune_history=False):
    if prune_history and (kind, representation) != ("behavioral", "definition"):
        raise ValueError("writer_source_handoff:cycle_requires_behavioral_definition")
    if representation == "definition" and kind == "literal" and expected_head is not None:
        raise ValueError("writer_source_handoff:live_comparison_requires_original_source")
    if kind == "behavioral" and representation != "definition":
        raise ValueError("writer_source_handoff:behavioral_requires_definition")
    frozen = writer.inputs()
    out.mkdir(parents=True, exist_ok=False)
    if kind == "behavioral":
        archived_wire, archived_row = _behavioral_input(frozen, out / "offline-control")
        raw = archived_wire["content"]
    else:
        archived_wire = archived_row = None
        raw = _source(kind)
    ordinary, source_row, handoff = replay(frozen, raw, out / "offline")
    request = ordinary
    if kind == "syntax" and request != _member(_FALLBACK, "campaign/request.json"):
        raise ValueError("writer_source_handoff:measured_ast_request_changed")
    source_plan = _definition_request(frozen, request) if representation == "definition" else None
    if source_plan is not None:
        request = source_plan["request"]["payload"]
    baseline = writer.baseline(frozen)
    transfer, helper = writer.instruments()
    report = {"format": "uroboros.writer-source-handoff-probe/1", "arm": kind, "representation": representation, "model_calls": 0,
              "source_archive_sha256": writer.digest(_LIVE.read_bytes()), "literal_archive_sha256": writer.digest(_LITERAL.read_bytes()),
              "repair_archive_sha256": writer.ARCHIVE_SHA256, "source_handoff": handoff, "status": "replayed"}
    helper.save(out / "archived-witness-checks.json", baseline)
    if archived_wire is not None and archived_row is not None:
        evidence = _behavioral_evidence(frozen, source_plan, handoff, source_row, archived_row, archived_wire)
        helper.save(out / "behavioral-input.json", evidence)
        report["behavioral_input"] = "behavioral-input.json"
    if prune_history:
        source_plan = _prune_measured_cycle(frozen, ordinary, source_plan, source_row)
        request = source_plan["request"]["payload"]
        report["source_choice"] = {"control_sha256": _ARCHIVES[_CYCLE], "exclusions": source_plan["source_exclusions"]}
    helper.save(out / "request.json", request)
    if expected_head is not None:
        before = writer._environment(transfer, helper)
        archived = frozen["model"]
        observed = before["model"]
        if before["head"] != expected_head or any(not writer.same(observed[key], archived[key]) for key in ("profile_key", "api", "endpoint", "digest")):
            raise ValueError("writer_source_handoff:environment_changed")
        if kind == "behavioral":
            controlled = _member(_CYCLE if prune_history else _SECOND, "campaign/environment.json")
            if before["server"] != controlled["server"] or before["model"] != controlled["model"]:
                raise ValueError("writer_source_handoff:behavioral_environment_changed")
        helper.save(out / "environment.json", before)
        report["status"] = "running"
        helper.save(out / "probe.json", report)
        try:
            with helper.capture_wire(out / "wire"):
                result = _observe(frozen, request, source_plan, source_row, archived["endpoint"])
            helper.save(out / "live.json", result)
            if not writer.same(before, writer._environment(transfer, helper)):
                raise ValueError("writer_source_handoff:environment_drift")
            if source_plan is not None:
                definition._handoff(out, frozen, result, helper)
            report["status"] = "completed"
        finally:
            if report["status"] == "running":
                report["status"] = "interrupted"
            report["model_calls"] = len(list((out / "wire").glob("call_*.json")))
            helper.save(out / "probe.json", report)
    helper.save(out / "probe.json", report)
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--arm", choices=("syntax", "literal", "behavioral"), default="syntax")
    parser.add_argument("--representation", choices=("ast", "definition"), default="ast")
    parser.add_argument("--prune-history", action="store_true", help="Change only the definition grammar at the measured repeated-source decision.")
    parser.add_argument("--run-at-head", help="Send one local request only at this exact Git head.")
    options = parser.parse_args()
    result = execute(options.out, options.arm, options.run_at_head, representation=options.representation, prune_history=options.prune_history)
    print(json.dumps({"status": result["status"], "model_calls": result["model_calls"]}))


if __name__ == "__main__":
    main()
