"""Run the local parser decision after its recorded hard-13 redesign objection.

Replay the one admitted decision at its exact historical wire and call identity.
Enter ordinary project translation with that recorded selection, then send the
first fresh request at the objection. Only the model chooses the ensuing
experiment, its inputs and every later decision. A clean --expected-head enables
inference; the default verifies and saves the full follow-up without inference.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import uuid
from pathlib import Path
from unittest.mock import patch

import probe_design_inquiry as earlier
import probe_helper_handoff as helper
import run_project as campaign

from uroboros.harness import detective, local_calls, model, project_translation

OPERATION = "project_behavior_objection"


def _seeded_translation(frozen, directory, chat):
    directory.mkdir()
    archived = frozen["historical"]
    original = archived["request"]["payload"]
    [record] = archived["records"]["records"]
    real_ask = local_calls.ask
    replayed = False

    def select(key, prompt, form, operation, *, chat=None):
        nonlocal replayed
        if replayed:
            return real_ask(key, prompt, form, operation, chat=chat)
        current, old = json.loads(prompt), earlier._question(original)
        if (operation != archived["operation"] or any(current.get(field) != old[field] for field in earlier.HELD)
                or not local_calls.matches(archived["value"], form) or key != frozen["served"]["profile_key"]):
            raise ValueError("objection_probe:predecessor_unreachable")

        def from_record(endpoint, payload, timeout, api):
            if (payload != original or endpoint != archived["request"]["endpoint"] or api != archived["request"]["api"]
                    or timeout != frozen["served"]["profile"]["timeout_s"]):
                raise ValueError("objection_probe:historical_wire_changed")
            return record["content"], record["telemetry"]

        ident = uuid.UUID(archived["identity"]["call"].split(":")[1])
        with patch.object(local_calls.uuid, "uuid4", return_value=ident):
            response = real_ask(key, original["messages"][0]["content"], original["format"]["properties"]["answer"],
                                operation, chat=from_record)
        if any(response[field] != archived[field] for field in ("outcome", "value", "identity", "records", "request")):
            raise ValueError("objection_probe:historical_replay_changed")
        replayed = True
        response["historical_replay"] = {"archive_sha256": earlier.historical.SEALED, "member": earlier.historical.MEMBER,
                                         "row": 0, "live": False}
        return response

    with model.temperature_policy(0), patch.object(local_calls, "ask", side_effect=select):
        return project_translation.translate(frozen["brief"], directory, frozen["served"]["profile_key"], frozen["previous"],
                                             chat, design_inquiry_budget=1, reconsider_objection=True)


def prepare(out):
    frozen = earlier._archive()
    request = {}

    def freeze(endpoint, payload, timeout_s, api):
        request.update(endpoint=endpoint, api=api, timeout_s=timeout_s, payload=payload)
        raise earlier._RequestCaptured

    try:
        _seeded_translation(frozen, out / "offline-prefix", freeze)
    except earlier._RequestCaptured:
        pass
    else:
        raise ValueError("objection_probe:followup_unreachable")
    row = frozen["historical"]
    held = earlier._question(request["payload"])
    old = earlier._question(row["request"]["payload"])
    reply_sha = hashlib.sha256(row["records"]["records"][0]["content"].encode()).hexdigest()
    if (held.get("original") != old["original"] or held.get("function") != old["function"]
            or held.get("standing") != old["standing"]
            or held.get("objection", {}).get("origin") != row["identity"]
            or held["objection"].get("selection") != row["value"] or held["objection"].get("reply_sha256") != reply_sha
            or held.get("basis") != frozen["previous"][-1]["identity"] or not held.get("roles")
            or held.get("python_experiment", {}).get("header") != "def parse_span(text: str) -> int:"):
        raise ValueError("objection_probe:objection_or_scope_changed")
    options = [branch["properties"]["outcome"]["enum"] for branch in earlier._choices(request["payload"])]
    if sorted(value for branch in options for value in branch) != ["experiment", "reconsider", "uphold"]:
        raise ValueError("objection_probe:choices_changed")
    if (earlier._settings(request["payload"]) != earlier._settings(row["request"]["payload"])
            or request["endpoint"] != row["request"]["endpoint"] or request["api"] != row["request"]["api"]
            or request["timeout_s"] != frozen["served"]["profile"]["timeout_s"]):
        raise ValueError("objection_probe:pinned_settings_changed")
    campaign.save(out / "first-live.request.json", request)
    campaign.save(out / "historical.json", row)
    campaign.save(out / "prefix.json", frozen["previous"])
    return frozen, request


def _withdrawal(fresh, archived):
    """Identify the actually exposed source and final choice on the original objection."""
    first = fresh[0]
    selected = (first.get("value") or {}).get("outcome")
    next_parser = next((row for row in fresh[1:] if row["operation"] == "project_behavior_revision"
                        and row.get("function") == earlier.TARGET), None)
    final = (next_parser.get("value") or {}).get("outcome") if next_parser else None
    progress = "changed_to_replacement" if final in ("replace", "complete_fragment") else final
    info = {"initial": archived["value"]["outcome"], "objection_choice": selected, "evidence_route": "unobserved",
            "final_scoped_choice": final, "disposition": progress or "no_final_selection"}
    if selected == "uphold":
        return {**info, "evidence_route": "upheld_original", "disposition": "upheld_original"}
    if next_parser is None or not next_parser.get("request"):
        return info
    prompt = earlier._question(next_parser["request"]["payload"])
    if (prompt.get("objection", {}).get("origin") != archived["identity"] or prompt["objection"].get("selection") != archived["value"]
            or prompt.get("objection_review") != {"origin": first["identity"], "selection": first["value"]}
            or prompt.get("roles") != earlier._question(first["request"]["payload"])["roles"]):
        raise ValueError("objection_probe:followup_basis_changed")
    if selected == "reconsider":
        if "python_observations" in prompt:
            raise ValueError("objection_probe:roles_followup_changed")
        return {**info, "evidence_route": "role_facts_without_execution"}
    if selected != "experiment":
        return info
    evidence = prompt.get("python_observations", {})
    if (evidence.get("origin") != first["identity"] or evidence.get("definition") != first["value"]["definition"]
            or [r["call"] for r in evidence.get("observations", [])] != first["value"]["calls"]):
        raise ValueError("objection_probe:python_followup_changed")
    facts = [r["observation"] for r in evidence["observations"]]
    has_int = any(f["status"] == "returned" and f.get("value", {}).get("type") == "int" for f in facts)
    has_exception = any(f["status"] == "raised" and f.get("exception", {}).get("type") == "ValueError" for f in facts)
    if has_int and has_exception:
        route = "python_demonstrated_return_and_raise"
    elif any(f["status"] in ("returned", "raised") for f in facts):
        route = "python_observed_other_or_partial_result"
    else:
        route = "python_without_runtime_observation"
    return {**info, "evidence_route": route}


def _measure(translation, frozen):
    first, *fresh = translation["calls"]
    if (first["identity"], first["value"], first["historical_replay"]["live"]) != (
            frozen["historical"]["identity"], frozen["historical"]["value"], False):
        raise ValueError("objection_probe:missing_provenance")
    if not fresh or fresh[0]["operation"] != OPERATION:
        raise ValueError("objection_probe:wrong_first_operation")
    result = earlier._measure({**translation, "calls": fresh})
    first_objection = fresh[0]
    result["objection_decision"] = {"identity": first_objection.get("identity"), "seat": first_objection["outcome"],
                                    "selection": first_objection.get("value")}
    result["withdrawal"] = _withdrawal(fresh, frozen["historical"])
    return result


def execute(out, expected_head=None):
    out = out.resolve()
    clean = helper._clean() if expected_head is not None else None
    out.mkdir(parents=True)
    report = {"format": "uroboros.parser-objection-inquiry/1", "status": "preflight", "model_calls": 0,
              "delivery": "unmeasured", "source": earlier.historical.SEALED,
              "scope": "The recorded redesign conditions this diagnostic. Its tokens are historical. Fresh inference begins at the model's own objection and ends at the terminal translation result."}
    campaign.save(out / "probe.json", report)
    try:
        frozen, request = prepare(out)
        archived = frozen["historical"]
        [original_record] = archived["records"]["records"]
        report.update(status="prepared", historical={"selection": archived["value"], "identity": archived["identity"],
                      "raw_content_sha256": hashlib.sha256(original_record["content"].encode()).hexdigest(),
                      "selection_sha256": helper._digest(archived["value"]), "payload_sha256": helper._digest(archived["request"]["payload"])},
                      frame=earlier._question(request["payload"])["function"], standing=earlier._question(request["payload"])["standing"],
                      request_sha256=helper._digest(request))
        if expected_head is None:
            return report
        before = {**campaign.basis("span"), "instrument_sha256": campaign.digest(Path(__file__))}
        campaign.save(out / "basis-before.json", before)
        if not clean or before["revision"] != expected_head or before["model"] != frozen["served"] or detective.sandbox_state() != "sandboxed":
            raise ValueError("objection_probe:live_basis_changed")
        report["status"] = "running"
        campaign.save(out / "probe.json", report)
        sent = 0

        def live(endpoint, payload, timeout_s, api):
            nonlocal sent
            if not sent and {"endpoint": endpoint, "payload": payload, "timeout_s": timeout_s, "api": api} != request:
                raise ValueError("objection_probe:first_live_wire_changed")
            sent += 1
            return model.chat(endpoint, payload, timeout_s, api)

        with campaign.TOOLS["capture_wire"](out / "wire"):
            translated = _seeded_translation(frozen, out / "translation", live)
        campaign.save(out / "translation" / "report.json", translated)
        wires = [json.loads(p.read_bytes()) for p in sorted((out / "wire").glob("call_*.json"))]
        if not sent or len(wires) != sent or wires[0]["request"] != request["payload"]:
            raise ValueError("objection_probe:wire_unavailable")
        report.update(_measure(translated, frozen))
        report["cost_by_live_call"] = [{k: raw.get(k) for k in ("prompt_eval_count", "eval_count")} if isinstance(raw, dict)
                                       else None for raw in (w.get("raw_response") for w in wires)]
        after = {**campaign.basis("span"), "instrument_sha256": campaign.digest(Path(__file__))}
        campaign.save(out / "basis-after.json", after)
        if after != before:
            raise ValueError("objection_probe:basis_drift")
        report["status"] = "incomplete_transport" if any(w["status"] == "fault" for w in wires) else "completed"
    except (OSError, ValueError, KeyError, TypeError) as error:
        report.update(status="instrument_error", error=str(error))
    finally:
        report["model_calls"] = len(list((out / "wire").glob("call_*.json")))
        campaign.save(out / "probe.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-head", help="Send the objection and its continuation on this exact clean revision")
    args = parser.parse_args(argv)
    report = execute(args.out, args.expected_head)
    print(json.dumps({k: report.get(k) for k in ("status", "model_calls", "error")}))
    return int(report["status"] not in ("prepared", "completed", "incomplete_transport"))


if __name__ == "__main__":
    raise SystemExit(main())
