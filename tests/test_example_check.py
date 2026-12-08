"""Tests for uroboros/example_check.py: every proposed reading is checked against the examples before it is confirmed,
deterministically (docs/BUILD_SPEC.md, 2C unit 5a; decision 10). The briefs are built with read_brief, the examples with
example_compiler.compile_all, so the examples are the ones a run starts with."""

import dataclasses

import pytest

from uroboros import codes, example_check, example_compiler, solver
from uroboros.brief import read_brief
from uroboros.example_check import Finding, check
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

CEILING = 5000
BAND = "def band(n: int) -> int: ...\n"
BAND_TEXT = "band maps n to a number.\n\n>>> band(11)\n7\n"
BAND_RAISES = "band maps n to a number.\n\n>>> band(-1)\nTraceback (most recent call last):\nValueError\n"
PRICE = "def price_after(price: int, percent_off: int, coupon: int) -> int: ...\n"
PRICE_TEXT = "price_after takes a percentage off, then a coupon.\n\n>>> price_after(1000, 50, 600)\n0\n"
STACK = ("class MinStack:\n    def __init__(self): ...\n    def push(self, x: int) -> None: ...\n"
         "    def size(self) -> int: ...\n    def pop(self) -> int: ...\n")
STACK_TEXT = "A stack.\n\n>>> s = MinStack()\n>>> s.push(5)\n>>> s.size()\n1\n"
STACK_RAISES = "A stack.\n\n>>> s = MinStack()\n>>> s.pop()\nTraceback (most recent call last):\nIndexError\n"


def n():
    return Role("n", "int")


def result():
    return Role("result", "int")


def eq(left, right):
    return Op("eq", (left, right))


def reading(oid, body, applicability=None, status="proposed", path=("m", "band")):
    extra = {} if applicability is None else {"applicability": applicability}
    return Obligation(oid, "required", body, Scope(Unit("function", path)), status, Provenance("brief", (0, 5)), **extra)


def examples_of(text, declarations):
    brief = read_brief(text, "m", declarations)
    compiled = example_compiler.compile_all(brief)
    assert all(item.code == "compiled" for item in compiled), [item.detail for item in compiled]
    return brief, tuple(item.obligation for item in compiled if item.obligation is not None)


def band_check(readings, text=BAND_TEXT, ceiling=CEILING):
    brief, examples = examples_of(text, BAND)
    return check(tuple(readings), examples, brief, ceiling)


def only(found):
    assert len(found) == 1
    return found[0]


def stack_reading(oid, expects, status="proposed"):
    calls = (Call("e1", None, "MinStack", (), (), "s"), Call("e2", "s", "push", (Lit(5),), (), None),
             Call("e3", "s", "size", (), (), "_r1"))
    return HistoryObligation(oid, "required", History(calls, tuple(expects)), (), (), Scope(Unit("class", ("m", "MinStack"))),
                             status, Provenance("brief", (0, 5)))


# The source and the table.

def test_the_source_is_example_check_and_its_codes_are_the_six_rows():
    assert example_check.SOURCE == "example_check"
    assert codes.codes_of("example_check") == ("consistent", "contradicts_example", "bounded", "unsupported_query",
                                                     "not_decidable", "defeats_default")


def test_a_finding_is_a_frozen_record_of_the_four_fields():
    finding = Finding("x1", "consistent", (), "")
    assert (finding.example_id, finding.code, finding.deciding, finding.detail) == ("x1", "consistent", (), "")
    with pytest.raises(dataclasses.FrozenInstanceError):
        finding.code = "bounded"  # type: ignore[misc]


# The point examples, on def band(n: int) -> int with band(11) -> 7.

def test_a_reading_that_forces_another_result_at_the_input_contradicts_the_example():
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(12))))
    finding = only(band_check([a1]))
    assert finding.example_id == "x1" and finding.code == "contradicts_example" and finding.deciding == ("a1",)
    assert finding.detail == "contradicts the example at brief line 3 to 4"


def test_two_readings_that_give_the_example_its_outcome_are_consistent():
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(10))))
    a2 = reading("a2", eq(result(), Lit(7)), Op("ge", (n(), Lit(10))))
    finding = only(band_check([a1, a2]))
    assert finding.code == "consistent" and finding.deciding == ()


def test_a_reading_silent_at_the_input_is_consistent():
    a1 = reading("a1", eq(result(), Lit(1)), Op("lt", (n(), Lit(5))))
    assert only(band_check([a1])).code == "consistent"


def test_a_known_reading_is_checked_as_a_proposed_one_is():
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(12))), status="known")
    assert only(band_check([a1])).code == "contradicts_example"


