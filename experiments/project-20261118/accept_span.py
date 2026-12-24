"""Measure the two public span_width interfaces on a snapshot of selected source.

describe prints the frozen case identities. check ROOT evaluates a fresh delivery.
check ROOT --resume-of RECEIPT repeats the cases and compares source and outcome
identity to the prior acceptance. The controller owns admission, observed redesign
and checkpoint restoration. This instrument supplies held-out behavior evidence.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
from collections import Counter
from dataclasses import asdict, dataclass
from pathlib import Path
from tempfile import TemporaryDirectory

from uroboros.harness import detective

HERE = Path(__file__).resolve().parent
FORMAT = "uroboros.span-acceptance/1"
# Imports run outside the exception handler. A module which fails to load cannot
# earn credit for the required ValueError from a call. JSON retains exact types.
API_PROBE = """from span_width import measure
import sys
try:
    result = measure(sys.argv[1])
except Exception as error:
    print("invalid" if type(error) is ValueError else "wrong_exception")
else:
    print(str(result) if type(result) is int else "wrong_type")
"""


@dataclass(frozen=True)
class Case:
    group: str
    args: tuple[str, ...]
    width: int | None


def cases():
    """Expected widths come from constructed endpoints, independently of parsing."""
    for start, stop in ((0, 0), (27, 27), (999, 999), (0, 1), (8, 14), (49, 101), (1, 999), (0, 999)):
        yield Case("valid", (f"{start}:{stop}",), stop - start)
        padded = f"{start:03}:{stop:03}"
        if padded != f"{start}:{stop}":
            yield Case("leading_zeroes", (padded,), stop - start)
    for value in ("1:0", "999:998", "006:05"):
        yield Case("reversed", (value,), None)
    for value in ("", ":", "1:", ":1", "1::2", "1:2:3", "1,2", "12"):
        yield Case("delimiter", (value,), None)
    for value in ("0000:001", "1:1000", "1:0004", "1:+2", "-1:2", "1:1_2", "1.0:2"):
        yield Case("digits", (value,), None)
    for value in ("١:2", "1:２", "²:3", " 1:2", "1:2 ", "1:2\n", "1:\t2"):
        yield Case("alphabet", (value,), None)
    for args in ((), ("0:1", "2:3"), ("0", ":", "1")):
        yield Case("arity", args, None)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def description():
    rows = [asdict(case) for case in cases()]
    return {
        "brief_sha256": digest((HERE / "brief.txt").read_bytes()),
        "cases_sha256": digest(json.dumps(rows, sort_keys=True).encode()),
        "instrument_sha256": digest(Path(__file__).read_bytes()),
        "classes": {
            "cli": dict(Counter(case.group for case in cases())),
            "api": dict(Counter(case.group for case in cases() if len(case.args) == 1)),
        },
    }


def sources(root):
    """Hash and snapshot flat application modules once. Test files are separate artifacts."""
    files = sorted(p for p in root.glob("*.py") if not p.name.startswith("test_"))
    if not any(p.name == "span_width.py" for p in files):
        raise ValueError("acceptance:entry_missing")
    if len(files) not in (2, 3):
        raise ValueError("acceptance:application_module_count")
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise ValueError("acceptance:source_not_regular")
    return {p.name: p.read_bytes() for p in files}


def observe(folder, interface, case):
    """Run one actual command with clean interpreter options and bounded wall time."""
    executable = [sys.executable, "-E", "-s", "-B", "-S"]
    invocation = ["-m", "span_width"] if interface == "cli" else ["-c", API_PROBE]
    argv = detective.sandboxed([*executable, *invocation, *case.args], folder)
    if argv[0] != detective.SANDBOX_EXEC:
        raise ValueError("acceptance:sandbox_unavailable")
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(folder), "TMPDIR": str(folder)}
    done = subprocess.run(argv, cwd=folder, env=env, stdin=subprocess.DEVNULL,
                          capture_output=True, timeout=3, check=False)
    return (done.returncode, done.stdout, done.stderr)


def expectation(interface, case):
    if case.width is not None:
        return (0, f"{case.width}\n".encode(), b"")
    if interface == "cli":
        return (2, b"", b"invalid span\n")
    return (0, b"invalid\n", b"")


def check(root):
    described = description()
    result = {"format": FORMAT, "workload": described, "python": sys.version, "outcome": "unresolved",
              "sources": {}, "checks": [], "sandbox": detective.sandbox_state()}
    if result["sandbox"] != "sandboxed":
        return {**result, "code": "acceptance:sandbox_unavailable"}
    try:
        data = sources(root)
        result["sources"] = {name: digest(body) for name, body in data.items()}
        for case in cases():
            interfaces = ("api", "cli") if len(case.args) == 1 else ("cli",)
            for interface in interfaces:
                with TemporaryDirectory(prefix="span-acceptance-") as scratch:
                    folder = Path(scratch)
                    for name, body in data.items():
                        (folder / name).write_bytes(body)
                    actual = observe(folder, interface, case)
                result["checks"].append({
                    "interface": interface, "class": case.group, "args": list(case.args),
                    "exit": actual[0], "stdout_sha256": digest(actual[1]), "stderr_sha256": digest(actual[2]),
                    "outcome": "passed" if actual == expectation(interface, case) else "failed",
                })
    except subprocess.TimeoutExpired:
        return {**result, "code": "acceptance:timeout", "interrupted": {"interface": interface, "args": list(case.args)}}
    except (ValueError, OSError) as error:
        return {**result, "code": str(error)}
    result["outcome"] = "passed" if all(row["outcome"] == "passed" for row in result["checks"]) else "failed"
    return result


def compare(prior, current):
    """Require complete passing observations and exact source, basis and case equality."""
    if not isinstance(prior, dict) or prior.get("format") != FORMAT:
        return "resume:receipt_invalid"
    if current["outcome"] != "passed" or prior.get("outcome") != "passed":
        return "resume:acceptance_incomplete"
    for field in ("workload", "python", "sandbox", "sources", "checks"):
        if prior.get(field) != current[field]:
            return "resume:changed_" + field
    return "resume:matched"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("describe")
    measure = commands.add_parser("check")
    measure.add_argument("root", type=Path)
    measure.add_argument("--receipt", type=Path, required=True)
    measure.add_argument("--resume-of", type=Path)
    args = parser.parse_args(argv)
    if args.command == "describe":
        print(json.dumps(description(), indent=2))
        return 0
    if args.receipt.exists():
        parser.error("--receipt requires a fresh filename")
    result = check(args.root)
    if args.resume_of is not None:
        try:
            raw = args.resume_of.read_bytes()
            result["previous_sha256"] = digest(raw)
            result["resume"] = compare(json.loads(raw), result)
        except (OSError, ValueError):
            result["resume"] = "resume:receipt_invalid"
    with args.receipt.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({key: result[key] for key in ("outcome", "code", "resume") if key in result}))
    return int(result["outcome"] != "passed" or result.get("resume", "resume:matched") != "resume:matched")


if __name__ == "__main__":
    raise SystemExit(main())
