"""Real source conversion and line orchestration; Detective and chat are replayed.

The runtime executes the experiments. Replayed Detective, junction and admission
outcomes test routing only and supply no capability or correctness claim.
"""

import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_loop import WRITER, Junctions, Rounds, reissued_clamp, written
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import admission, contract, inquiry_schema, junction, line, repair


def whole_body():
    unit = reissued_clamp()
    unit["body"][0]["ast_template"] = {
        "signature": fixture("clamp")["contract"]["body"][0]["signature"],
        "code": {"$slot": "body"}, "holes": {"body": "body"}, "choices": {},
    }
    assert contract.contract_verdict(unit) == "ok"
    return unit


def returning(name):
    return json.dumps({"holes": {"body": [{"_type": "Return", "value": {"_type": "Name", "id": name, "ctx": "Load"}}]}})


def experiment(body, call="clamp(0, 1, 3)"):
    frame = inquiry_schema.frame(whole_body(), "clamp")
    assert frame["status"] == "ready"
    return json.dumps({"answer": {"operation": "execute",
                                 "definition": frame["prefix"] + body, "call": call,
                                 "claim": "Investigate this candidate on the boundary.", "revision_of": None}})


@pytest.mark.parametrize("accepted", [True, False])
def test_observed_body_skips_writer_reencoding_but_still_needs_admission(tmp_path, monkeypatch, accepted):
    out = tmp_path / "run"
    admitted = checked_admission(monkeypatch)
    if not accepted:
        monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: {"outcome": "refused"})
    checks = Junctions(False)
    monkeypatch.setattr(junction, "run", checks)
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return min(max(value, low), high)"))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp")))
    original = whole_body()
    result = line.execute_line(written(tmp_path, original), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=1)
    assert result["outcome"] == ("done" if accepted else "admission_failed")
    assert chat.calls == 3  # writer, receiver, experiment; no second writer
    assert len(checks.calls) == 1
    assert all(replay.left == 0 for replay in runner.replays.values())
    assert not (out / "round_01" / "calls.jsonl").exists()
    candidate = json.loads((out / "inquiry_01" / "candidate.json").read_text())
    assert candidate["status"] == "proposed" and candidate["provenance"]["standing"] == "proposed"
    current = json.loads((out / "round_01" / "contract.json").read_text())
    assert current["body"][0]["intent_test"] == original["body"][0]["intent_test"]
    assert current["body"][0]["premises"] == original["body"][0]["premises"]
    if accepted:
        assert admitted[0][0] == out / "round_01"


def test_returned_wrong_body_is_rejected_and_remembered_before_another_candidate(tmp_path, monkeypatch):
    out = tmp_path / "run"
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return high", "clamp(4, 1, 3)"), json.dumps({"decision": "code_wrong"}),
                    experiment("return min(max(value, low), high)"))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp_failing")),
                    replay_round(fixture("clamp")))
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=1)
    assert result["outcome"] == "done" and chat.calls == 5
    assert [row["ending"] for row in result["rounds"]] == ["audit:fix_failing_test"] * 2
    candidate = json.loads((out / "inquiry_01" / "candidate.json").read_text())
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    record = repair.recall(memory, memory["basis"], candidate["reply"])
    assert record is not None and record["ending"] == "audit:fix_failing_test"
    assert record["evidence_round"] == str(out / "round_01")
    assert len(repair.rejected_candidates(memory, memory["basis"])) == 2


def test_resolved_inquiry_point_rejects_the_body_before_detective(tmp_path, monkeypatch):
    out = tmp_path / "run"
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    good = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return high"), json.dumps(good))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp")))
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=1)
    assert result["outcome"] == "done" and chat.calls == 4
    candidate = json.loads((out / "inquiry_01" / "candidate.json").read_text())
    assert candidate["disposition"] == "rejected_by_learning"
    assert candidate["learning"]["status"] == "contradicts"
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    record = repair.recall(memory, memory["basis"], candidate["reply"])
    assert record is not None
    assert record["ending"] == "learning:contradicts" and record["witnesses"]
    assert all(replay.left == 0 for replay in runner.replays.values())
