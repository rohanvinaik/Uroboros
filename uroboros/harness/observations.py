"""Typed pytest rerun observations for the repair renderer; no verdict about intent.

``rerun_outcomes(report, requested) -> dict | str`` reads the recorder's complete
{exit, reports} envelope and returns one explicit outcome per requested pytest node
id, or ``report_invalid``. Only an observed passing call is passed. Setup, teardown,
collection, skipped and absent calls retain different remedies. Parameter ids are
kept; a requested unparameterized test may cover several recorded cases.

``asserted_call(observation, qualname)`` recognizes one directly written call to
a simple target in the recorded assertion of a failed call phase. It returns a
literal call for fresh observation, including the teaching renderer's exact
comparison. The comparison's expected value supplies no verdict. An absent
or unsupported assertion returns None.
"""

from __future__ import annotations

import ast

from .junction_observer import MAX_LITERAL, _literal


def asserted_call(observation: object, qualname: str) -> str | None:
    """Read one test input without running the assertion or interpreting its message."""
    if not isinstance(observation, dict) or observation.get("phase") != "call" or observation.get("status") != "failed":
        return None
    line = observation.get("line")
    if not isinstance(line, str) or len(line) > MAX_LITERAL:
        return None
    try:
        body = ast.parse(line.strip()).body
        if len(body) != 1 or not isinstance(body[0], ast.Assert):
            return None
        assertion = body[0]
        call = _direct_call(assertion.test)
        if call is None or not isinstance(call.func, ast.Name) or call.func.id != qualname:
            return None
        keywords = {keyword.arg for keyword in call.keywords}
        if None in keywords or len(keywords) != len(call.keywords):
            return None
        for argument in [*call.args, *(keyword.value for keyword in call.keywords)]:
            _literal(argument)
        if assertion.msg is not None:
            _literal(assertion.msg)
        return ast.unparse(call)
    except (SyntaxError, ValueError, TypeError, RecursionError, OverflowError):
        return None


def _direct_call(test: ast.expr) -> ast.Call | None:
    """Accept direct assertions and the teaching renderer's exact comparison."""
    match test:
        case ast.Call(func=ast.Name(id="exact"), args=[ast.Call() as call, expected], keywords=[]):
            _literal(expected)
            return call
        case ast.Compare(
            left=ast.Call(func=ast.Attribute(value=ast.Name(id="builtins"), attr="type"), args=[ast.Call() as call], keywords=[]),
            ops=[ast.Is()], comparators=[ast.Attribute(value=ast.Name(id="builtins"), attr=kind)],
        ):
            from .contract import EXACT_RESULT_TYPES

            return call if kind in EXACT_RESULT_TYPES else None
    if isinstance(test, ast.UnaryOp) and isinstance(test.op, ast.Not):
        test = test.operand
    if isinstance(test, ast.Call):
        return test
    if not isinstance(test, ast.Compare) or len(test.ops) != 1:
        return None
    left, right = test.left, test.comparators[0]
    if isinstance(left, ast.Call):
        _literal(right)
        return left
    if isinstance(right, ast.Call):
        _literal(left)
        return right
    return None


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
        return {"status": status, **{key: row.get(key) for key in ("test", "phase", "line", "args", "message")},
                **({"exception": row["exception"]} if isinstance(row.get("exception"), str) else {}),
                **({"public_outcomes": row["public_outcomes"]} if "public_outcomes" in row else {})}
    calls = [row for row in matching if row["phase"] == "call"]
    skipped = [row for row in matching if row["status"] == "skipped"]
    if skipped:
        return {"status": "skipped", "message": "the rerun skipped this test"}
    if calls and all(row["status"] == "passed" for row in calls):
        public = [outcome for row in calls for outcome in row.get("public_outcomes", ())]
        return {"status": "passed", **({"public_outcomes": public} if public else {})}
    collected = [row for row in rows if row["phase"] == "collect" and row["status"] == "failed"]
    if collected:
        return {"status": "collection_failed", "message": collected[0].get("message", "collection failed")}
    return {"status": "not_observed", "message": f"no call report; pytest exit {exit_code}"}
