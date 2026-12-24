"""A model selects both branches and calls; ordinary Python observes the result."""

import ast
from copy import deepcopy

import pytest

from uroboros.harness import (
    authoring,
    inquiry_schema,
    local_calls,
    project_behavior_inquiry,
    project_branch_experiment,
)

DECLARATION = {"name": "sample", "inputs": {"word": "str", "number": "int", "flag": "bool"}, "returns": "int"}
ORIGIN = {"kind": "model", "model": "scripted", "call": "branch-test"}


def _frame(current):
    name = current["name"]
    signature = authoring._signature(current["inputs"], current["returns"])
    return inquiry_schema.frame({"body": [{"function": name, "signature": signature}]}, name)


def _choice():
    return {"outcome": "branch_experiment", "test": {"parameter": "number", "operator": "==", "literal": 1},
            "when_true": {"kind": "return", "value": 7}, "when_false": {"kind": "raise", "message": "miss"},
            "calls": ["sample('x', 1, False)", "sample(word='x', number=0, flag=True)"]}


def test_branch_choices_lower_to_one_existing_experiment_with_exact_source_and_origin():
    raw_offer = project_behavior_inquiry.offer(DECLARATION)
    offered = project_branch_experiment.offer(DECLARATION, raw_offer["frame"])
    assert offered["form"]["properties"]["calls"] == raw_offer["form"]["properties"]["calls"]
    chosen = _choice()
    before = deepcopy(chosen)
    compact = project_branch_experiment.materialize(offered, chosen)
    assert chosen == before and compact["calls"] == chosen["calls"] and compact["calls"] is not chosen["calls"]
    assert local_calls.matches(compact, raw_offer["form"])
    assert compact["definition"].splitlines()[0] == raw_offer["frame"]["header"]
    assert set(compact) == {"outcome", "definition", "calls"}
    seen = project_behavior_inquiry.observe(raw_offer, compact, "design", ORIGIN)
    assert seen["origin"] == ORIGIN and seen["basis"] == "design" and seen["definition"] == compact["definition"]
    assert [row["source"] for row in seen["observations"]] == [compact["definition"] + "\nresult = " + call for call in chosen["calls"]]
    good, bad = [r["observation"] for r in seen["observations"]]
    assert good == {"status": "returned", "value": {"type": "int", "value": "7"}}
    assert bad == {"status": "raised", "exception": {"type": "ValueError", "message": "miss"}}
    assert "sample(" not in offered["guidance"] and "miss" not in offered["guidance"]


@pytest.mark.parametrize(("parameter", "literal", "admitted"), [
    ("number", True, False), ("flag", 1, False), ("number", 1, True), ("flag", True, True),
    ("word", "1", True), ("word", 1, False), ("other", "x", False),
    ("word", "a" * 65, False), ("number", 2**31, False), ("number", -(2**31), True),
])
def test_decode_and_materializer_keep_comparison_literals_typed(parameter, literal, admitted):
    offered = project_branch_experiment.offer(DECLARATION, _frame(DECLARATION))
    choice = {**_choice(), "test": {"parameter": parameter, "operator": "!=", "literal": literal}}
    assert local_calls.matches(choice, offered["form"]) is admitted
    if not admitted:
        with pytest.raises(ValueError, match="project:branch_experiment_selection"):
            project_branch_experiment.materialize(offered, choice)


def test_checked_return_and_raise_shapes_are_independent_on_both_branches():
    current = {**DECLARATION, "returns": "bool"}
    raw = project_behavior_inquiry.offer(current)
    offered = project_branch_experiment.offer(current, raw["frame"])
    for key in ("when_true", "when_false"):
        wrong = {**_choice(), "when_true": {"kind": "return", "value": True}, key: {"kind": "return", "value": 1}}
        assert not local_calls.matches(wrong, offered["form"])
    for exit_choice in ({"kind": "return", "value": True}, {"kind": "raise", "message": ""}):
        equal = {**_choice(), "when_true": exit_choice, "when_false": exit_choice}
        compact = project_branch_experiment.materialize(offered, equal)
        stream = project_behavior_inquiry.observe(raw, compact, "design", ORIGIN)["observations"]
        assert stream[0]["observation"] == stream[1]["observation"]
        if exit_choice["kind"] == "return":
            assert stream[0]["observation"] == {"status": "returned", "value": {"type": "bool", "value": True}}
        else:
            assert stream[0]["observation"]["exception"] == {"type": "ValueError", "message": ""}


