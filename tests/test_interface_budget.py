"""Receiver sizing, finite specification routing, and length recovery have distinct evidence."""

from uroboros.harness import (
    budget,
    contract,
    interface_budget,
    receiver_specification,
    state_contract,
)
from uroboros.harness._interface_calibration import DATA


def inputs():
    source = "class Meter:\n    def read(self, key): pass"
    spec = {
        "prose": "Report the meter reading.",
        "interface": {"source": source, "starter": source, "tests": {}},
    }
    shape = {"signatures": {"read": "def read(self, key):"}}
    steps = [{"method": "read", "args": [i], "expect": {"return": i}} for i in range(2)]
    semantics = state_contract.derive(
        spec["prose"], shape["signatures"], [{"steps": steps}]
    )
    return spec, shape, semantics


def small_profile(**extra):
    """Explicit fixture: no headroom policy, so the floor's effect is the original ratio and ceiling."""
    return {
        "name": "fixture-small",
        "think": True,
        "context_limit": 100000,
        "options": {"num_predict": 1000},
        **extra,
    }


def test_score_is_from_the_original_contract_and_instantiated_tests():
    spec, shape, semantics = inputs()
    short = interface_budget.score(spec, shape, semantics)
    spec["interface"]["starter"] = "class Meter: pass"
    assert interface_budget.score(spec, shape, semantics) == short
    spec["interface"]["tests"]["witnesses.py"] = (
        "def test_meter(): assert Meter().read(2) == 2"
    )
    long = interface_budget.score(spec, shape, semantics)
    assert (
        long["score"] > short["score"] and long["basis_sha256"] != short["basis_sha256"]
    )
    assert long["parts"]["tests"] > short["parts"]["tests"]


def test_whole_class_reservation_reads_only_correct_matched_setup_receipts():
    key = "qwen3.5-4b"
    profile = contract.MODELS[key]
    result = interface_budget.plan(
        key,
        profile,
        *inputs(),
        [{"content": "Implement the declared method."}],
        thinking=True,
    )
    assert result["outcome"] == "ready"
    write = result["write_budget"]
    positives = [
        row
        for row in DATA["models"][profile["name"]][interface_budget.OPEN_CLASS]
        if row["correct"]
        and row["thinking"]
        and row["sigma_reference"] == result["sigma"]["sigma"]
    ]
    stats = budget.calibrate(positives, budget.DEFAULT_MARGIN)
    expected = budget.write_cap(
        write["score"],
        write["prompt_chars"],
        {
            "tokens_per_point": stats["thinking"],
            "chars_per_token": stats["chars_per_token"],
            "window": profile["context_limit"],
            "overhead_tokens": contract._FRAMING_TOKENS,
        },
    )
    # The measured estimate is kept exactly in the floor receipt; the floor raises the original allowance and the
    # profile's one headroom policy then doubles it once.
    floor = write["receiver_reply_floor"]
    assert floor["estimate"] == expected["num_predict"]
    assert floor["floor"] == profile["receiver_reply_floor"] == 8192
    assert floor["allowance"] == max(expected["num_predict"], 8192)
    allowance = write["reply_allowance"]
    assert allowance["original"] == floor["allowance"]
    assert allowance["policy"] == budget.OUTPUT_HEADROOM_QWEN35_4B and allowance["factor"] == 2
    assert (
        result["options"]["num_predict"]
        == write["num_predict"]
        == allowance["effective"]
        == 2 * floor["allowance"]
        == result["context"]["reply_tokens"]
    )
    assert write["source"] == "measured" and write["rows"] == len(positives)
    assert write["conditioning"] == "exact_receiver_sigma"
    assert write["calibration_score_range"] == [
        min(r["score"] for r in positives),
        max(r["score"] for r in positives),
    ]
    assert write["extrapolated_score"] is True
    assert (
        result["sigma"]["regime"] == DATA["sigma_regime"]
        and result["program_sigma"]["sigma"] is None
    )


