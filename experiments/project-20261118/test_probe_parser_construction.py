"""Scripted wiring and pointwise checks for the recorded parser conclusion."""

import ast
import copy
import json

import probe_parser_construction as probe
import pytest

from tests.test_project_hard_expressivity import _guarded_span

DECISION = {"outcome": "redesign", "reason": "Alternative declarations needed."}
IDENTITY = {"kind": "model", "model": "scripted", "call": "construction-test"}


def _script(monkeypatch, respond):
    frame, *_ = probe.prepare()
    monkeypatch.setattr(probe, "_basis", lambda: {"model": frame["model"], "revision": "test"})
    monkeypatch.setattr(probe.historical.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)
    monkeypatch.setattr(probe.model, "_post", respond)


def _answer(choice):
    return {"message": {"content": json.dumps({"answer": choice})}, "prompt_eval_count": 16, "eval_count": 7, "done_reason": "stop"}


def test_preparation_verifies_native_149_and_only_the_production_prompt_delta(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Unexpected inference"))
    assert probe.main(["--out", str(tmp_path / "run")]) == 0
    run = tmp_path / "run"
    assert json.loads((run / "probe.json").read_bytes())["request_sha256"] == "121d5f18e3503a77ca99caf00c6d6f8daa35c5ba927d9ec6baf615b3e4c5b244"
    original, derived = (json.loads((run / (key + ".request.json")).read_bytes()) for key in ("historical", "construction"))
    old, new = (probe.historical.earlier._question(r["payload"]) for r in (original, derived))
    prior = new.pop("prior_design_decision")
    assert prior["reply_sha256"] == probe.RAW_SHA and prior["origin"]["call"] == probe.CALL
    assert new.pop("typed_behavior")
    assert old.pop("experiment_revision") and old.pop("task") != new.pop("task") and old == new
    restored = {**derived, "payload": {**derived["payload"], "messages": original["payload"]["messages"]}}
    assert restored == original and derived["payload"]["options"]["num_ctx"] == 16384
    assert "cases" not in new and "expected" not in new
    f, historical, _, _ = probe.prepare()
    record, = historical["records"]["records"]
    native = probe.scoped._ask(f, derived["payload"], lambda *_: (record["content"], record["telemetry"]))
    assert native["value"] == historical["value"]


def test_zero_call_on_tampered_historical_provenance(monkeypatch):
    load = probe.historical._archive_members
    def tampered(*args):
        records = load(*args)
        records[0][3]["identity"]["call"] = "invented"
        return records
    monkeypatch.setattr(probe.historical, "_archive_members", tampered)
    with pytest.raises(ValueError, match="historical_selection_changed"):
        probe.prepare()


def test_scoring_requires_checked_self_contained_behavior_and_exact_types():
    frame, *_ = probe.prepare()
    def score(behavior):
        return probe.assess(frame, {"outcome": "admitted", "value": {"outcome": "replace", "behavior": behavior}, "identity": IDENTITY})
    good = score(_guarded_span())
    assert good["readability"] == "readable" and good["counts"] == {"passed": 40, "failed": 0, "unobserved": 0}
    assert [r["observation"]["type"] for r in good["cases"]].count("int") == 15
    wrong = score({"kind": "prose", "text": "Return text."})
    assert wrong["readability"] == "readable" and wrong["counts"]["failed"] == 40
    assert all(r["observation"]["type"] == "str" for r in wrong["cases"])
    refused = score({"kind": "prose", "text": "Return typed result: integer(text)\nthird line"})
    assert refused["readability"] == "reader_refused" and refused["case_status"] == "unmeasured"
    ill_typed = score({"kind": "delegate", "helper": "check_order", "parameter": "text", "exception": "ValueError"})
    assert ill_typed["readability"] == "compiler_refused" and ill_typed["case_status"] == "unmeasured"
    dependent = score({"kind": "prose", "text": "Return parse_positions(text)."})
    assert dependent["readability"] == "readable" and dependent["case_status"] == "unresolved_dependencies"
    assert dependent["dependencies"] == ["parse_positions"] and "cases" not in dependent


def test_one_native_generation_and_inference_free_recovery(tmp_path, monkeypatch):
    seen = []
    def respond(_endpoint, payload, _timeout):
        seen.append(payload)
        return _answer(DECISION)
    _script(monkeypatch, respond)
    run = tmp_path / "live"
    result = probe.execute(run, "test")
    assert result["status"] == "completed", result.get("error")
    assert result["model_calls"] == len(seen) == 1
    assert result["assessment"] == {"disposition": "redesign", "choice": DECISION, "case_status": "unmeasured", "readability": "unmeasured"}
    assert result["identity"] != result["original_identity"] and result["identity"]["call"].startswith(probe.OPERATION + ":")
    assert result["cost"] == {"prompt_eval_count": 16, "eval_count": 7}
    assert result["delivery"] == "unmeasured" and result["project_review"] == "unmeasured"
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    report = copy.deepcopy(result)
    report["status"] = "running"
    report.pop("assessment")
    probe.campaign.save(run / "probe.json", report)
    assert probe.execute(run, resume=True) == result
    changed = json.loads((run / "selection.json").read_bytes())
    changed["identity"]["call"] = probe.OPERATION + ":forged"
    probe.campaign.save(run / "selection.json", changed)
    failed = probe.execute(run, resume=True)
    assert failed["status"] == "instrument_error" and failed["error"] == "construction_probe:identity_unattested"
    assert "assessment" not in failed


def test_transport_fault_and_interrupted_wire_never_supply_a_model_judgment(tmp_path, monkeypatch):
    def fault(*_):
        raise probe.model.TransportError("simulated timeout")
    _script(monkeypatch, fault)
    folder = tmp_path / "fault"
    failed = probe.execute(folder, "test")
    assert failed["status"] == "incomplete_transport" and failed["model_calls"] == 1
    assert "assessment" not in failed and failed["cost"] == {"prompt_eval_count": None, "eval_count": None}
    w = folder / "wire/call_0000.json"
    row = json.loads(w.read_bytes())
    probe.campaign.save(w, {**row, "status": "started"})
    result = probe.execute(folder, resume=True)
    assert result["status"] == "incomplete_capture" and result["model_calls"] == 1


def test_resume_rejects_missing_request_and_live_preflight_rejects_dirty_tree(tmp_path, monkeypatch):
    _script(monkeypatch, lambda *_: pytest.fail("Unexpected inference"))
    monkeypatch.setattr(probe.historical.helper, "_clean", lambda: False)
    folder = tmp_path / "dirty"
    result = probe.execute(folder, "test")
    assert result["status"] == "instrument_error" and result["model_calls"] == 0
    assert result["error"] == "construction_probe:live_basis_changed"
    result = probe.execute(folder, resume=True)
    assert result["error"] == "construction_probe:no_captured_run"


def test_recovery_distinguishes_true_on_the_native_wire_from_selected_integer_one(tmp_path, monkeypatch):
    choice: dict = {"outcome": "replace", "behavior": {"kind": "tree", "root": {"kind": "integer", "value": 1}}}
    _script(monkeypatch, lambda *_: _answer(choice))
    monkeypatch.setattr(probe, "assess", lambda *_: {"case_status": "scripted"})
    run = tmp_path / "typed"
    report = probe.execute(run, "test")
    assert report["status"] == "completed"
    changed = copy.deepcopy(choice)
    changed["behavior"]["root"]["value"] = True
    wire_path = run / "wire/call_0000.json"
    wire = json.loads(wire_path.read_bytes())
    wire["raw_response"]["message"]["content"] = wire["content"] = json.dumps({"answer": changed})
    probe.campaign.save(wire_path, wire)
    selection_path = run / "selection.json"
    selection = json.loads(selection_path.read_bytes())
    selection["records"]["records"][0]["content"] = wire["content"]
    probe.campaign.save(selection_path, selection)
    report["selection_sha256"] = probe.campaign.digest(selection_path)
    probe.campaign.save(run / "probe.json", report)
    refused = probe.execute(run, resume=True)
    assert refused["status"] == "instrument_error" and refused["error"] == "construction_probe:admitted_value_changed"
    assert "assessment" not in refused


def test_formula_revision_enters_after_exact_154_prose_and_all_three_refusals(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Preflight sent inference"))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("Preflight requested held-out cases"))
    run = tmp_path / "formula"
    assert probe.main(["--revise-prose", "--out", str(run)]) == 0
    report = json.loads((run / "probe.json").read_bytes())
    old, new = (json.loads((run / (name + ".request.json")).read_bytes()) for name in ("historical", "formula"))
    before, prompt = (probe.historical.earlier._question(r["payload"]) for r in (old, new))
    origins = prompt["prose_refusal"]
    assert report["archive_sha256"] == probe.CONSTRUCTION_ARCHIVE and report["model_calls"] == 0
    assert origins["origin"]["call"] == probe.CONSTRUCTION_CALL and origins["reply_sha256"] == probe.CONSTRUCTION_RAW_SHA
    assert [r["code"] for r in origins["findings"]] == ["semantics:modal", "semantics:no_outcome", "semantics:reference_unresolved"]
    assert origins["selection"]["behavior"]["text"].startswith("The function `parse_span` must validate")
    assert report["previous_refusals"] == [r["detail"] for r in origins["findings"]]
    preserve = {k: v for k, v in before.items() if k not in ("task", "typed_behavior", "grammar")}
    assert preserve == {k: v for k, v in prompt.items() if k not in ("task", "prose_refusal", "formula")}
    assert old == {**new, "payload": {**new["payload"], "messages": old["payload"]["messages"], "format": old["payload"]["format"]}}
    assert old["payload"]["format"] != new["payload"]["format"]
    assert new["payload"]["options"] == {"temperature": 0, "num_ctx": 16384, "num_predict": 2048}
    form = new["payload"]["format"]["properties"]["answer"]
    assert not probe.local_calls.matches(origins["selection"], form)
    assert probe.local_calls.matches(DECISION, form)


def test_formula_instrument_refuses_altered_predecessor_identity_and_compiler_read(monkeypatch):
    actual = probe.historical._archive_members
    def changed(folder, digest, *names):
        data = actual(folder, digest, *names)
        if digest == probe.CONSTRUCTION_ARCHIVE:
            data[0]["identity"]["call"] = "invented"
        return data
    monkeypatch.setattr(probe.historical, "_archive_members", changed)
    with pytest.raises(ValueError, match="construction_selection_changed"):
        probe.prepare(revise_prose=True)
    monkeypatch.setattr(probe.historical, "_archive_members", actual)
    monkeypatch.setattr(probe.repair, "_render_replacement", lambda *_: (None, None, None, []))
    with pytest.raises(ValueError, match="reader_refusal_changed"):
        probe.prepare(revise_prose=True)


def _span_formula(frame):
    """Transport fixture from the preexisting checked behavior; never a prompt field."""
    from uroboros.semantics import formal

    _, prose, _, findings = probe.repair._render_replacement(frame["function"], {"outcome": "replace", "behavior": _guarded_span()}, frame["functions"])
    assert not findings
    condition, result = prose.splitlines()

    def ordered_disjunctions(node):
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or):
            return [part for term in node.values for part in ordered_disjunctions(term)]
        return [ast.unparse(node)]

    guards = ordered_disjunctions(ast.parse(condition.removeprefix(formal.REFUSE), mode="eval").body)
    return {"outcome": "express", "refuse_when": guards, "result": result.removeprefix(formal.RETURN)}


def test_native_formula_selection_lowers_to_an_executable_helper_and_restores(tmp_path, monkeypatch):
    frame, _, _, request = probe.prepare(revise_prose=True)
    choice = _span_formula(frame)
    assert probe.local_calls.matches(choice, request["payload"]["format"]["properties"]["answer"])
    seen = []
    def respond(_url, payload, _timeout):
        seen.append(payload)
        assert payload == request["payload"]
        return _answer(choice)
    _script(monkeypatch, respond)
    run = tmp_path / "express"
    report = probe.execute(run, "test", revise_prose=True)
    assert report["status"] == "completed", report
    assert report["native_disposition"] == "express" and report["formula_selection"] == choice
    assert report["identity"]["call"].startswith(probe.FORMULA_OPERATION + ":")
    assert report["lowered_selection"] == report["assessment"]["choice"]
    assert report["assessment"]["counts"] == {"passed": 40, "failed": 0, "unobserved": 0}
    assert report["model_calls"] == len(seen) == 1 and report["delivery"] == "unmeasured"
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == report


@pytest.mark.parametrize(("choice", "outcome", "passed"), [
    ({"outcome": "express", "refuse_when": [], "result": "0"}, "readable", 5),
    ({"outcome": "express", "refuse_when": [], "result": "integer(text)"}, "reader_refused", None),
    ({"outcome": "abstain", "reason": "Cannot express this yet."}, "unmeasured", None),
])
def test_formula_constraint_is_separate_from_readability_and_case_success(tmp_path, monkeypatch, choice, outcome, passed):
    _script(monkeypatch, lambda *_: _answer(choice))
    result = probe.execute(tmp_path / "sample", "test", revise_prose=True)
    assert result["status"] == "completed", result
    assert result["native_disposition"] == choice["outcome"] and result["formula_selection"] == choice
    assessment = result["assessment"]
    assert assessment["readability"] == outcome
    if passed is None:
        assert assessment["case_status"] == "unmeasured" and "cases" not in assessment
    else:
        assert assessment["counts"] == {"passed": passed, "failed": 40 - passed, "unobserved": 0}


@pytest.mark.parametrize(("guards", "result", "field"), [
    (["(1 == 0", "1 == 0)"], "0", "refuse_when[0]"),
    (["1 == 0"], "(1", "result"),
])
def test_malformed_admitted_formula_preserves_the_named_field_and_raw_reply(tmp_path, monkeypatch, guards, result, field):
    choice = {"outcome": "express", "refuse_when": guards, "result": result}
    _script(monkeypatch, lambda *_: _answer(choice))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("Uncompiled formula reached the case scorer"))
    run = tmp_path / "malformed"
    report = probe.execute(run, "test", revise_prose=True)
    assert report["status"] == "completed", report
    assert report["formula_selection"] == choice and report["native_disposition"] == "express"
    wire = json.loads((run / "wire/call_0000.json").read_bytes())
    assert json.loads(wire["raw_response"]["message"]["content"]) == {"answer": choice}
    assert "lowered_selection" not in report
    assert report["assessment"] == {"disposition": "express", "choice": choice, "readability": "compiler_refused",
                                     "case_status": "unmeasured", "residuals": [
                                         {"code": "project:formula_syntax", "field": field, "function": "parse_span"}]}


