"""Tests for uroboros/solver.py: decide over scoped premises by exact enumeration (docs/INTENT_LANGUAGE.md, The solver)."""

from typing import Any, cast

import pytest

from uroboros import codes
from uroboros.obligations import Obligation, Provenance
from uroboros.relations import Relation
from uroboros.scope import Scope, Unit
from uroboros.values import Raised
from uroboros.solver import BLOCKER_KINDS, Domain, decide
from uroboros.terms import AtEvent, Apply, Lit, Op, Quant, Role, Term, Var

CONTEXT = Unit("function", ("m", "f"))
HERE = Scope(Unit("module", ("m",)))
ELSEWHERE = Scope(Unit("method", ("m", "g")))
DOMAINS = {"x": Domain((0, 1, 2, 3), closed=True), "y": Domain((0, 1, 2), closed=True)}
CEILING = 100

X = Role("x", "int")
Y = Role("y", "int")


def _witness(d) -> dict[str, Any]:
    assert d.witness is not None
    return d.witness


def _ob(oid, sign, body, scope=HERE, status="known", applicability: Term = Lit(True), provenance=None):
    return Obligation(oid, sign, body, scope, status, provenance or Provenance("brief", (0, 1)), applicability)


def _decide(query, premises, domains=DOMAINS, ceiling=CEILING, relations=None):
    d = decide(query, tuple(premises), CONTEXT, domains, ceiling, relations)
    assert codes.is_code("solver", d.code), d.code
    for blocker in d.blockers:
        assert blocker.split(":")[0] in BLOCKER_KINDS, blocker
    return d


def test_entailed_with_minimal_deciding_set_and_witness():
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    d = _decide(Op("ge", (X, Lit(1))), [p])
    assert d.code == "entailed"
    assert d.deciding == ("p",)
    assert _witness(d)["positive"] == {"x": 1}
    assert _witness(d)["negative"] is None


def test_refuted():
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    d = _decide(Op("eq", (X, Lit(0))), [p])
    assert d.code == "refuted"
    assert d.deciding == ("p",)
    assert _witness(d)["positive"] is None
    assert _witness(d)["negative"] is not None


def test_undetermined_with_both_witnesses_and_no_premises():
    d = _decide(Op("gt", (X, Lit(1))), [])
    assert d.code == "undetermined"
    assert d.deciding == ()
    assert d.status is None
    assert _witness(d)["positive"] is not None and _witness(d)["negative"] is not None


def test_inconsistent_names_the_contradicting_premises():
    p1 = _ob("p1", "required", Op("eq", (X, Lit(1))))
    p2 = _ob("p2", "required", Op("eq", (X, Lit(2))))
    d = _decide(Op("gt", (Y, Lit(0))), [p1, p2])
    assert d.code == "inconsistent"
    assert d.deciding == ("p1", "p2")
    assert d.witness is None


def test_out_of_scope_when_only_other_contexts_speak_of_the_query():
    p = _ob("p", "required", Op("gt", (X, Lit(0))), scope=ELSEWHERE)
    d = _decide(Op("gt", (X, Lit(0))), [p])
    assert d.code == "out_of_scope"
    assert d.deciding == ("p",)
    assert d.status == "known"


def test_out_of_scope_deciding_is_only_the_scoped_out_premises_that_speak_of_the_query():
    speaks = _ob("a", "required", Op("gt", (X, Lit(0))), scope=ELSEWHERE, status="interpolated",
                 provenance=Provenance("person", None))
    other = _ob("b", "required", Op("gt", (Y, Lit(0))), scope=ELSEWHERE)
    d = _decide(Op("gt", (X, Lit(0))), [speaks, other])
    assert d.code == "out_of_scope"
    assert d.deciding == ("a",)
    assert d.status == "interpolated"


def test_a_scoped_out_premise_beside_an_in_scope_one_is_not_out_of_scope():
    inside = _ob("p_in", "required", Op("gt", (X, Lit(0))))
    outside = _ob("p_out", "required", Op("lt", (X, Lit(2))), scope=ELSEWHERE)
    d = _decide(Op("ge", (X, Lit(1))), [inside, outside])
    assert d.code == "entailed"
    assert d.deciding == ("p_in",)


