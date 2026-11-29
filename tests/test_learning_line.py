"""Reusable distinctions reach real writer requests and production repair decisions.

The learner, scheduler, candidate observation, premise deciders, line and play
are real. Model transport and Detective certification are explicitly scripted;
these tests establish constraint transport, not live model or mutation ability.
"""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from tests.detective_replay import FakeChat
from tests.test_taste_run import source_contract
from uroboros.harness import (
    admission,
    build,
    contract,
    inquiry_schema,
    junction,
    learning,
    line,
    premises,
)

MODEL = contract.DEFAULT_MODEL
FUNCTION = "polarity"


def _unit():
    filled = source_contract()
    code, opened, _ = contract.reissue(filled, FUNCTION)
    assert code == "reissued"
    return filled, opened


def _reply(filled, value=None):
    node = filled["body"][0]
    return {"signature": deepcopy(node["signature"]), "code": deepcopy(node["code"]) if value is None else [
        {"_type": "Return", "value": {"_type": "Constant", "value": value}},
    ]}


def _write(path, value):
    path.write_text(json.dumps(value))
    return path


def _runner(calls):
    """Only the documented typed CLI decisions are simulated, never learner outcomes."""
    def run(argv):
        calls.append(argv)
        verb = argv[0]
        if verb == "regime":
            payload = {"decision": {"verb": verb, "code": "clean", "step": {"kind": "done"}}}
        elif verb == "audit":
            payload = {"decision": {"verb": verb, "code": "continue", "step": {"kind": "run", "argv": ["converge", argv[1]]}}}
        elif verb == "converge":
            payload = {"written_path": None, "decision": {"verb": verb, "code": "settled", "step": {"kind": "done"}, "final": f"FINAL {argv[1]}: COMPLETE in scripted regime"}}
        else:
            raise AssertionError(argv)
        return {"exit": 0, "payload": payload, "stdout": json.dumps(payload), "stderr": "", "ledger": {}}
    return run


@pytest.fixture
def retained(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    filled, opened = _unit()
    observed = learning.observe(opened, FUNCTION, _reply(filled, "negative"), "polarity(1, 'none')")
    assert observed["status"] == "observed", observed
    saved = learning.retain(learning.empty(), opened, FUNCTION, observed["record"], origin={"kind": "test_observation"})
    assert saved["status"] == "retained", saved
    return filled, opened, saved["memory"]


def test_restored_constraint_rejects_unseen_body_before_fill_or_detective(tmp_path, retained):
    filled, opened, memory = retained
    before = deepcopy(memory)
    calls = []
    out = tmp_path / "play"
    result = contract.play(_write(tmp_path / "source.json", opened), out, MODEL,
                           chat=FakeChat(json.dumps(_reply(filled, "unseen wrong value"))),
                           runner=_runner(calls), learning_memory=memory)
    assert result["outcome"] == "incomplete" and result["skipped"] == ["learning:contradicts@polarity"]
    assert not calls
    assert json.loads((out / "contract.json").read_text())["body"][0]["code"] is None
    checked = result["learning"]["checks"][FUNCTION]
    assert checked["status"] == "contradicts"
    assert any(item["record"]["observed"] == {"returns": "'unseen wrong value'"} for item in checked["checks"])
    assert memory == before
    logged = json.loads((out / "calls.jsonl").read_text())
    assert logged["learning"] == checked and logged["fill"] == "learning:contradicts"


def test_unresolved_observation_is_not_rejection_or_certification(tmp_path, retained, monkeypatch):
    filled, opened, memory = retained
    monkeypatch.setattr(learning, "observe", lambda *args, **kwargs: {"status": "unresolved", "code": "execution_unavailable"})
    def stopped(argv):
        return {"exit": 2, "payload": {"decision": {"verb": "regime", "code": "unavailable", "step": {"kind": "stop"}}}, "stdout": "", "stderr": "", "ledger": {}}
    result = contract.play(_write(tmp_path / "source.json", opened), tmp_path / "play", MODEL,
                           chat=FakeChat(json.dumps(_reply(filled))), runner=stopped, learning_memory=memory)
    assert result["learning"]["checks"][FUNCTION]["status"] == "unresolved"
    assert result["skipped"] == [] and result["done"] is False
    assert result["detective"]["setup"]["route"] == "handback"


@pytest.mark.parametrize("render", ["record", "prompt"])
def test_line_repairs_learned_contradiction_with_exact_witness_and_shared_memory(tmp_path, retained, monkeypatch, render):
    filled, opened, memory = retained
    path = _write(tmp_path / "memory.json", memory)
    out = tmp_path / "line"
    calls = []
    chat = FakeChat(json.dumps(_reply(filled, "another wrong value")), json.dumps(_reply(filled)))
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: {"outcome": "checked"})
    result = line.execute_line(_write(tmp_path / "source.json", opened), out, MODEL, "local", 2,
                               chat=chat, runner=_runner(calls), learning_memory_file=path, repair_render=render)
    assert result["outcome"] == "done", result
    assert [item["ending"] for item in result["rounds"]] == ["learning:contradicts"]
    assert chat.calls == 2
    history = json.loads((out / "repair-memory.json").read_text())[FUNCTION]
    [diagnosis] = history["records"].values()
    assert diagnosis["judgment"] == "code_wrong"
    assert diagnosis["learning_check"]["status"] == "contradicts"
    assert diagnosis["witnesses"][0]["observed"] == {"returns": "'another wrong value'"}
    assert diagnosis["witnesses"][0]["expected"] is not None
    logged = json.loads((out / "round_01/calls.jsonl").read_text())
    text = logged["request"]["messages"][0]["content"]
    context, end = json.JSONDecoder().raw_decode(text)
    assert context["learning"]["constraints"]
    assert "memory" not in context["learning"] and "checks" not in context["learning"]
    assert text.count(json.dumps(context["learning"]["guidance"], ensure_ascii=False)) == 1
    if render == "prompt":
        assert "another wrong value" in text[end:]
        assert "repair" not in context
    else:
        assert "learning" not in context["repair"]
        assert context["repair"]["witnesses"] == diagnosis["witnesses"]
        assert context["repair"]["learning_check"] == diagnosis["learning_check"]
    assert learning.validate(json.loads((out / "learning-memory.json").read_text()))["rules"]
    assert result["learning_memory"] == str(out / "learning-memory.json")


