"""Tests for uroboros/separators.py: the separator planner (L4). Each case is a target, a rival and what the solver on
a grounded history says of them: separating (fence or narrowing), agreeing, no_probe, bounded; and σ."""

import dataclasses
from typing import Any, cast

from operator_fixtures import brief as docstore_brief
from operator_fixtures import history_obligation
from uroboros import codes, separators, solver
from uroboros.brief import read_brief
from uroboros.evaluate import UNLISTED
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.rivals import generate
from uroboros.scope import Scope, Unit
from uroboros.separators import Plan, Probe, plan
from uroboros.terms import AtEvent, Lit, Op, Role, Term
from uroboros.values import Raised

DECLARATIONS = '''
class KV:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...

def pick(a: int, b: int) -> int: ...
def size(n: int) -> int: ...
def small(x: int) -> bool: ...
def tag(s: str) -> int: ...
def note(s: str): ...
def opaque(thing: Widget) -> int: ...
def lens(xs: list, ys: list) -> int: ...
'''
CEILING = 5000
INT = "int"


def kv_brief():
    return read_brief("A key-value store.", "docs", DECLARATIONS)


def ob(path, body, oid="o1", sign="required", status="known"):
    return Obligation(oid, sign, body, Scope(Unit("function", ("docs", path))), status, Provenance("brief", (0, 5)))


def hand(target, varied, number=1):
    """A generated rival built by hand: the target's obligation with the varied body (or the varied obligation)."""
    rival_ob = varied if not isinstance(varied, (Op, Lit)) else dataclasses.replace(target, body=varied)
    rival_ob = dataclasses.replace(rival_ob, id=f"{target.id}~{number}")
    rival = Rival(f"hand:{target.id}:body:{number}", "hand", "test", target.id, "body", rival_ob, (), "by hand")
    return Generated("generated", "hand", target.id, rival, "by hand")


def eq(left, right):
    return Op("eq", (left, right))


def result(sort=INT):
    return Role("result", sort)


def var(name, sort=INT):
    return Role(name, sort)


def only(planned: Plan):
    assert len(planned.separations) == 1
    return planned.separations[0]


def kv_history(expects, calls=None, params=(), grounding=(), oid="h1", sign="required"):
    calls = calls or (
        Call("e0", None, "KV", (), (), "store"),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "get", (Lit("k"),), (), "v"),
    )
    scope = Scope(Unit("function", ("docs", "size")))
    return HistoryObligation(oid, sign, History(tuple(calls), tuple(expects)), params, grounding, scope, "known",
                             Provenance("brief", (0, 5)))


def generated_by(operator, obligation, brief):
    return tuple(g for g in generate((obligation,), brief) if g.operator == operator and g.code == "generated")


# The planner's own tables.

def test_every_solver_code_has_a_direction_and_the_planner_codes_are_the_table_s():
    assert set(separators._VERDICT) == set(codes.codes_of("solver"))
    assert codes.codes_of(separators.SOURCE) == ("separating", "agreeing", "no_probe", "bounded")


def test_a_rival_that_is_not_generated_is_not_planned():
    target = ob("size", eq(result(), var("n")))
    skipped = Generated("inapplicable", "hand", target.id, None, "no site")
    planned = plan((target,), (skipped,), kv_brief(), CEILING)
    assert planned == Plan((), (), 0, True)


def test_the_ceiling_is_at_least_one():
    try:
        plan((), (), kv_brief(), 0)
    except ValueError:
        return
    raise AssertionError("a ceiling of 0 was accepted")


# The document store: the approved relation.

