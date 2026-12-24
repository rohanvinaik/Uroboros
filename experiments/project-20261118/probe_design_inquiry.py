"""Follow the archived hard-13 parser decision through current project translation.

Prepare without inference by default. --expected-head runs the inquiry-enabled
decision and its ordinary downstream translation on a clean, pinned checkout.
--with-baseline also runs the identical starting state with inquiry disabled,
after the treatment. Only the two sealed prior designs are supplied. The live
model chooses all source, examples, subsequent replacements, and review answers.
The outcome covers this translation, up to a finalized contract ready for
construction. A full build, delivery, and transfer require separate runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import tarfile
from pathlib import Path

import probe_helper_handoff as helper
import probe_scoped_return as historical
import run_project as campaign

from uroboros.harness import detective, model, module_project, project_translation

TARGET = "parse_span"
ARMS = {"inquiry": 1, "decision_only": 0}
HELD = ("original", "function", "standing", "declarations", "scope", "residuals")


def _archive():
    folder = historical.ARCHIVE
    archive = folder / "evidence.tar.gz"
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if campaign.digest(archive) != historical.SEALED or manifest["evidence_sha256"] != historical.SEALED:
        raise ValueError("design_probe:archive_changed")
    with tarfile.open(archive) as sealed:
        def read(path):
            content = sealed.extractfile("campaign/" + path).read()
            if hashlib.sha256(content).hexdigest() != manifest["files"][path]:
                raise ValueError("design_probe:member_changed:" + path)
            return content

        brief = read("project/brief.txt").decode()
        prior = [module_project._summary(json.loads(read(f"project/design_{i:02d}/report.json")), partition_history=True)
                 for i in range(2)]
        first = json.loads(read(historical.MEMBER))[0]
        served = json.loads(read("basis-before.json"))["model"]
    if ((first["operation"], first["function"], first["outcome"], first["value"]["outcome"]) !=
            ("project_behavior_revision", TARGET, "admitted", "redesign") or brief != (campaign.HERE / "brief.txt").read_text()):
        raise ValueError("design_probe:historical_decision_changed")
    return {"brief": brief, "previous": prior, "historical": first, "served": served}


def _translate(frozen, folder, budget, chat):
    folder.mkdir()
    with model.temperature_policy(0):
        return project_translation.translate(frozen["brief"], folder, frozen["served"]["profile_key"], frozen["previous"],
                                             chat, design_inquiry_budget=budget)


def _question(payload):
    [message] = payload["messages"]
    return json.loads(message["content"])


class _RequestCaptured(BaseException):
    """Stop before transport, outside the harness's ordinary Exception handling."""


def _first_request(frozen, folder, budget):
    wire = {}

    def capture(endpoint, payload, timeout_s, api):
        wire.update(endpoint=endpoint, payload=payload, timeout_s=timeout_s, api=api)
        raise _RequestCaptured

    try:
        _translate(frozen, folder, budget, capture)
    except _RequestCaptured:
        pass
    else:
        raise ValueError("design_probe:scoped_decision_unreachable")
    prior = frozen["historical"]["request"]
    old, current = _question(prior["payload"]), _question(wire["payload"])
    if any(old[key] != current.get(key) for key in HELD):
        raise ValueError("design_probe:declaration_or_findings_changed")
    if (wire["endpoint"] != prior["endpoint"] or wire["api"] != prior["api"] or
            wire["timeout_s"] != frozen["served"]["profile"]["timeout_s"] or
            _settings(wire["payload"]) != _settings(prior["payload"]) or
            wire["payload"]["options"]["temperature"] != 0):
        raise ValueError("design_probe:wire_settings_changed")
    return wire


def _settings(payload):
    return {key: value for key, value in payload.items() if key not in ("format", "messages")}


def _choices(payload):
    return payload["format"]["properties"]["answer"]["anyOf"]


def prepare(out):
    frozen = _archive()
    requests = {arm: _first_request(frozen, out / ("prepare-" + arm), budget) for arm, budget in ARMS.items()}
    enabled, baseline = (requests[name]["payload"] for name in ARMS)
    forms = _choices(enabled)
    offered = [form for form in forms if form["properties"]["outcome"]["enum"] == ["experiment"]]
    if len(offered) != 1 or [form for form in forms if form not in offered] != _choices(baseline):
        raise ValueError("design_probe:unmatched_decision_choices")
    held = _question(enabled)
    if not held.pop("python_experiment", None) or held != _question(baseline):
        raise ValueError("design_probe:unmatched_decision_prompt")
    for arm, wire in requests.items():
        campaign.save(out / (arm + ".request.json"), wire)
    campaign.save(out / "historical.json", frozen["historical"])
    campaign.save(out / "prefix.json", frozen["previous"])
    return frozen, requests


PARSER_SCOPE = "project_behavior_scope"
PARSER_SIGNATURE_REPAIR = "project_behavior_signature_repair"
PARSER_GUARDS = "project_behavior_guards"
PARSER_GUARD_CONSTRUCTION = "project_behavior_guard_construction"
PARSER_CONSTRUCTIONS = ("project_behavior_construction", "project_behavior_formula", "project_behavior_operands", "project_behavior_retained",
                        PARSER_GUARDS, PARSER_GUARD_CONSTRUCTION)
PARSER_DECISIONS = ("project_behavior_revision", PARSER_SCOPE, PARSER_SIGNATURE_REPAIR, *PARSER_CONSTRUCTIONS)


