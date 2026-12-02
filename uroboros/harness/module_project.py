"""Bounded project translation, assembly and restoration from the original brief.

run(source, out, model_key, **project_options) is used by project --from-brief.
One initial proposal and at most design_budget revisions are charged durably.
A distinct call reviews each translation. The ordinary single-unit controller
checks all functions on each new translation; layout and integration then check
the selected files. All completed and interrupted attempts retain separate
directories. Restoring a sealed terminal decision consumes no new model call.
An unsealed attempt spends its slot and is preserved as interrupted. An optional
semantic_file pins the authored frame byte for byte in the checkpoint. Successful
semantic delivery additionally requires fresh sandboxed probes of the assembled
public callable, including on restore. An unavailable first observation can be
retried on the sealed selection, with each receipt bound to that report in the
checkpoint. The retry consumes no translation or writing slot.
External acceptance is measured separately
from controller completion. revise_diagnostic checks a separate guard-only
revision using a read-only sealed parent and issues a revision receipt, not a
restorable checkpoint.
"""

from __future__ import annotations

import fcntl
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from ..semantics.interface import read_interface
from . import (
    contract,
    learning,
    project,
    project_authority,
    project_design_learning,
    project_integration,
    project_organization,
    project_partition,
    project_public,
    project_translation,
    semantic_continuation,
)

FORMAT = "uroboros.module-project/1"
SEMANTIC_UNAVAILABLE = "project:semantic_observation_unavailable"
REVISION = {project_public.CONTRADICTED, "project:duplicate_binding", "project:semantic_residual", "project:authoring_residual",
            "project:repeated_translation", "project:interrupted", "project:integration_cli_failed",
            "project:integration_intent_failed", "project:public_case_failed", "build:project_translation_review:dissent",
            "build:build_confirm:dissent", "project:parent_interface_changed",
            "project:parent_intent_failed", "project:parent_public_case_failed", "project:design_contradicts_parent"}


def _inventory(folder):
    return {path.relative_to(folder).as_posix(): project._hash(path) for path in project._files(folder)}


def _summary(report, *, partition_history=False, directory=None):
    translation = report.get("translation", {})
    summary = {"code": report["code"], "identity": translation.get("identity"),
            "functions": translation.get("spec", {}).get("functions", []),
            "layout": translation.get("layout"), "cli": translation.get("cli"),
            "residuals": report.get("residuals", translation.get("residuals", []))}
    source = translation.get("source_reading", {})
    if source.get("residuals"):
        summary["source_residuals"] = source["residuals"]
    partition_basis = project_partition.basis(translation)
    if partition_basis is not None:
        summary["partition_basis"] = partition_basis
    partition_revision = translation.get("partition_revision")
    if (isinstance(partition_revision, dict) and {"choice", "check", "author"} <= partition_revision.keys()
            and isinstance(partition_revision["check"], dict) and "proposal" in partition_revision["check"]):
        summary["partition_choice"] = {"choice": partition_revision["choice"],
                                       "basis": partition_revision["check"]["proposal"],
                                       "author": partition_revision["author"]}
    if partition_history and report["outcome"] == "unresolved":
        measured = project_partition.measured_selection(translation, report["code"])
        if measured is not None:
            summary["partition_memory"] = measured
        resolved = project_partition.measured_layout(translation, project_translation._declarations)
        if resolved is not None:
            summary["partition_resolution"] = resolved
    if report["code"] == "project:semantic_residual" and translation.get("stage") == "draft":
        recorded = None
        if (directory is not None and "behavior_traces" in translation
                and any(c.get("operation") == "project_translation_review" for c in translation.get("calls", []))):
            try:
                recorded = project._load(project._local(directory, "calls.json"))
            except (OSError, ValueError):
                pass
        basis = project_translation.behavior_basis(translation, recorded_calls=recorded)
        if basis is not None:
            summary["behavior_basis"] = basis
    semantic = report.get("semantic", {})
    if report["code"] == project_public.CONTRADICTED:
        if "measurements" in semantic:
            summary["public_observation"] = {
                key: semantic[key] for key in ("source", "files", "seat", "observer", "measurements")
            }
        elif report.get("unit", {}).get("decisions"):
            summary["public_child_observation"] = report["unit"]["decisions"][-1]["evidence"]
    return summary


def _public_inputs(unit, cli):
    return next(node["premises"]["inputs"] for _, kind, node, _ in contract.elements(unit)
                if kind == "function" and node["function"] == cli["function"])


def _same_interface(parent, current):
    return (parent["cli"] == current["cli"]
            and _public_inputs(parent["unit"], parent["cli"]) == _public_inputs(current["unit"], current["cli"]))


def _alternatives(root, history, parent):
    alternatives, unavailable, revalidated = {}, {}, {}
    authority = contract.contract_digest(parent["unit"])
    exclusions = {}
    for index, report in enumerate(history):
        comparison = report.get("design_learning")
        if comparison is None or report["code"] == project_authority.OPEN:
            continue
        for label in comparison["family"]["ruled_out"]:
            if label == "candidate" and report["code"] != "project:design_contradicts_parent":
                continue
            design = f"design_{index:02d}" if label == "candidate" else label
            exclusions.setdefault(design, []).append((comparison, label))
    for index, report in enumerate(history):
        label = f"design_{index:02d}"
        if label == parent["design"]:
            continue
        translation = report.get("translation", {})
        code = report["code"]
        if translation.get("code") == "project:ready":
            recorded = _finalized(project._local(root, label, directory=True), translation)
            if not _same_interface(parent, recorded):
                code = "project:parent_interface_changed"
            elif any(comparison["parent"] == authority for comparison, _ in exclusions.get(label, ())):
                code = "project:design_contradicts_parent"
            elif label not in exclusions:
                alternatives[label] = recorded["unit"]
                continue
            else:
                grounds = [
                    {"historical_authority": comparison["parent"],
                     "witness": comparison["family"]["ruled_out"][alias],
                     **project_design_learning.revalidate(
                         parent["unit"], parent["cli"]["function"], comparison, alias)}
                    for comparison, alias in exclusions[label]
                ]
                revalidated[label] = {"authority": authority, "grounds": grounds}
                if not any(row["judgment"]["verdict"].startswith("contradicts:")
                           for ground in grounds for row in ground["judgments"]):
                    alternatives[label] = recorded["unit"]
                    continue
                code = "project:design_contradicts_parent"
        unavailable[label] = {"code": code, "proposal": translation.get("identity")}
    return alternatives, unavailable, revalidated


def _comparison(folder, history, parent, candidate, cli, memory, budget, *, historical=None, family=None):
    ledger = project._load(memory) if memory else learning.empty()
    if family is None:
        family = _alternatives(folder.parent, history, parent)
    alternatives, unavailable, revalidated = family
    receipt, updated = project_design_learning.compare(
        parent["unit"], candidate, cli["function"], ledger, budget=budget,
        alternatives=alternatives, unavailable=unavailable, historical=historical)
    if revalidated:
        receipt["family"]["revalidated"] = revalidated
    return receipt, updated


def _previous_designs(folder, history, family):
    _, unavailable, revalidated = family or ({}, {}, {})
    previous = []
    for index, report in enumerate(history):
        name = f"design_{index:02d}"
        summary = _summary(report, partition_history=True, directory=folder.parent / name)
        if name in revalidated:
            check = revalidated[name]
            prior = {"code": summary["code"], "residuals": summary["residuals"]}
            surviving = next((row for ground in check["grounds"] for row in ground["judgments"]
                              if row["judgment"]["verdict"].startswith("contradicts:")), None)
            summary.update(code=unavailable.get(name, {}).get("code", "project:design_eligible"),
                           residuals=[surviving] if surviving else [],
                           authority_revalidation={"authority": check["authority"], "historical": prior,
                                                   "checks": [ground["check"] for ground in check["grounds"]],
                                                   "historical_authorities": [
                                                       ground["historical_authority"] for ground in check["grounds"]]})
        previous.append(summary)
    return previous


def _retain_comparison(folder, report, ledger):
    if report["design_learning"]["retained_rule"]:
        report["design_memory"] = "design-learning-memory.json"
        memory = folder / report["design_memory"]
        project._save(memory, ledger)
        return memory
    return None


