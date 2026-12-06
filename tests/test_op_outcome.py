"""Tests for uroboros/op_outcome.py: return_or_raise, exception_class, exact_type, result_relation (L3, unit 5)."""

from typing import cast

from operator_fixtures import expression_obligation, history_obligation
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.op_outcome import OPERATORS
from uroboros.operators import Generated, Rival
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

OPS = {op.name: op for op in OPERATORS}


def _rival(g: Generated) -> Rival:
    return cast(Rival, g.rival)


def _obligation(g: Generated) -> Obligation:
    return cast(Obligation, _rival(g).rival)


def _codes(out):
    return [g.code for g in out]


def _raising_history(oid="hr"):
    """e0 store; e1 restore(k) raising KeyError; e2 get(k) asserting its result is 3."""
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e1", "store", "restore", (Lit("k"),), (), None),
        Call("e2", "store", "get", (Lit("k"),), (), "v"),
    )
    expects = (
        Expect("e1", "raise", exception="KeyError"),
        Expect("e2", "assert", term=Op("eq", (Role("v", "int"), Lit(3)))),
    )
    return HistoryObligation(oid, "required", History(calls, expects), (), (), history_obligation().scope, "known", history_obligation().provenance)


def test_registry_names_and_families():
    assert [op.name for op in OPERATORS] == ["return_or_raise", "exception_class", "exact_type", "result_relation"]
    assert all(op.family == "Outcome and type" for op in OPERATORS)


def test_return_or_raise_removes_a_raise_and_turns_an_assert_into_a_raise():
    ob = _raising_history()
    out = OPS["return_or_raise"].apply(ob, {})
    assert set(_codes(out)) == {"generated"}
    shapes = [
        (_rival(g).site, len(cast(HistoryObligation, _obligation(g)).history.expects), cast(HistoryObligation, _obligation(g)).history.expects) for g in out
    ]
    assert any(site == "expect/0" and count == 1 for site, count, _ in shapes)
    replaced = [expects for site, _c, expects in shapes if site == "expect/1"]
    assert replaced and replaced[0][1] == Expect("e2", "raise", exception="KeyError")


def test_return_or_raise_is_inapplicable_to_an_expression_obligation():
    assert _codes(OPS["return_or_raise"].apply(expression_obligation(), {})) == ["inapplicable"]


def test_exception_class_changes_a_raise_to_each_other_standard_class():
    ob = _raising_history()
    out = OPS["exception_class"].apply(ob, {})
    names = sorted(cast(str, cast(HistoryObligation, _obligation(g)).history.expects[0].exception) for g in out if g.code == "generated")
    assert names == ["IndexError", "TypeError", "ValueError"]
    assert all(_rival(g).footprint == ("raise",) for g in out if g.code == "generated")


def test_exception_class_is_inapplicable_without_a_raise():
    assert _codes(OPS["exception_class"].apply(history_obligation(), {})) == ["inapplicable"]


def test_exact_type_gives_typed_neighbours_of_a_literal():
    ob = expression_obligation(body=Op("eq", (Role("n", "int"), Lit(1))))
    out = OPS["exact_type"].apply(ob, {"n": "int"})
    values = [type(cast(Lit, cast(Op, _obligation(g).body).args[1]).value).__name__ for g in out if _rival(g).site == "body/1"]
    assert sorted(values) == ["bool", "float"]


def test_exact_type_turns_an_empty_list_into_none_and_back_to_tuple():
    ob = expression_obligation(body=Lit([]))
    out = OPS["exact_type"].apply(ob, {})
    values = sorted((cast(Lit, _obligation(g).body).value for g in out if _rival(g).site == "body"), key=repr)
    assert values == [(), None]


def test_result_relation_widens_an_equality_to_an_allowed_set():
    ob = expression_obligation(
        body=Op("eq", (Role("n", "int"), Lit(3))),
        applicability=Op("eq", (Role("n", "int"), Lit(5))),
    )
    out = OPS["result_relation"].apply(ob, {"n": "int"})
    bodies = [_obligation(g).body for g in out if g.code == "generated" and _rival(g).site == "body"]
    assert bodies == [Op("in", (Role("n", "int"), Lit((3, 5))))]


