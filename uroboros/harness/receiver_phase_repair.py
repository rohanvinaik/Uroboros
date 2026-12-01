"""Compile one measured return-phase hypothesis on plain scalar storage."""

from __future__ import annotations

import ast

from . import (
    interface_shape,
    interface_transition,
    receiver_changes,
    receiver_keyed,
    receiver_progress,
    receiver_semantic,
    state_contract,
)

ACTION = "observe_compiled_return_phase"
TYPE = "checked_return_phase"
LIMIT = 3
_TYPES = {"int": int, "str": str, "bool": bool}
_DYNAMIC = {"__slots__", "__getattribute__", "__getattr__", "__setattr__", "__delattr__"}
_ARITHMETIC = (ast.Add, ast.Sub, ast.Mult)


def _attribute(node, receiver, context):
    if (isinstance(node, ast.Attribute) and isinstance(node.ctx, context)
            and isinstance(node.value, ast.Name) and node.value.id == receiver):
        return node.attr
    return None


def _expression(node, receiver, field, parameters):
    if isinstance(node, ast.Constant):
        return type(node.value) in _TYPES.values()
    if isinstance(node, ast.Name):
        return node.id in parameters
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
        return _expression(node.operand, receiver, field, parameters)
    if isinstance(node, ast.BinOp) and isinstance(node.op, _ARITHMETIC):
        return all(_expression(child, receiver, field, parameters) for child in (node.left, node.right))
    return _attribute(node, receiver, ast.Load) == field


def _mutation(node, receiver, parameters):
    if isinstance(node, ast.Assign) and len(node.targets) == 1:
        target = node.targets[0]
    elif isinstance(node, ast.AugAssign) and isinstance(node.op, _ARITHMETIC):
        target = node.target
    else:
        return None
    field = _attribute(target, receiver, ast.Store)
    return field if field and _expression(node.value, receiver, field, parameters) else None


def _phase(source, class_name, name):
    tree = ast.parse(source)
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    if len(classes) != 1 or any(node is not classes[0] and not interface_shape._doc(node) for node in tree.body):
        return None
    cls = classes[0]
    if (cls.name != class_name or cls.bases or cls.keywords or cls.decorator_list
            or any(not interface_shape._doc(item) and (not isinstance(item, ast.FunctionDef)
                   or item.name in _DYNAMIC or item.decorator_list) for item in cls.body)):
        return None
    method = next((item for item in cls.body if isinstance(item, ast.FunctionDef) and item.name == name), None)
    if method is None:
        return None
    receiver = (method.args.posonlyargs + method.args.args)[0].arg
    names = {node.arg for node in ast.walk(method.args) if isinstance(node, ast.arg)}
    body = method.body
    doc = body[:1] if interface_shape._doc(body[0]) else []
    statements = body[len(doc):]
    if len(statements) not in (2, 3) or not isinstance(statements[-1], ast.Return):
        return None
    mutation = statements[-2]
    field = _mutation(mutation, receiver, names - {receiver})
    if not field:
        return None
    returned = statements[-1].value
    if len(statements) == 2 and _attribute(returned, receiver, ast.Load) == field:
        local = "_return_before"
        while local in names:
            local += "_"
        snapshot = ast.Assign(targets=[ast.Name(id=local, ctx=ast.Store())], value=returned)
        return "before", field, [*doc, snapshot, mutation, ast.Return(value=ast.Name(id=local, ctx=ast.Load()))]
    if len(statements) == 3 and isinstance(returned, ast.Name):
        capture = statements[0]
        if (isinstance(capture, ast.Assign) and len(capture.targets) == 1
                and isinstance(capture.targets[0], ast.Name) and capture.targets[0].id == returned.id
                and returned.id not in names and _attribute(capture.value, receiver, ast.Load) == field):
            return "after", field, [*doc, mutation, ast.Return(value=capture.value)]
    return None


def _fingerprint(value):
    return receiver_changes._value(value, [1], set()).hex()


