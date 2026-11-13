"""Collection experiments retain Python effects inside the bounded observer."""

import pytest

from tests.test_inquiry import investigate, selection
from uroboros.harness import inquiry


def observe(tmp_path, source):
    result, _ = investigate(tmp_path, selection("execute", source))
    return result, result["episodes"][0]["observation"]


def test_append_observes_aliases_none_and_typed_values(tmp_path):
    result, observation = observe(tmp_path, "values = []\nalias = values\nreturned = values.append(True)\nvalues.append(1)\nresult = (alias, returned)")
    assert observation == {"status": "returned", "value": {"type": "tuple", "items": [
        {"type": "list", "items": [{"type": "bool", "value": True}, {"type": "int", "value": "1"}]},
        {"type": "NoneType", "value": None},
    ]}}
    assert result["knowledge"]["facts"][0]["observation"] == observation


def test_nested_receiver_and_local_algorithm_reach_runtime(tmp_path):
    source = """def collect(values):
    buckets = [[]]
    for value in values:
        buckets[0].append((value, value + 1))
    return buckets[0]
result = collect([2, 4])
assert result == [(2, 3), (4, 5)]
"""
    _, observed = observe(tmp_path, source)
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
    result, observed = observe(tmp_path, source)
    assert observed["status"] == "refused"
    assert result["knowledge"]["facts"] == []


@pytest.mark.parametrize("receiver", ["None", "True", "1", "'text'", "{}", "()", "list"])
def test_receiver_must_be_an_exact_list(tmp_path, receiver):
    result, observed = observe(tmp_path, f"value = {receiver}\nresult = value.append(1)")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:append_receiver"}
    assert result["knowledge"]["facts"] == []


@pytest.mark.parametrize("call", ["values.append()", "values.append(1, 2)", "values.append(value=1)"])
def test_builtin_arity_errors_are_observed_not_successes(tmp_path, call):
    _, observed = observe(tmp_path, f"values = []\nresult = {call}")
    assert observed["status"] == "raised" and observed["exception"]["type"] == "TypeError"


@pytest.mark.parametrize("count, status", [(0, "returned"), (128, "returned"), (129, "refused")])
def test_append_capacity_is_checked_before_growth(tmp_path, count, status):
    source = f"values = []\nfor i in range({min(count, 128)}):\n    values.append(i)\n"
    source += "values.append(128)\n" if count == 129 else ""
    result, observed = observe(tmp_path, source + "result = values")
    assert observed["status"] == status
    if status == "refused":
        assert observed["code"] == "inquiry:runtime_limit:collection_size"
        assert result["knowledge"]["facts"] == []
    else:
        assert len(observed["value"]["items"]) == count


def test_cycles_are_bounded_and_expression_mode_stays_closed(tmp_path):
    result, observed = observe(tmp_path, "values = []\nvalues.append(values)\nresult = values")
    assert observed == {"status": "refused", "code": "inquiry:runtime_limit:value_depth"}
    assert not result["knowledge"]["facts"]
    assert inquiry.expression_policy("[].append(1)") == "inquiry:call_not_allowed"
