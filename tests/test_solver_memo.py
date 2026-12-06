"""The solver remembers a decision by its exact arguments (uroboros/solver.py, decide over decide_fresh): the answer is the one decide_fresh gives,
on a hand-made case and on every decide of a whole scripted run."""

from pathlib import Path

import pytest

from uroboros import solver
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.solver import Domain
from uroboros.terms import Lit, Op, Role

import test_two_sign_acceptance as acceptance
from test_memo_identity import Forgetful

CONTEXT = Unit("function", ("m", "f"))
HERE = Scope(Unit("module", ("m",)))
X = Role("x", "int")


@pytest.fixture(autouse=True)
def forgotten():
    solver._MEMO.clear()
    solver._FEASIBLE.clear()
    yield
    solver._MEMO.clear()
    solver._FEASIBLE.clear()


def _premise(bound):
    return Obligation("p1", "required", Op("ge", (X, Lit(bound))), HERE, "known", Provenance("brief", (0, 1)), Lit(True))


def test_the_same_arguments_are_answered_once_and_equal_the_fresh_decision():
    domains = {"x": Domain((0, 1, 2, 3), closed=True)}
    query = Op("eq", (X, Lit(2)))
    first = solver.decide(query, (_premise(1),), CONTEXT, domains, 100)
    again = solver.decide(query, (_premise(1),), CONTEXT, domains, 100)
    assert again is first
    assert first == solver.decide_fresh(query, (_premise(1),), CONTEXT, domains, 100)


def test_arguments_that_differ_are_not_conflated_even_where_python_equality_agrees():
    query = Op("eq", (X, Lit(1)))
    ints = solver.decide(query, (), CONTEXT, {"x": Domain((1,), closed=True)}, 100)
    bools = solver.decide(query, (), CONTEXT, {"x": Domain((True,), closed=True)}, 100)
    floats = solver.decide(query, (), CONTEXT, {"x": Domain((1.0,), closed=True)}, 100)
    assert len(solver._MEMO) == 3
    assert ints == solver.decide_fresh(query, (), CONTEXT, {"x": Domain((1,), closed=True)}, 100)
    assert bools == solver.decide_fresh(query, (), CONTEXT, {"x": Domain((True,), closed=True)}, 100)
    assert floats == solver.decide_fresh(query, (), CONTEXT, {"x": Domain((1.0,), closed=True)}, 100)


def test_a_refused_call_is_not_remembered():
    twin = (_premise(1), _premise(2))
    for _ in range(2):
        with pytest.raises(ValueError):
            solver.decide(Op("eq", (X, Lit(1))), twin, CONTEXT, {"x": Domain((0, 1), closed=True)}, 100)
    assert solver._MEMO == {}


def test_every_decision_of_a_scripted_discount_price_run_equals_the_fresh_one(tmp_path, monkeypatch):
    checked: list[int] = []
    remembered = solver.decide

    def both(query, premises, context, domains, ceiling, relations=None):
        got = remembered(query, premises, context, domains, ceiling, relations)
        with monkeypatch.context() as unremembering:
            unremembering.setattr(solver, "_FEASIBLE", Forgetful())
            assert got == solver.decide_fresh(query, premises, context, domains, ceiling, relations)
        checked.append(1)
        return got

    monkeypatch.setattr(solver, "decide", both)
    task = acceptance.TASK
    built = acceptance.build(tmp_path, module="discount_price", brief=(task / "brief.txt").read_text(encoding="utf-8"),
                             declarations=(task / "decl.py").read_text(encoding="utf-8"), readings=acceptance.DISCOUNT_READINGS,
                             writes=[acceptance.DISCOUNT_WRITE], stdin="E\n" + "A\n" * 5, ceiling=12,
                             review_abstention=acceptance.abstentions((acceptance.SPAN_1,), (acceptance.SPAN_4,)))
    assert built.code == 0
    assert len(checked) > 1000 and len(solver._MEMO) < len(checked)
