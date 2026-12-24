"""Measure the hard-13 scoped return/exception question at its original wire.

Without --expected-head, verify the archive, replay its recorded reply through
the local seat, and write the two matched requests. With --expected-head send
one fresh request per arm. No test cases or reference choices enter either arm.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import tarfile
from pathlib import Path

import probe_helper_handoff as helper
import run_project as campaign

from uroboros.harness import local_calls, model
from uroboros.harness import project_behavior_repair as scoped
from uroboros.semantics.read import trace_hash

ARCHIVE = campaign.HERE / "results/local4b-hard-13"
SEALED = "bca0f718598b5ad1440bf23a5fd69017b57a159a788e447ce0274182dc5584d1"
MEMBER = "project/design_02/calls.json"
ARMS = ("original", "return_on_success")


def prepare():
    archive = ARCHIVE / "evidence.tar.gz"
    manifest = json.loads((ARCHIVE / "manifest.json").read_bytes())
    if campaign.digest(archive) != SEALED or manifest["evidence_sha256"] != SEALED:
        raise ValueError("scoped_probe:archive_changed")
    with tarfile.open(archive) as sealed:
        def load(path):
            data = sealed.extractfile("campaign/" + path).read()
            if hashlib.sha256(data).hexdigest() != manifest["files"][path]:
                raise ValueError("scoped_probe:member_changed:" + path)
            return json.loads(data)

        row = load(MEMBER)[0]
        served = load("basis-before.json")["model"]
    if (row["operation"], row["function"], row["outcome"], row["value"]["outcome"]) != (
            "project_behavior_revision", "parse_span", "admitted", "redesign"):
        raise ValueError("scoped_probe:historical_decision_changed")
    wire = row["request"]
    original = wire["payload"]
    form = original["format"]["properties"]["answer"]
    [message] = original["messages"]
    held = json.loads(message["content"])
    functions = {d["name"]: {"name": d["name"], "inputs": d["inputs"], "returns": d["return_type"]} for d in held["declarations"]}
    current = held["function"]
    if (functions[current["name"]] != current or current["name"] != row["function"] or held["standing"] != "unconfirmed"
            or original["options"]["temperature"] != 0 or served["digest"] != "d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04"):
        raise ValueError("scoped_probe:frame_changed")
    if scoped._form(current, functions, unconfirmed=True) != form:
        raise ValueError("scoped_probe:reply_form_changed")
    question = scoped._question(held["original"], held, current, functions, {}, form)
    revised = copy.deepcopy(original)
    revised["messages"][0]["content"] = json.dumps(question, ensure_ascii=False)
    cue = question["grammar"].pop("return_on_success", None)
    if not cue or json.dumps(question, ensure_ascii=False) != message["content"]:
        raise ValueError("scoped_probe:unmatched_context")
    return {"archive_sha256": SEALED, "member_sha256": manifest["files"][MEMBER], "function": current["name"],
            "functions": functions, "operation": row["operation"], "model": served, "endpoint": wire["endpoint"], "api": wire["api"],
            "payloads": dict(zip(ARMS, (original, revised), strict=True)), "cue": cue, "historical": row["value"],
            "original_identity": row["identity"], "record": row["records"]["records"][0]}


def _result(frozen, selected):
    if selected["outcome"] != "admitted":
        return {"disposition": "seat:" + selected["outcome"], "reason": selected.get("reason")}
    value = selected["value"]
    result = {"disposition": value["outcome"], "choice": value}
    if value["outcome"] == "replace":
        trace, prose, reading, findings = scoped._render_replacement(frozen["function"], value, frozen["functions"])
        result.update(compiler=trace, prose=prose, residuals=findings,
                      reading=trace_hash(reading) if reading is not None else None,
                      readable=reading is not None and reading.premises is not None)
    return result


def _ask(frozen, payload, transport):
    # Use the production cassette parser and complete request builder. Only the
    # exact single registered payload can reach this arm's chosen transport.
    sent = []
    def exact(endpoint, actual, timeout, api):
        if (sent or actual != payload or timeout != frozen["model"]["profile"]["timeout_s"]
                or (endpoint, api) != (frozen["endpoint"], frozen["api"])):
            raise ValueError("scoped_probe:wire_changed")
        sent.append(True)
        return transport(endpoint, actual, timeout, api)

    content = payload["messages"][0]["content"]
    with model.temperature_policy(0):
        selected = local_calls.ask(frozen["model"]["profile_key"], content, payload["format"]["properties"]["answer"],
                                   frozen["operation"], chat=exact)
    if sent != [True] or selected["request"]["payload"] != payload:
        raise ValueError("scoped_probe:wire_unavailable")
    return selected


def _basis():
    return {**campaign.basis("span"), "probe_sha256": campaign.digest(Path(__file__))}


def execute(out, expected_head=None):
    clean = helper._clean() if expected_head is not None else None
    out = out.resolve()
    out.mkdir(parents=True)
    frozen = prepare()
    campaign.save(out / "frozen.json", frozen)
    for arm, payload in frozen["payloads"].items():
        campaign.save(out / (arm + ".request.json"), payload)
    archived = frozen["record"]
    def recorded(*_args):
        return archived["content"], archived["telemetry"]

    for payload in frozen["payloads"].values():
        replay = _ask(frozen, payload, recorded)
        if replay["value"] != frozen["historical"]:
            raise ValueError("scoped_probe:historical_reply_changed")
    report = {"status": "prepared", "model_calls": 0, "order": list(ARMS), "historical": frozen["historical"],
              "request_sha256": {arm: helper._digest(p) for arm, p in frozen["payloads"].items()},
              "arms": {}, "project_review": "unmeasured", "delivery": "unmeasured"}
    campaign.save(out / "probe.json", report)
    if expected_head is None:
        return report
    try:
        before = _basis()
        campaign.save(out / "basis-before.json", before)
        if not clean or before["revision"] != expected_head or before["model"] != frozen["model"]:
            raise ValueError("scoped_probe:basis_changed")
        report["status"] = "running"
        campaign.save(out / "probe.json", report)
        for arm, payload in frozen["payloads"].items():
            capture = out / arm
            with campaign.TOOLS["capture_wire"](capture):
                try:
                    selected = _ask(frozen, payload, model.chat)
                except (model.TransportError, AttributeError, TypeError) as error:
                    fault = json.loads((capture / "call_0000.json").read_bytes())
                    if fault.get("status") != "fault" or (not isinstance(error, model.TransportError) and "raw_response" not in fault):
                        raise
                    observed = {"disposition": "transport_fault", "reason": str(error)}
                else:
                    campaign.save(capture / "selection.json", selected)
                    observed = {**_result(frozen, selected), "identity": selected["identity"]}
            [path] = list(capture.glob("call_*.json"))
            record = json.loads(path.read_bytes())
            if record["request"] != payload or (record["endpoint"], record["api"]) != (frozen["endpoint"], frozen["api"]):
                raise ValueError("scoped_probe:wire_drift")
            if record["status"] == "fault":
                observed.update(disposition="transport_fault", reason=record.get("detail"))
            raw = record.get("raw_response")
            report["arms"][arm] = {**observed, "tokens": {k: raw.get(k) if isinstance(raw, dict) else None
                                                         for k in ("prompt_eval_count", "eval_count")}}
            report["model_calls"] += 1
            campaign.save(out / "probe.json", report)
            after = _basis()
            campaign.save(out / (arm + ".basis-after.json"), after)
            if after != before:
                raise ValueError("scoped_probe:basis_drift")
        report["status"] = "incomplete_transport" if any(r["disposition"] == "transport_fault" for r in report["arms"].values()) else "completed"
    except (ValueError, KeyError, TypeError, OSError) as error:
        report.update(status="instrument_error", error=str(error))
    finally:
        report["model_calls"] = sum(1 for arm in ARMS for _ in (out / arm).glob("call_*.json"))
        campaign.save(out / "probe.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-head", help="Send each arm once at this exact clean commit")
    args = parser.parse_args(argv)
    report = execute(args.out, args.expected_head)
    print(json.dumps({k: report.get(k) for k in ("status", "model_calls", "error")}))
    return int(report["status"] not in ("completed", "prepared", "incomplete_transport"))


if __name__ == "__main__":
    raise SystemExit(main())
