"""Render a checked receiver repair from its retained source and public observations.

The rendering carries the observed discrepancy and applicable protected
behavior into the actual writer request. Its incoming route owns edit scope.
Each runtime result concerns its exact source and public history. The
compiler checks construction, the observer measures the next candidate,
and the applicable obligations govern selection.
"""

import ast
import json
import re

from . import (
    interface_repair,
    interface_shape,
    interface_transition,
    receiver_repair_move,
    semantic_contract,
)

CHECKED_REPAIR = "receiver_checked_repair/1"
RUN_RELATIVE = "receiver_run_relative_traceback/1"
CHECKED_REALIZATION = "receiver_checked_realization/1"
COMPLETE_REQUEST = "receiver_complete_request/1"
REPAIR_FEEDBACK = "receiver_repair_feedback/1"
REALIZATION_HEADING = "Checked exclusions for the assembled Python module"
_FRAME = re.compile(r'^  File "([^"]+)", line [0-9]+, in ')
_CHANNELS = {"return", "raises", "projected"}


def reasoning_instruction(warrant):
    """Label issued findings by the exact source named by their checked claim."""
    claims = {claim["id"]: claim for claim in warrant["propagation"]["claims"]}
    findings = []
    for identity, finding in zip(warrant["finding_claims"], warrant["findings"], strict=True):
        if identity in warrant["selected"]["claims"]:
            subject = claims[identity]["subject"]
            role = "retained" if subject["source"] == warrant["source_sha256"] else "rejected"
            findings.append({"source_role": role, "subject": subject, "observation": finding})
    return (
        "Resolve the checked findings on the editable retained Python. Preserve all protected outcomes. "
        "The contract determines the public behavior.\n"
        + json.dumps({"protected": warrant["protected"], "findings": findings}, ensure_ascii=False)
    )


def exclusion_instruction(plan):
    """Show the whole edit forbidden by the compiler, with the two sources' own checks."""
    excluded = [item for item in plan["exclusions"] if "checked_realization" in item]
    if not excluded:
        return ""
    scope = plan["schema"].get("methods", plan["scope"])
    direction = (
        "Editable expression: " + plan["scope"][0] + ". The rest of the retained source is read-only."
        if plan["site"] is not None else
        "Editable method scope: " + ", ".join(scope) + ". Unopened source context is read-only."
    )
    text = [
        REALIZATION_HEADING,
        direction,
        (
            "The compiler forbids recreating each complete assembled edit below. A different whole-module AST "
            "may contain individual fragments when the contract and edit scope allow them."
        ),
    ]
    for item in excluded:
        realization = item["checked_realization"]
        text.extend([
            f"Editable retained source {item['source_sha256']}",
            f"Checked rejected source {item['rejected_source_sha256']}",
            f"Forbidden assembled AST {item['ast_sha256']}",
            "Checked comparison on the same public basis " + item["context"]["behavior_basis"],
            "Transition " + realization["transition"],
            "Changed checks " + json.dumps(realization["changed_checks"], ensure_ascii=False),
            "Complete rejected edit (canonical Python diff):\n" + realization["python_diff"],
        ])
    return "\n".join(text)


def with_exclusions(messages, plan):
    """Append the same checked projection after each reply-form-specific message."""
    if plan is None or not (text := exclusion_instruction(plan)):
        return messages
    messages[-1]["content"] += "\n\n" + text
    return messages


def relative_traceback(feedback, run_root):
    """Relocate only native traceback frame paths under this known run directory."""
    test = feedback.get("test", {})
    detail = test.get("detail", "")
    if not run_root or not detail.startswith("Traceback (most recent call last):\n"):
        return feedback
    root = str(run_root).rstrip("/") + "/"
    lines = detail.splitlines(keepends=True)
    for index, line in enumerate(lines[1:], 1):
        if line.strip() and not line.startswith(" "):
            break
        frame = _FRAME.match(line)
        if frame is not None and frame[1].startswith(root):
            lines[index] = line[:frame.start(1)] + frame[1][len(root):] + line[frame.end(1):]
    return {**feedback, "test": {**test, "detail": "".join(lines)}}


