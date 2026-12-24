"""Resolved input distinctions transfer questions, never somebody else's expected value."""

import ast
import copy
import hashlib
import json

import pytest

from tests.test_authoring import _confirm, _fill, _spec, _written
from uroboros.harness import contract as contracts
from uroboros.harness import inquiry, learning, premises
from uroboros.harness.repair import candidate_key


def reply(expression):
    status, value = contracts.json_from_ast(ast.parse(expression, mode="eval").body)
    assert status == "ok"
    return {"holes": {"result": value}}


def record(call="offset(4)", returns="10"):
    return {"id": "source-witness", "call": call, "observed": {"returns": returns}}


@pytest.fixture
def source():
    return _written()["contract"]


@pytest.fixture
def memory(source):
    retained = learning.retain(learning.empty(), source, "offset", record())
    assert retained["status"] == "retained"
    return retained["memory"]


def test_resolved_point_rejects_unseen_wrong_body_and_accepts_correct(source, memory):
    result = learning.check(memory, source, "offset", reply("x + 3"))
    assert result["status"] == "contradicts"
    checked = result["checks"][0]
    assert checked["record"]["observed"] == {"returns": "7"}
    assert checked["judgment"] == {
        "verdict": "contradicts:relation:r1", "expected": "11",
        "clause": "The result is x plus 7", "by": ["r1"],
    }
    assert result["candidate_key"] == candidate_key(reply("x + 3"))
    assert learning.check(memory, source, "offset", reply("x + 7"))["status"] == "compatible"


def test_renamed_function_and_parameter_receive_point(memory):
    unit = _written(_spec("The result is n plus 7.", "increase", {"n": "int"}))["contract"]
    unit["path"] = "another_module.py"
    assert learning.points(memory, unit, "increase") == ["increase(n=4)"]
    result = learning.check(memory, unit, "increase", reply("n - 7"))
    assert result["status"] == "contradicts"
    assert result["checks"][0]["record"]["observed"] == {"returns": "-3"}


def test_destination_owns_meaning_despite_similar_frame(memory):
    unit = _written(_spec("The result is x times 2."))["contract"]
    result = learning.check(memory, unit, "offset", reply("x * 2"))
    assert result["status"] == "compatible"
    assert result["checks"][0]["record"]["observed"] == {"returns": "8"}
    wrong = learning.check(memory, unit, "offset", reply("x + 7"))
    assert wrong["status"] == "contradicts"
    assert wrong["checks"][0]["judgment"]["expected"] == "8"


def test_premise_revision_and_cache_never_replay_exclusion(source, memory):
    candidate = reply("x + 8")
    rejected = learning.check(memory, source, "offset", candidate)
    assert rejected["status"] == "contradicts"
    changed = _written(_spec("The result is x plus 8."))["contract"]
    assert learning.check(memory, changed, "offset", candidate, cache=rejected)["status"] == "compatible"


def test_runtime_is_fresh_for_each_check(source, memory, monkeypatch):
    calls = []
    actual = inquiry._execute

    def run(source):
        calls.append(source)
        return actual(source)

    monkeypatch.setattr(inquiry, "_execute", run)
    candidate = reply("x + 7")
    previous = learning.check(memory, source, "offset", candidate)
    assert previous["status"] == "compatible"
    monkeypatch.setattr(inquiry, "_execute", lambda source: {"status": "fault", "code": "runtime_changed"})
    fresh = learning.check(memory, source, "offset", candidate, cache=previous)
    assert fresh["status"] == "unresolved"
    assert fresh["checks"][0]["record"] is None
    assert fresh["residuals"] == [{"code": "learning:unobserved:runtime_changed"}]
    assert len(calls) == 1


def test_dependency_execution_changes_fresh_observation(memory):
    spec = _spec("Return twice(x) plus 7.")
    spec["functions"].insert(0, {"name": "twice", "prose": "Return x times 2.", "inputs": {"x": "int"}})
    unit = _written(spec)["contract"]
    first = _fill(unit, "offset.twice", "x * 2")
    second = _fill(unit, "offset.twice", "x * 3")
    candidate = reply("twice(x) + 7")
    good = learning.check(memory, first, "offset", candidate)
    bad = learning.check(memory, second, "offset", candidate, cache=good)
    assert good["status"] == "compatible"
    assert good["checks"][0]["record"]["observed"] == {"returns": "15"}
    assert bad["status"] == "contradicts"
    assert bad["checks"][0]["record"]["observed"] == {"returns": "19"}
    assert bad["checks"][0]["judgment"]["expected"] == "15"


