"""Tests for uroboros/reading_conflict.py (docs/BUILD_SPEC.md, Phase 2L, unit 12): a certified nothing and the collision
repair. The frames are the Phase 2L tables' Ledger with S1 and C1 known, the sentences L1 and L2 and the crossing example;
the history rows use the Phase 2M Store."""

import dataclasses
from typing import cast

import pytest

import state_fixtures as f
from uroboros import (
    example_check,
    example_compiler,
    gse_code,
    op_repair,
    partition,
    questions,
    resolvers,
    rival_state,
    rivals,
    separators,
)
from uroboros.brief import read_brief
from uroboros.gse_code_lexicon import seed
from uroboros.obligations import HistoryObligation
from uroboros.reading_closure import close
from uroboros.reading_conflict import ROUTES, Conflict, conflict_of
from uroboros.reading_endings import ending_of
from uroboros.reading_neighborhood import neighborhood, resolve_obligation, sites
from uroboros.reading_premises import example_premise, sort_premise
from uroboros.reading_rulings import rulings_of_tokens
from uroboros.reading_types import Candidate, Premise, Snapshot, candidate_key, candidate_size
from uroboros.terms import Lit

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
REGISTERS = ("first", "second", "third")
LEXICON = seed()
CEILING = 100000
CROSSING = "\n>>> l = Ledger()\n>>> l.add('a', 'b', 3)\n>>> l.add('b', 'a', 1)\n>>> l.count('a')\n3\n"
L1 = "add stores the amount under the item key."
L2 = "add stores the amount under the item label."


def _known():
    import test_reading_ask
    return test_reading_ask._known()


class Site:
    """A real site of the tables, closed twice: with the rulings and sorts only, and with the crossing example too."""

    def __init__(self, sentence):
        self.brief = read_brief(sentence + "\n" + CROSSING, "m", LEDGER)
        self.span = self.brief.spans[0]
        reading = gse_code.read_span(self.brief, self.span, LEXICON, registers=REGISTERS)
        (self.site,) = sites(self.brief, self.span, reading, LEXICON, REGISTERS)
        hood = neighborhood(self.site, self.brief, LEXICON, CEILING)
        compiled = example_compiler.compile_all(self.brief)
        self.examples = tuple(c.obligation for c in compiled if c.obligation is not None)
        assert self.site.frame is not None
        base = [*rulings_of_tokens(self.site.tokens, self.site.window, LEXICON, self.site.frame, self.site.id,
                                   self.site.condition), sort_premise(self.site.id)]
        snapshot = Snapshot(brief=self.brief, examples=self.examples, known=_known(), ceiling=CEILING)
        self.without = close(self.site.id, hood.candidates, base, snapshot)
        self.closed = close(self.site.id, hood.candidates,
                            base + [example_premise(e, self.site.id) for e in self.examples], snapshot)

    def admitted(self):
        (sid,) = self.without.survivors
        candidate = next(c for c in self.without.candidates if c.id == sid)
        return resolve_obligation(candidate, "known", "s1.1", self.span)


def _synthetic(ids, premises):
    candidates = tuple(Candidate(i, _ob(i), frozenset({"generated"}), candidate_key(_ob(i)), candidate_size(_ob(i)))
                       for i in ids)
    snapshot = Snapshot(brief=None, examples=(), known=(), ceiling=CEILING)
    return close("t1", candidates, premises, snapshot)


def _ob(oid):
    return f.store_ob(oid, "get", f.eq(f.RESULT, Lit(len(oid))))


def _premise(pid, source, kills, identity=None):
    def test(candidate, _snapshot):
        return f"{pid} removes {candidate.id}" if candidate.id in kills else None
    return Premise(pid, source, "strict", identity or pid, test)


A, B, C = "t1.c1", "t1.c2", "t1.c3"


# The tables' rows.

