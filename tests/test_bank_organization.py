"""Tests for uroboros/bank_organization.py: the organization bank (L6, unit 5). In the single-module build every region is
unmeasured, with the approved detail naming the multi-module phase."""

from uroboros import bank_organization, codes

MODULE = "layout"
SOURCE = "def a(x):\n    return x\n\nclass Box:\n    def put(self, v):\n        return v\n"


def test_every_region_is_unmeasured_with_the_multi_module_detail():
    votes = bank_organization.votes(SOURCE, MODULE)
    assert [vote.region for vote in votes] == [(MODULE, "a"), (MODULE, "Box", "put")]
    for vote in votes:
        assert vote.bank == "organization"
        assert vote.code == "unmeasured"
        assert vote.family is None
        assert vote.raw == "not read"
        assert vote.detail.startswith("the declarations fix placement in a single-module build")
        assert "L8" in vote.detail


def test_the_code_is_in_the_taste_bank_table():
    for vote in bank_organization.votes(SOURCE, MODULE):
        assert codes.is_code("taste_bank", vote.code)


def test_the_docstring_explains_the_ruled_zero_as_the_not_measured_code():
    doc = bank_organization.__doc__
    assert doc is not None
    assert "not-measured zero" in doc
    assert "never render identically" in doc
    assert "Rohan's ruling" not in doc
