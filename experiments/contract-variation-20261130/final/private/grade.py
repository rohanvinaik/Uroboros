"""Independent observation of counter state across a roll change."""

import hashlib
import json
from pathlib import Path
import runpy
import sys


def outcome(call):
    try:
        value = call()
    except Exception as error:
        return {"raises": type(error).__name__}
    return {"return": value, "type": type(value).__name__}


def history(cls, reset):
    counter = cls()
    other = cls()
    return [
        ("initial", outcome(counter.total), 0),
        ("empty roll return", outcome(counter.switch_roll), 0),
        ("empty roll effect", outcome(counter.total), 0),
        ("first print return", outcome(counter.printed), None),
        ("second print return", outcome(counter.printed), None),
        ("count across prints", outcome(counter.total), 2),
        ("off-selector receiver", outcome(other.total), 0),
        ("nonempty roll return", outcome(counter.switch_roll), 2),
        ("first nonempty roll effect", outcome(counter.total), 0 if reset else 2),
        ("print on next roll return", outcome(counter.printed), None),
        ("print on next roll count", outcome(counter.total), 1 if reset else 3),
        ("second nonempty roll return", outcome(counter.switch_roll), 1 if reset else 3),
        ("second nonempty roll effect", outcome(counter.total), 0 if reset else 3),
        ("read remains stable", outcome(counter.total), 0 if reset else 3),
    ]


def score(cell, path):
    assert cell in ("h", "i")
    source = Path(path)
    checks = []
    for check, actual, value in history(runpy.run_path(str(source))["PrintRollCounter"], cell == "h"):
        expected = {"return": value, "type": type(value).__name__}
        checks.append({"check": check, "observed": actual, "expected": expected, "passed": actual == expected})
    return {"cell": cell, "selected_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "checks": checks, "passed": all(row["passed"] for row in checks)}


if __name__ == "__main__":
    print(json.dumps(score(*sys.argv[1:])))
