"""Score selected sources against a sealed independent public call history."""

import hashlib
import json
from pathlib import Path
import runpy
import sys


def observe(call, *args):
    try:
        value = call(*args)
    except Exception as error:
        return {"raises": type(error).__name__}
    return {"return": value, "type": type(value).__name__}


def history(receiver, keep_previous):
    panel = receiver()
    other = receiver()
    expected = {
        "first duplicate effect": "vermilion" if keep_previous else "ochre",
        "second duplicate effect": "vermilion" if keep_previous else "",
        "read stability": "vermilion" if keep_previous else "",
    }
    return [
        ("empty receiver", observe(panel.color, "south"), None),
        ("first mark", observe(panel.mark, "south", "vermilion"), True),
        ("second plate", observe(panel.mark, "north", "jade"), True),
        ("first duplicate return", observe(panel.mark, "south", "ochre"), False),
        ("first duplicate effect", observe(panel.color, "south"), expected["first duplicate effect"]),
        ("other plate unchanged", observe(panel.color, "north"), "jade"),
        ("other proof unchanged", observe(other.color, "south"), None),
        ("second duplicate return", observe(panel.mark, "south", ""), False),
        ("second duplicate effect", observe(panel.color, "south"), expected["second duplicate effect"]),
        ("read stability", observe(panel.color, "south"), expected["read stability"]),
        ("empty plate name", observe(panel.mark, "", "jade"), True),
        ("empty plate name stored", observe(panel.color, ""), "jade"),
    ]


def score(cell, path):
    assert cell in ("f", "g")
    source = Path(path)
    rows = history(runpy.run_path(str(source))["EnamelProof"], cell == "f")
    checks = []
    for check, observed, value in rows:
        expected = {"return": value, "type": type(value).__name__}
        checks.append({"check": check, "observed": observed, "expected": expected,
                       "passed": observed == expected})
    return {"cell": cell, "selected_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
            "checks": checks, "passed": all(check["passed"] for check in checks)}


if __name__ == "__main__":
    print(json.dumps(score(*sys.argv[1:])))
