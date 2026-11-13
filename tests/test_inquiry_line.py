"""Actual compiler evidence reaches generation; scripted decisions are not capability claims."""

import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_loop import (
    WRITER,
    WRONG_CLAMP,
    Junctions,
    Rounds,
    clamp_reply,
    reissued_clamp,
    written,
)
from tests.test_repair_line import checked_admission, replay_round, writer_request
from uroboros.harness import junction, line, taste_run


@pytest.mark.parametrize("render", ["record", "prompt"])
@pytest.mark.parametrize("refusal", [False, True])
def test_real_experiments_reach_the_next_writer_without_becoming_verdicts(tmp_path, monkeypatch, render, refusal):
    out = tmp_path / "run"
    selections = [
        {"operation": "compile", "source": "def broken(:\n    pass", "claim": "This candidate parses.", "revision_of": None},
        {"operation": "execute", "source": "def clamp(x, lo, hi):\n    return min(max(x, lo), hi)\nassert clamp(0, 1, 3) == 1\nresult = clamp(0, 1, 3)", "claim": "This alternative handles the observed lower boundary.", "revision_of": None},
    ]
    if refusal:
        selections[0].update(operation="execute", source="clamp.py")
    chat = FakeChat(WRONG_CLAMP, json.dumps({"decision": "code_wrong"}),
                    *(json.dumps({"answer": value}) for value in selections), clamp_reply())
    monkeypatch.setattr(junction, "run", Junctions(False))
    checked_admission(monkeypatch)
    result = line.execute_line(
        written(tmp_path, reissued_clamp()), out, WRITER, "local", 2,
        chat=chat, runner=Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp"))),
        repair_render=render, inquiry_budget=2,
    )
    assert result["outcome"] == "done"
    context, _ = writer_request(out, 1)
    inquiry = context["repair"]["inquiry"] if render == "record" else context["inquiry"]
    knowledge = inquiry["knowledge"]
    assert [row["observation"]["status"] for row in knowledge["facts"]] == (["returned"] if refusal else ["compile_error", "returned"])
    assert knowledge["facts"][-1]["observation"]["value"] == {"type": "int", "value": "1"}
    assert all(row["standing"] == "proposed" for row in knowledge["hypotheses"])
    assert [row["disposition"] for row in knowledge["checks"]] == ["unresolved" if refusal else "compiler_rejected_source", "compatible_with_this_check"]
    assert len(knowledge["constraints"]) == int(refusal)
    if refusal:
        assert knowledge["constraints"][0]["source"] == "clamp.py"
        assert knowledge["constraints"][0]["observation"]["code"] == "inquiry:inline_source_required"
    saved = json.loads((out / "inquiry_01" / "inquiry.json").read_text())
    assert saved["knowledge"] == knowledge
    assert saved["format"] == "uroboros.inquiry/3"
    final = json.loads((out / "round_01" / "contract.json").read_text())
    assert final["body"][0]["intent_test"] == reissued_clamp()["body"][0]["intent_test"]


def test_optional_taste_runs_after_admission_and_placement_uses_its_selected_unit(tmp_path, monkeypatch):
    out = tmp_path / "run"
    monkeypatch.setattr(junction, "run", Junctions(False))
    admitted = checked_admission(monkeypatch)
    selected = str(out / "taste" / "candidate")

    def taste(played, folder, model_key, **kwargs):
        assert admitted and admitted[0][0] == played
        return {"outcome": "improved", "selected": selected}

    monkeypatch.setattr(taste_run, "run_taste", taste)
    result = line.execute_line(
        written(tmp_path, reissued_clamp()), out, WRITER, "local", 2,
        chat=FakeChat(clamp_reply()), runner=Rounds(out, replay_round(fixture("clamp"))), taste=True,
    )
    assert result["outcome"] == "done"
    assert f"admit {selected} --target REPO" in line.do_this(result)
