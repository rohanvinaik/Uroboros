"""Tests for uroboros/rivals.py: the registry and the generator over checked obligations (L3, unit 11)."""

import dataclasses
import re
from pathlib import Path

from operator_fixtures import brief, expression_obligation, history_obligation
from uroboros.operators import Rival
from uroboros.rivals import generate, registry
from uroboros.terms import Lit, Op, Role

DOCS = Path(__file__).resolve().parent.parent / "docs" / "SEMANTIC_OPERATORS.md"
EXPECTED = {
    "swap_operands", "substitute_role", "rebind_event",
    "shift_boundary", "negate_guard", "drop_guard", "change_sign",
    "return_or_raise", "exception_class", "exact_type", "result_relation",
    "count_unit", "identity_key", "vary_quantifier", "alias_or_copy", "output_order",
    "drop_effect", "effect_on_refusal", "reorder_effect", "effect_target", "return_phase", "repeat_policy",
    "direction", "objective", "tie_rule", "infeasible_outcome",
    "rounding_mode", "division_kind", "index_base", "range_inclusive",
    "move_owner", "interface_assumption", "effect_owner",
}


def test_registry_has_each_operator_of_the_families_exactly_once():
    names = [op.name for op in registry()]
    assert len(names) == len(set(names)) == 33
    assert set(names) == EXPECTED


def test_each_registry_name_is_named_in_the_spec_families():
    text = DOCS.read_text(encoding="utf-8")
    families = text.split("### The backstop")[0]
    for name in EXPECTED:
        assert re.search(rf"`{name}`", families), name


def test_generate_gives_rivals_from_binding_domain_outcome_and_the_unsupported_entries():
    obligation = expression_obligation(
        body=Op("lt", (Role("n", "int"), Lit(10))),
        applicability=Op("ge", (Role("n", "int"), Lit(0))),
    )
    history = history_obligation()
    out = generate((obligation, history), brief())
    operators_with_rivals = {g.operator for g in out if g.code == "generated"}
    assert {"substitute_role", "shift_boundary", "exact_type"} <= operators_with_rivals
    unsupported = {g.operator for g in out if g.code == "unsupported"}
    assert {"identity_key", "alias_or_copy", "objective", "tie_rule", "infeasible_outcome"} <= unsupported
    assert {"move_owner", "interface_assumption", "effect_owner"} <= unsupported
    assert all(isinstance(g.rival, Rival) for g in out if g.code == "generated")


def test_generate_skips_proposed_obligations():
    checked = expression_obligation(body=Op("lt", (Role("n", "int"), Lit(10))), oid="p1")
    proposed = dataclasses.replace(checked, status="proposed")
    assert generate((proposed,), brief()) == ()


def test_every_generated_code_is_an_operator_generator_code():
    from uroboros import codes

    obligation = expression_obligation(body=Op("lt", (Role("n", "int"), Lit(10))))
    out = generate((obligation, history_obligation()), brief())
    assert {g.code for g in out} <= set(codes.codes_of("operator_generator"))


_RICH_DECLARATIONS = '''
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str) -> None: ...
    def get(self, key: str) -> int: ...
    def size(self) -> int: ...

def rich(n: int, xs: list, x: float) -> int: ...
'''

