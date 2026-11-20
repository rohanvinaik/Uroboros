"""Run the local parser decision after its recorded hard-13 redesign objection.

Replay the one admitted decision at its exact historical wire and call identity.
Enter ordinary project translation with that recorded selection, then send the
first fresh request at the objection. Only the model chooses the ensuing
experiment, its inputs and every later decision. A clean --expected-head enables
inference; the default verifies and saves the full follow-up without inference.
--retry-refusal additionally replays the actual local experiment from stage 136
and independently reproduces both tool refusals before the first fresh decision.
--paired-python adds results from independent CPython execution of that exact
archived specimen to the first retry question. It requires --retry-refusal.
--carry-paired-from replays the registered paired retry and exposes its same
two point observations to the ordinary final decision.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess
import sys
import tarfile
import uuid
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import probe_design_inquiry as earlier
import probe_helper_handoff as helper
import run_project as campaign

from uroboros.harness import (
    detective,
    inquiry,
    local_calls,
    model,
    project_behavior_inquiry,
    project_branch_experiment,
    project_translation,
)

OPERATION = "project_behavior_objection"
TRIAL_SHA = "f7cd3e9f8be1af2e43a238fd55b81093b0e012bee74866943f66adb42387e081"
BASE_145 = "97198dc2d58ce5aa21ce0afa4c12599d8f9bfacd055ad7a080dea952ca96135e"
PAIRED_147 = "0b22b2dc5cae69de70e16c18e66126f7e719d3f8da19d4d7ec7c6961333a863c"
PAIRED_FIELD = "paired_cpython_observations"

# This harness observes only the precommitted 136 reply and its two literal
# calls. No command or brief can supply source to this diagnostic.
_PAIRED_WORKER = """
import json, resource, sys
for name, limit in json.loads(sys.argv[1]).items():
    resource.setrlimit(getattr(resource, name), (limit, limit))
code = compile(sys.stdin.read(), "<archived-model-experiment>", "exec")
scope = {}
try:
    exec(code, scope)
except Exception as error:
    fact = {"status": "raised", "exception": {"type": type(error).__name__, "message": str(error)}}
else:
    value = scope["result"]
    fact = {"status": "returned", "value": {"type": type(value).__name__, "value": str(value) if type(value) is int else value}}
