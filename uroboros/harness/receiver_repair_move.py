"""Scoped receiver repair move: wire checked evidence into a bounded edit scope.

prepare builds a single or group plan from an observed contradiction.
prepare_rejected adds a checked contrast on a repeated rejection, when available.
prepare_scope is the shared construction for a declared scope of existing methods.
prepare_patch_reissue asks again for form-only patch failures.
prepare_ranked returns one source-bound compiled_patch and its warrant, or
None. The caller observes it under the same frozen behavior basis and keeps it
only on a witnessed gain with protected passes and unchanged test inventory.
render validates a model reply and reuses method_construction.render.
Scope proof is advisory only; no cause is asserted.
"""

import ast
import hashlib
import json

from . import (
    interface_shape,
    interface_transition,
    method_construction,
    receiver_specification,
    state_contract,
)

MAX_SCOPE = 6
STANDING = "advisory"
REISSUE_CODES = ("interface:duplicate_method", "interface:syntax", "interface:reply_repetition")


def _refusal(code, detail, **extra):
    return {"outcome": "refused", "code": "construction:" + code, "detail": detail, **extra}


def _members(source, class_name, active=None):
    tree = ast.parse(source)
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == class_name:
            out = {}
            for n in node.body:
                if isinstance(n, ast.FunctionDef) and (active is None or n.name in active):
                    out[n.name] = n
            return out
    return None


def _reads(method):
    args = method.args.posonlyargs + method.args.args
    if not args:
        return set()
    receiver = args[0].arg
    out = set()
    for n in ast.walk(method):
        if (
            isinstance(n, ast.Attribute)
            and isinstance(n.value, ast.Name)
            and n.value.id == receiver
            and isinstance(n.ctx, ast.Load)
        ):
            out.add(n.attr)
    return out


def _parse_id(row_id):
    try:
        kind, h, s = row_id.split(":")
        if kind != "history":
            return None
        return int(h), int(s)
    except (AttributeError, ValueError):
        return None


def _touched(change):
    if not isinstance(change, dict):
        return set()
    out = set()
    for key in ("created", "removed", "changed"):
        value = change.get(key) or ()
        if isinstance(value, (list, tuple, set, frozenset)):
            out |= {v for v in value if isinstance(v, str)}
    return out


def _executed(row):
    observed = row.get("observed")
    return isinstance(observed, dict) and any(key in observed for key in ("return", "projected", "raises"))


def _producers(rows, failed, members):
    """Return list of (row, shared) latest linked producers per attribute-set.

    Walks earlier rows in the same history, newest first; a producer is a
    passed/unjudged executed receiver:compared row whose touched attributes
    intersect the attributes read by the failed observer method. Each
    attribute is attributed to its latest producer only.
    """
    ids = _parse_id(failed.get("id"))
    if ids is None:
        return []
    history, step = ids
    method = members.get(failed["step"]["method"])
    if method is None:
        return []
    reads = _reads(method)
    if not reads:
        return []
    earlier = []
    for r in rows:
        parsed = _parse_id(r.get("id"))
        if parsed and parsed[0] == history and parsed[1] < step:
            earlier.append((parsed[1], r))
    out = []
    claimed = set()
    for _, r in sorted(earlier, key=lambda p: -p[0]):
        if r.get("status") not in ("passed", "unjudged") or not _executed(r):
            continue
        change = r.get("receiver_change")
        if not isinstance(change, dict) or change.get("code") != "receiver:compared":
            continue
        shared = (_touched(change) & reads) - claimed
        if shared:
            claimed |= shared
            out.append((r, shared))
    return out


def _failed_rows(rows, class_methods):
    return [
        r
        for r in rows
        if state_contract.observed_verdict(r) == "contradicted"
        and isinstance(r.get("step"), dict)
        and r["step"].get("method") in class_methods
        and _parse_id(r.get("id")) is not None
    ]


def _witness(row, shared):
    change = row.get("receiver_change") or {}
    return {
        "id": row.get("id"),
        "method": row["step"]["method"],
        "decisive": sorted(shared),
        "effect": {
            k: sorted(change.get(k) or ())
            for k in ("created", "removed", "changed")
        },
    }


