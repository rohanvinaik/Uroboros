"""Frozen two-run inquiry-progress diagnostic; see PLAN.md.

Only run/main execute the reviewed process/model metadata helpers. Import/help,
package verification, policy declaration reading and transcript aggregation do
not call a model, execute candidate code, or run Detective.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter
from pathlib import Path

import bundle

HERE = Path(__file__).resolve().parent
ORDER = (("split_escaped", False), ("run_length_encode", True))


def policy_declaration():
    from uroboros.harness import inquiry

    worker = getattr(inquiry, "_WORKER", None)
    return {"standing": "implementation_declaration_not_runtime_observation", "policy": getattr(inquiry, "POLICY", None),
            "worker_digest": hashlib.sha256(worker.encode()).hexdigest() if isinstance(worker, str) else None,
            "module_sha256": bundle.digest(Path(inquiry.__file__)),
            "scope": "Cross-revision similarity never establishes identical experiment scope or reusable observations."}


def snapshot(base, helper, inputs, out, head):
    bundle.verify()
    actual = base.snapshot(helper, inputs)
    actual["progress"] = {"head": head, "manifest_sha256": bundle.digest(HERE / "manifest.json"),
                          "plan_sha256": bundle.digest(out / "PLAN.md"),
                          "bindings_sha256": bundle.digest(out / "bindings.json"),
                          "seed_sha256": bundle.digest(out / "inputs/learning-seed.json"),
                          "inquiry_policy": policy_declaration()}
    return actual


def drift(base, before, after):
    changed = base.drift(before, after)
    if base.key(before["progress"]) != base.key(after["progress"]):
        changed.append("progress")
    return changed


def compare_original(base, retained, postfix, helper, old, current):
    """Declare package-source changes; reject changes outside that precise scope."""
    result = postfix.compare_original(base, retained, old, current)
    previous = old["implementation"]["files"]
    present = current["implementation"]["files"]
    old_launcher = "experiments/fresh-campaign-20261113/run_campaign.py"
    new_launcher = helper.SCRIPT.relative_to(helper.ROOT).as_posix()
    source_prefix = helper.ROOT.name + "/uroboros/"
    changes, forbidden = [], []
    for name in sorted(set(previous) | set(present)):
        if previous.get(name) == present.get(name):
            continue
        source = name.startswith(source_prefix) and name.endswith(".py")
        launcher = (name == old_launcher and name not in present) or (name == new_launcher and name not in previous)
        category = "gated_uroboros_python_source" if source else "declared_observer_relocation" if launcher else "undeclared_change"
        changes.append({"file": name, "before_sha256": previous.get(name), "after_sha256": present.get(name), "category": category})
        if not (source or launcher):
            forbidden.append(name)
    result["source_change"]["files"] = changes
    result["source_change"]["allowed_scope"] = "Uroboros package Python source at the expected gated HEAD; exact old/new observer path replacement only"
    result["source_change"]["undeclared_files"] = forbidden
    if forbidden:
        result["drift"].append("implementation.undeclared_files")
    return result


def inquiry_records(base, project):
    """Record product statuses literally; exact-source recurrence is a separate count."""
    previous = bundle.read(HERE / "provenance/previous-inquiry-runtime.json")
    reports, unreadable, seen = [], [], set()
    episodes_by_status, observations_by_status, codes = Counter(), Counter(), Counter()
    repeats, source_occurrences = 0, 0
    knowledge_counts = Counter()
    for path in sorted(project.rglob("inquiry.json")):
        try:
            report = base.read(path)
            if not isinstance(report, dict) or not isinstance(report.get("episodes"), list):
                raise TypeError("progress:inquiry_shape")
            runtime = report.get("runtime")
            knowledge = report.get("knowledge")
            if knowledge is not None and not isinstance(knowledge, dict):
                raise ValueError("progress:knowledge_shape")
            counts = {}
            for name in ("facts", "constraints", "hypotheses", "checks", "historical_hypotheses", "historical_checks"):
                value = knowledge.get(name) if isinstance(knowledge, dict) else None
                if value is not None and not isinstance(value, list):
                    raise ValueError("progress:knowledge_shape")
                counts[name] = len(value) if isinstance(value, list) else None
            pending_seen = seen.copy()
            pending_status, pending_observations, pending_codes = Counter(), Counter(), Counter()
            pending_repeats, pending_occurrences = 0, 0
            rows = []
            for episode in report["episodes"]:
                if not isinstance(episode, dict):
                    raise TypeError("progress:episode_shape")
                selection = episode.get("selection")
                selection = selection if isinstance(selection, dict) else {}
                value = selection.get("value")
                value = value if isinstance(value, dict) else {}
                observation = episode.get("observation")
                observation = observation if isinstance(observation, dict) else {}
                status = episode.get("status", "not_recorded")
                observed = observation.get("status", "not_recorded")
                if not isinstance(status, str) or not isinstance(observed, str):
                    raise TypeError("progress:status_shape")
                pending_status[status] += 1
                pending_observations[observed] += 1
                if isinstance(observation.get("code"), str):
                    pending_codes[observation["code"]] += 1
                identity = None
                repeated = None
                if isinstance(value.get("operation"), str) and isinstance(value.get("source"), str):
                    identity = hashlib.sha256(base.key({"operation": value["operation"], "source": value["source"]}).encode()).hexdigest()
                    repeated = identity in pending_seen
                    pending_seen.add(identity)
                    pending_repeats += int(repeated)
                    pending_occurrences += 1
                rows.append({"index": episode.get("index"), "status": status, "observation": observation,
                             "product_fields": {k: v for k, v in episode.items() if k not in ("selection", "observation")},
                             "selection_outcome": selection.get("outcome"), "identity": selection.get("identity"),
                             "operation": value.get("operation"), "source_identity": identity, "repeated_exact_source": repeated})
            reports.append({"file": str(path), "sha256": base.digest(path), "status": report.get("status", "not_recorded"),
                            "basis": report.get("basis"), "scope": report.get("scope"), "runtime": runtime,
                            "runtime_changes_from_prior": sorted(k for k in set(previous) | set(runtime) if previous.get(k) != runtime.get(k)) if isinstance(runtime, dict) else None,
                            "runtime_comparison_scope": "descriptive cross-revision record; no identical-scope or reuse warrant",
                            "repair": report.get("repair"), "knowledge": knowledge, "knowledge_counts": counts,
                            "residuals": report.get("residuals"), "episodes": rows})
            seen = pending_seen
            episodes_by_status.update(pending_status)
            observations_by_status.update(pending_observations)
            codes.update(pending_codes)
            repeats += pending_repeats
            source_occurrences += pending_occurrences
            knowledge_counts.update({name: value for name, value in counts.items() if value is not None})
        except (OSError, ValueError, TypeError, KeyError, AttributeError) as error:
            unreadable.append({"file": str(path), "code": "progress:inquiry_unavailable", "detail": str(error)})
    return {"status": "recorded" if reports else "unavailable" if unreadable else "no_reports",
            "reports": reports, "unreadable": unreadable, "episodes_by_status": dict(episodes_by_status),
            "observations_by_status": dict(observations_by_status), "observation_codes": dict(codes),
            "refusal_reused_episodes": episodes_by_status["refusal_reused"],
            "knowledge_record_occurrences": dict(knowledge_counts),
            "knowledge_count_scope": "Saved list occurrences, possibly repeated across transcripts; constraints are tool refusals, never facts or semantic eliminations. Absent fields remain null per report.",
            "exact_source_occurrences": source_occurrences, "distinct_exact_sources": len(seen), "repeated_exact_sources": repeats,
            "ordering": "lexical transcript paths, recorded episode order; recurrence counts do not imply progress or correctness"}


def run(out, expected_head, repository=None, owned_run=None):
    base, retained, postfix, helper = bundle.helpers(repository, owned_run)
    expected_head = postfix.source_head(expected_head)
    out = Path(out).resolve()
    if out.is_relative_to(HERE):
        raise ValueError("progress:output_inside_package")
    out.mkdir(parents=True, exist_ok=False)
    report = {"format": "uroboros.inquiry-progress/1", "status": "preflight", "model": base.MODEL,
              "expected_head": expected_head, "order": ORDER, "runs": []}
    try:
        inputs, seed, seed_info = bundle.fixed_inputs(base, helper, out)
        (out / "PLAN.md").write_bytes((HERE / "PLAN.md").read_bytes())
        base.save(out / "inputs.json", inputs)
        base.save(out / "seed.json", seed_info)
        base.save(out / "bindings.json", {"format": "uroboros.inquiry-progress-bindings/1", "package": str(HERE),
                                         "repository": str(helper.ROOT), "owned_run": str(helper.OWNED),
                                         "manifest_sha256": bundle.digest(HERE / "manifest.json")})
        base.preflight(helper, out)
        head = postfix.check_head(base, helper, out, "initial", expected_head)
        initial = snapshot(base, helper, inputs, out, head)
        old = bundle.read(HERE / "provenance/previous-basis.json")
        comparison = compare_original(base, retained, postfix, helper, old, initial)
        comparison["inquiry_policy"] = {"current_declaration": initial["progress"]["inquiry_policy"],
                                        "previous_runtime": bundle.read(HERE / "provenance/previous-inquiry-runtime.json"),
                                        "scope": "expected source/policy revision; no cross-revision observation identity claim"}
        base.save(out / "basis.json", initial)
        base.save(out / "comparison.json", comparison)
        report["comparison"] = comparison
        if comparison["drift"]:
            raise ValueError("progress:original_basis_drift:" + ",".join(comparison["drift"]))
        report["status"] = "running"
        base.save(out / "progress.json", report)
        for index, (task, seeded) in enumerate(ORDER):
            arm = out / f"{index:02d}-{task}-inquiry-2"
            head = postfix.check_head(base, helper, arm, "before", expected_head)
            before = snapshot(base, helper, inputs, out, head)
            base.save(arm / "basis.before.json", before)
            changed = drift(base, initial, before)
            if changed:
                raise ValueError("progress:basis_drift:" + ",".join(changed))
            project = arm / "project"
            options = {**base.OPTIONS, "inquiry_budget": 2, "learning_memory_file": str(seed) if seeded else None}
            argv = [helper.CLI, "--model", base.MODEL, "project", inputs[task]["copy"], "--out", project,
                    "--design-budget", "2", "--ceiling", "2", "--inquiry-budget", "2", "--learning-budget", "0",
                    "--repair-render", "record", "--taste"]
            if seeded:
                argv.extend(["--learning-memory", seed])
            execution = base.process(helper, "progress-" + task, argv, arm / "process", timeout=900)
            if execution["status"] == "exited" and execution["exit_code"] == 0:
                selected = retained.seeded_selection(base, helper, project, inputs[task], options, seed) if seeded else base.selected_delivery(project, inputs[task]["sha256"], options, helper.contract.contract_verdict)
            else:
                selected = {"status": "unavailable", "code": "progress:project_not_successful"}
            entry = {"task": task, "options": options, "seed_sha256": bundle.SEED_SHA if seeded else None,
                     "process": execution, "selection": selected, "wire": base.wire_summary(arm / "process"),
                     "observations": base.observations(helper, project), "inquiry": inquiry_records(base, project)}
            entry["acceptance"] = base.accept(helper, task, selected, arm / "acceptance")
            report["runs"].append(entry)
            base.save(out / "progress.json", report)
            head = postfix.check_head(base, helper, arm, "after", expected_head)
            after = snapshot(base, helper, inputs, out, head)
            base.save(arm / "basis.after.json", after)
            entry["drift"] = drift(base, initial, after)
            base.save(arm / "result.json", entry)
            base.save(out / "progress.json", report)
            if entry["drift"]:
                raise ValueError("progress:basis_drift:" + ",".join(entry["drift"]))
        report["status"] = "completed"
    except BaseException as error:  # noqa: BLE001 -- preserve the receipt on cancellation and unexpected failures
        code = str(error)
        report.update(status="interrupted" if isinstance(error, (KeyboardInterrupt, SystemExit)) else
                      "drifted" if "drift" in code or "changed" in code else "refused",
                      code=code if code.startswith(("progress:", "postfix:", "retained:", "followup:")) else "progress:unavailable",
                      error=type(error).__name__, detail=code)
    base.save(out / "progress.json", report)
    print(json.dumps({"status": report["status"], "code": report.get("code"), "runs": len(report["runs"]),
                      "receipt": str(out / "progress.json")}))
    return 0 if report["status"] == "completed" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--repository", type=Path)
    parser.add_argument("--owned-run", type=Path)
    args = parser.parse_args()
    return run(args.out, args.expected_head, args.repository, args.owned_run)


if __name__ == "__main__":
    raise SystemExit(main())
