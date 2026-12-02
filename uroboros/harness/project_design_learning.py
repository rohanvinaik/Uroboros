"""Compare two ready project designs at bounded public input points.

compare(parent, candidate, entry, memory, *, budget, alternatives, unavailable)
reports named caller changes and evaluates confirmed project definitions
through the teaching sandbox. Optional alternatives name earlier eligible
designs; unavailable records older hypotheses that cannot enter the family.
Existing retained points cost no new question. New questions maximize typed
outcome pair separation at accessible points in the surviving family. Only
the parent's exact premise decider may exclude an alternative. The receipt
concerns design definitions at named inputs and grants no code certification.
On restore, an unavailable teaching measurement remains historical. Fresh
measurements verify the observed rows. A new parent re-adjudicates saved
outcomes under its own premises before using them for eligibility or feedback.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import json
from pathlib import Path

from . import (
    contract,
    detective,
    learning,
    learning_questions,
    premises,
    repair,
    teaching,
)

MAX_POINTS = 16
MAX_FEEDBACK_WITNESSES = 3
MAX_FEEDBACK_BYTES = 3072
_EXCLUDED = "project:design_contradicts_parent"


def _functions(unit):
    return {node["function"]: (qualname, node) for qualname, kind, node, _ in contract.elements(unit)
            if kind == "function"}


def _graph(unit):
    return {caller.rsplit(".", 1)[-1]: children for caller, children in contract.callees(unit).items()}


def _shape(node, children):
    return {
        "premises": {key: value for key, value in node["premises"].items() if key not in {"authored", "confirmation"}},
        "signature": ast.unparse(premises.parameters(node)),
        "domain": node.get("domain"),
        "calls": children,
    }


def _reachable(graph, name):
    seen = set()
    pending = list(graph.get(name, []))
    while pending:
        child = pending.pop()
        if child not in seen:
            seen.add(child)
            pending.extend(graph.get(child, []))
    return seen


def _changes(parent, candidate):
    before, after = _functions(parent), _functions(candidate)
    old, new = _graph(parent), _graph(candidate)
    common = before.keys() & after.keys()
    changed = {name for name in common if not _same(_shape(before[name][1], old.get(name, [])),
                                                     _shape(after[name][1], new.get(name, [])))}
    changed |= before.keys() ^ after.keys()
    return [
        {"function": name, "status": "new" if name not in before else "removed" if name not in after
         else "changed" if name in changed else "impacted" if affected else "unchanged",
         "changed_dependencies": sorted(affected)}
        for name in sorted(before.keys() | after.keys())
        for affected in [(_reachable(old, name) | _reachable(new, name)) & changed]
    ]


def _same(first, second):
    return repair.candidate_key(first) == repair.candidate_key(second)


def _literal_argument(text, node):
    call = learning_questions._literal_call(text, node)
    if call is None:
        return None
    try:
        value, = premises.bound(call, premises.parameters(node)).values()
    except (*premises._UNEVALUABLE, ValueError):
        return None
    return value if type(value) is str else None


def _points(memory, unit, entry, node, alternatives, *, novel):
    mapped = {_literal_argument(call, node) for call in learning.points(memory, unit, entry)} - {None}
    if not novel:
        return [(arg, "retained") for arg in sorted(mapped)]
    fresh = set()
    for row in (node, *alternatives):
        tree = ast.parse(row["intent_test"]["source"])
        fresh.update(_literal_argument(ast.unparse(call), row) for call in ast.walk(tree) if isinstance(call, ast.Call))
    return [(arg, "retained") for arg in sorted(mapped)] + [
        (arg, "intent_test") for arg in sorted(fresh - mapped - {None})
    ]


def _observe(unit, qualname, arguments):
    compiled, node = teaching._ready(unit, qualname)
    if isinstance(compiled, str):
        return {arg: {"status": compiled} for arg in arguments}
    parameter, = compiled["inputs"]
    available = {arg: {parameter: arg} for arg in arguments if teaching._inside(compiled, node, {parameter: arg})}
    observed = {arg: {"status": "outside_domain"} for arg in arguments if arg not in available}
    task = teaching._task(unit, compiled)
    code, replies = teaching._evaluate(task, [teaching._call(compiled, env) for env in available.values()])
    if code != "ok":
        observed.update({arg: {"status": "teaching:" + code} for arg in available})
        return observed
    for arg, reply in zip(available, replies, strict=True):
        said = teaching._classify(task, reply)
        if said["kind"] in {"defines", "refuses", "rule"}:
            value = {"raises": said["raises"]} if "raises" in said else {"returns": said["value"]}
            observed[arg] = {"status": "observed", "outcome": value, "premise": said["by"]}
        else:
            observed[arg] = {"status": said["kind"]}
    return observed


def _record(entry, point, design):
    return {"id": design, "call": f"{entry}({point['argument']!r})",
            "observed": point["alternatives"][design]["outcome"]}


def _judge(unit, qualname, entry, point, designs):
    records = [_record(entry, point, design) for design in sorted(designs)
               if point["alternatives"][design]["status"] == "observed"]
    if not records:
        return {}
    check, judgments = premises.decide_records(unit, qualname, records)
    point.update(check=check, judgments=judgments)
    return {record["id"]: {"call": record["call"], "candidate": record["observed"], "judgment": judgments[record["id"]]}
            for record in records if check == "checked" and judgments.get(record["id"], {}).get("verdict", "").startswith("contradicts:")}


def _separated_pairs(point, designs):
    measured = [point["parent"], *(point["alternatives"][name] for name in sorted(designs))]
    keys = [repair.candidate_key(row["outcome"]) for row in measured if row["status"] == "observed"]
    counts = {key: keys.count(key) for key in set(keys)}
    return (len(keys) ** 2 - sum(count ** 2 for count in counts.values())) // 2


def _reobserve(unit, qualname, arguments, historical):
    failures = {argument: row for argument, row in historical.items()
                if isinstance(row, dict) and set(row) == {"status"}
                and isinstance(row["status"], str) and row["status"].startswith("teaching:")}
    observed = _observe(unit, qualname, [argument for argument in arguments if argument not in failures])
    return {**observed, **failures}


def compare(parent, candidate, entry, memory, *, budget, alternatives=None, unavailable=None, historical=None):
    """Return the bounded comparison receipt and updated standard learning ledger."""
    ledger = learning.validate(memory)
    before, old_node = _functions(parent)[entry]
    designs = {**(alternatives or {}), "candidate": candidate}
    targets = {label: _functions(unit)[entry] for label, unit in designs.items()}
    origins = {label: contract.contract_digest(unit) for label, unit in designs.items()}
    live = set(designs)
    receipt = {
        "code": "project:design_no_distinction", "questions_used": 0, "question_budget": budget,
        "parent": contract.contract_digest(parent), "candidate": origins["candidate"],
        "callers": _changes(parent, candidate), "points": [], "witness": None, "retained_rule": None,
        "questions": [], "family": {"authority": contract.contract_digest(parent), "start": origins,
                                     "unavailable": unavailable or {}, "ruled_out": {}, "after": sorted(live),
                                     "tested": {label: 0 for label in sorted(live)}},
    }
    if (historical is not None and historical.get("code") == "project:design_sandbox_unavailable"
            or detective.sandbox_state() != "sandboxed"):
        return {**receipt, "code": "project:design_sandbox_unavailable"}, ledger
    inventory = _points(ledger, parent, before, old_node, [node for _, node in targets.values()], novel=bool(budget))
    receipt["available_points"] = len(inventory)
    if not inventory:
        return {**receipt, "code": "project:design_no_points"}, ledger
    arguments = [argument for argument, _ in inventory[:MAX_POINTS]]
    previous = (historical or {}).get("points", [])
    old = _reobserve(parent, before, arguments, {row["argument"]: row["parent"] for row in previous})
    observations = {
        label: _reobserve(unit, targets[label][0], arguments,
                          {row["argument"]: row["alternatives"].get(label) for row in previous})
        for label, unit in designs.items()
    }
    for index, (arg, origin) in enumerate(inventory[:MAX_POINTS]):
        measured = {label: outcome[arg] for label, outcome in observations.items()}
        comparable = old[arg]["status"] == measured["candidate"]["status"] == "observed"
        differs = comparable and not _same(old[arg]["outcome"], measured["candidate"]["outcome"])
        receipt["points"].append({"index": index, "argument": arg, "origin": origin,
                                  "parent": old[arg], "candidate": measured["candidate"], "alternatives": measured,
                                  "status": "separates" if differs else "same_outcome" if comparable else "unknown"})
    ruled_out = receipt["family"]["ruled_out"]
    for point in receipt["points"]:
        if point["origin"] == "retained" and _separated_pairs(point, live):
            exclusions = _judge(parent, before, entry, point, live)
            ruled_out.update(exclusions)
            live.difference_update(exclusions)
    pending = [point for point in receipt["points"] if point["origin"] == "intent_test"]
    for _ in range(budget):
        if not live or not pending:
            break
        point = max(pending, key=lambda item: _separated_pairs(item, live))
        separated = _separated_pairs(point, live)
        if not separated:
            break
        pending.remove(point)
        exclusions = _judge(parent, before, entry, point, live)
        ruled_out.update(exclusions)
        live.difference_update(exclusions)
        question = {"point": point["index"], "separated_pairs": separated, "ruled_out": sorted(exclusions), "retained_rule": None}
        retained = []
        for label in sorted(exclusions):
            evidence = learning.retain(ledger, parent, before, _record(entry, point, label),
                                       origin={"kind": "project_design_question", "candidate": origins[label]})
            ledger = evidence["memory"]
            if evidence.get("rule"):
                retained.append(evidence["rule"])
        if retained:
            question["retained_rule"] = retained[0]
            receipt["retained_rule"] = receipt["retained_rule"] or retained[0]
        if len(retained) > 1:
            question["retained_rules"] = retained
        receipt["questions"].append(question)
    receipt["questions_used"] = len(receipt["questions"])
    receipt["family"]["after"] = sorted(live)
    receipt["family"]["tested"] = {label: sum(point["alternatives"][label]["status"] == "observed"
                                                for point in receipt["points"]) for label in sorted(designs)}
    if "candidate" in ruled_out:
        receipt.update(code=_EXCLUDED, witness=ruled_out["candidate"])
    elif (any(_separated_pairs(point, live) or point["parent"]["status"] != "observed" for point in receipt["points"])
            or any(receipt["family"]["tested"][label] < len(arguments) for label in live) or len(inventory) > MAX_POINTS):
        receipt["code"] = "project:design_comparison_unresolved"
    return receipt, ledger


def _measured_point(receipt, design, argument, witness):
    for point in receipt["points"]:
        observed = point["alternatives"].get(design, {})
        if (point["argument"] == argument and point.get("check") == "checked"
                and observed.get("status") == "observed" and _same(observed.get("outcome"), witness["candidate"])
                and _same(point.get("judgments", {}).get(design), witness["judgment"])):
            return point
    return None


def revalidate(parent, entry, receipt, label):
    """Adjudicate available historical outcomes against the active contract."""
    qualname, _ = _functions(parent)[entry]
    points = [point for point in receipt["points"]
              if point["alternatives"].get(label, {}).get("status") == "observed"]
    records = [{**_record(entry, point, label), "id": str(point["index"])} for point in points]
    check, judgments = premises.decide_records(parent, qualname, records)
    return {"check": check,
            "judgments": [{**row, "judgment": judgments[row["id"]]} for row in records if check == "checked"]}


def feedback(parent, entry, memory, history):
    """Project bounded historical exclusions for compatible confirmed parent points."""
    qualname, node = _functions(parent)[entry]
    authority = contract.contract_digest(parent)
    mapped = {}
    ledger = learning.validate(memory)
    origins = {rule["id"]: rule["origin"].get("candidate") for rule in ledger["rules"]
               if isinstance(rule["origin"], dict)}
    for row in learning._mapped(ledger, parent, qualname):
        argument = _literal_argument(row["call"], node)
        if argument is not None:
            mapped.setdefault(argument, []).append(row["rule"])
    if not mapped:
        return None
    result = {
        "standing": "historical_checks",
        "task": "These earlier observations rule out only the named historical designs at the stated points. "
                "Use them to avoid repeating a witnessed failure. Missing or unresolved observations supplied no "
                "exclusion. Every new proposal still needs its own checks against the confirmed parent.",
        "witnesses": [],
    }
    seen = set()
    for report in reversed(history):
        receipt = report.get("design_learning") or {}
        family = receipt.get("family") or {}
        ruled_out = family.get("ruled_out") or {}
        if receipt.get("parent") != family.get("authority"):
            continue
        for design, witness in sorted(ruled_out.items()):
            if design == "candidate":
                continue
            candidate = family["start"].get(design)
            argument = _literal_argument(witness["call"], node)
            rules = mapped.get(argument)
            if not candidate or not rules or not witness["judgment"]["verdict"].startswith("contradicts:"):
                continue
            point = _measured_point(receipt, design, argument, witness)
            key = (design, candidate, argument)
            if point is None or key in seen:
                continue
            fresh = revalidate(parent, entry, receipt, design)
            current = next((row["judgment"] for row in fresh["judgments"]
                            if row["id"] == str(point["index"])), {})
            if not current.get("verdict", "").startswith("contradicts:"):
                continue
            retained = next((rule for rule in rules if origins.get(rule) == candidate), rules[0])
            row = {"parent": receipt["parent"], "design": design, "candidate": candidate, "retained_rule": retained,
                   "call": witness["call"], "parent_observation": point["parent"],
                   "observed": witness["candidate"], "judgment": witness["judgment"]}
            if receipt["parent"] != authority:
                row.update(current_authority=authority, current_judgment=current)
            proposed = {**result, "witnesses": [*result["witnesses"], row]}
            if len(repair.candidate_key(proposed).encode()) > MAX_FEEDBACK_BYTES:
                continue
            result = proposed
            seen.add(key)
            if len(result["witnesses"]) == MAX_FEEDBACK_WITNESSES:
                return result
    return result if result["witnesses"] else None


def transfer(previous, compared, destination, entry):
    """Recheck newly learned contradictions under a successor's authority."""
    known = {rule["id"] for rule in previous["rules"]}
    records = [{**rule["record"], "id": rule["id"]} for rule in compared["rules"] if rule["id"] not in known]
    if not records:
        return previous, None
    qualname, _ = _functions(destination)[entry]
    check, judgments = premises.decide_records(destination, qualname, records)
    warranted = [row["id"] for row in records if check == "checked"
                 and judgments[row["id"]]["verdict"].startswith("contradicts:")]
    supported = known | set(warranted)
    ledger = {**compared, "rules": [rule for rule in compared["rules"] if rule["id"] in supported]}
    return ledger, {"authority": contract.contract_digest(destination), "check": check,
                    "judgments": judgments, "retained_rules": warranted}