def test_an_in_scope_premise_dropped_for_a_missing_domain_still_keeps_the_query_in_scope():
    inside = _ob("p", "required", Op("and", (Op("gt", (X, Lit(0))), Op("eq", (Role("z", "int"), Lit(0))))))
    outside = _ob("q", "required", Op("gt", (X, Lit(0))), scope=ELSEWHERE)
    d = _decide(Op("gt", (X, Lit(0))), [inside, outside])
    assert d.code == "undetermined"
    assert "no_domain:p:z" in d.blockers


def test_bounded_when_the_product_exceeds_the_ceiling():
    d = _decide(Op("gt", (Op("add", (X, Y)), Lit(0))), [], ceiling=5)
    assert d.code == "bounded"
    assert d.blockers == ("ceiling:12:x,y",)
    assert d.deciding == ()


def test_ceiling_boundary_size_equal_is_not_bounded_and_one_over_is():
    query = Op("gt", (Op("add", (X, Y)), Lit(0)))
    assert _decide(query, [], ceiling=12).code == "undetermined"
    assert _decide(query, [], ceiling=11).code == "bounded"


def test_a_component_over_the_ceiling_is_skipped_named_and_another_contradiction_is_still_found():
    domains = {"x": Domain((0, 1, 2, 3), True), "y": Domain((0, 1, 2), True), "a": Domain((0, 1), True),
               "w": Domain((0, 1), True)}
    big = _ob("big", "required", Op("ge", (Op("add", (X, Y)), Lit(0))))
    p1 = _ob("p1", "required", Op("eq", (Role("a", "int"), Lit(0))))
    p2 = _ob("p2", "required", Op("eq", (Role("a", "int"), Lit(1))))
    d = _decide(Op("eq", (Role("w", "int"), Lit(0))), [big, p1, p2], domains=domains, ceiling=5)
    assert d.code == "inconsistent"
    assert d.deciding == ("p1", "p2")
    assert "ceiling:12:x,y" in d.blockers


def test_unsupported_query_for_a_role_with_no_domain():
    d = _decide(Op("gt", (Role("z", "int"), Lit(0))), [])
    assert d.code == "unsupported_query"
    assert d.blockers == ("no_domain:query:z",)


def test_unsupported_query_for_a_non_boolean_query():
    d = _decide(Lit(3), [])
    assert d.code == "unsupported_query"


def test_a_contradiction_is_found_before_the_query_is_found_unsupported():
    p1 = _ob("p1", "required", Op("eq", (X, Lit(1))))
    p2 = _ob("p2", "required", Op("eq", (X, Lit(2))))
    d = _decide(Op("gt", (Role("z", "int"), Lit(0))), [p1, p2])
    assert d.code == "inconsistent"


def test_a_contradiction_inside_the_querys_own_component_is_inconsistent_not_entailed():
    p1 = _ob("p1", "required", Op("eq", (X, Lit(1))))
    p2 = _ob("p2", "required", Op("eq", (X, Lit(2))))
    d = _decide(Op("ge", (X, Lit(0))), [p1, p2])
    assert d.code == "inconsistent"
    assert d.deciding == ("p1", "p2")


def test_a_constant_false_premise_is_inconsistent():
    p = _ob("p", "required", Lit(False))
    d = _decide(Op("gt", (X, Lit(0))), [p])
    assert d.code == "inconsistent"
    assert d.deciding == ("p",)


def test_inconsistent_deciding_set_leaves_out_an_irrelevant_premise():
    p1 = _ob("p1", "required", Op("eq", (X, Lit(1))))
    p2 = _ob("p2", "required", Op("eq", (X, Lit(2))))
    p3 = _ob("p3", "required", Op("ge", (X, Lit(0))))
    d = _decide(Op("gt", (Y, Lit(0))), [p1, p2, p3])
    assert d.deciding == ("p1", "p2")


def test_refuted_deciding_set_leaves_out_an_irrelevant_premise():
    a = _ob("a", "required", Op("gt", (X, Lit(0))))
    b = _ob("b", "required", Op("ge", (X, Lit(0))))
    d = _decide(Op("eq", (X, Lit(0))), [a, b])
    assert d.code == "refuted"
    assert d.deciding == ("a",)


