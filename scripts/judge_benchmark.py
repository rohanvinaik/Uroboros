"""The measurement that chooses the junction's judge (docs/ARCHITECTURE.md, The build, item 1; harness/junction.py).

Two correct units, the age bands and the usage bill, each with weakened intent tests, as an author in a hurry writes
them. Every first-order mutant of their hole expressions is enumerated: each comparison or arithmetic operator flipped,
each integer constant moved by one, each conditional's branches swapped. A mutant is kept when the weakened tests let it
through and it differs from the correct code somewhere on a small grid: exactly the code the junction exists to catch.

Each kept mutant goes to each candidate judge in one call, through ``junction.judge`` (the junction's one
implementation), as Detective would pin it: its distinguishing witnesses, each with the mutant's own observed value,
beside a few witnesses where it agrees with the correct code. Each function's correct code also goes once, at its
boundaries, with the billing record the prose never describes (``total_cents`` at -1 everywhere), which must read
``not_entailed``. Scored per model:

- caught: kept mutants with at least one contradiction on a distinguishing witness;
- false holds: ``contradicts`` or ``cannot_tell`` on a witness where the observed value is the correct code's;
- not_entailed: counted apart, on distinguishing and on agreeing witnesses;
- failed: calls that left no verdicts.

Live: it calls the local Ollama at temperature 0 without thinking, and never more than ``--cap`` wire calls in all.
``--dry-run`` enumerates the mutants and witnesses and makes no call.

    uv run python scripts/judge_benchmark.py [--models qwen3.5:4b,gemma3:4b] [--cap 150] [--dry-run] [--out FILE]
"""

from __future__ import annotations

import argparse
import ast
import copy
import json
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tests"))

from test_build_scenarios import WEAK_BANDS  # the scenarios' own weak bands: one source

from uroboros.harness import contract, junction, model

CANDIDATES = ("qwen3.5:4b", "gemma3:4b", "qwen3:4b-instruct-2507-q4_K_M", "granite4.2:8b", "qwen3:8b")
NO_THINKING = ("gemma3:4b",)  # no thinking capability (``ollama show``): ``think`` is not sent at all
WRITER = "qwen3.5:4b"

# ── The units ────────────────────────────────────────────────────────────────────────────────────────────────────

BANDS = {
    "form": "age-bands.form.json",
    "module": "def age_band(age):\n    if {refused}:\n        raise ValueError(age)\n    return {band}\n",
    "fills": {"refused": "age < 0", "band": "'child' if age <= 12 else 'teen' if age <= 19 else 'adult' if age <= 64 else 'senior'"},
    "holes": {"refused": "age_band", "band": "age_band"},
    "grid": {"age_band": [{"age": a} for a in range(-3, 71)]},
    "boundaries": {"age_band": [{"age": a} for a in (0, 12, 13, 19, 20, 64, 65, -1)]},
}
BILLING = {
    "form": "usage-bill.form.json",
    "module": (
        "def excess_units(used, included):\n    return {result}\n\n\n"
        "def total_cents(used, included, rate_cents, base_cents):\n    return base_cents + ({metered_charge})\n"
    ),
    "fills": {"result": "0 if used <= included else used - included", "metered_charge": "excess_units(used, included) * rate_cents"},
    "holes": {"result": "total_cents.excess_units", "metered_charge": "total_cents"},
    "grid": {
        "total_cents.excess_units": [{"used": u, "included": i} for u in range(13) for i in range(13)],
        "total_cents": [{"used": u, "included": i, "rate_cents": r, "base_cents": b} for u in range(13) for i in range(13) for r in (0, 1, 3) for b in (0, 5)],
    },
    "boundaries": {
        "total_cents.excess_units": [{"used": u, "included": i} for u, i in ((9, 9), (10, 9), (4, 9), (0, 0), (8, 0))],
        "total_cents": [{"used": u, "included": i, "rate_cents": r, "base_cents": b} for u, i, r, b in ((9, 9, 3, 0), (10, 9, 3, 19), (15, 9, 12, 125), (0, 0, 0, 0), (-1, -1, -1, -1))],
    },
}


def _seated(name: str) -> dict:
    code, built = contract.seat_contract(json.loads((ROOT / "examples" / name).read_text()))
    assert code == "ok", code
    return built


def _at_the_boundary(stmt: ast.stmt) -> bool:
    """``assert f(n, n, ...) == ...``: an assertion at the allowance itself, used equal to included."""
    call = stmt.test.left if isinstance(stmt, ast.Assert) and isinstance(stmt.test, ast.Compare) else None
    if not (isinstance(call, ast.Call) and len(call.args) >= 2 and all(isinstance(a, ast.Constant) for a in call.args[:2])):
        return False
    return call.args[0].value == call.args[1].value


def _weakened(unit: dict) -> dict:
    """The unit's contract with weakened intent tests: the scenarios' WEAK_BANDS for the bands; for the bill, every
    assertion at the boundary (used equal to included) dropped."""
    built = _seated(unit["form"])
    for qualname in contract.call_order(built):
        test = contract._find(built, qualname)[0]["intent_test"]
        if unit is BANDS:
            test["source"] = WEAK_BANDS
            continue
        tree = ast.parse(test["source"])
        for fn in tree.body:
            if isinstance(fn, ast.FunctionDef):
                fn.body = [s for s in fn.body if not _at_the_boundary(s)] or [ast.Pass()]
        test["source"] = ast.unparse(tree) + "\n"
    return built


