"""Preflight exact fresh-recipient assets, mapped domains, and held-out separation."""

from __future__ import annotations

import ast
import importlib.util
import json
from pathlib import Path

import controlled_inputs as historical
import run_transfer as transfer

from uroboros.harness import contract, learning, premises

PACKAGE = Path(__file__).resolve().parent
FIXTURES = PACKAGE / "fresh/manifest.json"


def _module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise ValueError("controlled:fresh_instrument")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def preflight(*, corrected=True):
    data, files = transfer.fixtures(FIXTURES)
    old = transfer.read(historical.FIXTURES)
    if data["training_points"]["sha256"] != old["training_points"]["sha256"]:
        raise ValueError("controlled:fresh_training_points_changed")
    archived, _, _ = historical.archived(old["families"])
    cases = _module(FIXTURES.parent / "acceptance/cases.py", "fresh_independent_cases")
    records, memories = {}, {}
    for family, group in data["families"].items():
        previous = old["families"][family]
        if (group["donor"], group["sham_donor"]) != (previous["donor"], previous["sham_donor"]):
            raise ValueError("controlled:fresh_donor_changed")
        for arm in historical.SEEDS:
            memories[family, arm] = archived[family, arm]
    if corrected:
        import fresh_exposure as exposure

        for path in (exposure.RECEIPT, exposure.MEMORY):
            entry = data["first_writer_exposure"][path.name]
            if entry["path"] != path.name or transfer.digest(path) != entry["sha256"]:
                raise ValueError("controlled:fresh_exposure_evidence_changed")
            files[str(path)] = entry["sha256"]
        _, memories["escapes", "sham"] = exposure.validated(data, memories)
        files[str(Path(exposure.__file__).resolve())] = transfer.digest(exposure.__file__)
        original_mask = historical.FIXTURES.parent / "acceptance/cases.py"
        files[str(original_mask)] = transfer.digest(original_mask)
    for family, group in data["families"].items():
        for task in group["recipients"]:
            path = FIXTURES.parent / data["tasks"][task]["files"]["contract"]["path"]
            unit = transfer.read(path)
            if task in old["tasks"] or contract.contract_verdict(unit) != "ok" or premises.state(unit, task) != "premises:unconfirmed":
                raise ValueError("controlled:fresh_authority:" + task)
            match premises.compile_premises(unit, task):
                case str() as refusal:
                    raise ValueError(f"controlled:fresh_premises:{task}:{refusal}")
            mapped = _mapped(task, unit, family, memories, cases)
            held = list(cases.cases(task))
            records[task] = {"mapped": mapped, "held_out": len(held),
                             "outcomes": sorted({row.get("raises", "returns") for row in held})}
    if set(records) != set(data["tasks"]) or set(records) != set(cases.TASKS):
        raise ValueError("controlled:fresh_task_coverage")
    return data, files, memories, records


def _mapped(task, unit, family, memories, cases):
    mapped = {}
    held = {cases.typed(row["args"][0]) for row in cases.cases(task)}
    node = contract._find(unit, task)[0]
    for test in ast.parse(node["intent_test"]["source"]).body:
        bindings = {target.id: ast.literal_eval(statement.value)
                    for statement in getattr(test, "body", []) if isinstance(statement, ast.Assign)
                    and not isinstance(statement.value, ast.Call)
                    for target in statement.targets if isinstance(target, ast.Name)}
        for call in ast.walk(test):
            if isinstance(call, ast.Call) and isinstance(call.func, ast.Name) and call.func.id == task:
                [argument] = call.args
                value = bindings[argument.id] if isinstance(argument, ast.Name) else ast.literal_eval(argument)
                if cases.typed(value) in held:
                    raise ValueError("controlled:fresh_intent_overlap:" + task)
    for arm in historical.SEEDS:
        memory = learning.validate(json.loads(memories[family, arm]))
        calls = learning.points(memory, unit, task)
        expected = 0 if arm == "empty" else 3
        if len(calls) != expected:
            raise ValueError("controlled:fresh_point_count:" + task + ":" + arm)
        rows = [_preflight_call(task, unit, call, held, cases) for call in calls]
        mapped[arm] = {"file_bytes": len(memories[family, arm]), "calls": rows}
    return mapped


def _preflight_call(task, unit, call, held, cases):
    node = ast.parse(call, mode="eval").body
    if not isinstance(node, ast.Call) or not isinstance(node.func, ast.Name) or node.func.id != task:
        raise ValueError("controlled:fresh_call_shape")
    args = [*node.args, *(item.value for item in node.keywords)]
    arg = ast.literal_eval(args[0]) if len(args) == 1 else None
    if len(args) != 1 or cases.typed(arg) in held:
        raise ValueError("controlled:fresh_held_out_overlap:" + task)
    function = contract._find(unit, task)[0]
    parameters = premises.parameters(function)
    if parameters is None:
        raise ValueError("controlled:fresh_signature")
    bound = premises.bound(call, parameters)
    domain = ast.parse(function["domain"], mode="eval").body
    if premises._value(domain, bound) is not True:
        raise ValueError("controlled:fresh_domain:" + call)
    return {"call": call, "domain": "admitted"}
