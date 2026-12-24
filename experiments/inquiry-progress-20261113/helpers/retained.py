"""Two frozen same-task retained-ledger runs; read the adjacent PLAN.md.

Import and --help perform no commands or model/server calls. Only run(), reached
through main(), executes the reviewed live-followup helpers. The original four
runs must already be complete and undrifted. Acceptance never supplies the seed.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
FOLLOWUP = HERE.parent / "live-followup" / "run_followup.py"
COMPARED = ROOT / ".detective/fresh-campaign/local4b-followup-01"
DONOR = COMPARED / "01-run_length_encode-inquiry-2/project"
SEED_SOURCE = DONOR / "attempt_00/learning-memory.json"
SEED_SHA = "6625f2840571a081340aa04e5c02043ed57266ef5fd3fdc13e943c8602aca423"
BASIS_SHA = "6db2bcfe0f254103d2aee1a82055e34a23be0491c596f4b9f0c5fa156e00b966"
ORDER = [("run_length_encode", 0), ("run_length_encode", 2)]


def followup():
    spec = importlib.util.spec_from_file_location("_retained_followup", FOLLOWUP)
    if spec is None or spec.loader is None:
        raise ValueError("retained:helper_unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    preparation = module.read(HERE / "preparation.json")
    if (module.digest(FOLLOWUP) != preparation["followup_runner_sha256"]
            or module.digest(FOLLOWUP.with_name("PLAN.md")) != preparation["followup_plan_sha256"]):
        raise ValueError("retained:helper_changed")
    return module


def prior_campaign(base):
    """Consume all four completed measurements without using acceptance as a seed."""
    report = base.read(COMPARED / "followup.json")
    if report.get("status") != "completed":
        raise ValueError("retained:original_campaign_not_completed")
    if (report.get("format") != "uroboros.local4b-followup/1" or report.get("model") != base.MODEL
            or base.key(report.get("order")) != base.key(base.ORDER)
            or not isinstance(report.get("runs"), list) or len(report["runs"]) != len(base.ORDER)):
        raise ValueError("retained:original_campaign_invalid")
    if base.digest(COMPARED / "basis.json") != BASIS_SHA or base.digest(HERE / "compared-basis.json") != BASIS_SHA:
        raise ValueError("retained:compared_basis_changed")
    basis = base.read(HERE / "compared-basis.json")
    files = {str(COMPARED / name): base.digest(COMPARED / name) for name in ("followup.json", "basis.json", "inputs.json")}
    summary = []
    for index, ((task, budget), entry) in enumerate(zip(base.ORDER, report["runs"], strict=True)):
        arm = COMPARED / f"{index:02d}-{task}-inquiry-{budget}"
        if (entry.get("task"), entry.get("inquiry_budget")) != (task, budget) or entry.get("drift") != []:
            raise ValueError("retained:original_arm_invalid")
        if base.key(entry.get("options")) != base.key({**base.OPTIONS, "inquiry_budget": budget}):
            raise ValueError("retained:original_options_changed")
        if base.key(base.read(arm / "result.json")) != base.key(entry):
            raise ValueError("retained:original_result_changed")
        for filename in ("basis.before.json", "basis.after.json"):
            changed = base.drift(basis, base.read(arm / filename))
            if changed:
                raise ValueError("retained:original_basis_drift:" + ",".join(changed))
        for filename in ("result.json", "basis.before.json", "basis.after.json"):
            files[str(arm / filename)] = base.digest(arm / filename)
        summary.append({"task": task, "inquiry_budget": budget,
                        "selection": entry.get("selection", {}).get("status"),
                        "wire_calls": entry.get("wire", {}).get("calls")})
    return {"basis": basis, "inputs": base.read(COMPARED / "inputs.json"), "files": files,
            "summary": summary, "scope": "same-task cross-run reuse; no baseline-derived or held-out seed"}


def seed_record(base, contract_verdict):
    from uroboros.harness import learning

    selection = base.selected_delivery(DONOR, base.FIXED["run_length_encode"],
                                       {**base.OPTIONS, "inquiry_budget": 2}, contract_verdict)
    if selection["status"] != "selected":
        raise ValueError("retained:donor_delivery_unavailable:" + selection["code"])
    if base.digest(SEED_SOURCE) != SEED_SHA or base.digest(HERE / "seed.learning.json") != SEED_SHA:
        raise ValueError("retained:seed_changed")
    memory = learning.validate(base.read(SEED_SOURCE))
    frozen = learning.validate(base.read(HERE / "seed.learning.json"))
    if base.key(memory) != base.key(frozen):
        raise ValueError("retained:seed_changed")
    state = base.read(DONOR / "project.json")
    relative = SEED_SOURCE.relative_to(DONOR).as_posix()
    if state.get("learning_memory") != relative or state["artifacts"].get(relative) != SEED_SHA:
        raise ValueError("retained:seed_not_retained")
    return {"source": str(SEED_SOURCE), "sha256": SEED_SHA, "rules": len(memory["rules"]),
            "origins": [{"rule": row["id"], "kind": row.get("origin", {}).get("kind")} for row in memory["rules"]],
            "project_sha256": base.digest(DONOR / "project.json"),
            "selection": {name: selection[name] for name in ("status", "module", "module_sha256", "contract_sha256", "selected", "attempt")},
            "admission": selection["admission"]["outcome"]}


def extended_snapshot(base, helper, comparison, inputs, seed, out):
    """Reuse the original snapshot, adding only this extension's frozen inputs."""
    measured = base.snapshot(helper, comparison["inputs"])
    files = [Path(__file__), HERE / "PLAN.md", HERE / "preparation.json", HERE / "compared-basis.json",
             HERE / "seed.learning.json", out / "PLAN.md", out / "comparison.json", out / "seed.json", seed]
    files.extend(Path(record["copy"]) for record in inputs.values())
    files.extend(Path(path) for path in comparison["files"])
    measured["retained"] = {"files": {str(path): base.digest(path) for path in files},
                            "seed": seed_record(base, helper.contract.contract_verdict)}
    return measured


