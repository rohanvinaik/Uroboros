"""Ask for one construction after the 4B's recorded parser conclusion.

The sole specimen is 149's final scoped decision, including the two separately
observed CPython outcomes it saw. The only fresh generation receives the current
production construction question on the original form and inference settings.
No earlier call is sent. Independent cases enter only the post-selection scorer.
Readability, standalone premise execution, project admission and delivery have
distinct standing. --resume finishes scoring saved native evidence without
inference. An interrupted call without a recoverable identity stays incomplete.

--revise-prose starts from the following 154 construction reply and its three
GSE refusals. Its fresh seat receives a corrective question and a different
native reply form. The same declaration, local model, inference budget and
independent cases are held. An express selection is lowered by production
before the usual compiler, reader and unary case scoring.

--revise-operands begins with the native 157 formula and its checked operand
errors. It sends the production type-constrained revision at the same local
settings and scores the resulting selection with the same independent cases.

--retain-signature begins at the archived operand author's redesign. It opens
one scoped decision and, only if the author keeps the declaration, one typed
construction. Raw requests, replies, origins and costs are recorded for each
call. Resume can score captured calls but never generates a missing answer.

--repair-unchanged-signature begins where the 165 scope decision requested
an interface change and submitted the same signature. After reproducing that
discrepancy, it measures a single fresh construction, interface edit, or
abstention. Only an express selection can reach executable case scoring.

--repair-guard-warrants reproduces both semantic warrant findings on the
168 expression. It preserves the selected result and opens only the ordered
refusal guards. A single fresh reply can construct or abstain.

--construct-guard-warrants verifies that the distinct 168 and 171 replies
selected the same formula and received the same two warrant findings.
The learner chooses the field count and comparisons in a construction over
its own terms. The ordinary scorer checks the lowered answer on the unary cases.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import uuid
from pathlib import Path

import accept_span
import probe_objection_inquiry as historical
import probe_scoped_return as scoped
import run_project as campaign

from uroboros.harness import (
    authoring,
    detective,
    local_calls,
    model,
    premises,
    project_behavior_inquiry,
)
from uroboros.harness import project_behavior_repair as repair
from uroboros.harness.repair import candidate_key
from uroboros.semantics.read import trace_hash

ARCHIVE = "a199a8cdd7e78ec021e89dd468897135968c42a4aa6533e0283c0523504b4197"
RAW_SHA = "65b49f27e6d43ccf72f16ee7af8d78bd9da97614067b5623e80afc3df9e6fee3"
CALL = "project_behavior_revision:5f22d230a65042d5a5c11b21893fd8fd"
OPERATION = "project_behavior_construction"
FORMAT = "uroboros.parser-scoped-construction/1"
CONSTRUCTION_ARCHIVE = "23d2b1aac1749ae28ad7655303bca3b8731976cccacb1d51f2cda154de7d3d34"
CONSTRUCTION_CALL = "project_behavior_construction:f613b04541ff4a8a9d1902a5f6099a4d"
CONSTRUCTION_RAW_SHA = "1be89733c2d7c8c462c596f3d6ff64bc653c73f9b5351f089ffe0dce475244f8"
FORMULA_OPERATION = "project_behavior_formula"
FORMULA_FORMAT = "uroboros.parser-formula-revision/1"
FORMULA_ARCHIVE = "de845d8428fcadbb2476cf80e0aca6b8830140bb3e2a67530d14f49213ebab48"
FORMULA_CALL = "project_behavior_formula:1ea6aa464fdd43868c27bebf123e2ba1"
FORMULA_RAW_SHA = "372441dff46f64eb698a3ff5ae251751b18201784472da1b0d30d9269ab4481b"
OPERAND_OPERATION = "project_behavior_operands"
OPERAND_FORMAT = "uroboros.parser-operand-revision/1"
OPERAND_ARCHIVE = "24a9abd259225856c1f7b748bb54a7e8b7c1a04c55997cd95544251f02b53129"
OPERAND_CALL = "project_behavior_operands:9cdc650bdf3a43d89147360dde8a712d"
OPERAND_RAW_SHA = "e2e002ab08124a7b98b4850686207d0c93e50a337d74e7317f9687e76b06a5aa"
SCOPE_FORMAT = "uroboros.parser-signature-decision/1"
SCOPE_OPERATION = "project_behavior_scope"
RETAINED_OPERATION = "project_behavior_retained"
SCOPE_ARCHIVE = "d2c04e703e11d8841ce5eb8d1aa057b8e16cbac3c00a1051a57267f57bea6445"
SCOPE_REVISION = "212ed3ea3dc8d306d658f4ff6c6b88c69221d438"
SCOPE_CALL = "project_behavior_scope:f7a8ee1d9040429d97206a9cf9035e9c"
SCOPE_RAW_SHA = "d39439b938c7d77b0e12fcc24ab2236d75e59e691cf1832b02e05ce36ec2a468"
DISCREPANCY_FORMAT = "uroboros.parser-signature-discrepancy/1"
DISCREPANCY_OPERATION = "project_behavior_signature_repair"
DISCREPANCY_ARCHIVE = "0b74ce904bbc5ea08775c59062c3aa26ebdd6f8c5f1b9dbe3a853a264a142900"
DISCREPANCY_REVISION = "e63953765bdaeffadddb90eab9431c48e54d228a"
DISCREPANCY_CALL = "project_behavior_signature_repair:b6380e3c53a840b9abd98be5a90ee751"
DISCREPANCY_RAW_SHA = "6134f3d3661a0950998cf512bb3cc58208f4348d1474b257094459a787fa5985"
GUARD_FORMAT = "uroboros.parser-guard-warrants/1"
GUARD_OPERATION = "project_behavior_guards"
GUARD_ARCHIVE = "3e54fc2c451735f99b42d006e73bdb72b27158482cf451a2ce377653f4ae0a6f"
GUARD_REVISION = "66114e1fb971ec425a8a6fa4f80d565231844d9c"
GUARD_CALL = "project_behavior_guards:a337241ff0b142a0b87fecd7eec5a69a"
GUARD_RAW_SHA = "a06ee83a260834d561109938d6fa136ba23b1ada78b46f855e9122c77a4e437d"
WARRANT_FORMAT = "uroboros.parser-warrant-construction/1"
WARRANT_OPERATION = "project_behavior_guard_construction"
FORMULA_OPERATIONS = (FORMULA_OPERATION, OPERAND_OPERATION, RETAINED_OPERATION, DISCREPANCY_OPERATION, GUARD_OPERATION, WARRANT_OPERATION)


def prepare(*, revise_prose=False, revise_operands=False, retain_signature=False, repair_unchanged_signature=False, repair_guard_warrants=False,
            construct_guard_warrants=False):
    """Reconstruct the request from attested source, without running a model."""
    folder = campaign.HERE / "results/local4b-parser-final-decision-01"
    rows, wire, basis, after, original, previous, paired, inquiries = historical._archive_members(
        folder, ARCHIVE, "translation/calls.json", "wire/call_0000.json", "basis-before.json", "basis-after.json",
        "first-live.request.json", "probe.json", "paired-cpython-receipt.json", "translation/behavior-inquiries.json",
    )
    row = rows[3]
    record, = row["records"]["records"]
    content = record["content"]
    if (basis != after or previous["status"] != "completed" or row["identity"]["call"] != CALL
            or row["identity"]["model"] != basis["model"]["profile"]["name"] or row["function"] != "parse_span"
            or row["outcome"] != "admitted" or row["value"]["outcome"] != "redesign" or "historical_replay" in row
            or wire["status"] != "returned" or wire["raw_response"]["message"]["content"] != content
            or wire["content"] != content or hashlib.sha256(content.encode()).hexdigest() != RAW_SHA
            or candidate_key(json.loads(content)) != candidate_key({"answer": row["value"]})
            or previous["decision_after_paired_observations"]["origin"] != row["identity"]):
        raise ValueError("construction_probe:historical_selection_changed")
    expected = {"endpoint": wire["endpoint"], "api": wire["api"], "timeout_s": wire["timeout_seconds"], "payload": wire["request"]}
    if (expected != original or original["payload"] != row["request"]["payload"]
            or original["endpoint"] != row["request"]["endpoint"] or original["api"] != row["request"]["api"]
            or historical.helper._digest(original) != previous["request_sha256"]):
        raise ValueError("construction_probe:historical_wire_changed")
    question = historical.earlier._question(wire["request"])
    if question[historical.PAIRED_FIELD] != paired["exposure"] or question["function"] != previous["frame"]:
        raise ValueError("construction_probe:historical_frame_changed")
    first = rows[0]
    objection = {"origin": first["identity"], "selection": first["value"],
                 "reply_sha256": hashlib.sha256(first["records"]["records"][0]["content"].encode()).hexdigest()}
    if question["objection"] != objection:
        raise ValueError("construction_probe:historical_objection_changed")
    for trial, field in zip(inquiries, ("prior_python_observations", "python_observations"), strict=True):
        exposed = question[field]
        observed = [{"call": r["call"], "observation": r["observation"]} for r in trial["observations"]]
        if (exposed["origin"] != trial["origin"] or exposed["observations"] != observed or
                any(r["observation"] != {"status": "refused", "code": "inquiry:syntax_not_allowed:Try"} for r in observed)):
            raise ValueError("construction_probe:historical_observations_changed")
    replacement = project_behavior_inquiry.construction_question(copy.deepcopy(question), row)
    prior = {"origin": row["identity"], "selection": row["value"], "reply_sha256": RAW_SHA}
    if ("experiment_revision" not in question or set(replacement) != (set(question) - {"experiment_revision"}) | {"prior_design_decision", "typed_behavior"}
            or any(replacement[k] != v for k, v in question.items() if k not in {"task", "experiment_revision"})
            or replacement["task"] == question["task"] or replacement["prior_design_decision"] != prior):
        raise ValueError("construction_probe:unmatched_question")
    request = copy.deepcopy(original)
    request["payload"]["messages"][0]["content"] = json.dumps(replacement, ensure_ascii=False)
    options, _ = model.context_budget(request["api"], request["payload"]["messages"], original["payload"]["options"],
                                      basis["model"]["profile"]["context_limit"])
    if options != original["payload"]["options"]:
        raise ValueError("construction_probe:context_tier_changed")
    functions = {d["name"]: {"name": d["name"], "inputs": d["inputs"], "returns": d["return_type"]} for d in question["declarations"]}
    frame = {"function": row["function"], "functions": functions, "model": basis["model"], "endpoint": request["endpoint"],
             "api": request["api"], "operation": OPERATION, "original": question["original"],
             "prior_identities": [r["identity"] for r in rows if r.get("identity")]}
    form = original["payload"]["format"]["properties"]["answer"]
    if (repair._form(question["function"], functions, unconfirmed=True) != form
            or not local_calls.matches(row["value"], form)
            or basis["model"]["profile"]["timeout_s"] != original["timeout_s"]):
        raise ValueError("construction_probe:declaration_or_options_changed")
    stages = [(_after_refusal, revise_prose), (_after_formula, revise_operands), (_after_operand, retain_signature),
              (_after_scope, repair_unchanged_signature), (_after_discrepancy, repair_guard_warrants), (_after_guards, construct_guard_warrants)]
    active = max((i for i, (_, requested) in enumerate(stages, 1) if requested), default=0)
    decision = frame, row, original, request
    for reconstruct, _ in stages[:active]:
        decision = reconstruct(*decision)
    return decision


def _archived_reply(frame, prior_row, prior_wire, expected_wire, *, folder, archive, request_file,
                    report_format, prior_archive, operation, call_id, raw_sha, revision=None):
    selected, wire, before, after, prior, prior_request, original, report = historical._archive_members(
        campaign.HERE / "results" / folder, archive, "selection.json", "wire/call_0000.json", "basis-before.json",
        "basis-after.json", "historical-selection.json", "historical.request.json", request_file, "probe.json",
    )
    if (report["format"] != report_format or report["status"] != "completed" or report["model_calls"] != 1
            or report["archive_sha256"] != prior_archive or before != after or before["model"] != frame["model"]
            or (revision is not None and before["revision"] != revision)
            or candidate_key(prior) != candidate_key(prior_row) or prior_request != prior_wire or original != expected_wire):
        raise ValueError("construction_probe:prior_run_changed")
    content = wire["content"]
    record, = selected["records"]["records"]
    if (selected["outcome"] != "admitted" or selected["identity"] != report["identity"]
            or selected["identity"]["call"] != call_id or selected["identity"] in frame["prior_identities"]
            or selected["identity"]["model"] != frame["model"]["profile"]["name"]
            or selected["request"]["cassette"] != operation or wire["status"] != "returned"
            or record["content"] != content or wire["raw_response"]["message"]["content"] != content
            or hashlib.sha256(content.encode()).hexdigest() != raw_sha
            or candidate_key(json.loads(content)) != candidate_key({"answer": selected["value"]})
            or not local_calls.matches(selected["value"], original["payload"]["format"]["properties"]["answer"])
            or selected["request"]["payload"] != original["payload"] or wire["request"] != original["payload"]
            or (wire["endpoint"], wire["api"], wire["timeout_seconds"]) !=
               (original["endpoint"], original["api"], original["timeout_s"])):
        raise ValueError("construction_probe:construction_selection_changed")
    return selected, original, report


def _after_refusal(frame, conclusion, conclusion_request, construction_request):
    selected, original, report = _archived_reply(
        frame, conclusion, conclusion_request, construction_request, folder="local4b-parser-construction-01",
        archive=CONSTRUCTION_ARCHIVE, request_file="construction.request.json", report_format=FORMAT,
        prior_archive=ARCHIVE, operation=OPERATION, call_id=CONSTRUCTION_CALL, raw_sha=CONSTRUCTION_RAW_SHA,
    )
    baseline = report["assessment"]
    _, _, reading, findings = repair._render_replacement(frame["function"], selected["value"], frame["functions"])
    if (reading is None or reading.premises is not None or baseline["readability"] != "reader_refused"
            or trace_hash(reading) != baseline["reading"] or list(reading.refused) != baseline["refused"]
            or candidate_key(findings) != candidate_key(baseline["residuals"])
            or [r["why"] for r in reading.refused] != ["modal", "no_outcome", "reference_unresolved"]):
        raise ValueError("construction_probe:reader_refusal_changed")
    question = historical.earlier._question(original["payload"])
    revision = repair.formula_revision(copy.deepcopy(question), selected, frame["functions"])
    if revision is None:
        raise ValueError("construction_probe:formula_revision_unavailable")
    prompt, form = revision
    retained = set(question) - {"task", "grammar", "typed_behavior"}
    evidence = {"origin": selected["identity"], "selection": selected["value"],
                "reply_sha256": CONSTRUCTION_RAW_SHA, "findings": baseline["residuals"]}
    if (set(prompt) != retained | {"task", "prose_refusal", "formula"} or prompt["task"] == question["task"]
            or candidate_key(prompt["prose_refusal"]) != candidate_key(evidence)
            or any(candidate_key(prompt[key]) != candidate_key(question[key]) for key in retained)):
        raise ValueError("construction_probe:formula_question_changed")
    request = _revision_request(original, frame, prompt, form)
    revised = {**frame, "operation": FORMULA_OPERATION, "prior_identities": [*frame["prior_identities"], selected["identity"]],
               "previous_reading": baseline["reading"], "previous_refusals": baseline["refused"]}
    return revised, selected, original, request


def _after_formula(frame, construction, construction_request, formula_request):
    selected, original, report = _archived_reply(
        frame, construction, construction_request, formula_request, folder="local4b-parser-formula-01",
        archive=FORMULA_ARCHIVE, request_file="formula.request.json", report_format=FORMULA_FORMAT,
        prior_archive=CONSTRUCTION_ARCHIVE, operation=FORMULA_OPERATION, call_id=FORMULA_CALL, raw_sha=FORMULA_RAW_SHA,
    )
    baseline = report["assessment"]
    findings = baseline["residuals"]
    construction_record = {"selection": construction["value"]}
    executable, check = repair._check_formula(frame["function"], selected["value"], construction_record, frame["functions"])
    if (selected["value"]["outcome"] != "express" or report["native_reply_sha256"] != FORMULA_RAW_SHA
            or executable is not None or check["outcome"] != "refused" or baseline["readability"] != "reader_refused"
            or check.get("reading") != baseline["reading"] or check.get("prose") != baseline["prose"]
            or candidate_key(check["residuals"]) != candidate_key(findings)
            or [r["code"] for r in findings] != ["semantics:typed_literal", "semantics:typed_operand"]):
        raise ValueError("construction_probe:operand_refusal_changed")
    question = historical.earlier._question(original["payload"])
    revision = repair.operand_revision(copy.deepcopy(question), selected, construction_record, frame["functions"])
    if revision is None:
        raise ValueError("construction_probe:operand_revision_unavailable")
    prompt, form = revision
    retained = set(question) - {"task", "formula"}
    evidence = {"origin": selected["identity"], "selection": selected["value"], "reply_sha256": FORMULA_RAW_SHA, "findings": findings}
    if (set(prompt) != retained | {"task", "formula_refusal", "typed_operands"} or prompt["task"] == question["task"]
            or candidate_key(prompt["formula_refusal"]) != candidate_key(evidence)
            or any(candidate_key(prompt[key]) != candidate_key(question[key]) for key in retained)):
        raise ValueError("construction_probe:operand_question_changed")
    request = _revision_request(original, frame, prompt, form)
    revised = {**frame, "operation": OPERAND_OPERATION, "prior_identities": [*frame["prior_identities"], selected["identity"]],
               "previous_reading": baseline["reading"], "previous_refusals": baseline["refused"]}
    return revised, selected, original, request


def _revision_request(original, frame, prompt, form, *, adaptive_context=False):
    request = copy.deepcopy(original)
    request["payload"]["messages"][0]["content"] = json.dumps(prompt, ensure_ascii=False)
    request["payload"]["format"]["properties"]["answer"] = form
    options, _ = model.context_budget(request["api"], request["payload"]["messages"], original["payload"]["options"],
                                      frame["model"]["profile"]["context_limit"])
    if (not adaptive_context and options != original["payload"]["options"]) or form == original["payload"]["format"]["properties"]["answer"]:
        raise ValueError("construction_probe:formula_comparator_changed")
    request["payload"]["options"] = options
    return request


def _after_operand(frame, formula, formula_request, operand_request):
    from uroboros.harness import project_signature_repair

    selected, original, report = _archived_reply(
        frame, formula, formula_request, operand_request, folder="local4b-parser-operands-guidance-01",
        archive=OPERAND_ARCHIVE, request_file="operands.request.json", report_format=OPERAND_FORMAT,
        prior_archive=FORMULA_ARCHIVE, operation=OPERAND_OPERATION, call_id=OPERAND_CALL, raw_sha=OPERAND_RAW_SHA,
    )
    assessment = assess(frame, selected)
    if (selected["value"]["outcome"] != "redesign" or report["assessment"] != assessment
            or report["native_disposition"] != "redesign" or report["native_reply_sha256"] != OPERAND_RAW_SHA
            or report["formula_selection"] != selected["value"] or report["request_sha256"] != historical.helper._digest(original)):
        raise ValueError("construction_probe:operand_redesign_changed")
    question = historical.earlier._question(original["payload"])
    declaration = question["function"]
    result_type = declaration.get("returns") or question["prose_refusal"]["selection"].get("return_type")
    prompt, form = project_signature_repair.scope_question(copy.deepcopy(question), selected, result_type)
    signature = {"name": declaration["name"], "parameters": [{"name": k, "type": v} for k, v in declaration["inputs"].items()],
                 "return_type": result_type}
    evidence = {"origin": selected["identity"], "selection": selected["value"], "reply_sha256": OPERAND_RAW_SHA}
    _check_scoped_prompt(question, prompt, {"current_signature": signature, "operand_redesign": evidence})
    request = _revision_request(original, frame, prompt, form)
    return {**frame, "operation": SCOPE_OPERATION, "prior_identities": [*frame["prior_identities"], selected["identity"]]}, selected, original, request


def _check_scoped_prompt(prior, prompt, added):
    """Verify that the measured question preserves the prior evidence and adds only the declared fields."""
    expected = {**prior, **added, "task": prompt["task"]}
    if prompt["task"] == prior["task"] or candidate_key(prompt) != candidate_key(expected):
        raise ValueError("construction_probe:signature_question_changed")


def _after_scope(frame, redesign, operand_request, scope_request):
    from uroboros.harness import project_signature_repair

    selected, original, report = _archived_reply(
        frame, redesign, operand_request, scope_request, folder="local4b-parser-retain-signature-01",
        archive=SCOPE_ARCHIVE, request_file="scope.request.json", report_format=SCOPE_FORMAT,
        prior_archive=OPERAND_ARCHIVE, operation=SCOPE_OPERATION, call_id=SCOPE_CALL, raw_sha=SCOPE_RAW_SHA, revision=SCOPE_REVISION,
    )
    question = historical.earlier._question(original["payload"])
    current = question["current_signature"]
    changed, residual = project_signature_repair.changed_signature(current, selected["value"])
    first = report["scope_decision"]
    if (selected["value"]["outcome"] != "change_interface" or changed is not None or residual != "project:unchanged_signature"
            or selected["value"]["signature"] != current or report["assessment"] != assess(frame, selected)
            or first["assessment"] != report["assessment"] or first["interface_change"] != {"signature": changed, "residual": residual}
            or first["identity"] != selected["identity"] or first["native_reply_sha256"] != SCOPE_RAW_SHA
            or "retained_construction" in report or any(first[k] != v for k, v in _request_exposure(original).items())):
        raise ValueError("construction_probe:signature_discrepancy_changed")
    operand_form = operand_request["payload"]["format"]["properties"]["answer"]
    prompt, form = project_signature_repair.discrepancy_question(copy.deepcopy(question), selected, operand_form)
    evidence = {"origin": selected["identity"], "selection": selected["value"], "reply_sha256": SCOPE_RAW_SHA}
    finding = {"current": current, "proposed": selected["value"]["signature"], "code": residual, "proposal": evidence}
    _check_scoped_prompt(question, prompt, {"signature_discrepancy": finding})
    if form["anyOf"][0] != operand_form["anyOf"][0]:
        raise ValueError("construction_probe:retained_operands_changed")
    request = _revision_request(original, frame, prompt, form, adaptive_context=True)
    revised = {**frame, "operation": DISCREPANCY_OPERATION, "current_signature": current,
               "prior_identities": [*frame["prior_identities"], selected["identity"]]}
    return revised, selected, original, request


def _after_discrepancy(frame, scope, scope_request, discrepancy_request):
    selected, original, report = _archived_reply(
        frame, scope, scope_request, discrepancy_request, folder="local4b-parser-unchanged-signature-01",
        archive=DISCREPANCY_ARCHIVE, request_file="signature-repair.request.json", report_format=DISCREPANCY_FORMAT,
        prior_archive=SCOPE_ARCHIVE, operation=DISCREPANCY_OPERATION, call_id=DISCREPANCY_CALL,
        raw_sha=DISCREPANCY_RAW_SHA, revision=DISCREPANCY_REVISION,
    )
    question = historical.earlier._question(original["payload"])
    choice = selected["value"]
    construction = {"selection": question["prose_refusal"]["selection"]}
    baseline = report["assessment"]
    replacement, checked = repair._check_formula(frame["function"], choice, construction, frame["functions"])
    findings = checked["residuals"]
    if (choice["outcome"] != "express" or report["native_disposition"] != "express" or report["discrepancy_selection"] != choice
            or report["native_reply_sha256"] != DISCREPANCY_RAW_SHA or report["repair_exposure"] != _request_exposure(original)
            or replacement is not None or checked["outcome"] != "refused" or baseline["readability"] != "reader_refused"
            or baseline["case_status"] != "unmeasured" or checked.get("reading") != baseline["reading"]
            or checked.get("prose") != baseline["prose"] or candidate_key(findings) != candidate_key(baseline["residuals"])
            or [r["code"] for r in findings] != ["semantics:typed_unchecked_component", "semantics:typed_unchecked_integer"]):
        raise ValueError("construction_probe:guard_warrants_changed")
    operand_form = original["payload"]["format"]["properties"]["answer"]
    revision = repair.guard_revision(copy.deepcopy(question), selected, construction, frame["functions"], operand_form)
    if revision is None:
        raise ValueError("construction_probe:guard_revision_unavailable")
    prompt, form = revision
    evidence = {"origin": selected["identity"], "selection": choice, "reply_sha256": DISCREPANCY_RAW_SHA, "findings": findings,
                "complementary_guards": [{"first": 0, "second": 2}]}
    _check_scoped_prompt(question, prompt, {"guard_findings": evidence, "guard_warrants": prompt["guard_warrants"]})
    expected = copy.deepcopy(operand_form["anyOf"][0])
    expected["properties"]["result"] = {"enum": [choice["result"]]}
    if (len(form["anyOf"]) != 2 or form["anyOf"][0] != expected
            or form["anyOf"][1]["properties"]["outcome"]["enum"] != ["abstain"]):
        raise ValueError("construction_probe:guard_frame_changed")
    request = _revision_request(original, frame, prompt, form, adaptive_context=True)
    revised = {**frame, "operation": GUARD_OPERATION, "prior_identities": [*frame["prior_identities"], selected["identity"]],
               "previous_reading": checked["reading"], "previous_refusals": baseline["refused"]}
    return revised, selected, original, request


def _after_guards(frame, first, first_request, guard_request):
    selected, original, report = _archived_reply(
        frame, first, first_request, guard_request, folder="local4b-parser-guard-warrants-01",
        archive=GUARD_ARCHIVE, request_file="guard-repair.request.json", report_format=GUARD_FORMAT,
        prior_archive=DISCREPANCY_ARCHIVE, operation=GUARD_OPERATION, call_id=GUARD_CALL, raw_sha=GUARD_RAW_SHA,
        revision=GUARD_REVISION,
    )
    question = historical.earlier._question(original["payload"])
    previous = question["guard_findings"]
    choice = selected["value"]
    construction = {"selection": question["prose_refusal"]["selection"]}
    replacement, checked = repair._check_formula(frame["function"], choice, construction, frame["functions"])
    findings = checked["residuals"]
    baseline = report["assessment"]
    if (choice["outcome"] != "express" or report["native_disposition"] != "express" or report["guard_selection"] != choice
            or candidate_key(first["value"]) != candidate_key(choice) or candidate_key(previous["selection"]) != candidate_key(choice)
            or previous["origin"] != first["identity"] or previous["origin"] == selected["identity"]
            or report["original_raw_sha256"] != previous["reply_sha256"] or previous["reply_sha256"] == GUARD_RAW_SHA
            or report["native_reply_sha256"] != GUARD_RAW_SHA or report["repair_exposure"] != _request_exposure(original)
            or replacement is not None or checked["outcome"] != "refused" or baseline["case_status"] != "unmeasured"
            or baseline["readability"] != "reader_refused" or checked.get("reading") != baseline["reading"]
            or checked.get("prose") != baseline["prose"] or candidate_key(findings) != candidate_key(previous["findings"])
            or candidate_key(findings) != candidate_key(baseline["residuals"])):
        raise ValueError("construction_probe:repeated_guard_warrants_changed")
    revision = repair.warrant_construction(copy.deepcopy(question), selected, construction, frame["functions"])
    if revision is None:
        raise ValueError("construction_probe:warrant_construction_unavailable")
    prompt, form, offer = revision
    repeated = {"origin": selected["identity"], "selection": choice, "reply_sha256": GUARD_RAW_SHA, "findings": findings}
    _check_scoped_prompt(question, prompt, {"repeated_guards": repeated, "construction": offer["guidance"]})
    if (len(form["anyOf"]) != 2 or form["anyOf"][0] != offer["form"] or form["anyOf"][1]["properties"]["outcome"]["enum"] != ["abstain"]):
        raise ValueError("construction_probe:warrant_construction_changed")
    request = _revision_request(original, frame, prompt, form, adaptive_context=True)
    revised = {**frame, "operation": WARRANT_OPERATION, "guard_construction": offer,
               "prior_identities": [*frame["prior_identities"], selected["identity"]]}
    return revised, selected, original, request


def assess(frame, selected):
    """Score only the behavior defined by this replacement on the frozen unary cases."""
    result = {"disposition": selected["outcome"], "readability": "unmeasured", "case_status": "unmeasured"}
    if selected["outcome"] != "admitted":
        return {**result, "reason": selected.get("reason")}
    choice = selected["value"]
    result.update(disposition=choice["outcome"], choice=choice)
    if frame["operation"] == WARRANT_OPERATION and choice["outcome"] == "construct":
        from uroboros.harness import project_guard_construction

        choice = project_guard_construction.lower(frame["guard_construction"], choice)
        result["constructed_formula"] = choice
    if frame["operation"] == DISCREPANCY_OPERATION and choice["outcome"] == "change_interface":
        from uroboros.harness import project_signature_repair

        changed, residual = project_signature_repair.interface_after_edit(frame["current_signature"], choice)
        return {**result, "interface_change": {"signature": changed, "residual": residual}}
    if frame["operation"] in FORMULA_OPERATIONS and choice["outcome"] == "express":
        from uroboros.harness import project_formula

        try:
            choice = project_formula.lower(choice)
        except project_formula.FormulaSyntaxError as error:
            return {**result, "readability": "compiler_refused", "residuals": [
                {"code": error.code, "field": error.field, "function": frame["function"]}]}
        result.update(disposition=choice["outcome"], choice=choice)
    if choice["outcome"] != "replace":
        return result
    target, functions = frame["function"], frame["functions"]
    trace, prose, reading, residuals = repair._render_replacement(target, choice, functions)
    result.update(compiler=trace, prose=prose, residuals=residuals,
                  reading=trace_hash(reading) if reading is not None else None)
    if reading is not None:
        result.update(refused=list(reading.refused), non_bearing=list(reading.non_bearing),
                      unexpressed=(reading.premises or {}).get("unexpressed", []))
    if reading is None or reading.premises is None:
        return {**result, "readability": "compiler_refused" if reading is None else "reader_refused"}
    result["readability"] = "readable"
    applied = set().union(*(authoring._applied(claim.predicate) for claim in reading.claims))
    dependencies = sorted(applied.intersection(functions))
    if dependencies:
        return {**result, "case_status": "unresolved_dependencies", "dependencies": dependencies}
    spec = {"path": "parser.py", "doc": frame["original"], "functions": [{**functions[target], "prose": prose}]}
    draft = authoring.draft(spec, selected["identity"])
    if draft["outcome"] != "drafted":
        return {**result, "case_status": "draft_refused", "draft_residuals": draft["residuals"]}
    reference = premises.reference(draft["contract"], target)
    if reference is None:
        return {**result, "case_status": "no_executable_reference"}
    rows = []
    for case in accept_span.cases():
        if len(case.args) != 1:
            continue
        try:
            value = reference(*case.args)
        except (RuntimeError, premises.ReferenceRaised) as error:
            actual = {"status": "unobserved", "reason": str(error)}
            verdict = "unobserved"
        except Exception as error:  # noqa: BLE001 -- the candidate's exact exception type is an observed result
            actual = {"status": "raised", "type": type(error).__name__, "message": str(error)}
            verdict = "passed" if case.width is None and type(error) is ValueError else "failed"
        else:
            actual = {"status": "returned", "type": type(value).__name__, "repr": repr(value)}
            verdict = "passed" if type(value) is int and value == case.width else "failed"
        rows.append({"group": case.group, "args": list(case.args), "expected": case.width if case.width is not None else "ValueError",
                     "observation": actual, "verdict": verdict})
    counts = {name: sum(row["verdict"] == name for row in rows) for name in ("passed", "failed", "unobserved")}
    status = "measured" if counts["unobserved"] == 0 else ("unobserved" if counts["unobserved"] == len(rows) else "partially_observed")
    if frame["operation"] == WARRANT_OPERATION:
        classes = {}
        for row in rows:
            group = classes.setdefault(row["group"], dict.fromkeys(counts, 0))
            group[row["verdict"]] += 1
        result["classes"] = classes
    return {**result, "case_status": status, "cases": rows, "counts": counts}


def _basis():
    return {**campaign.basis("span"), "instrument_sha256": campaign.digest(Path(__file__)), "acceptance": accept_span.description()}


def _generate(out, receipt, frame, request):
    """Capture one fresh native wire in this seat's own directory."""
    with campaign.TOOLS["capture_wire"](out / "wire"):
        try:
            selected = scoped._ask(frame, request["payload"], model.chat)
        except (model.TransportError, TypeError, AttributeError):
            fault = json.loads((out / "wire/call_0000.json").read_bytes())
            if fault.get("status") != "fault":
                raise
        else:
            campaign.save(out / "selection.json", selected)
            receipt.update(identity=selected["identity"], selection_sha256=campaign.digest(out / "selection.json"))


