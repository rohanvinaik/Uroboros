"""Persistent repair evidence through the production line and outgoing writer requests.

The model wire is scripted and Detective's CLI replies are recorded fixtures. The
line, play, fill, daemon, receiver, request builder, and prompt renderer are real.
The junction and final admission are bounded stand-ins where named below; these
tests establish orchestration and evidence transport, not model capability.
"""

from __future__ import annotations

import json

import pytest

from tests.detective_replay import FakeChat, Replay, fixture
from tests.test_loop import (
    DERIVED,
    WRITER,
    WRONG_CLAMP,
    Junctions,
    Rounds,
    clamp_reply,
    jsonl,
    reissued_clamp,
    written,
)
from uroboros.harness import admission, contract, decisions, junction, line, repair


def writer_request(out, round_index):
    """Read the exact saved wire payload, separating its JSON context and optional prompt."""
    [call] = jsonl(out / f"round_{round_index:02d}" / "calls.jsonl")
    text = call["request"]["messages"][0]["content"]
    context, end = json.JSONDecoder().raw_decode(text)
    return context, text[end:].strip()


def replay_round(case):
    return lambda root: Replay.of(case, root)


def no_detective(root):
    """An identical rejected reply must stop before any Detective command."""
    return Replay([])


def checked_admission(monkeypatch):
    admitted = []

    def admit(*args, **kwargs):
        admitted.append(args)
        return {"outcome": "checked"}

    monkeypatch.setattr(admission, "admit", admit)
    return admitted


@pytest.mark.parametrize("render", ["record", "plain"])
def test_audit_failure_survives_a_repeat_in_the_next_actual_writer_request(tmp_path, monkeypatch, render):
    """A fails its audit, repeats before Detective, then B completes the scripted run."""
    out = tmp_path / "run"
    failed, clean = fixture("clamp_failing"), fixture("clamp")
    runner = Rounds(out, replay_round(failed), no_detective, replay_round(clean))
    chat = FakeChat(WRONG_CLAMP, json.dumps({"decision": "code_wrong"}), WRONG_CLAMP, clamp_reply())
    monkeypatch.setattr(junction, "run", Junctions(False))
    admitted = checked_admission(monkeypatch)

    result = line.execute_line(
        written(tmp_path, reissued_clamp()), out, WRITER, "local", 2,
        chat=chat, runner=runner, repair_render=render,
    )

    assert result["outcome"] == "done"
    assert [r["ending"] for r in result["rounds"]] == ["audit:fix_failing_test", decisions.REPEATED]
    assert len(admitted) == 1 and admitted[0][0] == out / "round_02"
    assert all(replay.left == 0 for replay in runner.replays.values())
    [repeated] = jsonl(out / "round_01" / "handbacks.jsonl")
    assert repeated["ending"] == decisions.REPEATED
    assert "detective" not in json.loads((out / "round_01" / "play.json").read_text())

    memories = json.loads((out / "repair-memory.json").read_text())
    memory = memories["clamp"]
    original = repair.recall(memory, memory["basis"], json.loads(WRONG_CLAMP))
    assert original is not None
    assert original["ending"] == "audit:fix_failing_test"
    observations = original["observations"]
    assert isinstance(observations, dict)
    failing = observations["failing_tests"]
    assert isinstance(failing, list)
    assert failing
    assert original["evidence_round"] == str(out / "round_00")
    assert repair.recall(memory, memory["basis"], json.loads(clamp_reply())) is None

    context, prompt = writer_request(out, 2)
    if render == "record":
        initial_retry, _ = writer_request(out, 1)
        assert initial_retry["repair"]["test_rerun"] == original["test_rerun"]
        assert initial_retry["repair"]["test_rerun"]["status"] == "ran"
        current = context["repair"]
        assert current["ending"] == decisions.REPEATED
        assert current["observations"] == {}
        assert current["diagnosis"] == original
        assert current["diagnosis"]["decision"]["code"] == "fix_failing_test"
        assert not prompt
    else:
        assert "repair" not in context
        assert "The last reply was rejected code again, unchanged." in prompt
        assert "These intent tests failed:" in prompt
        assert all(isinstance(test, str) and test.rpartition("::")[2] in prompt for test in failing)
        assert "Do not write this again:" in prompt


