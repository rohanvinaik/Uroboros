"""Fresh retained checks guide the next real wire without altering compiler facts.

The compiler, bounded observer, destination premise decider, line and project are
real. Scripted transport/Detective/admission test integration, not model quality
or mutation adequacy. No acceptance answer is supplied to inquiry.
"""

import copy
import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_budget_inquiry import TruncatedWire, initial_is_unmeasured
from tests.test_inquiry_candidate_line import experiment, whole_body
from tests.test_loop import WRITER, Junctions, Rounds, written
from tests.test_premises import confirmed
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import (
    inquiry,
    inquiry_candidate,
    junction,
    learning,
    line,
    project,
    repair,
)


def ledger(unit):
    retained = learning.retain(learning.empty(), unit, "clamp", {
        "id": "interior", "call": "clamp(2, 1, 3)", "observed": {"returns": "2"},
    })
    assert retained["status"] == "retained"
    return retained["memory"]


def prompt(payload):
    return json.loads(payload["messages"][0]["content"])


class RevisionWire(TruncatedWire):
    """Choose the actual prior hypothesis id from the second inquiry request."""

    def __call__(self, endpoint, payload, timeout_s, api="openai"):
        if self.calls == 3:
            context = prompt(payload)
            value = json.loads(self.replies[0])
            value["answer"]["revision_of"] = context["knowledge"]["hypotheses"][0]["id"]
            self.replies[0] = json.dumps(value)
        return super().__call__(endpoint, payload, timeout_s, api)


@pytest.mark.parametrize("entry", ["line", "project"])
@pytest.mark.parametrize("operation", ["compile", "execute"])
def test_next_selection_repairs_rejected_source_before_ordinary_line(tmp_path, monkeypatch, entry, operation):
    unit = whole_body()
    seed = written(tmp_path, ledger(unit), "learning.json")
    source = written(tmp_path, unit)
    out = tmp_path / "run"
    attempt = out if entry == "line" else out / "attempt_00"
    admitted = checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    wire = RevisionWire(experiment("return high", operation=operation),
                        experiment("return min(max(value, low), high)", operation=operation))
    runner = Rounds(attempt, initial_is_unmeasured, replay_round(fixture("clamp")))
    options = {"chat": wire, "runner": runner, "inquiry_budget": 2, "learning_budget": 0,
               "learning_memory_file": seed}
    if entry == "line":
        result = line.execute_line(source, out, WRITER, "local", 2, **options)
    else:
        result = project.run(source, out, WRITER, ceiling=2, design_budget=2, **options)
    assert result["outcome"] == "done", result
    assert wire.calls == 4 and len(admitted) == 1
    assert not (attempt / "round_01/calls.jsonl").exists()
    context = prompt(wire.payloads[3])
    feedback = context["learning_feedback"]
    [counterexample] = feedback["counterexamples"]
    [point] = counterexample["points"]
    assert point["input"] == "clamp(value=2, low=1, high=3)"
    assert point["observed"] == {"returns": "3"} and point["expected"] == "!=3"
    assert point["deciding_premise"]["verdict"].startswith("contradicts:")
    assert "return high" in counterexample["source"]
    assert "learning_feedback" not in context["episodes"][0]
    assert "reply" not in counterexample and "candidate_key" not in counterexample
    report = json.loads((attempt / "inquiry_01/inquiry.json").read_text())
    assert report["knowledge"]["hypotheses"][1]["revision_of"] == report["knowledge"]["hypotheses"][0]["id"]
    assert all(h["standing"] == "proposed" for h in report["knowledge"]["hypotheses"])
    if operation == "compile":
        assert all(f["observation"] == {"status": "compiled", "executed": False} for f in report["knowledge"]["facts"])
    assert report["knowledge"]["constraints"] == []
    assert [row["result"]["status"] for row in report["learning"]["checks"]] == ["contradicts", "compatible"]
    candidate = json.loads((attempt / "inquiry_01/candidate.json").read_text())
    assert candidate["disposition"] == "proposed_for_play" and candidate["learning"]["status"] == "compatible"
    [rejected] = candidate["learning_rejections"]
    assert candidate["reply"] != rejected["reply"]
    memory = json.loads((attempt / "repair-memory.json").read_text())["clamp"]
    diagnosis = repair.recall(memory, memory["basis"], rejected["reply"])
    assert diagnosis["ending"] == "learning:contradicts" and diagnosis["witnesses"]
    assert repair.recall(memory, memory["basis"], candidate["reply"]) is None
    assert all(replay.left == 0 for replay in runner.replays.values())


def test_repeated_bad_source_is_not_reobserved_or_selected(tmp_path, monkeypatch):
    unit = whole_body()
    calls = []
    original = learning.observe

    def observe(*args):
        calls.append(args[-1])
        return original(*args)

    monkeypatch.setattr(learning, "observe", observe)
    chat = FakeChat(experiment("return high", operation="compile"), experiment("return high", operation="compile"))
    result = inquiry.investigate(unit, "clamp", {}, tmp_path / "inquiry", WRITER, chat=chat,
                                 learning_memory=ledger(unit), budget=2)
    assert len(calls) == 1 and chat.calls == 2
    assert [e["status"] for e in result["episodes"]] == ["observed", "selection_failed"]
    assert result["episodes"][1]["selection"]["outcome"] == "schema_violation"
    assert len(result["learning"]["rejected"]) == 1
    assert any(r["code"] == "inquiry:learning_candidates_rejected" for r in result["residuals"])
    rejected = [row["reply"] for row in result["learning"]["rejected"]]
    assert inquiry_candidate.select(unit, "clamp", result, rejected=rejected)["status"] == "unavailable"


