"""The expression wire bridges ordinary candidates and checks witnessed retries."""

import copy
import json

import pytest

from tests.test_inquiry_slots import expression_unit
from uroboros.harness import (
    contract,
    detective,
    inquiry_slots,
    learning,
    premises,
    writer_expression,
)
from uroboros.harness.repair import candidate_key

PROFILE = contract.MODELS["qwen3.5-4b"]


def _prepared():
    unit = expression_unit()
    unit["body"][0]["premises"] = {
        "status": "proposed",
        "authored": {"kind": "person", "model": None, "call": "author"},
        "inputs": {"x": "int"},
        "relations": [{"id": "increment", "when": [], "holds": "result == x + 1", "clause": "Increment x."}],
    }
    code, unit = premises.confirm(unit, "f", "teacher", {"kind": "person", "model": None, "call": "teacher"})
    assert code == "confirmed"
    ordinary = contract.call_payload(unit, "f", PROFILE, "ollama")
    assert isinstance(ordinary, dict)
    return unit, ordinary


def test_expression_attempt_keeps_scaffold_and_emits_unverified_candidate():
    unit, ordinary = _prepared()
    baseline = copy.deepcopy(ordinary)
    planned = writer_expression.plan(unit, "f", PROFILE, "ollama", ordinary)
    assert planned["code"] == writer_expression.READY
    assert ordinary == baseline
    reservation = planned["request"]["write_budget"]
    assert reservation["form"] == "source_expression:v2" and reservation["source"] == "profile"
    # The source seat's uncalibrated form takes the profile fallback, then the 4B headroom policy once.
    assert reservation["reply_allowance"]["original"] == PROFILE["options"]["num_predict"]
    assert reservation["num_predict"] == 2 * PROFILE["options"]["num_predict"]
    assert planned["request"]["payload"]["options"]["num_predict"] == reservation["num_predict"]
    assert reservation["num_predict"] != ordinary["write_budget"]["num_predict"]
    assert reservation["repair_space_sigma"] is None
    prompt = json.loads(planned["request"]["payload"]["messages"][0]["content"])
    assert prompt["function"]["writer_intent"]["relations"][0]["id"] == "increment"
    assert prompt["reply"]["scaffold"] == "def f(x: int) -> int:\n    return __inquiry_slot_0__"

    def send(endpoint, payload, timeout, api):
        # The caller's wall (1) never shortens the request's own deadline: the 4B profile's 180 s scaled to its
        # doubled allowance.
        assert (endpoint, timeout, api) == ("local", 360, "ollama")
        assert payload == planned["request"]["payload"]
        assert payload["format"] == planned["form"]
        return '{"expression":"x - 1"}', {"done_reason": "stop"}

    record, reply = writer_expression.attempt(send, "local", "ollama", 1, unit, "f", planned)
    assert record["reply"] == '{"expression":"x - 1"}'
    assert record["request"] == planned["request"]["payload"]
    assert record["source_expression"]["standing"] == "unverified_candidate"
    assert record["fill"] == writer_expression.TYPED
    source_row, ast_row = contract._calibration_rows(
        "test-model", [record, {"qualname": "f", "write_budget": ordinary["write_budget"]}],
        {}, "written", {"f": {"sigma": 3, "regime": "reference_suite"}},
    )
    assert (source_row["route_by"], source_row["sigma_reference"], source_row["sigma_regime"]) == (
        "source_eligibility", None, None,
    )
    assert (ast_row["route_by"], ast_row["sigma_reference"], ast_row["sigma_regime"]) == (
        "sigma", 3, "reference_suite",
    )
    status, filled = contract.fill(unit, "f", reply)
    assert status == "filled"
    assert filled["body"][0]["signature"] == unit["body"][0]["ast_template"]["signature"]


def test_expression_attempt_refuses_extra_fields_and_statements():
    unit, ordinary = _prepared()
    planned = writer_expression.plan(unit, "f", PROFILE, "ollama", ordinary)
    for value, code in (
        ({"expression": "x + 1", "imports": []}, "writer_expression:envelope"),
        ({"expression": "import math"}, "inquiry_slots:fragment_syntax"),
    ):
        def send(*_args, selected=value):
            return json.dumps(selected), {"done_reason": "stop"}

        record, reply = writer_expression.attempt(send, "local", "ollama", 1, unit, "f", planned)
        assert record["fill"] == code
        assert record["source_expression"]["standing"] == "no_behavioral_judgment"
        assert reply is None
    assert writer_expression.plan(unit, "f", PROFILE, "openai", ordinary)["code"] == "local_calls:encoding_backend_unsupported"
    del unit["body"][0]["premises"]
    assert writer_expression.plan(unit, "f", PROFILE, "ollama", ordinary)["code"] == "writer_expression:intent_unavailable"


