"""Project independent observations into the next supplied-class writer request.

assess measures the exact attempted source. render quotes advisory findings.
The production caller keeps declarations fixed from the first call. A checked
direct import refusal can supply a module binding under those declarations.
A checked lookup carries its incumbent node and structural path into the
production expression or binding slot.
Only an exact history/runtime/static join opens a checked binding prerequisite;
binding_check reports the fresh outcome separately from the expected effect.
"""

import ast
import hashlib
import json
from pathlib import Path

from . import (
    history_contrast,
    interface_shape,
    method_construction,
    receiver_ast,
    source_diagnostics,
    state_contract,
    state_repair_guidance,
    test_repair_evidence,
)


def assess(path, spec, shape, semantics, measured, digest, *, focus, prior_source=None, basis=None):
    module = spec["interface"]["module"]
    supporting = (path.with_name(f"{module}.py"),) if module else ()
    static = source_diagnostics.observe(path, support_paths=supporting)
    result = {"source_sha256": digest, "source_path": str(path.resolve()), "static": static}
    if (
        focus
        and measured["code"] == "interface:observed"
        and static["source_sha256"] == digest
    ):
        histories = semantics["histories"]
        result["supplied_test"] = test_repair_evidence.project(
            path, path.read_text(), shape["class_name"], spec["interface"].get("tests", {}), measured,
            source_sha256=digest, editable_methods=shape["signatures"], prior_source=prior_source,
        )
        result["contrast"] = history_contrast.project(measured, histories, basis=basis, source_sha256=digest)
        result["state_access"] = state_repair_guidance.diagnose(
            path.read_text(),
            shape["class_name"],
            measured,
            histories,
            measured_sha256=digest,
            editable_methods=shape["signatures"],
        )
    return result


def render(evidence):
    """Limit prompt size while preserving the full structured receipt beside the source."""
    digest = evidence["source_sha256"]
    static = evidence["static"]
    lines = []
    if static["source_sha256"] == digest:
        for tool, report in static["tools"].items():
            if report["standing"] != "findings":
                continue
            for finding in report["findings"][:3]:
                location = finding["start"]
                lines.append(
                    f"{tool} {finding['code']} at {finding['path']}:{location['line']}:{location['column']}: "
                    + finding["message"][:400]
                )
    for channel in ("contrast", "state_access", "supplied_test"):
        finding = evidence.get(channel, {})
        if finding.get("standing") == "advisory":
            lines.append(finding["writer_hint"])
    if not lines:
        return ""
    return (
        f"\nInspection of measured source {digest}. Use relevant findings to choose a change. "
        "Use the supplied history and test under their own stated comparisons.\n" + "\n".join(lines)
    )


def focus_methods(evidence):
    """Order locations by passing-history contrast, then by the observed receiver trace."""
    contrast = evidence.get("contrast", {})
    access = evidence.get("state_access", {})
    return list(
        dict.fromkeys(
            [
                *contrast.get("distinguishing_methods", ()),
                *access.get("editable_methods", ()),
                *evidence.get("supplied_test", {}).get("editable_methods", ()),
            ]
        )
    )


def signature_construction(frame, source, shape, patch, basis):
    """Change the reply form on the first exact header refusal, not the program."""
    try:
        headers = interface_shape.fixed_headers(frame["source"], source, frame["module"], frame.get("methods"))
    except (interface_shape._Refusal, SyntaxError, ValueError, RecursionError):
        return None
    if (patch["code"] != "interface:signature_change" or not basis
            or headers.get(patch.get("method")) != patch.get("detail")):
        return None
    warrant = {
        "type": "fixed_signature_cells", "behavior_basis": basis, "behavior_authority": False,
        "refusal": {"code": patch["code"], "method": patch["method"],
                    "expected": patch["detail"], "offered": patch["offered"]},
    }
    return method_construction.fixed_plan(source, shape["class_name"], headers, warrant)