def test_l2_with_the_crossing_example_is_certified_none_and_a_collision_admitting_the_label_reading():
    s = Site(L2)
    assert ending_of(s.closed, {}, False).code == "certified_none"
    assert len(s.without.survivors) == 1
    (label,) = (c for c in s.without.candidates if c.id in s.without.survivors)
    assert "label" in label.key
    lifted = tuple(ob.id for ob in example_check.lift(s.examples, s.brief, _known() + (s.admitted(),), 300))
    assert lifted
    conflict = conflict_of(s.closed, s.without, lifted)
    assert (conflict.site_id, conflict.route, conflict.admitted) == (s.site.id, "collision", (label.id,))
    assert conflict.causes == s.closed.removals
    assert any(r.candidate_id == label.id and r.source == "example" for r in conflict.causes)


def test_the_run_s_partition_over_the_admitted_reading_and_the_lifted_example_asks_the_repair_question():
    s = Site(L2)
    known = _known() + (s.admitted(),)
    lifted = example_check.lift(s.examples, s.brief, known, 300)
    held = known + lifted
    generated = rivals.generate(held, s.brief)
    plan = separators.plan(held, generated, s.brief, 300)
    states = rival_state.states(plan, generated, held, separators.Unit("method", lifted[0].scope.unit.path))
    split = partition.partition(separators.outcomes_at(held, generated, s.brief, 300), plan, resolvers.resolve(states))
    assert split.collisions and {"C1", lifted[0].id} <= set(split.collisions[0].ids)
    repairs = op_repair.repair_rivals(held, split.collisions, s.brief, 300)
    asked = questions.repair_question(repairs[0], s.brief, held, 300)
    rival_ids = [rival for _letter, ids in asked.letters for rival in ids]
    assert f"yield_on_region:{lifted[0].id}:region/C1:2" in rival_ids, "the example yields is a rival"
    assert "yield_on_region:C1:region/C1:1" in rival_ids
    assert "allows no outcome for these calls" in questions.render(asked)


def test_l1_with_the_crossing_example_is_not_a_conflict_the_site_is_resolved_on_the_name_key():
    s = Site(L1)
    assert len(s.without.survivors) == 2
    ending = ending_of(s.closed, {}, False)
    assert (ending.code, ending.status) == ("resolved", "known")
    (sid,) = s.closed.survivors
    assert "name" in next(c for c in s.closed.candidates if c.id == sid).key
    with pytest.raises(ValueError):
        conflict_of(s.closed, s.without, ())


def test_strict_premises_that_remove_every_candidate_and_no_example_hand_the_conflict_back_naming_each_removal():
    closed = _synthetic([A, B, C], [_premise("p1", "sorts", {A, B}, "i1"), _premise("p2", "reader", {C}, "i2")])
    conflict = conflict_of(closed, closed, ())
    assert (conflict.route, conflict.admitted, conflict.causes) == ("hand_back", (), closed.removals)
    assert len(conflict.causes) == 3
    for removal in closed.removals:
        assert f"{removal.candidate_id} removed by {removal.premise_id}: {removal.cause}" in conflict.detail


def test_a_history_example_lifted_by_replay_over_a_default_is_a_collision_and_the_lifted_step_rests_on_the_default():
    text = "A store.\n\n>>> s = Store()\n>>> s.put('a', 1)\n>>> s.drop('a')\n>>> s.size()\n0\n"
    brief = dataclasses.replace(read_brief(text, "m", f.STORE_DECLARATIONS), abstract=(f.STORE_VALUE,))
    compiled = example_compiler.compile_all(brief)[0]
    example = cast(HistoryObligation, compiled.obligation)
    (lifted,) = example_check.lift((example,), brief, (f.C, f.P, f.S), 300)
    assert (lifted.status, lifted.provenance.authority) == ("interpolated", "brief")
    assert lifted.provenance.span == example.provenance.span
    closed = _synthetic([A, B], [_premise(f"t1.{example.id}", "example", {A}, f"example:{example.id}"),
                                 _premise("t1.r1", "reader", {B}, "r1")])
    without = _synthetic([A, B], [_premise("t1.r1", "reader", {B}, "r1")])
    conflict = conflict_of(closed, without, (lifted.id,))
    assert (conflict.route, conflict.admitted) == ("collision", (A,))


