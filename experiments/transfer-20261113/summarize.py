"""Descriptive evidence report for PLAN.md's fixed matched-transfer comparison.

Frozen interfaces: summarize(campaign: dict, planned: dict) -> dict is pure;
report(campaign_file: Path, *, plan_file: Path | None = None) -> dict reads the
campaign and its sibling plan.json (or the explicit plan), adding exact source
and instrument SHA256 identities. CLI: CAMPAIGN [--plan PLAN] --out NEW_JSON.
It never imports the runner, engines, candidate code or acceptance instrument.

Every declared cell is emitted, including absent/not-run/faulted cells. Unknown
delivery is distinct from checked independent acceptance failure. Malformed or
unplanned actual cells are retained as invalid records. Measures distinguish
observed zero, partial sums, missing observations and explicitly recorded no
calls; bools are not numeric counters. Per-arm delivery counts retain the known
and unknown denominator. Costs describe attempts, never an invented failed-cell
cost to delivery. Paired cost differences require two delivered, condition-
matched cells with measured counters. No causal or statistical claim is made.

Captured learning checks supply applicable points and checked contradictions;
candidate identities bind contract digest, function and typed reply identity,
and are deduplicated within each cell. Bridge evidence is
reported separately, not added again to captured eliminations. Inquiry episodes,
explicit revision selections and retained revision IDs remain distinct. Visible
context bytes are canonical JSON/content bytes, not HTTP bytes or a claim about
hidden exposure. Admission/acceptance qualifications remain recorded evidence;
this report does not recertify or execute a result. Missing optional fields are
named unmeasured rather than inferred empty. Synthetic tests are not live data.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

ARMS = ("empty", "relevant", "sham")
TOKENS = ("prompt_tokens", "output_tokens")
UNKNOWN = "unmeasured"


def _dict(value):
    return value if isinstance(value, dict) else {}


def _numeric(value, *, integer=True):
    return (type(value) is int and value >= 0) if integer else (
        type(value) in (int, float) and math.isfinite(value) and value >= 0)


def _measure(value, *, integer=True):
    return {"status": "measured", "value": value} if _numeric(value, integer=integer) else {
        "status": UNKNOWN, "value": None, "code": "summary:missing_or_invalid_measure"}


def _sum(measures):
    """Sum observed contributions while retaining missing-item denominators."""
    known = [row["value"] for row in measures if row.get("status") in ("measured", "partial") and _numeric(row.get("value"), integer=False)]
    full = sum(row.get("status") == "measured" and _numeric(row.get("value"), integer=False) for row in measures)
    partial = len(known) - full
    return {"status": "measured" if full == len(measures) else "partial" if known else UNKNOWN,
            "observed_sum": sum(known) if known or not measures else None,
            "measured_items": full, "partial_items": partial, "missing_items": len(measures) - len(known)}


def _counted(values):
    """A present collection permits a measured zero; absent collections do not."""
    if not isinstance(values, list):
        return _measure(None)
    total = _sum([_measure(value) for value in values])
    return {**total, "value": total["observed_sum"]}


def _tokens(wire, role, name):
    row = _dict(_dict(wire.get(role))[name]) if name in _dict(wire.get(role)) else {}
    calls = wire.get("writer_calls" if role == "writer_counters" else "calls")
    measured, missing, total, status = (row.get(key) for key in ("measured_calls", "missing_calls", "sum", "status"))
    if (type(calls) is int and calls >= 0 and type(measured) is int and measured >= 0
            and type(missing) is int and missing >= 0 and measured + missing == calls
            and ((status == "no_calls" and calls == 0 and total is None)
                 or (status == "measured" and measured > 0 and missing == 0 and _numeric(total))
                 or (status == "partial" and measured > 0 and missing > 0 and _numeric(total))
                 or (status == UNKNOWN and measured == 0 and missing > 0 and total is None))):
        return copy.deepcopy(row)
    return {"status": UNKNOWN, "sum": None, "measured_calls": None, "missing_calls": None,
            "code": "summary:counter_missing_or_invalid", "recorded": copy.deepcopy(row)}


def _token_total(rows):
    valid = [row for row in rows if _numeric(row.get("measured_calls")) and _numeric(row.get("missing_calls"))]
    measured = sum(row["measured_calls"] for row in valid)
    missing = sum(row["missing_calls"] for row in valid)
    unknown = len(rows) - len(valid)
    status = ("no_calls" if not unknown and not measured and not missing else
              "measured" if measured and not missing and not unknown else "partial" if measured else UNKNOWN)
    return {"status": status, "sum": sum(row["sum"] for row in valid if row["sum"] is not None) if measured else None,
            "measured_calls": measured, "missing_calls": missing, "unknown_cells": unknown,
            "known_cells": len(valid)}


def _cost(result):
    wire, process = _dict(result.get("wire")), _dict(result.get("process"))
    value = {"process_wall_seconds": _measure(process.get("wall_seconds"), integer=False)}
    for role, calls, counters in (("writer", "writer_calls", "writer_counters"), ("all_roles", "calls", "all_call_counters")):
        value[role] = {"calls": _measure(wire.get(calls)), **{name: _tokens(wire, counters, name) for name in TOKENS}}
    return value


def _delivery(result):
    selection = _dict(result.get("selection"))
    admission = _dict(selection.get("admission"))
    taste = _dict(selection.get("taste"))
    selected_admission = _dict(taste.get("admission")) if taste.get("outcome") == "improved" else admission
    acceptance = _dict(result.get("acceptance"))
    receipt = _dict(acceptance.get("receipt"))
    checked = selection.get("status") == "selected" and selected_admission.get("outcome") in ("checked", "admitted")
    outcome = acceptance.get("outcome")
    observed = (receipt.get("outcome") == outcome and receipt.get("sandbox") == "sandboxed"
                and type(_dict(receipt.get("worker")).get("returncode")) is int and receipt["worker"]["returncode"] == 0)
    status = ("delivered" if checked and observed and outcome == "passed" else
              "acceptance_failed" if checked and observed and outcome == "failed" else
              "not_run" if result.get("status") == "not_run" else "unresolved")
    return {"status": status, "decision": "positive" if status == "delivered" else "negative" if status == "acceptance_failed" else "unknown",
            "selection_status": selection.get("status", UNKNOWN), "selection_code": selection.get("code"),
            "admission_status": selected_admission.get("outcome", UNKNOWN),
            "admission": copy.deepcopy(selected_admission), "taste": copy.deepcopy(taste),
            "module": selection.get("module"), "module_sha256": selection.get("module_sha256"),
            "acceptance": {"outcome": outcome if isinstance(outcome, str) else UNKNOWN,
                           "code": acceptance.get("code", receipt.get("code")), "file": acceptance.get("file"),
                           "classes": copy.deepcopy(receipt.get("classes")), "total": copy.deepcopy(receipt.get("total")),
                           "scope": receipt.get("scope")}}


def _learning(observations):
    rows = observations.get("learning_checks")
    names = ("invocations", "returned_checks", "applicable_point_checks", "rule_call_applications", "checked_contradictions", "candidate_check_contradictions", "distinct_eliminated_candidates")
    if not isinstance(rows, list):
        return {**{name: _measure(None) for name in names}, "statuses": None, "ledgers": copy.deepcopy(observations.get("ledgers"))}
    applications, points, contradictions, candidate_checks, identities, statuses = [], [], [], [], set(), Counter()
    identity_gaps = 0
    returned = 0
    for raw in rows:
        row = _dict(raw)
        result = _dict(row.get("result"))
        statuses[str(result.get("status", row.get("status", UNKNOWN)))] += 1
        if row.get("status") != "returned" or not result:
            applications.append(None); points.append(None); contradictions.append(None); candidate_checks.append(None)
            continue
        returned += 1
        rules, checks = result.get("applicable_rules"), result.get("checks")
        applications.append(len(rules) if isinstance(rules, list) and all(isinstance(rule, dict) and isinstance(rule.get("rule"), str) and isinstance(rule.get("call"), str) for rule in rules) else None)
        if not isinstance(checks, list) or any(
            not isinstance(point, dict) or not isinstance(point.get("rules"), list)
            or any(not isinstance(rule, str) or not rule for rule in point["rules"])
            or point.get("status") not in ("compatible", "contradicts", "unresolved") or not isinstance(point.get("check"), str)
            for point in checks
        ):
            points.append(None); contradictions.append(None); candidate_checks.append(None)
            continue
        applicable = [point for point in checks if point["rules"]]
        witnesses = [point for point in applicable if point.get("status") == "contradicts" and point.get("check") == "checked"]
        points.append(len(applicable)); contradictions.append(len(witnesses))
        eliminated = result.get("status") == "contradicts" and bool(witnesses)
        candidate_checks.append(int(eliminated) if result.get("status") in ("compatible", "contradicts", "unresolved", "no_constraints") else None)
        if eliminated:
            identity = (row.get("contract_digest"), row.get("function"), result.get("candidate_key"))
            if all(isinstance(value, str) and value for value in identity):
                identities.add(identity)
            else:
                identity_gaps += 1
    measured = _counted(candidate_checks)
    distinct = {"status": "measured" if measured["status"] == "measured" and identity_gaps == 0 else "partial",
                "value": len(identities), "missing_identities": identity_gaps,
                "unknown_checks": measured.get("missing_items", 0)}
    if measured["status"] == UNKNOWN:
        distinct.update(status=UNKNOWN, value=None)
    return {"invocations": _measure(len(rows)), "returned_checks": _measure(returned),
            "applicable_point_checks": _counted(points), "rule_call_applications": _counted(applications),
            "checked_contradictions": _counted(contradictions), "candidate_check_contradictions": measured,
            "distinct_eliminated_candidates": distinct, "statuses": dict(statuses),
            "ledgers": copy.deepcopy(observations.get("ledgers")),
            "scope": "Fresh captured check results; repeated contradictions and within-cell distinct, basis-bound candidate identities (contract digest, function, typed reply) are separate. Ledgers are snapshots, not additive facts."}


def _inquiry(observations):
    reports, bridges = observations.get("inquiry"), observations.get("bridge")
    episodes, observed, reused, revision_selections, revisions = [], [], [], [], set()
    report_status, episode_status, observation_status, bridge_status = Counter(), Counter(), Counter(), Counter()
    revision_gaps = 0
    if isinstance(reports, list):
        for raw in reports:
            record = _dict(raw)
            report_status[str(record.get("status", UNKNOWN))] += 1
            rows = record.get("episodes")
            if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
                episodes.append(None); observed.append(None); reused.append(None); revision_selections.append(None)
            else:
                episodes.append(len(rows))
                for row in rows:
                    observed.append(int(row["status"] == "observed") if isinstance(row.get("status"), str) else None)
                    reused.append(int(row["status"] == "reused") if isinstance(row.get("status"), str) else None)
                    episode_status[str(row.get("status", UNKNOWN))] += 1
                    observation = _dict(row.get("observation"))
                    if observation:
                        observation_status[str(observation.get("status", UNKNOWN))] += 1
                    selected = _dict(row.get("selection"))
                    value = _dict(selected.get("value"))
                    parent = value.get("revision_of")
                    revision_selections.append(
                        int(isinstance(parent, str) and bool(parent)) if selected.get("outcome") == "admitted" and "revision_of" in value and (parent is None or isinstance(parent, str)) else
                        0 if isinstance(selected.get("outcome"), str) and selected["outcome"] != "admitted" else None)
            hypotheses = _dict(record.get("knowledge")).get("hypotheses")
            if not isinstance(hypotheses, list):
                revision_gaps += 1
            else:
                for hypothesis in hypotheses:
                    hypothesis = _dict(hypothesis)
                    if "revision_of" not in hypothesis or (hypothesis["revision_of"] is not None and not isinstance(hypothesis["revision_of"], str)):
                        revision_gaps += 1
                    if isinstance(hypothesis.get("revision_of"), str) and hypothesis["revision_of"]:
                        if isinstance(hypothesis.get("id"), str) and hypothesis["id"]:
                            revisions.add(hypothesis["id"])
                        else:
                            revision_gaps += 1
    bridge_counts = None
    if isinstance(bridges, list):
        bridge_counts = []
        for raw in bridges:
            bridge = _dict(raw)
            bridge_status[str(bridge.get("disposition", bridge.get("status", UNKNOWN)))] += 1
            bridge_counts.append(1 if bridge else None)
    available = isinstance(reports, list)
    return {"reports": _measure(len(reports) if available else None),
            "episodes": _counted(episodes if available else None),
            "observed_episodes": _counted(observed if available else None),
            "reused_episodes": _counted(reused if available else None),
            "revision_selections": _counted(revision_selections if available else None),
            "retained_revision_ids": sorted(revisions) if available else None,
            "retained_revisions": {"status": "measured" if available and revision_gaps == 0 else "partial" if revisions else UNKNOWN,
                                   "value": len(revisions) if available and (revision_gaps == 0 or revisions) else None,
                                   "unreadable_records": revision_gaps if available else None},
            "bridges": _counted(bridge_counts), "bridge_records": copy.deepcopy(bridges),
            "report_statuses": dict(report_status) if available else None,
            "episode_statuses": dict(episode_status) if available else None,
            "observation_statuses": dict(observation_status) if available else None,
            "bridge_dispositions": dict(bridge_status) if isinstance(bridges, list) else None,
            "scope": "Observed and reused episodes differ; admitted revision selections are not proved hypotheses. Bridge checks are not added again to captured learning eliminations."}


def _exposure(result, seed, arm):
    wire = _dict(result.get("wire"))
    records = wire.get("records")
    writers = [row for row in records if isinstance(row, dict) and row.get("writer") is True] if isinstance(records, list) else None
    complete = (_numeric(wire.get("calls")) and _numeric(wire.get("writer_calls"))
                and isinstance(records, list) and len(records) == wire.get("calls") and writers is not None
                and len(writers) == wire.get("writer_calls") and all(isinstance(row, dict) and type(row.get("writer")) is bool for row in records))
    if not complete:
        writers = None
    visible = [row.get("explicit_constraint_calls") for row in writers] if writers is not None else None
    valid_calls = [calls for calls in (visible or []) if isinstance(calls, list) and all(isinstance(call, str) for call in calls)]
    call_measure = _counted([len(calls) if isinstance(calls, list) and all(isinstance(call, str) for call in calls) else None for calls in visible] if visible is not None else None)
    mapped = result.get("mapped_seed_calls")
    mapped_valid = isinstance(mapped, list) and all(isinstance(call, str) for call in mapped)
    count = seed.get("matched_rules") if seed.get("status") in ("matched", "not_exposed") else None
    if arm == "empty" and _numeric(count):
        count = 0
    return {"initial_rule_count": _measure(count), "seed_status": seed.get("status", UNKNOWN),
            "seed_available": copy.deepcopy(seed.get("available")), "seed_shortage": copy.deepcopy(seed.get("shortage_from_declared_three")),
            "initial_memory_sha256": result.get("initial_memory_sha256"),
            "mapped_seed_calls": copy.deepcopy(mapped) if mapped_valid else None,
            "mapped_seed_call_count": _measure(len(mapped) if mapped_valid else None),
            "writer_constraint_occurrences": call_measure,
            "writer_constraint_status": call_measure["status"],
            "writer_distinct_constraint_calls": sorted({call for calls in valid_calls for call in calls}) if visible == [] or valid_calls else None,
            "writer_mapped_seed_calls_present": sorted({call for calls in valid_calls for call in calls} & set(mapped)) if (visible == [] or valid_calls) and mapped_valid else None,
            **{name: _counted([row.get(field) for row in writers] if writers is not None else None)
               for name, field in (("writer_learning_context_bytes", "learning_context_canonical_json_bytes"),
                                   ("writer_request_bytes", "request_canonical_json_bytes"),
                                   ("writer_message_bytes", "message_content_utf8_bytes"))},
            "scope": "Writer canonical JSON/content byte observations; missing structured learning context is not proof of no exposure. Rule counts do not establish matched prompt size."}


def _cell(declared, result, step, confirmation, seed, origin):
    result, step = _dict(result), _dict(step)
    measurement = _dict(result.get("measurement"))
    comparison = _dict(step.get("comparison"))
    condition = ("matched" if measurement.get("status") == "condition_matched" and comparison.get("status") == "matched" else
                 "invalid" if measurement.get("status") == "invalid" or comparison.get("status") == "drifted" else UNKNOWN)
    observations = _dict(result.get("observations"))
    return {**declared, "record_origin": origin,
            "status": result.get("status", step.get("status", "not_recorded")),
            "code": result.get("code", step.get("code")),
            "stage": copy.deepcopy({key: value for key, value in step.items() if key != "result"}),
            "confirmation": copy.deepcopy(_dict(confirmation).get("confirmation", {"status": UNKNOWN})),
            "process": copy.deepcopy(result.get("process", {"status": UNKNOWN})),
            "measurement": copy.deepcopy(measurement) if measurement else {"status": UNKNOWN},
            "condition": {"status": condition, "comparison": copy.deepcopy(comparison)},
            "delivery": _delivery(result), "cost": _cost(result),
            "learning": _learning(observations), "inquiry": _inquiry(observations),
            "exposure": _exposure(result, _dict(seed), declared["arm"])}


def _arm(cells):
    decisions = Counter(cell["delivery"]["decision"] for cell in cells)
    cost = {"process_wall_seconds": _sum([cell["cost"]["process_wall_seconds"] for cell in cells])}
    for role in ("writer", "all_roles"):
        cost[role] = {"calls": _sum([cell["cost"][role]["calls"] for cell in cells]),
                      **{name: _token_total([cell["cost"][role][name] for cell in cells]) for name in TOKENS}}
    result = {"declared_cells": len(cells),
              "delivery": {"delivered": decisions["positive"], "acceptance_failed": decisions["negative"],
                           "known_denominator": decisions["positive"] + decisions["negative"],
                           "unknown_denominator": decisions["unknown"], "declared_denominator": len(cells)},
              "delivery_statuses": dict(Counter(cell["delivery"]["status"] for cell in cells)),
              "condition_statuses": dict(Counter(cell["condition"]["status"] for cell in cells)), "cost": cost}
    for group, names in (("learning", ("invocations", "applicable_point_checks", "rule_call_applications", "checked_contradictions", "candidate_check_contradictions", "distinct_eliminated_candidates")),
                         ("inquiry", ("reports", "episodes", "observed_episodes", "reused_episodes", "revision_selections", "retained_revisions", "bridges")),
                         ("exposure", ("initial_rule_count", "mapped_seed_call_count", "writer_constraint_occurrences", "writer_learning_context_bytes", "writer_request_bytes", "writer_message_bytes"))):
        result[group] = {name: _sum([cell[group][name] for cell in cells]) for name in names}
    result["scope"] = "Recipient attempts only; donor/confirmation costs are separate. Distinct candidate counts are summed within cell boundaries. Missing cells are unknown, not failures."
    return result


def _paired(cells):
    grouped = {}
    for cell in cells:
        grouped.setdefault(cell["task"], {})[cell["arm"]] = cell
    pairs = []
    for task, arms in grouped.items():
        comparisons = []
        for other in ("empty", "sham"):
            left, right = arms.get("relevant"), arms.get(other)
            if left is None or right is None:
                comparisons.append({"left": "relevant", "right": other, "outcome": "unresolved", "code": "summary:arm_not_declared"})
                continue
            a, b = left["delivery"]["decision"], right["delivery"]["decision"]
            outcome = ("unresolved" if "unknown" in (a, b) else "both_delivered" if a == b == "positive" else
                       "both_acceptance_failed" if a == b == "negative" else "left_delivered_right_acceptance_failed" if a == "positive" else "right_delivered_left_acceptance_failed")
            comparable = outcome == "both_delivered" and left["condition"]["status"] == right["condition"]["status"] == "matched"
            differences = {}
            for role in ("writer", "all_roles"):
                differences[role] = {}
                for name in TOKENS:
                    lvalue, rvalue = left["cost"][role][name], right["cost"][role][name]
                    differences[role][name] = ({"status": "measured", "left_minus_right": lvalue["sum"] - rvalue["sum"]}
                        if comparable and lvalue["status"] == rvalue["status"] == "measured" else
                        {"status": UNKNOWN, "left_minus_right": None, "code": "summary:delivery_conditions_or_counters_incomplete"})
            comparisons.append({"left": "relevant", "right": other, "outcome": outcome, "token_differences": differences,
                                "mechanism": {arm: arms[arm]["learning"]["distinct_eliminated_candidates"] for arm in ("relevant", other)},
                                "exposure": {arm: arms[arm]["exposure"] for arm in ("relevant", other)}})
        pairs.append({"task": task, "arms": {arm: {"delivery": row["delivery"]["status"], "condition": row["condition"]["status"]} for arm, row in arms.items()},
                      "comparisons": comparisons})
    return pairs


def summarize(campaign: dict, planned: dict) -> dict:
    """Project recorded evidence onto every declared cell; perform no observations."""
    if not isinstance(campaign, dict) or campaign.get("format") != "uroboros.transfer-run/1":
        raise ValueError("summary:campaign_invalid")
    if not isinstance(planned, dict) or planned.get("format") != "uroboros.transfer-plan/1" or not isinstance(planned.get("cells"), list):
        raise ValueError("summary:plan_invalid")
    declarations = {}
    task_arms = set()
    for row in planned["cells"]:
        if (not isinstance(row, dict) or not _numeric(row.get("index")) or row.get("arm") not in ARMS
                or any(not isinstance(row.get(key), str) or not row[key] for key in ("task", "family"))
                or row["index"] in declarations or (row["task"], row["arm"]) in task_arms):
            raise ValueError("summary:cell_declaration_invalid")
        declarations[row["index"]] = row
        task_arms.add((row["task"], row["arm"]))
    actual, steps, invalid = {}, {}, []
    rows = campaign.get("cells")
    if not isinstance(rows, list):
        invalid.append({"code": "summary:cells_unreadable", "record": copy.deepcopy(rows)})
        rows = []
    for index, row in enumerate(rows):
        descriptor = _dict(_dict(row).get("cell"))
        number = descriptor.get("index")
        code = ("summary:unplanned_cell" if type(number) is not int or number not in declarations else
                "summary:cell_declaration_mismatch" if descriptor != declarations[number] else
                "summary:duplicate_cell" if number in actual else None)
        if code:
            invalid.append({"code": code, "source_index": index, "record": copy.deepcopy(row)})
        else:
            actual[number] = row
            if row.get("result") is not None and not isinstance(row.get("result"), dict):
                invalid.append({"code": "summary:cell_result_invalid", "source_index": index, "record": copy.deepcopy(row)})
    raw_steps = campaign.get("steps")
    if isinstance(raw_steps, list):
        for index, raw in enumerate(raw_steps):
            row = _dict(raw)
            name = row.get("name")
            if isinstance(name, str) and name.startswith("recipient-"):
                if name not in {f"recipient-{number:02d}" for number in declarations}:
                    invalid.append({"code": "summary:unplanned_stage", "source_index": index, "record": copy.deepcopy(raw)})
                elif name in steps:
                    invalid.append({"code": "summary:duplicate_stage", "source_index": index, "record": copy.deepcopy(raw)})
                else:
                    steps[name] = row
    cells = []
    for index, declared in declarations.items():
        row = _dict(actual.get(index)); step = steps.get(f"recipient-{index:02d}", {})
        result, origin = row.get("result"), "campaign.cells" if row else "absent"
        if not isinstance(result, dict) and isinstance(step.get("result"), dict):
            result, origin = step["result"], "campaign.steps.result"
        cells.append(_cell(declared, result, step, _dict(campaign.get("confirmations")).get(declared["task"]),
                           _dict(campaign.get("seeds")).get(declared["family"]), origin))
    return {"format": "uroboros.transfer-summary/1", "status": "invalid" if invalid else "reported",
            "campaign": {key: campaign.get(key) for key in ("status", "code", "root")},
            "declared": {"cells": len(declarations), "tasks": len({row["task"] for row in cells}),
                         "by_arm": dict(Counter(row["arm"] for row in cells)),
                         "confirmations": copy.deepcopy(planned.get("confirmations")), "donors": copy.deepcopy(planned.get("donors")),
                         "model": planned.get("model"), "options": copy.deepcopy(planned.get("options")), "design_budget": planned.get("design_budget")},
            "coverage": {"recorded_cells": len(actual), "absent_cells": len(declarations) - len(actual), "invalid_records": len(invalid)},
            "invalid_records": invalid, "cells": cells,
            "arms": {arm: _arm([row for row in cells if row["arm"] == arm]) for arm in ARMS},
            "paired_tasks": _paired(cells),
            "upstream": {kind: {name: {"status": _dict(value).get("status", _dict(_dict(value).get("confirmation")).get("status", UNKNOWN)),
                                       "cost": _cost(_dict(value))} for name, value in _dict(campaign.get(kind)).items()}
                         for kind in ("confirmations", "donors")},
            "inverse_probes": copy.deepcopy(campaign.get("inverse_probes")),
            "limits": ["Recorded evidence projection, not recertification or a causal/statistical conclusion.",
                       "Per-arm cost totals describe attempts; no cost-to-delivery is assigned to failed or unknown cells.",
                       "Applicable point transfer is not transfer of donor outputs; inverse probes remain separate."]}


def report(campaign_file: Path, *, plan_file: Path | None = None) -> dict:
    """Read exactly two JSON inputs; preserve source identities without path rebinding."""
    campaign_file = Path(campaign_file).resolve()
    plan_file = Path(plan_file).resolve() if plan_file is not None else campaign_file.with_name("plan.json")
    campaign_bytes, plan_bytes = campaign_file.read_bytes(), plan_file.read_bytes()
    campaign, planned = json.loads(campaign_bytes), json.loads(plan_bytes)
    result = summarize(campaign, planned)
    actual = hashlib.sha256(plan_bytes).hexdigest()
    expected = campaign.get("plan_sha256")
    integrity = "matched" if actual == expected else "mismatch" if isinstance(expected, str) else UNKNOWN
    result["integrity"] = {"status": integrity, "recorded_plan_sha256": expected}
    if integrity == "mismatch":
        result["status"] = "invalid"
        result["invalid_records"].append({"code": "summary:plan_hash_mismatch"})
        result["coverage"]["invalid_records"] += 1
    result["source"] = {"campaign": {"path": str(campaign_file), "sha256": hashlib.sha256(campaign_bytes).hexdigest()},
                        "plan": {"path": str(plan_file), "sha256": actual},
                        "instrument": {"path": str(Path(__file__).resolve()), "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}}
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("campaign", type=Path)
    parser.add_argument("--plan", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.out.exists():
            raise ValueError("summary:out_exists")
        value = report(args.campaign, plan_file=args.plan)
        encoded = json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n"
        args.out.parent.mkdir(parents=True, exist_ok=True)
        with args.out.open("x") as output:
            output.write(encoded)
        print(json.dumps({"status": value["status"], "out": str(args.out.resolve()), "cells": value["declared"]["cells"]}))
        return 0 if value["status"] == "reported" else 1
    except (OSError, ValueError, TypeError) as error:
        print(json.dumps({"status": "refused", "code": str(error) if str(error).startswith("summary:") else "summary:input_or_output_unavailable", "detail": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
