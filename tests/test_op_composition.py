"""Tests for uroboros/op_composition.py: move_owner, interface_assumption, effect_owner (L3, unit 10)."""

from operator_fixtures import expression_obligation
from uroboros.op_composition import OPERATORS

OPS = {op.name: op for op in OPERATORS}


def test_registry_names_and_family():
    assert [op.name for op in OPERATORS] == ["move_owner", "interface_assumption", "effect_owner"]
    assert all(op.family == "Composition and interface" for op in OPERATORS)


def test_all_three_are_unsupported_until_the_multi_module_phase():
    for name in OPS:
        out = OPS[name].apply(expression_obligation(), {})
        assert [(g.code, g.detail) for g in out] == [("unsupported", "multi-module phase (L8)")], name
        assert out[0].rival is None
