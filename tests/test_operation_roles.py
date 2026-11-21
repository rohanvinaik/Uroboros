"""Exercise operand-role recognition on actual compiled premises."""

import ast
import runpy
from pathlib import Path

import pytest

from uroboros.harness import (
    authoring,
    contract,
    inquiry_slots,
    operation_roles,
    premises,
)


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


def median_compiled(name="values", *, changes=None, domain=None, input_kind="list", when=None):
    defaults = {
        "state": f"after.{name} == {name}",
        "at_or_below": f"raised is not None or sum(x <= result for x in {name}) > (len({name}) - 1) // 2",
        "empty": f"(raised == 'ValueError') == (len({name}) == 0)",
        "kind": "type(result) is int",
        "below": f"raised is not None or sum(y < result for y in {name}) <= (len({name}) - 1) // 2",
    }
    relations = [
        {"id": role, "holds": holds, "when": (when or {}).get(role, []), "clause": "Source obligation"}
        for role, holds in {**defaults, **(changes or {})}.items()
    ]
    domain = domain if domain is not None else f"all(isinstance(member, int) and not isinstance(member, bool) for member in {name})"
    node = {
        "function": "report",
        "domain": domain,
        "premises": {"status": "proposed", "inputs": {name: input_kind}, "relations": relations},
    }
    result = premises.compile_premises({"body": [node]}, "report")
    assert isinstance(result, dict), result
    return result


@pytest.mark.parametrize("name", ["values", "specimens"])
def test_median_roles_follow_rank_and_effect_obligations(name):
    assert operation_roles.lower_median(median_compiled(name)) == {
        "operation": "lower_median",
        "collection": name,
        "rank": "lower_middle",
        "duplicates": "count_each",
        "relations": ["below", "at_or_below", "kind", "empty", "state"],
    }


@pytest.mark.parametrize("override", [
    {"input_kind": "tuple"},
    {"domain": "True"},
    {"domain": "all(isinstance(member, int) for member in values)"},
    {"domain": "all(isinstance(int, int) and not isinstance(int, bool) for int in values)"},
    {"changes": {"state": "len(after.values) == len(values)"}},
    {"changes": {"empty": "(raised == 'TypeError') == (len(values) == 0)"}},
    {"changes": {"empty": "(raised == 'ValueError') == (len(values) == 1)"}},
    {"changes": {"kind": "type(result) is str"}},
    {"changes": {"below": "sum(y < result for y in values) <= (len(values) - 1) // 2"}},
    {"changes": {"below": "raised is not None or sum(result < result for result in values) <= (len(values) - 1) // 2"}},
    {"changes": {"below": "raised is not None or sum(y < result for y in values) <= len(values) // 2"}},
    {"changes": {"below": "raised is not None or sum(y < result for y in values) <= (len(values) - True) // 2"}},
    {"changes": {"at_or_below": "raised is not None or sum(x <= result for x in values) >= (len(values) - 1) // 2"}},
    {"changes": {"at_or_below": "raised is not None or sum(x <= result for x in set(values)) > (len(values) - 1) // 2"}},
    {"changes": {"extra": "result != 2"}},
    {"when": {"kind": [["values", "!=", 0]]}},
])
def test_median_abstains_if_any_obligation_is_unsupported(override):
    assert operation_roles.lower_median(median_compiled(**override)) is None


def test_median_authoring_binds_the_rank_to_the_open_expression():
    exhibit = Path(__file__).resolve().parents[1] / "experiments" / "assisted-median"
    prose = (exhibit / "request.txt").read_text()
    qualname = "lower_median"
    inputs = {"values": "list"}
    seed = median_compiled()
    clauses = {"state": "Leave the input list and its order unchanged.", "kind": "Return an exact built-in int.",
               "empty": "For an empty list, raise ValueError."}
    rank_clause = "For a nonempty list, return the element at zero-based index (len(values) - 1) // 2 in ascending order, counting duplicates separately."
    raw = [{"id": r["id"], "when": r["when"], "holds": r["holds"], "clause": clauses.get(r["id"], rank_clause)} for r in seed["relations"]]
    form = {
        "format": contract.FORMAT, "path": "median.py", "doc": prose, "imports": [], "objects": [],
        "test_imports": [f"from median import {qualname}"],
        "body": [{"function": qualname, "domain": seed["domain"], "doc": {"prose": prose, "operations": []},
                  "objects": [], "combines": [], "functions": [], "intent_test": {"source": None, "covers": [], "never": []},
                  "premises": {"status": "proposed", "inputs": inputs, "relations": raw,
                               "authored": {"kind": "person", "model": None, "call": "test-author"}},
                  "signature": None, "code": None, "ast_template": authoring._template(authoring._signature(inputs, "int"))}],
    }
    status, unit = contract.seat_contract(form)
    assert status == "ok"
    status, unit = premises.confirm(unit, qualname, "reviewer", {"kind": "person", "model": None, "call": "test-review"})
    assert status == "confirmed"
    finalized = authoring.finalize(unit)
    assert finalized["outcome"] == "written", finalized["residuals"]
    seated = finalized["contract"]
    intent = contract.call_context(seated, qualname)["function"]["writer_intent"]
    [role] = intent["operations"]
    assert role == {"cell": "result", **operation_roles.lower_median(seed)}

    checker = runpy.run_path(str(exhibit / "check.py"))["check"]
    sorted_copy = inquiry_slots.render(seated, qualname, {"result": "sorted(values)[(len(values) - 1) // 2]"})
    assert sorted_copy["status"] == "rendered", sorted_copy["code"]
    rank_selection = "min(a for a in values if sum(b <= a for b in values) > (len(values) - 1) // 2)"
    status, expression = contract.json_from_ast(ast.parse(rank_selection, mode="eval").body)
    assert status == "ok"
    status, selected = contract.fill(seated, qualname, {"holes": {"result": expression}})
    assert status == "filled"
    for filled in (sorted_copy["contract"], selected):
        status, source = contract.render_module(filled)
        assert status == "ok"
        namespace: dict = {}
        exec(source, namespace)  # noqa: S102 — execute the two fixed test fixtures
        assert checker(namespace[qualname]) == 96


