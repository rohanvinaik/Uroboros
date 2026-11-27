import itertools
from copy import deepcopy

import pytest

from uroboros.harness import interface_observer, receiver_specification

SHA = "d" * 64
measure = receiver_specification.measure


def step(name, args=None, *, expected=..., origin="public clause", kwargs=None):
    item = {
        "method": name,
        "args": [] if args is None else args,
        "kwargs": kwargs or {},
        "source": {"text": origin},
    }
    if expected is not ...:
        item["expect"] = {"return": expected}
    return item


def traces(sets):
    return [
        {
            "steps": [
                step(
                    "sample", [i], expected=i if i in subset else ..., origin=f"{h}/{i}"
                )
                for i in range(6)
            ]
        }
        for h, subset in enumerate(sets)
    ]


def test_cover_needs_real_overlap_and_a_longer_run_only_kills_its_asserted_points():
    histories = traces([{0, 1, 2, 3}, {0, 1, 4}, {2, 3, 5}])
    full = measure(histories)
    cert = full["full"]
    assert cert["sigma"] == 2
    assert cert["chosen_histories"] == ["history:1", "history:2"]
    assert cert["distinctions"] == 6
    assert cert["certificate"]["subsets_examined"] == 3
    assert full["history_matrix"]["history:1"] == [
        "history:0:0",
        "history:0:1",
        "history:1:4",
    ]
    assert full["witnesses"]["history:1:0"]["point"] == "history:0:0"
    assert full["witnesses"]["history:1:0"]["source"] == {"text": "1/0"}
    assert len(cert["eligible_witness_ids"]) == 10
    limited = measure(histories, search_budget=0)["full"]
    assert (
        limited["standing"],
        limited["sigma"],
        limited["lower"],
        limited["upper"],
    ) == ("bounded", None, 2, 3)
    assert len(limited["chosen_histories"]) == 3
    assert measure([*histories, histories[1]])["full"]["sigma"] == 2


def test_small_matrices_match_independent_brute_force():
    pool = [set(), {0, 4}, {0, 1, 2, 3}, {2, 3, 5}, {1, 4, 5}]
    for subsets in itertools.product(pool, repeat=3):
        union = set.union(*subsets)
        if union:
            exact = min(
                n
                for n in range(1, 4)
                if any(
                    set.union(*c) == union for c in itertools.combinations(subsets, n)
                )
            )
            assert measure(traces(subsets))["full"]["sigma"] == exact


def test_typed_inputs_and_observable_argument_order_create_different_points():
    values = [True, 1, 1.0, 0.0, -0.0, {"a": 0, "b": 1}, {"b": 1, "a": 0}]
    histories = [{"steps": [step("echo", [val], expected=val)]} for val in values]
    histories += [
        {"steps": [step("echo", kwargs=kw, expected=1)]}
        for kw in ({"a": 0, "b": 1}, {"b": 1, "a": 0})
    ]
    result = measure(histories)
    assert result["full"]["sigma"] == result["full"]["distinctions"] == 9
    assert len({v["point"] for v in result["witnesses"].values()}) == 9


def test_constructor_controls_the_point_and_return_comparison_matches_observer():
    a, b = [
        {"construct": {"args": [n]}, "steps": [step("total", expected=n)]}
        for n in [True, 1]
    ]
    assert measure([a, b])["full"]["sigma"] == 2
    assert (
        measure([a, {**a, "steps": b["steps"]}])["full"]["reason"]
        == "conflicting_declared_outcomes"
    )
    first = {"steps": [step("total", expected={"left": 0, "right": 1})]}
    second = {"steps": [step("total", expected={"right": 1, "left": 0})]}
    assert measure([first, second])["full"]["sigma"] == 1
    declared = {"steps": [step("read")]}
    declared["steps"][0]["expect"] = {"raises": "LookupError"}
    exception_case = measure([declared])
    assert exception_case["full"]["sigma"] == 1
    assert exception_case["point_rivals"] == {"history:0:0": {"return": None}}
    assert measure([{"steps": [step("read", expected=None)]}])["point_rivals"] == {
        "history:0:0": {"raises": "AssertionError"}
    }
    assert (
        measure([declared, {"steps": [step("read", expected=None)]}])["full"][
            "standing"
        ]
        == "unknown"
    )