def test_a_history_example_whose_earlier_calls_no_premise_pins_is_handed_back_and_named():
    text = "A store.\n\n>>> s = Store()\n>>> s.put('a', 1)\n>>> s.get('a')\n1\n"
    brief = dataclasses.replace(read_brief(text, "m", f.STORE_DECLARATIONS), abstract=(f.STORE_VALUE,))
    example = cast(HistoryObligation, example_compiler.compile_all(brief)[0].obligation)
    assert example_check.lift((example,), brief, (), 300) == ()
    closed = _synthetic([A, B], [_premise(f"t1.{example.id}", "example", {A}, f"example:{example.id}"),
                                 _premise("t1.r1", "reader", {B}, "r1")])
    without = _synthetic([A, B], [_premise("t1.r1", "reader", {B}, "r1")])
    conflict = conflict_of(closed, without, ())
    assert conflict.route == "hand_back" and conflict.admitted == ()
    assert f"example {example.id} not lifted: its earlier calls are not pinned" in conflict.detail
    assert conflict.causes == closed.removals


def test_a_reading_only_closure_with_several_survivors_is_asked():
    closed = _synthetic([A, B, C], [_premise("t1.x1", "example", {A, B, C}, "example:x1")])
    without = _synthetic([A, B, C], [_premise("t1.r1", "reader", {C}, "r1")])
    conflict = conflict_of(closed, without, ("x1.e2",))
    assert (conflict.route, conflict.admitted, conflict.causes) == ("ask", (), closed.removals)


# The rules' edges: the order, and what lifted holds.

def test_the_routes_are_the_three_of_the_unit_and_a_conflict_is_frozen():
    assert ROUTES == ("collision", "ask", "hand_back")
    conflict = Conflict("t1", "ask", (), (), "")
    with pytest.raises(dataclasses.FrozenInstanceError):
        conflict.route = "collision"  # type: ignore[misc]


def test_a_closed_site_with_survivors_is_not_a_conflict():
    closed = _synthetic([A, B], [_premise("p1", "sorts", {B})])
    with pytest.raises(ValueError):
        conflict_of(closed, closed, ())


def test_no_survivor_without_the_examples_is_handed_back_though_an_example_removed_something():
    closed = _synthetic([A, B], [_premise("p1", "sorts", {A, B}), _premise("t1.x1", "example", {A}, "example:x1")])
    without = _synthetic([A, B], [_premise("p1", "sorts", {A, B})])
    conflict = conflict_of(closed, without, ("x1.e2",))
    assert conflict.route == "hand_back"
    assert "t1.c1 removed by p1" in conflict.detail and "t1.c2 removed by p1" in conflict.detail


def test_one_unlifted_example_among_lifted_ones_hands_the_conflict_back_naming_only_it():
    closed = _synthetic([A, B], [_premise("t1.x1", "example", {A}, "example:x1"),
                                 _premise("t1.x2", "example", {A}, "example:x2"),
                                 _premise("t1.r1", "reader", {B}, "r1")])
    without = _synthetic([A, B], [_premise("t1.r1", "reader", {B}, "r1")])
    conflict = conflict_of(closed, without, ("x1.e3",))
    assert conflict.route == "hand_back"
    assert "example x2 not lifted" in conflict.detail and "example x1 not lifted" not in conflict.detail


def test_a_point_example_is_a_premise_already_and_its_own_id_counts_as_lifted():
    closed = _synthetic([A, B], [_premise("t1.x1", "example", {A}, "example:x1"), _premise("t1.r1", "reader", {B}, "r1")])
    without = _synthetic([A, B], [_premise("t1.r1", "reader", {B}, "r1")])
    assert conflict_of(closed, without, ("x1",)).route == "collision"
    assert conflict_of(closed, without, ("x10.e2",)).route == "hand_back"


def test_a_survivor_that_no_example_removed_is_handed_back():
    closed = _synthetic([A, B], [_premise("p1", "sorts", {A, B})])
    without = _synthetic([A, B], [_premise("p1", "sorts", {B})])
    conflict = conflict_of(closed, without, ())
    assert conflict.route == "hand_back" and "no example" in conflict.detail
