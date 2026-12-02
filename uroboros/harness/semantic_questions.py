"""Plan finite semantic questions without running an observer or a writer.

``plan(seated, family, epoch, limits=None)`` compares exact output membership
under the same authored probe bindings. The epoch's ``asked`` list prevents
reissuing a probe; it is not an answer and cannot exclude a rival. Limits are
``probes`` (default 32) and the evaluator's ``assignments`` and ``steps``.
Comparisons record known membership differences in ``differs`` and the
subset actionable in the authored mode in ``separates``. The minimum cover
over the remaining measured plans counts only the latter. The receiver adapter
can pass ``receiver={source, observer, repair}``: the same comparisons reduce
checked public outcomes for that exact source, and repair-time selection uses
only attested prefix faults/prediction links and marginal live separations.
This source evidence never modifies the seated target. Public consumers can
request target membership receipts and infeasible rival standings separately
from the usual question actions.
"""

from __future__ import annotations

from copy import deepcopy
from itertools import combinations

from ..semantics import relational_contract, relational_eval
from . import semantic_epoch, state_contract
from .receiver_specification import _cover
from .semantic_contract import _attested, _digest, _in_domain, _wire

_DEFAULT_PROBES = 32
_COVER_BUDGET = 20_000
_FAMILY_CODES = ("semantic_variants:ready", "semantic_variants:bounded")
_EVAL_KEYS = {"assignments", "steps"}


def _finding(code, **details):
    return {"code": f"semantic_questions:{code}", **details}


def _result(basis=None):
    return {
        "code": "semantic_questions:invalid",
        "basis": basis,
        "comparisons": [],
        "selected": None,
        "coverage": {"standing": "unknown", "size": None, "chosen": []},
        "residuals": [],
    }


def _invalid(result, reason):
    result["residuals"].append(_finding(reason))
    return result


def _epoch_problem(epoch, seated):
    if epoch is None:
        return None
    if type(epoch) is not dict:
        return "invalid_epoch"
    if "basis" in epoch and epoch["basis"] != seated["basis"]:
        return "incompatible_basis"
    asked = epoch.get("asked")
    if (
        type(asked) is not list
        or not all(type(probe) is str for probe in asked)
        or len(set(asked)) != len(asked)
    ):
        return "invalid_epoch"
    if set(asked) - {probe["id"] for probe in seated["probes"]}:
        return "invalid_epoch"
    return None


def _family_problem(family, target):
    if type(family) is not dict:
        return "invalid_family"
    if family.get("basis") != target["basis"]:
        return "incompatible_basis"
    if (
        family.get("code") not in _FAMILY_CODES
        or type(family.get("variants")) is not list
        or type(family.get("residuals")) is not list
        or any(
            type(item) is not dict or type(item.get("code")) is not str
            for item in family["residuals"]
        )
    ):
        return "invalid_family"
    seen = set()
    for variant in family["variants"]:
        if (
            type(variant) is not dict
            or type(variant.get("id")) is not str
            or not variant["id"]
        ):
            return "invalid_family"
        contract = variant.get("contract")
        if (
            type(contract) is not dict
            or contract.get("code") != "semantic_contract:ready"
            or type(contract.get("basis")) is not str
            or variant["id"] in seen
        ):
            return "invalid_family"
        seen.add(variant["id"])
    return None


def _probe_fact_id(contract):
    document = contract.get("contract")
    obligations = document.get("obligations") if type(document) is dict else None
    # Leave malformed contract receipts for the evaluator to reject.
    used = set()
    if type(obligations) is list:
        used = {
            item["id"]
            for item in obligations
            if type(item) is dict and type(item.get("id")) is str
        }
    index = 0
    while (name := f"semantic_questions:probe:{index}") in used:
        index += 1
    return name


def _membership(contract, probe, domain, limits, residuals, *, public=False, reads=None, **reading):
    """Use both signs of exact equality, not the forced bindings of one witness."""
    facts = [
        {
            "id": _probe_fact_id(contract),
            "basis": contract["basis"],
            "bindings": probe["bind"],
        }
    ]
    signs = []
    bounded = False
    for literal in domain:
        query = {"op": "eq", "args": [{"ref": probe["output"]}, {"literal": literal}]}
        result = relational_eval.evaluate(contract, facts, query, limits)
        code = result["code"]
        if reads is not None:
            reads.append({"value": literal, "query": query, "facts": facts, **result})
        if public and code == "semantic_eval:inconsistent":
            residuals.append(_finding("infeasible_prediction", probe=probe["id"],
                                      support=result["support"], **reading))
            return [False] * len(domain), bounded
        if code in ("semantic_eval:entailed", "semantic_eval:open"):
            # Entailed has a feasible positive side and open has both sides.
            signs.append(True)
        elif code == "semantic_eval:refuted":
            signs.append(False)
        else:
            signs.append(None)
            bounded |= code == "semantic_eval:bounded"
            residuals.append(
                _finding(
                    "insufficient_evidence",
                    probe=probe["id"],
                    value=literal,
                    reason=code,
                    **reading,
                )
            )
    return signs, bounded


