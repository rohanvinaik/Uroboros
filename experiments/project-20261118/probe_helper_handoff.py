"""Replay a sealed repair pass and compare its next full proposal with/without the checked helper.

Without --expected-head this writes the frozen pair and historical replay only.
With --expected-head it sends each request once, in order, to the local 4B.
If the current controller reaches a different decision, record its actual
request and stop before supplying the archived reply. The original matched
wires and outcomes remain available from their sealed measurement.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import subprocess
import tarfile
import uuid
from pathlib import Path
from unittest.mock import patch

import run_project as campaign

from uroboros.harness import (
    authoring,
    local_calls,
    model,
    module_layout,
    module_project,
    project_behavior_repair,
    project_partition,
    project_translation,
)
from uroboros.semantics import read
from uroboros.semantics.claims import _calls
from uroboros.semantics.predicates import canonical
from uroboros.semantics.read import trace_hash

ARCHIVE = campaign.HERE / "results/local4b-control-08/evidence.tar.gz"
ARCHIVE_SHA = "16a993b31888ea61c63f3dd7f80a15b5ca22d310a91dfd091d212185899e9645"
TARGET = "charge_impl"
ARMS = ("without_helper", "with_helper")
MEASURED = campaign.HERE / "results/local4b-helper-prefix-matched-01"
MEASURED_SHA = "2271e5554226cdf9311b162560d74fe1c9c7c41ab91bca362c5a6c5272c67add"
MEASURED_REVISION = "63e61ffd36b31d18ec63d4a4e2c9dd343fdb746c"


def _digest(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()).hexdigest()


def _claims(reading):
    return [canonical(claim.predicate) for claim in reading.claims]


def recorded_pair():
    """Read the original two requests and grades, bound to the actual wire records."""
    archive = MEASURED / "evidence.tar.gz"
    if campaign.digest(archive) != MEASURED_SHA:
        raise ValueError("helper_probe:measured_archive_changed")
    with tarfile.open(archive) as evidence:
        def record(path):
            return json.load(evidence.extractfile("campaign/" + path))

        frozen = record("frozen.json")
        measured = record("probe.json")
        if (record("basis-before.json")["revision"] != MEASURED_REVISION or frozen["archive_sha256"] != ARCHIVE_SHA
                or measured["status"] != "completed" or measured["model_calls"] != 2):
            raise ValueError("helper_probe:measured_basis_changed")
        for arm in ARMS:
            wire = record(arm + "/call_0000.json")
            if (wire["status"] != "returned" or wire["request"] != frozen["payloads"][arm]
                    or _digest(wire["request"]) != measured["request_sha256"][arm]):
                raise ValueError("helper_probe:measured_wire_changed")
    return frozen, measured


class _DifferentQuestion(BaseException):
    """Stop a scripted replay before its archived answer reaches a different request."""


def prepare(out, archive=ARCHIVE):
    if campaign.digest(archive) != ARCHIVE_SHA:
        raise ValueError("helper_probe:archive_changed")
    with tarfile.open(archive) as evidence:
        def record(path):
            return json.load(evidence.extractfile("campaign/" + path))

        brief = evidence.extractfile("campaign/project/brief.txt").read().decode()
        prior = [module_project._summary(record(f"project/design_{i:02d}/report.json")) for i in range(2)]
        calls = record("project/design_02/calls.json")
        served = record("basis-before.json")["model"]
    original, redraw, historical_full = calls
    replay = out / "scripted-replay"
    replay.mkdir()
    # These identities bind the *original* two recorded judgments. The generated
    # requests are labeled replay; they do not receive a fresh reviewer identity.
    transport = []
    native_ask = project_translation.build._ask
    changed = {}

    def step(folder, result, model_key, operation, prompt, form, _chat, function=None):
        index = len(transport)
        expected = calls[index] if index < len(calls) else None
        same = expected is not None and (operation, function) == (expected["operation"], expected.get("function"))
        if same and function is not None:
            old = json.loads(expected["request"]["payload"]["messages"][0]["content"])
            same = all(prompt.get(key) == old.get(key) for key in ("function", "original", "standing", "scope", "declarations", "residuals"))

        def replay_reply(endpoint, payload, timeout, api):
            if not same:
                changed.update(status="not_applicable", answered=len(transport),
                               expected={"operation": expected["operation"], "function": expected.get("function")} if expected else None,
                               actual={"operation": operation, "function": function},
                               completed=[{"operation": c["operation"], "function": c.get("function"),
                                           "identity": c["identity"], "outcome": c["value"]["outcome"]} for c in result["calls"]])
                campaign.save(replay / "changed-request.json", {"endpoint": endpoint, "api": api, "timeout": timeout, "payload": payload})
                raise _DifferentQuestion
            transport.append((endpoint, payload, timeout, api))
            return json.dumps({"answer": expected["value"]}), {"scripted_replay": True}

        # Only replies to the same archived question retain their historic identity.
        if not same:
            return native_ask(folder, result, model_key, operation, prompt, form, replay_reply, function)
        identity = uuid.UUID(expected["identity"]["call"].split(":")[1])
        with patch.object(local_calls.uuid, "uuid4", return_value=identity):
            return native_ask(folder, result, model_key, operation, prompt, form, replay_reply, function)

    try:
        with patch.object(project_translation.build, "_ask", side_effect=step):
            translated = project_translation.translate(brief, replay, served["profile_key"], prior)
    except _DifferentQuestion:
        return {"applicability": changed}
    rows = translated["calls"]
    if ([(row["operation"], row.get("function"), row["identity"], row["value"]) for row in rows]
            != [(row["operation"], row.get("function"), row["identity"], row["value"]) for row in calls]
            or translated["code"] != "project:semantic_residual" or rows[-1]["operation"] != "project_translation"):
        raise ValueError("helper_probe:recorded_decision_unreachable")
    wire = rows[-1]["request"]
    yes = wire["payload"]
    endpoint, sent, timeout, api = transport[-1]
    old_wire = historical_full["request"]["payload"]
    settings = {key: val for key, val in yes.items() if key not in {"format", "messages"}}
    old_settings = {key: val for key, val in old_wire.items() if key not in {"format", "messages"}}
    if sent != yes or settings != old_settings or (endpoint, api) != (wire["endpoint"], wire["api"]):
        raise ValueError("helper_probe:wire_settings_changed")
    branches = yes["format"]["properties"]["answer"]["anyOf"]
    outcomes = {branch["properties"]["outcome"]["enum"][0] for branch in branches}
    if outcomes != {"composed", "proposed", "abstain"}:
        raise ValueError("helper_probe:ungraded_choice")
    msg = json.loads(yes["messages"][0]["content"])
    handoff = msg["behavior_redesign"]
    if (handoff["function"] != redraw["function"] or handoff["requested_by"] != redraw["identity"]
            or handoff["reason"] != redraw["value"]["reason"] or handoff["design"] != prior[-1]["identity"]):
        raise ValueError("helper_probe:redesign_changed")
    prefix = handoff["earlier_hypotheses"]
    [helper] = prefix["hypotheses"]
    names = [row["name"] for row in prior[-1]["functions"]]
    reading = read(helper["rendered"], {"inputs": dict(helper["frame"]["inputs"]), "functions": names})
    if (helper["function"] != TARGET or helper["origin"] != original["identity"] or reading.premises is None
            or helper["reading"] != trace_hash(reading) or prefix["basis"] != prior[-1]["identity"]
            or (yes["options"], wire["api"], wire["endpoint"]) !=
            (historical_full["request"]["payload"]["options"], served["api"], served["endpoint"])
            or yes["options"]["temperature"] != 0 or yes["model"] != served["profile"]["name"]):
        raise ValueError("helper_probe:helper_or_model_changed")
    if len(yes["messages"]) != 1 or yes["messages"][0]["content"] != json.dumps(msg, ensure_ascii=False):
        raise ValueError("helper_probe:message_encoding_changed")
    del handoff["earlier_hypotheses"]
    no = copy.deepcopy(yes)
    no["messages"][0]["content"] = json.dumps(msg, ensure_ascii=False)
    handoff["earlier_hypotheses"] = prefix
    reconstructed = copy.deepcopy(no)
    reconstructed["messages"][0]["content"] = json.dumps(msg, ensure_ascii=False)
    if reconstructed != yes:
        raise ValueError("helper_probe:unmatched_requests")
    return {
        "payloads": dict(zip(ARMS, (no, yes), strict=True)), "helper": helper, "expected_claims": _claims(reading),
        "brief": brief, "model": served, "archive_sha256": ARCHIVE_SHA, "prior_design": prior[-1]["identity"],
        "historical_full": historical_full["value"], "historical_author": historical_full["identity"],
        "endpoint": endpoint, "api": api, "timeout": timeout, "partition": translated.get("partition_constraint"),
    }


def _helper_status(frozen, functions, layout, readings):
    expected = frozen["helper"]
    if TARGET not in functions:
        return {"status": "omitted"}
    frame = project_behavior_repair._frame(TARGET, functions, layout)
    reading = readings.get(TARGET)
    if reading is None or reading.premises is None:
        return {"status": "unreadable", "frame": frame}
    deps = sorted({c.callee for claim in reading.claims for c in _calls(claim.predicate) if c.callee in functions})
    dependencies = [project_behavior_repair._frame(name, functions, layout) for name in deps]
    matched_frame = frame == expected["frame"] and dependencies == expected["dependencies"]
    matched_claims = _claims(reading) == frozen["expected_claims"]
    return {"status": "retained" if matched_frame and matched_claims else "revised", "frame": frame, "dependencies": dependencies,
            "matched_frame": matched_frame, "matched_claims": matched_claims, "prose": functions[TARGET]["prose"],
            "reading": trace_hash(reading)}


def grade(frozen, content, author):
    decision = {"helper": {"status": "unobserved"}, "edges": {"outcome": "unmeasured"}, "findings": [],
                "admission": "unmeasured", "independent_acceptance": "unmeasured"}
    try:
        answer = json.loads(content)
        wire = frozen["payloads"][ARMS[0]]["format"]
        valid = local_calls.matches(answer, wire)
    except (TypeError, ValueError, RecursionError):
        valid = False
    if not valid:
        return {**decision, "stage": "invalid_reply"}
    raw = answer["answer"]
    if raw["outcome"] == "abstain":
        return {**decision, "stage": "abstained", "reason": raw["reason"]}
    try:
        choice = project_partition.resolve(raw, frozen["partition"])
    except ValueError as error:
        return {**decision, "stage": "layout", "findings": [{"code": str(error)}]}
    bindings, rows, layout, cli = project_translation._declarations(choice)
    if bindings["outcome"] != "ready":
        return {**decision, "stage": "bindings", "findings": [bindings]}
    findings = []
    if choice["outcome"] == "composed":
        _, findings = project_translation._render_behaviors(choice, rows)
    functions = {row["name"]: row for row in rows}
    readings = {row["name"]: read(row["prose"], {"inputs": row["inputs"], "functions": list(functions)})
                for row in rows if "prose" in row}
    for name, reading in readings.items():
        findings.extend({"function": name, "code": "semantics:" + span["why"], "detail": span} for span in reading.refused)
    decision.update(helper=_helper_status(frozen, functions, layout, readings), findings=findings, functions=list(functions),
                    readable=[name for name, reading in readings.items() if reading.premises is not None])
    if findings:
        return {**decision, "stage": "behavior"}
    draft = authoring.draft({"path": "project_unit.py", "doc": frozen["brief"], "functions": rows}, author)
    if draft["outcome"] != "drafted":
        return {**decision, "stage": "draft", "findings": draft["residuals"]}
    edges = module_layout.check_edges(draft["contract"], layout, cli)
    return {**decision, "stage": "graph_ready" if edges["outcome"] == "ready" else "edges", "edges": edges,
            "findings": [] if edges["outcome"] == "ready" else [edges]}


def _basis():
    return {**campaign.basis("control"), "probe_sha256": campaign.digest(Path(__file__))}


def _clean():
    return not subprocess.check_output(["git", "status", "--porcelain", "--untracked-files=all"], cwd=campaign.ROOT).strip()


def execute(out, expected_head=None):
    clean = _clean() if expected_head is not None else None
    out.mkdir(parents=True, exist_ok=False)
    frozen = prepare(out)
    if frozen.get("applicability", {}).get("status") == "not_applicable":
        _, recorded = recorded_pair()
        result = {"status": "not_applicable", "model_calls": 0, "arms": {}, **frozen,
                  "recorded": {"revision": MEASURED_REVISION, "archive_sha256": MEASURED_SHA,
                               "request_sha256": recorded["request_sha256"], "report": recorded}}
        campaign.save(out / "probe.json", result)
        return result
    campaign.save(out / "frozen.json", frozen)
    historical = grade(frozen, json.dumps({"answer": frozen["historical_full"]}), frozen["historical_author"])
    result = {"status": "replayed", "model_calls": 0, "historical": historical, "arms": {},
              "order": list(ARMS), "request_sha256": {arm: _digest(p) for arm, p in frozen["payloads"].items()}}
    campaign.save(out / "probe.json", result)
    if expected_head is None:
        return result
    result["status"] = "preflight"
    campaign.save(out / "probe.json", result)
    before = _basis()
    campaign.save(out / "basis-before.json", before)
    served = before["model"]
    if not clean or before["revision"] != expected_head or any(served[k] != frozen["model"][k] for k in ("profile_key", "digest", "api", "endpoint")):
        result["status"] = "preflight_refused"
        campaign.save(out / "probe.json", result)
        raise ValueError("helper_probe:environment_changed")
    result["status"] = "running"
    campaign.save(out / "probe.json", result)
    for arm, payload in frozen["payloads"].items():
        author = {"kind": "model", "model": payload["model"], "call": "project_translation:" + uuid.uuid4().hex}
        capture = out / arm
        with campaign.TOOLS["capture_wire"](capture), model.temperature_policy(0):
            try:
                content, telemetry = model.chat(frozen["endpoint"], payload, frozen["timeout"], frozen["api"])
            except model.TransportError as exc:
                observed = {"stage": "transport_fault", "reason": str(exc)}
            except (AttributeError, TypeError) as exc:
                fault = json.loads((capture / "call_0000.json").read_bytes())
                if "raw_response" not in fault or isinstance(fault["raw_response"], dict):
                    raise
                observed = {"stage": "invalid_transport_envelope", "reason": type(exc).__name__}
            else:
                observed = {**grade(frozen, content, author), "telemetry": telemetry}
        record = json.loads((capture / "call_0000.json").read_bytes())
        if record["request"] != payload or (record["endpoint"], record["api"], record["timeout_seconds"]) != (
                frozen["endpoint"], frozen["api"], frozen["timeout"]):
            raise ValueError("helper_probe:wire_drift")
        raw = record.get("raw_response")
        result["arms"][arm] = {"author": author, **observed, "reported_tokens": {
            "prompt": raw.get("prompt_eval_count") if isinstance(raw, dict) else None,
            "output": raw.get("eval_count") if isinstance(raw, dict) else None}}
        result["model_calls"] = sum(1 for label in ARMS for _ in (out / label).glob("call_*.json"))
        campaign.save(out / "probe.json", result)
        after = _basis()
        campaign.save(out / (arm + ".basis-after.json"), after)
        if after != before:
            result["status"] = "basis_changed"
            campaign.save(out / "probe.json", result)
            raise ValueError("helper_probe:basis_drift")
    result["status"] = "completed"
    campaign.save(out / "probe.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--expected-head", help="Send the matched pair once at this exact clean commit")
    args = parser.parse_args(argv)
    result = execute(args.out, args.expected_head)
    print(json.dumps({"status": result["status"], "model_calls": result["model_calls"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