@pytest.mark.parametrize("render", ["record", "plain", "prompt"])
def test_a_premise_witness_survives_a_repeat_without_changing_the_latest_event(tmp_path, monkeypatch, render):
    out = tmp_path / "run"
    clean = fixture("clamp")
    runner = Rounds(out, replay_round(clean), no_detective, replay_round(clean))
    chat = FakeChat(WRONG_CLAMP, WRONG_CLAMP, clamp_reply())
    monkeypatch.setattr(junction, "run", Junctions(True, False))
    checked_admission(monkeypatch)

    result = line.execute_line(
        written(tmp_path, reissued_clamp()), out, WRITER, "local", 2,
        chat=chat, runner=runner, repair_render=render,
    )

    assert result["outcome"] == "done"
    assert [r["ending"] for r in result["rounds"]] == [decisions.INTENT_CONTRADICTS, decisions.REPEATED]
    assert chat.calls == 3
    context, prompt = writer_request(out, 2)
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    original = repair.recall(memory, memory["basis"], json.loads(WRONG_CLAMP))
    assert original is not None
    assert original["ending"] == decisions.INTENT_CONTRADICTS
    assert original["witnesses"] == [{
        "call": "clamp(value=0, low=1, high=3)", "observed": {"returns": "0"},
        "expected": "!=0", "clause": "the value held within its bounds", "by": ["clamped"],
    }]
    if render == "record":
        assert context["repair"]["ending"] == decisions.REPEATED
        assert context["repair"]["diagnosis"] == original
        assert "witnesses" not in context["repair"]
    else:
        assert "The last reply was rejected code again, unchanged." in prompt
        assert "clamp(value=0, low=1, high=3) returned 0" in prompt
        assert "should not return 0" in prompt
        assert "the value held within its bounds" in prompt
        assert "(clamped)" in prompt
    final = json.loads((out / "round_02" / "contract.json").read_text())
    assert contract._find(final, "clamp")[0]["intent_test"]["derived"] == [DERIVED]


def test_a_changed_contract_basis_does_not_attach_the_old_witness_to_a_repeat(tmp_path, monkeypatch):
    """A changed module binding invalidates the old diagnosis before the next repair is rendered."""
    out = tmp_path / "run"
    clean = fixture("clamp")
    runner = Rounds(out, replay_round(clean), no_detective, replay_round(clean))
    monkeypatch.setattr(junction, "run", Junctions(True, False))
    checked_admission(monkeypatch)
    previous_bases = []

    class ChangedBindings(FakeChat):
        def __call__(self, endpoint, payload, timeout_s, api="openai"):
            if self.calls == 1:
                memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
                previous_bases.append(memory["basis"])
                snapshot = out / "round_01" / "contract.json"
                changed = json.loads(snapshot.read_text())
                changed["imports"].append("import math")
                snapshot.write_text(json.dumps(changed))
            return super().__call__(endpoint, payload, timeout_s, api)

    chat = ChangedBindings(WRONG_CLAMP, WRONG_CLAMP, clamp_reply())
    result = line.execute_line(
        written(tmp_path, reissued_clamp()), out, WRITER, "local", 2,
        chat=chat, runner=runner, repair_render="record",
    )

    assert result["outcome"] == "done"
    context, _prompt = writer_request(out, 2)
    assert context["repair"]["ending"] == decisions.REPEATED
    assert "diagnosis" not in context["repair"]
    assert "witnesses" not in context["repair"]
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    assert memory["basis"] != previous_bases[0]
    assert repair.recall(memory, memory["basis"], json.loads(WRONG_CLAMP)) is None


@pytest.mark.parametrize("previous, current", [(True, 1), (True, 1.0), (1, 1.0)])
def test_numeric_ast_types_are_different_replies_at_the_repeat_guard(tmp_path, previous, current):
    """Python container equality must not erase a type-changing candidate before it is measured."""
    def returning(value):
        return clamp_reply([{"_type": "Return", "value": {"_type": "Constant", "value": value}}])

    out = tmp_path / "play"
    runner = Replay.of(fixture("clamp_failing"), str(out.resolve()))
    chat = FakeChat(returning(current))
    result = contract.play(
        written(tmp_path, reissued_clamp()), out, WRITER, chat=chat, runner=runner,
        repairs={"clamp": {"rejected": [json.loads(returning(previous))]}},
    )

    [call] = jsonl(out / "calls.jsonl")
    assert call["fill"] == "filled"
    assert result["skipped"] == []
    assert result["detective"]["functions"]["clamp"]["ending"] == "audit:fix_failing_test"
    assert runner.left == 0


