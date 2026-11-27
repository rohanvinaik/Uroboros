"""Replay the frozen Integer Container L4 CLI through the fifth writer reply.

The archive is read by exact member name. A later writer request is recorded
and refused locally. No later reply, answer, source, or grade is supplied.
"""

import argparse
import json
import tarfile
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch

from replay_build import fingerprint, load, relocated

from uroboros.harness import contract, model

FROZEN = Path(__file__).parent / "results" / "frozen" / "live-evidence.tar.gz"
LEVEL = "integer_container/L4"
CUTOFF = 5
CONTRAST_FIELDS = ("code", "baseline", "candidate", "selected", "gained", "lost")


def member(archive, name):
    with archive.extractfile(f"{LEVEL}/{name}") as archived:
        return archived.read()


def checked_write(path, text, expected):
    data = text.encode()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Frozen input digest mismatch: {path.name}")
    path.write_bytes(data)
    return str(path)


def build_command(archive, out, interpreter):
    entry = json.loads(member(archive, "input.json"))
    brief = json.loads(member(archive, "build/brief.json"))
    frame = brief["interface"]
    if entry["level"] != 4 or entry["methods"] != frame["methods"]:
        raise ValueError("Frozen archive does not describe the L4 receiver.")
    tests = [f"level_{n}_tests.py" for n in range(1, 5)]
    if set(tests) != frame["tests"].keys():
        raise ValueError("Expected exactly four unlocked test modules.")
    interface = f"{frame['module']}.py"
    command = [
        "--model",
        "qwen3.5-4b",
        "build",
        checked_write(out / "brief.txt", brief["prose"], entry["brief_sha256"]),
        "--path",
        brief["path"],
        "--interface",
        checked_write(out / interface, frame["source"], entry["interface_sha256"]),
        "--starter",
        checked_write(out / brief["path"], frame["starter"], entry["starter_sha256"]),
        "--out",
        str(out / "build"),
        "--interface-attempts",
        "8",
        "--behavior-python",
        str(interpreter),
    ]
    for method in frame["methods"]:
        command += ["--method", method]
    for name in tests:
        path = checked_write(
            out / name, frame["tests"][name], entry["locked_files"][f"tests/{name}"]
        )
        command += ["--behavior-test", path]
    previous = entry["command"]
    return command, brief, Path(previous[previous.index("--out") + 1])


def replay(archive, out, interpreter):
    command, brief, original_dir = build_command(archive, out, interpreter)
    build_dir = out / "build"
    calls = []
    recorded = []

    def chat(endpoint, request, timeout_s, api):
        number = len(calls) + 1
        actual = relocated(request, build_dir)
        call = {"call": number, "request_sha256": fingerprint(actual)}
        calls.append(call)
        if number > CUTOFF:
            call["standing"] = "no_reply_after_cutoff"
            raise model.TransportError(
                "Replay cutoff reached. No later reply supplied."
            )
        attempt = f"build/attempt_{number:02d}"
        expected = relocated(
            json.loads(member(archive, f"{attempt}/request.json")), original_dir
        )
        call["changed_fields"] = sorted(
            key
            for key in expected.keys() | actual.keys()
            if actual.get(key) != expected.get(key)
        )
        call["archived_request_sha256"] = fingerprint(expected)
        if any(actual.get(key) != expected.get(key) for key in ("model", "format")):
            call["standing"] = "incompatible_archived_reply"
            raise model.TransportError(
                "Replay request changed the model or reply schema."
            )
        decision = json.loads(member(archive, f"{attempt}/decision.json"))
        reply = member(archive, f"{attempt}/reply.txt")
        recorded.append(decision)
        call.update(standing="archived_reply", reply_sha256=sha256(reply).hexdigest())
        return reply.decode(), decision["telemetry"]

    with patch.object(model, "chat", chat):
        cli_exit = contract.main(command)
    build = load(build_dir / "build.json")
    attempts = build.get("attempts", [])
    comparisons = [
        {
            "attempt": observed["number"],
            "matches_archived_comparison": all(
                observed.get(field) == historical.get(field)
                for field in CONTRAST_FIELDS
            ),
        }
        for observed, historical in zip(attempts, recorded)
    ]
    mixed = attempts[CUTOFF - 1] if len(attempts) >= CUTOFF else {}
    reproduced = (
        len(comparisons) == CUTOFF
        and all(item["matches_archived_comparison"] for item in comparisons)
        and mixed.get("selected") is False
        and bool(mixed.get("gained"))
        and bool(mixed.get("lost"))
    )
    accepted = [row for row in attempts if row.get("selected")]
    if build.get("selected"):
        selection = Path(build["selected"])
    elif accepted:
        selection = Path(accepted[-1]["directory"]) / "candidate" / brief["path"]
    else:
        selection = build_dir / "baseline" / brief["path"]
    observation_path = selection.parent / "observations.json"
    observations = load(observation_path) if observation_path.is_file() else None
    if not reproduced:
        standing = "historical_cutoff_not_reproduced"
    elif any(call["standing"] == "no_reply_after_cutoff" for call in calls):
        standing = "unresolved_additional_writer_reply"
    else:
        standing = "production_outcome_after_cutoff"
    return {
        "standing": standing,
        "cli_exit": cli_exit,
        "cli_args": command,
        "build_record": str(build_dir / "build.json"),
        "build_outcome": build["outcome"],
        "build_residuals": build["residuals"],
        "network_inference_calls": 0,
        "replayed_reply_count": len(recorded),
        "writer_requests": calls,
        "attempt_comparisons": comparisons,
        "mixed_rejection": mixed,
        "recorded_mixed_next_action": recorded[-1].get("next_action")
        if reproduced
        else None,
        "selection": {
            "source": str(selection) if selection.is_file() else None,
            "sha256": sha256(selection.read_bytes()).hexdigest()
            if selection.is_file()
            else None,
            "observations": str(observation_path) if observations is not None else None,
            "counts_by_status": Counter(row["status"] for row in observations["rows"])
            if observations is not None
            else None,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, default=FROZEN)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--behavior-python", type=Path, required=True)
    args = parser.parse_args()
    interpreter = args.behavior_python.absolute()
    if not interpreter.is_file():
        parser.error("--behavior-python must name the practice Python executable")
    out = args.out.resolve()
    out.mkdir(parents=True, exist_ok=False)
    with tarfile.open(args.archive) as archive:
        report = replay(archive, out, interpreter)
    report["archive"] = str(args.archive.resolve())
    report["archive_sha256"] = sha256(args.archive.read_bytes()).hexdigest()
    receipt = out / "transition.json"
    receipt.write_text(json.dumps(report, indent=2) + "\n")
    print(f"{report['standing']} {receipt}")
    return int(report["standing"] == "historical_cutoff_not_reproduced")


if __name__ == "__main__":
    raise SystemExit(main())