def _active_names(shape):
    sigs = shape.get("signatures") if isinstance(shape, dict) else None
    if isinstance(sigs, dict):
        return set(sigs)
    return None


def prepare_scope(source, shape, scope, *, warrant, use_declaration=False):
    """Build a single or group plan for declared methods.

    With use_declaration, methods genuinely absent from the starter are planned
    from their trusted declared signature; present methods use the normal path.
    """
    try:
        class_name = shape["class_name"]
        active = _active_names(shape)
        if active is None or not isinstance(class_name, str):
            return None
        members = _members(source, class_name, active)
        if members is None or (not members and not use_declaration):
            return None
        if not isinstance(scope, (list, tuple)):
            return None
        scope = list(dict.fromkeys(scope))
        if not scope or any(not isinstance(n, str) for n in scope):
            return None
        if any(n not in members for n in scope) and not use_declaration:
            return None
        digest = hashlib.sha256(source.encode()).hexdigest()
        parts = {}
        for name in scope:
            if name in members:
                p = method_construction.prepare(source, class_name, name, digest)
            elif name in active:
                p = method_construction.prepare_declared(
                    source, class_name, name, digest, shape["signatures"][name]
                )
            else:
                return None
            if p is None:
                return None
            p = dict(p)
            p["scope"] = list(scope)
            p["warrant"] = warrant
            parts[name] = p
        if len(scope) == 1:
            return parts[scope[0]]
        schema = {
            "type": "object",
            "properties": {
                n: {"type": "string", "minLength": 1} for n in scope
            },
            "additionalProperties": False,
            "minProperties": 1,
        }
        return {
            "class_name": class_name,
            "scope": list(scope),
            "warrant": warrant,
            "schema": schema,
            "instruction": (
                "Return a JSON object keyed by method name with a nonempty string body for each method "
                "you change. Allowed names: " + ", ".join(scope) + ". A subset is acceptable. "
                "Each value is the statements of that one method only, scoped to it; other methods stay "
                "available to call. Local helper functions may be defined lexically inside a body; nested "
                "imports and classes are refused. To use a module import for a method, give that value as "
                "top-level import statements followed by exactly one wrapper def with that method's exact "
                "fixed declaration; the ordinary import policy still decides admission. "
                "The linked evidence is advisory and does not assert a cause."
            ),
            "source_sha256": digest,
            "part_plans": parts,
        }
    except (KeyError, TypeError, AttributeError, SyntaxError, ValueError, RecursionError):
        return None


def prepare(source, shape, measured, tried_scopes):
    try:
        if measured.get("code") != "interface:observed":
            return None
        class_name = shape["class_name"]
        active = _active_names(shape)
        digest = hashlib.sha256(source.encode()).hexdigest()
        members = _members(source, class_name, active)
        if not members:
            return None
        rows = [r for r in measured.get("rows", ()) if isinstance(r, dict)]
        failures = _failed_rows(rows, members)
        if not failures:
            return None
        first = failures[0]
        first_name = first["step"]["method"]
        first_history = _parse_id(first["id"])[0]
        scope = [first_name]
        witnesses = []
        failed_ids = []
        for f in failures:
            if _parse_id(f["id"])[0] != first_history:
                continue
            prods = _producers(rows, f, members)
            if not prods:
                continue
            failed_ids.append(f["id"])
            for r, shared in prods:
                witnesses.append(
                    dict(_witness(r, shared), observer=f["id"])
                )
                scope.append(r["step"]["method"])
            scope.append(f["step"]["method"])
        scope = list(dict.fromkeys(n for n in scope if n in members))
        if not scope or len(scope) > MAX_SCOPE:
            return None
        if (digest, tuple(scope)) in (tried_scopes or ()):
            return None
        if not failed_ids:
            failed_ids = [first["id"]]
        warrant = {
            "standing": STANDING,
            "witnesses": witnesses,
            "failed": first["id"],
            "failed_ids": failed_ids,
            "bound": {"max_scope": MAX_SCOPE, "scope_size": len(scope)},
            "uncertainty": "Linked evidence is a projection; cause is not asserted.",
        }
        return prepare_scope(source, shape, scope, warrant=warrant)
    except (KeyError, TypeError, AttributeError, SyntaxError, ValueError, RecursionError):
        return None


