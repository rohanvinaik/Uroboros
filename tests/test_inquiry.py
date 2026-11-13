"""Inquiry obtains compiler/runtime evidence through the real local-call adapter.

Only the model wire is scripted in the main scenarios. Compiler and expression
runtime tests execute the actual Python compiler and Detective sandbox command.
Fault-injection tests name the process boundary they replace. No test treats a
model proposal or experiment as a contract correctness verdict.
"""

import copy
import json
import subprocess

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate import _unit
from uroboros.harness import contract, inquiry
from uroboros.harness import model as wire

UNIT = {"path": "unit.py", "body": [], "imports": []}
REPAIR = {"ending": "audit:fix_failing_test", "observations": {"failing_tests": ["test_value"]}}


def selection(operation, source="", claim="", revision_of=None):
    return json.dumps({"answer": {"operation": operation, "source": source, "claim": claim, "revision_of": revision_of}})


def execute_selection(definition, call, claim="", revision_of=None):
    return json.dumps({"answer": {"operation": "execute", "definition": definition, "call": call,
                                  "claim": claim, "revision_of": revision_of}})


def investigate(tmp_path, *replies, unit=None, **kwargs):
    chat = FakeChat(*replies)
    result = inquiry.investigate(UNIT if unit is None else unit, "f", REPAIR, tmp_path, contract.LINE_MODEL, chat=chat, budget=len(replies), **kwargs)
    return result, chat


def test_compiler_diagnostics_reach_the_next_self_directed_question_without_a_teacher(tmp_path):
    result, chat = investigate(
        tmp_path,
        selection("compile", "def f(:\n    pass", "This signature might be accepted."),
        selection("compile", "def f():\n    return 1", "Adding the closing parenthesis fixes the syntax."),
    )
    assert result["status"] == "budget_exhausted"
    assert [fact["observation"]["status"] for fact in result["knowledge"]["facts"]] == ["compile_error", "compiled"]
    assert result["knowledge"]["facts"][1]["observation"]["executed"] is False
    assert all(item["standing"] == "proposed" for item in result["knowledge"]["hypotheses"])
    second_request = json.dumps(chat.payloads[1])
    assert "SyntaxError" in second_request and "invalid syntax" in second_request
    assert json.loads((tmp_path / "inquiry.json").read_text()) == result


def test_compilation_never_executes_even_valid_source_with_side_effects(tmp_path):
    forbidden = tmp_path / "not-created.txt"
    source = f"open({str(forbidden)!r}, 'w').write('executed')\nraise RuntimeError('ran')"
    result, _ = investigate(tmp_path / "inquiry", selection("compile", source))
    assert result["knowledge"]["facts"][0]["observation"] == {"status": "compiled", "executed": False}
    assert not forbidden.exists()


@pytest.mark.parametrize("source, expected", [
    ("True == 1", {"type": "bool", "value": True}),
    ("type(True) is bool and type(1) is int and type(1.0) is float", {"type": "bool", "value": True}),
    ("bool([])", {"type": "bool", "value": False}),
    ("type(None)", {"type": "type", "value": "NoneType"}),
    ("-0.0", {"type": "float", "value": "-0x0.0p+0"}),
    ("17 // 4 + 17 % 4", {"type": "int", "value": "5"}),
    ("[True, 1, 1.0]", {"type": "list", "items": [
        {"type": "bool", "value": True}, {"type": "int", "value": "1"}, {"type": "float", "value": "0x1.0000000000000p+0"},
    ]}),
    ("(1, 2)", {"type": "tuple", "items": [{"type": "int", "value": "1"}, {"type": "int", "value": "2"}]}),
    ("len({True, 1, 1.0})", {"type": "int", "value": "1"}),
    ("{'a': 3}['a']", {"type": "int", "value": "3"}),
    ("sum(range(5))", {"type": "int", "value": "10"}),
    ("dict(name=1)['name']", {"type": "int", "value": "1"}),
])
def test_real_runtime_preserves_python_semantics_and_typed_results(tmp_path, source, expected):
    result, _ = investigate(tmp_path, selection("evaluate", source, "A concrete experiment, not a universal rule."))
    [fact] = result["knowledge"]["facts"]
    assert fact["operation"] == "evaluate" and fact["source"] == source
    assert fact["basis"] == result["basis"] and fact["runtime"] == result["runtime"]
    assert fact["observation"] == {"status": "returned", "value": expected}
    assert result["knowledge"]["hypotheses"][0]["standing"] == "proposed"


