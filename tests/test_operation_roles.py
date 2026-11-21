"""Exercise operand-role recognition on actual compiled premises."""

import pytest

from uroboros.harness import operation_roles, premises


def compiled(
    *,
    cover="17 * result >= n",
    minimal="17 * (result - 1) < n",
    result_type="type(result) is int",
    domain="n >= 0",
    inputs=None,
    when=None,
    extra=(),
):
    relations = [
        {"id": name, "holds": holds, "when": (when or {}).get(name, []), "clause": "Source obligation"}
        for name, holds in [("r2", minimal), ("r3", result_type), ("r1", cover), *extra]
    ]
    node = {
        "function": "report",
        "domain": domain,
        "premises": {"status": "proposed", "inputs": inputs or {"n": "int"}, "relations": relations},
    }
    result = premises.compile_premises({"body": [node]}, "report")
    assert isinstance(result, dict), result
    return result


def test_roles_come_from_relations_and_keep_semantic_order():
    assert operation_roles.least_sufficient_count(compiled()) == {
        "operation": "least_sufficient_count",
        "quantity": "n",
        "capacity_per_unit": 17,
        "relations": ["r1", "r2", "r3"],
    }


def test_reversed_comparisons_and_commuted_products_preserve_roles():
    relations = compiled(
        cover="items <= result * 123",
        minimal="items > (result - 1) * 123",
        domain="0 <= items",
        inputs={"items": "int"},
    )
    assert operation_roles.least_sufficient_count(relations) == {
        "operation": "least_sufficient_count",
        "quantity": "items",
        "capacity_per_unit": 123,
        "relations": ["r1", "r2", "r3"],
    }


@pytest.mark.parametrize(
    "override",
    [
        {"cover": "17 * result > n"},
        {"cover": "17 * result <= n"},
        {"minimal": "17 * (result - 1) <= n"},
        {"minimal": "17 * (result + 1) < n"},
        {"minimal": "18 * (result - 1) < n"},
        {"minimal": "17 * (result - True) < n"},
        {"cover": "True * result >= n", "minimal": "True * (result - 1) < n"},
        {"cover": "0 * result >= n", "minimal": "0 * (result - 1) < n"},
        {"cover": "17.0 * result >= n", "minimal": "17.0 * (result - 1) < n"},
        {"cover": "n * result >= n"},
        {"cover": "17 * result >= n >= 0"},
        {"domain": None},
        {"domain": "n > 0"},
        {"domain": "n >= False"},
        {"domain": "n >= 0 and n < 99"},
        {"inputs": {"n": "float"}},
        {"inputs": {"n": "int", "m": "int"}, "minimal": "17 * (result - 1) < m"},
        {"inputs": {"result": "int"}, "domain": "result >= 0", "cover": "17 * result >= result", "minimal": "17 * (result - 1) < result"},
        {"result_type": "isinstance(result, int)"},
        {"result_type": "type(result) is str"},
        {"when": {"r3": [["n", ">=", 0]]}},
        {"when": {"r1": [["n", ">=", 0]]}},
        {"minimal": "17 * (result - 1) < after.n"},
        {"extra": [("r4", "result != 2")]},
    ],
)
def test_abstains_when_obligations_do_not_establish_the_supported_operation(override):
    assert operation_roles.least_sufficient_count(compiled(**override)) is None