def _typed_json(value):
    # Python equality conflates some distinct JSON inputs (e.g. True and 1).
    return json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)


def _result(value):
    return isinstance(value, dict) and (
        set(value) in ({"return"}, {"projected"})
        or (set(value) == {"raises"} and isinstance(value["raises"], str) and bool(value["raises"]))
    )


def _call_steps(receipt, histories):
    """Join executed rows to the exact frozen calls, not just their row IDs."""
    rows = {row["id"]: row for row in receipt["rows"] if not row["id"].startswith("test:")}
    for h, history in enumerate(histories):
        for s, step in enumerate(history["steps"]):
            row = rows[f"history:{h}:{s}"]
            observed = row["observed"]
            if (
                type(row["prefix_length"]) is not int
                or row["prefix_length"] != s + 1
                or _typed_json(row["step"]) != _typed_json(step)
                or not _result(observed)
            ):
                return None
            if "expect" not in step:
                status = "unjudged" if "return" in observed else None
            elif _result(step["expect"]) or step["expect"].keys() & {"any_of", "all_of"}:
                status = state_contract.outcome_verdict(observed, step["expect"])
            else:
                return None
            if status is None or row["status"] != status:
                return None
    if len(rows) != sum(len(h["steps"]) for h in histories):
        return None
    return rows


def _call_input(history, step):
    return _typed_json({
        "construct": history.get("construct", {"args": [], "kwargs": {}}),
        "prefix": [
            {key: call[key] for key in ("method", "args", "kwargs") if key in call}
            for call in history["steps"][:step + 1]
        ],
    })


def _direct_attributes(method, context):
    """Conservative syntactic receiver accesses in this method's own body."""
    args = method.args.posonlyargs + method.args.args
    if not args:
        return set()
    receiver = args[0].arg
    # For initialization, require a direct assignment statement, not an
    # annotation, loop target, conditional store, or inferred helper effect.
    writes = set()
    if context is ast.Store:
        for stmt in method.body:
            if isinstance(stmt, (ast.Return, ast.Raise)):
                break
            if isinstance(stmt, ast.Assign):
                targets = stmt.targets
            elif isinstance(stmt, (ast.AnnAssign, ast.AugAssign)) and stmt.value is not None:
                targets = [stmt.target]
            else:
                continue
            writes.update(node for target in targets for node in ast.walk(target))
    pending = list(method.body)
    out = set()
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda,
                             ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            continue
        if isinstance(node, ast.AnnAssign) and node.value is None:
            continue
        if isinstance(node, ast.Name) and node.id == receiver and not isinstance(node.ctx, ast.Load):
            return set()
        if (
            isinstance(node, ast.Attribute) and isinstance(node.ctx, context)
            and (context is ast.Load or node in writes)
            and isinstance(node.value, ast.Name) and node.value.id == receiver
        ):
            out.add(node.attr)
        pending.extend(ast.iter_child_nodes(node))
    return out