def test_operand_preflight_reconstructs_the_exact_157_formula_and_its_two_type_findings(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Preflight sent inference"))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("Preflight requested held-out cases"))
    run = tmp_path / "operands"
    assert probe.main(["--revise-operands", "--out", str(run)]) == 0
    report = json.loads((run / "probe.json").read_bytes())
    original, request = (json.loads((run / (key + ".request.json")).read_bytes()) for key in ("historical", "operands"))
    before, after = (probe.historical.earlier._question(r["payload"]) for r in (original, request))
    refused = after["formula_refusal"]
    assert report["format"] == probe.OPERAND_FORMAT and report["archive_sha256"] == probe.FORMULA_ARCHIVE
    assert report["status"] == "prepared" and report["model_calls"] == 0
    assert refused["origin"]["call"] == probe.FORMULA_CALL and refused["reply_sha256"] == probe.FORMULA_RAW_SHA
    assert [r["code"] for r in refused["findings"]] == ["semantics:typed_literal", "semantics:typed_operand"]
    assert report["previous_refusals"] == [r["detail"] for r in refused["findings"]]
    assert {k: v for k, v in before.items() if k not in ("task", "formula")} == {
        k: v for k, v in after.items() if k not in ("task", "formula_refusal", "typed_operands")}
    form = request["payload"]["format"]["properties"]["answer"]
    assert probe.local_calls.matches(refused["selection"], original["payload"]["format"]["properties"]["answer"])
    assert not probe.local_calls.matches(refused["selection"], form)
    assert probe.local_calls.matches(DECISION, form)
    assert original == {**request, "payload": {**request["payload"], "messages": original["payload"]["messages"],
                                               "format": original["payload"]["format"]}}


@pytest.mark.parametrize("changed", ["selection", "reading"])
def test_operand_preflight_rejects_changed_formula_provenance_or_reading(monkeypatch, changed):
    load = probe.historical._archive_members
    def tampered(folder, digest, *names):
        rows = load(folder, digest, *names)
        if digest == probe.FORMULA_ARCHIVE:
            if changed == "selection":
                rows[0]["value"]["result"] = "0"
            else:
                rows[-1]["assessment"]["reading"] = "forged"
        return rows
    monkeypatch.setattr(probe.historical, "_archive_members", tampered)
    with pytest.raises(ValueError, match="(construction_selection|operand_refusal)_changed"):
        probe.prepare(revise_operands=True)


@pytest.mark.parametrize("expected_passes", [5, 40])
def test_scripted_operand_choice_reaches_ordinary_scorer_and_restores_without_inference(tmp_path, monkeypatch, expected_passes):
    choice = {"outcome": "express", "refuse_when": [], "result": "0"}
    if expected_passes == 40:
        frame, *_ = probe.prepare(revise_operands=True)
        choice = _span_formula(frame)
        choice["result"] = ast.unparse(ast.parse(choice["result"], mode="eval"))
    seen = []
    def respond(_url, payload, _timeout):
        seen.append(payload)
        assert probe.local_calls.matches(choice, payload["format"]["properties"]["answer"])
        return _answer(choice)
    _script(monkeypatch, respond)
    run = tmp_path / "operands"
    report = probe.execute(run, "test", revise_operands=True)
    assert report["status"] == "completed", report
    assert report["model_calls"] == len(seen) == 1 and report["original_identity"]["call"] == probe.FORMULA_CALL
    assert report["identity"]["call"].startswith(probe.OPERAND_OPERATION + ":") and report["native_disposition"] == "express"
    assert report["formula_selection"] == choice and report["assessment"]["choice"] == report["lowered_selection"]
    assert report["assessment"]["readability"] == "readable" and report["assessment"]["case_status"] == "measured"
    assert report["assessment"]["counts"] == {"passed": expected_passes, "failed": 40 - expected_passes, "unobserved": 0}
    assert report["delivery"] == "unmeasured"
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == report


KEEP = {"outcome": "keep_signature", "reason": "The declared input and return suffice for the checks."}
CURRENT_SIGNATURE = {"name": "parse_span", "parameters": [{"name": "text", "type": "str"}], "return_type": "int"}


def test_scope_entrypoint_binds_the_exact_162_redesign_without_heldout_or_inference(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("scope preflight sent inference"))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("scope preflight accessed held-out cases"))
    out = tmp_path / "scope"
    assert probe.main(["--retain-signature", "--out", str(out)]) == 0
    report = json.loads((out / "probe.json").read_bytes())
    assert report["model_calls"] == 0 and report["format"] == probe.SCOPE_FORMAT
    assert report["archive_sha256"] == probe.OPERAND_ARCHIVE and report["original_identity"]["call"] == probe.OPERAND_CALL
    source, scope = (json.loads((out / (k + ".request.json")).read_bytes()) for k in ("historical", "scope"))
    prior, question = (probe.historical.earlier._question(req["payload"]) for req in (source, scope))
    assert report["original_request_sha256"] == "d4ab949d38c29f9d076eaf8f9b0c2a14f0efacbe7cb36a473e881063202fa12c"
    assert question["operand_redesign"]["origin"] == report["original_identity"]
    assert question["operand_redesign"]["reply_sha256"] == report["original_raw_sha256"] == probe.OPERAND_RAW_SHA
    assert question["operand_redesign"]["selection"]["outcome"] == "redesign"
    assert question["current_signature"] == CURRENT_SIGNATURE
    assert {k: v for k, v in prior.items() if k != "task"} == {
        k: v for k, v in question.items() if k not in ("task", "current_signature", "operand_redesign")}
    assert scope["payload"]["options"] == source["payload"]["options"]
    assert not (out / "retained.request.json").exists()


