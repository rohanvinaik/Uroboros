"""Score exact selected gauge behavior across independent public calls."""

import hashlib
import json
from pathlib import Path
import runpy
import sys


def observed(call, *args):
    try:
        result = call(*args)
    except Exception as error:
        return {"raises": type(error).__name__}
    return {"return": result, "type": type(result).__name__}


def history(cls, copy):
    notebook, other = cls(), cls()
    return [
        ("initial shown", observed(notebook.shown), 5),
        ("initial saved", observed(notebook.saved), 2),
        ("first dial return", observed(notebook.dial, 11), None),
        ("first dial effect", observed(notebook.shown), 11),
        ("dial leaves saved slot", observed(notebook.saved), 2),
        ("first read card return", observed(notebook.read_card), 11),
        ("first read card saved effect", observed(notebook.saved), 11 if copy else 2),
        ("read card leaves shown slot", observed(notebook.shown), 11),
        ("second dial return", observed(notebook.dial, -3), None),
        ("second dial shown effect", observed(notebook.shown), -3),
        ("second dial leaves saved slot", observed(notebook.saved), 11 if copy else 2),
        ("second read card return", observed(notebook.read_card), -3),
        ("second read card saved effect", observed(notebook.saved), -3 if copy else 2),
        ("second read card shown slot", observed(notebook.shown), -3),
        ("saved remains stable across reads", observed(notebook.saved), -3 if copy else 2),
        ("other notebook shown", observed(other.shown), 5),
        ("other notebook saved", observed(other.saved), 2),
    ]


def score(cell, path):
    source = Path(path)
    assert cell in ("j", "k")
    checks = []
    for check, actual, value in history(runpy.run_path(str(source))["GaugeNotebook"], cell == "j"):
        expected = {"return": value, "type": type(value).__name__}
        checks.append({"check": check, "observed": actual, "expected": expected, "passed": actual == expected})
    return {"cell": cell, "selected_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "checks": checks, "passed": all(row["passed"] for row in checks)}


if __name__ == "__main__":
    print(json.dumps(score(*sys.argv[1:])))