def test_the_deciding_ids_are_the_readings_and_never_the_example_or_its_pin():
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(12))))
    a2 = reading("a2", Op("ge", (result(), Lit(0))))
    finding = only(band_check([a1, a2]))
    assert finding.code == "contradicts_example"
    assert set(finding.deciding) <= {"a1", "a2"} and "a1" in finding.deciding


def test_the_check_does_not_change_the_readings():
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(12))))
    kept = [a1]
    band_check(kept)
    assert kept == [a1] and a1.status == "proposed"


def price_reading(oid, body):
    return reading(oid, body, path=("m", "price_after"))


def price_formula():
    price, percent, coupon = Role("price", "int"), Role("percent_off", "int"), Role("coupon", "int")
    taken = Op("sub", (price, Op("floordiv", (Op("mul", (price, percent)), Lit(100)))))
    return eq(result(), Op("sub", (taken, coupon)))


def price_check(readings):
    brief, examples = examples_of(PRICE_TEXT, PRICE)
    return check(tuple(readings), examples, brief, CEILING)


def test_a_formula_the_example_refutes_alone_contradicts_the_example():
    finding = only(price_check([price_reading("a1", price_formula())]))
    assert finding.code == "contradicts_example" and finding.deciding == ("a1",)


def test_the_same_formula_with_a_floor_is_consistent_because_the_readings_collide_among_themselves():
    floor = price_reading("a2", Op("ge", (result(), Lit(0))))
    assert only(price_check([price_reading("a1", price_formula()), floor])).code == "consistent"


# A raise as the example's outcome.

def raises_check(readings):
    return band_check(readings, BAND_RAISES)


def test_a_reading_that_returns_a_value_where_the_example_raises_contradicts_it():
    a1 = reading("a1", eq(result(), Lit(0)), Op("lt", (n(), Lit(0))))
    finding = only(raises_check([a1]))
    assert finding.code == "contradicts_example" and finding.deciding == ("a1",)


def test_a_reading_that_raises_the_example_class_is_consistent():
    a1 = reading("a1", eq(result(), Lit(Raised("ValueError"))), Op("lt", (n(), Lit(0))))
    assert only(raises_check([a1])).code == "consistent"


def test_a_reading_that_raises_another_class_contradicts_the_example():
    a1 = reading("a1", eq(result(), Lit(Raised("KeyError"))), Op("lt", (n(), Lit(0))))
    finding = only(raises_check([a1]))
    assert finding.code == "contradicts_example" and finding.deciding == ("a1",)


def test_a_reading_that_says_nothing_at_a_raise_is_consistent():
    a1 = reading("a1", Op("ge", (result(), Lit(0))))
    assert only(raises_check([a1])).code == "consistent"


def test_a_value_example_against_a_reading_that_raises_at_its_input_contradicts_it():
    a1 = reading("a1", eq(result(), Lit(Raised("ValueError"))), Op("gt", (n(), Lit(10))))
    finding = only(band_check([a1]))
    assert finding.code == "contradicts_example" and finding.deciding == ("a1",)


# The solver's undecided verdicts are their own codes.

def test_a_ceiling_that_cuts_the_check_is_bounded_and_names_the_examples_lines():
    a1 = reading("a1", Op("ge", (result(), Lit(0))))
    finding = only(band_check([a1], ceiling=1))
    assert finding.code == "bounded" and finding.deciding == ()
    assert "bounded" in finding.detail and "3 to 4" in finding.detail


def test_a_query_the_solver_cannot_take_is_unsupported_query(monkeypatch):
    unsupported = solver.Decision("unsupported_query", (), ("no_domain:query:result",), None)
    monkeypatch.setattr(example_check.solver, "decide", lambda *args, **kwargs: unsupported)
    finding = only(band_check([reading("a1", eq(result(), Lit(5)))]))
    assert finding.code == "unsupported_query" and finding.deciding == ()
    assert "unsupported_query" in finding.detail and "3 to 4" in finding.detail


def test_an_inconsistency_among_the_readings_alone_is_consistent_not_a_finding():
    a1 = reading("a1", eq(result(), Lit(1)))
    a2 = reading("a2", eq(result(), Lit(2)))
    assert only(band_check([a1, a2])).code == "consistent"


# The rest of the rules.

def test_no_example_gives_no_findings():
    brief = read_brief("band maps n to a number.", "m", BAND)
    assert check((reading("a1", eq(result(), Lit(5))),), (), brief, CEILING) == ()


def test_an_example_whose_scope_is_not_the_units_is_skipped():
    other = reading("a1", eq(result(), Lit(5)), path=("m", "other"))
    assert band_check([other]) == ()


def test_the_findings_follow_the_block_order():
    text = BAND_TEXT + "\n>>> band(3)\n2\n"
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(12))))
    found = band_check([a1], text)
    assert [(f.example_id, f.code) for f in found] == [("x1", "contradicts_example"), ("x2", "contradicts_example")]


# The history examples.