# ── Mutants, behaviour and witnesses ─────────────────────────────────────────────────────────────────────────────

_FLIPS = {ast.Lt: (ast.LtE, ast.Gt), ast.LtE: (ast.Lt, ast.GtE), ast.Gt: (ast.GtE, ast.Lt), ast.GtE: (ast.Gt, ast.LtE), ast.Eq: (ast.NotEq,), ast.NotEq: (ast.Eq,)}
_SWAPS = {ast.Add: (ast.Sub,), ast.Sub: (ast.Add,), ast.Mult: (ast.Add, ast.FloorDiv), ast.FloorDiv: (ast.Mult,), ast.Div: (ast.Mult,)}


def _swap(node: ast.IfExp) -> None:
    node.body, node.orelse = node.orelse, node.body


def mutants(source: str) -> list:
    """Every first-order mutant of one expression, as ``(what, source)``, in a fixed order."""
    tree = ast.parse(source, mode="eval")
    out: list = []
    for index, node in enumerate(ast.walk(tree)):

        def variant(change, what: str, index: int = index) -> None:
            twin = copy.deepcopy(tree)
            change(list(ast.walk(twin))[index])
            out.append((what, ast.unparse(twin)))

        if isinstance(node, ast.Compare):
            for j, op in enumerate(node.ops):
                for other in _FLIPS.get(type(op), ()):
                    variant(lambda n, j=j, other=other: n.ops.__setitem__(j, other()), f"{type(op).__name__}->{other.__name__}")
        elif isinstance(node, ast.BinOp):
            for other in _SWAPS.get(type(node.op), ()):
                variant(lambda n, other=other: setattr(n, "op", other()), f"{type(node.op).__name__}->{other.__name__}")
        elif isinstance(node, ast.Constant) and isinstance(node.value, int) and not isinstance(node.value, bool):
            for step in (1, -1):
                variant(lambda n, step=step: setattr(n, "value", n.value + step), f"{node.value}->{node.value + step}")
        elif isinstance(node, ast.IfExp):
            variant(_swap, "swap IfExp branches")
    return out


def functions(unit: dict, fills: dict) -> dict:
    """The unit's module with these hole fills, as callables. The benchmark's own code, never a model's."""
    space: dict = {}
    exec(compile(unit["module"].format(**fills), "<benchmark>", "exec"), space)  # noqa: S102 — mutants of known code
    return space


def outcome(fn, args: dict) -> dict:
    """What one call gives, in the record's form."""
    try:
        return {"returns": repr(fn(**args))}
    except Exception as exc:  # noqa: BLE001 — a raise is an outcome
        return {"raises": type(exc).__name__, "message": str(exc)}


def passes(space: dict, tests: str) -> bool:
    """Whether a module passes intent tests (run in its namespace, beside the tests' own ``import pytest``)."""
    scope = {**space, "pytest": pytest}
    try:
        exec(compile(tests, "<intent>", "exec"), scope)  # noqa: S102
        for name, test in list(scope.items()):
            if name.startswith("test_") and callable(test):
                test()
    except (Exception, pytest.fail.Exception):  # noqa: BLE001 — pytest's own failure is not an Exception
        return False
    return True


def call_text(name: str, args: dict) -> str:
    return f"{name}({', '.join(f'{k}={v!r}' for k, v in args.items())})"


def _nearest(points: list, target: dict, count: int) -> list:
    return sorted(points, key=lambda a: sum(abs(a[k] - target[k]) for k in a))[:count]


