"""Tests for uroboros/operators.py: role tables, term sites, replacement, static sorts, variants and results (L3)."""

import dataclasses
from typing import cast

import pytest

from uroboros.histories import Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.operators import (
    CHANNELS,
    REGISTRY_VERSION,
    Generated,
    Rival,
    replace_at,
    results,
    role_table,
    static_sort,
    term_at,
    term_sites,
    unsupported,
    vary_terms,
)
from uroboros import operators
from uroboros.abstract_value import AbstractValue, StateRole
from uroboros.brief import read_brief
from uroboros.terms import AtEvent, Lit, Op, Quant, Role, Var
from operator_fixtures import brief, expression_obligation, history_obligation, relation_term


def test_channels_and_version():
    assert CHANNELS == ("return", "raise", "later_read")
    assert REGISTRY_VERSION == "1"


def test_term_sites_are_pre_order_with_child_indices():
    term = Op("add", (Role("a", "int"), Op("mul", (Lit(2), Role("b", "int")))))
    paths = [path for path, _sub in term_sites(term)]
    assert paths == [(), (0,), (1,), (1, 0), (1, 1)]


def test_quant_body_is_path_zero_and_ifelse_args_index_in_order():
    quant = Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0))))
    assert [path for path, _ in term_sites(quant)] == [(), (0,), (0, 0), (0, 1)]
    cond = Op("ifelse", (Role("c", "bool"), Lit(1), Lit(2)))
    assert term_at(cond, (2,)) == Lit(2)


def test_replace_at_rebuilds_only_the_path():
    term = relation_term()
    new = replace_at(term, (1, 1, 1), Role("now_e3", "int"))
    assert new == Op(
        "eq",
        (
            Role("r", "int"),
            Op("add", (Role("now_e3", "int"), Op("sub", (Role("expiry_e1", "int"), Role("now_e3", "int"))))),
        ),
    )
    assert replace_at(Lit(1), (), Lit(2)) == Lit(2)


def test_replace_at_a_path_that_leaves_the_term_is_an_error():
    with pytest.raises(ValueError):
        replace_at(Lit(1), (0,), Lit(2))


def test_static_sort_of_roles_literals_and_shapes():
    roles = {"xs": "list"}
    assert static_sort(Role("xs", ""), roles) == "list"
    assert static_sort(Role("n", "int"), {}) == "int"
    assert static_sort(Lit(True), {}) == "bool"
    assert static_sort(Lit(1.5), {}) == "float"
    assert static_sort(Lit(None), {}) == "none"
    assert static_sort(Op("lt", (Lit(1), Lit(2))), {}) == "bool"
    assert static_sort(Op("len", (Role("xs", ""),)), roles) == "int"
    assert static_sort(Op("add", (Lit(1), Lit(2))), {}) == "int"
    assert static_sort(Op("add", (Lit(1), Lit(2.0))), {}) == "float"
    assert static_sort(Op("truediv", (Lit(1), Lit(2))), {}) == "float"
    assert static_sort(Op("floor", (Lit(2.5),)), {}) == "int"
    assert static_sort(Op("add", (Role("n", "int"), Role("s", "str"))), {}) is None
    assert static_sort(Op("add", (Role("n", "int"), Lit(None))), {}) is None
    assert static_sort(Op("getitem", (Role("xs", "list"), Lit(0))), {"xs": "list"}) is None
    assert static_sort(Var("v"), {}) is None
    assert static_sort(Quant("any", "v", "xs", Lit(1)), {}) == "bool"


def test_role_table_for_a_history_uses_params_and_declared_returns():
    ob = history_obligation()
    table = role_table(ob, brief())
    assert table == {
        "store": "DocStore",
        "expiry_e1": "int",
        "now_e2": "int",
        "now_e3": "int",
        "r": "int",
    }


def test_role_table_for_an_obligation_is_its_callable_roles():
    table = role_table(expression_obligation(), brief())
    assert table == {"n": "int", "result": "int"}


def test_role_table_for_a_class_scope_is_empty():
    ob = Obligation("c1", "required", Lit(True), Scope(Unit("class", ("docs", "DocStore"))), "known", Provenance("brief", (0, 5)))
    assert role_table(ob, brief()) == {}