def test_a_proposed_premise_is_not_used_and_is_named():
    p = _ob("p", "required", Op("eq", (X, Lit(0))), status="proposed")
    d = _decide(Op("eq", (X, Lit(0))), [p])
    assert d.code == "undetermined"
    assert "proposed_refused:p" in d.blockers
    assert d.deciding == ()


def test_forbidden_premise_contributes_its_negation():
    p = _ob("p", "forbidden", Op("eq", (X, Lit(0))))
    d = _decide(Op("eq", (X, Lit(0))), [p])
    assert d.code == "refuted"
    assert d.deciding == ("p",)


def test_permitted_and_open_premises_contribute_nothing():
    p = _ob("p", "permitted", Op("eq", (X, Lit(0))))
    q = _ob("q", "open", Op("eq", (X, Lit(0))))
    assert _decide(Op("eq", (X, Lit(0))), [p, q]).code == "undetermined"


def test_applicability_guards_the_body():
    guarded = _ob("p", "required", Op("gt", (X, Lit(0))), applicability=Op("eq", (Y, Lit(1))))
    query = Op("or", (Op("ne", (Y, Lit(1))), Op("gt", (X, Lit(0)))))
    assert _decide(query, [guarded]).code == "entailed"
    assert _decide(Op("gt", (X, Lit(0))), [guarded]).code == "undetermined"


def test_deciding_set_is_minimal():
    a = _ob("a", "required", Op("gt", (X, Lit(0))))
    b = _ob("b", "required", Op("ge", (X, Lit(0))))
    d = _decide(Op("ge", (X, Lit(1))), [a, b])
    assert d.code == "entailed"
    assert d.deciding == ("a",)


def test_an_interpolated_premise_contributes_and_the_status_is_the_weakest_deciding():
    a = _ob("a", "required", Op("ge", (X, Lit(1))), status="interpolated", provenance=Provenance("person", None))
    b = _ob("b", "required", Op("le", (X, Lit(1))))
    d = _decide(Op("eq", (X, Lit(1))), [a, b])
    assert d.code == "entailed"
    assert d.deciding == ("a", "b")
    assert d.status == "interpolated"
    assert _decide(Op("eq", (X, Lit(1))), [b, _ob("c", "required", Op("ge", (X, Lit(1))))]).status == "known"


def test_one_is_not_true_under_eq():
    domains = {"x": Domain((1, True), closed=True)}
    assert _decide(Op("eq", (X, Lit(1))), [], domains=domains).code == "undetermined"
    p = _ob("p", "required", Op("eq", (X, Lit(True))))
    assert _decide(Op("eq", (X, Lit(1))), [p], domains=domains).code == "refuted"


def test_duplicate_obligation_ids_are_refused():
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    q = _ob("p", "required", Op("lt", (X, Lit(3))))
    with pytest.raises(ValueError, match="duplicate obligation id: p"):
        decide(Op("gt", (X, Lit(0))), (p, q), CONTEXT, DOMAINS, CEILING)


def test_undefined_premise_is_unresolved_not_false_and_is_named():
    p = _ob("p", "required", Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))))
    d = _decide(Op("gt", (Y, Lit(0))), [p])
    assert d.code == "undetermined"
    assert "undefined:p:getitem: TypeError" in d.blockers


def test_undefined_premise_never_makes_a_component_inconsistent():
    p1 = _ob("p1", "required", Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))))
    p2 = _ob("p2", "required", Op("eq", (X, Lit(1))))
    assert _decide(Op("eq", (X, Lit(1))), [p1, p2]).code == "entailed"


def test_a_premise_undefined_on_only_some_assignments_leaves_those_unconstrained():
    domains = {"x": Domain((1, (2,)), closed=True)}
    p = _ob("p", "required", Op("eq", (Op("getitem", (X, Lit(0))), Lit(2))))
    d = _decide(Op("eq", (X, Lit((2,)))), [p], domains=domains)
    # x = 1 is unconstrained (the premise is undefined there), so the query is False there and True at (2,).
    assert d.code == "undetermined"
    assert d.blockers.count("undefined:p:getitem: TypeError") == 1
    assert _witness(d)["positive"] == {"x": (2,)} and _witness(d)["negative"] == {"x": 1}


