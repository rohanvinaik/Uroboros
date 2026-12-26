"""The region diagnosis (uroboros.harness.regions, docs/BUILD.md §A4).

The real case is the recorded converge of clamp.py::clamp with its certificate (tests/fixtures/twosign/). The crafted
cases are residuals built inline, for the classes and branches the recorded payload does not reach. _region_of is the
pure decision pinned with Detective; diagnose and decomposition are hand-tested here.
"""

import json
from pathlib import Path

import pytest

from uroboros.harness.regions import Regions, _region_of, decomposition, diagnose
from uroboros.harness.residual import Survivor, TwoSignResidual, residual

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "twosign"

CRAFTED_UNIVERSE = (
    "K_killable",
    "C_crash",
    "C_candidate",
    "C_proven",
    "C_history",
    "C_step",
    "C_unclassified",
    "C_killed",
)
CRAFTED_SURVIVORS = (
    Survivor("K_killable", "positive", "killable", (1,), "unresolved"),
    Survivor("C_crash", "positive", "crash_only", None, "unresolved"),
    Survivor("C_candidate", "positive", "candidate_equivalent", None, "unresolved"),
    Survivor("C_proven", "positive", "proven_equivalent", None, "unresolved"),
    Survivor("C_history", "positive", "history_dependent", None, "unresolved"),
    Survivor("C_step", "positive", "step_budget_divergent", None, "unresolved"),
    Survivor("C_unclassified", "positive", "unclassified", None, "unresolved"),
)
CRAFTED = TwoSignResidual(
    policy_id="crafted", universe=CRAFTED_UNIVERSE, survivors=CRAFTED_SURVIVORS, standing="complete"
)


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def test_killable_is_a_search_shortfall():
    assert _region_of("killable") == "search_shortfall"


def test_crash_only_history_dependent_step_budget_divergent_and_unclassified_are_instrument_gaps():
    for verdict_class in ("crash_only", "history_dependent", "step_budget_divergent", "unclassified"):
        assert _region_of(verdict_class) == "instrument_gap"


def test_candidate_equivalent_needs_evidence():
    assert _region_of("candidate_equivalent") == "needs_evidence"


def test_proven_equivalent_is_counted_apart():
    assert _region_of("proven_equivalent") == "proven_equivalent"


def test_any_other_class_raises_key_error():
    for verdict_class in ("", "KILLABLE", "bogus", "unknown"):
        with pytest.raises(KeyError):
            _region_of(verdict_class)


def test_real_clamp_diagnosis_and_decomposition():
    payload = _load("clamp_converge.json")
    r = residual(payload, _load("clamp_certificates.json"), "clamp.py::clamp")
    d = diagnose(payload, r)
    assert len(d.killed) == 27
    assert d.needs_evidence == ("BOUNDARY_11afab2a",)
    assert d.search_shortfall == ()
    assert d.instrument_gap == ()
    assert d.proven_equivalent == ()
    assert d.initially_split == 0
    assert len(d.universe) == 28
    dec = decomposition(d)
    assert dec == {"solve": 28, "ind": 27, "blocked": 0, "ext": 1}
    assert dec["solve"] == dec["ind"] + dec["blocked"] + dec["ext"]


def test_each_survivor_class_lands_in_its_region():
    d = diagnose({}, CRAFTED)
    assert d.killed == ("C_killed",)
    assert d.search_shortfall == ("K_killable",)
    assert d.instrument_gap == ("C_crash", "C_history", "C_step", "C_unclassified")
    assert d.needs_evidence == ("C_candidate",)
    assert d.proven_equivalent == ("C_proven",)


def test_decomposition_counts_and_identity_on_the_crafted_case():
    dec = decomposition(diagnose({}, CRAFTED))
    assert dec == {"solve": 7, "ind": 2, "blocked": 4, "ext": 1}
    assert dec["solve"] == dec["ind"] + dec["blocked"] + dec["ext"]


def test_decomposition_matches_the_a4_worked_example():
    r = TwoSignResidual(
        policy_id="crafted",
        universe=("K_done", "K_killable", "P_proven"),
        survivors=(
            Survivor("K_killable", "positive", "killable", (1,), "unresolved"),
            Survivor("P_proven", "positive", "proven_equivalent", None, "unresolved"),
        ),
        standing="complete",
    )
    d = diagnose({}, r)
    assert d.killed == ("K_done",)
    assert decomposition(d) == {"solve": 2, "ind": 2, "blocked": 0, "ext": 0}


def test_initially_split_is_universe_size_minus_initial_survivors():
    r = TwoSignResidual(policy_id="crafted", universe=CRAFTED_UNIVERSE, survivors=(), standing="complete")
    d = diagnose({"initial_survivors": len(CRAFTED_UNIVERSE) - 5}, r)
    assert d.initially_split == 5
    dec = decomposition(d)
    assert dec == {"solve": 3, "ind": 3, "blocked": 0, "ext": 0}
    assert dec["solve"] == dec["ind"] + dec["blocked"] + dec["ext"]


@pytest.mark.parametrize(
    "payload", [{}, {"initial_survivors": True}, {"initial_survivors": "3"}, {"initial_survivors": 9}]
)
def test_initially_split_is_zero_without_an_int_count_or_when_it_exceeds_the_universe(payload):
    assert diagnose(payload, CRAFTED).initially_split == 0


def test_survivors_keep_the_residual_order_within_their_region():
    r = TwoSignResidual(
        policy_id="crafted",
        universe=("A_candidate", "Z_candidate"),
        survivors=(
            Survivor("Z_candidate", "positive", "candidate_equivalent", None, "unresolved"),
            Survivor("A_candidate", "positive", "candidate_equivalent", None, "unresolved"),
        ),
        standing="complete",
    )
    assert diagnose({}, r).needs_evidence == ("Z_candidate", "A_candidate")


def test_an_unparsed_residual_gives_empty_regions():
    r = residual({}, {}, "clamp.py::clamp")
    assert r.standing == "unparsed"
    assert diagnose({}, r) == Regions((), (), (), (), (), (), 0)


def test_a_survivor_class_outside_the_mapping_raises_key_error():
    r = TwoSignResidual(
        policy_id="crafted",
        universe=("X_bogus",),
        survivors=(Survivor("X_bogus", "positive", "bogus", None, "unresolved"),),
        standing="complete",
    )
    with pytest.raises(KeyError):
        diagnose({}, r)
