"""Finite exclusion obligations: correlation, typed identity, and bounded ignorance."""

import copy

import pytest

from tests.test_loop import WRITER, seated
from uroboros.harness import contract
from uroboros.harness.constraints import narrow


def schema(**domains):
    return {"type": "object", "properties": {"choices": {
        "type": "object", "properties": {name: {"enum": values} for name, values in domains.items()},
        "required": list(domains), "additionalProperties": False,
    }}, "required": ["choices"], "additionalProperties": False}


def test_eliminating_one_combination_keeps_its_labels_available_with_other_companions():
    original = schema(operator=["add", "subtract"], boundary=["open", "closed"])
    saved = copy.deepcopy(original)
    code, result, observation = narrow(original, [{"choices": {"operator": "add", "boundary": "open"}}])
    assert code == "narrowed"
    alternatives = result["properties"]["choices"]["anyOf"]
    rows = {(row["properties"]["operator"]["enum"][0], row["properties"]["boundary"]["enum"][0]) for row in alternatives}
    assert rows == {("add", "closed"), ("subtract", "open"), ("subtract", "closed")}
    assert observation == {"family": "finite_choices", "declared": 4, "surviving": 3, "eliminated": 1}
    assert original == saved


def test_exhaustion_is_distinct_from_a_search_that_was_not_performed():
    original = schema(side=["left", "right"])
    rejected = [{"choices": {"side": name}} for name in ("left", "right")]
    assert narrow(original, rejected)[0] == "no_remaining_choices"
    code, result, observation = narrow(original, rejected, limit=1)
    assert code == "unbounded" and result == original
    assert "surviving" not in observation


def test_partial_or_different_whole_reply_does_not_eliminate_an_assignment():
    original = schema(side=["left", "right"], count=["one", "two"])
    rejected = [{"choices": {"side": "left"}}, {"choices": {"side": "left", "count": "one"}, "other": True}, float("nan")]
    assert narrow(original, rejected)[0] == "unchanged"


def test_open_holes_prevent_an_exclusion_from_becoming_a_ban_on_the_choice():
    original = schema(side=["left", "right"])
    original["properties"]["holes"] = {"type": "object"}
    code, result, observation = narrow(original, [{"choices": {"side": "left"}, "holes": {"x": 1}}])
    assert code == "open_holes" and result == original
    assert observation == {"family": "open_ast"}


def test_numeric_equality_is_not_candidate_identity():
    code, result, _ = narrow(schema(value=[True, 1, 1.0]), [{"choices": {"value": True}}])
    assert code == "narrowed"
    values = result["properties"]["choices"]["properties"]["value"]["enum"]
    assert [type(value) for value in values] == [int, float]


@pytest.mark.parametrize("limit", [0, -1, True, None])
def test_invalid_budget_is_named(limit):
    with pytest.raises(ValueError, match="constraint_limit_invalid"):
        narrow(schema(value=["a"]), [], limit)


def test_real_writer_request_carries_the_correlated_remaining_choices():
    unit = seated("pairs.form.json")
    node = contract._find(unit, "read_settings.read_pair")[0]
    node["ast_template"]["code"][1]["value"]["func"]["attr"] = {"$slot": "trim_key"}
    node["ast_template"]["choices"]["trim_key"] = {"both": "strip", "left": "lstrip"}
    assert contract.contract_verdict(unit) == "ok"
    request = contract.call_payload(unit, "read_settings.read_pair", contract.MODELS[WRITER], "ollama",
                                    {"rejected": [{"choices": {"split_at": "first", "trim_key": "both"}}]})
    alternatives = request["payload"]["format"]["properties"]["choices"]["anyOf"]
    assert len(alternatives) == 3
    assert all(row["additionalProperties"] is False for row in alternatives)