def test_runtime_exception_is_observed_without_a_fabricated_return_value(tmp_path):
    result, chat = investigate(tmp_path, selection("evaluate", "1 / 0"), selection("hypothesize", claim="The zero denominator may explain the failed attempt."))
    [fact] = result["knowledge"]["facts"]
    assert fact["observation"] == {"status": "raised", "exception": {"type": "ZeroDivisionError", "message": "division by zero"}}
    assert "value" not in fact["observation"]
    assert "ZeroDivisionError" in json.dumps(chat.payloads[1])
    assert result["knowledge"]["hypotheses"][0]["standing"] == "proposed"


@pytest.mark.parametrize("source, code", [
    ("open('/tmp/forbidden', 'w')", "inquiry:call_not_allowed"),
    ("f(1)", "inquiry:call_not_allowed"),
    ("().__class__", "inquiry:syntax_not_allowed:Attribute"),
    ("[x for x in [1]]", "inquiry:syntax_not_allowed:ListComp"),
    ("(x := 1)", "inquiry:syntax_not_allowed:NamedExpr"),
    ("2 ** 100", "inquiry:syntax_not_allowed:Pow"),
    ("dict(**{'a': 1})", "inquiry:unpacking_not_allowed"),
    ("1 +", "inquiry:expression_syntax"),
    ("(256 + 1) is 257", "inquiry:identity_scope"),
])
def test_unsupported_operations_are_named_refusals_not_unknown_values(tmp_path, source, code):
    result, _ = investigate(tmp_path, selection("evaluate", source))
    assert result["knowledge"]["facts"] == []
    assert result["episodes"][0]["status"] == "refused"
    assert result["episodes"][0]["observation"] == {"status": "refused", "code": code}


@pytest.mark.parametrize("source", ["'x' * 1000000000", "range(100000000000000000000)", "type('NewClass', (), {})", "'%1000000000s' % 'x'", "[[[1] * 128] * 128] * 128"])
def test_runtime_resource_and_capability_limits_do_not_become_python_outcome_facts(tmp_path, source):
    result, _ = investigate(tmp_path, selection("evaluate", source))
    assert result["knowledge"]["facts"] == []
    observation = result["episodes"][0]["observation"]
    assert observation["status"] == "refused"
    assert observation["code"].startswith("inquiry:runtime_limit:")


def test_matching_basis_reuses_a_persisted_fact_and_retains_its_provenance(tmp_path, monkeypatch):
    first, _ = investigate(tmp_path / "first", selection("evaluate", "True == 1"))
    restored = json.loads(json.dumps(first))
    before = copy.deepcopy(restored)
    monkeypatch.setattr(inquiry, "_evaluate", lambda _: pytest.fail("Matching experiment must not run again"))
    second, _ = investigate(tmp_path / "second", selection("evaluate", "True == 1", "A new proposed interpretation."), memory=restored)
    assert restored == before
    assert second["episodes"][0]["status"] == "reused"
    assert second["knowledge"]["facts"] == first["knowledge"]["facts"]
    assert second["episodes"][0]["origin"] == first["knowledge"]["facts"][0]["provenance"]
    second["knowledge"]["facts"][0]["observation"]["value"]["value"] = False
    assert restored == before