def _state_contrast(proof, histories, old, public_methods):
    changes = {change["id"]: change for change in proof["changes"]}
    calls = {}
    used_histories = set()
    for direction in ("gained", "lost"):
        for row_id in proof[direction]:
            if row_id not in old:
                continue  # The contrast is about public calls, not suite cases.
            h, s = _parse_id(row_id)
            step = histories[h]["steps"][s]
            used_histories.add(h)
            calls[row_id] = {
                "id": row_id, "history": h, "step": s, "method": step["method"],
                "before": {key: changes[row_id]["before"][key] for key in ("status", "observed")},
                "after": {key: changes[row_id]["after"][key] for key in ("status", "observed")},
            }

    def by_input(direction, method):
        return {
            row_id: _call_input(histories[calls[row_id]["history"]], calls[row_id]["step"])
            for row_id in proof[direction] if row_id in calls and calls[row_id]["method"] == method
        }

    opposed = []
    for method in sorted(public_methods):
        if method == "__init__":
            continue
        gained, lost = (by_input(direction, method) for direction in ("gained", "lost"))
        gain_inputs, loss_inputs = set(gained.values()), set(lost.values())
        if not gain_inputs or not loss_inputs or len(gain_inputs | loss_inputs) < 2:
            continue
        opposed.append({
            "method": method,
            "gained": [r for r, value in gained.items() if loss_inputs != {value}],
            "lost": [r for r, value in lost.items() if gain_inputs != {value}],
        })
    if not opposed:
        return None
    return {
        "type": "same_method_checked_mixed",
        "behavior_basis": proof["basis"],
        "incumbent": {"source_sha256": proof["baseline"], "observation_sha256": proof["baseline_observation"]},
        "candidate": {"source_sha256": proof["candidate"], "observation_sha256": proof["candidate_observation"]},
        "opposed": opposed,
        "histories": [{"history": h, **histories[h]} for h in sorted(used_histories)],
        **{key: [calls[r] for r in proof[key] if r in calls] for key in ("gained", "lost")},
        "uncertainty": (
            "The rejected candidate closes the gained checks but fails the lost checks. "
            "Closing one side does not discharge the other. The contrast identifies an open implementation "
            "choice, not a source cause, a repair verdict, or a change to the checked requirements."
        ),
    }


def prepare_rejected(source, shape, measured, tried_scopes, *, histories, basis, transition,
                     candidate_source, candidate_measurement):
    """Keep the retained plan; on a checked mixed contrast, optionally open its initializer.

    Call after repeated rejection and after any eligible proper subpatch has
    been considered. The contrast describes the rejected source, while linked
    receiver provenance and any widened scope describe only the retained one.
    """
    plan = prepare(source, shape, measured, tried_scopes)
    if plan is None:
        return None
    try:
        if transition["code"] != "interface:probe_mixed" or not isinstance(basis, str) or not basis:
            return plan
        digest = plan["source_sha256"]
        candidate = interface_transition.source_sha256(candidate_source)
        if digest == candidate:
            return plan
        proof = interface_transition.compare(
            measured, candidate_measurement, baseline=digest, candidate=candidate,
            basis=basis, candidate_basis=basis, scope=transition["scope"],
        )
        if (
            _typed_json(proof) != _typed_json(transition)
            or any(item["before"] != "unjudged" or item["after"] != "unjudged"
                   for item in proof["unavailable"])
        ):
            return plan
        old = _call_steps(measured, histories)
        if old is None or _call_steps(candidate_measurement, histories) is None:
            return plan
        scope = plan["scope"]
        active = _active_names(shape)
        contrast = _state_contrast(proof, histories, old, active)
        if contrast is None:
            return plan
        warrant = dict(plan["warrant"], state_contrast=contrast)
        members = _members(source, shape["class_name"], active)
        widened = [*scope, "__init__"]
        if (
            "__init__" in members and "__init__" not in scope and len(widened) <= MAX_SCOPE
            and not any(digest == sha and set(widened) == set(names) for sha, names in (tried_scopes or ()))
        ):
            writes = _direct_attributes(members["__init__"], ast.Store)
            links = []
            for pair in contrast["opposed"]:
                method = pair["method"]
                if method not in scope:
                    continue
                shared = writes & _direct_attributes(members[method], ast.Load)
                for witness in warrant["witnesses"]:
                    if witness["observer"] in pair["gained"] and (fields := shared & set(witness["decisive"])):
                        links.append({**witness, "decisive": sorted(fields)})
            if links:
                widened_contrast = dict(contrast, initializer={"method": "__init__", "links": links})
                wider = prepare_scope(source, shape, widened, warrant=dict(
                    warrant, state_contrast=widened_contrast,
                    bound={"max_scope": MAX_SCOPE, "scope_size": len(widened)},
                ))
                if wider is not None:
                    return wider
        return prepare_scope(source, shape, scope, warrant=warrant) or plan
    except (KeyError, TypeError, AttributeError, SyntaxError, ValueError, RecursionError):
        return plan


