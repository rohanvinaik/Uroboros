"""Full proposals carry their call operands into the existing GSE compiler."""

import copy
import hashlib
import json
import tarfile
from pathlib import Path

import pytest

from tests.test_build import AGREE
from tests.test_module_project import read_report, scripted_selection, world  # noqa: F401 -- pytest fixture
from uroboros.harness import (
    detective,
    local_calls,
    project_behavior,
    project_partition,
    project_translation,
)
from uroboros.semantics.interface import read_interface

TEXT = {"kind": "parameter", "name": "text"}
THREE = {"kind": "integer", "value": 3}
FUNCTIONS = {"measure": {"inputs": {"text": "str"}, "returns": "int"},
             "width": {"inputs": {"text": "str", "factor": "int"}, "returns": "int"}}


def _call(name, *arguments):
    return {"kind": "tree", "root": {"kind": "call", "name": name, "arguments": list(arguments)}}


def test_raw_hard12_replay_changes_only_the_selected_public_call():
    directory = Path(__file__).resolve().parents[1] / "experiments/project-20261118/results/local4b-hard-12"
    manifest = json.loads((directory / "manifest.json").read_bytes())
    archive = directory / "evidence.tar.gz"
    assert hashlib.sha256(archive.read_bytes()).hexdigest() == manifest["evidence_sha256"]
    with tarfile.open(archive) as stream:
        records = []
        for path in ("project/design_02/calls.json", "project/design_02/behavior.json"):
            item = stream.extractfile("campaign/" + path)
            assert item is not None
            with item:
                data = item.read()
            assert hashlib.sha256(data).hexdigest() == manifest["files"][path]
            records.append(json.loads(data))
    (scoped, full), recorded = records
    assert scoped["value"]["outcome"] == "redesign"
    prompt = json.loads(full["request"]["payload"]["messages"][0]["content"])
    assert prompt["behavior_redesign"]["requested_by"] == scoped["identity"]
    wire = project_partition.wire_form(project_translation.proposal_form(read_interface(prompt["brief"])))
    before = full["value"]
    assert local_calls.matches(before, wire)
    choice = project_partition.resolve(before)
    check, functions, _, _ = project_translation._declarations(choice)
    assert check["outcome"] == "ready"
    _, findings = project_translation._render_behaviors(choice, functions)
    assert findings == recorded["residuals"] and len(findings) == 7
    [prior] = [item for item in findings if item["function"] == "measure"]
    assert prior["code"] == "project:behavior_call_arity"
    node = _call(prior["detail"]["step"]["name"], TEXT)
    changed = copy.deepcopy(before)
    changed["public"]["behavior"] = node
    assert local_calls.matches(changed, wire)
    assert not local_calls.matches(changed, full["request"]["payload"]["format"]["properties"]["answer"])
    traces, remaining = project_translation._render_behaviors(project_partition.resolve(changed), functions)
    assert remaining == [item for item in findings if item != prior]
    public = traces["measure"]
    assert public["proposal"] == node and public["prose"] == "Return parse_and_validate_span(text)."
    assert public["interpreted"] == [public["expected"]]


@pytest.mark.parametrize(("node", "valid_wire", "code"), [
    (_call("width"), False, "shape"),
    (_call("width", *([TEXT] * 9)), False, "shape"),
    (_call("width", TEXT, {"kind": "integer", "value": True}), False, "shape"),
    (_call("width", TEXT), True, "call_arity"),
    (_call("width", TEXT, THREE, THREE), True, "call_arity"),
    (_call("width", THREE, TEXT), True, "call_argument_type"),
    (_call("unknown", TEXT), True, "unknown_helper"),
    (_call("measure", TEXT), True, "recursive_call"),
    (_call("width", {"kind": "parameter", "name": "missing"}, THREE), True, "unknown_parameter"),
])
def test_construction_and_declaration_findings_are_distinct(node, valid_wire, code):
    assert local_calls.matches(node, project_behavior.schema(full_draft=True)) is valid_wire
    observed = project_behavior.compile_behavior(node, function="measure", functions=FUNCTIONS)
    assert observed["outcome"] == "refused" and observed["prose"] is None
    assert observed["residuals"][0]["code"] == "project:behavior_" + code


def test_cli_reviews_and_integrates_an_ordinary_two_argument_call(world, monkeypatch):  # noqa: F811
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Selected-module integration requires Detective's sandbox")
    source, root, responses, requests, invoke = world
    source.write_text("Expose measure(text: str) -> int from the importable module measure_cmd. "
                      "Use a separate helper width to return three times the length of text. "
                      "Print the result for one argument. For any other argument count write bad argument to stderr and exit 9.")
    choice = {
        "outcome": "composed",
        "public": {"name": "measure", "parameter": "text", "return_type": "int", "implementation_module": "measure_cmd",
                   "behavior": _call("width", TEXT, THREE)},
        "helpers": [{"name": "width", "inputs": [{"name": "text", "type": "str"}, {"name": "factor", "type": "int"}],
                     "return_type": "int", "implementation_module": "width_logic", "behavior": {"kind": "tree", "root": {
                         "kind": "multiply", "left": {"kind": "length", "parameter": "text"},
                         "right": {"kind": "parameter", "name": "factor"}}}}],
        "command": {"module": "measure_cmd", "error_text": "bad argument", "error_exit": 9},
    }
    line_calls = scripted_selection(monkeypatch, selected_expression="len(text) * factor", measure_expression="width(text, 3)")
    responses.extend([choice, AGREE, AGREE, AGREE])
    status, first = invoke("--taste", budget=0)
    assert status == 0 and first["code"] == "project:checked", first
    report = read_report(root, 0)
    proposal, review, *_ = report["translation"]["calls"]
    assert local_calls.matches(choice, proposal["request"]["payload"]["format"]["properties"]["answer"])
    review_prompt = json.loads(review["request"]["payload"]["messages"][0]["content"])
    assert review_prompt["expression_helper_calls"] == {"measure": ["width"], "width": []}
    assert review_prompt["proposal"] == choice
    assert report["translation"]["layout_check"]["edges"] == {"measure_cmd": ["width_logic"], "width_logic": []}
    assert report["integration"]["code"] == "project:integration_checked"
    status, restored = invoke("--taste", "--resume", budget=0)
    assert status == 0 and restored == {**first, "restored": True}
    assert len(requests) == 4 and len(line_calls) == 1 and not responses
