"""Tests for uroboros/observer.py: the runtime observer (L5, part 2, unit 1). Each case runs a real child process over a
small source and checks the code, the events and the detail's cause. Timeouts are kept at one second or less."""

import dataclasses

import pytest

from uroboros import codes, histories, observer, separators, values
from uroboros.brief import read_brief
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

MODULE = "store"
DECLARATIONS = '''
class Store:
    def __init__(self) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...
    def size(self) -> int: ...
def double(n: int) -> int: ...
def spin(n: int) -> int: ...
def broken(n: int) -> int: ...
def crash(n: int) -> int: ...
'''
SOURCE = '''
class Store:
    def __init__(self):
        self.items = {}
    def put(self, key, value):
        self.items[key] = value
    def get(self, key):
        return self.items[key]
    def size(self):
        return len(self.items)

def double(n):
    return 2 * n

def spin(n):
    while True:
        pass

def broken(n):
    return n

def crash(n):
    return n
'''
TIMEOUT = 1.0


def brief(source=SOURCE, declarations=DECLARATIONS):
    return read_brief("A key-value store, and some numbers.", MODULE, declarations)


def provenance():
    return Provenance("brief", (0, 5))


def expression_ob(path, body, oid="o1", sign="required"):
    scope = Scope(Unit("function", (MODULE, *path[1:])))
    return Obligation(oid, sign, body, scope, "known", provenance())


def expression_probe(path, assignment):
    return separators.Probe(path, tuple(assignment), "expression", ())


def history_ob(calls, expects, oid="h1"):
    scope = Scope(Unit("function", (MODULE, "Store")))
    return HistoryObligation(oid, "required", History(tuple(calls), tuple(expects)), (), (), scope, "known", provenance())


def history_probe(oid="h1"):
    return separators.Probe(("history", oid), (), "history", ())


def run(tests, source=SOURCE, declarations=DECLARATIONS):
    return observer.observe(source, MODULE, tuple(tests), brief(source, declarations), timeout=TIMEOUT)


def one(test, source=SOURCE, declarations=DECLARATIONS):
    (observation,) = run((test,), source, declarations)
    return observation


def result(sort="int"):
    return Role("result", sort)


STORE_PATH = (MODULE, "Store")
DOUBLE = (MODULE, "double")


def test_a_passing_expression_test_is_passed():
    body = Op("eq", (result(), Op("mul", (Lit(2), Role("n", "int")))))
    test = observer.Test("t1", expression_ob(DOUBLE, body), expression_probe(DOUBLE, [("n", 3)]))
    observation = one(test)
    assert observation.code == "passed"
    assert observation.events[0].channel == "return"
    assert observation.events[0].value == 6 and observation.events[0].literal is True
    assert observation.test_id == "t1" and observation.obligation_id == "o1"


def test_a_contradicting_expression_test_is_contradicted_with_the_claim_false():
    body = Op("eq", (result(), Op("add", (Role("n", "int"), Lit(1)))))
    test = observer.Test("t1", expression_ob(DOUBLE, body), expression_probe(DOUBLE, [("n", 3)]))
    observation = one(test)
    assert observation.code == "contradicted"
    assert "false" in observation.detail


def test_an_undefined_claim_is_contradicted_with_its_reason():
    body = Op("eq", (result(), Role("z", "int")))
    test = observer.Test("t1", expression_ob(DOUBLE, body), expression_probe(DOUBLE, [("n", 3)]))
    observation = one(test)
    assert observation.code == "contradicted"
    assert "unbound: z" in observation.detail


def test_a_non_literal_return_cannot_bind_the_result_role():
    source = SOURCE + "\nclass Opaque:\n    pass\n\ndef make(n):\n    return Opaque()\n"
    declarations = DECLARATIONS + "class Opaque: ...\ndef make(n: int) -> Opaque: ...\n"
    path = (MODULE, "make")
    body = Op("eq", (Role("result", "Opaque"), Lit(1)))
    test = observer.Test("t1", expression_ob(path, body), expression_probe(path, [("n", 3)]))
    observation = one(test, source, declarations)
    assert observation.code == "contradicted"
    assert "unbound: result" in observation.detail


def test_a_method_test_constructs_the_class_then_calls_the_method():
    path = (MODULE, "Store", "size")
    body = Op("eq", (result(), Lit(0)))
    test = observer.Test("t1", expression_ob(path, body), expression_probe(path, []))
    observation = one(test)
    assert observation.code == "passed"
    assert observation.events[0].value == 0