def stack_check(readings, text=STACK_TEXT, ceiling=CEILING):
    brief = read_brief(text, "m", STACK)
    compiled = example_compiler.compile_all(brief)
    assert compiled[0].code == "compiled", compiled[0].detail
    return check(tuple(readings), tuple(item.obligation for item in compiled if item.obligation is not None), brief, ceiling)


def test_a_history_reading_that_forbids_the_examples_stated_outcome_contradicts_it():
    wrong = stack_reading("h1", (Expect("e3", "assert", term=eq(Role("_r1", "int"), Lit(0))),))
    finding = only(stack_check([wrong]))
    assert finding.code == "contradicts_example" and finding.deciding == ("h1",)
    assert finding.detail == "contradicts the example at brief line 3 to 6"


def test_a_history_reading_that_allows_the_stated_outcome_is_consistent():
    right = stack_reading("h1", (Expect("e3", "assert", term=eq(Role("_r1", "int"), Lit(1))),))
    assert only(stack_check([right])).code == "consistent"


def test_a_history_reading_over_other_calls_says_nothing_about_the_example():
    calls = (Call("e1", None, "MinStack", (), (), "s"), Call("e2", "s", "size", (), (), "_r1"))
    other = HistoryObligation("h1", "required", History(calls, (Expect("e2", "assert", term=eq(Role("_r1", "int"), Lit(0))),)),
                              (), (), Scope(Unit("class", ("m", "MinStack"))), "proposed", Provenance("brief", (0, 5)))
    assert only(stack_check([other])).code == "consistent"


def test_a_history_reading_that_returns_where_the_example_raises_contradicts_it():
    calls = (Call("e1", None, "MinStack", (), (), "s"), Call("e2", "s", "pop", (), (), "_r1"))
    returns = HistoryObligation("h1", "required", History(calls, (Expect("e2", "return", term=Lit(3)),)), (), (),
                                Scope(Unit("class", ("m", "MinStack"))), "proposed", Provenance("brief", (0, 5)))
    finding = only(stack_check([returns], STACK_RAISES))
    assert finding.code == "contradicts_example" and finding.deciding == ("h1",)


def test_a_history_reading_that_raises_the_examples_class_is_consistent_and_another_class_is_not():
    calls = (Call("e1", None, "MinStack", (), (), "s"), Call("e2", "s", "pop", (), (), "_r1"))

    def raising(exception):
        return HistoryObligation("h1", "required", History(calls, (Expect("e2", "raise", exception=exception),)), (), (),
                                 Scope(Unit("class", ("m", "MinStack"))), "proposed", Provenance("brief", (0, 5)))

    assert only(stack_check([raising("IndexError")], STACK_RAISES)).code == "consistent"
    assert only(stack_check([raising("KeyError")], STACK_RAISES)).code == "contradicts_example"


# A compiled point example is a premise like any other (decision 9, S1), through the pipeline's own parts.

def pipeline(prose):
    """The example of BAND_TEXT and the prose readings, through rivals, the plan, the states, the outcomes and the partition,
    then op_repair's repairs for the collisions."""
    from uroboros import op_repair, partition, resolvers, rival_state, rivals, separators
    brief, examples = examples_of(BAND_TEXT, BAND)
    obligations = tuple(prose) + examples
    generated = rivals.generate(obligations, brief)
    plan = separators.plan(obligations, generated, brief, CEILING)
    states = rival_state.states(plan, generated, obligations, Unit("function", ("m", "band")))
    outcomes = separators.outcomes_at(obligations, generated, brief, CEILING)
    split = partition.partition(outcomes, plan, resolvers.resolve(states))
    return split, op_repair.repair_rivals(obligations, split.collisions, brief, CEILING)


def region_at(split, n_value):
    return next(r for r in split.regions if dict(r.probe.assignment) == {"n": n_value})


def test_a_compiled_point_example_is_dof_plus_at_its_input_with_the_example_as_the_deciding_premise():
    split, _repairs = pipeline(())
    region = region_at(split, 11)
    assert region.code == "dof_plus" and region.allowed == (7,)
    assert region.deciding == ("x1",) and region.signs == (("x1", "positive"),)


def test_an_example_and_a_confirmed_prose_premise_that_disagree_at_its_input_collide():
    prose = reading("a1", eq(result(), Op("sub", (n(), Lit(5)))), status="known")
    split, _repairs = pipeline((prose,))
    region = region_at(split, 11)
    assert region.code == "collision" and region.allowed == ()
    assert set(region.deciding) == {"a1", "x1"}
    assert any(set(group.ids) == {"a1", "x1"} for group in split.collisions)