def test_changed_contract_reuses_exact_runtime_fact_but_retires_hypothesis_applicability(tmp_path):
    first, _ = investigate(tmp_path / "first", selection("evaluate", "True == 1", "This observation may help."))
    chat = FakeChat(selection("evaluate", "True == 1"))
    second = inquiry.investigate({**UNIT, "imports": ["import math"]}, "f", REPAIR, tmp_path / "second", contract.LINE_MODEL, chat=chat, budget=1, memory=first)
    assert second["basis"] != first["basis"]
    assert second["episodes"][0]["status"] == "reused"
    assert second["scope"] == first["scope"]
    assert len(second["knowledge"]["facts"]) == 1 and second["knowledge"]["hypotheses"] == []
    assert second["knowledge"]["facts"] == first["knowledge"]["facts"]
    assert second["knowledge"]["historical_hypotheses"] == first["knowledge"]["hypotheses"]


def test_disagreeing_proposals_stay_proposed_and_do_not_overwrite_observations(tmp_path):
    result, _ = investigate(
        tmp_path, selection("evaluate", "True == 1", "These compare equal."),
        selection("hypothesize", claim="These never compare equal."), selection("stop", claim="The disagreement still needs interpretation."),
    )
    assert result["status"] == "stopped"
    assert len(result["knowledge"]["facts"]) == 1
    assert len(result["knowledge"]["hypotheses"]) == 3
    assert all(row["standing"] == "proposed" for row in result["knowledge"]["hypotheses"])
    assert result["residuals"][-1]["code"] == "inquiry:stopped"


@pytest.mark.parametrize("reply", ["not json", json.dumps({"answer": {"operation": "shell", "source": "ls", "claim": ""}})])
def test_malformed_selections_preserve_a_named_state_and_no_fact(tmp_path, reply):
    result, _ = investigate(tmp_path, reply)
    assert result["status"] == "selection_failed"
    assert result["knowledge"]["facts"] == []
    assert result["residuals"][0]["code"].startswith("inquiry:selection:")


def test_transport_failure_is_not_a_compiler_or_runtime_result(tmp_path):
    result, _ = investigate(tmp_path, wire.TransportError("offline"))
    assert result["status"] == "selection_failed" and result["knowledge"]["facts"] == []


@pytest.mark.parametrize("outcome, expected", [
    (subprocess.TimeoutExpired("python", 5), "inquiry:runtime_timeout"),
    (OSError("missing runtime"), "inquiry:runtime_os:OSError"),
    (subprocess.CompletedProcess([], 0, "not JSON", ""), "inquiry:runtime_unreadable"),
    (subprocess.CompletedProcess([], 0, '{"status":"returned","value":{"type":"int","value":false}}', ""), "inquiry:runtime_shape"),
    (subprocess.CompletedProcess([], 1, "", "failed"), "inquiry:runtime_exit:1"),
])
def test_process_faults_and_unreadable_measurements_are_never_cached(tmp_path, monkeypatch, outcome, expected):
    inquiry.detective.sandbox_state()  # Complete the sandbox's own probe before replacing the runtime process.

    def process(*args, **kwargs):
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    monkeypatch.setattr(inquiry.subprocess, "run", process)
    result, _ = investigate(tmp_path, selection("evaluate", "1 + 2"))
    assert result["knowledge"]["facts"] == []
    assert result["episodes"][0]["observation"]["code"] == expected


def test_corrupt_same_basis_memory_and_existing_transcripts_are_not_silently_replaced(tmp_path):
    first, _ = investigate(tmp_path / "first", selection("evaluate", "1"))
    before = (tmp_path / "first" / "inquiry.json").read_text()
    repeated = inquiry.investigate(UNIT, "f", REPAIR, tmp_path / "first", contract.LINE_MODEL, budget=0)
    assert repeated["residuals"][0]["code"] == "inquiry:out_exists"
    assert (tmp_path / "first" / "inquiry.json").read_text() == before
    first["knowledge"]["facts"][0]["standing"] = "proposed"
    result = inquiry.investigate(UNIT, "f", REPAIR, tmp_path / "second", contract.LINE_MODEL, budget=0, memory=first)
    assert result["status"] == "refused" and result["residuals"][0]["code"] == "inquiry:memory_invalid"


