"""Black-box check for exact measured signal-knob trial bytes."""

import hashlib
import json
from pathlib import Path
import runpy
import sys


def evaluate(receiver, expect_prior, observed_inputs):
    obj = receiver()
    separate = receiver()
    checks = []
    previous = 6

    def check(id_, actual, expected):
        checks.append({"id": id_, "actual": actual, "expected": expected,
                       "passed": type(actual) is type(expected) and actual == expected})

    check("initial", obj.strength(), 6)
    for index, new in enumerate(observed_inputs):
        check(f"return-{index}", obj.tune(new), previous if expect_prior else new)
        check(f"state-{index}", obj.strength(), new)
        check(f"other-instance-{index}", separate.strength(), 6)
        previous = new
    return checks


def main():
    arm, filename = sys.argv[1:]
    assert arm in {"previous", "current", "unobserved"}
    source = Path(filename)
    calls = (6, 6) if arm == "unobserved" else (3, -2, 11)
    subject = runpy.run_path(str(source))["SignalKnob"]
    checks = evaluate(subject, arm != "current", calls)
    print(json.dumps({"arm": arm, "checks": checks, "passed": all(row["passed"] for row in checks),
                      "source_sha256": hashlib.sha256(source.read_bytes()).hexdigest()}))


if __name__ == "__main__":
    main()