@pytest.mark.parametrize(("choice", "residual"), [
    ({"outcome": "abstain", "reason": "Cannot settle this."}, None),
    ({"outcome": "change_interface", "signature": CURRENT_SIGNATURE, "reason": "I repeat the same signature."}, "project:unchanged_signature"),
    ({"outcome": "change_interface", "signature": {**CURRENT_SIGNATURE, "name": "other_parser"}, "reason": "Choose a different name."}, None),
])
def test_only_keep_opens_construction(tmp_path, monkeypatch, choice, residual):
    _script(monkeypatch, lambda *_: _answer(choice))
    run = tmp_path / "one"
    report = probe.execute(run, "test", retain_signature=True)
    assert report["status"] == "completed", report
    assert report["model_calls"] == 1 and report["assessment"]["case_status"] == "unmeasured"
    assert report["scope_decision"]["assessment"]["disposition"] == choice["outcome"]
    assert "retained_construction" not in report and not (run / "retained").exists()
    if choice["outcome"] == "change_interface":
        assert report["scope_decision"]["interface_change"]["residual"] == residual
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == report
    (run / "retained").mkdir()
    assert probe.execute(run, resume=True)["error"] == "construction_probe:unauthorized_construction"


@pytest.mark.parametrize("disposition", ["correct", "unchecked", "abstain"])
def test_retained_construction_uses_the_same_grammar_and_replays_each_call(tmp_path, monkeypatch, disposition):
    frame, _, original, scope = probe.prepare(retain_signature=True)
    choices = {"unchecked": {"outcome": "express", "refuse_when": [], "result": "integer(text)"}, "abstain": {"outcome": "abstain", "reason": "Missing warrant."}}
    if disposition == "correct":
        choice = _span_formula(frame)
        choice["result"] = ast.unparse(ast.parse(choice["result"], mode="eval"))
    else:
        choice = choices[disposition]
    seen = []
    def respond(_url, payload, _timeout):
        seen.append(payload)
        answer = KEEP if len(seen) == 1 else choice
        assert len(seen) <= 2 and probe.local_calls.matches(answer, payload["format"]["properties"]["answer"])
        return _answer(answer)
    _script(monkeypatch, respond)
    run = tmp_path / "two"
    report = probe.execute(run, "test", retain_signature=True)
    assert report["status"] == "completed", report
    assert report["model_calls"] == len(seen) == 2 and seen[0] == scope["payload"]
    first, second = report["scope_decision"], report["retained_construction"]
    assert first["identity"]["call"].startswith(probe.SCOPE_OPERATION + ":")
    assert second["identity"]["call"].startswith(probe.RETAINED_OPERATION + ":") and second["identity"] != first["identity"]
    assert first["cost"] == second["cost"] == {"prompt_eval_count": 16, "eval_count": 7}
    assert first["options"] == scope["payload"]["options"]
    assert [row["prompt_bytes"] for row in (first, second)] == [len(payload["messages"][0]["content"].encode()) for payload in seen]
    assert report["cost"] == {"prompt_eval_count": 32, "eval_count": 14} and first["assessment"]["case_status"] == "unmeasured"
    assert second["native_disposition"] == choice["outcome"] and second["formula_selection"] == choice
    assert report["assessment"] == second["assessment"]
    if disposition == "correct":
        assert report["assessment"]["counts"] == {"passed": 40, "failed": 0, "unobserved": 0}
    else:
        assert report["assessment"]["case_status"] == "unmeasured"
    next_prompt = probe.historical.earlier._question(seen[1])
    assert next_prompt["current_signature"] == CURRENT_SIGNATURE and next_prompt["scope_decision"] == {
        "origin": first["identity"], "selection": KEEP, "reply_sha256": first["native_reply_sha256"]}
    assert seen[1]["format"]["properties"]["answer"]["anyOf"][0] == original["payload"]["format"]["properties"]["answer"]["anyOf"][0]
    opts, _ = probe.model.context_budget(scope["api"], seen[1]["messages"], scope["payload"]["options"], frame["model"]["profile"]["context_limit"])
    assert seen[1]["options"] == second["options"] == opts and opts["num_predict"] == 2048 and opts["temperature"] == 0
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == report
    saved = run / "retained.request.json"
    changed = json.loads(saved.read_bytes())
    changed["payload"]["options"]["temperature"] = 1
    probe.campaign.save(saved, changed)
    assert probe.execute(run, resume=True)["error"] == "construction_probe:retained_request_changed"