def test_result_relation_is_inapplicable_without_another_literal_of_the_sort():
    ob = expression_obligation(body=Op("eq", (Role("n", "int"), Lit(3))))
    out = OPS["result_relation"].apply(ob, {"n": "int"})
    assert all(_rival(g).site != "body" for g in out if g.code == "generated")


def _sites(out):
    return [_rival(g).site for g in out if g.code == "generated"]


def test_exact_type_does_not_retype_an_applicability_literal():
    ob = expression_obligation(body=Op("eq", (Role("n", "int"), Lit(1))), applicability=Lit(True))
    out = OPS["exact_type"].apply(ob, {"n": "int"})
    assert not any(site.startswith("applicability") for site in _sites(out))
    assert any(site == "body/1" for site in _sites(out))


def test_exact_type_does_not_retype_operands_of_and_or_not_or_an_ifelse_condition():
    body = Op(
        "and",
        (
            Lit(True),
            Op("not", (Lit(False),)),
            Op("ifelse", (Lit(True), Lit(1), Lit(2))),
        ),
    )
    out = OPS["exact_type"].apply(expression_obligation(body=body), {})
    sites = _sites(out)
    assert "body/0" not in sites and "body/1/0" not in sites and "body/2/0" not in sites
    assert "body/2/1" in sites and "body/2/2" in sites


def test_exact_type_does_not_retype_the_root_of_an_assert():
    ob = history_obligation()
    expects = (Expect("e4", "assert", term=Lit(True)),)
    ob = HistoryObligation(ob.id, ob.sign, History(ob.history.calls, expects), ob.params, ob.grounding, ob.scope, ob.status, ob.provenance)
    out = OPS["exact_type"].apply(ob, {})
    assert "expect/0" not in _sites(out)


def test_exact_type_skips_a_float_that_overflows_for_a_huge_int():
    out = OPS["exact_type"].apply(expression_obligation(body=Lit(10**400)), {})
    assert [g.code for g in out] == ["inapplicable"]


def test_exact_type_keeps_the_neighbours_that_do_convert_beside_an_overflowing_one():
    out = OPS["exact_type"].apply(expression_obligation(body=Op("eq", (Lit(10**400), Lit(0)))), {})
    sites = [_rival(g).site for g in out if g.code == "generated"]
    assert "body/1" in sites and "body/0" not in sites


def test_return_or_raise_with_two_named_classes_and_its_footprint():
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e1", "store", "restore", (Lit("k"),), (), None),
        Call("e2", "store", "get", (Lit("k"),), (), "v"),
        Call("e3", "store", "put", (Lit("k"),), (), None),
    )
    expects = (
        Expect("e1", "raise", exception="KeyError"),
        Expect("e2", "assert", term=Op("eq", (Role("v", "int"), Lit(3)))),
        Expect("e3", "raise", exception="ValueError"),
    )
    ob = HistoryObligation("hr2", "required", History(calls, expects), (), (), history_obligation().scope, "known", history_obligation().provenance)
    out = OPS["return_or_raise"].apply(ob, {})
    assert _codes(out) == ["generated"] * 4
    assert all(_rival(g).footprint == ("raise", "return") for g in out)
    sites = sorted(_rival(g).site for g in out)
    assert sites == ["expect/0", "expect/1", "expect/1", "expect/2"]
    replaced = [cast(HistoryObligation, _obligation(g)).history.expects[1] for g in out if _rival(g).site == "expect/1"]
    assert sorted(cast(str, e.exception) for e in replaced) == ["KeyError", "ValueError"]


def test_exact_type_bool_to_int_integral_float_to_int_list_and_tuple_and_none():
    cases = [
        (Lit(True), [Lit(1)]),
        (Lit(2.0), [Lit(2)]),
        (Lit([1]), [Lit((1,))]),
        (Lit((1, 2)), [Lit([1, 2])]),
        (Lit(None), [Lit([])]),
    ]
    for value, expected in cases:
        out = OPS["exact_type"].apply(expression_obligation(body=value), {})
        bodies = [_obligation(g).body for g in out if g.code == "generated" and _rival(g).site == "body"]
        assert bodies == expected, value


def test_result_relation_with_the_literal_on_the_left():
    ob = expression_obligation(
        body=Op("eq", (Lit(3), Role("n", "int"))),
        applicability=Op("eq", (Role("n", "int"), Lit(5))),
    )
    out = OPS["result_relation"].apply(ob, {"n": "int"})
    bodies = [_obligation(g).body for g in out if g.code == "generated" and _rival(g).site == "body"]
    assert bodies == [Op("in", (Role("n", "int"), Lit((3, 5))))]


