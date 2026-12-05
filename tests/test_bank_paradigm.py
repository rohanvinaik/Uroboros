"""Tests for uroboros/bank_paradigm.py: the language/paradigm-fit bank (L6, unit 2). The recognizers are Detective's; these
cases check the vote rule: a match is −1 with the template's transform as family, no match is 0, a raising recognizer is
unmeasured."""

import ast
from typing import cast

from uroboros import bank_paradigm, codes

MODULE = "scan"
INDEXED = (
    "def total(xs):\n"
    "    acc = 0\n"
    "    for i in range(len(xs)):\n"
    "        acc += xs[i]\n"
    "    return acc\n"
)
PLAIN = "def area(w, h):\n    return w * h\n"


def test_a_matched_template_votes_minus_one_with_its_transform_as_family():
    (vote,) = bank_paradigm.votes(INDEXED, MODULE)
    assert vote.bank == "language/paradigm fit"
    assert vote.region == (MODULE, "total")
    assert vote.code == "-1"
    assert vote.family == "direct_iteration"
    assert vote.raw == "manual_index_iteration"
    assert vote.detail == "line 4: manual_index_iteration (xs[i] under range(len(xs)))"


def test_no_matched_template_votes_zero_and_is_not_evidence_of_fit():
    (vote,) = bank_paradigm.votes(PLAIN, MODULE)
    assert vote.code == "0"
    assert vote.family is None
    assert vote.raw == "no template matched"


def test_every_vote_code_is_in_the_taste_bank_table():
    for source in (INDEXED, PLAIN):
        for vote in bank_paradigm.votes(source, MODULE):
            assert codes.is_code("taste_bank", vote.code)


def test_a_raising_recognizer_is_unmeasured_never_a_verdict(monkeypatch):
    def broken(_node):
        raise RuntimeError("boom")

    monkeypatch.setattr(bank_paradigm, "template_matches", broken)
    (vote,) = bank_paradigm.votes(PLAIN, MODULE)
    assert vote.code == "unmeasured"
    assert vote.family is None
    assert "boom" in vote.detail


def test_family_names_the_first_match_and_none_when_nothing_matches():
    node = cast(ast.FunctionDef, ast.parse(INDEXED).body[0])
    assert bank_paradigm.family(node) == "direct_iteration"
    assert bank_paradigm.family(cast(ast.FunctionDef, ast.parse(PLAIN).body[0])) is None
