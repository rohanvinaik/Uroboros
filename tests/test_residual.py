"""The typed two-sign survivor residual (uroboros.harness.residual, docs/BUILD.md §A1).

The real case is the recorded converge of clamp.py::clamp with its certificate (tests/fixtures/twosign/). The crafted
cases are converge-shape payloads built inline, for the branches the recorded payload does not reach.
"""

import json
from pathlib import Path

import pytest

from uroboros.harness.residual import (
    VERDICT_CLASSES,
    Survivor,
    TwoSignResidual,
    _polarity,
    _verdict_class,
    residual,
)

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "twosign"


def test_verdict_classes_is_the_frozen_tuple():
    assert VERDICT_CLASSES == (
        "killable",
        "candidate_equivalent",
        "proven_equivalent",
        "crash_only",
        "history_dependent",
        "step_budget_divergent",
        "unclassified",
    )


def test_polarity_is_negative_exactly_for_output_ids():
    assert _polarity("OUTPUT_079e5008") == "negative"
    assert _polarity("BOUNDARY_11afab2a") == "positive"


def test_verdict_class_is_the_identity_on_the_six_state_names_and_raises_on_any_other_key():
    for name in ("killable", "candidate_equivalent", "proven_equivalent", "crash_only", "history_dependent", "step_budget_divergent"):
        assert _verdict_class(name) == name
    with pytest.raises(KeyError):
        _verdict_class("unclassified")


def test_real_converge_of_clamp():
    payload = json.loads((FIXTURES / "clamp_converge.json").read_text())
    certificates = json.loads((FIXTURES / "clamp_certificates.json").read_text())
    result = residual(payload, certificates, "clamp.py::clamp")
    assert result.standing == "complete"
    assert result.policy_id == "10+neg.34ca44fef3b9"
    assert len(result.universe) == 28
    assert Survivor("BOUNDARY_11afab2a", "positive", "candidate_equivalent", None, "unresolved") in result.survivors


def test_crafted_killable_survivor_carries_its_witness():
    payload = {
        "policy_id": "10+neg.test",
        "decision": {
            "state": {
                "killable": ["OUTPUT_deadbeef"],
                "candidate_equivalent": [],
                "proven_equivalent": [],
                "crash_only": [],
                "history_dependent": [],
                "step_budget_divergent": [],
            }
        },
        "survivor_report": {
            "verdicts": [{"mutant_id": "OUTPUT_deadbeef", "killable": True, "witness": [-5, -1, -10]}],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_deadbeef"]}},
    }
    certificates = {"f::f": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    result = residual(payload, certificates, "f::f")
    assert Survivor("OUTPUT_deadbeef", "negative", "killable", (-5, -1, -10), "unresolved") in result.survivors


def test_unclassified_is_read_from_survivor_report_not_the_top_level():
    """The payload has no top-level ``unclassified`` key; the id lives in ``survivor_report.unclassified``. A parser
    that reads the top level finds nothing here and fails this test."""
    payload = {
        "policy_id": "p",
        "decision": {
            "state": {
                "killable": [],
                "candidate_equivalent": [],
                "proven_equivalent": [],
                "crash_only": [],
                "history_dependent": [],
                "step_budget_divergent": [],
            }
        },
        "survivor_report": {"verdicts": [], "unclassified": ["X_deadbeef"]},
        "function_basis": {"obligations": {"mutation_dims": ["X_deadbeef"]}},
    }
    assert "unclassified" not in payload
    certificates = {"g::g": {"standing": "complete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    result = residual(payload, certificates, "g::g")
    assert Survivor("X_deadbeef", "positive", "unclassified", None, "unresolved") in result.survivors


def test_no_decision_state_is_unparsed():
    assert residual({"policy_id": "p"}, {}, "f::f") == TwoSignResidual("p", (), (), "unparsed")


def test_survivors_follow_state_order_then_unclassified_and_only_killables_carry_witnesses():
    payload = {
        "policy_id": "p",
        "decision": {
            "state": {
                "killable": ["OUTPUT_a"],
                "candidate_equivalent": ["BOUNDARY_b"],
                "proven_equivalent": [],
                "crash_only": ["DATAFLOW_c"],
                "history_dependent": [],
                "step_budget_divergent": [],
            }
        },
        "survivor_report": {
            "verdicts": [{"mutant_id": "OUTPUT_a", "killable": True, "witness": [0]}],
            "unclassified": ["X_d"],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a", "BOUNDARY_b", "DATAFLOW_c", "X_d"]}},
    }
    certificates = {
        "h::h": {"standing": "incomplete", "modulo": {"candidate_equivalent": ["BOUNDARY_b"], "crash_class": ["DATAFLOW_c"]}}
    }
    result = residual(payload, certificates, "h::h")
    assert result.survivors == (
        Survivor("OUTPUT_a", "negative", "killable", (0,), "unresolved"),
        Survivor("BOUNDARY_b", "positive", "candidate_equivalent", None, "unresolved"),
        Survivor("DATAFLOW_c", "positive", "crash_only", None, "unresolved"),
        Survivor("X_d", "positive", "unclassified", None, "unresolved"),
    )


@pytest.mark.parametrize("verdicts", [[], [{"mutant_id": "OUTPUT_a", "killable": True, "witness": None}]])
def test_killable_with_no_matching_verdict_or_no_witness_has_witness_none(verdicts):
    payload = {
        "policy_id": "p",
        "decision": {
            "state": {
                "killable": ["OUTPUT_a"],
                "candidate_equivalent": [],
                "proven_equivalent": [],
                "crash_only": [],
                "history_dependent": [],
                "step_budget_divergent": [],
            }
        },
        "survivor_report": {"verdicts": verdicts, "unclassified": []},
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a"]}},
    }
    certificates = {"k::k": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    result = residual(payload, certificates, "k::k")
    assert result.survivors == (Survivor("OUTPUT_a", "negative", "killable", None, "unresolved"),)


def test_certificate_candidate_equivalent_disagreeing_with_state_raises():
    payload = json.loads((FIXTURES / "clamp_converge.json").read_text())
    certificates = json.loads((FIXTURES / "clamp_certificates.json").read_text())
    certificates["clamp.py::clamp"]["modulo"]["candidate_equivalent"] = []
    with pytest.raises(ValueError):
        residual(payload, certificates, "clamp.py::clamp")


def test_certificate_crash_class_disagreeing_with_state_raises():
    payload = json.loads((FIXTURES / "clamp_converge.json").read_text())
    certificates = json.loads((FIXTURES / "clamp_certificates.json").read_text())
    certificates["clamp.py::clamp"]["modulo"]["crash_class"] = ["BOUNDARY_11afab2a"]
    with pytest.raises(ValueError):
        residual(payload, certificates, "clamp.py::clamp")


def test_a_state_omitting_some_of_the_six_lists_parses_without_crashing():
    payload = {
        "policy_id": "p",
        "decision": {"state": {"killable": ["OUTPUT_a"], "crash_only": ["DATAFLOW_c"]}},
        "survivor_report": {
            "verdicts": [{"mutant_id": "OUTPUT_a", "killable": True, "witness": [1]}],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a", "DATAFLOW_c"]}},
    }
    certificates = {"m::m": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": ["DATAFLOW_c"]}}}
    result = residual(payload, certificates, "m::m")
    assert result.survivors == (
        Survivor("OUTPUT_a", "negative", "killable", (1,), "unresolved"),
        Survivor("DATAFLOW_c", "positive", "crash_only", None, "unresolved"),
    )
