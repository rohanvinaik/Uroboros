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
    WitnessFact,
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


def test_the_sign_is_read_from_the_verdict_and_never_from_the_id_prefix():
    """V1's harm gone: no id carries the OUTPUT_ prefix, and the verdict's polarity, operator and mode still come through.
    An OUTPUT_ id whose verdict says positive is positive: the prefix decides nothing."""
    payload = {
        "policy_id": "p",
        "decision": {
            "state": {
                "killable": ["MU_a"],
                "candidate_equivalent": ["OUTPUT_c"],
                "proven_equivalent": [],
                "crash_only": ["MU_d"],
                "history_dependent": [],
                "step_budget_divergent": [],
            }
        },
        "survivor_report": {
            "verdicts": [
                {"mutant_id": "MU_a", "killable": True, "witness": {"args": [4], "original": "7", "mutant": "0", "state_pins": None}, "polarity": "negative", "operator": "const", "mode": "return_const"},
                {"mutant_id": "OUTPUT_c", "killable": False, "witness": None, "polarity": "positive", "operator": "", "mode": ""},
                {"mutant_id": "MU_d", "killable": False, "witness": None, "polarity": "negative", "operator": "none", "mode": "return_none"},
            ],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["MU_a", "OUTPUT_c", "MU_d"]}},
    }
    certificates = {"n::n": {"standing": "incomplete", "modulo": {"candidate_equivalent": ["OUTPUT_c"], "crash_class": ["MU_d"]}}}
    assert residual(payload, certificates, "n::n").survivors == (
        Survivor("MU_a", "negative", "killable", WitnessFact((4,), "7", "0", None), "unresolved", "const", "return_const"),
        Survivor("OUTPUT_c", "positive", "candidate_equivalent", None, "unresolved", "", ""),
        Survivor("MU_d", "negative", "crash_only", None, "unresolved", "none", "return_none"),
    )


