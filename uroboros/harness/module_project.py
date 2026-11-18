"""Bounded project translation, assembly and restoration from the original brief.

run(source, out, model_key, **project_options) is used by project --from-brief.
One initial proposal and at most design_budget revisions are charged durably.
A distinct call reviews each translation. The ordinary single-unit controller
checks all functions on each new translation; layout and integration then check
the selected files. All completed and interrupted attempts retain separate
directories. Restoring a sealed terminal decision consumes no new model call.
An unsealed attempt spends its slot and is preserved as interrupted. External
acceptance is measured separately from controller completion.
"""

from __future__ import annotations

import json
from pathlib import Path

from . import contract, learning, project, project_integration, project_translation

FORMAT = "uroboros.module-project/1"
REVISION = {"project:duplicate_binding", "project:semantic_residual", "project:authoring_residual",
            "project:repeated_translation", "project:interrupted", "project:integration_cli_failed",
            "project:integration_intent_failed", "project:public_case_failed", "build:project_translation_review:dissent",
            "build:build_confirm:dissent", "project:parent_interface_changed",
            "project:parent_intent_failed", "project:parent_public_case_failed"}


def _inventory(folder):
    return {path.relative_to(folder).as_posix(): project._hash(path) for path in project._files(folder)}


def _summary(report):
    translation = report.get("translation", {})
    return {"code": report["code"], "identity": translation.get("identity"),
            "functions": translation.get("spec", {}).get("functions", []),
            "layout": translation.get("layout"), "cli": translation.get("cli"),
            "residuals": report.get("residuals", translation.get("residuals", []))}


def _public_inputs(unit, cli):
    return next(node["premises"]["inputs"] for _, kind, node, _ in contract.elements(unit)
                if kind == "function" and node["function"] == cli["function"])


def _attempt(brief, folder, model, previous, options, memory, parent, chat, runner):
    from . import module_layout

    translation = project_translation.translate(brief, folder, model, previous, chat, taste=options["taste"])
    code = translation["code"]
    report = {"outcome": "unresolved", "code": code, "translation": translation,
              "revisable": code in REVISION or translation["stage"] == "layout"}
    if code != "project:ready":
        return report
    if parent:
        cli = translation["cli"]
        inputs = _public_inputs(project._load(folder / "contract.json"), cli)
        report["parent"] = {"design": parent["design"], "contract_sha256": parent["digest"]}
        if cli != parent["cli"] or inputs != _public_inputs(parent["unit"], parent["cli"]):
            return {**report, "code": "project:parent_interface_changed", "revisable": True,
                    "residuals": [{"code": "project:parent_interface_changed", "confirmed_cli": parent["cli"],
                                   "confirmed_inputs": _public_inputs(parent["unit"], parent["cli"])}]}
    child = project.run(folder / "contract.json", folder / "unit", model, design_budget=0,
                        learning_memory_file=memory, chat=chat, runner=runner, **options)
    report["unit"] = {"code": child.get("code"), "outcome": child["outcome"], "decisions": child.get("decisions", [])}
    if "learning_memory" in child:
        report["memory"] = "unit/" + child["learning_memory"]
    if child["outcome"] != "done":
        decisions = child.get("decisions", [])
        report.update(code=child["code"], residuals=decisions or child.get("residuals", []),
                      revisable=child["code"] == "design:budget" and bool(decisions) and decisions[-1]["action"] == "propose")
        return report
    line = child["line"]
    chosen = project._owned_path(folder / "unit", line.get("selected", line["played"]), directory=True)
    unit = project._load(chosen / "contract.json")
    materialized = module_layout.materialize(unit, (chosen / unit["path"]).read_text(), translation["layout"],
                                            translation["cli"], folder / "delivery")
    project._save(folder / "assembly.json", materialized)
    report["assembly"] = materialized
    if materialized["outcome"] != "written":
        report.update(code=materialized["code"], residuals=[materialized])
        return report
    integrated = project_integration.check(unit, translation["layout"], translation["cli"], folder / "delivery",
                                           parent=parent["unit"] if parent else None)
    project._save(folder / "integration.json", integrated)
    report["integration"] = integrated
    if integrated["outcome"] != "checked":
        report.update(code=integrated["code"], residuals=[integrated], revisable=integrated["code"] in REVISION)
        return report
    return {**report, "outcome": "done", "code": "project:checked", "revisable": False,
            "selected_unit": chosen.relative_to(folder).as_posix(), "delivery": "delivery"}


