"""Tests for uroboros/transition.py: the ladder of error kinds and the comparison of attempts by obligation identity
(L5, unit 2). Each case builds attempts from outcomes and checks the rung, the step, the protected set and the changes."""

import pytest

from uroboros import codes, transition
from uroboros.transition import Attempt, Outcome, compare, rung


def out(oid, code, test="t1"):
    return Outcome(test, oid, code)


def admitted(*outcomes):
    return Attempt("admitted", tuple(outcomes))


def test_a_compiler_refusal_is_rung_zero_whatever_the_outcomes():
    assert rung(Attempt("syntax", ())) == 0
    assert rung(Attempt("scope", (out("o1", "passed"),))) == 0


def test_an_unavailable_outcome_gives_no_rung():
    assert rung(admitted(out("o1", "passed"), out("o2", "unavailable"))) is None


def test_a_prerequisite_failure_or_an_unreached_outcome_is_rung_one():
    assert rung(admitted(out("o1", "prerequisite_failed"))) == 1
    assert rung(admitted(out("o1", "unreached"), out("o2", "passed"))) == 1


def test_a_contradiction_is_rung_two_and_a_clean_attempt_is_rung_three():
    assert rung(admitted(out("o1", "contradicted"), out("o2", "passed"))) == 2
    assert rung(admitted(out("o1", "passed"), out("o2", "passed"))) == 3


def test_unavailable_takes_precedence_over_a_contradiction():
    assert rung(admitted(out("o1", "contradicted"), out("o2", "unavailable"))) is None


def test_the_ladder_is_ordered_refusal_below_prerequisite_below_contradiction_below_pass():
    values = [transition.RUNGS[k] for k in
              ("compiler_refusal", "prerequisite_failure", "behavioural_contradiction", "pass")]
    assert values == sorted(values) and len(set(values)) == 4


def test_a_first_attempt_has_no_incumbent_so_no_step_and_no_protected_set():
    result = compare(None, admitted(out("o1", "passed"), out("o2", "contradicted")))
    assert result.step is None
    assert result.protected == frozenset()
    assert result.rungs == (None, 2)
    assert result.changes == (("o1", "gained"), ("o2", "still_open"))


def test_an_obligation_passing_only_on_the_candidate_is_gained():
    incumbent = admitted(out("o1", "contradicted"))
    candidate = admitted(out("o1", "passed"))
    result = compare(incumbent, candidate)
    assert result.changes == (("o1", "gained"),)
    assert result.step == "rung_up"


def test_a_protected_obligation_that_still_passes_is_preserved():
    incumbent = admitted(out("o1", "passed"), out("o2", "contradicted"))
    candidate = admitted(out("o1", "passed"), out("o2", "passed"))
    result = compare(incumbent, candidate)
    assert result.protected == frozenset({"o1"})
    assert dict(result.changes) == {"o1": "preserved", "o2": "gained"}


def test_a_protected_obligation_that_fails_on_the_candidate_is_lost():
    incumbent = admitted(out("o1", "passed"))
    candidate = admitted(out("o1", "contradicted"))
    result = compare(incumbent, candidate)
    assert result.protected == frozenset({"o1"})
    assert result.changes == (("o1", "lost"),)
    assert result.step == "rung_down"


def test_an_obligation_passed_on_a_different_basis_is_not_protected_so_it_cannot_be_lost():
    incumbent = admitted(out("o1", "passed", test="t1"))
    candidate = admitted(out("o1", "contradicted", test="t2"))
    result = compare(incumbent, candidate)
    assert result.protected == frozenset()
    assert result.changes == (("o1", "still_open"),)


def test_an_obligation_missing_from_the_candidate_is_not_protected():
    incumbent = admitted(out("o1", "passed"))
    result = compare(incumbent, Attempt("admitted", ()))
    assert result.protected == frozenset()
    assert result.changes == ()


def test_a_compiler_refusal_candidate_steps_down_the_ladder():
    incumbent = admitted(out("o1", "passed"))
    result = compare(incumbent, Attempt("syntax", ()))
    assert result.rungs == (3, 0)
    assert result.step == "rung_down"


def test_the_same_rung_is_same_rung():
    incumbent = admitted(out("o1", "contradicted"))
    candidate = admitted(out("o1", "contradicted"))
    result = compare(incumbent, candidate)
    assert result.step == "same_rung"
    assert result.changes == (("o1", "still_open"),)


def test_a_rung_that_is_undefined_gives_no_step():
    result = compare(admitted(out("o1", "passed")), admitted(out("o1", "unavailable")))
    assert result.rungs == (3, None)
    assert result.step is None


def test_changes_are_sorted_by_obligation_id():
    incumbent = admitted(out("b", "passed"), out("a", "passed"))
    candidate = admitted(out("c", "passed"), out("a", "passed"), out("b", "passed"))
    result = compare(incumbent, candidate)
    assert [oid for oid, _ in result.changes] == ["a", "b", "c"]


