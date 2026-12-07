"""The planner's speed-ups change no result (the lead's decision, 2026-12-06): every plan, outcome list and partition a scenario
computes with a change is equal to the one it computes with the reference it replaced. The scenarios are every test of
tests/test_partition.py and of tests/test_two_sign_acceptance.py (the scripted discount_price run at ceiling 40 among them), each
run once per mode, as tests/test_memo_identity.py runs them; and the reference is kept here as written before the change."""

import inspect
import math
from contextlib import contextmanager

import pytest

from uroboros import partition, separators, values
from uroboros.values import Raised

import test_partition
import test_two_sign_acceptance as acceptance


def _has_pairwise(value: object, pool: list) -> bool:
    return any(values.same(value, other) for other in pool)


def deduplicated_pairwise(pool: list) -> list:
    """_deduplicated as it was: each value kept if no kept value is the same (values.same)."""
    out: list = []
    for value in pool:
        if not _has_pairwise(value, out):
            out.append(value)
    return out


@contextmanager
def recorded(monkeypatch, reference: bool):
    found: list = []
    originals = (separators.plan, separators.outcomes_at, partition.partition)

    def keep(function):
        def wrapper(*args, **kwargs):
            made = function(*args, **kwargs)
            found.append(made)
            return made
        return wrapper

    with monkeypatch.context() as patch:
        if reference:
            patch.setattr(separators, "_deduplicated", deduplicated_pairwise)
        patch.setattr(separators, "plan", keep(originals[0]))
        patch.setattr(separators, "outcomes_at", keep(originals[1]))
        patch.setattr(partition, "partition", keep(originals[2]))
        yield found


def _scenarios(module):
    return [(f"{module.__name__}.{name}", function) for name, function in sorted(vars(module).items())
            if name.startswith("test_") and callable(function)
            and set(inspect.signature(function).parameters) <= {"tmp_path", "monkeypatch"}]


SCENARIOS = _scenarios(test_partition) + _scenarios(acceptance)


@pytest.mark.parametrize("name,scenario", SCENARIOS, ids=[name for name, _ in SCENARIOS])
def test_the_planner_gives_the_plans_and_partitions_the_reference_gives(name, scenario, tmp_path_factory, monkeypatch):
    results = {}
    for mode in (True, False):
        arguments = {}
        parameters = set(inspect.signature(scenario).parameters)
        if "tmp_path" in parameters:
            arguments["tmp_path"] = tmp_path_factory.mktemp("planner")
        if "monkeypatch" in parameters:
            arguments["monkeypatch"] = monkeypatch
        with recorded(monkeypatch, mode) as found:
            scenario(**arguments)
        results[mode] = found
    assert results[True] == results[False]


POOL = [0, 1, True, False, 0.0, -0.0, 1.0, math.nan, math.nan, math.inf, "a", "a", "", None, None, Raised("E"), Raised("E"), Raised("F"),
        [], [1], [1], (1,), [1.0], [True], {1}, frozenset({1}), {1, 2}, {2, 1}, {}, {1: 2}, {1: 2}, {1: 2.0}, [[1], [1]], [(1,), (1,)],
        {"a": [1, 2], "b": 1}, {"b": 1, "a": [1, 2]}]


def test_the_hash_based_deduplication_keeps_the_values_the_pairwise_one_keeps():
    for start in range(len(POOL)):
        pool = POOL[start:] + POOL[:start]
        kept, reference = separators._deduplicated(pool), deduplicated_pairwise(pool)
        assert len(kept) == len(reference) and all(a is b for a, b in zip(kept, reference))
