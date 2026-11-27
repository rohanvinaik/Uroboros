"""Prepare one measured, budgeted class-writer call and decode its construction.

The call receives the same receiver contract as the observer. A narrowed method
uses its own teaching-set measurement and reply form. Each returned budget
describes the exact messages and wire options it sized.
"""

import json

from . import interface_budget, method_construction, model, receiver_specification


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


def prepare(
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
):
    method = construction["method"] if construction else None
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
    if construction:
        messages[0]["content"] = (
            "Implement the specified Python method of the current class. Use the contract and "
            "the observed history to choose the method body. "
            + construction["instruction"]
        )
        instruction = f"Submit the body for {shape['class_name']}.{method}."
    messages[-1]["content"] = content + _basis_text(measure) + "\n" + instruction
    schema = construction["schema"] if construction else None
    form = interface_budget.SINGLE_BODY if construction else interface_budget.OPEN_CLASS
    sizing = interface_budget.plan(
        model_key,
        profile,
        spec,
        shape,
        semantics,
        messages,
        thinking=thinking,
        form=form,
        schema=schema,
        previous_limit=previous_limit,
        receiver_sigma=measure,
        method=method,
        previous_telemetry=previous_telemetry,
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
    return sizing, (
        api,
        model.resolve_endpoint(api, profile.get("endpoint", "")),
        payload,
    )


def decode(frame, baseline, raw, construction):
    from . import interface_shape

    if construction:
        raw = method_construction.render(raw, construction)
        if isinstance(raw, dict):
            return raw
    return interface_shape.apply_patch(
        frame["source"], baseline, frame["module"], raw, frame.get("methods")
    )