def drift(base, before, after):
    changed = base.drift(before, after)
    if base.key(before["retained"]) != base.key(after["retained"]):
        changed.append("retained")
    return changed


def compare_original(base, before, after):
    """Cross-run only: expose a changed tool-call identifier without normalizing receipts."""
    exceptions = []
    compared = after
    key = "CODEX_TOOL_CALL_ID"
    old_env, new_env = before.get("environment_value_sha256"), after.get("environment_value_sha256")
    if isinstance(old_env, dict) and isinstance(new_env, dict) and key in old_env and key in new_env:
        values = (old_env[key], new_env[key])
        if all(isinstance(value, str) and len(value) == 64 and set(value) <= set("0123456789abcdef") for value in values) and values[0] != values[1]:
            exceptions.append({"code": "environment:invocation_identifier_changed", "key": key,
                               "before_sha256": values[0], "after_sha256": values[1]})
            compared = {**after, "environment_value_sha256": {**new_env, key: old_env[key]}}
    return {"scope": "cross_run_only", "drift": base.drift(before, compared), "exceptions": exceptions}


def git_receipts(base, helper, out):
    for repository in (ROOT, ROOT.parent / "Detective", ROOT.parent / "Wesker"):
        for action, args in (("head", ["rev-parse", "HEAD"]), ("status", ["status", "--short"])):
            logs = out / "preflight/git" / repository.name / action
            result = base.process(helper, "retained-git-" + repository.name + "-" + action,
                                  ["git", "-C", repository, *args], logs, timeout=30)
            original = COMPARED / "preflight/git" / repository.name / action
            if (result.get("status") != "exited" or result.get("exit_code") != 0
                    or (logs / "stdout.txt").read_bytes() != (original / "stdout.txt").read_bytes()):
                raise ValueError("retained:git_basis_drift:" + repository.name + ":" + action)


def seeded_selection(base, helper, project, input_record, options, seed):
    selected = base.selected_delivery(project, input_record["sha256"], options, helper.contract.contract_verdict)
    if selected["status"] != "selected":
        return selected
    try:
        state = base.read(project / "project.json")
        if (options["learning_memory_file"] != str(seed.resolve()) or base.digest(seed) != SEED_SHA
                or state["basis"].get("initial_learning") != SEED_SHA
                or state["artifacts"].get("learning-original.json") != SEED_SHA
                or base.digest(project / "learning-original.json") != SEED_SHA):
            raise ValueError("retained:initial_learning_changed")
    except (OSError, ValueError, TypeError, KeyError) as error:
        return {"status": "unavailable", "code": str(error) if str(error).startswith("retained:") else "retained:initial_learning_unavailable"}
    return selected


