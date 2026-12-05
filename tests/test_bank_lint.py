"""Tests for uroboros/bank_lint.py: the lint surface bank (L6, unit 6). Most cases inject a fake runner that returns ruff's
JSON; one case runs the pinned ruff for real, on a candidate with a known unused import."""

import json
import subprocess

from uroboros import bank_lint, codes

MODULE = "tidy"
SOURCE = (
    "import os\n"
    "\n"
    "def clean(x):\n"
    "    return x\n"
    "\n"
    "def dirty(x):\n"
    "    unused = 1\n"
    "    return x\n"
)


def _fake(stdout: str, returncode: int = 1):
    def run(command, **_kwargs):
        return subprocess.CompletedProcess(command, returncode, stdout=stdout, stderr="")

    return run


def _row(code: str, line: int) -> dict:
    return {"code": code, "location": {"row": line, "column": 1}, "end_location": {"row": line, "column": 1}}


def test_a_finding_in_a_region_span_votes_minus_one_with_lint_fix_and_lists_its_rule_and_line():
    run = _fake(json.dumps([_row("F841", 7)]))
    votes = {vote.region: vote for vote in bank_lint.votes(SOURCE, MODULE, run=run)}
    dirty = votes[(MODULE, "dirty")]
    assert dirty.bank == "lint surface"
    assert dirty.code == "-1"
    assert dirty.family == "lint_fix"
    assert dirty.detail == "F841 at line 7"
    assert votes[(MODULE, "clean")].code == "+1"


def test_no_finding_votes_plus_one_for_every_region():
    votes = bank_lint.votes(SOURCE, MODULE, run=_fake("[]", returncode=0))
    assert [vote.code for vote in votes] == ["+1", "+1"]
    assert all(vote.family is None for vote in votes)


def test_a_finding_on_a_decorator_line_counts_for_its_region():
    source = "def deco(f):\n    return f\n\n@deco\ndef wrapped(x):\n    return x\n"
    votes = {vote.region: vote for vote in bank_lint.votes(source, MODULE, run=_fake(json.dumps([_row("E999", 4)])))}
    assert votes[(MODULE, "wrapped")].code == "-1"


def test_ruff_that_cannot_run_leaves_every_region_unmeasured():
    def missing(command, **_kwargs):
        raise FileNotFoundError("uvx")

    votes = bank_lint.votes(SOURCE, MODULE, run=missing)
    assert [vote.code for vote in votes] == ["unmeasured", "unmeasured"]
    assert all(vote.family is None for vote in votes)


def test_ruff_that_fails_leaves_every_region_unmeasured():
    votes = bank_lint.votes(SOURCE, MODULE, run=_fake("", returncode=2))
    assert all(vote.code == "unmeasured" for vote in votes)
    assert "exit 2" in votes[0].detail


def test_ruff_output_that_is_not_json_leaves_every_region_unmeasured():
    votes = bank_lint.votes(SOURCE, MODULE, run=_fake("not json", returncode=1))
    assert all(vote.code == "unmeasured" for vote in votes)


def test_the_real_pinned_ruff_flags_the_unused_local_in_the_dirty_region():
    votes = {vote.region: vote for vote in bank_lint.votes(SOURCE, MODULE)}
    assert votes[(MODULE, "dirty")].code == "-1"
    assert votes[(MODULE, "dirty")].family == "lint_fix"
    assert "F841" in votes[(MODULE, "dirty")].detail
    assert votes[(MODULE, "clean")].code == "+1"


def test_every_vote_code_is_in_the_taste_bank_table():
    for vote in bank_lint.votes(SOURCE, MODULE, run=_fake("[]", returncode=0)):
        assert codes.is_code("taste_bank", vote.code)


def test_ruff_runs_isolated_so_no_stray_configuration_changes_the_rules():
    seen = []

    def record(command, **_kwargs):
        seen.append(command)
        return subprocess.CompletedProcess(command, 0, stdout="[]", stderr="")

    bank_lint.votes(SOURCE, MODULE, run=record)
    assert len(seen) == 1
    assert "--isolated" in seen[0]
    assert seen[0].index("--isolated") < seen[0].index("--select")
