"""Every module that dispatches on the type of a term handles Comp explicitly (docs/BUILD_SPEC.md, Phase 2M, unit 0a): it
supports it, or answers with its own named result; none crashes. One test per module."""

import dataclasses
from typing import cast

from uroboros import example_compiler, form_plan, questions, separators, solver
from uroboros.brief import read_brief, read_declarations
from uroboros.compiled import compile_term
from uroboros.evaluate import evaluate
from uroboros.histories import Expect, History
from uroboros.lifting import lift
from uroboros.obligations import Obligation, Provenance
from uroboros.operators import Generated, Rival, replace_at, term_at, term_sites
from uroboros.proposal_history import parse_history
from uroboros.relations import Relation, expand
from uroboros.render_enforcement import _pythonic
from uroboros.scope import Scope, Unit
from uroboros.separators import Plan, Probe, Separation
from uroboros.terms import Apply, Comp, Lit, Op, Role, Var

XS = Role("xs", "list")
POSITIVE = Op("gt", (Var("x"), Lit(0)))
FILTER = Comp("filter", "x", XS, POSITIVE)


def test_solver_reads_the_roles_of_a_comp_and_decides_over_it():
    domains = {"xs": solver.Domain(([1, -1], [2, 3], [-1, -2]), closed=True)}
    unit = Unit("function", ("m", "f"))
    one_positive = Obligation("o1", "required", Op("eq", (Op("len", (FILTER,)), Lit(1))), Scope(Unit("module", ("m",))),
                              "known", Provenance("brief", (0, 1)))
    query = Op("eq", (Op("getitem", (XS, Lit(0))), Lit(1)))
    decision = solver.decide(query, (one_positive,), unit, domains, 100)
    assert decision.code == "entailed"
    assert decision.deciding == ("o1",)
    assert solver._keys(FILTER) == frozenset({"xs"})
    assert [type(node).__name__ for node in solver._nodes(FILTER)] == ["Comp", "Role", "Op", "Var", "Lit"]


def test_compiled_evaluates_a_comp_as_the_interpreter_does():
    term = Op("sum", (Comp("map", "x", FILTER, Op("mul", (Var("x"), Var("x")))),))
    env: dict[str, object] = {"xs": [1, -2, 3]}
    assert compile_term(term)(env) == evaluate(term, env) == 10


def test_relations_expand_an_apply_inside_a_comp():
    small = Relation("small", (("n", "int"),), Op("lt", (Role("n", "int"), Lit(10))))
    term = Comp("filter", "x", XS, Apply("small", (Var("x"),)))
    assert expand(term, {"small": small}) == Comp("filter", "x", XS, Op("lt", (Var("x"), Lit(10))))


def test_render_enforcement_writes_a_non_finite_literal_inside_a_comp():
    term = Comp("map", "x", XS, Op("add", (Var("x"), Lit(float("inf")))))
    assert _pythonic(term) == Comp("map", "x", XS, Op("add", (Var("x"), Role("float('inf')", ""))))


def test_operators_walk_and_replace_inside_a_comp():
    sites = term_sites(FILTER)
    assert [path for path, _sub in sites] == [(), (0,), (1,), (1, 0), (1, 1)]
    assert term_at(FILTER, (1, 1)) == Lit(0)
    assert replace_at(FILTER, (1, 1), Lit(5)) == Comp("filter", "x", XS, Op("gt", (Var("x"), Lit(5))))
    assert replace_at(FILTER, (0,), Role("ys", "list")) == Comp("filter", "x", Role("ys", "list"), POSITIVE)


SOURCE = """
class DocStore:
    def put(self, key: str, value: int) -> None: ...
    def size(self) -> int: ...
"""


def test_lifting_lifts_a_literal_inside_a_comp_expectation():
    declarations = read_declarations("store", SOURCE)
    code, parsed, detail = parse_history('s = DocStore()\ns.put("k", 5)\nassert s.size() == 0\n', declarations)
    assert code == "admitted", detail
    history = cast(History, parsed)
    (expect,) = history.expects
    term = Comp("filter", "y", XS, Op("gt", (Var("y"), Lit(5))))
    given = dataclasses.replace(history, expects=(Expect(expect.event, "assert", term),))
    lifted = lift(given, declarations)
    assert lifted.code == "admitted", lifted.detail
    (out,) = cast(History, lifted.history).expects
    assert out.term == Comp("filter", "y", XS, Op("gt", (Var("y"), Role("value_e2", "int"))))


def test_form_plan_finds_a_relation_applied_inside_a_comp():
    brief = read_brief("Stores.", "docs", "def size(n: int) -> int: ...\n")
    small = Relation("small", (("n", "int"),), Op("lt", (Role("n", "int"), Lit(10))))
    body = Comp("filter", "x", XS, Apply("small", (Var("x"),)))
    ob = Obligation("o1", "required", body, Scope(Unit("function", ("docs", "size"))), "known", Provenance("brief", (0, 5)))
    assert form_plan._applied(ob) == ("small",)
    form = form_plan.plan_form((ob,), (), Plan((), (), 0, True), brief, {"small": small})
    assert ("docs", "small") in [p.slot.path for p in form.procedures]


def test_separators_read_the_keys_of_a_comp():
    assert separators._keys(FILTER) == frozenset({"xs"})
    assert separators._keys(Comp("map", "x", Role("ys", "list"), Op("add", (Var("x"), Role("k", "int"))))) == frozenset({"ys", "k"})


def test_the_person_wording_and_the_history_fold_pass_a_comp_through():
    assert questions._person_term(FILTER) == FILTER
    assert example_compiler._fold(FILTER) == FILTER