def prepare_patch_reissue(source, shape, code):
    """Re-ask for method bodies after a form-only patch failure.

    Covers the whole declared scope; carries no behavioral authority and
    never decodes or chooses among conflicting duplicate definitions.
    """
    try:
        if code not in REISSUE_CODES:
            return None
        if not isinstance(shape, dict) or not isinstance(shape.get("signatures"), dict):
            return None
        class_name = shape.get("class_name")
        if not isinstance(class_name, str):
            return None
        scope = list(shape["signatures"])
        if not scope:
            return None
        warrant = {
            "standing": STANDING,
            "basis": {"type": "patch_form_only", "format": code},
            "behavior_authority": False,
            "bound": {"scope_size": len(scope)},
            "uncertainty": "Only the patch form failed; no behavior or cause is asserted.",
        }
        return prepare_scope(
            source, shape, scope, warrant=warrant, use_declaration=True
        )
    except (KeyError, TypeError, AttributeError, SyntaxError, ValueError, RecursionError):
        return None


def prepare_checked(source, shape, measured, tried_scopes, *, histories, basis, measurement,
                    checks=(), prerequisite=None, prior_scope=()):
    """Reopen a witnessed obligation, not an unobserved method or hypothesized cause."""
    from .semantic_contract import _wire
    from .semantic_questions import execution_keys

    digest = interface_transition.source_sha256(source)
    if (measured["code"] != "interface:observed" or not basis
            or not receiver_specification.attests(measurement, histories, digest)):
        return None
    rows = {row["id"]: row for row in measured["rows"]}
    if len(rows) != len(measured["rows"]):
        return None
    active = shape["signatures"]
    exhausted = {frozenset(scope) for sha, scope in tried_scopes if sha == digest}
    for row in measured["rows"]:
        position = _parse_id(row["id"])
        if (position is None or row["status"] != "contradicted"
                or prerequisite is not None and row["id"] != prerequisite["row"]):
            continue
        h, s = position
        if not 0 <= h < len(histories) or not 0 <= s < len(histories[h]["steps"]):
            continue
        history = histories[h]
        prefix = history["steps"][:s + 1]
        final = prefix[-1]
        observed = row.get("observed")
        if (final["method"] not in active or "expect" not in final or not _result(observed)
                or state_contract.outcome_verdict(observed, final["expect"]) != "contradicted"):
            continue
        if any(
            (p := rows.get(f"history:{h}:{i}")) is None or not _result(p.get("observed"))
            or type(p.get("prefix_length")) is not int or p["prefix_length"] != i + 1
            or _wire(step) != _wire(p.get("step")) or p["status"] not in {"passed", "contradicted", "unjudged"}
            or i < s and "raises" in p["observed"] and "expect" not in step
            for i, step in enumerate(prefix)
        ):
            continue
        key = execution_keys(history, s)[-1]
        if prerequisite is not None and (
            prerequisite["key"] != key or prerequisite.get("behavior_basis") != basis
            or _wire(prerequisite.get("outcome")) != _wire(observed)
            or _wire(prerequisite.get("expected")) != _wire(final["expect"])
        ):
            continue
        inquiry = next((c["warrant"] for c in checks if _wire(c["history"]) == _wire(history)), None)
        if not (inquiry or prior_scope or prerequisite or final["source"].get("kind") == "semantic_probe"):
            continue
        scope = list(dict.fromkeys(step["method"] for step in prefix if step["method"] in active))
        candidates = [(scope, "witnessed_effect_prefix")]
        if frozenset(scope) in exhausted or len(scope) > MAX_SCOPE:
            # A different construction can realize the checked output while
            # holding the prefix fixed. It is not a claim about its cause.
            candidates.append(([final["method"]], "witnessed_public_outcome_with_prefix_fixed"))
        for names, reason in candidates:
            if not names or len(names) > MAX_SCOPE or frozenset(names) in exhausted:
                continue
            warrant = {
                "type": "checked_receiver_relation", "source_sha256": digest, "behavior_basis": basis,
                "witness_basis": measurement["basis_sha256"], "key": key, "row": row["id"],
                "construct": history.get("construct", {"args": [], "kwargs": {}}), "prefix": prefix,
                "observed": observed, "expected": final["expect"], "relation": inquiry or final["source"],
                "protected": sorted(r["id"] for r in rows.values() if r["status"] == "passed"),
                "scope_reason": reason, "prior_scope": list(prior_scope),
                "standing": "checked_expectation_not_causal_attribution",
            }
            if prerequisite is not None:
                warrant["blocked_question_prerequisite"] = prerequisite
            plan = prepare_scope(source, shape, names, warrant=warrant, use_declaration=True)
            if plan is not None:
                return plan
    return None


