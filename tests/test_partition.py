"""Tests for uroboros/partition.py and separators.outcomes_at (Phase 2S, unit 2). Each contract is built with read_brief and
the pipeline's own parts: rivals.generate, separators.plan, rival_state.states, resolvers.resolve."""

import dataclasses
from typing import Any, cast

import pytest

from operator_fixtures import history_obligation
from uroboros import codes, partition, resolvers, rival_state, rivals, run, separators
from uroboros.brief import read_brief
from uroboros.evaluate import UNLISTED
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.partition import Group, Partition, Region
from uroboros.scope import Scope, Unit
from uroboros.separators import Probe, ProbeOutcome
from uroboros.operators import Generated, Rival
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

CEILING = 5000
INT = "int"
F_DECLARATIONS = "def f(n: int) -> int: ...\ndef g(n: int): ...\n"
LEDGER_DECLARATIONS = ("class Ledger:\n    def post(self, name: str, amount: int) -> None: ...\n"
                       "    def balance(self, name: str) -> int: ...\n")


def ob(oid, sign, body, applicability=None, function="f", status="known"):
    extra = {} if applicability is None else {"applicability": applicability}
    return Obligation(oid, sign, body, Scope(Unit("function", ("m", function))), status, Provenance("brief", (0, 5)), **extra)


def eq(left, right):
    return Op("eq", (left, right))


def result():
    return Role("result", INT)


def n():
    return Role("n", INT)


def plus_one():
    return eq(result(), Op("add", (n(), Lit(1))))


def planned(obligations: tuple, declarations=F_DECLARATIONS, ceiling=CEILING):
    brief = read_brief("A brief.", "m", declarations)
    generated = rivals.generate(obligations, brief)
    plan = separators.plan(obligations, generated, brief, ceiling)
    states = rival_state.states(plan, generated, obligations, Unit("function", ("m", "f")))
    resolutions = resolvers.resolve(states)
    outcomes = separators.outcomes_at(obligations, generated, brief, ceiling)
    return partition.partition(outcomes, plan, resolutions), outcomes, plan


def at(split: Partition, **assignment):
    wanted = tuple(sorted(assignment.items()))
    return [r for r in split.regions if tuple(sorted(r.probe.assignment)) == wanted]


def probe(**assignment):
    return Probe(("m", "f"), tuple(sorted(assignment.items())), "expression", ())


def outcome(domain, allowed, undecided="", signs=(), deciding=()):
    return ProbeOutcome(probe(n=0), domain, allowed, signs, deciding, undecided)


def classed(*outcomes):
    plan = separators.Plan((), (), 0, True)
    return partition.partition(tuple(outcomes), plan, ())


# The five classes, on expression contracts.

def test_a_pinning_premise_makes_the_input_dof_plus_with_a_positive_sign():
    split, _outs, _plan = planned((ob("o1", "required", plus_one()),))
    region = next(r for r in split.regions if dict(r.probe.assignment) == {"n": 0})
    assert region.code == "dof_plus" and region.allowed == (1,)
    assert region.signs == (("o1", "positive"),) and region.deciding == ("o1",)
    assert region.probe.kind == "expression" and region.detail.startswith("1 of ")


def test_a_membership_premise_makes_a_fenced_region_with_a_negative_sign():
    body = Op("in", (result(), Lit((1, 2))))
    split, _outs, _plan = planned((ob("o1", "required", body),))
    fenced = [r for r in split.regions if r.code == "dof_minus"]
    assert fenced
    for region in fenced:
        assert 2 <= len(region.allowed) < len(region.domain) and region.signs == (("o1", "negative"),)


def test_two_premises_that_allow_nothing_make_a_collision_and_one_group():
    a1 = ob("a1", "required", eq(result(), Op("sub", (n(), Lit(5)))))
    a2 = ob("a2", "required", Op("ge", (result(), Lit(0))))
    split, _outs, _plan = planned((a1, a2))
    region = next(r for r in split.regions if dict(r.probe.assignment) == {"n": 0})
    assert region.code == "collision" and region.allowed == () and set(region.deciding) == {"a1", "a2"}
    assert len(split.collisions) == 1 and set(split.collisions[0].ids) == {"a1", "a2"}
    assert region in split.collisions[0].regions


