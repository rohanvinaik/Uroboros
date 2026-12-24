"""Direct set insertion preserves Python distinctions within the observer bounds."""

import ast
import json

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry import execute_selection
from tests.test_inquiry_candidate import _report, _unit
from uroboros.harness import contract, inquiry, inquiry_candidate, learning


@pytest.mark.parametrize("values,items", [
    ([], []),
    ([True, 1, 1.0], [{"type": "bool", "value": True}]),
    ([1, True, 1.0], [{"type": "int", "value": "1"}]),
    ([1.0, 1, True], [{"type": "float", "value": "0x1.0000000000000p+0"}]),
    ([-0.0, 0, False], [{"type": "float", "value": "-0x0.0p+0"}]),
    ([0, -0.0, False], [{"type": "int", "value": "0"}]),
    ([1, 1.5, 2], [{"type": "float", "value": "0x1.8000000000000p+0"},
                    {"type": "int", "value": "1"}, {"type": "int", "value": "2"}]),
    ([None, None], [{"type": "NoneType", "value": None}]),
    ([(1, ("x",)), (True, ("x",))], [{"type": "tuple", "items": [
        {"type": "int", "value": "1"}, {"type": "tuple", "items": [{"type": "str", "value": "x"}]}]}]),
])
def test_real_add_preserves_equality_and_the_first_stored_type(values, items):
    source = f"seen = set()\nfor value in {values!r}:\n    assert seen.add(value) is None\nresult = seen"
    assert inquiry.execution_policy(source) == "admitted"
    observed = inquiry._execute(source)
    assert observed == {"status": "returned", "value": {"type": "set", "items": items}}
    assert inquiry._observed(observed, "execute")


def test_add_preserves_aliases_and_evaluates_receiver_then_argument_once():
    source = """seen = set()
alias = seen
order = []
def receiver():
    order.append(1)
    return seen
def value():
    order.append(2)
    alias.add(3)
    return 4
returned = receiver().add(value())
assert returned is None
assert order == [1, 2]
assert alias == {3, 4}
result = seen
"""
    assert inquiry._execute(source) == {"status": "returned", "value": {"type": "set", "items": [
        {"type": "int", "value": "3"}, {"type": "int", "value": "4"}]}}


@pytest.mark.parametrize("receiver", ["None", "True", "1", "[]", "()", "{}", "''", "frozenset()", "set"])
def test_wrong_receiver_refuses_before_evaluating_arguments(receiver):
    observed = inquiry._execute(f"result = ({receiver}).add(1 / 0)")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:add_receiver"}
    assert not inquiry._observed(observed, "execute")


def test_valid_receiver_evaluates_argument_and_records_its_exception():
    observed = inquiry._execute("result = set().add(1 / 0)")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "ZeroDivisionError"
    assert inquiry._observed(observed, "execute")


@pytest.mark.parametrize("initial", ["set()", "set(range(128))", "set(range(127))\nseen.add(frozenset())"])
@pytest.mark.parametrize("value", ["[]", "{}", "set()", "([1],)"])
def test_unhashable_values_raise_even_at_capacity_and_with_equal_frozenset(initial, value):
    observed = inquiry._execute(f"seen = {initial}\nresult = seen.add({value})")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "TypeError"
    assert "unhashable" in observed["exception"]["message"]
    assert inquiry._observed(observed, "execute")


@pytest.mark.parametrize("initial", ["set()", "set(range(128))"])
@pytest.mark.parametrize("arguments", ["", "1, 2", "value=1", "receiver=1"])
def test_native_arity_and_keyword_errors_remain_observations_at_capacity(initial, arguments):
    observed = inquiry._execute(f"seen = {initial}\nresult = seen.add({arguments})")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "TypeError"
    assert inquiry._observed(observed, "execute")


@pytest.mark.parametrize("initial,value,expected", [
    (127, "127", 128), (128, "127", 128), (128, "True", 128),
    (128, "1.0", 128), (128, "-0.0", 128),
])
def test_capacity_allows_last_new_member_and_native_equal_duplicates(initial, value, expected):
    source = f"seen = set(range({initial}))\nassert seen.add({value}) is None\nresult = len(seen)"
    assert inquiry._execute(source) == {"status": "returned", "value": {"type": "int", "value": str(expected)}}


@pytest.mark.parametrize("source", [
    "seen = set(range(128))\nseen.add(128)\nresult = len(seen)",
    "seen = set(range(127))\ndef value():\n    seen.add(127)\n    return 128\nseen.add(value())\nresult = len(seen)",
])
def test_new_member_is_refused_at_capacity_including_argument_alias_mutation(source):
    observed = inquiry._execute(source)
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:collection_size"}
    assert not inquiry._observed(observed, "execute")


def test_argument_alias_mutation_to_capacity_still_allows_duplicate():
    source = """seen = set(range(127))
def value():
    seen.add(127)
    return 127
assert seen.add(value()) is None
result = len(seen)
"""
    assert inquiry._execute(source) == {"status": "returned", "value": {"type": "int", "value": "128"}}


def test_same_nan_object_is_a_duplicate_but_distinct_nan_is_not():
    source = """seen = set(range(127))
nan = float('nan')
seen.add(nan)
seen.add(nan)
assert len(seen) == 128
result = len(seen)
"""
    assert inquiry._execute(source) == {"status": "returned", "value": {"type": "int", "value": "128"}}
    observed = inquiry._execute(source + "\nseen.add(float('nan'))")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:collection_size"}


