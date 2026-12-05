"""Tests for uroboros/op_selection.py: direction, objective, tie_rule, infeasible_outcome (L3, unit 8)."""

from typing import cast

from operator_fixtures import expression_obligation
from uroboros.obligations import Obligation
from uroboros.op_selection import OPERATORS
from uroboros.operators import Rival
from uroboros.terms import Lit, Op, Role

OPS = {op.name: op for op in OPERATORS}


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == ["direction", "objective", "tie_rule", "infeasible_outcome"]
    assert all(op.family == "Selection and ties" for op in OPERATORS)


def test_direction_swaps_min_and_max():
    ob = expression_obligation(body=Op("eq", (Op("min", (Role("n", "int"), Lit(3))), Lit(1))))
    out = OPS["direction"].apply(ob, {"n": "int"})
    assert [cast(Obligation, cast(Rival, g.rival).rival).body for g in out if g.code == "generated"] == [
        Op("eq", (Op("max", (Role("n", "int"), Lit(3))), Lit(1)))
    ]


def test_direction_is_inapplicable_without_min_or_max():
    out = OPS["direction"].apply(expression_obligation(body=Lit(True)), {})
    assert [g.code for g in out] == ["inapplicable"]


def test_objective_tie_rule_and_infeasible_outcome_are_unsupported_with_their_reason():
    for name in ("objective", "tie_rule", "infeasible_outcome"):
        out = OPS[name].apply(expression_obligation(), {})
        assert [(g.code, g.detail) for g in out] == [("unsupported", "needs a stated selection relation")]