def test_exhausted_inquiry_carries_rejection_into_writer(tmp_path, monkeypatch):
    unit = whole_body()
    out = tmp_path / "run"
    replacement = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    wire = TruncatedWire(experiment("return high", operation="compile"), experiment("return high", operation="compile"),
                         json.dumps(replacement))
    admitted = checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    runner = Rounds(out, initial_is_unmeasured, replay_round(fixture("clamp")))
    result = line.execute_line(written(tmp_path, unit), out, WRITER, "local", 2, chat=wire,
                               runner=runner, inquiry_budget=2,
                               learning_memory_file=written(tmp_path, ledger(unit), "learning.json"))
    assert result["outcome"] == "done" and len(result["rounds"]) == 1
    assert len(admitted) == 1 and wire.calls == 5 and (out / "round_01").exists()
    candidate = json.loads((out / "inquiry_01/candidate.json").read_text())
    assert candidate["status"] == "unavailable" and candidate["reply"] is None
    assert candidate["continuation"] == "writer:learning:contradicts"
    [rejected] = candidate["learning_rejections"]
    memory = json.loads((out / "repair-memory.json").read_text())["clamp"]
    witnesses = repair.recall(memory, memory["basis"], rejected["reply"])["witnesses"]
    guidance = prompt(wire.payloads[4])["repair"]
    assert witnesses and guidance["witnesses"] == witnesses
    assert guidance["rejected"] == [rejected["reply"]]
    assert guidance["ending"] == "learning:contradicts"
    assert guidance["origin"]["ending"] == "reply_budget"
    report = json.loads((out / "inquiry_01/inquiry.json").read_text())
    assert [row["status"] for row in report["episodes"]] == ["observed", "selection_failed"]
    assert all(replay.left == 0 for replay in runner.replays.values())


@pytest.mark.parametrize("observation", [
    {"status": "unresolved", "code": "inquiry:runtime_unavailable"},
    {"status": "unresolved", "code": "inquiry:runtime_limit:steps"},
    {"status": "unresolved", "code": "inquiry:worker_fault"},
])
def test_unavailable_observation_excludes_nothing(tmp_path, monkeypatch, observation):
    unit = whole_body()
    monkeypatch.setattr(learning, "observe", lambda *args: copy.deepcopy(observation))
    result = inquiry.investigate(unit, "clamp", {}, tmp_path / "inquiry", WRITER,
                                 chat=FakeChat(experiment("return high", operation="compile")),
                                 learning_memory=ledger(unit), budget=1)
    assert result["learning"]["checks"][0]["result"]["status"] == "unresolved"
    assert result["learning"]["rejected"] == [] and result["learning_feedback"]["counterexamples"] == []
    assert inquiry_candidate.select(unit, "clamp", result)["status"] == "proposed"


@pytest.mark.parametrize("memory", [{}, [], {"format": "uroboros.learning/1", "rules": [None]}])
def test_malformed_ledger_refuses_before_model(tmp_path, memory):
    chat = FakeChat()
    result = inquiry.investigate(whole_body(), "clamp", {}, tmp_path / "inquiry", WRITER,
                                 chat=chat, learning_memory=memory)
    assert result["status"] == "refused" and chat.calls == 0
    assert result["residuals"] == [{"code": "inquiry:learning_memory_invalid"}]


def test_restored_learning_records_have_no_authority(tmp_path):
    unit = whole_body()
    first = inquiry.investigate(unit, "clamp", {}, tmp_path / "first", WRITER,
                                chat=FakeChat(experiment("return high", operation="compile")),
                                learning_memory=ledger(unit), budget=1)
    assert first["learning"]["rejected"]
    before = copy.deepcopy(first)
    first["learning"] = {"rejected": "forged", "checks": [{"result": {"status": "compatible"}}]}
    first["learning_feedback"] = {"counterexamples": "forged"}
    restored = inquiry.investigate(unit, "clamp", {}, tmp_path / "restored", WRITER,
                                   memory=first, learning_memory=learning.empty(), budget=0)
    assert restored["learning"]["rejected"] == []
    assert restored["learning"]["checks"][0]["result"]["status"] == "no_constraints"
    checked_again = inquiry.investigate(unit, "clamp", {}, tmp_path / "again", WRITER,
                                        memory=first, learning_memory=ledger(unit), budget=0)
    assert checked_again["learning"]["rejected"][0]["result"]["status"] == "contradicts"
    assert checked_again["knowledge"] == before["knowledge"]