def _outcome(observation):
    kind, value = next(iter(observation.items()))
    return {"raises": f"raised {value}", "projected": f"projected {value!r}",
            "return": f"returned {value!r}"}[kind]


def _requirement(expectation):
    if "all_of" in expectation:
        return " and ".join(f"({_requirement(member)})" for member in expectation["all_of"])
    if "any_of" in expectation:
        options = " or ".join(_requirement(member) for member in expectation["any_of"])
        if "domain" in expectation:
            domain = " or ".join(_requirement(member) for member in expectation["domain"])
            return f"{options} within the decided outcomes ({domain})"
        return options
    kind, value = next(iter(expectation.items()))
    return {"raises": f"raise {value}", "projected": f"project {value!r}", "return": f"return {value!r}"}[kind]


def _call(step):
    arguments = [repr(arg) for arg in step["args"]]
    arguments.extend(f"{name}={value!r}" for name, value in step["kwargs"].items())
    return f"{step['method']}({', '.join(arguments)})"


def _state(row):
    change = row.get("receiver_change", {})
    if change.get("code") != "receiver:compared":
        return {}
    return {key: change[key] for key in ("changed", "equal") if change.get(key)}


def _row(receipt, name, histories):
    joined = interface_repair._prefix_row(receipt, name, histories)
    if joined is None:
        return None
    row, constructor, steps = joined
    history = name.rsplit(":", 1)[0]
    rows = interface_transition._index(receipt)
    expected = steps[-1].get("expect", {})
    if not expected.keys() & {"any_of", "all_of"} and (len(expected) != 1 or not expected.keys() <= _CHANNELS):
        return None
    for index in range(len(steps)):
        checked = rows[f"{history}:{index}"]
        observed = checked["observed"]
        if (len(observed) != 1 or not observed.keys() <= _CHANNELS
                or index < len(steps) - 1 and checked["status"] not in {"passed", "unjudged"}):
            return None
    return row, constructor, steps


def project(source, histories, measured, observer, basis, route, origin, *, rejected=None):
    """Bind a causal display to a checked route and either a no-op or comparable rejected trial."""
    warrant = route.get("warrant", {})
    scope = route.get("scope") or [route.get("method")]
    source_sha = interface_transition.source_sha256(source)
    if (warrant.get("type") != "checked_receiver_relation" or warrant.get("blocked_question_prerequisite")
            or not all(scope) or warrant.get("source_sha256") != source_sha or warrant.get("behavior_basis") != basis
            or origin.get("baseline") != source_sha
            or not interface_repair._exact_execution(measured, source_sha, histories, observer)):
        return None
    row_id = warrant["row"]
    check = _row(measured, row_id, histories)
    if check is None:
        return None
    row, constructor, steps = check
    move = origin.get("repair_move")
    wire = semantic_contract._wire
    if (row["status"] != "contradicted" or wire(warrant["prefix"]) != wire(steps)
            or wire(warrant["expected"]) != wire(steps[-1]["expect"])
            or wire(warrant["observed"]) != wire(row["observed"])
            or not set(scope) <= {step["method"] for step in steps} or steps[-1]["method"] not in scope
            or warrant.get("scope_reason") == "witnessed_public_outcome_with_prefix_fixed" and len(scope) != 1
            or move is not None and (move["scope"] != scope or move["warrant"] != warrant
                                     or move["source_sha256"] != source_sha or move["basis"] != basis)):
        return None
    facts = {"attempt": origin["number"], "test": row_id, "scope": list(scope),
             "source_sha256": source_sha, "behavior_basis": basis,
             "retained_observation": interface_transition._receipt_sha256(measured)}
    comparison = []
    if origin.get("code") == "construction:no_op":
        from . import receiver_ast

        refusal = origin.get("construction_refusal", {})
        if (refusal.get("behavior_basis") != basis or refusal.get("source_sha256") != source_sha
                or refusal.get("proposal_sha256") != receiver_ast.source_ast_sha256(source)
                or origin.get("behavioral_observation", ...) is not None):
            return None
        facts["no_op_ast_sha256"] = refusal["proposal_sha256"]
    elif origin.get("selected") is False and rejected is not None:
        candidate, after = rejected
        transition = origin.get("transition", {})
        digest = interface_transition.source_sha256(candidate)
        if (digest != origin.get("candidate") or transition.get("basis") != basis
                or not interface_repair._exact_execution(after, digest, histories, observer)
                or wire(transition) != wire(interface_transition.compare(
                    measured, after, baseline=source_sha, candidate=digest,
                    basis=basis, candidate_basis=basis, scope=transition["scope"],
                ))):
            return None
        examined = list(dict.fromkeys([row_id, *transition["gained"], *transition["lost"]]))
        for name in examined:
            first, second = _row(measured, name, histories), _row(after, name, histories)
            if first is not None and second is not None:
                comparison.append({"id": name, "steps": first[2], "constructor": first[1],
                                   "retained": first[0]["observed"], "rejected": second[0]["observed"]})
        if not comparison:
            return None
        facts["rejected_source_sha256"] = digest
        facts["rejected_observation"] = transition["candidate_observation"]
    else:
        return None
    rows = interface_transition._index(measured)
    history = row_id.rsplit(":", 1)[0]
    prefix = [{"step": step, "observed": rows[f"{history}:{i}"]["observed"],
               "attributes": _state(rows[f"{history}:{i}"])} for i, step in enumerate(steps[:-1])]
    protected = [name for name in warrant["protected"] if rows.get(name, {}).get("status") == "passed"]
    return {**facts, "constructor": constructor, "prefix": prefix, "step": steps[-1],
            "observed": row["observed"], "comparison": comparison, "protected": protected}


