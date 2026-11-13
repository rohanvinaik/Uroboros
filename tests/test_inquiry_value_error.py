"""The direct ValueError capability preserves real outcomes and closed authority."""

import ast
import copy
import json

import pytest

from tests.test_design import encoded, unit
from tests.test_inquiry_candidate import _unit
from tests.test_inquiry_candidate_line import whole_body
from uroboros.harness import (
    contract,
    design,
    inquiry,
    inquiry_candidate,
    inquiry_schema,
    learning,
)


@pytest.mark.parametrize(("arguments", "message"), [
    ("", ""), ("None", "None"), ("False", "False"), ("0", "0"),
    ("1.0", "1.0"), ("(2, 1)", "(2, 1)"), ("[2, 1]", "[2, 1]"),
    ("{'low': 2}", "{'low': 2}"), ("'bad', False, 0, 1.0", "('bad', False, 0, 1.0)"),
])
def test_direct_raise_preserves_actual_value_error_arguments(arguments, message):
    source = "def probe():\n    raise ValueError(" + arguments + ")\nresult = probe()"
    assert inquiry.execution_policy(source) == "admitted"
    assert inquiry._execute(source) == {
        "status": "raised", "exception": {"type": "ValueError", "message": message},
    }


def test_raise_arguments_are_evaluated_left_to_right_with_local_call_semantics():
    source = (
        "history = []\ndef touch(value):\n    history.append(value)\n    return value\n"
        "raise ValueError(touch(1), touch(2), history)"
    )
    assert inquiry._execute(source) == {
        "status": "raised", "exception": {"type": "ValueError", "message": "(1, 2, [1, 2])"},
    }
    assert inquiry._execute("raise ValueError(1 / 0, 2)")["exception"]["type"] == "ZeroDivisionError"


@pytest.mark.parametrize("source", [
    "raise", "raise ValueError", "raise TypeError('bad')", "raise 3",
    "raise ValueError('bad') from None", "raise ValueError(message='bad')",
    "raise ValueError(*[1, 2])", "raise ValueError(**{})",
    "raise (ValueError('bad') if True else ValueError('other'))",
])
def test_raise_shape_refuses_other_exception_capabilities(source):
    assert inquiry._execute(source) == {"status": "refused", "code": "inquiry:raise_shape"}


@pytest.mark.parametrize("source", [
    "result = ValueError", "result = ValueError('bad')",
    "error = ValueError\nraise error('bad')", "raise ValueError(ValueError)",
    "raise ValueError(ValueError('nested'))", "result = type(ValueError)",
    "result = [ValueError]", "result = _raise_value_error(1)",
    "import builtins\nraise builtins.ValueError('bad')",
    "try:\n    raise ValueError('bad')\nexcept:\n    result = 1",
    "raise ValueError('bad').with_traceback(None)",
])
def test_exception_constructor_value_and_other_escape_forms_stay_unavailable(source):
    assert inquiry._execute(source)["status"] == "refused"


@pytest.mark.parametrize("source", [
    "ValueError = 1\nraise ValueError(2)",
    "def ValueError(value):\n    return value\nraise ValueError(2)",
    "def probe(ValueError):\n    raise ValueError(2)\nresult = probe(1)",
    "for ValueError in [1]:\n    pass\nresult = 0",
    "ValueError, value = (1, 2)\nresult = value",
    "def probe(*ValueError):\n    return 1\nresult = probe()",
    "def probe(**ValueError):\n    return 1\nresult = probe()",
])
def test_value_error_cannot_be_rebound(source):
    assert inquiry._execute(source) == {"status": "refused", "code": "inquiry:protected_binding"}


def test_evaluate_does_not_expose_the_exception_constructor_or_value():
    for expression in ("ValueError", "ValueError(1)", "type(ValueError)"):
        assert inquiry._evaluate(expression)["status"] == "refused"


def test_private_raise_helper_bounds_arguments_and_exception_messages():
    source = "def probe():\n    return 1\nraise ValueError(probe)"
    assert inquiry._execute(source) == {"status": "refused", "code": "inquiry:runtime_limit:result_type"}
    # Each value is within its own bound; their joint exception message is not.
    source = "raise ValueError('x' * 2048, 'y')"
    assert inquiry._execute(source) == {"status": "refused", "code": "inquiry:runtime_limit:exception_message"}


def test_compiler_errors_remain_diagnostics_before_raise_policy():
    assert inquiry._execute("raise ValueError(")["status"] == "compile_error"


