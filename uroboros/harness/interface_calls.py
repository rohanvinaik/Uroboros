"""Prepare a measured class-writer call with an explicit receiver AST wire plan.

The call receives the same receiver contract as the observer. A narrowed method
uses its own teaching-set measurement and reply form. A group of methods uses the
whole measured histories and its own scoped reply form. Each returned budget
describes the exact messages and wire options it sized. A Python suite plan
has a receipt schema and no backend response format. Exact-site plans send
their structured schema. prepare_archive and decode_archive retain the
historical text wire.
"""

import hashlib
import json

from . import (
    interface_budget,
    method_construction,
    model,
    receiver_ast,
    receiver_repair_move,
    receiver_specification,
)


def _basis_text(receipt):
    full = receipt["full"]
    residual = receipt.get("residual")
    text = (
        "\nWithin the supplied receiver histories, the minimum teaching-set size has "
        f"standing {full['standing']} (bounds {full.get('lower')} to {full.get('upper')})."
    )
    if residual and residual.get("chosen_histories"):
        text += (
            " Examples covering the measured contradictions in this scope: "
            + json.dumps(residual["chosen_histories"])
            + "."
        )
        witness = receiver_specification.checked_witness(receipt)
        if witness:
            step = witness["prefix"][-1]
            text += (f" At {witness['id']}, {step['method']}({step['args']!r}, {step['kwargs']!r}) "
                     f"must produce {witness['expect']!r}; the observer recorded {witness['observed']!r} "
                     f"on selected source {witness['source_sha256']}.")
    return text


def prepare(*args, wire_plan, **kwargs):
    if not isinstance(wire_plan, dict) or wire_plan.get("schema") is None:
        raise TypeError("production receiver requests require an AST wire plan")
    return _prepare(*args, wire_plan=wire_plan, **kwargs)


def prepare_archive(*args, **kwargs):
    return _prepare(*args, wire_plan=None, **kwargs)


def _prepare(
    model_key,
    profile,
    spec,
    shape,
    semantics,
    messages,
    selected_measurement,
    digest,
    thinking,
    previous_limit,
    previous_telemetry,
    construction,
    whole,
    *,
    wire_plan,
    minimum_reply=None,
):
    fixed = construction.get("fixed_headers") if construction else None
    group = bool(construction) and (fixed is not None or "part_plans" in construction)
    method = construction["method"] if construction and not group else None
    measure = (
        whole
        if method is None
        else receiver_specification.measure(
            semantics["histories"],
            selected_measurement,
            source_sha256=digest,
            method=method,
        )
    )
    messages = [dict(m) for m in messages]
    # The preserved user message ends with the class-specific submission direction.
    instruction = f"Submit methods for {shape['class_name']}."
    content = messages[-1]["content"].removesuffix(instruction)
    if wire_plan is not None:
        messages[0]["content"] = wire_plan["instruction"]
        submission = "the changed method definitions" if receiver_ast.python_surface(wire_plan) else "the typed slots"
        instruction = f"Submit {submission} for {shape['class_name']}."
        identity = {key: wire_plan[key] for key in ("source_sha256", "behavior_basis", "scope", "site")}
        content += "\nAST construction identity:\n" + json.dumps(identity, ensure_ascii=False)
    elif construction:
        messages[0]["content"] = (
            (
                "Implement the specified Python methods of the current class. Use the contract and "
                "the observed history to choose the method bodies. "
            )
            if group
            else (
                "Implement the specified Python method of the current class. Use the contract and "
                "the observed history to choose the method body. "
            )
        ) + construction["instruction"]
        if construction.get("warrant", {}).get("state_contrast"):
            messages[0]["content"] = (
                "Edit only the methods named in the JSON schema. The user message shows the retained source "
                "and two measurements of the same history. Satisfy the requirements together. Return one JSON "
                "object. Each key names a method you change, and each value contains only that method's Python "
                "statements, starting with the first statement. Omit method headers, other methods and commentary."
            )
        if group:
            instruction = (
                f"Submit the bodies for {shape['class_name']}: "
                + ", ".join(construction["scope"])
                + "."
            )
        else:
            instruction = f"Submit the body for {shape['class_name']}.{method}."
    messages[-1]["content"] = content + _basis_text(measure) + "\n" + instruction
    schema = None
    if wire_plan is not None:
        schema = receiver_ast.response_schema(wire_plan)
        fixed = wire_plan["headers"]
        form = interface_budget.ast_form(
            site=wire_plan["site"] is not None, scoped=construction is not None, version=wire_plan["version"],
        )
    elif group:
        schema = construction["schema"]
        form = interface_budget.GROUP_BODY
    elif construction:
        schema = construction["schema"]
        form = interface_budget.SINGLE_BODY
    else:
        form = interface_budget.OPEN_CLASS
    sizing = interface_budget.plan(
        model_key,
        profile,
        spec,
        {**shape, "signatures": fixed} if fixed is not None else shape,
        semantics,
        messages,
        thinking=thinking,
        form=form,
        schema=schema,
        previous_limit=previous_limit,
        receiver_sigma=measure,
        method=method,
        previous_telemetry=previous_telemetry,
        minimum_reply=minimum_reply,
        scope=(wire_plan["schema"]["methods"] if receiver_ast.python_surface(wire_plan) else wire_plan["scope"])
        if wire_plan is not None else list(construction["scope"]) if group else None,
    )
    if sizing["outcome"] != "ready":
        return sizing, None
    api = model.resolve_api(profile.get("api", ""))
    payload, _ = model.request_payload(
        api,
        profile["name"],
        messages,
        schema,
        sizing["options"],
        thinking,
        profile.get("keep_alive", "5m"),
    )
    if api == "ollama":
        payload["stream"] = True
    return sizing, (
        api,
        model.resolve_endpoint(api, profile.get("endpoint", "")),
        payload,
    )


