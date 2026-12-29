"""Judgment attribution through the daemon's judgment seat, with replayed CLI and fake chat."""

import copy
import dataclasses
import json
import uuid

import pytest

from tests.detective_replay import (
    FakeChat,
    Replay,
    answers,
    doctor_step,
    drive,
    fixture,
    laid_out,
    result,
    shown,
)
from uroboros.harness import contract, daemon, premises, run
from uroboros.harness.model import TransportError

TARGET = "labels.py::label"


def with_obligations():
    case = fixture("label")
    node = case["contract"]["body"][0]
    node["intent_test"]["derived"] = [{
        "call": "label('VIP-1')", "expected": "'vip'", "clause": "VIP-1 is vip", "provenance": "premise",
        "witness": {"call": "label('VIP-1')", "observed": {"returns": "'std'"}},
    }]
    node["premises"] = {
        "status": "proposed", "inputs": {"code": "str"}, "results": ["returns:'std'", "returns:'vip'"],
        "rules": [{"id": "vip_example", "when": [["code", "==", "VIP-1"]], "then": "returns:'vip'", "clause": "VIP-1 is vip"}],
        "authored": {"kind": "model", "model": "test-model", "call": "test-author"},
    }
    assert contract.contract_verdict(case["contract"]) == "ok"
    status, confirmed = premises.confirm(case["contract"], "label", "test confirmer", {"kind": "model", "model": "test-model", "call": "test-confirm"})
    assert status == "confirmed"
    case["contract"] = confirmed
    return case


def boundary(case, root, suffix):
    """Construct a supply decision from the recorded label stop; this is a test record, not a real measurement."""
    step = result(case["steps"][3], root)
    step["payload"]["decision"]["plan"] = {
        "kind": "boundary", "items": [{"relation": "code == 'VIP-1'", "mutants": [{"id": "BOUNDARY_" + suffix}]}],
        "item_total": 1, "obligation_total": 1, "note": "test boundary",
    }
    return step


def stopped_replay(case, root):
    """The recorded run up to Detective's stop for values, the stop's boundary ask, then the doctor read that follows a
    hand-back. No flag command is among the steps, so any the harness ran would fail the replay."""
    prefix = [result(case["steps"][i], root) for i in range(3)]
    return Replay([*prefix, boundary(case, root, "0"), doctor_step(root, TARGET)])


def possession(folder):
    return [json.loads(line) for line in (folder / "possession.jsonl").read_text().splitlines()]


@pytest.mark.parametrize("mode", ["transport", "preflight"])
def test_failed_or_absent_wire_call_is_attributed_and_cannot_flag(tmp_path, monkeypatch, mode):
    case = fixture("label")
    root = laid_out(case, tmp_path)
    replay = stopped_replay(case, root)
    chat = FakeChat(*(TransportError("scripted transport failure") for _ in range(4)))
    if mode == "preflight":
        seat = daemon._seat
        monkeypatch.setattr(daemon, "_seat", lambda *args, **kwargs: dataclasses.replace(seat(*args, **kwargs), category="invalid-test-category"))
    driven = drive(tmp_path, case, replay, chat)
    [judgment] = [entry for entry in possession(tmp_path) if entry["act"] == "judge"]
    assert judgment["identity"]["call"].startswith("daemon-judge:")
    assert judgment["claim_kind"] == "model_judgment"
    assert judgment["status"] == judgment["outcome"]["status"] != "admitted"
    assert driven["functions"]["label"]["route"] == "handback"
    assert all(argv[0] != "flag" for argv in replay.ran) and replay.left == 0
    if mode == "preflight":
        assert chat.calls == 0 and judgment["outcome"]["records"] == []
    else:
        assert chat.calls > 0 and judgment["outcome"]["records"]
        assert all(record["error"] == "scripted transport failure" for record in judgment["outcome"]["records"])


def test_a_model_that_cannot_tell_flags_nothing_and_the_mutant_stays_open(tmp_path):
    """No value and no freedom: the stop ends as cannot-tell and no flag is run, so a mutant no input distinguishes stays
    candidate-equivalent (unknown) in Detective's record, never manually equivalent."""
    case = fixture("label")
    root = laid_out(case, tmp_path)
    replay = stopped_replay(case, root)
    chat = FakeChat(answers({"cannot_tell": None}))
    driven = drive(tmp_path, case, replay, chat)
    function = driven["functions"]["label"]
    assert (function["route"], function["ending"]) == ("handback", "judge:cannot_tell")
    assert all(argv[0] != "flag" for argv in replay.ran) and replay.left == 0 and replay.ran[-1][0] == "doctor"


