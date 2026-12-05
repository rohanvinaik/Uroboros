"""Tests for uroboros/form_plan.py: the form planner (L6). Each case builds the rivals and their separations by hand
and reads the plan: no_structure, entangled, independent, a relation seam, and the headers through python_compiler."""

import pytest

from uroboros.brief import read_brief
from uroboros.form_plan import ScopeStructure, plan_form
from uroboros.histories import Call, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.python_compiler import compile_reply
from uroboros.relations import Relation
from uroboros.scope import Scope, Unit
from uroboros.separators import Plan, Probe, Separation
from uroboros.terms import Apply, Lit, Op, Quant, Role, Term, Var

DECLARATIONS = '''
class Box:
    def __init__(self, n: int) -> None: ...
    def put(self, key: str, value: int = 0) -> None: ...

def pick(a: int, b: int, /, c: str = "", *, d: bool = False) -> int: ...
def size(n: int) -> int: ...
def free(x): ...
'''
BRIEF = read_brief("Stores.", "docs", DECLARATIONS)
SMALL = Relation("small", (("n", "int"),), Op("lt", (Role("n", "int"), Lit(10))))
N = Role("n", "int")


def ob(path, oid, body: Term = Lit(True), status="known"):
    unit = Unit("function", ("docs", path))
    return Obligation(oid, "required", body, Scope(unit), status, Provenance("brief", (0, 5)))


def probe(n):
    return Probe(("docs", "size"), (("n", n),), "expression", ())


def rival(oid, number, *probes):
    rid = f"op:{oid}:body:{number}"
    made = Generated("generated", "op", oid, Rival(rid, "op", "f", oid, "body", None, (), ""), "")
    return made, Separation(rid, "separating", "fence", probes, (), (), (), "")


def run(obligations, rivals, relations=None):
    generated = tuple(made for made, _sep in rivals)
    plan = Plan(tuple(sep for _made, sep in rivals), (), 0, True)
    return plan_form(tuple(obligations), generated, plan, BRIEF, relations or {})


def by_path(form, *path):
    return next(p for p in form.procedures if p.slot.path == path)


def paths(form):
    return [p.slot.path for p in form.procedures]


def test_no_rivals_is_no_structure_with_one_slot_per_declared_callable():
    form = run([ob("size", "o1")], [])
    assert paths(form) == [("docs", "Box", "put"), ("docs", "pick"), ("docs", "size"), ("docs", "free")]
    assert {p.code for p in form.procedures} == {"no_structure"}
    assert all(p.groups == () and p.kind == "callable" for p in form.procedures)


def test_rivals_sharing_a_probe_are_entangled_in_one_group():
    form = run([ob("size", "o1")], [rival("o1", 1, probe(0), probe(1)), rival("o1", 2, probe(1))])
    size = by_path(form, "docs", "size")
    assert size.code == "entangled"
    assert size.groups == (("op:o1:body:1", "op:o1:body:2"),)


def test_linking_is_transitive_through_a_shared_probe():
    rivals = [rival("o1", 1, probe(0)), rival("o1", 2, probe(5)), rival("o1", 3, probe(0), probe(5))]
    size = by_path(run([ob("size", "o1")], rivals), "docs", "size")
    assert size.code == "entangled" and len(size.groups) == 1


def test_disjoint_groups_are_independent_and_stay_in_one_slot():
    form = run([ob("size", "o1")], [rival("o1", 1, probe(0)), rival("o1", 2, probe(1))])
    size = by_path(form, "docs", "size")
    assert size.code == "independent"
    assert size.groups == (("op:o1:body:1",), ("op:o1:body:2",))
    assert paths(form).count(("docs", "size")) == 1
    assert len(form.procedures) == 4


def test_a_rival_not_separating_does_not_count():
    made, sep = rival("o1", 1, probe(0))
    unseparated = Separation(sep.rival_id, "no_probe", None, (), (), (), (), "")
    form = plan_form((ob("size", "o1"),), (made,), Plan((unseparated,), (), 0, True), BRIEF, {})
    assert by_path(form, "docs", "size").code == "no_structure"


def test_an_obligation_not_confirmed_does_not_count():
    form = run([ob("size", "o1", status="proposed")], [rival("o1", 1, probe(0))])
    assert by_path(form, "docs", "size").code == "no_structure"


def relation_case(relation_probes, rest_probes):
    applying = ob("size", "o1", Apply("small", (N,)))
    rivals = [rival("o1", 1, *relation_probes), rival("o2", 1, *rest_probes)]
    return run([applying, ob("size", "o2")], rivals, {"small": SMALL})


def test_a_relation_whose_rivals_share_no_probe_with_the_rest_is_a_seam():
    form = relation_case([probe(0)], [probe(1)])
    small = by_path(form, "docs", "small")
    assert (small.kind, small.code, small.seam_with) == ("relation", "seam", ("docs.size",))
    assert small.groups == (("op:o1:body:1",),)
    assert by_path(form, "docs", "size").code == "independent"
    assert paths(form)[2:] == [("docs", "size"), ("docs", "small"), ("docs", "free")]


