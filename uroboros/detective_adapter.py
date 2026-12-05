"""Detective as a source (docs/SEMANTIC_COMPUTER.md, The source table, "Detective/Wesker"; docs/BUILD_SPEC.md, L5).

Detective reports the mutation standing of the candidate against its tests. It cannot establish whether a distinction
matters (the intent residual, Knowability §10). Its codes are carried unchanged: this module never re-codes a Detective
exit code or cause, and the code table does not list them (codes.DETECTIVE_PASSTHROUGH).

Frozen interface (L5, part 2, unit 2):
    Survivor(mutant_id, category, diff, witness_args, original, mutant): frozen dataclass. witness_args is the witness
        input's positional arguments as JSON decoded them, or None when Detective found no witness. original and mutant
        are the reprs of the two outcomes on that input (None with no witness).
    Standing(function, exit_code, exit_meaning, causes, survivors, detail): frozen dataclass. function is the callable's
        path (module first, as brief.Callable.path). exit_code is Detective's exit code, carried unchanged; None when
        Detective did not run to completion. causes is Detective's exit_causes, carried unchanged.
    Residual(function, probe, original, mutant): frozen dataclass: a survivor where no obligation speaks, the intent
        residual of Knowability §10. probe is an expression probe, events (). Its outcomes are the reprs as Detective
        gave them.
    standing(source, module, test_source, functions, *, deadline, parent=None, run=subprocess.run) -> tuple[Standing, ...]
    grounded(standings, brief, obligations) -> tuple[tuple[separators.Probe, ...], tuple[Residual, ...]]

standing. In a fresh project root (under parent; default ~/.cache/uroboros/detective), it writes <module>.py and tests/test_uroboros.py (the
test source; the renderer that supplies it is L7). For each function it runs, from the project root:
    python -m Detective converge <module>.py::<Class.method or function> --project-root <root> --json --deadline <deadline>
Detective's JSON (the converge result plus its decision, exit_code, exit_meaning and exit_causes) is read. Its survivors
are the verdicts of survivor_report. Unparseable output gives exit_code as the process returned it, no survivors, and a
detail naming the output. A run that exceeds deadline gives exit_code None.

grounded. A killable survivor with a witness is grounded as an expression probe on its callable, when its arguments are
expressible: one argument per declared parameter, each of the JSON type its declared sort takes (int, float, str or
bool). JSON loses the difference between a tuple, a set or a list, and a container argument reaches the JSON as a list or
a string (Detective's JSON encoder uses str for any value it cannot encode), so a container parameter is not expressible
and the survivor is left in its Standing, with Detective's own code. Then (the lead's decision, from the source table:
Detective cannot establish whether a distinction matters): if some confirmed obligation (status known or interpolated)
of the callable has an applicability that evaluates True at the probe's inputs, the probe is returned as a probe, and it
goes to op_point.point_rivals (a settled site becomes a test, an open site a question, an equivalent one is out).
Otherwise no obligation speaks at that input, and the survivor is returned as a Residual, which becomes an ask. A
HistoryObligation has no applicability and speaks for nothing here.

Standard library only.
"""

import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from uroboros import separators
from uroboros.brief import Brief, Callable
from uroboros.evaluate import evaluate
from uroboros.obligations import Obligation

TEST_PATH = os.path.join("tests", "test_uroboros.py")
_CONFIRMED = ("known", "interpolated")
_SCALAR_TYPES = {"int": int, "float": float, "str": str, "bool": bool}


@dataclass(frozen=True)
class Survivor:
    mutant_id: str
    category: str
    diff: str
    witness_args: tuple | None
    original: str | None
    mutant: str | None


@dataclass(frozen=True)
class Standing:
    function: tuple[str, ...]
    exit_code: int | None
    exit_meaning: str
    causes: tuple[str, ...]
    survivors: tuple[Survivor, ...]
    detail: str


@dataclass(frozen=True)
class Residual:
    function: tuple[str, ...]
    probe: separators.Probe
    original: str
    mutant: str


# standing: Detective's runs, one per function.

def standing(source: str, module: str, test_source: str, functions: tuple[tuple[str, ...], ...], *, deadline: float,
             parent: str | None = None, run=subprocess.run) -> tuple[Standing, ...]:
    for path in functions:
        if not path or path[0] != module:
            raise ValueError(f"the callable {path} is not in module {module}")
    home = default_parent() if parent is None else Path(parent)
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home) as root:
        _write_project(root, module, source, test_source)
        return tuple(_converge(root, module, path, deadline, run) for path in functions)


