"""The planner's speed-ups change no result (the lead's decision, 2026-12-06): every plan, outcome list and partition a scenario
computes with a change is equal to the one it computes with the reference it replaced. The scenarios are every test of
tests/test_partition.py and of tests/test_two_sign_acceptance.py (the scripted discount_price run at ceiling 40 among them), each
run once per mode, as tests/test_memo_identity.py runs them; and the reference is kept here as written before the change."""

import inspect
import math
from contextlib import contextmanager

import pytest

from uroboros import partition, separators, solver, values
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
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
            patch.setattr(separators, "_live", lambda premises, assignment, claim: (premises, {}))
            patch.setattr(solver, "_already_in", lambda value, members, seen: solver._already(value, members))
            patch.setattr(separators, "_computed_by", lambda term, env, key: tuple(separators._computed_fresh(term, env)))
        patch.setattr(separators, "plan", keep(originals[0]))
        patch.setattr(separators, "outcomes_at", keep(originals[1]))
        patch.setattr(partition, "partition", keep(originals[2]))
        yield found


def _scenarios(module):
    return [(f"{module.__name__}.{name}", function) for name, function in sorted(vars(module).items())
            if name.startswith("test_") and callable(function)
            and set(inspect.signature(function).parameters) <= {"tmp_path", "monkeypatch"}]


def eq(left, right):
    return Op("eq", (left, right))


def point(oid, n, value):
    """A compiled point example of f(n) (example_compiler's shape): required, result == value where n == the literal."""
    body = eq(Role("result", "int"), Lit(value))
    return Obligation(oid, "required", body, Scope(Unit("function", ("m", "f"))), "known", Provenance("brief", (0, 5)),
                      applicability=eq(Role("n", "int"), Lit(n)))


def prose(oid, body, sign="required", applicability=None):
    extra = {} if applicability is None else {"applicability": applicability}
    return Obligation(oid, sign, body, Scope(Unit("function", ("m", "f"))), "known", Provenance("brief", (6, 9)), **extra)


def test_points_beside_a_prose_reading():
    test_partition.planned((prose("o1", eq(Role("result", "int"), Op("add", (Role("n", "int"), Lit(1))))), point("x1.1", 3, 4), point("x1.2", 7, 8)))


def test_a_point_that_the_prose_contradicts_and_a_raise():
    reading = prose("o1", Op("ge", (Role("result", "int"), Lit(0))))
    test_partition.planned((reading, point("x1.1", 3, 4), point("x1.2", -1, Raised("ValueError")), point("x1.3", 5, -2)))


def test_points_beside_an_input_condition_and_a_conditioned_prose_reading():
    condition = prose("o1", Op("ge", (Role("n", "int"), Lit(0))))
    conditioned = prose("o2", eq(Role("result", "int"), Lit(1)), applicability=Op("lt", (Role("n", "int"), Lit(10))))
    test_partition.planned((condition, conditioned, point("x1.1", 3, 1), point("x1.2", 12, 5)))


def test_points_alone():
    test_partition.planned((point("x1.1", 3, 4), point("x1.2", 7, 8), point("x1.3", 3, 4)))


SCENARIOS = _scenarios(test_partition) + _scenarios(acceptance) + _scenarios(__import__(__name__, fromlist=["x"]))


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


def test_the_exact_key_of_a_value_is_equal_exactly_when_values_same_says_so():
    from uroboros.evaluate import UNLISTED

    pool = POOL + [UNLISTED]
    for a in pool:
        for b in pool:
            ka, kb = solver._exact_key(a), solver._exact_key(b)
            if ka is None or kb is None:
                continue
            assert (ka == kb) == values.same(a, b), (a, b)
    assert solver._exact_key(UNLISTED) is None