def _seal(root, state, folder, report):
    project._save(folder / "report.json", report)
    state["sealed"].append({"directory": folder.name, "files": _inventory(folder)})
    state["running"] = None
    project._save(root / "project.json", state)


def _check_delivery(folder, report, basis, memory):
    """A report's own status cannot supply missing selection or integration."""
    translation = report.get("translation", {})
    if (report.get("code") != "project:checked" or report.get("delivery") != "delivery"
            or report.get("revisable") is not False or translation.get("code") != "project:ready"):
        raise ValueError("project:checkpoint_invalid")
    final = project._load(project._local(folder, "finalized.json"))
    source = project._local(folder, "contract.json")
    if (final.get("outcome") != "written" or not project._same(final.get("contract"), project._load(source))
            or not project._same(translation.get("calls"), project._load(project._local(folder, "calls.json")))):
        raise ValueError("project:translation_evidence_changed")
    options = {**basis["options"], "target": None, "learning_memory_file": str(memory) if memory else None}
    child_basis = project._basis(source.read_bytes(), basis["model"], 0, options, memory.read_bytes() if memory else None)
    child = project._restore(project._local(folder, "unit", directory=True), child_basis)
    if child["phase"] != "finished" or child["outcome"] != "done" or project.next_action(child["line"])["action"] != "done":
        raise ValueError("project:selection_unchecked")
    selected = child["line"].get("selected", child["line"]["played"])
    if str(project._local(folder, report.get("selected_unit"), directory=True)) != selected:
        raise ValueError("project:selected_unit_changed")
    for name, status in (("assembly", "written"), ("integration", "checked")):
        record = project._load(project._local(folder, name + ".json"))
        if record.get("outcome") != status or not project._same(report.get(name), record):
            raise ValueError("project:" + name + "_unchecked")
    files = _inventory(project._local(folder, "delivery", directory=True))
    if not files or files != report["assembly"].get("files"):
        raise ValueError("project:delivery_changed")


def _restore(root, basis):
    state = project._load(project._local(root, "project.json"))
    if not isinstance(state, dict) or set(state) != {"format", "root", "basis", "sealed", "running"} or state["format"] != FORMAT:
        raise ValueError("project:checkpoint_invalid")
    if state["root"] != str(root) or not project._same(state["basis"], basis):
        raise ValueError("project:checkpoint_basis_changed")
    if project._hash(project._local(root, "brief.txt")) != basis["source"]:
        raise ValueError("project:checkpoint_evidence_changed")
    if basis["initial_learning"] is not None and project._hash(project._local(root, "memory.json")) != basis["initial_learning"]:
        raise ValueError("project:checkpoint_evidence_changed")
    sealed = state["sealed"]
    if not isinstance(sealed, list) or len(sealed) > 1 + basis["design_budget"]:
        raise ValueError("project:checkpoint_invalid")
    reports = []
    memory = root / "memory.json" if basis["initial_learning"] is not None else None
    for index, entry in enumerate(sealed):
        name = f"design_{index:02d}"
        if not isinstance(entry, dict) or entry.get("directory") != name or (reports and not reports[-1]["revisable"]):
            raise ValueError("project:checkpoint_invalid")
        attempt = project._local(root, name, directory=True)
        if _inventory(attempt) != entry.get("files") or "report.json" not in entry["files"]:
            raise ValueError("project:checkpoint_evidence_changed")
        report = project._load(attempt / "report.json")
        if not isinstance(report, dict) or report.get("outcome") not in ("done", "unresolved") or type(report.get("revisable")) is not bool:
            raise ValueError("project:checkpoint_invalid")
        if report["outcome"] == "done":
            _check_delivery(attempt, report, basis, memory)
        elif report.get("code") == "project:checked" or "delivery" in report:
            raise ValueError("project:checkpoint_invalid")
        if report.get("memory"):
            memory = project._local(attempt, report["memory"])
            learning.validate(project._load(memory))
        reports.append(report)
    running = state["running"]
    expected = {entry["directory"] for entry in sealed}
    if running is not None:
        if running != f"design_{len(sealed):02d}" or len(sealed) > basis["design_budget"] or (reports and not reports[-1]["revisable"]):
            raise ValueError("project:checkpoint_invalid")
        expected.add(running)
    actual = {p.name for p in root.iterdir() if p.name.startswith("design_")}
    if actual - expected or {entry["directory"] for entry in sealed} - actual:
        raise ValueError("project:checkpoint_evidence_changed")
    return state, reports


