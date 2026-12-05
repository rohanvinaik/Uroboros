"""The σ-derived limits, counters, reply allowance and instrument ceiling (uroboros/budget.py)."""

import dataclasses

import pytest

from uroboros import budget, separators
from uroboros.brief import read_brief
from uroboros.obligations import Obligation, Provenance
from uroboros.operators import Generated, Rival
from uroboros.scope import Scope, Unit
from uroboros.separators import Probe, Separation
from uroboros.terms import Lit, Op, Role

CEILING = 500
INT = "int"
DECLARATIONS = """
def size(n: int) -> int: ...
def pick(a: int) -> int: ...
"""


def _probe(name: str, value: int) -> Probe:
    return Probe(("docs", name), (("n", value),), "expression", ())


def _separation(rival_id: str, probes: tuple[Probe, ...], directions: tuple[str, ...], code: str = "separating") -> Separation:
    fenced = "fence" in directions
    direction = ("fence" if fenced else "narrowing") if code == "separating" else None
    return Separation(rival_id, code, direction, probes, (), (), (), "synthetic", directions)


def _plan(separations: tuple[Separation, ...], exact: bool = True) -> separators.Plan:
    cover = tuple(p for s in separations for p in s.probes)[:1]
    return separators.Plan(separations, cover, len(cover), exact)


def _ob(name: str, body) -> Obligation:
    return Obligation("o1", "required", body, Scope(Unit("function", ("docs", name))), "known", Provenance("brief", (0, 5)))


def _eq(left, right):
    return Op("eq", (left, right))


def _result():
    return Role("result", INT)


def _hand(target: Obligation, varied, number: int) -> Generated:
    """A generated rival built by hand, as in test_separators: the target with its body replaced."""
    rival_ob = dataclasses.replace(target, body=varied, id=f"{target.id}~{number}")
    rival = Rival(f"hand:{target.id}:body:{number}", "hand", "test", target.id, "body", rival_ob, (), "by hand")
    return Generated("generated", "hand", target.id, rival, "by hand")


def _real_plan(ceiling: int) -> separators.Plan:
    brief = read_brief("A size.", "docs", DECLARATIONS)
    target = _ob("size", Op("in", (_result(), Lit((1, 2)))))
    fence = _eq(_result(), Op("ifelse", (_eq(Role("n", INT), Lit(0)), Lit(3), Lit(1))))
    narrowing = _eq(_result(), Lit(1))
    return separators.plan((target,), (_hand(target, fence, 1), _hand(target, narrowing, 2)), brief, ceiling)


# The ceiling.

def test_a_flag_declares_the_ceiling_and_says_so():
    assert budget.ceiling(7, {}) == budget.Ceiling(7, "flag")


def test_the_flag_wins_over_the_environment():
    assert budget.ceiling(3, {"UROBOROS_CEILING": "9"}) == budget.Ceiling(3, "flag")


def test_the_environment_declares_the_ceiling_when_no_flag_is_given():
    assert budget.ceiling(None, {"UROBOROS_CEILING": "12"}) == budget.Ceiling(12, "env")


@pytest.mark.parametrize("flag", [0, -1])
def test_a_flag_that_is_not_a_positive_integer_is_refused_and_does_not_fall_back_to_the_environment(flag):
    with pytest.raises(ValueError, match="positive integer"):
        budget.ceiling(flag, {"UROBOROS_CEILING": "9"})


@pytest.mark.parametrize("raw", ["0", "-4", "many", ""])
def test_an_environment_value_that_is_not_a_positive_integer_is_refused(raw):
    with pytest.raises(ValueError, match="UROBOROS_CEILING"):
        budget.ceiling(None, {"UROBOROS_CEILING": raw})


def test_no_flag_and_no_environment_is_refused_naming_both_ways_to_declare_it():
    with pytest.raises(ValueError) as error:
        budget.ceiling(None, {})
    message = str(error.value)
    assert "flag" in message and "UROBOROS_CEILING" in message and "no default" in message


def test_a_bool_is_not_a_ceiling():
    with pytest.raises(ValueError):
        budget.ceiling(True, {})  # type: ignore[arg-type]


def test_the_ceiling_source_is_flag_or_env_only():
    with pytest.raises(ValueError):
        budget.Ceiling(1, "default")


# sigma remaining.

def test_sigma_remaining_is_the_minimum_cover_of_the_separating_rivals():
    p1, p2 = _probe("a", 1), _probe("b", 2)
    rivals = (
        _separation("A", (p1,), ("narrowing",)),
        _separation("B", (p2,), ("narrowing",)),
        _separation("C", (p1, p2), ("fence", "narrowing")),
    )
    assert budget.sigma_remaining(_plan(rivals), frozenset(), 50) == (2, True)


