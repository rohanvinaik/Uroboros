"""A repair checks the accepted assignment from the expression writer."""

import json
from pathlib import Path

import pytest

from tests.detective_replay import FakeChat
from tests.test_loop import jsonl
from uroboros.harness import admission, daemon, detective, inquiry_slots, line


def test_typed_expression_requires_acceptance_into_the_play():
    call = {"fill": "learning:contradicts", "reply": '{"expression":"0"}',
            "source_expression": {"code": "writer_expression:typed", "typed_reply": {"holes": {"result": 0}}}}
    with pytest.raises(ValueError, match="writer_expression:unfilled"):
        line._writer_reply(call)


@pytest.mark.parametrize("source_accepted", [True, False])
@pytest.mark.parametrize("repair_render", ["record", "compact"])
def test_postcard_repair_reobserves_the_filled_assignment(tmp_path, monkeypatch, source_accepted, repair_render):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Fresh witness checking requires the sandbox")
    source = Path(__file__).resolve().parents[1] / "experiments/assisted-print-shop/confirmed.json"
    unit = json.loads(source.read_text())
    expression = "17 // postcards if postcards else 0"
    wrong = inquiry_slots.render(unit, "sheets", {"result": expression})["reply"]
    corrected = "(postcards + 16) // 17"
    right = inquiry_slots.render(unit, "sheets", {"result": corrected})["reply"]
    raw = json.dumps({"expression": expression if source_accepted else "("})
    first = [raw] if source_accepted else [raw, json.dumps(wrong)]
    retry_reply = json.dumps({"expression": corrected if source_accepted else "0"})
    retries = [retry_reply] if source_accepted else [retry_reply, json.dumps(right)]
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
    result = line.execute_line(source, out, "qwen3.5-4b", "local", 1, chat=chat, runner=object(), source_expressions=True,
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
        assert len(fallback) == 1 and fallback[0]["fill"] == "filled"
        following = json.loads(fallback[0]["request"]["messages"][0]["content"])["repair"]
        assert following["expression_attempt"]["witnesses"] == checks
        assert following["expression_attempt"]["code"] == "writer_expression:contradicts"
        later = json.loads((out / "round_01" / following["record"]["file"]).read_bytes()) if repair_render == "compact" else following
        assert later["rejected"] == [wrong, retry["source_expression"]["typed_reply"]]
