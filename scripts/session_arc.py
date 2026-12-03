"""Project native decisions into a retrospective reasoning record.

project receives the packer's validated inventory and iterations. Episode IDs
refer back to its exact wire, source and observation references. Only the
producer can identify a next action. Adjacency alone establishes order.

question (view uroboros-question/2) returns what was recorded before one
decision: the native wire payload of the request that decision received, plus
the contract, grant and earlier round for a line round. Requests are recorded as
a bare chat payload (writer, receiver) or as a call plan around one (design,
inquiry); both reduce to the payload. A v3 semantic question has a native
pre-observation plan, not a model request. A blocked plan can also name its
already seated probe; its checked disposition and any ensuing wire are answers.
Gaps are never filled. Outcome alone exposes independent evaluation, and only
for subject artifacts named by the decision. Both views use verified records.
"""

import hashlib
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
    if "receiver_progress" in evidence:
        episode["selection_progress"] = evidence["receiver_progress"][0]
    if "receiver_probe_progress" in evidence:
        episode["subpatch_progress"] = evidence["receiver_probe_progress"]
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
            "receiver_source_call": ("receipt",),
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
                if kind in {"design_call", "receiver_source_call"}:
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
                "premise_review": "contract",
                "premise_confirmation": "contract",
                "observation": "implementation_measurement",
                "comparison": "inquiry" if "source_dispute" in ev else "retained_learning",
                "source_dispute": "contract",
                "committed_design_memory": "retained_learning",
                "receiver_progress": "retained_learning",
                "receiver_probe_progress": "retained_learning",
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
            evidence = by_event[step["event"]]["evidence"]
            if "receiver_progress" in evidence and "receiver_progress_next_request" not in evidence:
                continue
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


VIEW = "uroboros-question/2"

_PLAN = (
    "api",
    "endpoint",
    "verdict",
    "invocation",
    "missing_evidence",
    "missing_vocabulary",
    "ignored_options",
)


def _digest(value):
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()
    ).hexdigest()


def _wire(value):
    """Recognize the two recorded request shapes: a bare chat payload or a call plan."""
    if isinstance(value, dict):
        inner = value.get("payload")
        if isinstance(inner, dict) and isinstance(inner.get("messages"), list):
            return inner, _select(value, *_PLAN)
        if isinstance(value.get("messages"), list):
            return value, {}
    return None, None


def _wires(raw, refs, cache, name):
    """Native payloads for request references; every other value is a named gap."""
    payloads, basis, missing = [], [], []
    for ref in refs:
        payload, plan = _wire(_read(raw, ref, cache))
        if payload is None:
            missing.append({"evidence": name, "reason": "no_wire_payload", "ref": ref})
            continue
        payloads.append(payload)
        basis.append({"ref": ref, "sha256": _digest(payload), "plan": plan})
    return payloads, basis, missing


def _mixed(raw, record, evidence, row, cache):
    transition = row.get("transition", {})
    if transition.get("code") != "interface:probe_mixed":
        return None
    out = {
        "cut": "after_proposal_measurement",
        "comparison": _select(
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
        ),
    }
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
        out["histories"] = _read(raw, contract[0], cache).get("semantics", {}).get("histories", [])
    if record.get("format") == "uroboros-run-record-v3":
        if contract:
            out["histories_origin"] = "receiver_contract_declarations"
        # Expanded histories can measure the same Python source on a different
        # basis. Only the observation named by this comparison was available.
        observation_id = transition.get("baseline_observation")
        for ref in evidence.get("baseline_observation", []):
            observed = _read(raw, ref, cache)
            if isinstance(observed, dict) and _digest(observed) == observation_id:
                out["baseline_observation"] = observed
                break
    return out


def _round(raw, record, event, events, cache):
    """What the line held when it began a round, from the receipt it saved before playing it.

    Nothing the round wrote is read: its contract.json, learning-memory.json, play.json, calls and
    hand-backs all come after the decision. A run that saved no entry receipt (every run recorded before the
    producer did) gets an abstention, not a reconstruction from those later files."""
    out, missing = {}, []
    held = event["evidence"].get("entry", [])
    if held:
        ref = held[0]
        out["entry"] = {**ref, "sha256": record["artifacts"][ref["artifact"]]["sha256"], "value": _read(raw, ref, cache)}
    else:
        missing.append({"evidence": "line_round_entry", "reason": "not_recorded"})
    previous = [e for e in events.values() if e["successor"] == event["id"]]
    if previous:
        earlier = previous[0]["evidence"].get("decision", [])
        row = _read(raw, earlier[0], cache) if earlier else None
        if isinstance(row, dict):
            out["preceding_round"] = {
                "event": previous[0]["id"],
                "order": "adjacent_in_scope",
                **_select(row, "outcome", "done", "calls"),
            }
        else:
            missing.append({"evidence": "preceding_round_decision", "reason": "not_recorded"})
    return out, missing


def _opening(events, evidence):
    """The request refs of a design's own opening call, or [] when none is bound to it.

    Why none is bound is not said: a refused proposal and an unrecorded one would otherwise differ in the view
    by something that happened after the choice."""
    scopes = [Path(r["artifact"]).parent.as_posix() for r in evidence.get("calls", [])]
    scopes += [r["artifact"] for r in evidence.get("proposal", [])]
    opening = [
        e for e in events.values() if e["kind"] == "design_call" and e["scope"] in scopes and e["ordinal"] == 0
    ]
    return opening[0]["evidence"].get("request", []) if len(opening) == 1 else []