def test_cli_previews_the_first_expression_with_the_same_intent(tmp_path, capsys):
    unit, ordinary = _prepared()
    source = tmp_path / "contract.json"
    source.write_text(json.dumps(unit))
    assert contract.main(["--model", "qwen3.5-4b", "request", str(source), "f", "--source-expressions"]) == 0
    planned = json.loads(capsys.readouterr().out)
    assert planned["source_expression"] == writer_expression.READY
    assert planned["payload"]["format"]["required"] == ["expression"]
    shown = json.loads(planned["payload"]["messages"][0]["content"])
    baseline = json.loads(ordinary["payload"]["messages"][0]["content"])
    assert shown["function"]["writer_intent"] == baseline["function"]["writer_intent"]


def _repair(unit):
    return {
        "basis": contract.contract_digest(unit),
        "judgment": "code_wrong",
        "witnesses": [{"call": "f(2)", "observed": {"returns": "1"}, "clause": "Increment x."}],
    }


def test_retry_requires_same_basis_and_a_checked_contradiction(monkeypatch):
    unit, _ordinary = _prepared()
    repair = _repair(unit)
    ordinary = contract.call_payload(unit, "f", PROFILE, "ollama", repair)
    monkeypatch.setattr(detective, "sandbox_state", lambda: "sandboxed")
    for update, code in (
        ({"basis": "old"}, "basis"),
        ({"judgment": "representation_incomplete"}, "ineligible"),
        ({"witnesses": None}, "no_checked_witness"),
        ({"witnesses": [None, {"call": "f(2)", "observed": {"returns": "3"}}]}, "no_checked_witness"),
    ):
        planned = writer_expression.plan(unit, "f", PROFILE, "ollama", ordinary, repair={**repair, **update})
        assert planned == {"code": "writer_expression:" + code}
    monkeypatch.setattr(detective, "sandbox_state", lambda: "unavailable")
    assert writer_expression.plan(unit, "f", PROFILE, "ollama", ordinary, repair=repair) == {
        "code": "writer_expression:sandbox_unavailable"
    }


@pytest.mark.parametrize(("expression", "outcome", "standing"), [
    ("x + 1", writer_expression.TYPED, "witnesses_checked"),
    ("x - 1", "writer_expression:repeated", "unverified_candidate"),
    ("x", "writer_expression:contradicts", "fresh_contradiction"),
    ("x + 2", "writer_expression:unresolved", "no_behavioral_judgment"),
])
def test_retry_checks_the_new_expression_before_returning_its_typed_reply(monkeypatch, expression, outcome, standing):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Fresh witness checking requires the sandbox")
    unit, _ordinary = _prepared()
    repair = _repair(unit)
    ordinary = contract.call_payload(unit, "f", PROFILE, "ollama", repair)
    before = copy.deepcopy(ordinary)
    planned = writer_expression.plan(unit, "f", PROFILE, "ollama", ordinary, repair=repair)
    assert planned["code"] == writer_expression.READY
    assert planned["calls"] == ["f(2)"]
    assert ordinary == before
    context = json.loads(planned["request"]["payload"]["messages"][0]["content"])
    assert context["repair"]["witnesses"] == repair["witnesses"]
    assert "Revise only the open expression" in context["repair"]["instruction"]
    assert context["reply"]["scaffold"] == "def f(x: int) -> int:\n    return __inquiry_slot_0__"
    previous = inquiry_slots.render(unit, "f", {"value": "x - 1"})["reply"]
    raw = json.dumps({"expression": expression})

    def send(*_args):
        return raw, {"done_reason": "stop"}

    if outcome.endswith(":unresolved"):
        monkeypatch.setattr(learning, "observe", lambda *_args: {"status": "unresolved", "code": "learning:timeout"})
    record, reply = writer_expression.attempt(send, "local", "ollama", 1, unit, "f", planned, {candidate_key(previous)})
    evidence = record["source_expression"]
    assert record["reply"] == raw
    assert record["fill"] == evidence["code"] == outcome
    assert evidence["standing"] == standing
    assert evidence["typed_reply"] == inquiry_slots.render(unit, "f", {"value": expression})["reply"]
    assert (reply is not None) == (outcome == writer_expression.TYPED)
    if outcome == writer_expression.TYPED:
        assert evidence["witnesses"][0]["verdict"] == "entailed"
    elif outcome.endswith(":contradicts"):
        assert evidence["witnesses"][0]["verdict"] == "contradicts:relation:increment"
    elif outcome.endswith(":unresolved"):
        assert evidence["witnesses"] == [{"call": "f(2)", "code": "learning:timeout"}]
    else:
        assert "witnesses" not in evidence
