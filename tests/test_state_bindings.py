"""Contract-level state references compile before any candidate is written."""

import copy

import pytest

from uroboros.harness import state_bindings, state_contract

PROSE = (
    "Write a value with a lifetime.\n"
    "Save the remaining lifetime at capture.\n"
    "Restore the saved lifetime under the destination clock.\n"
    "Read the value while its restored lifetime remains."
)
SIGNATURES = {
    "put": "(self, now: int, ttl: int) -> None",
    "save": "(self, name: str, *, now: int) -> None",
    "restore": "(self, name: str, now: int) -> bool",
    "read_at": "(self, now: int) -> str | None",
}


def literal(value):
    return {"literal": value}


def case(name):
    return {"case": name}


def ref(name, *alternatives):
    term = {"ref": name}
    if alternatives:
        term["alternatives"] = list(alternatives)
    return term


def op(name, *args):
    return {"op": name, "args": list(args)}


def binding(name, subject, phase, value, line):
    return {
        "id": name,
        "subject": subject,
        "phase": phase,
        "value": value,
        "source_lines": [line],
    }


def step(name, method, line, *, args=(), kwargs=None, bindings=(), returns=None):
    result = {
        "id": name,
        "method": method,
        "args": list(args),
        "kwargs": kwargs or {},
        "source_lines": [line],
    }
    if bindings:
        result["bindings"] = list(bindings)
    if returns is not None:
        result["expect"] = {"return": returns}
    return result


def specification(name, cases, steps):
    return {
        "format": "uroboros.state-bindings/1",
        "histories": [{"id": name, "cases": cases, "steps": steps}],
    }


def docstore():
    steps = [
        step(
            "insert",
            "put",
            1,
            args=(case("start"), case("ttl")),
            returns=literal(None),
            bindings=(
                binding(
                    "original_expiry",
                    "original document expiry",
                    "after",
                    op("add", case("start"), case("ttl")),
                    1,
                ),
            ),
        ),
        step(
            "capture",
            "save",
            2,
            args=(literal("checkpoint"),),
            kwargs={"now": ref("capture_clock")},
            bindings=(
                binding(
                    "capture_clock", "capture clock", "before", case("capture_at"), 2
                ),
                binding(
                    "remaining",
                    "remaining lifetime at capture",
                    "after",
                    op("sub", ref("original_expiry"), ref("capture_clock")),
                    2,
                ),
            ),
        ),
        step(
            "install",
            "restore",
            3,
            args=(literal("checkpoint"), case("restore_at")),
            returns=literal(True),
            bindings=(
                binding(
                    "rebased",
                    "restored expiry",
                    "after",
                    op("add", case("restore_at"), ref("remaining")),
                    3,
                ),
                binding(
                    "renewed",
                    "full lifetime expiry",
                    "after",
                    op("add", case("restore_at"), case("ttl")),
                    3,
                ),
                binding(
                    "equivalent",
                    "same rebasing expressed from capture",
                    "after",
                    op("add", ref("remaining"), case("restore_at")),
                    3,
                ),
            ),
        ),
        step(
            "observe",
            "read_at",
            4,
            args=(case("read_at"),),
            returns=op(
                "if",
                op(
                    "lt",
                    case("read_at"),
                    ref("rebased", "original_expiry", "renewed", "equivalent"),
                ),
                literal("saved"),
                literal(None),
            ),
        ),
    ]
    shared = {"start": 0, "ttl": 10, "restore_at": 20, "read_at": 25}
    return specification(
        "rebasing", [{**shared, "capture_at": 2}, {**shared, "capture_at": 7}], steps
    )


def compile_ready(prose, signatures, spec):
    result = state_bindings.compile_bindings(prose, signatures, spec)
    assert (result["outcome"], result["code"]) == ("ready", "state_bindings:ready"), (
        result
    )
    return result


def assert_refused(spec):
    result = state_bindings.compile_bindings(PROSE, SIGNATURES, spec)
    assert result["outcome"] == "refused", result
    assert (
        result["code"].startswith("state_bindings:")
        and result["code"] != "state_bindings:ready"
    )


