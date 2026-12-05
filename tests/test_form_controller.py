"""Tests for uroboros/form_controller.py: the interference verdicts (L6, unit 1). The rule is Detective's
controller_verdict, used exactly; these cases check the orientation, the exempt families, and the refusal of an unmapped
family."""

import pytest
from Detective.templates import TEMPLATE_GRAMMAR

from uroboros import codes, form_controller
from uroboros.detective_banks import Vote
from uroboros.form_controller import EXEMPT_DETAIL, FAMILY_BANKS, Fence, Verdict, verdicts

REGION = ("m", "f")
OTHER = ("m", "g")


def smell(bank, family, region=REGION):
    return Vote(bank, region, "-1", family, "raw", "detail")


def clean(bank, region=REGION):
    return Vote(bank, region, "+1", None, "raw", "detail")


def fence(family, region=REGION):
    return Fence(region, family, f"obligation for {family}")


def only(found):
    (verdict,) = found
    return verdict


def test_two_agreeing_parsimony_smells_are_constructive_extract_function():
    found = verdicts((smell("complexity", "extract_function"), smell("cohesion", "extract_function")))
    verdict = only(found)
    assert verdict == Verdict(
        REGION,
        "extract_function",
        "constructive",
        ("complexity", "cohesion"),
        (),
        "supports complexity, cohesion; 0 fence(s)",
    )


def test_one_parsimony_smell_is_ambiguous():
    verdict = only(verdicts((smell("complexity", "extract_function"),)))
    assert (verdict.family, verdict.code, verdict.supports) == ("extract_function", "ambiguous", ("complexity",))


def test_a_fence_with_two_smells_is_ambiguous():
    votes = (smell("complexity", "extract_function"), smell("seam", "extract_function"))
    verdict = only(verdicts(votes, (fence("extract_function"),)))
    assert (verdict.code, verdict.fences) == ("ambiguous", (fence("extract_function").warrant,))


def test_a_fence_alone_is_destructive():
    verdict = only(verdicts((), (fence("extract_function"),)))
    assert (verdict.family, verdict.code, verdict.supports) == ("extract_function", "destructive", ())


def test_one_naming_smell_is_constructive_rename_on_the_exemption():
    verdict = only(verdicts((smell("naming", "rename"),)))
    assert (verdict.family, verdict.code, verdict.detail) == ("rename", "constructive", EXEMPT_DETAIL)


def test_one_lint_smell_with_a_fence_is_destructive():
    verdict = only(verdicts((smell("lint surface", "lint_fix"),), (fence("lint_fix"),)))
    assert (verdict.family, verdict.code) == ("lint_fix", "destructive")


def test_paradigm_and_budget_smells_on_one_template_family_are_constructive():
    votes = (smell("language/paradigm fit", "memoize"), smell("budget", "memoize"))
    verdict = only(verdicts(votes))
    assert (verdict.family, verdict.code, verdict.supports) == (
        "memoize",
        "constructive",
        ("language/paradigm fit", "budget"),
    )


def test_clean_and_unmeasured_votes_give_one_silent_verdict():
    votes = (
        clean("complexity"),
        Vote("cohesion", REGION, "0", None, "raw", "detail"),
        Vote("budget", REGION, "unmeasured", None, "not read", "detail"),
    )
    verdict = only(verdicts(votes))
    assert verdict.family is None
    assert verdict.code == "silent"
    assert verdict.supports == () and verdict.fences == ()


def test_a_clean_vote_never_opposes_a_smell():
    votes = (smell("complexity", "extract_function"), clean("cohesion"))
    assert only(verdicts(votes)).code == "ambiguous"


def test_a_region_with_two_families_reports_both_in_family_order():
    votes = (
        smell("naming", "rename"),
        smell("complexity", "extract_function"),
        smell("cohesion", "extract_function"),
    )
    families = [verdict.family for verdict in verdicts(votes)]
    assert families == ["extract_function", "rename"]


def test_regions_are_reported_in_first_appearance_order():
    votes = (smell("complexity", "extract_function", OTHER), smell("complexity", "extract_function", REGION))
    assert [verdict.region for verdict in verdicts(votes)] == [OTHER, REGION]


def test_a_fence_on_a_region_with_no_votes_is_still_reported():
    verdict = only(verdicts((), (fence("rename", OTHER),)))
    assert (verdict.region, verdict.code) == (OTHER, "destructive")


def test_an_unmapped_family_on_a_vote_is_refused():
    with pytest.raises(ValueError, match="no bank mapping for move family"):
        verdicts((smell("mystery", "unmapped_family"),))


def test_an_unmapped_family_on_a_fence_is_refused():
    with pytest.raises(ValueError, match="no bank mapping for move family"):
        verdicts((), (fence("unmapped_family"),))


def test_every_template_transform_is_a_family_with_paradigm_and_budget_banks():
    for transform, _gate in TEMPLATE_GRAMMAR.values():
        assert FAMILY_BANKS[transform] == ("language/paradigm fit", "budget")


def test_exempt_families_are_exactly_lint_fix_rename_and_deduplicate():
    assert form_controller.EXEMPT == frozenset({"lint_fix", "rename", "deduplicate"})


def test_one_duplication_smell_is_constructive_deduplicate_on_the_exemption():
    verdict = only(verdicts((smell("duplication", "deduplicate"),)))
    assert (verdict.family, verdict.code, verdict.detail) == ("deduplicate", "constructive", EXEMPT_DETAIL)


def test_a_fence_still_makes_a_duplication_smell_destructive():
    verdict = only(verdicts((smell("duplication", "deduplicate"),), (fence("deduplicate"),)))
    assert (verdict.family, verdict.code) == ("deduplicate", "destructive")


def test_every_verdict_code_is_in_the_form_controller_table():
    votes = (smell("complexity", "extract_function"), smell("naming", "rename"))
    for verdict in verdicts(votes, (fence("deduplicate", OTHER),)):
        assert codes.is_code("form_controller", verdict.code)
