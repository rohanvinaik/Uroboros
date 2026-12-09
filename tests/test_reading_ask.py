"""Tests for uroboros/reading_ask.py (docs/BUILD_SPEC.md, Phase 2L, unit 11): survivors as peers. The L1 site (the
two-str Ledger of unit 5a), closed over the premises of units 5 and 8 with S1 and C1 known, is asked by the separator and
question machinery, ordered by kappa, no survivor the brief's reading; a lone proposal is asked yes or no (L-S8)."""

import dataclasses

import pytest

from uroboros import gse_code, questions
from uroboros.brief import read_brief
from uroboros.gse_code_lexicon import seed
from uroboros.obligations import Obligation, Provenance
from uroboros.reading_ask import (
    choice_of,
    confirm_question,
    first_of,
    order_key,
    peer_obligation,
    site_questions,
    verdicts,
)
from uroboros.reading_closure import close
from uroboros.reading_endings import ending_of
from uroboros.reading_neighborhood import neighborhood, sites
from uroboros.reading_premises import answer_premise, sort_premise
from uroboros.reading_rulings import rulings_of_tokens
from uroboros.reading_types import Candidate, Premise, Snapshot, candidate_key, candidate_size
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role

LEDGER = '''
class Ledger:
    entries: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, label: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
'''
REGISTERS = ("first", "second", "third")
LEXICON = seed()
L1 = "add stores the amount under the item key."
CEILING = 100000
LADD = ("m", "Ledger", "add")


def _known():
    def ob(body, path, oid):
        return Obligation(oid, "required", body, Scope(Unit("method", path)), "known", Provenance("brief", (0, 10)))

    s1 = ob(Op("eq", (AtEvent("entries", "after"), Lit({}))), ("m", "Ledger", "__init__"), "S1")
    c1 = ob(Op("eq", (Role("result", "int"), Op("getitem", (AtEvent("entries", "before"), Role("name", "str"))))),
            ("m", "Ledger", "count"), "C1")
    return (s1, c1)


def _l1(text=L1):
    brief = read_brief(text, "m", LEDGER)
    span = brief.spans[0]
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    (site,) = sites(brief, span, reading, LEXICON, REGISTERS)
    hood = neighborhood(site, brief, LEXICON, CEILING)
    assert site.frame is not None
    premises = [*rulings_of_tokens(site.tokens, site.window, LEXICON, site.frame, site.id, site.condition),
                sort_premise(site.id)]
    snapshot = Snapshot(brief=brief, examples=(), known=_known(), ceiling=CEILING)
    closed = close(site.id, hood.candidates, premises, snapshot)
    return brief, snapshot, closed, text


def _survivors(closed):
    by_id = {c.id: c for c in closed.candidates}
    return tuple(by_id[s] for s in closed.survivors)


def _asked():
    brief, snapshot, closed, text = _l1()
    survivors = _survivors(closed)
    found, bounded = verdicts(survivors, snapshot, snapshot.known)
    ending = ending_of(closed, found, bounded)
    return snapshot, closed, ending, survivors


def _cand(cid, obligation, origins=frozenset({"read"})):
    return Candidate(cid, obligation, origins, candidate_key(obligation), candidate_size(obligation))


def test_verdicts_first_is_the_lowest_key_and_the_other_separates():
    snapshot, closed, _ending, survivors = _asked()
    assert [c.key for c in survivors] == sorted(c.key for c in survivors)
    first = first_of(survivors)
    assert "label" in first.key
    found, bounded = verdicts(survivors, snapshot, snapshot.known)
    other = next(c for c in survivors if c is not first)
    assert "name" in other.key
    assert found == {other.id: "separating"} and bounded is False


def test_first_of_takes_the_lowest_key_then_the_id():
    a = Candidate("x.c9", None, frozenset({"generated"}), "", 0)
    with pytest.raises(ValueError):
        first_of(())
    assert first_of((a,)) is a


def test_site_questions_one_per_separating_probe_as_peers():
    snapshot, closed, ending, _survivors_ = _asked()
    asked = site_questions(closed, ending, snapshot, snapshot.known, L1)
    assert len(asked) == 6
    assert all(q.peers and q.kappa == 1 and [r.label for r in q.readings] == ["A", "B"] for q in asked)
    first = questions.render(asked[0]).split("\n")
    assert first[0] == 'The sentence "add stores the amount under the item key." can mean:'
    assert "obj = Ledger()" in first[1]
    assert "obj.add('s0', 's1', 0)" in first[2]
    assert asked[0].readings[0].outcome == "the entries after the call is {'s1': 0}"
    assert asked[0].readings[1].outcome == "the entries after the call is {'s0': 0}"
    assert all("brief's" not in questions.render(q) for q in asked)


def test_the_questions_are_asked_though_no_count_sentence_reads_entries():
    brief, snapshot, closed, text = _l1(L1)
    assert "count" not in text
    snapshot_, closed_, ending, _s = _asked()
    assert ending.code == "ask"
    assert site_questions(closed_, ending, snapshot_, snapshot_.known, L1)


def test_answers_for_a_peer_question_is_a_value_error():
    snapshot, closed, ending, _s = _asked()
    asked = site_questions(closed, ending, snapshot, snapshot.known, L1)
    with pytest.raises(ValueError):
        questions.answers_for(asked[0], "A", "person")