def fixed_import_construction(frame, source, plan, refusal):
    """Preflight an explicitly refused import without executing the refused body."""
    warrant = plan["warrant"]
    basis = warrant.get("behavior_basis") or warrant.get("refusal", {}).get("basis")
    if (refusal["basis"] != basis or refusal["source_sha256"] != plan["source_sha256"]
            or plan["source_sha256"] != hashlib.sha256(source.encode()).hexdigest()):
        return None
    site = refusal["site"]
    name = site["method"]
    headers = plan.get("fixed_headers")
    if headers is None:
        declarations = interface_shape.fixed_headers(frame["source"], source, frame["module"], frame.get("methods"))
        headers = {method: declarations[method] for method in plan["scope"]}
    if name not in headers or not site["direct"] or "import" not in site:
        return None
    imports = ast.parse(site["import"]).body
    if len(imports) != 1 or not isinstance(imports[0], (ast.Import, ast.ImportFrom)):
        return None
    prior = plan.get("fixed_module_import")
    statement = ast.unparse(imports[0])
    if prior:
        if statement in prior["statement"].splitlines():
            return None
        statement = prior["statement"] + "\n" + statement
    if interface_shape.apply_bodies(
        frame["source"], source, frame["module"], {name: [ast.Pass()]},
        ast.parse(statement).body, frame.get("methods"),
    )["outcome"] != "written":
        return None
    binding = {"statement": statement, "standing": "module_only"}
    warrant = {"type": "checked_construction_form", "refusal": refusal, "binding": binding,
               "behavior_authority": False, "prior_form": plan["warrant"]}
    return method_construction.fixed_plan(source, plan["class_name"], headers, warrant, binding=binding)


HISTORIES_FORMAT = "receiver_histories/2"


def histories_sha256(histories, *, legacy=False):
    """Identify the exact ordered payload the receiver observer executed."""
    wire = _wire(histories) if legacy else json.dumps(
        [HISTORIES_FORMAT, histories], ensure_ascii=False, allow_nan=False,
    )
    return hashlib.sha256(wire.encode()).hexdigest()


def _wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _exact_execution(measured, digest, histories, observer):
    receipt = measured.get("receiver_execution")
    if not isinstance(receipt, dict) or not observer or measured.get("code") != "interface:observed":
        return False
    format_ = receipt.get("histories_format")
    if format_ not in (None, HISTORIES_FORMAT):
        return False
    required = {
        "source_sha256": digest, "histories_sha256": histories_sha256(histories, legacy=format_ is None),
        "observer_sha256": observer,
    }
    if format_ is not None:
        required["histories_format"] = HISTORIES_FORMAT
    return receipt == required


def _prefix_row(measured, row_id, histories):
    """Join the row to the executed public prefix, not the observation count."""
    try:
        kind, h, s = row_id.split(":")
        h, s = int(h), int(s)
        if kind != "history" or not 0 <= h < len(histories) or not 0 <= s < len(histories[h]["steps"]):
            return None
        history = histories[h]
        prefix = history["steps"][:s + 1]
        rows = {row["id"]: row for row in measured["rows"]}
        if len(rows) != len(measured["rows"]):
            return None
        for i, step in enumerate(prefix):
            row = rows[f"history:{h}:{i}"]
            if (type(row.get("prefix_length")) is not int or row["prefix_length"] != i + 1
                    or json.dumps(row.get("step"), ensure_ascii=False) != json.dumps(step, ensure_ascii=False)
                    or (row["status"] not in {"passed", "contradicted", "unjudged"}
                        and not state_contract.unencoded_return(row))
                    or not isinstance(row.get("observed"), dict)):
                return None
        return row, history.get("construct", {"args": [], "kwargs": {}}), prefix
    except (KeyError, AttributeError, TypeError, ValueError):
        return None


def binding_key(warrant):
    site = warrant["site"]
    return (warrant["source_sha256"], warrant["behavior_basis"], warrant["row"], site["qualname"],
            site["line"], site["column"], site["name"])