def test_a_premise_undefined_at_many_assignments_records_one_blocker():
    domains = {"x": Domain((0, 1, 2, 3), closed=True)}
    p = _ob("p", "required", Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))))
    d = _decide(Op("gt", (X, Lit(0))), [p], domains=domains)
    assert [b for b in d.blockers if b.startswith("undefined:p:")] == ["undefined:p:getitem: TypeError"]


def test_blockers_match_exactly_so_ids_a_and_a_colon_b_do_not_hide_each_other():
    ab = _ob("a:b", "required", Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))))
    a = _ob("a", "required", Op("ge", (Op("getitem", (X, Lit(1))), Lit(0))))
    d = _decide(Op("gt", (Y, Lit(0))), [ab, a])
    assert "undefined:a:b:getitem: TypeError" in d.blockers
    assert "undefined:a:getitem: TypeError" in d.blockers


def test_query_undefined_on_every_assignment_is_unsupported():
    d = _decide(Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))), [])
    assert d.code == "unsupported_query"
    assert "undefined:query:getitem: TypeError" in d.blockers


def test_a_query_undefined_on_a_feasible_assignment_is_never_entailed():
    # x is an int or a tuple; x[0] is undefined for the int, which is feasible and known neither way.
    domains = {"x": Domain((1, (2,)), closed=True)}
    d = _decide(Op("eq", (Op("getitem", (X, Lit(0))), Lit(2))), [], domains=domains)
    assert d.code == "undetermined"
    assert d.blockers.count("undefined:query:getitem: TypeError") == 1
    assert _witness(d)["positive"] == {"x": (2,)}
    assert _witness(d)["negative"] is None


def test_a_query_false_where_defined_and_undefined_elsewhere_is_never_refuted():
    domains = {"x": Domain((1, (2,)), closed=True)}
    d = _decide(Op("eq", (Op("getitem", (X, Lit(0))), Lit(9))), [], domains=domains)
    assert d.code == "undetermined"
    assert _witness(d)["positive"] is None and _witness(d)["negative"] == {"x": (2,)}


def test_a_premise_that_excludes_the_undefined_assignment_lets_the_query_be_entailed():
    domains = {"x": Domain((1, (2,)), closed=True)}
    exclude = _ob("p", "required", Op("ne", (X, Lit(1))))
    d = _decide(Op("eq", (Op("getitem", (X, Lit(0))), Lit(2))), [exclude], domains=domains)
    assert d.code == "entailed"
    assert d.deciding == ("p",)
    assert not [b for b in d.blockers if b.startswith("undefined:query")]


def test_premise_with_a_role_without_a_domain_is_not_used_and_is_named():
    p = _ob("p", "required", Op("eq", (Role("z", "int"), Lit(0))))
    d = _decide(Op("gt", (X, Lit(0))), [p])
    assert d.code == "undetermined"
    assert "no_domain:p:z" in d.blockers
    assert d.deciding == ()


def test_quantifier_domain_with_no_domain_drops_the_premise_and_with_one_enumerates_it():
    body = Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0))))
    p = _ob("p", "required", body)
    assert "no_domain:p:xs" in _decide(Op("gt", (X, Lit(0))), [p]).blockers
    domains = {"xs": Domain(([1, 2], [0]), closed=True)}
    d = _decide(body, [p], domains=domains)
    assert d.code == "entailed"
    assert _witness(d)["positive"] == {"xs": [1, 2]}


def test_at_event_values_are_keyed_role_at_event():
    domains = {"x@e1": Domain((0, 1), closed=True)}
    at = AtEvent("x", "e1")
    p = _ob("p", "required", Op("eq", (at, Lit(1))))
    d = _decide(Op("ge", (at, Lit(1))), [p], domains=domains)
    assert d.code == "entailed"
    assert _witness(d)["positive"] == {"x@e1": 1}
    assert _decide(Op("ge", (at, Lit(1))), [p], domains={"x": Domain((0, 1), True)}).blockers == (
        "no_domain:p:x@e1", "no_domain:query:x@e1")


def test_relations_expand_in_the_query_and_in_premises():
    bigger = Relation("bigger", (("a", "int"), ("b", "int")), Op("gt", (Role("a", "int"), Role("b", "int"))))
    rels = {"bigger": bigger}
    p = _ob("p", "required", Apply("bigger", (X, Lit(0))))
    d = _decide(Apply("bigger", (X, Lit(0))), [p], relations=rels)
    assert d.code == "entailed"
    assert d.deciding == ("p",)
    assert _decide(Apply("bigger", (X, Lit(0))), [], relations=rels).code == "undetermined"


