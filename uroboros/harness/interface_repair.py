"""Project independent observations into the next supplied-class writer request.

assess measures the exact attempted source. render quotes advisory findings
for the writer. focus_methods enumerates competing edit locations; only a new
execution can establish what a proposed edit actually changes.
"""

from . import history_contrast, source_diagnostics, state_repair_guidance


def assess(path, spec, shape, semantics, measured, digest, *, focus):
    module = spec["interface"]["module"]
    supporting = (path.with_name(f"{module}.py"),) if module else ()
    static = source_diagnostics.observe(path, support_paths=supporting)
    result = {"source_sha256": digest, "static": static}
    if (
        focus
        and measured["code"] == "interface:observed"
        and static["source_sha256"] == digest
    ):
        histories = semantics["histories"]
        result["contrast"] = history_contrast.project(measured, histories)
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
    for channel in ("contrast", "state_access"):
        finding = evidence.get(channel, {})
        if finding.get("standing") == "advisory":
            lines.append(finding["writer_hint"])
    if not lines:
        return ""
    return (
        f"\nInspection of measured source {digest}. Use relevant findings to choose a change. "
        "The public history determines the required behavior.\n" + "\n".join(lines)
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
            ]
        )
    )


def next_construction(evidence, source, shape, tried):
    from . import method_construction

    for method in focus_methods(evidence):
        key = (evidence["source_sha256"], method)
        if key in tried or method not in shape["signatures"]:
            continue
        plan = method_construction.prepare(source, shape["class_name"], method, key[0])
        if plan:
            return plan
    return None