def test_a_history_that_holds_is_passed():
    calls = [
        Call("e0", None, "Store", (), (), "s"),
        Call("e1", "s", "put", (Lit("k"), Lit(1))),
        Call("e2", "s", "size", (), (), "n"),
        Call("e3", "s", "get", (Lit("k"),), (), "v"),
    ]
    expects = [Expect("e2", "return", Lit(1)), Expect("e3", "return", Lit(1))]
    test = observer.Test("t1", history_ob(calls, expects), history_probe())
    observation = one(test)
    assert observation.code == "passed"
    assert [event.event for event in observation.events] == ["e0", "e1", "e2", "e3"]
    assert observation.events[3].value == 1 and observation.events[3].literal is True


def test_a_history_contradicted_by_a_wrong_value():
    calls = [
        Call("e0", None, "Store", (), (), "s"),
        Call("e1", "s", "put", (Lit("k"), Lit(1))),
        Call("e2", "s", "get", (Lit("k"),), (), "v"),
    ]
    test = observer.Test("t1", history_ob(calls, [Expect("e2", "return", Lit(2))]), history_probe())
    observation = one(test)
    assert observation.code == "contradicted"
    assert "expected 2" in observation.detail


def test_a_history_names_the_expectations_it_violated_by_index():
    calls = [
        Call("e0", None, "Store", (), (), "s"),
        Call("e1", "s", "put", (Lit("k"), Lit(1))),
        Call("e2", "s", "get", (Lit("k"),), (), "v"),
    ]
    expects = [Expect("e2", "return", Lit(1)), Expect("e2", "return", Lit(2)), Expect("e2", "raise", exception="KeyError")]
    observation = one(observer.Test("t1", history_ob(calls, expects), history_probe()))
    assert observation.code == "contradicted" and observation.violated == (1, 2)
    holding = one(observer.Test("t1", history_ob(calls, expects[:1]), history_probe()))
    assert holding.code == "passed" and holding.violated == ()


def test_an_expression_test_has_no_violated_expectations():
    body = Op("eq", (result(), Op("mul", (Lit(2), Role("n", "int")))))
    test = observer.Test("t1", expression_ob(DOUBLE, body), expression_probe(DOUBLE, [("n", 3)]))
    assert one(test).violated == ()


def test_a_history_contradicted_by_a_missing_raise():
    calls = [
        Call("e0", None, "Store", (), (), "s"),
        Call("e1", "s", "put", (Lit("k"), Lit(1))),
        Call("e2", "s", "get", (Lit("k"),), (), "v"),
    ]
    test = observer.Test("t1", history_ob(calls, [Expect("e2", "raise", exception="KeyError")]), history_probe())
    observation = one(test)
    assert observation.code == "contradicted"
    assert "expected KeyError at e2" in observation.detail


def test_a_history_with_an_unexpected_raise_leaves_later_expectations_unreached():
    calls = [
        Call("e0", None, "Store", (), (), "s"),
        Call("e1", "s", "get", (Lit("missing"),), (), "v"),
        Call("e2", "s", "size", (), (), "n"),
    ]
    test = observer.Test("t1", history_ob(calls, [Expect("e2", "return", Lit(0))]), history_probe())
    observation = one(test)
    assert observation.code == "unreached"
    assert [event.channel for event in observation.events] == ["return", "raise"]


def test_a_history_whose_first_call_raises_is_prerequisite_failed():
    source = SOURCE.replace("    def __init__(self):\n        self.items = {}", "    def __init__(self):\n        raise ValueError('no')")
    calls = [Call("e0", None, "Store", (), (), "s"), Call("e1", "s", "size", (), (), "n")]
    test = observer.Test("t1", history_ob(calls, [Expect("e1", "return", Lit(0))]), history_probe())
    observation = one(test, source)
    assert observation.code == "prerequisite_failed"
    assert observation.events[0].channel == "raise"


def test_a_broken_import_is_prerequisite_failed():
    source = "raise ImportError('broken on purpose')\n"
    path = (MODULE, "double")
    test = observer.Test("t1", expression_ob(path, Lit(True)), expression_probe(path, [("n", 3)]))
    observation = one(test, source)
    assert observation.code == "prerequisite_failed"
    assert observation.events == ()
    assert "broken on purpose" in observation.detail


