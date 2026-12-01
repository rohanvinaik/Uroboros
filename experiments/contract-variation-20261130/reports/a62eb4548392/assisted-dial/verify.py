"""Verify exact extracted native bytes and rerun the independent finite histories."""

import hashlib
import json
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(source, histories):
    cls = runpy.run_path(str(source))["Dial"]
    results = []
    for history in histories:
        construct = history.get("construct", {})
        receiver = cls(*construct.get("args", []), **construct.get("kwargs", {}))
        for step in history["steps"]:
            expected = step["expect"]
            try:
                returned = getattr(receiver, step["method"])(*step["args"], **step["kwargs"])
            except Exception as error:
                matches = expected == {"raises": type(error).__name__}
            else:
                matches = (set(expected) == {"return"} and type(returned) is type(expected["return"])
                           and returned == expected["return"])
            results.append(matches)
    return sum(results), len(results)


def main():
    index = read(ROOT / "manifest.json")
    for name in ("checker_plan", "independent_observations"):
        assert sha(ROOT / index[name]) == index[f"{name}_sha256"]
    grades = read(ROOT / index["independent_observations"])
    for arm, metadata in index["arms"].items():
        record_file = ROOT / metadata["record"]
        assert sha(record_file) == metadata["record_sha256"]
        record = read(record_file)
        assert record["format"] == "uroboros-run-record-v3"
        for file, proof in metadata["members"].items():
            digest = sha(ROOT / arm / file)
            assert proof["sha256"] == digest == record["artifacts"][proof["native_member"]]["sha256"]
        assert sha(ROOT / metadata["actual_reply"]) == index["identical_actual_reply_sha256"]
        assert sha(ROOT / metadata["public_input"]) == metadata["public_input_sha256"]
        selected = ROOT / metadata["selected"]
        assert sha(selected) == metadata["selected_sha256"]
        grade = grades[arm]["independent_grade"]
        passed, total = score(selected, grade["histories"])
        assert passed == total == grade["counts"]["passed"]
        print(arm, f"{passed}/{total}", metadata["selected_sha256"], flush=True)


if __name__ == "__main__":
    main()
