"""Check the exported callable's declared and observed types through real sandboxed processes."""

import pytest

from tests.test_module_layout import CLI, node, selected, unit_for
from uroboros.harness import detective, module_layout, project_integration


@pytest.fixture
def sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("public type observations require Detective's sandbox")


def typed_unit(result_type, expression):
    root = node("measure", "return " + expression)
    root["signature"]["returns"] = {"_type": "Name", "id": result_type, "ctx": "Load"}
    root["premises"]["relations"][0]["holds"] = "result == " + expression
    root["intent_test"]["source"] = "def test_observe_callable():\n    assert callable(measure)\n"
    return unit_for(root)


@pytest.mark.parametrize(("declared", "expression", "future"), [
    ("int", "len(text)", False), ("str", "text", False), ("int", "len(text)", True),
])
def test_reexport_of_original_checked_declaration_runs_both_interfaces(tmp_path, sandbox, declared, expression, future):
    unit = typed_unit(declared, expression)
    if future:
        unit["imports"] = ["from __future__ import annotations"]
    cli = {**CLI, "return_type": declared}
    layout = {"measure": "measure_logic"}
    delivery = tmp_path / "delivery"
    assert module_layout.materialize(unit, selected(unit), layout, cli, delivery)["outcome"] == "written"
    checked = project_integration.check(unit, layout, cli, delivery)
    assert checked["outcome"] == "checked", checked
    assert checked["examples"]["return_type"] == declared
    assert checked["observations"] and all(row["passed"] for row in checked["observations"])


@pytest.mark.parametrize(("substitution", "evidence"), [
    ("def measure(text: str) -> str: return len(text)", '"annotation_matches": false'),
    ("def measure(text: str) -> int: return str(len(text))", '"kind": "wrong_type"'),
    ("def measure(text: str) -> int: return bool(text)", '"kind": "wrong_type"'),
])
def test_exported_annotation_and_observed_value_cannot_be_spoofed_by_cli_output(tmp_path, sandbox, substitution, evidence):
    unit = typed_unit("int", "len(text)")
    cli = {**CLI, "return_type": "int"}
    layout = {"measure": "measure_logic"}
    delivery = tmp_path / "delivery"
    assert module_layout.materialize(unit, selected(unit), layout, cli, delivery)["outcome"] == "written"
    (delivery / "measure_logic.py").write_text(substitution + "\n")
    checked = project_integration.check(unit, layout, cli, delivery)
    assert checked["code"] == "project:public_case_failed", checked
    assert any(evidence in row["api"]["stdout"] for row in checked["observations"])


def test_generic_return_finding_preserves_keyword_witness_and_ignores_nondeciding_rows():
    from uroboros.harness import teaching

    call = {"args": ["4"], "kwargs": {"suffix": "'x'"}}
    taught = {"tests": [
        {"kind": "holds", "premise": "property", "cases": [{"call": call, "value": "'open'"}]},
        {"kind": "rule", "premise": "exception", "cases": [{"call": call, "raises": "ValueError"}]},
    ]}
    assert teaching.return_type_finding(taught, None) is None
    assert teaching.return_type_finding(taught, "int")["code"] == "teaching:return_type_unobserved"
    assert teaching.return_type_finding(taught, "float")["code"] == "teaching:return_type_invalid"
    decided = {"call": call, "value": "True"}
    taught["tests"].append({"kind": "defines", "premise": "value", "cases": [decided]})
    mismatch = teaching.return_type_finding(taught, "int")
    assert mismatch["code"] == "teaching:return_type_mismatch" and mismatch["counterexample"]["call"] == call
    decided["value"] = "1"
    assert teaching.return_type_finding(taught, "int") is None
    decided["raises"] = "ValueError"
    assert teaching.return_type_finding(taught, "int")["code"] == "teaching:return_case_invalid"
