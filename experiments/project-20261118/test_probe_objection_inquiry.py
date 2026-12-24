"""Verify the boundary between the one archived parser decision and live inquiry."""

import hashlib
import json

import probe_objection_inquiry as probe
import pytest

from uroboros.harness import project_behavior_inquiry


@pytest.fixture
def archived_exact_exclusion(monkeypatch):
    """Runs 145 and 147 excluded the exact definition, including its spelling.

    Use the production exact-only fallback for those recorded comparisons.
    Their assertions bind the generated requests to the archived native form.
    """
    monkeypatch.setattr(project_behavior_inquiry, "_terminal_form", lambda *_: None)
    # The original retry offered raw source only. Keep its recorded native form exact.
    monkeypatch.setattr(probe.project_branch_experiment, "offer", lambda *_: None)


@pytest.mark.parametrize(("archive", "error"), [
    (None, "objection_probe:paired_comparator_changed"),
    (probe.PAIRED_147, "objection_probe:followup_unreachable"),
])
def test_current_policy_refuses_changed_historical_comparison(tmp_path, monkeypatch, archive, error):
    if probe.detective.sandbox_state() != "sandboxed":
        pytest.skip("paired specimen requires kernel sandbox")
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("ineligible comparison sent inference"))
    report = probe.execute(tmp_path / "changed", retry_refusal=True, paired_python=True, carry_paired_from=archive)
    assert report["status"] == "instrument_error" and report["error"] == error
    assert report["model_calls"] == 0


def test_preparation_replays_actual_historical_wire_and_no_inference(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("offline preparation reached inference"))
    out = tmp_path / "prepare"
    assert probe.main(["--out", str(out)]) == 0
    result = json.loads((out / "probe.json").read_bytes())
    assert result["status"] == "prepared" and result["model_calls"] == 0
    assert result["request_sha256"] == "31f2b060a725d166bbaf8c4d7c6a367684d093570cc0672ebd79ee2d77683aeb"
    stored = json.loads((out / "historical.json").read_bytes())
    [replayed] = json.loads((out / "offline-prefix/calls.json").read_bytes())
    assert replayed["historical_replay"]["live"] is False
    assert all(replayed[k] == stored[k] for k in ("request", "records", "value", "identity"))
    assert result["historical"]["raw_content_sha256"] == hashlib.sha256(stored["records"]["records"][0]["content"].encode()).hexdigest()
    first = probe.earlier._question(json.loads((out / "first-live.request.json").read_bytes())["payload"])
    assert first["objection"]["origin"] == stored["identity"] and first["objection"]["selection"] == stored["value"]
    assert first["function"] == result["frame"] and first["standing"] == result["standing"]
    assert not list(out.rglob("call_*.json"))


def _script(monkeypatch, choose):
    served = probe.earlier._archive()["served"]
    monkeypatch.setattr(probe.campaign, "basis", lambda _: {"revision": "test", "model": served})
    monkeypatch.setattr(probe.helper, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)

    def respond(_url, payload, _timeout):
        choice = choose(probe.earlier._question(payload))
        return {"message": {"content": json.dumps({"answer": choice})}, "done_reason": "stop", "prompt_eval_count": 4, "eval_count": 1}

    monkeypatch.setattr(probe.model, "_post", respond)


