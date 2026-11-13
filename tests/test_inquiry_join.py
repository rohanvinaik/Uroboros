"""One typed direct string method; no generic attribute or iterator capability."""

import ast
import json

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate import _report, _unit
from uroboros.harness import contract, inquiry, inquiry_candidate, learning


@pytest.mark.parametrize("separator,items,expected", [
    ("", [], ""), ("x", (), ""), ("-", ["one"], "one"),
    ("", ["", "a", ""], "a"), ("::", ("a", "", "b"), "a::::b"),
    ("/", "abc", "a/b/c"), ("/", "", ""), ("🌿", ["é", "雪", ""], "é🌿雪🌿"),
])
def test_real_join_observes_empty_singleton_separator_unicode_and_order(separator, items, expected):
    source = f"result = {separator!r}.join({items!r})"
    assert inquiry.execution_policy(source) == "admitted"
    observed = inquiry._execute(source)
    assert observed == {"status": "returned", "value": {"type": "str", "value": expected}}
    assert inquiry._observed(observed, "execute")


def test_join_preserves_aliases_and_evaluates_receiver_before_argument():
    source = """items = ['first', 'second']
alias = items
order = []
def separator():
    order.append(1)
    return '|'
def values():
    order.append(2)
    return items
joined = separator().join(values())
assert alias == ['first', 'second']
assert items == ['first', 'second']
assert order == [1, 2]
result = joined
"""
    assert inquiry._execute(source) == {"status": "returned", "value": {"type": "str", "value": "first|second"}}


def test_receiver_refusal_precedes_argument_evaluation():
    observed = inquiry._execute("result = (1).join(1 / 0)")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:join_receiver"}
    assert not inquiry._observed(observed, "execute")
    observed = inquiry._execute("result = ''.join(1 / 0)")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "ZeroDivisionError"


@pytest.mark.parametrize("expression,code", [
    ("''.join()", "inquiry:join_shape"), ("''.join([], [])", "inquiry:join_shape"),
    ("''.join(iterable=[])", "inquiry:join_shape"), ("''.join(*[[]])", "inquiry:join_shape"),
    ("''.join(**{})", "inquiry:join_shape"),
    ("''.join", "inquiry:attribute_not_allowed"),
    ("''.join.__call__([])", "inquiry:call_not_allowed"),
    ("getattr('', 'join')([])", "inquiry:call_not_allowed"),
    ("''.upper()", "inquiry:call_not_allowed"),
    ("''.join(x for x in [])", "inquiry:syntax_not_allowed:GeneratorExp"),
])
def test_static_join_shape_and_forbidden_access_do_not_execute(monkeypatch, expression, code):
    monkeypatch.setattr(inquiry, "_runtime", lambda *args: pytest.fail("refused capability must not execute"))
    source = "result = " + expression
    assert inquiry.execution_policy(source) == code
    assert inquiry.execution_diagnostics(source)["code"] == code
    assert inquiry._execute(source) == {"status": "refused", "code": code}


@pytest.mark.parametrize("receiver", ["None", "True", "1", "[]", "()", "{}", "str"])
def test_real_receiver_requires_exact_builtin_string(receiver):
    observed = inquiry._execute(f"result = ({receiver}).join([])")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:join_receiver"}
    assert not inquiry._observed(observed, "execute")


@pytest.mark.parametrize("iterable", ["None", "True", "1", "{}", "set()", "range(2)", "str"])
def test_real_iterable_requires_exact_list_tuple_or_string(iterable):
    observed = inquiry._execute(f"result = ''.join({iterable})")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:join_iterable"}
    assert not inquiry._observed(observed, "execute")


@pytest.mark.parametrize("item", ["None", "True", "1", "1.0", "[]", "()", "{}", "str"])
def test_real_items_require_exact_strings(item):
    observed = inquiry._execute(f"result = ''.join(['a', {item}])")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:join_item"}
    assert not inquiry._observed(observed, "execute")


@pytest.mark.parametrize("expression,length,code", [
    ("''.join(['a' * 1024, 'b' * 1024])", 2048, None),
    ("'-'.join(['a' * 1024, 'b' * 1024])", None, "string_size"),
    ("('🌿' * 2048).join(['', ''])", 2048, None),
    ("('🌿' * 2048).join(['', 'x'])", None, "string_size"),
    ("''.join(['a' * 16] * 128)", 2048, None),
    ("''.join(['a'] * 129)", None, "sequence_size"),
    ("''.join('a' * 2048)", 2048, None),
    ("'-'.join('a' * 1025)", None, "string_size"),
    ("''.join(['a' * 2049])", None, "sequence_size"),
])
def test_real_join_and_existing_value_limits_check_exact_boundaries(expression, length, code):
    observed = inquiry._execute("result = " + expression)
    if code is None:
        assert observed["status"] == "returned" and observed["value"]["type"] == "str"
        assert len(observed["value"]["value"]) == length
    else:
        assert observed == {"status": "refused", "code": "inquiry:runtime_limit:" + code}
        assert not inquiry._observed(observed, "execute")


