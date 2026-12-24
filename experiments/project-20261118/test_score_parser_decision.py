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


KEEP = {"outcome": "keep_signature", "reason": "The checks fit the declared input and result."}
CHANGE = {"outcome": "change_interface", "signature": {"name": "measure_fields", "parameters": [
    {"name": "text", "type": "str"}], "return_type": "int"}, "reason": "Use a separately named callable."}
ABSTAIN = {"outcome": "abstain", "reason": "I cannot decide."}


def _after_operand_redesign(out, monkeypatch, *choices):
    monkeypatch.setattr(probe.project_translation, "translate", partial(probe.project_translation.translate, reconsider_objection=True))
    trial = {"outcome": "experiment", "definition": "def parse_span(text: str) -> int:\n    return 4", "calls": ["parse_span('x')"]}
    redesign = {"outcome": "redesign", "reason": "The implementation needs explicit checks."}
    _run(out, monkeypatch, trial, redesign, {"outcome": "replace", "behavior": {"kind": "prose", "text": "It must validate the input."}},
         {"outcome": "express", "refuse_when": ["text == 1"], "result": "0"}, redesign, *choices)


def _rewrite_request(folder, operation, alter):
    transcript = folder / "inquiry/translation.json"
    translation = json.loads(transcript.read_bytes())
    index, row = next((i, r) for i, r in enumerate(translation["calls"]) if r["operation"] == operation)
    wire_path = folder / f"inquiry-wire/call_{index:04d}.json"
    wire = json.loads(wire_path.read_bytes())
    prompt = probe._question(wire["request"])
    alter(prompt)
    wire["request"]["messages"][0]["content"] = json.dumps(prompt, ensure_ascii=False)
    row["request"]["payload"] = wire["request"]
    wire_path.write_text(json.dumps(wire))
    transcript.write_text(json.dumps(translation))


@pytest.mark.parametrize(("scope", "retained", "reading"), [
    (KEEP, {"outcome": "express", "refuse_when": [], "result": "size(text)"}, "readable"),
    (KEEP, ABSTAIN, "unmeasured"),
    (CHANGE, None, "unmeasured"),
    (ABSTAIN, None, "unmeasured"),
])
def test_reply_about_the_signature_has_its_own_standing(tmp_path, monkeypatch, scope, retained, reading):
    folder = tmp_path / "scope"
    _after_operand_redesign(folder, monkeypatch, scope, *([retained] if retained else []))
    measured = json.loads((folder / "probe.json").read_bytes())["arms"]["inquiry"]
    scores = score.score(folder)["arms"]["inquiry"]["parser_choices"]
    scope_score, = [r for r in scores if r.get("operation") == "project_behavior_scope"]
    scope_call, = [r for r in measured["parser_decisions"] if r.get("operation") == "project_behavior_scope"]
    assert scope_score["origin"] == scope_call["identity"]
    assert scope_score["choice"] == scope_call["selection"] == scope
    assert scope_score["disposition"] == scope["outcome"] and scope_score["readability"] == "unmeasured"
    assert "readable" not in scope_score
    if retained:
        final = measured["final_construction"]
        assert "final_scope_decision" not in measured
        assert final["operation"] == scores[-1]["operation"] == "project_behavior_retained"
        assert final["selection"] == scores[-1]["choice"] == retained
        assert final["identity"] == scores[-1]["origin"] != scope_call["identity"]
        assert scores[-1]["readability"] == reading
    else:
        assert measured["final_scope_decision"] == scope_call
        assert scores[-1] == scope_score and "final_construction" not in measured
    if reading == "readable":
        def change_digest(prompt):
            prompt["scope_decision"]["reply_sha256"] = "0" * 64
        _rewrite_request(folder, "project_behavior_retained", change_digest)
        with pytest.raises(ValueError, match="scope_provenance_changed"):
            score.score(folder)


