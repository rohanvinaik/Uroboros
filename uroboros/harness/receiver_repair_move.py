"""Scoped receiver repair move: wire checked evidence into a bounded edit scope.

prepare builds a single or group plan from an observed contradiction.
prepare_scope is the shared construction for a declared scope of existing methods.
prepare_patch_reissue asks again for form-only patch failures.
render validates a model reply and reuses method_construction.render.
Scope proof is advisory only; no cause is asserted.
"""

import ast
import hashlib
import json

from . import method_construction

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
    return isinstance(observed, dict) and ("return" in observed or "raises" in observed)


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
        if r.get("status") == "contradicted"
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
