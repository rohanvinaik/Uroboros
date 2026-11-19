import ast
import json

import pytest

from tests.test_build import AGREE, MODEL, _chat
from uroboros.harness import (
    authoring,
    contract,
    premises,
    project_behavior,
    project_translation,
)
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


def _field(index, *, delimiter="~"):
    return [{"kind": "parameter", "name": "label"}, {"kind": "component", "delimiter": delimiter, "index": index}]


def _guarded_difference():
    arity = [
        {"kind": "parameter", "name": "label"},
        {"kind": "split_count", "delimiter": "~", "limit": 3},
        {"kind": "integer", "value": 3},
        {"kind": "compare", "operator": "!="},
    ]
    condition = arity
    for index in range(3):
        condition += [*_field(index), {"kind": "ascii_decimal", "max_digits": 4}, {"kind": "not"}, {"kind": "or"}]
    return {"kind": "guarded", "exception": "ValueError", "condition": condition, "steps": [
        *_field(0), {"kind": "to_integer"}, *_field(2), {"kind": "to_integer"}, {"kind": "subtract"},
    ]}


def test_guarded_behavior_reaches_the_original_premise_decider_and_authoring_gate():
    compiled = project_behavior.compile_behavior(_guarded_difference(), function="score", functions=FUNCTIONS)
    assert compiled["outcome"] == "rendered", compiled
    assert compiled["trace"]["expected"] == compiled["trace"]["interpreted"]
    spec = {"path": "component_delta.py", "doc": "Compare two components in a delimited record.",
            "functions": [{"name": "score", "prose": compiled["prose"], **FUNCTIONS["score"]}]}
    drafted = authoring.draft(spec, AUTHOR)
    assert drafted["outcome"] == "drafted", drafted["residuals"]
    status, seated = premises.confirm(drafted["contract"], "score", "Independently reviewed.", {**AUTHOR, "call": "review"})
    assert status == "confirmed"
    finalized = authoring.finalize(seated)
    assert finalized["outcome"] == "written", finalized["residuals"]
    artifact = finalized["contract"]
    assert finalized["derivations"][0]["kind"] == "refusal_definition"
    reference = premises.reference(artifact, "score")
    assert reference is not None
    assert reference("11~0~4") == 7
    assert reference("0009~17~10") == -1
    malformed = ("", "1~2", "1~2~3~4", "1~~3", "1~2~", "1~2~٣", "１~2~3", "1~2~+3", "1~2~00003", "1~2~ 3")
    for label in malformed:
        with pytest.raises(ValueError):
            reference(label)
    verdict = premises.decide_witness(artifact, "score", {"id": "bool", "call": "score(True)", "observed": {"raises": "ValueError"}})
    assert verdict["verdict"] == "outside_domain"