# 2C unit 0d: the operators on a raise in an expression obligation (S20). Fixture: def f(age: int) -> int.

# The roles roles_for gives def f(age: int) -> int: the result role last (brief._result_role).
ROLES = {"age": "int", "result": "int"}

def _raise_obligation(body=None, oid="r1"):
    """age < 0 -> result == raises(ValueError), unless a body is given."""
    if body is None:
        body = Op("eq", (Role("result", "int"), Lit(Raised("ValueError"))))
    return Obligation(
        id=oid,
        sign="required",
        body=body,
        scope=Scope(Unit("function", ("docs", "f"))),
        status="known",
        provenance=Provenance("brief", (0, 5)),
        applicability=Op("lt", (Role("age", "int"), Lit(0))),
    )


def _raised_names(ob) -> list[str]:
    return [raised.exception for raised in _raised_values(ob.body)]


def _raised_values(term) -> list[Raised]:
    if isinstance(term, Lit) and isinstance(term.value, Raised):
        return [term.value]
    out: list[Raised] = []
    for arg in getattr(term, "args", ()):
        out.extend(_raised_values(arg))
    return out


def test_exception_class_changes_a_raise_body_to_each_other_standard_class():
    out = OPS["exception_class"].apply(_raise_obligation(), ROLES)
    assert _codes(out) == ["generated", "generated", "generated"]
    assert sorted(_raised_names(_obligation(g))[0] for g in out) == ["IndexError", "KeyError", "TypeError"]
    assert all(_rival(g).site == "body" and _rival(g).footprint == ("raise",) for g in out)


def test_return_or_raise_on_an_eq_raise_body_gives_the_ne_body_with_the_same_operands():
    [g] = OPS["return_or_raise"].apply(_raise_obligation(), ROLES)
    assert g.code == "generated"
    assert _obligation(g).body == Op("ne", (Role("result", "int"), Lit(Raised("ValueError"))))
    assert _rival(g).site == "body"
    assert _rival(g).footprint == ("raise", "return")


def test_return_or_raise_on_a_ne_raise_body_gives_the_eq_body():
    body = Op("ne", (Role("result", "int"), Lit(Raised("ValueError"))))
    [g] = OPS["return_or_raise"].apply(_raise_obligation(body=body), ROLES)
    assert _obligation(g).body == Op("eq", (Role("result", "int"), Lit(Raised("ValueError"))))


def test_return_or_raise_keeps_the_order_when_the_raise_is_on_the_left():
    body = Op("eq", (Lit(Raised("ValueError")), Role("result", "int")))
    [g] = OPS["return_or_raise"].apply(_raise_obligation(body=body), ROLES)
    assert _obligation(g).body == Op("ne", (Lit(Raised("ValueError")), Role("result", "int")))


def test_the_raise_operators_are_inapplicable_to_a_body_that_names_no_raise():
    ob = _raise_obligation(body=Op("eq", (Role("result", "int"), Lit(0))))
    assert _codes(OPS["return_or_raise"].apply(ob, ROLES)) == ["inapplicable"]
    assert _codes(OPS["exception_class"].apply(ob, ROLES)) == ["inapplicable"]


def test_exact_type_and_result_relation_leave_a_raised_literal_alone():
    ob = _raise_obligation()
    for name in ("exact_type", "result_relation"):
        out = OPS[name].apply(ob, ROLES)
        for g in out:
            if g.code == "generated":
                assert _obligation(g).body == ob.body, name


def test_the_raise_operators_do_not_touch_a_raise_in_an_applicability():
    ob = _raise_obligation()
    out = OPS["exception_class"].apply(ob, ROLES)
    assert all(_obligation(g).applicability == ob.applicability for g in out if g.code == "generated")


def test_a_raise_of_a_role_that_is_not_the_result_is_not_taken():
    ob = _raise_obligation(body=Op("eq", (Role("age", "int"), Lit(Raised("ValueError")))))
    assert _codes(OPS["return_or_raise"].apply(ob, ROLES)) == ["inapplicable"]
    assert _codes(OPS["exception_class"].apply(ob, ROLES)) == ["inapplicable"]