def test_a_freedom_answer_is_refused_and_flags_nothing(tmp_path):
    """A freedom declared a mutant equivalent on one reading, with no audit. It is no longer an answer: the reply is refused
    as an invalid answer, and no flag command is run."""
    case = fixture("label")
    root = laid_out(case, tmp_path)
    replay = stopped_replay(case, root)
    chat = FakeChat(answers({"freedom": "test judgment that must not flag"}))
    driven = drive(tmp_path, case, replay, chat)
    function = driven["functions"]["label"]
    assert (function["route"], function["ending"]) == ("handback", "judge:invalid:answer:0")
    assert all(argv[0] != "flag" for argv in replay.ran) and replay.left == 0 and replay.ran[-1][0] == "doctor"


def test_a_supply_judgment_is_admitted_and_attributed_to_its_own_fresh_call(tmp_path, monkeypatch):
    """A supply judgment is admitted and its call attributed: a fresh model-call identity, allocated before the invocation,
    the shown record and the admitted outcome. The next command it puts on the stop is the recorded converge with the values
    as its --input (``('VIP-1',)``), and the run settles on it."""
    case = fixture("label")
    root = laid_out(case, tmp_path)
    replay = Replay([result(case["steps"][i], root) for i in range(5)])
    allocated = []
    make_uuid = uuid.uuid4

    def fresh():
        value = make_uuid()
        allocated.append(value.hex)
        return value

    class ObservedChat(FakeChat):
        def __call__(self, *args, **kwargs):
            assert len(allocated) == self.calls + 1  # allocation precedes the actual invocation
            return super().__call__(*args, **kwargs)

    monkeypatch.setattr(daemon.uuid, "uuid4", fresh)
    chat = ObservedChat(answers({"supply": {"code": "VIP-1"}}))
    driven = drive(tmp_path, case, replay, chat)
    assert (driven["functions"]["label"]["route"], replay.left, chat.calls) == ("done", 0, 1)
    [judgment] = [entry for entry in possession(tmp_path) if entry["act"] == "judge"]
    identity = judgment["identity"]
    assert identity == {"kind": "model", "model": chat.payloads[0]["model"], "call": "daemon-judge:" + allocated[0]}
    assert uuid.UUID(identity["call"].partition(":")[2]).version == 4
    assert (judgment["claim_kind"], judgment["status"]) == ("model_judgment", "admitted")
    assert judgment["shown"] == shown(chat)
    assert set(judgment["outcome"]) == {field.name for field in dataclasses.fields(run.Outcome)}
    assert judgment["outcome"]["records"][0]["content"] == answers({"supply": {"code": "VIP-1"}})
    assert judgment["outcome"]["model"] == identity["model"]
    assert replay.ran[-1][2:4] == ["--input", "('VIP-1',)"]


@pytest.mark.parametrize("premise", [None, {}, {"status": "proposed"}])
def test_uncompilable_stated_premises_remain_visible(premise):
    unit = fixture("label")["contract"]
    unit["body"][0]["premises"] = premise
    projected = contract.judge_contract(unit, "label")
    assert projected["premises"] == premise
    assert projected["premises_state"] == projected["premises_restatement"] == "premises:uncompilable:structure"


def test_missing_premises_are_named_and_unknown_target_stays_named():
    unit = fixture("label")["contract"]
    projected = contract.judge_contract(unit, "label")
    assert projected["premises"] is None
    assert projected["premises_state"] == projected["premises_restatement"] == "premises:missing"
    assert projected["derived_intent_tests"] == []
    assert contract.judge_contract(unit, "unknown") == "unknown_target"


def test_projection_preserves_all_derived_fields_and_does_not_mutate_the_contract():
    case = with_obligations()
    unit = case["contract"]
    unit["body"][0]["premises"]["status"] = "proposed"
    unit["body"][0]["premises"].pop("confirmation")
    before = copy.deepcopy(unit)
    projected = contract.judge_contract(unit, "label")
    assert projected["premises_state"] == "premises:unconfirmed"
    assert "VIP-1" in projected["premises_restatement"]
    assert projected["derived_intent_tests"] == unit["body"][0]["intent_test"]["derived"]
    projected["derived_intent_tests"][0]["witness"]["observed"]["returns"] = "'changed copy'"
    projected["premises"]["rules"][0]["clause"] = "changed copy"
    assert unit == before