def _check_design_memory(folder, report, ledger, *, expected):
    design_memory = report.get("design_memory")
    if bool(design_memory) != expected or (design_memory and (
            design_memory != "design-learning-memory.json"
            or not project._same(project._load(project._local(folder, design_memory)), ledger))):
        raise ValueError("project:design_learning_evidence_changed")


def _scoped_transition(project_transition, decision):
    """Use the checked epoch disposition before offering a scoped revision."""
    if project_transition is None or decision is None or decision["code"].startswith("semantic_continuation:"):
        return project_transition
    if decision["action"] not in ("retain_incumbent", "test_subpatch"):
        return None
    return {
        **project_transition,
        "question": {
            **project_transition["question"],
            "semantic_action": {"action": decision["action"], "basis": decision["epoch"]["basis"]},
        },
    }


def _semantic_receipt(frame, unit, cli, delivery, files, *, legacy=False):
    """Observe the exact assembly under its confirmed public declaration."""
    prepared = project_public.prepare(frame, unit, cli)
    if prepared["code"] != "semantic_public:ready":
        return prepared
    observed = project_integration.check_semantic(cli, delivery, files=files,
                                                  seat=prepared["seated"]["basis"], plans=prepared["checks"])
    if legacy:
        if observed["code"] == "project:semantic_checked" and prepared["pending"] is not None:
            observed.update(code=prepared["pending"], residuals=prepared["residuals"])
        return {**observed, "preparation": prepared}
    if prepared["pending"] is not None:
        observed["pending"] = prepared["pending"]
        observed["residuals"].extend(row for row in prepared["residuals"] if row["code"] == prepared["pending"])
        if observed["code"] == "project:semantic_checked":
            observed["code"] = prepared["pending"]
    return {**observed, "preparation": prepared}


def _attempt(brief, folder, model, history, options, memory, parent, question_budget, chat, runner, *, guidance,
             organization=None, semantic_frame=None):
    from . import module_layout

    family = _alternatives(folder.parent, history, parent) if parent else None
    previous = _previous_designs(folder, history, family)
    feedback = project_design_learning.feedback(
        parent["unit"], parent["cli"]["function"], project._load(memory), history,
    ) if parent and memory else None
    transition = project_design_learning.revision(
        parent["unit"], parent["cli"]["function"], project._load(memory), history, root=folder.parent,
    ) if parent and memory else None
    transition = _scoped_transition(transition, history[-1].get("semantic_epoch") if history else None)
    if project_public.revision(previous) is not None:
        transition = None
    translation = project_translation.translate(brief, folder, model, previous, chat, taste=guidance,
                                                design_inquiry_budget=min(2, options["inquiry_budget"]),
                                                reconsider_objection=options["inquiry_budget"] > 0,
                                                **({"organization": organization} if organization is not None else {}),
                                                **({"semantic_frame": semantic_frame} if semantic_frame is not None else {}),
                                                **({"learning_feedback": feedback} if feedback else {}),
                                                **({"checked_transition": transition} if transition else {}))
    code = translation["code"]
    report = {"outcome": "unresolved", "code": code, "translation": translation,
              "revisable": code in REVISION or translation["stage"] == "layout"}
    if code != "project:ready":
        return report
    retired = ()
    comparison = None
    if parent:
        cli = translation["cli"]
        candidate = project._load(folder / "contract.json")
        inputs = _public_inputs(candidate, cli)
        report["parent"] = {"design": parent["design"], "contract_sha256": parent["digest"]}
        if cli != parent["cli"] or inputs != _public_inputs(parent["unit"], parent["cli"]):
            return {**report, "code": "project:parent_interface_changed", "revisable": True,
                    "residuals": [{"code": "project:parent_interface_changed", "confirmed_cli": parent["cli"],
                                   "confirmed_inputs": _public_inputs(parent["unit"], parent["cli"])}]}
        comparison, ledger = _comparison(folder, history, parent, candidate, cli, memory, question_budget,
                                         family=family)
        report["design_learning"] = comparison
        project._save(folder / "design-learning.json", comparison)
        if comparison["code"] == "project:design_contradicts_parent":
            authority = project_authority.seat(brief, parent, candidate, translation, comparison, model, chat)
            report["source_dispute"] = authority
            project._save(folder / "source-dispute.json", authority)
            resolved = authority["authority"]
            if resolved["code"] == project_authority.OPEN:
                return {**report, "code": project_authority.OPEN, "revisable": False,
                        "residuals": [{"code": project_authority.OPEN, "detail": resolved}]}
            if resolved["choice"] == "parent":
                _retain_comparison(folder, report, ledger)
                report["semantic_epoch"] = semantic_continuation.project_repair(comparison, cli["function"])
                report.update(code=comparison["code"], revisable=True,
                              residuals=[{"code": comparison["code"], "detail": comparison["witness"]}])
                return report
            retired = tuple(resolved["premises"])
            incoming = project._load(memory) if memory else learning.empty()
            transferred, check = project_design_learning.transfer(incoming, ledger, candidate, cli["function"])
            if check is not None:
                report["design_transfer"] = check
                if check["retained_rules"]:
                    memory = _retain_comparison(folder, report, transferred)
        else:
            memory = _retain_comparison(folder, report, ledger) or memory
    source = folder / "contract.json"
    semantic_preparation = None
    if semantic_frame is not None:
        augmented, semantic_preparation = project_public.construction(
            semantic_frame, project._load(source), translation["cli"],
        )
        report["semantic_construction"] = semantic_preparation
        project._save(folder / "semantic-construction.json", semantic_preparation)
        if augmented is None:
            project._save(folder / "semantic.json", semantic_preparation)
            return {**report, "semantic": semantic_preparation, "code": semantic_preparation["code"],
                    "residuals": semantic_preparation["residuals"], "revisable": False}
        source = folder / "construction-contract.json"
        project._save(source, augmented)

    child = project.run(source, folder / "unit", model, design_budget=0,
                        learning_memory_file=memory, chat=chat, runner=runner, **options)
    report["unit"] = {"code": child.get("code"), "outcome": child["outcome"], "decisions": child.get("decisions", [])}
    if child["outcome"] == "refused" and not (folder / "unit" / "project.json").exists():
        finding = {"code": child["code"], "standing": "child_checkpoint_unavailable", "detail": child.get("detail")}
        return {**report, "code": child["code"], "residuals": [finding], "child_launch": finding, "revisable": False}
    if "learning_memory" in child:
        report["memory"] = "unit/" + child["learning_memory"]
    chosen = _selected_child(folder, child, source)
    if chosen is None:
        decisions = child.get("decisions", [])
        code = child["code"]
        report.update(code=code, residuals=decisions or child.get("residuals", []),
                      revisable=(code == "design:budget" and bool(decisions) and decisions[-1]["action"] == "propose")
                      or (code == project_public.CONTRADICTED and semantic_preparation is not None
                          and not semantic_preparation["pending"]))
        return report
    unit = project._load(chosen / "contract.json")
    materialized = module_layout.materialize(unit, (chosen / unit["path"]).read_text(), translation["layout"],
                                            translation["cli"], folder / "delivery")
    project._save(folder / "assembly.json", materialized)
    report["assembly"] = materialized
    if materialized["outcome"] != "written":
        report.update(code=materialized["code"], residuals=[materialized])
        return report
    source = translation["source_reading"]
    if residual := project_translation.check_source_scope(source, translation["layout"], translation["cli"], materialized["edges"]):
        report.update(code=residual["code"], residuals=[residual], revisable=True)
        return report
    if organization is not None:
        residual = project_organization.check_edges(organization, materialized["edges"])
        if residual is not None:
            report.update(code=residual["code"], residuals=[residual], revisable=True)
            return report
    if semantic_preparation is not None:
        unit = project_public.integration_unit(unit, semantic_preparation)
    integrated = project_integration.check(unit, translation["layout"], translation["cli"], folder / "delivery",
                                           parent=parent["unit"] if parent else None,
                                           **({"parent_retired": retired} if retired else {}))
    project._save(folder / "integration.json", integrated)
    report["integration"] = integrated
    semantic = None
    if semantic_frame is not None:
        semantic = _semantic_receipt(semantic_frame, unit, translation["cli"], folder / "delivery",
                                     materialized["files"])
        project._save(folder / "semantic.json", semantic)
        report["semantic"] = semantic
    if integrated["outcome"] != "checked":
        if (parent and comparison is not None and not retired and "source_dispute" not in report
                and integrated["code"] in {"project:parent_intent_failed", "project:parent_public_case_failed"}
                and not project_authority.person_confirmed(parent["unit"], translation["cli"]["function"])):
            return {**report, "code": project_authority.OPEN, "revisable": False,
                    "residuals": [{"code": project_authority.OPEN, "detail": {"standing": "parent_integration_only",
                                    "comparison": comparison["code"], "integration": integrated}}]}
        report.update(code=integrated["code"], residuals=[integrated], revisable=integrated["code"] in REVISION)
        return report
    if semantic is not None and semantic["code"] != "project:semantic_checked":
        # A public observation does not locate a fault in a particular helper.
        report.update(code=semantic["code"], residuals=semantic["residuals"],
                      revisable=semantic["code"] == project_public.CONTRADICTED and "pending" not in semantic)
        return report
    if child["outcome"] != "done":
        raise ValueError("project:selection_unchecked")
    return {**report, "outcome": "done", "code": "project:checked", "revisable": False,
            "selected_unit": chosen.relative_to(folder).as_posix(), "delivery": "delivery"}


