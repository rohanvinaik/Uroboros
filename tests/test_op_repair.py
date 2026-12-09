"""Tests for uroboros/op_repair.py and separators.predict (Phase 2S, unit 4). Each contract is built with read_brief and the
pipeline's own parts: rivals.generate, separators.plan, rival_state.states, resolvers.resolve, separators.outcomes_at and
partition.partition. The collision is the one of unit 3's contract: a1 requires result == n - 5, a2 requires result >= 0."""

import dataclasses
import json
from pathlib import Path
from typing import Any, cast

from uroboros import op_repair, partition, resolvers, rival_state, rivals, separators
from uroboros.brief import read_brief
from uroboros.obligations import Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.separators import Probe
from uroboros.terms import Lit, Op, Role

CEILING = 5000
DECLARATIONS = "def f(n: int) -> int: ...\n"
YIELD = "yield_on_region"
NEAREST = "yield_nearest"
EXCLUDE = "exclude_region"


def ob(oid, sign, body, applicability=None, status="known"):
    extra = {} if applicability is None else {"applicability": applicability}
    return Obligation(oid, sign, body, Scope(Unit("function", ("m", "f"))), status, Provenance("brief", (0, 5)), **extra)


def n():
    return Role("n", "int")


def result():
    return Role("result", "int")


def pin_body():
    return Op("eq", (result(), Op("sub", (n(), Lit(5)))))


def floor_body():
    return Op("ge", (result(), Lit(0)))


def repairs_of(*obligations, declarations=DECLARATIONS, ceiling=CEILING):
    """The Repairs of these obligations, with the Partition they come from."""
    brief = read_brief("A brief.", "m", declarations)
    generated = rivals.generate(obligations, brief)
    plan = separators.plan(obligations, generated, brief, ceiling)
    states = rival_state.states(plan, generated, obligations, Unit("function", ("m", "f")))
    resolutions = resolvers.resolve(states)
    outcomes = separators.outcomes_at(obligations, generated, brief, ceiling)
    split = partition.partition(outcomes, plan, resolutions)
    return op_repair.repair_rivals(obligations, split.collisions, brief, ceiling), split


def pair():
    return repairs_of(ob("a1", "required", pin_body()), ob("a2", "required", floor_body()))


def inner_at(repair, index: int) -> Any:
    return cast(Any, repair.rivals[index].rival)


def varied_at(repair, index: int) -> Any:
    return inner_at(repair, index).rival


def rival_ids(repair):
    return [cast(Any, generated.rival).id for generated in repair.rivals]


def test_one_repair_for_the_collision_with_the_four_rivals_in_order():
    repairs, split = pair()
    assert len(repairs) == 1
    repair = repairs[0]
    assert repair.group == ("a1", "a2") and repair.pin == "a1"
    assert rival_ids(repair) == [
        "yield_on_region:a1:region/a1:1",
        "yield_nearest:a1:region/a1:2",
        "yield_on_region:a2:region/a1:3",
        "exclude_region:a1:region/a1:4",
    ]
    group = split.collisions[0]
    assert repair.kappa == len(group.regions)
    assert repair.witness == group.regions[0].probe


def test_the_full_yield_on_a1_applies_only_where_the_region_holds():
    repair = pair()[0][0]
    rival = inner_at(repair, 0)
    assert rival.rival.id == "a1~1"
    assert rival.rival.applicability == repair.requirement
    assert rival.rival.body == pin_body()


def test_the_minimal_yield_on_a1_takes_the_nearest_allowed_value():
    repair = pair()[0][0]
    rival = inner_at(repair, 1)
    assert rival.rival.id == "a1~2"
    assert rival.rival.applicability == Lit(True)
    assert rival.rival.body == Op("eq", (result(), Op("max", (Op("sub", (n(), Lit(5))), Lit(0)))))


def test_the_full_yield_on_a2_and_no_minimal_yield_for_a2():
    repair = pair()[0][0]
    rival = inner_at(repair, 2)
    assert rival.rival.id == "a2~3"
    assert rival.rival.applicability == repair.requirement
    assert not any(cast(Any, g.rival).operator == NEAREST and cast(Any, g.rival).obligation_id == "a2" for g in repair.rivals)


def test_the_exclude_rival_is_a_required_known_obligation_of_x_with_the_pin_scope():
    repair = pair()[0][0]
    exclude = varied_at(repair, 3)
    assert exclude.id == "a1~4" and exclude.sign == "required"
    assert exclude.body == repair.requirement
    assert exclude.applicability == Lit(True) and exclude.status == "known"
    assert exclude.scope == ob("a1", "required", pin_body()).scope


def test_predictions_are_the_brief_then_one_per_rival_at_the_witness():
    repair = pair()[0][0]
    kinds = [p.kind for p in repair.predictions]
    assert len(repair.predictions) == 1 + len(repair.rivals)
    assert kinds[0] == "allows_nothing"
    full_a1, minimal_a1, full_a2, exclude = repair.predictions[1:]
    assert -5 not in full_a1.allowed and all(v in full_a1.allowed for v in (0, 1, 2))
    assert minimal_a1.allowed == (0,)
    assert full_a2.allowed == (-5,)
    assert exclude.kind == "allows_nothing"


