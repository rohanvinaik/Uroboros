"""Typed pytest rerun observations for the repair renderer; no verdict about intent.

``rerun_outcomes(report, requested) -> dict | str`` reads the recorder's complete
{exit, reports} envelope and returns one explicit outcome per requested pytest node
id, or ``report_invalid``. Only an observed passing call is passed. Setup, teardown,
collection, skipped and absent calls retain different remedies. Parameter ids are
kept; a requested unparameterized test may cover several recorded cases.
"""

from __future__ import annotations


def rerun_outcomes(report: object, requested: list[str]) -> dict | str:
    """Project recorded reports onto requested tests, retaining missing observations."""
    if not isinstance(report, dict) or type(report.get("exit")) is not int:
        return "report_invalid"
    rows = report.get("reports")
    if not isinstance(rows, list) or any(
        not isinstance(row, dict) or not isinstance(row.get("test"), str)
        or row.get("phase") not in ("setup", "call", "teardown", "collect")
        or row.get("status") not in ("passed", "failed", "skipped") for row in rows
    ):
        return "report_invalid"
    return {test: _outcome(rows, test, report["exit"]) for test in requested}


def _outcome(rows: list[dict], test: str, exit_code: int) -> dict:
    """One requested node's actual call or the phase that prevented observing it."""
    matching = [row for row in rows if row["test"] == test or row["test"].startswith(test + "[")]
    failures = [row for row in matching if row["status"] == "failed"]
    if failures:
        row = failures[0]
        status = "failed" if row["phase"] == "call" else row["phase"] + "_failed"
        return {"status": status, **{key: row.get(key) for key in ("line", "args", "message")}}
    calls = [row for row in matching if row["phase"] == "call"]
    skipped = [row for row in matching if row["status"] == "skipped"]
    if skipped:
        return {"status": "skipped", "message": "the rerun skipped this test"}
    if calls and all(row["status"] == "passed" for row in calls):
        return {"status": "passed"}
    collected = [row for row in rows if row["phase"] == "collect" and row["status"] == "failed"]
    if collected:
        return {"status": "collection_failed", "message": collected[0].get("message", "collection failed")}
    return {"status": "not_observed", "message": f"no call report; pytest exit {exit_code}"}