class Display:
    def enter(self, value):
        return None

    def read(self):
        return False


def measured(histories):
    rows = [
        row
        for h, hist in enumerate(histories)
        for row in interface_observer._history(Display, h, hist)
    ]
    return {"code": "interface:observed", "rows": rows}


def test_residual_keeps_cross_call_prefix_and_reported_actual_type():
    histories = [
        {"steps": [step("enter", [5], expected=None), step("read", expected=0)]},
        {"steps": [step("read", expected=False)]},
    ]
    observations = measured(histories)
    result = measure(histories, observations, source_sha256=SHA, method="enter")
    assert (result["measurement"], result["observation_counts"]) == (
        "complete",
        {"passed": 1, "contradicted": 1, "unknown": 0},
    )
    assert result["residual"]["eligible_witness_ids"] == ["history:0:1"]
    assert result["residual"]["sigma"] == 1
    witness = result["witnesses"]["history:0:1"]
    assert witness["prefix"] == histories[0]["steps"]
    assert witness["observed"]["return"] is False
    assert type(witness["expect"]["return"]) is int
    assert "history:1:0" not in result["witnesses"]
    assert (
        measure(histories, observations, source_sha256=SHA, method="__init__")["full"][
            "distinctions"
        ]
        == 3
    )


def test_missing_unknown_mismatched_and_inconsistent_evidence_stays_open():
    histories = [
        {"steps": [step("read", expected=True)]},
        {"steps": [step("read", expected=True)]},
        {"steps": [step("enter", [5], expected=None)]},
    ]
    receipt = measured(histories)
    result = measure(histories, receipt, source_sha256=SHA)
    assert result["residual"]["distinctions"] == 1
    assert result["residual"]["eligible_witness_ids"] == ["history:0:0", "history:1:0"]
    changed = deepcopy(receipt)
    changed["rows"][1].update(observed={"return": True}, status="passed")
    uncertain = measure(histories, changed, source_sha256=SHA)
    assert uncertain["unknown_points"] == ["history:0:0"]
    assert uncertain["measurement"] == "partial"
    assert uncertain["observation_counts"] == {
        "passed": 1,
        "unknown": 1,
        "contradicted": 0,
    }
    assert uncertain["residual"]["sigma"] == 0
    for insufficient in (
        {"code": "interface:observed", "rows": []},
        {"code": "interface:test_load", "rows": receipt["rows"]},
    ):
        unknown = measure(histories, insufficient, source_sha256=SHA)
        assert unknown["residual"]["sigma"] is None
        assert unknown["measurement"] == "unobserved"
    assert measure(histories, receipt)["residual"]["standing"] == "unknown"
    changed = deepcopy(receipt)
    changed["rows"][-1]["step"]["args"] = ["5"]
    partial = measure(histories, changed, source_sha256=SHA)
    assert partial["unknown_points"] == ["history:2:0"]
    assert partial["residual"]["sigma"] == 1


@pytest.mark.parametrize(
    "histories",
    [
        None,
        [],
        [None],
        [{"steps": []}],
        [{"steps": [step("read")]}],
        [{"steps": [step("read", [float("nan")], expected=3)]}],
        [{"steps": [step("read", [(1, 2)], expected=3)]}],
        [{"steps": [step("read", expected=1)] * 129}],
        [{"steps": [step("read", ["x" * 10000], expected=1)]}],
        [{"steps": [{"method": "read", "args": [], "expect": {"return": 1}}]}],
    ],
)
def test_missing_basis_and_oversized_contracts_abstain(histories):
    result = measure(histories)
    assert result["full"]["standing"] == "unknown"
    assert result["full"]["sigma"] is None
