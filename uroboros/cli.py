"""The command line: `uroboros build` (docs/BUILD_SPEC.md, L7, the cli.py row; docs/SEMANTIC_COMPUTER.md, The controller's moves).

Rohan's words behind it. 2026-12-04: "while Uroboros is written as if driven directly by a human operator, the cheap hack/dirty
run I'm using right now is to have an LLM like you actually be the "human" driving it. That shouldn't actually change anything
about Urobros itself": the person is read from standard input, and --authority records whether an answer is the person's or an
operator's in their place. Admission delivers the exact bytes (SEMANTIC_COMPUTER, deliver). Commits carry no AI attribution.

Frozen interface (L7, cli.py; the lead's brief for the build loop):
    Exit codes, also in --help: 0 delivered (or delivered on defaults: the ending delivered_on_defaults, a frame default in force), 1 handed back, 2 refused to start, 3 a fault of Uroboros itself: an uncaught exception
        in the run, recorded as a "fault" entry (the traceback's last line) and printed.
    uroboros build --brief PATH --declarations PATH --module NAME --out DIR [--ceiling N] --authority {person,operator}
        [--model-timeout S] [--test-timeout S] [--detective-deadline S] [--no-detective]
    main(argv=None, *, stdin=None, stdout=None, instruments=None) -> int. The exit code: 0 delivered, 1 handed back, 2 a refusal
        to start. instruments is a run.Instruments (a test gives fakes); None gives real_instruments().
    real_instruments() -> run.Instruments: the real reader, reviewer, GSE, the deterministic reader (gse_code.read_span with the seed lexicon),
        the 4B's clauses, the confirmer, writer, observer, Detective adapter and banks.
    The ceiling is budget.ceiling(flag): without the flag or UROBOROS_CEILING it is a ValueError, printed, and exit 2. --out must
        not exist or be empty. The run record is <out>/record/run.jsonl; the episode is <out>/episode/episode.jsonl with its objects/
        store (episode.py): the header first, each step with its calls and consequence, the outcome last, also for a fault.
    On deliver: <out>/<module>.py holds exactly the incumbent's bytes (its digest is checked after writing), and
        <out>/report.txt and <out>/report.json hold the report. On hand_back: the incumbent, if any, is <out>/<module>.handed_back.py,
        with the report and its reason.

The lead's decisions, not Rohan's rulings: the authored bounds are the `# bound: <class>` comments of the declarations file
(brief.py), each measured on every accepted incumbent (run.py); the values of
the three limits are recorded with the ceiling at the start of the run; an ask with no question (a brief conflict, spans
left unread after the reading budget, a reviewer that abstained, a confirmer that abstained or whose dissent the reading budget ended on) is printed and the run hands back with its text as the
reason, so the person revises the brief; a Detective residual is a question (run.py). The defaults of the three limits below (MODEL_TIMEOUT, TEST_TIMEOUT,
DETECTIVE_DEADLINE) are properties of the instruments, not task budgets, which are σ's; lint_fixable reads ruff's own fix report
(a region whose findings all carry a safe fix).

Standard library and the package's own sources.
"""

import argparse
import ast
import dataclasses
import functools
import json
import subprocess
import sys
import tempfile
import traceback
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import TextIO

from uroboros import (
    admission,
    bank_budget,
    bank_duplication,
    bank_lint,
    bank_naming,
    bank_organization,
    bank_paradigm,
    brief,
    budget,
    detective_adapter,
    clauses,
    confirm,
    detective_banks,
    episode as episodes,
    example_compiler,
    example_conflicts,
    gse_code,
    gse_code_lexicon,
    gse_reader,
    observer,
    reader,
    record,
    report,
    review,
    run,
    state as state_module,
    writer,
)

