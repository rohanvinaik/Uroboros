"""Tests for uroboros/solver.py: decide over scoped premises by exact enumeration (docs/INTENT_LANGUAGE.md, The solver)."""

from uroboros import codes
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.solver import decide
from uroboros.terms import Lit, Op, Role

CONTEXT = Unit("function", ("m", "f"))
HERE = Scope(Unit("module", ("m",)))
ELSEWHERE = Scope(Unit("method", ("m", "g")))
DOMAINS = {"x": (0, 1, 2, 3), "y": (0, 1, 2)}
CEILING = 100

X = Role("x", "int")
Y = Role("y", "int")


def _ob(oid, sign, body, scope=HERE, status="known", applicability=Lit(True)):
    return Obligation(oid, sign, body, scope, status, Provenance("brief", (0, 1)), applicability)


def _decide(query, premises, domains=DOMAINS, ceiling=CEILING, relations=None):
    d = decide(query, tuple(premises), CONTEXT, domains, ceiling, relations)
    assert codes.is_code("solver", d.code), d.code
    return d


def test_entailed_with_minimal_deciding_set_and_witness():
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    d = _decide(Op("ge", (X, Lit(1))), [p])
    assert d.code == "entailed"
    assert d.deciding == ("p",)
    assert d.witness["positive"] == {"x": 1}
    assert d.witness["negative"] is None


def test_refuted():
    p = _ob("p", "required", Op("gt", (X, Lit(0))))
    d = _decide(Op("eq", (X, Lit(0))), [p])
    assert d.code == "refuted"
    assert d.deciding == ("p",)
    assert d.witness["positive"] is None
    assert d.witness["negative"] is not None


def test_undetermined_with_both_witnesses_and_no_premises():
    d = _decide(Op("gt", (X, Lit(1))), [])
    assert d.code == "undetermined"
    assert d.deciding == ()
    assert d.witness["positive"] is not None and d.witness["negative"] is not None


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
    assert d.deciding == ()


def test_bounded_when_the_product_exceeds_the_ceiling():
    d = _decide(Op("gt", (Op("add", (X, Y)), Lit(0))), [], ceiling=5)
    assert d.code == "bounded"
    assert d.blockers == ("ceiling:12",)


def test_unsupported_query_for_a_role_with_no_domain():
    d = _decide(Op("gt", (Role("z", "int"), Lit(0))), [])
    assert d.code == "unsupported_query"


def test_unsupported_query_for_a_non_boolean_query():
    d = _decide(Lit(3), [])
    assert d.code == "unsupported_query"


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


def test_one_is_not_true_under_eq():
    domains = {"x": (1, True)}
    assert _decide(Op("eq", (X, Lit(1))), [], domains=domains).code == "undetermined"
    p = _ob("p", "required", Op("eq", (X, Lit(True))))
    assert _decide(Op("eq", (X, Lit(1))), [p], domains=domains).code == "refuted"


def test_undefined_premise_is_unresolved_not_false_and_is_named():
    p = _ob("p", "required", Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))))
    d = _decide(Op("gt", (Y, Lit(0))), [p])
    assert d.code == "undetermined"
    assert "undefined:p:getitem: TypeError" in d.blockers


def test_undefined_premise_never_makes_a_component_inconsistent():
    p1 = _ob("p1", "required", Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))))
    p2 = _ob("p2", "required", Op("eq", (X, Lit(1))))
    assert _decide(Op("eq", (X, Lit(1))), [p1, p2]).code == "entailed"


def test_query_undefined_on_some_assignments_counts_for_neither_side():
    # getitem(x, 0) is a TypeError for every int x, so the query is undefined everywhere: unsupported.
    d = _decide(Op("ge", (Op("getitem", (X, Lit(0))), Lit(0))), [])
    assert d.code == "unsupported_query"
    assert "undefined:query:getitem: TypeError" in d.blockers


def test_query_undefined_on_some_assignments_is_recorded_and_the_rest_decides():
    # x is an int or a tuple; x[0] is undefined for ints and decides for tuples.
    domains = {"x": (1, (2,))}
    d = _decide(Op("eq", (Op("getitem", (X, Lit(0))), Lit(2))), [], domains=domains)
    assert d.code == "entailed"
    assert "undefined:query:getitem: TypeError" in d.blockers
    assert d.witness["positive"] == {"x": (2,)}
    assert d.witness["negative"] is None


def test_premise_with_a_role_without_a_domain_is_not_used_and_is_named():
    p = _ob("p", "required", Op("eq", (Role("z", "int"), Lit(0))))
    d = _decide(Op("gt", (X, Lit(0))), [p])
    assert d.code == "undetermined"
    assert "no_domain:p:z" in d.blockers
    assert d.deciding == ()