def _rank_witness(history, rows, h, authority, methods, annotations, binding):
    """Compare the two event coordinates on a fresh, exactly replayed prefix."""
    from .semantic_contract import _wire

    steps = history["steps"]
    if not 5 <= len(steps) <= 64 or (
        _typed_json(history.get("construct", {"args": [], "kwargs": {}}))
        != _typed_json({"args": [], "kwargs": {}})
    ):
        return None
    prefix = steps[:5]
    entry, choose, reentry = prefix[0]["method"], authority["chooser"], authority["reentry"]
    if [s["method"] for s in prefix] != [entry, entry, choose, reentry, choose]:
        return None
    if any(not {"method", "args", "kwargs", "source"} <= set(s) <=
           {"method", "args", "kwargs", "source", "expect"} for s in prefix):
        return None
    calls = [methods[s["method"]].bind(object(), *s["args"], **s["kwargs"]).arguments for s in prefix]
    identity, rank = binding["identity"], binding["rank"]
    first, second = (c[identity] for c in calls[:2])
    ranks = [c[rank] for c in calls[:2]]
    for s, bound in zip(prefix, calls, strict=True):
        names = list(methods[s["method"]].parameters)[1:]
        declared = annotations[s["method"]]
        if set(names) != declared.keys() or any(
            (kind := {"str": str, "int": int}.get(declared[n])) is None or type(bound.get(n)) is not kind
            for n in names
        ):
            return None
    if (not first or not second or first == second or ranks[0] != ranks[1]
            or calls[3][binding["reentry_identity"]] != first):
        return None
    before = {"return": first}
    after = {"return": second}
    expected = [{"return": None}, {"return": None}, before, {"return": True}, after]
    observed = [*expected[:-1], before]
    order_fields = {binding["current_entry"], binding["original_entry"]}
    effects = []
    for i, (step, want, actual) in enumerate(zip(prefix, expected, observed, strict=True)):
        row = rows.get(f"history:{h}:{i}", {})
        if (type(row.get("prefix_length")) is not int or row["prefix_length"] != i + 1
                or _wire(row.get("step")) != _wire(step)
                or _wire(row.get("observed")) != _wire(actual)):
            return None
        if "expect" in step:
            if _wire(step["expect"]) != _wire(want) or row.get("status") != (
                "passed" if i < 4 else "contradicted"
            ):
                return None
        elif i > 1 or row.get("status") != "unjudged":
            return None
        change = row.get("receiver_change", {})
        fields = order_fields | {binding["nominal"]} if i < 2 else order_fields
        changed = fields if i < 2 else {binding["current_entry"]}
        equal = fields - changed
        if (change.get("code") != "receiver:compared"
                or fields & set(change.get("changed", ())) != changed
                or fields & set(change.get("equal", ())) != equal
                or fields & (set(change.get("created", ())) | set(change.get("removed", ())))):
            return None
        effects.append({"row": row["id"], "changed": sorted(changed), "equal": sorted(equal)})
    # Coordinates are event indices, not private values read out of a snapshot.
    roles = {"original_entry": [0, 1], "current_entry": [3, 1]}
    alternatives = {name: {"boundaries": edges, "return": min(zip(edges, (first, second)))[1],
                           "source_field": binding[name]} for name, edges in roles.items()}
    return {"row": f"history:{h}:4", "construct": history.get("construct", {"args": [], "kwargs": {}}),
            "prefix": prefix, "observed": before, "expected": after, "alternatives": alternatives,
            "observed_field_effects": effects}


