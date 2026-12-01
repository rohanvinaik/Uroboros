"""A repair checks the accepted assignment from the expression writer."""

import json
from pathlib import Path

import pytest

from tests.detective_replay import FakeChat
from tests.test_loop import jsonl
from uroboros.harness import (
    admission,
    daemon,
    decisions,
    detective,
    inquiry_slots,
    learning,
    line,
)
from uroboros.harness import repair as repair_memory


def test_typed_expression_requires_acceptance_into_the_play():
    call = {"fill": "learning:contradicts", "reply": '{"expression":"0"}',
            "source_expression": {"code": "writer_expression:typed", "typed_reply": {"holes": {"result": 0}}}}
    with pytest.raises(ValueError, match="writer_expression:unfilled"):
        line._writer_reply(call)


def test_checked_rejected_expression_supplies_points_without_play_acceptance(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Fresh witness checking requires the sandbox")
    source = Path(__file__).resolve().parents[1] / "experiments/assisted-print-shop/confirmed.json"
    unit = json.loads(source.read_text())
    initial = inquiry_slots.render(unit, "sheets", {"result": "0 if postcards == 0 else 17 // postcards"})["reply"]
    proposed = inquiry_slots.render(unit, "sheets", {"result": "1"})["reply"]
    memory = learning.empty()
    for point in (0, 1):
        measured = learning.observe(unit, "sheets", proposed, f"sheets({point})")
        memory = learning.retain(memory, unit, "sheets", measured["record"])["memory"]
    ledger = tmp_path / "retained.json"
    ledger.write_text(json.dumps(memory))
    clean = {"route": "done", "ending": "done", "class": "clean"}
    monkeypatch.setattr(daemon, "drive", lambda *_args, **_kwargs: {"setup": clean, "functions": {"sheets": clean}})
    monkeypatch.setattr(admission, "admit", lambda *_args, **_kwargs: {"outcome": "checked"})
    out = tmp_path / "run"
    chat = FakeChat(json.dumps(initial), '{"expression":"1"}', '{"expression":"(postcards + 16) // 17"}')
    result = line.execute_line(source, out, "qwen3.5-4b", "local", 2, chat=chat, runner=object(),
                               source_expressions=True, learning_memory_file=ledger)

    assert result["outcome"] == "done" and chat.calls == 3
    [first] = jsonl(out / "round_01/calls.jsonl")
    assert first["fill"] == "learning:contradicts"
    with pytest.raises(ValueError, match="writer_expression:unfilled"):
        line._writer_reply(first)
    assert line._checked_proposal_reply(first, first["learning"]) == proposed
    assert line._checked_proposal_reply(first, {**first["learning"], "candidate_key": "{}"}) is None
    [successor] = jsonl(out / "round_02/calls.jsonl")
    request = json.loads(successor["request"]["messages"][0]["content"])
    assert successor["fill"] == "filled"
    assert [(row["call"], row["standing"]) for row in request["repair"]["proposal_points"]["points"]] == [
        ("sheets(postcards=1)", "compatible"), ("sheets(postcards=0)", "contradicts"),
    ]


@pytest.mark.parametrize(("source_accepted", "fallback_repeats"), [(True, False), (False, False), (False, True)])
@pytest.mark.parametrize("repair_render", ["record", "compact"])
def test_postcard_repair_reobserves_the_filled_assignment(tmp_path, monkeypatch, source_accepted, fallback_repeats, repair_render):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Fresh witness checking requires the sandbox")
    source = Path(__file__).resolve().parents[1] / "experiments/assisted-print-shop/confirmed.json"
    unit = json.loads(source.read_text())
    expression = "17 // postcards if postcards else 0"
    wrong = inquiry_slots.render(unit, "sheets", {"result": expression})["reply"]
    corrected = "(postcards + 16) // 17"
    right = inquiry_slots.render(unit, "sheets", {"result": corrected})["reply"]
    short = inquiry_slots.render(unit, "sheets", {"result": "0"})["reply"]
    raw = json.dumps({"expression": expression if source_accepted else "("})
    first = [raw] if source_accepted else [raw, json.dumps(wrong)]
    retry_reply = json.dumps({"expression": corrected if source_accepted else "0"})
    retries = [retry_reply] if source_accepted else [retry_reply, json.dumps(right)]
    if fallback_repeats:
        retries = [retry_reply, json.dumps(short), json.dumps(right)]
    chat = FakeChat(*first, '{"decision":"code_wrong"}', *retries)

    def drive(folder, *_args, **_kwargs):
        clean = {"route": "done", "ending": "done", "class": "clean"}
        failed = {
            "route": "handback", "ending": "audit:fix_failing_test", "class": "handed_back",
            "runs": [{"decision": {"code": "fix_failing_test"}, "failing_tests": ["tests/test_press.py::test_sheets"]}],
        }
        return {"setup": clean, "functions": {"sheets": failed if folder.name == "round_00" else clean}}

    monkeypatch.setattr(daemon, "drive", drive)
    monkeypatch.setattr(admission, "admit", lambda *_args, **_kwargs: {"outcome": "checked"})
    out = tmp_path / "run"
    result = line.execute_line(source, out, "qwen3.5-4b", "local", 2, chat=chat, runner=object(), source_expressions=True,
                               repair_render=repair_render)

    assert result["outcome"] == "done"
    calls = jsonl(out / "round_00/calls.jsonl")
    assert calls[0]["reply"] == raw
    assert calls[-1]["fill"] == "filled"
    if source_accepted:
        assert len(calls) == 1
        assert calls[0]["source_expression"]["typed_reply"] == wrong
    else:
        assert len(calls) == 2
        assert calls[0]["fill"] == "inquiry_slots:fragment_syntax"
        assert json.loads(calls[1]["reply"]) == wrong
    retry, *fallback = jsonl(out / "round_01/calls.jsonl")
    repair = json.loads(retry["request"]["messages"][0]["content"])["repair"]
    full = json.loads((out / "round_01" / repair["record"]["file"]).read_bytes()) if repair_render == "compact" else repair
    assert full["rejected"] == [wrong]
    [witness] = repair["witnesses"]
    assert witness["call"] == "sheets(1)"
    assert witness["observed"] == {"returns": "17"}
    assert witness["verdict"] == "contradicts:relation:minimal"
    checks = retry["source_expression"]["witnesses"]
    assert retry["reply"] == retry_reply
    if source_accepted:
        assert not fallback and retry["fill"] == "filled"
        assert retry["source_expression"]["typed_reply"] == right
        assert [row["verdict"] for row in checks] == ["entailed"]
    else:
        assert retry["fill"] == "writer_expression:contradicts"
        assert [row["verdict"] for row in checks] == ["contradicts:relation:cover"]
        assert len(fallback) == 1 and fallback[0]["fill"] == (decisions.REPEATED if fallback_repeats else "filled")
        following = json.loads(fallback[0]["request"]["messages"][0]["content"])["repair"]
        assert following["expression_attempt"]["witnesses"] == checks
        assert following["expression_attempt"]["code"] == "writer_expression:contradicts"
        later = json.loads((out / "round_01" / following["record"]["file"]).read_bytes()) if repair_render == "compact" else following
        assert later["rejected"] == [wrong, retry["source_expression"]["typed_reply"]]
        memory_file = out / "repair-memory.json"
        memory = json.loads(memory_file.read_text())["sheets"]
        assert repair_memory.rejected_candidates(memory, memory["basis"]) == [wrong, short]
        diagnosis = repair_memory.recall(memory, retry["expression_basis"], short)
        assert diagnosis["ending"] == "writer_expression:contradicts"
        assert diagnosis["witnesses"] == checks
        assert diagnosis["provenance"] == {"round": "round_01", "file": "calls.jsonl", "function": "sheets"}
        if fallback_repeats:
            [next_call] = jsonl(out / "round_02/calls.jsonl")
            next_repair = json.loads(next_call["request"]["messages"][0]["content"])["repair"]
            if repair_render == "compact":
                next_repair = json.loads((out / "round_02" / next_repair["record"]["file"]).read_bytes())
            assert next_repair["rejected"] == [wrong, short]
            assert next_repair["diagnosis"] == diagnosis
        else:
            restored_out = tmp_path / "restored"
            restored = line.execute_line(
                source, restored_out, "qwen3.5-4b", "local", 1, chat=FakeChat(json.dumps(short), json.dumps(right)),
                runner=object(), repair_memory_file=memory_file,
            )
            assert restored["outcome"] == "done"
            [repeated] = jsonl(restored_out / "round_00/calls.jsonl")
            assert repeated["fill"] == decisions.REPEATED