def _seal(root, state, folder, report):
    project._save(folder / "report.json", report)
    state["sealed"].append({"directory": folder.name, "files": _inventory(folder)})
    state["running"] = None
    project._save(root / "project.json", state)


def _selected_child(folder, child, source):
    """Select an admitted child or an ordinary completed play for diagnostics."""
    result = child.get("line", {})
    if child["outcome"] == "done":
        return project._owned_path(folder / "unit", result.get("selected", result["played"]), directory=True)
    if result.get("outcome") != "unresolved" or contract.PUBLIC_AUTHORITY_PENDING not in result:
        return None
    played = project._owned_path(folder / "unit", result["played"], directory=True)
    run = project._load(project._local(played, "play.json"))
    if run.get("done") is not True or "admission" in result or "selected" in result:
        return None
    authored = project._load(source)
    selected = project._load(project._local(played, "contract.json"))
    project._delivery_authority(authored, selected)
    if not project._same(authored[contract.PUBLIC_AUTHORITY_PENDING], result[contract.PUBLIC_AUTHORITY_PENDING]):
        raise ValueError("project:child_authority_changed")
    return played


def _check_translation(folder, report, semantic_frame):
    translation = report["translation"]
    final = project._load(project._local(folder, "finalized.json"))
    source = project._local(folder, "contract.json")
    calls = project._load(project._local(folder, "calls.json"))
    unit = project._load(source)
    if (final.get("outcome") != "written" or not project._same(final.get("contract"), unit)
            or not project._same(translation.get("calls"), calls)):
        raise ValueError("project:translation_evidence_changed")
    if semantic_frame is None:
        return source
    current, prepared = project_public.construction(semantic_frame, unit, translation["cli"])
    if (not project._same(prepared, report.get("semantic_construction"))
            or not project._same(prepared, project._load(project._local(folder, "semantic-construction.json")))):
        raise ValueError("project:semantic_construction_changed")
    if current is None:
        return None
    path = project._local(folder, "construction-contract.json")
    if not project._same(current, project._load(path)):
        raise ValueError("project:semantic_construction_changed")
    return path


def _check_public_wire(folder, report, frame, history):
    translation = report.get("translation", {})
    if translation.get("stage") in (None, "interface"):
        return
    calls = translation["calls"]
    brief = project._local(folder.parent, "brief.txt").read_text()
    reading = read_interface(brief)
    entering = project_public.projection(frame, project_public.declared(frame, reading))
    confirmed = translation.get("review_public_authority")
    if not project._same(entering, translation.get("public_authority")):
        raise ValueError("project:semantic_authority_changed")
    if confirmed is not None:
        if "semantic_construction" in report:
            prepared = report["semantic_construction"]
        else:
            public = translation["spec"]["functions"][0]
            parameter, = public["inputs"]
            prepared = project_public.proposed(frame, {"name": public["name"], "parameter": parameter,
                                                       "return_type": translation["cli"]["return_type"]})
        if not project._same(project_public.projection(frame, prepared), confirmed):
            raise ValueError("project:semantic_authority_changed")
    if calls and not project._same(calls, project._load(project._local(folder, "calls.json"))):
        raise ValueError("project:semantic_request_changed")
    previous = [_summary(old, directory=folder.parent / f"design_{index:02d}") for index, old in enumerate(history)]
    revision = project_public.revision(previous)
    scoped = None
    if any(call["operation"].startswith("project_behavior_") for call in calls):
        source = project_translation.source_scope(brief, reading)
        form = project_translation.proposal_form(reading, source)
        scoped = project_translation._revision_basis(brief, previous, form)
        if scoped is None:
            raise ValueError("project:semantic_request_changed")
    for call in calls:
        wire = call.get("request", {}).get("payload", {}).get("messages")
        if wire is None and call.get("outcome") != "admitted":
            continue
        prompt = json.loads(wire[0]["content"])
        operation = call["operation"]
        if operation == "build_confirm":
            prompt = prompt["sheet"]
            public = call["function"].rsplit(".", 1)[-1] == translation["cli"]["function"]
            expected = confirmed if public else None
        elif operation == "project_checked_design_revision":
            expected = project_public.scoped(entering, prompt.get("target", prompt.get("targets")))
        elif operation.startswith("project_behavior_"):
            expected = project_public.scoped(entering, call["function"], scoped)
        else:
            expected = confirmed if operation == "project_translation_review" else entering
        if (not project._same(prompt.get("public_authority"), expected)
                or (operation == "project_translation" and not project._same(prompt.get("checked_public_revision"), revision))):
            raise ValueError("project:semantic_request_changed")


def _current_public_protocol(basis):
    """The trusted implementation manifest determines the public protocol version."""
    return "harness/project_public.py" in json.loads(basis["implementation"])


def _check_child(folder, report, basis, memory, semantic_frame=None):
    current = _current_public_protocol(basis)
    source = _check_translation(folder, report, semantic_frame if current else None)
    if source is None:
        raise ValueError("project:semantic_construction_changed")
    options = {**basis["options"], "target": None, "learning_memory_file": str(memory) if memory else None}
    child_basis = project._basis(source.read_bytes(), basis["model"], 0, options, memory.read_bytes() if memory else None)
    if not current:
        child_basis["implementation"] = basis["implementation"]
    child = project._restore(project._local(folder, "unit", directory=True), child_basis)
    expected = {"code": child.get("code"), "outcome": child["outcome"], "decisions": child["decisions"]}
    outgoing = "unit/" + child["learning_memory"] if "learning_memory" in child else None
    if (child["phase"] != "finished" or not project._same(report.get("unit"), expected)
            or report.get("memory") != outgoing):
        raise ValueError("project:child_evidence_changed")
    return child


def _check_child_launch(folder, report, semantic_frame):
    source = _check_translation(folder, report, semantic_frame)
    finding = report["child_launch"]
    if (source is None or (folder / "unit" / "project.json").exists()
            or report.get("unit") != {"code": report["code"], "outcome": "refused", "decisions": []}
            or finding.get("standing") != "child_checkpoint_unavailable" or finding.get("code") != report["code"]
            or not project._same(report.get("residuals"), [finding])
            or report["revisable"] or "memory" in report):
        raise ValueError("project:child_evidence_changed")