def test_a_call_that_loops_forever_is_contradicted_by_timeout():
    path = (MODULE, "spin")
    test = observer.Test("t1", expression_ob(path, Lit(True)), expression_probe(path, [("n", 3)]))
    observation = one(test)
    assert observation.code == "contradicted"
    assert observation.events[0].channel == "timeout"


def test_a_runner_that_exits_without_a_report_is_unavailable_with_its_stderr():
    source = "import os, sys\nsys.stderr.write('last words\\n')\nos._exit(3)\n"
    path = (MODULE, "crash")
    test = observer.Test("t1", expression_ob(path, Lit(True)), expression_probe(path, [("n", 3)]))
    observation = one(test, source)
    assert observation.code == "unavailable"
    assert observation.detail == "last words"


def test_every_code_emitted_is_a_row_of_the_table():
    emitted = {observer.PASSED, observer.CONTRADICTED, observer.UNREACHED, observer.PREREQUISITE_FAILED, observer.UNAVAILABLE}
    assert emitted == set(codes.codes_of(observer.SOURCE))


def forbidden_history(calls, expects, oid="h2"):
    scope = Scope(Unit("function", (MODULE, "Store")))
    return HistoryObligation(oid, "forbidden", History(tuple(calls), tuple(expects)), (), (), scope, "known", provenance())


STORE_PUT_GET = [
    Call("e0", None, "Store", (), (), "s"),
    Call("e1", "s", "put", (Lit("k"), Lit(1))),
    Call("e2", "s", "get", (Lit("k"),), (), "v"),
]


def test_a_forbidden_history_is_contradicted_when_every_expectation_holds():
    obligation = forbidden_history(STORE_PUT_GET, [Expect("e2", "return", Lit(1))])
    observation = one(observer.Test("t1", obligation, history_probe("h2")))
    assert observation.code == "contradicted"
    assert "every expectation" in observation.detail


def test_a_forbidden_history_is_passed_when_an_expectation_is_violated():
    obligation = forbidden_history(STORE_PUT_GET, [Expect("e2", "return", Lit(2))])
    observation = one(observer.Test("t1", obligation, history_probe("h2")))
    assert observation.code == "passed"
    assert "not realized" in observation.detail


def test_a_forbidden_history_with_an_unreached_expectation_is_unreached():
    calls = [Call("e0", None, "Store", (), (), "s"), Call("e1", "s", "get", (Lit("missing"),), (), "v"),
             Call("e2", "s", "size", (), (), "n")]
    obligation = forbidden_history(calls, [Expect("e2", "return", Lit(0))])
    observation = one(observer.Test("t1", obligation, history_probe("h2")))
    assert observation.code == "unreached"


@pytest.mark.parametrize("sign", ["open", "permitted"])
def test_an_open_or_permitted_obligation_is_refused_as_a_test(sign):
    path = (MODULE, "double")
    body = Op("eq", (result(), Lit(6)))
    ob = dataclasses.replace(expression_ob(path, body), sign=sign)
    with pytest.raises(ValueError, match=sign):
        observer.observe(SOURCE, MODULE, (observer.Test("t1", ob, expression_probe(path, [("n", 3)])),), brief(),
                         timeout=TIMEOUT)


def test_the_memory_cap_is_reported_either_way():
    path = (MODULE, "double")
    body = Op("eq", (result(), Op("mul", (Lit(2), Role("n", "int")))))
    observation = one(observer.Test("t1", expression_ob(path, body), expression_probe(path, [("n", 3)])))
    assert observation.code == "passed"
    assert observation.memory_capped in ("limit_set", "refused")


def test_a_child_that_reports_nothing_has_unknown_memory_state():
    source = "import os\nos._exit(3)\n"
    path = (MODULE, "double")
    observation = one(observer.Test("t1", expression_ob(path, Lit(True)), expression_probe(path, [("n", 3)])), source)
    assert observation.code == "unavailable"
    assert observation.memory_capped == "unknown"


EXACT_DECLARATIONS = '''
def inf(n: int) -> float: ...
def nan(n: int) -> float: ...
def ninf(n: int) -> float: ...
def fset(n: int) -> frozenset: ...
def nest(n: int) -> dict: ...
'''
EXACT_SOURCE = '''
import math

def inf(n):
    return math.inf

def nan(n):
    return math.nan

def ninf(n):
    return -math.inf

def fset(n):
    return frozenset({1, 2})

def nest(n):
    return {"a": [1, (2, 3)], "s": {4}, "n": None, "b": True}
'''