def test_memory_persistence_is_independent_and_idempotent(source, memory):
    restored = learning.validate(json.loads(json.dumps(memory)))
    assert restored == memory
    original = copy.deepcopy(memory)
    again = learning.retain(restored, source, "offset", record())
    assert again["status"] == "retained"
    assert len(again["memory"]["rules"]) == 1
    assert learning.check(restored, source, "offset", reply("x + 1"))["status"] == "contradicts"
    again["memory"]["rules"][0]["source"]["contract"]["doc"] = "changed"
    assert memory == original
    assert restored == original


def test_retain_recomputes_forged_judgment(source):
    supplied = {**record(), "judgment": {"verdict": "entailed"}, "metadata": "supplied metadata"}
    retained = learning.retain(learning.empty(), source, "offset", supplied, origin={"kind": "test"})
    assert retained["status"] == "retained"
    assert retained["judgment"]["verdict"].startswith("contradicts:")
    assert retained["memory"]["rules"][0]["record"] == record()
    assert retained["memory"]["rules"][0]["origin"] == {"kind": "test"}


@pytest.mark.parametrize("bad", [
    None, {}, {"id": "r", "call": "offset(4)"},
    {**record(), "unread": "measurement missing"},
    record("different(4)"), record("offset(x + 1)"), record("offset(*[4])"),
    record("offset(4)", "result"), record("offset(4)", "float('nan')"),
    {"id": "r", "call": "offset(4)", "observed": {"returns": "11", "raises": "ValueError"}},
])
def test_malformed_or_wrong_target_witness_never_retained(source, bad):
    result = learning.retain(learning.empty(), source, "offset", bad)
    assert result["status"] == "unresolved"
    assert result["memory"] == learning.empty()
    assert result["judgment"] is None
    assert result["residuals"]


def test_missing_confirmation_and_outside_domain_eliminate_nothing(source, memory):
    unconfirmed = copy.deepcopy(source)
    unconfirmed["body"][0]["premises"]["confirmation"]["restatement"] = "0" * 64
    assert learning.retain(learning.empty(), unconfirmed, "offset", record())["status"] == "unresolved"
    checked = learning.check(memory, unconfirmed, "offset", reply("x + 3"))
    assert checked["status"] == "unresolved"
    assert checked["checks"][0]["judgment"] is None
    outside = learning.retain(learning.empty(), source, "offset", record("offset(True)"))
    assert outside["status"] == "unresolved"
    assert outside["judgment"]["verdict"] == "outside_domain"


def test_conflicting_destination_has_no_elimination(source, memory):
    conflict = copy.deepcopy(source)
    authored = conflict["body"][0]["premises"]
    authored["relations"].append({"id": "r2", "when": [], "holds": "result == x + 8", "clause": "Another result."})
    conflict = _confirm(conflict)
    result = learning.check(memory, conflict, "offset", reply("x + 7"))
    assert result["status"] == "unresolved"
    assert result["checks"][0]["judgment"]["verdict"] == "spec_conflict"
    assert learning.retain(learning.empty(), conflict, "offset", record())["status"] == "unresolved"


def test_empty_memory_does_not_observe(source, monkeypatch):
    def forbidden(*args, **kwargs):
        pytest.fail("empty ledger must not execute")

    monkeypatch.setattr(inquiry, "_execute", forbidden)
    assert learning.check(learning.empty(), source, "offset", reply("x + 7"))["status"] == "no_constraints"


@pytest.mark.parametrize("bad", [None, {}, {"format": "old", "rules": []}, {"format": learning.FORMAT, "rules": [None]}])
def test_invalid_ledger_is_refused(bad):
    with pytest.raises(ValueError, match="^learning_memory_invalid$"):
        learning.validate(bad)


@pytest.mark.parametrize("field", ["id", "frame", "point", "source", "record", "judgment", "origin"])
def test_every_rule_field_is_validated(memory, field):
    damaged = copy.deepcopy(memory)
    damaged["rules"][0][field] = {"forged": True} if field == "origin" else None
    with pytest.raises(ValueError, match="^learning_memory_invalid$"):
        learning.validate(damaged)