def decode(frame, baseline, raw, wire_plan, *, basis):
    return receiver_ast.decode(frame, baseline, raw, wire_plan, basis=basis)


def decode_archive(frame, baseline, raw, construction, *, basis=None):
    from . import interface_shape

    if construction:
        digest = construction.get("source_sha256")
        if (
            not isinstance(baseline, str)
            or digest != hashlib.sha256(baseline.encode()).hexdigest()
        ):
            return {
                "outcome": "refused",
                "code": "construction:source",
                "detail": "The construction plan does not match the baseline source.",
            }
        binding = construction.get("fixed_module_import")
        if binding is not None and (
            basis is None or construction.get("warrant", {}).get("refusal", {}).get("basis") != basis
        ):
            return {"outcome": "refused", "code": "construction:basis",
                    "detail": "The fixed module binding does not match the construction basis."}
        if "fixed_headers" in construction:
            warrant = construction["warrant"]
            expected_basis = warrant.get("behavior_basis") or warrant.get("refusal", {}).get("basis")
            if not basis or basis != expected_basis:
                return {"outcome": "refused", "code": "construction:basis",
                        "detail": "The body cells do not match the construction basis."}
            cells = method_construction.fixed_cells(raw, construction)
            if isinstance(cells, dict):
                return cells
            bodies, imports = cells
            if (warrant["type"] == "checked_binding_prerequisite"
                    and not method_construction.binding_edit_allowed(baseline, construction, bodies, imports)):
                return {"outcome": "refused", "code": "construction:binding_edit",
                        "detail": "Change only the witnessed load or supply its concrete binding."}
            return interface_shape.apply_bodies(
                frame["source"], baseline, frame["module"], bodies, imports, frame.get("methods"),
            )
        if "part_plans" in construction:
            raw = receiver_repair_move.render(raw, construction)
        else:
            raw = method_construction.render(raw, construction)
        if isinstance(raw, dict):
            return raw
        if binding is not None:
            raw = binding["statement"] + "\n" + raw
    return interface_shape.apply_patch(
        frame["source"], baseline, frame["module"], raw, frame.get("methods")
    )
