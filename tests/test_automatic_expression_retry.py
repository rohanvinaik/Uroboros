"""A witnessed native repeat can spend one later ordinary seat on a Python expression."""

import json

import pytest

from tests.detective_replay import FakeChat
from tests.test_loop import WRITER, Rounds, jsonl, written
from tests.test_reissue_learning import POSTCARD, no_junction_rules, postcard_replay
from tests.test_repair_line import checked_admission, no_detective, writer_request
from tests.test_revision_evidence import CORRECT, GUARDED, INITIAL, WRONG
from uroboros.harness import contract, decisions, junction, learning, line
from uroboros.harness.model import TransportError

EXPRESSION = json.dumps({"expression": "(postcards + 16) // 17"})


def test_native_repeat_uses_only_the_next_reserved_seat_for_an_expression(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    failed, clean = postcard_replay("clamp_failing"), postcard_replay("clamp")
    wire = FakeChat(INITIAL, WRONG, GUARDED, WRONG, INITIAL, EXPRESSION)
    runner = Rounds(out, failed, failed, no_detective, clean)

    result = line.execute_line(written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", 3,
                               chat=wire, runner=runner)

    assert result["outcome"] == "done", result
    assert wire.calls == 6 and all(replay.left == 0 for replay in runner.replays.values())
    assert [row["ending"] for row in result["rounds"]] == ["audit:fix_failing_test"] * 2 + [decisions.REPEATED]
    assert all(wire.payloads[index]["format"]["required"] == ["holes"] for index in (0, 2, 4))
    [refusal] = jsonl(out / "round_02/calls.jsonl")
    assert refusal["fill"] == decisions.REPEATED
    assert "learning" not in refusal and not (out / "round_02/press.py").exists()
    [retry] = jsonl(out / "round_03/calls.jsonl")
    assert retry["request"]["format"]["required"] == ["expression"]
    assert retry["automatic_expression_retry"] == refusal["native_repeat"]
    [construction] = result["construction_decisions"]
    assert construction["round"] == str(out / "round_02")
    assert construction["decision"]["standing"] == "construction_only"
    assert construction["decision"]["action"] == "construct"
    assert construction["decision"]["repeat"] == refusal["native_repeat"]
    assert all(row["decision"].get("standing") != "construction_only" for row in result.get("semantic_decisions", ()))
    request, _ = writer_request(out, 3)
    repair = request["repair"]
    assert repair["repeated_assignment"] == {"round": str(out / "round_02"), "standing": "refused_before_execution"}
    assert repair["previous_revision"]["current_round"] == str(out / "round_01")
    assert repair["previous_revision"]["changes"][0]["current"]["observed"] == {"returns": "0"}
    assert repair["previous_revision"]["remaining"][0]["call"] == "sheets(1)"
    first, second = result["learning_events"]
    assert [(row["call"], row["evidence"]) for row in repair["witnesses"]] == [
        ("sheets(0)", {"round": str(out / "round_00"), "rule": first["rule"]}),
        ("sheets(1)", {"round": str(out / "round_01"), "rule": second["rule"]}),
    ]
    assert retry["source_expression"]["standing"] == "witnesses_checked"
    assert [(row["call"], row["verdict"]) for row in retry["source_expression"]["witnesses"]] == [
        ("sheets(0)", "entailed"), ("sheets(1)", "entailed"),
    ]
    assert [(row["call"], row["status"]) for row in retry["learning"]["checks"]] == [
        ("sheets(postcards=0)", "compatible"), ("sheets(postcards=1)", "compatible"),
    ]


@pytest.mark.parametrize("missing", ["witness", "native_receipt", "same_basis", "ceiling"])
def test_repeat_without_an_authorized_seat_stays_on_the_ordinary_route(tmp_path, monkeypatch, missing):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    if missing == "witness":
        monkeypatch.setattr(learning, "observe", lambda *_: {"status": "unresolved", "code": "inquiry:runtime_unavailable"})
    elif missing in {"native_receipt", "same_basis"}:
        play = contract.play

        def reported_repeat(*args, **kwargs):
            result = play(*args, **kwargs)
            repeats = result.get("native_repeats", {})
            if missing == "native_receipt":
                result.pop("native_repeats", None)
            elif "sheets" in repeats:
                repeats["sheets"]["basis"] = "different-basis"
            return result

        monkeypatch.setattr(contract, "play", reported_repeat)
    out = tmp_path / "run"
    failed, clean = postcard_replay("clamp_failing"), postcard_replay("clamp")
    replies = [INITIAL, WRONG, INITIAL]
    rounds = [failed, no_detective]
    ceiling = 1 if missing == "ceiling" else 2
    if missing != "ceiling":
        replies.append(CORRECT)
        rounds.append(clean)
    wire = FakeChat(*replies)

    result = line.execute_line(written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", ceiling,
                               chat=wire, runner=Rounds(out, *rounds))

    assert wire.calls == len(replies)
    assert "expression" not in wire.payloads[-1]["format"]["required"]
    if missing == "ceiling":
        assert result["outcome"] == "escalated"
        [terminal] = result["escalated"]
        assert terminal["why"] == "ceiling"
        assert terminal["handback"]["ending"] == decisions.REPEATED
        assert not (out / "round_02").exists()
    else:
        assert result["outcome"] == "done", result
        assert wire.payloads[-1]["format"]["required"] == ["holes"]


@pytest.mark.parametrize(("reply", "ending"), [
    ('{"invalid":"shape"}', "writer_expression:envelope"),
    (TransportError("disconnected"), "writer_expression:transport"),
])
def test_unexecuted_expression_refusal_spends_no_fallback_call(tmp_path, monkeypatch, reply, ending):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    wire = FakeChat(INITIAL, WRONG, INITIAL, reply)
    runner = Rounds(out, postcard_replay("clamp_failing"), no_detective, no_detective)

    result = line.execute_line(written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", 3,
                               chat=wire, runner=runner)

    assert result["outcome"] == "escalated"
    [terminal] = result["escalated"]
    assert terminal["handback"]["ending"] == terminal["why"] == ending
    assert wire.calls == 4
    [retry] = jsonl(out / "round_02/calls.jsonl")
    assert retry["fill"] == ending
    assert retry["source_expression"]["standing"] == "no_behavioral_judgment"
    assert "learning" not in retry
    assert len(result["learning_events"]) == 1


def test_checked_expression_contradiction_routes_a_later_ordinary_seat(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    wire = FakeChat(INITIAL, WRONG, INITIAL, json.dumps({"expression": "-1"}), CORRECT)
    runner = Rounds(out, postcard_replay("clamp_failing"), no_detective, no_detective, postcard_replay("clamp"))

    result = line.execute_line(written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", 3,
                               chat=wire, runner=runner)

    assert result["outcome"] == "done", result
    assert wire.calls == 5
    [retry] = jsonl(out / "round_02/calls.jsonl")
    assert retry["fill"] == result["rounds"][-1]["ending"] == "writer_expression:contradicts"
    assert retry["source_expression"]["standing"] == "fresh_contradiction"
    assert result["rounds"][-1]["by"] == "ending"
    assert wire.payloads[-1]["format"]["required"] == ["holes"]
