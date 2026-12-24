"""Three-cell construction mechanism probe; never a matched-effect estimate.

``prepare(campaign, expected_head, *, manifest=None) -> plan`` freezes completed
comparison04 cells 10/13/17, their original contracts/seeds/compile sources, the
whole original campaign file inventory, and the existing transfer settings.
No server or model is contacted. ``replay(plan, out) -> receipt`` uses production
inquiry with scripted replies: original source order and, separately, the second
recorded body first followed by stop. Only the fixed function header is removed
and the body dedented, with AST equality checked. Production owns any local-name
translation; raw fragments, original sources, mappings and fresh checks remain
recorded. Scripted requests are not live model calls or historical generations.

``run(plan_file, out, *, clearance) -> receipt`` runs exactly those three cells
once through run_transfer._stage/_recipient_cell and the installed project CLI.
The clearance is {status:'passed', model_calls:0, gate:{path,sha256},
replay:{path,sha256}, native:{path,sha256}}. It binds a passed exact-HEAD gate,
this instrument's passed zero-model replay, and a passed new-form native
converter receipt. The latter supplies production_files, artifacts and
native.{probe,probe_sha256,libs}; every file is checked and snapshotted. Native
conversion is not evidence of live tokenizer/model behavior. A fresh runtime,
model/server and environment baseline is held before/after every cell; no
comparison04 environment equivalence is assumed. No retries or resume exist.

Contracts and seeds are copied byte-for-byte by the existing recipient helper.
Only admitted, selected output reaches its independent acceptance helper. Full
raw inquiry/learning/wire artifacts remain beside the compact result. The
original campaign inventory is rechecked before and after every stage and at
completion. Nothing here changes intent, adds a reference answer, or interprets
compilation as behavioral correctness.
"""

from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import importlib.util
import json
import subprocess
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PACKAGE = Path(__file__).resolve().parent
CELLS = ((10, "covered_length", "relevant"), (13, "field_count", "sham"),
         (17, "field_lengths", "relevant"))
FORMAT = "uroboros.construction-probe/1"


