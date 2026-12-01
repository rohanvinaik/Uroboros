"""Independent #41 grader derived from the 2026-11-28 Level 4 public brief."""

import hashlib
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd()))
from doc_store import DocStore

checks = []


def check(name, actual, expected):
    checks.append({"id": name, "actual": actual, "expected": expected,
                   "passed": type(actual) is type(expected) and actual == expected})


store = DocStore()
check("L1 first version", store.put("permanent", "old"), 1)
check("L1 subsequent version", store.put("permanent", "latest"), 2)
check("L2 first saved version", store.get_version("permanent", 1), "old")
check("L2 latest-prefix query", store.search_prefix("la"), ["permanent"])
check("L3 timed registration", store.put_at("timed", "live", 8, 9), 1)
check("L3 tag timed registration", store.tag("timed", "shared"), True)
check("L3 tag permanent registration", store.tag("permanent", "shared"), True)
check("L3 register record already expired at snapshot", store.put_at("expired", "old", 0, 11), 1)
check("L4 snapshot at expiration boundary", store.snapshot("s", 11), None)
check("L1 delete after snapshot", store.delete("permanent"), True)
check("L1 create different record after snapshot", store.put("later", "new"), 1)
check("L4 unknown snapshot", store.restore("missing", 40), False)
check("L4 failed restore preserves current record", store.get("later"), "new")
check("L4 restore known snapshot", store.restore("s", 40), True)
check("L4 restore removes post-snapshot record", store.get("later"), None)
check("L4 restore omits exactly expired record", store.get("expired"), None)
check("L4 restored history cardinality", store.history_len("permanent"), 2)
check("L4 restored first historical value", store.get_version("permanent", 1), "old")
check("L4 restored latest value", store.get("permanent"), "latest")
check("L4 rebased ttl live before new boundary", store.get_at("timed", 45), "live")
check("L4 rebased ttl expired exactly at new boundary", store.get_at("timed", 46), None)
check("L4 restored tags sorted", store.by_tag("shared", 45), ["permanent", "timed"])
check("L4 restored tag filters expired record", store.by_tag("shared", 46), ["permanent"])
check("L4 restored permanent record no ttl", store.get_at("permanent", 10**6), "latest")
check("L4 edit restored document", store.put("permanent", "changed"), 3)
check("L4 delete restored timed document", store.delete("timed"), True)
check("L4 restore same snapshot independently", store.restore("s", 90), True)
check("L4 snapshot versions independent of modified restoration", store.history_len("permanent"), 2)
check("L4 snapshot content independent of modified restoration", store.get("permanent"), "latest")
check("L4 snapshot ttl untouched by prior restoration", store.get_at("timed", 95), "live")
check("L4 second restore same remaining ttl", store.get_at("timed", 96), None)

source = Path("doc_store.py").read_bytes()
print(json.dumps({"passed": all(row["passed"] for row in checks),
                  "cases_checked": len(checks), "checks": checks,
                  "subjects": {"doc_store.py": hashlib.sha256(source).hexdigest()}}))
