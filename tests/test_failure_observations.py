"""Repair must distinguish a passing call from a call pytest never observed."""

import pytest

from uroboros.harness import line
from uroboros.harness.observations import asserted_call, rerun_outcomes


def report(*rows, code=0):
    return {"exit": code, "reports": list(rows)}


@pytest.mark.parametrize("phase, outcome", [("setup", "setup_failed"), ("teardown", "teardown_failed"), ("call", "failed")])
def test_phase_failures_keep_their_distinct_remedy(phase, outcome):
    got = rerun_outcomes(report({"test": "t::f", "phase": phase, "status": "failed"}, code=1), ["t::f"])
    assert isinstance(got, dict)
    assert got["t::f"]["status"] == outcome
    assert got["t::f"]["phase"] == phase
    assert got["t::f"]["test"] == "t::f"


def test_missing_call_is_not_a_pass_even_with_a_successful_session():
    got = rerun_outcomes(report({"test": "t::f", "phase": "setup", "status": "passed"}), ["t::f"])
    assert isinstance(got, dict)
    assert got["t::f"]["status"] == "not_observed"


def test_parameter_cases_are_not_collapsed():
    got = rerun_outcomes(report(
        {"test": "t::f[one]", "phase": "call", "status": "passed"},
        {"test": "t::f[two]", "phase": "call", "status": "failed"}, code=1,
    ), ["t::f[one]", "t::f[two]"])
    assert isinstance(got, dict)
    assert got["t::f[one]"]["status"] == "passed"
    assert got["t::f[two]"]["status"] == "failed"


@pytest.mark.parametrize("record", [None, [], {}, {"exit": True, "reports": []}, {"exit": 0, "reports": [None]}])
def test_malformed_report_is_named(record):
    assert rerun_outcomes(record, ["t::f"]) == "report_invalid"


@pytest.mark.parametrize("assertion, expected", [
    ("assert sheets(34) == 2", "sheets(34)"),
    ("assert 2 == sheets(count=34)", "sheets(count=34)"),
    ("assert not sheets(True, count=1)", "sheets(True, count=1)"),
    ("assert sheets(1, count=True), 'wrong count'", "sheets(1, count=True)"),
    ("assert sheets([-1, 0, False], config={'limit': None})", "sheets([-1, 0, False], config={'limit': None})"),
])
def test_asserted_call_preserves_the_literal_input(assertion, expected):
    observed = {"phase": "call", "status": "failed", "line": assertion, "message": "assert sheets(2) == 777"}
    assert asserted_call(observed, "sheets") == expected
    assert asserted_call(observed, "other") is None


@pytest.mark.parametrize("assertion", [
    "", None, [], "assert sheets(", "result = sheets(34)", "assert result == 2",
    "assert dependency(34) == 2", "assert press.sheets(34) == 2", "assert helper(sheets(34)) == 2",
    "assert sheets(x) == 2", "assert sheets(read()) == 2", "assert sheets(*[34]) == 2",
    "assert sheets(**{'count': 34}) == 2", "assert sheets(count=34, count=35) == 2",
    "assert sheets(34) == sheets(35)", "assert sheets(34) == 2, sheets(35)",
    "assert False and sheets(34)", "assert False if flag else sheets(34)",
    "assert 3 < 2 < sheets(34)", "assert ([sheets(34) for _ in []])",
    "assert True; assert sheets(34)", "assert sheets(34) == 2, helper()",
])
def test_asserted_call_refuses_unavailable_or_ambiguous_input(assertion):
    assert asserted_call({"phase": "call", "status": "failed", "line": assertion}, "sheets") is None


@pytest.mark.parametrize("record", [
    None, {}, {"status": "failed"}, {"phase": "call"},
    {"phase": "setup", "status": "failed"}, {"phase": "teardown", "status": "failed"},
    {"phase": "collect", "status": "failed"}, {"phase": "call", "status": "passed"},
    {"phase": "call", "status": "skipped"}, {"phase": "wrong", "status": "failed"},
])
def test_asserted_call_requires_a_failed_call_phase(record):
    if isinstance(record, dict):
        record = {**record, "line": "assert sheets(34) == 2"}
    assert asserted_call(record, "sheets") is None


def test_rerun_captures_the_failing_assertion_after_an_earlier_pass(tmp_path):
    (tmp_path / "press.py").write_text("def sheets(count):\n    return 0\n")
    (tmp_path / "test_press.py").write_text(
        "from press import sheets\n\ndef test_sheets():\n"
        "    assert sheets(0) == 0\n"
        "    assert sheets(count=34) == 2\n"
    )
    node = "test_press.py::test_sheets"
    why, outcomes = line.rerun_failures(tmp_path, {"path": "press.py"}, [node])
    assert why == "ran"
    assert outcomes[node]["test"] == node
    assert asserted_call(outcomes[node], "sheets") == "sheets(count=34)"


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