def _finite(opened, filled):
    unit = deepcopy(opened)
    node = unit["body"][0]
    original = filled["body"][0]
    node["ast_template"] = {
        "signature": deepcopy(original["signature"]),
        "code": [{"_type": "Return", "value": {"$slot": "expression"}}],
        "choices": {"expression": {"correct": deepcopy(original["code"][0]["value"]), "wrong": {"_type": "Constant", "value": "negative"}}},
    }
    assert contract.contract_verdict(unit) == "ok"
    return unit


def test_new_questions_constrain_actual_writer_schema_without_model_judgments(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    filled, opened = _unit()
    unit = _finite(opened, filled)
    memory = learning.empty()
    requests = []
    def chat(endpoint, request, timeout, api):
        requests.append(request)
        assert request["format"]["properties"]["choices"]["properties"]["expression"]["enum"] == ["correct"]
        return json.dumps({"choices": {"expression": "correct"}}), {"done_reason": "stop"}
    result = contract.play(_write(tmp_path / "source.json", unit), tmp_path / "play", MODEL,
                           chat=chat, runner=_runner([]), learning_memory=memory, learning_budget=1)
    assert result["done"] is True
    assert result["learning"]["plans"][FUNCTION]["question_count"] == 1
    assert result["learning"]["plans"][FUNCTION]["rejected"] == [{"choices": {"expression": "wrong"}}]
    assert memory["rules"] and len(requests) == 1


def test_new_rules_reach_another_function_in_the_same_play(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    filled, opened = _unit()
    unit = _finite(opened, filled)
    second = deepcopy(unit["body"][0])
    second["function"] = "polarity_copy"
    second["intent_test"]["source"] = second["intent_test"]["source"].replace("polarity", "polarity_copy")
    unit["body"].append(second)
    unit["test_imports"].append("from unit import polarity_copy")
    code, unit = premises.confirm(unit, "polarity_copy", "test teacher", {"kind": "person", "model": None, "call": "independent-copy-confirmation"})
    assert code == "confirmed"
    requests = []
    def chat(endpoint, request, timeout, api):
        requests.append(request)
        assert request["format"]["properties"]["choices"]["properties"]["expression"]["enum"] == ["correct"]
        return json.dumps({"choices": {"expression": "correct"}}), {"done_reason": "stop"}
    result = contract.play(_write(tmp_path / "source.json", unit), tmp_path / "play", MODEL,
                           chat=chat, runner=_runner([]), learning_memory=learning.empty(), learning_budget=1)
    assert result["done"] is True and len(requests) == 2
    plans = result["learning"]["plans"]
    assert plans[FUNCTION]["question_count"] == 1
    assert plans["polarity_copy"]["question_count"] == 0
    assert plans["polarity_copy"]["constraints"]
    assert plans["polarity_copy"]["rejected"] == [{"choices": {"expression": "wrong"}}]


def test_learning_guidance_survives_truncated_writer_retry(tmp_path, retained):
    filled, opened, memory = retained
    requests = []
    def chat(endpoint, request, timeout, api):
        requests.append(request)
        if len(requests) == 1:
            return "{", {"done_reason": "length"}
        return json.dumps(_reply(filled)), {"done_reason": "stop"}
    result = contract.play(_write(tmp_path / "source.json", opened), tmp_path / "play", MODEL,
                           chat=chat, runner=_runner([]), learning_memory=memory)
    assert result["done"] is True and len(requests) == 2
    contexts = [json.JSONDecoder().raw_decode(request["messages"][0]["content"])[0] for request in requests]
    assert contexts[0]["learning"] == contexts[1]["learning"]
    assert all("learning" not in context["repair"] for context in contexts)
    for request, context in zip(requests, contexts, strict=True):
        assert request["messages"][0]["content"].count(json.dumps(context["learning"]["guidance"], ensure_ascii=False)) == 1
    assert requests[1]["options"]["num_predict"] > requests[0]["options"]["num_predict"]


def test_large_retained_points_are_saved_whole_without_overloading_writer(tmp_path, retained):
    filled, opened, _ = retained
    literals = [f"large input {name} " * 15 for name in "ABCDEFGHIJKLMNOPQRSTUVWXYZ"]
    memory = learning.empty()
    for literal in literals:
        observed = learning.observe(opened, FUNCTION, _reply(filled), f"polarity(1, {literal!r})")
        assert observed["status"] == "observed", observed
        memory = learning.retain(memory, opened, FUNCTION, observed["record"])["memory"]
    requests = []
    def chat(endpoint, request, timeout, api):
        requests.append(request)
        return json.dumps(_reply(filled)), {"done_reason": "stop"}
    out = tmp_path / "play"
    result = contract.play(_write(tmp_path / "source.json", opened), out, MODEL,
                           chat=chat, runner=_runner([]), learning_memory=memory)
    assert result["done"] is True
    context = json.JSONDecoder().raw_decode(requests[0]["messages"][0]["content"])[0]["learning"]
    assert 0 < len(context["constraints"]) < len(literals)
    assert context["omitted_constraints"] == len(literals) - len(context["constraints"])
    assert context["omitted_guidance_characters"] > 4096
    assert literals[0] in requests[0]["messages"][0]["content"]
    assert literals[-1] not in requests[0]["messages"][0]["content"]
    assert all(literal in (out / "learning.json").read_text() for literal in literals)
    assert result["learning"]["checks"][FUNCTION]["status"] == "compatible"


def test_executed_inquiry_point_reaches_the_next_writer(tmp_path, retained, monkeypatch):
    filled, opened, memory = retained
    opened["body"][0]["ast_template"] = {
        "signature": deepcopy(filled["body"][0]["signature"]),
        "code": [{"_type": "Return", "value": {"$slot": "expression"}}],
        "holes": {"expression": "expr"}, "choices": {},
    }
    assert contract.contract_verdict(opened) == "ok"
    frame = inquiry_schema.frame(opened, FUNCTION)
    assert frame["status"] == "ready"
    # This body can be observed, but it cannot fill the single return-expression cell.
    question = {
        "operation": "execute",
        "definition": frame["prefix"] + "if clause_sign > 0:\n        return 'positive'\n    return 'negative'",
        "call": "polarity(-1, 'none')",
        "claim": "Negative signs return negative.", "revision_of": None,
    }
    wrong = {"holes": {"expression": {"_type": "Constant", "value": "wrong"}}}
    correct = {"holes": {"expression": deepcopy(filled["body"][0]["code"][0]["value"])}}
    chat = FakeChat(json.dumps(wrong), json.dumps({"answer": question}), json.dumps(correct))
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: {"outcome": "checked"})
    out = tmp_path / "line"
    result = line.execute_line(_write(tmp_path / "source.json", opened), out, MODEL, "local", 2,
                               chat=chat, runner=_runner([]), inquiry_budget=1,
                               learning_memory_file=_write(tmp_path / "memory.json", memory))
    assert result["outcome"] == "done" and chat.calls == 3
    candidate = json.loads((out / "inquiry_01/candidate.json").read_text())
    assert candidate["status"] == "unavailable"
    assert any(row["code"] == "inquiry_slots:scaffold_mismatch" for row in candidate["residuals"])
    assert any(event["status"] == "retained" for event in result["learning_events"])
    saved = learning.validate(json.loads((out / "learning-memory.json").read_text()))
    assert len(saved["rules"]) == 2 and memory["rules"][0] in saved["rules"]
    [learned] = [rule for rule in saved["rules"] if rule not in memory["rules"]]
    assert learned["record"]["call"] == question["call"]
    assert learned["record"]["observed"] == {"returns": "'negative'"}
    assert learned["judgment"]["verdict"] == "entailed"
    logged = json.loads((out / "round_01/calls.jsonl").read_text())
    assert logged["request"] == chat.payloads[2]
    context = json.JSONDecoder().raw_decode(logged["request"]["messages"][0]["content"])[0]
    assert {row["call"] for row in context["learning"]["constraints"]} == {"polarity(1, 'none')", question["call"]}
    assert logged["learning"]["status"] == "compatible"


def test_resolved_junction_records_are_retained_in_line_ledger(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    filled, opened = _unit()
    observed = {"id": "r0", "call": "polarity(1, 'none')", "observed": {"returns": "'positive'"}}
    check, judged = premises.decide_records(opened, FUNCTION, [observed])
    assert check == "checked" and judged["r0"]["verdict"] == "entailed"
    monkeypatch.setattr(contract, "_pin_file", lambda *args: "tests/detective/scripted.py")
    monkeypatch.setattr(junction, "run", lambda *args: {
        "check": "checked", "records": [observed], "judged": judged, "handbacks": [], "derived": [], "pin_digest": "scripted-digest",
    })
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: {"outcome": "checked"})
    out = tmp_path / "line"
    result = line.execute_line(_write(tmp_path / "source.json", opened), out, MODEL, "local", 1,
                               chat=FakeChat(json.dumps(_reply(filled))), runner=_runner([]))
    assert result["outcome"] == "done"
    memory = learning.validate(json.loads((out / "learning-memory.json").read_text()))
    assert memory["rules"] and result["learning_events"][0]["status"] == "retained"
    assert result["learning_events"][0]["record"] == observed


@pytest.mark.parametrize("contents", ["null", "{}", '{"format":"future","rules":[]}'])
def test_malformed_learning_memory_stops_before_output_or_model(tmp_path, contents):
    path = tmp_path / "memory.json"
    path.write_text(contents)
    out = tmp_path / "line"
    result = line.execute_line(tmp_path / "missing.json", out, MODEL, "local", 1, learning_memory_file=path)
    assert result == {"outcome": "learning_memory_invalid"}
    assert not out.exists()
    made = build.build({"path": "x.py", "prose": "Return x."}, tmp_path / "build", MODEL, learning_memory_file=path)
    assert made["outcome"] == "refused" and any(row["code"] == "learning_memory_invalid" for row in made["residuals"])
    assert not (tmp_path / "build").exists()


@pytest.mark.parametrize("budget", [True, -1, 9, 1.5])
def test_invalid_learning_budget_stops_before_output(tmp_path, budget):
    out = tmp_path / "line"
    assert line.execute_line(tmp_path / "missing.json", out, MODEL, "local", 1, learning_budget=budget) == {"outcome": "learning_budget_invalid"}
    assert not out.exists()
    played = contract.play(tmp_path / "missing.json", tmp_path / "play", learning_budget=budget)
    assert played["outcome"] == "learning_budget_invalid"
    assert not (tmp_path / "play").exists()


def test_public_line_controls_and_project_learning_delegate_without_model(tmp_path, monkeypatch):
    captured = []
    def execute(*args, **kwargs):
        captured.append(kwargs)
        return {"outcome": "out_exists"}
    monkeypatch.setattr(line, "execute_line", execute)
    code = contract.main(["line", "unit.json", "--out", str(tmp_path / "line"), "--learning-memory", "memory.json", "--learning-budget", "3"])
    assert code == 2
    assert captured[0]["learning_memory_file"] == Path("memory.json") and captured[0]["learning_budget"] == 3
    from uroboros.harness import learning_project
    delegated = []
    monkeypatch.setattr(learning_project, "main", lambda argv: delegated.append(argv) or 0)
    assert contract.main(["learn", "project.json", "--out", "run", "--learning-memory", "memory.json", "--question-budget", "2"]) == 0
    assert delegated == [["project.json", "--out", "run", "--budget", "2", "--memory", "memory.json"]]


def test_public_play_restores_ledger_and_build_defaults_to_two_questions(tmp_path, retained, monkeypatch):
    _, _, memory = retained
    path = _write(tmp_path / "memory.json", memory)
    received = []
    def play(*args, **kwargs):
        received.append(kwargs)
        return {"outcome": "unreadable", "skipped": []}
    monkeypatch.setattr(contract, "play", play)
    assert contract.main(["play", "unit.json", "--out", str(tmp_path / "play"), "--learning-memory", str(path), "--learning-budget", "1"]) == 2
    assert received[0]["learning_memory"] == memory and received[0]["learning_budget"] == 1
    def make(*args, **kwargs):
        received.append(kwargs)
        return {"outcome": "refused", "stage": "test", "residuals": []}
    monkeypatch.setattr(build, "build", make)
    brief = _write(tmp_path / "brief.json", {"path": "unit.py", "prose": "Return the sign."})
    assert contract.main(["build", str(brief), "--out", str(tmp_path / "build")]) == 1
    assert received[1]["learning_budget"] == 2