def run(out):
    base = followup()
    out = Path(out).resolve()
    out.mkdir(parents=True, exist_ok=False)
    report = {"format": "uroboros.local4b-retained/1", "status": "preflight", "runs": [],
              "order": ORDER, "model": base.MODEL, "seed_sha256": SEED_SHA,
              "plan_sha256": base.digest(HERE / "PLAN.md"), "comparison": str(COMPARED)}
    try:
        comparison = prior_campaign(base)  # before any help, model metadata or generation
        helper = base.instrument()
        seed_info = seed_record(base, helper.contract.contract_verdict)
        inputs = base.fixed_inputs(helper, out)
        seed = (out / "inputs/learning-seed.json").resolve()
        seed.write_bytes((HERE / "seed.learning.json").read_bytes())
        (out / "PLAN.md").write_bytes((HERE / "PLAN.md").read_bytes())
        base.save(out / "inputs.json", inputs)
        base.save(out / "seed.json", seed_info)
        base.save(out / "comparison.json", comparison)
        base.preflight(helper, out)
        git_receipts(base, helper, out)
        initial = extended_snapshot(base, helper, comparison, inputs, seed, out)
        original_comparison = compare_original(base, comparison["basis"], initial)
        report["original_comparison"] = original_comparison
        base.save(out / "original-comparison.json", original_comparison)
        changed = original_comparison["drift"]
        base.save(out / "basis.json", initial)
        if changed:
            raise ValueError("retained:basis_drift_from_original:" + ",".join(changed))
        report["status"] = "running"
        base.save(out / "retained.json", report)
        for index, (task, budget) in enumerate(ORDER):
            arm = out / f"{index:02d}-{task}-inquiry-{budget}"
            before = extended_snapshot(base, helper, comparison, inputs, seed, out)
            base.save(arm / "basis.before.json", before)
            changed = drift(base, initial, before)
            if changed:
                raise ValueError("retained:basis_drift:" + ",".join(changed))
            project = arm / "project"
            options = {**base.OPTIONS, "inquiry_budget": budget, "learning_memory_file": str(seed)}
            argv = [helper.CLI, "--model", base.MODEL, "project", inputs[task]["copy"], "--out", project,
                    "--design-budget", "2", "--ceiling", "2", "--inquiry-budget", str(budget),
                    "--learning-budget", "0", "--learning-memory", seed, "--repair-render", "record", "--taste"]
            execution = base.process(helper, f"retained-{task}-{budget}", argv, arm / "process")
            selection = seeded_selection(base, helper, project, inputs[task], options, seed) if execution["status"] == "exited" and execution["exit_code"] == 0 else {"status": "unavailable", "code": "retained:project_not_successful"}
            entry = {"task": task, "inquiry_budget": budget, "options": options, "seed_sha256": SEED_SHA,
                     "process": execution, "selection": selection, "wire": base.wire_summary(arm / "process"),
                     "observations": base.observations(helper, project)}
            entry["acceptance"] = base.accept(helper, task, selection, arm / "acceptance")
            after = extended_snapshot(base, helper, comparison, inputs, seed, out)
            base.save(arm / "basis.after.json", after)
            entry["drift"] = drift(base, initial, after)
            base.save(arm / "result.json", entry)
            report["runs"].append(entry)
            base.save(out / "retained.json", report)
            if entry["drift"]:
                raise ValueError("retained:basis_drift:" + ",".join(entry["drift"]))
        report["status"] = "completed"
    except BaseException as error:
        code = str(error)
        report.update(status="interrupted" if isinstance(error, (KeyboardInterrupt, SystemExit)) else
                      "drifted" if "basis_drift" in code or code.endswith("_changed") else "refused",
                      code=code if code.startswith(("retained:", "followup:")) else "retained:unavailable",
                      error=type(error).__name__, detail=code)
    base.save(out / "retained.json", report)
    print(json.dumps({"status": report["status"], "code": report.get("code"), "runs": len(report["runs"]),
                      "receipt": str(out / "retained.json")}))
    return 0 if report["status"] == "completed" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    return run(parser.parse_args().out)


if __name__ == "__main__":
    raise SystemExit(main())