# The codes each operator produces on the rich obligation and the rich history below. "generated" is a rival; an
# "inapplicable" comes from the obligation or the history the operator does not act on; "unsupported" is a named residual.
_EXPECTED_CODES = {
    "swap_operands": {"generated", "inapplicable"},
    "substitute_role": {"generated"},
    "rebind_event": {"generated", "inapplicable"},
    "shift_boundary": {"generated", "inapplicable"},
    "negate_guard": {"generated", "inapplicable"},
    "drop_guard": {"generated", "inapplicable"},
    "change_sign": {"generated"},
    "return_or_raise": {"generated", "inapplicable"},
    "exception_class": {"generated", "inapplicable"},
    "exact_type": {"generated"},
    "result_relation": {"generated", "inapplicable"},
    "count_unit": {"generated", "inapplicable"},
    "identity_key": {"unsupported"},
    "vary_quantifier": {"generated", "inapplicable", "unsupported"},
    "alias_or_copy": {"unsupported"},
    "output_order": {"generated", "inapplicable"},
    "drop_effect": {"generated", "inapplicable"},
    "effect_on_refusal": {"generated", "inapplicable"},
    "reorder_effect": {"generated", "inapplicable"},
    "effect_target": {"inapplicable", "unsupported"},
    "return_phase": {"inapplicable", "unsupported"},
    "repeat_policy": {"generated", "inapplicable"},
    "direction": {"generated", "inapplicable"},
    "objective": {"unsupported"},
    "tie_rule": {"unsupported"},
    "infeasible_outcome": {"unsupported"},
    "rounding_mode": {"generated", "inapplicable"},
    "division_kind": {"generated", "inapplicable"},
    "index_base": {"generated", "inapplicable"},
    "range_inclusive": {"generated", "inapplicable"},
    "move_owner": {"unsupported"},
    "interface_assumption": {"unsupported"},
    "effect_owner": {"unsupported"},
}


def _rich_obligation():
    from uroboros.obligations import Obligation, Provenance
    from uroboros.scope import Scope, Unit
    from uroboros.terms import Quant, Var

    scope = Scope(Unit("function", ("docs", "rich")))
    provenance = Provenance("brief", (0, 5))
    n, xs, x = Role("n", "int"), Role("xs", "list"), Role("x", "float")
    body = Op(
        "and",
        (
            Op("le", (Op("abs", (n,)), Lit(3))),
            Op("eq", (Op("sorted", (xs,)), Lit([1, 2]))),
            Op("eq", (Op("round", (x,)), Lit(2))),
            Op("ifelse", (Op("lt", (n, Lit(10))), Op("getitem", (xs, Lit(0))), Lit(0))),
            Op("eq", (Op("min", (n, Lit(3))), Op("mod", (n, Lit(3))))),
            Op("eq", (Lit(7), Op("len", (xs,)))),
            Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0)))),
            Op("and", (Op("le", (Lit(0), n)), Op("lt", (n, Lit(10))))),
        ),
    )
    return Obligation("rich1", "required", body, scope, "known", provenance, applicability=Op("ge", (n, Lit(0))))


def _rich_history():
    from uroboros.histories import Call, Expect, History
    from uroboros.obligations import HistoryObligation, Provenance
    from uroboros.scope import Scope, Unit

    scope = Scope(Unit("function", ("docs", "rich")))
    provenance = Provenance("brief", (0, 5))
    calls = (
        Call("e0", None, "Store", (), (), "s"),
        Call("e1", "s", "put", (Lit("k"),), (), None),
        Call("e2", "s", "put", (Lit("k"),), (), None),
        Call("e3", "s", "get", (Lit("k"),), (), "v"),
        Call("e4", "s", "size", (), (), "n1"),
        Call("e5", "s", "size", (), (), "n2"),
        Call("e6", "s", "get", (Lit("k"),), (), None),
    )
    expects = (
        Expect("e0", "assert", term=Op("eq", (Role("s", "Store"), Role("s", "Store")))),
        Expect("e2", "raise", exception="KeyError"),
        Expect("e3", "return", term=Lit(1)),
        Expect("e3", "assert", term=Op("eq", (Role("v", "int"), Lit(1)))),
        Expect("e5", "assert", term=Op("eq", (Role("n1", "int"), Role("n2", "int")))),
        Expect("e6", "raise", exception="ValueError"),
    )
    return HistoryObligation("rich2", "required", History(calls, expects), (), (), scope, "known", provenance)


def test_generate_gives_each_operator_its_expected_codes_on_a_rich_obligation_and_history():
    from uroboros.brief import read_brief

    rich_brief = read_brief("A rich brief. A second sentence.", "docs", _RICH_DECLARATIONS)
    out = generate((_rich_obligation(), _rich_history()), rich_brief)
    codes_by_operator: dict[str, set[str]] = {}
    for g in out:
        codes_by_operator.setdefault(g.operator, set()).add(g.code)
    assert set(_EXPECTED_CODES) == {op.name for op in registry()}
    for name, expected in _EXPECTED_CODES.items():
        assert codes_by_operator.get(name, set()) == expected, name