def test_state_relative_docstore_witnesses_need_both_clock_cases():
    compiled = compile_ready(PROSE, SIGNATURES, docstore())
    early, late = compiled["histories"]
    assert early["steps"][1]["kwargs"] == {"now": 2}
    assert late["steps"][1]["kwargs"] == {"now": 7}
    assert [history["steps"][-1]["args"] for history in (early, late)] == [[25], [25]]
    assert [history["steps"][-1]["expect"] for history in (early, late)] == [
        {"return": "saved"},
        {"return": None},
    ]
    assert (
        state_contract.derive(PROSE, SIGNATURES, compiled["histories"])["outcome"]
        == "ready"
    )

    policy = compiled["policy"]
    assert policy["operator"] == "substitute_state_reference"
    assert policy["size"] == 2 and set(policy["selected_histories"]) == {0, 1}
    variants = {variant["to"]: variant for variant in policy["variants"]}
    assert {name: variant["standing"] for name, variant in variants.items()} == {
        "original_expiry": "separated",
        "renewed": "separated",
        "equivalent": "same_on_declared_cases",
    }
    assert {variant["from"] for variant in variants.values()} == {"rebased"}
    assert {variant["step"] for variant in variants.values()} == {"observe"}
    witnesses = {witness["case"]: witness for witness in compiled["witnesses"]}
    assert set(witnesses[0]["separates"]) == {variants["original_expiry"]["id"]}
    assert set(witnesses[1]["separates"]) == {variants["renewed"]["id"]}
    for index, witness in witnesses.items():
        assert witness["history"] == index
        observed = witness["steps"][-1]
        assert observed["step"] == 3 and observed["id"] == "observe"
        assert observed["method"] == "read_at" and observed["source_lines"] == [4]
        assert "rebased" in observed["references"]


def test_nested_rollback_references_outer_value_instead_of_equal_shape_inner_value():
    prose = "Open a scope.\nWrite the visible value in this scope.\nDiscard only the inner scope.\nRead the visible value."
    signatures = {
        "begin": "(self) -> None",
        "write": "(self, value: int) -> None",
        "rollback": "(self) -> bool",
        "read": "(self) -> int",
    }
    steps = [
        step("outer_begin", "begin", 1),
        step(
            "outer_write",
            "write",
            2,
            args=(case("outer"),),
            bindings=(
                binding(
                    "outer_value", "outer transaction value", "after", case("outer"), 2
                ),
            ),
        ),
        step("inner_begin", "begin", 1),
        step(
            "inner_write",
            "write",
            2,
            args=(case("inner"),),
            bindings=(
                binding(
                    "inner_value", "inner transaction value", "after", case("inner"), 2
                ),
            ),
        ),
        step("abort_inner", "rollback", 3, returns=literal(True)),
        step("read_outer", "read", 4, returns=ref("outer_value", "inner_value")),
    ]
    compiled = compile_ready(
        prose, signatures, specification("nested", [{"outer": 2, "inner": 9}], steps)
    )
    assert compiled["histories"][0]["steps"][-1]["expect"] == {"return": 2}
    assert compiled["policy"]["size"] == 1
    (variant,) = compiled["policy"]["variants"]
    assert (variant["from"], variant["to"], variant["standing"]) == (
        "outer_value",
        "inner_value",
        "separated",
    )


@pytest.mark.parametrize("destination", ["original_expiry", "rebased"])
def test_future_or_own_after_binding_cannot_supply_an_argument(destination):
    spec = docstore()
    steps = spec["histories"][0]["steps"]
    step_index = 0 if destination == "original_expiry" else 1
    steps[step_index]["args"][0] = ref(destination)
    assert_refused(spec)


@pytest.mark.parametrize("value", [False, {}, None])
def test_exact_types_for_rivals_are_checked_even_in_an_inactive_branch(value):
    spec = docstore()
    steps = spec["histories"][0]["steps"]
    steps[-2]["bindings"][0]["value"] = literal(0)
    steps[-2]["bindings"][2]["value"] = literal(value)
    steps[-1]["expect"]["return"] = op(
        "if", literal(False), ref("rebased", "equivalent"), literal(None)
    )
    assert_refused(spec)


