"""Reserve a receiver writer's output against measurements of its own reply form.

score() counts original declarations, supplied test AST, editable headers and
grounded calls before code generation. It excludes candidate bodies and repair
feedback. plan() sizes the assembled prompt separately. Finite receiver point-fault
σ routes calls within its own regime. Open-world program-reference σ stays separate.
"""

import ast
import hashlib
import json
import math

from . import budget, contract, model

BASIS = "receiver-contract-structure-v1"
OPEN_CLASS = "receiver:open-class-source-v1"
SINGLE_BODY = "receiver:single-body-v1"
_HTTP_SECONDS = 420


def score(spec, shape, semantics, *, method=None):
    frame = spec["interface"]
    tree = ast.parse(frame["source"])
    # The in-place form can supply an already implemented class. Its solution
    # bodies cannot determine the reservation for a yet-unwritten reply.
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            node.body = [ast.Pass()]
    tests = frame.get("tests", {})
    histories = [
        {
            "construct": history.get("construct", {"args": [], "kwargs": {}}),
            "steps": [
                {k: v for k, v in step.items() if k != "source"}
                for step in history["steps"]
            ],
        }
        for history in semantics["histories"]
    ]
    headers = shape["signatures"]
    if method is not None:
        headers = {method: headers[method]}
    context = {
        "basis": BASIS,
        "brief": spec["prose"],
        "below": [{"source": ast.unparse(tree)}],
        "function": {
            "intent_test": {"source": "\n\n".join(tests[k] for k in sorted(tests))}
        },
        "editable_headers": {k: headers[k] for k in sorted(headers)},
        "receiver_histories": histories,
    }
    scored = budget.contract_score(context)
    if not isinstance(scored, dict):
        raise ValueError("budget_score:" + scored)  # noqa: TRY004 - a named parse/validation result
    digest = hashlib.sha256(
        json.dumps(context, ensure_ascii=True, allow_nan=False).encode()
    ).hexdigest()
    return {"basis": BASIS, "basis_sha256": digest, **scored}


def _routing(model_key, profile, form, thinking, rows, receipt):
    full = receipt["full"]
    regime = receipt["policy"]
    record = {**profile, "think": thinking, "write_calibration": {form: {"rows": rows}}}
    report = {
        "move": "call",
        "basis": "receiver_sigma_unavailable",
        "model": model_key,
        "form": form,
        "thinking": thinking,
        "sigma_regime": regime,
        "rows": len(rows),
        "eligible_rows": 0,
    }
    standing, value = full["standing"], full["sigma"]
    if standing == "exact" and type(value) is int and value >= 0:
        report.update(
            move=budget.route(model_key, record, form, sigma=value, regime=regime),
            basis="finite_receiver_sigma",
            eligible_rows=sum(
                r["sigma_regime"] == regime and r["sigma_reference"] >= value
                for r in rows
            ),
        )
    elif standing == "bounded":
        # The eligible historical rows change only immediately above a measured
        # threshold. A bounded σ warrants splitting only if every possible point does.
        low, high = full["lower"], full["upper"]
        if type(low) is int and type(high) is int and 0 <= low <= high:
            points = {
                low,
                high,
                *(
                    r["sigma_reference"] + 1
                    for r in rows
                    if low <= r["sigma_reference"] < high
                ),
            }
            moves = {
                budget.route(model_key, record, form, sigma=p, regime=regime)
                for p in points
            }
            report.update(
                move="decompose" if moves == {"decompose"} else "call",
                basis="finite_receiver_bounds",
                eligible_rows=None,
                possible_moves=sorted(moves),
            )
    return report


def _deadline(telemetry, allowance):
    """Extrapolate one length stop at its observed throughput, keeping the original timing slack."""
    base = {"seconds": _HTTP_SECONDS, "basis": "existing_interface_http_deadline"}
    if not telemetry or telemetry.get("done_reason") != "length":
        return base
    tokens, ms = telemetry.get("output_tokens"), telemetry.get("total_ms")
    if (
        type(tokens) is not int
        or tokens <= 0
        or type(ms) not in (float, int)
        or not math.isfinite(ms)
        or ms <= 0
    ):
        return base
    elapsed = ms / 1000
    slack = max(0.0, _HTTP_SECONDS - elapsed)
    return {
        "seconds": max(_HTTP_SECONDS, math.ceil(elapsed * allowance / tokens + slack)),
        "basis": "prior_length_total_ms_and_output_tokens",
        "previous_total_ms": ms,
        "previous_output_tokens": tokens,
    }