@pytest.mark.parametrize("budget", [True, -1, 9, None])
def test_invalid_budgets_refuse_before_any_model_call(tmp_path, budget):
    result = inquiry.investigate(UNIT, "f", REPAIR, tmp_path, contract.LINE_MODEL, budget=budget)
    assert result["residuals"] == [{"code": "inquiry:budget_invalid"}]


def test_zero_budget_preserves_the_unresolved_question_without_an_observation(tmp_path):
    result = inquiry.investigate(UNIT, "f", REPAIR, tmp_path, contract.LINE_MODEL, budget=0)
    assert result["status"] == "budget_exhausted" and result["episodes"] == []
    assert result["knowledge"] == {"facts": [], "hypotheses": [], "checks": [], "historical_hypotheses": [], "historical_checks": [], "constraints": []}
    assert result["residuals"] == [{"code": "inquiry:budget_exhausted", "question": REPAIR}]


def test_real_algorithm_assertion_drives_a_revised_hypothetical_experiment(tmp_path):
    unit = _unit('def f(n):\n    pass')
    definition = """def f(n):
    total = 0
    for value in range(n + 1):
        total += value
    assert total == 11, 'check the count of included terms'
    return total
"""
    first, _ = investigate(tmp_path / "first", execute_selection(definition, 'f(4)', "The sum through four may be eleven."), unit=unit)
    [original] = first["knowledge"]["hypotheses"]
    [failed] = first["knowledge"]["facts"]
    assert failed["observation"]["status"] == "raised"
    assert failed["observation"]["exception"] == {"type": "AssertionError", "message": "check the count of included terms"}
    assert failed["assumption_refs"] == [original["id"]]
    assert first["knowledge"]["checks"][0]["disposition"] == "counterexample_to_experiment_assertion"
    corrected = definition.replace("== 11", "== 10")
    second, chat = investigate(
        tmp_path / "second", execute_selection(corrected, 'f(4)', "The finite sum through four is ten in this check.", original["id"]),
        unit=unit, memory=json.loads(json.dumps(first)),
    )
    assert "check the count of included terms" in json.dumps(chat.payloads[0])
    previous, revised = second["knowledge"]["hypotheses"]
    assert previous == original
    assert revised["revision_of"] == original["id"] and revised["id"] != original["id"]
    assert revised["standing"] == "proposed" and revised["frame"] == "hypothetical"
    assert second["knowledge"]["facts"][0] == failed
    assert second["knowledge"]["facts"][1]["observation"] == {"status": "returned", "value": {"type": "int", "value": "10"}}
    assert second["knowledge"]["checks"][1]["disposition"] == "compatible_with_this_check"


@pytest.mark.parametrize("source, expected", [
    ("def combine(a, b=2):\n    return a + b\nresult = combine(3, b=4)", {"type": "int", "value": "7"}),
    ("values = []\nalias = values\nvalues += [3]\nresult = alias", {"type": "list", "items": [{"type": "int", "value": "3"}]}),
    ("n = 3\nvalue = 1\nwhile n > 0:\n    value *= n\n    n -= 1\nresult = value", {"type": "int", "value": "6"}),
    ("def outer(x):\n    def inner(y):\n        return x + y\n    return inner(3)\nresult = outer(4)", {"type": "int", "value": "7"}),
    ("def identity(x):\n    return x\nresult = identity(None)", {"type": "NoneType", "value": None}),
])
def test_execute_preserves_local_function_binding_aliasing_and_control_flow(source, expected):
    observation = inquiry._execute(source)
    assert inquiry._observed(observation, 'execute')
    assert observation == {"status": "returned", "value": expected}


