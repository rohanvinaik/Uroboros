"""Tests for uroboros/reading_endings.py: the four endings of a closed site and their codes (docs/BUILD_SPEC.md, Phase 2L,
unit 4; design item 6). The rows are the unit's tables, built over closed sites from reading_closure.close: candidates
a, b, c (and NONE) with origins {"generated"} unless stated, and a premise S(kills) that is strict and removes the named
candidates. The verdicts are passed as the unit's `verdicts` mapping (reading_ask computes them in unit 11)."""

import pytest

from uroboros.obligations import Obligation, Provenance
from uroboros.reading_closure import close
from uroboros.reading_endings import ENDINGS, Ending, ending_name, ending_of
from uroboros.reading_types import Candidate, Premise, Snapshot, candidate_key, candidate_size
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit

SNAP = Snapshot(brief=None, examples=(), known=(), ceiling=0)
GENERATED = frozenset({"generated"})
CLAUSES = frozenset({"clauses"})


def _obl(tag: str) -> Obligation:
    return Obligation(id=f"ob-{tag}", sign="required", body=Lit(tag), scope=Scope(Unit("method", ("C", "f"))),
                      status="known", provenance=Provenance("brief", (0, 1)))


def _cand(cid: str, origins: frozenset[str] = GENERATED) -> Candidate:
    ob = _obl(cid)
    return Candidate(id=cid, obligation=ob, origins=origins, key=candidate_key(ob), size=candidate_size(ob))


def _none(cid: str = "a0", origins: frozenset[str] = GENERATED) -> Candidate:
    return Candidate(id=cid, obligation=None, origins=origins, key="", size=0)


def _removes(kills, pid: str, source: str = "reader", kind: str = "strict", identity: object = None,
             affirms: tuple[str, ...] = ()) -> Premise:
    """A premise that removes the named candidates, each with the cause 'pid removes <id>'."""
    kills = frozenset(kills)

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        return f"{pid} removes {candidate.id}" if candidate.id in kills else None

    return Premise(id=pid, source=source, kind=kind, identity=pid if identity is None else identity, test=test,
                   affirms=affirms)


def _strict(kills, pid: str, **kw) -> Premise:
    return _removes(kills, pid, kind="strict", **kw)


def _default(kills, pid: str, **kw) -> Premise:
    return _removes(kills, pid, kind="default", **kw)


def _close(candidates, premises):
    return close("site", candidates, premises, SNAP)


def _first(closed) -> str:
    """The survivor of the lowest key, ties by id (L-S11)."""
    by_id = {c.id: c for c in closed.candidates}
    return min(closed.survivors, key=lambda sid: (by_id[sid].key, sid))


# --- the codes and the names ----------------------------------------------------------------------------------------

def test_the_four_endings_are_the_unit_s_tuple():
    assert ENDINGS == ("resolved", "ask", "certified_none", "abstain")


def test_ending_name_maps_each_closure_code_to_its_ending():
    assert ending_name("resolved") == "resolved"
    assert ending_name("ask") == "ask"
    assert ending_name("proposed_only") == "ask"
    assert ending_name("certified_none") == "certified_none"
    assert ending_name("abstain") == "abstain"
    assert ending_name("silent") == "abstain"
    assert ending_name("bounded") == "abstain"


def test_ending_name_of_a_code_that_is_not_a_closure_code_is_refused():
    with pytest.raises(ValueError):
        ending_name("known")


def test_an_ending_carries_a_closure_code_only():
    assert Ending(code="silent", survivors=(), status=None, detail="").code == "silent"
    with pytest.raises(ValueError):
        Ending(code="known", survivors=(), status=None, detail="")


# --- rule 1 and rule 2: no survivor, and bounded ----------------------------------------------------------------------

def test_no_survivor_with_two_removals_is_certified_none_with_both_causes():
    closed = _close((_cand("a"), _cand("b"), _cand("c")),
                    (_strict(["a"], "p1"), _strict(["b", "c"], "p2")))
    ending = ending_of(closed, {}, False)
    assert ending.code == "certified_none"
    assert ending.survivors == ()
    assert ending.status is None
    assert ending.detail == ("removed: a by p1: p1 removes a; b by p2: p2 removes b; c by p2: p2 removes c")


def test_no_survivor_and_bounded_is_still_certified_none():
    closed = _close((_cand("a"), _cand("b")), (_strict(["a", "b"], "p1"),))
    assert ending_of(closed, {}, True).code == "certified_none"


