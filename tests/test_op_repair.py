"""Tests for uroboros/op_repair.py and separators.predict (Phase 2S, unit 4). Each contract is built with read_brief and the
pipeline's own parts: rivals.generate, separators.plan, rival_state.states, resolvers.resolve, separators.outcomes_at and
partition.partition. The collision is the one of unit 3's contract: a1 requires result == n - 5, a2 requires result >= 0."""

import dataclasses
import json
from pathlib import Path
from typing import Any, cast

from uroboros import op_repair, rivals, separators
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


def inner_at(repair, index: int) -> Any:
    return cast(Any, repair.rivals[index].rival)


def varied_at(repair, index: int) -> Any:
    return inner_at(repair, index).rival


def rival_ids(repair):
    return [cast(Any, generated.rival).id for generated in repair.rivals]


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
