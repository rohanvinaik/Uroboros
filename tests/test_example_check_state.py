"""Tests for the history examples of a class with an abstract value, decided against the model (docs/BUILD_SPEC.md, Phase 2M, unit 11,
design items 9 and 10): consistent, contradicts_example, defeats_default, the open state, and the lifting of a step to a premise."""

import dataclasses
from typing import cast

import state_fixtures as f
from uroboros import codes, example_check, obligations
from uroboros.brief import Brief, read_brief
from uroboros.example_compiler import compile_all
from uroboros.obligations import HistoryObligation
from uroboros.terms import AtEvent, Lit, Op, Role

CEILING = 300
DROP_DEFAULT = "frame:m.Store.drop:values"


def _example(lines: str, brief_of=None) -> tuple[Brief, HistoryObligation]:
    text = "A store.\n\n" + lines
    brief = dataclasses.replace(read_brief(text, "m", f.STORE_DECLARATIONS), abstract=(f.STORE_VALUE,))
    compiled = compile_all(brief)[0]
    assert compiled.code == "compiled", compiled.detail
    return brief, cast(HistoryObligation, compiled.obligation)


PUT_GET = '>>> s = Store()\n>>> s.put("a", 1)\n>>> s.get("a")\n{}\n'
PUT_DROP_SIZE = '>>> s = Store()\n>>> s.put("a", 1)\n>>> s.drop("a")\n>>> s.size()\n{}\n'


def _check(readings, brief, example):
    (finding,) = example_check.check(tuple(readings), (example,), brief, CEILING)
    return finding


def test_a_put_then_a_get_that_returns_the_value_is_decided_by_the_model_and_consistent():
    brief, example = _example(PUT_GET.format(1))
    finding = _check(f.KNOWN, brief, example)
    assert finding.code == "consistent" and finding.detail == ""


def test_a_get_that_returns_another_value_contradicts_the_readings_that_decide_it():
    brief, example = _example(PUT_GET.format(2))
    finding = _check(f.KNOWN, brief, example)
    assert finding.code == "contradicts_example"
    assert {"P", "G"} <= set(finding.deciding) and not any(i.startswith("frame:") for i in finding.deciding)
    assert "brief line" in finding.detail


def test_a_put_then_a_size_is_consistent_through_the_default_of_the_state():
    brief, example = _example('>>> s = Store()\n>>> s.put("a", 1)\n>>> s.size()\n1\n')
    assert _check((f.C, f.P, f.S), brief, example).code == "consistent"


def test_an_example_that_contradicts_only_the_default_of_a_method_defeats_it_and_the_readings_stand():
    brief, example = _example(PUT_DROP_SIZE.format(0))
    finding = _check((f.C, f.P, f.S), brief, example)
    assert (finding.code, finding.deciding) == ("defeats_default", (DROP_DEFAULT,))
    assert "frame default" in finding.detail and "suspended" in finding.detail


def test_with_the_sentence_for_the_method_the_same_example_is_consistent():
    brief, example = _example(PUT_DROP_SIZE.format(0))
    assert _check((f.C, f.P, f.D, f.S), brief, example).code == "consistent"


def test_with_the_sentence_for_the_method_an_example_that_disagrees_with_it_contradicts_the_readings():
    brief, example = _example(PUT_DROP_SIZE.format(1))
    finding = _check((f.C, f.P, f.D, f.S), brief, example)
    assert finding.code == "contradicts_example" and "D" in finding.deciding


def test_a_get_expecting_a_raise_is_allowed_where_the_reading_leaves_the_result_open():
    brief, example = _example('>>> s = Store()\n>>> s.get("a")\nTraceback (most recent call last):\nKeyError\n')
    assert _check((f.C, f.G), brief, example).code == "consistent"