def test_scripted_experiment_observations_revision_and_actual_next_target(tmp_path, monkeypatch):
    visited = []

    def choose(prompt):
        visited.append(prompt.get("function", {}).get("name"))
        if len(visited) == 1:
            assert prompt["objection"]["selection"]["outcome"] == "redesign"
            return {"outcome": "experiment", "definition": 'def parse_span(text: str) -> int:\n    if text == "x":\n        raise ValueError("invalid")\n    return 7',
                    "calls": ['parse_span("ok")', 'parse_span("x")']}
        if len(visited) == 2:
            assert prompt["objection"]["selection"]["outcome"] == "redesign"
            rows = prompt["python_observations"]["observations"]
            assert [i["observation"]["status"] for i in rows] == ["returned", "raised"]
            return {"outcome": "replace", "behavior": {"kind": "delegate", "helper": "validate_format", "parameter": "text", "exception": "ValueError"}}
        return {"outcome": "abstain", "reason": "End this scripted continuation."}

    _script(monkeypatch, choose)
    result = probe.execute(tmp_path / "trial", "test")
    assert result["status"] == "completed" and result["model_calls"] == 3
    assert result["cost_by_live_call"] == [{"prompt_eval_count": 4, "eval_count": 1}] * 3
    assert visited == ["parse_span", "parse_span", "validate_format"]
    assert result["objection_decision"]["selection"]["outcome"] == "experiment"
    assert result["observed_value_error"] and result["observed_int"] and result["feedback_in_followup"]
    assert result["withdrawal"]["evidence_route"] == "python_demonstrated_return_and_raise"
    assert result["withdrawal"]["disposition"] == "changed_to_replacement"
    assert [r["selection"]["outcome"] for r in result["parser_decisions"]] == ["replace"]
    assert "final_construction" not in result
    assert result["code"] == "project:behavior_revision_abstained" and not result["contract_ready"]


def test_scripted_uphold_preserves_replayed_redesign_and_zero_observations(tmp_path, monkeypatch):
    requests = []

    def choose(prompt):
        requests.append(prompt)
        if len(requests) == 1:
            return {"outcome": "uphold", "reason": "Keep the original redesign."}
        return {"outcome": "abstain", "reason": "End scripted redesign."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "uphold", "test")
    assert report["status"] == "completed" and report["model_calls"] == 2
    assert requests[1]["behavior_redesign"]["reason"] == report["historical"]["selection"]["reason"]
    assert report["objection_decision"]["selection"]["outcome"] == "uphold"
    assert report["withdrawal"]["disposition"] == "upheld_original"
    assert report["code"] == "project:translation_abstained"
    assert not report["inquiries"] and not report["observed_int"] and not report["observed_value_error"]


def test_scripted_role_only_reconsideration_has_an_independent_final_selection(tmp_path, monkeypatch):
    replies = iter(("reconsider", "replace", "abstain"))

    def choose(prompt):
        action = next(replies)
        if action == "reconsider":
            return {"outcome": action, "reason": "The command reports errors on stderr; the callable can raise."}
        if action == "replace":
            assert prompt["objection_review"]["selection"]["outcome"] == "reconsider" and "python_observations" not in prompt
            return {"outcome": action, "behavior": {"kind": "delegate", "helper": "validate_format", "parameter": "text", "exception": "ValueError"}}
        return {"outcome": action, "reason": "End the scripted check."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "roles", "test")
    assert report["model_calls"] == 3 and report["status"] == "completed"
    assert report["withdrawal"]["disposition"] == "changed_to_replacement"
    assert report["withdrawal"]["evidence_route"] == "role_facts_without_execution"
    assert not (report["observed_int"] or report["observed_value_error"] or report["inquiries"])


def test_refused_python_is_counted_separately_from_evidence_for_the_objection(tmp_path, monkeypatch):
    replies = iter(("experiment", "abstain"))

    def choose(prompt):
        if next(replies) == "experiment":
            return {"outcome": "experiment", "definition": 'def parse_span(text: str) -> int:\n    return text.count(":")', "calls": ['parse_span("1:3")']}
        assert prompt["python_observations"]["observations"][0]["observation"]["status"] == "refused"
        return {"outcome": "abstain", "reason": "Python returned no value."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "refused", "test")
    assert report["model_calls"] == 2 and report["status"] == "completed"
    assert report["withdrawal"]["evidence_route"] == "python_without_runtime_observation"
    assert report["withdrawal"]["disposition"] == "abstain" and not report["observed_value_error"]


def test_basis_mismatch_is_zero_calls(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.helper, "_clean", lambda: False)
    monkeypatch.setattr(probe.campaign, "basis", lambda _: {"revision": "wrong"})
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("basis failure reached inference"))
    report = probe.execute(tmp_path / "wrong", "pinned")
    assert report["status"] == "instrument_error" and report["error"] == "objection_probe:live_basis_changed"
    assert report["model_calls"] == 0


