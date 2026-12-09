"""Tests for uroboros/reading_premises.py: the strict sources that are not the reader (docs/BUILD_SPEC.md, Phase 2L,
unit 8; design item 4). The frames are the Phase 2L tables' Pantry (P1 and its sort rows) and Ledger (S1 "Ledger starts
empty.", C1 "count returns the amount stored under the name.", the candidates K(name) and K(label) of add, and the
crossing example). Each candidate is a reading of the site s1.k1; NONE is s1.k1.c0."""

import pytest

from uroboros import example_compiler
from uroboros.brief import read_brief
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.reading_closure import close
from uroboros.reading_premises import (
    SOURCES,
    answer_premise,
    example_premise,
    sort_cause,
    sort_premise,
    undecided_examples,
)
from uroboros.reading_types import Candidate, Snapshot, candidate_key, candidate_size
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role

PANTRY = """
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
"""

LEDGER = """
class Ledger:
    entries: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, label: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
"""

LEDGER_TEXT = (
    "A ledger.\n\n"
    ">>> l = Ledger()\n>>> l.add('a', 'b', 3)\n>>> l.add('b', 'a', 1)\n>>> l.count('a')\n3\n"
)
LEDGER_ABSENT_TEXT = "A ledger.\n\n>>> l = Ledger()\n>>> l.add('a', 'b', 3)\n>>> l.count('a')\n3\n"

PANTRY_BRIEF = read_brief("A pantry.", "m", PANTRY)
ADD = ("m", "Pantry", "add")
LADD = ("m", "Ledger", "add")
SITE = "s1.k1"
NONE_ID = "s1.k1.c0"
TRUE = Lit(True)
CEILING = 5000


def _ob(body, path=ADD, applicability=None, oid="o1", kind="method"):
    extra = {} if applicability is None else {"applicability": applicability}
    return Obligation(oid, "required", body, Scope(Unit(kind, path)), "known", Provenance("brief", (0, 10)), **extra)


def _name():
    return Role("name", "str")


def _amount():
    return Role("amount", "int")


def _quantities(who):
    return AtEvent("quantities", who)


def _put(key, value):
    return Op("put", (_quantities("before"), key, value))


def _eq_store(key, value):
    return Op("eq", (_quantities("after"), _put(key, value)))


def _candidate(cid, obligation, origins=frozenset({"read"})):
    return Candidate(id=cid, obligation=obligation, origins=origins, key=candidate_key(obligation),
                     size=candidate_size(obligation))


def _none_candidate(cid=NONE_ID):
    return Candidate(id=cid, obligation=None, origins=frozenset({"generated"}), key="", size=0)


def _pantry_snapshot():
    return Snapshot(brief=PANTRY_BRIEF, examples=(), known=(), ceiling=CEILING)


def _ledger_known():
    s1 = _ob(Op("eq", (AtEvent("entries", "after"), Lit({}))), path=("m", "Ledger", "__init__"), oid="S1")
    c1 = _ob(Op("eq", (Role("result", "int"), Op("getitem", (AtEvent("entries", "before"), _name())))),
             path=("m", "Ledger", "count"), oid="C1")
    return (s1, c1)


def _ledger_candidates():
    def store(label_role):
        body = Op("eq", (AtEvent("entries", "after"),
                         Op("put", (AtEvent("entries", "before"), label_role, _amount()))))
        return _ob(body, path=LADD, oid=f"K-{label_role.name}")
    return store(Role("name", "str")), store(Role("label", "str"))


def _ledger_brief(text):
    """The brief whose doctest-style examples are the text (as example_check's tests build them)."""
    return read_brief(text, "m", LEDGER)


def _examples_of(brief):
    compiled = example_compiler.compile_all(brief)
    assert all(item.code == "compiled" for item in compiled), [item.detail for item in compiled]
    return tuple(item.obligation for item in compiled if item.obligation is not None)


