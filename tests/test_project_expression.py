"""Scoped expression forms require every typed operand before lowering."""

from uroboros.harness import local_calls, project_expression

CURRENT: dict = {"name": "rate", "inputs": {"label": "str", "factor": "int"}, "returns": "int"}
FUNCTIONS = {"rate": CURRENT,
             "adjust": {"inputs": {"value": "int", "ref": "str"}, "returns": "int"}}


def test_arithmetic_tree_requires_both_integer_operands():
    form = project_expression.form(CURRENT, FUNCTIONS)
    product = {"kind": "multiply", "left": {"kind": "length", "parameter": "label"},
               "right": {"kind": "parameter", "name": "factor"}}
    assert local_calls.matches({"kind": "tree", "root": product}, form)
    assert not local_calls.matches({"kind": "tree", "root": {"kind": "multiply", "left": product["left"]}}, form)
    assert not local_calls.matches({"kind": "tree", "root": {**product, "right": {"kind": "parameter", "name": "label"}}}, form)
    assert project_expression.steps(product, FUNCTIONS) == [
        {"kind": "parameter", "name": "label"}, {"kind": "length"},
        {"kind": "parameter", "name": "factor"}, {"kind": "multiply"},
    ]


def test_call_tree_lowers_in_declared_order_even_if_reply_reorders_keys():
    form = project_expression.form(CURRENT, FUNCTIONS)
    args = {"ref": {"kind": "parameter", "name": "label"}, "value": {"kind": "parameter", "name": "factor"}}
    call = {"kind": "call", "name": "adjust", "arguments": args}
    assert local_calls.matches({"kind": "tree", "root": call}, form)
    assert not local_calls.matches({"kind": "tree", "root": {**call, "name": "rate"}}, form)
    assert not local_calls.matches({"kind": "tree", "root": {**call, "arguments": {"ref": args["ref"]}}}, form)
    assert project_expression.steps(call, FUNCTIONS) == [
        {"kind": "parameter", "name": "factor"}, {"kind": "parameter", "name": "label"},
        {"kind": "call", "name": "adjust"},
    ]
