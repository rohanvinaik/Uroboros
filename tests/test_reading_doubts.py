"""Tests for uroboros/reading_doubts.py: the confirmer's dissent as a doubt (docs/BUILD_SPEC.md, Phase 2L, unit 13; design
item 8). The brief is the Pantry pair: P1 (a STORE sentence) and C1 (a count sentence), read with the real reader, the seed
lexicon and the three registers. A doubt names sites; it removes no candidate and confirms none, so the closure tests close
the site again from its token rulings alone and check what the doubt did (nothing)."""

import pytest

from uroboros import gse_code, reading_ask, rivals
from uroboros.brief import read_brief
from uroboros.confirm import CLASSES, Attested, ConfirmResult, Dissent
from uroboros.gse_code_lexicon import seed
from uroboros.obligations import Obligation, Provenance
from uroboros.reading_closure import close
from uroboros.reading_doubts import doubts_of, ring_for, withdrawn
from uroboros.reading_endings import ending_of
from uroboros.reading_neighborhood import RING_FAMILIES, neighborhood, sites
from uroboros.reading_rulings import rulings_of_tokens
from uroboros.reading_types import Snapshot
from uroboros.restatement import Line
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role

PANTRY = '''
class Pantry:
    quantities: dict[str, int]

    def __init__(self) -> None:
        ...

    def add(self, name: str, amount: int) -> None:
        ...

    def count(self, name: str) -> int:
        ...
'''
REGISTERS = ("first", "second", "third")
LEXICON = seed()
CEILING = 100000
P1 = "add stores the amount under the item name."
C1 = "count returns the amount stored under the name."
BRIEF_TEXT = f"{P1} {C1}"
RESTATEMENT_QUOTE = "stores the amount"
N_RESTATED = Line("L1", ("s1.1",), 0, 1)


def _brief():
    return read_brief(BRIEF_TEXT, "m", PANTRY)


def _span(brief, span_id):
    return next(span for span in brief.spans if span.id == span_id)


def _sites_of(brief, span_id):
    span = _span(brief, span_id)
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    return sites(brief, span, reading, LEXICON, REGISTERS)


def _all_sites(brief):
    return tuple(site for span in brief.spans for site in _sites_of(brief, span.id))


def _obligation(brief, obligation_id, sentence):
    start = brief.text.index(sentence)
    body = Op("ge", (Role("result", "int"), Lit(0)))
    return Obligation(obligation_id, "required", body, Scope(Unit("method", ("m", "Pantry", "add"))), "proposed",
                      Provenance("brief", (start, start + len(sentence))))


def _unit_obligations(brief):
    return (_obligation(brief, "s1.1", P1), _obligation(brief, "s2.1", C1))


def _result(code, *, spans=(), examples=(), lines=(), restatement_quote=None, brief_quote=None) -> ConfirmResult:
    dissent = Dissent(code, brief_quote, restatement_quote, "reason kept, never shown")
    attested = Attested(tuple(spans), tuple(examples), tuple(lines))
    return ConfirmResult("confirmer", code, "reason kept, never shown", dissent, attested, None)


def _site_ids(doubts):
    return [doubt.site_id for doubt in doubts]


def test_addition_names_the_sites_of_the_span_its_attested_line_holds():
    brief = _brief()
    result = _result("addition", lines=(N_RESTATED,), restatement_quote=RESTATEMENT_QUOTE)
    doubts = doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief))
    assert _site_ids(doubts) == [site.id for site in _sites_of(brief, "s1")]
    assert all(doubt.kind == "addition" and doubt.quote == RESTATEMENT_QUOTE for doubt in doubts)


def test_omission_names_the_sites_of_the_span_its_brief_quote_lies_in_only():
    brief = _brief()
    result = _result("omission", spans=("s2",), brief_quote=C1)
    doubts = doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief))
    assert _site_ids(doubts) == [site.id for site in _sites_of(brief, "s2")]
    assert all(doubt.kind == "omission" and doubt.quote == C1 for doubt in doubts)


def test_contradiction_names_the_sites_of_both_sets_of_spans():
    brief = _brief()
    result = _result("contradiction", spans=("s2",), lines=(N_RESTATED,), restatement_quote=RESTATEMENT_QUOTE,
                     brief_quote=C1)
    doubts = doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief))
    expected = [site.id for site in _all_sites(brief) if site.span_id in ("s1", "s2")]
    assert _site_ids(doubts) == expected


@pytest.mark.parametrize("code", ["open_but_decided", "decided_but_open"])
def test_the_two_decision_classes_read_as_omission_and_addition(code):
    brief = _brief()
    if code == "open_but_decided":
        result = _result(code, spans=("s2",), lines=(N_RESTATED,), restatement_quote=RESTATEMENT_QUOTE, brief_quote=C1)
        expected = [site.id for site in _sites_of(brief, "s2")]
    else:
        result = _result(code, spans=("s2",), lines=(N_RESTATED,), restatement_quote=RESTATEMENT_QUOTE, brief_quote=C1)
        expected = [site.id for site in _sites_of(brief, "s1")]
    doubts = doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief))
    assert _site_ids(doubts) == expected


def test_a_brief_quote_only_in_an_example_doubts_every_site_of_the_unit():
    brief = _brief()
    result = _result("omission", examples=("e1",), brief_quote="the example's words")
    doubts = doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief))
    assert _site_ids(doubts) == [site.id for site in _all_sites(brief)]