def test_next_actual_selection_sees_raise_feedback_and_scoped_observation(tmp_path):
    requests = []
    replies = iter(("raise TypeError('bad')", "raise ValueError((2, 1))"))
    supplied = _unit("def f(value: int) -> int:\n    pass")
    frame = inquiry_schema.frame(supplied, "f")

    def chat(endpoint, payload, timeout_s, api):
        requests.append(json.loads(payload["messages"][0]["content"]))
        return json.dumps({"answer": {"operation": "execute", "definition": frame["prefix"] + next(replies), "call": "f(0)",
                                       "claim": "Investigate an explicit refusal.", "revision_of": None}}), {}

    report = inquiry.investigate(supplied, "f", {}, tmp_path / "inquiry", "qwen3.5-4b", chat=chat, budget=2)
    assert [episode["status"] for episode in report["episodes"]] == ["refused", "observed"]
    assert len(report["knowledge"]["constraints"]) == 1
    assert report["knowledge"]["facts"][0]["observation"] == {
        "status": "raised", "exception": {"type": "ValueError", "message": "(2, 1)"},
    }
    assert report["knowledge"]["checks"][1]["disposition"] == "observed_exception"
    assert all(row["standing"] == "proposed" for row in report["knowledge"]["hypotheses"])
    assert "Only direct raise ValueError" in requests[1]["episodes"][0]["feedback"]
    assert "raise ValueError(...)" in requests[0]["execute"]["statements"]
    assert "ValueError" not in requests[0]["allowed_names"]
    assert report["runtime"]["policy"] == "bounded-experiments/6"


def test_old_policy_scope_cannot_reuse_even_an_identical_experiment(tmp_path):
    report = inquiry.investigate({}, "probe", {}, tmp_path / "old", "qwen3.5-4b", budget=0)
    old = copy.deepcopy(report)
    old["runtime"]["policy"] = "bounded-experiments/5"
    old["scope"] = inquiry._digest(old["runtime"])
    old["knowledge"]["constraints"] = "stale data must not enter the new scope"
    current = inquiry.investigate({}, "probe", {}, tmp_path / "new", "qwen3.5-4b", budget=0, memory=old)
    assert current["knowledge"]["constraints"] == []
    assert current["status"] == "budget_exhausted"


def expression(source):
    return encoded(ast.parse(source, mode="eval").body)


def proposed(shape, params):
    supplied = unit()
    supplied["imports"] = []  # The observation boundary requires self-contained declarations.
    before = copy.deepcopy(supplied)
    result = design.apply(supplied, "f", {"shape": shape, "params": params})
    assert result["outcome"] == "proposed" and supplied == before
    assert result["contract"]["body"][0]["premises"] == supplied["body"][0]["premises"]
    return result["contract"]


def test_real_scan_merge_design_fill_and_observe_cover_both_branches():
    revised = proposed("scan_merge", {"items": "items", "fields": 2})
    low, high = revised["body"][0]["archetype"]["params"]["fields"]
    reply = {"holes": {
        "invalid": expression(f"{low} > {high}"), "empty": expression(f"{low} == {high}"),
        "joins": expression(f"{low} <= merged[-1][1]"),
        "extended": expression(f"(merged[-1][0], max(merged[-1][1], {high}))"),
        "fresh": expression(f"({low}, {high})"),
    }}
    code, filled = contract.fill(revised, "f", reply)
    assert code == "filled" and filled["body"][0]["code"] is not None
    for call, expected in [("f([])", {"returns": "[]"}),
                           ("f([(5, 7), (0, 2), (2, 5), (9, 9)])", {"returns": "[(0, 7)]"}),
                           ("f([(4, 2)])", {"raises": "ValueError"})]:
        observed = learning.observe(filled, "f", reply, call)
        assert observed["status"] == "observed", observed
        assert observed["record"]["observed"] == expected
        if "raises" in expected:
            assert observed["observation"]["exception"]["message"] == "(4, 2)"


def test_real_guard_design_fill_and_observe_cover_both_branches():
    revised = proposed("guard_then_compute", {"subject": "items"})
    reply = {"holes": {"refused": expression("len(items) == 0"), "result": expression("items")}}
    code, filled = contract.fill(revised, "f", reply)
    assert code == "filled"
    for call, expected in [("f([])", {"raises": "ValueError"}), ("f([1, 2])", {"returns": "[1, 2]"})]:
        observed = learning.observe(filled, "f", reply, call)
        assert observed["status"] == "observed", observed
        assert observed["record"]["observed"] == expected
        if "raises" in expected:
            assert observed["observation"]["exception"]["message"] == "[]"


def test_returned_guarded_experiment_passes_candidate_selection_and_ordinary_fill(tmp_path):
    supplied = whole_body()
    before = copy.deepcopy(supplied)
    frame = inquiry_schema.frame(supplied, "clamp")
    definition = frame["prefix"] + (
        "if low > high:\n"
        "        raise ValueError((low, high))\n"
        "    return min(max(value, low), high)"
    )

    def chat(endpoint, payload, timeout_s, api):
        return json.dumps({"answer": {"operation": "execute", "definition": definition, "call": "clamp(0, 1, 3)",
                                       "claim": "Investigate the guarded body.", "revision_of": None}}), {}

    report = inquiry.investigate(supplied, "clamp", {}, tmp_path / "guarded", "qwen3.5-4b", chat=chat, budget=1)
    assert report["knowledge"]["facts"][0]["observation"] == {
        "status": "returned", "value": {"type": "int", "value": "1"},
    }
    selected = inquiry_candidate.select(supplied, "clamp", report)
    assert selected["status"] == "proposed", selected
    status, filled = contract.fill(supplied, "clamp", selected["reply"])
    assert status == "filled" and filled == selected["contract"]
    assert filled["body"][0]["signature"] == before["body"][0]["ast_template"]["signature"]
    assert filled["body"][0]["premises"] == before["body"][0]["premises"]
    assert supplied == before
