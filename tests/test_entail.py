"""Intent-authored tests for the program-domain entailment engine (``uroboros/harness/entail.py``; docs/ARCHITECTURE.md,
The build, item 7), ported from TrialLedger's layer two at 4716ee6.

The age-band rules are the second stage's measured probe: child 0..12, teen 13..19, adult 20..64, senior 65+, a
negative age refused with ValueError, over an integer age and one closed result. A witness is decided with its call
pinned as a premise, so the proof names the rule that decides it and the pin.

Positive: the off-by-one witness is refuted by the child rule; each band's witness is entailed by its own rule; the
outcomes of one result exclude each other; integer comparisons normalise to >= and < against an integer, so an
integer domain has no fractional gap; membership is a disjunction; a closed key is decided by elimination; float
thresholds are exact; the decision is the same in any order; cover reports the silent region and the overlap.
Negative: a proposed premise never decides; nothing is entailed from a contradiction; a fraction pinned on an integer
key is unsupported, never inconsistent; an unnamed string is never a named one; an outcome outside the declared ones
is refuted by the declaration alone; the bound abstains and never guesses; a value of the wrong type is refused by
name."""

from __future__ import annotations

import itertools

import pytest

from uroboros.harness.entail import (
    ENTAILED,
    INCONSISTENT,
    REFUTED,
    UNDETERMINED,
    UNSUPPORTED,
    AllOf,
    AnyOf,
    Decision,
    Literal,
    Not,
    Premise,
    cover,
    decide,
    formula_problem,
)

AGE, RESULT = "age_band.age", "age_band.result"
CHILD, TEEN, ADULT, SENIOR, REFUSED = "returns:'child'", "returns:'teen'", "returns:'adult'", "returns:'senior'", "raises:ValueError"
TYPES = {AGE: "int", RESULT: ("enum", (CHILD, TEEN, ADULT, SENIOR, REFUSED))}


def rule(ident: str, conditions: list, outcome: str, status: str = "known") -> Premise:
    """A case-split rule as the premises compiler writes one: the conjunction of its conditions on the age decides
    the result."""
    return Premise(ident, AllOf(tuple(Literal(AGE, op, value) for op, value in conditions)), Literal(RESULT, "==", outcome), status)


BANDS = (
    rule("child", [(">=", 0), ("<=", 12)], CHILD),
    rule("teen", [(">=", 13), ("<=", 19)], TEEN),
    rule("adult", [(">=", 20), ("<=", 64)], ADULT),
    rule("senior", [(">=", 65)], SENIOR),
    rule("negative", [("<", 0)], REFUSED),
)
SILENT_ON_NEGATIVES = BANDS[:4]
CHILD_TO_13 = (rule("child", [(">=", 0), ("<=", 13)], CHILD), *BANDS[1:])


def pin(age: object) -> Premise:
    return Premise("pin", None, Literal(AGE, "==", age))


def witness(age: object, outcome: str, rules: tuple = BANDS, types: dict = TYPES) -> Decision:
    """Detective's witness ``age_band(age) -> outcome`` decided by the rules, the call pinned as a premise."""
    return decide([*rules, pin(age)], Literal(RESULT, "==", outcome), types)


# ── The probe's verdicts ────────────────────────────────────────────────────────────────────────────────────────────


def test_the_off_by_one_witness_is_refuted_by_the_child_rule_and_the_pin():
    assert witness(12, TEEN) == Decision(REFUTED, ("child", "pin"), ())


@pytest.mark.parametrize(
    ("age", "outcome", "proof"),
    [
        (12, CHILD, ("child", "pin")),
        (0, CHILD, ("child", "pin")),
        (13, TEEN, ("pin", "teen")),
        (19, TEEN, ("pin", "teen")),
        (20, ADULT, ("adult", "pin")),
        (64, ADULT, ("adult", "pin")),
        (65, SENIOR, ("pin", "senior")),
        (10**6, SENIOR, ("pin", "senior")),
        (-1, REFUSED, ("negative", "pin")),
    ],
)
def test_each_band_witness_is_entailed_by_its_own_rule_and_the_pin(age, outcome, proof):
    assert witness(age, outcome) == Decision(ENTAILED, proof, ())


def test_a_negative_age_that_returns_a_band_is_refuted_by_the_refusal_rule():
    assert witness(-1, CHILD) == Decision(REFUTED, ("negative", "pin"), ())


