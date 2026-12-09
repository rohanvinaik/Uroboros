"""Tests for uroboros/reading_proposals.py (docs/BUILD_SPEC.md, Phase 2L, unit 9): the 4B's clauses, its formula proposal and GSE
enter a site's neighborhood as candidates with origins and a rank, never as premises and never with a status of their own. The
sentences are read with the real reader, the seed lexicon and all three registers. The clause readings are made with the
registers named (as unit 7's neighborhoods are): read_clauses reads the default registers, which do not hold the words
"stores" or "under". GSE gives propositions and no producer maps them to obligations, so from_gse gives () for every result
(the lead's decision, 2026-12-09)."""

import ast
import dataclasses
from pathlib import Path

import pytest

from uroboros import checker, codes, gse_code, gse_reader, obligations
from uroboros.brief import read_brief
from uroboros.gse_code_lexicon import seed
from uroboros.gse_code_tokens import frame_for
from uroboros.obligations import Obligation
from uroboros.proposal_expr import render_term
from uroboros.reading_closure import close, status_of
from uroboros.reading_endings import ending_name, ending_of
from uroboros.reading_neighborhood import Neighborhood, neighborhood, sites
from uroboros.reading_premises import answer_premise
from uroboros.reading_proposals import SOURCES, from_clauses, from_formula, from_gse, rank_of, with_proposals
from uroboros.reading_types import Candidate, Premise, Snapshot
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


def band(n: int, cap: int) -> int:
    ...


def f(x: int, y: int) -> int:
    ...