def test_the_line_retains_both_type_distinct_rejected_whole_replies(tmp_path, monkeypatch):
    """The repeat guard and the line's rejection accumulator use the same reply identity."""
    first = clamp_reply([{"_type": "Return", "value": {"_type": "Constant", "value": True}}])
    second = clamp_reply([{"_type": "Return", "value": {"_type": "Constant", "value": 1}}])
    out = tmp_path / "run"
    failed, clean = fixture("clamp_failing"), fixture("clamp")
    runner = Rounds(out, replay_round(failed), no_detective, replay_round(clean))
    code_wrong = json.dumps({"decision": "code_wrong"})
    chat = FakeChat(first, code_wrong, second, clamp_reply())
    monkeypatch.setattr(junction, "run", Junctions(False))
    checked_admission(monkeypatch)

    result = line.execute_line(
        written(tmp_path, reissued_clamp()), out, WRITER, "local", 2,
        chat=chat, runner=runner, repair_render="record",
    )

    assert result["outcome"] == "done"
    context, _prompt = writer_request(out, 2)
    rejected = context["repair"]["rejected"]
    assert len(rejected) == 2
    assert type(rejected[0]["code"][0]["value"]["value"]) is bool
    assert type(rejected[1]["code"][0]["value"]["value"]) is int
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    first_record = repair.recall(memory, memory["basis"], json.loads(first))
    second_record = repair.recall(memory, memory["basis"], json.loads(second))
    assert first_record is not None and second_record is not None
    assert first_record["evidence_round"] == str(out / "round_00")
    assert second_record["evidence_round"] == str(out / "round_01")
    assert first_record["ending"] == "audit:fix_failing_test"
    assert second_record["ending"] == "learning:contradicts"
    assert all(replay.left == 0 for replay in runner.replays.values())


def test_a_new_run_restores_matching_exclusions_and_the_original_diagnosis(tmp_path, monkeypatch):
    failed, clean = fixture("clamp_failing"), fixture("clamp")
    monkeypatch.setattr(junction, "run", Junctions(False, False))
    checked_admission(monkeypatch)
    source = written(tmp_path, reissued_clamp())
    first = tmp_path / "first"
    result = line.execute_line(source, first, WRITER, "local", 2,
                               chat=FakeChat(WRONG_CLAMP, json.dumps({"decision": "code_wrong"}), clamp_reply()),
                               runner=Rounds(first, replay_round(failed), replay_round(clean)))
    assert result["outcome"] == "done"
    second = tmp_path / "second"
    result = line.execute_line(source, second, WRITER, "local", 2,
                               chat=FakeChat(WRONG_CLAMP, clamp_reply()),
                               runner=Rounds(second, no_detective, replay_round(clean)),
                               repair_memory_file=first / "repair-memory.json")
    assert result["outcome"] == "done"
    assert result["rounds"][0]["ending"] == decisions.REPEATED
    context, _ = writer_request(second, 0)
    assert context["repair"]["restored"] is True
    assert context["repair"]["evidence_round"] == str(first / "round_00")


@pytest.mark.parametrize("contents", ["null", "[]", '{"clamp": null}', '{"clamp": {"basis": "x"}}'])
def test_invalid_memory_stops_before_any_call_or_output(tmp_path, contents):
    memory = tmp_path / "memory.json"
    memory.write_text(contents)
    out = tmp_path / "run"
    result = line.execute_line(tmp_path / "missing.json", out, WRITER, "local", 2, repair_memory_file=memory)
    assert result == {"outcome": "repair_memory_invalid"}
    assert not out.exists()


def test_an_uncertain_terminal_diagnosis_is_retained_without_excluding_the_candidate(tmp_path, monkeypatch):
    out = tmp_path / "run"
    monkeypatch.setattr(junction, "run", Junctions(False))
    result = line.execute_line(written(tmp_path, reissued_clamp()), out, WRITER, "escalate", 2,
                               chat=FakeChat(WRONG_CLAMP), runner=Rounds(out, replay_round(fixture("clamp_failing"))))
    assert result["outcome"] != "done"
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    assert repair.recall(memory, memory["basis"], json.loads(WRONG_CLAMP))["ending"] == "audit:fix_failing_test"
    assert repair.rejected_candidates(memory, memory["basis"]) == []
