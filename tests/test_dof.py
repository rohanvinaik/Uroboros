"""The DOF class and the DOF split (uroboros.harness.dof, docs/BUILD.md §A3).

The real case is the recorded converge of clamp.py::clamp with its certificate (tests/fixtures/twosign/). The crafted
cases are converge-shape payloads built inline, for the branches the recorded payload does not reach.
"""

import json
from pathlib import Path

import pytest

from uroboros.harness.dof import Dof, DofSplit, _dof_class, classify
from uroboros.harness.residual import Survivor, TwoSignResidual, residual

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "twosign"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


@pytest.mark.parametrize(
    ("polarity", "in_intent", "in_any", "expected"),
    [
        ("positive", True, True, "plus"),
        ("negative", True, True, "minus"),
        ("positive", False, True, "characterization"),
        ("negative", False, True, "characterization"),
        ("positive", False, False, "open"),
        ("negative", False, False, "open"),
    ],
)
def test_dof_class_of_each_branch(polarity, in_intent, in_any, expected):
    assert _dof_class(polarity, in_intent, in_any) == expected


def test_real_converge_of_clamp_is_all_unresolved_with_the_survivor_as_none():
    payload = _load("clamp_converge.json")
    r = residual(payload, _load("clamp_certificates.json"), "clamp.py::clamp")
    s = classify(payload, r)
    assert s.plus == ()
    assert s.minus == ()
    assert len(s.unresolved) == 28
    assert Dof("BOUNDARY_11afab2a", "positive", "none") in s.unresolved
    assert [d for d in s.unresolved if d.pinned_by == "none"] == [Dof("BOUNDARY_11afab2a", "positive", "none")]
    outputs = [d for d in s.unresolved if d.dimension.startswith("OUTPUT_")]
    assert len(outputs) == 9
    for d in outputs:
        assert d.polarity == "negative"
        assert d.pinned_by == "characterization"


def test_crafted_intent_kill_resolves_plus_and_minus_with_nothing_unresolved():
    payload = {
        "function_basis": {
            "admitted": [{"origin": "intent", "discharged": {"mutation_dims": ["ARITH_x", "OUTPUT_y"]}}]
        }
    }
    r = TwoSignResidual(policy_id="p", universe=("ARITH_x", "OUTPUT_y"), survivors=(), standing="complete")
    s = classify(payload, r)
    assert s.plus == ("ARITH_x",)
    assert s.minus == ("OUTPUT_y",)
    assert s.unresolved == ()


def test_intent_kill_beats_characterization_kill_of_the_same_dimension():
    payload = {
        "function_basis": {
            "admitted": [
                {"origin": "characterization", "discharged": {"mutation_dims": ["ARITH_x", "OUTPUT_y"]}},
                {"origin": "intent", "discharged": {"mutation_dims": ["ARITH_x", "OUTPUT_y"]}},
            ]
        }
    }
    r = TwoSignResidual(policy_id="p", universe=("ARITH_x", "OUTPUT_y"), survivors=(), standing="complete")
    s = classify(payload, r)
    assert s.plus == ("ARITH_x",)
    assert s.minus == ("OUTPUT_y",)
    assert s.unresolved == ()


def test_survivor_is_none_and_a_characterization_kill_is_characterization():
    payload = {
        "function_basis": {
            "admitted": [{"origin": "characterization", "discharged": {"mutation_dims": ["B_2", "OUTPUT_c"]}}]
        }
    }
    survivor = Survivor("A_1", "positive", "candidate_equivalent", None, "unresolved")
    r = TwoSignResidual(
        policy_id="p", universe=("A_1", "B_2", "OUTPUT_c"), survivors=(survivor,), standing="complete"
    )
    s = classify(payload, r)
    assert s.plus == ()
    assert s.minus == ()
    assert s.unresolved == (
        Dof("A_1", "positive", "none"),
        Dof("B_2", "positive", "characterization"),
        Dof("OUTPUT_c", "negative", "characterization"),
    )


def test_an_unattributed_only_kill_pins_the_behaviour_and_leaves_intent_unresolved():
    payload = {
        "function_basis": {
            "admitted": [{"origin": "unattributed", "discharged": {"mutation_dims": ["ARITH_x"]}}]
        }
    }
    r = TwoSignResidual(policy_id="p", universe=("ARITH_x",), survivors=(), standing="complete")
    s = classify(payload, r)
    assert s.plus == ()
    assert s.minus == ()
    assert s.unresolved == (Dof("ARITH_x", "positive", "characterization"),)


def test_unparsed_residual_gives_the_empty_split():
    payload = {key: value for key, value in _load("clamp_converge.json").items() if key != "decision"}
    r = residual(payload, {}, "clamp.py::clamp")
    assert r.standing == "unparsed"
    assert classify(payload, r) == DofSplit((), (), ())
