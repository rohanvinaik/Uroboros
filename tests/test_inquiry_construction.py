"""Fresh construction guidance between real compiler observations; no live model.

Line tests replay Detective and admission solely to witness routing. They make no
engine capability claim. Compiler facts never become behavioral evidence here.
"""

import copy
import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_inquiry_candidate_line import experiment, returning, whole_body
from tests.test_loop import WRITER, Junctions, Rounds, written
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import inquiry, inquiry_candidate, junction, line

GOOD = "return min(max(value, low), high)"
BAD_RAISE = "if value < low:\n        raise TypeError('lower')\n    return value"
BAD_NESTED = "def helper():\n        return value\n    return helper()"


def _prompt(chat, index):
    return json.JSONDecoder().raw_decode(chat.payloads[index]["messages"][0]["content"])[0]


def _codes(feedback):
    return [row["code"] for row in feedback["residuals"]]


@pytest.mark.parametrize("body,code,remedy", [
    (BAD_RAISE, "inquiry_candidate:execution_policy:inquiry:raise_shape", "Only direct raise ValueError"),
    (BAD_NESTED, "inquiry_candidate:binding_scope", "without nested functions"),
])
def test_next_actual_request_has_fresh_construction_remedy_without_changing_facts(tmp_path, monkeypatch, body, code, remedy):
    unit = whole_body()
    chat = FakeChat(experiment(body, operation="compile"), experiment(GOOD, operation="compile"))
    monkeypatch.setattr(inquiry, "_execute", lambda *args: pytest.fail("compiler feedback must not execute a proposal"))
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "inquiry", WRITER, chat=chat, budget=2)
    assert report["status"] == "budget_exhausted" and chat.calls == 2
    assert _prompt(chat, 0)["construction_feedback"] is None
    current = _prompt(chat, 1)["construction_feedback"]
    assert current["standing"] == "construction_only" and code in _codes(current)
    assert any(remedy in row["reason"] for row in current["residuals"])
    if body == BAD_RAISE:
        reason = current["residuals"][0]["reason"]
        assert "first policy refusal, not an exhaustive check" in reason
        assert "f-strings, comprehensions" in reason and "direct list.append(value)" in reason
    assert current == report["episodes"][0]["construction_feedback"]
    assert current["residuals"][0]["experiment"] == report["episodes"][0]["experiment"]
    assert len(report["knowledge"]["facts"]) == 2
    assert all(fact["observation"] == {"status": "compiled", "executed": False}
               for fact in report["knowledge"]["facts"])
    assert report["knowledge"]["constraints"] == report["request_constraints"] == []
    assert report["episodes"][1]["request_representation"]["exclusions"] == []
    assert report["construction_feedback"]["status"] == "proposed"
    assert inquiry_candidate.select(unit, "clamp", report)["status"] == "proposed"


@pytest.mark.parametrize("changed_basis", [False, True])
def test_stored_feedback_is_ignored_and_recomputed_against_current_basis(tmp_path, changed_basis):
    unit = whole_body()
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "before", WRITER,
                                 chat=FakeChat(experiment(BAD_RAISE, operation="compile")), budget=1)
    before_facts = copy.deepcopy(report["knowledge"]["facts"])
    report["construction_feedback"] = {"status": "proposed", "guidance": "STALE_UNSUPPORTED_PERMISSION"}
    if changed_basis:
        unit["doc"] += " Another construction basis."
    chat = FakeChat(experiment(GOOD, operation="compile"))
    restored = inquiry.investigate(unit, "clamp", {}, tmp_path / "after", WRITER,
                                   chat=chat, budget=1, memory=report)
    prompt = _prompt(chat, 0)
    assert "STALE_UNSUPPORTED_PERMISSION" not in json.dumps(prompt)
    expected = "inquiry_candidate:fact_basis_changed" if changed_basis else "inquiry_candidate:execution_policy:inquiry:raise_shape"
    assert expected in _codes(prompt["construction_feedback"])
    assert restored["knowledge"]["facts"][:1] == before_facts
    assert restored["knowledge"]["constraints"] == []