@pytest.mark.parametrize(("choice", "reading"), [
    ({"outcome": "express", "refuse_when": [], "result": "size(text)"}, "readable"),
    ({"outcome": "change_interface", "edit": {"field": "return_type", "value": "str"}, "reason": "I need text."}, "unmeasured"),
    (ABSTAIN, "unmeasured"),
])
def test_correcting_an_unchanged_signature_records_the_actual_decision(tmp_path, monkeypatch, choice, reading):
    folder = tmp_path / "correct"
    signature = {"name": "parse_span", "parameters": [{"name": "text", "type": "str"}], "return_type": "int"}
    repeated = {"outcome": "change_interface", "signature": signature, "reason": "Handle the exceptional exit."}
    _after_operand_redesign(folder, monkeypatch, repeated, choice)
    arm = json.loads((folder / "probe.json").read_bytes())["arms"]["inquiry"]
    scores = score.score(folder)["arms"]["inquiry"]["parser_choices"]
    prior, final = scores[-2:]
    assert prior["operation"] == probe.PARSER_SCOPE and prior["choice"] == repeated
    assert prior["readability"] == "unmeasured" and prior["origin"] != final["origin"]
    assert final["operation"] == probe.PARSER_SIGNATURE_REPAIR and final["readability"] == reading
    assert final["choice"] == choice and final["disposition"] == choice["outcome"]
    terminal = arm["final_construction" if choice["outcome"] == "express" else "final_scope_decision"]
    assert terminal["operation"] == final["operation"] and terminal["identity"] == final["origin"]
    if choice["outcome"] == "change_interface":
        assert final["interface_change"] == {"signature": {**signature, "return_type": "str"}, "residual": None}
    if reading == "readable":
        def change_author(prompt):
            prompt["signature_discrepancy"]["proposal"]["origin"] = final["origin"]
        _rewrite_request(folder, probe.PARSER_SIGNATURE_REPAIR, change_author)
        with pytest.raises(ValueError, match="signature_discrepancy_changed"):
            score.score(folder)


@pytest.mark.parametrize("keep_signature", [True, False])
@pytest.mark.parametrize(("correction", "reading"), [
    ({"outcome": "express", "refuse_when": ["not ascii_decimal(text, 3)"], "result": "integer(text)"}, "readable"),
    ({"outcome": "express", "refuse_when": ["ascii_decimal(text, 3)"], "result": "integer(text)"}, "refused"),
    (ABSTAIN, "unmeasured"),
])
def test_guard_repair_uses_the_author_and_result_of_the_refused_formula(tmp_path, monkeypatch, keep_signature, correction, reading):
    folder = tmp_path / "guard"
    scope = KEEP if keep_signature else {"outcome": "change_interface", "signature": {
        "name": "parse_span", "parameters": [{"name": "text", "type": "str"}], "return_type": "int"}, "reason": "Validate."}
    unchecked = {"outcome": "express", "refuse_when": [], "result": "integer(text)"}
    _after_operand_redesign(folder, monkeypatch, scope, unchecked, correction)
    measured = json.loads((folder / "probe.json").read_bytes())["arms"]["inquiry"]
    before, final = score.score(folder)["arms"]["inquiry"]["parser_choices"][-2:]
    assert before["operation"] == ("project_behavior_retained" if keep_signature else probe.PARSER_SIGNATURE_REPAIR)
    assert before["choice"] == unchecked and before["readability"] == "refused"
    assert [r["code"] for r in before["residuals"]] == ["semantics:typed_unchecked_integer"]
    assert final["operation"] == probe.PARSER_GUARDS and final["origin"] != before["origin"]
    assert final["choice"] == correction and final["readability"] == reading
    assert measured["final_construction"] == {"operation": probe.PARSER_GUARDS, "seat": "admitted",
                                               "selection": correction, "identity": final["origin"]}
    if reading == "readable":
        def change_finding(prompt):
            prompt["guard_findings"]["findings"][0]["code"] = "semantics:typed_result"
        _rewrite_request(folder, probe.PARSER_GUARDS, change_finding)
        with pytest.raises(ValueError, match="guard_revision_changed"):
            score.score(folder)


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


@pytest.mark.parametrize("final", [{"outcome": "construct", "field_count": 3, "comparisons": []}, ABSTAIN])
def test_repeated_partial_operation_findings_open_a_structural_construction(tmp_path, monkeypatch, final):
    folder = tmp_path / "repeated"
    field = "component(text, '|', 1)"
    digits = f"ascii_decimal({field}, 4)"
    unchecked = {"outcome": "express", "refuse_when": ["not " + digits, digits], "result": f"integer({field})"}
    _after_operand_redesign(folder, monkeypatch, KEEP, unchecked, unchecked, final)
    measured = json.loads((folder / "probe.json").read_bytes())["arms"]["inquiry"]
    repeated, last = score.score(folder)["arms"]["inquiry"]["parser_choices"][-2:]
    assert repeated["choice"] == unchecked and repeated["operation"] == probe.PARSER_GUARDS
    assert last["operation"] == probe.PARSER_GUARD_CONSTRUCTION and last["origin"] != repeated["origin"]
    assert last["choice"] == final and last["readability"] == ("readable" if final["outcome"] == "construct" else "unmeasured")
    assert measured["final_construction"]["identity"] == last["origin"]
    if final["outcome"] == "construct":
        assert last["lowered_formula"]["result"] == unchecked["result"]

        def change_previous(prompt):
            prompt["repeated_guards"]["reply_sha256"] = "0" * 64

        _rewrite_request(folder, probe.PARSER_GUARD_CONSTRUCTION, change_previous)
        with pytest.raises(ValueError, match="guard_construction_changed"):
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