def _check_delivery(folder, report, basis, memory, *, semantic_frame=None, observations=None, parent=None,
                    observation_pending=False, semantic_stop=False):
    """A report's own status cannot supply missing selection or integration."""
    from . import module_layout

    translation = report.get("translation", {})
    integration_stop = semantic_stop and report["integration"]["outcome"] != "checked"
    if integration_stop:
        integration = report["integration"]
        status = report["code"]
        if status not in (integration["code"], project_authority.OPEN):
            raise ValueError("project:integration_unchecked")
        expected = (status, None)
    elif semantic_stop:
        expected = (report["semantic"]["code"], None)
    elif observation_pending:
        expected = (SEMANTIC_UNAVAILABLE, None)
    else:
        expected = ("project:checked", "delivery")
    if integration_stop:
        revisable = expected[0] in REVISION
    else:
        revisable = semantic_stop and expected[0] == project_public.CONTRADICTED and "pending" not in report["semantic"]
    if ((report.get("code"), report.get("delivery")) != expected
            or report.get("revisable") is not revisable or translation.get("code") != "project:ready"):
        raise ValueError("project:checkpoint_invalid")
    current = _current_public_protocol(basis)
    child = _check_child(folder, report, basis, memory, semantic_frame)
    source_path = folder / ("construction-contract.json" if current and semantic_frame is not None else "contract.json")
    selected_unit = _selected_child(folder, child, source_path)
    if selected_unit is None or (not (observation_pending or semantic_stop) and child["outcome"] != "done"):
        raise ValueError("project:selection_unchecked")
    if not (observation_pending or semantic_stop) and project._local(folder, report.get("selected_unit"), directory=True) != selected_unit:
        raise ValueError("project:selected_unit_changed")
    integration_status = "refused" if integration_stop else "checked"
    for name, status in (("assembly", "written"), ("integration", integration_status)):
        record = project._load(project._local(folder, name + ".json"))
        if record.get("outcome") != status or not project._same(report.get(name), record):
            raise ValueError("project:" + name + "_unchecked")
    delivery = project._local(folder, "delivery", directory=True)
    files = _inventory(delivery)
    if not files or files != report["assembly"].get("files"):
        raise ValueError("project:delivery_changed")
    unit = project._load(project._local(selected_unit, "contract.json"))
    try:
        sources = {name: project._local(delivery, name).read_bytes() for name in files}
        layout = translation["layout"]
        source = project._local(selected_unit, unit["path"]).read_text()
        problem, expected = module_layout._render(unit, source, layout, translation["cli"])
    except (OSError, TypeError, ValueError, KeyError) as exc:
        raise ValueError("project:delivery_assembly_changed") from exc
    if problem is not None or expected != sources:
        raise ValueError("project:delivery_assembly_changed")
    owners = module_layout.ownership(unit, layout, sources)
    if owners.get("outcome") == "refused" or not project._same(owners, report["assembly"].get("owners")):
        raise ValueError("project:delivery_owner_changed")
    brief = project._local(folder.parent, "brief.txt").read_bytes().decode("utf-8")
    reading = read_interface(brief)
    source_scope = project_translation.source_scope(brief, reading)
    # Older reports in this format have no stored reading. The original brief
    # and the selected program still carry enough information to check it.
    if "source_reading" in translation and not project._same(source_scope, translation["source_reading"]):
        raise ValueError("project:source_reading_changed")
    cli = translation["cli"]
    if (reading["status"] == "conflict" or reading.get("reason") in {"unsupported_module", "unsupported_signature"}
            or (reading["status"] == "identified" and (
                cli["module"] != reading["module"] or cli["function"] != reading["name"]
                or cli.get("return_type") != reading["return_type"]
                or _public_inputs(unit, cli) != {reading["parameter"]: "str"}
            ))):
        raise ValueError("project:source_scope_changed")
    graph = module_layout.check_edges(unit, layout, cli)
    if graph.get("outcome") != "ready":
        raise ValueError(graph.get("code", "project:organization_graph_unready"))
    if (source_scope["conflicts"] or semantic_continuation.project_intent(source_scope) is not None
            or project_translation.check_source_scope(source_scope, layout, cli, graph["edges"])):
        raise ValueError("project:source_scope_changed")
    org = basis.get("organization")
    if org is not None:
        if translation.get("organization") != org:
            raise ValueError("project:organization_translation_changed")
        residual = project_organization.check_layout(org, layout, translation["cli"])
        if residual is not None:
            raise ValueError(residual["code"])
        residual = project_organization.check_edges(org, graph["edges"])
        if residual is not None:
            raise ValueError(residual["code"])
    retired = _retired_parent(report)
    if retired:
        if parent is None:
            raise ValueError("project:source_dispute_changed")
        integrated_unit = (project_public.integration_unit(unit, report["semantic_construction"])
                           if current and semantic_frame is not None else unit)
        verified = project_integration.check(integrated_unit, layout, cli, delivery, parent=parent["unit"], parent_retired=retired)
        if observations is not None:
            observations["parent_retirement"] = verified
        if ((not integration_stop and verified.get("outcome") != "checked")
                or not project._same(_stable_integration(verified), _stable_integration(report["integration"]))):
            raise ValueError("project:retained_parent_obligations_changed")
    receipt_path = folder / "semantic.json"
    if "semantic" in basis:
        if semantic_frame is None:
            raise ValueError("project:checkpoint_semantic_invalid")
        stored = project._load(project._local(folder, receipt_path.name))
        if not project._same(report.get("semantic"), stored):
            raise ValueError("project:semantic_evidence_changed")
        verified = _semantic_receipt(semantic_frame, unit, translation["cli"], delivery, files, legacy=not current)
        if observations is not None:
            observations["semantic"] = verified
        if observation_pending:
            if (not isinstance(stored, dict) or stored.get("code") != SEMANTIC_UNAVAILABLE
                    or not project._same(stored.get("residuals"), report.get("residuals"))
                    or not _same_semantic_basis(stored, verified)):
                raise ValueError("project:semantic_evidence_changed")
            return selected_unit.relative_to(folder).as_posix(), verified
        if verified["code"] == SEMANTIC_UNAVAILABLE and not integration_stop:
            raise ValueError(verified["code"])
        expected_semantic = report["semantic"]["code"] if semantic_stop else "project:semantic_checked"
        if verified["code"] != expected_semantic or not project._same(stored, verified):
            raise ValueError("project:semantic_evidence_changed")
    elif "semantic" in report or receipt_path.exists():
        raise ValueError("project:semantic_evidence_changed")
    return None


def _same_semantic_basis(first, second):
    return isinstance(first, dict) and isinstance(second, dict) and all(
        key in first and key in second and project._same(first[key], second[key])
        for key in ("seat", "files", "source", "preparation"))


def _same_semantic_observations(first, second):
    """Compare identified observers and already reached outcomes for a retry."""
    old_observer, new_observer = first.get("observer"), second.get("observer")
    if old_observer is not None and new_observer is not None and not project._same(old_observer, new_observer):
        return False
    reached = {row["probe"]: row["observed"] for row in first["measurements"] if row["observed"] is not None}
    return all(row["probe"] not in reached or row["observed"] is None
               or project._same(row["observed"], reached[row["probe"]]) for row in second["measurements"])


def _resume_semantic(root, state, report, memory, parent, semantic_frame, observations, *, retry):
    """Recheck the sealed source and project the latest independently observed result."""
    entry = state["sealed"][-1]
    folder = project._local(root, entry["directory"], directory=True)
    original = report["semantic"]
    bound = {"design": folder.name, "report_sha256": entry["files"]["report.json"]}
    retries = state.get("semantic_retries", [])
    prior = original
    history = [original]
    for row in retries:
        if (not isinstance(row, dict) or row.keys() != bound.keys() | {"observation"}
                or any(row[key] != value for key, value in bound.items())
                or prior["code"] != SEMANTIC_UNAVAILABLE
                or not _same_semantic_basis(original, row["observation"])
                or not all(_same_semantic_observations(old, row["observation"]) for old in history)):
            raise ValueError("project:semantic_evidence_changed")
        prior = row["observation"]
        history.append(prior)
    if not retry and prior["code"] == SEMANTIC_UNAVAILABLE:
        return report
    selected, verified = _check_delivery(
        folder, report, state["basis"], memory, semantic_frame=semantic_frame,
        observations=observations, parent=parent, observation_pending=True)
    if not all(_same_semantic_observations(old, verified) for old in history):
        raise ValueError("project:semantic_evidence_changed")
    if prior["code"] == SEMANTIC_UNAVAILABLE:
        state["semantic_retries"] = [*retries, {**bound, "observation": verified}]
        project._save(root / "project.json", state)
    elif not project._same(prior, verified):
        if verified["code"] == SEMANTIC_UNAVAILABLE:
            raise ValueError(SEMANTIC_UNAVAILABLE)
        raise ValueError("project:semantic_evidence_changed")
    if verified["code"] != "project:semantic_checked":
        return {**report, "code": verified["code"], "residuals": verified["residuals"], "semantic": verified}
    return {**report, "outcome": "done", "code": "project:checked", "residuals": [],
            "selected_unit": selected, "delivery": "delivery", "semantic": verified}


def _finalized(folder, translation):
    path = project._local(folder, "contract.json")
    unit = project._load(path)
    finalized = project._load(project._local(folder, "finalized.json"))
    if finalized.get("outcome") != "written" or not project._same(finalized.get("contract"), unit):
        raise ValueError("project:translation_evidence_changed")
    return {"unit": unit, "digest": project._hash(path), "cli": translation["cli"], "design": folder.name,
            "translation": translation}


