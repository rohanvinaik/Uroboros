"""Independent parser replay distinguishes a readable choice from advancing to the next target."""

import json
from functools import partial

import probe_design_inquiry as probe
import pytest
import score_parser_decision as score
from test_probe_design_inquiry import _setup_transport

GUARD: dict = {"outcome": "replace", "behavior": {"kind": "guarded", "condition": [
    {"kind": "parameter", "name": "text"}, {"kind": "length"}, {"kind": "integer", "value": 0}, {"kind": "compare", "operator": "=="},
], "exception": "ValueError", "steps": [{"kind": "integer", "value": 1}]}}


def _run(out, monkeypatch, *parser_choices):
    choices = iter(parser_choices)
    def dispatch(prompt):
        if prompt.get("function", {}).get("name") == "parse_span":
            return next(choices)
        return {"outcome": "abstain", "reason": "Stop at the second declaration."}

    _setup_transport(monkeypatch, dispatch)
    model = probe._archive()["served"]
    basis = {"revision": "scripted-test", "model": model, "source": probe.campaign.TOOLS["source_snapshot"]()}
    monkeypatch.setattr(probe, "_basis", lambda: basis)
    assert probe.execute(out, "scripted-test")["status"] == "completed"
    monkeypatch.setattr(probe.model, "_post", lambda *_: pytest.fail("a replay must never send a model call"))


@pytest.mark.parametrize(("final", "expected"), [
    ({"outcome": "express", "refuse_when": [], "result": "size(text)"}, "readable"),
    ({"outcome": "express", "refuse_when": [], "result": "integer(text)"}, "refused"),
    ({"outcome": "abstain", "reason": "I cannot choose."}, "unmeasured"),
])
def test_operand_decision_keeps_its_own_author_and_terminal_reading(tmp_path, monkeypatch, final, expected):
    monkeypatch.setattr(probe.project_translation, "translate", partial(probe.project_translation.translate, reconsider_objection=True))
    folder = tmp_path / "operand-run"
    trial = {"outcome": "experiment", "definition": "def parse_span(text: str) -> int:\n    return 4", "calls": ["parse_span('x')"]}
    _run(folder, monkeypatch, trial, {"outcome": "redesign", "reason": "Check the representation."},
         {"outcome": "replace", "behavior": {"kind": "prose", "text": "It must validate the input."}},
         {"outcome": "express", "refuse_when": ["text == 1"], "result": "0"}, final)
    report = json.loads((folder / "probe.json").read_bytes())["arms"]["inquiry"]
    operand = report["final_construction"]
    assert operand["operation"] == "project_behavior_operands" and operand["selection"] == final
    assert report["parser_decisions"][-1]["identity"] == operand["identity"]
    choices = score.score(folder)["arms"]["inquiry"]["parser_choices"]
    formula, corrected = choices[-2:]
    assert formula["operation"] == "project_behavior_formula" and formula["readability"] == "refused"
    assert corrected["origin"] == operand["identity"] and corrected["origin"] != formula["origin"]
    assert corrected["operation"] == operand["operation"] and corrected["choice"] == final
    assert corrected["readability"] == expected


@pytest.mark.parametrize("readable", [True, False])
def test_observes_the_individual_replacement_even_though_later_target_stops(tmp_path, monkeypatch, readable):
    choice = GUARD if readable else {**GUARD, "behavior": {**GUARD["behavior"], "steps": [{"kind": "multiply"}]}}
    folder = tmp_path / "measurement"
    _run(folder, monkeypatch, choice)
    receipt = score.score(folder)
    assert receipt["delivery"] == "unmeasured" and receipt["inference_calls_during_replay"] == 0
    arm = receipt["arms"]["inquiry"]
    [parser] = arm["parser_choices"]
    assert parser["choice"] == choice and parser["readable"] is readable
    assert parser["readability"] == ("readable" if readable else "refused")
    assert bool(parser["residuals"]) is not readable
    assert arm["later_scoped_targets"] == ["validate_format"]
    assert arm["whole_review"] == [] and not arm["contract_ready"]
    wire = folder / "inquiry-wire/call_0000.json"
    changed = json.loads(wire.read_bytes())
    changed["raw_response"]["message"]["content"] = "{}"
    wire.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="reply_changed"):
        score.score(folder)


def test_edited_bool_value_cannot_stand_for_an_integer_in_the_raw_answer(tmp_path, monkeypatch):
    folder = tmp_path / "measurement"
    _run(folder, monkeypatch, GUARD)
    transcript = folder / "inquiry/translation.json"
    translation = json.loads(transcript.read_bytes())
    translation["calls"][0]["value"]["behavior"]["steps"][0]["value"] = True
    transcript.write_text(json.dumps(translation))
    with pytest.raises(ValueError, match="seat_changed"):
        score.score(folder)


def test_stopped_without_a_replacement_keeps_readability_unmeasured(tmp_path, monkeypatch):
    folder = tmp_path / "measurement"
    _run(folder, monkeypatch, {"outcome": "abstain", "reason": "No change."})
    row = score.score(folder)["arms"]["inquiry"]
    assert row["parser_choices"][0]["readability"] == "unmeasured" and not row["later_scoped_targets"]
    before = folder / "basis-before.json"
    changed = json.loads(before.read_bytes())
    changed["source"]["files"]["Uroboros/uroboros/harness/project_behavior_repair.py"] = "changed"
    before.write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="source_basis_changed"):
        score.score(folder)