def test_literal_escaping_preserves_control_characters_and_source_looking_text_as_data():
    current = {"name": "inspect_word", "inputs": {"word": "str"}, "returns": "str"}
    raw = project_behavior_inquiry.offer(current)
    offered = project_branch_experiment.offer(current, raw["frame"])
    strange = "a'\nraise ValueError(0)\n# 😀\x00\\\""
    choice = {"outcome": "branch_experiment", "test": {"parameter": "word", "operator": "!=", "literal": strange},
              "when_true": {"kind": "raise", "message": strange}, "when_false": {"kind": "return", "value": strange},
              "calls": [f"inspect_word({strange!a})", "inspect_word('x')"]}
    compact = project_branch_experiment.materialize(offered, choice)
    function, = ast.parse(compact["definition"]).body
    branch, = function.body
    assert isinstance(branch, ast.If) and len(branch.body) == len(branch.orelse) == 1
    rows = project_behavior_inquiry.observe(raw, compact, "design", ORIGIN)["observations"]
    assert rows[0]["observation"] == {"status": "returned", "value": {"type": "str", "value": strange}}
    assert rows[1]["observation"] == {"status": "raised", "exception": {"type": "ValueError", "message": strange}}


@pytest.mark.parametrize("change", [
    {"test": {"parameter": "number", "operator": "is", "literal": 1}},
    {"when_true": {"kind": "raise", "message": 1}},
    {"when_false": {"kind": "raise", "message": "x" * 65}},
    {"calls": []}, {"calls": ["another(1)"]}, {"calls": ["sample(1)"] * 3},
    {"definition": "def foreign(): pass"},
])
def test_unoffered_choices_do_not_render(change):
    offered = project_branch_experiment.offer(DECLARATION, _frame(DECLARATION))
    with pytest.raises(ValueError, match="project:branch_experiment_selection"):
        project_branch_experiment.materialize(offered, {**_choice(), **change})


@pytest.mark.parametrize("current", [
    {**DECLARATION, "returns": "list"}, {**DECLARATION, "inputs": {}},
    {**DECLARATION, "inputs": {"items": "list"}}, {**DECLARATION, "inputs": {"len": "int"}},
    {**DECLARATION, "inputs": {"_private": "bool"}}, {**DECLARATION, "inputs": {"q" * 1800: "int"}},
    {**DECLARATION, "name": "f" * 511}, {**DECLARATION, "name": "K"},
])
def test_unavailable_headers_types_and_source_sizes_remove_only_the_branch_offering(current):
    assert project_branch_experiment.offer(current, _frame(current)) is None


def test_changed_frame_and_nonliteral_calls_keep_distinct_refusals():
    frame = _frame(DECLARATION)
    assert project_branch_experiment.offer(DECLARATION, {**frame, "header": "def elsewhere():"}) is None
    assert project_branch_experiment.offer(DECLARATION, {"status": "refused"}) is None
    assert project_branch_experiment.offer(None, frame) is None
    raw = project_behavior_inquiry.offer(DECLARATION)
    offered = project_branch_experiment.offer(DECLARATION, frame)
    compact = project_branch_experiment.materialize(offered, {**_choice(), "calls": ["sample(unknown())"]})
    row, = project_behavior_inquiry.observe(raw, compact, "design", ORIGIN)["observations"]
    assert row == {"call": "sample(unknown())", "observation": {"status": "refused", "code": "inquiry_schema:call_not_literal"}}


def test_python_equality_holds_on_model_calls_while_the_selected_literal_keeps_its_type(monkeypatch):
    current = {**DECLARATION, "inputs": {"number": "int", "extra": "list"}}
    raw = project_behavior_inquiry.offer(current)
    offered = project_branch_experiment.offer(current, raw["frame"])
    choice: dict = {**_choice(), "calls": ["sample(True, [])", "sample(1, [])"]}
    assert not local_calls.matches({**choice, "test": {"parameter": "extra", "operator": "==", "literal": []}}, offered["form"])
    with monkeypatch.context() as guard:
        guard.setattr(project_behavior_inquiry.inquiry, "_execute", lambda *_: pytest.fail("Rendering executed a model call"))
        compact = project_branch_experiment.materialize(offered, choice)
    observations = project_behavior_inquiry.observe(raw, compact, "design", ORIGIN)["observations"]
    assert [r["observation"] for r in observations] == [{"status": "returned", "value": {"type": "int", "value": "7"}}] * 2
    assert type(choice["test"]["literal"]) is int
