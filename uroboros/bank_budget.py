"""The budget bank (docs/FORM.md, The budget bank; docs/BUILD_SPEC.md, L6; DETERMINISTIC_SICP §7).

Detective's budget instrument is read as a vote, and an authored performance bound is measured. The instrument counts
Python opcodes on fixed inputs over a size ladder, never wall-clock. Its growth classes and its paired disposition are
Detective's (budget.py: growth_class, budget_verdict, paired_disposition, ladder_kinds, ladder_value, paired_budget_read,
count_opcodes).

Candidate code runs only in a child process. Detective's instrument executes the functions it is given in the calling
process, so this module hands it to a child: a runner (RUNNER) is written with the two sources into a fresh temporary
directory and run as `python -I runner.py`, with a CPU-time limit, and the parent reads one JSON line back. A child that
fails, times out or prints nothing is a non-measurement.

Behaviour: a budget claim is paired (DETERMINISTIC_SICP §7). With no incumbent, a region is unmeasured. A paired read
that shows a regression at behaviour delta 0 votes −1; a refund or parity votes +1; an unmeasurable read or a read whose
delta is not 0 is unmeasured. A −1 names as its move the transform of the paradigm template matched on the same region, if
any, else no family: a budget smell names no move by itself.

Frozen interface (L6, unit 3):
    AuthoredBound(region, max_growth): frozen dataclass. region is the procedure path; max_growth is one of Detective's
        growth-class names (budget.growth_class).
    votes(incumbent_source, candidate_source, module, regions, *, timeout) -> tuple[Vote, ...]: one Vote per region.
    measure(bound, source, module, *, timeout) -> (code, detail): code is "within_bound", "exceeds_bound" or "unmeasured"
        (codes.codes_of("budget_measurement")).

Standard library and Detective only.
"""

import ast
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass

from Detective import budget

from uroboros import bank_paradigm, detective_banks
from uroboros.detective_banks import UNMEASURED, Region, Vote

BANK = "budget"
DEFAULT_TIMEOUT = 60.0
WITHIN_BOUND = "within_bound"
EXCEEDS_BOUND = "exceeds_bound"
_GROWTH_ORDER = budget._CLASS_ORDER  # Detective's growth-class ordering, budget.py:79
_RUNNER_NAME = "budget_runner.py"
_INCUMBENT_NAME = "incumbent.py"
_CANDIDATE_NAME = "candidate.py"


@dataclass(frozen=True)
class AuthoredBound:
    """An authored performance bound: the region it constrains, and the largest growth class it may take."""

    region: tuple[str, ...]
    max_growth: str


def votes(
    incumbent_source: str | None,
    candidate_source: str,
    module: str,
    regions: tuple[Region, ...],
    *,
    behaviour_preserved: bool,
    timeout: float = DEFAULT_TIMEOUT,
) -> tuple[Vote, ...]:
    """One Vote per candidate region. behaviour_preserved is the transition comparator's word (every protected obligation
    preserved, none lost); it is required and has no default, and it is passed to Detective's gate argument. False is
    unmeasured. No incumbent source, or no incumbent region at the same path, is unmeasured."""
    incumbent = _incumbent_nodes(incumbent_source, module)
    return tuple(
        _region_vote(path, node, incumbent_source, incumbent, candidate_source, behaviour_preserved, timeout)
        for path, node in regions
    )


def measure(
    bound: AuthoredBound, source: str, module: str, *, timeout: float = DEFAULT_TIMEOUT
) -> tuple[str, str]:
    """The authored bound checked on the size ladder: (code, detail). A growth class outside Detective's ordering is a
    ValueError (the bound is authored wrongly, not unmeasured)."""
    if bound.max_growth not in _GROWTH_ORDER:
        raise ValueError(f"unknown growth class {bound.max_growth!r}; one of {', '.join(_GROWTH_ORDER)}")
    node = _node_at(source, module, bound.region)
    if node is None:
        return UNMEASURED, f"no region at path {bound.region!r}"
    if len(bound.region) == 3:
        return UNMEASURED, "a budget read of a method needs a constructed receiver; not read"
    kinds, note = _ladder(node)
    if kinds is None:
        return UNMEASURED, note
    result, reason = _child("measure", None, source, node.name, kinds, timeout, True)
    if result is None:
        return UNMEASURED, reason
    growth = result["growth"]
    if growth == "unmeasurable":
        return UNMEASURED, f"growth unmeasurable on the size ladder {list(budget.LADDER)} ({budget.UNIT})"
    detail = f"growth {growth} on the size ladder {list(budget.LADDER)} ({budget.UNIT}); bound {bound.max_growth}"
    within = _GROWTH_ORDER.index(growth) <= _GROWTH_ORDER.index(bound.max_growth)
    return (WITHIN_BOUND if within else EXCEEDS_BOUND), detail