def test_a_relation_whose_rivals_share_a_probe_is_a_procedure_but_not_a_seam():
    form = relation_case([probe(0)], [probe(0)])
    small = by_path(form, "docs", "small")
    assert small.kind == "relation"
    assert small.code == "entangled" and small.seam_with == ()
    assert by_path(form, "docs", "size").code == "entangled"


def test_a_relation_is_a_procedure_without_rivals_and_is_listed_once():
    form = run([ob("size", "o1", Apply("small", (N,))), ob("free", "o3", Apply("small", (N,)))], [],
               {"small": SMALL})
    assert paths(form).count(("docs", "small")) == 1
    assert by_path(form, "docs", "small").code == "no_structure"


def test_a_relation_in_the_applicability_counts():
    applying = Obligation("o1", "required", Lit(True), Scope(Unit("function", ("docs", "size"))), "known",
                          Provenance("brief", (0, 5)), Apply("small", (N,)))
    assert ("docs", "small") in paths(run([applying], [], {"small": SMALL}))


def test_an_unknown_relation_is_a_value_error():
    with pytest.raises(ValueError, match="ghost"):
        run([ob("size", "o1", Apply("ghost", ()))], [])


def test_headers_are_the_declared_signature():
    form = run([], [])
    assert by_path(form, "docs", "pick").slot.header == \
        'def pick(a: int, b: int, /, c: str = "", *, d: bool = False) -> int: ...'
    assert by_path(form, "docs", "Box", "put").slot.header == \
        "def put(self, key: str, value: int = 0) -> None: ..."
    assert by_path(form, "docs", "free").slot.header == "def free(x): ..."


def test_a_relation_header_has_its_params_and_the_body_sort():
    loose = Relation("loose", (("a", ""), ("b", "int")), Apply("small", (Lit(1),)))
    form = run([ob("size", "o1", Apply("loose", ())), ob("size", "o2", Apply("small", ()))], [],
               {"small": SMALL, "loose": loose})
    assert by_path(form, "docs", "small").slot.header == "def small(n: int) -> bool: ..."
    assert by_path(form, "docs", "loose").slot.header == "def loose(a, b: int): ..."


def test_every_header_round_trips_through_python_compiler():
    form = run([ob("size", "o1", Apply("small", (N,)))], [], {"small": SMALL})
    assert len(form.procedures) == 5
    for procedure in form.procedures:
        reply = procedure.slot.header.removesuffix("...") + "pass"
        assert compile_reply(reply, procedure.slot, frozenset()).code == "admitted", procedure.slot.header


EXACT = '''
from typing import List, Optional

@decorated
def keep(xs: List[int], n: int = 3, name: Optional[str] = None) -> Optional[int]:
    return None

def wrapped(
    a: int,  # the first
    b: "Widget" = None,
) -> int: return a

class Gadget:
    def __init__(self, size: int = 2): ...
'''


def test_a_callable_header_is_the_exact_declared_text_and_admits_against_its_own_slot():
    brief = read_brief("Keep.", "docs", EXACT)
    form = plan_form((), (), Plan((), (), 0, True), brief, {})
    keep = by_path(form, "docs", "keep")
    assert keep.slot.header == "def keep(xs: List[int], n: int = 3, name: Optional[str] = None) -> Optional[int]: ..."
    wrapped = by_path(form, "docs", "wrapped")
    assert wrapped.slot.header == 'def wrapped(\n    a: int,  # the first\n    b: "Widget" = None,\n) -> int: ...'
    for procedure in form.procedures:
        reply = procedure.slot.header.removesuffix("...") + "pass"
        assert compile_reply(reply, procedure.slot, frozenset()).code == "admitted", procedure.slot.header
    assert [c.header for c in brief.declarations.callables if c.kind == "class"] == ["def __init__(self, size: int = 2): ..."]


def test_a_relation_applied_by_two_callables_is_not_seam_if_either_callable_shares_a_probe():
    obs = [ob("size", "o1", Apply("small", (N,))), ob("size", "o2"), ob("free", "o3", Apply("small", (N,))),
           ob("free", "o4")]
    rivals = [rival("o1", 1, probe(0)), rival("o2", 1, probe(5)), rival("o4", 1, probe(0))]
    small = by_path(run(obs, rivals, {"small": SMALL}), "docs", "small")
    assert (small.code, small.seam_with) == ("entangled", ())


def test_a_relation_seamed_from_every_applier_names_them_all():
    obs = [ob("size", "o1", Apply("small", (N,))), ob("size", "o2"), ob("free", "o3", Apply("small", (N,)))]
    rivals = [rival("o1", 1, probe(0)), rival("o2", 1, probe(5))]
    small = by_path(run(obs, rivals, {"small": SMALL}), "docs", "small")
    assert (small.code, small.seam_with) == ("seam", ("docs.size", "docs.free"))


