"""Tests for the floor of the partition (docs/BUILD_SPEC.md, Phase 2M, unit 10, design item 7): rests_on and suspended on the region, and
Partition.floor and useful."""

from uroboros import partition
from uroboros.resolvers import Resolution
from uroboros.separators import Plan, Probe, ProbeOutcome, Separation

DEFAULT = "frame:m.Store.size:values"
PROBE = Probe(("m", "Store", "size"), (("values@before", {}),), "state", ("e1",))
EMPTY_PLAN = Plan((), (), 0, True)


def _outcome(allowed=((("result", 0),),), domain=((("result", 0),), (("result", 1),)), deciding=("S",), rests_on=(), suspended=(),
             probe=PROBE):
    return ProbeOutcome(probe, domain, allowed, (("S", "positive"),), deciding, "", (), rests_on, suspended)


def _split(*outcomes, plan=EMPTY_PLAN, resolutions=()):
    return partition.partition(tuple(outcomes), plan, resolutions)


def test_a_region_rests_on_the_defaults_its_outcome_rests_on_and_is_not_on_the_floor():
    split = _split(_outcome(deciding=("S", DEFAULT), rests_on=(DEFAULT,)))
    (region,) = split.regions
    assert region.rests_on == (DEFAULT,)
    assert split.floor == () and split.useful == (region,)


def test_a_region_whose_deciding_ids_hold_only_known_premises_is_on_the_floor():
    split = _split(_outcome())
    (region,) = split.regions
    assert region.rests_on == () and split.floor == (region,) and split.useful == ()


def test_a_region_carries_the_defaults_its_outcome_suspended():
    (region,) = _split(_outcome(suspended=(DEFAULT,))).regions
    assert region.suspended == (DEFAULT,)


def test_the_floor_and_the_useful_regions_are_disjoint_and_together_every_region():
    other = Probe(PROBE.unit, (("values@before", {"a": 1}),), "state", ("e1", "e2"))
    split = _split(_outcome(), _outcome(rests_on=(DEFAULT,), probe=other))
    assert len(split.floor) == len(split.useful) == 1
    assert not set(map(id, split.floor)) & set(map(id, split.useful))
    assert set(map(id, split.floor + split.useful)) == set(map(id, split.regions))


def test_a_suspended_region_is_open_where_a_pending_rival_differs():
    separation = Separation("r1", "separating", "fence", (PROBE,), (), (), (), "")
    plan = Plan((separation,), (PROBE,), 1, True)
    resolutions = (Resolution("r1", "pending_teacher", "", None),)
    (region,) = _split(_outcome(suspended=(DEFAULT,)), plan=plan, resolutions=resolutions).regions
    assert region.code == "open" and region.rival_ids == ("r1",) and region.suspended == (DEFAULT,)


def test_a_region_of_an_expression_probe_rests_on_nothing_and_suspends_nothing():
    expression = Probe(("m", "f"), (("n", 1),), "expression", ())
    outcome = ProbeOutcome(expression, (1, 2), (1,), (("o1", "positive"),), (), "")
    (region,) = _split(outcome).regions
    assert (region.rests_on, region.suspended) == ((), ())
