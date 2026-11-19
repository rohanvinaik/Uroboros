"""Replay sealed hard-11 forms and check scripted expressivity without inference."""

import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from uroboros import semantics
from uroboros.harness import (
    authoring,
    contract,
    module_layout,
    premises,
    project_behavior,
    project_expression,
    project_partition,
    project_translation,
)
from uroboros.harness.local_calls import matches

ARCHIVE = (
    Path(__file__).resolve().parents[1]
    / "experiments/project-20261118/results/local4b-hard-11"
)
AUTHOR = {"kind": "model", "model": "offline-proposal-fixture", "call": "hard11-scripted-expressivity"}
TARGET = "parse_and_validate_span"
TEXT = {"kind": "parameter", "name": "text"}


@pytest.fixture(scope="module")
def hard11():
    manifest = json.loads((ARCHIVE / "manifest.json").read_bytes())
    archive = ARCHIVE / "evidence.tar.gz"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == manifest["evidence_sha256"]
    design_path = "project/design_01/report.json"
    calls_path = "project/design_02/calls.json"
    artifacts = []
    with tarfile.open(archive) as evidence:
        for name in (design_path, calls_path):
            member = evidence.extractfile("campaign/" + name)
            assert member is not None
            with member:
                source = member.read()
            assert hashlib.sha256(source).hexdigest() == manifest["files"][name]
            artifacts.append(json.loads(source))
    design, (scoped, redraw) = artifacts
    assert scoped["operation"] == "project_behavior_revision" and scoped["function"] == TARGET
    assert redraw["operation"] == "project_translation"
    assert scoped["value"]["outcome"] == "redesign"
    assert redraw["value"]["outcome"] == "abstain"
    return design["translation"], scoped["request"]["payload"], redraw["request"]["payload"]


def _replace(behavior):
    return {"outcome": "replace", "behavior": behavior}


def _compile(behavior, functions):
    return project_behavior.compile_behavior(behavior, function=TARGET, functions=functions)


def _component(index):
    return [TEXT, {"kind": "component", "delimiter": ":", "index": index}]


def _integer(index):
    return [*_component(index), {"kind": "to_integer"}]


def _guarded_span():
    condition = [
        TEXT,
        {"kind": "split_count", "delimiter": ":", "limit": 2},
        {"kind": "integer", "value": 2},
        {"kind": "compare", "operator": "!="},
    ]
    for index in (0, 1):
        condition.extend([
            *_component(index), {"kind": "ascii_decimal", "max_digits": 3},
            {"kind": "not"}, {"kind": "or"},
        ])
    condition.extend([*_integer(1), *_integer(0), {"kind": "compare", "operator": "<"}, {"kind": "or"}])
    return {
        "kind": "guarded",
        "exception": "ValueError",
        "condition": condition,
        "steps": [*_integer(1), *_integer(0), {"kind": "subtract"}],
    }


def test_hard11_scoped_literal_and_named_exception_boundaries(hard11):
    design, scoped, _ = hard11
    message = json.loads(scoped["messages"][0]["content"])
    form = scoped["format"]["properties"]["answer"]
    functions = {
        row["name"]: {"inputs": row["inputs"], "returns": row["return_type"]}
        for row in message["declarations"]
    }
    assert message["function"] == {"name": TARGET, "inputs": {"text": "str"}, "returns": "int"}
    assert len(design["residuals"]) == 7
    assert any(
        item["function"] == TARGET and item["code"] == "project:behavior_call_arity"
        for item in design["residuals"]
    )

    split = {"kind": "call", "name": "split_components", "arguments": {"text": TEXT, "delimiter": TEXT}}
    assert matches(_replace({"kind": "tree", "root": split}), form)
    behavior = {"kind": "expression", "steps": project_expression.steps(split, functions)}
    assert _compile(behavior, functions)["prose"] == "Return split_components(text, text)."

    literal = {"kind": "string", "value": ":"}
    literal_split = {**split, "arguments": {**split["arguments"], "delimiter": literal}}
    assert not matches(_replace({"kind": "tree", "root": literal_split}), form)
    guarded = _guarded_span()
    literal_steps = {**guarded, "steps": [TEXT, literal, {"kind": "call", "name": "split_components"}]}
    assert not matches(_replace(literal_steps), form)
    assert not matches(literal_steps, project_behavior.schema())

    prose = {"kind": "prose", "text": "Return split_components(text, ':')."}
    assert matches(_replace(prose), form)
    rendered = _compile(prose, functions)
    assert rendered["outcome"] == "rendered"
    reading = semantics.read(rendered["prose"], {"inputs": {"text": "str"}, "functions": list(functions)})
    assert not reading.refused
    assert reading.premises is not None
    assert reading.premises["relations"][0]["holds"] == "result == split_components(text, ':')"

    delegate = {"kind": "delegate", "helper": "split_components", "parameter": "text", "exception": "ValueError"}
    assert matches(_replace(delegate), form)
    assert _compile(delegate, functions)["residuals"][0]["code"] == "project:behavior_call_arity"
    assert matches(_replace(guarded), form)
    compiled = _compile(guarded, functions)
    assert compiled["outcome"] == "rendered", compiled["residuals"]
    assert compiled["trace"]["expected"] == compiled["trace"]["interpreted"]


def test_hard11_scripted_two_module_topology_reaches_gse_and_exact_edges(hard11):
    design, _, redraw = hard11
    form = redraw["format"]["properties"]["answer"]
    original = design["proposal"]
    helper = {**original["helpers"][0], "behavior": _guarded_span()}
    public = {
        **original["public"],
        "behavior": {"kind": "delegate", "helper": TARGET, "parameter": "text", "exception": "ValueError"},
    }
    choice = {
        "outcome": "composed",
        "public": public,
        "command": original["command"],
        "helpers": [helper],
        "separate_first_helper": True,
    }
    assert matches(choice, form)
    for aggregate in ("tuple", "list"):
        assert not matches({**choice, "helpers": [{**helper, "return_type": aggregate}]}, form)

    resolved = project_partition.resolve(choice)
    bindings, functions, layout, cli = project_translation._declarations(resolved)
    assert bindings["outcome"] == "ready", bindings
    assert cli == {**original["command"], "function": "measure", "return_type": "int"}
    traces, residuals = project_translation._render_behaviors(resolved, functions)
    assert not residuals
    assert traces[TARGET]["expected"] == traces[TARGET]["interpreted"]
    draft = authoring.draft({"path": "project_unit.py", "doc": design["original"]["prose"], "functions": functions}, AUTHOR)
    assert draft["outcome"] == "drafted", draft["residuals"]
    unit = draft["contract"]
    assert contract.callees(unit) == {"measure": [TARGET]}
    edges = module_layout.check_edges(unit, layout, cli)
    assert edges["outcome"] == "ready", edges
    assert edges["edges"] == {"span_width": ["span_core"], "span_core": []}

    reference = premises.reference(unit, "measure")
    assert reference is not None
    for value, width in [("001:007", 6), ("0:0", 0), ("123:999", 876)]:
        actual = reference(value)
        assert type(actual) is int and actual == width
    for invalid in ("", "9:3", "1::2", "١:3", "+1:2", "1:0000", "1", " 1:2"):
        with pytest.raises(ValueError) as failure:
            reference(invalid)
        assert type(failure.value) is ValueError