def test_feedback_rechecks_current_exact_rejections_without_inventing_constraints(tmp_path):
    unit = whole_body()
    report = inquiry.investigate(unit, "clamp", {}, tmp_path / "before", WRITER,
                                 chat=FakeChat(experiment(GOOD, operation="compile")), budget=1)
    candidate = inquiry_candidate.select(unit, "clamp", report)
    assert candidate["status"] == "proposed"
    chat = FakeChat(experiment(GOOD, operation="compile"))
    restored = inquiry.investigate(unit, "clamp", {"rejected": [candidate["reply"]]}, tmp_path / "after", WRITER,
                                   chat=chat, budget=1, memory=report)
    assert "inquiry_candidate:rejected" in _codes(_prompt(chat, 0)["construction_feedback"])
    assert restored["construction_feedback"]["status"] == "unavailable"
    assert restored["episodes"][0]["status"] == "reused"
    assert restored["knowledge"]["facts"] == report["knowledge"]["facts"]
    assert restored["knowledge"]["constraints"] == []
    assert restored["episodes"][0]["request_representation"]["exclusions"] == []


def test_source_revised_within_two_selections_reaches_ordinary_line(tmp_path, monkeypatch):
    out = tmp_path / "run"
    admitted = checked_admission(monkeypatch)
    checks = Junctions(False)
    monkeypatch.setattr(junction, "run", checks)
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment(BAD_RAISE, operation="compile"), experiment(GOOD, operation="compile"))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp")))
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=2)
    assert result["outcome"] == "done" and chat.calls == 4
    assert "inquiry_candidate:execution_policy:inquiry:raise_shape" in _codes(_prompt(chat, 3)["construction_feedback"])
    assert all(replay.left == 0 for replay in runner.replays.values())
    assert len(checks.calls) == 1 and admitted[0][0] == out / "round_01"
    assert not (out / "round_01" / "calls.jsonl").exists()
    candidate = json.loads((out / "inquiry_01" / "candidate.json").read_text())
    assert candidate["status"] == "proposed" and candidate["provenance"]["standing"] == "proposed"


@pytest.mark.parametrize("render", ["record", "plain", "prompt", "prohibition"])
def test_final_bridge_diagnostic_reaches_next_writer_in_every_repair_render(tmp_path, monkeypatch, render):
    out = tmp_path / "run"
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    good = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    chat = FakeChat(returning("value"), json.dumps({"decision": "code_wrong"}),
                    experiment(BAD_RAISE, operation="compile"), json.dumps(good))
    runner = Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp")))
    # The prompt repair's optional external failing-test remeasurement is not part
    # of this wire-projection obligation; preserve its named unavailable state.
    monkeypatch.setattr(line, "rerun_failures", lambda *args: ("unavailable", {}))
    result = line.execute_line(written(tmp_path, whole_body()), out, WRITER, "local", 2,
                               chat=chat, runner=runner, inquiry_budget=1, repair_render=render)
    assert result["outcome"] == "done" and chat.calls == 4
    request = _prompt(chat, 3)
    held = request["repair"]["inquiry"] if render == "record" else request["inquiry"]
    current = held["construction_feedback"]
    assert current["standing"] == "construction_only"
    assert "inquiry_candidate:execution_policy:inquiry:raise_shape" in _codes(current)
    assert any("Only direct raise ValueError" in row["reason"] for row in current["residuals"])


@pytest.mark.parametrize("value", [None, [], {}, {"status": "proposed", "residuals": None},
                                  {"status": "proposed", "residuals": [{"code": 1}]}])
def test_malformed_feedback_is_named_and_has_no_authority(value):
    result = inquiry_candidate.feedback(value)
    assert result["standing"] == "construction_only" and result["status"] == "unavailable"
    assert _codes(result) == ["inquiry_candidate:feedback_invalid"]
