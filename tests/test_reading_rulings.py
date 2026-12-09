"""Tests for uroboros/reading_rulings.py: tokens and complete readings as premises (docs/BUILD_SPEC.md, Phase 2L, unit 5).
The frames are the class Pantry (P1, P2, the duplicate and unread-word rows) and the function band (the condition, negation,
modal and unread-modifier rows). The sentences are tokenized with the real tokenizer and the seed lexicon, all three registers.
Row of must-not: the seed holds "must not raise" as one RAISE entry, so the row's sentence is "band must not ever raise
ValueError." (see the unit's not_as_written note)."""

import pytest

from uroboros.brief import read_brief
from uroboros.gse_code_lexicon import Lexicon, seed
from uroboros.gse_code_tokens import frame_for, tokenize
from uroboros.gse_code_parse import STOPS
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.proposal_expr import render_term
from uroboros.reading_closure import close
from uroboros.reading_rulings import (
    SOURCE,
    affirm_none,
    condition_clause,
    condition_ruling,
    read_ruling,
    rulings_of_tokens,
    window_of,
)
from uroboros.reading_types import Candidate, Snapshot, candidate_key, candidate_size
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role

SOURCE_TEXT = '''
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...


def band(n: int, cap: int) -> int:
    ...
'''
BRIEF = read_brief("A pantry.", "m", SOURCE_TEXT)
REGISTERS = ("first", "second", "third")
LEXICON = seed()
EMPTY = Lexicon(())
SNAP = Snapshot(brief=BRIEF, examples=(), known=(), ceiling=0)
GENERATED = frozenset({"generated"})
NAME = Role("name", "str")
AMOUNT = Role("amount", "int")
N = Role("n", "int")
CAP = Role("cap", "int")
PANTRY_ADD = frame_for(BRIEF, ("m", "Pantry", "add"), REGISTERS)
BAND = frame_for(BRIEF, ("m", "band"), REGISTERS)
P1 = "add stores the amount under the item name."
P2 = "add stores the amount under the item key."


def _window(tokens):
    """The whole sentence: from the first token to the first STOP, or the end."""
    end = next((i for i, t in enumerate(tokens) if t.kind == "PUNCT" and t.text in STOPS), len(tokens))
    return (0, end)


def _premises(text, frame=None, lexicon=LEXICON, condition=None, window=None):
    frame = frame or (PANTRY_ADD if text.startswith("add") else BAND)
    tokens = tokenize(text, frame)
    window = window or _window(tokens)
    return rulings_of_tokens(tokens, window, lexicon, frame, "s", condition)


def _ids(premises):
    return {p.identity for p in premises}


def _blank() -> Candidate:
    """An obligation that rules nothing the sentences state: sign permitted, no channel, no mention."""
    ob = Obligation(id="blank", sign="permitted", body=Lit(True), scope=Scope(Unit("method", ("m", "band"))),
                    status="proposed", provenance=Provenance("brief", (0, 1)))
    return Candidate(id="c1", obligation=ob, origins=GENERATED, key=candidate_key(ob), size=candidate_size(ob))


def _causes(premises):
    """The cause each premise gives the blank candidate (None where it keeps it)."""
    blank = _blank()
    return [p.test(blank, SNAP) for p in premises]


def _cause_text(premises):
    return " | ".join(c for c in _causes(premises) if c is not None)


# P1, P2: the Pantry frame, the seed lexicon, the whole sentence.

def test_p1_gives_the_seven_rulings_of_its_read_tokens():
    # "under" is the first register's COMPARE (lt), so the rule of the COMPARE entries rules it (see not_as_written).
    premises = _premises(P1)
    assert _ids(premises) == {
        "channel:in:state",
        "effect:in:store",
        "mentions:has:role:amount",
        "mentions:has:role:name",
        "sign:in:required",
        "operator:in:op:lt",
        "binding:in:*:lt/0=role:amount",
        "binding:in:*:lt/1=role:name",
    }
    assert len(premises) == 8


def test_p1_nothing_is_cited_for_the_the_or_item():
    text = _cause_text(_premises(P1))
    for word in ("'the'", "'item'"):
        assert word not in text