def test_the_outcomes_of_one_result_exclude_each_other():
    """The result is one closed variable: where child is entailed, every other declared outcome is refuted by the
    same rule."""
    for outcome in (TEEN, ADULT, SENIOR, REFUSED):
        assert witness(5, outcome) == Decision(REFUTED, ("child", "pin"), ())


def test_an_outcome_outside_the_declared_ones_is_refuted_by_the_declaration_alone():
    """A mutant can raise what no premise names. The closed result cannot hold it, so the refutation needs no
    premise: the proof is empty, and the caller finds the entailed outcome itself."""
    assert witness(12, "raises:TypeError") == Decision(REFUTED, (), ())


# ── Integer and other types ─────────────────────────────────────────────────────────────────────────────────────────


def test_integer_comparisons_are_normalised_to_an_integer_threshold():
    """``x <= 12.5`` and ``x < 13`` are one constraint over the integers, as are ``x > 12.5`` and ``x >= 13``."""
    below = [Premise("p", None, Literal(AGE, "<=", 12.5))]
    assert decide(below, Literal(AGE, "<", 13), TYPES).result == ENTAILED
    assert decide(below, Literal(AGE, ">=", 13), TYPES).result == REFUTED
    assert decide(below, Literal(AGE, "==", 12), TYPES).result == UNDETERMINED
    above = [Premise("p", None, Literal(AGE, ">", 12.5))]
    assert decide(above, Literal(AGE, ">=", 13), TYPES).result == ENTAILED
    assert decide(above, Literal(AGE, "<", 13), TYPES).result == REFUTED
    assert decide([Premise("p", None, Literal(AGE, "<", 12.5))], Literal(AGE, "<=", 12), TYPES).result == ENTAILED


def test_an_integer_key_has_no_fractional_gap_where_a_float_key_has_one():
    """The same rules over a real-valued age leave the gaps between the bands undecided (TrialLedger's
    measurements); over an integer age there is no gap to leave."""
    assert cover(BANDS, (AGE,), TYPES, RESULT) == {"covered": True, "uncovered": [], "overlaps": [], "blockers": []}
    real = {**TYPES, AGE: "float"}
    assert cover(BANDS, (AGE,), real, RESULT)["uncovered"] == [{AGE: 12.5}, {AGE: 19.5}, {AGE: 64.5}]


def test_a_fraction_pinned_on_an_integer_key_is_unsupported_never_inconsistent():
    """A witness of 19.5 on an integer parameter is a type error for the caller, not two premises in conflict."""
    assert witness(19.5, TEEN) == Decision(UNSUPPORTED, (), ("premise:pin:value_not_of_type:age_band.age",))
    assert witness(13.0, TEEN).result == ENTAILED


def test_an_integer_stays_exact_far_beyond_any_threshold():
    assert witness(10**30, SENIOR) == Decision(ENTAILED, ("pin", "senior"), ())
    assert witness(-(10**30), REFUSED) == Decision(ENTAILED, ("negative", "pin"), ())


def test_float_thresholds_are_compared_exactly():
    x = "f.x"
    types = {x: "float"}
    above = [Premise("p", None, Literal(x, ">", 0.1))]
    assert decide(above, Literal(x, ">=", 0.1), types).result == ENTAILED
    assert decide(above, Literal(x, "==", 0.1), types).result == REFUTED
    assert decide(above, Literal(x, ">", 0.2), types).result == UNDETERMINED
    assert decide([Premise("p", None, Literal(x, ">", 1e308))], Literal(x, ">", 1e308), types).result == ENTAILED


def test_membership_is_a_disjunction_of_equalities():
    within = [Premise("p", None, Literal(AGE, "in", (1, 2, 3)))]
    assert decide(within, Literal(AGE, "<", 4), TYPES).result == ENTAILED
    assert decide(within, Literal(AGE, "==", 2), TYPES).result == UNDETERMINED
    outside = [Premise("p", None, Literal(AGE, "not_in", (1, 2, 3))), Premise("q", None, Literal(AGE, ">=", 1))]
    assert decide(outside, Literal(AGE, ">=", 4), TYPES) == Decision(ENTAILED, ("p", "q"), ())