def _retired_parent(report):
    authority = report.get("source_dispute", {}).get("authority", {})
    return tuple(authority["premises"]) if authority.get("code") == project_authority.BINDING and authority["choice"] == "candidate" else ()


def _check_comparison(folder, report, history, parent, memory, budget, *, observations=None):
    translation = report.get("translation", {})
    ready = translation.get("code") == "project:ready"
    current = _finalized(folder, translation) if ready else None
    eligible = parent is not None and current is not None and _same_interface(parent, current)
    receipt = report.get("design_learning")
    if not eligible:
        if (receipt is not None or {"semantic_epoch", "design_memory", "design_transfer"} & report.keys()
                or report.get("code") == "project:design_contradicts_parent"):
            raise ValueError("project:design_learning_evidence_changed")
        return parent or current, budget
    stored = project._load(project._local(folder, "design-learning.json"))
    if (not isinstance(stored, dict) or not isinstance(stored.get("points"), list)
            or any(not isinstance(row, dict) or not isinstance(row.get("argument"), str)
                   or not isinstance(row.get("parent"), dict) or not isinstance(row.get("alternatives"), dict)
                   for row in stored["points"])
            or not project._same(stored, receipt)):
        raise ValueError("project:design_learning_evidence_changed")
    comparison, ledger = _comparison(folder, history, parent, current["unit"], current["cli"], memory, budget,
                                     historical=stored)
    if observations is not None:
        observations["design_comparison"] = comparison
    if (comparison["code"] == "project:design_sandbox_unavailable" and isinstance(stored, dict)
            and stored.get("code") != comparison["code"]):
        raise ValueError("project:design_restore_observer_unavailable")
    if not project._same(stored, comparison):
        raise ValueError("project:design_learning_evidence_changed")
    source_dispute = report.get("source_dispute")
    if source_dispute is not None:
        brief = project._local(folder.parent, "brief.txt").read_text()
        if (comparison["code"] != "project:design_contradicts_parent"
                or not project._same(source_dispute, project._load(project._local(folder, "source-dispute.json")))
                or not project_authority.restore(brief, parent, current["unit"], translation, comparison, source_dispute)):
            raise ValueError("project:source_dispute_changed")
        authority = source_dispute["authority"]
        if authority["code"] == project_authority.OPEN:
            if (report["code"] != project_authority.OPEN or report["revisable"] or report.get("design_memory")
                    or "semantic_epoch" in report or report.get("residuals") != [{"code": project_authority.OPEN, "detail": authority}]):
                raise ValueError("project:source_dispute_changed")
            return parent, budget - comparison["questions_used"]
        if authority["choice"] == "candidate":
            if report["code"] == comparison["code"] or "semantic_epoch" in report:
                raise ValueError("project:source_dispute_changed")
            incoming = project._load(memory) if memory else learning.empty()
            transferred, check = project_design_learning.transfer(incoming, ledger, current["unit"], current["cli"]["function"])
            if not project._same(report.get("design_transfer"), check):
                raise ValueError("project:design_learning_evidence_changed")
            _check_design_memory(folder, report, transferred, expected=bool(check and check["retained_rules"]))
            return current, budget - comparison["questions_used"]
    if comparison["code"] == "project:design_contradicts_parent":
        expected = [{"code": comparison["code"], "detail": comparison["witness"]}]
        if report["code"] != comparison["code"] or not project._same(report.get("residuals"), expected):
            raise ValueError("project:design_learning_evidence_changed")
        if "semantic_epoch" in report:
            from . import semantic_continuation

            verified = semantic_continuation.project_repair(comparison, current["cli"]["function"])
            if not project._same(verified, report["semantic_epoch"]):
                raise ValueError("project:semantic_epoch_evidence_changed")
    elif "semantic_epoch" in report or report.get("code") == "project:design_contradicts_parent":
        raise ValueError("project:design_learning_evidence_changed")
    if "design_transfer" in report:
        raise ValueError("project:design_learning_evidence_changed")
    _check_design_memory(folder, report, ledger, expected=bool(comparison["retained_rule"]))
    return parent, budget - comparison["questions_used"]


def _restore(root, basis, *, semantic_frame=None, observations=None, retry_semantic=False):
    state = project._load(project._local(root, "project.json"))
    required = {"format", "root", "basis", "sealed", "running"}
    if (not isinstance(state, dict) or set(state) - {"semantic_retries"} != required or state["format"] != FORMAT
            or ("semantic_retries" in state and not isinstance(state["semantic_retries"], list))):
        raise ValueError("project:checkpoint_invalid")
    if state["root"] != str(root) or not project._same(state["basis"], basis):
        raise ValueError("project:checkpoint_basis_changed")
    if project._hash(project._local(root, "brief.txt")) != basis["source"]:
        raise ValueError("project:checkpoint_evidence_changed")
    if basis["initial_learning"] is not None and project._hash(project._local(root, "memory.json")) != basis["initial_learning"]:
        raise ValueError("project:checkpoint_evidence_changed")
    # run derived basis["organization"] from the checked persisted copy (or none if no file exists);
    # basis equality above therefore also rejects an unbacked extra file or a changed attachment.
    sealed = state["sealed"]
    if not isinstance(sealed, list) or len(sealed) > 1 + basis["design_budget"]:
        raise ValueError("project:checkpoint_invalid")
    current = _current_public_protocol(basis)
    reports = []
    memory = root / "memory.json" if basis["initial_learning"] is not None else None
    parent = None
    budget = basis["options"]["learning_budget"]
    pending = None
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
        if (report.get("code") != "project:interrupted"
                and report.get("translation", {}).get("organization") != basis.get("organization")
                and not _legacy_early_source(root, report)):
            raise ValueError("project:checkpoint_organization_changed")
        if current and semantic_frame is not None:
            _check_public_wire(attempt, report, semantic_frame, reports)
        observed = observations.setdefault(name, {}) if observations is not None else None
        prior = parent
        parent, budget = _check_comparison(attempt, report, reports, parent, memory, budget, observations=observed)
        if report.get("design_memory"):
            memory = project._local(attempt, report["design_memory"])
        if report["outcome"] == "done":
            _check_delivery(attempt, report, basis, memory, semantic_frame=semantic_frame, observations=observed, parent=prior)
        elif report.get("code") == "project:checked" or "delivery" in report:
            raise ValueError("project:checkpoint_invalid")
        elif report["code"] == SEMANTIC_UNAVAILABLE:
            pending = (memory, prior, observed)
        elif current and "semantic" in report and "integration" in report:
            _check_delivery(attempt, report, basis, memory, semantic_frame=semantic_frame,
                            observations=observed, parent=prior, semantic_stop=True)
        elif current and "child_launch" in report:
            _check_child_launch(attempt, report, semantic_frame)
        elif current and "semantic_construction" in report and "unit" not in report:
            if (_check_translation(attempt, report, semantic_frame) is not None
                    or not project._same(report.get("semantic"), report["semantic_construction"])
                    or not project._same(project._load(project._local(attempt, "semantic.json")), report["semantic"])):
                raise ValueError("project:semantic_construction_changed")
        elif report.get("design_memory") or report.get("memory") or (current and "unit" in report):
            if report["code"] == "project:design_contradicts_parent":
                if {"unit", "memory"} & report.keys() or "unit/project.json" in entry["files"]:
                    raise ValueError("project:child_evidence_changed")
            else:
                _check_child(attempt, report, basis, memory, semantic_frame)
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
    if pending is not None:
        if running is not None or reports[-1]["code"] != SEMANTIC_UNAVAILABLE or reports[-1]["revisable"]:
            raise ValueError("project:checkpoint_invalid")
        pending_memory, pending_parent, observed = pending
        reports[-1] = _resume_semantic(root, state, reports[-1], pending_memory, pending_parent,
                                       semantic_frame, observed, retry=retry_semantic)
    elif "semantic_retries" in state:
        raise ValueError("project:semantic_evidence_changed")
    return state, reports