def _allowed(domain, signs):
    return (
        None
        if None in signs
        else [value for value, sign in zip(domain, signs, strict=True) if sign]
    )


def _separator(domain, target, rival):
    for value, left, right in zip(domain, target, rival, strict=True):
        if left is not None and right is not None and left != right:
            return {"value": value, "target_allows": left, "rival_allows": right}
    return None


def _singleton(values):
    return values is not None and len(values) == 1


def _compare(target, variants, probe, limits, residuals, *, public=False):
    domain = target["contract"]["roles"][probe["output"]]["domain"]
    reads = [] if public and probe["mode"] in {"call", "project", "receiver"} else None
    target_signs, bounded = _membership(
        target, probe, domain, limits, residuals, public=public, reads=reads, reading="target"
    )
    allowed_target = _allowed(domain, target_signs)
    # Use membership at the same domain index, not Python literal equality.
    expected_index = target_signs.index(True) if _singleton(allowed_target) else None
    row = {
        "probe": probe["id"],
        "target": allowed_target,
        "rivals": {},
        "differs": [],
        "separates": [],
        "witnesses": {},
    }
    if reads is not None:
        row["target_evidence"] = reads
    for variant in variants:
        identity = variant["id"]
        signs, capped = _membership(
            variant["contract"], probe, domain, limits, residuals, public=public, variant=identity
        )
        bounded |= capped
        allowed_rival = _allowed(domain, signs)
        row["rivals"][identity] = allowed_rival
        if public and (allowed_target == [] or allowed_rival == []):
            continue
        witness = _separator(domain, target_signs, signs)
        if witness is None:
            continue
        row["differs"].append(identity)
        row["witnesses"][identity] = witness
        # An executable return only distinguishes readings if the rival rules
        # out the required return. Other contrasts need an authored intent probe.
        if probe["mode"] == "intent" or (
            expected_index is not None
            and allowed_rival is not None
            and signs[expected_index] is False
        ):
            row["separates"].append(identity)
        else:
            residuals.append(
                _finding("intent_probe_required", probe=probe["id"], variant=identity)
            )
    return row, bounded


def _coverage(comparisons):
    rows = {row["probe"]: set(row["separates"]) for row in comparisons}
    known = set().union(*rows.values())
    cover = _cover(rows, known, rows, _COVER_BUDGET)
    return known, {
        "standing": cover["standing"],
        "size": cover["sigma"],
        "chosen": cover["chosen_histories"],
        "scope": "known_separations",
        "unit": "probe",
        "lower": cover["lower"],
        "upper": cover["upper"],
    }


def finite_trial_order(trials):
    """Rank compiled public trials by their known separation at one channel.

    The caller supplies eligible trials in evidential preference order. Each
    trial contains a target outcome and compiler-derived alternatives for
    that same call prefix. A missing prediction has no comparison standing.
    """
    comparisons = []
    for name, trial in trials.items():
        target = trial["target"]
        rivals = trial["rivals"]
        separates = [
            variant for variant, outcome in rivals.items()
            if target is not None and outcome is not None
            and not relational_contract.same_outcome(target, outcome)
        ]
        comparisons.append({"probe": name, "target": target, "rivals": rivals, "separates": separates})
    _, coverage = _coverage(comparisons)
    ordered = sorted(comparisons, key=lambda row: -len(row["separates"]))
    return {"comparisons": comparisons, "coverage": coverage, "ordered": [row["probe"] for row in ordered]}


def _selected(probe, comparison, basis):
    selected = deepcopy(probe)
    if _singleton(comparison["target"]):
        selected["expected"] = comparison["target"][0]
    selected["separates"] = list(comparison["separates"])
    selected["basis"] = basis
    return selected