def _finish(out, report, frame, request):
    wire = json.loads((out / "wire/call_0000.json").read_bytes())
    if (wire["request"] != request["payload"] or wire["api"] != request["api"] or wire["endpoint"] != request["endpoint"]
            or wire["timeout_seconds"] != request["timeout_s"] or len(list((out / "wire").glob("call_*.json"))) != 1):
        raise ValueError("construction_probe:wire_changed")
    raw = wire.get("raw_response")
    report["cost"] = {k: raw.get(k) if isinstance(raw, dict) else None for k in ("prompt_eval_count", "eval_count")}
    report["wire_status"] = wire["status"]
    if wire["status"] == "fault":
        report.update(status="incomplete_transport", detail=wire.get("detail"))
        return
    if wire["status"] != "returned" or not (out / "selection.json").is_file():
        report.update(status="incomplete_capture")
        return
    selected = json.loads((out / "selection.json").read_bytes())
    identity = selected["identity"]
    record, = selected["records"]["records"]
    if (wire["content"] != raw["message"]["content"] or record["content"] != wire["content"]
            or selected["request"]["payload"] != request["payload"] or identity in frame["prior_identities"]
            or identity.get("model") != frame["model"]["profile"]["name"] or identity.get("kind") != "model"
            or not identity.get("call", "").startswith(frame["operation"] + ":")):
        raise ValueError("construction_probe:selection_changed")
    if selected["outcome"] == "admitted" and (candidate_key(json.loads(wire["content"])) != candidate_key({"answer": selected["value"]})
            or not local_calls.matches(selected["value"], wire["request"]["format"]["properties"]["answer"])):
        raise ValueError("construction_probe:admitted_value_changed")
    if report.get("selection_sha256") != campaign.digest(out / "selection.json") or identity != report.get("identity"):
        raise ValueError("construction_probe:identity_unattested")
    assessment = assess(frame, selected)
    if frame["operation"] in FORMULA_OPERATIONS:
        report["native_reply_sha256"] = hashlib.sha256(wire["content"].encode()).hexdigest()
        report["native_disposition"] = selected["value"]["outcome"] if selected["outcome"] == "admitted" else selected["outcome"]
        if selected["outcome"] == "admitted":
            field = {DISCREPANCY_OPERATION: "discrepancy_selection", GUARD_OPERATION: "guard_selection",
                     WARRANT_OPERATION: "construction_selection"}.get(frame["operation"], "formula_selection")
            report[field] = selected["value"]
            if assessment["disposition"] == "replace":
                report["lowered_selection"] = assessment["choice"]
    report.update(status="completed", assessment=assessment)


