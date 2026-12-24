"""Actual compiler evidence reaches generation; scripted decisions are not capability claims."""

import ast
import json

import pytest

from tests.detective_replay import FakeChat, fixture
from tests.test_loop import (
    WRITER,
    Junctions,
    Rounds,
    clamp_reply,
    reissued_clamp,
    written,
)
from tests.test_repair_line import checked_admission, replay_round, writer_request
from uroboros.harness import (
    contract,
    inquiry_schema,
    junction,
    line,
    local_calls,
    taste_run,
)


def fixed_expression():
    """A fixed interface survives reissue; an expression hole still needs a writer."""
    unit = reissued_clamp()
    unit["body"][0]["ast_template"] = {
        "signature": fixture("clamp")["contract"]["body"][0]["signature"],
        "code": [{"_type": "Return", "value": {"$slot": "expression"}}],
        "holes": {"expression": "expr"}, "choices": {},
    }
    assert contract.contract_verdict(unit) == "ok"
    replies = []
    for expression in ("value", "min(max(value, low), high)"):
        status, encoded = contract.json_from_ast(ast.parse(expression, mode="eval").body)
        assert status == "ok"
        replies.append(json.dumps({"holes": {"expression": encoded}}))
    return unit, replies


def execute_selection(unit):
    frame = inquiry_schema.frame(unit, "clamp")
    assert frame["status"] == "ready"
    return {
        "operation": "execute",
        "definition": frame["prefix"] + "assert min(max(0, 1), 3) == 1\n    return min(max(value, low), high)",
        "call": "clamp(0, 1, 3)",
        "claim": "This alternative handles the observed lower boundary.", "revision_of": None,
    }


@pytest.mark.parametrize("render", ["record", "prompt"])
@pytest.mark.parametrize("refusal", [False, True])
def test_real_experiments_reach_the_next_writer_without_becoming_verdicts(tmp_path, monkeypatch, render, refusal):
    out = tmp_path / "run"
    unit, [wrong, correct] = fixed_expression()
    selections = [
        {"operation": "compile", "source": "def broken(:\n    pass", "claim": "This candidate parses.", "revision_of": None},
        execute_selection(unit),
    ]
    if refusal:
        selections[0] = {**execute_selection(unit), "call": "clamp(value, 1, 3)"}
    chat = FakeChat(wrong, json.dumps({"decision": "code_wrong"}),
                    *(json.dumps({"answer": value}) for value in selections), correct)
    monkeypatch.setattr(junction, "run", Junctions(False))
    checked_admission(monkeypatch)
    result = line.execute_line(
        written(tmp_path, unit), out, WRITER, "local", 2,
        chat=chat, runner=Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp"))),
        repair_render=render, inquiry_budget=2,
    )
    assert result["outcome"] == "done"
    assert chat.calls == 5
    context, _ = writer_request(out, 1)
    inquiry = context["repair"]["inquiry"] if render == "record" else context["inquiry"]
    knowledge = inquiry["knowledge"]
    assert [row["observation"]["status"] for row in knowledge["facts"]] == (["returned"] if refusal else ["compile_error", "returned"])
    assert knowledge["facts"][-1]["observation"]["value"] == {"type": "int", "value": "1"}
    assert all(row["standing"] == "proposed" for row in knowledge["hypotheses"])
    assert [row["disposition"] for row in knowledge["checks"]] == ([] if refusal else ["compiler_rejected_source"]) + ["compatible_with_this_check"]
    assert knowledge["constraints"] == []
    saved = json.loads((out / "inquiry_01" / "inquiry.json").read_text())
    assert len(saved["request_constraints"]) == int(refusal)
    if refusal:
        rejected = saved["request_constraints"][0]
        assert rejected["raw_selection"] == selections[0]
        assert rejected["observation"]["code"] == "inquiry_schema:call_not_literal"
        next_form = chat.payloads[3]["format"]["properties"]["answer"]
        assert not local_calls.matches(selections[0], next_form)
        assert local_calls.matches(selections[1], next_form)
    assert saved["knowledge"] == knowledge
    assert saved["format"] == "uroboros.inquiry/4"
    final = json.loads((out / "round_01" / "contract.json").read_text())
    assert final["body"][0]["intent_test"] == reissued_clamp()["body"][0]["intent_test"]


@pytest.mark.parametrize("render", ["record", "prompt"])
def test_filename_reply_is_a_schema_failure_without_an_observer_fact(tmp_path, monkeypatch, render):
    out = tmp_path / "run"
    unit, [wrong, correct] = fixed_expression()
    selection = {**execute_selection(unit), "definition": "clamp.py"}
    chat = FakeChat(wrong, json.dumps({"decision": "code_wrong"}), json.dumps({"answer": selection}), correct)
    monkeypatch.setattr(junction, "run", Junctions(False))
    checked_admission(monkeypatch)
    result = line.execute_line(
        written(tmp_path, unit), out, WRITER, "local", 2,
        chat=chat, runner=Rounds(out, replay_round(fixture("clamp_failing")), replay_round(fixture("clamp"))),
        repair_render=render, inquiry_budget=2,
    )
    assert result["outcome"] == "done" and chat.calls == 4
    actual_form = chat.payloads[2]["format"]["properties"]["answer"]
    assert not local_calls.matches(selection, actual_form)
    context, _ = writer_request(out, 1)
    inquiry = context["repair"]["inquiry"] if render == "record" else context["inquiry"]
    assert inquiry["status"] == "selection_failed"
    assert all(not rows for rows in inquiry["knowledge"].values())
    saved = json.loads((out / "inquiry_01" / "inquiry.json").read_text())
    assert saved["status"] == "selection_failed"
    assert len(saved["episodes"]) == 1
    assert saved["episodes"][0]["status"] == "selection_failed"
    assert "observation" not in saved["episodes"][0]
    assert saved["request_constraints"] == []
    assert saved["knowledge"] == inquiry["knowledge"]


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