def test_retry_starts_after_both_exact_replayed_refusals(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("replay used inference"))
    out = tmp_path / "retry"
    assert probe.main(["--retry-refusal", "--out", str(out)]) == 0
    result = json.loads((out / "probe.json").read_bytes())
    assert result["model_calls"] == 0 and result["baseline"]["withdrawal"]["final_scoped_choice"] == "redesign"
    held = json.loads((out / "historical-trial.json").read_bytes())
    _, second = json.loads((out / "offline-prefix/calls.json").read_bytes())
    assert second["identity"] == held["row"]["identity"] and second["request"] == held["row"]["request"]
    assert second["historical_replay"]["archive_sha256"] == probe.TRIAL_SHA
    wire = json.loads((out / "first-live.request.json").read_bytes())
    question = probe.earlier._question(wire["payload"])
    assert question["experiment_revision"]["definition_sha256"] == result["refused_definition_sha256"]
    assert [r["call"] for r in question["python_observations"]["observations"]] == ["parse_span('1:3')", "parse_span('3:1')"]
    assert not probe.local_calls.matches(second["value"], wire["payload"]["format"]["properties"]["answer"])
    assert result["retry_context"]["num_ctx"] == wire["payload"]["options"]["num_ctx"]
    assert not list(out.rglob("call_*.json"))


def test_scripted_retry_after_refusal_observes_two_paths_from_same_new_definition(tmp_path, monkeypatch):
    answers = iter(("experiment", "replace", "abstain"))

    def choose(prompt):
        action = next(answers)
        if action == "experiment":
            assert prompt["experiment_revision"]["exclusion"] == "definition"
            return {"outcome": action, "definition": 'def parse_span(text: str) -> int:\n    if not text:\n        raise ValueError("empty")\n    return 1',
                    "calls": ['parse_span("a")', 'parse_span("")']}
        if action == "replace":
            assert prompt["prior_python_observations"]["observations"][0]["observation"]["status"] == "refused"
            assert [r["observation"]["status"] for r in prompt["python_observations"]["observations"]] == ["returned", "raised"]
            return {"outcome": action, "behavior": {"kind": "delegate", "helper": "validate_format", "parameter": "text", "exception": "ValueError"}}
        return {"outcome": action, "reason": "End scripted continuation."}

    _script(monkeypatch, choose)
    result = probe.execute(tmp_path / "retry-live", "test", retry_refusal=True)
    assert result["status"] == "completed" and result["model_calls"] == 3
    assert result["retry"]["new_source_bytes"] < result["retry"]["prior_source_bytes"]
    assert result["retry"]["revised_calls"] != result["retry"]["prior_calls"]
    assert result["withdrawal"]["evidence_route"] == "python_demonstrated_return_and_raise"
    assert result["withdrawal"]["disposition"] == "changed_to_replacement" and result["later_calls"][0]["function"] == "validate_format"
    assert result["cost_by_live_call"] == [{"prompt_eval_count": 4, "eval_count": 1}] * 3


def test_construction_abstention_supersedes_the_initial_retry_redesign(tmp_path, monkeypatch):
    answers = iter(("redesign", "abstain"))

    def choose(_prompt):
        return {"outcome": next(answers), "reason": "End scripted continuation."}

    _script(monkeypatch, choose)
    result = probe.execute(tmp_path / "declined", "test", retry_refusal=True)
    assert result["status"] == "completed" and result["model_calls"] == 2
    first, last = result["parser_decisions"]
    assert first["selection"]["outcome"] == "redesign" and first["identity"] != last["identity"]
    assert result["final_construction"] == {**last, "operation": "project_behavior_construction"}
    assert last["selection"] == {"outcome": "abstain", "reason": "End scripted continuation."}
    assert result["withdrawal"] == {"initial": "redesign", "evidence_route": "no_new_runtime_observation",
                                    "final_scoped_choice": "abstain", "disposition": "abstain"}
    assert result["later_calls"] == [] and result["code"] == "project:behavior_revision_abstained"