def test_a_premise_that_does_not_apply_is_dof_zero_and_silent():
    body = eq(result(), n())
    split, _outs, _plan = planned((ob("o1", "required", body, applicability=Op("gt", (n(), Lit(100)))),))
    region = next(r for r in split.regions if dict(r.probe.assignment) == {"n": 0})
    assert region.code == "dof_zero" and region.signs == (("o1", "silent"),) and region.deciding == ()


def test_an_open_premise_is_open_where_a_pending_rival_differs_and_nowhere_else():
    split, _outs, _plan = planned((ob("o1", "open", Op("gt", (result(), n()))),))
    opened = [r for r in split.regions if r.code == "open"]
    assert opened and all(r.rival_ids for r in opened)
    assert not [r for r in split.regions if r.code == "open" and not r.rival_ids]


# The order of the classes, by hand.

def test_an_undecided_outcome_is_bounded_never_dof_plus():
    split = classed(outcome((0, 1, 2), (1,), undecided="bounded"))
    region = split.regions[0]
    assert region.code == "bounded" and region.deciding == () and region.detail == "bounded"


def test_a_one_outcome_domain_is_dof_zero_never_dof_plus():
    assert classed(outcome((5,), (5,))).regions[0].code == "dof_zero"


def test_no_allowed_outcome_is_a_collision_and_the_unit_s_ids_are_carried():
    region = classed(outcome((0, 1), (), deciding=("a", "b"))).regions[0]
    assert region.code == "collision" and region.deciding == ("a", "b")


def test_a_region_with_an_unknown_code_is_refused():
    with pytest.raises(ValueError):
        Region(probe(n=0), "nope", (), (), (), (), (), "")


def test_the_same_ids_in_another_order_are_one_collision_and_different_ids_are_two():
    first = outcome((0, 1), (), deciding=("a1", "a2"))
    second = dataclasses.replace(first, probe=probe(n=1), deciding=("a2", "a1"))
    third = dataclasses.replace(first, probe=probe(n=2), deciding=("a1", "a3"))
    split = classed(first, second, third)
    assert [g.ids for g in split.collisions] == [("a1", "a2"), ("a1", "a3")]
    assert len(split.collisions[0].regions) == 2 and isinstance(split.collisions[0], Group)


def test_the_codes_of_the_partition_are_the_six_rows():
    assert codes.codes_of("partition") == ("dof_plus", "dof_minus", "open", "dof_zero", "collision", "bounded")


# The planner's ceiling, preconditions and units with no return role.

def test_a_ceiling_of_one_bounds_every_outcome():
    _split, outs, _plan = planned((ob("o1", "required", plus_one()),), ceiling=1)
    assert outs and all(o.undecided == "bounded" for o in outs)
    split, _outs, _plan = planned((ob("o1", "required", plus_one()),), ceiling=1)
    assert split.regions and all(r.code == "bounded" for r in split.regions)


def test_a_precondition_leaves_a_region_only_where_a_pending_rival_differs():
    a1 = ob("a1", "required", plus_one())
    pre = ob("p1", "required", Op("ge", (n(), Lit(10))))
    split, _outs, _plan = planned((a1, pre))
    assert split.regions
    below = [r for r in split.regions if cast(int, dict(r.probe.assignment)["n"]) < 10]
    assert all(r.code == "open" and r.rival_ids and r.detail.startswith("outside the declared inputs") for r in below)


def test_a_unit_with_no_return_role_has_no_region():
    split, outs, _plan = planned((ob("o1", "required", Op("ge", (n(), Lit(0))), function="g"),))
    assert split.regions == () and outs == ()


def test_each_empty_target_probe_of_the_plan_has_a_collision_region_with_the_same_ids():
    a1 = ob("a1", "required", eq(result(), Op("sub", (n(), Lit(5)))))
    a2 = ob("a2", "required", Op("ge", (result(), Lit(0))))
    split, _outs, plan = planned((a1, a2))
    assert plan.empty_target
    for empty_probe, ids in plan.empty_target:
        found = [r for r in split.regions if r.probe == empty_probe]
        assert found and found[0].code == "collision" and set(found[0].deciding) == set(ids)


def test_sign_at_agrees_with_the_partition_s_allowed_sets():
    from uroboros import obligations
    premises = (ob("o1", "required", plus_one()), ob("o2", "required", Op("ge", (result(), Lit(0)))))
    split, outs, _plan = planned(premises)
    for found in outs:
        for oid, sign in found.signs:
            single = tuple(p for p in premises if p.id == oid)
            assert sign == obligations.sign_at(single[0], found.probe, found.domain)
            alone, _c, _d = _decided_alone(single, found)
            expected = ("silent" if len(alone) == len(found.domain) else "positive" if len(alone) == 1 else "negative")
            assert sign == expected