@pytest.mark.parametrize("code", ["confirmed", "abstained", "unattested"])
def test_a_verdict_that_is_not_a_dissent_gives_no_doubt(code):
    brief = _brief()
    result = ConfirmResult("confirmer", code, "reason", None, None, None)
    assert doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief)) == ()


def test_a_writer_fault_gives_no_doubt():
    brief = _brief()
    result = ConfirmResult("writer", "writer_refused", "reason", None, None, None)
    assert doubts_of(result, brief, _unit_obligations(brief), _all_sites(brief)) == ()


def test_withdrawn_is_true_for_a_doubted_site_and_false_for_another():
    brief = _brief()
    doubts = doubts_of(_result("omission", spans=("s2",), brief_quote=C1), brief, _unit_obligations(brief),
                       _all_sites(brief))
    doubted = _sites_of(brief, "s2")[0].id
    other = _sites_of(brief, "s1")[0].id
    assert withdrawn(doubts, doubted) is True
    assert withdrawn(doubts, other) is False


def test_ring_for_a_doubted_site_is_every_family_but_repair_and_backstop():
    brief = _brief()
    doubts = doubts_of(_result("omission", spans=("s2",), brief_quote=C1), brief, _unit_obligations(brief),
                       _all_sites(brief))
    families = tuple(dict.fromkeys(op.family for op in rivals.registry() if op.family not in ("repair", "backstop")))
    assert ring_for(doubts, _sites_of(brief, "s2")[0].id) == families
    assert ring_for(doubts, _sites_of(brief, "s1")[0].id) == RING_FAMILIES


def test_a_doubt_on_a_site_whose_token_rulings_leave_one_survivor_stays_resolved_and_is_only_recorded():
    brief = _brief()
    site = _sites_of(brief, "s2")[0]
    doubts = doubts_of(_result("omission", spans=("s2",), brief_quote=C1), brief, _unit_obligations(brief),
                       _all_sites(brief))
    assert withdrawn(doubts, site.id)
    hood = neighborhood(site, brief, LEXICON, CEILING, ring_for(doubts, site.id))
    assert site.frame is not None
    premises = rulings_of_tokens(site.tokens, site.window, LEXICON, site.frame, site.id, site.condition)
    closed = close(site.id, hood.candidates, premises, Snapshot(brief, (), (), CEILING))
    assert len(closed.survivors) == 1
    assert dict(closed.statuses)[closed.survivors[0]] == "known"
    assert all(removal.premise_id.startswith(site.id + ".r") for removal in closed.removals)
    assert ending_of(closed, {}, hood.bounded).code == "resolved"


def _known():
    """The known obligations of the scope a probe needs: Pantry's initial state and its count (as test_reading_ask)."""
    def known(body, name, oid):
        return Obligation(oid, "required", body, Scope(Unit("method", ("m", "Pantry", name))), "known",
                          Provenance("brief", (0, 10)))

    init = known(Op("eq", (AtEvent("quantities", "after"), Lit({}))), "__init__", "S1")
    count = known(Op("eq", (Role("result", "int"),
                            Op("getitem", (AtEvent("quantities", "before"), Role("name", "str"))))), "count", "C1")
    return (init, count)


def _p1_closed_with_a_doubt():
    brief = _brief()
    site = _sites_of(brief, "s1")[0]
    doubts = doubts_of(_result("omission", spans=("s1",), brief_quote=P1), brief, _unit_obligations(brief),
                       _all_sites(brief))
    hood = neighborhood(site, brief, LEXICON, CEILING, ring_for(doubts, site.id))
    assert site.frame is not None
    premises = rulings_of_tokens(site.tokens, site.window, LEXICON, site.frame, site.id, site.condition)
    snapshot = Snapshot(brief, (), _known(), CEILING)
    return site, hood, close(site.id, hood.candidates, premises, snapshot), snapshot


def _ask_of(site, hood, closed, snapshot):
    """The unit-11 path: the survivors' verdicts, the ending they give, and the questions the ending asks."""
    by_id = {c.id: c for c in closed.candidates}
    found, _bounded = reading_ask.verdicts(tuple(by_id[sid] for sid in closed.survivors), snapshot, snapshot.known)
    ending = ending_of(closed, found, hood.bounded)
    return ending, reading_ask.site_questions(closed, ending, snapshot, snapshot.known, P1)


def test_a_doubt_on_p1_site_leaves_three_survivors_and_asks_the_person():
    brief = _brief()
    site, hood, closed, snapshot = _p1_closed_with_a_doubt()
    assert withdrawn(doubts_of(_result("omission", spans=("s1",), brief_quote=P1), brief, _unit_obligations(brief),
                               _all_sites(brief)), site.id)
    assert len(closed.survivors) == 3
    ending, asked = _ask_of(site, hood, closed, snapshot)
    assert ending.code == "ask"
    assert asked and all(question.peers for question in asked)
    assert all(removal.premise_id.startswith(site.id + ".r") for removal in closed.removals)


def test_a_doubt_on_a_site_with_several_survivors_asks_and_removes_nothing():
    site, hood, closed, snapshot = _p1_closed_with_a_doubt()
    assert len(closed.survivors) >= 2
    ending, asked = _ask_of(site, hood, closed, snapshot)
    assert ending.code == "ask" and asked
    assert all(removal.premise_id.startswith(site.id + ".r") for removal in closed.removals)
    assert not any(removal.premise_id.endswith(".read") for removal in closed.removals)