def test_the_repair_of_that_collision_offers_the_example_yielding_as_a_rival():
    prose = reading("a1", eq(result(), Op("sub", (n(), Lit(5)))), status="known")
    _split, repairs = pipeline((prose,))
    assert len(repairs) == 1 and set(repairs[0].group) == {"a1", "x1"}
    yielded = [(g.rival.operator, g.rival.obligation_id) for g in repairs[0].rivals if g.rival is not None]
    assert ("yield_on_region", "x1") in yielded


# The detail of one line reads "line 5" (the lead's decision, 2026-12-06).

def test_a_one_line_example_names_one_line_not_a_range():
    a1 = reading("a1", eq(result(), Lit(5)), Op("lt", (n(), Lit(12))))
    brief, examples = examples_of(BAND_TEXT, BAND)
    start = examples[0].provenance.span[0]  # type: ignore[index]
    one_line = dataclasses.replace(examples[0], provenance=Provenance("brief", (start, start + 3)))
    finding = only(check((a1,), (one_line,), brief, CEILING))
    assert finding.detail == "contradicts the example at brief line 3"


# An expression obligation of a method, against a history example (the lead's decision, 2026-12-06): one that reads only the
# method's parameters and result is evaluated at each step of the example that calls it; one that reads a state role or an
# event is a named residual, not consistent, and not a contradiction.

def method_reading(oid, name, body, applicability=None, sign="required"):
    extra = {} if applicability is None else {"applicability": applicability}
    return Obligation(oid, sign, body, Scope(Unit("method", ("m", "MinStack", name))), "proposed", Provenance("brief", (0, 5)),
                      **extra)


def size_is(value):
    return eq(Role("result", "int"), Lit(value))


def test_a_method_obligation_that_forbids_the_stated_result_of_a_call_contradicts_the_example():
    finding = only(stack_check([method_reading("m1", "size", size_is(0))]))
    assert finding.code == "contradicts_example" and finding.deciding == ("m1",)
    assert finding.detail == "contradicts the example at brief line 3 to 6"


def test_a_method_obligation_that_allows_the_stated_result_is_consistent():
    assert only(stack_check([method_reading("m1", "size", size_is(1))])).code == "consistent"
    assert only(stack_check([method_reading("m1", "size", Op("ge", (Role("result", "int"), Lit(0))))])).code == "consistent"


def test_a_method_obligation_is_evaluated_with_the_calls_own_arguments():
    over = method_reading("m1", "push", Op("gt", (Role("x", "int"), Lit(10))))
    under = method_reading("m2", "push", Op("gt", (Role("x", "int"), Lit(1))))
    assert only(stack_check([over])).code == "contradicts_example"
    assert only(stack_check([under])).code == "consistent"


def test_a_method_obligation_with_an_applicability_is_a_claim_that_holds_where_it_does_not_apply():
    elsewhere = method_reading("m1", "size", size_is(0), Op("gt", (Role("result", "int"), Lit(5))))
    assert only(stack_check([elsewhere])).code == "consistent"


def test_a_method_the_example_does_not_call_is_not_decided_by_it():
    assert only(stack_check([method_reading("m1", "pop", size_is(0)), method_reading("m2", "size", size_is(1))])).code == "consistent"


def test_a_method_obligation_that_reads_a_state_role_is_a_named_residual_not_consistent():
    state = method_reading("m1", "size", eq(Role("result", "int"), Op("add", (Role("size_before", "int"), Lit(1)))))
    finding = only(stack_check([state]))
    assert finding.code == "not_decidable" and finding.deciding == ("m1",)
    assert finding.detail == "not decidable from the example's calls"


def test_a_method_obligation_that_reads_an_event_is_a_named_residual():
    from uroboros.terms import AtEvent
    event = method_reading("m1", "size", eq(Role("result", "int"), AtEvent("size", "e3")))
    finding = only(stack_check([event]))
    assert finding.code == "not_decidable" and finding.deciding == ("m1",)


def test_a_contradiction_outranks_a_residual_and_a_residual_outranks_consistent():
    state = method_reading("m1", "size", eq(Role("result", "int"), Role("size_before", "int")))
    wrong = method_reading("m2", "size", size_is(0))
    both = only(stack_check([state, wrong]))
    assert both.code == "contradicts_example" and both.deciding == ("m2",)
    assert only(stack_check([state, method_reading("m3", "size", size_is(1))])).code == "not_decidable"


def test_a_method_obligation_is_evaluated_at_a_stated_raise():
    from uroboros.terms import Role as R
    says_three = method_reading("m1", "pop", eq(R("result", "int"), Lit(3)))
    says_raise = method_reading("m2", "pop", eq(R("result", "int"), Lit(Raised("IndexError"))))
    assert only(stack_check([says_three], STACK_RAISES)).code == "contradicts_example"
    assert only(stack_check([says_raise], STACK_RAISES)).code == "consistent"


def test_not_decidable_is_a_row_of_the_code_table():
    assert codes.is_code("example_check", "not_decidable")