@pytest.mark.parametrize(("name", "expected", "sort"), [
    ("inf", float("inf"), "float"),
    ("nan", float("nan"), "float"),
    ("ninf", float("-inf"), "float"),
    ("fset", frozenset({1, 2}), "frozenset"),
    ("nest", {"a": [1, (2, 3)], "s": {4}, "n": None, "b": True}, "dict"),
])
def test_a_returned_value_crosses_the_sandbox_exactly(name, expected, sort):
    path = (MODULE, name)
    body = Op("eq", (Role("result", sort), Lit(expected)))
    test = observer.Test("t1", expression_ob(path, body), expression_probe(path, [("n", 0)]))
    observation = one(test, EXACT_SOURCE, EXACT_DECLARATIONS)
    assert observation.code == "passed", observation.detail
    assert observation.events[0].literal is True
    assert values.same(observation.events[0].value, expected)


def test_a_value_outside_the_sorts_crosses_as_opaque_and_not_literal():
    source = "class Opaque:\n    pass\n\ndef make(n):\n    return Opaque()\n"
    declarations = "class Opaque: ...\ndef make(n: int) -> Opaque: ...\n"
    path = (MODULE, "make")
    test = observer.Test("t1", expression_ob(path, Lit(True)), expression_probe(path, [("n", 0)]))
    observation = one(test, source, declarations)
    assert observation.events[0].literal is False
    assert isinstance(observation.events[0].value, str)


def test_an_undefined_required_claim_is_contradicted_as_undetermined():
    body = Op("eq", (result(), Role("z", "int")))
    test = observer.Test("t1", expression_ob(DOUBLE, body), expression_probe(DOUBLE, [("n", 3)]))
    observation = one(test)
    assert observation.code == "contradicted"
    assert observation.detail.startswith("undetermined: ") and "unbound: z" in observation.detail


def test_an_undefined_forbidden_claim_is_contradicted_as_undetermined_not_passed():
    body = Op("eq", (result(), Role("z", "int")))
    obligation = dataclasses.replace(expression_ob(DOUBLE, body), sign="forbidden")
    observation = one(observer.Test("t1", obligation, expression_probe(DOUBLE, [("n", 3)])))
    assert observation.code == "contradicted"
    assert observation.detail.startswith("undetermined: ")


NON_LITERAL_SOURCE = SOURCE + "\nclass Opaque:\n    pass\n\ndef make(n):\n    return Opaque()\n"
NON_LITERAL_DECLARATIONS = DECLARATIONS + "class Opaque: ...\ndef make(n: int) -> Opaque: ...\n"


def test_a_required_history_on_a_non_literal_value_is_undetermined_not_violated():
    calls = [Call("e0", None, "make", (Lit(3),), (), "o")]
    obligation = history_ob(calls, [Expect("e0", "return", Lit(3))])
    observation = one(observer.Test("t1", obligation, history_probe()), NON_LITERAL_SOURCE, NON_LITERAL_DECLARATIONS)
    assert observation.code == "contradicted"
    assert observation.detail.startswith("undetermined: ")


def test_a_forbidden_history_whose_only_failure_is_undetermined_is_contradicted_not_passed():
    calls = [Call("e0", None, "make", (Lit(3),), (), "o")]
    scope = Scope(Unit("function", (MODULE, "make")))
    obligation = HistoryObligation("h2", "forbidden", History(tuple(calls), (Expect("e0", "return", Lit(3)),)), (), (),
                                   scope, "known", provenance())
    observation = one(observer.Test("t1", obligation, history_probe("h2")), NON_LITERAL_SOURCE, NON_LITERAL_DECLARATIONS)
    assert observation.code == "contradicted"
    assert observation.detail.startswith("undetermined: ")


MARKER_SOURCE = '''
import os

if os.path.exists("marker.txt"):
    raise ImportError("a previous test left a file here")
open("marker.txt", "w").close()

def double(n):
    return 2 * n
'''


def test_each_test_runs_in_its_own_fresh_directory():
    path = (MODULE, "double")
    body = Op("eq", (result(), Op("mul", (Lit(2), Role("n", "int")))))
    tests = tuple(observer.Test(f"t{i}", expression_ob(path, body), expression_probe(path, [("n", 3)])) for i in (1, 2))
    observations = observer.observe(MARKER_SOURCE, MODULE, tests, brief(), timeout=TIMEOUT)
    assert [observation.code for observation in observations] == ["passed", "passed"], observations