def test_scope_abstention_is_final_for_objection_withdrawal(tmp_path, monkeypatch):
    redesign = {"outcome": "redesign", "reason": "The behavior needs an explicit check."}
    stop = {"outcome": "abstain", "reason": "I cannot choose a signature."}
    answers = iter([redesign, {"outcome": "replace", "behavior": {"kind": "prose", "text": "It must validate the input."}},
                    {"outcome": "express", "refuse_when": ["text == 1"], "result": "0"}, redesign, stop])
    _script(monkeypatch, lambda _: next(answers))
    result = probe.execute(tmp_path / "scope-abstention", "test", retry_refusal=True)
    assert result["status"] == "completed" and result["model_calls"] == 5
    assert result["withdrawal"]["final_scoped_choice"] == result["withdrawal"]["disposition"] == "abstain"
    assert result["final_scope_decision"]["operation"] == "project_behavior_scope"
    assert result["final_scope_decision"]["selection"] == stop and "final_construction" not in result


def test_objection_experiment_keeps_its_evidence_when_later_construction_abstains(tmp_path, monkeypatch):
    experiment = {"outcome": "experiment", "definition": "def parse_span(text: str) -> int:\n    return 3",
                  "calls": ["parse_span('a')"]}
    replies = iter((experiment, {"outcome": "redesign", "reason": "Reconsider the declaration."},
                    {"outcome": "abstain", "reason": "No scoped construction."}))
    _script(monkeypatch, lambda _: next(replies))
    report = probe.execute(tmp_path / "objection-construction", "test")
    assert report["status"] == "completed" and report["model_calls"] == 3
    assert report["withdrawal"] == {"initial": "redesign", "objection_choice": "experiment",
                                    "evidence_route": "python_observed_other_or_partial_result",
                                    "final_scoped_choice": "abstain", "disposition": "abstain"}
    assert report["final_construction"]["identity"] == report["parser_decisions"][-1]["identity"]


def test_paired_cpython_replays_only_the_model_calls_and_changes_one_field(tmp_path, monkeypatch, archived_exact_exclusion):
    if probe.detective.sandbox_state() != "sandboxed":
        pytest.skip("paired specimen requires kernel sandbox")
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("preparation reached inference"))
    for name, switches in (("base", []), ("paired", ["--paired-python"])):
        assert probe.main(["--retry-refusal", *switches, "--out", str(tmp_path / name)]) == 0
    base, paired = (tmp_path / name for name in ("base", "paired"))
    before, after = (json.loads((p / "first-live.request.json").read_bytes()) for p in (base, paired))
    earlier, exposed = (probe.earlier._question(req["payload"]) for req in (before, after))
    facts = exposed.pop(probe.PAIRED_FIELD)
    assert facts == json.loads((paired / "probe.json").read_bytes())[probe.PAIRED_FIELD]
    assert [r["observation"]["status"] for r in exposed["python_observations"]["observations"]] == ["refused", "refused"]
    assert facts["origin"] == exposed["python_observations"]["origin"]
    assert facts["observations"][0]["observation"] == {"status": "returned", "value": {"type": "int", "value": "2"}}
    assert facts["observations"][1]["observation"] == {"status": "raised", "exception": {"type": "ValueError", "message": "invalid span"}}
    [_, model_experiment] = json.loads((paired / "offline-prefix/calls.json").read_bytes())
    assert (base / "offline-prefix/calls.json").read_bytes() == (paired / "offline-prefix/calls.json").read_bytes()
    receipt = json.loads((paired / "paired-cpython-receipt.json").read_bytes())
    assert receipt["exposure"] == facts and receipt["archive_sha256"] == probe.TRIAL_SHA
    assert facts["origin"] == model_experiment["identity"]
    assert [r["call"] for r in facts["observations"]] == model_experiment["value"]["calls"]
    assert receipt["definition_sha256"] == hashlib.sha256(model_experiment["value"]["definition"].encode()).hexdigest()
    assert receipt["runtime"]["sandbox"] == "sandboxed"
    assert earlier == exposed
    after["payload"]["messages"][0]["content"] = json.dumps(exposed, ensure_ascii=False)
    assert after == before and probe.helper._digest(before) == probe.BASE_145