MODEL_TIMEOUT = 300.0
TEST_TIMEOUT = 10.0
DETECTIVE_DEADLINE = 120.0
REFUSED = 2
FAULT = 3
EXIT_CODES = "exit codes: 0 delivered, or delivered on defaults, 1 handed back, 2 refused to start, 3 fault of Uroboros itself (an uncaught exception, recorded)"
RECORD_DIRECTORY = "record"
EPISODE_DIRECTORY = "episode"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="uroboros", description="Uroboros: build a module from a brief.", epilog=EXIT_CODES)
    commands = parser.add_subparsers(dest="command", required=True)
    build = commands.add_parser("build", help="build one module from a brief and its declarations", epilog=EXIT_CODES)
    build.add_argument("--brief", required=True, type=Path, help="the brief, as text")
    build.add_argument("--declarations", required=True, type=Path, help="the declared interface, as Python headers")
    build.add_argument("--module", required=True, help="the module's name")
    build.add_argument("--out", required=True, type=Path, help="a directory that does not exist or is empty")
    build.add_argument("--ceiling", type=int, help="the instrument ceiling (else the UROBOROS_CEILING variable)")
    build.add_argument("--authority", required=True, choices=("person", "operator"),
                       help="who answers a question: the person, or an operator in their place")
    build.add_argument("--model-timeout", type=float, default=MODEL_TIMEOUT, help="seconds for each model call")
    build.add_argument("--test-timeout", type=float, default=TEST_TIMEOUT, help="seconds for each call a test makes")
    build.add_argument("--detective-deadline", type=float, default=DETECTIVE_DEADLINE, help="seconds for each Detective run")
    build.add_argument("--no-detective", action="store_true", help="do not run Detective's standing")
    build.add_argument("--from", dest="start_from", type=Path, default=None,
                       help="a Python file whose text is the incumbent the build starts from")
    return parser


def main(argv: Sequence[str] | None = None, *, stdin: TextIO | None = None, stdout: TextIO | None = None,
         instruments: run.Instruments | None = None, environment: Callable[[], dict] | None = None) -> int:
    """environment reads what the episode's header records of the machine (episode.environment); a run with the real instruments
    reads it, a run given instruments (a test's fakes) records every such value as null, unless it is given one."""
    out = stdout if stdout is not None else sys.stdout
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as stop:
        return stop.code if isinstance(stop.code, int) else 0
    found = environment or (episodes.environment if instruments is None else episodes.unavailable)
    started = _start(args, stdin if stdin is not None else sys.stdin, out, instruments or real_instruments(), found)
    if isinstance(started, int):
        return started
    try:
        return _finish(args, started, out)
    except BaseException as fault:  # a fault of Uroboros itself is not a hand back; an interrupt is written, then raised again
        code = _fault(started, fault, args.out)
        if not isinstance(fault, Exception):
            raise
        return code


def _fault(started: run.Run, fault: BaseException, out: Path) -> int:
    line = traceback.format_exception_only(type(fault), fault)[-1].strip()
    record.append(started.record, "fault", {"line": line})
    _outcome(started, out, started.options.module, "fault", line, None)
    print(f"uroboros: fault: {line}", file=sys.stderr)
    return FAULT


# Starting: every refusal is exit 2.

def _start(args: argparse.Namespace, stdin: TextIO, out: TextIO, instruments: run.Instruments,
           found: Callable[[], dict]) -> run.Run | int:
    try:
        ceiling = budget.ceiling(args.ceiling)
        intake = _intake(args)
        start = _start_text(args.start_from)
        directory = _prepare(args.out)
    except (ValueError, OSError, FileExistsError) as refusal:
        print(f"uroboros: {refusal}", file=sys.stderr)
        return REFUSED
    options = run.Options(args.module, args.authority, ceiling, args.model_timeout, args.test_timeout,
                          args.detective_deadline, not args.no_detective)
    opened = record.open_record(directory / RECORD_DIRECTORY)
    record.append(opened, "ceiling", {"value": ceiling.value, "source": ceiling.source, "model_timeout": options.model_timeout,
                                       "test_timeout": options.test_timeout, "detective_deadline": options.detective_deadline})
    record.append(opened, "examples", _example_blocks(intake[0], intake[2]))
    kept = episodes.open_episode(directory / EPISODE_DIRECTORY)
    episodes.header(kept, brief=intake[0].text, declarations=intake[1], module=args.module, authority=args.authority,
                    ceiling={"value": ceiling.value, "source": ceiling.source},
                    timeouts={"model": options.model_timeout, "test": options.test_timeout, "detective": options.detective_deadline},
                    detective=options.detective, found=found(), start_from=start)
    started = run.Run(intake[0], intake[1], options, instruments, opened, stdin, out, episode=kept, examples=intake[2])
    if start is not None:
        run.start_from(started, start)
    return started


def _start_text(path: Path | None) -> str | None:
    """The text of the file --from names, which must parse as Python: a refusal names the path and the reason (exit 2)."""
    if path is None:
        return None
    try:
        text = path.read_text(encoding="utf-8")
        ast.parse(text, filename=str(path))
    except OSError as error:
        raise ValueError(f"--from {path}: {error.strerror or error}") from error
    except (SyntaxError, UnicodeDecodeError) as error:
        raise ValueError(f"--from {path}: not Python: {error}") from error
    return text


