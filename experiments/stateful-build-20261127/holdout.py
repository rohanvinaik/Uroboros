"""Compare a frozen final submission to the practice reference on unseen operation histories.

The driver runs this file in a sandbox only after all four levels have passed. Both instances
receive the same legal call sequence. Timestamped and untimestamped cases use fresh receivers.
"""

import hashlib
import importlib.util
import json
import random
import sys
from pathlib import Path


def load_class(module_name, source, name):
    spec = importlib.util.spec_from_file_location(module_name, source)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, name)


def operations(problem, rng, timed):
    backups = []
    stamp = 0
    for _ in range(120):
        stamp += rng.randint(1, 3)
        if timed and rng.randrange(8) == 0:
            backups.append(stamp)
            yield "backup", [stamp]
        elif timed and backups and rng.randrange(7) == 0:
            yield "restore", [stamp, rng.randint(backups[0], stamp - 1)]
        elif problem == "integer_container":
            value = rng.randint(-4, 4)
            if timed:
                yield rng.choice(
                    [
                        ("add_at", [stamp, value]),
                        ("add_at_with_ttl", [stamp, value, rng.randint(1, 18)]),
                        ("delete_at", [stamp, value]),
                        ("get_median_at", [stamp]),
                    ]
                )
            else:
                yield rng.choice(
                    [("add", [value]), ("delete", [value]), ("get_median", [])]
                )
        elif problem == "in_memory_database":
            key = rng.choice(["a", "b", "c"])
            field = rng.choice(["red", "reddish", "blue", "a", "b"])
            value = rng.choice(["v", "w", "V", "0"])
            prefix = rng.choice(["r", "red", "redd", "blue", "z"])
            calls = [
                ("set", [key, field, value]),
                ("get", [key, field]),
                ("delete", [key, field]),
                ("scan", [key]),
                ("scan_by_prefix", [key, prefix]),
            ]
            if timed:
                calls = [(name + "_at", args + [stamp]) for name, args in calls]
                calls.append(
                    ("set_at_with_ttl", [key, field, value, stamp, rng.randint(1, 18)])
                )
            yield rng.choice(calls)
        else:
            raise ValueError(problem)


def audit(problem, workspace, reference, class_name, submitted):
    sys.path.insert(0, str(workspace))
    candidate = load_class("candidate", submitted, class_name)
    target = load_class("reference", reference, class_name)
    report = {
        "seed_start": 1100,
        "seed_count": 32,
        "operations_per_history": 120,
        "histories": 0,
        "checks": 0,
        "mismatches": 0,
        "source_sha256": hashlib.sha256(submitted.read_bytes()).hexdigest(),
        "reference_sha256": hashlib.sha256(reference.read_bytes()).hexdigest(),
    }
    for seed in range(
        report["seed_start"], report["seed_start"] + report["seed_count"]
    ):
        for timed in (False, True):
            actual, expected = candidate(), target()
            report["histories"] += 1
            for index, (method, args) in enumerate(
                operations(problem, random.Random(seed), timed)
            ):
                wanted = getattr(expected, method)(*args)
                try:
                    got = getattr(actual, method)(*args)
                    agrees = type(got) is type(wanted) and got == wanted
                except Exception as failure:  # noqa: BLE001 — a candidate exception is an observed mismatch
                    got = {"error": type(failure).__name__, "message": str(failure)}
                    agrees = False
                report["checks"] += 1
                if not agrees:
                    report["mismatches"] += 1
                    report.setdefault(
                        "first_mismatch",
                        {
                            "seed": seed,
                            "timed": timed,
                            "index": index,
                            "method": method,
                            "args": args,
                            "expected": wanted,
                            "actual": got,
                        },
                    )
    return report


if __name__ == "__main__":
    pid, ws, ref, cls, source = sys.argv[1:]
    print(json.dumps(audit(pid, Path(ws), Path(ref), cls, Path(source))))
