"""Read controlled-study evidence without rerunning a writer, candidate or lens.

The design metrics are structural projections of an initial proposal or a checked
declaration graph. Detective's later lens verdicts have their own population.
Missing evidence has null measurements; zero with a known denominator is a
measured zero. No projection serves as an admission or equivalence verdict.
"""

from __future__ import annotations

import hashlib
import json

import run_transfer as transfer

from uroboros.harness import contract

_LATE_LENSES = ("purity", "interface_width")


def _ratio(numerator, denominator):
    return {"numerator": numerator, "denominator": denominator}


def _hash(value):
    return hashlib.sha256(value.encode()).hexdigest()


def wire_evidence(folder):
    """Keep counters per event and actual request frame, preserving missing data."""
    rows = []
    for path in sorted(folder.glob("call_*.json")):
        wire = transfer.read(path)
        request = wire["request"]
        raw = wire.get("raw_response", {})
        writer = any(row.get("module") == "uroboros.harness.contract" and row.get("function") == "_sent"
                     for row in wire.get("callers", []))
        rows.append({"file": str(path), "transport_status": wire.get("status"), "writer": writer,
                     "prompt_tokens": raw.get("prompt_eval_count"), "output_tokens": raw.get("eval_count"),
                     "eval_ns": raw.get("eval_duration"), "total_ns": raw.get("total_duration"),
                     "wall_seconds": wire.get("wall_seconds"),
                     "request_sha256": _hash(json.dumps(request, ensure_ascii=False))})
    return rows


def guidance_offers(folder, guidance):
    """Observe every proposal/reproposal and project the sole authorized message edit.

    The translated JSON must have the exact production serialization before a
    projection is comparable. The projection preserves all other message and wire
    fields, including order, schema, options, endpoint, API and timeout.
    """
    offers = []
    for path in sorted(folder.glob("call_*.json")):
        wire = transfer.read(path)
        request = wire["request"]
        messages = request["messages"]
        if len(messages) != 1 or not isinstance(messages[0]["content"], str):
            continue
        content = messages[0]["content"]
        try:
            context = json.loads(content)
        except ValueError:
            continue
        if not isinstance(context, dict) or not {"brief", "interface_reading", "previous_attempts"} <= context.keys():
            continue
        exact_serialization = content == json.dumps(context, ensure_ascii=False)
        offered = "design_guidance" in context
        shown = context.pop("design_guidance", None)
        valid_offer = (guidance == "on" and isinstance(shown, str) and bool(shown.strip())) or (guidance == "off" and not offered)
        content_key = json.dumps(context, ensure_ascii=False)
        projection = {**request, "messages": [{**messages[0], "content": content_key}]}
        frame = {key: wire.get(key) for key in ("api", "endpoint", "timeout_seconds")}
        frame["request"] = projection
        raw = wire.get("raw_response", {})
        offers.append({"status": "matched" if valid_offer and exact_serialization else "condition_invalid",
                       "wire": str(path), "transport_status": wire.get("status"),
                       "prior_designs": len(context["previous_attempts"]),
                       "guidance_bytes": len(shown.encode()) if isinstance(shown, str) else 0,
                       "prompt_tokens": raw.get("prompt_eval_count"), "output_tokens": raw.get("eval_count"),
                       "request_without_guidance_sha256": _hash(json.dumps(frame, ensure_ascii=False)) if exact_serialization else None})
    return offers


def first_design(run):
    report = run / "design_00/report.json"
    raw = transfer.read(report).get("translation", {}) if report.is_file() else {}
    layout, cli, proposal = (raw.get(name) for name in ("layout", "cli", "proposal"))
    readings = {"proposal": "unassessable", "evidence": str(report) if report.is_file() else None,
                "public_computation_outside_command": _ratio(None, None),
                "declared_computation_functions_outside_command": _ratio(None, None),
                "declared_helpers_with_typed_result_and_inputs": _ratio(None, None),
                "checked_dependency_graph": "unassessable", "declared_module_dependencies_used": _ratio(None, None),
                "helper_declared_callers": None, "shared_state_at_proposal": "unassessable"}
    if not isinstance(layout, dict) or not isinstance(cli, dict) or not isinstance(proposal, dict):
        return readings
    command, entry = cli["module"], cli["function"]
    if entry not in layout:
        return readings
    helpers = [*proposal["helpers"], *([proposal["separate_helper"]] if "separate_helper" in proposal else [])]
    typed = sum(bool(row.get("inputs")) and all(item.get("type") is not None for item in row["inputs"])
                and row.get("return_type") is not None for row in helpers)
    readings.update(proposal="proposed",
                    public_computation_outside_command=_ratio(int(layout[entry] != command), 1),
                    declared_computation_functions_outside_command=_ratio(sum(module != command for module in layout.values()), len(layout)),
                    declared_helpers_with_typed_result_and_inputs=_ratio(typed, len(helpers)))
    checked = raw.get("layout_check") or {}
    unit = report.with_name("contract.json")
    if checked.get("outcome") != "ready" or not unit.is_file():
        return readings
    used = {item for dependents in checked["edges"].values() for item in dependents}
    others = set(layout.values()) - {command}
    callees = contract.callees(transfer.read(unit))
    names = [row["name"] for row in helpers]
    callers = {name: sorted(parent for parent, children in callees.items() if name in children) for name in names}
    readings.update(checked_dependency_graph="checked_declarations", graph_evidence=str(unit),
                    declared_module_dependencies_used=_ratio(len(used & others), len(others)),
                    helper_declared_callers={name: {**_ratio(len(callers[name]), len(layout) - 1), "callers": callers[name]}
                                             for name in names})
    return readings


def post_certification(run):
    """Count findings in the actual Detective plan's measured population."""
    seen = []
    for path in sorted(run.rglob("taste.json")):
        record = transfer.read(path)
        plan = record.get("plan")
        regions = list(plan.values()) if isinstance(plan, dict) else None
        lenses = {}
        for lens in _LATE_LENSES:
            if regions is None:
                lenses[lens] = {**_ratio(None, None), "regions_total": None}
                continue
            measured = [row for row in regions if lens not in row["unmeasured"]]
            flags = sum(any(smell["lens"] == lens for smell in row["smells"]) for row in measured)
            lenses[lens] = {**_ratio(flags, len(measured)), "regions_total": len(regions)}
        seen.append({"file": str(path), "status": "measured" if regions is not None else "unassessable",
                     "outcome": record.get("outcome"), "lenses": lenses})
    return {"status": "observed" if seen else "unassessable", "plans": seen}