def test_private_worker_helper_refuses_subclasses_without_dispatch():
    # Exercise the exact worker definitions with host-only adversarial objects.
    # Those objects cannot be constructed in the admitted source language.
    tree = ast.parse(inquiry._WORKER)
    definitions: list[ast.stmt] = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in {"Limit", "bounded", "join_receiver", "join"}]
    namespace = {}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), "<worker-helper-test>", "exec"), namespace)  # noqa: S102 - only the trusted worker definitions under test

    class String(str):
        def join(self, values):
            pytest.fail("subclass method must never be called")

        def __len__(self):
            raise AssertionError("subclass length must never be called")

    class Values(list):
        def __iter__(self):
            pytest.fail("subclass iterator must never be called")

    class Iterator:
        def __iter__(self):
            pytest.fail("arbitrary iterator must never be called")

    for receiver, values, code in [(String(''), [], "join_receiver"), ('', Values(), "join_iterable"),
                                    ('', Iterator(), "join_iterable"), ('', [String('x')], "join_item")]:
        with pytest.raises(namespace["Limit"], match="^" + code + "$"):
            namespace["join"](receiver, values)


def test_expression_mode_methods_and_source_class_definitions_remain_closed():
    for expression in ["''.join([])", "''.join()", "[].append(1)"]:
        assert inquiry.expression_policy(expression) == "inquiry:call_not_allowed"
    source = "class Text(str):\n    pass\nresult = Text('').join([])"
    assert inquiry._execute(source)["status"] == "refused"
    assert inquiry._execute("result = _join('', [])")["status"] == "refused"


@pytest.mark.parametrize("operation", ["compile", "execute"])
def test_join_source_reaches_ordinary_candidate_fill_without_behavior_promotion(tmp_path, operation):
    unit = _unit("def f(items: list) -> str:\n    pass")
    unit["body"][0]["premises"] = {"status": "proposed", "inputs": {"items": "list"}, "relations": [
        {"id": "shape", "when": [], "holds": "isinstance(result, str)", "clause": "Return a string."},
    ]}
    source = "def f(items: list) -> str:\n    return ','.join(items)\nresult = f(['a', 'b'])"
    report = _report(unit, [source], tmp_path, operation=operation)
    candidate = inquiry_candidate.select(unit, "f", report)
    assert candidate["status"] == "proposed"
    assert candidate["provenance"]["standing"] == "proposed"
    assert candidate["provenance"]["operation"] == operation
    status, filled = contract.fill(unit, "f", candidate["reply"])
    assert status == "filled" and filled == candidate["contract"]
    observed = learning.observe(unit, "f", candidate["reply"], "f(['a', 'b'])")
    assert observed["status"] == "observed", observed
    assert observed["record"]["observed"] == {"returns": "'a,b'"}
    assert "judgment" not in observed


def test_join_disclosures_and_static_remedy_reach_next_actual_request(tmp_path):
    unit = _unit("def f(items: list) -> str:\n    pass")
    source = "def f(items: list) -> str:\n    return ''.join()"
    answer = {"operation": "compile", "source": source, "claim": "Investigate joining.", "revision_of": None}
    chat = FakeChat(json.dumps({"answer": answer}), json.dumps({"answer": {"operation": "stop", "source": "", "claim": "No further experiment.", "revision_of": None}}))
    report = inquiry.investigate(unit, "f", {}, tmp_path / "inquiry", contract.DEFAULT_MODEL, chat=chat, budget=2)
    prompt = json.JSONDecoder().raw_decode(chat.payloads[1]["messages"][0]["content"])[0]
    assert report["runtime"]["policy"] == "bounded-experiments/7"
    assert any("direct str.join" in method for method in prompt["execute"]["methods"])
    diagnostic = prompt["construction_feedback"]["residuals"][0]
    assert diagnostic["code"] == "inquiry_candidate:execution_policy:inquiry:join_shape"
    assert "exactly one positional" in diagnostic["reason"]
    assert diagnostic["diagnostics"]["diagnostics"][0]["snippet"] == "''.join()"
    assert report["knowledge"]["facts"][0]["observation"] == {"status": "compiled", "executed": False}
