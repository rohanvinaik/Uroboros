"""Unknown (e) of the third stage (docs/ARCHITECTURE.md): are intent tests derived from confirmed premises
(``uroboros.harness.teaching``) as strong as the authored ones?

    uv run python scripts/teaching_measure.py --impl DIR [--only STEM ...] [--union] [--out FILE]

``DIR`` holds a correct implementation of each example module, named as the example's ``path`` (``bands.py``,
``isbn.py``, ...). They are held out and never committed: write them in a scratch folder (``mktemp -d``) and delete it
after. For every example function whose premises define a reference, Detective audits the implementation's mutants
(``detective audit --two-sign --json``, the line's own policy, ``decisions.two_sign_argv``) under (i) the authored
intent tests, as ``contract.render_tests`` lays them out, and (ii) the derived ones, every function's authored source
replaced by ``teaching.intent_tests``; with ``--union``, (iii) both. Each arm runs in its own temporary folder holding
the module and the one test file, contained by the sandbox (``detective.run``).

Before any kill is read, the implementation must be correct: both suites must pass on it (pytest, in the sandbox),
and ``examples/acceptance.py``'s held-out oracle must report no failure where the example has one. A function whose
arm reports failing, erroring or unloadable tests is reported, never scored.

Prints one row per function: Detective's ``kill_pct``, ``value_killed``/``total_mutants``, the killable gaps and the
test counts per arm, and the survivors only the derived arm leaves, each with the input Detective names to kill it.
"""

from __future__ import annotations

import argparse
import ast
import copy
import difflib
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from uroboros.harness import contract, decisions, detective, premises, teaching

EXAMPLES = ROOT / "examples"
ORACLES = {"bands": "bands", "duration": "duration", "isbn": "isbn", "money": "money", "slug": "slug", "ranges": "ranges"}
_KEPT = (
    "kill_pct", "value_killed", "total_mutants", "test_count", "mutant_complete", "line_complete", "killable_gaps",
    "candidate_equivalent", "crash_only_equivalent", "unclassified", "failing_tests", "errored_tests", "load_failed",
)


def seated(form: Path) -> dict:
    code, built = contract.seat_contract(json.loads(form.read_text()))
    if code != "ok":
        raise SystemExit(f"{form.name}: seat {code}")
    return built


def derived_contract(built: dict) -> tuple:
    """The contract with every function's authored intent source replaced by its derived one, and each function's
    derivation code."""
    swapped = copy.deepcopy(built)
    codes = {}
    for qualname in contract.call_order(built):
        code, source = teaching.intent_tests(built, qualname)
        codes[qualname] = code
        if code == "ok":
            contract._find(swapped, qualname)[0]["intent_test"]["source"] = source
    return swapped, codes


def suite(built: dict) -> str:
    status, tests = contract.render_tests(built)
    if status != "ok":
        raise SystemExit(f"render_tests: {status}")
    return tests


def project(folder: Path, module: Path, path: str, tests: str) -> None:
    (folder / path).parent.mkdir(parents=True, exist_ok=True)
    (folder / path).write_text(module.read_text())
    (folder / "tests").mkdir(exist_ok=True)
    (folder / "tests" / f"test_{Path(path).stem}.py").write_text(tests)