def test_single_body_uses_profile_and_includes_schema_in_context_and_length_retry():
    key = "qwen3.5-4b"
    profile = contract.MODELS[key]
    messages = [{"content": "Return a body for the supplied header."}]
    kwargs = {
        "form": interface_budget.SINGLE_BODY,
        "method": "read",
        "thinking": True,
        "schema": {"enum": ["é"]},
    }
    first = interface_budget.plan(key, profile, *inputs(), messages, **kwargs)
    assert first["outcome"] == "ready"
    profile_cap = profile["options"]["num_predict"]
    # The uncalibrated profile fallback is raised to the receiver floor, then the one 4B headroom policy doubles it.
    cap = 2 * max(profile_cap, profile["receiver_reply_floor"])
    assert (
        first["write_budget"]["source"] == "profile"
        and first["write_budget"]["reason"] == "uncalibrated"
        and first["options"]["num_predict"] == cap == 16384
    )
    assert first["write_budget"]["reply_allowance"]["original"] == 8192
    assert first["write_budget"]["receiver_reply_floor"]["estimate"] == profile_cap
    assert first["context"]["prompt_bytes"] > len(messages[0]["content"].encode())
    larger = interface_budget.plan(
        key, profile, *inputs(), messages, previous_limit=cap, **kwargs
    )
    assert larger["options"]["num_predict"] == 2 * cap == 32768
    assert (
        larger["write_budget"]["retry"] == "reply_budget"
        and larger["routing"]["rows"] == 0
    )
    refused = interface_budget.plan(
        key,
        profile,
        *inputs(),
        messages,
        previous_limit=profile["context_limit"],
        **kwargs,
    )
    assert refused["code"] == "interface:reply_budget_exhausted"


def test_finite_sigma_changes_routing_at_a_fixed_form_and_budget_setup():
    profile = {"name": "fixture", "think": True}
    key = "fixture"
    spec, shape, _ = inputs()

    def receipt(n):
        histories = [
            {"steps": [{"method": "read", "args": [i], "expect": {"return": i}}]}
            for i in range(n)
        ]
        # Two calls per history retain its own independently identifiable prefix.
        for i, h in enumerate(histories):
            h["steps"].append({"method": "read", "args": [i], "expect": {"return": i}})
        derived = state_contract.derive(spec["prose"], shape["signatures"], histories)
        return receiver_specification.measure(derived["histories"])

    easy, hard = receipt(1), receipt(2)
    assert easy["full"]["sigma"] == 1 and hard["full"]["sigma"] == 2

    def vote(sigma, passed):
        return {
            "thinking": True,
            "output_tokens": 12,
            "correct": passed,
            "sigma_reference": sigma,
            "sigma_regime": hard["policy"],
        }

    rows = [vote(1, True)] + [
        dict(vote(2, False), call=i) for i in range(budget.DECOMPOSE_AFTER)
    ]
    route = interface_budget._routing
    assert (
        route(key, profile, interface_budget.OPEN_CLASS, True, rows, easy)["move"]
        == "call"
    )
    assert (
        route(key, profile, interface_budget.OPEN_CLASS, True, rows, hard)["move"]
        == "decompose"
    )


def test_equal_scores_keep_distinct_matched_estimates_with_equal_applied_floor():
    key = "qwen3.5-4b"
    profile = contract.MODELS[key]
    spec, shape, _ = inputs()
    outcomes = []
    for second in (1, 2):
        histories = [
            {
                "steps": [
                    {"method": "read", "args": [v], "expect": {"return": v}}
                    for _ in range(2)
                ]
            }
            for v in (1, second)
        ]
        semantic = state_contract.derive(spec["prose"], shape["signatures"], histories)
        outcomes.append(
            interface_budget.plan(
                key,
                profile,
                spec,
                shape,
                semantic,
                [{"content": "Implement read."}],
                thinking=True,
            )
        )
    easy, hard = outcomes
    assert easy["write_budget"]["score"] == hard["write_budget"]["score"]
    assert (easy["sigma"]["sigma"], hard["sigma"]["sigma"]) == (1, 2)
    assert {run["write_budget"]["conditioning"] for run in outcomes} == {
        "exact_receiver_sigma"
    }
    # Matched estimates may differ with equal scores even when the applied floor is equal.
    for run in outcomes:
        floor = run["write_budget"]["receiver_reply_floor"]
        assert floor["floor"] == 8192
        assert floor["allowance"] == max(floor["estimate"], 8192)
        assert run["options"]["num_predict"] == 2 * floor["allowance"]
    assert easy["write_budget"]["receiver_reply_floor"]["estimate"] != hard[
        "write_budget"
    ]["receiver_reply_floor"]["estimate"] or (
        easy["options"]["num_predict"] == hard["options"]["num_predict"]
    )


def test_measured_underfloor_estimate_is_raised_and_receipt_is_separate():
    key = "qwen3.5-4b"
    profile = contract.MODELS[key]
    result = interface_budget.plan(
        key,
        profile,
        *inputs(),
        [{"content": "Implement the declared method."}],
        thinking=True,
    )
    floor = result["write_budget"]["receiver_reply_floor"]
    assert floor["source"] == "measured"
    assert floor["estimate"] < floor["floor"] == 8192
    assert floor["allowance"] == 8192 and floor["applied"] is True
    assert floor["limited_by"] is None