def _count_frame(quantity="orders", capacity=17):
    return {
        "name": "sheets",
        "prose": "The whole order must fit. Use the fewest\n sheets. Return an integer.",
        "inputs": {quantity: "int"},
        "returns": "int",
        "operation": {
            "kind": "least_sufficient_count",
            "quantity": quantity,
            "capacity_per_unit": capacity,
            "clauses": {
                "cover": "The whole order must fit.",
                "minimal": "Use the fewest sheets.",
                "whole": "Return an integer.",
            },
        },
    }


def _compile_lowering(frame):
    lowered = operation_roles.lower_from_frame(frame)
    assert isinstance(lowered, dict), lowered
    assert set(lowered) == {"domain", "premises"}
    assert set(lowered["premises"]) == {"status", "inputs", "relations"}
    assert lowered["premises"]["status"] == "proposed"
    assert {row["id"]: row["clause"] for row in lowered["premises"]["relations"]} == frame["operation"]["clauses"]
    built = premises.compile_premises({"body": [{"function": frame["name"], **lowered}]}, frame["name"])
    assert isinstance(built, dict), built
    return built


@pytest.mark.parametrize("capacity", [17, 2**15000], ids=["ordinary", "beyond-decimal-rendering-limit"])
def test_explicit_count_proposal_lowers_to_proposed_recognizable_premises(capacity):
    frame = _count_frame(capacity=capacity)
    del frame["returns"]
    assert operation_roles.least_sufficient_count(_compile_lowering(frame)) == {
        "operation": "least_sufficient_count",
        "quantity": "orders",
        "capacity_per_unit": capacity,
        "relations": ["cover", "minimal", "whole"],
    }


def test_explicit_median_proposal_renames_a_colliding_generator_binding():
    rank = "Return the lower middle value, counting each duplicate."
    clauses = {
        "below": rank,
        "at_or_below": rank,
        "kind": "Return an exact integer.",
        "empty": "Raise ValueError on empty input.",
        "state": "Preserve the input and its order.",
    }
    frame = {
        "name": "lower_median",
        "prose": " ".join(clauses.values()),
        "inputs": {"member": "list"},
        "returns": "int",
        "operation": {"kind": "lower_median", "collection": "member", "clauses": clauses},
    }
    assert operation_roles.lower_median(_compile_lowering(frame)) == {
        "operation": "lower_median",
        "collection": "member",
        "rank": "lower_middle",
        "duplicates": "count_each",
        "relations": ["below", "at_or_below", "kind", "empty", "state"],
    }
    assert operation_roles.lower_from_frame({**frame, "name": "ValueError"}) == "authoring:operation:role"


@pytest.mark.parametrize("field,value,code", [
    ("quantity", "result", "role"),
    ("quantity", "another_input", "role"),
    ("quantity", "sum", "role"),
    ("quantity", "if", "role"),
    ("quantity", "open", "role"),
    ("quantity", "n.x", "role"),
    ("quantity", ["orders"], "role"),
    ("capacity_per_unit", True, "capacity"),
    ("capacity_per_unit", 17.0, "capacity"),
    ("capacity_per_unit", 0, "capacity"),
    ("capacity_per_unit", -4, "capacity"),
    ("kind", "ordinary_count", "kind"),
    ("extra", "unrecognized", "shape"),
])
def test_explicit_count_proposals_refuse_invalid_operation_fields(field, value, code):
    frame = _count_frame()
    if field == "quantity" and isinstance(value, str) and value != "another_input":
        frame["inputs"] = {value: "int"}
    frame["operation"][field] = value
    assert operation_roles.lower_from_frame(frame) == f"authoring:operation:{code}"


@pytest.mark.parametrize("clause", ["fewest order", "   ", "nteger", None, "USE THE FEWEST SHEETS."])
def test_explicit_proposals_require_a_contiguous_source_clause(clause):
    frame = _count_frame()
    frame["operation"]["clauses"]["minimal"] = clause
    assert operation_roles.lower_from_frame(frame) == "authoring:operation:clauses"


def test_explicit_proposals_require_exact_clauses_and_frame_types():
    frame = _count_frame()
    assert operation_roles.lower_from_frame({**frame, "returns": "str"}) == "authoring:operation:returns"
    assert operation_roles.lower_from_frame({**frame, "name": "len"}) == "authoring:operation:role"
    assert operation_roles.lower_from_frame({**frame, "inputs": {"orders": "int", "extra": "int"}}) == "authoring:operation:role"
    missing = frame["operation"]["clauses"].pop("whole")
    assert operation_roles.lower_from_frame(frame) == "authoring:operation:clauses"
    frame["operation"]["clauses"].update(whole=missing, unrelated=missing)
    assert operation_roles.lower_from_frame(frame) == "authoring:operation:clauses"
    del frame["operation"]
    assert operation_roles.lower_from_frame(frame) == "authoring:operation:missing"