def execution_keys(history, point):
    """Exact constructor and ordered public prefix, independent of judgment labels."""
    construct = history.get("construct", {})
    prefix = [(construct.get("args", []), construct.get("kwargs", {}))]
    # Keep map insertion order and the JSON type tags, recursively.
    keys = [_digest(["receiver.construct/1", list(prefix[0])])]
    capture = set()
    for step in history["steps"][: point + 1]:
        projection = state_contract.check_projection(step, capture)
        action = state_contract.check_handle_step(step, capture, normalized=True)
        if action is not None:
            step = action
        call = [step["method"], step.get("args", []), step.get("kwargs", {}), step.get("capture")]
        event = {key: step[key] for key in ("event",) if key in step}
        if projection is not None:
            event["projection"] = projection
        if event:
            call.append(event)
        prefix.append(call)
        keys.append(_digest(["receiver.prefix/1", [list(prefix[0]), *prefix[1:]]]))
    return keys


def _public_points(epoch, seated, source, observer):
    points = {}
    for row in semantic_epoch.checked_public(epoch, seated, source, observer):
        points.setdefault(row["key"], []).append(row)
    return points


def _observation(rows, *, native=False):
    """Read a complete outcome or consistent outer-kind evidence for one exact call."""
    identity = relational_contract._structural_key if native else _wire
    values = {identity(row["outcome"]): row["outcome"] for row in rows if "outcome" in row}
    kinds = {row["return_kind"] for row in rows if "return_kind" in row}
    interrupted = any(row["standing"] == "interrupted" for row in rows)
    if len(values) > 1 or len(kinds) > 1 or (interrupted and (values or kinds)):
        return "ambiguous", None
    if values:
        outcome = next(iter(values.values()))
        if any(state_contract.return_kind_refutes(kind, outcome) for kind in kinds):
            return "ambiguous", None
        return "observed", outcome
    if kinds:
        return "return_kind", next(iter(kinds))
    for standing in ("interrupted", "unavailable", "unreached"):
        if any(row["standing"] == standing for row in rows):
            return standing, None
    return "unmatched_execution", None


def _reachability(execution, keys, points):
    """Assess the lowered prefix, not whether another history judged it correct.

    The observer continues past any judged call, even on a wrong return or
    a raised exception. Without a judgment it stops on a raise. Handle and
    constructor interruptions stop independently of expectations.
    """
    reached, blocked, unknown = [], [], []
    steps = execution["history"]["steps"][:execution["point"]]
    for key, step in zip(keys[:-1], [None, *steps], strict=True):
        rows = points.get(key, [])
        standing, outcome = _observation(rows)
        if step is None and any(row["standing"] == "passed" for row in rows):
            standing = "ambiguous" if standing == "interrupted" else "observed"
        if (step is not None and "capture" in step and "expect" not in step and standing == "unmatched_execution"
                and any(row["standing"] == "unjudged" for row in rows)):
            standing = "observed"
        if standing in {"observed", "return_kind"}:
            if standing == "observed" and outcome is not None and "raises" in outcome and "expect" not in step:
                blocked.append({"key": key, "reason": "raise_without_expectation",
                                "rows": rows})
                break
            reached.append(key)
        elif standing == "interrupted":
            # An unjudged call may stop on a raise even if the selected probe
            # judges that call. With a judgment it will continue; the old
            # interruption alone cannot tell us what checked result to reuse.
            if step is not None and "method" in step and step["method"] != state_contract.HANDLE_ACTION and "expect" in step:
                unknown.append({"key": key, "reason": "judgment_changed", "rows": rows})
            else:
                blocked.append({"key": key, "reason": "interrupted", "rows": rows})
                break
        else:
            unknown.append({"key": key, "reason": standing, "rows": rows})
    return reached, blocked, unknown


def _blocked_question(probe, block, source, observer, epoch, distinctions):
    return {"probe": probe["id"], **block, "source": source, "observer": observer,
            "after": epoch["history"][-1]["digest"], "distinctions": distinctions}


def _matched_normative_prefix(execution, keys, points, terminal):
    """Find an executed terminal whose stated premises held on the same receiver."""
    executions = None
    for key, step in zip(keys[1:-1], execution["history"]["steps"][:execution["point"]], strict=True):
        if "expect" not in step:
            continue
        matches = {
            (row["transition"], row["row"].rpartition(":")[0]) for row in points.get(key, ())
            if "outcome" in row and state_contract.outcome_verdict(row["outcome"], step["expect"]) == "passed"
        }
        executions = matches if executions is None else executions & matches
    if executions is None:
        return terminal
    return [row for row in terminal if (row["transition"], row["row"].rpartition(":")[0]) in executions]