def test_guarded_public_function_reaches_a_two_module_project(tmp_path):
    brief = "Expose score(label: str) -> int from the importable module field_command."
    choice = {"outcome": "composed", "helpers": [],
              "public": {"name": "score", "parameter": "label", "return_type": "int",
                         "implementation_module": "field_math", "behavior": _guarded_difference()},
              "command": {"module": "field_command", "error_text": "Bad record", "error_exit": 4}}
    result = project_translation.translate(brief, tmp_path, MODEL, [], _chat(choice, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    assert result["layout_check"]["edges"] == {"field_command": ["field_math"], "field_math": []}
    assert result["behavior_traces"]["score"]["proposal"] == choice["public"]["behavior"]


def test_explicit_delegation_reaches_three_modules_and_propagates_the_named_refusal(tmp_path):
    brief = "Expose score(label: str) -> int from the importable module field_command."
    choice = {"outcome": "composed",
              "public": {"name": "score", "parameter": "label", "return_type": "int", "implementation_module": "field_api",
                         "behavior": {"kind": "delegate", "helper": "calculate", "parameter": "label", "exception": "ValueError"}},
              "helpers": [{"name": "calculate", "inputs": [{"name": "label", "type": "str"}], "return_type": "int",
                           "implementation_module": "field_math", "behavior": _guarded_difference()}],
              "command": {"module": "field_command", "error_text": "Bad record", "error_exit": 4}}
    result = project_translation.translate(brief, tmp_path, MODEL, [], _chat(choice, AGREE, AGREE, AGREE))
    assert result["code"] == "project:ready", result["residuals"]
    assert result["layout_check"]["edges"] == {"field_command": ["field_api"], "field_api": ["field_math"], "field_math": []}
    finalized = json.loads((tmp_path / "finalized.json").read_text())
    artifact = finalized["contract"]
    assert finalized["derivations"][1]["kind"] == "delegated_refusal"
    assert [row["holds"] for row in artifact["body"][0]["premises"]["relations"]] == [
        "(raised == 'ValueError') == (refuses(calculate, label))", "result == calculate(label)",
    ]
    assert "ast_template" not in artifact["body"][0]
    code, body = contract.ast_from_json(artifact["body"][0]["code"], "stmt", "*", contract.BODY_EXCLUDES)
    assert code == "ok"
    assert ast.unparse(body[0]) == "return calculate(label)"
    reference = premises.reference(artifact, "score")
    assert reference is not None and reference("11~0~4") == 7
    with pytest.raises(ValueError):
        reference("1~2~３")
    expression = "int(label.split('~')[0]) - int(label.split('~')[2])"
    code, tree = contract.json_from_ast(ast.parse(expression, mode="eval").body)
    assert code == "ok"
    code, artifact = contract.fill(artifact, "score.calculate", {"holes": {"result": tree}})
    assert code == "filled"
    code, source = contract.render_module(artifact)
    assert code == "ok"
    namespace = {}
    exec(compile(source, artifact["path"], "exec"), namespace)  # noqa: S102 — compiler output from test fixtures
    assert namespace["score"]("11~0~4") == 7
    with pytest.raises(ValueError):
        namespace["score"]("1~2~３")


@pytest.mark.parametrize(("helper_prose", "caller_prose", "finding"), [
    ("Return the length of payload.", "If helper refuses label, raise ValueError. Return helper(label).", "authoring:delegate_unwarranted"),
    ("If payload is without '=', raise TypeError. Return the length of payload.",
     "If helper refuses label, raise ValueError. Return helper(label).", "authoring:delegate_unwarranted"),
    ("If payload is without '=', raise ValueError. Return the length of payload.",
     "If helper refuses label, raise ValueError. Return helper(other).", "authoring:scaffold_scope"),
])
def test_delegation_refuses_unwarranted_exception_or_different_input(helper_prose, caller_prose, finding):
    spec = {"path": "direct_delegate.py", "doc": "Return a delegated measure.", "functions": [
        {"name": "caller", "inputs": {"label": "str", "other": "str"}, "returns": "int", "prose": caller_prose},
        {"name": "helper", "inputs": {"payload": "str"}, "returns": "int", "prose": helper_prose},
    ]}
    drafted = authoring.draft(spec, AUTHOR)
    assert drafted["outcome"] == "drafted", drafted["residuals"]
    artifact = drafted["contract"]
    for qualname in contract.call_order(artifact):
        status, artifact = premises.confirm(artifact, qualname, "Reviewed.", {**AUTHOR, "call": qualname})
        assert status == "confirmed"
    finalized = authoring.finalize(artifact)
    assert finalized["outcome"] == "refused"
    assert any(r["code"] == finding and r["function"] == "caller" for r in finalized["residuals"])


def test_guard_order_must_establish_partial_operations_before_use():
    choice = _guarded_difference()
    condition = choice["condition"]
    choice["condition"] = [*condition[4:8], *condition[:4], *condition[8:]]
    compiled = project_behavior.compile_behavior(choice, function="score", functions=FUNCTIONS)
    assert compiled["outcome"] == "refused"
    assert any(finding["why"] == "typed_unchecked_component" for finding in compiled["trace"]["refused"])


def test_integer_conversion_requires_ascii_even_without_splitting():
    proposal = {"kind": "expression", "steps": [{"kind": "parameter", "name": "label"}, {"kind": "to_integer"}]}
    compiled = project_behavior.compile_behavior(proposal, function="score", functions=FUNCTIONS)
    assert compiled["outcome"] == "refused"
    assert compiled["trace"]["refused"][0]["why"] == "typed_unchecked_integer"


@pytest.mark.parametrize("field,value", [("index", True), ("index", 16), ("delimiter", ""), ("delimiter", "123456789")])
def test_component_schema_rejects_invalid_bounds(field, value):
    proposal = _guarded_difference()
    proposal["steps"][1][field] = value
    compiled = project_behavior.compile_behavior(proposal, function="score", functions=FUNCTIONS)
    assert compiled["residuals"][0]["code"] == "project:behavior_shape"
