import ast

import pytest

from uroboros.harness import authoring, contract, premises, project_behavior
from uroboros.harness.local_calls import matches

AUTHOR = {"kind": "model", "model": "local-proposer", "call": "proposal"}
FUNCTIONS = {
    "score": {"inputs": {"label": "str"}, "returns": "int"},
    "measure": {"inputs": {"value": "str"}, "returns": "int"},
    "repeat": {"inputs": {"number": "int", "value": "str"}, "returns": "str"},
}


def test_compiled_behavior_seats_a_real_dependency():
    proposal = {"kind": "expression", "steps": [
        {"kind": "parameter", "name": "label"},
        {"kind": "call", "name": "measure"},
    ]}
    score = project_behavior.compile_behavior(proposal, function="score", functions=FUNCTIONS)
    measure = project_behavior.compile_behavior({"kind": "expression", "steps": [
        {"kind": "parameter", "name": "value"}, {"kind": "length"}, {"kind": "integer", "value": -3},
        {"kind": "multiply"},
    ]}, function="measure", functions=FUNCTIONS)
    assert score["outcome"] == measure["outcome"] == "rendered"
    assert score["trace"]["proposal"] == proposal
    assert score["trace"]["proposal"] is not proposal
    assert score["trace"]["interpreted"] == [score["trace"]["expected"]]
    spec = {"path": "sample.py", "doc": "Measure a label.", "functions": [
        {"name": "score", "prose": score["prose"], **FUNCTIONS["score"]},
        {"name": "measure", "prose": measure["prose"], **FUNCTIONS["measure"]},
    ]}
    drafted = authoring.draft(spec, AUTHOR)
    assert drafted["outcome"] == "drafted", drafted["residuals"]
    seated = drafted["contract"]
    assert contract.call_order(seated) == ["score.measure", "score"]
    assert drafted["contract"]["body"][0]["premises"]["relations"][0]["holds"] == "result == measure(label)"
    assert drafted["contract"]["body"][0]["functions"][0]["premises"]["relations"][0]["holds"] == "result == len(value) * -3"

    confirmer = {**AUTHOR, "call": "independent-review"}
    for function in contract.call_order(seated):
        status, seated = premises.confirm(seated, function, "Independent test fixture review.", confirmer)
        assert status == "confirmed"
    finalized = authoring.finalize(seated)
    assert finalized["outcome"] == "written", finalized["residuals"]
    artifact = finalized["contract"]
    for function, expression in [("score.measure", "len(value) * -3"), ("score", "measure(label)")]:
        status, subtree = contract.json_from_ast(ast.parse(expression, mode="eval").body)
        assert status == "ok"
        status, artifact = contract.fill(artifact, function, {"holes": {"result": subtree}})
        assert status == "filled"
    status, source = contract.render_module(artifact)
    assert status == "ok"
    namespace = {}
    exec(compile(source, spec["path"], "exec"), namespace)  # noqa: S102 — compiler output from test fixtures
    assert namespace["score"]("") == 0
    assert namespace["score"]("abc") == -9



def test_call_arguments_and_nested_terms_keep_order():
    proposal = {"kind": "expression", "steps": [
        {"kind": "integer", "value": 2},
        {"kind": "parameter", "name": "label"},
        {"kind": "call", "name": "repeat"},
        {"kind": "length"},
    ]}
    compiled = project_behavior.compile_behavior(proposal, function="score", functions=FUNCTIONS)
    assert compiled["outcome"] == "rendered", compiled
    assert compiled["prose"] == "Return the length of repeat(2, label)."


def test_open_prose_is_preserved_for_authoring_abstention():
    prose = "  Return the result after arranging the universe by emotional significance.  "
    compiled = project_behavior.compile_behavior({"kind": "prose", "text": prose}, function="score", functions=FUNCTIONS)
    assert compiled["prose"] == prose
    drafted = authoring.draft({"path": "sample.py", "doc": "Arrange the universe.", "functions": [
        {"name": "score", "prose": compiled["prose"], **FUNCTIONS["score"]},
    ]}, AUTHOR)
    assert drafted["outcome"] == "refused"
    assert drafted["residuals"][0]["code"].startswith("semantics:")


@pytest.mark.parametrize(("steps", "code"), [
    ([], "shape"),
    ([{"kind": "integer", "value": True}], "shape"),
    ([{"kind": "integer", "value": 2**31}], "shape"),
    ([{"kind": "length", "name": "label"}], "shape"),
    ([{"kind": "integer", "value": 1}] * 17, "shape"),
    ([{"kind": "parameter", "name": "absent"}], "unknown_parameter"),
    ([{"kind": "call", "name": "absent"}], "unknown_helper"),
    ([{"kind": "call", "name": "score"}], "recursive_call"),
    ([{"kind": "call", "name": "measure"}], "call_arity"),
    ([{"kind": "integer", "value": 1}, {"kind": "call", "name": "measure"}], "call_argument_type"),
    ([{"kind": "length"}], "operand_count"),
    ([{"kind": "integer", "value": 1}, {"kind": "length"}], "length_type"),
    ([{"kind": "parameter", "name": "label"}, {"kind": "integer", "value": 1}, {"kind": "multiply"}], "multiply_type"),
    ([{"kind": "integer", "value": 1}, {"kind": "integer", "value": 1}], "result_count"),
    ([{"kind": "parameter", "name": "label"}], "result_type"),
])
def test_invalid_steps_have_distinct_residuals(steps, code):
    proposal = {"kind": "expression", "steps": steps}
    assert matches(proposal, project_behavior.schema()) == (code != "shape")
    compiled = project_behavior.compile_behavior(proposal, function="score", functions=FUNCTIONS)
    assert compiled["outcome"] == "refused"
    assert compiled["prose"] is None
    assert compiled["residuals"][0]["code"] == "project:behavior_" + code


def test_builtin_length_does_not_create_dependency_on_a_declared_len():
    compiled = project_behavior.compile_behavior({"kind": "expression", "steps": [
        {"kind": "parameter", "name": "label"}, {"kind": "length"},
    ]}, function="score", functions={**FUNCTIONS, "len": FUNCTIONS["measure"]})
    assert compiled["residuals"][0]["code"] == "project:behavior_shadowed_length"
