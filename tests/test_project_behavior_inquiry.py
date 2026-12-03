"""Design experiments return checked Python observations to a fresh scoped decision."""

import copy
import hashlib
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_project_behavior_repair import BRIEF, HELPER, PUBLIC, _past
from uroboros.harness import (
    local_calls,
    project_behavior_inquiry,
    project_behavior_repair,
    project_translation,
)

FUNCTION = {"name": "total", "inputs": {"label": "str"}, "returns": "int"}
DEFINITION = 'def total(label: str) -> int:\n    if label == "":\n        raise ValueError("empty")\n    return len(label)'
EXPERIMENT = {"outcome": "experiment", "definition": DEFINITION, "calls": ['total("x")', 'total("")']}


def _prompt(row):
    return json.loads(row["request"]["payload"]["messages"][0]["content"])


def _run(tmp_path, *choices, budget=1, reconsider=False):
    _, summary = _past(tmp_path)
    folder = tmp_path / "retry"
    folder.mkdir()
    options = {"reconsider_objection": True} if reconsider else {}
    return project_translation.translate(BRIEF, folder, MODEL, [summary], _chat(HELPER, *choices), design_inquiry_budget=budget, **options)


def test_model_authors_experiment_then_revises_under_same_scope_and_independent_review(tmp_path):
    result = _run(tmp_path, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE)
    assert result["code"] == "project:ready", result["residuals"]
    _, attempt, resolution, review, *_ = result["calls"]
    assert attempt["operation"] == resolution["operation"] == "project_behavior_revision"
    assert attempt["function"] == resolution["function"] == "total"
    assert review["operation"] == "project_translation_review"
    assert attempt["identity"] != resolution["identity"]
    assert _prompt(attempt)["python_experiment"]["header"] == DEFINITION.splitlines()[0]
    recorded, = result["behavior_revision"]["inquiries"]
    assert json.loads((tmp_path / "retry/behavior-inquiries.json").read_text()) == [recorded]
    assert recorded["basis"] == result["behavior_revision"]["basis"]
    assert recorded["origin"] == attempt["identity"] and recorded["definition"] == DEFINITION
    assert recorded["runtime"]["policy"] and recorded["runtime"]["observer_sha256"]
    good, bad = recorded["observations"]
    assert good["source"] == DEFINITION + '\nresult = total("x")'
    assert good["observation"] == {"status": "returned", "value": {"type": "int", "value": "1"}}
    assert bad["source"] == DEFINITION + '\nresult = total("")'
    assert bad["observation"]["status"] == "raised" and bad["observation"]["exception"]["type"] == "ValueError"
    first, second = _prompt(attempt), _prompt(resolution)
    first.pop("python_experiment")
    seen = second.pop("python_observations")
    assert seen["observations"] == [{key: row[key] for key in ("call", "observation")} for row in (good, bad)]
    assert first == second
    assert not local_calls.matches({"answer": EXPERIMENT}, resolution["request"]["payload"]["format"])
    assert _prompt(review)["rendered_functions"] == result["spec"]["functions"]
    # The experiment would raise on the empty input. The actual selected design
    # delegates a character count, so its confirmed contract requires zero.
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    direct = _run(baseline, PUBLIC, AGREE, AGREE, AGREE, budget=0)
    assert direct["code"] == "project:ready" and result["spec"] == direct["spec"]
    assert "python_experiment" not in _prompt(direct["calls"][1]) and "inquiries" not in direct["behavior_revision"]


@pytest.mark.parametrize("change", [
    {"definition": "module.py"}, {"definition": DEFINITION.replace("str", "int", 1)}, {"calls": []},
    {"calls": ['total("x")'] * 3}, {"calls": ["other(1)"]}, {"calls": None},
])
def test_decode_form_refuses_wrong_declaration_and_unbounded_calls(change):
    assert not local_calls.matches({**EXPERIMENT, **change}, project_behavior_inquiry.offer(FUNCTION)["form"])


@pytest.mark.parametrize(("definition", "call", "status", "code"), [
    (DEFINITION, "total(other())", "refused", "inquiry_schema:call_not_literal"),
    (DEFINITION + "\nvalue = 1", 'total("x")', "refused", "inquiry_schema:definition_shape"),
    ('def total(label: str) -> int:\n    return label.upper()', 'total("x")', "refused", "inquiry:call_not_allowed"),
    ('def total(label: str) -> int:\n    if', 'total("x")', "compile_error", None),
])
def test_refusals_and_compiler_diagnostics_reach_next_decision_without_adoption(tmp_path, definition, call, status, code):
    attempt = {"outcome": "experiment", "definition": definition, "calls": [call]}
    result = _run(tmp_path, attempt, {"outcome": "abstain", "reason": "Question remains."})
    assert result["code"] == "project:behavior_revision_abstained"
    observation = _prompt(result["calls"][-1])["python_observations"]["observations"][0]["observation"]
    assert observation["status"] == status and observation.get("code") == code
    assert "contract" not in result["artifacts"]