KIND_DECLARATIONS = '''
def positional_only(a: int, /) -> int: ...
def keyword_only(a: int, *, b: int) -> int: ...
'''
KIND_SOURCE = '''
def positional_only(a, /):
    return a + 1

def keyword_only(a, *, b):
    return a + b
'''


def test_a_positional_only_parameter_is_passed_positionally():
    path = (MODULE, "positional_only")
    body = Op("eq", (result(), Op("add", (Role("a", "int"), Lit(1)))))
    observation = one(observer.Test("t1", expression_ob(path, body), expression_probe(path, [("a", 3)])),
                      KIND_SOURCE, KIND_DECLARATIONS)
    assert observation.code == "passed", observation.detail


def test_a_keyword_only_parameter_is_passed_by_keyword():
    path = (MODULE, "keyword_only")
    body = Op("eq", (result(), Op("add", (Role("a", "int"), Role("b", "int")))))
    observation = one(observer.Test("t1", expression_ob(path, body), expression_probe(path, [("a", 3), ("b", 4)])),
                      KIND_SOURCE, KIND_DECLARATIONS)
    assert observation.code == "passed", observation.detail


RAISE_SOURCE = "def boom(n):\n    raise ValueError('boom')\n"
RAISE_DECLARATIONS = "def boom(n: int) -> int: ...\n"


def test_a_raise_does_not_realize_a_forbidden_body_so_it_passes():
    path = (MODULE, "boom")
    body = Op("eq", (result(), Lit(0)))
    obligation = dataclasses.replace(expression_ob(path, body), sign="forbidden")
    observation = one(observer.Test("t1", obligation, expression_probe(path, [("n", 3)])), RAISE_SOURCE, RAISE_DECLARATIONS)
    assert observation.code == "passed", observation.detail


def test_a_raise_where_the_applicability_is_false_passes_a_required_obligation():
    path = (MODULE, "boom")
    body = Op("eq", (result(), Lit(0)))
    obligation = dataclasses.replace(expression_ob(path, body), applicability=Lit(False))
    observation = one(observer.Test("t1", obligation, expression_probe(path, [("n", 3)])), RAISE_SOURCE, RAISE_DECLARATIONS)
    assert observation.code == "passed", observation.detail


def test_a_raise_where_the_required_claim_needs_the_result_is_contradicted():
    path = (MODULE, "boom")
    body = Op("eq", (result(), Lit(0)))
    observation = one(observer.Test("t1", expression_ob(path, body), expression_probe(path, [("n", 3)])),
                      RAISE_SOURCE, RAISE_DECLARATIONS)
    assert observation.code == "contradicted"
    assert observation.detail == "the call raised ValueError"


def test_a_module_that_hangs_on_import_is_prerequisite_failed():
    source = "while True:\n    pass\n"
    path = (MODULE, "double")
    observation = one(observer.Test("t1", expression_ob(path, Lit(True)), expression_probe(path, [("n", 3)])), source)
    assert observation.code == "prerequisite_failed"
    assert "did not import in time" in observation.detail


def test_the_modules_name_the_lead_decisions_as_decisions_and_cite_no_brief_section():
    import pathlib

    root = pathlib.Path(observer.__file__).parent
    for name in ("observer.py", "detective_adapter.py"):
        text = (root / name).read_text(encoding="utf-8")
        assert "lead's ruling" not in text, name
        assert "lead's brief" not in text, name
        assert "no builtins beyond" not in text, name


def test_a_test_id_is_the_obligation_id_and_a_hash_of_the_probe_and_the_same_probe_gives_the_same_id():
    probe = separators.Probe(("docs", "size"), (("n", 0),), "expression", ())
    same = separators.Probe(("docs", "size"), (("n", 0),), "expression", ())
    other = separators.Probe(("docs", "size"), (("n", 1),), "expression", ())
    one, two = _claiming("o1", 1), _claiming("o2", 1)
    identifier = observer.test_id(one, probe)
    assert identifier.startswith("o1@") and len(identifier) == len("o1@") + 12
    assert observer.test_id(one, same) == identifier
    assert observer.test_id(one, other) != identifier
    assert observer.test_id(two, probe) != identifier


def _claiming(oid, constant):
    return Obligation(oid, "required", Op("eq", (Role("result", "int"), Lit(constant))), Scope(Unit("function", ("docs", "size"))),
                      "known", Provenance("brief", (0, 5)))


