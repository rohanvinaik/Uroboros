"""Tests for uroboros/op_point.py: point_outcome, the backstop over grounded histories (L4, unit 1).

A point rival of an expression unit changes the body at exactly one probe assignment. A point rival of a history unit
changes one expectation. The rivals are generated from probes the planner grounded; no probe is an inapplicable entry."""

import dataclasses
from typing import cast

from operator_fixtures import brief as docstore_brief
from operator_fixtures import expression_obligation, history_obligation

from uroboros import op_point, separators
from uroboros.histories import Call, Expect
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.scope import Scope, Unit
from uroboros.brief import read_brief
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

INT = "int"


def _rival(g: Generated) -> Rival:
    return cast(Rival, g.rival)


def _obligation(g: Generated) -> Obligation:
    return cast(Obligation, _rival(g).rival)


def expression_probe(**assignment):
    return separators.Probe(("docs", "size"), tuple(assignment.items()), "expression", ())


def history_probe():
    return separators.Probe(("history", "h1"), (), "history", ("e0", "e1", "e2", "e3", "e4"))


def generated(entries):
    return [e for e in entries if e.code == "generated"]


def inapplicable(entries):
    return [e for e in entries if e.code == "inapplicable"]


def test_the_operator_is_point_outcome_in_the_backstop_family_over_the_three_channels():
    assert op_point.OPERATOR.name == "point_outcome"
    assert op_point.OPERATOR.family == "backstop"
    assert op_point.OPERATOR.footprint == ("return", "raise", "later_read")


def test_applied_alone_it_is_inapplicable_because_its_rivals_need_probes():
    entries = op_point.OPERATOR.apply(expression_obligation(), {"n": INT})
    assert [e.code for e in entries] == ["inapplicable"]


def outcome_obligation():
    """An obligation that mentions the result: it has an outcome to point at (an input condition has none)."""
    return expression_obligation(body=Op("eq", (Role("result", INT), Role("n", INT))))


def test_an_expression_point_rival_changes_the_body_at_exactly_the_probed_input():
    ob = outcome_obligation()
    entries = op_point.point_rivals((ob,), (expression_probe(n=3),), docstore_brief())
    [entry] = generated(entries)
    assert _rival(entry).site == "point/n=3"
    assert _rival(entry).operator == "point_outcome"
    body = _obligation(entry).body
    assert body == Op("ifelse", (Op("eq", (Role("n", INT), Lit(3))), Op("not", (ob.body,)), ob.body))


def test_the_expression_rival_site_joins_several_assignments_in_role_order():
    ob = dataclasses.replace(expression_obligation(body=Op("eq", (Role("result", INT), Op("add", (Role("a", INT), Role("b", INT)))))),
                             scope=Scope(Unit("function", ("docs", "pick"))))
    probe = separators.Probe(("docs", "pick"), (("a", 1), ("b", 2)), "expression", ())
    [entry] = generated(op_point.point_rivals((ob,), (probe,), docstore_brief()))
    assert _rival(entry).site == "point/a=1,b=2"
    assert cast(Op, _obligation(entry).body).args[0] == Op("and", (Op("eq", (Role("a", INT), Lit(1))),
                                                         Op("eq", (Role("b", INT), Lit(2)))))


def test_each_probe_of_an_expression_unit_gives_one_rival_and_the_ids_are_distinct():
    ob = outcome_obligation()
    probes = (expression_probe(n=1), expression_probe(n=2), expression_probe(n=3))
    entries = generated(op_point.point_rivals((ob,), probes, docstore_brief()))
    assert [_rival(e).site for e in entries] == ["point/n=1", "point/n=2", "point/n=3"]
    assert len({_rival(e).id for e in entries}) == 3


def test_a_probe_of_another_unit_does_not_ground_an_outcome_obligation():
    ob = outcome_obligation()
    other = separators.Probe(("docs", "pick"), (("a", 1), ("b", 2)), "expression", ())
    [entry] = op_point.point_rivals((ob,), (other,), docstore_brief())
    assert entry.code == "inapplicable"
    assert entry.detail == "no grounded history for this obligation"


def test_a_proposed_obligation_gets_no_point_rival():
    ob = Obligation("o1", "required", Lit(True), Scope(Unit("function", ("docs", "size"))), "proposed",
                    Provenance("brief", (0, 5)))
    assert op_point.point_rivals((ob,), (expression_probe(n=3),), docstore_brief()) == ()


def test_a_history_point_rival_negates_each_assert_once_and_keeps_the_params_quantified():
    ob = history_obligation(assertion=Op("eq", (Role("r", INT), Lit(4))))
    entries = op_point.point_rivals((ob,), (history_probe(),), docstore_brief())
    [entry] = generated(entries)
    assert _rival(entry).site == "point/e4/0"
    assert cast(HistoryObligation, _obligation(entry)).history.expects == (
        Expect("e4", "assert", term=Op("not", (Op("eq", (Role("r", INT), Lit(4))),))),
    )
    assert cast(HistoryObligation, _obligation(entry)).params == ob.params
    assert cast(HistoryObligation, _obligation(entry)).grounding == ob.grounding