def _observed_phase(row, field, target, scalar_type):
    expected, observed = row["step"].get("expect", {}), row.get("observed", {})
    if (scalar_type is None or set(expected) != {"return"} or set(observed) != {"return"}
            or any(type(value["return"]) is not scalar_type for value in (expected, observed))):
        return False
    state, change = row.get("scalar_state", {}), row.get("receiver_change", {})
    if not isinstance(state, dict) or not isinstance(change, dict):
        return False
    before, after = state.get("before"), state.get("after")
    if not isinstance(before, dict) or not isinstance(after, dict):
        return False
    prior, following = (after, before) if target == "before" else (before, after)
    return (change.get("code") == "receiver:compared" and change.get("changed") == [field]
            and not any(change.get(key) for key in ("created", "removed", "inventory_gaps", "unobserved", "omitted_counts"))
            and before.keys() == after.keys()
            and prior.get(field) != following.get(field)
            and following.get(field) == _fingerprint(expected["return"])
            and prior.get(field) == _fingerprint(observed["return"]))


def prepare(frame, shape, incumbent, proposal, before, measured, histories, observer, basis, observer_basis, seen=()):
    """Offer the typed phase flip from an incumbent or preservation-checked rejected body."""
    try:
        base, draft = (interface_transition.source_sha256(source) for source in (incumbent, proposal))
        if any(runtime.get("semantic_execution") != receiver_semantic.execution_receipt(digest, observer_basis, basis, histories)
               for runtime, digest in ((before, base), (measured, draft))):
            return None
        protected = receiver_progress.project(before, base, histories, observer)
        checked = receiver_progress.project(measured, draft, histories, observer)
        if (protected is None or checked is None or checked["inventory"] != protected["inventory"]
                or any(receiver_progress.losses(protected, checked).values())):
            return None
        if frame["module"] is not None:
            return None
        changes, _ = interface_transition._replacements(incumbent, proposal, shape["class_name"])
        if changes is None or len(changes) > 1:
            return None
        for row in measured["rows"]:
            if row["status"] != "contradicted" or not row["id"].startswith("history:"):
                continue
            boundary, _, index = row["id"].rpartition(":")
            h, i = int(boundary.split(":")[1]), int(index)
            step = histories[h]["steps"][i]
            name = step["method"]
            if (name not in shape["signatures"] or name.startswith("_") or changes and name not in changes
                    or state_contract._json(row["step"]) != state_contract._json(step)
                    or row.get("prefix_length") != i + 1 or boundary not in checked["runnable"]
                    or any(f"{boundary}:{n}" not in checked["completed_steps"] for n in range(i))):
                continue
            phase = _phase(proposal, shape["class_name"], name)
            if phase is None:
                continue
            target, field, body = phase
            header = shape["signatures"][name]
            parameters, sort = receiver_keyed._signature(shape["signatures"], name)
            declaration = state_contract._signature(name, header)
            bound = declaration.bind(None, *step["args"], **step["kwargs"])
            bound.apply_defaults()
            if any(type(bound.arguments[arg]) is not _TYPES.get(parameters.get(arg))
                   for arg in list(declaration.parameters)[1:]):
                continue
            if not _observed_phase(row, field, target, _TYPES.get(sort)):
                continue
            patch = interface_shape.apply_bodies(frame["source"], incumbent, frame["module"], {name: body}, [],
                                                 frame.get("methods"))
            if patch["outcome"] != "written" or patch["methods"] != [name]:
                continue
            candidate = interface_transition.source_sha256(patch["source"])
            if candidate in {base, draft} or candidate in seen:
                continue
            warrant = {"type": TYPE, "standing": "implementation_hypothesis", "row": row["id"],
                       "scope": [name], "phase": target, "field": field, "observation": row,
                       "incumbent": base, "proposal": draft, "candidate": candidate, "behavior_basis": basis,
                       "observer_sha256": observer, "proposal_observation": interface_transition._receipt_sha256(measured),
                       "protected": sorted(protected["completed"] | protected["tests"])}
            return {"patch": patch, "warrant": warrant}
    except (AttributeError, IndexError, KeyError, TypeError, ValueError, SyntaxError, RecursionError,
            receiver_changes._Unknown, state_contract._Refused):
        return None
    return None


def compare(before, measured, warrant, histories):
    basis, observer = warrant["behavior_basis"], warrant["observer_sha256"]
    transition = interface_transition.compare(
        before, measured, baseline=warrant["incumbent"], candidate=warrant["candidate"],
        basis=basis, candidate_basis=basis, scope=warrant["scope"],
    )
    progress = receiver_progress.compare(before, measured, transition, histories, observer)
    selected = progress["preserved"] and warrant["row"] in progress.get("completed_prefix_gains", ())
    return transition, progress, selected