def test_a_test_id_includes_the_claim_so_a_reading_replaced_under_the_same_id_is_a_new_test():
    probe = separators.Probe(("docs", "size"), (("n", 0),), "expression", ())
    assert observer.test_id(_claiming("o1", 1), probe) != observer.test_id(_claiming("o1", 2), probe)
    assert observer.test_id(_claiming("o1", 1), probe) == observer.test_id(_claiming("o1", 1), probe)


# 2C unit 0e: a raise is an outcome. The claim is judged with the result role bound to the raise (S16).
# Fixture: def f(age: int) -> int, with the source given in each test.

F_PATH = (MODULE, "f")
F_DECLARATIONS = "def f(age: int) -> int: ...\n"


def _f_source(body):
    return f"def f(age):\n    {body}\n"


def _f_test(body, assignment, applicability=None, sign="required"):
    ob = dataclasses.replace(expression_ob(F_PATH, body, sign=sign), applicability=applicability or Lit(True))
    return observer.Test("t1", ob, expression_probe(F_PATH, assignment))


def _f_one(test, source):
    return one(test, source, F_DECLARATIONS)


def _raises(name):
    return Lit(Raised(name))


def test_a_raise_of_the_claimed_class_where_applicable_is_passed():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", -1),),
                   applicability=Op("lt", (Role("age", "int"), Lit(0))))
    observation = _f_one(test, _f_source("raise ValueError('x')"))
    assert observation.code == "passed", observation.detail


def test_a_return_where_a_raise_is_claimed_is_contradicted():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", -1),),
                   applicability=Op("lt", (Role("age", "int"), Lit(0))))
    observation = _f_one(test, _f_source("return 0"))
    assert observation.code == "contradicted", observation.detail


def test_a_raise_of_another_class_is_contradicted_with_the_class_named():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", -1),),
                   applicability=Op("lt", (Role("age", "int"), Lit(0))))
    observation = _f_one(test, _f_source("raise KeyError('x')"))
    assert observation.code == "contradicted"
    assert observation.detail == "the call raised KeyError"


def test_a_raise_under_a_value_claim_says_nothing_and_is_passed():
    test = _f_test(Op("ge", (result(), Lit(0))), (("age", -1),))
    observation = _f_one(test, _f_source("raise ValueError('x')"))
    assert observation.code == "passed", observation.detail
    assert "says nothing of a raise" in observation.detail


def test_a_return_that_breaks_a_value_claim_is_contradicted():
    test = _f_test(Op("ge", (result(), Lit(0))), (("age", -1),))
    observation = _f_one(test, _f_source("return -1"))
    assert observation.code == "contradicted", observation.detail


def test_a_forbidden_raise_claim_that_the_call_does_not_realize_is_passed():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", 150),), sign="forbidden")
    observation = _f_one(test, _f_source("return 3"))
    assert observation.code == "passed", observation.detail


def test_a_forbidden_raise_claim_that_the_call_realizes_is_contradicted():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", 150),), sign="forbidden")
    observation = _f_one(test, _f_source("raise ValueError('x')"))
    assert observation.code == "contradicted", observation.detail


def test_a_value_claim_false_at_a_raise_is_contradicted():
    test = _f_test(Op("eq", (result(), Lit(5))), (("age", 3),))
    observation = _f_one(test, _f_source("raise ValueError('x')"))
    assert observation.code == "contradicted", observation.detail


def test_a_raise_where_the_applicability_is_false_is_passed():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", 5),),
                   applicability=Op("lt", (Role("age", "int"), Lit(0))))
    observation = _f_one(test, _f_source("return 0"))
    assert observation.code == "passed", observation.detail


def test_a_return_that_contradicts_a_raise_claim_names_the_returned_value():
    test = _f_test(Op("eq", (result(), _raises("ValueError"))), (("age", -1),),
                   applicability=Op("lt", (Role("age", "int"), Lit(0))))
    observation = _f_one(test, _f_source("return 0"))
    assert observation.code == "contradicted"
    assert observation.detail == "the call returned 0"


def test_a_return_that_contradicts_a_value_claim_keeps_its_detail():
    test = _f_test(Op("eq", (result(), Lit(5))), (("age", 3),))
    observation = _f_one(test, _f_source("return 3"))
    assert observation.code == "contradicted"
    assert observation.detail == "the claim is false at this input"