def _legacy_early_source(root, report):
    """Older pre-translation stops omitted the pinned organization field."""
    translation = report.get("translation", {})
    if ("organization" in translation or translation.get("stage") != "interface" or translation.get("calls") != []
            or report.get("outcome") != "unresolved" or report.get("revisable")):
        return False
    source = project_translation.source_scope(project._local(root, "brief.txt").read_text())
    if source != translation.get("source_reading") or translation.get("code") != report["code"]:
        return False
    if source["conflicts"]:
        return report["code"] == "project:source_conflict" and translation.get("residuals") == [
            {"code": "project:source_conflict", "facts": source["conflicts"]},
        ]
    question = semantic_continuation.project_intent(source)
    return question is not None and report["code"] == question["code"] and translation.get("residuals") == [question]


def _drive(brief, root, state, reports, model, opts, chat, runner, restored, *, semantic_frame=None):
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
        budget = opts["learning_budget"]
        for entry, old in zip(state["sealed"], reports, strict=True):
            if (parent is None or _retired_parent(old)) and old.get("translation", {}).get("code") == "project:ready":
                path = project._local(root / entry["directory"], "contract.json")
                parent = {"unit": project._load(path), "digest": project._hash(path),
                          "cli": old["translation"]["cli"], "design": entry["directory"], "translation": old["translation"]}
            if "design_learning" in old:
                budget -= old["design_learning"]["questions_used"]
            retained = old.get("memory") or old.get("design_memory")
            if retained:
                memory = project._local(root / entry["directory"], retained)
        folder = root / f"design_{len(reports):02d}"
        state["running"] = folder.name
        project._save(root / "project.json", state)
        folder.mkdir()
        report = _attempt(brief, folder, model, reports, opts, memory, parent, budget, chat, runner,
                          guidance=state["basis"]["project_guidance"],
                          organization=state["basis"].get("organization"), semantic_frame=semantic_frame)
        _seal(root, state, folder, report)
        reports.append(report)
        restored = False
    last = reports[-1]
    result = {"outcome": last["outcome"], "code": last["code"], "restored": restored,
              "designs": [_summary(report) for report in reports], "checkpoint": str(root / "project.json")}
    if last["outcome"] == "done":
        result["delivery"] = str(root / state["sealed"][-1]["directory"] / last["delivery"])
    return result


def _head(target):
    import subprocess

    done = subprocess.run(["git", "-C", str(target), "rev-parse", "--verify", "-q", "HEAD^{commit}"],
                          capture_output=True, text=True, check=False)
    return done.stdout.strip() if done.returncode == 0 else ""


def _sha(data):
    import hashlib

    return hashlib.sha256(data).hexdigest()


def _placement_proof(target, commit, manifest):
    import subprocess

    if _head(target) != commit:
        return False
    for name, digest in manifest["files"].items():
        shown = subprocess.run(["git", "-C", str(target), "show", f"{commit}:{name}"],
                               capture_output=True, check=False)
        if shown.returncode or _sha(shown.stdout) != digest:
            return False
        if project._hash(project._local(target, name)) != digest:
            return False
    ledger = "tests/detective/certificates.json"
    stored = subprocess.run(["git", "-C", str(target), "show", f"{commit}:{ledger}"],
                            capture_output=True, check=False)
    if stored.returncode:
        return False
    certificates = json.loads(stored.stdout)
    current = project._load(project._local(target, ledger))
    return isinstance(certificates, dict) and project._same(current, certificates) and all(
        project._same(certificates.get(owner), label) for owner, label in manifest["certificates"].items()
    )


def _placed(result, receipt, path):
    result["placement"] = str(path)
    result["code"] = receipt["code"]
    if receipt["code"] == "project:admitted":
        result["commit"] = receipt["commit"]
    else:
        result["outcome"] = "unresolved" if receipt["outcome"] == "unresolved" else "refused"


def _place_project(root, state, result, target, report):
    from tempfile import mkdtemp

    from . import admission, project_admission

    receipt_path = root / "project-placement.json"
    entry = state["sealed"][-1]
    design = project._local(root, entry["directory"], directory=True)
    report_path = project._local(design, "report.json")
    if project._hash(report_path) != entry["files"]["report.json"]:
        raise ValueError("project:checkpoint_evidence_changed")
    bound = {"checkpoint": project._hash(root / "project.json"), "target": str(target),
             "design": entry["directory"], "report": entry["files"]["report.json"]}
    prior = project._load(project._local(root, receipt_path.name)) if receipt_path.exists() else None
    if prior is not None and prior.get("code") == "project:admitted":
        folder = project._local(root, str(prior.get("attempt")), directory=True)
        manifest_path = project._local(folder, "manifest.json")
        manifest = project._load(manifest_path)
        sound = (project._hash(manifest_path) == prior.get("manifest")
                 and all(prior.get(key) == value and manifest.get(key) == value
                         for key, value in bound.items())
                 and _placement_proof(target, prior["commit"], manifest))
        _placed(result, prior if sound else {"outcome": "refused", "code": "project:placement_changed"},
                receipt_path)
        return
    attempt = Path(mkdtemp(prefix="placement_", dir=root))
    stage = attempt / "stage"
    receipt = {"format": 1, **bound, "attempt": attempt.name}

    def close(outcome, code, **more):
        receipt.update({"outcome": outcome, "code": code, **more})
        project._save(attempt / "receipt.json", receipt)
        project._save(receipt_path, receipt)
        _placed(result, receipt, receipt_path)

    if report.get("outcome") != "done" or report.get("code") != result["code"]:
        return close("refused", "project:placement_report")
    prep = project_admission.prepare(design, report, stage)
    project._save(attempt / "preparation.json", prep)
    if prep.get("outcome") != "prepared" or prep.get("code") != "project:owners_checked":
        return close("unresolved", prep["code"], preparation=prep)
    files, certificates = prep["files"], prep["certificates"]
    source = report["translation"]["cli"]["module"] + ".py"
    for name, digest in files.items():
        if project._hash(project._local(stage, name)) != digest:
            return close("refused", "project:placement_stage")
    if source not in files:
        return close("refused", "project:placement_source")
    manifest = {**bound, "cli": source, "files": files, "certificates": certificates}
    project._save(attempt / "manifest.json", manifest)
    receipt["manifest"] = project._hash(attempt / "manifest.json")
    before = _head(target)
    code, detail = admission.place(stage, {"path": source}, [], target,
                                   f"admit {source}:\nproject {bound['checkpoint']}",
                                   labels=certificates, project_files=sorted(files))
    commit = _head(target)
    if code == "placed" and commit and commit == detail and commit != before and _placement_proof(target, commit, manifest):
        return close("done", "project:admitted", commit=commit)
    return close("refused", str(code) if commit == before else "project:placement_unproven",
                 detail=str(detail))


def _read_semantic(path):
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate JSON member")
        return fields

    if path.is_symlink() or not path.is_file():
        raise ValueError("expected a regular semantic contract file")
    data = path.read_bytes()
    frame = json.loads(data.decode("utf-8"), object_pairs_hook=unique)
    if not isinstance(frame, dict):
        raise TypeError("expected a semantic frame object")
    # Reject non-finite numbers (including overflowed exponents) and surrogates.
    json.dumps(frame, ensure_ascii=False, allow_nan=False).encode("utf-8")
    return data, frame


class _DiagnosticStop(ValueError):
    def __init__(self, code, detail=None, *, outcome="refused"):
        super().__init__(detail or code)
        self.code = "project:diagnostic_" + code
        self.outcome = outcome


def _diagnostic_change(path):
    def unique(pairs):
        fields = dict(pairs)
        if len(fields) != len(pairs):
            raise ValueError("duplicate diagnostic field")
        return fields

    try:
        if not path.exists() and not path.is_symlink():
            raise _DiagnosticStop("change_missing")
        if path.is_symlink() or not path.is_file():
            raise ValueError("expected a regular diagnostic change file")
        raw = path.read_bytes()
        change = json.loads(raw.decode("utf-8"), object_pairs_hook=unique)
        if not isinstance(change, dict) or not change or change.keys() - {"error_text", "error_exit"}:
            raise ValueError("expected one or both of error_text and error_exit")
        if "error_text" in change:
            text = change["error_text"]
            if not isinstance(text, str) or not 1 <= len(text) <= 500 or text.splitlines() != [text]:
                raise ValueError("error_text must be nonempty single-line text of at most 500 characters")
            text.encode("utf-8")
        if "error_exit" in change and (type(change["error_exit"]) is not int or not 1 <= change["error_exit"] <= 125):
            raise ValueError("error_exit must be an integer from 1 to 125")
    except _DiagnosticStop:
        raise
    except (OSError, ValueError, RecursionError) as exc:
        raise _DiagnosticStop("change_invalid", str(exc)) from exc
    return raw, change