def _drive(brief, root, state, reports, model, opts, chat, runner, restored):
    if state["running"] is not None:
        folder = root / state["running"]
        folder.mkdir(exist_ok=True)
        project._local(root, folder.name, directory=True)
        # No result was committed for the interrupted attempt. Leave all its
        # artifacts intact, including any unsealed report written before death.
        pending = folder / "report.json"
        if pending.exists():
            pending.rename(folder / "unsealed-report.json")
        report = {"outcome": "unresolved", "code": "project:interrupted", "revisable": True}
        _seal(root, state, folder, report)
        reports.append(report)
        restored = False
    limit = state["basis"]["design_budget"] + 1
    while len(reports) < limit and (not reports or reports[-1]["revisable"]):
        memory = root / "memory.json" if state["basis"]["initial_learning"] else None
        parent = None
        for entry, old in zip(state["sealed"], reports, strict=True):
            if parent is None and old.get("translation", {}).get("code") == "project:ready":
                path = project._local(root / entry["directory"], "contract.json")
                parent = {"unit": project._load(path), "digest": project._hash(path),
                          "cli": old["translation"]["cli"], "design": entry["directory"]}
            if old.get("memory"):
                memory = project._local(root / entry["directory"], old["memory"])
        folder = root / f"design_{len(reports):02d}"
        state["running"] = folder.name
        project._save(root / "project.json", state)
        folder.mkdir()
        report = _attempt(brief, folder, model, [_summary(old) for old in reports], opts, memory, parent, chat, runner)
        _seal(root, state, folder, report)
        reports.append(report)
        restored = False
    last = reports[-1]
    result = {"outcome": last["outcome"], "code": last["code"], "restored": restored,
              "designs": [_summary(report) for report in reports], "checkpoint": str(root / "project.json")}
    if last["outcome"] == "done":
        result["delivery"] = str(root / state["sealed"][-1]["directory"] / last["delivery"])
    return result


def run(source, out, model_key, *, design_budget=2, resume=False, ceiling=2, inquiry_budget=2,
        learning_budget=2, repair_render="record", taste=False, target=None, learning_memory_file=None,
        chat=None, runner=None):
    if target is not None or not project._options_ok(model_key, design_budget, resume, ceiling, inquiry_budget,
                                                     learning_budget, taste, repair_render):
        return {"outcome": "refused", "code": "project:options"}
    try:
        data = Path(source).read_bytes()
        brief = data.decode("utf-8")
        if not brief.strip() or len(brief) > 64000:
            return {"outcome": "refused", "code": "project:brief"}
        initial = Path(learning_memory_file).read_bytes() if learning_memory_file is not None else None
        if initial is not None:
            learning.validate(json.loads(initial))
        opts = {"ceiling": ceiling, "inquiry_budget": inquiry_budget, "learning_budget": learning_budget,
                "repair_render": repair_render, "taste": taste}
        basis = project._basis(data, model_key, design_budget, opts, initial)
        root = Path(out).resolve()
        if not resume:
            root.mkdir(parents=True)
        elif not root.is_dir():
            return {"outcome": "refused", "code": "project:checkpoint_missing"}
        with project._lease(root):
            if resume:
                state, reports = _restore(root, basis)
            else:
                (root / "brief.txt").write_bytes(data)
                if initial is not None:
                    (root / "memory.json").write_bytes(initial)
                state = {"format": FORMAT, "root": str(root), "basis": basis, "sealed": [], "running": None}
                project._save(root / "project.json", state)
                reports = []
            return _drive(brief, root, state, reports, model_key, opts, chat, runner, resume)
    except FileExistsError:
        return {"outcome": "refused", "code": "project:out_exists"}
    except BlockingIOError:
        return {"outcome": "refused", "code": "project:busy"}
    except (OSError, TypeError, ValueError, KeyError, RecursionError) as error:
        code = str(error) if str(error).startswith(("project:", "design:")) else "project:unavailable"
        return {"outcome": "refused", "code": code, "detail": str(error)}