def test_the_docstore_relation_is_separated_from_its_substitute_role_rival_by_a_fence():
    target = history_obligation()
    brief = docstore_brief()
    wanted = Op("eq", (Role("r", INT), Op("add", (Role("now_e3", INT), Op("sub", (Role("expiry_e1", INT), Role("now_e3", INT)))))))
    matches = [g for g in generated_by("substitute_role", target, brief)
               if g.rival.rival.history.expects[0].term == wanted]  # type: ignore[union-attr]
    assert len(matches) == 1
    planned = plan((target,), cast(tuple, matches), brief, CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert separation.probes == (Probe(("history", "h1"), (), "history", ("e0", "e1", "e2", "e3", "e4")),)
    assert separation.target[0].expects[0].term != separation.rival[0].expects[0].term
    witness = dict(separation.witnesses[0])
    assert witness["now_e2"] != witness["now_e3"] and "r" in witness
    assert separation.target[0].allowed == separation.rival[0].allowed == ()
    assert (planned.sigma, planned.exact) == (1, True)


def test_the_docstore_relation_is_decided_on_a_grounding_with_two_different_nows():
    """The solver finds the grounding itself: now_e2 and now_e3 take different fresh values."""
    target = history_obligation()
    brief = docstore_brief()
    unit = separators._History(brief, target, [], CEILING)
    rival = cast(HistoryObligation, generated_by("substitute_role", target, brief)[0].rival.rival)  # type: ignore[union-attr]
    domains = unit._domains({}, (target, rival))
    assert len(domains["now_e2"].values) >= 2 and 0 in domains["now_e2"].values and 1 in domains["now_e2"].values
    decision = solver.decide(separators.claim(unit._as_obligation(rival)), (unit._as_obligation(target),),
                             target.scope.unit, domains, CEILING)
    assert decision.code == "undetermined"
    counter = decision.witness["negative"]  # type: ignore[index]
    assert counter["now_e2"] != counter["now_e3"]


# Expression units.

def test_a_narrowing_rival_is_separating_with_the_direction_narrowing():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    planned = plan((target,), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "narrowing")
    assert separation.target[0].allowed == (1, 2)
    assert separation.rival[0].allowed == (1,)
    assert dict(separation.witnesses[0])["result"] == 2  # where the target allows what the rival forbids


def test_a_rival_that_allows_what_the_target_forbids_is_a_fence():
    target = ob("size", eq(result(), Lit(1)))
    planned = plan((target,), (hand(target, Op("in", (result(), Lit((1, 2))))),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert separation.target[0].allowed == (1,) and separation.rival[0].allowed == (1, 2)


def test_a_prediction_names_a_value_nothing_names_when_the_set_allows_one():
    target = ob("size", Op("ne", (result(), Lit(5))))
    planned = plan((target,), (hand(target, Op("ne", (result(), Lit(7)))),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert separation.target[0].allowed == (7, 0, 1, UNLISTED)
    assert separation.rival[0].allowed == (5, 0, 1, UNLISTED)


def test_an_equivalent_rival_is_agreeing():
    target = ob("pick", eq(result(), Op("add", (var("a"), var("b")))))
    swapped = eq(result(), Op("add", (var("b"), var("a"))))
    planned = plan((target,), (hand(target, swapped),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction, separation.probes) == ("agreeing", None, ())
    assert (planned.sigma, planned.cover, planned.exact) == (0, (), True)


def test_a_minus_b_against_b_minus_a_is_separated_thanks_to_fresh_values():
    target = ob("pick", eq(result(), Op("sub", (var("a"), var("b")))))
    reversed_ = eq(result(), Op("sub", (var("b"), var("a"))))
    assert separators._literals([target.body]) == []  # nothing names a value: only fresh ones can separate them
    planned = plan((target,), (hand(target, reversed_),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert all(cast(dict[str, Any], dict(probe.assignment))["a"] != cast(dict[str, Any], dict(probe.assignment))["b"] for probe in separation.probes)
    first = cast(dict[str, Any], dict(separation.probes[0].assignment))
    assert separation.target[0].allowed == (first["a"] - first["b"],)
    assert separation.rival[0].allowed == (first["b"] - first["a"],)


def test_a_boundary_rival_is_separated_at_the_boundary_value_only():
    target = ob("small", eq(result("bool"), Op("lt", (var("x"), Lit(10)))))
    rival = eq(result("bool"), Op("lt", (var("x"), Lit(9))))
    planned = plan((target,), (hand(target, rival),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert [cast(dict[str, Any], dict(p.assignment))["x"] for p in separation.probes] == [9]
    assert separation.target[0].allowed == (True,) and separation.rival[0].allowed == (False,)


def test_another_obligation_of_the_callable_is_a_premise_on_both_sides():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    other = ob("size", eq(result(), Lit(1)), oid="o2")
    planned = plan((target, other), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    assert only(planned).code == "agreeing"


def test_a_proposed_obligation_is_not_a_premise():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    proposed = ob("size", eq(result(), Lit(1)), oid="o2", status="proposed")
    planned = plan((target, proposed), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    assert only(planned).code == "separating"


def test_a_rival_the_inputs_alone_forbid_is_a_question_about_the_call():
    """n > 100 is a condition on the inputs, not on the code: n > 200 differs from it only where the function is
    called (at n = 200), so the rival is separated by a question, never by a test."""
    target = ob("size", Op("gt", (var("n"), Lit(100))))
    planned = plan((target,), (hand(target, Op("gt", (var("n"), Lit(200)))),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "call_question")
    assert [cast(dict[str, Any], dict(p.assignment))["n"] for p in separation.probes] == [200]


def test_agreeing_needs_every_probe_decided_a_void_probe_makes_it_no_probe():
    """At n = 0 the claim 1 // n is undefined: that probe is void, the other holds both ways."""
    body = eq(result(), Op("floordiv", (Lit(1), var("n"))))
    target = ob("size", body)
    separation = only(plan((target,), (hand(target, body),), kv_brief(), CEILING))
    assert separation.code == "no_probe"
    assert "1 of 2 probes were void" in separation.detail


def test_a_query_the_solver_cannot_support_at_any_probe_is_no_probe():
    """A claim that is not a Boolean at any feasible assignment is unsupported, hence void."""
    target = ob("size", Op("add", (var("n"), Lit(1))))
    planned = plan((target,), (hand(target, Op("add", (var("n"), Lit(2)))),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.probes) == ("no_probe", ())
    assert "void" in separation.detail


def test_a_query_unsupported_at_every_probe_names_its_void_cause_and_its_obligation_is_in_the_plan_s_unsupported():
    target = ob("size", Op("add", (var("n"), Lit(1))))
    planned = plan((target,), (hand(target, Op("add", (var("n"), Lit(2)))),), kv_brief(), CEILING)
    assert only(planned).void == "unsupported_query" and planned.unsupported == (target.id,)


def test_a_void_that_is_not_unsupported_query_is_not_named_and_a_separating_rival_has_no_void_cause():
    target = ob("size", eq(result(), Lit(1)))
    planned = plan((target,), (hand(target, eq(result(), Lit(2))),), kv_brief(), CEILING)
    assert only(planned).void == "" and planned.unsupported == ()


def test_a_role_with_no_probe_values_is_no_probe():
    target = ob("opaque", eq(result(), Lit(1)))
    planned = plan((target,), (hand(target, eq(result(), Lit(2))),), kv_brief(), CEILING)
    separation = only(planned)
    assert separation.code == "no_probe" and "thing" in separation.detail


def test_a_scope_that_is_no_declared_callable_is_no_probe():
    target = ob("missing", eq(result(), Lit(1)))
    planned = plan((target,), (hand(target, eq(result(), Lit(2))),), kv_brief(), CEILING)
    separation = only(planned)
    assert separation.code == "no_probe" and "not a declared callable" in separation.detail


# Fresh values of every non-exhaustive sort.

def test_fresh_containers_are_the_four_shapes_whatever_the_number_of_roles():
    domain = separators._domain_values
    assert domain("list", [], 1) == ([], [0], [0, 1], [0, 0])
    assert domain("list", [], 3) == domain("list", [], 1)
    assert domain("tuple", [], 1) == ((), (0,), (0, 1), (0, 0))
    assert domain("set", [], 1) == (set(), {0}, {0, 1})  # a set has no repeat
    assert domain("frozenset", [], 1) == (frozenset(), frozenset({0}), frozenset({0, 1}))
    assert domain("dict", [], 1) == ({}, {0: 0}, {0: 0, 1: 1})
    assert domain("list", [[]], 1) == ([], [0], [0, 1], [0, 0])  # the named [] is not fresh, and is not repeated
    assert domain("none", [], 3) == (None,) and domain("bool", [], 3) == (False, True)
    assert domain("Widget", [], 3) == () and domain("", [], 3) == ()


def test_the_elements_take_the_declared_element_sort():
    domain = separators._domain_values
    assert domain("list", [], 1, "list[str]") == ([], ["s0"], ["s0", "s1"], ["s0", "s0"])
    assert domain("list", [], 1, "List[int]") == ([], [0], [0, 1], [0, 0])
    assert domain("list", [], 1, "list[bool]") == ([], [False], [False, True], [False, False])
    assert domain("dict", [], 1, "dict[str, int]") == ({}, {"s0": 0}, {"s0": 0, "s1": 1})
    assert domain("tuple", [], 1, "tuple[float, ...]") == ((), (0.0,), (0.0, 1.0), (0.0, 0.0))
    assert domain("list", [], 1, "list[Widget]") == ([], [0], [0, 1], [0, 0])  # an unconstructible element: ints
    assert separators.element_sorts("") == ("int", "int") and separators.element_sorts("list") == ("int", "int")


def test_two_lists_named_nowhere_are_separated_by_fresh_lists():
    target = ob("lens", eq(result(), Op("len", (var("xs", "list"),))))
    rival = eq(result(), Op("len", (var("ys", "list"),)))
    separation = only(plan((target,), (hand(target, rival),), kv_brief(), CEILING))
    assert (separation.code, separation.direction) == ("separating", "fence")
    seen = [cast(dict[str, Any], dict(p.assignment)) for p in separation.probes]
    assert {"xs": [], "ys": [0]} in seen and {"xs": [0], "ys": []} in seen and {"xs": [], "ys": []} not in seen


# The sequence a history probe runs.

def put_put_get():
    calls = (
        Call("e0", None, "KV", (), (), "store"),
        Call("e1", "store", "put", (Lit("k"), Lit(1)), (), None),
        Call("e2", "store", "put", (Lit("k"), Lit(2)), (), None),
        Call("e3", "store", "get", (Lit("k"),), (), "v"),
    )
    return kv_history([Expect("e3", "assert", term=eq(Role("v", INT), Lit(2)))], calls=calls)


def test_a_history_probe_carries_the_events_of_the_sequence_it_runs_and_an_expression_probe_none():
    target = put_put_get()
    out = generated_by("drop_effect", target, kv_brief())
    separation = only(plan((target,), out, kv_brief(), CEILING))
    assert {p.events for p in separation.probes} == {("e0", "e1", "e2", "e3")}
    expression = ob("size", Op("in", (result(), Lit((1, 2)))))
    assert {p.events for p in only(plan((expression,), (hand(expression, eq(result(), Lit(1))),), kv_brief(), CEILING)).probes} == {()}


def test_a_reordered_rival_is_recorded_on_the_sequence_where_each_direction_failed():
    """The target entails nothing of the rival's sequence, and the rival nothing of the target's: its probes are on
    both sequences, a fence on the target's and a narrowing on the rival's, and its cover is the fencing probe."""
    target = put_put_get()
    [reordered] = generated_by("reorder_effect", target, kv_brief())
    planned = plan((target,), (reordered,), kv_brief(), CEILING)
    separation = only(planned)
    by_events = {p.events: d for p, d in zip(separation.probes, separation.directions)}
    assert by_events == {("e0", "e2", "e1", "e3"): "narrowing", ("e0", "e1", "e2", "e3"): "fence"}
    assert separation.direction == "fence"
    assert [p.events for p in planned.cover] == [("e0", "e1", "e2", "e3")]


def test_covers_never_mix_sequences():
    target = put_put_get()
    out = generated_by("reorder_effect", target, kv_brief()) + generated_by("drop_effect", target, kv_brief())
    planned = plan((target,), out, kv_brief(), CEILING)
    assert planned.sigma == 1 and planned.cover[0].events == ("e0", "e1", "e2", "e3")


# The kind of a probe.

def test_a_probe_carries_its_kind_and_the_unit_path_is_only_a_key():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    expression = only(plan((target,), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING))
    assert {p.kind for p in expression.probes} == {"expression"}
    history = kv_history([Expect("e2", "assert", term=eq(Role("v", INT), Lit(1)))])
    out = generated_by("drop_effect", history, kv_brief())
    planned = plan((history,), out, kv_brief(), CEILING)
    assert {p.kind for p in only(planned).probes} == {"history"} and planned.cover[0].kind == "history"


# The kind of a prediction.

def test_a_prediction_says_whether_it_allows_a_value_nothing_or_has_no_return():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    nothing = eq(Lit(1), Lit(2))
    separation = only(plan((target,), (hand(target, nothing),), kv_brief(), CEILING))
    assert separation.target[0].kind == "allows" and separation.rival[0].kind == "allows_nothing"
    assert separation.rival[0].allowed == ()
    bare = ob("note", eq(result(), Lit(1)))  # `note` declares no return, so `result` is no role of it
    unreturned = only(plan((bare,), (hand(bare, eq(result(), Lit(2))),), kv_brief(), CEILING))
    assert unreturned.code == "separating"
    assert {unreturned.target[0].kind, unreturned.rival[0].kind} == {"no_return"}


# A target that allows nothing.

def test_a_rival_that_agrees_only_where_the_target_allows_no_outcome_is_no_probe():
    target = ob("size", eq(result(), Lit(1)))
    other = ob("size", eq(result(), Lit(2)), oid="o2")
    planned = plan((target, other), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    separation = only(planned)
    assert separation.code == "no_probe" and separation.detail == "the target allows no outcome at any probe"
    assert [cast(dict[str, Any], dict(p.assignment))["n"] for p, _ids in planned.empty_target] == [1, 2, 0]
    assert all(ids == ("o1", "o2") for _p, ids in planned.empty_target)


def test_a_real_agreement_elsewhere_keeps_the_rival_agreeing_and_the_empty_probes_are_recorded():
    target = ob("size", eq(result(), Lit(1)))
    other = dataclasses.replace(ob("size", eq(result(), Lit(2)), oid="o2"), applicability=eq(var("n"), Lit(2)))
    planned = plan((target, other), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    assert only(planned).code == "agreeing"
    assert [cast(dict[str, Any], dict(p.assignment))["n"] for p, _ids in planned.empty_target] == [2]


def test_every_probe_outside_the_declared_inputs_is_no_probe_and_listed():
    target = ob("size", eq(result(), Lit(1)))
    guard = ob("size", Op("gt", (var("n"), var("n"))), oid="guard")
    planned = plan((target, guard), (hand(target, eq(result(), Lit(2))),), kv_brief(), CEILING)
    assert only(planned).code == "no_probe" and only(planned).detail == "every probe lies outside the declared inputs"
    assert planned.empty_target == () and len(planned.excluded_inputs) == 3


# An input condition's rival is a question about the call.

def test_a_rival_of_an_input_condition_is_a_call_question_and_never_an_empty_target():
    """low <= high against low < high differ only at low == high: whether clamp is ever called there."""
    condition = ob("pick", Op("le", (var("a"), var("b"))))
    rival = hand(condition, Op("lt", (var("a"), var("b"))))
    planned = plan((condition,), (rival,), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "call_question")
    assert separation.directions == ("call_question",) * len(separation.probes)
    assert all(cast(dict[str, Any], dict(p.assignment))["a"] == cast(dict[str, Any], dict(p.assignment))["b"] for p in separation.probes)
    assert [x.kind for x in separation.target] == ["allows"] * len(separation.probes)
    assert [x.kind for x in separation.rival] == ["allows_nothing"] * len(separation.probes)
    assert planned.empty_target == () and planned.cover == () and planned.sigma == 0


def test_an_input_condition_rival_that_agrees_on_every_input_is_agreeing_and_an_open_one_is_read_as_required():
    condition = ob("pick", Op("le", (var("a"), var("b"))), sign="open")
    same = hand(condition, Op("ge", (var("b"), var("a"))))
    assert only(plan((condition,), (same,), kv_brief(), CEILING)).code == "agreeing"
    differs = hand(condition, Op("lt", (var("a"), var("b"))))
    assert only(plan((condition,), (differs,), kv_brief(), CEILING)).direction == "call_question"


# An obligation a precondition rules out.

def test_an_obligation_that_applies_only_where_a_precondition_says_never_is_ruled_out():
    inside, below, above = clamp_obligations()
    ordered = Obligation("ordered", "required", Op("le", (var("low"), var("high"))), inside.scope, "known",
                         inside.provenance)
    raises = dataclasses.replace(inside, id="raises", applicability=Op("gt", (var("low"), var("high"))),
                                 body=eq(result(), Lit(0)))
    planned = plan((inside, below, above, ordered, raises), (hand(inside, eq(result(), var("low"))),), clamp_brief(), CEILING)
    assert planned.ruled_out == (("raises", "ordered"),)
    without = plan((inside, below, above, raises), (hand(inside, eq(result(), var("low"))),), clamp_brief(), CEILING)
    assert without.ruled_out == ()


def test_an_applicability_that_overlaps_the_allowed_inputs_only_partly_is_planned_on_the_allowed_part():
    inside, below, above = clamp_obligations()
    ordered = Obligation("ordered", "required", Op("le", (var("low"), var("high"))), inside.scope, "known",
                         inside.provenance)
    partly = dataclasses.replace(inside, id="partly", applicability=Op("ge", (var("low"), Lit(1))),
                                 body=eq(result(), Lit(0)))
    planned = plan((inside, below, above, ordered, partly), (hand(inside, eq(result(), var("low"))),), clamp_brief(), CEILING)
    assert planned.ruled_out == ()


def test_a_cut_enumeration_names_the_obligations_it_could_not_decide_ruled_out():
    named = ob("tag", Op("in", (var("s", "str"), Lit(("a", "b", "c", "d")))), oid="names", sign="permitted")
    target = ob("tag", Op("in", (result(), Lit((1, 2)))))
    condition = ob("tag", Op("ne", (var("s", "str"), Lit("z"))), oid="cond")
    conditioned = dataclasses.replace(ob("tag", eq(result(), Lit(1)), oid="when"), applicability=eq(var("s", "str"), Lit("a")))
    cut = plan((named, target, condition, conditioned), (hand(target, eq(result(), Lit(1))),), kv_brief(), 4)
    assert cut.ruled_out == () and cut.ruled_out_undecided == ("when",)
    decided = plan((named, target, condition, conditioned), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    assert decided.ruled_out_undecided == ()


# Preconditions.

def test_the_obligation_varied_is_not_a_precondition_for_its_own_rivals():
    """n > 50 against n > 100 differs at n = 60, where the target's own claim is False: a question about the call."""
    named = ob("size", Op("in", (var("n"), Lit((60,)))), oid="names", sign="permitted")
    target = ob("size", Op("gt", (var("n"), Lit(100))))
    planned = plan((named, target), (hand(target, Op("gt", (var("n"), Lit(50)))),), kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "call_question")
    assert 60 in [cast(dict[str, Any], dict(p.assignment))["n"] for p in separation.probes]
    assert planned.excluded_inputs == ()


def test_another_precondition_still_excludes_probes_for_a_rival_of_the_varied_obligation():
    named = ob("size", Op("in", (var("n"), Lit((60,)))), oid="names", sign="permitted")
    target = ob("size", Op("gt", (var("n"), Lit(100))))
    guard = ob("size", Op("gt", (var("n"), Lit(70))), oid="guard")
    planned = plan((named, target, guard), (hand(target, Op("gt", (var("n"), Lit(50)))),), kv_brief(), CEILING)
    assert 60 in [cast(dict[str, Any], dict(p.assignment))["n"] for p in planned.excluded_inputs]
    assert 60 not in [cast(dict[str, Any], dict(p.assignment))["n"] for p in only(planned).probes]

CLAMP = "def clamp(value: int, low: int, high: int) -> int: ...\n"


def clamp_brief():
    return read_brief("clamp", "docs", CLAMP)


def clamp_obligations():
    def clamp_ob(oid, applicability, body):
        scope = Scope(Unit("function", ("docs", "clamp")))
        return Obligation(oid, "required", body, scope, "known", Provenance("brief", (0, 5)), applicability)

    value, low, high = var("value"), var("low"), var("high")
    inside = Op("and", (Op("le", (low, value)), Op("le", (value, high))))
    return (
        clamp_ob("inside", inside, eq(result(), value)),
        clamp_ob("below", Op("lt", (value, low)), eq(result(), low)),
        clamp_ob("above", Op("gt", (value, high)), eq(result(), high)),
    )


def test_a_conflict_among_obligations_that_mention_the_result_is_reported_at_the_probes_where_it_holds():
    inside, below, above = clamp_obligations()
    rival = hand(inside, eq(result(), var("low")))
    planned = plan((inside, below, above), (rival,), clamp_brief(), CEILING)
    assert planned.empty_target and planned.excluded_inputs == ()
    for probe, ids in planned.empty_target:
        a = cast(dict[str, Any], dict(probe.assignment))
        assert a["low"] > a["high"] and a["high"] < a["value"] < a["low"]
        assert ids == ("above", "below")


def test_an_obligation_over_the_inputs_alone_excludes_its_probes_instead_of_reporting_a_conflict():
    inside, below, above = clamp_obligations()
    ordered = Obligation("ordered", "required", Op("le", (var("low"), var("high"))), inside.scope, "known",
                         inside.provenance)
    planned = plan((inside, below, above, ordered), (hand(inside, eq(result(), var("low"))),), clamp_brief(), CEILING)
    assert planned.empty_target == ()
    assert planned.excluded_inputs
    assert all(cast(dict[str, Any], dict(p.assignment))["low"] > cast(dict[str, Any], dict(p.assignment))["high"] for p in planned.excluded_inputs)
    assert only(planned).code == "separating"


# Direction per probe.

def test_each_separating_probe_has_its_own_direction_and_one_fence_makes_the_rival_a_fence():
    """The rival allows 3 at n = 0 (the target forbids it: a fence there) and 1 elsewhere (a narrowing there)."""
    target = ob("size", Op("in", (result(), Lit((1, 2, 3)))), oid="o1")
    target = dataclasses.replace(target, body=Op("in", (result(), Lit((1, 2)))))
    rival = eq(result(), Op("ifelse", (eq(var("n"), Lit(0)), Lit(3), Lit(1))))
    separation = only(plan((target,), (hand(target, rival),), kv_brief(), CEILING))
    by_n = {cast(dict[str, Any], dict(p.assignment))["n"]: d for p, d in zip(separation.probes, separation.directions)}
    assert len(separation.directions) == len(separation.probes)
    assert by_n[0] == "fence" and by_n[1] == "narrowing"
    assert (separation.code, separation.direction) == ("separating", "fence")


def test_a_fence_rival_is_covered_only_by_a_probe_where_it_fences():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    rival = eq(result(), Op("ifelse", (eq(var("n"), Lit(0)), Lit(3), Lit(1))))
    planned = plan((target,), (hand(target, rival),), kv_brief(), CEILING)
    assert [cast(dict[str, Any], dict(p.assignment))["n"] for p in planned.cover] == [0]


def test_a_narrowing_rival_is_covered_by_any_probe_that_separates_it():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    planned = plan((target,), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    assert planned.sigma == 1 and planned.cover == (only(planned).probes[0],)


def test_a_narrowing_with_a_probe_cut_by_the_ceiling_is_bounded_never_settled():
    named = ob("tag", Op("in", (var("s", "str"), Lit(("a", "b", "c", "d")))), oid="names", sign="permitted")
    target = ob("tag", Op("in", (result(), Lit((1, 2)))))
    rival = hand(target, eq(result(), Lit(1)))
    planned = plan((named, target), (rival,), kv_brief(), 4)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("bounded", None)
    assert separation.detail == "narrowing on the probes decided; a fence may lie beyond"
    assert set(separation.directions) == {"narrowing"} and separation.probes
    assert planned.exact is False
    full = only(plan((named, target), (rival,), kv_brief(), CEILING))
    assert (full.code, full.direction) == ("separating", "narrowing")


# Several obligations of one callable.

def test_each_rival_is_compared_against_its_own_obligation_not_the_first_one_of_the_callable():
    first = dataclasses.replace(ob("size", eq(result(), Lit(1)), oid="first"), applicability=eq(var("n"), Lit(0)))
    second = dataclasses.replace(ob("size", Op("in", (result(), Lit((3, 4)))), oid="second"),
                                 applicability=eq(var("n"), Lit(1)))
    own = hand(second, eq(result(), Lit(3)))
    planned = plan((first, second), (hand(first, eq(result(), Lit(2))), own), kv_brief(), CEILING)
    narrowed = {s.rival_id: s for s in planned.separations}[own.rival.id]  # type: ignore[union-attr]
    assert (narrowed.code, narrowed.direction) == ("separating", "narrowing")
    assert narrowed.target[0].allowed == (3, 4) and narrowed.rival[0].allowed == (3,)


# Open obligations.

def test_the_rival_of_an_open_obligation_is_compared_with_both_readings_taken_as_required():
    target = ob("size", Op("ge", (result(), Lit(0))), sign="open")
    planned = plan((target,), (hand(target, Op("gt", (result(), Lit(0)))),), kv_brief(), CEILING)
    separation = only(planned)
    assert separation.code == "separating"
    assert dict(separation.witnesses[0])["result"] == 0
    assert 0 in separation.target[0].allowed and 0 not in separation.rival[0].allowed


def test_an_open_obligation_that_is_not_the_varied_one_contributes_no_premise():
    target = ob("size", Op("in", (result(), Lit((1, 2)))))
    other = ob("size", eq(result(), Lit(1)), oid="o2", sign="open")
    planned = plan((target, other), (hand(target, eq(result(), Lit(1))),), kv_brief(), CEILING)
    assert (only(planned).code, only(planned).direction) == ("separating", "narrowing")


def test_an_open_history_is_compared_with_both_readings_taken_as_required():
    target = kv_history([Expect("e2", "assert", term=eq(Role("v", INT), Lit(1)))], sign="open")
    out = generated_by("drop_effect", target, kv_brief())
    assert len(out) == 1
    assert only(plan((target,), out, kv_brief(), CEILING)).code == "separating"


# The ceiling.

def many_values():
    """pick over a and b with eight named ints between them (a permitted obligation names them): 36 probes."""
    named = ob("pick", Op("in", (var("a"), Lit((5, 6, 7, 8)))), oid="names", sign="permitted")
    target = ob("pick", eq(result(), Op("add", (var("a"), var("b")))))
    return named, target, hand(target, eq(result(), Op("add", (var("b"), var("a")))))


def test_a_rival_the_probe_cut_does_not_separate_is_bounded():
    named, target, rival = many_values()
    planned = plan((named, target), (rival,), kv_brief(), 20)
    separation = only(planned)
    assert (separation.code, separation.probes) == ("bounded", ())
    assert "cut" in separation.detail
    assert planned.exact is False
    assert planned.uncovered == (separation.rival_id,)


def test_with_the_ceiling_above_the_probes_the_same_rival_agrees():
    named, target, rival = many_values()
    planned = plan((named, target), (rival,), kv_brief(), CEILING)
    assert only(planned).code == "agreeing" and planned.exact is True and planned.uncovered == ()


def test_a_solver_ceiling_that_stops_a_probe_is_bounded():
    target = ob("pick", eq(result(), Op("add", (var("a"), var("b")))))
    planned = plan((target,), (hand(target, eq(result(), Op("add", (var("b"), var("a"))))),), kv_brief(), 1)
    separation = only(planned)
    assert separation.code == "bounded" and planned.exact is False


# Histories.

def test_drop_effect_on_a_history_is_a_fence():
    target = kv_history([Expect("e2", "assert", term=eq(Role("v", INT), Lit(1)))])
    out = generated_by("drop_effect", target, kv_brief())
    assert len(out) == 1
    planned = plan((target,), out, kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert separation.target[0].expects[0].kind == "assert"


def test_return_or_raise_on_a_history_is_a_fence_wherever_the_asserts_say():
    target = kv_history([Expect("e2", "raise", exception="KeyError")])
    out = generated_by("return_or_raise", target, kv_brief())
    assert len(out) == 1
    planned = plan((target,), out, kv_brief(), CEILING)
    separation = only(planned)
    assert (separation.code, separation.direction) == ("separating", "fence")
    assert separation.target[0].expects == (Expect("e2", "raise", exception="KeyError"),)
    assert separation.rival[0].expects == ()
    assert separation.witnesses == ((),)  # the raise sets differ: no solver witness


def test_a_raise_where_the_target_returns_is_a_fence_too():
    returns = kv_history([Expect("e2", "assert", term=eq(Role("v", INT), Lit(1)))])
    raises = dataclasses.replace(returns, id="h1~1", history=History(returns.history.calls, (Expect("e2", "raise", exception="KeyError"),)))
    rival = Generated("generated", "hand", "h1", Rival("hand:h1:x:1", "hand", "t", "h1", "x", raises, (), "d"), "d")
    separation = only(plan((returns,), (rival,), kv_brief(), CEILING))
    assert (separation.code, separation.direction, separation.directions) == ("separating", "fence", ("fence",))


def test_a_return_expectation_is_an_equality_of_the_result_role():
    target = kv_history([Expect("e2", "return", term=Lit(1))])
    other = dataclasses.replace(target, id="h1~1", history=History(target.history.calls, (Expect("e2", "return", term=Lit(2)),)))
    rival = Generated("generated", "hand", "h1", Rival("hand:h1:expect/0:1", "hand", "t", "h1", "expect/0", other, (), "d"), "d")
    separation = only(plan((target,), (rival,), kv_brief(), CEILING))
    assert (separation.code, separation.direction) == ("separating", "fence")


def test_the_witness_grounding_is_the_first_probe_and_a_probe_that_separates_covers():
    calls = (
        Call("e0", None, "KV", (), (), "store"),
        Call("e1", "store", "put", (Role("k", "str"), Lit(1)), (), None),
        Call("e2", "store", "get", (Role("k", "str"),), (), "v"),
    )
    target = kv_history([Expect("e2", "assert", term=eq(Role("v", INT), Lit(1)))], calls=calls,
                        params=(("k", "str"),), grounding=(("k", "a"),))
    out = generated_by("drop_effect", target, kv_brief())
    planned = plan((target,), out, kv_brief(), CEILING)
    separation = only(planned)
    assert [cast(dict[str, Any], dict(p.assignment))["k"] for p in separation.probes] == ["a", "s0"]
    assert planned.cover == (separation.probes[0],) and planned.sigma == 1


def test_a_reordered_effect_is_compared_on_each_call_sequence():
    calls = (
        Call("e0", None, "KV", (), (), "store"),
        Call("e1", "store", "put", (Lit("a"), Lit(1)), (), None),
        Call("e2", "store", "put", (Lit("a"), Lit(2)), (), None),
        Call("e3", "store", "get", (Lit("a"),), (), "v"),
    )
    target = kv_history([Expect("e3", "assert", term=eq(Role("v", INT), Lit(2)))], calls=calls)
    out = generated_by("reorder_effect", target, kv_brief())
    assert len(out) == 1
    separation = only(plan((target,), out, kv_brief(), CEILING))
    assert (separation.code, separation.direction) == ("separating", "fence")


def test_an_identical_history_rival_agrees():
    target = kv_history([Expect("e2", "assert", term=eq(Role("v", INT), Lit(1)))])
    same = Generated("generated", "hand", "h1", Rival("hand:h1:x:1", "hand", "t", "h1", "x",
                                                      dataclasses.replace(target, id="h1~1"), (), "d"), "d")
    separation = only(plan((target,), (same,), kv_brief(), CEILING))
    assert separation.code == "agreeing"


# σ.

def exclusive_rivals(count):
    """Target result == False; rival k says result == (x == k): each differs from it at x == k only."""
    target = ob("small", eq(result("bool"), Lit(False)))
    rivals = tuple(hand(target, eq(result("bool"), eq(var("x"), Lit(k))), number=k) for k in range(1, count + 1))
    return target, rivals


def test_sigma_is_one_when_one_probe_separates_every_rival():
    target = ob("small", eq(result("bool"), Op("lt", (var("x"), Lit(10)))))
    rivals = tuple(hand(target, eq(result("bool"), Op("lt", (var("x"), Lit(k)))), number=k) for k in (9, 8))
    planned = plan((target,), rivals, kv_brief(), CEILING)
    assert [s.code for s in planned.separations] == ["separating", "separating"]
    assert planned.sigma == 1 and planned.exact is True
    assert [cast(dict[str, Any], dict(p.assignment))["x"] for p in planned.cover] == [9]


def test_sigma_is_exact_when_the_search_fits_the_ceiling():
    target, rivals = exclusive_rivals(5)
    planned = plan((target,), rivals, kv_brief(), 100)
    assert [s.code for s in planned.separations] == ["separating"] * 5
    assert (planned.sigma, planned.exact) == (5, True)
    assert sorted(cast(dict[str, Any], dict(p.assignment))["x"] for p in planned.cover) == [1, 2, 3, 4, 5]


def test_sigma_falls_back_to_greedy_and_is_not_exact_when_the_search_is_cut():
    target, rivals = exclusive_rivals(5)
    planned = plan((target,), rivals, kv_brief(), 20)
    assert (planned.sigma, planned.exact) == (5, False)
    assert sorted(cast(dict[str, Any], dict(p.assignment))["x"] for p in planned.cover) == [1, 2, 3, 4, 5]


def test_probes_of_different_units_never_cover_each_other():
    small = ob("small", eq(result("bool"), Op("lt", (var("x"), Lit(10)))))
    size = ob("size", eq(result(), Lit(1)), oid="o2")
    rivals = (hand(small, eq(result("bool"), Op("lt", (var("x"), Lit(9))))),
              hand(size, eq(result(), Lit(2))))
    planned = plan((small, size), rivals, kv_brief(), CEILING)
    assert [s.code for s in planned.separations] == ["separating", "separating"]
    assert planned.sigma == 2
    assert {probe.unit for probe in planned.cover} == {("docs", "small"), ("docs", "size")}


def test_a_bounded_rival_makes_sigma_an_upper_bound():
    named, target, rival = many_values()
    other = hand(target, eq(result(), Op("sub", (var("a"), var("b")))), number=2)
    planned = plan((named, target), (rival, other), kv_brief(), 20)
    assert [s.code for s in planned.separations][0] == "bounded"
    assert planned.exact is False


def test_a_probe_and_a_prediction_have_no_default_kind():
    """A missing kind is refused, so it cannot silently mean "expression" or "allows" (Communicating Determinism §9.7)."""
    import pytest

    with pytest.raises(TypeError):
        Probe(("docs", "size"), (("n", 3),))  # pyright: ignore[reportCallIssue] -- deliberate: omits the required kind and events, to check the refusal
    with pytest.raises(TypeError):
        separators.Prediction((1,), ())  # pyright: ignore[reportCallIssue] -- deliberate: omits the required kind, to check the refusal
    with pytest.raises(TypeError):
        Probe(("docs", "size"), (("n", 3),), "expression")  # the events are required too  # pyright: ignore[reportCallIssue] -- deliberate: omits the required events


# A probe's identity.

def test_probe_key_is_hashable_for_list_dict_and_set_values_and_exact_typed():
    def key(**assignment):
        return separators.probe_key(Probe(("docs", "f"), tuple(assignment.items()), "expression", ()))

    assert len({key(x=[1, 2]), key(x=[1, 2]), key(x=(1, 2)), key(x={1, 2}), key(x=frozenset({1, 2}))}) == 4
    assert key(x={"a": 1, "b": 2}) == key(x={"b": 2, "a": 1}) and key(x={3, 1, 2}) == key(x={2, 3, 1})
    assert len({key(x=1), key(x=True), key(x=1.0)}) == 3  # exact-typed, like values.same
    assert key(x=[[1], {2}]) != key(x=[[1], {3}])
    assert hash(key(x=[1, {2: [3]}])) == hash(key(x=[1, {2: [3]}]))


def test_the_plan_of_a_list_valued_input_has_probes_a_set_of_keys_can_hold():
    target = ob("lens", eq(result(), Op("len", (var("xs", "list"),))))
    separation = only(plan((target,), (hand(target, eq(result(), Op("len", (var("ys", "list"),)))),), kv_brief(), CEILING))
    assert len({separators.probe_key(p) for p in separation.probes}) == len(separation.probes) == 10  # 4 x 4 lists, minus the 6 where the lengths agree


# A container's domain is rich enough to separate counting and selecting.

ACCEPTANCE = "def tag_count(tags: list[str]) -> int: ...\ndef best(scores: list[int]) -> int: ...\n"


def acceptance_plan(path, body, operator):
    brief = read_brief("x", "docs", ACCEPTANCE)
    target = Obligation("o1", "required", eq(result(), body), Scope(Unit("function", ("docs", path))), "known",
                        Provenance("brief", (0, 5)))
    made = [g for g in generate((target,), brief) if g.operator == operator and g.code == "generated"][0]
    return only(plan((target,), (made,), brief, CEILING))


def test_counting_the_tags_against_counting_the_distinct_ones_separates_at_a_list_with_a_repeated_element():
    """tag_count "how many tags" against its count_unit rival len(distinct(tags)): the old domain gave only []."""
    separation = acceptance_plan("tag_count", Op("len", (var("tags", "list"),)), "count_unit")
    assert separation.code == "separating"
    lists = [dict(p.assignment)["tags"] for p in separation.probes]
    assert ["s0", "s0"] in lists and [] not in lists


def test_counting_distinct_tags_against_counting_all_of_them_separates_at_a_list_with_a_repeated_element():
    """The identity A brief, "tag_count returns how many distinct tags": its count_unit rival counts duplicates too."""
    separation = acceptance_plan("tag_count", Op("len", (Op("distinct", (var("tags", "list"),)),)), "count_unit")
    assert separation.code == "separating"
    assert ["s0", "s0"] in [dict(p.assignment)["tags"] for p in separation.probes]


def test_the_largest_against_the_smallest_separates_at_a_two_element_list():
    separation = acceptance_plan("best", Op("max", (var("scores", "list"),)), "direction")
    assert separation.code == "separating"
    assert [0, 1] in [dict(p.assignment)["scores"] for p in separation.probes]


# The outcomes at each probe (Phase 2S, unit 2): the additions leave the planner as it was.

def test_result_role_is_the_first_role_that_is_not_a_declared_parameter():
    brief = kv_brief()
    assert separators.result_role(brief, ("docs", "size")) == ("result", INT)
    assert separators.result_role(brief, ("docs", "note")) is None
    assert separators.result_role(brief, ("docs", "missing")) is None
    named = read_brief("A brief.", "docs", "def clash(result: int) -> int: ...\n")
    assert separators.result_role(named, ("docs", "clash")) == ("result_", INT)


def test_an_expression_unit_s_output_is_its_result_role():
    brief = kv_brief()
    target = ob("size", eq(result(), var("n")))
    unit = separators._build(brief, (target,), [hand(target, eq(result(), Lit(0)))], CEILING)
    assert isinstance(unit, separators._Expression) and unit.output == separators.result_role(brief, ("docs", "size"))


def test_outcomes_at_gives_one_outcome_per_probe_with_its_allowed_set_and_signs():
    brief = kv_brief()
    target = ob("size", eq(result(), Op("add", (var("n"), Lit(1)))))
    generated = (hand(target, eq(result(), var("n"))),)
    found = separators.outcomes_at((target,), generated, brief, CEILING)
    assert found and all(isinstance(o, separators.ProbeOutcome) for o in found)
    pinned = [o for o in found if len(o.allowed) == 1]
    assert pinned and all(o.signs == (("o1", "positive"),) and o.undecided == "" and o.deciding == () for o in pinned)
    unit = separators._build(brief, (target,), list(generated), CEILING)
    assert not isinstance(unit, str)
    assert [o.probe for o in found] == list(separators._enumerate(unit, CEILING)[0])


# 2C unit 0c: the raises a unit's literals name are outcomes of its result role (S17).

def test_raised_gives_each_raise_a_literal_is_or_holds_in_first_occurrence_order_one_for_each_exception():
    terms_: list[Term] = [eq(result(), Lit(Raised("E"))), Op("in", (result(), Lit((Raised("K"), 3, Raised("E"))))), Op("gt", (var("n"), Lit(2)))]
    assert separators._raised(terms_) == [Raised("E"), Raised("K")]
    assert separators._raised([Op("gt", (var("n"), Lit(2)))]) == []


def test_literals_keeps_to_the_sorts_so_a_pool_never_meets_a_raise():
    found = separators._literals([Op("in", (result(), Lit((Raised("E"), 3))))])
    assert found == [(Raised("E"), 3), 3]
    assert separators._of_sort("int", found) == [3]


def test_the_result_role_domain_holds_the_raises_after_the_sorts_values_and_an_input_domain_none():
    brief = kv_brief()
    target = ob("size", eq(result(), Lit(Raised("E"))))
    generated = (hand(target, Op("in", (result(), Lit((Raised("K"), 4))))),)
    unit = separators._build(brief, (target,), list(generated), CEILING)
    assert isinstance(unit, separators._Expression)
    rival = cast(Rival, generated[0].rival)
    domains = unit._domains({"n": 0}, ((target,), (cast(Obligation, rival.rival),)))
    values_ = domains["result"].values
    assert values_[-2:] == (Raised("E"), Raised("K"))
    assert 4 in values_[:-2] and not any(isinstance(v, Raised) for v in values_[:-2])
    assert domains["n"] == solver.Domain((0,), closed=True)
    assert all(not isinstance(v, Raised) for _name, domain in unit.input_domains() for v in domain)


def test_a_history_units_domains_hold_no_raised_for_a_raise_expectation():
    target = kv_history([Expect("e2", "raise", exception="KeyError")])
    out = generated_by("return_or_raise", target, kv_brief())
    unit = separators._build(kv_brief(), (target,), list(out), CEILING)
    assert isinstance(unit, separators._History)
    domains = unit._domains({}, (target, target))
    assert not any(isinstance(v, Raised) for domain in domains.values() for v in domain.values)


def test_a_history_unit_with_a_raise_expectation_has_the_outcome_and_the_region_it_had_before_a_raise_was_a_value():
    from uroboros import partition, resolvers, rival_state

    target = kv_history([Expect("e2", "raise", exception="KeyError")])
    out = generated_by("return_or_raise", target, kv_brief())
    probe = Probe(("history", "h1"), (), "history", ("e0", "e1", "e2"))
    outcomes = separators.outcomes_at((target,), out, kv_brief(), CEILING)
    assert outcomes == (separators.ProbeOutcome(probe, ((),), ((),), (("h1", "silent"),), (), ""),)
    planned = plan((target,), out, kv_brief(), CEILING)
    states = rival_state.states(planned, out, (target,), Unit("function", ("docs", "size")))
    [region] = partition.partition(outcomes, planned, resolvers.resolve(states)).regions
    assert (region.code, region.allowed, region.domain, region.rival_ids) == ("dof_zero", ((),), ((),), ())


# expression_domains: the planner's own domains at an assignment, for a caller that asks the solver itself (2C unit 5a).

def test_expression_domains_close_the_inputs_and_name_the_result_over_the_terms_literals():
    brief = read_brief("A brief.", "docs", DECLARATIONS)
    declared = next(c for c in brief.declarations.callables if c.path == ("docs", "size"))
    premise = Obligation("o1", "required", Op("eq", (Role("result", INT), Lit(5))), Scope(Unit("function", ("docs", "size"))),
                         "known", Provenance("brief", (0, 5)))
    context, domains = separators.expression_domains(brief, declared, (premise,), (), {"n": 11}, CEILING)
    assert context == Unit("function", ("docs", "size"))
    assert domains["n"].values == (11,) and domains["n"].closed
    assert 5 in domains["result"].values


# Phase 2M, unit 7: the outcome of a state probe carries the defaults it rests on and those it suspended.

def test_a_probe_outcome_rests_on_nothing_and_suspends_nothing_unless_it_is_told():
    probe = Probe(("docs", "size"), (("n", 1),), "expression", ())
    outcome = separators.ProbeOutcome(probe, (1,), (1,), (), (), "")
    assert (outcome.rests_on, outcome.suspended) == ((), ())


def test_computed_reads_a_before_key_of_the_assignment_as_it_reads_an_input():
    before = AtEvent("values", "before")
    term = Op("put", (before, Role("key", "str"), Role("value", "int")))
    env = {"values@before": {"a": 1}, "key": "b", "value": 2}
    computed = separators._computed([term], env)
    assert {"a": 1, "b": 2} in computed