def test_execute_supports_a_mutating_local_algorithm_without_importing_project_code():
    source = """def ordered(values):
    for i in range(len(values)):
        for j in range(i + 1, len(values)):
            if values[j] < values[i]:
                values[i], values[j] = values[j], values[i]
    return values
result = ordered([3, 1, 2])
assert result == [1, 2, 3]
"""
    assert inquiry._execute(source) == {"status": "returned", "value": {
        "type": "list", "items": [{"type": "int", "value": str(i)} for i in (1, 2, 3)],
    }}


@pytest.mark.parametrize("source, code", [
    ("while True:\n    pass\nresult = 1", "inquiry:runtime_limit:steps"),
    ("def recurse():\n    return recurse()\nresult = recurse()", "inquiry:runtime_limit:function_calls"),
    ("value = 1", "inquiry:no_result"),
])
def test_nontermination_and_missing_result_are_named_residuals_not_observed_values(source, code):
    observation = inquiry._execute(source)
    assert not inquiry._observed(observation, 'execute')
    assert observation['status'] == ('unresolved' if code == 'inquiry:no_result' else 'refused')
    assert observation['code'] == code
    assert inquiry._check_disposition(observation) == 'unresolved'


@pytest.mark.parametrize("source", [
    "import os\nresult = 1", "result = ().__class__", "result = open('a')",
    "result = eval('1 + 1')", "exec('result = 1')", "def _hidden():\n    return 1\nresult = _hidden()",
    "int = str\nresult = int(1)", "def local():\n    return 1\nlocal = type\nresult = local('X', (), {})",
    "def f():\n    global result\n    result = 1\nf()", "class X:\n    pass\nresult = X()",
    "try:\n    result = 1\nexcept:\n    pass", "result = [x for x in range(3)]",
])
def test_execute_refuses_capability_escapes_before_running_them(source):
    observation = inquiry._execute(source)
    assert not inquiry._observed(observation, 'execute')
    assert observation['status'] == 'refused'


def test_execute_reports_actual_compiler_diagnostics_and_local_call_errors():
    first = inquiry._execute("def broken(:\n    pass")
    second = inquiry._execute("def f(x):\n    return x\nresult = f()")
    assert first['status'] == 'compile_error' and inquiry._observed(first, 'execute')
    assert second['exception']['type'] == 'TypeError' and inquiry._observed(second, 'execute')
    assert "f() missing 1 required positional argument" in second['exception']['message']


def test_two_alternative_hypotheses_and_compile_success_never_adopt_either_frame(tmp_path):
    result, _ = investigate(
        tmp_path, selection("compile", "result = 1", "A constant result could fit."),
        selection("compile", "result = 2", "Another constant could fit."),
    )
    first, second = result["knowledge"]["hypotheses"]
    assert first["id"] != second["id"]
    assert first["revision_of"] is None and second["revision_of"] is None
    assert all(row["standing"] == "proposed" and row["frame"] == "hypothetical" for row in (first, second))
    assert all(check["disposition"] == "compatible_with_this_check" for check in result["knowledge"]["checks"])
    assert [fact["assumption_refs"] for fact in result["knowledge"]["facts"]] == [[first["id"]], [second["id"]]]


def test_unknown_or_stale_revision_references_cannot_enter_the_current_hypothetical_frame(tmp_path):
    unknown, _ = investigate(tmp_path / "unknown", selection("evaluate", "1", "Revise this.", "hypothesis:unknown"))
    assert unknown["status"] == "selection_failed" and unknown["knowledge"]["hypotheses"] == []
    first, _ = investigate(tmp_path / "first", selection("evaluate", "1", "One alternative."))
    old_id = first["knowledge"]["hypotheses"][0]["id"]
    chat = FakeChat(selection("evaluate", "2", "A stale revision.", old_id))
    changed = inquiry.investigate({**UNIT, "doc": "different intent"}, "f", REPAIR, tmp_path / "changed", contract.LINE_MODEL, chat=chat, budget=1, memory=first)
    assert changed["status"] == "selection_failed"
    assert changed["knowledge"]["hypotheses"] == []
    assert changed["knowledge"]["historical_hypotheses"][0]["id"] == old_id