def _diagnostic_basis(root, held):
    """Recompute the normal basis from the saved inputs and exact recorded options."""
    opts = held["options"]
    keys = {"ceiling", "inquiry_budget", "learning_budget", "repair_render", "taste", "source_expressions"}
    model, budget = held["model"], held["design_budget"]
    if (not isinstance(opts, dict) or opts.keys() != keys or type(held["project_guidance"]) is not bool
            or not project._options_ok(model, budget, False, **opts)):
        raise ValueError("project:checkpoint_invalid")

    def optional(name):
        path = root / name
        return project._local(root, name) if path.exists() or path.is_symlink() else None

    brief = project._local(root, "brief.txt").read_bytes()
    text = brief.decode("utf-8")
    if not text.strip() or len(text) > 64000:
        raise ValueError("project:brief")
    memory = optional("memory.json")
    initial = memory.read_bytes() if memory is not None else None
    if initial is not None:
        learning.validate(json.loads(initial))
    basis = project._basis(brief, model, budget, opts, initial)
    basis["project_guidance"] = held["project_guidance"]
    if "target" in held:
        # A historical placement is not authority to read or write that target.
        target = held["target"]
        if not isinstance(target, str) or not Path(target).is_absolute():
            raise ValueError("project:checkpoint_invalid")
        basis["target"] = target
    org = optional("organization.json")
    if org is not None:
        basis["organization"] = project_organization.decode(org.read_bytes())
    path = optional("semantic-contract.json")
    frame = None
    if path is not None:
        raw, frame = _read_semantic(path)
        basis["semantic"] = _sha(raw)
    return basis, frame


def _diagnostic_parent(root, record):
    checkpoint = project._local(root, "project.json")
    checkpoint_bytes = checkpoint.read_bytes()
    saved = json.loads(checkpoint_bytes)
    if not isinstance(saved, dict) or saved.get("format") != FORMAT:
        raise ValueError("project:checkpoint_invalid")
    basis, frame = _diagnostic_basis(root, saved["basis"])
    state, reports = _restore(root, basis, semantic_frame=frame, observations=record["checks"]["restore"])
    if project._hash(checkpoint) != _sha(checkpoint_bytes):
        raise ValueError("project:checkpoint_evidence_changed")
    if state["running"] is not None or not reports or reports[-1]["outcome"] != "done":
        raise _DiagnosticStop("parent_unchecked")
    report, entry = reports[-1], state["sealed"][-1]
    design = project._local(root, entry["directory"], directory=True)

    def sealed_bytes(relative):
        data = project._local(design, relative).read_bytes()
        if _sha(data) != entry["files"].get(relative):
            raise ValueError("project:checkpoint_evidence_changed")
        return data

    translation = report["translation"]
    selected = report["selected_unit"]
    contract_path = selected + "/contract.json"
    unit = json.loads(sealed_bytes(contract_path))
    source_path = selected + "/" + unit["path"]
    source = sealed_bytes(source_path).decode("utf-8")
    files = {name: sealed_bytes("delivery/" + name) for name in report["assembly"]["files"]}
    prior = None
    for old_entry, old_report in zip(state["sealed"][:-1], reports[:-1], strict=True):
        if (prior is None or _retired_parent(old_report)) and old_report.get("translation", {}).get("code") == "project:ready":
            old_design = project._local(root, old_entry["directory"], directory=True)
            prior = _finalized(old_design, old_report["translation"])
            if (prior["digest"] != old_entry["files"].get("contract.json")
                    or not _same_interface(prior, _finalized(design, translation))):
                raise ValueError("project:checkpoint_evidence_changed")
    expected = {"design": prior["design"], "contract_sha256": prior["digest"]} if prior is not None else None
    if not project._same(report.get("parent"), expected):
        raise ValueError("project:checkpoint_evidence_changed")
    record["parent"].update(checkpoint_sha256=_sha(checkpoint_bytes), basis=basis, design=design.name,
                            report_sha256=entry["files"]["report.json"], summary=_summary(report),
                            selected={"directory": selected, "contract": contract_path, "source": source_path,
                                      "contract_sha256": entry["files"][contract_path],
                                      "source_sha256": entry["files"][source_path]},
                            delivery_files=report["assembly"]["files"], prior_public_contract=expected)
    return report, unit, source, files, prior["unit"] if prior else None, frame


_DIAGNOSTIC_UNOBSERVED = {"project:sandbox_unavailable", "project:integration_timeout",
                         "project:semantic_observation_unavailable", "project:design_restore_observer_unavailable"}


def _stable_integration(receipt, *, omit_diagnostic=False):
    # Pytest output includes elapsed time. Bind the authored/derived cases and
    # both exact public streams, but not timing in the internal test transcript.
    stable = dict(receipt)
    for key in stable.keys() & {"intent", "parent_intent"}:
        row = stable[key]
        if (not isinstance(row, dict) or row.keys() != {"exit", "stdout", "stderr"}
                or type(row["exit"]) is not int or not all(isinstance(row[name], str) for name in ("stdout", "stderr"))):
            raise ValueError("invalid integration test transcript")
        stable[key] = row["exit"]
    if omit_diagnostic:
        stable.pop("command")
        for key in stable.keys() & {"observations", "parent_observations"}:
            stable[key] = [({k: v for k, v in row.items() if k != "command"} if row["case"]["kind"] == "raises" else row)
                           for row in stable[key]]
    return stable


def _diagnostic_runtime(unit, layout, cli, delivery, prior, checks, name, failure, retired=()):
    try:
        observed = project_integration.check(unit, layout, cli, delivery, parent=prior,
                                             **({"parent_retired": retired} if retired else {}))
    except OSError as exc:
        checks[name] = {"code": "project:observer_launch_unavailable", "detail": str(exc)}
        raise _DiagnosticStop("unobserved", checks[name]["code"], outcome="unobserved") from exc
    checks[name] = observed
    if observed.get("code") in _DIAGNOSTIC_UNOBSERVED:
        raise _DiagnosticStop("unobserved", observed["code"], outcome="unobserved")
    if observed.get("outcome") != "checked" or observed.get("code") != "project:integration_checked":
        raise _DiagnosticStop(failure, observed.get("code"))
    return observed