def _incumbent_nodes(
    incumbent_source: str | None, module: str
) -> dict[tuple[str, ...], ast.FunctionDef | ast.AsyncFunctionDef]:
    if incumbent_source is None:
        return {}
    return {path: node for path, node in detective_banks.regions(incumbent_source, module)}


def _region_vote(
    path: tuple[str, ...],
    node: ast.FunctionDef | ast.AsyncFunctionDef,
    incumbent_source: str | None,
    incumbent: dict[tuple[str, ...], ast.FunctionDef | ast.AsyncFunctionDef],
    candidate_source: str,
    behaviour_preserved: bool,
    timeout: float,
) -> Vote:
    if not behaviour_preserved:
        return _unmeasured(path, "behaviour not shown preserved")
    if incumbent_source is None:
        return _unmeasured(path, "no incumbent: a budget claim is paired (DETERMINISTIC_SICP §7)")
    if len(path) == 3:
        return _unmeasured(path, "a budget read of a method needs a constructed receiver; not read")
    if path not in incumbent:
        return _unmeasured(path, "no incumbent region at this path")
    kinds, note = _ladder(node)
    if kinds is None:
        return _unmeasured(path, note)
    result, reason = _child(
        "pair", incumbent_source, candidate_source, node.name, kinds, timeout, behaviour_preserved
    )
    if result is None:
        return _unmeasured(path, reason)
    return _paired_vote(path, node, result)


def _paired_vote(path: tuple[str, ...], node: ast.FunctionDef | ast.AsyncFunctionDef, read: dict) -> Vote:
    disposition = read["disposition"]
    raw = f"{read['incumbent_class']} → {read['candidate_class']}, ratio {read['ratio_at_top']:.3f} at top"
    detail = _paired_detail(read)
    if disposition == "regression":
        family, reason = _smell_family(node)
        return Vote(BANK, path, "-1", family, raw, f"{detail}; {reason}" if reason else detail)
    if disposition in ("refund", "parity"):
        return Vote(BANK, path, "+1", None, raw, detail)
    return Vote(BANK, path, UNMEASURED, None, raw, detail)


def _paired_detail(read: dict) -> str:
    base = f"{read['verdict']} ({read['disposition']}) over sizes {read['sizes']} in {budget.UNIT}"
    return f"{base}; {read['note']}" if read["note"] else base


def _smell_family(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str | None, str]:
    """A budget −1 names the move of the paradigm template matched on the same region, if any; else no family. A raising
    recognizer gives no family and its reason, as bank_paradigm.region_vote guards its recognizers: (family, reason)."""
    try:
        return bank_paradigm.family(node), ""
    except Exception as exc:  # noqa: BLE001 — a raising recognizer is named, never hidden
        return None, f"recognizer raised {type(exc).__name__}: {exc}"


def _unmeasured(path: tuple[str, ...], detail: str) -> Vote:
    return Vote(BANK, path, UNMEASURED, None, "not read", detail)


def _node_at(source: str, module: str, path: tuple[str, ...]):
    for region_path, node in detective_banks.regions(source, module):
        if region_path == path:
            return node
    return None