def test_choice_of_names_the_candidate_of_the_letter():
    snapshot, closed, ending, survivors = _asked()
    asked = site_questions(closed, ending, snapshot, snapshot.known, L1)
    first = first_of(survivors)
    other = next(c for c in survivors if c is not first)
    assert choice_of(asked[0], "A", closed) == first.id
    assert choice_of(asked[0], "B", closed) == other.id
    with pytest.raises(ValueError):
        choice_of(asked[0], "Z", closed)


def test_an_answer_resolves_the_site_on_the_chosen_peer():
    brief, snapshot, closed, text = _l1()
    snapshot_, closed_, ending, survivors = _asked()
    asked = site_questions(closed_, ending, snapshot_, snapshot_.known, L1)
    chosen = choice_of(asked[0], "A", closed_)
    premise = answer_premise(closed_.site_id, 1, chosen, "person")
    again = close(closed_.site_id, closed_.candidates, [*closed_.premises, premise], snapshot_)
    assert again.survivors == (chosen,)
    assert chosen == first_of(survivors).id


def test_the_peer_obligation_of_none_is_the_firsts_with_the_sign_open():
    snapshot, closed, _e, survivors = _asked()
    x = survivors[0]
    none = Candidate("s1.k1.c0", None, frozenset({"generated"}), "", 0)
    assert peer_obligation(x, none) is x.obligation
    peer = peer_obligation(none, x)
    assert isinstance(x.obligation, Obligation)
    assert peer == dataclasses.replace(x.obligation, sign="open")
    with pytest.raises(ValueError):
        peer_obligation(none, none)


def test_survivors_with_none_have_a_computed_verdict():
    snapshot, closed, _e, survivors = _asked()
    none = Candidate("s1.k1.c0", None, frozenset({"generated"}), "", 0)
    x = survivors[0]
    found, bounded = verdicts((none, x), snapshot, snapshot.known)
    assert set(found) == {x.id}
    assert found[x.id] in ("separating", "agreeing", "no_probe", "bounded")
    assert bounded == (found[x.id] == "bounded")


def test_fewer_than_two_survivors_have_no_verdicts():
    snapshot, closed, _e, survivors = _asked()
    assert verdicts((survivors[0],), snapshot, snapshot.known) == ({}, False)


def _proposal(pid, keeps):
    return Premise(pid, "hypothesis", "proposal", pid, lambda c, s: None if c.id in keeps else "no")


def test_two_questions_of_equal_kappa_are_ordered_by_rank_then_site_id():
    snapshot, closed, ending, survivors = _asked()
    asked = site_questions(closed, ending, snapshot, snapshot.known, L1)
    q = asked[0]
    other = dataclasses.replace(q, rival_ids=("s1.k1.c22",))
    # rank: the alternatives that keep the candidate
    favoured = close(closed.site_id, closed.candidates, [*closed.premises, _proposal("s1.k1.h1", ("s1.k1.c25",))], snapshot)
    assert order_key(q, favoured) < order_key(other, favoured)
    assert order_key(q, favoured)[0] == -1
    # equal rank: the site id decides
    twin = close("s0.k1", (), [], snapshot)
    assert order_key(q, twin)[2] == "s0.k1" < order_key(q, closed)[2]
    assert sorted([(order_key(q, closed), 1), (order_key(q, twin), 2)])[0][1] == 2


def test_the_questions_of_a_site_are_in_kappa_order_descending():
    snapshot, closed, ending, _s = _asked()
    asked = site_questions(closed, ending, snapshot, snapshot.known, L1)
    keys = [order_key(q, closed) for q in asked]
    assert keys == sorted(keys)


def _lone(origin):
    brief, snapshot, closed, text = _l1()
    survivors = _survivors(closed)
    base = survivors[0].obligation
    assert isinstance(base, Obligation)
    ob = dataclasses.replace(base, id="s1.k1.c7")
    return snapshot, Candidate("s1.k1.c7", ob, frozenset({origin}), candidate_key(ob), candidate_size(ob))


def test_confirm_question_of_a_lone_formula_candidate_is_a_peer_question_of_two_letters():
    snapshot, candidate = _lone("formula")
    q = confirm_question(candidate, L1, snapshot, snapshot.known)
    assert q.peers and [r.label for r in q.readings] == ["A", "B"]
    lines = questions.render(q).split("\n")
    assert lines[0] == 'The sentence "add stores the amount under the item key." was read by the 4B only, as:'
    assert lines[1].startswith("the entries after")
    assert "A: yes, this is what it means" in lines and "B: no" in lines
    assert "brief's" not in questions.render(q)
    with pytest.raises(ValueError):
        questions.answers_for(q, "A", "person")


def test_confirm_question_letters_give_a_yes_and_a_no_premise_on_the_candidate():
    snapshot, candidate = _lone("formula")
    brief, snap, closed, text = _l1()
    q = confirm_question(candidate, L1, snapshot, snapshot.known)
    assert choice_of(q, "A", closed) == candidate.id == choice_of(q, "B", closed)
    yes = answer_premise("s1.k1", 1, candidate.id, "person")
    no = answer_premise("s1.k1", 2, candidate.id, "person", yes=False)
    assert yes.affirms == (candidate.id,) and no.affirms == ()


def test_confirm_question_of_none_is_a_value_error():
    snapshot, _c = _lone("formula")
    with pytest.raises(ValueError):
        confirm_question(Candidate("s1.k1.c0", None, frozenset({"generated"}), "", 0), L1, snapshot, ())