@pytest.mark.parametrize("failure", ["specimen", "sandbox", "command"])
def test_paired_diagnostic_fails_before_running_an_unbound_or_uncontained_specimen(monkeypatch, failure):
    frozen = probe.earlier._archive()
    frozen["refused_trial"] = probe._trial_archive(frozen)
    if failure == "specimen":
        frozen["refused_trial"]["row"]["value"]["calls"][1] = "parse_span('4:8')"
    monkeypatch.setattr(probe.detective, "sandbox_state", lambda: "opted_out" if failure == "sandbox" else "sandboxed")
    monkeypatch.setattr(probe.detective, "sandboxed", lambda argv, _folder: argv)
    monkeypatch.setattr(probe.subprocess, "run", lambda *a, **kw: pytest.fail("unbound or uncontained worker ran"))
    code = "paired_specimen_changed" if failure == "specimen" else "paired_sandbox_unavailable"
    with pytest.raises(ValueError, match=code):
        probe._paired_python(frozen)


def test_paired_observation_and_following_transport_fault_have_separate_records(tmp_path, monkeypatch, archived_exact_exclusion):
    if probe.detective.sandbox_state() != "sandboxed":
        pytest.skip("paired specimen requires kernel sandbox")
    visited = []

    def choose(question):
        visited.append(probe.PAIRED_FIELD in question)
        if len(visited) == 1:
            return {"outcome": "redesign", "reason": "Changing this declaration still requires another design."}
        raise probe.model.TransportError("synthetic downstream transport fault")

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "paired", "test", retry_refusal=True, paired_python=True)
    assert visited == [True, False] and report["model_calls"] == 2
    assert report["status"] == "incomplete_transport" and report["cost_by_live_call"][-1] is None
    assert report["decision_after_paired_observations"]["selection"]["outcome"] == "redesign"
    assert report["decision_after_paired_observations"]["seat"] == "admitted"
    assert report["final_construction"]["seat"] == "failed" and report["final_construction"]["selection"] is None
    assert report["final_construction"]["identity"] != report["decision_after_paired_observations"]["origin"]
    assert report["withdrawal"]["final_scoped_choice"] is None and report["withdrawal"]["disposition"] == "no_final_selection"
    assert not report["observed_int"] and not report["observed_value_error"]


def test_paired_python_requires_the_recorded_refusal(tmp_path):
    result = probe.execute(tmp_path / "unbound", paired_python=True)
    assert result["model_calls"] == 0 and result["error"] == "objection_probe:paired_requires_retry"


def test_final_paired_decision_replays_the_actual_native_retry_and_two_refusals(tmp_path, monkeypatch, archived_exact_exclusion):
    if probe.detective.sandbox_state() != "sandboxed":
        pytest.skip("paired specimen requires kernel sandbox")
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("offline replay reached inference"))
    folder = tmp_path / "final"
    result = probe.execute(folder, retry_refusal=True, paired_python=True, carry_paired_from=probe.PAIRED_147)
    assert result["format"] == "uroboros.parser-final-paired-python/1" and result["status"] == "prepared" and result["model_calls"] == 0
    captured, original, final = probe._archive_members(probe.campaign.HERE / "results/local4b-parser-paired-python-01", probe.PAIRED_147,
                                                       "translation/calls.json", "wire/call_0000.json", "wire/call_0001.json")
    prefix = json.loads((folder / "offline-prefix/calls.json").read_bytes())
    assert len(prefix) == 3
    assert all(row[k] == actual[k] for row, actual in zip(prefix, captured[:3], strict=True)
               for k in ("request", "value", "records", "identity", "outcome"))
    assert prefix[-1]["request"]["payload"] == original["request"]
    assert prefix[-1]["records"]["records"][0]["content"] == original["raw_response"]["message"]["content"]
    assert prefix[-1]["historical_replay"] == {"archive_sha256": probe.PAIRED_147, "member": "translation/calls.json", "row": 2, "live": False}
    request = json.loads((folder / "first-live.request.json").read_bytes())
    prompt = probe.earlier._question(request["payload"])
    independent = prompt.pop(probe.PAIRED_FIELD)
    assert independent == probe.earlier._question(original["request"])[probe.PAIRED_FIELD] == result[probe.PAIRED_FIELD]
    assert [r["observation"]["status"] for r in independent["observations"]] == ["returned", "raised"]
    for key, row in zip(("prior_python_observations", "python_observations"), prefix[1:], strict=True):
        assert prompt[key]["origin"] == row["identity"]
        assert [r["observation"]["status"] for r in prompt[key]["observations"]] == ["refused", "refused"]
    request["payload"]["messages"][0]["content"] = json.dumps(prompt, ensure_ascii=False)
    assert request == {"payload": final["request"], "endpoint": final["endpoint"], "api": final["api"], "timeout_s": final["timeout_seconds"]}
    assert result["baseline_first_request_sha256"] == probe.helper._digest(request)


