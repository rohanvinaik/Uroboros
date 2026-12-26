"""The σ̂ reading (uroboros.harness.sigma.reading, docs/BUILD.md §A2).

The real case is the recorded converge of clamp.py::clamp with its certificate (tests/fixtures/twosign/). The crafted
cases are converge-shape payloads built inline, for the cover standings and absences the recorded payload does not reach.
"""

import dataclasses
import json
from pathlib import Path

import pytest

from uroboros.harness.residual import residual
from uroboros.harness.sigma import SigmaReading, reading

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "twosign"
CANDIDATE = "BOUNDARY_b"


def _load(name: str) -> dict:
    return json.loads((FIXTURES / name).read_text())


def _converge(cover_standing, *, candidate=False, **count_fields):
    """A converge-shape payload for the function ``f::f``, with its cover standing and any count fields, and one
    candidate_equivalent survivor when ``candidate`` is set. Returns the payload and its residual."""
    candidates = [CANDIDATE] if candidate else []
    payload = {
        "policy_id": "10+neg.test",
        "decision": {
            "state": {
                "killable": [],
                "candidate_equivalent": candidates,
                "proven_equivalent": [],
                "crash_only": [],
                "history_dependent": [],
                "step_budget_divergent": [],
            }
        },
        "survivor_report": {"verdicts": [], "unclassified": []},
        "function_basis": {"obligations": {"mutation_dims": candidates}},
        "cover_standing": cover_standing,
        **count_fields,
    }
    certificates = {"f::f": {"standing": "incomplete", "modulo": {"candidate_equivalent": candidates, "crash_class": []}}}
    return payload, residual(payload, certificates, "f::f")


def test_real_converge_of_clamp_reads_sigma_hat_3_with_one_unproven():
    payload = _load("clamp_converge.json")
    r = residual(payload, _load("clamp_certificates.json"), "clamp.py::clamp")
    assert reading(payload, r) == SigmaReading(sigma_hat=3, unproven=1, why="full_matrix")


def test_sigma_hat_and_unproven_are_separate_fields_and_never_summed():
    payload = _load("clamp_converge.json")
    r = residual(payload, _load("clamp_certificates.json"), "clamp.py::clamp")
    result = reading(payload, r)
    assert result.sigma_hat == 3
    assert result.unproven == 1
    assert [f.name for f in dataclasses.fields(SigmaReading)] == ["sigma_hat", "unproven", "why"]


def test_partial_cover_gives_no_sigma_hat_and_names_the_standing():
    payload, r = _converge("first_killer", minimal_test_count=5)
    result = reading(payload, r)
    assert result.sigma_hat is None
    assert result.why == "partial_cover:first_killer"


def test_partial_cover_still_reports_the_unproven_count_beside_no_sigma_hat():
    payload, r = _converge("first_killer", candidate=True, minimal_test_count=5)
    result = reading(payload, r)
    assert result.sigma_hat is None
    assert result.unproven == 1


@pytest.mark.parametrize("count_fields", [{}, {"minimal_test_count": None}, {"minimal_test_count": True}])
def test_full_matrix_without_an_int_count_gives_no_sigma_hat(count_fields):
    payload, r = _converge("full_matrix", **count_fields)
    result = reading(payload, r)
    assert result.sigma_hat is None
    assert result.why == "no_count"


@pytest.mark.parametrize("cover_standing", [None, ""])
def test_missing_cover_standing_is_unparsed(cover_standing):
    payload, r = _converge(cover_standing, minimal_test_count=3)
    assert reading(payload, r) == SigmaReading(None, 0, "unparsed")


def test_unparsed_residual_reads_as_unparsed_whatever_the_payload_says():
    payload = {"policy_id": "p", "cover_standing": "full_matrix", "minimal_test_count": 3}
    r = residual(payload, {}, "f::f")
    assert r.standing == "unparsed"
    assert reading(payload, r) == SigmaReading(None, 0, "unparsed")