def test_exact_budget_reserves_each_remaining_design_decision(monkeypatch, tmp_path):
    monkeypatch.setattr(project_behavior_repair, "MAX_REVISION_CALLS", 2)
    result = _run(tmp_path, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE)
    assert result["code"] == "project:ready"
    counter = result["behavior_revision"]
    assert counter["decision_budget"] == 2 and counter["inquiry_budget"] == 1 and counter["call_budget"] == 3
    assert [call["function"] for call in result["calls"][:3]] == ["character_count", "total", "total"]


def test_second_experiment_at_same_target_and_reused_call_identity_fail_closed(monkeypatch, tmp_path):
    repeat = _run(tmp_path, EXPERIMENT, EXPERIMENT)
    assert repeat["code"] == "build:call:schema_violation"
    assert len(repeat["behavior_revision"]["inquiries"]) == 1
    identities = []
    actual = local_calls.ask

    def recycled(model_key, prompt, form, operation, **kwargs):
        call = actual(model_key, prompt, form, operation, **kwargs)
        if call.get("value") == EXPERIMENT:
            identities.append(call["identity"])
        elif call.get("value") == PUBLIC and identities:
            call["identity"] = copy.deepcopy(identities[0])
        return call

    monkeypatch.setattr(local_calls, "ask", recycled)
    other = tmp_path / "reused"
    other.mkdir()
    reused = _run(other, EXPERIMENT, PUBLIC)
    assert reused["code"] == "project:behavior_revision_reused_identity"
    assert reused["calls"][-1]["function"] == "total" and "contract" not in reused["artifacts"]


STOP = {"outcome": "abstain", "reason": "I think the callable is responsible for process I/O."}


def test_exact_objection_can_trigger_one_experiment_then_an_ordinary_replacement(tmp_path):
    result = _run(tmp_path, STOP, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE, reconsider=True)
    assert result["code"] == "project:ready", result["residuals"]
    _, first, trial, decision, review, *_ = result["calls"]
    assert trial["operation"] == "project_behavior_objection" and review["operation"] == "project_translation_review"
    f, q, answer = _prompt(first), _prompt(trial), _prompt(decision)
    raw = first["records"]["records"][0]["content"]
    assert q["objection"] == {"origin": first["identity"], "selection": STOP, "reply_sha256": hashlib.sha256(raw.encode()).hexdigest()}
    assert q["basis"] == result["behavior_revision"]["basis"]
    assert q["roles"]["standing"] == q["standing"] == "reviewed"
    assert q["roles"]["owners"] == {"character_count": "field_math", "total": "field_command"}
    assert q["roles"]["target_role"] == "public_callable"
    assert q["roles"]["public_interface"]["on_invalid_arity_or_ValueError"] == {"stdout": "", "stderr": "Bad request\n", "exit": 5}
    assert f["function"] == q["function"] == answer["function"]
    assert answer["objection"] == q["objection"] and answer["roles"] == q["roles"]
    assert answer["python_observations"]["origin"] == trial["identity"]
    assert [row["observation"]["status"] for row in answer["python_observations"]["observations"]] == ["returned", "raised"]
    assert {row["operation"] for row in result["calls"]} >= {"build_confirm", "project_translation_review"}
    record, = json.loads((tmp_path / "retry/behavior-objections.json").read_text())
    assert record["objection"] == q["objection"] and record["review"]["selection"] == EXPERIMENT
    assert result["behavior_revision"]["construction_budget"] == result["behavior_revision"]["formula_budget"] == 1
    assert result["behavior_revision"]["operand_budget"] == 1
    assert result["behavior_revision"]["call_budget"] == 11