def test_final_mode_requires_exact_paired_archive_and_only_compares_its_specimen(tmp_path):
    for index, (paired, digest) in enumerate(((False, probe.PAIRED_147), (True, "0" * 64))):
        result = probe.execute(tmp_path / str(index), retry_refusal=True, paired_python=paired, carry_paired_from=digest)
        assert result["model_calls"] == 0 and result["error"] == "objection_probe:paired_archive_unregistered"
    original = {"definition": "def f(): return 1", "calls": ["f()"]}
    repeated = {**original, "definition": original["definition"] + "\n"}
    assert probe._same_specimen(original, repeated)
    assert not probe._same_specimen(original, {**repeated, "calls": ["f(1)"]})
    assert not probe._same_specimen(original, {**repeated, "definition": "def f(): return 2\n"})


def test_final_paired_measurement_reports_only_the_fresh_scoped_choice(tmp_path, monkeypatch, archived_exact_exclusion):
    if probe.detective.sandbox_state() != "sandboxed":
        pytest.skip("paired specimen requires kernel sandbox")
    def choose(prompt):
        assert prompt["python_observations"]["origin"] != prompt[probe.PAIRED_FIELD]["origin"]
        assert "prior_python_observations" in prompt
        return {"outcome": "abstain", "reason": "Stop this scripted final decision."}

    _script(monkeypatch, choose)
    report = probe.execute(tmp_path / "scripted", "test", retry_refusal=True, paired_python=True, carry_paired_from=probe.PAIRED_147)
    assert report["status"] == "completed" and report["model_calls"] == 1
    assert [r["selection"]["outcome"] for r in report["parser_decisions"]] == ["abstain"]
    assert report["decision_after_paired_observations"]["origin"] == report["parser_decisions"][0]["identity"]
    assert report["baseline_final_choice"]["outcome"] == "redesign"
    assert not report["observed_int"] and not report["observed_value_error"]

def test_native_branch_retry_reports_real_point_observations(tmp_path, monkeypatch):
    trial = {"outcome": "branch_experiment", "test": {"parameter": "text", "operator": "==", "literal": "a"},
             "when_true": {"kind": "return", "value": 9}, "when_false": {"kind": "raise", "message": "other"},
             "calls": ["parse_span('a')", "parse_span('b')"]}
    answers = iter((trial, {"outcome": "abstain", "reason": "End scripted design decision."}))
    _script(monkeypatch, lambda _: next(answers))
    result = probe.execute(tmp_path / "branch-retry", "test", retry_refusal=True)
    assert result["status"] == "completed" and result["model_calls"] == 2, result
    assert result["retry"]["selection"] == trial
    assert result["withdrawal"]["evidence_route"] == "python_demonstrated_return_and_raise"
    assert result["withdrawal"]["final_scoped_choice"] == "abstain"
    assert result["observed_int"] and result["observed_value_error"]
    assert result["inquiries"][-1]["branch_selection"] == trial
