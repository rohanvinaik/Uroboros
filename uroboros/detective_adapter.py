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
        gave them. sign is the premise sign at the probe, "positive" by default (Phase 2S, unit 6; unit 7 fills it).
    Survivor.perturbation (Phase 2S, unit 7): the Wesker mu-minus catalog key of a negative survivor from the Wesker
        dimension of its mutant, None when no mapping exists; Standing.unbuilt: the catalog's partial and unsupported operators as (key, "status: note"), named residuals.
    standing(source, module, test_source, functions, *, deadline, parent=None, two_sign=True, run=subprocess.run) -> tuple[Standing, ...]
    grounded(standings, brief, obligations) -> (probes, residuals, fates), fates being one Fate per survivor.
    Fate(function, mutant_id, category, witness, fate, witness_text): witness_text is Detective's witness arguments as
        their repr text (None when it gave none), whatever the fate, so that what could not be expressed shows. fate is one of FATES (the lead's decision, so that BUILD_SPEC's
        acceptance check "a Detective survivor is resolved as a test, a question, or out" is visible): grounded_probe (a
        confirmed obligation speaks at the witness, inside the declared inputs), question (a Residual), outside_inputs (a
        confirmed precondition is False at the witness: never a probe), no_witness (Detective gave no witness or
        outcome; equivalent as far as it found), witness_inexpressible (Detective gave a witness the declarations cannot
        express: the wrong arity or a sort other than the parameter's; the lead's decision, never folded into no_witness:
        absence is not emptiness; a named residual carried by deliver and hand_back).

