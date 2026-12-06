"""Tests for uroboros/render_enforcement.py: the move as compiler enforcement (L7). Each case builds a Move by hand."""

import ast
import dataclasses
import sys
import types
from typing import cast

import pytest

from operator_fixtures import brief as docstore_brief
from operator_fixtures import expression_obligation, history_obligation
from uroboros import observer, separators
from uroboros.brief import read_brief
from uroboros.histories import Call, Expect, History
from uroboros.next_move import Move, Step
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.python_compiler import Slot, realization_key
from uroboros.render_enforcement import Enforcement, enforce, histories_as_python, python_value
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role
from uroboros.values import Raised

SPAN = (0, 5)
KV = '''
class KV:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...
    def size(self) -> int: ...

def clamp(x: int, /, lo: int, *, hi: int) -> int: ...
def note(n: int) -> None: ...
def bare(n: int): ...
def same(x: float) -> float: ...
def pair(xs: list[float]) -> float: ...
'''


def kv_brief():
    return read_brief("A key-value store.", "kv", KV)


def move(tests, exclusions=(), slots=()):
    return Move("construct", (), None, slots, tuple(tests), tuple(exclusions), (), (), (), None, None, ())


def expression_test(path, assignment, body, sign="required", applicability=None):
    ob = Obligation("o1", sign, body, Scope(Unit("function", path)), "known", Provenance("brief", SPAN),
                    Lit(True) if applicability is None else applicability)
    probe = separators.Probe(path, tuple(assignment), "expression", ())
    return observer.Test(observer.test_id(ob, probe), ob, probe)


def history_test(history, params=(), grounding=(), sign="required"):
    ob = HistoryObligation("h1", sign, history, params, grounding, Scope(Unit("class", ("kv", "KV"))), "known", Provenance("brief", SPAN))
    probe = separators.Probe(("kv", "KV"), tuple(grounding), "history", ())
    return observer.Test(observer.test_id(ob, probe), ob, probe)


def only(tests, brief=None, module="kv"):
    (_id, source), = histories_as_python(move(tests), module, brief or kv_brief())
    return source


# Expression tests.

def test_expression_test_is_a_call_then_the_claim_with_values_substituted():
    test = expression_test(("docs", "size"), (("n", 3),), Op("lt", (Role("n", "int"), Lit(10))))
    (test_id, source), = histories_as_python(move([test]), "docs", docstore_brief())
    assert test_id == test.id
    assert source == "result = docs.size(3)\nassert (3 < 10)"


def test_the_claim_may_read_the_result_role():
    body = Op("ge", (Role("result", "int"), Lit(0)))
    test = expression_test(("docs", "size"), (("n", 3),), body)
    assert only([test], docstore_brief(), "docs").splitlines()[1] == "assert (result >= 0)"


def test_arguments_by_kind_in_declared_order():
    test = expression_test(("kv", "clamp"), (("hi", 9), ("lo", 1), ("x", 5)), Lit(True))
    assert only([test]).splitlines()[0] == "result = kv.clamp(5, 1, hi=9)"


def test_a_method_is_called_on_a_constructed_object():
    test = expression_test(("kv", "KV", "get"), (("key", "a"),), Op("ge", (Role("result", "int"), Lit(0))))
    assert only([test]).splitlines()[:2] == ["obj = kv.KV()", "result = obj.get('a')"]


def test_a_callable_with_no_return_role_is_a_bare_call():
    test = expression_test(("kv", "bare"), (("n", 1),), Lit(True))
    assert only([test]).splitlines()[0] == "kv.bare(1)"


def test_a_forbidden_claim_is_rendered_as_it_stands():
    test = expression_test(("docs", "size"), (("n", 3),), Op("lt", (Role("n", "int"), Lit(10))), sign="forbidden")
    assert only([test], docstore_brief(), "docs").splitlines()[1] == "assert (not (3 < 10))"


