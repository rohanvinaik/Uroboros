"""Explicit experiment temperatures reach both wires without changing seat defaults."""

import copy
import json
from contextvars import Context
from pathlib import Path

import pytest

from uroboros.harness import contract, daemon, local_calls, model, run
from uroboros.harness.cassette import find_cassette

FORM = {"type": "object", "properties": {"value": {"enum": ["ok"]}},
        "required": ["value"], "additionalProperties": False}


def payload(api="ollama", options=None):
    return model.request_payload(api, "test-model", [{"role": "user", "content": "test"}],
                                 {"enum": ["ok"]}, options if options is not None else {"temperature": 0.1},
                                 False, "5m")[0]


def temperature(request, api):
    return request["options"].get("temperature") if api == "ollama" else request.get("temperature")


@pytest.mark.parametrize("api", ["ollama", "openai"])
def test_policy_is_after_merge_and_before_serialization_without_option_mutation(api):
    options = {"temperature": 0.1, "num_predict": 64, "top_p": 0.8}
    before = copy.deepcopy(options)
    ordinary = payload(api, options)
    with model.temperature_policy(0):
        selected = payload(api, options)
        injected = payload(api, {})
    assert options == before
    assert temperature(ordinary, api) == 0.1
    assert temperature(selected, api) == temperature(injected, api) == 0
    expected = copy.deepcopy(ordinary)
    (expected["options"] if api == "ollama" else expected)["temperature"] = 0
    assert selected == expected
    assert temperature(payload(api, options), api) == 0.1
    assert temperature(payload(api, {}), api) is None


def test_nested_exception_and_separate_context_restore_prior_policy():
    with model.temperature_policy(0):
        assert temperature(payload(), "ollama") == 0
        assert Context().run(lambda: temperature(payload(), "ollama")) == 0.1
        with pytest.raises(RuntimeError, match="interrupted"), model.temperature_policy(0.75):
            assert temperature(payload(), "ollama") == 0.75
            raise RuntimeError("interrupted")
        assert temperature(payload(), "ollama") == 0
    assert temperature(payload(), "ollama") == 0.1


@pytest.mark.parametrize("invalid", [None, True, False, "0", [], {}, -1, -0.1, float("nan"), float("inf"), -float("inf")])
def test_invalid_policy_never_enters_or_changes_outer_scope(invalid):
    with model.temperature_policy(0.5):
        with pytest.raises(ValueError, match="^model:temperature_policy_invalid$"), model.temperature_policy(invalid):
            pytest.fail("invalid policy entered")
        assert temperature(payload(), "ollama") == 0.5
    assert temperature(payload(), "ollama") == 0.1


@pytest.mark.parametrize("api", ["ollama", "openai"])
@pytest.mark.parametrize("invalid", [None, True, False, 0.1, "0", float("nan"), float("inf")])
def test_direct_payload_mismatch_is_named_without_post_or_rewrite(api, invalid, monkeypatch):
    request = payload(api)
    (request["options"] if api == "ollama" else request)["temperature"] = invalid
    before = json.dumps(request)
    monkeypatch.setattr(model, "_post", lambda *args: pytest.fail("mismatch reached transport"))
    with model.temperature_policy(0), pytest.raises(ValueError, match="^model:temperature_policy_mismatch$"):
        model.chat("http://unused", request, 1, api)
    assert json.dumps(request) == before


@pytest.mark.parametrize("direct", [None, {}, {"options": None}, {"options": []}])
def test_missing_or_malformed_direct_payload_is_policy_mismatch(direct, monkeypatch):
    monkeypatch.setattr(model, "_post", lambda *args: pytest.fail("malformed payload reached transport"))
    with model.temperature_policy(0), pytest.raises(ValueError, match="^model:temperature_policy_mismatch$"):
        model.chat("http://unused", direct, 1, "ollama")


@pytest.mark.parametrize("api", ["ollama", "openai"])
@pytest.mark.parametrize("role", ["writer", "daemon-judge", "inquiry", "design", "taste", "confirmation"])
def test_real_request_consumers_send_and_record_final_policy(api, role, monkeypatch):
    profile = {**copy.deepcopy(contract.MODELS["qwen3.5-4b"]), "api": api}
    profile["options"] = {**profile["options"], "temperature": 0.6}
    monkeypatch.setitem(contract.MODELS, "temperature-test", profile)
    original = copy.deepcopy(profile)
    sent = []

    def post(url, request, timeout):
        sent.append(copy.deepcopy(request))
        content = json.dumps({"answer": "ok", "answers": "ok"} if role == "writer" else
                             {"answers" if role == "daemon-judge" else "answer": {"value": "ok"}})
        return {"message": {"content": content}} if api == "ollama" else {"choices": [{"message": {"content": content}}]}

    monkeypatch.setattr(model, "_post", post)
    monkeypatch.setattr(model, "_note_used", lambda *args: None)
    seat = daemon._seat(find_cassette("daemon-judge"), profile)
    assert seat.options["temperature"] == 0.1
    assert temperature(run.plan(seat, {"record": "test"}, {"answers": FORM})["payload"], api) == 0.1
    with model.temperature_policy(0):
        if role == "writer":
            unit = json.loads((Path(__file__).parent / "fixtures/corpus/clamp/contract.json").read_text())
            request = contract.call_payload(unit, "clamp", profile, api)
            assert isinstance(request, dict)
            entry, reply = contract._sent(model.chat, "http://unused", api, 1, "clamp", request)
            assert reply is not None
            recorded = entry["request"]
        elif role == "daemon-judge":
            request = run.plan(seat, {"record": "test"}, {"answers": FORM})
            result = run.invoke(seat, {"record": "test"}, {"answers": FORM})
            assert result.status == "admitted"
            assert len(result.records) == 1
            recorded = request["payload"]
        else:
            result = local_calls.ask("temperature-test", "test", FORM, role)
            assert result["outcome"] == "admitted"
            recorded = result["request"]["payload"]
    assert len(sent) == 1
    assert recorded == sent[0]
    assert temperature(sent[0], api) == 0
    assert profile == original
    assert seat.options["temperature"] == 0.1
    assert temperature(run.plan(seat, {"record": "test"}, {"answers": FORM})["payload"], api) == 0.1


def test_ordinary_chat_keeps_explicit_payload_and_does_not_impose_policy(monkeypatch):
    request = payload(options={"temperature": 0.1})
    sent = []
    monkeypatch.setattr(model, "_post", lambda url, value, timeout: sent.append(copy.deepcopy(value)) or {"message": {"content": "ok"}})
    monkeypatch.setattr(model, "_note_used", lambda *args: None)
    assert model.chat("http://unused", request, 1, "ollama")[0] == "ok"
    assert sent == [request]
    assert sent[0]["options"]["temperature"] == 0.1
