"""Project archived supplied-test contradictions using original inputs and candidate bytes, without inference."""

import argparse
import json
import tarfile
from pathlib import Path

from experience import index_bundle

from uroboros.harness import test_repair_evidence


def replay(path):
    index = index_bundle(path)
    records = []
    with tarfile.open(path) as archive:

        def data(name):
            return archive.extractfile(name).read().decode()

        for level in index["levels"]:
            built = json.loads(data(level["build"]))
            if built["outcome"] == "checked_histories":
                continue
            received = built["original"]["interface"]
            shape = json.loads(data(level["contract"]))["interface"]
            for attempt in level["attempts"]:
                if not attempt["candidate"] or not attempt["decision"].get("selected"):
                    continue
                base = attempt["baseline"]
                candidate = attempt["candidate"]
                prior = data(base["member"])
                if "pointer" in base:
                    prior = json.loads(prior)["interface"]["starter"]
                decision = json.loads(data(attempt["decision"]["member"]))
                logical_path = (
                    Path(decision["directory"])
                    / "candidate"
                    / built["original"]["path"]
                )
                observed = json.loads(data(candidate["observations"]))
                result = test_repair_evidence.project(
                    logical_path,
                    data(candidate["member"]),
                    shape["class_name"],
                    received["tests"],
                    observed,
                    source_sha256=candidate["sha256"],
                    editable_methods=shape["signatures"],
                    prior_source=prior,
                )
                records.append(
                    {
                        "task": level["task"],
                        "level": level["level"],
                        "attempt": attempt["number"],
                        "source": candidate["member"],
                        "observations": candidate["observations"],
                        "projection": result,
                    }
                )
    return {
        "standing": "offline_projection_no_writer_call",
        "bundle_sha256": index["bundle_sha256"],
        "records": records,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    args.out.write_text(json.dumps(replay(args.bundle), indent=2) + "\n")