def default_parent() -> Path:
    """Where a standing's project root is made when the caller names none: ~/.cache/uroboros/detective (the lead's
    ruling). Observed fact, recorded here and not explained: under the system temporary directory Detective exits 3
    (mutant_construction_failed, invalid_verification) on a two-line function; under this directory it does not."""
    return Path.home() / ".cache" / "uroboros" / "detective"


def _write_project(root: str, module: str, source: str, test_source: str) -> None:
    os.makedirs(os.path.join(root, "tests"), exist_ok=True)
    _write(os.path.join(root, f"{module}.py"), source)
    _write(os.path.join(root, TEST_PATH), test_source)


def _write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _converge(root: str, module: str, path: tuple[str, ...], deadline: float, run) -> Standing:
    argv = [
        sys.executable, "-m", "Detective", "converge", f"{module}.py::{'.'.join(path[1:])}",
        "--project-root", root, "--json", "--deadline", str(deadline),
    ]
    limit = deadline if deadline > 0 else None
    try:
        done = run(argv, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=limit, check=False)
    except subprocess.TimeoutExpired:
        return Standing(path, None, "", (), (), f"Detective did not finish within {deadline} s")
    return _standing_from(path, done)


def _standing_from(path: tuple[str, ...], done) -> Standing:
    try:
        payload = json.loads(done.stdout)
    except ValueError:
        payload = None
    if not isinstance(payload, dict):
        return Standing(path, done.returncode, "", (), (), f"Detective's output is not a JSON object (exit {done.returncode})")
    return Standing(
        function=path,
        exit_code=payload.get("exit_code", done.returncode),
        exit_meaning=payload.get("exit_meaning", ""),
        causes=tuple(payload.get("exit_causes", ())),
        survivors=_survivors(payload),
        detail=_unclassified_detail(payload),
    )


def _survivors(payload: dict) -> tuple[Survivor, ...]:
    report = payload.get("survivor_report")
    if not isinstance(report, dict):
        return ()
    return tuple(_survivor(verdict) for verdict in report.get("verdicts", []))


def _survivor(verdict: dict) -> Survivor:
    mutant_id = verdict.get("mutant_id", "")
    category = verdict.get("category", "")
    diff = verdict.get("diff_summary", "")
    witness = verdict.get("witness")
    if witness is None or verdict.get("killable") is not True:
        return Survivor(mutant_id, category, diff, None, None, None)
    return Survivor(mutant_id, category, diff, tuple(witness["args"]), witness["original"], witness["mutant"])


def _unclassified_detail(payload: dict) -> str:
    report = payload.get("survivor_report")
    if not isinstance(report, dict) or not report.get("unclassified"):
        return ""
    return f"{len(report['unclassified'])} survivor(s) with no verdict"


# grounded: witnesses as probes, or residuals.

def grounded(standings: tuple[Standing, ...], brief: Brief, obligations: tuple) -> tuple[tuple[separators.Probe, ...], tuple[Residual, ...]]:
    probes: list[separators.Probe] = []
    residuals: list[Residual] = []
    for stood in standings:
        target = _callable(brief, stood.function)
        for survivor in stood.survivors:
            assignment = _assignment(target, survivor.witness_args)
            if assignment is None or survivor.original is None or survivor.mutant is None:
                continue
            probe = separators.Probe(target.path, assignment, "expression", ())
            if _speaks(obligations, target.path, assignment):
                probes.append(probe)
            else:
                residuals.append(Residual(stood.function, probe, survivor.original, survivor.mutant))
    return tuple(probes), tuple(residuals)


def _callable(brief: Brief, path: tuple[str, ...]) -> Callable:
    for candidate in brief.declarations.callables:
        if candidate.path == path:
            return candidate
    raise ValueError(f"the standing's callable is not declared: {path}")


def _assignment(target: Callable, args: tuple | None) -> tuple[tuple[str, object], ...] | None:
    """The witness as (role, value) pairs in parameter order, or None when it is not expressible."""
    if args is None or len(args) != len(target.params):
        return None
    pairs: list[tuple[str, object]] = []
    for param, value in zip(target.params, args):
        if not _expressible(param.sort, value):
            return None
        pairs.append((param.name, value))
    return tuple(pairs)


def _expressible(sort: str, value: object) -> bool:
    kind = _SCALAR_TYPES.get(sort)
    return kind is not None and type(value) is kind


def _speaks(obligations: tuple, path: tuple[str, ...], assignment: tuple[tuple[str, object], ...]) -> bool:
    """True when a confirmed expression obligation of the callable has an applicability that is True at the inputs."""
    env = dict(assignment)
    for obligation in obligations:
        if not isinstance(obligation, Obligation):
            continue
        if obligation.status not in _CONFIRMED or obligation.scope.unit.path != path:
            continue
        if evaluate(obligation.applicability, env) is True:
            return True
    return False