@pytest.mark.parametrize("corruption", ["revision", "fact_ref", "check_ref", "claim"])
def test_same_runtime_memory_validates_hypothesis_identities_and_check_references(tmp_path, corruption):
    first, _ = investigate(tmp_path / "first", selection("evaluate", "1", "One alternative."))
    if corruption == "revision":
        first["knowledge"]["hypotheses"][0]["revision_of"] = "missing"
    elif corruption == "fact_ref":
        first["knowledge"]["facts"][0]["assumption_refs"] = ["missing"]
    elif corruption == "check_ref":
        first["knowledge"]["checks"][0]["assumption_refs"] = ["missing"]
    else:
        first["knowledge"]["hypotheses"][0]["claim"] = "Silently replaced claim."
    result = inquiry.investigate(UNIT, "f", REPAIR, tmp_path / "second", contract.LINE_MODEL, budget=0, memory=first)
    assert result["status"] == "refused" and result["residuals"][0]["code"] == "inquiry:memory_invalid"


def test_runtime_scope_change_prevents_experiment_reuse(tmp_path):
    first, _ = investigate(tmp_path / "first", selection("evaluate", "1", "A scoped construction."))
    first["runtime"]["worker_digest"] = "another worker"
    second, _ = investigate(tmp_path / "second", selection("evaluate", "1"), memory=first)
    assert second["episodes"][0]["status"] == "observed"
    assert len(second["knowledge"]["facts"]) == 1 and second["knowledge"]["historical_hypotheses"] == []


@pytest.mark.parametrize("annotation, literal, expected", [
    ("int", "3", {"type": "int", "value": "3"}),
    ("bool", "True", {"type": "bool", "value": True}),
    ("str", "'sample'", {"type": "str", "value": "sample"}),
    ("list", "[3]", {"type": "list", "items": [{"type": "int", "value": "3"}]}),
])
def test_plain_builtin_parameter_and_return_annotations_run_in_the_actual_worker(annotation, literal, expected):
    source = f"def identity(value: {annotation}) -> {annotation}:\n    return value\nresult = identity(value={literal})"
    assert inquiry._execute(source) == {"status": "returned", "value": expected}


@pytest.mark.parametrize("position", ["parameter", "return"])
@pytest.mark.parametrize("annotation", ["call", "int.real", "list[int]", "int | str", "'int'", "len", "Unknown"])
def test_non_inert_annotations_are_refused_without_running_annotation_code(tmp_path, annotation, position):
    marker = tmp_path / "annotation-executed"
    annotation = f"open({str(marker)!r}, 'w')" if annotation == "call" else annotation
    signature = f"def identity(value: {annotation}):" if position == "parameter" else f"def identity(value) -> {annotation}:"
    source = signature + "\n    return value\nresult = identity(3)"
    observation = inquiry._execute(source)
    assert not inquiry._observed(observation, 'execute')
    assert observation == {"status": "refused", "code": "inquiry:function_shape"}
    assert not marker.exists()


@pytest.mark.parametrize("source", [
    "@int\ndef identity(value: int) -> int:\n    return value\nresult = identity(3)",
    "def identity[T](value: int) -> int:\n    return value\nresult = identity(3)",
])
def test_annotation_extension_keeps_decorators_and_type_parameters_refused(source):
    observation = inquiry._execute(source)
    assert not inquiry._observed(observation, 'execute')
    assert observation == {"status": "refused", "code": "inquiry:function_shape"}