def _receiver_residual(seated, variants, probes, comparisons, points, source, observer, *, normative_prefix=False):
    from .receiver_semantic import expected_outcome

    roles = seated["validated"]["contract"]["roles"]
    standings = {v["id"]: {"supports": [], "exclusions": []} for v in variants}
    checked, blockers, grounds = [], [], {}
    runtime_target = {"supports": [], "exclusions": []}
    for probe, prediction in zip(probes, comparisons, strict=True):
        if probe["mode"] != "receiver":
            continue
        pid, execution = probe["id"], probe["execution"]
        keys = execution_keys(execution["history"], execution["point"])
        rows = points.get(keys[-1], [])
        eligible = _matched_normative_prefix(execution, keys, points, rows) if normative_prefix else rows
        role = roles[probe["output"]]
        typed_outcome = role["sort"] == relational_contract.OUTCOME_SORT
        standing, outcome = _observation(eligible, native=typed_outcome)
        if rows and not eligible:
            standing = "unmatched_normative_prefix"
        prefix_faults = [
            row for key in keys[1:-1] for row in points.get(key, [])
            if row["standing"] == "contradicted" and (
                "outcome" in row and _observation(points[key])[0] == "observed"
                or state_contract.return_kind_refutes(row.get("return_kind"), row.get("expected"))
                and _observation(points[key])[0] in {"observed", "return_kind"}
            )
        ]
        reached, blocked, unknown = _reachability(execution, keys, points)
        reachability = {"reached": reached, "blocked": blocked, "unknown": unknown}
        grounds[pid] = {"key": keys[-1], "prefix_faults": prefix_faults,
                        "reachability": reachability, "keys": keys}
        support = {"probe": pid, "key": keys[-1], "rows": rows,
                   "execution_prerequisites": reachability}
        if blocked:
            standing = "blocked_prerequisite"
        step = execution["history"]["steps"][execution["point"]]
        channel = state_contract.outcome_channel(step)
        if standing == "observed" and not typed_outcome and channel not in outcome:
            standing = "unsupported_outcome_channel"
        if standing == "observed":
            value = outcome if typed_outcome else outcome[channel]
            if not _in_domain(value, role):
                standing = "outside_output_domain"
        if standing not in {"observed", "return_kind"}:
            blockers.append({**support, "reason": standing})
            continue
        partial = standing == "return_kind"
        outcome_key = relational_contract._structural_key if typed_outcome else _wire
        observed = None if partial else outcome_key(value)
        match = {"probe": pid, "key": keys[-1], ("return_kind" if partial else "outcome"): outcome, "rows": eligible,
                 "prefix_faults": prefix_faults, "consistent": [], "refuted": [], "unknown": []}
        for identity, forecast in [(None, prediction["target"]), *prediction["rivals"].items()]:
            subject = runtime_target if identity is None else standings[identity]
            if forecast is None:
                match["unknown"].append(identity)
            elif partial:
                if forecast and all(state_contract.return_kind_refutes(outcome, expected_outcome(step, value))
                                    for value in forecast):
                    match["refuted"].append(identity)
                    subject["exclusions"].append(pid)
                else:
                    match["unknown"].append(identity)
            elif any(outcome_key(value) == observed for value in forecast):
                match["consistent"].append(identity)
                subject["supports"].append(pid)
            else:
                match["refuted"].append(identity)
                subject["exclusions"].append(pid)
        checked.append(match)
    excluded = {key for key, row in standings.items() if row["exclusions"]}
    # An exclusion of a whole declared alternative removes its predictions at
    # other covered probes; it does not assert the outcome of any such probe.
    propagated = {
        key: {"from": standings[key]["exclusions"], "covered": [
            row["probe"] for row in comparisons if key in row["differs"]
            and row["probe"] not in standings[key]["exclusions"]
        ]} for key in standings if key in excluded
    }
    for row in (*standings.values(), runtime_target):
        row["standing"] = ("refuted" if row["exclusions"] else
                           "consistent_on_checked_points" if row["supports"] else "unclassified")
    live = [key for key in standings if key not in excluded]
    residual = {
        "basis": seated["basis"], "source": source, "observer": observer,
        "target": {"standing": "confirmed_reference", "source_fit": runtime_target},
        "direct": checked, "rivals": standings, "inferred_exclusions": propagated,
        "live": live, "blockers": blockers, "unrepresented_behavior": "open",
    }
    return residual, grounds


