"""Checked postcard reissues reach the writer's ordinary learning consumer."""

import json
from pathlib import Path

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_loop import WRITER, Rounds, expr, jsonl, written
from tests.test_repair_line import (
    checked_admission,
    no_detective,
    replay_round,
    writer_request,
)
from uroboros.harness import contract, decisions, junction, learning, line, teaching

POSTCARD = Path(__file__).resolve().parents[1] / "experiments/assisted-print-shop/confirmed.json"


def postcard_replay(name):
    """Reuse only Detective's protocol fixture, relocated to the postcard test."""
    recorded = json.dumps(fixture(name))
    return replay_round(json.loads(
        recorded.replace("test_clamp.py", "test_press.py")
        .replace("clamp.py", "press.py").replace("clamp", "sheets")
    ))


def response(expression):
    return json.dumps({"holes": {"result": expr(expression)}})


def no_junction_rules(*args, **kwargs):
    return {"check": "checked", "records": [], "judged": {}, "derived": [], "handbacks": []}


@pytest.mark.parametrize("wrapped", [False, True], ids=["direct", "generated_exact"])
def test_postcard_reissue_points_reach_the_writer_and_restore(tmp_path, monkeypatch, wrapped):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    unit = json.loads(POSTCARD.read_text())
    if wrapped:
        test = contract._find(unit, "sheets")[0]["intent_test"]
        cases = [(0, 0), (1, 1), (17, 1), (18, 2), (51, 3)]
        test["source"] = "def test_sheets():\n" + teaching._EXACT + "".join(
            f"    assert exact(sheets({point}), {value})\n" for point, value in cases
        )
    source = written(tmp_path, unit)
    out = tmp_path / "serial"
    failed = postcard_replay("clamp_failing")
    first = response("17 // postcards")
    guarded = response("0 if postcards == 0 else 17 // postcards")
    wrong = json.dumps({"decision": "code_wrong"})
    chat = FakeChat(first, wrong, guarded, wrong, first)
    runner = Rounds(out, failed, failed, no_detective)

    result = line.execute_line(source, out, WRITER, "local", 2, chat=chat, runner=runner)

    assert [row["ending"] for row in result["rounds"]] == ["audit:fix_failing_test"] * 2
    assert result["outcome"] == "escalated"
    [escalated] = result["escalated"]
    assert escalated["handback"]["ending"] == decisions.REPEATED
    assert chat.calls == 5
    assert all(replay.left == 0 for replay in runner.replays.values())
    ledger_file = out / "learning-memory.json"
    ledger = learning.validate(json.loads(ledger_file.read_text()))
    zero, one = ledger["rules"]
    assert zero["record"]["call"] == "sheets(0)"
    assert zero["record"]["observed"] == {"raises": "ZeroDivisionError"}
    assert zero["judgment"]["verdict"] == "contradicts:relation:returns"
    assert one["record"]["call"] == "sheets(1)"
    assert one["record"]["observed"] == {"returns": "17"}
    assert one["judgment"]["verdict"] == "contradicts:relation:minimal"
    for index, (rule, reply) in enumerate(zip(ledger["rules"], [first, guarded], strict=True)):
        origin = rule["origin"]
        assert origin["kind"] == "reissue"
        assert origin["candidate"] == json.loads(reply)
        assert origin["basis"] == contract.contract_digest(unit)
        round_dir = out / f"round_{index:02d}"
        assert origin["round"] == str(round_dir)
        snapshot = json.loads((round_dir / "contract.json").read_text())
        assert rule["source"]["contract"] == snapshot
        assert rule["source"]["digest"] == contract.contract_digest(snapshot)
        assert rule["source"]["function"] == "sheets"
    assert [event["rule"] for event in result["learning_events"]] == [zero["id"], one["id"]]
    assert jsonl(out / "round_02" / "calls.jsonl")[0]["fill"] == decisions.REPEATED
    second_request, _ = writer_request(out, 1)
    third_request, _ = writer_request(out, 2)
    assert second_request["learning"]["constraints"] == [{"call": "sheets(0)"}]
    assert third_request["learning"]["constraints"] == [{"call": "sheets(0)"}, {"call": "sheets(1)"}]

    restored = tmp_path / "restored"
    clean = postcard_replay("clamp")
    restored_runner = Rounds(restored, clean)
    replacement = response("(postcards + 16) // 17")
    recovered = line.execute_line(
        source, restored, WRITER, "local", 2, chat=FakeChat(replacement),
        runner=restored_runner, learning_memory_file=ledger_file,
    )
    assert recovered["outcome"] == "done", recovered
    assert all(replay.left == 0 for replay in restored_runner.replays.values())
    play = json.loads((restored / "round_00" / "play.json").read_text())
    checked = play["learning"]["checks"]["sheets"]
    assert checked["status"] == "compatible"
    assert [(row["call"], row["rules"]) for row in checked["checks"]] == [
        ("sheets(postcards=0)", [zero["id"]]),
        ("sheets(postcards=1)", [one["id"]]),
    ]


def test_reissue_without_bounded_observation_retains_no_rule(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    unavailable = {"status": "unresolved", "code": "inquiry:runtime_unavailable"}
    monkeypatch.setattr(learning, "observe", lambda *_: unavailable)
    out = tmp_path / "run"
    chat = FakeChat(response("17 // postcards"), json.dumps({"decision": "code_wrong"}),
                    response("(postcards + 16) // 17"))
    runner = Rounds(out, postcard_replay("clamp_failing"), postcard_replay("clamp"))
    source = written(tmp_path, json.loads(POSTCARD.read_text()))

    result = line.execute_line(source, out, WRITER, "local", 1, chat=chat, runner=runner)

    assert result["outcome"] == "done"
    [event] = result["learning_events"]
    assert event["status"] == "unresolved"
    residual = {"test": "tests/test_press.py::test_sheets", "call": "sheets(0)", "code": unavailable["code"]}
    assert event["residuals"] == [residual]
    assert json.loads((out / "learning-memory.json").read_text()) == learning.empty()
    request, _ = writer_request(out, 1)
    assert request["repair"]["test_rerun"]["calls"] == [residual]
    assert not request.get("learning", {}).get("constraints")


def test_reissue_cannot_retain_against_a_changed_round_snapshot(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    snapshot = out / "round_00" / "contract.json"

    class ChangedRound(FakeChat):
        def __call__(self, endpoint, payload, timeout_s, api="openai"):
            if self.calls == 1:
                changed = json.loads(snapshot.read_text())
                changed["body"][0]["domain"] = "postcards >= -1"
                snapshot.write_text(json.dumps(changed))
            return super().__call__(endpoint, payload, timeout_s, api)

    chat = ChangedRound(response("17 // postcards"), json.dumps({"decision": "code_wrong"}),
                        response("(postcards + 16) // 17"))
    runner = Rounds(out, postcard_replay("clamp_failing"), postcard_replay("clamp"))
    source = written(tmp_path, json.loads(POSTCARD.read_text()))

    result = line.execute_line(source, out, WRITER, "local", 1, chat=chat, runner=runner)

    assert result["outcome"] == "done"
    [event] = result["learning_events"]
    assert event["status"] == "unresolved"
    assert event["residuals"] == [{"code": "learning:reissue_basis_unavailable"}]
    assert json.loads((out / "learning-memory.json").read_text()) == learning.empty()
    request, _ = writer_request(out, 1)
    assert not request.get("learning", {}).get("constraints")