@pytest.mark.parametrize("outcome", ["abstain", "redesign"])
def test_upholding_preserves_the_original_disposition_and_its_author(tmp_path, outcome):
    original = {**STOP, "outcome": outcome}
    answer = {"outcome": "uphold", "reason": "An open question about the brief remains."}
    later = [STOP] if outcome == "redesign" else []
    result = _run(tmp_path, original, answer, *later, reconsider=True)
    assert result["behavior_revision"]["decision"] == outcome and result["behavior_revision"]["reason"] == STOP["reason"]
    _, first, objection, *next_calls = result["calls"]
    assert objection["operation"] == "project_behavior_objection" and "inquiries" not in result["behavior_revision"]
    assert result["behavior_revision"]["objections"][0]["review"]["origin"] == objection["identity"]
    if outcome == "redesign":
        next_question = _prompt(next_calls[0])["behavior_redesign"]
        assert next_question["requested_by"] == first["identity"] and next_question["reason"] == original["reason"]
    else:
        assert result["code"] == "project:behavior_revision_abstained" and not next_calls


def test_role_facts_alone_can_reopen_the_same_decision_without_running_python(tmp_path):
    answer = {"outcome": "reconsider", "reason": "The command owns stderr and the exit status."}
    result = _run(tmp_path, STOP, answer, PUBLIC, AGREE, AGREE, AGREE, reconsider=True)
    assert result["code"] == "project:ready" and "inquiries" not in result["behavior_revision"]
    _, original, review, revised, *later = result["calls"]
    question = _prompt(revised)
    assert "python_observations" not in question
    assert question["objection_review"] == {"origin": review["identity"], "selection": answer}
    assert question["roles"] == _prompt(review)["roles"]
    assert question["objection"]["origin"] == original["identity"]
    assert question["objection"] == _prompt(review)["objection"]
    assert [row["operation"] for row in later] == ["project_translation_review", "build_confirm", "build_confirm"]


@pytest.mark.parametrize("budget", [0, 1])
def test_faults_and_used_opportunities_cannot_open_another_objection(tmp_path, budget):
    if budget:
        choices = [EXPERIMENT, STOP]
    else:
        choices = [STOP]
    result = _run(tmp_path, *choices, budget=budget, reconsider=True)
    assert result["code"] == "project:behavior_revision_abstained"
    assert not any(row["operation"] == "project_behavior_objection" for row in result["calls"])
    assert len(result["behavior_revision"].get("inquiries", [])) == budget
    another = tmp_path / "machine_fault"
    another.mkdir()
    fault = _run(another, None, budget=budget, reconsider=True)
    assert fault["code"].startswith("build:call:") and "objections" not in fault["behavior_revision"]


UNSUPPORTED: dict = {**EXPERIMENT, "definition": 'def total(label: str) -> int:\n    try:\n        return len(label.split(":"))\n    except ValueError:\n        return 0'}


def test_static_body_refusal_can_be_revised_with_real_observations_on_the_same_scope(tmp_path):
    result = _run(tmp_path, STOP, UNSUPPORTED, EXPERIMENT, PUBLIC, AGREE, AGREE, AGREE, reconsider=True, budget=2)
    assert result["code"] == "project:ready", result["residuals"]
    _, original, first_trial, retry, final, independent, *_ = result["calls"]
    assert retry["function"] == final["function"] == "total" and independent["operation"] == "project_translation_review"
    ask = _prompt(retry)
    assert ask["python_experiment"] == _prompt(first_trial)["python_experiment"]
    assert ask["python_experiment"]["header"] == DEFINITION.splitlines()[0]
    assert "exactly one top-level definition" in ask["python_experiment"]["task"]
    assert "len" in ask["python_experiment"]["builtins"]
    assert "minimal executable example that tests just that claim" in ask["task"]
    assert "simplify the application and choose your own literal inputs" in ask["task"]
    assert "If the current evidence suffices, make an ordinary scoped design choice" in ask["task"]
    assert ask["task"] != _prompt(original)["task"] == _prompt(final)["task"]
    revision = ask["experiment_revision"]
    assert revision["exclusion"] == "definition" and revision["definition_sha256"] == hashlib.sha256(UNSUPPORTED["definition"].encode()).hexdigest()
    assert revision["terminal_trivia"] == "ascii_space_tab_cr_lf"
    assert revision["origin"] == first_trial["identity"] and ask["objection"]["origin"] == original["identity"]
    assert ask["python_observations"]["definition"] == UNSUPPORTED["definition"]
    assert [row["call"] for row in revision["diagnostics"]] == UNSUPPORTED["calls"]
    assert len(revision["policies"]) == 1
    assert all(item["policy_index"] == 0 and item["source_sha256"] for item in revision["diagnostics"])
    assert {row["node_type"] for row in revision["policies"][0]["diagnostics"]} >= {"Try", "ExceptHandler", "Attribute"}
    assert "inquiry:syntax_not_allowed:Try" in revision["rules"]
    form = retry["request"]["payload"]["format"]["properties"]["answer"]
    assert not local_calls.matches({**UNSUPPORTED, "calls": ['total("new input")']}, form)
    for suffix in (" ", "\t", "\r", "\n", "\r\n", "\n \t\r"):
        assert not local_calls.matches({**UNSUPPORTED, "definition": UNSUPPORTED["definition"] + suffix}, form)
    changed_body = UNSUPPORTED["definition"].replace("return 0", "return 1")
    assert local_calls.matches({**UNSUPPORTED, "definition": changed_body}, form)
    assert local_calls.matches(EXPERIMENT, form) and local_calls.matches(PUBLIC, form) and local_calls.matches(STOP, form)
    previous, current = result["behavior_revision"]["inquiries"]
    assert current["revision_of"] == previous["origin"] and retry["identity"] == current["origin"]
    assert [row["observation"]["status"] for row in current["observations"]] == ["returned", "raised"]
    assert _prompt(final)["prior_python_observations"] == ask["python_observations"]
    assert _prompt(final)["python_observations"]["origin"] == retry["identity"]
    assert _prompt(final)["experiment_revision"] == revision and "task" not in revision
    assert "python_experiment" not in _prompt(final)
    assert not local_calls.matches(EXPERIMENT, final["request"]["payload"]["format"]["properties"]["answer"])


