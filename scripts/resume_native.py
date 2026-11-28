"""Verify, compare and place the native run directory a corpus resume depends on.

A project checkpoint binds the absolute output directory it was written under.
A resumed capture therefore runs at exactly that path, on exactly the bytes the
verified predecessor bundle holds. This module only compares and places bytes;
the native controller alone decides whether they may be restored. No path is
taken from bundle JSON: the recorded output is compared to the operator's path
as a string and never opened.

    python3 scripts/resume_native.py restore BUNDLE --at /original/--out
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

if __package__:
    from .record_run import _json, _tree, verify
else:
    from record_run import _json, _tree, verify

LISTED = 8


def sidecar(native):
    """The invocation journal the CLI keeps beside an output directory."""
    return native.with_name(native.name + ".invocations")


def state(root):
    """(files, directories) of an ordinary tree, or None when nothing is there."""
    return _tree(root) if os.path.lexists(root) else None


def digest(tree):
    files, directories = tree
    return hashlib.sha256(
        json.dumps({"files": files, "directories": sorted(directories)}, sort_keys=True).encode()
    ).hexdigest()


def require_same(label, expected, actual):
    """Name every kind of difference between two trees; refuse unless there is none."""
    if expected is None and actual is None:
        return
    if expected is None or actual is None:
        raise ValueError(f"{label} is {'absent' if actual is None else 'present'} but the verified predecessor "
                         f"{'has it' if actual is None else 'has none'}.")
    (ef, ed), (af, ad) = expected, actual
    found = {
        "missing": sorted(set(ef) - set(af)),
        "extra": sorted(set(af) - set(ef)),
        "changed": sorted(n for n in set(ef) & set(af) if ef[n] != af[n]),
        "directories_missing": sorted(ed - ad),
        "directories_extra": sorted(ad - ed),
    }
    found = {key: names for key, names in found.items() if names}
    if found:
        shown = "; ".join(
            f"{key} {len(names)}: {', '.join(names[:LISTED])}{', ...' if len(names) > LISTED else ''}"
            for key, names in found.items()
        )
        raise ValueError(f"{label} differs from the verified predecessor ({shown}).")


def canonical(path, label):
    if not path.is_absolute() or path.resolve() != path:
        raise ValueError(f"{label} must be the canonical absolute path (no symlink component): {path}")
    return path


def predecessor(bundle, native):
    """Verify the bundle and that `native` is exactly the output its capture recorded."""
    record = verify(bundle)
    case = record["case"]
    if (case["entrypoint"], case["mode"], case["execution_roots"], case["provenance"]) != (
        "project", "live", ["run"], "invocation.json",
    ):
        raise ValueError("The predecessor is not a live project capture made by capture_run.py.")
    argv = _json(bundle / "raw" / "invocation.json").get("argv")
    if not (isinstance(argv, list) and all(type(a) is str for a in argv) and argv.count("--out") == 1
            and len(argv) >= 3 and argv[-2] == "--out"):
        raise ValueError("The predecessor recorded no single trailing --out; it cannot be resumed in place.")
    if argv[-1] != str(native):
        raise ValueError(f"{native} is not the output directory the predecessor recorded ({argv[-1]}).")
    return record


def restore(bundle, at):
    """Place the verified before-state of a native run at its original location."""
    prior = Path(bundle).resolve(strict=True)
    at = canonical(Path(at), "--at")
    predecessor(prior, at)
    if at.is_relative_to(prior) or prior.is_relative_to(at):
        raise ValueError("The restored directory must lie outside the bundle.")
    for target in (at, sidecar(at)):
        if os.path.lexists(target):
            raise ValueError(f"Refusing to overwrite an existing path: {target}")
    made = []
    try:
        at.parent.mkdir(parents=True, exist_ok=True)
        made.append(at)
        _tree(prior / "raw" / "run", at)
        journal = prior / "raw" / "run.invocations"
        if os.path.lexists(journal):
            made.append(sidecar(at))
            _tree(journal, sidecar(at))
    except (OSError, ValueError):
        for partial in made:
            shutil.rmtree(partial, ignore_errors=True)
        raise
    return {"restored": str(at), "tree_sha256": digest(state(at)), "invocations": sidecar(at).is_dir()}


def main(argv):
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(required=True, dest="command")
    place = modes.add_parser("restore", help="place a verified bundle's raw/run at its original --out")
    place.add_argument("bundle", type=Path)
    place.add_argument("--at", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        print(json.dumps(restore(args.bundle, args.at)))
    except (OSError, ValueError) as exc:
        print(f"resume_native: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