def _runner():
    spec = importlib.util.spec_from_file_location("construction_probe_transfer", PACKAGE / "run_transfer.py")
    if spec is None or spec.loader is None:
        raise ValueError("construction_probe:runner_unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _read(path):
    return json.loads(Path(path).read_text())


def _sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _inventory(root):
    root = Path(root).resolve()
    result = {}
    for path in sorted(root.rglob("*")):
        if path.is_symlink():
            raise ValueError("construction_probe:original_symlink")
        if path.is_file():
            result[str(path)] = _sha(path)
    return result


def _unchanged(planned):
    if _inventory(planned["campaign"]) != planned["original_files"]:
        raise ValueError("construction_probe:original_artifacts_changed")


def body_fragment(source, target):
    """Remove one fixed definition header, preserving the exact body AST."""
    if type(source) is not str or type(target) is not str:
        raise ValueError("construction_probe:source_invalid")
    try:
        tree = ast.parse(source)
        if len(tree.body) != 1 or not isinstance(tree.body[0], ast.FunctionDef):
            raise ValueError("construction_probe:definition_shape")
        definition = tree.body[0]
        if definition.name != target or definition.decorator_list or definition.type_params:
            raise ValueError("construction_probe:definition_shape")
        first, last = definition.body[0], definition.body[-1]
        if first.lineno == definition.lineno or last.end_lineno is None:
            raise ValueError("construction_probe:body_span")
        fragment = textwrap.dedent("".join(source.splitlines(keepends=True)[definition.lineno:last.end_lineno]))
        expected = ast.Module(body=definition.body, type_ignores=[])
        if ast.dump(ast.parse(fragment)) != ast.dump(expected):
            raise ValueError("construction_probe:body_changed")
        return fragment
    except (SyntaxError, IndexError) as error:
        raise ValueError("construction_probe:source_invalid") from error


def _records(runner, campaign):
    from uroboros.harness import inquiry_schema

    state = _read(campaign / "campaign.json")
    if state.get("status") != "completed":
        raise ValueError("construction_probe:campaign_not_closed")
    records = []
    for index, task, arm in CELLS:
        entries = [row for row in state["cells"] if row["cell"]["index"] == index]
        if len(entries) != 1 or entries[0]["cell"]["task"] != task or entries[0]["cell"]["arm"] != arm:
            raise ValueError("construction_probe:cell_mismatch")
        cell = entries[0]["cell"]
        folder = campaign / "recipients" / f"{index:02d}-{task}-{arm}"
        contract_file, seed = folder / "confirmed.contract.json", folder / "seed.json"
        result = entries[0]["result"]
        if (_sha(contract_file) != result["initial_contract_sha256"]
                or _sha(seed) != result["initial_memory_sha256"]):
            raise ValueError("construction_probe:input_identity_changed")
        unit = _read(contract_file)
        interface = inquiry_schema.frame(unit, task)
        if interface["status"] != "ready":
            raise ValueError("construction_probe:interface_unavailable")
        expected = ast.parse(interface["header"] + "\n    pass").body[0]
        assert isinstance(expected, ast.FunctionDef)
        memory = runner.learning.validate(_read(seed))
        points = runner.learning.points(memory, unit, task)
        if len(points) != 3 or len({ast.dump(ast.parse(call, mode="eval")) for call in points}) != 3:
            raise ValueError("construction_probe:points_unmapped")
        inquiry_file = folder / "project/attempt_00/inquiry_01/inquiry.json"
        inquiry = _read(inquiry_file)
        if len(inquiry["episodes"]) != 2:
            raise ValueError("construction_probe:episode_count_changed")
        sources = []
        for episode in inquiry["episodes"]:
            request = json.loads(episode["selection"]["request"]["payload"]["messages"][0]["content"])
            if runner.key(request["contract"]) != runner.key(unit) or request["function"] != task:
                raise ValueError("construction_probe:original_contract_mismatch")
            basis = hashlib.sha256(runner.key({"contract": unit, "function": task, "runtime": inquiry["runtime"]}).encode()).hexdigest()
            if request["basis"] != basis or inquiry["basis"] != basis:
                raise ValueError("construction_probe:original_basis_mismatch")
            facts = [row for row in inquiry["knowledge"]["facts"] if row["experiment"] == episode["experiment"]]
            if len(facts) != 1 or facts[0]["operation"] != "compile" or facts[0]["observation"] != {"status": "compiled", "executed": False}:
                raise ValueError("construction_probe:compile_fact_unavailable")
            source = facts[0]["source"]
            fragment = body_fragment(source, task)
            definition = ast.parse(source).body[0]
            assert isinstance(definition, ast.FunctionDef)
            actual_return = ast.dump(definition.returns) if definition.returns is not None else None
            expected_return = ast.dump(expected.returns) if expected.returns is not None else None
            if (ast.dump(definition.args) != ast.dump(expected.args)
                    or actual_return != expected_return):
                raise ValueError("construction_probe:recorded_interface_changed")
            sources.append({"source": source, "source_sha256": hashlib.sha256(source.encode()).hexdigest(),
                            "fragment": fragment, "claim": episode["selection"]["value"]["claim"],
                            "experiment": episode["experiment"], "episode": episode["index"]})
        records.append({"cell": cell, "contract": str(contract_file), "contract_sha256": _sha(contract_file),
                        "seed": str(seed), "seed_sha256": _sha(seed), "mapped_calls": points,
                        "inquiry": str(inquiry_file), "inquiry_sha256": _sha(inquiry_file), "sources": sources})
    return records


def prepare(campaign, expected_head, *, manifest=None):
    """Freeze files and declarations only; no metadata or generation calls."""
    runner = _runner()
    campaign = Path(campaign).resolve()
    baseline = _inventory(campaign)
    records = _records(runner, campaign)
    transfer = runner.plan(Path(manifest or PACKAGE / "fixtures/manifest.json"), expected_head)
    result = {"format": FORMAT, "status": "prepared", "model_calls": 0, "campaign": str(campaign),
              "original_files": baseline, "transfer": transfer, "cells": records,
              "scope": "Three historical recipient frames; mechanism probe, not a matched effect estimate."}
    _unchanged(result)
    return result


def _planned(planned):
    if not isinstance(planned, dict) or planned.get("format") != FORMAT:
        raise ValueError("construction_probe:plan_invalid")
    actual = prepare(planned["campaign"], planned["transfer"]["expected_head"], manifest=planned["transfer"]["manifest"])
    if _runner().key(actual) != _runner().key(planned):
        raise ValueError("construction_probe:plan_changed")


def _output(out, planned):
    out = Path(out).resolve()
    if out.exists() or out.is_relative_to(Path(planned["campaign"])):
        raise ValueError("construction_probe:output_invalid")
    return out


def _fresh(out, planned):
    out = _output(out, planned)
    out.mkdir(parents=True)
    return out


class Scripted:
    """Capture real request objects while returning explicitly scripted selections."""

    def __init__(self, selections):
        self.selections = copy.deepcopy(selections)
        self.requests = []

    def __call__(self, endpoint, payload, timeout_s, api="openai"):
        self.requests.append({"endpoint": endpoint, "api": api, "timeout_s": timeout_s, "payload": copy.deepcopy(payload)})
        if len(self.requests) > len(self.selections):
            raise ValueError("construction_probe:unexpected_scripted_call")
        return json.dumps({"answer": self.selections[len(self.requests) - 1]}), {}


def _source_files(runner):
    if Path(runner.contract.__file__).resolve() != ROOT / "uroboros/harness/contract.py":
        raise ValueError("construction_probe:import_origin_changed")
    paths = list((ROOT / "uroboros").rglob("*.py")) + list(PACKAGE.glob("*.py"))
    paths.extend((ROOT / "pyproject.toml", ROOT / "uv.lock"))
    return {str(path.resolve()): runner.digest(path) for path in sorted(paths)}


def replay(planned, out):
    """Run fresh checks with scripted requests; preserve both source orderings."""
    from uroboros.harness import inquiry, inquiry_slots

    _planned(planned)
    runner = _runner()
    files = _source_files(runner)
    out = _fresh(out, planned)
    results = []
    for row in planned["cells"]:
        task = row["cell"]["task"]
        unit, memory = _read(row["contract"]), _read(row["seed"])
        frame = inquiry_slots.frame(unit, task)
        if frame["status"] != "ready" or len(frame["holes"]) != 1 or next(iter(frame["holes"].values())) != "body":
            raise ValueError("construction_probe:whole_body_required")
        hole = next(iter(frame["holes"]))
        selections = [{"operation": "construct", "holes": {hole: source["fragment"]},
                       "claim": source["claim"], "revision_of": None} for source in row["sources"]]
        for mode, selected in (("historical_order", selections),
                               ("reordered_second_first", [selections[1], {"operation": "stop", "source": "", "claim": "", "revision_of": None}])):
            folder = out / f"{row['cell']['index']:02d}-{task}" / mode
            wire = Scripted(selected)
            with runner.model_wire.temperature_policy(runner.TEMPERATURE), runner.capture_learning(folder / "learning-checks"):
                report = inquiry.investigate(unit, task, {}, folder / "inquiry", runner.MODEL,
                                             chat=wire, budget=2, learning_memory=memory)
            runner.save(folder / "scripted-requests.json", wire.requests)
            contexts = [json.loads(request["payload"]["messages"][0]["content"]) for request in wire.requests]
            exposure = (len(contexts) == 2 and bool(contexts[1]["learning_feedback"]["counterexamples"])
                        and contexts[1]["learning_feedback"] == report["episodes"][0].get("learning_feedback"))
            results.append({"cell": row["cell"], "ordering": mode, "input": row,
                            "inquiry": str(folder / "inquiry/inquiry.json"), "scripted_requests": str(folder / "scripted-requests.json"),
                            "status": report["status"], "fresh_rejections": len(report.get("learning", {}).get("rejected", [])),
                            "counterexample_in_second_request": exposure, "scripted_calls": len(wire.requests),
                            "episodes": report["episodes"], "learning": report.get("learning")})
    _unchanged(planned)
    if files != _source_files(runner):
        raise ValueError("construction_probe:source_changed")
    reordered = [row for row in results if row["ordering"] == "reordered_second_first"]
    receipt = {"format": FORMAT, "status": "passed" if all(row["counterexample_in_second_request"] for row in reordered) else "failed",
               "model_calls": 0, "production_files": files, "original_files": planned["original_files"],
               "artifacts": _inventory(out),
               "results": results, "scope": "Scripted reordered mechanism replay; fresh destination observations, no live model evidence."}
    runner.save(out / "replay.json", receipt)
    return receipt


def _bound(record, parent):
    if not isinstance(record, dict) or set(record) != {"path", "sha256"}:
        raise ValueError("construction_probe:binding_invalid")
    path = Path(record["path"])
    path = path.resolve() if path.is_absolute() else (parent / path).resolve()
    if _sha(path) != record["sha256"]:
        raise ValueError("construction_probe:evidence_changed")
    return path, _read(path)


def _files_into(files, additional):
    """Check each binding before merging, so a later receipt cannot replace it."""
    if not isinstance(additional, dict) or not additional:
        raise ValueError("construction_probe:evidence_source_missing")
    for filename, expected in additional.items():
        if (type(filename) is not str or not Path(filename).is_absolute()
                or _sha(filename) != expected or filename in files and files[filename] != expected):
            raise ValueError("construction_probe:evidence_source_changed")
        files[filename] = expected


def _clearance(runner, planned, path):
    path = Path(path).resolve()
    value = _read(path)
    if not isinstance(value, dict) or value.get("status") != "passed" or type(value.get("model_calls")) is not int or value["model_calls"] != 0:
        raise ValueError("construction_probe:clearance_unpassed")
    records = {name: _bound(value[name], path.parent) for name in ("gate", "replay", "native")}
    gate_path, gate = records["gate"]
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    tree = subprocess.run(["git", "rev-parse", "HEAD^{tree}"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    checks = gate.get("checks", [])
    if (gate.get("outcome") != "passed" or gate.get("source_unchanged") is not True or gate.get("commit") != head
            or head != planned["transfer"]["expected_head"] or gate.get("tree") != tree or not checks
            or any(row.get("exit") != 0 for row in checks if row.get("required"))
            or not any(row.get("required") and "scripts/ci_local.sh" in row.get("argv", []) for row in checks)):
        raise ValueError("construction_probe:gate_unpassed_or_changed")
    checked_paths = ["uroboros", "experiments/transfer-20261113", "experiments/fresh-campaign-20261113", "pyproject.toml", "uv.lock"]
    for command in (["git", "diff", "--name-only", "HEAD", "--", *checked_paths],
                    ["git", "ls-files", "--others", "--exclude-standard", "--", *checked_paths]):
        if subprocess.run(command, cwd=ROOT, capture_output=True, text=True, check=True).stdout:
            raise ValueError("construction_probe:source_not_clean")
    files = {str(path): _sha(path), **{str(p): _sha(p) for p, _ in records.values()}}
    engine_path = gate_path.parent / Path(gate["engines"]["path"]).name
    if _sha(engine_path) != gate["engines"]["sha256"] or gate["engines"].get("stable") is not True:
        raise ValueError("construction_probe:gate_engines_changed")
    engines = _read(engine_path)
    if engines["before"] != engines["after"]:
        raise ValueError("construction_probe:gate_engines_changed")
    files[str(engine_path)] = _sha(engine_path)
    for name in ("replay", "native"):
        receipt = records[name][1]
        if receipt.get("status") != "passed" or type(receipt.get("model_calls")) is not int or receipt["model_calls"] != 0:
            raise ValueError("construction_probe:" + name + "_unpassed")
        _files_into(files, receipt.get("production_files"))
    replayed, native = records["replay"][1], records["native"][1]
    if (replayed.get("format") != FORMAT or replayed.get("original_files") != planned["original_files"]
            or replayed.get("production_files") != _source_files(runner)):
        raise ValueError("construction_probe:replay_inputs_changed")
    reordered = [row for row in replayed.get("results", []) if row.get("ordering") == "reordered_second_first"]
    if ([(row["cell"]["index"], row["cell"]["task"], row["cell"]["arm"]) for row in reordered] != list(CELLS)
            or any(row.get("counterexample_in_second_request") is not True for row in reordered)):
        raise ValueError("construction_probe:replay_exposure_unverified")
    _files_into(files, replayed.get("artifacts"))
    _files_into(files, native["artifacts"])
    _files_into(files, native["native"]["libs"])
    _files_into(files, {native["native"]["probe"]: native["native"]["probe_sha256"]})
    return {"engine_basis": runner._verify_engines(engines["after"]), "runtime_files": files}


def run(plan_file, out, *, clearance):
    """Reuse the installed transfer worker and stage checks; run no other cells."""
    runner = _runner()
    plan_file = Path(plan_file).resolve()
    planned = _read(plan_file)
    _planned(planned)
    _output(out, planned)
    authorized = _clearance(runner, planned, clearance)
    runtime = {**planned["transfer"], **authorized}
    runtime["runtime_files"] = {**authorized["runtime_files"], str(plan_file): _sha(plan_file), **planned["original_files"]}
    baseline = runner.snapshot(runtime)
    if baseline["files"] != {**runtime["files"], **runtime["runtime_files"]}:
        raise ValueError("construction_probe:preflight_files_changed")
    out = _fresh(out, planned)
    runner.save(out / "plan.json", planned)
    runner.save(out / "clearance.json", _read(clearance))
    runner.save(out / "environment/baseline.json", baseline)
    state = {"format": FORMAT, "status": "running", "root": str(out), "steps": [], "cells": [],
             "scope": planned["scope"], "plan_sha256": _sha(plan_file)}
    try:
        for row in planned["cells"]:
            _unchanged(planned)
            cell = row["cell"]
            seeds = {cell["family"]: {"files": {cell["arm"]: row["seed"]},
                                      "hashes": {cell["arm"]: row["seed_sha256"]}, "status": "frozen_historical_points"}}
            readiness = {"recipient_contracts": {cell["task"]: {"sha256": row["contract_sha256"]}}}
            result = runner._stage(runtime, baseline, state, out, f"recipient-{cell['index']:02d}",
                                   lambda row=row, cell=cell, seeds=seeds, readiness=readiness:
                                   runner._recipient_cell(runtime, cell, row["contract"], seeds, out, readiness))
            state["cells"].append({"cell": cell, "result": result})
            _unchanged(planned)
            if state["status"] != "running":
                return state
        state.update(status="completed", code="construction_probe:three_cells_finished")
    except BaseException as error:
        state.update(status="interrupted", code="construction_probe:interrupted", error=type(error).__name__, detail=str(error))
        raise
    finally:
        runner.save(out / "campaign.json", state)
    return state


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    planning = sub.add_parser("plan")
    planning.add_argument("--campaign", type=Path, required=True)
    planning.add_argument("--expected-head", required=True)
    planning.add_argument("--manifest", type=Path)
    planning.add_argument("--out", type=Path, required=True)
    for name in ("replay", "run"):
        command = sub.add_parser(name)
        command.add_argument("--plan", type=Path, required=True)
        command.add_argument("--out", type=Path, required=True)
        if name == "run":
            command.add_argument("--clearance", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.action == "plan":
            _output(args.out, {"campaign": str(args.campaign.resolve())})
            result = prepare(args.campaign, args.expected_head, manifest=args.manifest)
            _runner().save(args.out, result)
        elif args.action == "replay":
            result = replay(_read(args.plan), args.out)
        else:
            result = run(args.plan, args.out, clearance=args.clearance)
        print(json.dumps({"status": result["status"], "output": str(args.out.resolve()), "scope": "mechanism probe"}))
        return 0 if result["status"] in {"prepared", "passed", "completed"} else 1
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as error:
        print(json.dumps({"status": "refused", "code": str(error), "error": type(error).__name__}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
