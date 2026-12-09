"""Tests for uroboros/reading_types.py and uroboros/reading_closure.py: the candidates, premises and closed sites of a
reading, and their closure (docs/BUILD_SPEC.md, Phase 2L, unit 3). The rows are the unit's tables: candidates a, b, c
with origins {"generated"} unless stated, and a premise S(kills) that is strict and removes the named candidates."""

from itertools import permutations

import pytest

from uroboros import histories
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.reading_closure import close, origin_status, status_of
from uroboros.reading_types import (
    DETERMINISTIC_ORIGINS,
    KINDS,
    ORIGINS,
    STATUS_OF_KIND,
    Candidate,
    Premise,
    Snapshot,
    candidate_key,
    candidate_size,
)
from uroboros.scope import Scope, Unit
from uroboros.terms import AtEvent, Lit, Op, Role

SNAP = Snapshot(brief=None, examples=(), known=(), ceiling=0)
GENERATED = frozenset({"generated"})


def _obl(tag: str) -> Obligation:
    return Obligation(id=f"ob-{tag}", sign="required", body=Lit(tag), scope=Scope(Unit("method", ("C", "f"))),
                      status="known", provenance=Provenance("brief", (0, 1)))


def _cand(cid: str, origins: frozenset[str] = GENERATED) -> Candidate:
    ob = _obl(cid)
    return Candidate(id=cid, obligation=ob, origins=origins, key=candidate_key(ob), size=candidate_size(ob))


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


def _proposal(kills, pid: str, **kw) -> Premise:
    return _removes(kills, pid, source="clauses", kind="proposal", **kw)


def _abc() -> tuple[Candidate, ...]:
    return (_cand("a"), _cand("b"), _cand("c"))


# --- the types ----------------------------------------------------------------------------------------------------

def test_the_origins_and_kinds_are_the_unit_s_tuples():
    assert ORIGINS == ("read", "generated", "ring", "clauses", "formula", "gse", "doubt")
    assert DETERMINISTIC_ORIGINS == ("read", "generated", "ring")
    assert KINDS == ("strict", "default", "proposal")
    assert STATUS_OF_KIND == {"strict": "known", "default": "interpolated", "proposal": "proposed"}


def test_a_premise_of_kind_sure_is_refused():
    with pytest.raises(ValueError):
        _removes(["a"], "p", kind="sure")


def test_a_candidate_with_no_origin_is_refused():
    ob = _obl("a")
    with pytest.raises(ValueError):
        Candidate(id="a", obligation=ob, origins=frozenset(), key=candidate_key(ob), size=candidate_size(ob))


def test_a_none_candidate_with_a_non_empty_key_is_refused():
    with pytest.raises(ValueError):
        Candidate(id="c0", obligation=None, origins=GENERATED, key="x", size=0)


def test_the_none_candidate_has_the_empty_key_and_size_zero():
    none = Candidate(id="c0", obligation=None, origins=frozenset({"read"}), key="", size=0)
    assert (none.key, none.size) == ("", 0)


# --- L-S2: the key and the size -----------------------------------------------------------------------------------

_PANTRY_BODY = Op("eq", (AtEvent("q", "after"), Op("put", (AtEvent("q", "before"), Role("name", "str"),
                                                           Role("amount", "int")))))


def test_the_size_of_the_pantry_body_is_six():
    ob = Obligation(id="p", sign="required", body=_PANTRY_BODY, scope=Scope(Unit("method", ("Pantry", "add"))),
                    status="known", provenance=Provenance("brief", (0, 10)))
    assert candidate_size(ob) == 6


def test_the_key_of_the_pantry_body_is_the_rendered_text():
    ob = Obligation(id="p", sign="required", body=_PANTRY_BODY, scope=Scope(Unit("method", ("Pantry", "add"))),
                    status="known", provenance=Provenance("brief", (0, 10)))
    assert candidate_key(ob) == "required|True|(q@after == put(q@before, name, amount))"


def _history() -> HistoryObligation:
    calls = (
        histories.Call("e1", None, "MinStack", (), (), "s"),
        histories.Call("e2", "s", "push", (Lit(5),)),
        histories.Call("e3", "s", "pop"),
    )
    expects = (histories.Expect("e3", "raise", exception="IndexError"),)
    return HistoryObligation(id="h", sign="required", history=histories.History(calls, expects), params=(),
                             grounding=(), scope=Scope(Unit("method", ("Stack", "push"))), status="known",
                             provenance=Provenance("brief", (0, 10)))