def test_a_closed_key_is_decided_by_elimination_and_an_open_one_never_is():
    """An enumeration and a bool hold only their declared values; a str holds any value, so excluding every value
    named never fixes it."""
    types = {"f.mode": ("enum", ("fast", "slow")), "f.flag": "bool", "f.name": "str"}
    assert decide([Premise("p", None, Literal("f.mode", "!=", "fast"))], Literal("f.mode", "==", "slow"), types).result == ENTAILED
    assert decide([Premise("p", None, Literal("f.flag", "!=", True))], Literal("f.flag", "==", False), types).result == ENTAILED
    named = [Premise("p", None, Literal("f.name", "not_in", ("a", "b")))]
    assert decide(named, Literal("f.name", "==", "c"), types).result == UNDETERMINED
    assert decide(named, Literal("f.name", "==", "a"), types).result == REFUTED


def test_an_unnamed_string_is_never_equal_to_a_named_one():
    types = {"f.name": "str", "f.result": ("enum", ("returns:1", "returns:2"))}
    one = [Premise("one", Literal("f.name", "==", "a"), Literal("f.result", "==", "returns:1")), Premise("pin", None, Literal("f.name", "==", "b"))]
    assert decide(one, Literal("f.result", "==", "returns:1"), types).result == UNDETERMINED


def test_connectives_keep_their_structure():
    """Not(AllOf(a, b)) excludes only the conjunction; AllOf(Not(a), b) excludes a."""
    a, b = Literal(AGE, ">=", 10), Literal(AGE, "<", 20)
    not_both = [Premise("p", None, Not(AllOf((a, b))))]
    assert decide(not_both, Literal(AGE, ">=", 20), TYPES).result == UNDETERMINED
    assert decide(not_both, Literal(AGE, "==", 15), TYPES).result == REFUTED
    either = [Premise("p", None, AnyOf((Literal(AGE, "<", 0), Literal(AGE, ">", 100))))]
    assert decide(either, Literal(AGE, "==", 50), TYPES).result == REFUTED
    assert decide([Premise("p", None, AllOf((Not(a), b)))], Literal(AGE, "<", 10), TYPES).result == ENTAILED


# ── Premises: proposed, inconsistent, unrelated ─────────────────────────────────────────────────────────────────────


def test_a_proposed_premise_never_decides_and_is_named_as_a_blocker():
    proposed_child = (rule("child", [(">=", 0), ("<=", 12)], CHILD, status="proposed"), *BANDS[1:])
    decided = witness(12, CHILD, proposed_child)
    assert decided.result == UNDETERMINED
    assert decided.blockers == ("proposed_refused:child", "undecided_by_constraints")
    only_proposed = [rule("child", [(">=", 0)], CHILD, status="proposed")]
    assert decide(only_proposed, Literal(RESULT, "==", CHILD), TYPES) == Decision(
        UNDETERMINED, (), ("no_constraint_mentions_query", "proposed_refused:child")
    )


def test_a_known_premise_still_decides_beside_a_proposed_rival():
    rival = rule("rival", [(">=", 0), ("<=", 12)], TEEN, status="proposed")
    assert witness(12, CHILD, (*BANDS, rival)) == Decision(ENTAILED, ("child", "pin"), ("proposed_refused:rival",))


def test_two_rules_deciding_different_outcomes_at_a_witness_are_inconsistent_and_entail_nothing():
    """child written as 0..13 overlaps teen at 13. With the pin a premise, the conflict needs the pin too: child and
    teen alone are satisfiable at 15."""
    for outcome in (CHILD, TEEN, ADULT):
        assert witness(13, outcome, CHILD_TO_13) == Decision(INCONSISTENT, ("child", "pin", "teen"), ())
    assert witness(14, TEEN, CHILD_TO_13) == Decision(ENTAILED, ("pin", "teen"), ())


def test_a_contradiction_anywhere_is_inconsistent_even_unrelated_to_the_query():
    clash = [Premise("low", None, Literal("f.x", "<", 0)), Premise("high", None, Literal("f.x", ">", 0))]
    decided = decide([*BANDS, pin(12), *clash], Literal(RESULT, "==", CHILD), {**TYPES, "f.x": "int"})
    assert decided == Decision(INCONSISTENT, ("high", "low"), ())


