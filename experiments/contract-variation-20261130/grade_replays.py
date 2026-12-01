"""Grade exact selected replay bytes only after the controller's cut closes."""

import argparse
from pathlib import Path

from variation import (PACK, PACK_NAME, ROOT, augment_grade, grade, load,
                       resolve_selected, sha, verify, write)

OPPOSITE = {"a": "b", "b": "a", "d": "e", "e": "d", "f": "g", "g": "f", "h": "i", "i": "h", "j": "k", "k": "j"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    measurement = ROOT / "measurements" / args.revision[:12]
    if PACK_NAME != "first":
        measurement /= PACK_NAME
    prefix = measurement / "prefix"
    for cell in load(PACK / "private" / "cells.json"):
        row = load(prefix / f"{cell}.json")
        if row["outcome"] != "checked_histories":
            continue
        bundle = Path(row["bundle"])
        original = verify(bundle)
        build = load(bundle / "raw/run/build.json")
        selected = resolve_selected(bundle, build, load(bundle / "raw/invocation.json"))
        grade_result = grade(cell, selected)
        cross = grade(OPPOSITE[cell], selected) if cell in OPPOSITE else None
        grades = {"grade": grade_result, "cross_grade": cross}
        receipt = {
            "standing": "standalone_posthoc_grade_of_attested_prefix_replay",
            "record_sha256": row["record_sha256"],
            "selected_sha256": sha(selected),
            **grades,
        }
        if "passed" in grades["grade"]:
            receipt["graded_bundle"] = augment_grade(bundle, selected, PACK / "private/grade.py", grades)
        assert original == verify(bundle)
        write(prefix / f"{cell}-independent.json", receipt)
        print(cell, receipt["selected_sha256"], grades["grade"].get("passed"),
              grades["cross_grade"].get("passed") if grades["cross_grade"] else None)


if __name__ == "__main__":
    main()
