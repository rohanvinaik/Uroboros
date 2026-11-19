"""Partial operation repair exposes only freshly missing typed operands."""

from __future__ import annotations

import copy

import pytest

from uroboros.harness import local_calls, project_behavior, project_fragment

FUNCTIONS = {
    "price": {"name": "price", "inputs": {"tag": "str", "rate": "int"}, "returns": "int"},
    "adjust": {"name": "adjust", "inputs": {"amount": "int", "label": "str"}, "returns": "int"},
}
CURRENT = FUNCTIONS["price"]


def _plan(*steps):
    behavior = {"kind": "expression", "steps": list(steps)}
    compiled = project_behavior.compile_behavior(behavior, function="price", functions=FUNCTIONS)
    failure = compiled["residuals"][0]
    return project_fragment.plan(behavior, failure, CURRENT, FUNCTIONS), behavior, failure


@pytest.mark.parametrize("orientation", ["known_left", "known_right"])
def test_retained_multiply_order_is_spelled_out(orientation):
    planned, behavior, failure = _plan({"kind": "length"}, {"kind": "multiply"})
    assert planned["record"]["original_steps"] == behavior["steps"]
    assert planned["record"]["failure"] == failure
    choice = {"outcome": "complete_fragment", "operands": {
        "operand_1": "tag",
        "operand_2": -7,
    }, "orderings": {"order_1": orientation}}
    assert local_calls.matches(choice, planned["form"])
    completed = project_fragment.complete(planned, choice)
    existing = [{"kind": "parameter", "name": "tag"}, {"kind": "length"}]
    factor = [{"kind": "integer", "value": -7}]
    order = existing + factor if orientation == "known_left" else factor + existing
    assert completed["steps"] == [*order, {"kind": "multiply"}]
    rendered = project_behavior.compile_behavior(completed, function="price", functions=FUNCTIONS)
    assert rendered["outcome"] == "rendered", rendered
    for broken in (
        {**choice, "orderings": {}},
        {**choice, "orderings": {"order_1": "implicit"}},
        {**choice, "operands": {**choice["operands"], "operand_1": "rate"}},
        {**choice, "operands": {**choice["operands"], "operand_2": True}},
        {**choice, "operands": {**choice["operands"], "operand_2": 2**31}},
        {**choice, "steps": []},
    ):
        assert not local_calls.matches(broken, planned["form"])


def test_missing_call_arguments_respect_declared_positions():
    planned, _, _ = _plan({"kind": "call", "name": "adjust"})
    answer = {"outcome": "complete_fragment", "operands": {
        "operand_2": "tag",
        "operand_1": "rate",
    }}
    assert local_calls.matches(answer, planned["form"])
    assert project_fragment.complete(planned, answer)["steps"] == [
        {"kind": "parameter", "name": "rate"}, {"kind": "parameter", "name": "tag"}, {"kind": "call", "name": "adjust"},
    ]


def test_stale_failure_or_unsupported_partial_call_has_no_completion_seat():
    _, behavior, failure = _plan({"kind": "length"}, {"kind": "multiply"})
    forged = copy.deepcopy(failure)
    forged["detail"]["index"] = 1
    assert project_fragment.plan(behavior, forged, CURRENT, FUNCTIONS) is None
    assert _plan({"kind": "parameter", "name": "rate"}, {"kind": "call", "name": "adjust"})[0] is None
    assert _plan({"kind": "length"}, {"kind": "parameter", "name": "unbound"})[0] is None