def _ledger_snapshot(brief, examples=(), ceiling=CEILING):
    return Snapshot(brief=brief, examples=examples, known=_ledger_known(), ceiling=ceiling)


# The sort rules (rule 1).

def test_put_value_of_the_wrong_sort_is_a_cause():
    assert sort_cause(_ob(_eq_store(_name(), _name())), PANTRY_BRIEF) == "put value: expects int, found str"


def test_put_key_of_the_wrong_sort_is_a_cause_and_the_key_is_named_first():
    body = _eq_store(_amount(), _amount())
    assert sort_cause(_ob(body), PANTRY_BRIEF) == "put key: expects str, found int"


def test_put_with_a_key_and_value_of_the_wrong_sorts_names_the_key():
    body = _eq_store(_amount(), _name())
    assert sort_cause(_ob(body), PANTRY_BRIEF) == "put key: expects str, found int"


def test_put_with_the_declared_sorts_is_no_cause():
    assert sort_cause(_ob(_eq_store(_name(), _amount())), PANTRY_BRIEF) is None


def test_a_state_read_of_an_undeclared_role_is_unsupported_form():
    body = Op("eq", (Role("result", "int"), AtEvent("nope", "before")))
    cause = sort_cause(_ob(body), PANTRY_BRIEF)
    assert cause is not None and cause.startswith("unsupported_form")


def test_a_role_declared_with_another_sort_is_a_cause():
    body = Op("add", (Role("name", "int"), Lit(1)))
    assert sort_cause(_ob(body), PANTRY_BRIEF) == "role name is declared str and used as int"


def test_a_role_not_declared_at_the_unit_is_a_cause():
    body = Op("eq", (Role("missing", "int"), Lit(1)))
    assert sort_cause(_ob(body), PANTRY_BRIEF) == "role missing is not declared at m.Pantry.add"


def test_no_obligation_has_no_cause():
    assert sort_cause(None, PANTRY_BRIEF) is None


# The sort premise.

def test_the_sort_premise_is_strict_with_the_declarations_identity():
    premise = sort_premise(SITE)
    assert (premise.id, premise.source, premise.kind, premise.identity) == (f"{SITE}.sorts", "sorts", "strict", "declarations")
    assert premise.affirms == ()


def test_the_sort_premise_removes_the_ill_sorted_candidate_with_its_cause():
    premise = sort_premise(SITE)
    bad = _candidate("s1.k1.c1", _ob(_eq_store(_name(), _name())))
    good = _candidate("s1.k1.c2", _ob(_eq_store(_name(), _amount())))
    assert premise.test(bad, _pantry_snapshot()) == "put value: expects int, found str"
    assert premise.test(good, _pantry_snapshot()) is None
    assert premise.test(_none_candidate(), _pantry_snapshot()) is None


def test_sources_are_the_three_of_the_unit():
    assert SOURCES == ("sorts", "example", "answer")


# The example premise (rule 2).

def test_the_crossing_example_removes_the_label_keyed_candidate_and_keeps_the_name_keyed_one():
    brief = _ledger_brief(LEDGER_TEXT)
    examples = _examples_of(brief)
    (example,) = examples
    k_name, k_label = _ledger_candidates()
    premise = example_premise(example, SITE)
    assert (premise.id, premise.source, premise.kind) == (f"{SITE}.{example.id}", "example", "strict")
    snapshot = _ledger_snapshot(brief, examples)
    cause = premise.test(_candidate("s1.k1.c2", k_label), snapshot)
    assert cause is not None and "brief line" in cause
    assert premise.test(_candidate("s1.k1.c1", k_name), snapshot) is None
    assert premise.test(_none_candidate(), snapshot) is None


def test_the_absent_key_is_open_so_both_readings_stay():
    brief = _ledger_brief(LEDGER_ABSENT_TEXT)
    examples = _examples_of(brief)
    (example,) = examples
    k_name, k_label = _ledger_candidates()
    premise = example_premise(example, SITE)
    snapshot = _ledger_snapshot(brief, examples)
    assert premise.test(_candidate("s1.k1.c1", k_name), snapshot) is None
    assert premise.test(_candidate("s1.k1.c2", k_label), snapshot) is None


