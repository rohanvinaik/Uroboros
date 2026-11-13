"""Collection experiments retain Python effects inside the bounded observer."""

import pytest

from tests.test_inquiry import execute_selection, investigate
from tests.test_inquiry_candidate import _unit
from uroboros.harness import inquiry, inquiry_schema


def observe(source):
    return inquiry._execute(source)


def test_append_observes_aliases_none_and_typed_values(tmp_path):
    observation = observe("values = []\nalias = values\nreturned = values.append(True)\nvalues.append(1)\nresult = (alias, returned)")
    assert observation == {"status": "returned", "value": {"type": "tuple", "items": [
        {"type": "list", "items": [{"type": "bool", "value": True}, {"type": "int", "value": "1"}]},
        {"type": "NoneType", "value": None},
    ]}}
    assert inquiry._observed(observation, "execute")


@pytest.mark.parametrize("receiver", ["1", "None", "'text'", "list"])
def test_unsupported_append_receiver_is_refused_before_raising_argument(receiver):
    observed = observe(f"result = ({receiver}).append(1 / 0)")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:append_receiver"}
    assert not inquiry._observed(observed, "execute")


def test_unsupported_receiver_prevents_side_effecting_argument_call():
    source = """events = []
def argument():
    events.append('called')
    raise ValueError('argument ran')
result = (1).append(argument())
"""
    assert observe(source) == {"status": "refused", "code": "inquiry:runtime_limit:append_receiver"}


@pytest.mark.parametrize("values", ["[]", "[0] * 128"])
def test_valid_receiver_preserves_real_argument_exception_before_capacity_check(values):
    observed = observe(f"values = {values}\nresult = values.append(1 / 0)")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "ZeroDivisionError"
    assert inquiry._observed(observed, "execute")


def test_append_evaluates_receiver_and_argument_once_in_order():
    source = """values = []
events = []
def receiver():
    events.append('receiver')
    return values
def argument():
    events.append('argument')
    return 7
returned = receiver().append(argument())
assert events == ['receiver', 'argument']
assert values == [7]
assert returned is None
result = (values, events, returned)
"""
    assert observe(source) == {"status": "returned", "value": {"type": "tuple", "items": [
        {"type": "list", "items": [{"type": "int", "value": "7"}]},
        {"type": "list", "items": [{"type": "str", "value": "receiver"}, {"type": "str", "value": "argument"}]},
        {"type": "NoneType", "value": None},
    ]}}


def test_nested_receiver_and_local_algorithm_reach_runtime(tmp_path):
    source = """def collect(values):
    buckets = [[]]
    for value in values:
        buckets[0].append((value, value + 1))
    return buckets[0]
result = collect([2, 4])
assert result == [(2, 3), (4, 5)]
"""
    observed = observe(source)
    assert observed["status"] == "returned"
    assert observed["value"]["type"] == "list"
    assert [item["items"][0]["value"] for item in observed["value"]["items"]] == ["2", "4"]


@pytest.mark.parametrize("source", [
    "values = []\nresult = values.append", "values = []\nresult = values.__class__",
    "values = []\nvalues.extend([1])\nresult = values",
    "values = []\nvalues.append.__call__(1)\nresult = values",
    "values = []\nvalues.append = int\nresult = values",
])
def test_attribute_capability_does_not_extend_beyond_direct_append(tmp_path, source):
    observed = observe(source)
    assert observed["status"] == "refused"
    assert not inquiry._observed(observed, "execute")


@pytest.mark.parametrize("receiver", ["None", "True", "1", "'text'", "{}", "()", "list"])
def test_receiver_must_be_an_exact_list(tmp_path, receiver):
    observed = observe(f"value = {receiver}\nresult = value.append(1)")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:append_receiver"}
    assert not inquiry._observed(observed, "execute")


@pytest.mark.parametrize("call", ["values.append()", "values.append(1, 2)", "values.append(value=1)"])
def test_builtin_arity_errors_are_observed_not_successes(tmp_path, call):
    observed = observe(f"values = []\nresult = {call}")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "TypeError"


@pytest.mark.parametrize("count, status", [(0, "returned"), (128, "returned"), (129, "refused")])
def test_append_capacity_is_checked_before_growth(tmp_path, count, status):
    source = f"values = []\nfor i in range({min(count, 128)}):\n    values.append(i)\n"
    source += "values.append(128)\n" if count == 129 else ""
    observed = observe(source + "result = values")
    assert observed["status"] == status
    if status == "refused":
        assert observed["code"] == "inquiry:runtime_limit:collection_size"
        assert not inquiry._observed(observed, "execute")
    else:
        assert len(observed["value"]["items"]) == count


def test_cycles_are_bounded_and_expression_mode_stays_closed(tmp_path):
    observed = observe("values = []\nvalues.append(values)\nresult = values")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:value_depth"}
    assert not inquiry._observed(observed, "execute")
    assert inquiry.expression_policy("[].append(1)") == "inquiry:call_not_allowed"


@pytest.mark.parametrize("body, status", [
    ("alias = items\n    returned = items.append(True)\n    items.append(1)\n    return (alias, returned)", "returned"),
    ("return items.append()", "raised"),
    ("return (1).append(1)", "refused"),
])
def test_fixed_interface_append_experiments_retain_only_actual_observations(tmp_path, body, status):
    unit = _unit()
    frame = inquiry_schema.frame(unit, "f")
    result, _ = investigate(tmp_path, execute_selection(frame["prefix"] + body, "f([])"), unit=unit)
    observed = result["episodes"][0]["observation"]
    assert observed["status"] == status
    facts = result["knowledge"]["facts"]
    if status == "refused":
        assert observed["code"] == "inquiry:runtime_limit:append_receiver"
        assert facts == []
    else:
        assert [fact["observation"] for fact in facts] == [observed]
        if status == "returned":
            assert observed["value"] == {"type": "tuple", "items": [
                {"type": "list", "items": [{"type": "bool", "value": True}, {"type": "int", "value": "1"}]},
                {"type": "NoneType", "value": None},
            ]}
        else:
            assert observed["exception"]["type"] == "TypeError"