'''
P1 = "add stores the amount under the item name."
CLAUSE = "add stores the amount under the name"
REGISTERS = ("first", "second", "third")
LEXICON = seed()
CEILING = 100000
NAME = Role("name", "str")
AMOUNT = Role("amount", "int")
TRUE = Lit(True)


def _eq(role, term):
    return Op("eq", (AtEvent(role, "after"), term))


def _put(role, key, value):
    return _eq(role, Op("put", (AtEvent(role, "before"), key, value)))


P1_KEY = "required|True|" + render_term(_put("quantities", NAME, AMOUNT))


def _p1():
    """The brief, its span, the P1 site and the P1 neighborhood (13 candidates, NONE first)."""
    brief = read_brief(P1, "m", PANTRY)
    span = brief.spans[0]
    reading = gse_code.read_span(brief, span, LEXICON, registers=REGISTERS)
    site = sites(brief, span, reading, LEXICON, REGISTERS)[0]
    return brief, span, site, neighborhood(site, brief, LEXICON, CEILING)


def _candidate(hood: Neighborhood, key: str) -> Candidate:
    found = [c for c in hood.candidates if c.key == key]
    assert len(found) == 1
    return found[0]


def _clause_reading(brief, span, text=CLAUSE):
    """The reading of one clause by the deterministic reader, with all three registers named."""
    chosen = gse_code.chosen_callable(brief, span, LEXICON, REGISTERS)
    assert chosen is not None
    frame = frame_for(brief, chosen.path, REGISTERS)
    return gse_code.read(text, frame, LEXICON, span=(span.start, span.end), id_prefix=span.id, number_from=1)


def _p1_obligation(hood: Neighborhood) -> Obligation:
    obligation = _candidate(hood, P1_KEY).obligation
    assert isinstance(obligation, Obligation)
    return obligation


def _checked(obligation, code="admitted"):
    return checker.Checked(code, obligation if code == "admitted" else None, "" if code == "admitted" else "refused")


def _snapshot():
    return Snapshot(brief=None, examples=(), known=(), ceiling=CEILING)


# The sources and the rank.

def test_sources_are_the_three_proposal_sources():
    assert SOURCES == ("clauses", "formula", "gse")


def test_a_clause_restating_p1_is_a_candidate_with_the_p1_key_and_clauses_origin():
    brief, span, site, hood = _p1()
    proposed = from_clauses(_clause_reading(brief, span), site, brief)
    assert len(proposed) == 1
    assert proposed[0].key == P1_KEY
    assert proposed[0].origins == frozenset({"clauses"})


def test_the_clause_merges_into_p1_with_origins_generated_and_clauses_and_rank_one():
    brief, span, site, hood = _p1()
    merged = with_proposals(hood, from_clauses(_clause_reading(brief, span), site, brief))
    found = _candidate(merged, P1_KEY)
    assert found.origins == frozenset({"generated", "clauses"})
    assert rank_of(found) == 1
    assert len(merged.candidates) == len(hood.candidates)


def test_the_same_candidate_from_the_formula_too_gives_origins_of_three_and_rank_two():
    brief, span, site, hood = _p1()
    p1_obligation = _p1_obligation(hood)
    proposals = from_clauses(_clause_reading(brief, span), site, brief) + from_formula(
        (_checked(p1_obligation),), site, brief)
    merged = with_proposals(hood, proposals)
    found = _candidate(merged, P1_KEY)
    assert found.origins == frozenset({"generated", "clauses", "formula"})
    assert rank_of(found) == 2


def test_two_clause_readings_of_one_key_count_once_in_the_rank():
    brief, span, site, hood = _p1()
    reading = _clause_reading(brief, span)
    merged = with_proposals(hood, from_clauses(reading, site, brief) + from_clauses(reading, site, brief))
    found = _candidate(merged, P1_KEY)
    assert found.origins == frozenset({"generated", "clauses"})
    assert rank_of(found) == 1


@pytest.mark.parametrize("code", ["syntax", "undeclared_call", "unsupported_form", "unlifted", "type_mismatch"])
def test_a_formula_entry_refused_by_the_checker_adds_no_candidate(code):
    _brief, _span, site, hood = _p1()
    assert code in codes.codes_of("checker")
    assert from_formula((_checked(None, code),), site, _brief) == ()


def test_an_admitted_formula_entry_is_a_candidate_with_formula_origin():
    brief, span, site, hood = _p1()
    p1_obligation = _p1_obligation(hood)
    (proposed,) = from_formula((_checked(p1_obligation),), site, brief)
    assert proposed.key == P1_KEY and proposed.origins == frozenset({"formula"})
    assert isinstance(proposed.obligation, Obligation)


def test_a_clause_reading_with_no_obligations_gives_no_candidate():
    brief, span, site, _hood = _p1()
    refused = _clause_reading(brief, span, "add stores the amount under the name is wrong")
    assert refused.code == "refused" and refused.obligations == ()
    assert from_clauses(refused, site, brief) == ()


def test_rank_counts_the_distinct_proposal_sources_only():
    brief, span, site, hood = _p1()
    generated = _candidate(hood, P1_KEY)
    assert rank_of(generated) == 0
    both = dataclasses.replace(generated, origins=frozenset({"gse", "clauses", "generated"}))
    assert rank_of(both) == 2


def test_ids_follow_key_order_with_none_first_after_proposals():
    brief, span, site, hood = _p1()
    proposed = from_formula((_checked(_absent_obligation(hood)),), site, brief)
    merged = with_proposals(hood, proposed)
    first, rest = merged.candidates[0], merged.candidates[1:]
    assert first.id == f"{site.id}.c0" and first.obligation is None
    assert [c.key for c in rest] == sorted(c.key for c in rest)
    assert [c.id for c in rest] == [f"{site.id}.c{j}" for j in range(1, len(rest) + 1)]


def _absent_obligation(hood: Neighborhood) -> Obligation:
    """An obligation whose key is not among the P1 neighborhood's: the same obligation with the body True."""
    base = _p1_obligation(hood)
    return dataclasses.replace(base, body=Lit(True))


# A clause or a formula entry that is absent from the neighborhood is added, and is proposed.

def test_an_absent_clause_is_added_with_clauses_origin_and_is_proposed_in_a_closed_site():
    brief, span, site, hood = _p1()
    base = _p1_obligation(hood)
    absent = dataclasses.replace(base, body=Lit(True))
    reading = gse_code.Reading("read", (absent,), (), (), (), {})
    merged = with_proposals(hood, from_clauses(reading, site, brief))
    added = _candidate(merged, "required|True|True")
    assert added.origins == frozenset({"clauses"})
    closed = close(site.id, merged.candidates, (), _snapshot())
    assert status_of(added.id, closed) == "proposed"


# The guard: the 4B's candidate is never known by itself.

def _two_survivors(hood: Neighborhood, site, brief):
    """The candidates (no NONE) of a neighborhood of the generated P1 candidate g and a formula candidate f, with no premise."""
    base = _candidate(hood, P1_KEY)
    small = Neighborhood(site, (hood.candidates[0], base), False, "")
    merged = with_proposals(small, from_formula((_checked(_absent_obligation(hood)),), site, brief))
    return tuple(c for c in merged.candidates if c.obligation is not None)


def _ordered(candidates):
    return sorted(candidates, key=lambda c: (c.key, c.id))


def test_guard_generated_g_and_formula_f_with_no_premise_end_ask_never_resolved():
    brief, span, site, hood = _p1()
    candidates = _two_survivors(hood, site, brief)
    closed = close(site.id, candidates, (), _snapshot())
    assert len(closed.survivors) == 2
    later = _ordered(candidates)[1]
    ending = ending_of(closed, {later.id: "separating"}, False)
    assert ending.code == "ask" and ending_name(ending.code) == "ask"


def test_guard_strict_removal_of_g_leaves_f_proposed_only_and_the_persons_yes_makes_it_known():
    brief, span, site, hood = _p1()
    candidates = _two_survivors(hood, site, brief)
    g = next(c for c in candidates if c.key == P1_KEY)
    f = next(c for c in candidates if c.origins == frozenset({"formula"}))
    removes_g = Premise(id=f"{site.id}.s1", source="read", kind="strict", identity="remove g",
                        test=lambda c, s: "the reading rules g out" if c.id == g.id else None)
    closed = close(site.id, candidates, (removes_g,), _snapshot())
    assert closed.survivors == (f.id,)
    alone = ending_of(closed, {}, False)
    assert alone.code == "proposed_only" and ending_name(alone.code) == "ask"
    assert status_of(f.id, closed) == "proposed"

    yes = answer_premise(site.id, 1, f.id, "person", yes=True)
    answered = close(site.id, candidates, (removes_g, yes), _snapshot())
    settled = ending_of(answered, {}, False)
    assert settled.code == "resolved" and settled.status == "known"
    assert status_of(f.id, answered) == "known"


# GSE: a proposal source with no producer yet, so every result gives nothing.

@pytest.mark.parametrize("result", [
    gse_reader.GseResult("structured", ({"kind": "Conditional", "commitment": "committed"},), "1 propositions read"),
    gse_reader.GseResult("partial", ({"kind": "Fact", "commitment": "asserted"},), "1 propositions read"),
    gse_reader.GseResult("unread", (), "GSE read no propositions"),
])
def test_from_gse_gives_no_candidates_for_any_result(result):
    brief, span, site, hood = _p1()
    assert from_gse(result, site, brief) == ()


# The module's imports: a clause's reading yields candidates and never rulings.

def test_the_module_does_not_import_reading_rulings():
    path = Path(__file__).resolve().parent.parent / "uroboros" / "reading_proposals.py"
    tree = ast.parse(path.read_text(encoding="utf-8"))
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.add(node.module or "")
            imported.update(f"{node.module}.{alias.name}" for alias in node.names)
    assert not any("reading_rulings" in name for name in imported)
