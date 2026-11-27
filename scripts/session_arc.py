"""Project native decisions into a retrospective reasoning record.

project receives the packer's validated inventory and iterations. Episode IDs
refer back to its exact wire, source and observation references. Only the
producer can identify a next action. Adjacency alone establishes order.
"""

import json
from pathlib import Path


def _select(row, *keys):
    return {key: row[key] for key in keys if key in row}


def _read(raw, ref, cache):
    name = ref["artifact"]
    if name not in cache:
        data = (raw / name).read_bytes()
        cache[name] = (
            [json.loads(line) for line in data.splitlines()]
            if name.endswith(".jsonl")
            else json.loads(data)
        )
    value = cache[name]
    if "line" in ref:
        value = value[ref["line"] - 1]
    for item in ref.get("pointer", "").split("/")[1:]:
        key = item.replace("~1", "/").replace("~0", "~")
        value = value[int(key)] if isinstance(value, list) else value[key]
    return value


def _comparison(proof):
    return _select(
        proof,
        "basis",
        "candidate_basis",
        "baseline",
        "candidate",
        "baseline_observation",
        "candidate_observation",
        "scope",
        "gained",
        "lost",
        "unavailable",
        "missing",
        "code",
        "next_action",
    )


def _receiver(row, evidence, files):
    episode = _select(
        row,
        "baseline",
        "candidate",
        "methods",
        "model",
        "telemetry",
        "construction",
        "repeated",
        "code",
        "next_action",
    )
    episode["writer_proposal_selected"] = row.get("selected")
    if row.get("transition"):
        episode["comparison"] = _comparison(row["transition"])
    if "experiment" in row:
        exp = row["experiment"]
        episode["experiment"] = {
            **_select(exp, "code", "next_action", "selected"),
            "alternatives": [
                {
                    **_select(p, "methods", "candidate", "code", "reused"),
                    **(
                        {"comparison": _comparison(p["transition"])}
                        if "transition" in p
                        else {}
                    ),
                }
                for p in exp["probes"]
            ],
        }
    sources = evidence.get("selected_source", [])
    if len(sources) == 1:
        ref = sources[0]
        episode["incumbent_after"] = {**ref, "sha256": files[ref["artifact"]]["sha256"]}
    return episode


