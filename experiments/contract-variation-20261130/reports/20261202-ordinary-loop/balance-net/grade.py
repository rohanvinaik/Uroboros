"""Check the two supported arithmetic prose controls on the selected source."""
from hashlib import sha256
from itertools import product
from pathlib import Path
import json
import sys

variant, filename, name = sys.argv[1:]
source = Path(filename).read_bytes()
namespace = {"__name__": "meter_under_measurement"}
exec(compile(source, filename, "exec"), namespace)
charge = namespace[name]
observations = []
for received, spent in product((-31, -5, 0, 2, 17), repeat=2):
    expected = received - spent if variant == "balance-net" else spent - received
    actual = charge(received=received, spent=spent)
    observations.append({
        "received": received, "spent": spent, "actual": actual, "expected": expected,
        "passed": type(actual) is int and actual == expected,
    })
passed = sum(row["passed"] for row in observations)
print(json.dumps({
    "variant": variant, "source_sha256": sha256(source).hexdigest(),
    "observations": observations, "passed": passed, "count": len(observations),
}))
sys.exit(int(passed != len(observations)))