def plan(unit: dict) -> list:
    """The unit's calls: each kept mutant's (distinguishing witnesses, three at most, and the two nearest agreeing ones),
    then each function's correct code at its boundaries. ``[{"qualname", "mutant", "records", "differing"}]``."""
    built = _weakened(unit)
    full = _seated(unit["form"])
    right = functions(unit, unit["fills"])
    for qualname in contract.call_order(full):
        assert passes(right, contract._find(full, qualname)[0]["intent_test"]["source"]), f"the correct {qualname} fails its own intent tests"
    calls: list = []
    for hole, qualname in unit["holes"].items():
        name = qualname.rpartition(".")[2]
        weak = contract._find(built, qualname)[0]["intent_test"]["source"]
        for what, source in mutants(unit["fills"][hole]):
            space = functions(unit, {**unit["fills"], hole: source})
            if not passes(space, weak):
                continue
            grid = unit["grid"][qualname]
            differ = [a for a in grid if outcome(space[name], a) != outcome(right[name], a)]
            if not differ:
                continue  # equivalent on the grid
            chosen = [differ[0], differ[len(differ) // 2], differ[-1]] if len(differ) >= 3 else differ
            chosen = list({json.dumps(a): a for a in chosen}.values())
            agree = _nearest([a for a in grid if a not in differ], differ[0], 2)
            records = [(a, True) for a in chosen] + [(a, False) for a in agree]
            calls.append({"qualname": qualname, "mutant": f"{hole}: {what}: {source}", "records": [_record(i, name, a, space[name]) for i, (a, _d) in enumerate(records)], "differing": [d for _a, d in records]})
    for qualname, points in unit["boundaries"].items():
        name = qualname.rpartition(".")[2]
        calls.append({"qualname": qualname, "mutant": None, "records": [_record(i, name, a, right[name]) for i, a in enumerate(points)], "differing": [False] * len(points)})
    return [{**c, "node": contract._find(built, c["qualname"])[0]} for c in calls]


def _record(i: int, name: str, args: dict, fn) -> dict:
    return {"id": f"r{i}", "call": call_text(name, args), "observed": outcome(fn, args), "mutant_id": "", "category": "VALUE", "source": "benchmark"}


# ── The judges ───────────────────────────────────────────────────────────────────────────────────────────────────


def profile(name: str) -> dict:
    """A candidate's model record, beside the writer's own profile: temperature 0, no thinking."""
    return {
        "name": name,
        "api": "ollama",
        "endpoint": "",
        "think": None if name in NO_THINKING else False,
        "keep_alive": "2m",
        "timeout_s": 600,
        "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 2048},
        "context_limit": 32768,
        "max_weight": None,
        "why": "judge benchmark candidate",
    }


class Wire:
    """The live wire, counted and capped across every model."""

    def __init__(self, cap: int):
        self.cap, self.calls = cap, 0

    def __call__(self, endpoint, payload, timeout_s, api="ollama"):
        if self.calls >= self.cap:
            raise model.TransportError("benchmark cap reached")
        self.calls += 1
        return model.chat(endpoint, payload, timeout_s, api)


def score(results: list) -> dict:
    """One model's row: caught over kept mutants, false holds over agreeing witnesses, not_entailed apart."""
    row = {"kept": 0, "caught": 0, "agreeing": 0, "false_holds": 0, "not_entailed_differing": 0, "not_entailed_agreeing": 0, "failed": 0, "seconds": 0.0, "probe": ""}
    for done in results:
        row["seconds"] += done["seconds"]
        if done["mutant"] is not None:
            row["kept"] += 1
        if done["code"] != "checked":
            row["failed"] += 1
            continue
        hits = False
        for record, differing in zip(done["records"], done["differing"], strict=True):
            verdict = done["judged"].get(record["id"], {}).get("verdict", "")
            if record["call"].startswith("total_cents(used=-1"):
                row["probe"] = verdict
                continue
            if differing:
                hits = hits or verdict.startswith("contradicts:")
                row["not_entailed_differing"] += verdict == "not_entailed"
            else:
                row["agreeing"] += 1
                row["false_holds"] += verdict.startswith("contradicts:") or verdict == "cannot_tell"
                row["not_entailed_agreeing"] += verdict == "not_entailed"
        row["caught"] += hits and done["mutant"] is not None
    return row


def main(argv: list | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--models", default=",".join(CANDIDATES))
    parser.add_argument("--cap", type=int, default=150)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--out", default=None, help="write every call's verdicts here as JSON")
    args = parser.parse_args(argv)
    calls = plan(BANDS) + plan(BILLING)
    print(f"{sum(c['mutant'] is not None for c in calls)} kept mutants, {len(calls)} calls per model")
    for c in calls:
        print(f"  {c['qualname']}: {c['mutant'] or 'correct code'}: " + "; ".join(f"{r['call']} -> {r['observed']}{' *' if d else ''}" for r, d in zip(c["records"], c["differing"], strict=True)))
    if args.dry_run:
        return 0
    wire, rows, log = Wire(args.cap), {}, []
    for name in args.models.split(","):
        key = f"benchmark:{name}"
        contract.MODELS[key] = profile(name)  # in this process only
        results = []
        for c in calls:
            if wire.calls >= wire.cap:
                break
            started = time.time()
            code, judged = junction.judge(c["node"], c["qualname"], c["records"], key, wire)
            results.append({**c, "code": code, "judged": judged, "seconds": time.time() - started})
            log.append({"model": name, "qualname": c["qualname"], "mutant": c["mutant"], "code": code, "records": c["records"], "differing": c["differing"], "judged": judged})
        rows[name] = score(results)
        print(name, json.dumps(rows[name]), flush=True)
    print(f"\n{wire.calls} live calls\n")
    print("| model | caught | false holds | not_entailed (differing / agreeing) | failed | billing -1 probe | s/call |")
    print("|---|---|---|---|---|---|---|")
    for name, row in rows.items():
        made = max(1, sum(1 for e in log if e["model"] == name))
        print(f"| {name} | {row['caught']}/{row['kept']} | {row['false_holds']}/{row['agreeing']} | {row['not_entailed_differing']} / {row['not_entailed_agreeing']} | {row['failed']} | {row['probe'] or '-'} | {row['seconds'] / made:.1f} |")
    if args.out:
        Path(args.out).write_text(json.dumps({"rows": rows, "calls": log}, indent=1, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