def test_a_query_no_premise_mentions_is_undetermined():
    decided = decide(list(BANDS), Literal("f.other", "==", 1), {**TYPES, "f.other": "int"})
    assert decided == Decision(UNDETERMINED, (), ("no_constraint_mentions_query",))


def test_an_undecided_query_names_every_premise_considered():
    """TrialLedger's undecided proof: the premises of the query's component, none of which settles it."""
    decided = decide(list(BANDS), Literal(RESULT, "==", CHILD), TYPES)
    assert decided == Decision(UNDETERMINED, ("adult", "child", "negative", "senior", "teen"), ("undecided_by_constraints",))


def test_the_decision_is_the_same_in_any_order():
    premises = (*BANDS[:3], pin(12))
    for query in (Literal(RESULT, "==", TEEN), Literal(RESULT, "==", CHILD)):
        assert len({decide(list(order), query, TYPES) for order in itertools.permutations(premises)}) == 1


def test_the_resource_bound_abstains_and_never_guesses():
    """A decision cut by the bound is UNDETERMINED with no proof. A coverage check cut by it is never covered and says
    why: a sample past the bound checks no point, and a point whose own check passed it is uncovered, never decided."""
    assert decide([*BANDS, pin(12)], Literal(RESULT, "==", TEEN), TYPES, bound=8) == Decision(UNDETERMINED, (), ("resource_bound",))
    assert cover(BANDS, (AGE,), TYPES, RESULT, bound=4) == {"covered": False, "uncovered": [], "overlaps": [], "blockers": ["resource_bound"]}
    cut = cover(BANDS, (AGE,), TYPES, RESULT, bound=20)
    assert (cut["covered"], len(cut["uncovered"]), cut["overlaps"], cut["blockers"]) == (False, 12, [], ["resource_bound"])


# ── Refusals by name ────────────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    ("query", "types", "blocker"),
    [
        (Literal(AGE, "==", True), TYPES, "query:value_not_of_type:age_band.age"),
        (Literal(AGE, "<", "12"), TYPES, "query:value_not_of_type:age_band.age"),
        (Literal(AGE, "<", float("nan")), TYPES, "query:value_not_of_type:age_band.age"),
        (Literal(AGE, "in", ()), TYPES, "query:value_not_of_type:age_band.age"),
        (Literal(RESULT, "<", CHILD), TYPES, "query:op_not_for_type:age_band.result"),
        (Literal(AGE, "~", 1), TYPES, "query:op_outside_vocabulary:age_band.age"),
        (Literal("f.nobody", "==", 1), TYPES, "query:untyped_key:f.nobody"),
        (Literal("f.xs", "==", 1), {"f.xs": "list"}, "query:type_outside_vocabulary:f.xs"),
        (Literal("f.e", "==", 1), {"f.e": ("enum", ())}, "query:type_outside_vocabulary:f.e"),
        ("age < 12", TYPES, "query:not_formula"),
    ],
)
def test_a_query_outside_the_vocabulary_is_unsupported_by_name(query, types, blocker):
    assert decide(list(BANDS), query, types) == Decision(UNSUPPORTED, (), (blocker,))


def test_a_premise_outside_the_vocabulary_is_unsupported_by_name():
    query = Literal(RESULT, "==", CHILD)
    assert decide([*BANDS, BANDS[0]], query, TYPES).blockers == ("duplicate_premise_id:child",)
    assert decide([Premise("", None, query)], query, TYPES).blockers == ("premise_without_id",)
    assert decide([Premise("p", None, query, status="maybe")], query, TYPES).blockers == ("status_outside_vocabulary:p",)
    assert decide([Premise("p", None, Literal(AGE, ">=", "0"))], query, TYPES).blockers == ("premise:p:value_not_of_type:age_band.age",)


def test_formula_problem_names_what_the_premises_compiler_must_refuse():
    assert formula_problem(AllOf((Literal(AGE, ">=", 0), Literal(RESULT, "==", CHILD))), TYPES) == "ok"
    assert formula_problem(Not(Literal("f.x", "==", 1)), TYPES) == "untyped_key:f.x"
    assert formula_problem(AnyOf([Literal(AGE, "<=", "12")]), TYPES) == "value_not_of_type:age_band.age"


# ── Coverage: the authoring gate's check ────────────────────────────────────────────────────────────────────────────


