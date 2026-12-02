"""Confirmed module premises reach the installed build dispatch and writer wire."""

import ast
import copy
import json

import pytest

from tests.test_authoring import AUTHOR, _confirm, _written
from tests.test_learning_line import _runner
from uroboros.harness import admission, contract, detective, junction, learning, model, premises, sigma

FUNCTION = "offset"
AT_FOUR = "offset(4)"
EXACT_INT = {"id": "integer", "when": [["x", "==", 4]], "holds": "type(result) is int", "clause": "At four the result is a built-in integer."}
POSITIVE = {"id": "positive", "when": [], "holds": "SILENT if x != 4 else result > 0", "clause": "At four the returned number exceeds zero."}
AT_LEAST_ONE = {"id": "at_least_one", "when": [], "holds": "SILENT if x != 4 else result >= 1", "clause": "At four the returned number is at least one."}
NEGATIVE = {"id": "negative", "when": [], "holds": "SILENT if x != 4 else result < 0", "clause": "At four the returned number is below zero."}


def _unit(*relations):
    unit = _written()["contract"]
    node = unit["body"][0]
    declaration = node["premises"]
    declaration.update(status="proposed")
    del declaration["confirmation"]
    definition = declaration["relations"][0]
    definition["holds"] = "SILENT if x == 4 else result == x + 7"
    definition["clause"] = "For other inputs add seven."
    declaration["relations"].extend(copy.deepcopy(relations))
    node["doc"]["prose"] = " ".join(r["clause"] for r in declaration["relations"])
    return unit


def _reply(value):
    tree = ast.parse(f"{value} if x == 4 else x + 7", mode="eval").body
    status, cell = contract.json_from_ast(tree)
    assert status == "ok"
    return {"holes": {"result": cell}}


def _record(value, call=AT_FOUR):
    return {"id": "r1", "call": call, "observed": {"returns": repr(value)}, "result_type": type(value).__name__}


def _brief(unit):
    node = unit["body"][0]
    return {"path": unit["path"], "doc": unit["doc"], "authored": AUTHOR,
            "functions": [{"name": FUNCTION, "prose": node["doc"]["prose"], "inputs": {"x": "int"}}],
            "form": contract.seat_form(unit)}


@pytest.fixture
def retained(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    source = _written()["contract"]
    held = learning.retain(learning.empty(), source, FUNCTION, _record(11))
    assert held["status"] == "retained", held
    path = tmp_path / "memory.json"
    path.write_text(json.dumps(held["memory"]))
    return path


def _build(tmp_path, monkeypatch, memory, unit, *replies):
    supplied = _brief(unit)
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps(supplied))
    output = tmp_path / "build"
    requests, detective_calls = [], []
    answers = iter(replies)
    runner = _runner(detective_calls)

    def chat(_endpoint, request, _timeout, _api):
        requests.append(request)
        content = request["messages"][0]["content"]
        if "authored_scope_and_tests" in content:
            sheet = json.loads(content)["sheet"]
            assert sheet["authored_scope_and_tests"]["intent_test"]["source"] == unit["body"][0]["intent_test"]["source"]
            assert sheet["authored_scope_and_tests"]["domain"] == unit["body"][0].get("domain")
            assert sheet["authored_scope_and_tests"]["premises"]["relations"] == unit["body"][0]["premises"]["relations"]
            assert all(relation["id"] in sheet["restatement"] for relation in unit["body"][0]["premises"]["relations"])
            return json.dumps({"answer": {"decision": "confirm", "reason": "Scripted independent review of this fixture."}}), {"done_reason": "stop"}
        return json.dumps(next(answers)), {"done_reason": "stop"}

    monkeypatch.setattr(model, "chat", chat)
    monkeypatch.setattr(sigma, "measure", lambda *_args, **_kw: {"sigma": None, "why": sigma.STAND_IN, "digest": None, "regime": None})
    monkeypatch.setattr(detective, "run", lambda argv, *_args, **_kw: runner(argv))
    monkeypatch.setattr(admission, "admit", lambda *_args, **_kw: {"outcome": "checked"})
    exit_code = contract.main(["build", str(brief), "--out", str(output), "--learning-memory", str(memory),
                               "--learning-budget", "0", "--inquiry-budget", "0"])
    result = json.loads((output / "build.json").read_text())
    assert result["original"] == supplied
    return exit_code, result, output, requests, detective_calls


def test_build_routes_exact_joint_conflict_before_sending_a_writer_request(tmp_path, monkeypatch, retained):
    status, result, output, requests, detective_calls = _build(
        tmp_path, monkeypatch, retained, _unit(EXACT_INT, POSITIVE, NEGATIVE),
    )
    assert status == 1 and result["outcome"] == "escalated", result
    assert len(requests) == 1 and not detective_calls
    assert result["confirmations"][0]["review"]["authored_scope_and_tests_sha256"]
    [item] = result["line"]["escalated"]
    assert item["why"] == "intent:spec_conflict" and item["receivers"] == ["operator"]
    [conflict] = item["handback"]["evidence"]["conflicts"]
    assert conflict["call"] == "offset(x=4)"
    assert set(conflict["judged"]["by"]) == {"returns", EXACT_INT["id"], POSITIVE["id"], NEGATIVE["id"]}
    assert not (output / "line" / "round_00" / "calls.jsonl").exists()


