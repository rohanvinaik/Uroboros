"""Repair must distinguish a passing call from a call pytest never observed."""

import pytest

from uroboros.harness import line
from uroboros.harness.observations import rerun_outcomes


def report(*rows, code=0):
    return {"exit": code, "reports": list(rows)}


@pytest.mark.parametrize("phase, outcome", [("setup", "setup_failed"), ("teardown", "teardown_failed"), ("call", "failed")])
def test_phase_failures_keep_their_distinct_remedy(phase, outcome):
    got = rerun_outcomes(report({"test": "t::f", "phase": phase, "status": "failed"}, code=1), ["t::f"])
    assert got["t::f"]["status"] == outcome


def test_missing_call_is_not_a_pass_even_with_a_successful_session():
    got = rerun_outcomes(report({"test": "t::f", "phase": "setup", "status": "passed"}), ["t::f"])
    assert got["t::f"]["status"] == "not_observed"


def test_parameter_cases_are_not_collapsed():
    got = rerun_outcomes(report(
        {"test": "t::f[one]", "phase": "call", "status": "passed"},
        {"test": "t::f[two]", "phase": "call", "status": "failed"}, code=1,
    ), ["t::f[one]", "t::f[two]"])
    assert got["t::f[one]"]["status"] == "passed"
    assert got["t::f[two]"]["status"] == "failed"


@pytest.mark.parametrize("record", [None, [], {}, {"exit": True, "reports": []}, {"exit": 0, "reports": [None]}])
def test_malformed_report_is_named(record):
    assert rerun_outcomes(record, ["t::f"]) == "report_invalid"


def test_skipped_and_collection_failure_reach_the_actual_renderer(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "m.py").write_text("def f():\n    return 1\n")
    test = tmp_path / "tests/test_m.py"
    test.write_text("import pytest\n\n@pytest.mark.skip(reason='fixture unavailable')\ndef test_f():\n    assert False\n")
    node = "tests/test_m.py::test_f"
    outcome = line.rerun_failures(tmp_path, {"path": "m.py"}, [node])
    assert outcome[0] == "ran"
    assert outcome[1][node]["status"] == "skipped"
    shown = line._audit_reason({"failing_tests": [node]}, outcome, {})
    assert "skipped" in "\n".join(shown)
    assert "passed" not in "\n".join(shown)
    test.write_text("import definitely_missing_uroboros_fixture\n\ndef test_f():\n    assert True\n")
    outcome = line.rerun_failures(tmp_path, {"path": "m.py"}, [node])
    assert outcome[1][node]["status"] == "collection_failed"
    assert "passed" not in "\n".join(line._audit_reason({"errored_tests": [node]}, outcome, {}))