def test_a_survivor_with_no_verdict_entry_or_no_sign_keys_carries_no_sign():
    """Unknown stays unknown: a state-list id with no verdict entry, and a verdict entry with no sign keys, read "" for
    polarity, operator and mode. An unclassified survivor takes its sign from its own sign record; a record that carries
    no polarity reads "" too, and its clean ``mutant_id`` (not the prose entry) is the survivor's id."""
    payload = {
        "policy_id": "p",
        "decision": {"state": {"killable": ["OUTPUT_e"], "candidate_equivalent": ["OUTPUT_b"]}},
        "survivor_report": {
            "verdicts": [{"mutant_id": "OUTPUT_e", "killable": True, "witness": {"args": [2], "original": "3", "mutant": "-3", "state_pins": None}}],
            "unclassified": ["OUTPUT_u: an unclassified display string"],
            "unclassified_signs": [{"mutant_id": "OUTPUT_u", "polarity": "", "operator": "", "mode": ""}],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_e", "OUTPUT_b"]}},
    }
    certificates = {"q::q": {"standing": "incomplete", "modulo": {"candidate_equivalent": ["OUTPUT_b"], "crash_class": []}}}
    assert residual(payload, certificates, "q::q").survivors == (
        Survivor("OUTPUT_e", "", "killable", WitnessFact((2,), "3", "-3", None), "unresolved", "", ""),
        Survivor("OUTPUT_b", "", "candidate_equivalent", None, "unresolved", "", ""),
        Survivor("OUTPUT_u", "", "unclassified", None, "unresolved", "", ""),
    )


def test_an_unclassified_mu_minus_survivor_is_read_from_its_sign_record_with_its_clean_id():
    """An unclassified survivor has no verdict entry, so its sign comes from ``survivor_report.unclassified_signs``, read by
    position beside ``survivor_report.unclassified``. The prose entry ("id: description") is not the id: the sign record's
    ``mutant_id`` is, and its polarity, operator and mode are the survivor's. The μ⁺ one reads positive."""
    payload = {
        "policy_id": "p",
        "decision": {"state": {"killable": [], "candidate_equivalent": [], "proven_equivalent": [], "crash_only": [], "history_dependent": [], "step_budget_divergent": []}},
        "survivor_report": {
            "verdicts": [],
            "unclassified": [
                "OUTPUT_baedfc3e: return value -> None (does any test pin that the output exists?)",
                "ARITHMETIC_1af49b17: replace arithmetic operator",
            ],
            "unclassified_signs": [
                {"mutant_id": "OUTPUT_baedfc3e", "polarity": "negative", "operator": "none", "mode": "return_none"},
                {"mutant_id": "ARITHMETIC_1af49b17", "polarity": "positive", "operator": "", "mode": ""},
            ],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_baedfc3e", "ARITHMETIC_1af49b17"]}},
    }
    certificates = {"u::u": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    assert residual(payload, certificates, "u::u").survivors == (
        Survivor("OUTPUT_baedfc3e", "negative", "unclassified", None, "unresolved", "none", "return_none"),
        Survivor("ARITHMETIC_1af49b17", "positive", "unclassified", None, "unresolved", "", ""),
    )


def test_an_unclassified_signs_carrier_not_aligned_with_unclassified_is_refused():
    """The sign records sit by position beside the unclassified ids: a carrier one short, or an absent carrier beside
    unclassified ids, is a ValueError, never a survivor read off the wrong record."""
    base = {
        "policy_id": "p",
        "decision": {"state": {"killable": [], "candidate_equivalent": [], "proven_equivalent": [], "crash_only": [], "history_dependent": [], "step_budget_divergent": []}},
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a", "ARITHMETIC_b"]}},
    }
    certificates = {"v::v": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    one_short = {**base, "survivor_report": {"verdicts": [], "unclassified": ["OUTPUT_a: x", "ARITHMETIC_b: y"], "unclassified_signs": [{"mutant_id": "OUTPUT_a", "polarity": "negative", "operator": "none", "mode": "return_none"}]}}
    absent = {**base, "survivor_report": {"verdicts": [], "unclassified": ["OUTPUT_a: x"]}}
    for payload in (one_short, absent):
        with pytest.raises(ValueError):
            residual(payload, certificates, "v::v")


def test_a_corrupt_sign_field_reads_as_unknown_for_that_field_and_never_defers_the_function():
    """A sign field that is not a string reads "" for that field, and the function is not deferred: each survivor is kept
    with its other sign fields."""
    payload = {
        "policy_id": "p",
        "decision": {"state": {"killable": ["OUTPUT_x"], "candidate_equivalent": ["OUTPUT_y"], "proven_equivalent": [], "crash_only": [], "history_dependent": [], "step_budget_divergent": []}},
        "survivor_report": {
            "verdicts": [
                {"mutant_id": "OUTPUT_x", "killable": True, "polarity": "negative", "operator": ["x"], "mode": {"m": 1}},
                {"mutant_id": "OUTPUT_y", "killable": False, "polarity": 7, "operator": "none", "mode": None},
            ],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_x", "OUTPUT_y"]}},
    }
    certificates = {"w::w": {"standing": "incomplete", "modulo": {"candidate_equivalent": ["OUTPUT_y"], "crash_class": []}}}
    assert [(s.mutant_id, s.polarity, s.operator, s.mode) for s in residual(payload, certificates, "w::w").survivors] == [
        ("OUTPUT_x", "negative", "", ""),
        ("OUTPUT_y", "", "none", ""),
    ]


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
            "verdicts": [{"mutant_id": "OUTPUT_deadbeef", "killable": True, "witness": {"args": [-5, -1, -10], "original": "-1", "mutant": "None", "state_pins": None}, "polarity": "negative", "operator": "none", "mode": "return_none"}],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_deadbeef"]}},
    }
    certificates = {"f::f": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    result = residual(payload, certificates, "f::f")
    assert Survivor("OUTPUT_deadbeef", "negative", "killable", WitnessFact((-5, -1, -10), "-1", "None", None), "unresolved", "none", "return_none") in result.survivors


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
        "survivor_report": {
            "verdicts": [],
            "unclassified": ["X_deadbeef"],
            "unclassified_signs": [{"mutant_id": "X_deadbeef", "polarity": "positive", "operator": "", "mode": ""}],
        },
        "function_basis": {"obligations": {"mutation_dims": ["X_deadbeef"]}},
    }
    assert "unclassified" not in payload
    certificates = {"g::g": {"standing": "complete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    result = residual(payload, certificates, "g::g")
    assert Survivor("X_deadbeef", "positive", "unclassified", None, "unresolved", "", "") in result.survivors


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
            "verdicts": [{"mutant_id": "OUTPUT_a", "killable": True, "witness": {"args": [0], "original": "1", "mutant": "None", "state_pins": None}, "polarity": "negative", "operator": "none", "mode": "return_none"}],
            "unclassified": ["X_d"],
            "unclassified_signs": [{"mutant_id": "X_d", "polarity": "positive", "operator": "", "mode": ""}],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a", "BOUNDARY_b", "DATAFLOW_c", "X_d"]}},
    }
    certificates = {
        "h::h": {"standing": "incomplete", "modulo": {"candidate_equivalent": ["BOUNDARY_b"], "crash_class": ["DATAFLOW_c"]}}
    }
    result = residual(payload, certificates, "h::h")
    assert result.survivors == (
        Survivor("OUTPUT_a", "negative", "killable", WitnessFact((0,), "1", "None", None), "unresolved", "none", "return_none"),
        Survivor("BOUNDARY_b", "", "candidate_equivalent", None, "unresolved"),
        Survivor("DATAFLOW_c", "", "crash_only", None, "unresolved"),
        Survivor("X_d", "positive", "unclassified", None, "unresolved", "", ""),
    )


@pytest.mark.parametrize(
    "verdicts, polarity, operator, mode",
    [
        ([], "", "", ""),
        ([{"mutant_id": "OUTPUT_a", "killable": True, "witness": None, "polarity": "negative", "operator": "none", "mode": "return_none"}], "negative", "none", "return_none"),
    ],
)
def test_killable_with_no_matching_verdict_or_no_witness_has_witness_none(verdicts, polarity, operator, mode):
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
    assert result.survivors == (Survivor("OUTPUT_a", polarity, "killable", None, "unresolved", operator, mode),)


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
            "verdicts": [{"mutant_id": "OUTPUT_a", "killable": True, "witness": {"args": [1], "original": "2", "mutant": "None", "state_pins": None}, "polarity": "negative", "operator": "none", "mode": "return_none"}],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a", "DATAFLOW_c"]}},
    }
    certificates = {"m::m": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": ["DATAFLOW_c"]}}}
    result = residual(payload, certificates, "m::m")
    assert result.survivors == (
        Survivor("OUTPUT_a", "negative", "killable", WitnessFact((1,), "2", "None", None), "unresolved", "none", "return_none"),
        Survivor("DATAFLOW_c", "", "crash_only", None, "unresolved"),
    )


@pytest.mark.parametrize(
    "witness, expected",
    [
        (None, None),
        ([1], None),
        ((1,), None),
        ("1", None),
        ({"args": "1", "original": "1", "mutant": "2", "state_pins": None}, None),
        ({"args": [1], "original": 1, "mutant": "2", "state_pins": None}, None),
        ({"args": [1], "original": "1", "state_pins": None}, None),
        ({"args": [1], "original": "1", "mutant": 2, "state_pins": None}, None),
        ({"args": [1], "original": "1", "mutant": "2"}, WitnessFact((1,), "1", "2", None)),
        ({"args": [1], "original": "1", "mutant": "2", "original_value": None, "mutant_value": None, "state_pins": None}, WitnessFact((1,), "1", "2", None)),
        ({"args": [1], "original": "1", "mutant": "2", "state_pins": [["n", "2"]]}, WitnessFact((1,), "1", "2", (("n", "2"),))),
        ({"args": [1], "original": "1", "mutant": "2", "state_pins": [1]}, WitnessFact((1,), "1", "2", None)),
        ({"args": [1], "original": "1", "mutant": "2", "state_pins": "ab"}, WitnessFact((1,), "1", "2", None)),
        ({"args": [1], "original": "1", "mutant": "2", "state_pins": [["n"]]}, WitnessFact((1,), "1", "2", None)),
        ({"args": [1], "original": "1", "mutant": "2", "state_pins": [["n", "2", "x"]]}, WitnessFact((1,), "1", "2", None)),
        ({"args": [1], "original": "1", "mutant": "2", "state_pins": [["n", "2"], ["m"]]}, WitnessFact((1,), "1", "2", None)),
    ],
)
def test_the_witness_is_read_as_the_fact_or_none_and_its_state_pins_never_raise(witness, expected):
    """A killable survivor's witness is read as the declared fact: a dict whose ``args`` is a list or tuple and whose
    ``original`` and ``mutant`` are strings, with extra keys ignored and ``state_pins`` optional. Anything else reads None.
    A ``state_pins`` that is not a list of two-element lists or tuples reads None, and nothing raises."""
    payload = {
        "policy_id": "p",
        "decision": {"state": {"killable": ["OUTPUT_a"]}},
        "survivor_report": {
            "verdicts": [{"mutant_id": "OUTPUT_a", "killable": True, "witness": witness, "polarity": "negative", "operator": "none", "mode": "return_none"}],
            "unclassified": [],
        },
        "function_basis": {"obligations": {"mutation_dims": ["OUTPUT_a"]}},
    }
    certificates = {"t::t": {"standing": "incomplete", "modulo": {"candidate_equivalent": [], "crash_class": []}}}
    assert residual(payload, certificates, "t::t").survivors == (
        Survivor("OUTPUT_a", "negative", "killable", expected, "unresolved", "none", "return_none"),
    )