def test_an_open_domain_adds_an_unlisted_member_so_it_is_not_an_unnamed_premise():
    domains = {"x": Domain((0, 1, 2, 3))}
    d = _decide(Op("ge", (X, Lit(0))), [], domains=domains)
    assert d.code == "undetermined"
    assert "undefined:query:unlisted" in d.blockers
    assert "no_constraint_mentions_query" in d.blockers
    assert _witness(d)["positive"] is not None and _witness(d)["negative"] is None
    assert _decide(Op("ge", (X, Lit(0))), [], domains={"x": Domain((0, 1, 2, 3), closed=True)}).code == "entailed"


def test_a_premise_cannot_exclude_the_unlisted_member_of_an_open_domain():
    domains = {"x": Domain((0, 1, 2, 3))}
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    d = _decide(Op("ge", (X, Lit(1))), [p], domains=domains)
    assert d.code == "undetermined"
    assert "undefined:p:unlisted" in d.blockers


def test_an_empty_closed_domain_is_not_a_contradiction_and_is_named():
    domains = {"x": Domain((0, 1), closed=True), "z": Domain((), closed=True)}
    p = _ob("p", "required", Op("eq", (Role("z", "int"), Lit(0))))
    d = _decide(Op("ge", (X, Lit(0))), [p], domains=domains)
    assert d.code == "entailed"
    assert "empty_domain:p:z" in d.blockers


def test_a_query_role_with_an_empty_closed_domain_is_unsupported():
    domains = {"z": Domain((), closed=True)}
    d = _decide(Op("eq", (Role("z", "int"), Lit(0))), [], domains=domains)
    assert d.code == "unsupported_query"
    assert d.blockers == ("empty_domain:query:z",)


def test_undetermined_says_whether_any_premise_speaks_of_the_query():
    none = _decide(Op("gt", (X, Lit(1))), [])
    assert none.blockers == ("no_constraint_mentions_query",)
    other = _decide(Op("gt", (X, Lit(1))), [_ob("p", "required", Op("ge", (Y, Lit(0))))])
    assert other.blockers == ("no_constraint_mentions_query",)
    some = _decide(Op("gt", (X, Lit(1))), [_ob("p", "required", Op("ge", (X, Lit(0))))])
    assert some.blockers == ("undecided_by_constraints",)


def test_a_decided_verdict_carries_neither_undetermined_blocker():
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    assert _decide(Op("ge", (X, Lit(1))), [p]).blockers == ()


def test_a_named_equality_is_decidable_over_an_open_domain():
    domains = {"x": Domain((0, 1, 2))}
    p = _ob("p", "required", Op("eq", (X, Lit(1))))
    d = _decide(Op("eq", (X, Lit(1))), [p], domains=domains)
    assert d.code == "entailed"
    assert d.deciding == ("p",)


def test_an_ordering_premise_over_an_open_domain_leaves_the_boundary_value_undetermined():
    domains = {"x": Domain((0, 1, 2, 3))}
    p = _ob("p", "required", Op("gt", (X, Lit(2))))
    d = _decide(Op("eq", (X, Lit(3))), [p], domains=domains)
    assert d.code == "undetermined"  # x could be 4
    assert _witness(d)["positive"] == {"x": 3}
    assert _decide(Op("ge", (X, Lit(0))), [], domains=domains).code == "undetermined"


def test_a_named_value_of_another_open_domain_is_a_member_so_equality_between_roles_is_not_inconsistent():
    domains = {"x": Domain((1,)), "y": Domain((2,), closed=True)}
    p = _ob("p", "required", Op("eq", (X, Y)))
    d = _decide(Op("eq", (X, Lit(1))), [p], domains=domains)
    assert d.code != "inconsistent"
    assert d.code == "refuted"  # x = y = 2 is the only feasible assignment


def test_a_literal_in_the_query_is_a_named_value_so_an_unlisted_one_is_not_refuted():
    d = _decide(Op("eq", (X, Lit(5))), [], domains={"x": Domain((0, 1, 2))})
    assert d.code == "undetermined"
    assert _witness(d)["positive"] == {"x": 5}


