"""The optional expression wire returns an unverified ordinary typed reply."""

import copy
import json

from tests.test_inquiry_slots import expression_unit
from uroboros.harness import contract, premises, writer_expression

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
    prompt = json.loads(planned["request"]["payload"]["messages"][0]["content"])
    assert prompt["function"]["writer_intent"]["relations"][0]["id"] == "increment"
    assert prompt["reply"]["scaffold"] == "def f(x: int) -> int:\n    return __inquiry_slot_0__"

    def send(endpoint, payload, timeout, api):
        assert (endpoint, timeout, api) == ("local", 1, "ollama")
        assert payload == planned["request"]["payload"]
        assert payload["format"] == planned["form"]
        return '{"expression":"x - 1"}', {"done_reason": "stop"}

    record, reply = writer_expression.attempt(send, "local", "ollama", 1, unit, "f", planned)
    assert record["reply"] == '{"expression":"x - 1"}'
    assert record["request"] == planned["request"]["payload"]
    assert record["source_expression"]["standing"] == "unverified_candidate"
    assert record["fill"] == writer_expression.TYPED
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