@pytest.mark.parametrize("relations", [(POSITIVE, AT_LEAST_ONE), (AT_LEAST_ONE,), ()], ids=["two", "one", "none"])
def test_withdrawal_changes_the_actual_next_build_request(tmp_path, monkeypatch, retained, relations):
    replies = (_reply(0), _reply(1)) if relations else (_reply(0),)
    status, result, output, requests, detective_calls = _build(tmp_path, monkeypatch, retained, _unit(EXACT_INT, *relations), *replies)
    assert status == 0 and result["outcome"] == "done", result
    assert len(requests) == 1 + len(replies) and detective_calls
    retry = output / "line" / "round_01" / "calls.jsonl"
    if not relations:
        assert not retry.exists()
        return
    sent = json.loads(retry.read_text())["request"]
    assert sent == requests[-1]
    body = sent["messages"][0]["content"]
    request, _ = json.JSONDecoder().raw_decode(body)
    [witness] = request["repair"]["witnesses"]
    grounds = witness.get("grounds") or [witness]
    assert [item["by"] for item in grounds] == [[r["id"]] for r in relations]
    assert [item["clause"] for item in grounds] == [r["clause"] for r in relations]
    assert all(item["expected"] == "!=0" for item in grounds)


def test_unknown_type_and_authorized_exception_keep_joint_conflict_open(monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    untyped = _confirm(_unit(POSITIVE, NEGATIVE))
    found = premises.decide_witness(untyped, FUNCTION, _record(1))
    assert found["verdict"] == "contradicts:relation:negative"
    assert not premises.conflicts_at_calls(untyped, FUNCTION, [AT_FOUR])
    refusing = {"id": "refusal", "when": [], "holds": "(raised == 'ValueError') == (x == 4)", "clause": "At four raise ValueError."}
    can_raise = _confirm(_unit(EXACT_INT, POSITIVE, NEGATIVE, refusing))
    assert not premises.conflicts_at_calls(can_raise, FUNCTION, [AT_FOUR])
    assert not premises.conflicts_at_calls(_confirm(_unit(EXACT_INT, POSITIVE, NEGATIVE)), FUNCTION, ["offset(3)", "offset(True)"])


def test_closed_outcomes_exhausted_only_when_no_admitted_exception_can_satisfy():
    upper = {**NEGATIVE, "holds": "SILENT if x != 4 else raised is not None or result < 0"}
    lower = {**POSITIVE, "holds": "SILENT if x != 4 else raised is not None or result > 0"}
    unit = _unit(lower, upper)
    stated = unit["body"][0]["premises"]
    stated["results"] = ["returns:-1", "returns:1"]
    [conflict] = premises.conflicts_at_calls(_confirm(unit), FUNCTION, [AT_FOUR])
    assert set(conflict["judged"]["by"]) == {"results", "positive", "negative"}
    stated["results"].append("raises:ValueError")
    # Add rules so the relation-only return closure cannot rule out the exception separately.
    stated["rules"] = [{"id": "exception", "when": [["x", "==", 4]], "then": "raises:ValueError", "clause": "At four raise."}]
    assert not premises.conflicts_at_calls(_confirm(unit), FUNCTION, [AT_FOUR])


def test_silent_refusal_leaves_the_raised_alternative_open():
    upper = {**NEGATIVE, "holds": "SILENT if x != 4 else raised is None and result < 0"}
    lower = {**POSITIVE, "holds": "SILENT if x != 4 else raised is None and result > 0"}
    silent = {"id": "refusal", "when": [], "holds": "(raised == 'ValueError') == (SILENT if x == 4 else False)",
              "clause": "Refusal at four remains open."}
    unit = _unit(lower, upper, silent)
    unit["body"][0]["premises"]["results"] = ["returns:-1", "returns:1", "raises:ValueError"]
    assert not premises.conflicts_at_calls(_confirm(unit), FUNCTION, [AT_FOUR])


def test_closed_domain_and_one_active_rule_can_conflict_with_a_property(monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    unit = _unit(NEGATIVE)
    declaration = unit["body"][0]["premises"]
    declaration["results"] = ["returns:-1", "returns:1"]
    assert premises.decide_witness(_confirm(unit), FUNCTION, _record(-3))["by"] == ["results"]
    declaration["rules"] = [{"id": "one", "when": [["x", "==", 4]], "then": "returns:1", "clause": "At four return one."}]
    [conflict] = premises.conflicts_at_calls(_confirm(unit), FUNCTION, [AT_FOUR])
    assert set(conflict["judged"]["by"]) == {"one", "negative"}


def test_exact_integer_and_float_definition_are_conflicting():
    definition = {"id": "as_float", "when": [["x", "==", 4]], "holds": "result == 1.0",
                  "clause": "At four the result is the float 1.0."}
    [conflict] = premises.conflicts_at_calls(_confirm(_unit(EXACT_INT, definition)), FUNCTION, [AT_FOUR])
    assert set(conflict["judged"]["by"]) == {"returns", "integer", "as_float"}


def test_closed_outcomes_exclude_a_fixed_definition():
    definition = {"id": "three", "when": [["x", "==", 4]], "holds": "result == 3", "clause": "At four return three."}
    unit = _unit(definition)
    unit["body"][0]["premises"]["results"] = ["returns:1", "returns:2"]
    [conflict] = premises.conflicts_at_calls(_confirm(unit), FUNCTION, [AT_FOUR])
    assert set(conflict["judged"]["by"]) == {"results", "three"}


def test_closed_returns_conflict_with_an_applicable_refusal():
    refusal = {"id": "refusal", "when": [], "holds": "(raised == 'ValueError') == (x == 4)", "clause": "At four raise."}
    unit = _unit(refusal)
    unit["body"][0]["premises"]["results"] = ["returns:1", "returns:2"]
    [conflict] = premises.conflicts_at_calls(_confirm(unit), FUNCTION, [AT_FOUR])
    assert set(conflict["judged"]["by"]) == {"results", "refusal"}


def test_a_proved_conflict_survives_an_unrelated_relation_evaluator_failure(monkeypatch):
    unit = _confirm(_unit(EXACT_INT, POSITIVE, NEGATIVE))
    monkeypatch.setattr(premises, "_evaluate", lambda *_args: ("unavailable", None))
    other = {**_record(10, "offset(3)"), "id": "r2"}
    status, judged = premises.decide_records(unit, FUNCTION, [_record(1), other])
    assert status == "relations_failed:unavailable"
    assert set(judged) == {"r1"}
    assert judged["r1"]["verdict"] == "spec_conflict"


def test_derived_negative_excludes_only_the_identical_observed_type_and_value(monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    property_ = {**POSITIVE, "holds": "SILENT if x != 4 else isinstance(result, bool) or result > 0"}
    unit = _confirm(_unit(property_))
    record = _record(0)
    [derived] = junction.derived([record], {"r1": premises.decide_witness(unit, FUNCTION, record)})
    namespace = {FUNCTION: lambda _x: False}
    exec(compile(contract._derived_test(FUNCTION, 0, derived), "<derived>", "exec"), namespace)  # noqa: S102
    check = namespace["test_offset_derived_0"]
    check()
    namespace[FUNCTION] = lambda _x: 0
    with pytest.raises(AssertionError):
        check()


def test_junction_reobserves_an_equality_pin_before_asserting_a_typed_negative(tmp_path, monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    property_ = {**POSITIVE, "holds": "SILENT if x != 4 else isinstance(result, bool) or result > 0"}
    source = _confirm(_unit(property_))
    status, unit = contract.fill(source, FUNCTION, _reply(False))
    assert status == "filled"
    pin = tmp_path / "pin.py"
    pin.write_text("# An equality pin cannot distinguish False and 0.\n")
    original = {"id": "r1", "call": AT_FOUR, "observed": {"returns": "0"}}
    monkeypatch.setattr(junction, "read_records", lambda *_args: [copy.deepcopy(original)])

    def observed(_unit, _owner, calls, digest, _eng):
        assert calls == [AT_FOUR]
        return {"status": "observed", "source_sha256": digest, "records": {AT_FOUR: _record(False)}}

    monkeypatch.setattr(junction, "_read_typed_returns", observed)
    run = junction.run(tmp_path, unit, FUNCTION, str(pin), "test writer")
    assert run["judged"]["r1"]["verdict"] == "entailed", run
    assert run["derived"] == []
    monkeypatch.setattr(junction, "_read_typed_returns", lambda *_args: {"status": "unread"})
    unresolved = junction.run(tmp_path, unit, FUNCTION, str(pin), "test writer")
    assert unresolved["judged"]["r1"]["verdict"] == "cannot_tell"
    assert unresolved["derived"] == []


def test_build_rejects_a_differently_targeted_form_before_review(tmp_path, monkeypatch):
    brief = _brief(_unit(EXACT_INT))
    brief["form"]["path"] = "other.py"
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(brief))
    output = tmp_path / "build"

    def no_call(*_args, **_kw):
        pytest.fail("a form for another module reached the reviewer")

    monkeypatch.setattr(model, "chat", no_call)
    assert contract.main(["build", str(path), "--out", str(output)]) == 1
    result = json.loads((output / "build.json").read_text())
    assert result["residuals"][0]["code"] == "build:form:moved"


def test_build_pins_the_framed_signature_when_only_the_body_is_open(tmp_path, monkeypatch, retained):
    unit = _unit(EXACT_INT)
    del unit["body"][0]["ast_template"]
    reply = {"holes": {"body": [{"_type": "Return", "value": _reply(0)["holes"]["result"]}]}}
    status, result, output, _requests, _calls = _build(tmp_path, monkeypatch, retained, unit, reply)
    assert status == 0 and result["outcome"] == "done", result
    snapshot = json.loads((output / "line" / "round_00" / "contract.json").read_text())
    assert premises.state(snapshot, FUNCTION) == "known"
    assert [p.arg for p in premises.parameters(snapshot["body"][0]).args] == ["x"]