def _decided_alone(premises, found):
    brief = read_brief("A brief.", "m", F_DECLARATIONS)
    generated = rivals.generate(premises, brief)
    unit: Any = separators._build(brief, premises, [e for e in generated if e.code == "generated"], CEILING)
    domains = unit._domains(dict(found.probe.assignment), (unit.target_set,))
    return unit._decided(unit.target_set, domains)


# History units.

def ledger_history(expects, oid="h1", sign="required", params=(("amount", INT),), grounding=(("amount", 5),)):
    calls = (
        Call("e0", None, "Ledger", (), (), "l"),
        Call("e1", "l", "post", (Lit("ann"), Role("amount", INT)), (), None),
        Call("e2", "l", "balance", (Lit("ann"),), (), "b"),
    )
    return HistoryObligation(oid, sign, History(calls, tuple(expects)), params, grounding,
                             Scope(Unit("function", ("m", "f"))), "known", Provenance("brief", (0, 5)))


def ledger_pinned(sign="required"):
    return ledger_history((Expect("e2", "assert", term=eq(Role("b", INT), Role("amount", INT))),), sign=sign)


LEDGER_ALL = LEDGER_DECLARATIONS + F_DECLARATIONS


def test_a_history_is_pinned_on_its_result_role_with_a_positive_sign():
    split, _outs, _plan = planned((ledger_pinned(),), LEDGER_ALL)
    pinned = [r for r in split.regions if r.code == "dof_plus"]
    assert pinned and all(r.probe.kind == "history" for r in split.regions)
    region = pinned[0]
    assert len(region.allowed) == 1 and ("b", 5) in cast(tuple, region.allowed[0]) and region.signs == (("h1", "positive"),)


def test_a_history_whose_sign_is_open_is_dof_zero_with_silent_signs_and_open_where_a_rival_is_pending():
    split, _outs, _plan = planned((ledger_pinned("open"),), LEDGER_ALL)
    assert split.regions and all(r.signs == (("h1", "silent"),) for r in split.regions)
    assert all(r.code in ("dof_zero", "open") for r in split.regions)
    assert all(r.rival_ids for r in split.regions if r.code == "open")


def test_a_history_that_contradicts_itself_is_a_collision_with_its_own_id_and_no_repair():
    two = (Expect("e2", "assert", term=eq(Role("b", INT), Lit(1))), Expect("e2", "assert", term=eq(Role("b", INT), Lit(2))))
    split, _outs, _plan = planned((ledger_history(two),), LEDGER_ALL)
    collided = [r for r in split.regions if r.code == "collision"]
    assert collided and all(r.allowed == () and r.deciding == ("h1",) for r in collided)
    assert split.collisions and split.collisions[0].ids == ("h1",)


def test_a_history_result_role_with_no_declared_sort_is_unsupported_and_bounded():
    unsorted = ledger_history((Expect("e2", "assert", term=eq(Role("zz", INT), Lit(1))),))
    brief = read_brief("A brief.", "m", LEDGER_ALL)
    unit = separators._History(brief, unsorted, [], CEILING)
    found = separators._history_outcome(unit, Probe(unit.key, (("amount", 5),), "history", unit.events),
                                        separators.obligations.claim(unit._as_obligation(unit.target)))
    assert found.undecided == "unsupported_query" and found.domain == () and found.allowed == ()
    region = classed(found).regions[0]
    assert region.code == "bounded" and region.detail == "unsupported_query"


def test_a_history_outcome_space_over_the_ceiling_is_bounded():
    brief = read_brief("A brief.", "m", LEDGER_ALL)
    pinned = ledger_pinned()
    unit = separators._History(brief, pinned, [], 1)
    found = separators._history_outcome(unit, Probe(unit.key, (("amount", 5),), "history", unit.events),
                                        separators.obligations.claim(unit._as_obligation(unit.target)))
    assert found.undecided == "bounded"
    assert classed(found).regions[0].code == "bounded"


# The State, the episode and the cache, through the real run.

