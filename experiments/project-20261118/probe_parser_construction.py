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


def prepare(*, revise_prose=False):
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
    if revise_prose:
        return _after_refusal(frame, row, original, request)
    return frame, row, original, request


def _after_refusal(frame, conclusion, conclusion_request, construction_request):
    folder = campaign.HERE / "results/local4b-parser-construction-01"
    selected, wire, before, after, prior, prior_request, original, report = historical._archive_members(
        folder, CONSTRUCTION_ARCHIVE, "selection.json", "wire/call_0000.json", "basis-before.json", "basis-after.json",
        "historical-selection.json", "historical.request.json", "construction.request.json", "probe.json",
    )
    if (report["format"] != FORMAT or report["status"] != "completed" or report["model_calls"] != 1
            or report["archive_sha256"] != ARCHIVE or before != after or before["model"] != frame["model"]
            or prior != conclusion or prior_request != conclusion_request or original != construction_request):
        raise ValueError("construction_probe:prior_run_changed")
    content = wire["content"]
    record, = selected["records"]["records"]
    if (selected["outcome"] != "admitted" or selected["identity"] != report["identity"]
            or selected["identity"]["call"] != CONSTRUCTION_CALL or selected["identity"] in frame["prior_identities"]
            or selected["identity"]["model"] != frame["model"]["profile"]["name"]
            or selected["request"]["cassette"] != OPERATION or wire["status"] != "returned"
            or record["content"] != content or wire["raw_response"]["message"]["content"] != content
            or hashlib.sha256(content.encode()).hexdigest() != CONSTRUCTION_RAW_SHA
            or candidate_key(json.loads(content)) != candidate_key({"answer": selected["value"]})
            or not local_calls.matches(selected["value"], original["payload"]["format"]["properties"]["answer"])
            or selected["request"]["payload"] != original["payload"] or wire["request"] != original["payload"]
            or (wire["endpoint"], wire["api"], wire["timeout_seconds"]) !=
               (original["endpoint"], original["api"], original["timeout_s"])):
        raise ValueError("construction_probe:construction_selection_changed")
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
    request = copy.deepcopy(original)
    request["payload"]["messages"][0]["content"] = json.dumps(prompt, ensure_ascii=False)
    request["payload"]["format"]["properties"]["answer"] = form
    options, _ = model.context_budget(request["api"], request["payload"]["messages"], original["payload"]["options"],
                                      frame["model"]["profile"]["context_limit"])
    if options != original["payload"]["options"] or form == original["payload"]["format"]["properties"]["answer"]:
        raise ValueError("construction_probe:formula_comparator_changed")
    revised = {**frame, "operation": FORMULA_OPERATION, "prior_identities": [*frame["prior_identities"], selected["identity"]],
               "previous_reading": baseline["reading"], "previous_refusals": baseline["refused"]}
    return revised, selected, original, request


def assess(frame, selected):
    """Score only the behavior defined by this replacement on the frozen unary cases."""
    result = {"disposition": selected["outcome"], "readability": "unmeasured", "case_status": "unmeasured"}
    if selected["outcome"] != "admitted":
        return {**result, "reason": selected.get("reason")}
    choice = selected["value"]
    result.update(disposition=choice["outcome"], choice=choice)
    if frame["operation"] == FORMULA_OPERATION and choice["outcome"] == "express":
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
    return {**result, "case_status": status, "cases": rows, "counts": counts}


def _basis():
    return {**campaign.basis("span"), "instrument_sha256": campaign.digest(Path(__file__)), "acceptance": accept_span.description()}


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
    if frame["operation"] == FORMULA_OPERATION:
        report["native_reply_sha256"] = hashlib.sha256(wire["content"].encode()).hexdigest()
        report["native_disposition"] = selected["value"]["outcome"] if selected["outcome"] == "admitted" else selected["outcome"]
        if selected["outcome"] == "admitted":
            report["formula_selection"] = selected["value"]
            if assessment["disposition"] == "replace":
                report["lowered_selection"] = assessment["choice"]
    report.update(status="completed", assessment=assessment)


