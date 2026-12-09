"""Tests for uroboros/reading_tellings.py: what the examples tell, as proposal-kind hypotheses (docs/BUILD_SPEC.md, Phase 2L,
unit 10; design item 9; STORY_OF_STORIES section 3). The frame is f(n: int) -> int with point examples; the examples
are compiled by example_compiler, each Compiled's obligations are the point obligations of the unit. The site is s1.k1,
NONE is s1.k1.c0."""

import pytest

from uroboros import example_compiler
from uroboros.brief import read_brief
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.reading_closure import close
from uroboros.reading_tellings import KINDS, Telling, hypothesis_premises, hypothesis_rank, tellings
from uroboros.reading_types import Candidate, Snapshot, candidate_key, candidate_size
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role, Term
from uroboros.values import Raised

SRC = "def f(n: int) -> int:\n    ...\n"
F = ("m", "f")
SITE = "s1.k1"
NONE_ID = "s1.k1.c0"
CEILING = 5000
RESULT = Role("result", "int")
N = Role("n", "int")
TRUE = Lit(True)

SQUARE = "A square.\n\n>>> f(2)\n4\n>>> f(3)\n9\n"
SQUARE_NAMES = "A square. A negative input raises ValueError.\n\n>>> f(2)\n4\n>>> f(3)\n9\n"
RAISES = (
    "A square. A negative input raises ValueError.\n\n>>> f(2)\n4\n>>> f(3)\n9\n"
    ">>> f(-1)\nTraceback (most recent call last):\nValueError: negative\n"
)
ALL_RAISE = (
    "A square. A negative input raises ValueError.\n\n>>> f(-1)\nTraceback (most recent call last):\n"
    "ValueError: negative\n>>> f(-2)\nTraceback (most recent call last):\nValueError: negative\n"
)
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
LEDGER_TEXT = "A ledger.\n\n>>> l = Ledger()\n>>> l.add('a', 'b', 3)\n>>> l.add('b', 'a', 1)\n>>> l.count('a')\n3\n"


def _examples(text, module_source=SRC):
    """The brief and its compiled point and history obligations, in the order the compiler gives them."""
    brief = read_brief(text, "m", module_source)
    compiled = example_compiler.compile_all(brief)
    assert all(item.code == "compiled" for item in compiled), [item.detail for item in compiled]
    return brief, tuple(ob for item in compiled for ob in item.obligations)


def _snapshot(brief, examples=()):
    return Snapshot(brief=brief, examples=examples, known=(), ceiling=CEILING)


def _ob(oid, body, applicability: Term = TRUE, path=F, kind="function"):
    return Obligation(oid, "required", body, Scope(Unit(kind, path)), "known", Provenance("brief", (0, 10)),
                      applicability=applicability)


def _cand(cid, obligation, origin="read"):
    return Candidate(cid, obligation, frozenset({origin}), candidate_key(obligation), candidate_size(obligation))


def _none():
    return Candidate(NONE_ID, None, frozenset({"generated"}), "", 0)


def _returns(applicability: Term = TRUE):
    return _ob("o1", Op("eq", (RESULT, Lit(4))), applicability=applicability)


def _raises(applicability: Term = TRUE):
    return _ob("o2", Op("eq", (RESULT, Lit(Raised("ValueError")))), applicability=applicability)


# The examples' tellings.

def test_agreeing_returns_are_a_rule_on_the_channel():
    brief, examples = _examples(SQUARE)
    assert len(examples) == 2
    found = tellings(examples, brief, F)
    assert found == (Telling("rule", "channel", frozenset({"return"}), ("x1.1", "x1.2")),)


def test_a_raise_beside_returns_is_irrelevant_and_no_negative_when_the_class_is_named_and_raised():
    brief, examples = _examples(RAISES)
    assert len(examples) == 3
    found = tellings(examples, brief, F)
    assert found == (Telling("irrelevant", "condition", frozenset({"unconditional"}), ("x1.1", "x1.2", "x1.3")),)


def test_agreeing_returns_and_a_named_unraised_exception_give_a_rule_and_a_negative():
    brief, examples = _examples(SQUARE_NAMES)
    found = tellings(examples, brief, F)
    assert found == (
        Telling("rule", "channel", frozenset({"return"}), ("x1.1", "x1.2")),
        Telling("negative", "raises", frozenset({"ValueError"}), ("x1.1", "x1.2")),
    )