def test_an_applicability_decided_true_at_the_probe_is_dropped_from_the_check():
    """No implication to reason through: the writer's first live reply was reply_incomplete on `(not (...)) or (...)`."""
    when = Op("gt", (Role("n", "int"), Lit(0)))
    test = expression_test(("docs", "size"), (("n", 3),), Op("lt", (Role("n", "int"), Lit(10))), applicability=when)
    assert only([test], docstore_brief(), "docs").splitlines()[1] == "assert (3 < 10)"


def test_an_applicability_not_decided_true_at_the_probe_keeps_the_implication():
    when = Op("gt", (Role("n", "int"), Lit(5)))
    test = expression_test(("docs", "size"), (("n", 3),), Op("lt", (Role("n", "int"), Lit(10))), applicability=when)
    assert only([test], docstore_brief(), "docs").splitlines()[1] == "assert ((not (3 > 5)) or (3 < 10))"


def test_a_clamp_check_inside_the_range_is_the_body_alone():
    inside = Op("and", (Op("le", (Role("lo", "int"), Role("x", "int"))), Op("le", (Role("x", "int"), Role("hi", "int")))))
    test = expression_test(("kv", "clamp"), (("hi", 2), ("lo", 0), ("x", 1)), Op("eq", (Role("result", "int"), Role("x", "int"))),
                           applicability=inside)
    assert only([test]).splitlines()[1] == "assert (result == 1)"


def test_a_class_is_not_an_expression_target():
    test = expression_test(("kv", "KV"), (), Lit(True))
    with pytest.raises(ValueError, match="class"):
        only([test])


def test_an_undeclared_unit_is_refused():
    test = expression_test(("kv", "nothing"), (), Lit(True))
    with pytest.raises(ValueError, match="declared callable"):
        only([test])


# History tests.

def kv_history(*expects):
    calls = (
        Call("e0", None, "KV", (), (), "s"),
        Call("e1", "s", "put", (Role("k", "str"), Lit(1)), (), None),
        Call("e2", "s", "size", (), (), "n"),
        Call("e3", "s", "get", (Role("k", "str"),), (), "v"),
    )
    return History(calls, tuple(expects))


def test_a_history_test_substitutes_params_and_places_each_expectation_at_its_event():
    history = kv_history(Expect("e2", "assert", term=Op("eq", (Role("n", "int"), Lit(1)))), Expect("e3", "raise", exception="KeyError"))
    test = history_test(history, params=(("k", "str"),), grounding=(("k", "a"),))
    assert only([test]).splitlines() == [
        "s = kv.KV()",
        "s.put('a', 1)",
        "n = s.size()",
        "assert (n == 1)",
        "with pytest.raises(KeyError):",
        "    v = s.get('a')",
    ]


def test_a_return_expectation_compares_the_result_role():
    test = history_test(kv_history(Expect("e2", "return", term=Lit(1))))
    lines = only([test]).splitlines()
    assert lines[lines.index("n = s.size()") + 1] == "assert n == 1"


def test_a_return_expectation_on_a_call_with_no_result_role_is_refused():
    test = history_test(kv_history(Expect("e1", "return", term=Lit(None))))
    with pytest.raises(ValueError, match="no result role"):
        only([test])


def test_a_forbidden_history_is_rendered_as_its_calls_and_expectations():
    test = history_test(kv_history(Expect("e2", "assert", term=Op("eq", (Role("n", "int"), Lit(1))))), sign="forbidden")
    assert "assert (n == 1)" in only([test]).splitlines()


def test_a_state_read_at_an_event_has_no_python_form():
    history = kv_history(Expect("e3", "assert", term=Op("eq", (AtEvent("n", "e2"), Lit(1)))))
    with pytest.raises(ValueError, match="state at an event"):
        only([history_test(history)])


def test_a_probe_kind_that_does_not_match_its_obligation_is_refused():
    test = expression_test(("kv", "note"), (("n", 1),), Lit(True))
    odd = observer.Test(test.id, history_obligation(), test.probe)
    with pytest.raises(ValueError, match="no Python form"):
        only([odd])


# Enforcement.

