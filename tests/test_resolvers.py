"""Tests for uroboros/resolvers.py: the resolvers in order, and κ (L4, unit 3)."""

import pytest

from uroboros import resolvers
from uroboros.rival_state import RivalState
from uroboros.separators import Plan, Probe, Separation


def state(rival_id, code, open_site=False):
    return RivalState(rival_id, code, open_site, "")


def probe(n):
    return Probe(("docs", "size"), (("n", n),), "expression", ())


def separation(rival_id, probes=()):
    return Separation(rival_id, "separating", "narrowing", tuple(probes), (), (), (), "")


def plan(*separations):
    return Plan(tuple(separations), (), 0, True)


def test_the_structural_states_are_settled_by_structure_and_have_no_corpus_or_answer():
    states = (state("a", "refuted_by_authority"), state("b", "observed"), state("c", "unreached"),
              state("d", "equivalent"))
    out = resolvers.resolve(states)
    assert [(r.rival_id, r.code, r.corpus, r.answer) for r in out] == [
        ("a", "settled_by_structure", "", None),
        ("b", "settled_by_structure", "", None),
        ("c", "settled_by_structure", "", None),
        ("d", "settled_by_structure", "", None),
    ]


def test_an_admissible_rival_is_never_folded_into_l_and_gets_no_resolution():
    assert resolvers.resolve((state("e", "admissible"),)) == ()


def test_an_open_question_reaches_the_corpus_unbuilt_and_is_pending_without_an_answer():
    [out] = resolvers.resolve((state("q", "open_question", True),))
    assert (out.code, out.corpus, out.answer) == ("pending_teacher", "corpus_unmeasured", None)


def test_an_open_question_with_an_answer_is_settled_by_the_teacher_with_that_answer():
    answer = resolvers.Answer("q", "chosen", "person")
    [out] = resolvers.resolve((state("q", "open_question", True),), (answer,))
    assert out.code == "settled_by_teacher"
    assert out.corpus == "corpus_unmeasured"
    assert out.answer == answer


def test_no_separator_bounded_and_out_of_scope_have_no_resolution():
    states = (state("a", "no_separator"), state("b", "bounded"), state("c", "out_of_scope"), state("e", "admissible"))
    assert resolvers.resolve(states) == ()


def test_resolutions_are_in_state_order():
    states = (state("q", "open_question", True), state("s", "observed"))
    assert [r.rival_id for r in resolvers.resolve(states)] == ["q", "s"]


def test_an_answer_for_a_rival_that_is_not_an_open_question_is_a_value_error():
    with pytest.raises(ValueError):
        resolvers.resolve((state("s", "observed"),), (resolvers.Answer("s", "target", "person"),))


def test_a_second_answer_for_one_rival_is_a_value_error():
    answers = (resolvers.Answer("q", "target", "person"), resolvers.Answer("q", "other", "operator"))
    with pytest.raises(ValueError):
        resolvers.resolve((state("q", "open_question", True),), answers)


def test_an_answer_names_its_choice_and_authority_from_the_fixed_sets():
    for choice in ("chosen", "target", "other"):
        assert resolvers.Answer("q", choice, "person").choice == choice
    with pytest.raises(ValueError):
        resolvers.Answer("q", "rival", "person")
    with pytest.raises(ValueError):
        resolvers.Answer("q", "both", "person")
    with pytest.raises(ValueError):
        resolvers.Answer("q", "target", "machine")


@pytest.mark.parametrize("authority", ["person", "operator"])
def test_a_teacher_answer_is_by_the_person_or_an_operator_in_their_place(authority):
    assert resolvers.Answer("q", "target", authority).authority == authority


@pytest.mark.parametrize("authority", ["brief", "machine", ""])
def test_the_brief_or_any_other_authority_is_refused_for_a_teacher_answer(authority):
    with pytest.raises(ValueError):
        resolvers.Answer("q", "target", authority)


def test_kappa_counts_the_pending_rivals_each_probe_separates_and_omits_zeros():
    p1, p2, p3 = probe(1), probe(2), probe(3)
    states = (state("a", "open_question", True), state("b", "open_question", True), state("c", "open_question", True))
    plan_ = plan(separation("a", (p1, p2)), separation("b", (p2,)), separation("c", ()))
    resolutions = resolvers.resolve(states, (resolvers.Answer("c", "target", "person"),))
    result = resolvers.kappa(plan_, states, resolutions)
    assert result == ((p1, 1), (p2, 2))


def test_an_answered_rival_does_not_count_towards_kappa():
    p1 = probe(1)
    states = (state("a", "open_question", True),)
    plan_ = plan(separation("a", (p1,)))
    answered = resolvers.resolve(states, (resolvers.Answer("a", "chosen", "person"),))
    assert resolvers.kappa(plan_, states, answered) == ()


def test_kappa_is_empty_when_nothing_is_pending():
    assert resolvers.kappa(plan(), (), ()) == ()


def test_a_resolution_with_no_state_is_a_value_error():
    with pytest.raises(ValueError):
        resolvers.kappa(plan(), (), (resolvers.Resolution("ghost", "pending_teacher", "corpus_unmeasured", None),))


def test_a_resolution_code_outside_the_table_is_refused():
    with pytest.raises(ValueError):
        resolvers.Resolution("q", "guessed", "", None)


def test_kappa_keeps_plan_order_of_probes():
    p1, p2 = probe(1), probe(2)
    states = (state("a", "open_question", True), state("b", "open_question", True))
    plan_ = plan(separation("a", (p2,)), separation("b", (p1, p2)))
    result = resolvers.kappa(plan_, states, resolvers.resolve(states))
    assert result == ((p2, 2), (p1, 1))


def test_kappa_takes_a_probe_whose_input_is_a_list_and_does_not_hash_it():
    listed = Probe(("docs", "total"), (("xs", [1, 2]),), "expression", ())
    states = (state("a", "open_question", True),)
    plan_ = plan(separation("a", (listed,)))
    assert resolvers.kappa(plan_, states, resolvers.resolve(states)) == ((listed, 1),)


def test_a_call_question_rival_is_pending_for_the_person_and_counts_in_kappa():
    """An input condition's rival is an open_question at a settled site: pending_teacher, and its probes carry κ."""
    states = (state("c", "open_question"),)
    [resolution] = resolvers.resolve(states)
    assert resolution.code == "pending_teacher"
    call = Separation("c", "separating", "call_question", (probe(1),), (), (), ((),), "", ("call_question",))
    assert resolvers.kappa(plan(call), states, (resolution,)) == ((probe(1), 1),)
