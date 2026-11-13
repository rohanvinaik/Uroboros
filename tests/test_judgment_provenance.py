"""Autonomous judgment attribution through the real play/daemon orchestration, with replayed CLI and fake chat."""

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
    with_command,
)
from uroboros.harness import contract, daemon, junction, premises, run
from uroboros.harness.model import TransportError

TARGET = "labels.py::label"
KEYS = {"doc", "intent_tests", "must_never", "derived_intent_tests", "premises", "premises_state", "premises_restatement"}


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


class FlagReplay:
    """Replay normal CLI commands exactly; validate and answer the dynamic, attributed flag command separately."""

    def __init__(self, case, root, *, count=1, refuse=False, no_flags=False):
        self.root, self.refuse = root, refuse
        self.flags = []
        prefix = [result(case["steps"][i], root) for i in range(3)]
        asks = [boundary(case, root, str(i)) for i in range(count)]
        if refuse or no_flags:
            ending = doctor_step(root, TARGET)
        else:
            ending = with_command(result(case["steps"][4], root), asks[-1]["argv"])
        self.replay = Replay([*prefix, *asks, ending])

    def __call__(self, argv):
        if argv[0] != "flag":
            return self.replay(argv)
        assert argv[:2] == ["flag", TARGET]
        assert argv[3] == "--note" and argv[5:] == ["--json", "--project-root", self.root]
        attribution = json.loads(argv[4])
        assert set(attribution) == {"claim_kind", "identity", "reason"}
        self.flags.append({"id": argv[2], "attribution": attribution, "argv": list(argv)})
        payload = {"verdict": "REFUSED", "reason": "no_surviving_mutant", "survivors": []} if self.refuse else {
            "verdict": "RECORDED", "function_key": TARGET, "mutant_id": argv[2], "flag": "equivalent", "note": argv[4],
        }
        return {"exit": 1 if self.refuse else 0, "payload": payload, "stdout": json.dumps(payload), "stderr": "", "seconds": 0.0}


def possession(folder):
    return [json.loads(line) for line in (folder / "possession.jsonl").read_text().splitlines()]


def test_actual_play_logs_fresh_call_identities_and_binds_every_freedom(tmp_path, monkeypatch):
    case = with_obligations()
    src = tmp_path / "contract.json"
    src.write_text(json.dumps(case["contract"]))
    out = tmp_path / "play"
    out.mkdir()
    replay = FlagReplay(case, str(out.resolve()), count=2)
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
    monkeypatch.setattr(junction, "run", lambda *args, **kwargs: {"check": "nothing_to_check", "records": [], "judged": {}, "handbacks": []})
    reasons = ["First independent judgment; punctuation: é, \"x\"", "Second independent judgment"]
    chat = ObservedChat(*(answers({"freedom": reason}) for reason in reasons))
    played = contract.play(src, out, chat=chat, runner=replay)
    assert played["detective"]["functions"]["label"]["route"] == "done"
    assert chat.calls == 2 and replay.replay.left == 0 and len(replay.flags) == 2
    entries = possession(out)
    judgments = [entry for entry in entries if entry["act"] == "judge"]
    flag_logs = [entry for entry in entries if entry["act"] == "flag"]
    flags = [entry for entry in played["detective"]["functions"]["label"]["runs"] if entry["argv"][0] == "flag"]
    assert len(judgments) == len(flag_logs) == len(flags) == 2
    assert len({entry["identity"]["call"] for entry in judgments}) == 2
    for i, (judgment, flag, logged) in enumerate(zip(judgments, flags, flag_logs, strict=True)):
        identity = judgment["identity"]
        assert identity == {"kind": "model", "model": chat.payloads[i]["model"], "call": "daemon-judge:" + allocated[i]}
        assert uuid.UUID(identity["call"].partition(":")[2]).version == 4
        assert judgment["claim_kind"] == "model_judgment"
        assert judgment["shown"] == shown(chat, i)
        assert set(judgment["outcome"]) == {field.name for field in dataclasses.fields(run.Outcome)}
        assert judgment["outcome"]["records"][0]["content"] == answers({"freedom": reasons[i]})
        assert judgment["outcome"]["model"] == identity["model"]
        expected = {"claim_kind": "model_judgment", "identity": identity, "reason": reasons[i]}
        assert flag["attribution"] == flag["move"]["attribution"] == logged["attribution"] == replay.flags[i]["attribution"] == expected
        assert logged["decision"] == flag["decision"]
    seen = shown(chat)["contract"]
    node = case["contract"]["body"][0]
    assert set(seen) == KEYS
    assert seen["derived_intent_tests"] == node["intent_test"]["derived"]
    assert seen["premises"] == node["premises"] and seen["premises_state"] == "known"
    assert seen["premises_restatement"] == premises.restatement(premises.compile_premises(case["contract"], "label"))
    assert "label('VIP-1')" in (out / "tests/test_labels.py").read_text()


@pytest.mark.parametrize("mode", ["transport", "preflight"])
def test_failed_or_absent_wire_call_is_attributed_and_cannot_flag(tmp_path, monkeypatch, mode):
    case = fixture("label")
    root = laid_out(case, tmp_path)
    replay = FlagReplay(case, root, no_flags=True)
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
    assert not replay.flags and replay.replay.left == 0
    if mode == "preflight":
        assert chat.calls == 0 and judgment["outcome"]["records"] == []
    else:
        assert chat.calls > 0 and judgment["outcome"]["records"]
        assert all(record["error"] == "scripted transport failure" for record in judgment["outcome"]["records"])


def test_detective_refusal_keeps_provenance_and_does_not_resume(tmp_path):
    case = fixture("label")
    root = laid_out(case, tmp_path)
    replay = FlagReplay(case, root, refuse=True)
    chat = FakeChat(answers({"freedom": "test judgment subject to Detective refusal"}))
    driven = drive(tmp_path, case, replay, chat)
    function = driven["functions"]["label"]
    assert (function["route"], function["ending"]) == ("handback", "judge:flag_refused:BOUNDARY_0")
    [flag] = [entry for entry in function["runs"] if entry["argv"][0] == "flag"]
    assert flag["exit"] == 1 and flag["decision"]["verdict"] == "REFUSED"
    assert flag["attribution"] == flag["move"]["attribution"] == replay.flags[0]["attribution"]
    assert replay.replay.left == 0 and replay.replay.ran[-1][0] == "doctor"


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