def test_experiment_feedback_reaches_the_next_actual_local_wire_without_inventing_a_fact(tmp_path):
    unit = _unit('def f(value: int) -> int:\n    pass')
    source = ('def f(value: int) -> int:\n'
              '    def helper(items: list[int]) -> int:\n'
              '        return len(items)\n'
              '    return helper([value])')
    status, code = 'refused', 'inquiry:function_shape'
    guidance = 'Calls, attributes and composite annotation expressions'
    result, chat = investigate(
        tmp_path,
        execute_selection(source, 'f(2)', "Explore this construction."),
        execute_selection("def f(value: int) -> int:\n    return value + 1", 'f(2)', "Check a concrete input."),
        unit=unit,
    )
    first = result["episodes"][0]
    assert first["status"] == status
    assert first["observation"] == {"status": status, "code": code}
    assert guidance in first["feedback"]
    assert guidance in json.dumps(chat.payloads[1]) and code in json.dumps(chat.payloads[1])
    assert result["knowledge"]["checks"][0]["disposition"] == "unresolved"
    assert result["knowledge"]["checks"][0]["feedback"] == first["feedback"]
    assert len(result["knowledge"]["facts"]) == 1
    assert result["knowledge"]["facts"][0]["observation"] == {"status": "returned", "value": {"type": "int", "value": "3"}}
    request = json.dumps(chat.payloads[0])
    assert 'probe(2)' in request and 'definition' in request and 'call' in request
    assert "Defining a function alone does not produce a result observation" in request


def test_no_result_observer_feedback_reaches_a_later_actual_request_without_becoming_a_fact(tmp_path):
    observation = inquiry._execute('def probe(value: int) -> int:\n    return value + 1')
    assert observation == {'status': 'unresolved', 'code': 'inquiry:no_result'}
    assert not inquiry._observed(observation, 'execute')
    guidance = inquiry._feedback(observation)
    assert isinstance(guidance, str) and 'Call your function with concrete inputs that test your claim' in guidance
    repair = {**REPAIR, 'observations': {'prior_observer_result': observation, 'feedback': guidance}}
    unit = _unit('def f(value: int) -> int:\n    pass')
    chat = FakeChat(execute_selection('def f(value: int) -> int:\n    return value + 1', 'f(2)', 'Check a concrete input.'))
    result = inquiry.investigate(unit, 'f', repair, tmp_path, contract.LINE_MODEL, chat=chat, budget=1)
    assert result['repair'] == repair
    request = json.dumps(chat.payloads[0])
    assert guidance in request and 'inquiry:no_result' in request
    assert len(result['knowledge']['facts']) == 1
    assert result['knowledge']['facts'][0]['observation'] == {'status': 'returned', 'value': {'type': 'int', 'value': '3'}}


def test_annotation_policy_changes_invalidate_cached_runtime_scope(tmp_path, monkeypatch):
    unit = _unit('def f(value: int) -> int:\n    pass')
    definition = 'def f(value: int) -> int:\n    return value'
    first, _ = investigate(tmp_path / "first", execute_selection(definition, 'f(3)'), unit=unit)
    assert first["knowledge"]["facts"]
    monkeypatch.setattr(inquiry, "ANNOTATION_TYPES", tuple(name for name in inquiry.ANNOTATION_TYPES if name != "int"))
    second, _ = investigate(tmp_path / "second", execute_selection(definition, 'f(3)'), unit=unit, memory=first)
    assert second["scope"] != first["scope"]
    assert second["runtime"]["policy_digest"] != first["runtime"]["policy_digest"]
    assert second["knowledge"]["facts"] == []
    assert second['episodes'][0]['status'] == 'selection_failed'
    assert second['episodes'][0]['request_representation']['residuals'] == [{'code': 'inquiry_schema:annotation_unsupported'}]
    assert inquiry._execute(definition + '\nresult = f(3)') == {'status': 'refused', 'code': 'inquiry:function_shape'}