def test_the_key_of_a_history_candidate_is_its_calls_and_expectations():
    assert candidate_key(_history()) == \
        "required|e1: s = MinStack(); e2: s.push(5); e3: s.pop()|e3 raises IndexError"


def test_the_size_of_a_history_candidate_is_four():
    assert candidate_size(_history()) == 4


def test_the_size_of_a_none_candidate_is_zero_and_its_key_is_empty():
    assert candidate_size(None) == 0
    assert candidate_key(None) == ""


# --- the closure: the strict level --------------------------------------------------------------------------------

def test_two_strict_premises_leave_the_survivor_known():
    closed = close("s1", _abc(), (_strict(["b"], "p1"), _strict(["c"], "p2")), SNAP)
    assert closed.survivors == ("a",)
    assert status_of("a", closed) == "known"
    assert [(r.candidate_id, r.premise_id, r.kind, r.cause) for r in closed.removals] == [
        ("b", "p1", "strict", "p1 removes b"), ("c", "p2", "strict", "p2 removes c")]


def test_strict_premises_that_remove_all_leave_none_and_record_every_removal():
    closed = close("s1", _abc(), (_strict(["a", "b", "c"], "p1"), _strict(["a"], "p2")), SNAP)
    assert closed.survivors == ()
    assert closed.statuses == ()
    assert sorted((r.candidate_id, r.premise_id) for r in closed.removals) == [
        ("a", "p1"), ("a", "p2"), ("b", "p1"), ("c", "p1")]


# --- the default level --------------------------------------------------------------------------------------------

def test_a_default_that_leaves_one_survivor_narrows_it_to_interpolated():
    closed = close("s1", _abc(), (_strict(["b"], "p1"), _default(["c"], "p2")), SNAP)
    assert closed.survivors == ("a",)
    assert status_of("a", closed) == "interpolated"
    removed = [(r.candidate_id, r.kind) for r in closed.removals]
    assert ("c", "default") in removed


def test_a_default_that_removes_b_beside_a_strict_c_leaves_a_and_records_the_removal():
    closed = close("s1", _abc(), (_strict(["c"], "p1"), _default(["b"], "d1")), SNAP)
    assert closed.survivors == ("a",)
    assert status_of("a", closed) == "interpolated"
    assert [(r.candidate_id, r.premise_id, r.kind) for r in closed.removals] == [
        ("c", "p1", "strict"), ("b", "d1", "default")]


def test_a_default_that_would_leave_none_is_suspended_with_its_removals_held_in_withheld():
    closed = close("s1", _abc(), (_strict(["c"], "p1"), _default(["a", "b", "c"], "d1")), SNAP)
    assert closed.survivors == ("a", "b")
    assert closed.suspended == ("d1",)
    assert all(r.kind != "default" for r in closed.removals)
    assert [(r.candidate_id, r.premise_id, r.kind, r.cause) for r in closed.withheld] == [
        ("a", "d1", "default", "d1 removes a"), ("b", "d1", "default", "d1 removes b")]


def test_two_defaults_that_together_would_leave_none_are_both_suspended():
    closed = close("s1", _abc(), (_strict(["c"], "p1"), _default(["a"], "d1"), _default(["b"], "d2")), SNAP)
    assert closed.survivors == ("a", "b")
    assert closed.suspended == ("d1", "d2")
    assert closed.strict_survivors == ("a", "b")


def test_a_default_that_leaves_two_or_more_does_not_narrow_and_is_held_in_withheld():
    closed = close("s1", _abc(), (_default(["b"], "d1"),), SNAP)
    assert closed.survivors == ("a", "b", "c")
    assert all(status_of(sid, closed) == "known" for sid in closed.survivors)
    assert closed.removals == ()
    assert [(r.candidate_id, r.premise_id, r.kind) for r in closed.withheld] == [("b", "d1", "default")]
    assert closed.suspended == ()


# --- duplicates ---------------------------------------------------------------------------------------------------