def test_small_profile_fixture_ratio_and_ceiling_with_explicit_floor():
    spec, shape, semantics = inputs()
    msg = [{"content": "Write."}]
    kw = {"form": interface_budget.SINGLE_BODY, "method": "read", "thinking": True}
    plain = interface_budget.plan(
        "fixture", small_profile(), spec, shape, semantics, msg, **kw
    )
    assert plain["outcome"] == "ready"
    assert plain["options"]["num_predict"] == 1000
    assert "receiver_reply_floor" not in plain["write_budget"]
    floored = interface_budget.plan(
        "fixture",
        small_profile(receiver_reply_floor=4000),
        spec,
        shape,
        semantics,
        msg,
        **kw,
    )
    assert floored["options"]["num_predict"] == 4000
    receipt = floored["write_budget"]["receiver_reply_floor"]
    assert (receipt["estimate"], receipt["floor"], receipt["allowance"]) == (
        1000,
        4000,
        4000,
    )
    # Monotone: an estimate above the floor is never lowered.
    above = interface_budget.plan(
        "fixture",
        small_profile(receiver_reply_floor=500),
        spec,
        shape,
        semantics,
        msg,
        **kw,
    )
    assert above["options"]["num_predict"] == 1000
    assert above["write_budget"]["receiver_reply_floor"]["applied"] is False


def test_invalid_floor_is_refused():
    spec, shape, semantics = inputs()
    kw = {"form": interface_budget.SINGLE_BODY, "method": "read", "thinking": True}
    for bad in (True, 0, -1, 1.5, "8"):
        result = interface_budget.plan(
            "fixture",
            small_profile(receiver_reply_floor=bad),
            spec,
            shape,
            semantics,
            [{"content": "Write."}],
            **kw,
        )
        assert result["code"] == "interface:budget_profile"


def test_floor_is_bounded_by_context_room_but_never_suppresses_larger_demand():
    spec, shape, semantics = inputs()
    kw = {"form": interface_budget.SINGLE_BODY, "method": "read", "thinking": True}
    msg = [{"content": "Write."}]
    tight = small_profile(receiver_reply_floor=90000, context_limit=3000)
    bounded = interface_budget.plan(
        "fixture", tight, spec, shape, semantics, msg, **kw
    )
    assert bounded["outcome"] == "ready"
    receipt = bounded["write_budget"]["receiver_reply_floor"]
    assert receipt["limited_by"] == "context_reply_room"
    assert receipt["applied_floor"] < receipt["floor"]
    assert bounded["options"]["num_predict"] >= receipt["estimate"]
    # A larger valid minimum_reply demand or retry is never silently suppressed.
    demand = interface_budget.plan(
        "fixture",
        small_profile(receiver_reply_floor=500),
        spec,
        shape,
        semantics,
        msg,
        minimum_reply=5000,
        **kw,
    )
    assert demand["options"]["num_predict"] == 5000
    # An impossible estimate preserves the refusal.
    impossible = interface_budget.plan(
        "fixture",
        small_profile(receiver_reply_floor=500, context_limit=200),
        spec,
        shape,
        semantics,
        msg,
        **kw,
    )
    assert impossible["outcome"] == "refused"
    assert impossible["code"] == "interface:context_budget"


def test_group_form_and_profiles_without_floor_are_unchanged():
    spec, shape, semantics = inputs()
    msg = [{"content": "Write."}]
    result = interface_budget.plan(
        "fixture",
        small_profile(),
        spec,
        shape,
        semantics,
        msg,
        form=interface_budget.GROUP_BODY,
        scope=["read"],
        thinking=True,
    )
    assert result["outcome"] == "ready"
    assert result["options"]["num_predict"] == 1000
    assert "receiver_reply_floor" not in result["write_budget"]
    floored = interface_budget.plan(
        "fixture",
        small_profile(receiver_reply_floor=3000),
        spec,
        shape,
        semantics,
        msg,
        form=interface_budget.GROUP_BODY,
        scope=["read"],
        thinking=True,
    )
    assert floored["options"]["num_predict"] == 3000


def test_retry_timeout_preserves_observed_throughput_and_prior_http_slack():
    kw = {
        "form": interface_budget.SINGLE_BODY,
        "method": "read",
        "schema": {},
        "thinking": True,
        "previous_limit": 8192,
    }
    result = interface_budget.plan(
        "qwen3.5-4b",
        contract.MODELS["qwen3.5-4b"],
        *inputs(),
        [{"content": "Write."}],
        previous_telemetry={
            "done_reason": "length",
            "output_tokens": 8192,
            "total_ms": 315000,
        },
        **kw,
    )
    assert result["options"]["num_predict"] == 16384
    assert result["timeout_seconds"] == 735
    assert (
        result["transport_deadline"]["basis"]
        == "prior_length_total_ms_and_output_tokens"
    )