def test_cover_reports_the_region_no_rule_decides():
    assert cover(SILENT_ON_NEGATIVES, (AGE,), TYPES, RESULT) == {"covered": False, "uncovered": [{AGE: -1}], "overlaps": [], "blockers": []}


def test_cover_reports_where_two_rules_decide_different_outcomes():
    """With the pin as the check's own condition, the overlap names just the two rules and the point."""
    assert cover(CHILD_TO_13, (AGE,), TYPES, RESULT) == {"covered": False, "uncovered": [], "overlaps": [["child", "teen", {AGE: 13}]], "blockers": []}


def test_cover_tries_each_threshold_on_both_sides():
    """Rules for 0..12 and 14+ leave 13 alone; the sample reaches it from both thresholds."""
    gapped = (rule("child", [(">=", 0), ("<=", 12)], CHILD), rule("older", [(">=", 14)], TEEN), BANDS[4])
    assert cover(gapped, (AGE,), TYPES, RESULT)["uncovered"] == [{AGE: 13}]


def test_cover_reports_every_key_by_its_full_name_even_one_no_premise_names():
    """An assignment carries each key in ``keys``, in order; a key no premise reads is sampled at one value and
    changes nothing."""
    types = {**TYPES, "age_band.unit": "str"}
    assert cover(SILENT_ON_NEGATIVES, (AGE, "age_band.unit"), types, RESULT)["uncovered"] == [{AGE: -1, "age_band.unit": ""}]


def test_cover_reads_only_known_premises_and_refuses_misuse_by_name():
    proposed = (*BANDS[:4], rule("negative", [("<", 0)], REFUSED, status="proposed"))
    assert cover(proposed, (AGE,), TYPES, RESULT)["uncovered"] == [{AGE: -1}]
    with pytest.raises(ValueError, match="outcome_not_closed:age_band.age"):
        cover(BANDS, (AGE,), TYPES, AGE)
    with pytest.raises(ValueError, match="untyped_key:f.x"):
        cover(BANDS, ("f.x",), TYPES, RESULT)


def test_the_sample_and_the_domain_name_every_cell_a_comparison_can_tell_apart():
    """``cover``'s sample and the enumeration's domain, per type, as their docstrings state. A str key: the values named
    and one more, chosen so it is never one of them. A key no comparison names: 0. A float key: each threshold, its
    neighbours and each midpoint; an int key the same with no midpoint, since an integer domain has no cell between
    two integers. A closed key: its declared values. The domain needs only one value below the least threshold for an
    int key, and one beyond each end and each midpoint for a float key."""
    from fractions import Fraction

    from uroboros.harness.entail import UNLISTED, _domain, _sample

    assert _sample("str", ["a", "b"]) == ["a", "b", ""] and _sample("str", ["", "?"]) == ["", "?", "??"]
    assert _sample("str", ["", "abc"]) == ["", "abc", "????"]
    assert _sample("int", []) == [0] and _domain("int", []) == [0] and _domain("float", []) == [0]
    assert _sample("float", [Fraction(1), Fraction(4)]) == [0, 1, 2, Fraction(5, 2), 3, 4, 5]
    assert _sample("int", [1, 4]) == [0, 1, 2, 3, 4, 5]
    assert _sample(("enum", ("a", "b")), []) == ["a", "b"] and _sample("bool", []) == [False, True]
    assert _domain("int", [5, 1]) == [0, 1, 5]
    assert _domain("float", [Fraction(1), Fraction(3)]) == [0, 1, 2, 3, 4]
    assert _domain("str", ["x"]) == ["x", UNLISTED] and _domain("bool", []) == [False, True]


def test_a_query_that_names_new_thresholds_is_held_to_the_bound_too():
    """The premises alone fit the bound, but the query's own thresholds widen the enumeration past it: the decision
    abstains with ``resource_bound`` rather than deciding on a domain cut short. One more assignment of room, and the
    same query is decided as far as the premises allow."""
    premises = [Premise("p", None, Literal("f.x", ">=", 0))]
    query = AnyOf((Literal("f.x", "<", 5), Literal("f.x", "<", 7)))
    assert decide(premises, query, {"f.x": "int"}, bound=3) == Decision(UNDETERMINED, (), ("resource_bound",))
    assert decide(premises, query, {"f.x": "int"}, bound=4) == Decision(UNDETERMINED, ("p",), ("undecided_by_constraints",))
