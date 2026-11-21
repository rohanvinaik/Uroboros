"""An exact result type is an independently confirmed and executable obligation."""

import json
from pathlib import Path

import pytest

from uroboros.harness import (
    authoring,
    contract,
    detective,
    inquiry_slots,
    junction,
    learning,
    observations,
    premises,
    teaching,
)

EXHIBIT = Path(__file__).resolve().parents[1] / "experiments" / "assisted-print-shop"


@pytest.fixture
def typed_postcard():
    unit = json.loads((EXHIBIT / "confirmed.json").read_bytes())
    held = contract._find(unit, "sheets")[0]["premises"]
    original = held["confirmation"]["restatement"]
    held["relations"].append({"id": "whole", "when": [], "holds": "type(result) is int", "clause": "Tell me how many whole sheets to pull for an order."})
    assert premises.state(unit, "sheets") == "premises:unconfirmed"
    status, unit = premises.confirm(unit, "sheets", "reviewer", {"kind": "person", "model": None, "call": "type-regression"})
    assert status == "confirmed"
    intent = contract.call_context(unit, "sheets")["function"]["writer_intent"]
    assert intent["restatement"] != original
    assert intent["relations"][-1]["holds"] == "type(result) is int"
    assert intent["relations"][-1]["result_type"] == "int"
    return unit


def test_exact_result_syntax_does_not_enable_general_type_calls():
    assert contract._relation_ok("type(result) is int", {"postcards"})
    for expression in ("type(postcards) is int", "type(result) == int", "type(result, (), {}) is int", "type(result) is float"):
        assert not contract._relation_ok(expression, {"postcards"})


def test_typed_observations_refute_fraction_and_boolean_without_refuting_one(typed_postcard):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Requires the sandbox for actual typed observations")
    records = []
    for expression, point, kind in (("True", 17, "bool"), ("2.5", 35, "float"), ("1", 17, "int")):
        candidate = inquiry_slots.render(typed_postcard, "sheets", {"result": expression})
        found = learning.observe(typed_postcard, "sheets", candidate["reply"], f"sheets({point})")
        assert found["status"] == "observed"
        assert found["record"]["result_type"] == kind
        records.append(found["record"])

    check, judged = premises.decide_records(typed_postcard, "sheets", records)
    assert check == "checked"
    assert [(judgment["verdict"], judgment["expected"]) for judgment in judged.values()] == [
        ("contradicts:relation:whole", "type:int"),
        ("contradicts:relation:whole", "type:int"),
        ("entailed", None),
    ]
    with_type = records[2]
    legacy = {key: value for key, value in with_type.items() if key != "result_type"}
    assert premises.decide_witness(typed_postcard, "sheets", legacy)["verdict"] == "cannot_tell"
    assert premises.decide_witness(typed_postcard, "sheets", {**legacy, "result_type": "bool"})["verdict"] == "cannot_tell"

    tests = junction.derived(records, judged)
    assert contract._derived_ok(tests) and tests[0]["expected"] == "type:int"
    source = contract._derived_test("sheets", 0, tests[0])
    _check_return_types(source, "test_sheets_derived_0")
    [assertion] = (line for line in source.splitlines() if line.strip().startswith("assert"))
    assert observations.asserted_call({"phase": "call", "status": "failed", "line": assertion}, "sheets") == "sheets(17)"


def _check_return_types(source, name):
    class CustomInteger(int):
        pass

    def call(value):
        namespace = {"sheets": lambda _postcards: value}
        exec(source, namespace)  # noqa: S102 — execute the actual generated test in a controlled namespace
        namespace[name]()

    call(1)
    for wrong in (True, 1.0, CustomInteger(1)):
        with pytest.raises(AssertionError):
            call(wrong)


def test_teaching_renders_exact_python_result_type(typed_postcard):
    taught = teaching.derive(typed_postcard, "sheets")
    assert isinstance(taught, dict)
    check = next(test for test in taught["tests"] if test["premise"] == "whole")
    assert check["cases"] and check["result_type"] == "int"
    _check_return_types(teaching._render_test("sheets", check), check["name"])


def test_supported_property_operation_stays_open_through_authoring_and_writer(typed_postcard):
    result = authoring.finalize(typed_postcard)
    assert result["outcome"] == "written", result["residuals"]
    finalized = result["contract"]
    assert result["derivations"][0]["kind"] == "least_sufficient_count"
    node = contract._find(finalized, "sheets")[0]
    assert node["code"] is None
    assert node["ast_template"]["holes"] == {"result": "expr"}
    [operation] = contract.call_context(finalized, "sheets")["function"]["writer_intent"]["operations"]
    assert operation == {"cell": "result", "operation": "least_sufficient_count", "quantity": "postcards",
                         "capacity_per_unit": 17, "relations": ["cover", "minimal", "whole"]}
    assert "builtins.type(sheets(" in node["intent_test"]["source"]


@pytest.mark.parametrize(("expression", "result_type", "verdict"), [
    ("True", "bool", "contradicts:relation:whole"),
    ("1", "int", "entailed"),
])
def test_junction_observes_type_of_a_legacy_equal_value_pin(typed_postcard, tmp_path, expression, result_type, verdict):
    if detective.sandbox_state() != "sandboxed" or detective.engine().get("state") != "ok":
        pytest.skip("Requires a contained Detective engine for actual typed observations")
    candidate = inquiry_slots.render(typed_postcard, "sheets", {"result": expression})
    status, source = contract.render_module(candidate["contract"])
    assert status == "ok"
    (tmp_path / "press.py").write_text(source)
    pin = "tests/detective/test_press.py"
    (tmp_path / pin).parent.mkdir(parents=True)
    (tmp_path / pin).write_text("from press import sheets\n\ndef test_recorded():\n    result = sheets(17)\n    assert result == 1\n")
    result = junction.run(tmp_path, candidate["contract"], "sheets", pin, "qwen3.5-4b")
    [record] = result["records"]
    assert record.get("pin_observed") == {"returns": "1"}, record
    assert record["observed"] == {"returns": expression}
    assert record["result_type"] == result_type
    assert result["judged"][record["id"]]["verdict"] == verdict
    assert len(result["handbacks"]) == (1 if expression == "True" else 0)