def test_named_values_come_from_premise_literals_and_from_inside_containers():
    domains = {"x": Domain((0,))}
    p = _ob("p", "required", Op("in", (X, Lit([7, (8,)]))))
    # x is 7 or the tuple (8,); the tuple is not an int, so only 7 is a member of x's domain.
    assert _decide(Op("eq", (X, Lit(7))), [p], domains=domains).code == "entailed"
    # 8, named inside the tuple, is a member too, and the premise rules it out.
    d = _decide(Op("eq", (X, Lit(8))), [p], domains=domains)
    assert d.code == "refuted"
    assert _witness(d)["negative"] == {"x": 7}



def test_a_named_value_is_added_only_to_a_role_of_its_own_sort():
    domains = {"x": Domain((0,)), "s": Domain(("a",))}
    S = Role("s", "str")
    query = Op("and", (Op("eq", (S, Lit("b"))), Op("eq", (X, Lit(3)))))
    d = _decide(query, [], domains=domains)
    assert _witness(d)["positive"] == {"s": "b", "x": 3}
    # x never takes the string "b", so x == "b" is False for every member of x's domain, named values included.
    assert _decide(Op("eq", (X, Lit("b"))), [], domains=domains).code == "refuted"


def test_a_role_with_a_sort_outside_the_sorts_takes_every_named_value():
    domains = {"v": Domain((0,))}
    V = Role("v", "thing")
    d = _decide(Op("eq", (V, Lit("b"))), [], domains=domains)
    assert d.code == "undetermined"


def test_a_closed_domain_is_never_extended():
    d = _decide(Op("eq", (X, Lit(5))), [], domains={"x": Domain((0, 1, 2), closed=True)})
    assert d.code == "refuted"


def test_a_list_of_values_works_for_a_domain():
    assert Domain(cast(tuple, [0, 1])).values == (0, 1)
    assert _decide(Op("ge", (X, Lit(0))), [], domains={"x": Domain(cast(tuple, [0, 1]), closed=True)}).code == "entailed"


def test_the_id_query_is_reserved():
    with pytest.raises(ValueError, match="query"):
        decide(Op("gt", (X, Lit(0))), (_ob("query", "required", Op("gt", (X, Lit(0)))),), CONTEXT, DOMAINS, CEILING)


def test_a_witness_may_hold_unlisted_for_a_value_nothing_names():
    from uroboros.solver import UNLISTED
    d = _decide(Op("in", (X, Lit([0]))), [], domains={"x": Domain((0,))})
    assert _witness(d)["positive"] == {"x": 0}
    assert _witness(d)["negative"] == {"x": UNLISTED}


def test_a_dropped_premise_that_mentions_the_query_makes_it_undecided_not_unconstrained():
    p = _ob("p", "required", Op("and", (Op("gt", (X, Lit(0))), Op("eq", (Role("z", "int"), Lit(0))))))
    d = _decide(Op("gt", (X, Lit(1))), [p])
    assert "no_domain:p:z" in d.blockers
    assert "undecided_by_constraints" in d.blockers
    assert "no_constraint_mentions_query" not in d.blockers


def test_out_of_scope_comes_before_unsupported_query_and_before_bounded():
    z = Role("z", "int")
    out_z = _ob("p", "required", Op("gt", (z, Lit(0))), scope=ELSEWHERE)
    assert _decide(Op("gt", (z, Lit(0))), [out_z]).code == "out_of_scope"
    out_xy = _ob("q", "required", Op("gt", (Op("add", (X, Y)), Lit(0))), scope=ELSEWHERE)
    assert _decide(Op("gt", (Op("add", (X, Y)), Lit(0))), [out_xy], ceiling=5).code == "out_of_scope"


def test_a_contradiction_comes_before_out_of_scope():
    p1 = _ob("p1", "required", Op("eq", (Y, Lit(1))))
    p2 = _ob("p2", "required", Op("eq", (Y, Lit(2))))
    out = _ob("q", "required", Op("gt", (X, Lit(0))), scope=ELSEWHERE)
    assert _decide(Op("gt", (X, Lit(0))), [p1, p2, out]).code == "inconsistent"


