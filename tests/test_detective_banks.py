"""Tests for uroboros/detective_banks.py: the Detective parsimony banks as Votes (L6, unit 1).

The mapping cases use hand-built ParsimonyLens values, so they do not depend on Detective's thresholds. One integration
case runs Detective's real static reader on a small source and checks the shape of what it returns."""

import pytest
from Detective.parsimony import ParsimonyLens

from uroboros import codes, detective_banks
from uroboros.detective_banks import Vote

MODULE = "shapes"
PATH = (MODULE, "area")


def _lens(name, vote, measured=True, raw=1, detail="d"):
    return ParsimonyLens(name, vote, raw, detail, measured=measured)


def test_a_measured_smell_votes_minus_one_with_extract_function():
    vote = detective_banks.lens_vote(PATH, _lens("complexity", -1, raw=9, detail="CC 9"))
    assert vote == Vote("complexity", PATH, "-1", "extract_function", "9", "CC 9")


@pytest.mark.parametrize("name", ["cohesion", "overload", "interface_width", "seam", "gamma_seam"])
def test_each_extract_lens_names_extract_function_for_a_smell(name):
    vote = detective_banks.lens_vote(PATH, _lens(name, -1))
    assert vote.code == "-1"
    assert vote.family == "extract_function"


def test_a_clean_and_a_no_opinion_vote_carry_no_family():
    assert detective_banks.lens_vote(PATH, _lens("complexity", 1)).code == "+1"
    assert detective_banks.lens_vote(PATH, _lens("complexity", 1)).family is None
    assert detective_banks.lens_vote(PATH, _lens("seam", 0)).code == "0"
    assert detective_banks.lens_vote(PATH, _lens("seam", 0)).family is None


def test_purity_carries_no_family_even_as_a_smell():
    vote = detective_banks.lens_vote(PATH, _lens("purity", -1, raw=False))
    assert vote.bank == "purity"
    assert vote.code == "-1"
    assert vote.family is None


def test_an_unmeasured_lens_is_unmeasured_never_its_abstaining_zero():
    vote = detective_banks.lens_vote(PATH, _lens("overload", 0, measured=False, detail="DOF proxy unavailable"))
    assert vote.code == "unmeasured"
    assert vote.family is None
    assert vote.detail == "DOF proxy unavailable"


def test_bank_names_follow_form_md_for_the_renamed_lenses():
    assert detective_banks.lens_vote(PATH, _lens("interface_width", 1)).bank == "interface width"
    assert detective_banks.lens_vote(PATH, _lens("gamma_seam", 1)).bank == "γ-seam"


def test_regime_is_a_named_non_measurement_with_the_live_profile_detail():
    vote = detective_banks.regime_vote(PATH)
    assert vote == Vote("regime", PATH, "unmeasured", None, "not read", "regime needs a live profile")


def test_regions_are_top_level_defs_and_class_methods_in_source_order():
    source = (
        "def first(a): return a\n"
        "class Box:\n"
        "    def put(self, x): return x\n"
        "    async def take(self): return 1\n"
        "    class Inner:\n"
        "        def hidden(self): return 2\n"
        "def last(): return 3\n"
    )
    found = [path for path, _node in detective_banks.regions(source, MODULE)]
    assert found == [
        (MODULE, "first"),
        (MODULE, "Box", "put"),
        (MODULE, "Box", "take"),
        (MODULE, "last"),
    ]


def test_votes_give_eight_banks_per_region_with_codes_from_the_table():
    source = "def area(w, h):\n    return w * h\n\ndef perimeter(w, h):\n    return 2 * (w + h)\n"
    result = detective_banks.votes(source, MODULE)
    assert len(result) == 2 * 8
    for vote in result:
        assert codes.is_code("taste_bank", vote.code)
        assert vote.code != "-1" or vote.family is not None
    assert [vote.region for vote in result[:8]] == [PATH] * 8
    assert result[7].bank == "regime"
    assert result[7].code == "unmeasured"