def test_bounded_keeps_the_survivors_with_an_empty_detail():
    closed = _close((_cand("a"), _cand("b")), ())
    ending = ending_of(closed, {"b": "bounded"}, True)
    assert ending.code == "bounded"
    assert ending.survivors == ("a", "b")
    assert ending.status is None
    assert ending.detail == ""


# --- rule 4: one collapsed survivor -----------------------------------------------------------------------------------

def test_one_generated_survivor_with_rivals_struck_by_strict_premises_is_resolved_known():
    closed = _close((_cand("a"), _cand("b"), _cand("c")), (_strict(["b"], "p1"), _strict(["c"], "p2")))
    ending = ending_of(closed, {}, False)
    assert (ending.code, ending.survivors, ending.status) == ("resolved", ("a",), "known")


def test_one_survivor_left_by_a_default_with_the_strict_level_leaving_two_is_an_ask_on_the_strict_survivors():
    closed = _close((_cand("a"), _cand("b"), _cand("c")), (_strict(["b"], "p1"), _default(["c"], "d1")))
    assert closed.survivors == ("a",)
    assert closed.strict_survivors == ("a", "c")
    ending = ending_of(closed, {}, False)
    assert ending.code == "ask"
    assert ending.survivors == ("a", "c")
    assert ending.status is None
    assert ending.detail == "rests on default d1"


def test_one_survivor_left_by_a_default_with_the_strict_level_leaving_four_is_an_ask_on_the_four():
    closed = _close((_cand("a"), _cand("b"), _cand("c"), _cand("d")), (_default(["b", "c", "d"], "d1"),))
    assert closed.survivors == ("a",)
    assert closed.strict_survivors == ("a", "b", "c", "d")
    ending = ending_of(closed, {}, False)
    assert ending.code == "ask"
    assert ending.survivors == ("a", "b", "c", "d")
    assert ending.status is None
    assert ending.detail == "rests on default d1"


def test_one_survivor_with_origins_clauses_and_generated_is_resolved_known():
    mixed = frozenset({"clauses", "generated"})
    closed = _close((_cand("a", mixed), _cand("b"), _cand("c")), (_strict(["b", "c"], "p1"),))
    ending = ending_of(closed, {}, False)
    assert (ending.code, ending.survivors, ending.status) == ("resolved", ("a",), "known")


def test_one_survivor_only_the_4b_proposed_is_proposed_only():
    closed = _close((_cand("a", CLAUSES), _cand("b"), _cand("c")), (_strict(["b", "c"], "p1"),))
    ending = ending_of(closed, {}, False)
    assert (ending.code, ending.survivors, ending.status) == ("proposed_only", ("a",), None)
    assert ending.detail == "stated by the 4B only; origins clauses"


def test_the_same_proposed_survivor_affirmed_by_an_answer_is_resolved_known():
    answer = _removes([], "ans", source="answer", kind="strict", affirms=("a",))
    closed = _close((_cand("a", CLAUSES), _cand("b"), _cand("c")), (_strict(["b", "c"], "p1"), answer))
    ending = ending_of(closed, {}, False)
    assert (ending.code, ending.survivors, ending.status) == ("resolved", ("a",), "known")


def test_a_lone_none_nothing_affirms_is_silent():
    closed = _close((_none(), _cand("b")), (_strict(["b"], "p1"),))
    ending = ending_of(closed, {}, False)
    assert (ending.code, ending.survivors, ending.status) == ("silent", ("a0",), None)


def test_a_lone_none_affirmed_by_a_premise_is_resolved_known():
    affirm = _removes([], "p2", affirms=("a0",))
    closed = _close((_none(), _cand("b")), (_strict(["b"], "p1"), affirm))
    ending = ending_of(closed, {}, False)
    assert (ending.code, ending.survivors, ending.status) == ("resolved", ("a0",), "known")


# --- rule 5: two or more collapsed survivors --------------------------------------------------------------------------

def test_two_survivors_a_probe_separates_is_an_ask_with_both_survivors():
    closed = _close((_cand("a"), _cand("b")), ())
    ending = ending_of(closed, {"b": "separating"}, False)
    assert (ending.code, ending.survivors, ending.status, ending.detail) == ("ask", ("a", "b"), None, "")


def test_two_survivors_that_agree_resolve_on_the_first_and_name_the_equivalent_one():
    closed = _close((_cand("a"), _cand("b")), ())
    ending = ending_of(closed, {"b": "agreeing"}, False)
    assert (ending.code, ending.survivors, ending.status) == ("resolved", ("a",), "known")
    assert ending.detail == "b equivalent to a"