def test_call_specific_refusal_preserves_the_same_definition_on_a_new_literal_call(tmp_path):
    bad_calls = {**EXPERIMENT, "calls": ["total(unknown())"]}
    result = _run(tmp_path, bad_calls, EXPERIMENT, STOP, budget=2)
    assert result["code"] == "project:behavior_revision_abstained", result["residuals"]
    _, _, retry, final = result["calls"]
    form = retry["request"]["payload"]["format"]["properties"]["answer"]
    assert _prompt(retry)["experiment_revision"]["exclusion"] == "definition_and_calls"
    assert "terminal_trivia" not in _prompt(retry)["experiment_revision"]
    assert not local_calls.matches(bad_calls, form)
    assert local_calls.matches({**bad_calls, "definition": DEFINITION + "\n"}, form)
    assert local_calls.matches(EXPERIMENT, form)
    assert local_calls.matches({**bad_calls, "definition": 'def total(label: str) -> int:\n    return 0'}, form)
    assert _prompt(final)["python_observations"]["observations"][0]["observation"]["status"] == "returned"


def test_refused_body_with_terminal_trivia_is_excluded_from_its_complete_stem():
    experiment = project_behavior_inquiry.offer(FUNCTION)
    attempt = {**UNSUPPORTED, "definition": UNSUPPORTED["definition"] + "\r\n\t"}
    observed = project_behavior_inquiry.observe(experiment, attempt, "basis", "author")
    retry = project_behavior_inquiry.retry(experiment, observed, {"transcript": "local", "episode": 0})
    assert retry["context"]["terminal_trivia"] == "ascii_space_tab_cr_lf"
    assert not local_calls.matches(UNSUPPORTED, retry["forms"][0])
    assert not local_calls.matches({**UNSUPPORTED, "definition": UNSUPPORTED["definition"] + "\n"}, retry["forms"][0])
    assert local_calls.matches(EXPERIMENT, retry["forms"][0])


@pytest.mark.parametrize("failure", ["final_comment", "body_recheck", "grammar_budget"])
def test_no_terminal_proof_or_budget_preserves_the_exact_exclusion(monkeypatch, failure):
    experiment = project_behavior_inquiry.offer(FUNCTION)
    body = UNSUPPORTED["definition"] + ("  # comment" if failure == "final_comment" else "")
    attempt = {**UNSUPPORTED, "definition": body + "\n"}
    observed = project_behavior_inquiry.observe(experiment, attempt, "basis", "author")
    if failure == "body_recheck":
        check = project_behavior_inquiry._body_refusal
        monkeypatch.setattr(project_behavior_inquiry, "_body_refusal", lambda frame, value: None if value == body else check(frame, value))
    if failure == "grammar_budget":
        exact = project_behavior_inquiry._form(experiment["frame"], excluded_definitions=(attempt["definition"],))
        exact_bytes = len(json.dumps(exact, ensure_ascii=False, separators=(",", ":")).encode())
        monkeypatch.setattr(project_behavior_inquiry.inquiry_schema, "MAX_SCHEMA_BYTES", exact_bytes)
    retry = project_behavior_inquiry.retry(experiment, observed, {"transcript": "local", "episode": 0})
    assert retry["context"]["exclusion"] == "definition" and "terminal_trivia" not in retry["context"]
    assert not local_calls.matches(attempt, retry["forms"][0])
    assert local_calls.matches({**attempt, "definition": body}, retry["forms"][0])