def test_a_scoped_out_premise_speaking_only_through_its_applicability_is_a_speaker():
    p = _ob("p", "required", Op("gt", (Y, Lit(0))), scope=ELSEWHERE, applicability=Op("eq", (X, Lit(1))))
    d = _decide(Op("gt", (X, Lit(0))), [p])
    assert d.code == "out_of_scope"
    assert d.deciding == ("p",)


def test_the_ceiling_counts_the_unlisted_member_of_an_open_domain():
    domains = {"x": Domain((0, 1, 2, 3))}
    query = Op("ge", (X, Lit(0)))
    assert _decide(query, [], domains=domains, ceiling=5).code == "undetermined"
    d = _decide(query, [], domains=domains, ceiling=4)
    assert d.code == "bounded"
    assert d.blockers == ("ceiling:5:x",)


def test_refuted_and_inconsistent_over_open_domains():
    domains = {"x": Domain((0, 1, 2))}
    is_one = _ob("p", "required", Op("eq", (X, Lit(1))))
    assert _decide(Op("eq", (X, Lit(2))), [is_one], domains=domains).code == "refuted"
    is_two = _ob("q", "required", Op("eq", (X, Lit(2))))
    d = _decide(Op("gt", (X, Lit(0))), [is_one, is_two], domains=domains)
    assert d.code == "inconsistent"
    assert d.deciding == ("p", "q")


def test_a_forbidden_premise_over_an_open_domain_refutes_what_it_forbids():
    domains = {"x": Domain((0, 1, 2))}
    p = _ob("p", "forbidden", Op("eq", (X, Lit(1))))
    assert _decide(Op("eq", (X, Lit(1))), [p], domains=domains).code == "refuted"
    assert _decide(Op("ne", (X, Lit(1))), [p], domains=domains).code == "entailed"


def test_ne_and_not_in_hold_at_the_unlisted_member_through_the_solver():
    domains = {"x": Domain((0, 1))}
    p = _ob("p", "required", Op("ne", (X, Lit(0))))
    assert _decide(Op("ne", (X, Lit(0))), [p], domains=domains).code == "entailed"
    q = _ob("q", "required", Op("not_in", (X, Lit([0]))))
    assert _decide(Op("not_in", (X, Lit([0]))), [q], domains=domains).code == "entailed"
    assert _decide(Op("ne", (X, Lit(0))), [], domains=domains).code == "undetermined"


def test_status_of_an_inconsistent_and_of_a_refuted_decision():
    weak = _ob("a", "required", Op("eq", (X, Lit(1))), status="interpolated", provenance=Provenance("person", None))
    strong = _ob("b", "required", Op("eq", (X, Lit(2))))
    assert _decide(Op("gt", (Y, Lit(0))), [weak, strong]).status == "interpolated"
    assert _decide(Op("eq", (X, Lit(0))), [weak]).status == "interpolated"
    assert _decide(Op("eq", (X, Lit(0))), [strong]).status == "known"


def test_a_proposed_premise_does_not_keep_the_query_in_scope():
    proposed = _ob("p", "required", Op("gt", (X, Lit(0))), status="proposed")
    out = _ob("q", "required", Op("gt", (X, Lit(0))), scope=ELSEWHERE)
    d = _decide(Op("gt", (X, Lit(0))), [proposed, out])
    assert d.code == "out_of_scope"
    assert d.deciding == ("q",)
    assert "proposed_refused:p" in d.blockers


def test_a_query_with_no_roles_is_never_out_of_scope():
    out = _ob("q", "required", Op("gt", (X, Lit(0))), scope=ELSEWHERE)
    assert _decide(Lit(True), [out]).code == "entailed"
    assert _decide(Lit(False), [out]).code == "refuted"


def test_a_quantifier_over_an_unlisted_domain_is_unresolved_in_the_solver():
    body = Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0))))
    d = _decide(body, [], domains={"xs": Domain(([1, 2],))})
    assert d.code == "undetermined"
    assert _witness(d)["positive"] == {"xs": [1, 2]}
    assert any(b.startswith("undefined:query:") for b in d.blockers)
    assert _decide(body, [], domains={"xs": Domain(([1, 2],), closed=True)}).code == "entailed"


# 2C unit 0b: a raise the component names is a value of a role the component compares with it (S17).

