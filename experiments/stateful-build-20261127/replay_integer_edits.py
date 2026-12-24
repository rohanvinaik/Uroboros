"""Measure the frozen A3/A5 delete_at × restore combinations without inference.

Run with the repository interpreter. Pass --behavior-python for the practice
test interpreter on another machine. The JSON receipt is written to stdout.
"""

import argparse
import ast
import hashlib
import json
import tarfile
from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

from uroboros.harness.interface_build import _freeze_observer, _measure

EVIDENCE = Path(__file__).parent / "results/frozen/live-evidence.tar.gz"
BUILD = "integer_container/L4/build/"
METHODS = ("delete_at", "restore")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def method_definitions(source):
    (cls,) = [node for node in ast.parse(source).body if isinstance(node, ast.ClassDef)]
    lines = source.splitlines(keepends=True)
    return {
        node.name: "".join(lines[node.lineno - 1 : node.end_lineno])
        for node in cls.body
        if isinstance(node, ast.FunctionDef)
    }


def measure(archive, root, python):
    def read(name):
        return archive.extractfile(BUILD + name).read()

    spec_bytes = read("brief.json")
    contract_bytes = read("receiver_contract.json")
    spec = json.loads(spec_bytes)
    contract = json.loads(contract_bytes)
    observer, hashes = _freeze_observer(root)
    if hashes != json.loads(read("build.json"))["observer_sha256"]:
        raise ValueError("Installed worker bytes differ from the frozen observer.")

    sources, methods, originals = {}, {}, {}
    for attempt in (3, 5):
        candidate = f"attempt_{attempt:02}/candidate/"
        sources[attempt] = read(candidate + spec["path"]).decode()
        methods[attempt] = method_definitions(sources[attempt])
        originals[attempt] = json.loads(read(candidate + "observations.json"))

    cells = []
    baseline = {row["id"]: row["status"] for row in originals[3]["rows"]}
    for delete, restore in product((3, 5), repeat=2):
        source = sources[3]
        for name, choice in zip(METHODS, (delete, restore), strict=True):
            original = methods[3][name]
            if source.count(original) != 1:
                raise ValueError(f"Ambiguous archived method {name}.")
            source = source.replace(original, methods[choice][name], 1)
        workspace = root / f"delete{delete}-restore{restore}"
        observation = _measure(
            workspace,
            spec,
            contract["interface"],
            contract["semantics"],
            source,
            python,
            observer,
        )
        if observation["code"] != "interface:observed":
            raise ValueError(observation)
        rows = observation["rows"]
        if delete == restore:
            if source != sources[delete]:
                raise ValueError("Other source changed between archived endpoints.")
            recorded = originals[delete]
            if observation["test_inventory"] != recorded["test_inventory"]:
                raise ValueError("Endpoint test inventory changed.")
            for new, old in zip(rows, recorded["rows"], strict=True):
                # Only the traceback's candidate test directory moves on replay.
                old = dict(old)
                if "detail" in old:
                    endpoint = json.loads(read(f"attempt_{delete:02}/decision.json"))[
                        "directory"
                    ]
                    old["detail"] = old["detail"].replace(
                        endpoint + "/candidate/", str(workspace) + "/"
                    )
                if new != old:
                    raise ValueError(f"Original observation differs for {old['id']}.")
        states = {row["id"]: row["status"] for row in rows}
        if states.keys() != baseline.keys() or len(states) != len(rows):
            raise ValueError("Obligation identities differ.")
        if set(states.values()) - {"passed", "contradicted"}:
            raise ValueError("Unexpected unobserved obligation.")
        cells.append(
            {
                "delete_at_from": delete,
                "restore_from": restore,
                "source_sha256": digest(source.encode()),
                "passed": sum(value == "passed" for value in states.values()),
                "gained_vs_attempt_03": sorted(
                    k
                    for k in states
                    if states[k] == "passed" and baseline[k] != "passed"
                ),
                "lost_vs_attempt_03": sorted(
                    k
                    for k in states
                    if states[k] != "passed" and baseline[k] == "passed"
                ),
            }
        )
    return {
        "standing": "retrospective controlled replay on the frozen level-four public obligations",
        "archive_build": BUILD,
        "brief_sha256": digest(spec_bytes),
        "contract_sha256": digest(contract_bytes),
        "observer_sha256": hashes,
        "obligations": len(baseline),
        "original_endpoint_rows_match_after_relocating_tracebacks": True,
        "cells": cells,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--behavior-python", type=Path)
    args = parser.parse_args()
    with tarfile.open(EVIDENCE) as evidence, TemporaryDirectory() as scratch:
        command = json.load(evidence.extractfile("integer_container/L4/input.json"))[
            "command"
        ]
        python = args.behavior_python or command[command.index("--behavior-python") + 1]
        receipt = measure(evidence, Path(scratch).resolve(), python)
    print(json.dumps(receipt, indent=2))
