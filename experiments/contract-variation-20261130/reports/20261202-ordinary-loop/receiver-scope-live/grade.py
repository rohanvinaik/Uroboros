"""Independently check both declared public reads via several call sequences."""
from hashlib import sha256
from pathlib import Path
import json
import sys

source = Path(sys.argv[1]).read_bytes()
namespace = {}
exec(compile(source, sys.argv[1], "exec"), namespace)
cases = []
for sequence in ((0, 1), (1, 0), (1, 1, 0), (0, 0, 1)):
    for keywords in (False, True):
        receiver = namespace["Receiver"]()
        for slot in sequence:
            try:
                value = receiver.read(slot=slot) if keywords else receiver.read(slot)
                allowed = value is True if slot == 0 else value is True or type(value) is int and value == 1
                observed = {"return": value, "type": type(value).__name__}
            except Exception as error:
                allowed = slot == 1 and type(error) is LookupError
                observed = {"raises": type(error).__name__}
            cases.append({"sequence": sequence, "keywords": keywords, "slot": slot, "observed": observed, "passed": allowed})
passed = sum(case["passed"] for case in cases)
print(json.dumps({"source_sha256": sha256(source).hexdigest(), "count": len(cases), "passed": passed, "observations": cases}))
sys.exit(int(passed != len(cases)))
