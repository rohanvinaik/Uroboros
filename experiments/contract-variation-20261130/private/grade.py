"""Score one exact selected source under the previously sealed criteria."""

import hashlib
import json
from pathlib import Path
import runpy
import sys


def observed(call, *args):
    try:
        value = call(*args)
    except Exception as error:
        return {"raises": type(error).__name__}
    return {"return": value, "type": type(value).__name__}


def duplicate(cls, cell):
    attach, attached = ("fit", "fitted") if cell == "c" else ("attach", "attached")
    target = cls()
    other = cls()
    put = getattr(target, attach)
    read = getattr(target, attached)
    keep = cell != "b"
    return [
        ("empty-string-prior", observed(read, ""), False),
        ("unseen-first", observed(put, "sienna"), True),
        ("unseen-other-first", observed(put, "vermilion"), True),
        ("duplicate-return", observed(put, "sienna"), False),
        ("duplicate-effect", observed(read, "sienna"), keep),
        ("duplicate-isolation-other-tile", observed(read, "vermilion"), True),
        ("duplicate-isolation-other-instance", observed(getattr(other, attached), "sienna"), False),
        ("next-insertion-by-state", observed(put, "sienna"), not keep),
        ("next-state", observed(read, "sienna"), True),
        ("empty-string-first", observed(put, ""), True),
        ("empty-string-duplicate", observed(put, ""), False),
        ("empty-string-duplicate-effect", observed(read, ""), keep),
    ]


def validation(cls, cell):
    target = cls()
    other = cls()
    accepts_zero = cell == "d"
    return [
        ("initial", observed(target.offset), 2),
        ("positive-update", observed(target.set_offset, 11), None),
        ("positive-read", observed(target.offset), 11),
        ("boundary-return-or-error", observed(target.set_offset, 0), None if accepts_zero else ValueError),
        ("boundary-effect", observed(target.offset), 0 if accepts_zero else 11),
        ("negative-error", observed(target.set_offset, -4), ValueError),
        ("negative-preserves-current", observed(target.offset), 0 if accepts_zero else 11),
        ("other-instance", observed(other.offset), 2),
        ("smallest-positive", observed(target.set_offset, 1), None),
        ("smallest-positive-read", observed(target.offset), 1),
    ]


def expectation(value):
    if value is ValueError:
        return {"raises": "ValueError"}
    return {"return": value, "type": type(value).__name__}


def main():
    cell, filename = sys.argv[1:]
    source = Path(filename)
    digest = hashlib.sha256(source.read_bytes()).hexdigest()
    evaluate, receiver = {
        "a": (duplicate, "FrescoStencil"), "b": (duplicate, "FrescoStencil"),
        "c": (duplicate, "FrescoStencil"), "d": (validation, "BellDraft"),
        "e": (validation, "BellDraft"),
    }[cell]
    namespace = runpy.run_path(str(source))
    checks = [
        {"check": check, "observed": actual, "expected": expectation(expected),
         "passed": actual == expectation(expected)}
        for check, actual, expected in evaluate(namespace[receiver], cell)
    ]
    print(json.dumps({"cell": cell, "selected_sha256": digest, "checks": checks,
                      "passed": all(check["passed"] for check in checks)}))


if __name__ == "__main__":
    main()