standing. In a fresh project root (under parent; default ~/.cache/uroboros/detective, the lead's decision), it writes
<module>.py, tests/test_uroboros.py (the test source; the renderer that supplies it is L7) and the converge script. For each
function, the script (CONVERGE_SCRIPT) calls Detective's converge with write_dir=None, so Detective writes no test of its
own: the standing is that of the suite the project holds, with nothing added (the lead's decision; converge's own
synthesized tests would pin the candidate's current behaviour, not intent). Detective's own exit code, meaning and causes
are carried unchanged, from _converge_causes, exit_code and exit_meaning. Its survivor report gives each verdict's id,
category, diff, killability, and for a killable one the witness arguments (exact, by ast.literal_eval) and the candidate's
and the mutant's outcomes on that input. A run that cannot call Detective's converge carries exit_code None and its
error in detail. Unparseable output gives exit_code as the process returned it. A run that exceeds deadline gives
exit_code None. Detective's certificate record under tests/detective is written in the temporary project and removed with it.

grounded. A killable survivor with a witness is grounded as an expression probe on its callable, when its arguments are
expressible: one argument per declared parameter, each of the exact sort its declared sort names (values.sort_of of the
argument equals the parameter's sort), or any sort in values.SORTS when the parameter declares none. Witness arguments
come back as exact literals (standing reads their repr with ast.literal_eval), so a container argument has the same
standing as a scalar (the lead's decision, following the 2026-12-05 domain ruling's treatment of sorts). An argument that is not a literal, or of another sort, is not
expressible, and the survivor is left in its Standing, with Detective's own code. Then (the lead's decision, from the source table:
Detective cannot establish whether a distinction matters): if some confirmed obligation (status known or interpolated)
of the callable (an input condition does not speak: it narrows the inputs) has an applicability that evaluates True at the
probe's inputs, the probe is returned as a probe, and it
goes to op_point.point_rivals (a settled site becomes a test, an open site a question, an equivalent one is out).
Otherwise no obligation speaks at that input, and the survivor is returned as a Residual, which becomes an ask. A
HistoryObligation has no applicability and speaks for nothing here.

Standard library only.
"""

import ast
import json
import os
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

from uroboros import separators, values
from uroboros.brief import Brief, Callable
from uroboros.evaluate import evaluate
from uroboros.obligations import Obligation, is_precondition

TEST_PATH = os.path.join("tests", "test_uroboros.py")
_CONFIRMED = ("known", "interpolated")


@dataclass(frozen=True)
class Survivor:
    mutant_id: str
    category: str
    diff: str
    witness_args: tuple | None
    original: str | None
    mutant: str | None
    perturbation: str | None = None


@dataclass(frozen=True)
class Standing:
    function: tuple[str, ...]
    exit_code: int | None
    exit_meaning: str
    causes: tuple[str, ...]
    survivors: tuple[Survivor, ...]
    detail: str
    unbuilt: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class Residual:
    function: tuple[str, ...]
    probe: separators.Probe
    original: str
    mutant: str
    sign: str = "positive"


# The two signs (Phase 2S, unit 7). A survivor of Wesker's OUTPUT category is a negative survivor: the mu-minus
# operator's category (Wesker.engine.MutationCategory.OUTPUT.value). The sign never depends on the perturbation key.
NEGATIVE_CATEGORY = "OUTPUT"


def sign_of(category: str) -> str:
    return "negative" if category == NEGATIVE_CATEGORY else "positive"


# standing: Detective's converge, with nothing added, one run per function.

SCRIPT_NAME = "uroboros_converge.py"

# The script the adapter writes into the temporary project and runs under -I. It calls Detective's converge with
# write_dir=None, so Detective writes no test of its own: the standing is that of the suite the project holds. The exit
# code, its meaning and its causes are Detective's own: _converge_causes (Detective/cli.py:4316, the function _run_converge
# takes the causes from), exit_code (Detective/exits.py:204) and exit_meaning (Detective/exits.py:247). Nothing is
# re-derived here. Witness arguments are printed as repr text, so the parent reads them back with ast.literal_eval and
# keeps their exact types. Detective's converge writes a certificate record under tests/detective in the temporary project;
# that record is not a test, and it is removed with the project.
CONVERGE_SCRIPT = r'''
import dataclasses
import json
import sys


def _record_dimensions(dimensions):
    """Wrap Detective.engine.generate_mutants, in this process only, so each mutant it generates for the run has its
    id mapped to Wesker's Mutant.dimension (OUTPUT:<mode>:<line>). Nothing of Detective or Wesker is modified."""
    import Detective.engine as engine

    generate = engine.generate_mutants

    def recording(*args, **kwargs):
        mutants = generate(*args, **kwargs)
        for mutant in mutants:
            dimensions[mutant.mutant_id] = mutant.dimension
        return mutants

    engine.generate_mutants = recording


def _survivor_report(result, dimensions):
    report = result.survivor_report
    if report is None:
        return None
    verdicts = []
    for verdict in report.verdicts:
        witness = verdict.witness
        verdicts.append({
            "mutant_id": verdict.mutant_id,
            "category": verdict.category,
            "diff_summary": verdict.diff_summary,
            "dimension": dimensions.get(verdict.mutant_id),
            "killable": verdict.killable,
            "witness": None if witness is None else {
                "args": repr(tuple(witness.args)),
                "original": witness.original,
                "mutant": witness.mutant,
            },
        })
    return {"verdicts": verdicts, "unclassified": list(report.unclassified)}


def main():
    plan = json.loads(sys.argv[1])
    out = {"exit_code": None, "exit_meaning": "", "exit_causes": [], "survivor_report": None, "error": None}
    real_stdout = sys.stdout
    sys.stdout = sys.stderr
    try:
        from Detective.cli import _converge_causes
        from Detective.converge import converge
        from Detective.exits import exit_code, exit_meaning

        from Wesker.mu_minus import MU_MINUS_CATALOG

        dimensions = {}
        _record_dimensions(dimensions)
        result = converge(plan["file"], plan["function"], plan["root"], write_dir=None, deadline_s=plan["deadline"],
                          two_sign=plan["two_sign"])
        causes = _converge_causes(result)
        code = exit_code(causes)
        out.update(exit_code=code, exit_meaning=exit_meaning(code), exit_causes=list(causes),
                   survivor_report=_survivor_report(result, dimensions))
        out["unbuilt"] = [[op.key, f"{op.status}: {op.note}"] for op in MU_MINUS_CATALOG
                          if op.status in ("partial", "unsupported")]
        out["catalog"] = [[op.key, list(op.modes)] for op in MU_MINUS_CATALOG]
    except Exception as exc:
        out["error"] = f"{type(exc).__name__}: {exc}"
    sys.stdout = real_stdout
    print(json.dumps(out, default=str), flush=True)


main()
'''


def standing(source: str, module: str, test_source: str, functions: tuple[tuple[str, ...], ...], *, deadline: float,
             parent: str | None = None, two_sign: bool = True, run=subprocess.run) -> tuple[Standing, ...]:
    for path in functions:
        if not path or path[0] != module:
            raise ValueError(f"the callable {path} is not in module {module}")
    home = default_parent() if parent is None else Path(parent)
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home) as root:
        _write_project(root, module, source, test_source)
        return tuple(_converge(root, module, path, deadline, two_sign, run) for path in functions)


def default_parent() -> Path:
    """Where a standing's project root is made when the caller names none: ~/.cache/uroboros/detective (the lead's
    decision). Observed fact, recorded here and not explained: under the system temporary directory Detective exits 3
    (mutant_construction_failed, invalid_verification) on a two-line function; under this directory it does not."""
    return Path.home() / ".cache" / "uroboros" / "detective"


def _write_project(root: str, module: str, source: str, test_source: str) -> None:
    os.makedirs(os.path.join(root, "tests"), exist_ok=True)
    _write(os.path.join(root, f"{module}.py"), source)
    _write(os.path.join(root, TEST_PATH), test_source)
    _write(os.path.join(root, SCRIPT_NAME), CONVERGE_SCRIPT)


def _write(path: str, text: str) -> None:
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)


def _converge(root: str, module: str, path: tuple[str, ...], deadline: float, two_sign: bool, run) -> Standing:
    plan = {
        "file": f"{module}.py",
        "function": ".".join(path[1:]),
        "root": root,
        "deadline": deadline if deadline > 0 else None,
        "two_sign": two_sign,
    }
    argv = [sys.executable, "-I", os.path.join(root, SCRIPT_NAME), json.dumps(plan)]
    limit = 2 * deadline if deadline > 0 else None  # twice Detective's own deadline: its cut returns with its exit code
    try:
        done = run(argv, cwd=root, capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=limit, check=False)
    except subprocess.TimeoutExpired:
        return Standing(path, None, "", (), (), f"Detective did not finish within {2 * deadline} s")
    return _standing_from(path, done)


def _standing_from(path: tuple[str, ...], done) -> Standing:
    payload = _last_json(done.stdout)
    if payload is None:
        return Standing(path, done.returncode, "", (), (), f"the script's output is not a JSON object (exit {done.returncode})")
    if payload.get("error") is not None:
        return Standing(path, None, "", (), (), f"Detective's converge did not run: {payload['error']}")
    return Standing(
        function=path,
        exit_code=payload.get("exit_code"),
        exit_meaning=payload.get("exit_meaning", ""),
        causes=tuple(payload.get("exit_causes", ())),
        survivors=_survivors(payload),
        detail=_detail(payload),
        unbuilt=tuple((str(key), str(why)) for key, why in payload.get("unbuilt", ())),
    )


def _last_json(text: str) -> dict | None:
    lines = text.strip().splitlines()
    if not lines:
        return None
    try:
        payload = json.loads(lines[-1])
    except ValueError:
        return None
    return payload if isinstance(payload, dict) else None


def _survivors(payload: dict) -> tuple[Survivor, ...]:
    report = payload.get("survivor_report")
    if not isinstance(report, dict):
        return ()
    catalog = payload.get("catalog", ())
    return tuple(_survivor({**verdict, "catalog": catalog}) for verdict in report.get("verdicts", []))


def _survivor(verdict: dict) -> Survivor:
    mutant_id = verdict.get("mutant_id", "")
    category = verdict.get("category", "")
    diff = verdict.get("diff_summary", "")
    key = _perturbation(category, verdict.get("dimension"), verdict.get("catalog", ()))
    witness = verdict.get("witness")
    if witness is None or verdict.get("killable") is not True:
        return Survivor(mutant_id, category, diff, None, None, None, key)
    return Survivor(mutant_id, category, diff, _literal_args(witness["args"]), witness["original"], witness["mutant"], key)


def _perturbation(category: str, dimension: str | None, catalog) -> str | None:
    """The key of the first catalog entry one of whose modes is the mode of the mutant's Wesker dimension
    (OUTPUT:<mode>:<line>), Form A and Form B alike (the lead's decision, 2026-12-05). None where no mapping exists: a
    verdict that is not of the negative category, one whose mutant Detective's generation did not give, or a mode the
    catalog does not name. Absence is not emptiness."""
    if category != NEGATIVE_CATEGORY or not dimension:
        return None
    parts = dimension.split(":")
    if len(parts) < 2 or parts[0] != NEGATIVE_CATEGORY:
        return None
    mode = f"{NEGATIVE_CATEGORY}:{parts[1]}"
    for key, modes in catalog:
        if mode in modes:
            return key
    return None


def _literal_args(text: str) -> tuple | None:
    """The witness arguments from their repr, or None when they are not a literal tuple (not expressible)."""
    try:
        value = ast.literal_eval(text)
    except (ValueError, SyntaxError, TypeError, MemoryError, RecursionError):
        return None
    return value if type(value) is tuple else None


EXIT_FIELDS = ("exit_code", "exit_meaning", "exit_causes")


def _detail(payload: dict) -> str:
    """What is absent or unclassified, named: a missing exit field, a missing survivor report, or the survivors with
    no verdict. Absence is never read as an empty result."""
    parts = []
    missing = [field for field in EXIT_FIELDS if field not in payload]
    if missing:
        parts.append("Detective's result lacks " + ", ".join(missing))
    report = payload.get("survivor_report")
    if not isinstance(report, dict):
        parts.append("Detective produced no survivor report")
    elif report.get("unclassified"):
        parts.append(f"{len(report['unclassified'])} survivor(s) with no verdict")
    return "; ".join(parts)


# grounded: witnesses as probes, or residuals.

FATES = ("grounded_probe", "question", "outside_inputs", "no_witness", "witness_inexpressible", "resolved_by_person",
         "acknowledged_free")


@dataclass(frozen=True)
class Fate:
    """What became of one survivor: its callable, mutant id and category, its witness as (role, value) pairs (None
    when there is none), and its fate, one of FATES. resolved_by_person (the run's, not Detective's): the person chose the candidate's
    behaviour at the witness and it cannot be written as an obligation, so it is a named residual (lead's decision, 2026-12-05)."""

    function: tuple[str, ...]
    mutant_id: str
    category: str
    witness: tuple[tuple[str, object], ...] | None
    fate: str
    witness_text: str | None

    def __post_init__(self):
        if self.fate not in FATES:
            raise ValueError(f"unknown survivor fate: {self.fate}")


def grounded(standings: tuple[Standing, ...], brief: Brief, obligations: tuple
             ) -> tuple[tuple[separators.Probe, ...], tuple[Residual, ...], tuple[Fate, ...]]:
    probes: list[separators.Probe] = []
    residuals: list[Residual] = []
    fates: list[Fate] = []
    for stood in standings:
        target = _callable(brief, stood.function)
        for survivor in stood.survivors:
            assignment = _assignment(target, survivor.witness_args)
            if survivor.witness_args is None or survivor.original is None or survivor.mutant is None:
                fates.append(Fate(stood.function, survivor.mutant_id, survivor.category, None, "no_witness", _text(survivor)))
                continue
            if assignment is None:
                fates.append(Fate(stood.function, survivor.mutant_id, survivor.category, None, "witness_inexpressible",
                                  _text(survivor)))
                continue
            probe = separators.Probe(target.path, assignment, "expression", ())
            fate = _fate(obligations, target, assignment)
            fates.append(Fate(stood.function, survivor.mutant_id, survivor.category, assignment, fate, _text(survivor)))
            if fate == "grounded_probe":
                probes.append(probe)
            elif fate == "question":
                residuals.append(Residual(stood.function, probe, survivor.original, survivor.mutant, sign_of(survivor.category)))
    return tuple(probes), tuple(residuals), tuple(fates)


def _text(survivor: Survivor) -> str | None:
    """Detective's witness arguments as their repr text, None when Detective gave none: the arguments that could not be
    expressed stay visible, and their absence is not the same."""
    return None if survivor.witness_args is None else repr(survivor.witness_args)


def _fate(obligations: tuple, target: Callable, assignment: tuple[tuple[str, object], ...]) -> str:
    """outside_inputs when a confirmed precondition is False at the witness (never a probe), else grounded_probe when a
    confirmed obligation speaks there, else question."""
    if _outside_inputs(obligations, target, assignment):
        return "outside_inputs"
    return "grounded_probe" if _speaks(obligations, target, assignment) else "question"


def _outside_inputs(obligations: tuple, target: Callable, assignment: tuple[tuple[str, object], ...]) -> bool:
    names = [param.name for param in target.params]
    env = dict(assignment)
    return any(
        isinstance(ob, Obligation) and ob.status in _CONFIRMED and ob.scope.unit.path == target.path
        and is_precondition(ob, names) and evaluate(separators.claim(ob), env) is False
        for ob in obligations
    )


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
    """A witness argument is grounded when its exact sort (values.sort_of) is the parameter's declared sort, or when
    the parameter declares no sort; any sort in values.SORTS then counts. Anything else is refused (the lead's decision,
    following the 2026-12-05 domain ruling's treatment of sorts: containers have the same standing as scalars)."""
    try:
        arg_sort = values.sort_of(value)
    except ValueError:
        return False
    return sort == "" or arg_sort == sort


def _speaks(obligations: tuple, target: Callable, assignment: tuple[tuple[str, object], ...]) -> bool:
    """True when a confirmed expression obligation of the callable has an applicability that is True at the inputs. An
    input condition says nothing about an outcome (it narrows the inputs), so it does not speak."""
    env = dict(assignment)
    names = [param.name for param in target.params]
    for obligation in obligations:
        if not isinstance(obligation, Obligation):
            continue
        if obligation.status not in _CONFIRMED or obligation.scope.unit.path != target.path:
            continue
        if is_precondition(obligation, names):
            continue
        if evaluate(obligation.applicability, env) is True:
            return True
    return False