def test_enforce_carries_slots_tests_and_realization_keys_of_the_excluded_text():
    test = expression_test(("kv", "note"), (("n", 1),), Lit(True))
    slot = Slot(("kv", "note"), "def note(n: int) -> None: ...")
    text = "def note(n: int) -> None:\n    return None\n"
    enforcement = enforce(move([test], exclusions=(text,), slots=(slot,)), "kv", kv_brief())
    assert isinstance(enforcement, Enforcement)
    assert enforcement.slots == (slot,)
    assert enforcement.tests == (test,)
    assert enforcement.excluded == frozenset({realization_key(cast(ast.FunctionDef, ast.parse(text).body[0]))})


def test_an_excluded_text_that_is_not_a_def_is_refused():
    with pytest.raises(ValueError, match="not a def"):
        enforce(move([], exclusions=("x = 1",)), "kv", kv_brief())


def test_an_excluded_method_text_as_next_move_cuts_it_has_a_key():
    text = "def put(self, key: str, value: int) -> None:\n        self.items[key] = value"
    enforcement = enforce(move([], exclusions=(text,)), "kv", kv_brief())
    assert len(enforcement.excluded) == 1


def test_the_pytest_source_has_one_function_per_test_in_order_and_it_runs():
    first = expression_test(("kv", "clamp"), (("hi", 9), ("lo", 1), ("x", 5)), Op("le", (Role("result", "int"), Role("hi", "int"))))
    second = expression_test(("kv", "note"), (("n", 1),), Lit(True))
    source = enforce(move([first, second]), "kv", kv_brief()).pytest_source
    tree = ast.parse(source)
    assert [n.name for n in tree.body if isinstance(n, ast.FunctionDef)] == ["test_0", "test_1"]
    assert source.startswith("import pytest\nimport kv\n")
    fake = types.ModuleType("kv")
    fake.clamp = lambda x, lo, *, hi: min(max(x, lo), hi)  # type: ignore[attr-defined]
    fake.note = lambda n: None  # type: ignore[attr-defined]
    sys.modules["kv"] = fake
    try:
        scope: dict = {}
        exec(compile(source, "<pytest_source>", "exec"), scope)
        scope["test_0"]()
        scope["test_1"]()
    finally:
        del sys.modules["kv"]


def test_no_tests_is_a_module_with_only_its_imports():
    assert enforce(move([]), "kv", kv_brief()).pytest_source == "import pytest\nimport kv\n"


def test_enforce_carries_the_step_and_the_refusals_of_the_move():
    step = Step("point", "point/e1/0", "r1", "target", "rival", "the difference")
    refusals = ((("kv", "note"), "declaration", "the argument n differs"),)
    plain = move([])
    carried = dataclasses.replace(plain, step=step, refusals=refusals)
    assert (enforce(plain, "kv", kv_brief()).step, enforce(plain, "kv", kv_brief()).refusals) == (None, ())
    assert (enforce(carried, "kv", kv_brief()).step, enforce(carried, "kv", kv_brief()).refusals) == (step, refusals)


# Non-finite floats (lead's decision, 2026-12-05).

NAN, INF = float("nan"), float("inf")


@pytest.mark.parametrize("value,text", [
    (NAN, "float('nan')"), (INF, "float('inf')"), (-INF, "float('-inf')"), (1.5, "1.5"), ("a", "'a'"),
    ([1.0, INF], "[1.0, float('inf')]"), ((NAN,), "(float('nan'),)"), ((1.0, 2.0), "(1.0, 2.0)"),
    ({"k": -INF}, "{'k': float('-inf')}"), (frozenset({INF}), "frozenset({float('inf')})"), (frozenset(), "frozenset()"),
])
def test_python_value_names_non_finite_floats_as_calls(value, text):
    assert python_value(value) == text


def test_a_probe_value_that_is_not_finite_renders_as_python():
    test = expression_test(("kv", "same"), (("x", NAN),), Op("ne", (Role("result", "float"), Role("x", "float"))))
    assert only([test]).splitlines() == ["result = kv.same(float('nan'))", "assert (result != float('nan'))"]


def test_a_literal_in_the_claim_that_is_not_finite_renders_as_python():
    test = expression_test(("kv", "same"), (("x", 1.0),), Op("lt", (Role("x", "float"), Lit(INF))))
    assert only([test]).splitlines()[1] == "assert (1.0 < float('inf'))"