def _signature_sequence(out, report, frame, original, request, *, resume):
    """Only a verified decision to keep this signature can authorize the second seat."""
    from uroboros.harness import project_signature_repair

    signature = historical.earlier._question(request["payload"])
    first = {k: report[k] for k in ("identity", "selection_sha256") if k in report}
    _finish(out, first, frame, request)
    first.update(_request_exposure(request))
    report.update(status=first["status"], cost=first["cost"], scope_decision=first)
    if "detail" in first:
        report["detail"] = first["detail"]
    construction = out / "retained"
    ask = out / "retained.request.json"
    if first["status"] != "completed":
        if ask.exists() or construction.exists() or "retained_construction" in report:
            raise ValueError("construction_probe:unauthorized_construction")
        return
    selected = json.loads((out / "selection.json").read_bytes())
    first["native_reply_sha256"] = hashlib.sha256(selected["records"]["records"][0]["content"].encode()).hexdigest()
    disposition = first["assessment"]["disposition"]
    if disposition != "keep_signature":
        if ask.exists() or construction.exists() or "retained_construction" in report:
            raise ValueError("construction_probe:unauthorized_construction")
        if disposition == "change_interface":
            changed, residual = project_signature_repair.changed_signature(signature["current_signature"], selected["value"])
            first["interface_change"] = {"signature": changed, "residual": residual}
        report["assessment"] = first["assessment"]
        return
    operand_form = original["payload"]["format"]["properties"]["answer"]
    followup, followup_form = project_signature_repair.retained_question(copy.deepcopy(signature), selected, operand_form)
    evidence = {"origin": selected["identity"], "selection": selected["value"], "reply_sha256": first["native_reply_sha256"]}
    _check_scoped_prompt(signature, followup, {"scope_decision": evidence})
    if followup_form["anyOf"][0] != operand_form["anyOf"][0]:
        raise ValueError("construction_probe:retained_operands_changed")
    # This conditional call has no measured counterpart. Its prompt includes
    # the freshly authored scope judgment; production sizes it after selection.
    next_request = _revision_request(request, frame, followup, followup_form, adaptive_context=True)
    next_frame = {**frame, "operation": RETAINED_OPERATION, "prior_identities": [*frame["prior_identities"], selected["identity"]]}
    exposure = _request_exposure(next_request)
    if resume:
        if not ask.is_file():
            if construction.exists() or "retained_construction" in report:
                raise ValueError("construction_probe:retained_request_changed")
            report["status"] = "incomplete_capture"
            return
        if json.loads(ask.read_bytes()) != next_request:
            raise ValueError("construction_probe:retained_request_changed")
        cached = report.get("retained_construction", {})
        if any(cached[k] != v for k, v in exposure.items() if k in cached):
            raise ValueError("construction_probe:retained_request_changed")
        second = {k: cached[k] for k in ("identity", "selection_sha256") if k in cached}
    else:
        campaign.save(ask, next_request)
        construction.mkdir()
        second = {}
    second.update(exposure)
    report["retained_construction"] = second
    report["status"] = "running"
    if not resume:
        campaign.save(out / "probe.json", report)
        _generate(construction, second, next_frame, next_request)
        campaign.save(out / "probe.json", report)
    if not (construction / "wire/call_0000.json").is_file():
        report["status"] = "incomplete_capture"
        return
    return construction, second, next_frame, next_request