def _intake(args: argparse.Namespace) -> tuple[brief.Brief, str, tuple[example_compiler.Compiled, ...]]:
    """The brief, its declarations and its examples compiled (2C unit 5). A refused example or a conflict between two is a
    ValueError that names every one, one per line: the run does not start."""
    declarations = args.declarations.read_text(encoding="utf-8")
    parsed = brief.read_brief(args.brief.read_text(encoding="utf-8"), args.module, declarations)
    examples = example_compiler.compile_all(parsed)
    problems = _example_problems(parsed, examples)
    if problems:
        raise ValueError("\n".join(problems))
    return parsed, declarations, examples


def _example_problems(parsed: brief.Brief, examples: tuple[example_compiler.Compiled, ...]) -> list[str]:
    lines = {block.id: brief.line_of(parsed.text, block.start) for block in parsed.examples}
    refused = [f"brief line {item.line}: {item.code}: {item.detail}" for item in examples if item.obligation is None]
    clashes = [f"brief lines {lines[found.first]} and {lines[found.second]}: contradiction: {found.detail}"
               for found in example_conflicts.conflicts(examples, parsed)]
    return refused + clashes


def _example_blocks(parsed: brief.Brief, examples: tuple[example_compiler.Compiled, ...]) -> dict:
    """The examples entry's payload: each block's id, its line, its code and the id of its obligation (null when refused)."""
    return {"blocks": [{"id": block.id, "line": brief.line_of(parsed.text, block.start), "code": item.code,
                        "obligation": None if item.obligation is None else item.obligation.id,
                        **({"obligations": [ob.id for ob in item.obligations]} if len(item.obligations) > 1 else {})}
                       for block, item in zip(parsed.examples, examples)]}


def _prepare(directory: Path) -> Path:
    if directory.exists() and (not directory.is_dir() or any(directory.iterdir())):
        raise FileExistsError(f"--out {directory} must not exist or be an empty directory")
    directory.mkdir(parents=True, exist_ok=True)
    return directory


# Finishing: deliver or hand back, with the report.

def _finish(args: argparse.Namespace, started: run.Run, out: TextIO) -> int:
    finished = run.drive(started)
    if finished.outcome == run.DELIVERED:
        finished = _deliver(args, finished)
    if finished.outcome == run.DELIVERED:
        ending = state_module.ending_of(finished.state)  # delivered_on_defaults where a frame default is in force, else delivered
        written = _write_report(args.out, finished, ending)
        _outcome(started, args.out, args.module, ending, finished.reason, written)
        print(f"{'delivered on defaults' if ending == run.DELIVERED_ON_DEFAULTS else 'delivered'}: {args.out / f'{args.module}.py'}", file=out)
        return 0
    _hand_back(args, finished)
    written = _write_report(args.out, finished)
    _outcome(started, args.out, args.module, run.HANDED_BACK, finished.reason, written)
    print(f"handed back: {finished.reason}", file=out)
    return 1


def _deliver(args: argparse.Namespace, finished: run.Finish) -> run.Finish:
    """Write the incumbent's exact bytes and check their digest; a mismatch is a hand back that names it."""
    incumbent = finished.state.incumbent
    assert incumbent is not None
    target = args.out / f"{args.module}.py"
    target.write_bytes(incumbent.source.encode("utf-8"))
    if admission.digest(target.read_bytes()) == incumbent.digest:
        return finished
    return run.Finish(run.HANDED_BACK, "the bytes written differ from the bytes observed", finished.state)


def _hand_back(args: argparse.Namespace, finished: run.Finish) -> None:
    incumbent = finished.state.incumbent
    if incumbent is not None:
        (args.out / f"{args.module}.handed_back.py").write_bytes(incumbent.source.encode("utf-8"))


def _write_report(directory: Path, finished: run.Finish, ending: str | None = None) -> str:
    """Write report.txt and report.json; the JSON text. ending is the delivered run's ending (delivered or delivered_on_defaults)."""
    made = report.report(finished.state, ending or finished.outcome, finished.reason)
    (directory / "report.txt").write_text(report.render(made), encoding="utf-8")
    saved = report.as_json(made)
    (directory / "report.json").write_text(saved, encoding="utf-8")
    return saved


def _outcome(started: run.Run, directory: Path, module: str, result: str, reason: str, saved: str | None) -> None:
    """The episode's last entry: how the run ended, its report as report.json holds it (null when none was written, as in a
    fault), and the paths of the files that exist."""
    if started.episode is None or started.episode.closed:
        return
    names = (f"{module}.py", f"{module}.handed_back.py", "report.txt", "report.json")
    episodes.outcome(started.episode, result=result, reason=reason, report=None if saved is None else json.loads(saved),
                     files=[str(directory / name) for name in names if (directory / name).exists()])