def test_a_non_finite_value_inside_a_container_argument_renders_as_python():
    test = expression_test(("kv", "pair"), (("xs", [1.0, -INF]),), Lit(True))
    assert only([test]).splitlines()[0] == "result = kv.pair([1.0, float('-inf')])"


def test_a_history_with_a_non_finite_value_renders_as_python():
    history = History((Call("e0", None, "KV", (), (), "s"), Call("e1", "s", "put", (Role("k", "str"), Role("v", "float")), (), None)))
    test = history_test(history, params=(("v", "float"),), grounding=(("v", NAN),))
    assert only([test]).splitlines()[1] == "s.put(k, float('nan'))"


def test_the_pytest_source_with_non_finite_values_runs():
    first = expression_test(("kv", "same"), (("x", NAN),), Op("ne", (Role("result", "float"), Role("x", "float"))))
    second = expression_test(("kv", "pair"), (("xs", [1.0, INF]),), Op("eq", (Role("result", "float"), Lit(INF))))
    source = enforce(move([first, second]), "kv", kv_brief()).pytest_source
    fake = types.ModuleType("kv")
    fake.same = lambda x: x  # type: ignore[attr-defined]
    fake.pair = lambda xs: max(xs)  # type: ignore[attr-defined]
    sys.modules["kv"] = fake
    try:
        scope: dict = {}
        exec(compile(source, "<pytest_source>", "exec"), scope)
        scope["test_0"]()
        scope["test_1"]()
    finally:
        del sys.modules["kv"]


# 2C unit 0e: a raise test is rendered as the Python a test would be (S15, S16). The clamp fixture is in KV.

def _raise_test(body, sign="required", applicability=None):
    return expression_test(("kv", "clamp"), (("x", -1), ("lo", 0), ("hi", 1)), body, sign=sign,
                           applicability=applicability)


def test_a_raise_claim_is_rendered_as_pytest_raises_around_the_call_with_no_assert():
    test = _raise_test(Op("eq", (Role("result", "int"), Lit(Raised("ValueError")))),
                       applicability=Op("lt", (Role("x", "int"), Lit(0))))
    source = only([test])
    assert "with pytest.raises(ValueError):" in source
    assert "clamp(-1, 0, hi=1)" in source
    assert "assert" not in source
    assert "result =" not in source


def test_a_forbidden_raise_claim_is_rendered_as_try_except_ending_in_pytest_fail():
    test = _raise_test(Op("eq", (Role("result", "int"), Lit(Raised("ValueError")))), sign="forbidden")
    source = only([test])
    assert "try:" in source
    assert "except ValueError:" in source
    assert 'pytest.fail("the call raised ValueError")' in source
    assert "assert" not in source


def test_a_raise_inside_a_disjunction_is_refused_naming_the_term():
    body = Op("or", (
        Op("eq", (Role("result", "int"), Lit(Raised("ValueError")))),
        Op("eq", (Role("result", "int"), Lit(0))),
    ))
    with pytest.raises(ValueError, match="ValueError"):
        only([_raise_test(body)])


# The brief's words (2C unit 22): the enforcement carries the brief's text verbatim; nothing enforces it.

def test_enforce_carries_the_brief_text_verbatim_as_words():
    test = expression_test(("kv", "note"), (("n", 1),), Lit(True))
    enforcement = enforce(move([test]), "kv", kv_brief())
    assert enforcement.words == kv_brief().text


def test_the_words_keep_the_examples_and_the_prose_as_written():
    text = "Prices are whole cents.\n\n>>> clamp(5, 0, hi=3)\n3\n\nA trailing sentence.\n"
    enforcement = enforce(move([]), "kv", read_brief(text, "kv", KV))
    assert enforcement.words == text


def test_an_enforcement_with_no_brief_prose_still_carries_the_examples_as_words():
    text = ">>> clamp(5, 0, hi=3)\n3"
    assert enforce(move([]), "kv", read_brief(text, "kv", KV)).words == text