def _request_exposure(request):
    messages = request["payload"]["messages"]
    return {"request_sha256": historical.helper._digest(request), "options": request["payload"]["options"],
            "prompt_bytes": sum(len(message["content"].encode("utf-8")) for message in messages)}


def _finish_retained(report, construction, second, next_frame, next_request):
    """Only score the construction after the experiment basis has been checked."""
    _finish(construction, second, next_frame, next_request)
    report["status"] = second["status"]
    scope_cost = report["scope_decision"]["cost"]
    report["cost"] = {k: scope_cost[k] + second["cost"][k]
                      if type(scope_cost[k]) is int and type(second["cost"][k]) is int else None for k in scope_cost}
    for key in ("detail", "assessment"):
        if key in second:
            report[key] = second[key]


_MODES = {
    FORMAT: (ARCHIVE, RAW_SHA, "construction.request.json"),
    FORMULA_FORMAT: (CONSTRUCTION_ARCHIVE, CONSTRUCTION_RAW_SHA, "formula.request.json"),
    OPERAND_FORMAT: (FORMULA_ARCHIVE, FORMULA_RAW_SHA, "operands.request.json"),
    SCOPE_FORMAT: (OPERAND_ARCHIVE, OPERAND_RAW_SHA, "scope.request.json"),
    DISCREPANCY_FORMAT: (SCOPE_ARCHIVE, SCOPE_RAW_SHA, "signature-repair.request.json"),
    GUARD_FORMAT: (DISCREPANCY_ARCHIVE, DISCREPANCY_RAW_SHA, "guard-repair.request.json"),
    WARRANT_FORMAT: (GUARD_ARCHIVE, GUARD_RAW_SHA, "warrant-construction.request.json"),
}