def test_no_minimal_yield_when_the_other_premise_is_a_membership_bound():
    repairs, _split = repairs_of(ob("a1", "required", pin_body()),
                                 ob("a2", "required", Op("in", (result(), Lit((1, 2))))))
    assert len(repairs) == 1
    assert [cast(Any, g.rival).operator for g in repairs[0].rivals] == [YIELD, YIELD, EXCLUDE]


def test_a_pre_existing_applicability_is_conjoined_with_the_region():
    applicability = Op("gt", (n(), Lit(0)))
    repairs, _split = repairs_of(ob("a1", "required", pin_body(), applicability=applicability),
                                 ob("a2", "required", floor_body()))
    assert repairs
    repair = repairs[0]
    assert varied_at(repair, 0).applicability == Op("and", (applicability, repair.requirement))


def test_no_repair_without_a_pinning_premise():
    # A collision by hand: no premise pins the result, so collision_region is None and no repair is made.
    brief = read_brief("A brief.", "m", DECLARATIONS)
    witness = Probe(("m", "f"), (("n", 0),), "expression", ())
    region = partition.Region(witness, "collision", (), (0,), (), ("a1", "a2"), (), "")
    group = partition.Group(("a1", "a2"), (region,))
    members = (ob("a1", "required", floor_body()), ob("a2", "required", Op("le", (result(), Lit(-1)))))
    assert op_repair.repair_rivals(members, (group,), brief, CEILING) == ()


def test_the_repair_rivals_are_not_registered_and_each_operator_gives_one_inapplicable_entry():
    from uroboros import rivals as registry_owner
    assert len(registry_owner.registry()) == 33
    assert len(op_repair.OPERATORS) == 3
    for operator in op_repair.OPERATORS:
        [entry] = operator.apply(ob("a1", "required", pin_body()), {"n": "int", "result": "int"})
        assert entry.code == "inapplicable"


def test_the_module_never_calls_the_planner():
    assert "separators.plan(" not in Path(op_repair.__file__).read_text()


def test_predict_gives_one_prediction_per_premise_set_under_one_domain():
    brief = read_brief("A brief.", "m", DECLARATIONS)
    probe = Probe(("m", "f"), (("n", 0),), "expression", ())
    yields = (ob("a1", "required", pin_body()),)
    floors = (ob("a2", "required", floor_body()),)
    first, second = separators.predict((yields, floors), probe, brief, CEILING)
    assert first.allowed == (-5,)
    assert 0 in second.allowed and -5 not in second.allowed


def test_the_state_has_thirty_three_fields_with_repairs_after_partition_then_confirmations_and_attributed_last():
    from uroboros import state
    assert len(dataclasses.fields(state.State)) == 33
    assert [f.name for f in dataclasses.fields(state.State)][-4:] == ["partition", "repairs", "confirmations", "attributed"]


# A real run with a collision: a pinning premise and a bound on the same result, through cli.main with supplied readings.

COLLISION_DECLARATIONS = "def final(price: int, coupon: int) -> int: ...\n"
COLLISION_BRIEF = "final returns the price less the coupon. final never returns a negative value."
COLLISION_ENTRIES = {
    "final returns the price less the coupon.": [("required", "calc.final", "result == price - coupon")],
    "final never returns a negative value.": [("required", "calc.final", "result >= 0")],
}


def collision_states(monkeypatch, tmp_path) -> list:
    import test_cli as scenario
    from uroboros import next_move, run
    seen: list = []
    original = next_move.next_move

    def watching(current):
        seen.append(current)
        return original(current)

    monkeypatch.setattr(run.next_move, "next_move", watching)
    script = scenario.Script("def final(price: int, coupon: int) -> int:\n    return price - coupon\n")
    scenario.build(tmp_path, scenario.instruments(script, COLLISION_ENTRIES), brief=COLLISION_BRIEF,
                   declarations=COLLISION_DECLARATIONS)
    return seen


def test_a_real_run_with_a_collision_carries_one_repair_with_its_four_rivals(monkeypatch, tmp_path):
    states = collision_states(monkeypatch, tmp_path)
    assert states and states[-1].partition.collisions
    current = states[-1]
    assert len(current.repairs) == 1
    repair = current.repairs[0]
    assert len(repair.rivals) == 4
    assert [cast(Any, g.rival).operator for g in repair.rivals] == [YIELD, NEAREST, YIELD, EXCLUDE]
    assert repair.pin == repair.group[0]
    assert len(repair.predictions) == 1 + len(repair.rivals)


def test_a_state_with_repairs_round_trips_through_the_episode_encoder_exactly(monkeypatch, tmp_path):
    from uroboros import episode
    repaired = [s for s in collision_states(monkeypatch, tmp_path) if s.repairs]
    assert repaired
    for current in repaired:
        data = episode.encode(current)
        assert episode.decode(json.loads(episode.dumps(data))) == current
        assert episode.decode(data["fields"]["repairs"]) == current.repairs