@pytest.mark.parametrize("attempt", [
    {**EXPERIMENT, "definition": 'def total(label: str) -> int:\n    return "a" * 100000'},
    {**EXPERIMENT, "calls": ['total("x")', "total(unknown())"]},
    {**EXPERIMENT, "definition": 'def total(label: str) -> int:\n    if'},
])
def test_runtime_limits_partial_observations_and_compile_errors_do_not_authorize_static_pruning(tmp_path, attempt):
    result = _run(tmp_path, attempt, STOP, budget=2)
    assert "refusal_revision" not in result["behavior_revision"]
    assert result["code"] == "project:behavior_revision_abstained"
    assert "experiment_revision" not in _prompt(result["calls"][-1])
    assert _prompt(result["calls"][-1])["task"] == _prompt(result["calls"][-2])["task"]


def test_second_static_refusal_terminates_experiment_budget(tmp_path):
    second = {**EXPERIMENT, "definition": 'def total(label: str) -> int:\n    return len(label.upper())'}
    result = _run(tmp_path, STOP, UNSUPPORTED, second, STOP, budget=2, reconsider=True)
    assert result["code"] == "project:behavior_revision_abstained"
    assert len(result["behavior_revision"]["inquiries"]) == 2
    assert "experiment_revision" in _prompt(result["calls"][-1])
    assert "task" not in _prompt(result["calls"][-1])["experiment_revision"]
    assert "python_experiment" not in _prompt(result["calls"][-1])
    form = result["calls"][-1]["request"]["payload"]["format"]["properties"]["answer"]
    assert not local_calls.matches(EXPERIMENT, form) and local_calls.matches(STOP, form)
    assert result["behavior_revision"]["call_budget"] == 12


def test_retry_without_an_encodable_experiment_keeps_the_scoped_design_task(tmp_path, monkeypatch):
    ordinary_form = project_behavior_inquiry._form

    def bounded_form(frame, **limits):
        if limits.get("excluded_definitions"):
            raise ValueError("inquiry_schema:exclusion_too_large")
        return ordinary_form(frame, **limits)

    monkeypatch.setattr(project_behavior_inquiry, "_form", bounded_form)
    result = _run(tmp_path, UNSUPPORTED, STOP, budget=2)
    _, trial, decision = result["calls"]
    assert result["code"] == "project:behavior_revision_abstained"
    assert _prompt(decision)["experiment_revision"]["exclusion"] == "unavailable"
    assert "python_experiment" not in _prompt(decision)
    assert _prompt(decision)["task"] == _prompt(trial)["task"]
    assert not local_calls.matches(EXPERIMENT, decision["request"]["payload"]["format"]["properties"]["answer"])


def test_structured_retry_runs_only_the_chosen_branches_under_the_original_header(tmp_path):
    selection = {"outcome": "branch_experiment", "test": {"parameter": "label", "operator": "==", "literal": ""},
                 "when_true": {"kind": "raise", "message": "empty"},
                 "when_false": {"kind": "return", "value": 12}, "calls": ['total("")', 'total("xy")']}
    result = _run(tmp_path, STOP, UNSUPPORTED, selection, PUBLIC, AGREE, AGREE, AGREE, reconsider=True, budget=2)
    assert result["code"] == "project:ready", result["residuals"]
    first, checked = result["behavior_revision"]["inquiries"]
    assert checked["branch_selection"] == selection and checked["revision_of"] == first["origin"]
    assert len(checked["branch_renderer_sha256"]) == 64
    retry, final = result["calls"][3:5]
    assert checked["origin"] == retry["identity"] and retry["value"] == selection
    assert "branch_experiment" in _prompt(retry)
    assert "branch_experiment" not in _prompt(final)
    received = _prompt(final)["python_observations"]
    assert received["definition"] == checked["definition"] and received["origin"] == retry["identity"]
    assert [row["observation"] for row in received["observations"]] == [
        {"status": "raised", "exception": {"type": "ValueError", "message": "empty"}},
        {"status": "returned", "value": {"type": "int", "value": "12"}},
    ]
    assert not local_calls.matches(selection, final["request"]["payload"]["format"]["properties"]["answer"])
    assert result["behavior_revision"]["inquiry_budget"] == 2