def test_no_silent_discard_of_later_invalid_or_duplicate_rule(memory):
    for extra in (None, memory["rules"][0]):
        damaged = {"format": learning.FORMAT, "rules": [*memory["rules"], extra]}
        with pytest.raises(ValueError, match="^learning_memory_invalid$"):
            learning.validate(damaged)


@pytest.mark.parametrize("field, value", [
    ("frame", [{"position": 0, "name": "wrong", "kind": "positional", "type": "int"}]),
    ("point", ["True"]),
    ("record", record("another(4)")),
    ("record", record("offset(4)", "absent")),
    ("judgment", {"verdict": "cannot_tell", "expected": None, "clause": None, "by": []}),
])
def test_rehashed_malformed_row_still_refused(memory, field, value):
    damaged = copy.deepcopy(memory)
    rule = damaged["rules"][0]
    rule[field] = value
    payload = {key: item for key, item in rule.items() if key != "id"}
    rule["id"] = "rule:" + hashlib.sha256(candidate_key(payload).encode()).hexdigest()
    with pytest.raises(ValueError, match="^learning_memory_invalid$"):
        learning.validate(damaged)


@pytest.mark.parametrize("expression, expected", [
    ("True", "True"), ("1", "1"), ("1.0", "1.0"), ("None", "None"),
    ("[True, 1, 1.0]", "[True, 1, 1.0]"), ("(True, 1, 1.0)", "(True, 1, 1.0)"),
    ("{'a': [True, 1.0]}", "{'a': [True, 1.0]}"), ("set()", "set()"),
    ("({'z', 'a'}, [1.0])", "({'a', 'z'}, [1.0])"),
])
def test_real_runtime_literal_codec_preserves_types(expression, expected):
    observation = inquiry._execute("result = " + expression)
    converted = learning.observation_record(observation, "offset(4)")
    assert isinstance(converted, dict), converted
    assert converted["observed"] == {"returns": expected}


@pytest.mark.parametrize("observation", [
    {}, {"status": "unknown"}, {"status": "fault", "code": "unavailable"},
    {"status": "returned", "value": {"type": "float", "value": "nan"}},
    {"status": "returned", "value": {"type": "range", "start": 0, "stop": 2, "step": 1}},
    {"status": "returned", "value": {"type": "int", "value": True}},
    {"status": "returned", "value": {"type": "tuple", "items": None}},
    {"status": "returned", "value": {"type": [], "value": "malformed"}},
    {"status": "returned", "value": {"type": "set", "items": [
        {"type": "bool", "value": True}, {"type": "int", "value": "1"},
    ]}},
    {"status": "raised", "exception": {"type": "ImaginedError"}},
])
def test_unavailable_or_unsupported_observation_is_named(observation):
    assert isinstance(learning.observation_record(observation, "offset(4)"), str)


def test_actual_target_exception_is_observed(source):
    observed = learning.observe(source, "offset", reply("x // 0"), "offset(4)")
    assert observed["status"] == "observed"
    assert observed["record"]["observed"] == {"raises": "ZeroDivisionError"}


def test_inert_declaration_boundary_rejects_default_execution(source):
    bare = copy.deepcopy(source)
    node = bare["body"][0]
    node.pop("ast_template")
    fn = ast.parse("def offset(x=1 // 0):\n    return 11").body[0]
    assert isinstance(fn, ast.FunctionDef)
    signature = {"args": contracts.json_from_ast(fn.args)[1], "returns": None, "decorator_list": []}
    candidate = {"signature": signature, "code": [contracts.json_from_ast(statement)[1] for statement in fn.body]}
    result = learning.observe(bare, "offset", candidate, "offset(4)")
    assert result == {"status": "unresolved", "code": "learning:declaration_unsupported"}


def test_module_initialization_and_unsupported_ast_are_not_substituted(source):
    imported = copy.deepcopy(source)
    imported["imports"] = ["from math import floor"]
    result = learning.observe(imported, "offset", reply("x + 7"), "offset(4)")
    assert result["status"] == "unresolved"
    assert result["code"] == "learning:module_initialization_unsupported"
    result = learning.observe(source, "offset", reply("x.real + 7"), "offset(4)")
    assert result["status"] == "unresolved"
    assert "record" not in result


def test_check_preserves_all_inputs(source, memory):
    candidate = reply("x + 3")
    before = copy.deepcopy((source, memory, candidate))
    checked = learning.check(memory, source, "offset", candidate)
    assert checked["status"] == "contradicts"
    assert (source, memory, candidate) == before
    assert premises.state(source, "offset") == "known"