# The real instruments.

THIRD_REGISTERS = ("first", "second", "third")  # the registers the real reader reads in: the third reads a class's state (Phase 2M)

def real_instruments() -> run.Instruments:
    lexicon = gse_code_lexicon.seed()
    return run.Instruments(
        propose=reader.propose,
        review=review.review,
        review_abstention=review.review_abstention,
        read_gse=gse_reader.read_span,
        read_code=functools.partial(gse_code.read_span, lexicon=lexicon, registers=THIRD_REGISTERS),
        clauses=clauses.propose,
        confirm=confirm.confirm,
        write=writer.write,
        observe=observer.observe,
        standing=detective_adapter.standing,
        grounded=detective_adapter.grounded,
        votes=_votes,
        measure=bank_budget.measure,
        lint_fixable=_lint_fixable,
        lint_fix=_lint_fix,
        decompose=_decompose,
        lexicon=lexicon,
        registers=THIRD_REGISTERS,
    )


def _votes(incumbent_source: str | None, candidate_source: str, module: str, *, behaviour_preserved: bool,
           timeout: float) -> tuple:
    regions = detective_banks.regions(candidate_source, module)
    return (
        detective_banks.votes(candidate_source, module)
        + bank_duplication.votes(candidate_source, module)
        + bank_organization.votes(candidate_source, module)
        + bank_budget.votes(incumbent_source, candidate_source, module, regions, behaviour_preserved=behaviour_preserved,
                            timeout=timeout)
        + bank_paradigm.votes(candidate_source, module)
        + bank_lint.votes(candidate_source, module)
        + bank_naming.votes(candidate_source, module)
    )


def _lint_fixable(source: str, module: str) -> frozenset:
    """The regions whose every pinned-lint finding carries a safe fix of ruff's own."""
    rows, _reason = bank_lint.findings(source, module, subprocess.run, bank_lint.TIMEOUT)
    if not rows:
        return frozenset()
    found = set()
    for path, node in detective_banks.regions(source, module):
        first, last = bank_lint.span(node)
        inside = [row for row in rows if first <= row["location"]["row"] <= last]
        if inside and all((row.get("fix") or {}).get("applicability") == "safe" for row in inside):
            found.add(path)
    return frozenset(found)


def _lint_fix(source: str, module: str) -> str | None:
    """The source after the pinned ruff's own safe fixes, or None when ruff did not run."""
    with tempfile.TemporaryDirectory(prefix="uroboros-lint-fix-") as directory:
        target = Path(directory) / f"{module}.py"
        target.write_text(source, encoding="utf-8")
        command = [*bank_lint.RUFF_COMMAND, "check", "--isolated", "--select", bank_lint.RULES, "--fix", "--no-cache", str(target)]
        try:
            done = subprocess.run(command, capture_output=True, text=True, timeout=bank_lint.TIMEOUT, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return target.read_text(encoding="utf-8") if done.returncode in (0, 1) else None


DECOMPOSE_SCRIPT = '''
import json, os, sys
plan = json.loads(sys.argv[1])
os.chdir(plan["root"])
sys.path.insert(0, plan["root"])
from Detective.decompose_apply import apply_decomposition
real_stdout = sys.stdout
sys.stdout = sys.stderr
result = apply_decomposition(plan["file"], plan["function"], plan["root"], write=True, deadline_s=plan["deadline"])
sys.stdout = real_stdout
print(json.dumps({"applied": len(result.applied), "budget_exhausted": result.budget_exhausted}), flush=True)
'''


def _decompose(source: str, module: str, region: tuple[str, ...], test_source: str, *, deadline: float) -> str | None:
    """Detective's apply_decomposition with write=True on a temporary project holding the source and the tests, run in a
    child; the written module, or None when Detective could not be driven."""
    home = detective_adapter.default_parent()
    home.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=home) as root:
        (Path(root) / "tests").mkdir()
        (Path(root) / f"{module}.py").write_text(source, encoding="utf-8")
        (Path(root) / detective_adapter.TEST_PATH).write_text(test_source, encoding="utf-8")
        plan = {"root": root, "file": f"{module}.py", "function": ".".join(region[1:]), "deadline": deadline}
        try:
            done = subprocess.run([sys.executable, "-I", "-c", DECOMPOSE_SCRIPT, json.dumps(plan)], cwd=root,
                                  capture_output=True, text=True, stdin=subprocess.DEVNULL, timeout=2 * deadline, check=False)
        except (OSError, subprocess.TimeoutExpired):
            return None
        if done.returncode != 0:
            return None
        return (Path(root) / f"{module}.py").read_text(encoding="utf-8")
