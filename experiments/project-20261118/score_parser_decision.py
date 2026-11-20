"""Replay the parser's scoped answer, including when a later declaration stopped the project.

Run this reader with the Python environment of the measured source revision.
It prints a receipt to stdout and does not call the model or modify the run.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import probe_design_inquiry as probe
import probe_scoped_return as scoped

import uroboros
from uroboros.harness.repair import candidate_key


def _verify_reader(basis):
    root = Path(uroboros.__file__).resolve().parent
    prefix = "Uroboros/uroboros/"
    measured = {key.removeprefix(prefix): digest for key, digest in basis["source"]["files"].items() if key.startswith(prefix)}
    if "harness/project_behavior_repair.py" not in measured or "semantics/read.py" not in measured:
        raise ValueError("parser_score:source_basis_missing")
    for name, digest in measured.items():
        if probe.campaign.digest(root / name) != digest:
            raise ValueError("parser_score:source_basis_changed:" + name)


def _check_signature_discrepancy(question, previous):
    """Reproduce the exact discrepancy that authorizes this call in its measured revision."""
    from uroboros.harness import project_behavior_inquiry, project_signature_repair

    if previous is None or previous["operation"] != probe.PARSER_SCOPE or previous["outcome"] != "admitted":
        raise ValueError("parser_score:signature_discrepancy_changed")
    prior = probe._question(previous["request"]["payload"])
    current = prior["current_signature"]
    proposal = previous["value"]
    _, code = project_signature_repair.changed_signature(current, proposal)
    if code != "project:unchanged_signature":
        raise ValueError("parser_score:signature_discrepancy_changed")
    discrepancy = {"current": current, "proposed": proposal["signature"], "code": code,
                   "proposal": project_behavior_inquiry._design_selection(previous)}
    if (candidate_key(question.get("current_signature")) != candidate_key(current)
            or candidate_key(question.get("signature_discrepancy")) != candidate_key(discrepancy)):
        raise ValueError("parser_score:signature_discrepancy_changed")


def _declarations(question):
    return {item["name"]: {"name": item["name"], "inputs": item["inputs"], "returns": item["return_type"]}
            for item in question["declarations"]}


def _check_guard_revision(question, payload, previous):
    """Re-run the ordinary reader before trusting the guard findings or fixed result."""
    from uroboros.harness import project_behavior_repair

    if (previous is None or previous["operation"] not in ("project_behavior_retained", probe.PARSER_SIGNATURE_REPAIR)
            or previous["outcome"] != "admitted" or previous["value"]["outcome"] != "express"):
        raise ValueError("parser_score:guard_revision_changed")
    prior_payload = previous["request"]["payload"]
    prior_question = probe._question(prior_payload)
    proposed = project_behavior_repair.guard_revision(prior_question, previous, {"selection": {}}, _declarations(prior_question),
                                                      prior_payload["format"]["properties"]["answer"])
    if proposed is None:
        raise ValueError("parser_score:guard_revision_changed")
    expected_prompt, expected_form = proposed
    if candidate_key(question) != candidate_key(expected_prompt) or payload["format"]["properties"]["answer"] != expected_form:
        raise ValueError("parser_score:guard_revision_changed")


def _replay_parser(row, wire, original, model, previous=None):
    request = row.get("request")
    payload = wire["request"]
    question = probe._question(payload)
    offer = None
    if any(question[key] != original[key] for key in probe.HELD):
        raise ValueError("parser_score:wrong_declaration")
    if request and (request["payload"] != payload or (wire["endpoint"], wire["api"]) != (request["endpoint"], request["api"])):
        raise ValueError("parser_score:wire_changed")
    if row["operation"] in (probe.PARSER_SCOPE, "project_behavior_retained"):
        # Only the revisions with scope decisions have this provenance interface.
        from uroboros.harness import project_behavior_inquiry

        if row["operation"] == probe.PARSER_SCOPE:
            required, outcome, field = "project_behavior_operands", "redesign", "operand_redesign"
        else:
            required, outcome, field = probe.PARSER_SCOPE, "keep_signature", "scope_decision"
        if (previous is None or previous["operation"] != required or previous["outcome"] != "admitted"
                or previous["value"]["outcome"] != outcome
                or candidate_key(question.get(field)) != candidate_key(project_behavior_inquiry._design_selection(previous))):
            raise ValueError("parser_score:scope_provenance_changed")
    elif row["operation"] == probe.PARSER_SIGNATURE_REPAIR:
        _check_signature_discrepancy(question, previous)
    elif row["operation"] == probe.PARSER_GUARDS:
        _check_guard_revision(question, payload, previous)
    elif row["operation"] == probe.PARSER_GUARD_CONSTRUCTION:
        from uroboros.harness import project_behavior_repair

        if previous is None or previous["operation"] != probe.PARSER_GUARDS or previous["outcome"] != "admitted":
            raise ValueError("parser_score:guard_construction_changed")
        prior = probe._question(previous["request"]["payload"])
        planned = project_behavior_repair.warrant_construction(prior, previous, {"selection": prior["prose_refusal"]["selection"]}, _declarations(prior))
        if planned is None or candidate_key(planned[0]) != candidate_key(question) or planned[1] != payload["format"]["properties"]["answer"]:
            raise ValueError("parser_score:guard_construction_changed")
        offer = planned[2]
    answer = {"origin": row.get("identity"), "seat": row["outcome"]}
    if row["outcome"] != "admitted":
        return {**answer, "disposition": "seat:" + row["outcome"], "readability": "unmeasured"}
    [record] = row["records"]["records"]
    if not request or wire["status"] != "returned" or wire["raw_response"]["message"]["content"] != record["content"]:
        raise ValueError("parser_score:reply_changed")
    # The production cassette parser must admit the original text under the
    # actual wire form. Its synthetic replay identity has no standing as author.
    frame = {"function": question["function"]["name"], "functions": _declarations(question),
             "endpoint": request["endpoint"], "api": request["api"], "model": model, "operation": row["operation"]}
    selected = scoped._ask(frame, payload, lambda *_: (record["content"], record["telemetry"]))
    if selected["outcome"] != "admitted" or candidate_key(selected["value"]) != candidate_key(row["value"]):
        raise ValueError("parser_score:seat_changed")
    # The scoped return study uses the same behavior compiler and GSE reader.
    choice = selected["value"]
    lowered = None
    if offer is not None and choice["outcome"] == "construct":
        from uroboros.harness import project_guard_construction

        lowered = project_guard_construction.lower(offer, choice)
    if choice["outcome"] == "express" or lowered is not None:
        # Earlier measured revisions predate the formula seat and never select it.
        from uroboros.harness import project_formula

        try:
            behavior = project_formula.lower(lowered if lowered is not None else choice)
        except project_formula.FormulaSyntaxError as error:
            assessment = {"readable": False, "residuals": [{"code": "project:formula_syntax", "function": frame["function"], "field": error.field}]}
        else:
            assessment = scoped._result(frame, {**selected, "value": behavior})
        assessment = {**assessment, "disposition": choice["outcome"], "choice": choice}
        if lowered is not None:
            assessment["lowered_formula"] = lowered
    else:
        assessment = scoped._result(frame, selected)
        if row["operation"] == probe.PARSER_SIGNATURE_REPAIR and selected["value"]["outcome"] == "change_interface":
            from uroboros.harness import project_signature_repair

            signature, residual = project_signature_repair.interface_after_edit(question["current_signature"], selected["value"])
            assessment["interface_change"] = {"signature": signature, "residual": residual}
    status = "unmeasured"
    if "readable" in assessment:
        status = "readable" if assessment["readable"] else "refused"
    return {**answer, **assessment, "readability": status}


def score(run):
    summary = json.loads((run / "probe.json").read_bytes())
    if summary["format"] != "uroboros.parser-design-inquiry/1" or summary["status"] not in ("completed", "incomplete_transport"):
        raise ValueError("parser_score:incomplete_run")
    before = json.loads((run / "basis-before.json").read_bytes())
    _verify_reader(before)
    archive = probe._archive()
    if summary["archive_sha256"] != probe.historical.SEALED or before["model"] != archive["served"]:
        raise ValueError("parser_score:wrong_basis")
    original = probe._question(archive["historical"]["request"]["payload"])
    arms = {}
    for arm in summary["order"]:
        if arm not in probe.ARMS or json.loads((run / (arm + ".basis-after.json")).read_bytes()) != before:
            raise ValueError("parser_score:arm_basis_changed")
        translation_path = run / arm / "translation.json"
        translation = json.loads(translation_path.read_bytes())
        measured = probe._measure(translation)
        if any(value != summary["arms"][arm][key] for key, value in measured.items()):
            raise ValueError("parser_score:translation_changed")
        choices, later_targets, reviews = [], [], []
        previous_parser = None
        for index, row in enumerate(translation["calls"]):
            if row["operation"] in probe.PARSER_DECISIONS and row.get("function") == probe.TARGET:
                wire = json.loads((run / (arm + "-wire") / f"call_{index:04d}.json").read_bytes())
                choice = _replay_parser(row, wire, original, before["model"], previous_parser)
                if row["operation"] != "project_behavior_revision":
                    choice["operation"] = row["operation"]
                choices.append(choice)
                previous_parser = row
            elif choices and row["operation"] == "project_behavior_revision":
                later_targets.append(row["function"])
            elif row["operation"] == "project_translation_review":
                reviews.append({"seat": row["outcome"], "selection": row.get("value"), "origin": row.get("identity")})
        arms[arm] = {"translation_sha256": probe.campaign.digest(translation_path), "parser_choices": choices,
                     "later_scoped_targets": later_targets, "whole_review": reviews, "stage": measured["stage"],
                     "code": measured["code"], "contract_ready": measured["contract_ready"]}
    return {"format": "uroboros.parser-decision-replay/1", "revision": before["revision"], "arms": arms,
            "delivery": summary["delivery"], "inference_calls_during_replay": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    print(json.dumps(score(parser.parse_args().run), ensure_ascii=False, indent=2))