def test_interrupted_retained_call_never_gets_generated_by_restore(tmp_path, monkeypatch):
    calls = []
    def reply(*_):
        calls.append(True)
        if len(calls) == 2:
            raise probe.model.TransportError("retained call timeout")
        return _answer(KEEP)
    _script(monkeypatch, reply)
    run = tmp_path / "timeout"
    report = probe.execute(run, "test", retain_signature=True)
    assert report["model_calls"] == len(calls) == 2 and report["status"] == "incomplete_transport"
    assert report["scope_decision"]["assessment"]["disposition"] == "keep_signature"
    assert report["cost"] == {"prompt_eval_count": None, "eval_count": None} and "assessment" not in report
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == report
    (run / "retained/wire/call_0000.json").unlink()
    replay = probe.execute(run, resume=True)
    assert replay["status"] == "incomplete_capture" and replay["model_calls"] == 1 and "assessment" not in replay


def test_discrepancy_preflight_replays_the_recorded_interface_choice_without_inference(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Preflight sent inference"))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("Preflight accessed independent cases"))
    run = tmp_path / "recheck"
    assert probe.main(["--repair-unchanged-signature", "--out", str(run)]) == 0
    report = json.loads((run / "probe.json").read_bytes())
    old, new = (json.loads((run / (k + ".request.json")).read_bytes()) for k in ("historical", "signature-repair"))
    before, after = (probe.historical.earlier._question(r["payload"]) for r in (old, new))
    assert report["model_calls"] == 0 and report["format"] == probe.DISCREPANCY_FORMAT and report["archive_sha256"] == probe.SCOPE_ARCHIVE
    assert report["original_revision"] == probe.SCOPE_REVISION and report["original_identity"]["call"] == probe.SCOPE_CALL
    assert report["original_exposure"]["request_sha256"] == "42e446c9b52ef66c3d5c36ce8a909223a0a0fac8fd1b198ee01e45f11abe11a4"
    finding = after["signature_discrepancy"]
    assert finding["code"] == report["previous_interface_residual"] == "project:unchanged_signature"
    assert finding["proposal"]["origin"] == report["original_identity"] and finding["proposal"]["reply_sha256"] == probe.SCOPE_RAW_SHA
    assert finding["proposal"]["selection"]["outcome"] == "change_interface"
    assert finding["current"] == finding["proposed"] == after["current_signature"] == CURRENT_SIGNATURE
    assert {k: v for k, v in before.items() if k != "task"} == {k: v for k, v in after.items() if k not in ("task", "signature_discrepancy")}
    assert after["operand_redesign"]["origin"]["call"] == probe.OPERAND_CALL
    form = new["payload"]["format"]["properties"]["answer"]
    assert not probe.local_calls.matches(finding["proposal"]["selection"], form)
    assert not probe.local_calls.matches(KEEP, form)


def test_discrepancy_preflight_refuses_a_changed_recorded_semantic_result(monkeypatch):
    read = probe.historical._archive_members
    def changed(folder, sha, *names):
        data = read(folder, sha, *names)
        if sha == probe.SCOPE_ARCHIVE:
            data[-1]["scope_decision"]["interface_change"]["residual"] = None
        return data
    monkeypatch.setattr(probe.historical, "_archive_members", changed)
    with pytest.raises(ValueError, match="signature_discrepancy_changed"):
        probe.prepare(repair_unchanged_signature=True)


@pytest.mark.parametrize("action", ["correct", "incorrect", "change", "abstain"])
def test_one_discrepancy_reply_can_supply_a_formula_without_claiming_keep(tmp_path, monkeypatch, action):
    frame, _, _, request = probe.prepare(repair_unchanged_signature=True)
    if action == "correct":
        choice = _span_formula(frame)
        choice["result"] = ast.unparse(ast.parse(choice["result"], mode="eval"))
    elif action == "incorrect":
        choice = {"outcome": "express", "refuse_when": [], "result": "0"}
    elif action == "change":
        choice = {"outcome": "change_interface", "edit": {"field": "return_type", "value": "str"}, "reason": "Use a string result."}
    else:
        choice = {"outcome": "abstain", "reason": "I cannot establish the preconditions."}
    seen = []
    def respond(_url, payload, _timeout):
        seen.append(payload)
        assert payload == request["payload"] and probe.local_calls.matches(choice, payload["format"]["properties"]["answer"])
        return _answer(choice)
    _script(monkeypatch, respond)
    run = tmp_path / "discrepancy"
    report = probe.execute(run, "test", repair_unchanged_signature=True)
    assert report["status"] == "completed", report
    assert report["model_calls"] == len(seen) == 1 and "retained_construction" not in report and "scope_decision" not in report
    assert report["discrepancy_selection"] == choice and report["native_disposition"] == choice["outcome"]
    assert report["identity"]["call"].startswith(probe.DISCREPANCY_OPERATION + ":")
    assert report["original_identity"] != report["identity"] and report["original_identity"]["call"] == probe.SCOPE_CALL
    assert report["repair_exposure"] == probe._request_exposure(request)
    if action in ("abstain", "change"):
        assert report["assessment"]["case_status"] == "unmeasured" and "lowered_selection" not in report
        if action == "change":
            assert report["assessment"]["interface_change"] == {"signature": {**CURRENT_SIGNATURE, "return_type": "str"}, "residual": None}
    else:
        passes = 40 if action == "correct" else 5
        assert report["lowered_selection"] == report["assessment"]["choice"]
        assert report["assessment"]["counts"] == {"passed": passes, "failed": 40 - passes, "unobserved": 0}
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == report


def test_guard_warrants_entrypoint_rechecks_the_168_formula_and_fixed_result(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Preflight sent inference"))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("Preflight accessed independent cases"))
    run = tmp_path / "guards"
    assert probe.main(["--repair-guard-warrants", "--out", str(run)]) == 0
    report = json.loads((run / "probe.json").read_bytes())
    old, new = (json.loads((run / (k + ".request.json")).read_bytes()) for k in ("historical", "guard-repair"))
    before, after = (probe.historical.earlier._question(r["payload"]) for r in (old, new))
    assert report["format"] == probe.GUARD_FORMAT and report["model_calls"] == 0
    assert report["archive_sha256"] == probe.DISCREPANCY_ARCHIVE and report["original_revision"] == probe.DISCREPANCY_REVISION
    assert report["original_identity"]["call"] == probe.DISCREPANCY_CALL and report["original_raw_sha256"] == probe.DISCREPANCY_RAW_SHA
    assert report["original_exposure"]["request_sha256"] == "064dad05869a8632964aaace574e24d39d04ef82d38c303d4dea8e012771cefa"
    finding = after["guard_findings"]
    choice = finding["selection"]
    assert report["guard_findings"] == finding and finding["origin"] == report["original_identity"]
    assert finding["complementary_guards"] == [{"first": 0, "second": 2}]
    assert [row["code"] for row in finding["findings"]] == ["semantics:typed_unchecked_component", "semantics:typed_unchecked_integer"]
    assert {k: v for k, v in before.items() if k != "task"} == {k: v for k, v in after.items() if k not in ("task", "guard_warrants", "guard_findings")}
    form = new["payload"]["format"]["properties"]["answer"]
    expected = copy.deepcopy(old["payload"]["format"]["properties"]["answer"]["anyOf"][0])
    expected["properties"]["result"] = {"enum": [choice["result"]]}
    assert expected == form["anyOf"][0] and not probe.local_calls.matches({**choice, "result": "0"}, form)
    assert probe.local_calls.matches(choice, form) and probe.local_calls.matches({"outcome": "abstain", "reason": "Undecided."}, form)
    assert not probe.local_calls.matches(KEEP, form)


def test_guard_warrants_replay_requires_the_recorded_reading(monkeypatch):
    read = probe.historical._archive_members
    def changed(folder, sha, *names):
        data = read(folder, sha, *names)
        if sha == probe.DISCREPANCY_ARCHIVE:
            data[-1]["assessment"]["reading"] = "another"
        return data
    monkeypatch.setattr(probe.historical, "_archive_members", changed)
    with pytest.raises(ValueError, match="guard_warrants_changed"):
        probe.prepare(repair_guard_warrants=True)


@pytest.mark.parametrize("disposition", ["checked", "missing_order", "same_guard_failure", "abstain"])
def test_guard_reply_runs_the_same_40_cases_only_after_reader_admission(tmp_path, monkeypatch, disposition):
    frame, previous, _, request = probe.prepare(repair_guard_warrants=True)
    choice = copy.deepcopy(previous["value"])
    if disposition in ("checked", "missing_order"):
        guards = _span_formula(frame)["refuse_when"]
        choice["refuse_when"] = guards if disposition == "checked" else guards[:-1]
    elif disposition == "abstain":
        choice = {"outcome": "abstain", "reason": "I cannot justify component access."}
    assert probe.local_calls.matches(choice, request["payload"]["format"]["properties"]["answer"])
    seen = []
    def reply(_url, payload, _timeout):
        seen.append(payload)
        assert payload == request["payload"]
        return _answer(choice)
    _script(monkeypatch, reply)
    run = tmp_path / "guards"
    result = probe.execute(run, "test", repair_guard_warrants=True)
    assert result["status"] == "completed", result
    assert result["model_calls"] == len(seen) == 1 and result["guard_selection"] == choice
    assert result["identity"]["call"].startswith(probe.GUARD_OPERATION + ":") and result["original_identity"] != result["identity"]
    assert result["repair_exposure"] == probe._request_exposure(request)
    if disposition in ("checked", "missing_order"):
        passed = 40 if disposition == "checked" else 37
        assert result["assessment"]["counts"] == {"passed": passed, "failed": 40 - passed, "unobserved": 0}
        assert result["lowered_selection"] == result["assessment"]["choice"]
    else:
        assert result["assessment"]["case_status"] == "unmeasured"
        assert result["assessment"]["readability"] == ("reader_refused" if disposition == "same_guard_failure" else "unmeasured")
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(run, resume=True) == result


def test_warrant_construction_rechecks_two_distinct_native_replies_and_the_same_formula(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Preflight sent inference"))
    monkeypatch.setattr(probe.accept_span, "cases", lambda: pytest.fail("Preflight accessed independent cases"))
    out = tmp_path / "repeat"
    assert probe.main(["--construct-guard-warrants", "--out", str(out)]) == 0
    report = json.loads((out / "probe.json").read_bytes())
    old, new = (json.loads((out / (k + ".request.json")).read_bytes()) for k in ("historical", "warrant-construction"))
    before, after = (probe.historical.earlier._question(r["payload"]) for r in (old, new))
    assert report["format"] == probe.WARRANT_FORMAT and report["model_calls"] == 0 and report["archive_sha256"] == probe.GUARD_ARCHIVE
    assert report["original_revision"] == probe.GUARD_REVISION and report["original_identity"]["call"] == probe.GUARD_CALL
    assert report["original_exposure"]["request_sha256"] == "45a9909b2d285de67a58605b4ca6074ce8107f8569a473a3d57022e2044adc2d"
    first, second = after["guard_findings"], after["repeated_guards"]
    assert first["origin"]["call"] == probe.DISCREPANCY_CALL and second["origin"]["call"] == probe.GUARD_CALL
    assert first["reply_sha256"] == probe.DISCREPANCY_RAW_SHA and second["reply_sha256"] == probe.GUARD_RAW_SHA
    assert first["origin"] != second["origin"] and first["reply_sha256"] != second["reply_sha256"]
    assert first["selection"] == second["selection"] and first["findings"] == second["findings"]
    assert report["guard_findings"] == first and report["repeated_guards"] == second
    assert {k: v for k, v in before.items() if k != "task"} == {k: v for k, v in after.items() if k not in ("task", "repeated_guards", "construction")}
    assert not probe.local_calls.matches(first["selection"], new["payload"]["format"]["properties"]["answer"])


def test_warrant_construction_rejects_a_stale_compiler_or_prior_reply_digest(monkeypatch):
    read = probe.historical._archive_members
    def changed(folder, sha, *names):
        data = read(folder, sha, *names)
        if sha == probe.GUARD_ARCHIVE:
            data[-1]["original_raw_sha256"] = probe.GUARD_RAW_SHA
        return data
    monkeypatch.setattr(probe.historical, "_archive_members", changed)
    with pytest.raises(ValueError, match="repeated_guard_warrants_changed"):
        probe.prepare(construct_guard_warrants=True)


@pytest.mark.parametrize("disposition", ["ordered", "no_comparison", "wrong_sign", "abstain"])
def test_warrant_construction_lowers_native_selection_and_scores_by_input_class(tmp_path, monkeypatch, disposition):
    frame, previous, _, request = probe.prepare(construct_guard_warrants=True)
    comparison = {"left": "integer(component(text, ':', 0))", "operator": ">", "right": "integer(component(text, ':', 1))"}
    if disposition == "wrong_sign":
        comparison["operator"] = "<"
    choice = {"outcome": "construct", "field_count": 2, "comparisons": [] if disposition == "no_comparison" else [comparison]}
    if disposition == "abstain":
        choice = {"outcome": "abstain", "reason": "I cannot choose the field count."}
    assert probe.local_calls.matches(choice, request["payload"]["format"]["properties"]["answer"])
    seen = []
    def respond(_url, payload, _timeout):
        seen.append(payload)
        assert payload == request["payload"]
        return _answer(choice)
    _script(monkeypatch, respond)
    out = tmp_path / "constructed"
    report = probe.execute(out, "test", construct_guard_warrants=True)
    assert report["status"] == "completed", report
    assert report["model_calls"] == len(seen) == 1 and report["construction_selection"] == choice
    assert report["identity"]["call"].startswith(probe.WARRANT_OPERATION + ":") and report["original_identity"] != report["identity"]
    assert report["repair_exposure"] == probe._request_exposure(request)
    assessment = report["assessment"]
    if disposition == "abstain":
        assert assessment["case_status"] == "unmeasured" and "lowered_selection" not in report
    else:
        from uroboros.harness import project_guard_construction

        formula = project_guard_construction.lower(frame["guard_construction"], choice)
        assert assessment["constructed_formula"] == formula and formula["result"] == previous["value"]["result"]
        assert report["lowered_selection"] == assessment["choice"] and assessment["case_status"] == "measured"
        failed = {"ordered": 0, "no_comparison": 3, "wrong_sign": 13}[disposition]
        assert assessment["counts"] == {"passed": 40 - failed, "failed": failed, "unobserved": 0}
        reversed_failures = 0 if disposition == "ordered" else 3
        assert assessment["classes"]["reversed"] == {"passed": 3 - reversed_failures, "failed": reversed_failures, "unobserved": 0}
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("Resume sent inference"))
    assert probe.execute(out, resume=True) == report