def test_a_quantifier_relation_returns_bool():
    every = Relation("every", (("xs", "list"),), Quant("all", "v", "xs", Op("gt", (Var("v"), Lit(0)))))
    form = run([ob("size", "o1", Apply("every", ()))], [], {"every": every})
    assert by_path(form, "docs", "every").slot.header == "def every(xs: list) -> bool: ..."


def test_a_callable_with_no_header_is_refused_never_given_an_empty_slot():
    from dataclasses import replace
    from uroboros.brief import Brief
    from uroboros.brief import Declarations
    base = BRIEF.declarations.callables[2]
    broken = Brief(BRIEF.text, BRIEF.spans, Declarations("docs", (replace(base, header=None),)))
    with pytest.raises(ValueError, match="pick"):
        plan_form((), (), Plan((), (), 0, True), broken, {})


def hprobe(n, events=("put", "get")):
    return Probe(("history", "h1"), (("k", n),), "history", events)


def history_ob(oid, path=("docs", "Box"), kind="class", status="known"):
    history = History((Call("e1", None, "put"),))
    return HistoryObligation(oid, "required", history, (), (), Scope(Unit(kind, path)), status,
                             Provenance("brief", (0, 5)))




def test_history_rivals_sharing_a_probe_make_an_entangled_unit():
    rivals = [rival("h1", 1, hprobe(0), hprobe(1)), rival("h1", 2, hprobe(1))]
    form = run([history_ob("h1")], rivals)
    assert form.scopes == (ScopeStructure(("docs", "Box"), "entangled", (("op:h1:body:1", "op:h1:body:2"),)),)
    assert by_path(form, "docs", "size").code == "no_structure"


def test_history_rivals_with_disjoint_probes_make_an_independent_unit():
    rivals = [rival("h1", 1, hprobe(0)), rival("h2", 1, hprobe(1))]
    form = run([history_ob("h1"), history_ob("h2")], rivals)
    assert form.scopes == (ScopeStructure(("docs", "Box"), "independent", (("op:h1:body:1",), ("op:h2:body:1",))),)


def test_a_scope_with_confirmed_history_obligations_but_no_rivals_is_no_structure():
    form = run([history_ob("h1", ("docs",), "module"), history_ob("h2", status="proposed")], [])
    assert form.scopes == (ScopeStructure(("docs",), "no_structure", ()),)


def test_scopes_are_per_scope_and_leave_callable_groups_alone():
    obs = [history_ob("h1"), history_ob("h2", ("docs",), "module"), ob("size", "o1")]
    rivals = [rival("h1", 1, hprobe(0)), rival("h2", 1, hprobe(0)), rival("o1", 1, probe(0))]
    form = run(obs, rivals)
    assert [(u.path, u.code) for u in form.scopes] == [(("docs", "Box"), "entangled"), (("docs",), "entangled")]
    assert by_path(form, "docs", "size").groups == (("op:o1:body:1",),)


# A probe holding a list, a dict or a set is unhashable; its key is not.

def _sep(rival_id, *probes):
    return Separation(rival_id, "separating", "fence", tuple(probes), (), (), (), "", ("fence",) * len(probes))


def test_rivals_sharing_a_probe_with_a_list_dict_or_set_value_are_grouped_by_the_probe_key():
    from uroboros.form_plan import _groups

    for value, same in (([1, 2], [1, 2]), ({"a": 1, "b": 2}, {"b": 2, "a": 1}), ({1, 2, 3}, {3, 2, 1})):
        shared = Probe(("docs", "total"), (("items", value),), "expression", ())
        again = Probe(("docs", "total"), (("items", same),), "expression", ())
        other = Probe(("docs", "total"), (("items", "elsewhere"),), "expression", ())
        assert _groups((_sep("a", shared), _sep("b", again), _sep("c", other))) == (("a", "b"), ("c",))


def test_a_class_with_no_init_has_an_init_self_procedure_before_its_first_method_and_one_with_an_init_does_not():
    bare = read_brief("A stack.", "kv", "class Stack:\n    def push(self, item: int) -> None: ...\n    def pop(self) -> int: ...\n")
    form = plan_form((), (), Plan((), (), 0, True), bare, {})
    assert [p.slot.path for p in form.procedures] == [("kv", "Stack", "__init__"), ("kv", "Stack", "push"), ("kv", "Stack", "pop")]
    assert form.procedures[0].slot.header == "def __init__(self) -> None: ..."
    declared = read_brief("A stack.", "kv", "class Stack:\n    def __init__(self) -> None: ...\n    def push(self, item: int) -> None: ...\n")
    assert [p.slot.path[-1] for p in plan_form((), (), Plan((), (), 0, True), declared, {}).procedures] == ["push"]