def _measure(translation):
    calls = translation["calls"]
    parser = [row for row in calls if row.get("function") == TARGET and row["operation"] in PARSER_DECISIONS]
    inquiries = [entry for entry in translation.get("behavior_revision", {}).get("inquiries", []) if entry["function"] == TARGET]
    seen = [row["observation"] for entry in inquiries for row in entry["observations"]]
    parser_decisions = []
    for row in parser:
        decision = {"seat": row["outcome"], "selection": row.get("value"), "identity": row.get("identity")}
        if row["operation"] in (PARSER_SCOPE, "project_behavior_retained", PARSER_SIGNATURE_REPAIR, PARSER_GUARDS, PARSER_GUARD_CONSTRUCTION):
            decision["operation"] = row["operation"]
        parser_decisions.append(decision)
    feedback = [_question(row["request"]["payload"]).get("python_observations") for row in parser if "request" in row]
    result = {"parser_decisions": parser_decisions, "inquiries": inquiries, "feedback_in_followup": any(feedback),
              "observed_int": any(o["status"] == "returned" and o.get("value", {}).get("type") == "int" for o in seen),
              "observed_value_error": any(o["status"] == "raised" and o.get("exception", {}).get("type") == "ValueError" for o in seen),
              "later_calls": [{"operation": row["operation"], "function": row.get("function"), "seat": row["outcome"]}
                              for row in calls if row not in parser], "stage": translation["stage"], "code": translation["code"],
              "residuals": translation["residuals"], "contract_ready": translation["code"] == "project:ready"}
    if parser and parser[-1]["operation"] in PARSER_CONSTRUCTIONS:
        result["final_construction"] = {"operation": parser[-1]["operation"], **parser_decisions[-1]}
    elif parser and parser[-1]["operation"] == PARSER_SCOPE:
        result["final_scope_decision"] = parser_decisions[-1]
    elif parser and parser[-1]["operation"] == PARSER_SIGNATURE_REPAIR:
        final = parser_decisions[-1]
        construction = final["seat"] == "admitted" and final["selection"]["outcome"] == "express"
        result["final_construction" if construction else "final_scope_decision"] = final
    return result


def _basis():
    return {**campaign.basis("span"), "instrument_sha256": campaign.digest(Path(__file__))}


def _run_arm(out, arm, frozen, request):
    sent = 0

    def send(endpoint, payload, timeout_s, api):
        nonlocal sent
        if sent == 0 and {"endpoint": endpoint, "payload": payload, "timeout_s": timeout_s, "api": api} != request:
            raise ValueError("design_probe:first_wire_changed")
        sent += 1
        return model.chat(endpoint, payload, timeout_s, api)

    with campaign.TOOLS["capture_wire"](out / (arm + "-wire")):
        result = _translate(frozen, out / arm, ARMS[arm], send)
    campaign.save(out / arm / "translation.json", result)
    records = [json.loads(path.read_bytes()) for path in sorted((out / (arm + "-wire")).glob("call_*.json"))]
    if not sent or len(records) != sent or records[0]["request"] != request["payload"]:
        raise ValueError("design_probe:wire_unavailable")
    return {**_measure(result), "wire_calls": len(records), "transport_faults": sum(row["status"] == "fault" for row in records),
            "tokens_by_call": [{key: (row.get("raw_response") or {}).get(key) for key in ("prompt_eval_count", "eval_count")}
                               if isinstance(row.get("raw_response"), dict) else None for row in records]}


def execute(out, expected_head=None, *, with_baseline=False):
    clean = helper._clean() if expected_head is not None else None
    out = out.resolve()
    out.mkdir(parents=True)
    order = list(ARMS) if with_baseline else ["inquiry"]
    result = {"format": "uroboros.parser-design-inquiry/1", "status": "preflight", "order": order, "arms": {},
              "archive_sha256": historical.SEALED, "delivery": "unmeasured", "model_calls": 0,
              "scope": "Two sealed prior designs, then current production translation. Every fresh selection and follow-up is chosen by the local model."}
    campaign.save(out / "probe.json", result)
    try:
        frozen, requests = prepare(out)
        result.update(status="prepared", request_sha256={k: helper._digest(v) for k, v in requests.items()},
                      historical_decision=frozen["historical"]["value"])
        if expected_head is None:
            return result
        before = _basis()
        campaign.save(out / "basis-before.json", before)
        if not clean or before["revision"] != expected_head or before["model"] != frozen["served"] or detective.sandbox_state() != "sandboxed":
            raise ValueError("design_probe:basis_changed")
        for arm in order:
            result.update(status="running", active=arm)
            campaign.save(out / "probe.json", result)
            result["arms"][arm] = _run_arm(out, arm, frozen, requests[arm])
            after = _basis()
            campaign.save(out / (arm + ".basis-after.json"), after)
            if before != after:
                raise ValueError("design_probe:basis_drift")
        result.pop("active")
        result["status"] = "incomplete_transport" if any(row["transport_faults"] for row in result["arms"].values()) else "completed"
    except (OSError, ValueError, TypeError, KeyError) as error:
        result.update(status="instrument_error", error=str(error))
    finally:
        result["model_calls"] = sum(1 for arm in order for _ in (out / (arm + "-wire")).glob("call_*.json"))
        campaign.save(out / "probe.json", result)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--expected-head", help="Use local inference on this clean revision only")
    parser.add_argument("--with-baseline", action="store_true", help="Also run the same translation with the inquiry tool disabled")
    args = parser.parse_args(argv)
    report = execute(args.out, args.expected_head, with_baseline=args.with_baseline)
    print(json.dumps({key: report.get(key) for key in ("status", "model_calls", "error")}))
    return int(report["status"] not in ("prepared", "completed", "incomplete_transport"))


if __name__ == "__main__":
    raise SystemExit(main())