def pytest_counts(module: Path, path: str, tests: str) -> dict:
    """The suite run on the implementation under pytest, in the sandbox: ``{"passed", "failed", "tail"}``."""
    with tempfile.TemporaryDirectory(prefix="uroboros-teaching-gate-") as scratch:
        folder = Path(scratch)
        project(folder, module, path, tests)
        (folder / "pytest.ini").write_text("[pytest]\npythonpath = .\n")
        command = detective.sandboxed([sys.executable, "-I", "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "-c", str(folder / "pytest.ini"), "tests"], folder)
        done = subprocess.run(command, cwd=folder, text=True, capture_output=True, check=False, timeout=900)
    last = (done.stdout.strip().splitlines() or [""])[-1]
    count = {kind: int(n) for n, kind in re.findall(r"(\d+) (passed|failed|error)", last)}
    return {"passed": count.get("passed", 0), "failed": count.get("failed", 0) + count.get("error", 0), "tail": last}


def oracle(name: str, impl: Path) -> dict:
    """``examples/acceptance.py NAME DIR`` over the implementation, in the sandbox."""
    with tempfile.TemporaryDirectory(prefix="uroboros-teaching-oracle-") as scratch:
        command = detective.sandboxed([sys.executable, "-I", "-B", str(EXAMPLES / "acceptance.py"), name, str(impl)], Path(scratch))
        done = subprocess.run(command, cwd=scratch, text=True, capture_output=True, check=False, timeout=900)
    try:
        out = json.loads(done.stdout)
    except ValueError:
        return {"failures": None, "error": done.stderr.strip()[-300:]}
    return {"cases": out.get("cases"), "failures": out.get("failures")}


def audit(module: Path, path: str, function: str, tests: str, eng: dict) -> dict:
    with tempfile.TemporaryDirectory(prefix="uroboros-teaching-audit-") as scratch:
        folder = Path(scratch)
        project(folder, module, path, tests)
        res = detective.run(decisions.two_sign_argv(["audit", f"{path}::{function}"]), folder, eng, 1800)
    payload = res.get("payload") or {}
    kept = {key: payload.get(key) for key in _KEPT}
    basis = payload.get("function_basis") or {}
    kept["killed_ids"] = sorted({m for item in basis.get("admitted") or [] for m in (item.get("discharged") or {}).get("mutation_dims") or []})
    kept["mutant_ids"] = sorted((basis.get("obligations") or {}).get("mutation_dims") or [])
    kept["equivalent_ids"] = sorted(payload.get("candidate_equivalent_ids") or [])
    kept.update({"exit": res["exit"], "seconds": res["seconds"], "sandbox": res["sandbox"]})
    if not payload:
        kept["stderr"] = (res.get("stderr") or "")[-600:]
    return kept


def gaps(row: dict) -> dict:
    """Each killable gap by its mutant id: ``{id: text}``."""
    out = {}
    for text in row.get("killable_gaps") or []:
        found = re.search(r"\[([A-Z]+_[0-9a-f]+)\]", text)
        out[found.group(1) if found else text] = text
    return out


def describe(mutant: str, survived_in: dict) -> str:
    """A mutant one arm kills, as the other arm left it: a killable gap with the input Detective names, a candidate
    equivalent, or unclassified."""
    gap = gaps(survived_in).get(mutant)
    if gap is not None:
        return gap
    return f"{mutant} ({'candidate equivalent' if mutant in survived_in['equivalent_ids'] else 'survived, unclassified'})"


def mutant_diffs(module: Path, function: str, eng: dict) -> dict:
    """Each of the function's mutants by its id, as the lines it changes: Wesker's own generation over the
    implementation's syntax tree (nothing of the implementation is run), loaded from the engine Detective uses."""
    sys.path[:0] = [p for p in eng["pythonpath"].split(":") if p and p not in sys.path]
    from Wesker import (
        engine as wesker,  # the engine's own checkout, resolved at run time
    )

    tree = ast.parse(module.read_text())
    node = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == function)
    before = ast.unparse(node).splitlines()
    out = {}
    for mutant in wesker.generate_mutants(node, set(wesker.MutationCategory), max_per_category=0):
        after = ast.unparse(mutant.mutated_node).splitlines()
        changed = [line.strip() for line in difflib.unified_diff(before, after, lineterm="", n=0) if line[:1] in "+-" and line[:3] not in ("---", "+++")]
        out[mutant.mutant_id] = " => ".join(changed)
    return out


def measure(impl: Path, only: list, union: bool) -> list:
    eng = detective.engine()
    rows = []
    for form in sorted(EXAMPLES.glob("*.form.json")):
        built = seated(form)
        path = built["path"]
        stem = Path(path).stem
        if only and stem not in only:
            continue
        module = impl / path
        if not module.is_file():
            rows.append({"example": form.name, "skipped": f"no implementation at {module}"})
            continue
        swapped, codes = derived_contract(built)
        arms = {"authored": suite(built), "derived": suite(swapped)}
        if union:
            both = copy.deepcopy(built)
            for qualname in contract.call_order(built):
                node = contract._find(both, qualname)[0]
                derived = contract._find(swapped, qualname)[0]["intent_test"]["source"]
                node["intent_test"]["source"] = node["intent_test"]["source"].rstrip() + "\n\n\n" + derived
            arms["union"] = suite(both)
        checks = {arm: pytest_counts(module, path, tests) for arm, tests in arms.items()}
        accepted = oracle(ORACLES[stem], impl) if stem in ORACLES else {"failures": None, "note": "no held-out oracle"}
        for qualname in contract.call_order(built):
            node = contract._find(built, qualname)[0]
            row: dict = {"example": form.name, "function": qualname, "derived": codes[qualname], "pytest": checks, "oracle": accepted}
            if premises.reference(built, qualname) is None:
                row["measured"] = "no reference: the premises state properties only"
                rows.append(row)
                continue
            row["measured"] = "yes"
            row["arms"] = {arm: audit(module, path, node["function"], tests, eng) for arm, tests in arms.items()}
            authored, derived = row["arms"]["authored"], row["arms"]["derived"]
            diffs = mutant_diffs(module, node["function"], eng)
            row["killed_by_authored_only"] = [f"{describe(m, derived)}: {diffs.get(m, '?')}" for m in sorted(set(authored["killed_ids"]) - set(derived["killed_ids"]))]
            row["killed_by_derived_only"] = [f"{describe(m, authored)}: {diffs.get(m, '?')}" for m in sorted(set(derived["killed_ids"]) - set(authored["killed_ids"]))]
            rows.append(row)
            print(summary_line(row), file=sys.stderr, flush=True)
    return rows


def summary_line(row: dict) -> str:
    """One function: per arm, Detective's detection rate (value and crash kills), the mutants detected and those pinned
    by value out of all, the killable gaps and the test count; then how many only one arm detects."""

    def arm(name: str) -> str:
        a = row["arms"].get(name)
        if a is None:
            return ""
        broken = [k for k in ("failing_tests", "errored_tests", "load_failed") if a.get(k)]
        return (
            f"{name} {a.get('kill_pct')}% detected {len(a['killed_ids'])} value {a.get('value_killed')} of {a.get('total_mutants')}"
            f" gaps {len(a.get('killable_gaps') or [])} tests {a.get('test_count')}{' BROKEN:' + ','.join(broken) if broken else ''}"
        )

    only = f"authored-only {len(row['killed_by_authored_only'])} derived-only {len(row['killed_by_derived_only'])}"
    return f"{row['function']}: " + " | ".join(filter(None, (arm(n) for n in ("authored", "derived", "union")))) + f" | {only}"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--impl", type=Path, required=True, help="folder of correct implementations, never committed")
    parser.add_argument("--only", nargs="*", default=[], help="module stems to measure (bands, isbn, ...)")
    parser.add_argument("--union", action="store_true", help="also audit the authored and derived tests together")
    parser.add_argument("--out", type=Path, help="write the rows as JSON here (outside the repository)")
    args = parser.parse_args()
    rows = measure(args.impl.resolve(), args.only, args.union)
    text = json.dumps(rows, indent=1, ensure_ascii=False)
    if args.out:
        args.out.write_text(text)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