def test_changed_destination_domain_never_reuses_old_rejection(tmp_path):
    unit = whole_body()
    seed = ledger(unit)
    first = inquiry.investigate(unit, "clamp", {}, tmp_path / "first", WRITER,
                                chat=FakeChat(experiment("return high", operation="compile")),
                                learning_memory=seed, budget=1)
    changed = copy.deepcopy(unit)
    changed["body"][0]["domain"] = "value > 10 and low <= high"
    result = inquiry.investigate(changed, "clamp", {}, tmp_path / "changed", WRITER,
                                 memory=first, learning_memory=seed, budget=1,
                                 chat=FakeChat(experiment("return high\n    # Recheck this construction.", operation="compile")))
    assert result["basis"] != first["basis"]
    assert result["learning"]["rejected"] == []
    assert result["learning"]["checks"][0]["result"]["status"] == "unresolved"
    assert result["knowledge"]["historical_hypotheses"]


def test_changed_confirmed_premises_use_current_destination_judgment(tmp_path):
    unit = whole_body()
    seed = ledger(unit)
    first = inquiry.investigate(unit, "clamp", {}, tmp_path / "first", WRITER,
                                chat=FakeChat(experiment("return high", operation="compile")),
                                learning_memory=seed, budget=1)
    changed = copy.deepcopy(unit)
    changed["body"][0]["premises"]["relations"] = [
        {"id": "top", "when": [], "holds": "result == high", "clause": "This test destination returns the upper bound."},
    ]
    changed = confirmed(changed)
    result = inquiry.investigate(changed, "clamp", {}, tmp_path / "changed", WRITER,
                                 memory=first, learning_memory=seed, budget=1,
                                 chat=FakeChat(experiment("return high\n    # New destination premise.", operation="compile")))
    assert result["learning"]["rejected"] == []
    [fresh] = result["learning"]["checks"]
    assert fresh["result"]["status"] == "compatible"
    assert fresh["result"]["checks"][0]["judgment"]["by"] == ["top"]


def test_reselected_execution_freshly_checks_changed_confirmed_premises(tmp_path):
    unit = whole_body()
    seed = ledger(unit)
    answer = experiment("return high", operation="execute")
    original = inquiry.investigate(unit, "clamp", {}, tmp_path / "original", WRITER,
                                   chat=FakeChat(answer), learning_memory=seed, budget=1)
    old, = original["knowledge"]["facts"]
    assert original["learning"]["checks"][0]["result"]["status"] == "contradicts"

    changed = copy.deepcopy(unit)
    changed["body"][0]["premises"]["relations"] = [
        {"id": "top", "when": [], "holds": "result == high", "clause": "This contract returns the upper bound."},
    ]
    changed = confirmed(changed)
    fresh = inquiry.investigate(changed, "clamp", {}, tmp_path / "changed", WRITER,
                                chat=FakeChat(answer), memory=original, learning_memory=seed, budget=1)
    assert fresh["episodes"][0]["status"] == "observed"
    kept, measured = fresh["knowledge"]["facts"]
    assert kept == old and old["experiment"] == measured["experiment"]
    assert old["basis"] != measured["basis"] == fresh["basis"]
    assert fresh["knowledge"]["historical_hypotheses"] == original["knowledge"]["hypotheses"]
    checked, = fresh["learning"]["checks"]
    assert checked["result"]["status"] == "compatible"
    assert checked["result"]["checks"][0]["judgment"]["by"] == ["top"]
    assert inquiry_candidate.select(changed, "clamp", fresh)["status"] == "proposed"

    again = inquiry.investigate(changed, "clamp", {}, tmp_path / "again", WRITER,
                                chat=FakeChat(answer), memory=fresh, learning_memory=seed, budget=1)
    assert again["episodes"][0]["status"] == "reused"
    assert again["episodes"][0]["origin"] == measured["provenance"]
    assert again["knowledge"]["facts"] == [kept, measured]


def test_rejected_inquiry_proposal_carries_compatible_and_contradictory_points(tmp_path):
    unit = whole_body()
    retained = learning.retain(ledger(unit), unit, "clamp", {
        "id": "below", "call": "clamp(0, 1, 3)", "observed": {"returns": "1"},
    })
    assert retained["status"] == "retained"
    chat = FakeChat(experiment("return low", operation="execute"),
                    experiment("return min(max(value, low), high)", operation="execute"))
    result = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER, chat=chat,
                                 learning_memory=retained["memory"], budget=2)
    rejected, = result["learning"]["rejected"]
    feedback, = prompt(chat.payloads[1])["learning_feedback"]["counterexamples"]
    evidence = feedback["proposal_points"]
    assert evidence["standing"] == "rejected_proposal"
    assert evidence["candidate_sha256"] == feedback["candidate_sha256"]
    assert evidence["target"] == "clamp"
    assert [(point["call"], point["standing"], point["observed"]) for point in evidence["points"]] == [
        ("clamp(value=0, low=1, high=3)", "compatible", {"returns": "1"}),
        ("clamp(value=2, low=1, high=3)", "contradicts", {"returns": "1"}),
    ]
    assert inquiry_candidate.select(unit, "clamp", result, rejected=[rejected["reply"]])["status"] == "proposed"