def prepare_ranked(source, shape, measured, *, prose, histories, basis, measurement, frame, seen=()):
    """Propose a compiler patch, not a selection: only the two attested tie roles.

    The exact incumbent observation and behavior basis are supplied by the
    build. A changed digest is required even when the method set is exhausted.
    Unsupported source or evidence leaves the ordinary repair path untouched.
    """
    from . import receiver_inquiry, receiver_rank_binding, state_contract

    try:
        digest = interface_transition.source_sha256(source)
        signatures = shape["signatures"]
        authority = receiver_inquiry.ranked_premises(prose, signatures)
        if (authority is None or not isinstance(basis, str) or not basis
                or measured.get("code") != "interface:observed" or not 0 < len(histories) <= 64
                or not receiver_specification.attests(measurement, histories, digest)
                or _typed_json(measurement) != _typed_json(receiver_specification.measure(
                    histories, measured, source_sha256=digest))):
            return None
        rows = {row["id"]: row for row in measured["rows"]}
        if len(rows) != len(measured["rows"]) or len(rows) > 4096:
            return None
        choose, reentry = authority["chooser"], authority["reentry"]
        methods = {n: state_contract._signature(n, header) for n, header in signatures.items()}
        for h, history in enumerate(histories):
            if (rows.get(f"history:{h}:4", {}).get("status") != "contradicted"
                    or len(history["steps"]) < 5 or history["steps"][4]["method"] != choose):
                continue
            entry = history["steps"][0]["method"]
            if entry not in methods:
                continue
            binding = receiver_rank_binding.bind(source, shape["class_name"], entry, choose, reentry)
            if binding is None:
                continue
            annotations = {name: dict(receiver_inquiry._params(name, signatures[name]))
                           for name in (entry, choose, reentry)}
            witness = _rank_witness(history, rows, h, authority, methods, annotations, binding)
            if witness is None:
                continue
            changed = binding["source"]
            candidate = interface_transition.source_sha256(changed)
            if candidate == digest or candidate in seen:
                continue
            member = _members(changed, shape["class_name"], {choose})[choose]
            admitted = interface_shape.apply_patch(frame["source"], source, frame["module"],
                                                  ast.unparse(member), frame.get("methods"))
            if (admitted.get("outcome") != "written" or admitted["methods"] != [choose]
                    or ast.dump(ast.parse(admitted["source"])) != ast.dump(ast.parse(changed))):
                continue
            # Use the original text with just the operand spliced. The ordinary
            # editor admitted the same complete AST without importing anything.
            patch = {**admitted, "source": changed}
            warrant = {
                "type": "checked_event_relative_rank_binding", "source_sha256": digest,
                "behavior_basis": basis, "witness_basis": measurement["basis_sha256"],
                "premises": authority, **witness, "protected": sorted(
                    r["id"] for r in rows.values() if r["status"] == "passed"),
                "selected_role": "current_entry", "candidate_sha256": candidate,
                "edit": {"method": choose, "operand": 1, "ast_span": binding["site"]},
                "standing": "one_exact_fresh_two_item_prefix_not_a_correctness_verdict",
            }
            return {"scope": [choose], "source_sha256": digest, "warrant": warrant, "compiled_patch": patch}
    except (state_contract._Refused, KeyError, TypeError, ValueError, AttributeError, SyntaxError, RecursionError):
        pass
    return None


def construction_refusal(patch, source, basis, construction):
    """Identify a refused statement site in the construction actually attempted."""
    site = patch.get("site")
    if not isinstance(site, dict) or patch["code"] not in {"interface:body_ast", "construction:declaration"}:
        return None
    return {"code": patch["code"], "source_sha256": interface_transition.source_sha256(source),
            "basis": basis, "site": site,
            "scope": (construction.get("scope") or [construction["method"]]) if construction else patch.get("proposal_methods"),
            "form": "fixed_module_import" if construction and construction.get("fixed_module_import")
            else "scoped_body" if construction else "open_class"}