def _check_diagnostic_revision(root, stage, change, record):
    from . import module_layout

    checks = record["checks"]
    try:
        lock = project._local(root, ".controller.lock")
        with lock.open("rb") as lease:
            fcntl.flock(lease, fcntl.LOCK_SH | fcntl.LOCK_NB)
            report, unit, source, files, prior, frame = _diagnostic_parent(root, record)
    except _DiagnosticStop:
        raise
    except BlockingIOError as exc:
        raise _DiagnosticStop("parent_busy") from exc
    except (OSError, TypeError, ValueError, KeyError, AttributeError, IndexError, RecursionError) as exc:
        detail = str(exc)
        if detail in _DIAGNOSTIC_UNOBSERVED:
            raise _DiagnosticStop("unobserved", detail, outcome="unobserved") from exc
        stale = detail.endswith("_changed") or detail == "design:artifact_missing"
        raise _DiagnosticStop("parent_stale" if stale else "parent_invalid", detail) from exc
    translation = report["translation"]
    old, layout = translation["cli"], translation["layout"]
    cli = {**old, **change}
    record["cli"] = {"before": old, "after": cli}
    if cli == old:
        raise _DiagnosticStop("change_unchanged")
    graph = module_layout.check_edges(unit, layout, old)
    checks["parent_graph"] = graph
    if graph["outcome"] != "ready" or graph["edges"] != report["assembly"].get("edges"):
        raise _DiagnosticStop("parent_stale", "parent import edges changed")

    # The old and new observers see private snapshots; the checked parent never
    # becomes a work directory. Authenticate its old diagnostic before revising.
    original = stage / "original"
    original.mkdir()
    for name, data in files.items():
        (original / name).write_bytes(data)
    retired = _retired_parent(report)
    before = _diagnostic_runtime(unit, layout, old, original, prior, checks, "parent_integration", "parent_stale", retired)
    try:
        consistent = project._same(_stable_integration(report["integration"]), _stable_integration(before))
    except (TypeError, AttributeError, ValueError) as exc:
        raise _DiagnosticStop("parent_invalid", "invalid integration receipt") from exc
    if not consistent:
        raise _DiagnosticStop("parent_stale", "fresh integration disagrees with the stored public receipt")

    candidate = stage / "candidate"
    assembly = module_layout.materialize(unit, source, layout, cli, candidate)
    checks["assembly"] = assembly
    if assembly["outcome"] != "written":
        raise _DiagnosticStop("checks_failed", assembly["code"])
    command = cli["module"] + ".py"
    old_guard, new_guard = (module_layout._main_guard(spec).encode("utf-8") for spec in (old, cli))
    expected = dict(files)
    if not files[command].endswith(old_guard):
        raise _DiagnosticStop("parent_stale", "parent command guard changed")
    expected[command] = files[command][:-len(old_guard)] + new_guard
    hashes = {name: _sha(data) for name, data in expected.items()}
    preserved = (assembly["edges"] == report["assembly"]["edges"] and assembly["files"] == hashes
                 and _inventory(candidate) == hashes)
    checks["preservation"] = {"guard_only": preserved, "expected_files": hashes}
    if not preserved:
        raise _DiagnosticStop("checks_failed", "non-diagnostic assembly changed")
    after = _diagnostic_runtime(unit, layout, cli, candidate, prior, checks, "integration", "checks_failed", retired)
    same_public = project._same(_stable_integration(before, omit_diagnostic=True),
                                _stable_integration(after, omit_diagnostic=True))
    checks["preservation"]["public_observations"] = same_public
    if not same_public:
        raise _DiagnosticStop("checks_failed", "non-diagnostic public observations changed")
    if frame is not None:
        semantic = _semantic_receipt(frame, unit, cli, candidate, hashes)
        checks["semantic"] = semantic
        if semantic["code"] in _DIAGNOSTIC_UNOBSERVED:
            raise _DiagnosticStop("unobserved", semantic["code"], outcome="unobserved")
        if semantic["code"] != "project:semantic_checked":
            raise _DiagnosticStop("checks_failed", semantic["code"])
    if _inventory(candidate) != hashes:
        raise _DiagnosticStop("checks_failed", "checked delivery changed")
    record["delivery_files"] = hashes
    return candidate


def revise_diagnostic(parent, change_file, out):
    """Check a guard-only change from a sealed prose project, with no model or placement."""
    record = {"format": "uroboros.project-diagnostic-revision/1", "checks": {"restore": {}}}
    receipt = None
    try:
        root = Path(parent).resolve()
        destination = Path(out)
        folder = destination.resolve()
        if folder.is_relative_to(root) or destination.is_symlink():
            raise _DiagnosticStop("out_unsafe")
        raw, change = _diagnostic_change(Path(change_file))
        if not root.exists():
            raise _DiagnosticStop("parent_missing")
        if not root.is_dir():
            raise _DiagnosticStop("parent_invalid", "expected a prose project run directory")
        if not (root / "project.json").exists() and not (root / "project.json").is_symlink():
            raise _DiagnosticStop("parent_missing")
        try:
            folder.mkdir(parents=True, exist_ok=False)
        except FileExistsError as exc:
            raise _DiagnosticStop("out_exists") from exc
        receipt = folder / "revision.json"
        record.update(revision=str(receipt), parent={"root": str(root)},
                      change={"file": "diagnostic.json", "sha256": _sha(raw), "fields": change})
        (folder / "diagnostic.json").write_bytes(raw)
        with TemporaryDirectory(prefix=".diagnostic-", dir=folder) as temp:
            candidate = _check_diagnostic_revision(root, Path(temp), change, record)
            delivery = folder / "delivery"
            completed = {**record, "outcome": "done", "code": "project:diagnostic_revised", "delivery": str(delivery)}
            candidate.rename(delivery)
            try:
                project._save(receipt, completed)
            except OSError:
                delivery.rename(candidate)
                raise
            return completed
    except _DiagnosticStop as exc:
        record.update(outcome=exc.outcome, code=exc.code, detail=str(exc))
    except (OSError, ValueError, RuntimeError) as exc:
        record.update(outcome="refused", code="project:diagnostic_unavailable", detail=str(exc))
    if receipt is not None:
        try:
            project._save(receipt, record)
        except OSError:
            record.pop("revision", None)
    return record


def run(source, out, model_key, *, design_budget=2, resume=False, ceiling=2, inquiry_budget=2,
        learning_budget=2, repair_render="record", taste=False, target=None, learning_memory_file=None,
        project_guidance=None, source_expressions=False, organization_file=None, semantic_file=None,
        chat=None, runner=None):
    if project_guidance is not None and type(project_guidance) is not bool:
        return {"outcome": "refused", "code": "project:guidance_option"}
    if not project._options_ok(model_key, design_budget, resume, ceiling, inquiry_budget,
                                                     learning_budget, taste, repair_render, source_expressions):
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
                "repair_render": repair_render, "taste": taste, "source_expressions": source_expressions}
        basis = project._basis(data, model_key, design_budget, opts, initial)
        basis["project_guidance"] = taste if project_guidance is None else project_guidance
        if target is not None:
            basis["target"] = str(Path(target).resolve())
        root = Path(out).resolve()
        semantic_data, semantic_frame = None, None
        if semantic_file is not None:
            try:
                semantic_data, semantic_frame = _read_semantic(Path(semantic_file))
            except (OSError, TypeError, ValueError, RecursionError) as exc:
                raise ValueError("project:semantic_contract_invalid") from exc
        org = None
        if organization_file is not None:
            org_path = Path(organization_file)
            if org_path.is_symlink() or not org_path.is_file():
                raise ValueError("project:organization_invalid")
            org = project_organization.decode(org_path.read_bytes())
        if semantic_data is not None:
            basis["semantic"] = _sha(semantic_data)
        if not resume:
            if org is not None:
                basis["organization"] = org
            root.mkdir(parents=True)
        elif not root.is_dir():
            return {"outcome": "refused", "code": "project:checkpoint_missing"}
        with project._lease(root):
            if resume:
                saved_path = root / "organization.json"
                if saved_path.exists() or saved_path.is_symlink():
                    try:
                        saved = project_organization.decode(project._local(root, "organization.json").read_bytes())
                    except (ValueError, OSError, KeyError, TypeError) as exc:
                        raise ValueError("project:checkpoint_organization_invalid") from exc
                    if org is not None and org != saved:
                        raise ValueError("project:checkpoint_organization_changed")
                    basis["organization"] = saved
                elif org is not None:
                    raise ValueError("project:checkpoint_organization_changed")
                pinned = root / "semantic-contract.json"
                if pinned.exists() or pinned.is_symlink():
                    try:
                        saved_data, saved_frame = _read_semantic(project._local(root, pinned.name))
                    except (OSError, TypeError, ValueError, RecursionError) as exc:
                        raise ValueError("project:checkpoint_semantic_invalid") from exc
                    if semantic_data is not None and semantic_data != saved_data:
                        raise ValueError("project:checkpoint_basis_changed")
                    basis["semantic"] = _sha(saved_data)
                    semantic_frame = saved_frame
                elif semantic_data is not None:
                    raise ValueError("project:checkpoint_basis_changed")
                state, reports = _restore(root, basis, semantic_frame=semantic_frame, retry_semantic=True)
            else:
                (root / "brief.txt").write_bytes(data)
                if semantic_data is not None:
                    (root / "semantic-contract.json").write_bytes(semantic_data)
                if org is not None:
                    project._save(root / "organization.json", org)
                if initial is not None:
                    (root / "memory.json").write_bytes(initial)
                state = {"format": FORMAT, "root": str(root), "basis": basis, "sealed": [], "running": None}
                project._save(root / "project.json", state)
                reports = []
            result = _drive(brief, root, state, reports, model_key, opts, chat, runner, resume,
                            semantic_frame=semantic_frame)
            if target is not None and result["outcome"] == "done":
                _place_project(root, state, result, Path(basis["target"]), reports[-1])
            return result
    except FileExistsError:
        return {"outcome": "refused", "code": "project:out_exists"}
    except BlockingIOError:
        return {"outcome": "refused", "code": "project:busy"}
    except (OSError, TypeError, ValueError, KeyError, RecursionError) as error:
        code = str(error) if str(error).startswith(("project:", "design:")) else "project:unavailable"
        return {"outcome": "refused", "code": code, "detail": str(error)}