def _changed(changes, entry):
    """Return the bounded helper family implicated by the checked public difference."""
    rows = {row["function"]: row for row in changes}
    changed = [name for name, row in rows.items() if row["status"] == "changed"]
    if not 1 <= len(changed) <= 3 or any(row["status"] in {"new", "removed"} for row in rows.values()):
        return None
    row = rows.get(entry)
    if entry in changed or row is None or row["status"] != "impacted" or row["changed_dependencies"] != changed:
        return None
    return changed

def _direct(translation):
    """Return the ordinary admitted translation call that produced this proposal."""
    calls = [call for call in translation.get("calls", []) if call.get("operation") == "project_translation"]
    if len(calls) != 1 or translation.get("partition_constraint") or "partition_revision" in translation:
        return None
    call = calls[0]
    choice = call.get("value")
    if (call.get("outcome") != "admitted" or not isinstance(choice, dict) or not _same(choice, translation.get("proposal"))
            or choice.get("outcome") != "composed"
            or not contract._identity_ok(call.get("identity")) or call["identity"]["kind"] != "model"
            or hashlib.sha256(repair.candidate_key(choice).encode()).hexdigest() != translation.get("identity")):
        return None
    return call

def _transition(parent, entry, memory, history, root):
    if not history or root is None or history[-1].get("code") != "project:design_contradicts_parent":
        return None
    report, authority = history[-1], contract.contract_digest(parent)
    receipt = report.get("design_learning") or {}
    family = receipt.get("family") or {}
    witness = (family.get("ruled_out") or {}).get("candidate")
    if (not witness or receipt.get("code") != report["code"] or receipt.get("witness") != witness
            or receipt.get("parent") != authority or family.get("authority") != authority
            or [row.get("detail") for row in report.get("residuals") or []] != [witness]
            or not witness["judgment"]["verdict"].startswith("contradicts:")):
        return None
    folder = Path(root) / f"design_{len(history) - 1:02d}"
    candidate = json.loads((folder / "contract.json").read_text())
    digest = contract.contract_digest(candidate)
    if digest != receipt.get("candidate") or digest != family["start"].get("candidate"):
        return None
    qualname, node = _functions(parent)[entry]
    argument = _literal_argument(witness["call"], node)
    point = None if argument is None else _measured_point(receipt, "candidate", argument, witness)
    seen = point["parent"] if point else {}
    if seen.get("status") != "observed" or "outcome" not in seen or _same(seen["outcome"], witness["candidate"]):
        return None
    rules = [row["rule"] for row in learning._mapped(learning.validate(memory), parent, qualname)
             if _literal_argument(row["call"], node) == argument]
    changes = _changes(parent, candidate)
    targets, call = _changed(changes, entry), _direct(report.get("translation") or {})
    if not rules or targets is None or call is None or receipt["callers"] != changes:
        return None
    choice, translation = call["value"], report["translation"]
    names = [choice["public"]["name"], *(row["name"] for row in choice["helpers"])]
    helpers = [row for row in choice["helpers"] if row["name"] in targets]
    if (choice["public"]["name"] != entry or len(set(names)) != len(names)
            or len(helpers) != len(targets)
            or any("behavior" not in row or "return_type" not in row for row in helpers)):
        return None
    scope = {"target": targets[0]} if len(targets) == 1 else {"targets": targets}
    question = {
        "parent": authority, "candidate": digest, "proposal": translation["identity"],
        "input": witness["call"], "observed": {"parent": seen["outcome"], "candidate": witness["candidate"]},
        "judgment": witness["judgment"], "retained_rule": rules[0],
        **scope, "choice": choice["outcome"], "author": call["identity"],
    }
    if len(targets) > 1:
        question.update(cause="unattributed", helper_behaviors={row["name"]: row["behavior"] for row in helpers})
    return {**scope, "proposal": copy.deepcopy(choice), "question": question}

def revision(parent, entry, memory, history, *, root=None):
    """Turn the latest checked direct exclusion into one scoped design question, or None when unsupported or stale."""
    try:
        return _transition(parent, entry, memory, history, root)
    except (KeyError, TypeError, AttributeError, IndexError, ValueError, OSError):
        return None