def test_two_survivors_no_probe_separates_is_abstain_with_no_separator():
    closed = _close((_cand("a"), _cand("b")), ())
    ending = ending_of(closed, {"b": "no_probe"}, False)
    assert (ending.code, ending.survivors, ending.detail) == ("abstain", ("a", "b"), "no_separator")


def test_two_survivors_one_bounded_is_bounded():
    closed = _close((_cand("a"), _cand("b")), ())
    assert ending_of(closed, {"b": "bounded"}, False).code == "bounded"


def test_three_survivors_one_agreeing_and_one_separating_is_an_ask_with_the_two_that_remain():
    closed = _close((_cand("a"), _cand("b"), _cand("c")), ())
    ending = ending_of(closed, {"b": "agreeing", "c": "separating"}, False)
    assert ending.code == "ask"
    assert ending.survivors == ("a", "c")
    assert ending.detail == "b equivalent to a"


def test_bounded_with_two_survivors_is_bounded_whatever_the_verdicts():
    closed = _close((_cand("a"), _cand("b")), ())
    assert ending_of(closed, {"b": "separating"}, True).code == "bounded"


# --- rule 0: the verdict mapping is checked first ---------------------------------------------------------------------

def test_a_verdict_naming_an_id_that_is_not_a_survivor_is_refused():
    closed = _close((_cand("a"), _cand("b")), ())
    with pytest.raises(ValueError):
        ending_of(closed, {"z": "separating"}, False)


def test_a_verdict_naming_the_first_survivor_is_refused():
    closed = _close((_cand("a"), _cand("b")), ())
    first = _first(closed)
    with pytest.raises(ValueError):
        ending_of(closed, {first: "separating"}, False)


def test_a_verdict_mapping_that_leaves_a_survivor_out_is_refused():
    closed = _close((_cand("a"), _cand("b"), _cand("c")), ())
    with pytest.raises(ValueError):
        ending_of(closed, {"c": "agreeing"}, False)


def test_verdicts_with_fewer_than_two_survivors_must_be_empty():
    single = _close((_cand("a"), _cand("b")), (_strict(["b"], "p1"),))
    with pytest.raises(ValueError):
        ending_of(single, {"b": "separating"}, False)
    pair = _close((_cand("a"), _cand("b")), ())
    with pytest.raises(ValueError):
        ending_of(pair, {}, False)


def test_a_verdict_code_outside_the_four_is_refused():
    closed = _close((_cand("a"), _cand("b")), ())
    with pytest.raises(ValueError):
        ending_of(closed, {"b": "maybe"}, False)


def test_the_first_survivor_is_the_lowest_key_not_the_lowest_id():
    s10 = Candidate(id="s1.c10", obligation=_obl("x"), origins=GENERATED, key="required|True|x", size=1)
    s2 = Candidate(id="s1.c2", obligation=_obl("y"), origins=GENERATED, key="proposed|True|y", size=1)
    closed = _close((s10, s2), ())
    assert _first(closed) == "s1.c2"
    ending = ending_of(closed, {"s1.c10": "separating"}, False)
    assert ending.code == "ask"
    assert ending.survivors == ("s1.c10", "s1.c2")
    with pytest.raises(ValueError):
        ending_of(closed, {"s1.c2": "separating"}, False)


# --- the withheld defaults named in an ask (the lead's decision, 2026-12-09) --------------------------------------------

def test_an_ask_names_the_withheld_default_it_ranks_past():
    # S(c) leaves a, b, d; the default removing b alone leaves a and d (two), so it is withheld, not removed.
    closed = _close((_cand("a"), _cand("b"), _cand("c"), _cand("d")), (_strict(["c"], "p1"), _default(["b"], "d1")))
    assert closed.survivors == ("a", "b", "d")
    assert [r.candidate_id for r in closed.removals] == ["c"]
    assert all(r.premise_id != "d1" for r in closed.removals)
    assert [r.premise_id for r in closed.withheld] == ["d1"]
    verdicts = {sid: "separating" for sid in closed.survivors if sid != _first(closed)}
    ending = ending_of(closed, verdicts, False)
    assert ending.code == "ask"
    assert ending.survivors == ("a", "b", "d")
    assert ending.detail == "withheld defaults: d1"


def test_an_ask_with_no_withheld_default_names_none():
    closed = _close((_cand("a"), _cand("b"), _cand("c")), (_strict(["c"], "p1"),))
    verdicts = {sid: "separating" for sid in closed.survivors if sid != _first(closed)}
    assert ending_of(closed, verdicts, False).detail == ""