def _normative_steps(probe, expected):
    from .receiver_semantic import expected_outcome

    execution = probe["execution"]
    point = execution["point"]
    return [{"point": i, "expect": step["expect"]}
            for i, step in enumerate(execution["history"]["steps"][:point]) if "expect" in step
            ] + [{"point": point, "expect": expected_outcome(execution["history"]["steps"][point], expected)}]


def _already_checked(probe, prediction, grounds, points):
    if probe["mode"] != "receiver" or not _singleton(prediction["target"]):
        return False
    keys = grounds[probe["id"]]["keys"]
    same_execution = None
    for step in _normative_steps(probe, prediction["target"][0]):
        rows = points.get(keys[step["point"] + 1], [])
        if _observation(rows)[0] != "observed":
            return False
        checks = {(row["transition"], row["row"].rsplit(":", 1)[0]) for row in rows
                  if row["standing"] == "passed" and "expected" in row
                  and _wire(row["expected"]) == _wire(step["expect"])}
        same_execution = checks if same_execution is None else same_execution & checks
    return bool(same_execution)


def _marginal(probe, prediction, residual, grounds):
    """Only exact prefix faults or attested prediction links can seed inquiry."""
    if probe["mode"] != "receiver" or not _singleton(prediction["target"]):
        return None
    pid = probe["id"]
    context = grounds[pid]
    if any(row["key"] == context["key"] for row in residual["direct"]):
        return None
    if any(row["probe"] == pid and row["reason"] not in {"unmatched_execution", "blocked_prerequisite"}
           for row in residual["blockers"]):
        return None
    live = set(residual["live"])
    linked = [row for row in residual["direct"] if None in row["refuted"] and any(
        identity in live and identity in prediction["differs"] for identity in row["consistent"]
    )]
    if not (context["prefix_faults"] or linked or context["reachability"]["blocked"]):
        return None
    separates = [key for key in prediction["separates"] if key in live]
    forecasts = {key: {_wire(value) for value in forecast}
                 for key, forecast in prediction["rivals"].items()
                 if key in live and forecast}
    pairs = [[a, b] for a, b in combinations(forecasts, 2) if forecasts[a].isdisjoint(forecasts[b])]
    separated = [key for key in forecasts if key in separates or any(key in pair for pair in pairs)]
    if not separated:
        return None
    return {"by": context["prefix_faults"], "linked": [row["probe"] for row in linked],
            "distinctions": separated, "rival_pairs": pairs, "against_target": separates,
            "score": len(separates) + len(pairs),
            "execution_prerequisites": {
                **context["reachability"],
                "unknown": [row["key"] for row in context["reachability"]["unknown"]],
                "unknown_details": context["reachability"]["unknown"],
            },
            "normative_outcomes": _normative_steps(probe, prediction["target"][0])}