def outcome_changed(focus):
    return any(semantic_contract._wire(row["retained"]) != semantic_contract._wire(row["rejected"])
               for row in focus["comparison"])


def _method_context(source, scope, prefix):
    tree, cls = interface_shape._module(source)
    members = interface_shape._members(cls, interface=False)
    seeds = set(scope) | {point["step"]["method"] for point in prefix} | {"__init__"}
    needed = seeds & members.keys()
    pending = list(needed)
    while pending:
        fn = members[pending.pop()]
        for name in receiver_repair_move._direct_attributes(fn, ast.Load) & members.keys() - needed:
            pending.append(name)
            needed.add(name)
    editable = [ast.unparse(members[name]) for name in scope if name in members]
    fixed = [ast.unparse(node) for node in tree.body if node is not cls]
    fixed.extend(ast.unparse(fn) for name, fn in members.items() if name in needed and name not in scope)
    return "\n\n".join(editable), "\n\n".join(fixed)


def render(source, focus):
    """Describe a comparable incident and identify which supplied code may change."""
    editable, fixed = _method_context(source, focus["scope"], focus["prefix"])
    names = ", ".join(focus["scope"])
    text = f"Edit only {names}. All other method definitions are fixed. Preserve the public requirements.\n"
    if "no_op_ast_sha256" in focus:
        text += "The earlier proposal assembled to the same Python AST and produced no new observation.\n"
    else:
        text += "The earlier trial was rejected. The retained source is still the basis for this edit.\n"
    constructor = _call({"method": "constructor", **focus["constructor"]})
    text += f"Observed prefix on one new receiver, created with {constructor}:\n"
    for point in focus["prefix"]:
        text += f"- {_call(point['step'])} {_outcome(point['observed'])}."
        if attributes := point["attributes"]:
            groups = [f"{key}: {', '.join(names)}" for key, names in attributes.items()]
            text += " Stored fields " + ", ".join(groups) + "."
        text += "\n"
    step = focus["step"]
    text += f"The next call {_call(step)} must {_requirement(step['expect'])}. The retained source {_outcome(focus['observed'])}.\n"
    for compared in focus["comparison"]:
        terminal = compared["steps"][-1]
        text += (f"On the same prefix for {compared['id']}, {_call(terminal)} must {_requirement(terminal['expect'])}. "
                 f"The retained source {_outcome(compared['retained'])}. The rejected trial {_outcome(compared['rejected'])}.\n")
    if focus["protected"]:
        text += "Keep the previously checked public outcomes and supplied tests: " + ", ".join(focus["protected"]) + ".\n"
    return text + "\nEditable methods:\n" + editable + "\n\nRead-only source context:\n" + fixed
