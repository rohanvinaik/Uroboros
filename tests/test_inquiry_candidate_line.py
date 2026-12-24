"""Real source conversion and line orchestration; Detective and chat are replayed.

The compiler and runtime observe the selected operations. Replayed Detective, junction and admission
outcomes test routing only and supply no capability or correctness claim.
"""

import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_loop import WRITER, Junctions, Rounds, reissued_clamp, written
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import (
    admission,
    contract,
    inquiry_schema,
    junction,
    learning,
    line,
    repair,
)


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


def experiment(body, call="clamp(0, 1, 3)", *, operation="execute"):
    frame = inquiry_schema.frame(whole_body(), "clamp")
    assert frame["status"] == "ready"
    source = frame["prefix"] + body
    fields = {"source": source} if operation == "compile" else {"definition": source, "call": call}
    return json.dumps({"answer": {"operation": operation, **fields,
                                 "claim": "Investigate this candidate on the boundary.", "revision_of": None}})


@pytest.mark.parametrize("accepted", [True, False])
@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_observed_body_skips_writer_reencoding_but_still_needs_admission(tmp_path, monkeypatch, accepted, operation):
    out = tmp_path / "run"
    admitted = checked_admission(monkeypatch)
    if not accepted:
        monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: {"outcome": "refused"})
    checks = Junctions(False)
    monkeypatch.setattr(junction, "run", checks)
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return min(max(value, low), high)", operation=operation))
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
    assert candidate["provenance"]["operation"] == operation
    assert candidate["provenance"]["observation_status"] == ("compiled" if operation == "compile" else "returned")
    if operation == "compile":
        report = json.loads((out / "inquiry_01" / "inquiry.json").read_text())
        assert report["knowledge"]["facts"][0]["observation"] == {"status": "compiled", "executed": False}
        assert any(event.get("code") == "learning:inquiry_not_target_call" for event in result["learning_events"])
    current = json.loads((out / "round_01" / "contract.json").read_text())
    assert current["body"][0]["intent_test"] == original["body"][0]["intent_test"]
    assert current["body"][0]["premises"] == original["body"][0]["premises"]
    if accepted:
        assert admitted[0][0] == out / "round_01"


@pytest.mark.parametrize("operation", ["execute", "compile"])
def test_observed_wrong_body_is_rejected_and_remembered_before_another_candidate(tmp_path, monkeypatch, operation):
    out = tmp_path / "run"
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return min(max(value, low), 10)", "clamp(2, 1, 3)", operation=operation),
                    json.dumps({"decision": "code_wrong"}),
                    experiment("return min(max(value, low), high)", operation=operation))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp_failing")),
                    replay_round(fixture("clamp")))
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=1)
    assert result["outcome"] == "done" and chat.calls == 5
    assert [row["ending"] for row in result["rounds"]] == ["audit:fix_failing_test"] * 2
    candidate = json.loads((out / "inquiry_01" / "candidate.json").read_text())
    assert candidate["learning"]["status"] == "compatible"
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    record = repair.recall(memory, memory["basis"], candidate["reply"])
    assert record is not None and record["ending"] == "audit:fix_failing_test"
    assert record["evidence_round"] == str(out / "round_01")
    assert len(repair.rejected_candidates(memory, memory["basis"])) == 2


def test_retained_constraint_rejects_compiled_body_before_detective(tmp_path, monkeypatch):
    out = tmp_path / "run"
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    unit = whole_body()
    retained = learning.retain(learning.empty(), unit, "clamp", {
        "id": "interior", "call": "clamp(2, 1, 3)", "observed": {"returns": "2"},
    })
    assert retained["status"] == "retained"
    seed = written(tmp_path, retained["memory"], "learning.json")
    good = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return high", operation="compile"), json.dumps(good))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp")))
    result = line.execute_line(written(tmp_path, unit), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=1, learning_memory_file=seed)
    assert result["outcome"] == "done" and chat.calls == 4
    candidate = json.loads((out / "inquiry_01" / "candidate.json").read_text())
    assert candidate["status"] == "unavailable"
    [rejected] = candidate["learning_rejections"]
    assert rejected["provenance"]["operation"] == "compile"
    assert candidate["disposition"] == "rejected_by_learning"
    assert rejected["result"]["status"] == "contradicts"
    assert any(row["status"] == "contradicts" for row in rejected["result"]["checks"])
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    record = repair.recall(memory, memory["basis"], rejected["reply"])
    assert record is not None and record["ending"] == "learning:contradicts" and record["witnesses"]
    assert all(replay.left == 0 for replay in runner.replays.values())


def test_resolved_inquiry_point_rejects_the_body_before_detective(tmp_path, monkeypatch):
    out = tmp_path / "run"
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    good = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment("return max(value, low)", "clamp(4, 1, 3)"), json.dumps(good))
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
