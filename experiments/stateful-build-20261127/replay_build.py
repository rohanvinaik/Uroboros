"""Replay each archived native build on the current Uroboros tree, with inference disabled.

Each call is matched by order, checked against the exact recorded request, and given the
archived reply and telemetry even on a request difference. Such a replay establishes how
today's verifier treats yesterday's bytes. It cannot predict a reply to a changed request.
"""

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

from run import (
    PROBLEMS,
    all_unlocked_passed,
    digest,
    grade,
    implementation_digest,
    problem_inputs,
    replay,
    save,
    start_workspace,
    validate_locked,
)

from uroboros.harness import build


def load(path):
    return json.loads(path.read_text())


def wire(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def fingerprint(value):
    return hashlib.sha256(wire(value).encode()).hexdigest()


def relocated(payload, folder):
    data = dict(payload)
    data["messages"] = [
        {
            **m,
            "content": m["content"].replace(str(folder.resolve()), "<build-directory>"),
        }
        for m in payload["messages"]
    ]
    return data


def replay_level(old, new, interpreter, attempts):
    old_result = load(old / "build.json")
    original_location = Path(old_result["artifacts"]["build"]).parent
    recorded = sorted(old.glob("attempt_*/request.json"))
    checks = []
    unexpected = []

    def chat(endpoint, request, timeout, api):
        index = len(checks)
        if index >= len(recorded):
            unexpected.append(fingerprint(request))
            raise RuntimeError("No recorded reply exists for this additional call.")
        path = recorded[index]
        previous = load(path)
        actual = relocated(request, new)
        expected = relocated(previous, original_location)
        entry = {
            "call": index + 1,
            "exact": request == previous,
            "after_relocation": actual == expected,
            "actual_request_sha256": fingerprint(request),
            "recorded_request_sha256": fingerprint(previous),
        }
        if actual != expected:
            entry["changed_fields"] = sorted(
                key
                for key in actual.keys() | expected.keys()
                if actual.get(key) != expected.get(key)
            )
            if actual["messages"] != expected["messages"]:
                entry["message_indices"] = [
                    i
                    for i, (a, b) in enumerate(
                        zip(actual["messages"], expected["messages"])
                    )
                    if a != b
                ]
        checks.append(entry)
        return (path.parent / "reply.txt").read_text(), load(
            path.parent / "decision.json"
        )["telemetry"]

    fresh = build.build(
        load(old / "brief.json"),
        new,
        "qwen3.5-4b",
        chat=chat,
        interface_attempts=attempts,
        behavior_python=str(interpreter),
    )
    old_file = old_result.get("selected")
    new_file = fresh.get("selected")
    model_bytes = Path(new_file) if new_file else None
    selected_sha = digest(model_bytes) if model_bytes else None
    old_sha = (
        digest(old / Path(old_file).relative_to(original_location))
        if old_file
        else None
    )
    keys = (
        "number",
        "baseline",
        "candidate",
        "methods",
        "repeated",
        "code",
        "selected",
        "gained",
        "lost",
    )

    def choices(report):
        return [{k: d[k] for k in keys if k in d} for d in report.get("attempts", [])]

    facts = {
        "live_outcome": old_result["outcome"],
        "replay_outcome": fresh["outcome"],
        "live_sha256": old_sha,
        "replay_sha256": selected_sha,
        "same_selection": old_sha == selected_sha,
        "same_decisions": choices(old_result) == choices(fresh),
        "requests": checks,
        "same_outcome": fresh["outcome"] == old_result["outcome"],
        "same_residual_codes": [r["code"] for r in old_result.get("residuals", [])]
        == [r["code"] for r in fresh.get("residuals", [])],
        "unused_recorded_replies": len(recorded) - len(checks),
        "additional_requests": unexpected,
    }
    old_contract = old / "receiver_contract.json"
    new_contract = new / "receiver_contract.json"
    if old_contract.exists() and new_contract.exists():
        facts["same_receiver_contract"] = load(old_contract) == load(new_contract)
    if not model_bytes:
        facts["residuals"] = fresh["residuals"]
    return facts, model_bytes


def input_provenance(brief, problem, level, previous_source, examples_text):
    prose, methods = problem_inputs(problem, level, examples_text)
    expected_tests = {
        f"level_{n}_tests.py": problem.level_tests(n).read_text()
        for n in range(1, level + 1)
    }
    interface = problem.root / "files" / problem.meta["interface_file"]
    expected = {
        "path": problem.meta["impl_file"],
        "prose": prose,
        "interface": {
            "module": interface.stem,
            "source": interface.read_text(),
            "starter": previous_source.read_text(),
            "tests": expected_tests,
            "methods": methods,
        },
    }
    return {
        "matches_complete_public_input": brief == expected,
        "unlocked_test_files": list(expected_tests),
        "starter_sha256": digest(previous_source),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("practice", "campaign", "out"):
        parser.add_argument("--" + arg, required=True, type=Path)
    parser.add_argument("--task", choices=PROBLEMS, action="append")
    parser.add_argument(
        "--changed-policy",
        action="store_true",
        help="Compare archived replies under an updated production policy.",
    )
    args = parser.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    practice = args.practice.resolve()
    sys.path.insert(0, str(practice))
    from app import workspace
    from app.problems import load as problem_by_id
    from tools.blind_kit import examples_text

    report = {
        "implementation_sha256": implementation_digest(),
        "standing": "changed_policy_recorded_replies"
        if args.changed_policy
        else "recorded_replies",
        "source_campaign": str(args.campaign.resolve()),
        "tasks": {},
    }
    for task in args.task or PROBLEMS:
        src = args.campaign.resolve() / task
        original = load(src / "result.json")
        problem = problem_by_id(task)
        folder = out / task
        ws = start_workspace(workspace, problem, folder)
        report["tasks"][task] = []
        previous_selection = None
        for live in original["levels"]:
            n = live["level"]
            episode = src / f"L{n}"
            command = load(episode / "input.json")["command"]
            count = int(command[command.index("--interface-attempts") + 1])
            facts, source = replay_level(
                episode / "build",
                folder / f"L{n}",
                practice / ".venv/bin/python",
                count,
            )
            brief = load(episode / "build" / "brief.json")
            previous = (
                previous_selection or problem.root / "files" / problem.meta["impl_file"]
            )
            facts["input_provenance"] = input_provenance(
                brief, problem, n, previous, examples_text
            )
            facts["starter_matches_progression"] = (
                brief["interface"]["starter"] == previous.read_text()
            )
            facts["level"] = n
            report["tasks"][task].append(facts)
            if source is None:
                save(out / "replay.json", report)
                break
            validate_locked(problem, ws, n)
            shutil.copyfile(source, ws / problem.meta["impl_file"])
            receipt = grade(practice, problem, folder)
            save(folder / f"grade_{n}.json", receipt)
            validate_locked(problem, ws, receipt["opened_level"] or n)
            facts["external_score"] = receipt["score"]
            previous_selection = source
            facts["external_tests"] = receipt["levels"]
            facts["same_grade"] = (
                receipt["levels"] == live["tests"] if "tests" in live else None
            )
            if "tests" not in live:
                facts["grade_comparison"] = "original_build_produced_no_submission"
            if (
                args.changed_policy
                and all_unlocked_passed(receipt, n)
                and n == problem.level_count
            ):
                facts["verification"] = replay(
                    practice,
                    workspace,
                    problem,
                    folder / "fresh_verification",
                    source,
                    n,
                )
            save(out / "replay.json", report)
            print(
                task,
                n,
                facts["replay_outcome"],
                facts["same_selection"],
                receipt["score"],
                flush=True,
            )
            if not all_unlocked_passed(receipt, n):
                break
    report["implementation_drift_during_replay"] = (
        implementation_digest() != report["implementation_sha256"]
    )
    save(out / "replay.json", report)
    if args.changed_policy:
        return int(
            report["implementation_drift_during_replay"]
            or any(
                r["additional_requests"]
                or not r["input_provenance"]["matches_complete_public_input"]
                for levels in report["tasks"].values()
                for r in levels
            )
        )
    return int(
        report["implementation_drift_during_replay"]
        or any(
            not r["input_provenance"]["matches_complete_public_input"]
            or not r.get("same_receiver_contract", False)
            or not r["same_selection"]
            or not r.get("same_grade", r["live_sha256"] is None)
            or not r["same_decisions"]
            or not r["same_outcome"]
            or not r["same_residual_codes"]
            or r["additional_requests"]
            or r["unused_recorded_replies"]
            or any(not c["after_relocation"] for c in r["requests"])
            for levels in report["tasks"].values()
            for r in levels
        )
    )


if __name__ == "__main__":
    sys.exit(main())
