"""Taste is optional guidance whose rewrites must earn their acceptance.

These obligations exercise the machine-facing plan contract: an absent read is
not a clean function; neither stale certificates nor ambiguous judgments arm a
rewrite; behavior preservation and measured improvement are separate requirements.
The tests use the actual CLI row shape, including details without invented norms.
"""

from copy import deepcopy

import pytest

from uroboros.harness import taste


def read(**changes):
    row = {
        "region": "example.py::f",
        "verdict": "CONSTRUCTIVE",
        "reason": "no_template",
        "status": "pinned",
        "clean": "not_clean",
        "agreement": 2,
        "template": None,
        "move": None,
        "gate": None,
        "template_evidence": None,
        "cost": 8.0,
        "cost_provenance": "static_dof_proxy",
        "judgment": None,
        "smells": [
            {"lens": "complexity", "detail": "cognitive complexity 17 exceeds the measured norm"},
            {"lens": "cohesion", "detail": "2 independent computations share a body"},
        ],
        "unmeasured": [],
        "next_command": None,
    }
    return {**row, **changes}


def plan(*rows):
    return {
        "kind": "plan",
        "scope": "example.py",
        "regions": len(rows),
        "funded": [row for row in rows if row["reason"] == "funded"],
        "excluded": [row for row in rows if row["reason"] != "funded"],
        "fences_note": "form-censor spine unbuilt",
    }


def clean(**changes):
    return read(**{"verdict": "SILENT", "reason": "silent", "clean": "clean", "agreement": 0, "smells": [], **changes})


def templated(**changes):
    return read(**{
        "template": "loop_invariant_recompute",
        "move": "hoist_invariant",
        "gate": "receipt + verify-rewrite + paired budget",
        "reason": "funded",
        "template_evidence": "line 4: the expression does not read the loop variable",
        **changes,
    })


def test_regions_preserves_the_entire_row_and_nested_qualname_without_aliasing():
    row = read(region="example.py::outer.inner", future_evidence={"values": [1]})
    result = taste.regions(plan(row))
    assert result == {"outer.inner": row}
    result["outer.inner"]["smells"][0]["detail"] = "changed by caller"
    result["outer.inner"]["future_evidence"]["values"].append(2)
    assert row["smells"][0]["detail"] != "changed by caller"
    assert row["future_evidence"] == {"values": [1]}


def test_empty_refused_missing_and_partial_plans_are_different_outcomes():
    assert taste.regions(plan()) == {}
    assert taste.regions(None) == "plan_invalid"
    assert taste.regions({"kind": "plan", "regions": 0}) == "plan_rows_missing"
    assert taste.regions({"verdict": "REFUSED", "reason": "regime_conflict"}) == "plan_refused:regime_conflict"
    assert taste.regions({**plan(read()), "regions": 2}) == "plan_count_mismatch"
    assert taste.regions({**plan(), "regions": False}) == "plan_count_invalid"


def test_regions_refuses_colliding_names_and_never_returns_a_partial_map():
    assert taste.regions(plan(read(), read(region="other.py::f"))) == "plan_qualname_collision"
    broken = read(region="no_separator")
    assert taste.regions(plan(read(), broken)) == "plan_region_invalid"
    inconsistent = {**plan(read()), "funded": [read()], "excluded": []}
    assert taste.regions(inconsistent) == "plan_bucket_conflict"


@pytest.mark.parametrize("field,value", [
    ("smells", None), ("unmeasured", None), ("status", None), ("template", []),
    ("judgment", {}), ("move", []), ("next_command", {}),
])
def test_malformed_rows_are_reported_without_raising(field, value):
    row = read(**{field: value})
    assert isinstance(taste.regions(plan(row)), str)
    assert taste.next_move(row) == "report"
    assert taste.guidance(row) == ""


def test_unknown_claims_are_preserved_for_reporting_never_interpreted_as_permission():
    row = read(verdict="FUTURE_VERDICT", status="future_status")
    assert taste.regions(plan(row)) == {"f": row}
    assert taste.next_move(row) == "report"