def plan(
    model_key,
    profile,
    spec,
    shape,
    semantics,
    messages,
    *,
    thinking,
    form=OPEN_CLASS,
    schema=None,
    previous_limit=None,
    previous_telemetry=None,
    receiver_sigma=None,
    method=None,
):
    """Return options for the wire and the exact sizing, routing and σ receipts."""
    from . import receiver_specification
    from ._interface_calibration import DATA

    report: dict = {
        "outcome": "refused",
        "code": "interface:budget",
        "program_sigma": {
            "sigma": None,
            "regime": None,
            "why": "receiver_histories:no_admissible_program_reference",
        },
    }
    if (
        form not in (OPEN_CLASS, SINGLE_BODY)
        or (form == OPEN_CLASS and schema is not None)
        or type(thinking) is not bool
    ):
        return {**report, "code": "interface:budget_form"}
    try:
        scored = score(spec, shape, semantics, method=method)
    except (KeyError, TypeError, ValueError, SyntaxError, RecursionError) as error:
        return {**report, "code": "interface:budget_score", "detail": str(error)}
    api = model.resolve_api(profile.get("api", ""))
    sized_messages = list(messages)
    if schema is not None:
        sized_messages.append({"content": json.dumps(schema, ensure_ascii=True)})
    prompt_chars = sum(len(m["content"]) for m in sized_messages)
    prompt_bytes = sum(
        len(m["content"].encode("utf-8", errors="surrogatepass"))
        for m in sized_messages
    )
    options = dict(profile.get("options") or {})
    maximum = profile.get("context_limit") or options.get("num_ctx")
    group = (
        DATA["models"].get(profile["name"], {})
        if DATA["basis"] == BASIS and DATA["api"] == api
        else {}
    )
    rows = group.get(form, [])
    measured = (
        receiver_sigma
        if receiver_sigma is not None
        else receiver_specification.measure(semantics["histories"], method=method)
    )
    if (
        measured.get("scope_method") != method
        or measured.get("policy") != DATA["sigma_regime"]
    ):
        return {**report, "code": "interface:budget_sigma_basis"}
    full = measured["full"]
    report["sigma"] = {
        **{
            k: full.get(k)
            for k in ("standing", "sigma", "lower", "upper", "distinctions")
        },
        "regime": measured["policy"],
        "basis_sha256": measured["basis_sha256"],
        "scope_method": method,
    }
    residual = measured.get("residual")
    report["residual_sigma"] = (
        None
        if residual is None
        else {
            **{
                k: residual.get(k)
                for k in ("standing", "sigma", "lower", "upper", "distinctions")
            },
            "regime": measured["policy"],
            "basis_sha256": measured["basis_sha256"],
            "scope_method": method,
            "source_sha256": measured.get("source_sha256"),
            "observation_counts": measured.get("observation_counts"),
        }
    )
    reports = [r for r in rows if r["thinking"] is thinking]
    positives = [r for r in reports if r["correct"] is True]
    exact = [
        r
        for r in positives
        if full["standing"] == "exact"
        and r.get("sigma_reference") == full["sigma"]
        and r.get("sigma_regime") == measured["policy"]
    ]
    matched = exact or positives
    if exact:
        conditioning = "exact_receiver_sigma"
    elif positives:
        conditioning = "same_form_fallback_no_exact_sigma_success"
    else:
        conditioning = "profile_no_same_form_success"
    route_rows = [
        r
        for r in reports
        if type(r.get("sigma_reference")) is int
        and r.get("sigma_regime") == measured["policy"]
    ]
    routing = _routing(model_key, profile, form, thinking, route_rows, measured)
    report.update(
        routing=routing,
        write_budget={
            **scored,
            "form": form,
            "thinking": thinking,
            "prompt_chars": prompt_chars,
            "prompt_bytes": prompt_bytes,
            "schema_included": schema is not None,
            "conditioning": conditioning,
            "matching_successes": len(exact),
            "same_form_successes": len(positives),
            "sigma_reference": full["sigma"],
            "sigma_regime": measured["policy"],
            "source": "profile",
            "reason": "uncalibrated",
            "num_predict": options.get("num_predict"),
        },
        context=None,
    )
    if routing["move"] == "decompose":
        return {**report, "outcome": "decompose", "code": "interface:decompose"}
    reservation = report["write_budget"]
    if matched:
        stats = budget.calibrate(matched, budget.DEFAULT_MARGIN)
        if not isinstance(stats, dict):
            return {**report, "code": "interface:budget_calibration", "detail": stats}
        cap = budget.write_cap(
            scored["score"],
            prompt_chars,
            {
                "tokens_per_point": stats["thinking" if thinking else "plain"],
                "chars_per_token": stats["chars_per_token"],
                "window": maximum,
                "overhead_tokens": contract._FRAMING_TOKENS,
            },
        )
        if isinstance(cap, str):
            return {**report, "code": "interface:budget_capacity", "detail": cap}
        options["num_predict"] = cap["num_predict"]
        low = min(row["score"] for row in matched)
        high = max(row["score"] for row in matched)
        reservation.update(
            **cap,
            source="measured",
            reason="independently_passed_form",
            rows=len(matched),
            margin=budget.DEFAULT_MARGIN,
            calibration_score_range=[low, high],
            extrapolated_score=not low <= scored["score"] <= high,
            tokens_per_point=stats["thinking" if thinking else "plain"],
            chars_per_token=stats["chars_per_token"],
            calibration_decisions=[row["decision_sha256"] for row in matched],
        )
    if type(options.get("num_predict")) is not int or options["num_predict"] <= 0:
        return {**report, "code": "interface:budget_profile"}
    if previous_limit is not None:
        larger = contract._larger_reply(
            {
                "write_budget": {"num_predict": previous_limit},
                "context": {"maximum": maximum, "prompt_bytes": prompt_bytes},
            },
            profile,
        )
        if larger is None:
            return {**report, "code": "interface:reply_budget_exhausted"}
        options["num_predict"] = max(options["num_predict"], larger)
        reservation.update(
            previous_limit=previous_limit,
            num_predict=options["num_predict"],
            retry="reply_budget",
        )
    options, context = model.context_budget(
        api, sized_messages, options, profile.get("context_limit")
    )
    report["context"] = context
    if context and not isinstance(context["num_ctx"], int):
        return {
            **report,
            "code": "interface:context_budget",
            "detail": context["num_ctx"],
        }
    if (
        context is None
        and isinstance(maximum, int)
        and prompt_bytes + options["num_predict"] + contract._FRAMING_TOKENS > maximum
    ):
        return {
            **report,
            "code": "interface:context_budget",
            "detail": "context_over_capacity",
        }
    deadline = _deadline(
        previous_telemetry if previous_limit is not None else None,
        options["num_predict"],
    )
    return {
        **report,
        "outcome": "ready",
        "code": "interface:budget_ready",
        "options": options,
        "timeout_seconds": deadline["seconds"],
        "transport_deadline": deadline,
    }