def test_an_obligation_with_mixed_outcomes_does_not_pass():
    incumbent = admitted(out("o1", "passed", test="t1"), out("o1", "contradicted", test="t2"))
    candidate = admitted(out("o1", "passed", test="t1"), out("o1", "contradicted", test="t2"))
    result = compare(incumbent, candidate)
    assert result.protected == frozenset({"o1"})
    assert result.changes == (("o1", "still_open"),)


def test_every_code_emitted_is_in_the_comparator_table():
    emitted = set()
    cases = [
        (None, admitted(out("o1", "passed"))),
        (admitted(out("o1", "contradicted")), admitted(out("o1", "passed"))),
        (admitted(out("o1", "passed")), admitted(out("o1", "contradicted"))),
        (admitted(out("o1", "contradicted")), admitted(out("o1", "contradicted"))),
        (admitted(out("o1", "contradicted"), out("o2", "passed")), admitted(out("o1", "passed"), out("o2", "passed"))),
    ]
    for incumbent, candidate in cases:
        result = compare(incumbent, candidate)
        emitted.update(code for _, code in result.changes)
        if result.step is not None:
            emitted.add(result.step)
    assert emitted <= set(codes.codes_of("comparator"))
    assert {"gained", "preserved", "lost", "still_open", "rung_up", "same_rung", "rung_down"} <= emitted


@pytest.mark.parametrize("code", ["unknown", "pass"])
def test_an_unknown_observer_code_is_refused(code):
    with pytest.raises(ValueError):
        Outcome("t1", "o1", code)


def test_an_admitted_attempt_with_no_outcomes_has_no_behaviour_verdict():
    assert rung(Attempt("admitted", ())) is None


def test_no_outcomes_on_either_side_gives_no_step():
    result = compare(admitted(out("o1", "passed")), Attempt("admitted", ()))
    assert result.rungs == (3, None)
    assert result.step is None


def test_an_unavailable_candidate_has_no_changes_and_no_step():
    result = compare(admitted(out("o1", "passed")), admitted(out("o1", "unavailable")))
    assert result.changes == ()
    assert result.step is None
    assert result.protected == frozenset({"o1"})


def test_a_candidate_with_no_outcomes_has_no_changes():
    result = compare(admitted(out("o1", "passed")), Attempt("admitted", ()))
    assert result.changes == ()
    assert result.step is None


def test_a_new_test_does_not_remove_the_protection_of_an_old_one():
    incumbent = admitted(out("o1", "passed", test="t1"))
    candidate = admitted(out("o1", "passed", test="t1"), out("o1", "contradicted", test="t2"))
    result = compare(incumbent, candidate)
    assert result.protected == frozenset({"o1"})
    assert result.changes == (("o1", "still_open"),)


def test_a_protected_test_that_fails_is_lost_even_beside_a_new_passing_test():
    incumbent = admitted(out("o1", "passed", test="t1"))
    candidate = admitted(out("o1", "contradicted", test="t1"), out("o1", "passed", test="t2"))
    result = compare(incumbent, candidate)
    assert result.changes == (("o1", "lost"),)


def test_a_preserved_obligation_writes_its_reason_with_its_protected_tests():
    incumbent = admitted(out("o1", "passed", test="t1"), out("o1", "passed", test="t0"))
    candidate = admitted(out("o1", "passed", test="t1"), out("o1", "passed", test="t0"), out("o1", "passed", test="t2"))
    result = compare(incumbent, candidate)
    assert dict(result.changes) == {"o1": "preserved"}
    assert result.reasons == (("o1", "passed by the incumbent and the candidate on t0, t1"),)


def test_only_preserved_obligations_have_reasons():
    incumbent = admitted(out("o1", "passed"), out("o2", "contradicted"))
    candidate = admitted(out("o1", "passed"), out("o2", "passed"))
    result = compare(incumbent, candidate)
    assert [oid for oid, _ in result.reasons] == ["o1"]


def test_with_no_incumbent_the_step_is_taken_against_the_previous_attempt_and_the_changes_are_not():
    refused = Attempt("scope", ())
    moved = compare(None, admitted(out("o1", "contradicted")), step_base=refused)
    assert moved.step == "rung_up" and moved.rungs == (0, 2) and moved.protected == frozenset()
    assert moved.changes == (("o1", "still_open"),)
    assert compare(None, admitted(out("o1", "passed")), step_base=refused).changes == (("o1", "gained"),)
    assert compare(None, Attempt("syntax", ()), step_base=refused).step == "same_rung"
    assert compare(None, Attempt("syntax", ())).step is None


def test_an_incumbent_takes_the_step_from_itself_whatever_the_step_base():
    moved = compare(admitted(out("o1", "contradicted")), admitted(out("o1", "passed")), step_base=Attempt("scope", ()))
    assert moved.step == "rung_up" and moved.rungs == (2, 3)
    assert compare(admitted(out("o1", "passed")), admitted(out("o1", "contradicted")), step_base=Attempt("scope", ())).step == "rung_down"
