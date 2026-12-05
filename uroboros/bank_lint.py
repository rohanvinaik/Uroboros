"""The lint surface bank (docs/FORM.md, The banks; docs/BUILD_SPEC.md, L6; DETERMINISTIC_SICP §4.1).

The candidate is written to a temporary file and checked by a pinned ruff with fixed rules, run with --isolated so that no
configuration file can change them. A finding whose line lies in a
region's span (its decorators included) votes −1 with family "lint_fix"; a region with no finding votes +1. Ruff that is
unavailable, times out or fails leaves every region unmeasured. Rohan's ruling (2026-12-05): a finding is a deterministic
structural fact against a fixed standard; this bank votes, and its move is the linter's own fix, gated as the form
controller requires.

Frozen interface (L6, unit 6):
    votes(source, module, *, run=subprocess.run, timeout=TIMEOUT) -> tuple[Vote, ...]: one Vote per region, in source order.
        run is injectable for tests; the default runs the pinned ruff.
    findings(source, module, run, timeout) -> (rows, reason): ruff's JSON rows for the source, or (None, why it did not run).
    span(node) -> (first line, last line) of a region, its decorators included. Both are public so that the run loop can read
        which regions ruff can fix itself (renamed from _findings and _span; no change of behaviour).

Standard library and uroboros.detective_banks only.
"""

import ast
import json
import os
import subprocess
import tempfile
from collections.abc import Callable
from typing import Any

from uroboros import detective_banks
from uroboros.detective_banks import UNMEASURED, Vote

BANK = "lint surface"
FAMILY = "lint_fix"
RUFF_COMMAND = ("uvx", "ruff@0.17.5")
RULES = "E4,E7,E9,F"
TIMEOUT = 60.0
_RUFF_OK = (0, 1)  # 0: no findings; 1: findings. Anything else is ruff's own failure.

Runner = Callable[..., Any]


def votes(source: str, module: str, *, run: Runner = subprocess.run, timeout: float = TIMEOUT) -> tuple[Vote, ...]:
    """One Vote per region. Ruff unavailable or failed: every region is unmeasured."""
    found = detective_banks.regions(source, module)
    rows, reason = findings(source, module, run, timeout)
    if rows is None:
        return tuple(Vote(BANK, path, UNMEASURED, None, "not read", reason) for path, _node in found)
    return tuple(_region_vote(path, node, rows) for path, node in found)


def findings(source: str, module: str, run: Runner, timeout: float) -> tuple[list[dict] | None, str]:
    """Ruff's findings on the candidate, as its JSON rows: (rows, "") on success, (None, reason) when it did not run."""
    with tempfile.TemporaryDirectory(prefix="uroboros-lint-") as directory:
        path = os.path.join(directory, f"{module}.py")
        with open(path, "w", encoding="utf-8") as handle:
            handle.write(source)
        command = [
            *RUFF_COMMAND, "check", "--isolated", "--select", RULES, "--output-format", "json", "--no-cache", path,
        ]
        try:
            proc = run(command, capture_output=True, text=True, timeout=timeout, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            return None, f"ruff unavailable or timed out: {type(exc).__name__}: {exc}"
    if proc.returncode not in _RUFF_OK:
        return None, f"ruff failed with exit {proc.returncode}"
    try:
        rows = json.loads(proc.stdout or "[]")
    except json.JSONDecodeError:
        return None, "ruff output was not JSON"
    return rows, ""


def _region_vote(path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef, rows: list[dict]) -> Vote:
    first, last = span(node)
    inside = [row for row in rows if first <= row["location"]["row"] <= last]
    if not inside:
        return Vote(BANK, path, "+1", None, "0 findings", f"no pinned-lint finding in lines {first}–{last}")
    listed = ", ".join(f"{row['code']} at line {row['location']['row']}" for row in inside)
    return Vote(BANK, path, "-1", FAMILY, f"{len(inside)} finding(s)", listed)


def span(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[int, int]:
    """The region's lines: from its first decorator (or its def) to its last line."""
    first = min([node.lineno, *(decorator.lineno for decorator in node.decorator_list)])
    return first, node.end_lineno or node.lineno
