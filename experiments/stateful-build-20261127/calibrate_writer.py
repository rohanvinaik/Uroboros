"""Rebuild the open-class reservations, or replay only the budget on a held-out archive."""

import argparse
import hashlib
import json
import pprint
import tarfile
from collections import Counter
from pathlib import Path

from uroboros.harness import contract, interface_budget, receiver_specification


def digest(data):
    return hashlib.sha256(data).hexdigest()


def calls(path):
    with tarfile.open(path) as archive:
        files = {}
        for member in archive:
            if member.isfile():
                stream = archive.extractfile(member)
                assert stream is not None
                files[member.name] = stream.read()
    for sitting in json.loads(files["campaign.json"]):
        for episode in sitting["levels"]:
            root = f"{sitting['task']}/L{episode['level']}"
            folder = root + "/build"
            spec = json.loads(files[folder + "/brief.json"])
            build = json.loads(files[folder + "/build.json"])
            basis = json.loads(files[folder + "/receiver_contract.json"])
            score = interface_budget.score(spec, basis["interface"], basis["semantics"])
            sigma = receiver_specification.measure(basis["semantics"]["histories"])
            grade_bytes = files.get(root + "/submission.json")
            grade = json.loads(grade_bytes) if grade_bytes else {}
            graded = (
                episode.get("implementation_changed_during_build") is False
                and grade.get("levels") == episode.get("tests")
                and bool(grade.get("levels"))
                and all(row["passed"] == row["total"] > 0 for row in grade["levels"])
                and grade["passed"] == grade["total"] > 0
                and build["outcome"] == "checked_histories"
            )
            prior_cap, prior_telemetry = None, None
            for idx, entry in enumerate(build["attempts"], 1):
                folder_i = f"{folder}/attempt_{idx:02d}"
                request_bytes = files[folder_i + "/request.json"]
                request = json.loads(request_bytes)
                decision_bytes = files[folder_i + "/decision.json"]
                if json.loads(decision_bytes) != entry:
                    raise ValueError(f"Attempt receipt mismatch at {folder_i}")
                telemetry = entry.get("telemetry", {})
                if (
                    "format" in request
                    or "response_format" in request
                    or telemetry.get("api") != "ollama"
                ):
                    raise ValueError("Expected archived free-text Ollama reply form.")
                candidate = files.get(folder_i + "/candidate/" + spec["path"])
                accepted = (
                    graded
                    and entry.get("selected") is True
                    and idx == len(build["attempts"])
                    and candidate is not None
                    and digest(candidate)
                    == entry.get("candidate")
                    == episode.get("selected_sha256")
                    == build.get("selected_sha256")
                )
                stop = telemetry.get("done_reason")
                stance = (
                    "length"
                    if stop == "length"
                    else "passed"
                    if accepted and stop == "stop"
                    else "unknown"
                )
                observation = files.get(folder_i + "/candidate/observations.json")
                contradicted = False
                if (
                    observation
                    and candidate is not None
                    and digest(candidate) == entry.get("candidate")
                    and episode.get("implementation_changed_during_build") is False
                    and entry["code"] == "interface:observed"
                ):
                    checked = receiver_specification.measure(
                        basis["semantics"]["histories"],
                        json.loads(observation),
                        source_sha256=entry["candidate"],
                    )
                    contradicted = checked["observation_counts"]["contradicted"] > 0
                options = request["options"]
                row = {
                    "standing": stance,
                    "score": score["score"],
                    "thinking": request["think"],
                    "prompt_chars": sum(len(m["content"]) for m in request["messages"]),
                    "prompt_tokens": telemetry.get("prompt_tokens"),
                    "output_tokens": telemetry.get("output_tokens"),
                    "num_predict": options["num_predict"],
                    "num_ctx": options["num_ctx"],
                    "basis_sha256": score["basis_sha256"],
                    "request_sha256": digest(request_bytes),
                    "reply_sha256": digest(files[folder_i + "/reply.txt"])
                    if folder_i + "/reply.txt" in files
                    else None,
                    "decision_sha256": digest(decision_bytes),
                    "candidate_sha256": entry.get("candidate"),
                    "grade_sha256": digest(grade_bytes)
                    if accepted and grade_bytes
                    else None,
                    "observation_sha256": digest(observation) if observation else None,
                    "sigma_reference": sigma["full"]["sigma"]
                    if sigma["full"]["standing"] == "exact"
                    else None,
                    "sigma_regime": sigma["policy"],
                    "sigma_basis_sha256": sigma["basis_sha256"],
                    "routing_evidence": (
                        "independent_grade"
                        if stance == "passed"
                        else "observed_history_contradiction"
                        if contradicted and stance != "length"
                        else "no_vote"
                    ),
                }
                yield request, row, (spec, basis, prior_cap, prior_telemetry)
                prior_cap = options["num_predict"] if stance == "length" else None
                prior_telemetry = telemetry if stance == "length" else None


def harvest(archives):
    models, counts, votes, inputs = {}, Counter(), Counter(), []
    regime = None
    for path in sorted(archives):
        source = digest(path.read_bytes())
        if source in inputs:
            continue
        inputs.append(source)
        for request, row, _ in calls(path):
            if regime is not None and row["sigma_regime"] != regime:
                raise ValueError("Cannot merge receiver σ regimes.")
            regime = row["sigma_regime"]
            counts[row["standing"]] += 1
            votes[row["routing_evidence"]] += 1
            if row["routing_evidence"] != "no_vote":
                models.setdefault(request["model"], {}).setdefault(
                    interface_budget.OPEN_CLASS, []
                ).append({**row, "correct": row["standing"] == "passed"})
    return {
        "basis": interface_budget.BASIS,
        "sigma_regime": regime,
        "api": "ollama",
        "archive_sha256": inputs,
        "counts": dict(counts),
        "route_evidence_counts": dict(votes),
        "models": models,
    }


def replay(path):
    key = "qwen3.5-4b"
    rows = []
    for request, measurement, (spec, basis, previous, previous_telemetry) in calls(
        path
    ):
        if request["model"] != contract.MODELS[key]["name"]:
            raise ValueError("Unexpected model for the held-out replay.")
        planned = interface_budget.plan(
            key,
            contract.MODELS[key],
            spec,
            basis["interface"],
            basis["semantics"],
            request["messages"],
            thinking=measurement["thinking"],
            previous_limit=previous,
            previous_telemetry=previous_telemetry,
        )
        rows.append(
            {
                "request_sha256": measurement["request_sha256"],
                "archived": measurement,
                "counterfactual_budget": planned,
            }
        )
    return {
        "standing": "archived_messages_budget_only",
        "archive_sha256": digest(path.read_bytes()),
        "calls": rows,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    group = parser.add_mutually_exclusive_group()
    group.add_argument(
        "--write",
        action="store_true",
        help="Regenerate the private package measurement table.",
    )
    group.add_argument(
        "--replay",
        action="store_true",
        help="Calculate budgets on a held-out archive without inference.",
    )
    args = parser.parse_args()
    if args.replay:
        print(json.dumps([replay(path) for path in args.archives], indent=2))
        return
    data = harvest(args.archives)
    if args.write:
        path = Path(interface_budget.__file__).with_name("_interface_calibration.py")
        path.write_text(
            '"""Generated by the stateful build calibration experiment; source bytes are never included."""\n\n'
            + "DATA: dict = "
            + pprint.pformat(data, sort_dicts=False, width=120)
            + "\n"
        )
    print(
        json.dumps(
            {"counts": data["counts"], "archives": data["archive_sha256"]}, indent=2
        )
    )


if __name__ == "__main__":
    main()
