"""Run bounded project learning from an explicit manifest, without model calls.

``run(manifest, out, *, memory_file=None, budget=2) -> dict`` reads a JSON file
``{units: {label: contract_path}}``. Relative contract paths resolve from the
manifest's directory. It calls learning_questions.project and writes learning.json
and project.json in a new output directory; existing output is never replaced.
Malformed inputs return named residuals before creating output. The result includes
the project evidence and absolute artifact paths. Persisted project evidence refers
to learning.json rather than repeating the ledger inside each function plan.
A ledger is evidence at retained
points, not certification or a universal learned specification.

``main(argv=None) -> int`` accepts MANIFEST --out DIR [--memory FILE] [--budget N].
Exit 0 means the bounded plan is ready; 1 means residuals or an exhausted supplied
family; 2 means malformed/unreadable input or an unavailable output directory.
The public ``uroboros learn`` command delegates here; there is no model option.
CLI stdout is a compact receipt: status, question/rule counts, per-function family,
forced choices and residual-code counts, artifact paths and exit code. Detailed
observations, candidate replies and provenance remain in the written artifacts.
"""

import argparse
import json
from pathlib import Path

from . import learning, learning_questions, repair


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("learning_duplicate_json_key")
        result[key] = value
    return result


def _read(path):
    value = json.loads(path.read_text(), object_pairs_hook=_unique_object)
    repair.candidate_key(value)
    return value


def _refused(code, **details):
    return {"status": "unresolved", "memory": None, "plans": {}, "questions_used": 0,
            "residuals": [{"code": code, **details}], "artifacts": {}, "exit_code": 2}


def _evidence(result):
    evidence = {key: value for key, value in result.items() if key not in {"memory", "plans"}}
    reference = result["artifacts"]["memory"]
    evidence["memory_artifact"] = reference
    evidence["plans"] = {label: {name: {**{key: value for key, value in plan.items() if key != "memory"},
                                           "memory_artifact": reference}
                                for name, plan in plans.items()} for label, plans in result["plans"].items()}
    return evidence


def _residual_counts(residuals):
    counts = {}
    for residual in residuals:
        code = residual["code"] if isinstance(residual, dict) else str(residual)
        counts[code] = counts.get(code, 0) + 1
    return [{"code": code, "count": count} for code, count in sorted(counts.items())]


def _receipt(result):
    return {"status": result["status"], "questions_used": result["questions_used"],
            "rule_count": len(result["memory"]["rules"]) if result["memory"] is not None else None,
            "plans": {label: {name: {"family": plan["family"], "forced_choices": plan["forced_choices"],
                                     "question_count": plan["question_count"], "residuals": _residual_counts(plan["residuals"])}
                               for name, plan in plans.items()} for label, plans in result["plans"].items()},
            "residuals": _residual_counts(result["residuals"]),
            "artifacts": result["artifacts"], "exit_code": result["exit_code"]}


def run(manifest, out, *, memory_file=None, budget=2):
    """Read declared units and persist their bounded learning evidence."""
    if type(budget) is not int or not 0 <= budget <= 8:
        return _refused("learning_budget_invalid")
    try:
        manifest_path, target = Path(manifest), Path(out)
    except TypeError:
        return _refused("learning_path_invalid")
    if target.exists():
        return _refused("learning_out_exists", path=str(target))
    try:
        spec = _read(manifest_path)
    except (OSError, ValueError, RecursionError):
        return _refused("learning_manifest_unreadable")
    if (not isinstance(spec, dict) or set(spec) != {"units"} or not isinstance(spec["units"], dict)
            or not spec["units"] or any(not isinstance(k, str) or not k or not isinstance(v, str) or not v
                                       for k, v in spec["units"].items())):
        return _refused("learning_manifest_invalid")
    units = {}
    for label, source in spec["units"].items():
        try:
            units[label] = _read(manifest_path.parent / source)
        except (OSError, ValueError, RecursionError):
            return _refused("learning_unit_unreadable", unit=label)
    try:
        memory = learning.validate(_read(Path(memory_file))) if memory_file is not None else learning.empty()
    except (OSError, TypeError, ValueError, RecursionError):
        return _refused("learning_memory_invalid")
    result = learning_questions.project(units, memory, budget=budget)
    if result["memory"] is None or not result["plans"]:
        return {**result, "artifacts": {}, "exit_code": 2}
    target = target.resolve()
    result["artifacts"] = {"memory": str(target / "learning.json"), "evidence": str(target / "project.json")}
    result["exit_code"] = 0 if result["status"] == "ready" else 1
    try:
        target.mkdir(parents=True, exist_ok=False)
        (target / "learning.json").write_text(json.dumps(result["memory"], indent=2, ensure_ascii=False) + "\n")
        (target / "project.json").write_text(json.dumps(_evidence(result), indent=2, ensure_ascii=False) + "\n")
    except OSError as error:
        return _refused("learning_output_failed", error=type(error).__name__, path=str(target))
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description="Propagate premise-resolved distinctions across declared units.")
    parser.add_argument("manifest")
    parser.add_argument("--out", required=True)
    parser.add_argument("--memory")
    parser.add_argument("--budget", type=int, default=2, choices=range(9))
    args = parser.parse_args(argv)
    result = run(args.manifest, args.out, memory_file=args.memory, budget=args.budget)
    print(json.dumps(_receipt(result), ensure_ascii=False, indent=2))
    return result["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