def plan(seated, family, epoch, limits=None, *, receiver=None, public=False):
    """Choose the remaining probe with greatest known coverage, in authored tie order."""
    if not _attested(seated):
        return _invalid(_result(), "invalid_seat")
    result = _result(seated["basis"])
    target = seated["validated"]
    problem = _family_problem(family, target) or _epoch_problem(epoch, seated)
    if problem:
        return _invalid(result, problem)
    limits = {} if limits is None else limits
    if (
        type(limits) is not dict
        or limits.keys() - (_EVAL_KEYS | {"probes"})
        or any(type(count) is not int or count < 0 for count in limits.values())
    ):
        return _invalid(result, "invalid_limits")

    residuals = result["residuals"]
    residuals.extend(deepcopy(family["residuals"]))
    bounded = family["code"] == "semantic_variants:bounded"
    asked = set(epoch["asked"]) if epoch is not None else set()
    available = [probe for probe in seated["probes"] if probe["id"] not in asked]
    cap = limits.get("probes", _DEFAULT_PROBES)
    catalog = seated["probes"] if receiver is not None else available
    if len(catalog) > cap:
        bounded = True
        residuals.append(_finding("probe_bound", available=len(catalog), limit=cap))
    evaluator_limits = {key: limits[key] for key in _EVAL_KEYS if key in limits}
    variants = family["variants"]
    comparisons = result["comparisons"]
    evidence_start = len(residuals)
    compared = available[:cap]
    if receiver is not None:
        # Include adopted and independently checked probes in the same bounded
        # prediction pass. Being asked is neither evidence nor a live distinction.
        compared = seated["probes"][:cap]
    predictions = {}
    for probe in compared:
        row, capped = _compare(target, variants, probe, evaluator_limits, residuals, public=public)
        predictions[probe["id"]] = row
        bounded |= capped
    available = [p for p in available if p["id"] in predictions]
    comparisons.extend(predictions[p["id"]] for p in available)
    if receiver is not None:
        source, observer = receiver["source"], receiver["observer"]
        try:
            points = _public_points(epoch, seated, source, observer)
        except (ValueError, TypeError, KeyError):
            return _invalid(result, "invalid_checked_history")
        residual, grounds = _receiver_residual(
            seated, variants, compared, list(predictions.values()), points, source, observer,
            normative_prefix=receiver.get("normative_prefix", False),
        )
        result["behavioral_residual"] = residual
        if receiver.get("repair"):
            relevant = [(probe, _marginal(probe, predictions[probe["id"]], residual, grounds))
                        for probe in available]
            relevant = [(probe, reason) for probe, reason in relevant if reason is not None]
            choices = [(probe, reason) for probe, reason in relevant
                       if not reason["execution_prerequisites"]["blocked"]]
            if choices:
                probe, reason = max(choices, key=lambda choice: choice[1]["score"])
                row = dict(predictions[probe["id"]], separates=reason["distinctions"])
                result["selected"] = _selected(probe, row, result["basis"])
                result["receiver_question"] = {
                    **reason, "source": source, "observer": observer,
                    "after": epoch["history"][-1]["digest"],
                }
            elif relevant:
                probe, reason = max(relevant, key=lambda choice: choice[1]["score"])
                block = reason["execution_prerequisites"]["blocked"][0]
                result["receiver_prerequisite"] = _blocked_question(
                    probe, block, source, observer, epoch, reason["distinctions"],
                )
                residuals.append(_finding("blocked_prerequisite", probe=probe["id"], key=block["key"]))
            else:
                residuals.append(_finding("no_relevant_live_separator"))
            result["coverage"]["scope"] = "marginal_source_distinctions"
            result["code"] = "semantic_questions:" + ("bounded" if bounded else "ready" if choices else "open")
            return result
        blocked_probes = [p for p in available if p["mode"] == "receiver"
                          and grounds[p["id"]]["reachability"]["blocked"]
                          and predictions[p["id"]]["separates"]]
        if blocked_probes:
            for probe in blocked_probes:
                block = grounds[probe["id"]]["reachability"]["blocked"][0]
                residuals.append(_finding("blocked_prerequisite", probe=probe["id"], key=block["key"]))
            blocked_ids = {probe["id"] for probe in blocked_probes}
            available = [p for p in available if p["id"] not in blocked_ids]
            comparisons[:] = [row for row in comparisons if row["probe"] not in blocked_ids]
            if not any(row["separates"] for row in comparisons):
                probe = blocked_probes[0]
                block = grounds[probe["id"]]["reachability"]["blocked"][0]
                result["receiver_prerequisite"] = _blocked_question(
                    probe, block, source, observer, epoch, predictions[probe["id"]]["separates"],
                )
        # A previously judged exact history can serve both warrants. Merely
        # observing the expected value at an unjudged point does not enroll it.
        reused = {probe["id"] for probe in available if _already_checked(
            probe, predictions[probe["id"]], grounds, points
        )}
        if reused:
            result["reused_checked_probes"] = [p["id"] for p in available if p["id"] in reused]
            available = [p for p in available if p["id"] not in reused]
            comparisons[:] = [row for row in comparisons if row["probe"] not in reused]
    insufficient = len(residuals) > evidence_start

    known, coverage = _coverage(comparisons)
    result["coverage"] = coverage
    if coverage["standing"] == "bounded":
        bounded = True
        residuals.append(
            _finding("cover_bound", lower=coverage["lower"], upper=coverage["upper"])
        )
    for variant in variants:
        if variant["id"] not in known:
            residuals.append(
                _finding(
                    "unseparated",
                    variant=variant["id"],
                    scope="remaining_measured_probes",
                )
            )
    if known:
        best = max(
            range(len(comparisons)), key=lambda i: len(comparisons[i]["separates"])
        )
        result["selected"] = _selected(
            available[best], comparisons[best], result["basis"]
        )
    elif "receiver_prerequisite" not in result and (not available or not (bounded or insufficient)):
        residuals.append(_finding("exhausted"))
    result["code"] = "semantic_questions:" + (
        "bounded" if bounded else "ready" if known else "open"
    )
    return result
