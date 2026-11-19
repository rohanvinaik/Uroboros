"""Instrument regressions use scripted modules, never model outputs."""

import json
from pathlib import Path

import pytest

import breadth_verify as verify


def task(name):
    manifest, cases = verify.frozen()
    return next(row for row in manifest["tasks"] if row["task"] == name), cases[name]


def test_frozen_workload_covers_both_entry_points_and_scopes():
    manifest, cases = verify.frozen()
    assert len(cases) == 8
    assert {scope: sum(row["scope"] == scope for row in manifest["tasks"])
            for scope in ("single_unit", "unary_project")} == {"single_unit": 4, "unary_project": 4}
    for row in manifest["tasks"]:
        cases_for_task = cases[row["task"]]
        args = manifest["conditions"]["arguments"][row["scope"]]
        brief = row["brief"]["path"]
        assert "{brief}" in args and Path(brief).suffix == (".json" if row["scope"] == "single_unit" else ".txt")
        assert not any("cases" in token or "verify" in token for token in args)
        assert any("returns" in case for case in cases_for_task)
        assert any(case.get("raises") or case.get("exit") == 2 for case in cases_for_task)


@pytest.fixture
def sandbox():
    if not verify.sandbox_ready():
        pytest.skip("macOS sandbox-exec unavailable")


@pytest.mark.parametrize(("body", "expected"), [
    ("return 0", "passed"),
    ("return False", "failed"),
    ("values.append(1)\n    return 0", "failed"),
    ("print('surprise')\n    return 0", "failed"),
    ("raise ValueError('wrong branch')", "failed"),
])
def test_acceptance_rejects_type_mutation_output_and_exception(sandbox, body, expected):
    definition, rows = task("rise_count")
    zero = next(case for case in rows if case["id"] == "empty")
    source = f"def rise_count(values):\n    {body}\n".encode()
    result = verify.observe(definition, zero, {"rise_count.py": source})
    assert result["outcome"] == expected


def test_raises_requires_the_exact_builtin_exception(sandbox):
    definition, rows = task("parse_octet")
    malformed = next(case for case in rows if case["id"] == "over")
    for source, expected in (
        (b"def parse_octet(text): raise ValueError()", "passed"),
        (b"class ValueError(Exception): pass\ndef parse_octet(text): raise ValueError()", "failed"),
        (b"def parse_octet(text): raise TypeError()", "failed"),
    ):
        assert verify.observe(definition, malformed, {"parse_octet.py": source})["outcome"] == expected


def test_project_separates_helper_trace_and_cli_streams(sandbox):
    definition, rows = task("ribbon_fee")
    valid = next(row for row in rows if row["id"] == "empty" and row["interface"] == "api")
    wrong_arity = next(row for row in rows if row["id"] == "no-args")
    helper = b"def price(text): return 11\n"
    direct = {"ribbon_fee.py": b"def charge(text): return 11\n", "compute.py": helper}
    composed = {"ribbon_fee.py": b"from compute import price\ndef charge(text): return price(text)\n", "compute.py": helper}
    assert verify.observe(definition, valid, direct)["outcome"] == "failed"
    assert verify.observe(definition, valid, composed)["outcome"] == "passed"
    bad_cli = {**composed, "ribbon_fee.py": b"print('expected one argument')\nraise SystemExit(2)"}
    good_cli = {**composed,
                "ribbon_fee.py": b"import sys\nprint('expected one argument', file=sys.stderr)\nraise SystemExit(2)"}
    assert verify.observe(definition, wrong_arity, bad_cli)["outcome"] == "failed"
    assert verify.observe(definition, wrong_arity, good_cli)["outcome"] == "passed"


def test_check_cli_records_missing_source_without_execution(tmp_path, monkeypatch):
    monkeypatch.setattr(verify, "sandbox_ready", lambda: pytest.fail("There is no input to execute"))
    receipt = tmp_path / "missing.json"
    assert verify.main(["check", "rounded_blocks", str(tmp_path / "rounded_blocks.py"),
                        "--receipt", str(receipt)]) == 1
    assert json.loads(receipt.read_bytes())["outcome"] == "no_code"