def test_p2_has_no_mention_or_binding_for_the_unnamed_key():
    premises = _premises(P2)
    assert _ids(premises) == {"channel:in:state", "effect:in:store", "mentions:has:role:amount", "sign:in:required",
                              "operator:in:op:lt", "binding:in:*:lt/0=role:amount"}
    assert len(premises) == 6
    assert "mentions:has:role:name" not in _ids(premises)


def test_an_unread_word_is_cited_by_no_premise():
    assert "'item'" not in _cause_text(_premises(P2))


def test_an_input_token_named_twice_gives_two_premises_of_one_identity_and_closure_counts_it_once():
    text = "add stores the amount under the amount."
    premises = _premises(text)
    amounts = [p for p in premises if p.identity == "mentions:has:role:amount"]
    assert len(amounts) == 2
    tokens = tokenize(text, PANTRY_ADD)
    assert _window(tokens) == (0, 7)
    closed = close("s.k1", [_blank()], premises, SNAP)
    assert len(closed.duplicates) == 1


def test_a_may_beside_a_return_rules_nothing_and_the_read_verb_gives_required():
    premises = _premises("band may return 0.")
    assert "sign:in:required" in _ids(premises)
    assert not any(str(p.identity).startswith("sign:in:forbidden") for p in premises)
    assert "'may'" not in _cause_text(premises)
    assert "channel:in:return" in _ids(premises)


def test_a_window_with_no_bearing_entry_and_no_modal_or_negation_gives_no_sign_ruling():
    premises = _premises("add the amount under the name.")
    assert not any(str(p.identity).startswith("sign:") for p in premises)


def test_must_not_with_a_raise_gives_channel_raise_and_forbidden():
    premises = _premises("band must not ever raise ValueError.")
    ids = _ids(premises)
    assert "channel:in:raise" in ids
    assert "sign:in:forbidden" in ids
    assert "sign:in:required" not in ids
    assert "raises:has:ValueError" in ids


def test_a_conditional_comparison_with_an_unread_word_gives_the_operator_and_bindings_as_defaults():
    text = "band returns 0 when n is nearly at least cap."
    tokens = tokenize(text, BAND)
    condition = (4, 10)
    premises = _premises(text, condition=condition)
    by_id = {p.identity: p for p in premises}
    assert by_id["operator:in:op:ge"].kind == "default"
    assert by_id["binding:in:*:ge/0=role:n"].kind == "default"
    assert by_id["binding:in:*:ge/1=role:cap"].kind == "default"
    assert by_id["mentions:has:role:n"].kind == "strict"
    assert by_id["mentions:has:role:cap"].kind == "strict"
    assert tokens[4].text == "n" and tokens[9].text == "cap"


def test_the_same_with_a_negation_inside_the_clause_gives_the_complement_operator():
    text = "band returns 0 when n is nearly not at least cap."
    premises = _premises(text, condition=(4, 11))
    ids = _ids(premises)
    assert "operator:in:op:lt" in ids
    assert "binding:in:*:lt/0=role:n" in ids
    assert "binding:in:*:lt/1=role:cap" in ids
    assert "operator:in:op:ge" not in ids


def test_the_same_with_an_unread_may_in_the_window_rules_nothing_by_it():
    text = "band may return 0 when n is nearly at least cap."
    premises = _premises(text, condition=(5, 11))
    by_id = {p.identity: p for p in premises}
    # "nearly" is unread inside the condition, so the comparator's rulings are defaults (L-S15); "may" rules nothing.
    assert by_id["operator:in:op:ge"].kind == "default"
    assert "'may'" not in _cause_text(premises)


def test_condition_clause_of_the_three_sentences():
    tokens = tokenize("band returns 0 when n is nearly at least cap.", BAND)
    assert condition_clause(tokens, (0, 10), LEXICON, REGISTERS) == (4, 10)
    tokens = tokenize("when n is at least cap, band returns 0.", BAND)
    assert condition_clause(tokens, window_of(tokens, 8, LEXICON, REGISTERS), LEXICON, REGISTERS) == (1, 6)
    tokens = tokenize("band returns 0.", BAND)
    assert condition_clause(tokens, window_of(tokens, 1, LEXICON, REGISTERS), LEXICON, REGISTERS) is None