@pytest.mark.parametrize("status", [
    "pinned_incomplete", "refused", "pinned_stale", "pinned_unverified", "unpinned",
    "measurement_invalid", "floor_failing", "future_status",
])
def test_no_noncurrent_behavior_status_can_arm_a_question_or_rewrite(status):
    assert taste.next_move(read(status=status)) == "report"
    assert taste.next_move(read(status=status, verdict="AMBIGUOUS", reason="escalated")) == "report"


def test_clean_silence_leave_judgment_and_fence_leave_the_baseline_alone():
    assert taste.next_move(clean()) == "leave"
    assert taste.next_move(read(judgment="leave", reason="judged_leave")) == "leave"
    assert taste.next_move(read(verdict="DESTRUCTIVE", reason="fenced")) == "leave"


def test_unread_silence_and_an_unmeasured_axis_are_not_clean():
    assert taste.next_move(clean(clean="unread", unmeasured=["overload"])) == "report"
    assert taste.next_move(read(unmeasured=["purity"])) == "report"
    assert isinstance(taste.regions(plan(clean(unmeasured=["overload"]))), str)
    assert isinstance(taste.regions(plan(read(unmeasured=["complexity"]))), str)


@pytest.mark.parametrize("judgment", [None, "", "reopened_digest", "reopened_verdict"])
def test_an_actionable_ambiguity_asks_when_no_judgment_still_stands(judgment):
    row = read(verdict="AMBIGUOUS", reason="escalated", judgment=judgment)
    assert taste.next_move(row) == "ask"
    assert "complexity" in taste.guidance(row)


def test_only_exact_standing_proceed_answers_the_ambiguity():
    row = read(verdict="AMBIGUOUS", judgment="proceed")
    assert taste.next_move(row) == "rewrite"
    for judgment in ("PROCEED", "disposition_unknown", "probably_proceed"):
        assert taste.next_move({**row, "judgment": judgment}) == "report"


def test_no_template_is_the_authorized_extension_but_other_exclusions_remain():
    assert taste.next_move(read()) == "rewrite"
    assert taste.next_move(templated()) == "rewrite"
    for reason in ("no_gate", "unpriced", "over_budget", "future_reason"):
        assert taste.next_move(templated(reason=reason)) == "report"


def test_a_named_decomposition_that_introduces_functions_is_a_contract_change():
    row = read(reason="funded", template="split", move="extract", gate="decompose --apply")
    assert taste.next_move(row) == "report"
    assert taste.improvement(row, clean(), {"verdict": "PRESERVED"}, True) == "contract_change"


def test_guidance_carries_actual_evidence_without_telling_the_model_to_run_tools():
    row = templated()
    message = taste.guidance(row)
    assert row["template_evidence"] in message
    assert all(smell["detail"] in message for smell in row["smells"])
    assert "hoist invariant" in message
    assert "paired opcode budget" in message
    assert "function signature" in message
    assert "Return only the requested AST reply" in message
    assert taste.guidance(clean()) == ""


@pytest.mark.parametrize("verdict,outcome", [
    ("CHANGED", "behavior_changed"),
    ("UNREVIEWED", "behavior_unreviewed"),
    ("ABSTAIN", "verification_abstained"),
    ("INVALID_RECEIPT", "receipt_invalid"),
    ("STALE_RECEIPT", "receipt_stale"),
    ("BASIS_MOVED", "basis_moved"),
    ("POLICY_MOVED", "policy_moved"),
    ("FUTURE", "verification_unknown"),
])
def test_preservation_endings_survive_even_when_no_after_read_was_made(verdict, outcome):
    assert taste.improvement(read(), None, {"verdict": verdict}, False) == outcome