def test_the_state_carries_the_partition_of_a_real_run(tmp_path):
    import test_cli as scenario
    seen = []
    original = run.next_move.next_move

    def watching(current):
        seen.append(current)
        return original(current)

    run.next_move.next_move = watching
    try:
        scenario.build(tmp_path, scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED))
    finally:
        run.next_move.next_move = original
    assert seen and seen[-1].partition.regions
    assert all(isinstance(r.probe, separators.Probe) for r in seen[-1].partition.regions)
    assert any(r.code == "dof_plus" for r in seen[-1].partition.regions)


def test_assembling_twice_with_unchanged_inputs_computes_the_outcomes_once(tmp_path, monkeypatch):
    import test_cli as scenario
    calls = []
    original = separators.outcomes_at

    def counting(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(separators, "outcomes_at", counting)
    tools = scenario.instruments(scenario.Script(scenario.DOUBLE + "\n" + scenario.INC), scenario.REQUIRED)
    r = scenario.started(tmp_path, tools)
    run._read(r, run.assemble(r), dataclasses.replace(run.next_move.next_move(run.assemble(r)), spans=("s1", "s2")))
    assert calls, "the reading computed the outcomes"
    before = len(calls)
    run.assemble(r)
    run.assemble(r)
    assert len(calls) == before


# Follow-ups (the lead's decisions, 2026-12-05): a probe no premise speaks to, and a premise with two outcome roles.

def test_a_probe_where_no_premise_names_the_result_is_dof_zero_with_no_deciding_ids():
    split, outs, _plan = planned((ob("o1", "forbidden", Op("lt", (n(), Lit(0))), applicability=Op("gt", (n(), Lit(5)))),
                                  ob("o2", "required", Op("ge", (n(), Lit(0))))))
    assert split.regions and len(split.regions) == len(outs)
    empties = [r for r in split.regions if r.domain == () and not r.detail.startswith("outside")]
    assert empties
    for region in empties:
        assert region.code == "dof_zero" and region.deciding == () and region.detail == "no premise speaks of the result here"


def test_an_empty_domain_is_dof_zero_by_hand_and_a_bounded_one_is_still_bounded():
    assert classed(outcome((), ())).regions[0].code == "dof_zero"
    assert classed(outcome((), (), undecided="bounded")).regions[0].code == "bounded"


def test_a_premise_with_two_outcome_roles_makes_its_probes_bounded_naming_the_premise_and_roles():
    two = ob("o1", "required", eq(result(), Role("other", INT)))
    split, outs, _plan = planned((two,))
    assert split.regions and all(r.code == "bounded" for r in split.regions)
    for region in split.regions:
        assert "o1" in region.detail and "other" in region.detail and "result" in region.detail
    assert all(o.undecided == r.detail for o, r in zip(outs, split.regions))


# A probe the confirmed preconditions exclude: a region only where a pending rival differs (a call question).

def test_an_excluded_probe_has_an_open_region_only_where_a_pending_rival_differs():
    pre = ob("p1", "required", Op("ge", (n(), Lit(0))))
    pin = ob("a1", "required", plus_one())
    split, outs, plan = planned((pre, pin))
    assert any(s.code == "separating" for s in plan.separations)
    below = [r for r in split.regions if cast(int, dict(r.probe.assignment)["n"]) < 0]
    assert below, "a call question's probe has a region"
    for region in below:
        assert region.code == "open" and region.rival_ids and region.deciding == ("p1",)
        assert region.detail == "outside the declared inputs unless p1 is varied"
        assert len(region.allowed) == 1  # a1 pins one outcome once p1 is lifted
    assert all(cast(int, dict(r.probe.assignment)["n"]) >= 0 or r.code == "open" for r in split.regions)
    # a probe outside with no pending rival differing has no region
    differing_at = {separators.probe_key(p) for s in plan.separations if s.code == "separating" for p in s.probes}
    excluded_outs = [o for o in outs if o.excluded]
    assert excluded_outs
    kept = {separators.probe_key(r.probe) for r in split.regions}
    assert all((separators.probe_key(o.probe) in kept) == (separators.probe_key(o.probe) in differing_at) for o in excluded_outs)


def test_an_excluded_outcome_is_carried_with_its_preconditions_and_lifted_premises():
    pre = ob("p1", "required", Op("ge", (n(), Lit(0))))
    pin = ob("a1", "required", plus_one())
    _split, outs, _plan = planned((pre, pin))
    found = [o for o in outs if dict(o.probe.assignment)["n"] == -1]
    assert found and all(o.excluded == ("p1",) for o in found)
    assert all(len(o.allowed) == 1 and o.signs == (("a1", "positive"),) for o in found)
    assert all(o.excluded == () for o in outs if cast(int, dict(o.probe.assignment)["n"]) >= 0)


# 2C unit 0c: a raise is one more outcome of the call at a probe (S17).

RAISES_E = Raised("E")


def raises(name="E"):
    return Lit(Raised(name))


def below_zero():
    return Op("lt", (n(), Lit(0)))


def raise_when_negative(oid="o1", sign="required"):
    return ob(oid, sign, eq(result(), raises()), applicability=below_zero())


def at_minus_one(split: Partition) -> Region:
    [region] = at(split, n=-1)
    return region


def test_a_raise_a_premise_names_is_an_outcome_of_the_domain_and_the_only_one_allowed_where_it_applies():
    split, _outs, _plan = planned((raise_when_negative(),))
    region = at_minus_one(split)
    assert RAISES_E in region.domain and UNLISTED in region.domain and 0 in region.domain
    assert region.allowed == (RAISES_E,)
    assert region.code == "dof_plus" and region.signs == (("o1", "positive"),)


def test_a_raise_leaves_the_whole_domain_allowed_where_no_premise_speaks():
    split, _outs, _plan = planned((raise_when_negative(),))
    [region] = at(split, n=5) or at(split, n=2)
    assert region.code == "dof_zero" and region.allowed == region.domain and RAISES_E in region.domain


def test_a_claim_about_a_value_is_no_collision_with_a_raise_and_says_nothing_at_it():
    claim = ob("o2", "required", Op("ge", (result(), Lit(0))))
    split, _outs, _plan = planned((raise_when_negative(), claim))
    region = at_minus_one(split)
    assert region.allowed == (RAISES_E,) and region.code == "dof_plus"
    assert not split.collisions
    assert dict(region.signs)["o1"] == "positive"
    assert dict(region.signs)["o2"] == "negative"  # the domain holds -1 as well, which result >= 0 refutes


def test_a_raise_and_a_value_at_one_input_are_a_collision_deciding_both():
    value = ob("o2", "required", eq(result(), Lit(0)), applicability=below_zero())
    split, _outs, _plan = planned((raise_when_negative(), value))
    region = at_minus_one(split)
    assert region.code == "collision" and region.allowed == () and set(region.deciding) == {"o1", "o2"}
    [group] = split.collisions
    assert set(group.ids) == {"o1", "o2"} and region in group.regions


def test_a_forbidden_raise_is_refuted_and_the_values_and_unlisted_are_allowed():
    split, _outs, _plan = planned((raise_when_negative(sign="forbidden"),))
    region = at_minus_one(split)
    assert RAISES_E not in region.allowed and UNLISTED in region.allowed and 0 in region.allowed
    assert region.code == "dof_minus"


def test_nothing_that_names_a_raise_leaves_the_domain_with_none():
    split, _outs, _plan = planned((ob("o1", "required", eq(result(), Lit(7)), applicability=below_zero()),))
    region = at_minus_one(split)
    assert not any(isinstance(value, Raised) for value in region.domain)
    assert region.allowed == (7,) and region.code == "dof_plus"


def test_a_pending_rival_that_raises_another_class_is_open_and_its_prediction_shows_it():
    target = raise_when_negative(sign="open")
    rival_ob = dataclasses.replace(target, id="o1~1", body=Op("in", (result(), Lit((Raised("K"), -1)))))
    rival = Rival("r1", "hand", "test", "o1", "body", rival_ob, (), "raises K, or returns -1")
    generated = (Generated("generated", "hand", "o1", rival, "by hand"),)
    brief = read_brief("A brief.", "m", F_DECLARATIONS)
    plan = separators.plan((target,), generated, brief, CEILING)
    states = rival_state.states(plan, generated, (target,), Unit("function", ("m", "f")))
    outcomes = separators.outcomes_at((target,), generated, brief, CEILING)
    split = partition.partition(outcomes, plan, resolvers.resolve(states))
    region = at_minus_one(split)
    assert region.code == "open" and region.rival_ids == ("r1",)
    assert RAISES_E in region.domain and Raised("K") in region.domain
    [separation] = plan.separations
    assert any(Raised("K") in prediction.allowed for prediction in separation.rival)
    assert any(Raised("E") in prediction.allowed for prediction in separation.target)
