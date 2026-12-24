"""Index recorded writer attempts without executing candidates or calling a model.

Member paths are relative to one named bundle with an exact byte digest. An
obligation ID is local to a task and level. Source and measurement are separate:
the same selected source can have several measured attempts. Request spans use
Unicode character offsets in the decoded message content, with an exclusive end.
Quoted obligation IDs are literal occurrences in that span. A writer can see
part of an observation without its ID, or see an ID without the full observation.
"""

import argparse
import ast
import hashlib
import json
import tarfile
from pathlib import Path


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _methods(source):
    declarations = [
        node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)
    ]
    if len(declarations) != 1:
        raise ValueError("Expected one supplied implementation class.")
    return {
        m.name: ast.dump(m)
        for m in declarations[0].body
        if isinstance(m, ast.FunctionDef)
    }


def _method_changes(before, after):
    old, new = _methods(before), _methods(after)
    return {
        "added": sorted(new.keys() - old.keys()),
        "removed": sorted(old.keys() - new.keys()),
        "changed": sorted(
            name for name in old.keys() & new.keys() if old[name] != new[name]
        ),
    }


def _request(files, member, source, class_name, obligations, construction=None):
    data = files[member]
    payload = json.loads(data)
    messages = payload["messages"]
    result = {
        "member": member,
        "sha256": _digest(data),
        "num_predict": payload.get("options", {}).get(
            "num_predict", payload.get("max_tokens")
        ),
        "feedback": {"standing": "unlocated"},
    }
    budget = member.removesuffix("request.json") + "budget.json"
    if budget in files:
        result["budget"] = {"member": budget, "sha256": _digest(files[budget])}
    # Match the *actual* request against the archived editable source. Never
    # reconstruct feedback from a decision or from today's prompt renderer.
    start = "Current editable module:\n" + source + "\n\n"
    end = "\nSubmit methods for " + class_name + "."
    if construction:
        if construction["source_sha256"] != _digest(source.encode()):
            raise ValueError(f"Construction and selected source disagree at {member}")
        end = f"\nSubmit the body for {class_name}.{construction['method']}."
    for i, message in enumerate(messages):
        content = message["content"]
        if (
            message["role"] != "user"
            or content.count(start) != 1
            or not content.endswith(end)
        ):
            continue
        begin = content.index(start) + len(start)
        stop = len(content) - len(end)
        if begin > stop:
            continue
        text = content[begin:stop]
        result["feedback"] = {
            "standing": "located",
            "pointer": f"/messages/{i}/content",
            "start": begin,
            "end": stop,
            "text_sha256": _digest(text.encode()),
            "quoted_obligation_ids": sorted(
                key for key in obligations if json.dumps(key) in text
            ),
        }
        break
    return result


def _measurement(files, member, catalog):
    evidence = json.loads(files[member])
    statuses = {}
    for row in evidence["rows"]:
        statuses.setdefault(row["status"], []).append(row["id"])
    catalog[member] = {
        "code": evidence["code"],
        "ids_by_status": statuses,
        "test_inventory": evidence.get("test_inventory"),
    }
    return member


def _comparison(before, after, observer, drift):
    if after is None:
        return {"standing": "unmeasured", "reason": "no_candidate_observation"}
    if any(m["code"] != "interface:observed" for m in (before, after)):
        return {"standing": "unknown", "reason": "observation_fault"}
    inventories = [m["test_inventory"] for m in (before, after)]
    observed_ids = [
        sorted(
            i
            for group in m["ids_by_status"].values()
            for i in group
            if i.startswith("test:")
        )
        for m in (before, after)
    ]
    if observed_ids[0] != observed_ids[1] or (
        None not in inventories and sorted(inventories[0]) != sorted(inventories[1])
    ):
        return {"standing": "incomparable", "reason": "test_id_inventory_changed"}
    if None in inventories or not observer or drift is not False:
        return {"standing": "unknown", "reason": "stable_measurement_basis_unverified"}
    a, b = before["ids_by_status"], after["ids_by_status"]
    return {
        "standing": "comparable",
        "reason": "same_recorded_test_inventory_and_observer",
        "contradicted_to_passed": sorted(
            set(a.get("contradicted", [])) & set(b.get("passed", []))
        ),
        "passed_to_contradicted": sorted(
            set(a.get("passed", [])) & set(b.get("contradicted", []))
        ),
    }