print(json.dumps(fact, allow_nan=False))
"""


def _archive_members(folder, digest, *names):
    archive = folder / "evidence.tar.gz"
    manifest = json.loads((folder / "manifest.json").read_bytes())
    if campaign.digest(archive) != digest or manifest["evidence_sha256"] != digest:
        raise ValueError("objection_probe:trial_archive_changed")
    result = []
    with tarfile.open(archive) as t:
        for name in names:
            member = t.extractfile("campaign/" + name)
            if member is None:
                raise ValueError("objection_probe:trial_member_missing")
            raw = member.read()
            if hashlib.sha256(raw).hexdigest() != manifest["files"][name]:
                raise ValueError("objection_probe:trial_member_changed")
            result.append(json.loads(raw))
    return result


def _trial_archive(frozen):
    folder = campaign.HERE / "results/local4b-parser-objection-01"
    calls, [receipt], wire, baseline = _archive_members(folder, TRIAL_SHA, "translation/calls.json", "translation/behavior-inquiries.json",
                                                        "wire/call_0000.json", "probe.json")
    earlier_decision, trial, later, *_ = calls
    choice = trial["value"]
    if (any(earlier_decision[k] != frozen["historical"][k] for k in ("identity", "request", "records", "value", "outcome"))
            or trial["operation"] != OPERATION
            or trial["outcome"] != "admitted" or choice["outcome"] != "experiment" or choice["definition"] != receipt["definition"]
            or receipt["origin"] != trial["identity"] or receipt["function"] != earlier.TARGET
            or wire["request"] != trial["request"]["payload"] or wire["content"] != trial["records"]["records"][0]["content"]
            or [r["call"] for r in receipt["observations"]] != choice["calls"]
            or choice["calls"] != ["parse_span('1:3')", "parse_span('3:1')"]
            or any(r["observation"] != {"status": "refused", "code": "inquiry:syntax_not_allowed:Try"} for r in receipt["observations"])):
        raise ValueError("objection_probe:trial_archive_mismatch")
    if later["operation"] != "project_behavior_revision" or earlier._question(later["request"]["payload"])["python_observations"]["origin"] != trial["identity"]:
        raise ValueError("objection_probe:baseline_followup_changed")
    return {"row": trial, "receipt": receipt, "baseline": {
        "withdrawal": baseline["withdrawal"], "code": baseline["code"], "post_refusal_context": later["request"]["context"],
        "decision_identity": later["identity"], "decision": later["value"],
    }}


def _same_specimen(original, repeated):
    return (repeated["calls"] == original["calls"] and repeated["definition"] == original["definition"] + "\n"
            and ast.dump(ast.parse(repeated["definition"])) == ast.dump(ast.parse(original["definition"])))


def _paired_retry(frozen, digest):
    if digest != PAIRED_147:
        raise ValueError("objection_probe:paired_archive_unregistered")
    folder = campaign.HERE / "results/local4b-parser-paired-python-01"
    calls, receipts, first, final, report = _archive_members(folder, digest, "translation/calls.json", "translation/behavior-inquiries.json",
                                                             "wire/call_0000.json", "wire/call_0001.json", "probe.json")
    _, trial, repeat, decision, *_ = calls
    if (report["format"] != "uroboros.parser-paired-python/1" or report["status"] != "completed"
            or report[PAIRED_FIELD] != frozen[PAIRED_FIELD] or not _same_specimen(trial["value"], repeat["value"])
            or trial["value"] != frozen["refused_trial"]["row"]["value"] or trial["identity"] != frozen["refused_trial"]["row"]["identity"]
            or receipts[1]["origin"] != repeat["identity"] or receipts[1]["revision_of"] != trial["identity"]):
        raise ValueError("objection_probe:paired_archive_mismatch")
    for row, wire in ((repeat, first), (decision, final)):
        [raw] = row["records"]["records"]
        if (row["operation"] != "project_behavior_revision" or row["function"] != earlier.TARGET or row["outcome"] != "admitted"
                or wire["status"] != "returned" or wire["request"] != row["request"]["payload"]
                or wire["content"] != raw["content"] or wire["raw_response"]["message"]["content"] != raw["content"]
                or json.loads(raw["content"]) != {"answer": row["value"]}):
            raise ValueError("objection_probe:paired_wire_mismatch")
    return {"row": repeat, "receipts": receipts, "baseline_choice": decision["value"],
            "comparator": {"endpoint": final["endpoint"], "api": final["api"], "timeout_s": final["timeout_seconds"], "payload": final["request"]}}


def _paired_python(frozen):
    """Run only the two verified sources independently in isolated, bounded CPython."""
    trial = _trial_archive(frozen)
    if trial != frozen["refused_trial"]:
        raise ValueError("objection_probe:paired_specimen_changed")
    row, receipt = trial["row"], trial["receipt"]
    choice = row["value"]
    content = row["records"]["records"][0]["content"]
    sources = [r["source"] for r in receipt["observations"]]
    if (json.loads(content) != {"answer": choice} or
            sources != [choice["definition"] + "\nresult = " + call for call in choice["calls"]]):
        raise ValueError("objection_probe:paired_specimen_changed")
    if sys.implementation.name != "cpython" or detective.sandbox_state() != "sandboxed":
        raise ValueError("objection_probe:paired_sandbox_unavailable")
    limits = {"RLIMIT_CPU": 1, "RLIMIT_STACK": 2 * 1024 * 1024, "RLIMIT_NOFILE": 16, "RLIMIT_FSIZE": 0, "RLIMIT_CORE": 0}
    facts = []
    for call, source in zip(choice["calls"], sources, strict=True):
        with TemporaryDirectory(prefix="paired-parser-observation-") as scratch:
            folder = Path(scratch)
            argv = detective.sandboxed([sys.executable, "-I", "-S", "-B", "-c", _PAIRED_WORKER, json.dumps(limits)], folder)
            if argv[:2] != [detective.SANDBOX_EXEC, "-p"]:
                raise ValueError("objection_probe:paired_sandbox_unavailable")
            try:
                done = subprocess.run(argv, cwd=folder, env={}, input=source, text=True, capture_output=True, timeout=3, check=False)
            except subprocess.TimeoutExpired as error:
                raise ValueError("objection_probe:paired_worker_timeout") from error
        if done.returncode or done.stderr or len(done.stdout.encode()) > 4096:
            raise ValueError("objection_probe:paired_worker_failed")
        fact = json.loads(done.stdout)
        if not inquiry._observed(fact, "execute") or fact["status"] not in {"returned", "raised"}:
            raise ValueError("objection_probe:paired_worker_unobserved")
        facts.append({"call": call, "source_sha256": hashlib.sha256(source.encode()).hexdigest(), "observation": fact})
    exposure = {"observer": "separate OS-sandboxed CPython process per archived call",
                "scope": "Outcomes apply to this definition and these calls.", "origin": row["identity"],
                "observations": [{"call": r["call"], "observation": r["observation"]} for r in facts]}
    return {"exposure": exposure, "archive_sha256": TRIAL_SHA, "reply_sha256": hashlib.sha256(content.encode()).hexdigest(),
            "definition_sha256": hashlib.sha256(choice["definition"].encode()).hexdigest(),
            "sources": [{"call": r["call"], "sha256": r["source_sha256"]} for r in facts],
            "runtime": {"python": sys.version, "executable_sha256": campaign.digest(Path(sys.executable)),
                        "worker_sha256": hashlib.sha256(_PAIRED_WORKER.encode()).hexdigest(),
                        "sandbox": "sandboxed", "wall_seconds_per_call": 3, "resource_limits": limits}}


def _seeded_translation(frozen, directory, chat):
    directory.mkdir()
    real_ask = local_calls.ask
    stages = [(frozen["historical"], earlier.historical.SEALED, earlier.historical.MEMBER, 0)]
    if "refused_trial" in frozen:
        stages.append((frozen["refused_trial"]["row"], TRIAL_SHA, "translation/calls.json", 1))
    if "paired_retry" in frozen:
        stages.append((frozen["paired_retry"]["row"], PAIRED_147, "translation/calls.json", 2))
    replayed = 0
    exposures = 0

    def select(key, prompt, form, operation, *, chat=None):
        nonlocal replayed, exposures
        if PAIRED_FIELD in frozen and replayed >= 2 and exposures < (2 if "paired_retry" in frozen else 1):
            question = json.loads(prompt)
            first = frozen["refused_trial"]["receipt"]
            receipt = first if exposures == 0 else frozen["paired_retry"]["receipts"][1]
            if (operation != "project_behavior_revision" or question.get("experiment_revision", {}).get("origin") != first["origin"]
                    or question.get("python_observations", {}).get("origin") != receipt["origin"]
                    or question["python_observations"]["observations"] != [
                        {"call": r["call"], "observation": r["observation"]} for r in receipt["observations"]]):
                raise ValueError("objection_probe:paired_wrong_seat")
            prompt = json.dumps({**question, PAIRED_FIELD: frozen[PAIRED_FIELD]}, ensure_ascii=False)
            exposures += 1
        if replayed == len(stages):
            return real_ask(key, prompt, form, operation, chat=chat)
        archived, sha, member, index = stages[replayed]
        original = archived["request"]["payload"]
        [record] = archived["records"]["records"]
        current, old = json.loads(prompt), earlier._question(original)
        if (operation != archived["operation"] or any(current.get(field) != old[field] for field in earlier.HELD)
                or not local_calls.matches(archived["value"], form) or key != frozen["served"]["profile_key"]):
            raise ValueError("objection_probe:predecessor_unreachable")
        if replayed and (current != old or form != original["format"]["properties"]["answer"]):
            raise ValueError("objection_probe:original_trial_question_changed")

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
        replayed += 1
        response["historical_replay"] = {"archive_sha256": sha, "member": member, "row": index, "live": False}
        return response

    with model.temperature_policy(0), patch.object(local_calls, "ask", side_effect=select):
        return project_translation.translate(frozen["brief"], directory, frozen["served"]["profile_key"], frozen["previous"],
                                             chat, design_inquiry_budget=min(2, len(stages)), reconsider_objection=True)


def prepare(out, *, retry_refusal=False, paired_python=False, carry_paired_from=None):
    frozen = earlier._archive()
    if paired_python and not retry_refusal:
        raise ValueError("objection_probe:paired_requires_retry")
    if carry_paired_from is not None and (not paired_python or carry_paired_from != PAIRED_147):
        raise ValueError("objection_probe:paired_archive_unregistered")
    if retry_refusal:
        frozen["refused_trial"] = _trial_archive(frozen)
    if paired_python:
        receipt = _paired_python(frozen)
        campaign.save(out / "paired-cpython-receipt.json", receipt)
        frozen[PAIRED_FIELD] = receipt["exposure"]
        if carry_paired_from:
            frozen["paired_retry"] = _paired_retry(frozen, carry_paired_from)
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
            or not held.get("roles")):
        raise ValueError("objection_probe:objection_or_scope_changed")
    options = [branch["properties"]["outcome"]["enum"] for branch in earlier._choices(request["payload"])]
    if retry_refusal:
        prior = frozen["refused_trial"]["receipt"]
        observations = json.loads((out / "offline-prefix" / "behavior-inquiries.json").read_bytes())
        observed, *later = observations
        for key in ("basis", "function", "origin", "definition"):
            if prior[key] != observed[key]:
                raise ValueError("objection_probe:replayed_trial_changed")
        if [{k: r.get(k) for k in ("call", "source", "observation")} for r in observed["observations"]] != prior["observations"]:
            raise ValueError("objection_probe:refusal_not_reproduced")
        revision = held.get("experiment_revision", {})
        if carry_paired_from:
            [actual] = later
            last = frozen["paired_retry"]["receipts"][1]
            if (any(actual[k] != last[k] for k in ("basis", "origin", "revision_of", "definition", "observations"))
                    or ["experiment"] in options):
                raise ValueError("objection_probe:paired_final_refusal_changed")
        elif (later or revision.get("origin") != prior["origin"] or revision.get("definition_sha256") != hashlib.sha256(prior["definition"].encode()).hexdigest()
                or held.get("python_observations", {}).get("origin") != prior["origin"] or not revision.get("diagnostics")
                or ["experiment"] not in options or local_calls.matches(frozen["refused_trial"]["row"]["value"], request["payload"]["format"]["properties"]["answer"])):
            raise ValueError("objection_probe:refusal_not_actionable")
        campaign.save(out / "historical-trial.json", frozen["refused_trial"])
    elif (sorted(value for branch in options for value in branch) != ["experiment", "reconsider", "uphold"]
          or held.get("basis") != frozen["previous"][-1]["identity"]
          or held.get("python_experiment", {}).get("header") != "def parse_span(text: str) -> int:"):
        raise ValueError("objection_probe:choices_changed")
    settings = earlier._settings(row["request"]["payload"])
    if retry_refusal:
        context = row["request"]["context"]
        settings["options"], sizing = model.context_budget(request["api"], request["payload"]["messages"],
                                                           {**settings["options"], "num_ctx": context["minimum"]}, context["maximum"])
        frozen["refused_trial"]["retry_context"] = sizing
    if (earlier._settings(request["payload"]) != settings
            or request["endpoint"] != row["request"]["endpoint"] or request["api"] != row["request"]["api"]
            or request["timeout_s"] != frozen["served"]["profile"]["timeout_s"]):
        raise ValueError("objection_probe:pinned_settings_changed")
    if paired_python:
        payload = request["payload"]
        question = earlier._question(payload)
        if question.pop(PAIRED_FIELD) != frozen[PAIRED_FIELD]:
            raise ValueError("objection_probe:paired_observations_changed")
        message = {**payload["messages"][0], "content": json.dumps(question, ensure_ascii=False)}
        base = {**request, "payload": {**payload, "messages": [message]}}
        expected = helper._digest(frozen["paired_retry"]["comparator"]) if carry_paired_from else BASE_145
        if helper._digest(base) != expected:
            raise ValueError("objection_probe:paired_comparator_changed")
    campaign.save(out / "first-live.request.json", request)
    campaign.save(out / "historical.json", row)
    campaign.save(out / "prefix.json", frozen["previous"])
    return frozen, request


def _experiment_value(trial):
    choice = trial["value"]
    if choice["outcome"] != "branch_experiment":
        return choice
    current = earlier._question(trial["request"]["payload"])["function"]
    frame = project_behavior_inquiry.offer(current)["frame"]
    return project_branch_experiment.materialize(project_branch_experiment.offer(current, frame), choice)


def _python_route(evidence, trial):
    specimen = _experiment_value(trial)
    if (evidence.get("origin") != trial["identity"] or evidence.get("definition") != specimen["definition"]
            or [r["call"] for r in evidence.get("observations", [])] != specimen["calls"]):
        raise ValueError("objection_probe:python_followup_changed")
    facts = [r["observation"] for r in evidence["observations"]]
    has_int = any(f["status"] == "returned" and f.get("value", {}).get("type") == "int" for f in facts)
    has_exception = any(f["status"] == "raised" and f.get("exception", {}).get("type") == "ValueError" for f in facts)
    if has_int and has_exception:
        return "python_demonstrated_return_and_raise"
    if any(f["status"] in ("returned", "raised") for f in facts):
        return "python_observed_other_or_partial_result"
    return "python_without_runtime_observation"


def _scoped_outcome(revision, construction):
    if construction is not None and construction["seat"] != "admitted":
        return None
    selection = construction["selection"] if construction is not None else (revision or {}).get("value")
    return (selection or {}).get("outcome")


def _withdrawal(fresh, archived, construction):
    """Identify the actually exposed source and final choice on the original objection."""
    first = fresh[0]
    selected = (first.get("value") or {}).get("outcome")
    next_parser = next((row for row in fresh[1:] if row["operation"] == "project_behavior_revision"
                        and row.get("function") == earlier.TARGET), None)
    final = _scoped_outcome(next_parser, construction)
    progress = "changed_to_replacement" if final in ("replace", "complete_fragment", "express", "construct") else final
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
    return {**info, "evidence_route": _python_route(prompt.get("python_observations", {}), first)}


def _measure_retry(translation, replayed, fresh, trial):
    if replayed["identity"] != trial["row"]["identity"] or replayed.get("historical_replay", {}).get("archive_sha256") != TRIAL_SHA:
        raise ValueError("objection_probe:retry_provenance_missing")
    first = fresh[0]
    if first["operation"] != "project_behavior_revision" or first.get("function") != earlier.TARGET:
        raise ValueError("objection_probe:retry_scope_changed")
    result = earlier._measure({**translation, "calls": fresh})
    choice = first.get("value") or {}
    decision = first
    route = "no_new_runtime_observation"
    details = {"selection": choice, "identity": first.get("identity"), "seat": first["outcome"]}
    if choice.get("outcome") in ("experiment", "branch_experiment"):
        prior = trial["receipt"]
        specimen = _experiment_value(first)
        details.update(prior_source_bytes=len(prior["definition"].encode()), new_source_bytes=len(specimen["definition"].encode()),
                       same_definition=prior["definition"] == specimen["definition"], prior_calls=trial["row"]["value"]["calls"],
                       revised_calls=specimen["calls"])
        decision = next((r for r in fresh[1:] if r["operation"] == "project_behavior_revision" and r.get("function") == earlier.TARGET), {})
        if decision.get("request"):
            prompt = earlier._question(decision["request"]["payload"])
            if prompt.get("prior_python_observations", {}).get("origin") != prior["origin"]:
                raise ValueError("objection_probe:prior_refusal_lost")
            route = _python_route(prompt.get("python_observations", {}), first)
    final = _scoped_outcome(decision, result.get("final_scope_decision") or result.get("final_construction"))
    return {**result, "retry": details, "baseline": trial["baseline"], "withdrawal": {
        "initial": "redesign", "evidence_route": route, "final_scoped_choice": final,
        "disposition": "changed_to_replacement" if final in ("replace", "complete_fragment", "express") else final or "no_final_selection",
    }}


def _measure(translation, frozen):
    first, *fresh = translation["calls"]
    if (first["identity"], first["value"], first["historical_replay"]["live"]) != (
            frozen["historical"]["identity"], frozen["historical"]["value"], False):
        raise ValueError("objection_probe:missing_provenance")
    if not fresh or fresh[0]["operation"] != OPERATION:
        raise ValueError("objection_probe:wrong_first_operation")
    if "paired_retry" in frozen:
        trial, repeat, final, *later = fresh
        if (trial.get("historical_replay", {}).get("archive_sha256") != TRIAL_SHA
                or repeat.get("historical_replay", {}).get("archive_sha256") != PAIRED_147
                or repeat["identity"] != frozen["paired_retry"]["row"]["identity"]):
            raise ValueError("objection_probe:missing_provenance")
        return earlier._measure({**translation, "calls": [final, *later]})
    if "refused_trial" in frozen:
        return _measure_retry(translation, fresh[0], fresh[1:], frozen["refused_trial"])
    result = earlier._measure({**translation, "calls": fresh})
    first_objection = fresh[0]
    result["objection_decision"] = {"identity": first_objection.get("identity"), "seat": first_objection["outcome"],
                                    "selection": first_objection.get("value")}
    result["withdrawal"] = _withdrawal(fresh, frozen["historical"], result.get("final_scope_decision") or result.get("final_construction"))
    return result


def execute(out, expected_head=None, *, retry_refusal=False, paired_python=False, carry_paired_from=None):
    out = out.resolve()
    clean = helper._clean() if expected_head is not None else None
    out.mkdir(parents=True)
    report = {"format": "uroboros.parser-objection-inquiry/1", "status": "preflight", "model_calls": 0,
              "delivery": "unmeasured", "source": earlier.historical.SEALED,
              "scope": "The recorded redesign conditions this diagnostic. Its tokens are historical. Fresh inference begins at the model's own objection and ends at the terminal translation result."}
    if retry_refusal:
        report.update(format="uroboros.parser-refusal-retry/1", trial_archive_sha256=TRIAL_SHA,
                      scope="The historical redesign and the 4B's first experiment are replayed. Fresh inference starts only after the observer reproduces both exact refusals. A decision may use ordinary design options or attempt one new experiment.")
    if paired_python:
        report.update(format="uroboros.parser-paired-python/1", baseline_first_request_sha256=BASE_145,
                      scope="The first fresh decision sees the original static refusals and separate CPython observations of the two archived model-selected calls.")
    if carry_paired_from is not None:
        report.update(format="uroboros.parser-final-paired-python/1", paired_archive_sha256=carry_paired_from,
                      scope="Three historical choices are replayed. The final scoped decision sees both refusal receipts and the same two independent CPython observations.")
    campaign.save(out / "probe.json", report)
    try:
        frozen, request = prepare(out, retry_refusal=retry_refusal, paired_python=paired_python, carry_paired_from=carry_paired_from)
        if paired_python:
            report[PAIRED_FIELD] = frozen[PAIRED_FIELD]
            report["paired_receipt_sha256"] = campaign.digest(out / "paired-cpython-receipt.json")
        if carry_paired_from:
            held = frozen["paired_retry"]
            replay = held["row"]
            report.update(baseline_first_request_sha256=helper._digest(held["comparator"]),
                          baseline_final_choice=held["baseline_choice"], replayed_retry={
                              "origin": replay["identity"], "selection_sha256": helper._digest(replay["value"]),
                              "reply_sha256": hashlib.sha256(replay["records"]["records"][0]["content"].encode()).hexdigest(),
                              "payload_sha256": helper._digest(replay["request"]["payload"]),
                          })
        archived = frozen["historical"]
        [original_record] = archived["records"]["records"]
        report.update(status="prepared", historical={"selection": archived["value"], "identity": archived["identity"],
                      "raw_content_sha256": hashlib.sha256(original_record["content"].encode()).hexdigest(),
                      "selection_sha256": helper._digest(archived["value"]), "payload_sha256": helper._digest(archived["request"]["payload"])},
                      frame=earlier._question(request["payload"])["function"], standing=earlier._question(request["payload"])["standing"],
                      request_sha256=helper._digest(request))
        if retry_refusal:
            prior = frozen["refused_trial"]
            report.update(baseline=prior["baseline"], original_calls=prior["row"]["value"]["calls"],
                          refused_definition_sha256=hashlib.sha256(prior["receipt"]["definition"].encode()).hexdigest(),
                          historical_context=prior["baseline"]["post_refusal_context"], retry_context=prior["retry_context"])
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
        if paired_python:
            first = translated["calls"][3 if carry_paired_from else 2]
            if (not first.get("request") or earlier._question(first["request"]["payload"]).get(PAIRED_FIELD) != frozen[PAIRED_FIELD]):
                raise ValueError("objection_probe:paired_observations_changed")
            report["decision_after_paired_observations"] = {
                "seat": first["outcome"], "origin": first.get("identity"), "selection": first.get("value"),
                "request_sha256": helper._digest(first["request"]["payload"]),
            }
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
    parser.add_argument("--retry-refusal", action="store_true", help="Begin fresh inference after reproducing the 4B's two recorded tool refusals")
    parser.add_argument("--paired-python", action="store_true", help="With --retry-refusal, expose independent CPython results for the same two archived calls")
    parser.add_argument("--carry-paired-from", metavar="ARCHIVE_SHA256", help="With --paired-python, replay the registered paired retry before the final decision")
    args = parser.parse_args(argv)
    report = execute(args.out, args.expected_head, retry_refusal=args.retry_refusal, paired_python=args.paired_python,
                     carry_paired_from=args.carry_paired_from)
    print(json.dumps({k: report.get(k) for k in ("status", "model_calls", "error")}))
    return int(report["status"] not in ("prepared", "completed", "incomplete_transport"))


if __name__ == "__main__":
    raise SystemExit(main())