def test_a_state_the_model_cannot_pin_is_open_and_never_contradicted():
    brief, example = _example('>>> s = Store()\n>>> s.drop("a")\n>>> s.size()\n0\n')
    finding = _check((f.C, f.D, f.S), brief, example)
    assert (finding.code, finding.detail) == ("consistent", "state open after drop")


def test_a_class_with_no_abstract_value_is_not_decidable_as_before():
    brief, example = _example(PUT_GET.format(1))
    bare = dataclasses.replace(brief, abstract=())
    assert example_check.check((f.P,), (example,), bare, CEILING)[0].code == "not_decidable"


def test_a_method_reading_of_an_event_role_stays_not_decidable_in_a_modelled_class():
    brief, example = _example(PUT_GET.format(1))
    event = f.store_ob("E", "get", f.eq(Role("result", "int"), AtEvent("values", "e1")))
    finding = _check(f.KNOWN + (event,), brief, example)
    assert finding.code == "not_decidable" and "E" in finding.deciding


def test_the_defeats_default_code_follows_not_decidable_in_the_table():
    assert codes.codes_of("example_check") == ("consistent", "contradicts_example", "bounded", "unsupported_query", "not_decidable",
                                              "defeats_default")


# lift

def test_a_step_with_a_stated_outcome_whose_state_the_floor_determines_is_lifted_to_a_premise():
    brief, example = _example(PUT_GET.format(1))
    (lifted,) = example_check.lift((example,), brief, f.KNOWN, CEILING)
    assert lifted.scope.unit.path == f.STORE + ("get",) and lifted.scope.unit.kind == "method"
    assert lifted.applicability == Op("and", (f.eq(f.KEY, Lit("a")), f.eq(f.BEFORE, Lit({"a": 1}))))
    assert lifted.body == f.eq(f.RESULT, Lit(1))
    assert (lifted.sign, lifted.status, lifted.provenance.authority) == ("required", "known", "brief")
    assert lifted.provenance.span == example.provenance.span


def test_a_step_whose_state_rests_on_a_default_is_lifted_interpolated_and_is_not_a_default():
    brief, example = _example(PUT_DROP_SIZE.format(0))
    (lifted,) = example_check.lift((example,), brief, (f.C, f.P, f.S), CEILING)
    assert lifted.id == f"{example.id}.e4" and lifted.scope.unit.path == f.STORE + ("size",)
    assert (lifted.sign, lifted.status, lifted.provenance.authority) == ("required", "interpolated", "brief")
    assert lifted.provenance.span == example.provenance.span and not obligations.is_default(lifted)
    assert lifted.body == f.eq(f.RESULT, Lit(0))


def test_a_step_whose_construction_is_not_pinned_is_not_lifted():
    brief, example = _example(PUT_GET.format(1))
    assert example_check.lift((example,), brief, (), CEILING) == ()


def test_the_steps_the_floor_determines_stay_known_when_a_later_one_rests_on_a_default():
    brief, example = _example('>>> s = Store()\n>>> s.put("a", 1)\n>>> s.get("a")\n1\n>>> s.drop("a")\n>>> s.size()\n0\n')
    first, second = example_check.lift((example,), brief, (f.C, f.P, f.G, f.S), CEILING)
    assert (first.status, second.status) == ("known", "interpolated")


def test_a_teachers_answer_that_contradicts_a_lifted_step_is_a_collision_at_that_state():
    from uroboros import frame_default, state_outcome
    brief, example = _example(PUT_GET.format(1))
    (lifted,) = example_check.lift((example,), brief, f.KNOWN, CEILING)
    answer = f.store_ob("T", "get", f.eq(f.RESULT, Lit(2)), lifted.applicability)
    premises = f.KNOWN + (lifted, answer)
    outcome = state_outcome.outcome_at(brief, premises + frame_default.defaults(brief, premises), f.STORE + ("get",),
                                       (("key", "a"), ("values@before", {"a": 1})), CEILING)
    assert outcome.allowed == () and {lifted.id, "T"} <= set(outcome.deciding)