def test_condition_ruling_keeps_a_match_removes_another_and_keeps_none():
    applicability = Op("ge", (N, CAP))
    ob = Obligation(id="o", sign="required", body=Op("eq", (Role("result", "int"), Lit(0))),
                    scope=Scope(Unit("method", ("m", "band"))), status="proposed",
                    provenance=Provenance("brief", (0, 1)), applicability=applicability)
    other = Obligation(id="o2", sign="required", body=Op("eq", (Role("result", "int"), Lit(0))),
                       scope=Scope(Unit("method", ("m", "band"))), status="proposed",
                       provenance=Provenance("brief", (0, 1)), applicability=Lit(True))
    ruling = condition_ruling(applicability, "s")
    assert ruling.identity == "condition:" + render_term(applicability)
    assert ruling.kind == "strict"
    cand = lambda o, cid: Candidate(id=cid, obligation=o, origins=GENERATED, key=candidate_key(o), size=candidate_size(o))
    none = Candidate(id="c0", obligation=None, origins=GENERATED, key="", size=0)
    assert ruling.test(cand(ob, "c1"), SNAP) is None
    assert ruling.test(cand(other, "c2"), SNAP) is not None
    assert ruling.test(none, SNAP) is None


def test_an_empty_lexicon_gives_only_the_mention_and_raise_rulings():
    premises = _premises(P1, lexicon=EMPTY)
    assert _ids(premises) == {"mentions:has:role:amount", "mentions:has:role:name"}
    raising = _premises("band raises ValueError.", lexicon=EMPTY)
    assert _ids(raising) == {"raises:has:ValueError"}


def test_a_mention_never_removes_none_and_a_channel_ruling_does():
    none = Candidate(id="c0", obligation=None, origins=GENERATED, key="", size=0)
    premises = _premises(P1)
    by_id = {p.identity: p for p in premises}
    assert by_id["mentions:has:role:name"].test(none, SNAP) is None
    assert by_id["channel:in:state"].test(none, SNAP) is not None


def _p_obligation():
    body = Op("eq", (AtEvent("quantities", "after"), Op("put", (AtEvent("quantities", "before"), NAME, AMOUNT))))
    return Obligation(id="p", sign="required", body=body, scope=Scope(Unit("method", ("m", "Pantry", "add"))),
                      status="known", provenance=Provenance("brief", (0, 10)))


def _swapped_obligation():
    body = Op("eq", (AtEvent("quantities", "after"), Op("put", (AtEvent("quantities", "before"), AMOUNT, NAME))))
    return Obligation(id="q", sign="required", body=body, scope=Scope(Unit("method", ("m", "Pantry", "add"))),
                      status="known", provenance=Provenance("brief", (0, 10)))


def _cand(ob, cid="c1"):
    if ob is None:
        return Candidate(id=cid, obligation=None, origins=GENERATED, key="", size=0)
    return Candidate(id=cid, obligation=ob, origins=GENERATED, key=candidate_key(ob), size=candidate_size(ob))


def test_read_ruling_keeps_its_own_reading_and_removes_a_swap_and_none():
    ob = _p_obligation()
    ruling = read_ruling(ob, "s", BRIEF)
    assert ruling.id == "s.read"
    assert ruling.identity == "read:" + candidate_key(ob)
    assert ruling.test(_cand(ob), SNAP) is None
    assert ruling.test(_cand(_swapped_obligation()), SNAP) is not None
    assert ruling.test(_cand(None), SNAP) is not None


def test_affirm_none_keeps_none_removes_an_obligation_and_affirms_c0():
    ruling = affirm_none("s", "heading")
    assert ruling.id == "s.none"
    assert ruling.identity == "non_bearing:heading"
    assert ruling.affirms == ("s.c0",)
    assert ruling.test(_cand(None, "c0"), SNAP) is None
    assert ruling.test(_cand(_p_obligation()), SNAP) is not None


def test_window_of_stops_at_the_comma():
    text = "add stores the amount, and remove deletes the key."
    tokens = tokenize(text, PANTRY_ADD)
    assert window_of(tokens, 1, LEXICON, REGISTERS) == (0, 4)