def test_preservation_certification_identity_and_measurement_are_separate_requirements():
    before, after = read(), clean()
    assert taste.improvement(before, after, None, True) == "verification_unavailable"
    assert taste.improvement(before, after, {"verdict": "PRESERVED"}, None) == "certification_unavailable"
    assert taste.improvement(before, after, {"verdict": "PRESERVED"}, False) == "not_certified"
    assert taste.improvement(before, None, {"verdict": "PRESERVED"}, True) == "after_missing"
    assert taste.improvement(before, after, {"verdict": "PRESERVED"}, True, False) == "contract_change"
    assert taste.improvement(before, after, {"verdict": "PRESERVED"}, True, None) == "interface_unverified"
    assert taste.improvement(before, clean(region="other.py::f"), {"verdict": "PRESERVED"}, True) == "region_changed"
    assert taste.improvement(before, clean(status="pinned_stale"), {"verdict": "PRESERVED"}, True) == "after_not_pinned"


def test_a_lost_measurement_cannot_discharge_a_concern():
    after = clean(clean="unread", unmeasured=["complexity"])
    assert taste.improvement(read(), after, {"verdict": "PRESERVED"}, True) == "after_unmeasured"


def test_no_template_rewrite_must_strictly_reduce_the_objection_set():
    before = read()
    after = read(verdict="AMBIGUOUS", reason="escalated", agreement=1, smells=[before["smells"][0]])
    assert taste.improvement(before, after, {"verdict": "PRESERVED"}, True) == "improved"
    assert taste.improvement(before, deepcopy(before), {"verdict": "PRESERVED"}, True) == "not_improved"
    replaced = read(smells=[{"lens": "purity", "detail": "new mutation"}], agreement=1)
    assert taste.improvement(before, replaced, {"verdict": "PRESERVED"}, True) == "new_objection"


@pytest.mark.parametrize("disposition,outcome", [
    ("refund", "improved"), ("parity", "improved"),
    ("regression", "budget_regression"), ("unmeasurable", "budget_unmeasurable"),
    ("inadmissible", "budget_inadmissible"), ("future", "budget_unknown"),
])
def test_a_template_keeps_the_paired_budget_gate_it_names(disposition, outcome):
    verification = {"verdict": "PRESERVED", "budget": {"disposition": disposition}}
    assert taste.improvement(templated(), clean(), verification, True) == outcome


def test_a_missing_budget_or_another_recognized_template_cannot_prove_discharge():
    before = templated()
    assert taste.improvement(before, clean(), {"verdict": "PRESERVED"}, True) == "budget_missing"
    verification = {"verdict": "PRESERVED", "budget": {"disposition": "parity"}}
    assert taste.improvement(before, before, verification, True) == "template_not_discharged"
    after = read(template="manual_index_iteration", gate=before["gate"], reason="funded")
    assert taste.improvement(before, after, verification, True) == "template_not_discharged"


def test_an_after_fence_cannot_become_an_improvement():
    after = read(verdict="DESTRUCTIVE", reason="fenced")
    assert taste.improvement(read(), after, {"verdict": "PRESERVED"}, True) == "taste_fenced"


def test_an_improvement_does_not_override_a_declined_or_unanswered_judgment():
    verification = {"verdict": "PRESERVED"}
    declined = read(judgment="leave", reason="judged_leave")
    unanswered = read(verdict="AMBIGUOUS", reason="escalated")
    assert taste.improvement(declined, clean(), verification, True) == "taste_declined"
    assert taste.improvement(unanswered, clean(), verification, True) == "judgment_required"
    answered = read(verdict="AMBIGUOUS", judgment="proceed")
    assert taste.improvement(answered, clean(), verification, True) == "improved"


def test_an_unfunded_or_ungated_move_cannot_enter_through_acceptance():
    verification = {"verdict": "PRESERVED", "budget": {"disposition": "parity"}}
    for reason in ("no_gate", "unpriced", "over_budget"):
        assert taste.improvement(templated(reason=reason), clean(), verification, True) == f"before_excluded:{reason}"


def test_duplicate_lenses_or_clean_claims_with_objections_are_malformed():
    row = read()
    row["smells"].append(deepcopy(row["smells"][0]))
    assert taste.regions(plan(row)) == "plan_lens_duplicate"
    assert taste.improvement(read(), read(clean="clean"), {"verdict": "PRESERVED"}, True) == "after_invalid"