def test_vary_terms_visits_the_body_and_the_applicability_slots():
    ob = expression_obligation()

    def fn(term, path, sub):
        if path == ():
            return (Lit(0),)
        return ()

    variants = vary_terms(ob, fn)
    assert [site for site, _d, _v in variants] == ["body", "applicability"]
    site, description, varied = variants[0]
    assert isinstance(varied, Obligation)
    assert varied.body == Lit(0)
    assert varied.id == ob.id  # the id is set by results, not by vary_terms
    assert "body" in description


def test_vary_terms_on_a_history_addresses_the_expectation_and_rebuilds_the_history():
    ob = history_obligation()

    def fn(term, path, sub):
        return (Lit(True),) if path == () else ()

    variants = vary_terms(ob, fn)
    assert [site for site, _d, _v in variants] == ["expect/0"]
    assert cast(HistoryObligation, variants[0][2]).history.expects[0].term == Lit(True)


def test_vary_terms_skips_a_replacement_that_fails_validation():
    # r is bound at e4 by the restore; an assert at e1 that reads r is refused by History (a later role).
    ob = history_obligation(oid="h2")
    early = dataclasses.replace(
        ob, history=History(ob.history.calls, (Expect("e1", "assert", term=Lit(True)),))
    )
    skipped: list[str] = []

    def bad(term, path, sub):
        return (Role("r", "int"),) if path == () else ()

    variants = vary_terms(early, bad, skipped)
    assert variants == ()
    assert len(skipped) == 1 and skipped[0].startswith("expect/0")


def test_results_with_no_variants_is_inapplicable_with_its_skips():
    ob = expression_obligation()
    out = results("op", "Family", ("return",), ob, (), ("body: bad",))
    assert len(out) == 1 and out[0].code == "inapplicable"
    assert "body: bad" in out[0].detail


def test_results_gives_one_generated_with_a_rival_per_variant():
    ob = expression_obligation()
    variants = (("body", "body: n -> 0", ob), ("applicability", "applicability: x", ob))
    out = results("swap_operands", "Binding and reference", ("return",), ob, variants)
    assert [g.code for g in out] == ["generated", "generated"]
    first = out[0].rival
    assert isinstance(first, Rival)
    assert first.id == "swap_operands:o1:body:1"
    assert cast(Obligation, first.rival).id == "o1~1"
    assert first.obligation_id == "o1" and first.family == "Binding and reference"
    assert first.footprint == ("return",)
    assert cast(Obligation, cast(Rival, out[1].rival).rival).id == "o1~2"


def test_unsupported_is_one_generated_with_the_reason():
    ob = expression_obligation()
    out = unsupported("identity_key", ob, "the language declares no keys yet")
    assert out == (Generated("unsupported", "identity_key", "o1", None, "the language declares no keys yet"),)


def test_vary_terms_skips_a_site_whose_replacement_overflows_and_names_it():
    def overflowing(term, path, sub):
        if path == ():
            raise OverflowError("int too large to convert to float")
        return ()

    skipped: list[str] = []
    variants = vary_terms(expression_obligation(body=Lit(1)), overflowing, skipped)
    assert variants == ()
    assert any(entry.startswith("body:") for entry in skipped)


def test_role_table_of_a_put_effect_holds_the_state_role():
    # Phase 2M, unit 5: the role table takes the abstract value's roles through effect_roles.roles_with_state.
    declarations = "class Store:\n    def put(self, key: str, value: int) -> None: ...\n"
    abstract = AbstractValue("av1", ("m", "Store"), (StateRole("values", "map", ("str", "int")),), "known",
                             Provenance("brief", (0, 5)))
    brief_value = dataclasses.replace(read_brief("A store.", "m", declarations), abstract=(abstract,))
    effect = Obligation("o1", "required", Op("eq", (AtEvent("values", "after"), Op("put", (AtEvent("values", "before"),
                        Role("key", "str"), Role("value", "int"))))), Scope(Unit("method", ("m", "Store", "put"))), "known",
                        Provenance("brief", (0, 5)))
    table = operators.role_table(effect, brief_value)
    assert table["values"] == "dict"
    assert table["key"] == "str"