def binding_prerequisite(evidence, source, path, spec, shape, measured, histories, basis, observer, tried, *, archival=False,
                         row_id=None):
    """A checked failed lookup plus a source-bound static reference opens its owning method."""
    digest = hashlib.sha256(source.encode()).hexdigest()
    if (not basis or evidence.get("source_sha256") != digest
            or not _exact_execution(measured, digest, histories, observer)):
        return None
    frame = spec["interface"]
    module = frame["module"]
    support = {module + ".py": hashlib.sha256(frame["source"].encode()).hexdigest()} if module else {}
    _, cls = interface_shape._module(source)
    members = interface_shape._members(cls, interface=False)
    active = shape["signatures"]
    for row in measured["rows"]:
        if row_id is not None and row["id"] != row_id:
            continue
        site = row.get("undefined_load")
        if (row["status"] != "contradicted" or row.get("observed") != {"raises": "NameError"}
                or not isinstance(site, dict) or site.get("path") != str(Path(path).resolve())):
            continue
        joined = _prefix_row(measured, row["id"], histories)
        if joined is None:
            continue
        _, construct, prefix = joined
        final = prefix[-1]
        if final["method"] not in active or "expect" not in final or final["expect"] == row["observed"]:
            continue
        # The throwing frame may be a lexical helper or another active method.
        owner = site.get("qualname", "").split(".<locals>.", 1)[0]
        method = owner.removeprefix(cls.name + ".")
        if owner != f"{cls.name}.{method}" or method not in active or method not in members:
            continue
        slot = receiver_ast.binding_slot(members[method].body, site)
        if slot is None:
            continue
        findings = source_diagnostics.undefined_reference(evidence["static"], source, Path(path).name, site, support=support)
        if not findings:
            continue
        warrant = {
            "type": "checked_binding_prerequisite", "standing": "checked_lookup_failure_not_effect_cause",
            "source_sha256": digest, "behavior_basis": basis, "observer_sha256": observer,
            "method": method, "class_name": cls.name, "site": site, "slot": slot, "corroboration": findings,
            "row": row["id"], "construct": construct, "prefix": prefix, "observed": row["observed"],
            "observation_sha256": hashlib.sha256(_wire(row).encode()).hexdigest(),
            "expected": final["expect"], "receiver_change": row.get("receiver_change"),
            "protected": sorted(r["id"] for r in measured["rows"] if r["status"] == "passed"),
        }
        if binding_key(warrant) not in tried:
            headers = {method: active[method]}
            if archival:
                return method_construction.fixed_plan(source, cls.name, headers, warrant)
            return {"scope": [method], "source_sha256": digest, "fixed_headers": headers, "warrant": warrant}
    return None


def binding_check(warrant, measured, digest, histories, basis, observer):
    """Classify the same checked call after repair, separately from its expected effect."""
    if (basis != warrant["behavior_basis"] or observer != warrant["observer_sha256"]
            or not _exact_execution(measured, digest, histories, observer)):
        return None
    joined = _prefix_row(measured, warrant["row"], histories)
    if joined is None:
        return None
    row, construct, prefix = joined
    if _wire((construct, prefix)) != _wire((warrant["construct"], warrant["prefix"])):
        return None
    observed = row["observed"]
    execution = "lookup_not_discharged"
    if "return" in observed or state_contract.unencoded_return(row):
        execution = "returned"
    elif "raises" in observed and observed != warrant["observed"]:
        execution = "different_exception"
    elif site := row.get("undefined_load"):
        # A fresh NameError has its own site; even a same-spelled load need
        # not be the same lexical reference. Do not infer a behavioral gain.
        execution = "lookup_not_discharged" if all(
            site.get(k) == warrant["site"].get(k)
            for k in ("name", "qualname", "line", "column", "end_line", "end_column")
        ) else "different_lookup_failure"
    return {"type": "checked_binding_followup", "row": row["id"], "behavior_basis": basis,
            "observer_sha256": observer, "before_source_sha256": warrant["source_sha256"], "source_sha256": digest,
             "execution": execution, "before": warrant["observed"], "after": observed,
             "undefined_load": row.get("undefined_load"),
                   "effect": {"status": state_contract.observed_verdict(row), "expected": warrant["expected"],
                       "receiver_change": row.get("receiver_change")}}


def binding_progress(previous, followup, next_route, before, after, *, edit=None):
    """Extend only a checked trial: disjointness is relative to method ownership."""
    if next_route is None or followup is None:
        return False
    new = next_route["warrant"]
    if (followup["execution"] != "different_lookup_failure"
            or followup["before_source_sha256"] != previous["source_sha256"]
            or followup["effect"]["status"] != "contradicted" or new["source_sha256"] != followup["source_sha256"]
            or new["site"] != followup["undefined_load"]
            or any(new[k] != previous[k] for k in ("class_name", "row", "construct", "prefix",
                                                   "behavior_basis", "observer_sha256", "protected"))):
        return False
    if edit is not None:
        return receiver_ast.disjoint_binding_trial(before, after, previous, new, edit)
    old_path, new_path = previous["slot"]["path"], new["slot"]["path"]
    common = min(len(old_path), len(new_path))
    disjoint = previous["method"] != new["method"] or old_path[:common] != new_path[:common]
    return disjoint and receiver_ast.same_outside_slot(
        before, after, previous["method"], previous["slot"],
    )


def next_construction(evidence, source, shape, tried):
    for method in focus_methods(evidence):
        key = (evidence["source_sha256"], method)
        if key in tried or method not in shape["signatures"]:
            continue
        plan = method_construction.prepare(source, shape["class_name"], method, key[0])
        if plan:
            return plan
    return None