def _level(files, task, episode):
    number_in_campaign = episode["level"]
    folder = f"{task['task']}/L{number_in_campaign}/build"
    drift = episode.get("implementation_changed_during_build")
    build = json.loads(files[folder + "/build.json"])
    observer = build.get("observer_sha256")
    brief_path = folder + "/brief.json"
    contract_path = folder + "/receiver_contract.json"
    brief = json.loads(files[brief_path])
    source = brief["interface"]["starter"]
    class_name = json.loads(files[contract_path])["interface"]["class_name"]
    measurements = {}
    before = {
        "member": brief_path,
        "pointer": "/interface/starter",
        "sha256": _digest(source.encode()),
        "observations": _measurement(
            files, folder + "/baseline/observations.json", measurements
        ),
    }
    attempts = []
    for number, entry in enumerate(build["attempts"], 1):
        path = f"{folder}/attempt_{number:02}"
        decision_path = path + "/decision.json"
        decision = json.loads(files[decision_path])
        if (
            decision != entry
            or entry["number"] != number
            or entry["baseline"] != before["sha256"]
        ):
            raise ValueError(f"Decision and selected source disagree at {path}")
        obligations = {
            key
            for m in measurements.values()
            for ids in m["ids_by_status"].values()
            for key in ids
        }
        request = _request(
            files,
            path + "/request.json",
            source,
            class_name,
            obligations,
            entry.get("construction"),
        )
        if attempts:
            attempts[-1]["successor_request"] = {
                "standing": "recorded",
                "number": number,
                **request,
            }
        reply = path + "/reply.txt"
        candidate = None
        proposed_source = None
        methods = None
        measurement = None
        if "candidate" in entry:
            member = f"{path}/candidate/{brief['path']}"
            proposed_source = files[member].decode()
            if _digest(files[member]) != entry["candidate"]:
                raise ValueError(f"Candidate digest disagrees at {member}")
            methods = _method_changes(source, proposed_source)
            measurement = _measurement(
                files, path + "/candidate/observations.json", measurements
            )
            candidate = {
                "member": member,
                "sha256": entry["candidate"],
                "observations": measurement,
            }

        selection = entry.get("selected")
        if candidate is None:
            if selection is True:
                raise ValueError(f"Selected absent candidate at {path}")
            disposition = "no_candidate"
        elif selection is False:
            disposition = "rolled_back"
        elif selection is True:
            disposition = (
                "retained_same_source"
                if before["sha256"] == candidate["sha256"]
                else "retained_changed_source"
            )
        else:
            raise ValueError(f"Missing selection for measured candidate at {path}")
        selected = candidate if selection is True else before
        attempts.append(
            {
                "number": number,
                "baseline": before,
                "request": request,
                "reply": {
                    "standing": "recorded",
                    "member": reply,
                    "sha256": _digest(files[reply]),
                }
                if reply in files
                else {"standing": "not_archived"},
                "candidate": candidate,
                "methods_in_decision": entry.get("methods"),
                "method_definition_changes": methods,
                "measurement": {
                    "standing": "observer_receipt",
                    "member": measurement,
                    "code": measurements[measurement]["code"],
                }
                if measurement
                else {"standing": "no_candidate_observation"},
                "decision": {
                    "member": decision_path,
                    "done_reason": entry.get("telemetry", {}).get("done_reason"),
                    "output_tokens": entry.get("telemetry", {}).get("output_tokens"),
                    **{
                        k: entry[k]
                        for k in (
                            "code",
                            "detail",
                            "reason",
                            "next_action",
                            "construction",
                            "selected",
                            "repeated",
                            "gained",
                            "lost",
                        )
                        if k in entry
                    },
                },
                "comparison": _comparison(
                    measurements[before["observations"]],
                    measurements.get(measurement),
                    observer,
                    drift,
                ),
                "disposition": disposition,
                "selected_after": selected,
                "successor_request": {"standing": "no_successor_in_build"},
            }
        )
        if selection is True:
            assert candidate is not None and proposed_source is not None
            before, source = candidate, proposed_source
    if "selected_sha256" in build and before["sha256"] != build["selected_sha256"]:
        raise ValueError(f"Final selection disagrees with build receipt at {folder}")
    grade = folder.removesuffix("/build") + "/submission.json"
    replay_member = f"{task['task']}/replay/receipt.json"
    replay = json.loads(files[replay_member]) if replay_member in files else {}
    holdout = None
    if (
        "holdout" in replay
        and build.get("selected_sha256") == replay.get("source_sha256")
        and number_in_campaign == task.get("passed_levels")
    ):
        holdout = {
            "member": replay_member,
            "pointer": "/holdout",
            "source_sha256": replay["source_sha256"],
        }
    return {
        "task": folder.split("/")[0],
        "level": int(folder.split("/")[1][1:]),
        "build": folder + "/build.json",
        "contract": contract_path,
        "implementation_changed_during_build": drift,
        "observer_sha256": observer,
        "grade": grade if grade in files else None,
        "fresh_replay": next(
            (
                {
                    "member": replay_member,
                    "pointer": f"/levels/{i}",
                    "source_sha256": replay["source_sha256"],
                }
                for i, level in enumerate(replay.get("levels", []))
                if level["level"] == number_in_campaign
            ),
            None,
        ),
        "holdout": holdout,
        "measurements": measurements,
        "attempts": attempts,
    }


def index_bundle(path):
    with tarfile.open(path, "r:gz") as archive:
        files = {}
        for info in archive:
            if info.isfile():
                if info.name in files:
                    raise ValueError(f"Duplicate archive member {info.name}")
                stream = archive.extractfile(info)
                assert stream is not None
                files[info.name] = stream.read()
    campaign = json.loads(files["campaign.json"])
    return {
        "bundle": str(path),
        "bundle_sha256": _digest(path.read_bytes()),
        "levels": [
            _level(files, task, episode)
            for task in campaign
            for episode in task["levels"]
        ],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path, nargs="+")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    text = json.dumps(
        {
            "format": "writer-experience-v1",
            "bundles": [index_bundle(p) for p in args.archives],
        },
        indent=2,
    )
    if args.out:
        args.out.write_text(text + "\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
