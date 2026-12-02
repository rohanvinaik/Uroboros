"""Prepare a measured class-writer call with an explicit receiver AST wire plan.

The call receives the observer's receiver contract. A narrowed method uses
its own measurement. A group uses all measured histories. The budget
describes the actual request. Live definitions and expressions use Python text.
The original body-only repair form takes Python strings in a short envelope.
Older grammars remain available to verify recorded calls.
Broad Python requests share the original system instructions. Additional
evidence and checked exclusions travel in the user message.
"""

import ast
import hashlib
import json

from . import (
    interface_budget,
    method_construction,
    model,
    receiver_ast,
    receiver_communication,
    receiver_repair_move,
    receiver_specification,
)

NATURAL_OPENING = "receiver_natural_opening/1"
PUBLIC_WRITER = "receiver_python_writer/1"
PUBLIC_OPENING = "receiver_python_opening/1"
OPEN_CLASS_INSTRUCTION = (
    "Implement Python instance methods for a supplied class. The editor keeps every method you omit. "
    "Return one Python code block containing the complete definitions of the new or changed methods, "
    "including __init__ if needed. You may define helper methods. Keep the declared parameter names and signatures. "
    "Choose the representation yourself. Implement the general requirements for arbitrary valid inputs. "
    "Preserve earlier behavior. Do not repeat the interface, its docstrings, or tests."
)


def request_sha256(payload):
    return hashlib.sha256(json.dumps(payload, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def basis_message(messages, class_name, measurement):
    """Add the measured witness to the ordinary natural-language format."""
    text = f"Submit methods for {class_name}."
    draft = [dict(m) for m in messages]
    base = draft[-1]["content"].removesuffix(text)
    draft[-1]["content"] = base + _basis_text(measurement) + "\n" + text
    return draft


def scoped_body_instruction(construction):
    if construction.get("warrant", {}).get("state_contrast"):
        return (
            "Edit only the methods named in the JSON schema. The user message shows the retained source "
            "and two measurements of the same history. Satisfy the requirements together. Return one JSON "
            "object. Each key names a method you change, and each value contains only that method's Python "
            "statements, starting with the first statement. Omit method headers, other methods and commentary."
        )
    methods = "methods" if "fixed_headers" in construction or "part_plans" in construction else "method"
    return (f"Implement the specified Python {methods} of the current class. Use the contract and "
            f"the observed history to choose the method {'bodies' if methods == 'methods' else 'body'}. "
            + construction["instruction"])


def checked_exclusion_text(plan):
    digests = sorted({item["ast_sha256"] for item in plan["exclusions"]})
    return receiver_ast.EXCLUSION_WIRE_PREFIX + ", ".join(digests) if digests else ""


def scoped_repair_messages(messages, class_name, wire_plan, measurement):
    """Apply the issued Python edit permissions to the checked repair display."""
    draft = [dict(m) for m in messages]
    instruction = ("Return only complete Python definitions for the changed methods in this scope: "
                   + ", ".join(wire_plan["scope"]) + ". Keep the declared headers. "
                   "Use the read-only context to preserve the receiver's existing representation and behavior.")
    if wire_plan["schema"]["imports"]:
        instruction += " Put any needed admitted imports above the methods."
    if excluded := checked_exclusion_text(wire_plan):
        instruction += "\n" + excluded
    draft[0]["content"] = instruction + "\nFixed headers:\n" + "\n".join(wire_plan["headers"].values())
    text = f"Submit methods for {class_name}."
    draft[-1]["content"] = (draft[-1]["content"].removesuffix(text) + _basis_text(measurement)
                            + f"\nSubmit the changed method definitions for {class_name}.")
    return draft


def ordinary_opening_epoch(decision, measured, source):
    """The ordinary epoch's baseline status repeats the checked public obligations."""
    if decision is None:
        return True
    evidence = decision.get("evidence", {})
    public = {row["id"] for row in measured["rows"] if row["id"].startswith("history:")}
    return (decision["code"] == "semantic_epoch:ready" and decision["action"] == "repair"
            and decision.get("construction_requirement") is None and evidence.get("reason") == "contradicted_behavior"
            and evidence.get("source") == source and evidence.get("adopted") == source
            and set(evidence.get("obligations", ())) <= public
            and not evidence.get("gained") and not evidence.get("lost"))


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


def writer_messages(messages, class_name, measure, construction, wire_plan, *, rendering, group, method):
    """Apply exactly one reply form to prepared source and evidence messages."""
    messages = [dict(m) for m in messages]
    # The preserved user message ends with the class-specific submission direction.
    instruction = f"Submit methods for {class_name}."
    content = messages[-1]["content"].removesuffix(instruction)
    body_plan = wire_plan.get("body_plan") if wire_plan is not None else None
    if body_plan is not None and rendering == receiver_communication.CHECKED_REPAIR:
        raise ValueError("An earlier body form uses its original scoped request.")
    if rendering == receiver_communication.CHECKED_REPAIR:
        if not receiver_ast.python_surface(wire_plan) or construction is None:
            raise ValueError("A checked repair requires a scoped Python suite plan.")
        messages = scoped_repair_messages(messages, class_name, wire_plan, measure)
    elif rendering == NATURAL_OPENING:
        if not receiver_ast.python_surface(wire_plan) or construction is not None:
            raise ValueError("The natural opening requires a broad Python suite plan.")
    elif rendering == PUBLIC_OPENING:
        if (wire_plan["version"] != receiver_ast.CURRENT_VERSION or not receiver_ast.python_surface(wire_plan)
                or not wire_plan["schema"]["helpers"] or construction is not None):
            raise ValueError("The public opening requires a broad Python suite plan.")
        messages[0]["content"] = OPEN_CLASS_INSTRUCTION
        if excluded := checked_exclusion_text(wire_plan):
            content += "\n" + excluded + "\n"
    elif wire_plan is not None and wire_plan["version"] == receiver_ast.CURRENT_VERSION and not wire_plan.get("body_plan"):
        if wire_plan["site"] is not None:
            messages[0]["content"] = wire_plan["instruction"]
            content += "\nReplace this expression: " + ast.unparse(receiver_ast.site_incumbent(wire_plan)) + "\n"
            instruction = "Submit the replacement expression."
        else:
            messages[0]["content"] = wire_plan["instruction"]
            instruction = f"Submit methods for {class_name}."
    elif wire_plan is not None and not wire_plan.get("body_plan"):
        messages[0]["content"] = wire_plan["instruction"]
        submission = "the changed method definitions" if receiver_ast.python_surface(wire_plan) else "the typed slots"
        instruction = f"Submit {submission} for {class_name}."
        identity = {key: wire_plan[key] for key in ("source_sha256", "behavior_basis", "scope", "site")}
        content += "\nAST construction identity:\n" + json.dumps(identity, ensure_ascii=False)
    elif construction:
        if body_plan is not None:
            construction = body_plan
        messages[0]["content"] = scoped_body_instruction(construction)
        if group:
            instruction = (
                f"Submit the bodies for {class_name}: "
                + ", ".join(construction["scope"])
                + "."
            )
        else:
            instruction = f"Submit the body for {class_name}.{method}."
    if rendering != receiver_communication.CHECKED_REPAIR:
        messages[-1]["content"] = content + _basis_text(measure) + "\n" + instruction
    return receiver_communication.with_exclusions(messages, wire_plan)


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
    rendering=None,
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
    if callable(messages):
        messages = messages(plan=wire_plan)
    messages = writer_messages(messages, shape["class_name"], measure, construction, wire_plan,
                               rendering=rendering, group=group, method=method)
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