def execute(out, expected_head=None, *, resume=False, revise_prose=False):
    out = out.resolve()
    clean = historical.helper._clean() if expected_head is not None and not resume else None
    if resume:
        report = json.loads((out / "probe.json").read_bytes())
        if report["format"] == FORMULA_FORMAT:
            revise_prose = True
        if (expected_head is not None or report["format"] != (FORMULA_FORMAT if revise_prose else FORMAT)
                or report["archive_sha256"] != (CONSTRUCTION_ARCHIVE if revise_prose else ARCHIVE)):
            raise ValueError("construction_probe:wrong_resume")
        for key in ("assessment", "detail", "error", "cost", "wire_status", "native_disposition", "native_reply_sha256",
                    "formula_selection", "lowered_selection"):
            report.pop(key, None)
    else:
        out.mkdir(parents=True)
        report = {"format": FORMAT, "run_id": uuid.uuid4().hex, "archive_sha256": ARCHIVE, "status": "preflight", "model_calls": 0,
                  "scope": "One scoped decision conditioned on archived model and CPython evidence. Scores concern the selected helper's premises.",
                  "project_review": "unmeasured", "admission": "unmeasured", "delivery": "unmeasured"}
        if revise_prose:
            report.update(format=FORMULA_FORMAT, archive_sha256=CONSTRUCTION_ARCHIVE, conclusion_archive_sha256=ARCHIVE,
                          scope="One fresh decision follows the 4B's refused prose. Both the corrective prompt and the native reply form change. Standalone case scoring uses the production lowering.")
        campaign.save(out / "probe.json", report)
    try:
        frame, historical_row, original, request = prepare(revise_prose=revise_prose)
        request_file = out / ("formula.request.json" if revise_prose else "construction.request.json")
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
                          original_raw_sha256=CONSTRUCTION_RAW_SHA if revise_prose else RAW_SHA,
                          request_sha256=historical.helper._digest(request))
            if revise_prose:
                report.update(previous_reading=frame["previous_reading"], previous_refusals=frame["previous_refusals"],
                              original_request_sha256=historical.helper._digest(original),
                              original_form_sha256=historical.helper._digest(original["payload"]["format"]),
                              formula_form_sha256=historical.helper._digest(request["payload"]["format"]))
            if expected_head is None:
                return report
            before = _basis()
            campaign.save(out / "basis-before.json", before)
            if (not clean or before["revision"] != expected_head or before["model"] != frame["model"]
                    or detective.sandbox_state() != "sandboxed"):
                raise ValueError("construction_probe:live_basis_changed")
            report["status"] = "running"
            campaign.save(out / "probe.json", report)
            with campaign.TOOLS["capture_wire"](out / "wire"):
                try:
                    selected = scoped._ask(frame, request["payload"], model.chat)
                except (model.TransportError, TypeError, AttributeError):
                    fault = json.loads((out / "wire/call_0000.json").read_bytes())
                    if fault.get("status") != "fault":
                        raise
                else:
                    campaign.save(out / "selection.json", selected)
                    report.update(identity=selected["identity"], selection_sha256=campaign.digest(out / "selection.json"))
                    campaign.save(out / "probe.json", report)
        after = _basis()
        after_path = out / "basis-after.json"
        if before != after or (after_path.is_file() and json.loads(after_path.read_bytes()) != after):
            raise ValueError("construction_probe:basis_drift")
        if not after_path.is_file():
            campaign.save(after_path, after)
        _finish(out, report, frame, request)
    except (OSError, TypeError, ValueError, KeyError) as error:
        report.update(status="instrument_error", error=str(error))
    finally:
        report["model_calls"] = len(list((out / "wire").glob("call_*.json")))
        campaign.save(out / "probe.json", report)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--revise-prose", action="store_true", help="Start from the recorded 154 prose refusal")
    flags = parser.add_mutually_exclusive_group()
    flags.add_argument("--expected-head")
    flags.add_argument("--resume", action="store_true", help="Score recorded evidence without a new generation")
    args = parser.parse_args(argv)
    report = execute(args.out, args.expected_head, resume=args.resume, revise_prose=args.revise_prose)
    print(json.dumps({k: report.get(k) for k in ("status", "model_calls", "error")}))
    return int(report["status"] not in ("completed", "prepared", "incomplete_transport", "incomplete_capture"))


if __name__ == "__main__":
    raise SystemExit(main())