def test_premises_of_one_source_and_identity_count_once():
    closed = close("s1", _abc(), (_strict(["b"], "p1", identity="same"), _strict(["b"], "p2", identity="same")), SNAP)
    assert [(r.candidate_id, r.premise_id) for r in closed.removals] == [("b", "p1")]
    assert closed.duplicates == ("p2",)


def test_premises_of_one_source_with_different_identities_both_count():
    closed = close("s1", _abc(), (_strict(["b"], "p1", identity="x"), _strict(["b"], "p2", identity="y")), SNAP)
    assert [(r.candidate_id, r.premise_id) for r in closed.removals] == [("b", "p1"), ("b", "p2")]
    assert closed.duplicates == ()


# --- proposals -----------------------------------------------------------------------------------------------------

def test_a_proposal_never_removes_and_is_shown_as_an_alternative():
    closed = close("s1", _abc(), (_proposal(["b"], "q1"),), SNAP)
    assert closed.survivors == ("a", "b", "c")
    assert closed.removals == ()
    assert len(closed.alternatives) == 1
    assert closed.alternatives[0].premise_id == "q1"
    assert closed.alternatives[0].survivors == ("a", "c")


# --- origins and statuses -----------------------------------------------------------------------------------------

def test_a_lone_clauses_candidate_is_proposed_never_known():
    closed = close("s1", (_cand("it", frozenset({"clauses"})),), (), SNAP)
    assert closed.survivors == ("it",)
    assert status_of("it", closed) == "proposed"


def test_the_origin_caps_a_clauses_candidate_that_strict_premises_leave_alone():
    closed = close("s1", (_cand("it", frozenset({"clauses"})), _cand("a")), (_strict(["a"], "p1"),), SNAP)
    assert closed.survivors == ("it",)
    assert status_of("it", closed) == "proposed"


def test_a_clauses_and_generated_candidate_alone_is_known():
    closed = close("s1", (_cand("it", frozenset({"clauses", "generated"})),), (), SNAP)
    assert status_of("it", closed) == "known"


def test_an_answer_that_affirms_a_clauses_candidate_makes_it_known():
    answer = _strict(["a"], "ans", source="answer", affirms=("it",))
    closed = close("s1", (_cand("it", frozenset({"clauses"})), _cand("a")), (answer,), SNAP)
    assert closed.survivors == ("it",)
    assert closed.affirmed == ("it",)
    assert status_of("it", closed) == "known"


def test_origin_status_reads_the_origins_and_the_answer_flag():
    assert origin_status(_cand("x", frozenset({"ring"}))) == "known"
    assert origin_status(_cand("x", frozenset({"gse"}))) == "proposed"
    assert origin_status(_cand("x", frozenset({"gse"})), affirmed_by_answer=True) == "known"


def test_status_of_names_a_survivor_only():
    closed = close("s1", _abc(), (_strict(["b", "c"], "p1"),), SNAP)
    with pytest.raises(ValueError):
        status_of("b", closed)


# --- errors and order ---------------------------------------------------------------------------------------------

def test_two_candidates_with_one_id_are_refused():
    with pytest.raises(ValueError):
        close("s1", (_cand("a"), _cand("a")), (), SNAP)


def test_a_premise_test_that_raises_propagates():
    def boom(candidate, snapshot):
        raise ValueError("boom")

    bad = Premise(id="p1", source="reader", kind="strict", identity="p1", test=boom)
    with pytest.raises(ValueError, match="boom"):
        close("s1", _abc(), (bad,), SNAP)


def _six_premises() -> tuple[Premise, ...]:
    return (_strict(["c"], "p1"), _strict(["d"], "p2"), _default(["a"], "p3"), _default(["b"], "p4"),
            _default(["a", "b"], "p5"), _proposal(["a"], "p6"))


def _four() -> tuple[Candidate, ...]:
    return (_cand("a"), _cand("b"), _cand("c"), _cand("d"))


def test_six_premises_over_four_candidates_give_one_closed_site_in_every_ordering():
    baseline = close("s1", _four(), _six_premises(), SNAP)
    for order in permutations(_six_premises()):
        assert close("s1", _four(), order, SNAP) == baseline


def test_shuffled_candidates_give_the_same_closed_site():
    baseline = close("s1", _four(), _six_premises(), SNAP)
    assert close("s1", tuple(reversed(_four())), _six_premises(), SNAP) == baseline