def test_an_undecided_example_keeps_the_candidate_and_is_named():
    brief = _ledger_brief(LEDGER_TEXT)
    examples = _examples_of(brief)
    k_name, k_label = _ledger_candidates()
    candidates = (_candidate("s1.k1.c1", k_name), _candidate("s1.k1.c2", k_label), _none_candidate())
    snapshot = _ledger_snapshot(brief, examples, ceiling=50)
    premise = example_premise(examples[0], SITE)
    assert premise.test(candidates[0], snapshot) is None
    assert undecided_examples(candidates, examples, snapshot) == (examples[0].id,)


def test_no_undecided_example_names_nothing():
    brief = _ledger_brief(LEDGER_TEXT)
    examples = _examples_of(brief)
    k_name, k_label = _ledger_candidates()
    candidates = (_candidate("s1.k1.c1", k_name), _candidate("s1.k1.c2", k_label))
    assert undecided_examples(candidates, examples, _ledger_snapshot(brief, examples)) == ()


# The answer premise (rule 3).

def test_a_yes_answer_removes_every_other_candidate_and_affirms_the_chosen_one():
    premise = answer_premise(SITE, 1, "s1.k1.c3", "person")
    assert (premise.id, premise.source, premise.kind, premise.identity) == (
        "s1.k1.a1", "answer", "strict", "answer:s1.k1.c3:True")
    assert premise.affirms == ("s1.k1.c3",)
    snapshot = _pantry_snapshot()
    assert premise.test(_candidate("s1.k1.c3", _ob(_eq_store(_name(), _amount()))), snapshot) is None
    other = premise.test(_candidate("s1.k1.c1", _ob(_eq_store(_name(), _name()))), snapshot)
    assert other == "the person answered s1.k1.c3"
    assert premise.test(_none_candidate(), snapshot) == "the person answered s1.k1.c3"


def test_a_no_answer_removes_the_chosen_candidate_alone_and_affirms_nothing():
    premise = answer_premise(SITE, 1, "s1.k1.c3", "person", yes=False)
    assert premise.affirms == ()
    snapshot = _pantry_snapshot()
    assert premise.test(_candidate("s1.k1.c3", _ob(_eq_store(_name(), _amount()))), snapshot) == (
        "the person rejected s1.k1.c3")
    assert premise.test(_candidate("s1.k1.c1", _ob(_eq_store(_name(), _name()))), snapshot) is None


def test_an_answer_from_another_authority_is_refused():
    with pytest.raises(ValueError):
        answer_premise(SITE, 1, "s1.k1.c3", "teacher")


def test_an_answer_names_a_candidate_of_its_site():
    with pytest.raises(ValueError):
        answer_premise(SITE, 1, "s2.k1.c3", "person")


# Closure over the premises is order independent (the sources read only the candidate and the snapshot).

def test_the_sort_and_example_premises_close_in_any_order_with_the_same_removals():
    brief = _ledger_brief(LEDGER_TEXT)
    examples = _examples_of(brief)
    (example,) = examples
    k_name, k_label = _ledger_candidates()
    candidates = (_candidate("s1.k1.c1", k_name), _candidate("s1.k1.c2", k_label), _none_candidate())
    premises = (sort_premise(SITE), example_premise(example, SITE))
    snapshot = _ledger_snapshot(brief, examples)
    first = close(SITE, candidates, premises, snapshot)
    second = close(SITE, candidates, tuple(reversed(premises)), snapshot)
    assert first == second
    assert {r.candidate_id for r in first.removals} == {"s1.k1.c2"}
    assert all(r.source == "example" for r in first.removals)
    assert first.removals[0].cause.startswith("contradicts the example at brief line")