def test_refuting_rivals_shrinks_sigma_remaining():
    p1, p2 = _probe("a", 1), _probe("b", 2)
    rivals = (
        _separation("A", (p1,), ("narrowing",)),
        _separation("B", (p2,), ("narrowing",)),
        _separation("C", (p1, p2), ("fence", "narrowing")),
    )
    plan = _plan(rivals)
    assert budget.sigma_remaining(plan, frozenset({"A"}), 50) == (2, True)
    assert budget.sigma_remaining(plan, frozenset({"A", "B"}), 50) == (1, True)
    assert budget.sigma_remaining(plan, frozenset({"A", "B", "C"}), 50) == (0, True)


def test_a_fence_rival_is_covered_only_by_its_fencing_probe():
    p1, p2 = _probe("a", 1), _probe("b", 2)
    fence_at_p2 = _separation("F", (p1, p2), ("narrowing", "fence"))
    assert budget.sigma_remaining(_plan((fence_at_p2,)), frozenset(), 50) == (1, True)
    other = _separation("G", (p1,), ("narrowing",))
    assert budget.sigma_remaining(_plan((fence_at_p2, other)), frozenset(), 50) == (2, True)


def test_bounded_and_agreeing_rivals_are_not_in_the_cover():
    p1 = _probe("a", 1)
    rivals = (_separation("A", (p1,), ("narrowing",)), _separation("X", (), (), code="bounded"))
    assert budget.sigma_remaining(_plan(rivals), frozenset(), 50) == (1, True)


def test_a_cut_cover_search_is_not_exact():
    p1, p2 = _probe("a", 1), _probe("b", 2)
    rivals = (_separation("A", (p1,), ("narrowing",)), _separation("B", (p2,), ("narrowing",)))
    size, exact = budget.sigma_remaining(_plan(rivals), frozenset(), 1)
    assert (size, exact) == (2, False)


def test_an_inexact_plan_makes_sigma_remaining_inexact():
    p1 = _probe("a", 1)
    assert budget.sigma_remaining(_plan((_separation("A", (p1,), ("narrowing",)),), exact=False), frozenset(), 50) == (1, False)


def test_sigma_remaining_of_a_real_plan_is_the_planners_sigma_and_drops_when_a_rival_is_refuted():
    plan = _real_plan(CEILING)
    assert plan.exact and plan.sigma >= 1
    assert all(s.code == "separating" for s in plan.separations)
    assert budget.sigma_remaining(plan, frozenset(), CEILING) == (plan.sigma, True)
    refuted = frozenset(s.rival_id for s in plan.separations if s.direction == "fence")
    assert budget.sigma_remaining(plan, refuted, CEILING)[0] <= plan.sigma


def test_the_ceiling_for_sigma_remaining_is_at_least_one():
    with pytest.raises(ValueError):
        budget.sigma_remaining(_plan(()), frozenset(), 0)


# Counters and stop rules.

def test_a_progressing_attempt_resets_its_counter_and_a_non_progressing_one_counts_up():
    counters = budget.Counters()
    counters = budget.after_construction(counters, progressed=False)
    counters = budget.after_construction(counters, progressed=False)
    assert counters.construction == 2
    assert budget.after_construction(counters, progressed=True).construction == 0


def test_each_counter_moves_only_its_own_field():
    counters = budget.after_reading(budget.Counters(construction=3, form=4), progressed=False)
    assert counters == budget.Counters(construction=3, reading=1, form=4)
    assert budget.after_form(counters, progressed=False).form == 5
    assert budget.after_construction(counters, progressed=True) == budget.Counters(0, 1, 4)


def test_construction_stops_after_as_many_non_progress_attempts_as_sigma_remaining():
    assert not budget.construction_exhausted(budget.Counters(construction=2), 3)
    assert budget.construction_exhausted(budget.Counters(construction=3), 3)


def test_with_nothing_remaining_one_non_progress_attempt_ends_the_phase():
    assert not budget.construction_exhausted(budget.Counters(construction=0), 0)
    assert budget.construction_exhausted(budget.Counters(construction=1), 0)
    assert budget.reading_exhausted(budget.Counters(reading=1), 0)
    assert budget.form_exhausted(budget.Counters(form=1), 0)


def test_reading_and_form_stop_at_their_own_counts():
    assert budget.reading_exhausted(budget.Counters(reading=2), 2)
    assert not budget.reading_exhausted(budget.Counters(reading=1), 2)
    assert budget.form_exhausted(budget.Counters(form=1), 1)
    assert not budget.form_exhausted(budget.Counters(form=0), 1)


def test_a_negative_remaining_count_is_refused():
    with pytest.raises(ValueError):
        budget.construction_exhausted(budget.Counters(), -1)


# The reply allowance.

@pytest.mark.parametrize(("request_text", "allowance"), [("", 0), ("a", 1), ("abc", 3), ("x" * 9, 9), ("x" * 400, 400)])
def test_the_reply_allowance_is_one_token_per_character_of_the_slots_and_checks_text(request_text, allowance):
    assert budget.reply_allowance(request_text) == allowance


def test_the_reply_allowance_grows_with_the_slots_text_and_is_a_function_of_it_alone_so_a_retry_gets_the_same():
    assert budget.reply_allowance("x" * 300) > budget.reply_allowance("x" * 3)
    assert budget.reply_allowance("same request") == budget.reply_allowance("same request")