AGE = Role("age", "int")
RESULT = Role("result", "int")
RAISE_E = Lit(Raised("E"))
RAISE_K = Lit(Raised("K"))


def _raise_domains(age, result=(0, 1), result_closed=False):
    return {"age": Domain(age, closed=True), "result": Domain(result, closed=result_closed)}


def _raises_when_age_below_zero():
    return _ob("r", "required", Op("eq", (RESULT, RAISE_E)), applicability=Op("lt", (AGE, Lit(0))))


def test_a_raise_a_premise_names_is_entailed_where_it_applies():
    d = _decide(Op("eq", (RESULT, RAISE_E)), [_raises_when_age_below_zero()], _raise_domains((-1,)))
    assert d.code == "entailed"
    assert d.deciding == ("r",)


def test_a_raise_is_undetermined_where_no_premise_speaks():
    d = _decide(Op("eq", (RESULT, RAISE_E)), [_raises_when_age_below_zero()], _raise_domains((5,)))
    assert d.code == "undetermined"


def test_a_value_is_refuted_where_the_raise_is_required():
    d = _decide(Op("eq", (RESULT, Lit(0))), [_raises_when_age_below_zero()], _raise_domains((-1,)))
    assert d.code == "refuted"


def test_another_raise_is_refuted_where_the_raise_is_required():
    d = _decide(Op("eq", (RESULT, RAISE_K)), [_raises_when_age_below_zero()], _raise_domains((-1,)))
    assert d.code == "refuted"


def test_a_raise_and_a_value_at_one_input_are_a_collision():
    value = _ob("v", "required", Op("eq", (RESULT, Lit(0))), applicability=Op("lt", (AGE, Lit(0))))
    d = _decide(Op("eq", (RESULT, RAISE_E)), [_raises_when_age_below_zero(), value], _raise_domains((-1,)))
    assert d.code == "inconsistent"
    assert d.deciding == ("r", "v")


def test_a_claim_about_a_value_is_undefined_at_the_raise_so_the_raise_is_entailed():
    nonneg = _ob("n", "required", Op("ge", (RESULT, Lit(0))))
    big = _ob("r", "required", Op("eq", (RESULT, RAISE_E)), applicability=Op("gt", (AGE, Lit(100))))
    domains = _raise_domains((150,))
    assert _decide(Op("eq", (RESULT, RAISE_E)), [nonneg, big], domains).code == "entailed"
    d = _decide(Op("ge", (RESULT, Lit(0))), [nonneg, big], domains)
    assert d.code == "unsupported_query"


def test_a_closed_domain_is_never_extended_with_a_raise():
    only = _ob("r", "required", Op("eq", (RESULT, RAISE_E)))
    d = _decide(Op("eq", (RESULT, Lit(0))), [only], _raise_domains((-1,), result_closed=True))
    assert d.code == "inconsistent"


def test_an_input_role_takes_no_raise():
    d = _decide(Op("eq", (AGE, RAISE_E)), [], _raise_domains((1,)))
    assert d.code == "refuted"


def test_a_raise_in_a_container_is_a_member_of_the_role_compared_with_it():
    held = _ob("h", "required", Op("in", (RESULT, Lit((Raised("E"), 5)))))
    d = _decide(Op("eq", (RESULT, RAISE_E)), [held], _raise_domains((1,)))
    assert d.code == "undetermined"
    assert _witness(d)["positive"] == {"result": Raised("E")}
    assert _witness(d)["negative"] == {"result": 5}


def test_a_raise_is_not_a_member_of_a_role_the_component_does_not_compare_with_it():
    other = Role("other", "int")
    domains = {**_raise_domains((1,)), "other": Domain((0, 1))}
    d = _decide(Op("eq", (other, Lit(0))), [_raises_when_age_below_zero()], domains)
    assert d.code == "undetermined"
    assert all(not isinstance(v, Raised) for v in _witness(d)["negative"].values())


def test_a_raise_listed_in_a_callers_open_domain_is_a_member_as_any_value_is():
    d = _decide(Op("eq", (RESULT, Lit(0))), [], _raise_domains((1,), result=(0, Raised("E"))))
    assert d.code == "undetermined"
    assert _witness(d)["negative"] == {"result": Raised("E")}
