"""Relate a source-bound receiver history to a lexical attribute access.

diagnose takes the measured candidate and its decision's SHA-256, the observer
receipt and the compiled histories used for that measurement. Its advice is
for a writer reconsidering a flat or repeated repair. Its output never changes
edit scope, candidate selection, or the contract.
"""

import ast
import hashlib
import json


def _abstain(reason):
    return {"standing": "abstained", "code": "state_guidance:" + reason}


def _body_nodes(node):
    if isinstance(
        node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)
    ):
        return
    yield node
    for child in ast.iter_child_nodes(node):
        yield from _body_nodes(child)


def _direct(n, receiver):
    return (
        isinstance(n, ast.Attribute)
        and isinstance(n.value, ast.Name)
        and n.value.id == receiver
    )


def _source_evidence(source, class_name):
    classes = [
        n
        for n in ast.parse(source).body
        if isinstance(n, ast.ClassDef) and n.name == class_name
    ]
    if len(classes) != 1:
        return {}, {}
    accesses, empty = {}, {}
    for method in classes[0].body:
        if not isinstance(method, ast.FunctionDef) or method.decorator_list:
            continue
        args = method.args.posonlyargs + method.args.args
        if not args:
            continue
        receiver = args[0].arg
        nodes = [node for statement in method.body for node in _body_nodes(statement)]
        if any(
            isinstance(n, ast.Name)
            and n.id == receiver
            and not isinstance(n.ctx, ast.Load)
            for n in nodes
        ):
            continue
        reads = {}
        for n in nodes:
            if _direct(n, receiver) and isinstance(n.ctx, ast.Load):
                reads.setdefault(n.attr, set()).add(n.lineno)
        accesses[method.name] = reads
        if method.name == "__init__":
            for n in method.body:
                if isinstance(n, ast.Assign) and len(n.targets) == 1:
                    target = n.targets[0]
                elif isinstance(n, ast.AnnAssign):
                    target = n.target
                else:
                    continue
                value = n.value
                literal = (
                    isinstance(value, ast.Dict)
                    and not value.keys
                    or isinstance(value, (ast.List, ast.Tuple))
                    and not value.elts
                )
                if literal and _direct(target, receiver):
                    empty[target.attr] = {
                        "line": n.lineno,
                        "literal": ast.unparse(value),
                    }
    return accesses, empty


def _prefix(history, index, by_id):
    """Stop at the first contradiction. Every earlier step must belong to this exact history."""
    prefix = []
    for i, step in enumerate(history["steps"]):
        row = by_id.get(f"history:{index}:{i}")
        if (
            not row
            or row.get("prefix_length") != i + 1
            or json.dumps(row.get("step")) != json.dumps(step)
        ):
            return []
        actual = row.get("observed")
        if not isinstance(actual, dict) or set(actual) not in ({"return"}, {"raises"}):
            return []
        if "expect" in step:
            equal = json.dumps(step["expect"], sort_keys=True) == json.dumps(
                actual, sort_keys=True
            )
            expected_status = "passed" if equal else "contradicted"
        elif "return" in actual:
            expected_status = "unjudged"
        else:
            return []
        if row.get("status") != expected_status:
            return []
        prefix.append(row)
        if expected_status == "contradicted":
            return prefix
    return []


def _focus(prefix, accesses, empty, editable):
    best, rank = None, None
    # A read-only public call can coincide with equality for every attribute.
    # Only propose this diagnostic for a projection stable across the entire
    # observed prefix, including the contradiction.
    stable = None
    for row in prefix:
        delta = row.get("receiver_change", {})
        if (
            delta.get("code") not in {"receiver:compared", "receiver:partial"}
            or delta.get("scope") != "stored_attributes_builtin_values"
            or delta.get("comparison") != "tagged_sha256"
        ):
            return None
        equal = set(delta.get("equal", ()))
        stable = equal if stable is None else stable & equal
    if not stable:
        return None
    readers = {}
    for names in accesses.values():
        for name in names:
            readers[name] = readers.get(name, 0) + 1
    for reader_index, later in enumerate(prefix):
        reader = later["step"]["method"]
        for attribute, lines in accesses.get(reader, {}).items():
            if attribute not in stable:
                continue
            for earlier in reversed(prefix[:reader_index]):
                before = earlier["step"]["method"]
                change = earlier.get("receiver_change", {})
                if earlier["status"] != "passed" or "return" not in earlier["observed"]:
                    continue
                methods = [
                    n
                    for n in dict.fromkeys(
                        (before, reader, prefix[-1]["step"]["method"])
                    )
                    if n in editable
                ]
                if not methods:
                    continue
                # Prefer a collection declared by this class and a specific access site.
                # These choices order hints only and assign no responsibility for a failure.
                key = (
                    attribute not in empty,
                    readers[attribute],
                    bool(
                        change.get("changed")
                        or change.get("created")
                        or change.get("removed")
                    ),
                    -reader_index,
                )
                if rank is None or key < rank:
                    best = earlier, later, attribute, sorted(lines), methods
                    rank = key
    return best


def _call(row):
    step = row["step"]
    return {**step, "id": row["id"], "observed": row["observed"]}


def diagnose(
    source, class_name, observations, histories, *, measured_sha256, editable_methods
):
    """Use only evidence for the supplied measurement. Return one bounded, advisory lead."""
    if hashlib.sha256(source.encode()).hexdigest() != measured_sha256:
        return _abstain("source_mismatch")
    if observations.get("code") != "interface:observed":
        return _abstain("unobserved")
    try:
        accesses, empty = _source_evidence(source, class_name)
    except (SyntaxError, ValueError, RecursionError):
        return _abstain("source_unavailable")
    by_id = {}
    for row in observations.get("rows", ()):
        key = row["id"]
        by_id[key] = None if key in by_id else row
    for index, history in enumerate(histories):
        prefix = _prefix(history, index, by_id)
        if not prefix or len(prefix) > 48:
            continue
        finding = _focus(prefix, accesses, empty, editable_methods)
        if finding is None:
            continue
        earlier, later, attribute, lines, methods = finding
        before, reader = earlier["step"]["method"], later["step"]["method"]
        failure = prefix[-1]["step"]["method"]
        init = empty.get(attribute)
        literal = (
            f"__init__ assigns {init['literal']} to this attribute on line {init['line']}. "
            if init
            else ""
        )
        return {
            "standing": "advisory",
            "code": "state_guidance:equal_then_access",
            "source_sha256": measured_sha256,
            "attribute": attribute,
            "earlier_call": _call(earlier),
            "later_access": {"id": later["id"], "method": reader, "lines": lines},
            "constructor_literal": init,
            "contradiction": _call(prefix[-1]),
            "editable_methods": methods,
            "scope": "One stored attribute's before/after projection. Actual branch, alias, helper and dynamic writes remain open.",
            "writer_hint": (
                f"{before} returned the expected value. Its call left the inspected value of {attribute} equal. "
                f"{literal}{reader} contains a direct access to that attribute on line {lines[0]}. "
                f"The history contradicts the contract at {failure}. Trace what must persist between calls. "
                f"Start with {', '.join(methods)}. Edit coupled methods together if needed."
            ),
        }
    return _abstain("no_linked_access")