def same_construction_refusal(first, second):
    if first is None or second is None:
        return False
    return all(first[key] == second[key] for key in ("source_sha256", "basis", "scope", "form")) and all(
        first["site"].get(key) == second["site"].get(key)
        for key in ("method", "statement", "category", "direct", "import")
    )


def prepare_module_import(source, shape, frame, refusal, *, basis):
    """Admit a module binding via the ordinary patch checker, never the body grammar."""
    try:
        if (refusal["basis"] != basis or not basis
                or refusal["source_sha256"] != interface_transition.source_sha256(source)
                or refusal["form"] == "fixed_module_import"):
            return None
        site = refusal["site"]
        method = site["method"]
        scope = refusal["scope"] or [method]
        if method not in scope or method not in shape["signatures"] or not site["direct"]:
            return None
        nodes = ast.parse(site["import"]).body
        if (len(nodes) != 1 or not isinstance(nodes[0], (ast.Import, ast.ImportFrom))
                or type(nodes[0]).__name__ != site["category"]):
            return None
        imports = ast.unparse(nodes[0])
        # Preflight only the declaration and module plan; these pass statements
        # are never observed and are not a behavioral candidate.
        if interface_shape.apply_patch(
            frame["source"], source, frame["module"],
            imports + "\n" + shape["signatures"][method] + "\n    pass", frame.get("methods"),
        )["outcome"] != "written":
            return None
        tree, _ = interface_shape._module(source)
        known = {interface_shape._import_key(n, a) for n in tree.body
                 if isinstance(n, (ast.Import, ast.ImportFrom)) for a in n.names}
        already_bound = all(interface_shape._import_key(nodes[0], a) in known for a in nodes[0].names)
        binding = {"statement": imports, "standing": "existing" if already_bound else "module_only"}
        warrant = {"type": "checked_construction_form", "refusal": refusal, "binding": binding,
                   "behavior_authority": False}
        plan = prepare_scope(source, shape, scope, warrant=warrant, use_declaration=True)
        if plan is None:
            return None
        plan["fixed_module_import"] = binding
        parts = plan.get("part_plans", {method: plan})
        for part in parts.values():
            part["fixed_module_import"] = binding
        plan["instruction"] = (
            "The editor supplies this binding at module scope: " + imports + ". "
            "Use its bound names directly. Do not put imports or class declarations in method bodies. "
            + ("Return a JSON object keyed by only the scoped methods you change, with their bodies as strings."
               if "part_plans" in plan else "Return a JSON object with one string field named body, containing only the replacement statements.")
        )
        return plan
    except (KeyError, TypeError, AttributeError, SyntaxError, ValueError, RecursionError):
        return None


def _fields(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate fields in method proposal.")
    return result


def render(raw, construction):
    if "part_plans" not in construction:
        return method_construction.render(raw, construction)
    try:
        text = raw.strip()
        data = json.loads(text, object_pairs_hook=_fields)
    except (AttributeError, TypeError, ValueError) as error:
        return _refusal("reply", str(error))
    if not isinstance(data, dict) or not data:
        return _refusal("reply", "Supply a nonempty JSON object keyed by method name.")
    scope = construction["scope"]
    unknown = [k for k in data if k not in scope]
    if unknown:
        return _refusal(
            "scope",
            "Unscoped method names: " + ", ".join(sorted(unknown)),
            method=min(unknown),
        )
    for key, value in data.items():
        if not isinstance(value, str) or not value.strip():
            return _refusal(
                "reply", "Body for " + key + " must be a nonempty string.", method=key
            )
    chunks = []
    for name in scope:
        if name not in data:
            continue
        out = method_construction.render(
            json.dumps({"body": data[name]}), construction["part_plans"][name]
        )
        if isinstance(out, dict):
            return dict(out, method=name)
        chunks.append(out)
    return "\n".join(chunks)