def question(bundle, record, event_id):
    """Return only what existed before the named choice.

    The view is a function of the evidence at the cut. It carries no count, list, path or reason that depends on
    what happened afterwards, and it does not say where an answer is kept: ``outcome`` retrieves that
    separately. Two futures that share the same evidence at the cut give the same view up to event identity."""
    raw = bundle / "raw"
    cache = {}
    events = {e["id"]: e for e in record["iterations"]}
    event = events.get(event_id)
    if event is None:
        raise ValueError("unknown event")
    evidence, kind = event["evidence"], event["kind"]
    out = {"view": VIEW, "event": event_id, "scope": event["scope"], "kind": kind}
    name = "inquiry_selection_request" if kind == "inquiry_episode" else kind + "_request"
    refs, missing, extra = list(evidence.get("request", [])), [], {}
    if kind == "semantic_question":
        # The planner's own value is the before-cut evidence. Do not expose
        # the containing receipt, which may also hold the experiment's answer.
        row = _read(raw, evidence["receipt"][0], cache)
        return {
            **out,
            "cut": "before_observation",
            "requests": [],
            "request_basis": [],
            "plan": _read(raw, evidence["plan"][0], cache),
            **({"admitted_probe": _read(raw, evidence["admitted_probe"][0], cache)}
               if "admitted_probe" in evidence else {}),
            **({"grounding": _read(raw, evidence["grounding"][0], cache)}
               if "grounding" in evidence else {}),
            **{
                key: row[key]
                for key in ("source_sha256", "behavior_basis")
                if isinstance(row.get(key), str)
                and len(row[key]) == 64
                and all(ch in "0123456789abcdef" for ch in row[key])
            },
            "missing": [],
        }
    if kind == "receiver_attempt":
        decision = evidence.get("decision") or evidence.get("build_decision", [])
        row = _read(raw, decision[0], cache) if decision else {}
        warrant = None
        if "construction_warrant" in evidence:
            warrant = _read(raw, evidence["construction_warrant"][0], cache)
        wire = _read(raw, evidence["wire_construction"][0], cache) if "wire_construction" in evidence else None
        # These warrants belong to the issued repair request. A
        # later mixed proposal does not move this cut past its measurement.
        if (not wire or not wire.get("exclusions")) and (
            not warrant or warrant.get("type") not in {"checked_call_obstruction", "checked_receiver_reasoning"}
        ):
            extra = _mixed(raw, record, evidence, row, cache) or {}
        if warrant is not None:
            extra["construction_warrant"] = warrant
        if wire is not None:
            extra["wire_construction"] = wire
        if "checked_refusals" in evidence:
            extra["checked_refusals"] = [_read(raw, ref, cache) for ref in evidence["checked_refusals"]]
    elif kind == "project_design":
        refs = _opening(events, evidence)
    elif kind == "line_round":
        extra, missing = _round(raw, record, event, events, cache)
        extra["cut"] = "round_start"
        refs = []
    elif kind == "writer_call":
        receipt = evidence.get("receipt", [])
        row = _read(raw, receipt[0], cache) if receipt else None
        if isinstance(row, dict):
            extra = _select(row, "qualname", "write_budget", "context")
    if not refs and kind != "line_round":
        missing.append({"evidence": name, "reason": "not_recorded"})
    requests, basis, gaps = _wires(raw, refs, cache, name)
    return {
        **out,
        "cut": extra.pop("cut", "recorded_request" if requests else "no_recorded_request"),
        "requests": requests,
        "request_basis": basis,
        **extra,
        "missing": [*missing, *gaps],
    }


def _value(raw, ref, cache):
    if ref["artifact"].endswith((".json", ".jsonl")):
        return _read(raw, ref, cache)
    return (raw / ref["artifact"]).read_text()


def outcome(bundle, record, event_id):
    """Everything the record holds for a decision, retrospectively: its successor and the receipts it produced.

    This is the answer side. Do not put it in front of a solver; ``question`` is the blinded input."""
    raw = bundle / "raw"
    cache = {}
    events = {e["id"]: e for e in record["iterations"]}
    event = events.get(event_id)
    if event is None:
        raise ValueError("unknown event")
    answers = {
        role: [{"ref": ref, "value": _value(raw, ref, cache)} for ref in refs]
        for role, refs in event["evidence"].items()
    }
    out = {
        "view": "uroboros-outcome/1",
        "event": event_id,
        "scope": event["scope"],
        "kind": event["kind"],
        "successor": event["successor"],
        "answers": answers,
    }
    if event["kind"] == "project_design":
        scopes = {Path(r["artifact"]).parent.as_posix() for r in event["evidence"].get("calls", [])}
        out["design_calls"] = [e["id"] for e in events.values() if e["kind"] == "design_call" and e["scope"] in scopes]
    grade = record["case"].get("evaluation")
    if grade and record["format"] == "uroboros-run-record-v3":
        # The packer verifies the grade's case declaration, including subject
        # bytes. Never attach a grade by adjacency or by equal contents at
        # another path. An entering source does not make this a grade of the act.
        subjects = {
            ref["artifact"]: grade["subjects"][ref["artifact"]]
            for role in ("candidate_source", "selected_source", "entering_source")
            for ref in event["evidence"].get(role, [])
            if ref["artifact"] in grade["subjects"]
        }
        if subjects:
            receipt = {"artifact": grade["receipt"]}
            out["independent_evaluation"] = {
                "ref": receipt, "value": _read(raw, receipt, cache),
                "checker": {"artifact": grade["checker"]}, "matched_subjects": subjects,
            }
    return out