def test_inactive_arithmetic_still_requires_integer_operands():
    spec = docstore()
    observe = spec["histories"][0]["steps"][-1]
    observe["expect"]["return"] = op(
        "if", literal(False), op("add", literal(0), literal(False)), literal(None)
    )
    assert_refused(spec)


@pytest.mark.parametrize("line", [0, 5, True])
def test_unavailable_source_lines_cannot_authorize_a_binding(line):
    spec = docstore()
    spec["histories"][0]["steps"][0]["bindings"][0]["source_lines"] = [line]
    assert_refused(spec)


def test_alternative_operates_at_one_return_site_in_each_rival():
    spec = docstore()
    observe = spec["histories"][0]["steps"][-1]
    observe["expect"]["return"] = op(
        "if",
        op(
            "lt",
            ref("rebased", "original_expiry"),
            ref("rebased", "original_expiry"),
        ),
        literal("saved"),
        literal(None),
    )
    compiled = compile_ready(PROSE, SIGNATURES, spec)
    assert [history["steps"][-1]["expect"] for history in compiled["histories"]] == [
        {"return": None}
    ] * 2
    assert [history["steps"][-1]["args"] for history in compiled["histories"]] == [
        [25],
        [25],
    ]
    separated = {
        variant["id"]
        for variant in compiled["policy"]["variants"]
        if variant["standing"] == "separated"
    }
    same = {
        variant["id"]
        for variant in compiled["policy"]["variants"]
        if variant["standing"] == "same_on_declared_cases"
    }
    assert len(separated) == len(same) == 1
    assert separated.isdisjoint(same)
    assert all(
        set(witness["separates"]) == separated for witness in compiled["witnesses"]
    )


def test_equal_python_values_with_different_types_separate_rival_observations():
    spec = docstore()
    observe = spec["histories"][0]["steps"][-1]
    observe["expect"]["return"] = op(
        "if",
        op("lt", case("read_at"), ref("rebased", "original_expiry")),
        literal(False),
        literal(0),
    )
    signatures = {**SIGNATURES, "read_at": "(self, now: int) -> bool | int"}
    compiled = compile_ready(PROSE, signatures, spec)
    assert compiled["histories"][0]["steps"][-1]["expect"]["return"] is False
    assert type(compiled["histories"][1]["steps"][-1]["expect"]["return"]) is int
    (variant,) = compiled["policy"]["variants"]
    assert variant["standing"] == "separated"
    assert compiled["witnesses"][0]["separates"] == [variant["id"]]
    assert compiled["witnesses"][1]["separates"] == []


def test_undeclared_method_cannot_become_an_executable_history():
    spec = docstore()
    spec["histories"][0]["steps"][0]["method"] = "undeclared"
    assert_refused(spec)


def test_bound_basis_keeps_source_and_binding_role_even_when_targets_agree():
    spec = docstore()
    baseline = compile_ready(PROSE, SIGNATURES, spec)
    assert baseline == compile_ready(PROSE, SIGNATURES, copy.deepcopy(spec))
    changed_clauses = compile_ready(
        PROSE.replace("destination clock", "new clock"), SIGNATURES, spec
    )
    spec["histories"][0]["steps"][2]["bindings"][0]["subject"] = (
        "expiry using the restore clock"
    )
    changed_role = compile_ready(PROSE, SIGNATURES, spec)
    assert (
        changed_clauses["histories"]
        == changed_role["histories"]
        == baseline["histories"]
    )
    assert (
        len({baseline["basis"], changed_clauses["basis"], changed_role["basis"]}) == 3
    )


def test_call_keyword_order_remains_part_of_the_bound_observing_domain():
    spec = docstore()
    signatures = {**SIGNATURES, "save": "(self, name: str, **clock: int) -> None"}
    capture = spec["histories"][0]["steps"][1]
    capture["kwargs"]["then"] = case("restore_at")
    first = compile_ready(PROSE, signatures, spec)
    capture["kwargs"] = dict(reversed(tuple(capture["kwargs"].items())))
    second = compile_ready(PROSE, signatures, spec)
    assert list(first["histories"][0]["steps"][1]["kwargs"]) == ["now", "then"]
    assert list(second["histories"][0]["steps"][1]["kwargs"]) == ["then", "now"]
    assert first["basis"] != second["basis"]