def test_a_history_point_rival_is_generated_once_however_many_probes_ground_it():
    ob = history_obligation(assertion=Op("eq", (Role("r", INT), Lit(4))))
    probes = (history_probe(), separators.Probe(("history", "h1"), (("k", 2),), "history", ("e0", "e1", "e2", "e3", "e4")))
    assert len(generated(op_point.point_rivals((ob,), probes, docstore_brief()))) == 1


def with_expects(ob, expects, calls=None):
    history = dataclasses.replace(ob.history, expects=tuple(expects), calls=tuple(ob.history.calls if calls is None else calls))
    return dataclasses.replace(ob, history=history)


def test_a_history_return_becomes_an_assert_that_the_result_is_not_the_value():
    ob = with_expects(history_obligation(assertion=None), [Expect("e2", "return", term=Lit(7))])
    [entry] = generated(op_point.point_rivals((ob,), (history_probe(),), docstore_brief()))
    assert _rival(entry).site == "point/e2/0"
    assert cast(HistoryObligation, _obligation(entry)).history.expects == (
        Expect("e2", "assert", term=Op("not", (Op("eq", (Role("now_e2", INT), Lit(7))),))),
    )


def test_a_return_at_a_call_with_no_result_role_is_skipped_and_the_skip_is_recorded():
    calls = (
        Call("e0", None, "DocStore", (), (), "store"),
        Call("e2", "store", "now", (), (), None),
    )
    ob = with_expects(history_obligation(assertion=None), [Expect("e2", "return", term=Lit(7))], calls)
    entries = op_point.point_rivals((ob,), (history_probe(),), docstore_brief())
    assert generated(entries) == []
    assert [e.code for e in entries] == ["inapplicable"]
    assert "has no result role" in entries[0].detail


def test_a_raise_expectation_is_removed_and_the_others_stay():
    ob = with_expects(history_obligation(assertion=None),
                      [Expect("e4", "raise", exception="KeyError"), Expect("e4", "assert", term=Lit(True))])
    entries = generated(op_point.point_rivals((ob,), (history_probe(),), docstore_brief()))
    assert [_rival(e).site for e in entries] == ["point/e4/0", "point/e4/1"]
    assert cast(HistoryObligation, _obligation(entries[0])).history.expects == (Expect("e4", "assert", term=Lit(True)),)


def test_a_history_with_no_probe_is_one_inapplicable_entry():
    ob = history_obligation(assertion=Lit(True))
    [entry] = op_point.point_rivals((ob,), (), docstore_brief())
    assert entry.code == "inapplicable"
    assert entry.detail == "no grounded history for this obligation"


def test_a_probe_grounds_a_history_only_by_its_kind_not_by_its_unit_path():
    """An expression unit whose path happens to read ("history", "h1") does not ground the history h1."""
    ob = history_obligation(assertion=Op("eq", (Role("r", INT), Lit(4))))
    lookalike = separators.Probe(("history", "h1"), (), "expression", ())
    [entry] = op_point.point_rivals((ob,), (lookalike,), docstore_brief())
    assert entry.code == "inapplicable" and entry.detail == "no grounded history for this obligation"


def test_an_input_condition_has_no_point_rival():
    condition = dataclasses.replace(expression_obligation(), body=Op("ge", (Role("n", INT), Lit(0))))
    [entry] = op_point.point_rivals((condition,), (expression_probe(n=1),), docstore_brief())
    assert (entry.code, entry.detail) == ("inapplicable", "an input condition has no outcome")
    ordinary = expression_obligation(body=Op("eq", (Role("result", INT), Role("n", INT))))
    assert [e.code for e in op_point.point_rivals((ordinary,), (expression_probe(n=1),), docstore_brief())] == ["generated"]


# 2C unit 0d: a raise body is an expression unit, so its point rival changes the body at the probed input (S20).

def _f_brief():
    return read_brief("Ages below zero raise.", "docs", "def f(age: int) -> int: ...")


def _f_probe(**assignment):
    return separators.Probe(("docs", "f"), tuple(assignment.items()), "expression", ())


def _raise_outcome():
    """age < 0 -> result == raises(ValueError)."""
    return Obligation(
        id="r1",
        sign="required",
        body=Op("eq", (Role("result", INT), Lit(Raised("ValueError")))),
        scope=Scope(Unit("function", ("docs", "f"))),
        status="known",
        provenance=Provenance("brief", (0, 5)),
        applicability=Op("lt", (Role("age", INT), Lit(0))),
    )


def test_a_raise_body_has_one_point_rival_at_the_probed_input_with_its_body_changed_there():
    ob = _raise_outcome()
    entries = op_point.point_rivals((ob,), (_f_probe(age=-1),), _f_brief())
    [entry] = generated(entries)
    assert _rival(entry).site == "point/age=-1"
    assert _rival(entry).operator == "point_outcome"
    assert _obligation(entry).body == Op(
        "ifelse", (Op("eq", (Role("age", INT), Lit(-1))), Op("not", (ob.body,)), ob.body)
    )


def test_a_precondition_has_one_inapplicable_entry_as_now():
    ob = Obligation(
        id="p1",
        sign="required",
        body=Op("ge", (Role("age", INT), Lit(0))),
        scope=Scope(Unit("function", ("docs", "f"))),
        status="known",
        provenance=Provenance("brief", (0, 5)),
    )
    entries = op_point.point_rivals((ob,), (_f_probe(age=-1),), _f_brief())
    assert [e.code for e in entries] == ["inapplicable"]