def test_all_raising_one_class_is_a_rule_on_the_channel_and_on_the_class():
    brief, examples = _examples(ALL_RAISE)
    found = tellings(examples, brief, F)
    assert found == (
        Telling("rule", "channel", frozenset({"raise"}), ("x1.1", "x1.2")),
        Telling("rule", "raises", frozenset({"ValueError"}), ("x1.1", "x1.2")),
    )


def test_one_example_tells_nothing():
    brief, examples = _examples("A square.\n\n>>> f(2)\n4\n")
    assert len(examples) == 1
    assert tellings(examples, brief, F) == ()


def test_a_history_example_tells_nothing():
    brief, examples = _examples(LEDGER_TEXT, LEDGER)
    assert examples and all(isinstance(ob, HistoryObligation) for ob in examples)
    assert tellings(examples, brief, ("m", "Ledger")) == ()


def test_the_kinds_are_the_three_named_ones():
    assert KINDS == ("rule", "negative", "irrelevant")


def test_every_premise_made_is_a_proposal_with_a_source_identity_and_an_id():
    brief, examples = _examples(SQUARE_NAMES)
    premises = hypothesis_premises(tellings(examples, brief, F), SITE)
    assert [p.id for p in premises] == ["s1.k1.h1", "s1.k1.h2"]
    assert all(p.kind == "proposal" and p.source == "hypothesis" for p in premises)
    assert [p.identity for p in premises] == ["rule:channel:return", "negative:raises:ValueError"]


# The hypotheses' tests and the closure over them.

def test_the_rule_removes_a_reading_that_does_not_return_and_keeps_none():
    brief, examples = _examples(SQUARE)
    snapshot = _snapshot(brief, examples)
    rule = hypothesis_premises(tellings(examples, brief, F), SITE)[0]
    assert rule.test(_cand("s1.k1.c1", _raises()), snapshot) is not None
    assert rule.test(_cand("s1.k1.c2", _returns()), snapshot) is None
    assert rule.test(_none(), snapshot) is None


def test_the_rule_keeps_a_reading_scoped_elsewhere_whatever_its_channel():
    brief, examples = _examples(SQUARE)
    snapshot = _snapshot(brief, examples)
    rule = hypothesis_premises(tellings(examples, brief, F), SITE)[0]
    elsewhere = _ob("o3", Op("eq", (RESULT, Lit(Raised("ValueError")))), path=("m", "g"))
    assert rule.test(_cand("s1.k1.c1", elsewhere), snapshot) is None


def test_the_negative_removes_a_reading_that_raises_the_unraised_class():
    brief, examples = _examples(SQUARE_NAMES)
    snapshot = _snapshot(brief, examples)
    negative = hypothesis_premises(tellings(examples, brief, F), SITE)[1]
    assert negative.test(_cand("s1.k1.c1", _raises()), snapshot) is not None
    assert negative.test(_cand("s1.k1.c2", _returns()), snapshot) is None
    assert negative.test(_none(), snapshot) is None


def test_the_irrelevant_premise_ranks_the_conditional_reading_and_leaves_survivors_unchanged():
    brief, examples = _examples(RAISES)
    snapshot = _snapshot(brief, examples)
    premises = hypothesis_premises(tellings(examples, brief, F), SITE)
    unconditional = _cand("s1.k1.c1", _returns())
    conditional = _cand("s1.k1.c2", _returns(applicability=Op("gt", (N, Lit(0)))))
    closed = close(SITE, (unconditional, conditional), premises, snapshot)
    assert closed.survivors == ("s1.k1.c1", "s1.k1.c2")
    assert closed.removals == ()
    assert len(closed.alternatives) == 1
    assert closed.alternatives[0].survivors == ("s1.k1.c2",)
    assert hypothesis_rank("s1.k1.c2", closed) == 1
    assert hypothesis_rank("s1.k1.c1", closed) == 0


def test_a_premise_whose_examples_are_not_in_the_snapshot_is_a_value_error():
    brief, examples = _examples(SQUARE)
    rule = hypothesis_premises(tellings(examples, brief, F), SITE)[0]
    with pytest.raises(ValueError):
        rule.test(_cand("s1.k1.c2", _returns()), _snapshot(brief, ()))