@pytest.mark.parametrize("expression,code", [
    ("set().add", "inquiry:attribute_not_allowed"),
    ("set().add.__call__(1)", "inquiry:call_not_allowed"),
    ("getattr(set(), 'add')(1)", "inquiry:call_not_allowed"),
    ("set().update([1])", "inquiry:call_not_allowed"),
    ("set().add(*[1])", "inquiry:syntax_not_allowed:Starred"),
    ("set().add(**{})", "inquiry:unpacking_not_allowed"),
    ("_add(set(), 1)", "inquiry:call_not_allowed"),
])
def test_other_method_access_and_unpacking_remain_refused_before_runtime(monkeypatch, expression, code):
    monkeypatch.setattr(inquiry, "_runtime", lambda *args: pytest.fail("unsupported source must not run"))
    source = "result = " + expression
    assert inquiry.execution_policy(source) == code
    assert inquiry.execution_diagnostics(source)["code"] == code
    assert inquiry._execute(source) == {"status": "refused", "code": code}


def test_expression_mode_stays_closed_and_classes_cannot_grant_add():
    assert inquiry.expression_policy("set().add(1)") == "inquiry:call_not_allowed"
    assert inquiry._execute("class Seen(set):\n    pass\nresult = Seen().add(1)")["status"] == "refused"
    assert inquiry._execute("seen = set()\nmethod = seen.add\nresult = method(1)")["status"] == "refused"


def test_private_worker_refuses_subclass_dispatch_and_prevents_growth():
    # These host-only adversarial objects cannot be created by admitted source.
    tree = ast.parse(inquiry._WORKER)
    definitions: list[ast.stmt] = [node for node in tree.body if isinstance(node, (ast.FunctionDef, ast.ClassDef))
                                 and node.name in {"Limit", "bounded", "add_receiver", "add"}]
    namespace = {}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), "<worker-helper-test>", "exec"), namespace)  # noqa: S102 - trusted worker definitions only

    class Seen(set):
        def add(self, item):
            pytest.fail("subclass method must never run")

        def __len__(self):
            raise AssertionError("subclass length must never run")

    with pytest.raises(namespace["Limit"], match="^add_receiver$"):
        namespace["add"](Seen(), 1)
    seen = set(range(128))
    with pytest.raises(namespace["Limit"], match="^collection_size$"):
        namespace["add"](seen, 128)
    assert seen == set(range(128))


@pytest.mark.parametrize("operation", ["compile", "execute"])
def test_add_repair_reaches_candidate_fill_and_fresh_learning_observation(tmp_path, operation):
    unit = _unit("def f(items: list) -> int:\n    pass")
    unit["body"][0]["premises"] = {"status": "proposed", "inputs": {"items": "list"}, "relations": [
        {"id": "shape", "when": [], "holds": "isinstance(result, int)", "clause": "Return an integer."},
    ]}
    source = "def f(items: list) -> int:\n    seen = set()\n    for lo, hi in items:\n        for value in range(lo, hi):\n            seen.add(value)\n    return len(seen)\nresult = f([[1, 4], [3, 6]])"
    report = _report(unit, [source], tmp_path, operation=operation)
    candidate = inquiry_candidate.select(unit, "f", report)
    assert candidate["status"] == "proposed"
    status, filled = contract.fill(unit, "f", candidate["reply"])
    assert status == "filled" and filled == candidate["contract"]
    observed = learning.observe(unit, "f", candidate["reply"], "f([[1, 4], [3, 6]])")
    assert observed["status"] == "observed", observed
    assert observed["record"]["observed"] == {"returns": "5"}
    assert "judgment" not in observed


@pytest.mark.parametrize("changed", ["POLICY", "_WORKER"])
def test_changed_policy_or_worker_invalidates_prior_facts_before_reexecution(tmp_path, monkeypatch, changed):
    unit = _unit("def f(items: list) -> int:\n    pass")
    definition = "def f(items: list) -> int:\n    seen = set()\n    for value in items:\n        seen.add(value)\n    return len(seen)"
    reply = execute_selection(definition, "f([True, 1, 2])")
    original = getattr(inquiry, changed)
    with monkeypatch.context() as old:
        old.setattr(inquiry, changed, "bounded-experiments/7" if changed == "POLICY" else original + "\n")
        first = inquiry.investigate(unit, "f", {}, tmp_path / "first", contract.DEFAULT_MODEL,
                                    chat=FakeChat(reply), budget=1)
    chat = FakeChat(reply)
    second = inquiry.investigate(unit, "f", {}, tmp_path / "second", contract.DEFAULT_MODEL,
                                 chat=chat, budget=1, memory=first)
    assert first["episodes"][0]["status"] == "observed"
    assert second["episodes"][0]["status"] == "observed"
    assert second["scope"] != first["scope"]
    assert second["runtime"]["policy"] == "bounded-experiments/8"
    assert len(second["knowledge"]["facts"]) == 1
    prompt = json.JSONDecoder().raw_decode(chat.payloads[0]["messages"][0]["content"])[0]
    assert any("direct set.add" in method for method in prompt["execute"]["methods"])
    assert "set.add" in prompt["construction_task"]
    assert prompt["knowledge"]["facts"] == []


def test_add_receiver_remedy_names_the_real_capability():
    feedback = inquiry._feedback(
        {"status": "refused", "code": "inquiry:runtime_limit:add_receiver"})
    assert feedback is not None and "exact builtin set receiver" in feedback