def project(raw, case, files, events):
    """Describe scoped acts, evidence channels and endings, including runs with no observed act."""
    cache, steps, endings = {}, [], []
    channels = {
        name: []
        for name in (
            "contract",
            "organization",
            "implementation_measurement",
            "static_guidance",
            "taste",
            "precode_and_residual_complexity",
            "model_effort",
            "inquiry",
            "retained_learning",
            "admission",
            "placement",
            "independent_evaluation",
        )
    }

    def note(channel, ref, field=None):
        if field is not None:
            ref = dict(ref, pointer=ref.get("pointer", "") + "/" + field)
        if ref not in channels[channel]:
            channels[channel].append(ref)

    for event in events:
        ev = event["evidence"]
        kind = event["kind"]
        step = {
            "event": event["id"],
            "scope": event["scope"],
            "kind": kind,
            "next_in_scope": event["successor"],
        }
        decision_roles = {
            "receiver_attempt": ("decision", "build_decision"),
            "project_design": ("report", "proposal"),
            "writer_call": ("receipt",),
            "design_call": ("receipt",),
            "inquiry_episode": ("receipt",),
            "line_round": ("decision",),
        }
        refs = next((ev[r] for r in decision_roles[kind] if ev.get(r)), [])
        step["decision_receipt"] = refs[0] if refs else None
        if refs:
            row = _read(raw, refs[0], cache)
            if isinstance(row, dict):
                if kind == "receiver_attempt":
                    step.update(_receiver(row, ev, files))
                else:
                    step.update(
                        _select(
                            row,
                            "operation",
                            "qualname",
                            "outcome",
                            "code",
                            "next_action",
                            "fill",
                            "revisable",
                            "status",
                        )
                    )
                if kind == "design_call":
                    for i, attempt in enumerate(
                        (row.get("records") or {}).get("records", [])
                        if isinstance(row.get("records"), dict)
                        else []
                    ):
                        if (
                            isinstance(attempt, dict)
                            and attempt.get("telemetry") is not None
                        ):
                            note(
                                "model_effort",
                                refs[0],
                                f"records/records/{i}/telemetry",
                            )
                for key, channel in (
                    ("telemetry", "model_effort"),
                    ("learning", "retained_learning"),
                    ("experiment", "inquiry"),
                    ("detective", "implementation_measurement"),
                    ("integration", "implementation_measurement"),
                    ("assembly", "organization"),
                    ("placement", "placement"),
                    ("taste", "taste"),
                ):
                    if row.get(key) is not None:
                        note(channel, refs[0], key)
        for role, refs in ev.items():
            channel = {
                "contract": "contract",
                "observation": "implementation_measurement",
                "comparison": "retained_learning",
                "selection": "inquiry",
                "feedback": "inquiry",
                "budget": "model_effort",
                "telemetry": "model_effort",
                "admission_receipt": "admission",
                "taste_receipt": "taste",
                "assembly": "organization",
                "placement_receipt": "placement",
                "learning": "retained_learning",
                "line_learning_events": "retained_learning",
            }.get(role)
            if role.endswith("_sigma"):
                channel = "precode_and_residual_complexity"
            if role.endswith("_guidance"):
                for ref in refs:
                    receipt = _read(raw, ref, cache)
                    if isinstance(receipt, dict) and "static" in receipt:
                        note("static_guidance", ref, "static")
            if channel:
                for ref in refs:
                    note(channel, ref)
        steps.append(step)

    # Keep the question policy's whole bounded family and its actual eliminations
    # available together. These are recorded counts/identities on this basis only.
    learning_rows = []
    for event in events:
        for ref in event["evidence"].get("learning", []):
            view = _read(raw, ref, cache)
            if not isinstance(view, dict) or not isinstance(view.get("plans"), dict):
                continue
            for qualname, plan in view["plans"].items():
                if not isinstance(plan, dict):
                    continue
                learning_rows.append(
                    {
                        "event": event["id"],
                        "function": qualname,
                        "receipt": ref,
                        **_select(
                            plan,
                            "status",
                            "family",
                            "question_count",
                            "rejected",
                            "live",
                            "forced_choices",
                            "residuals",
                        ),
                    }
                )

    # A successor is a causal continuation only to the extent the recorded
    # source identity binds it. Communicated evidence remains in its exact wire.
    by_id = {step["event"]: step for step in steps}
    by_event = {event["id"]: event for event in events}
    for step in steps:
        successor = by_id.get(step["next_in_scope"])
        incumbent = step.get("incumbent_after")
        if successor and incumbent and successor.get("baseline") == incumbent["sha256"]:
            step["next_baseline_match"] = {
                "event": successor["event"],
                "sha256": incumbent["sha256"],
                "request": by_event[successor["event"]]["evidence"].get("request", []),
            }

    excluded = {*case["inputs"], case["provenance"]}
    for root in case["execution_roots"]:
        for name in ("build.json", "project.json", "line.json", "play.json"):
            name = (Path(root) / name).as_posix()
            if name not in files or name in excluded:
                continue
            ref = {"artifact": name}
            row = _read(raw, ref, cache)
            if isinstance(row, dict):
                endings.append(
                    {
                        "receipt": ref,
                        **_select(
                            row,
                            "outcome",
                            "stage",
                            "code",
                            "selected_sha256",
                            "running",
                        ),
                    }
                )
                for key, channel in (
                    ("taste", "taste"),
                    ("admission", "admission"),
                    ("placement", "placement"),
                    ("learning_events", "retained_learning"),
                ):
                    if row.get(key) is not None:
                        note(channel, ref, key)
        org = (Path(root) / "organization.json").as_posix()
        if org in files and org not in excluded:
            note("organization", {"artifact": org})
    scopes = {Path(root) for root in case["execution_roots"]}
    scopes.update(Path(event["scope"]) for event in events)
    for scope in sorted(scopes):
        # These are native producer paths. A similarly named file in a grader
        # or a public input tree cannot supply a vote.
        for leaf, channel, keys in (
            ("taste/taste.json", "taste", ("outcome", "regions")),
            ("project-placement.json", "placement", ("outcome", "code")),
            ("learning.json", "retained_learning", ("plans", "checks")),
            ("specification_complexity.json", "precode_and_residual_complexity", ("policy", "full")),
            ("line.json", "admission", ("admission",)),
        ):
            member = (scope / leaf).as_posix()
            if member not in files or member in excluded:
                continue
            ref = {"artifact": member}
            value = _read(raw, ref, cache)
            if isinstance(value, dict) and all(value.get(k) is not None for k in keys):
                note(channel, ref, "admission" if leaf == "line.json" else None)

    if "evaluation" in case:
        note("independent_evaluation", {"artifact": case["evaluation"]["receipt"]})
    return {
        "steps": steps,
        "endings": endings,
        "channels": channels,
        "learning_plans": learning_rows,
        "provenance": {"artifact": case["provenance"]},
    }


def question(bundle, record, event_id):
    """Return the evidence available before the named choice, withholding its outcome."""
    raw = bundle / "raw"
    cache = {}
    event = next((e for e in record["iterations"] if e["id"] == event_id), None)
    if event is None:
        raise ValueError("unknown event")
    evidence = event["evidence"]
    out = {"event": event_id, "scope": event["scope"], "kind": event["kind"]}
    if event["kind"] == "receiver_attempt":
        refs = evidence.get("decision") or evidence.get("build_decision", [])
        row = _read(raw, refs[0], cache) if refs else {}
        transition = row.get("transition", {})
        if transition.get("code") == "interface:probe_mixed":
            out["cut"] = "after_proposal_measurement"
            out["comparison"] = _select(
                transition,
                "basis",
                "candidate_basis",
                "baseline",
                "candidate",
                "baseline_observation",
                "candidate_observation",
                "scope",
                "changes",
                "gained",
                "lost",
                "unavailable",
                "missing",
            )
            for role in ("baseline_source", "candidate_source"):
                out[role] = [
                    {
                        "source": (raw / ref["artifact"]).read_text(),
                        "sha256": record["artifacts"][ref["artifact"]]["sha256"],
                    }
                    for ref in evidence.get(role, [])
                ]
            contract = evidence.get("contract", [])
            if contract:
                out["histories"] = (
                    _read(raw, contract[0], cache)
                    .get("semantics", {})
                    .get("histories", [])
                )
            return out
    requests = []
    for ref in evidence.get("request", []):
        value = _read(raw, ref, cache)
        requests.append(
            value.get("payload", value) if isinstance(value, dict) else value
        )
    return {
        **out,
        "cut": "recorded_request" if requests else "no_recorded_request",
        "requests": requests,
    }