def execute(out, expected_head=None, *, resume=False, revise_prose=False, revise_operands=False, retain_signature=False,
            repair_unchanged_signature=False, repair_guard_warrants=False, construct_guard_warrants=False):
    out = out.resolve()
    if sum((revise_prose, revise_operands, retain_signature, repair_unchanged_signature, repair_guard_warrants, construct_guard_warrants)) > 1:
        raise ValueError("construction_probe:conflicting_modes")
    mode = FORMAT
    if revise_prose:
        mode = FORMULA_FORMAT
    elif revise_operands:
        mode = OPERAND_FORMAT
    elif retain_signature:
        mode = SCOPE_FORMAT
    elif repair_unchanged_signature:
        mode = DISCREPANCY_FORMAT
    elif repair_guard_warrants:
        mode = GUARD_FORMAT
    elif construct_guard_warrants:
        mode = WARRANT_FORMAT
    clean = historical.helper._clean() if expected_head is not None and not resume else None
    if resume:
        report = json.loads((out / "probe.json").read_bytes())
        if mode == FORMAT:
            mode = report["format"]
        if (expected_head is not None or mode not in _MODES or report["format"] != mode
                or report["archive_sha256"] != _MODES[mode][0]):
            raise ValueError("construction_probe:wrong_resume")
        for key in ("assessment", "detail", "error", "cost", "wire_status", "native_disposition", "native_reply_sha256",
                    "formula_selection", "lowered_selection", "scope_decision", "discrepancy_selection", "guard_selection", "construction_selection"):
            report.pop(key, None)
    else:
        out.mkdir(parents=True)
        report = {"format": FORMAT, "run_id": uuid.uuid4().hex, "archive_sha256": ARCHIVE, "status": "preflight", "model_calls": 0,
                  "scope": "One scoped decision conditioned on archived model and CPython evidence. Scores concern the selected helper's premises.",
                  "project_review": "unmeasured", "admission": "unmeasured", "delivery": "unmeasured"}
        if revise_prose:
            report.update(format=FORMULA_FORMAT, archive_sha256=CONSTRUCTION_ARCHIVE, conclusion_archive_sha256=ARCHIVE,
                          scope="One fresh decision follows the 4B's refused prose. Both the corrective prompt and the native reply form change. Standalone case scoring uses the production lowering.")
        if revise_operands:
            report.update(format=OPERAND_FORMAT, archive_sha256=FORMULA_ARCHIVE, conclusion_archive_sha256=ARCHIVE,
                          construction_archive_sha256=CONSTRUCTION_ARCHIVE,
                          scope="One fresh decision follows the 4B's refused formula. The prompt reports its checked type findings and the native form constrains operands. The same unary cases score a standalone executable reference.")
        if retain_signature:
            report.update(format=SCOPE_FORMAT, archive_sha256=OPERAND_ARCHIVE,
                          scope="One scope decision follows the 4B's recorded request for explicit guards. "
                                "Keeping the declaration opens one fresh typed construction for the same 40 independent unary cases.")
        if repair_unchanged_signature:
            report.update(format=DISCREPANCY_FORMAT, archive_sha256=SCOPE_ARCHIVE,
                          scope="One fresh decision receives the verified unchanged-signature finding, the proposed guards and the "
                                "original typed expression arm. A change is separately materialized. An executable answer is scored on 40 cases.")
        if repair_guard_warrants:
            report.update(format=GUARD_FORMAT, archive_sha256=DISCREPANCY_ARCHIVE,
                          scope="One fresh decision follows the model's formula and its reproduced semantic warrant findings. "
                                "Its successful result is fixed. Its ordered refusal guards remain open to revision.")
        if construct_guard_warrants:
            report.update(format=WARRANT_FORMAT, archive_sha256=GUARD_ARCHIVE,
                          scope="One fresh construction decision follows the same guard formula selected by two distinct calls. "
                                "The model supplies a field count and any rejection comparisons using its own terms. "
                                "The ordinary compiler and all 40 independent function cases check the construction.")
        campaign.save(out / "probe.json", report)
    try:
        frame, historical_row, original, request = prepare(revise_prose=mode == FORMULA_FORMAT, revise_operands=mode == OPERAND_FORMAT,
                                                           retain_signature=mode == SCOPE_FORMAT, repair_unchanged_signature=mode == DISCREPANCY_FORMAT,
                                                           repair_guard_warrants=mode == GUARD_FORMAT, construct_guard_warrants=mode == WARRANT_FORMAT)
        _, raw_sha, request_name = _MODES[mode]
        request_file = out / request_name
        if mode in (DISCREPANCY_FORMAT, GUARD_FORMAT, WARRANT_FORMAT):
            evidence = {"original_exposure": _request_exposure(original), "repair_exposure": _request_exposure(request)}
            prompt = historical.earlier._question(request["payload"])
            if mode == WARRANT_FORMAT:
                evidence.update(original_revision=GUARD_REVISION, previous_reading=frame["previous_reading"],
                                guard_findings=prompt["guard_findings"], repeated_guards=prompt["repeated_guards"])
            elif mode == GUARD_FORMAT:
                evidence.update(original_revision=DISCREPANCY_REVISION, previous_reading=frame["previous_reading"],
                                guard_findings=prompt["guard_findings"])
            else:
                evidence.update(original_revision=SCOPE_REVISION, previous_interface_residual=prompt["signature_discrepancy"]["code"])
            if resume and any(report.get(k) != v for k, v in evidence.items()):
                raise ValueError("construction_probe:discrepancy_exposure_changed" if mode == DISCREPANCY_FORMAT else "construction_probe:guard_exposure_changed")
            report.update(evidence)
        if resume:
            if not (out / "basis-before.json").is_file() or not (out / "wire/call_0000.json").is_file():
                raise ValueError("construction_probe:no_captured_run")
            if (json.loads(request_file.read_bytes()) != request
                    or json.loads((out / "historical.request.json").read_bytes()) != original
                    or json.loads((out / "historical-selection.json").read_bytes()) != historical_row
                    or report["request_sha256"] != historical.helper._digest(request)):
                raise ValueError("construction_probe:stored_request_changed")
            before = json.loads((out / "basis-before.json").read_bytes())
        else:
            campaign.save(out / "historical-selection.json", historical_row)
            campaign.save(out / "historical.request.json", original)
            campaign.save(request_file, request)
            report.update(status="prepared", original_identity=historical_row["identity"],
                          original_raw_sha256=raw_sha,
                          request_sha256=historical.helper._digest(request))
            if mode in (FORMULA_FORMAT, OPERAND_FORMAT, SCOPE_FORMAT):
                report.update(previous_reading=frame["previous_reading"], previous_refusals=frame["previous_refusals"],
                              original_request_sha256=historical.helper._digest(original),
                              original_form_sha256=historical.helper._digest(original["payload"]["format"]))
                form_field = {FORMULA_FORMAT: "formula_form_sha256", OPERAND_FORMAT: "operand_form_sha256", SCOPE_FORMAT: "scope_form_sha256"}[mode]
                report[form_field] = historical.helper._digest(request["payload"]["format"])
            if expected_head is None:
                return report
            before = _basis()
            campaign.save(out / "basis-before.json", before)
            if (not clean or before["revision"] != expected_head or before["model"] != frame["model"]
                    or detective.sandbox_state() != "sandboxed"):
                raise ValueError("construction_probe:live_basis_changed")
            report["status"] = "running"
            campaign.save(out / "probe.json", report)
            _generate(out, report, frame, request)
            campaign.save(out / "probe.json", report)
        retained = _signature_sequence(out, report, frame, original, request, resume=resume) if mode == SCOPE_FORMAT else None
        after = _basis()
        after_path = out / "basis-after.json"
        if before != after or (after_path.is_file() and json.loads(after_path.read_bytes()) != after):
            raise ValueError("construction_probe:basis_drift")
        if not after_path.is_file():
            campaign.save(after_path, after)
        if retained is not None:
            _finish_retained(report, *retained)
        elif mode != SCOPE_FORMAT:
            _finish(out, report, frame, request)
    except (OSError, TypeError, ValueError, KeyError) as error:
        report.update(status="instrument_error", error=str(error))
        report.pop("assessment", None)
    finally:
        report["model_calls"] = len(list((out / "wire").glob("call_*.json")))
        if mode == SCOPE_FORMAT:
            report["model_calls"] += len(list((out / "retained/wire").glob("call_*.json")))
        campaign.save(out / "probe.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--revise-prose", action="store_true", help="Start from the recorded 154 prose refusal")
    modes.add_argument("--revise-operands", action="store_true", help="Start from the recorded 157 formula and its checked operand errors")
    modes.add_argument("--retain-signature", action="store_true", help="Clarify the recorded 162 redesign and construct only if the model keeps the declaration")
    modes.add_argument("--repair-unchanged-signature", action="store_true", help="Recheck the recorded 165 discrepancy and measure one corrective decision")
    modes.add_argument("--repair-guard-warrants", action="store_true", help="Recheck the recorded 168 formula and revise only its refusal guards")
    modes.add_argument("--construct-guard-warrants", action="store_true", help="Recheck the repeated 171 guard formula and measure one constructed revision")
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--expected-head")
    flags.add_argument("--resume", action="store_true", help="Score recorded evidence without a new generation")
    args = parser.parse_args(argv)
    report = execute(args.out, args.expected_head, resume=args.resume, revise_prose=args.revise_prose, revise_operands=args.revise_operands,
                     retain_signature=args.retain_signature, repair_unchanged_signature=args.repair_unchanged_signature,
                     repair_guard_warrants=args.repair_guard_warrants, construct_guard_warrants=args.construct_guard_warrants)
    print(json.dumps({k: report.get(k) for k in ("status", "model_calls", "error")}))
    return int(report["status"] not in ("completed", "prepared", "incomplete_transport", "incomplete_capture"))


if __name__ == "__main__":
    raise SystemExit(main())