def _annotations(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[str, ...]:
    """The annotation text of each positional parameter, as ast.unparse renders it ("" when unannotated)."""
    params = [*node.args.posonlyargs, *node.args.args]
    return tuple(ast.unparse(arg.annotation) if arg.annotation is not None else "" for arg in params)


def _ladder(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[tuple[str, ...] | None, str]:
    """Detective's size-ladder kinds for the region's parameters, or (None, why) when no honest ladder exists."""
    annotations = _annotations(node)
    kinds = budget.ladder_kinds(annotations)
    if kinds is None:
        return None, (
            "no size ladder: a parameter lacks a supported annotation (int · str · list[int] · list[str] · "
            "set[int] · dict[str,int]), or the region has no parameters; annotate it"
        )
    return kinds, ""


def _child(
    mode: str,
    incumbent_source: str | None,
    candidate_source: str,
    name: str,
    kinds: tuple[str, ...],
    timeout: float,
    gate_preserved: bool,
) -> tuple[dict | None, str]:
    """Run one read in a fresh child. (result, "") on success; (None, reason) for any failure. gate_preserved is passed to
    Detective's paired read as its gate argument; the measure mode does not pair, so it does not read it."""
    payload = {"mode": mode, "name": name, "kinds": list(kinds), "cpu_seconds": timeout, "gate_preserved": gate_preserved}
    with tempfile.TemporaryDirectory(prefix="uroboros-budget-") as directory:
        _write(directory, _RUNNER_NAME, RUNNER)
        _write(directory, _CANDIDATE_NAME, candidate_source)
        if incumbent_source is not None:
            _write(directory, _INCUMBENT_NAME, incumbent_source)
        payload["incumbent"] = incumbent_source is not None
        return _run(directory, payload, timeout)


def _run(directory: str, payload: dict, timeout: float) -> tuple[dict | None, str]:
    try:
        proc = subprocess.run(
            [sys.executable, "-I", os.path.join(directory, _RUNNER_NAME)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            cwd=directory,
            timeout=timeout + 5,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return None, f"budget read timed out after {timeout:g}s"
    lines = [line for line in proc.stdout.splitlines() if line.strip()]
    if not lines:
        last = proc.stderr.strip().splitlines()[-1:] or ["no output"]
        return None, f"budget child produced no result: {last[0]}"
    try:
        result = json.loads(lines[-1])
    except json.JSONDecodeError:
        return None, "budget child produced unreadable output"
    if "error" in result:
        return None, f"budget read failed: {result['error']}"
    return result, ""


def _write(directory: str, name: str, text: str) -> None:
    with open(os.path.join(directory, name), "w", encoding="utf-8") as handle:
        handle.write(text)


RUNNER = r'''
"""The child of uroboros/bank_budget.py: runs Detective's budget instrument on the written sources, prints one JSON line."""
import dataclasses
import importlib.util
import json
import resource
import sys


def _limits(cpu_seconds):
    """A CPU-time limit for the child. No memory cap: on macOS setrlimit(RLIMIT_AS) is accepted but not enforced, so
    a memory cap here would be a claim the platform does not keep. The wall-clock timeout in the parent bounds time."""
    seconds = int(cpu_seconds) + 2
    resource.setrlimit(resource.RLIMIT_CPU, (seconds, seconds))


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _pair(budget, payload):
    incumbent = getattr(_load("incumbent", "incumbent.py"), payload["name"])
    candidate = getattr(_load("candidate", "candidate.py"), payload["name"])
    read = budget.paired_budget_read(incumbent, candidate, tuple(payload["kinds"]), payload["gate_preserved"])
    return dataclasses.asdict(read)


def _measure(budget, payload):
    fn = getattr(_load("candidate", "candidate.py"), payload["name"])
    kinds = tuple(payload["kinds"])
    sizes, counts = [], []
    for size in budget.LADDER:
        args = tuple(budget.ladder_value(kind, size) for kind in kinds)
        count = budget.count_opcodes(fn, args)
        if count is None:
            return {"growth": "unmeasurable"}
        sizes.append(float(size))
        counts.append(float(count))
    return {"growth": budget.growth_class(sizes, counts)}


def main():
    payload = json.loads(sys.stdin.read())
    try:
        _limits(payload["cpu_seconds"])
        from Detective import budget
        if payload["mode"] == "pair":
            out = _pair(budget, payload)
        else:
            out = _measure(budget, payload)
    except Exception as exc:  # noqa: BLE001 — every failure is reported to the parent, never swallowed
        out = {"error": f"{type(exc).__name__}: {exc}"}
    print(json.dumps(out))


main()
'''
