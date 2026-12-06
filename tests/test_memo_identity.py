"""The solver's memory changes no result: every plan, outcome list and partition a scenario computes with the memory is equal to
the one it computes with decide_fresh and no memory of the enumerations (uroboros/solver.py). The scenarios are every test of tests/test_partition.py and of
tests/test_two_sign_acceptance.py (the scripted discount_price run at ceiling 40 among them), each run once per mode."""

import inspect
from contextlib import contextmanager

import pytest

from uroboros import partition, separators, solver

import test_partition
import test_two_sign_acceptance as acceptance


class Forgetful(dict):
    """A memory that remembers nothing."""

    def __setitem__(self, key, value):
        pass


@contextmanager
def recorded(monkeypatch, memo: bool):
    """Every Plan, outcomes tuple and Partition computed inside, in order; the solver with or without its memory."""
    found: list = []
    solver._MEMO.clear()
    solver._FEASIBLE.clear()
    originals = (separators.plan, separators.outcomes_at, partition.partition)

    def keep(function):
        def wrapper(*args, **kwargs):
            made = function(*args, **kwargs)
            found.append(made)
            return made
        return wrapper

    with monkeypatch.context() as patch:
        if not memo:
            patch.setattr(solver, "decide", solver.decide_fresh)
            patch.setattr(solver, "_FEASIBLE", Forgetful())
        patch.setattr(separators, "plan", keep(originals[0]))
        patch.setattr(separators, "outcomes_at", keep(originals[1]))
        patch.setattr(partition, "partition", keep(originals[2]))
        yield found
    solver._MEMO.clear()
    solver._FEASIBLE.clear()


def _scenarios(module):
    return [(f"{module.__name__}.{name}", function) for name, function in sorted(vars(module).items())
            if name.startswith("test_") and callable(function)
            and set(inspect.signature(function).parameters) <= {"tmp_path", "monkeypatch"}]


SCENARIOS = _scenarios(test_partition) + _scenarios(acceptance)


@pytest.mark.parametrize("name,scenario", SCENARIOS, ids=[name for name, _ in SCENARIOS])
def test_the_memory_gives_the_plans_and_partitions_the_fresh_solver_gives(name, scenario, tmp_path_factory, monkeypatch):
    del name
    results = {}
    for memo in (True, False):
        with recorded(monkeypatch, memo) as found:
            wanted = set(inspect.signature(scenario).parameters)
            arguments = {"tmp_path": tmp_path_factory.mktemp("run")} if "tmp_path" in wanted else {}
            if "monkeypatch" in wanted:
                arguments["monkeypatch"] = monkeypatch
            scenario(**arguments)
        results[memo] = found
    assert results[True] == results[False]


def test_the_scenarios_include_the_discount_price_run_and_compute_plans():
    names = [name for name, _ in SCENARIOS]
    assert any("check_1_after_e" in name for name in names) and len(names) > 25
