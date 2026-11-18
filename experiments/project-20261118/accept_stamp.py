"""Independent positive control for the supported text-length arithmetic semantics.

Run check DELIVERY --receipt FILE [--resume-of FIRST] on a selected project.
Each check uses a fresh sandbox. The callable probe also observes a Python call
inside a selected helper module between entry and return. The hard span task
retains its own independent workload and instrument.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from accept_span import digest

from uroboros.harness import detective

HERE = Path(__file__).resolve().parent
FORMAT = "uroboros.stamp-rate-acceptance/1"
# Hand-counted Unicode code points, including a combining mark and a ZWJ sequence.
AMOUNTS = (("", 0), ("s", 3), ("POST", 12), (" ", 3), ("x\ny", 9), ("--", 6),
           ("é", 3), ("e\u0301", 6), ("邮票", 6), ("🧑‍🚀", 9), ("aaaaa", 15))
ARITIES = ((), ("a", "b"), ("one", "", "three"))
PROBE = """from pathlib import Path
import sys
from stamp_rate import charge
helpers = {str(p.resolve()) for p in Path.cwd().glob("*.py") if p.name != "stamp_rate.py"}
called = set()
def trace(frame, event, arg):
    if event == "call" and frame.f_code.co_filename in helpers and frame.f_code.co_name != "<module>":
        called.add(frame.f_code.co_filename)
sys.setprofile(trace)
try:
    value = charge(sys.argv[1])
finally:
    sys.setprofile(None)
if not called: raise RuntimeError("no selected helper executed")
if type(value) is not int: raise TypeError("charge did not return an int")
print(value)
"""


def observations():
    for text, amount in AMOUNTS:
        expected = (0, f"{amount}\n".encode(), b"")
        yield "api", (text,), expected
        yield "cli", (text,), expected
    for args in ARITIES:
        yield "arity", args, (2, b"", b"expected one argument\n")


def selected(root):
    files = sorted(p for p in root.glob("*.py") if not p.name.startswith("test_"))
    if len(files) not in (2, 3) or not any(p.name == "stamp_rate.py" for p in files):
        raise ValueError("acceptance:application_modules")
    if any(p.is_symlink() or not p.is_file() for p in files):
        raise ValueError("acceptance:source_not_regular")
    return {p.name: p.read_bytes() for p in files}


def check(root):
    result = {"format": FORMAT, "python": sys.version, "sandbox": detective.sandbox_state(), "outcome": "unresolved",
              "workload": {"brief": digest((HERE / "stamp_rate.txt").read_bytes()), "instrument": digest(Path(__file__).read_bytes())},
              "sources": {}, "checks": []}
    if result["sandbox"] != "sandboxed":
        return {**result, "code": "acceptance:sandbox_unavailable"}
    try:
        data = selected(root)
        result["sources"] = {name: digest(body) for name, body in data.items()}
        for interface, args, expected in observations():
            with TemporaryDirectory(prefix="stamp-acceptance-") as scratch:
                folder = Path(scratch)
                for name, body in data.items():
                    (folder / name).write_bytes(body)
                command = ["-c", PROBE] if interface == "api" else ["-m", "stamp_rate"]
                argv = detective.sandboxed([sys.executable, "-E", "-s", "-S", "-B", *command, *args], folder)
                if argv[0] != detective.SANDBOX_EXEC:
                    raise ValueError("acceptance:sandbox_unavailable")
                env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "HOME": str(folder), "TMPDIR": str(folder)}
                done = subprocess.run(argv, cwd=folder, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=3, check=False)
            actual = done.returncode, done.stdout, done.stderr
            result["checks"].append({"interface": interface, "args": list(args), "exit": done.returncode,
                                     "stdout_sha256": digest(done.stdout), "stderr_sha256": digest(done.stderr),
                                     "outcome": "passed" if actual == expected else "failed"})
    except (OSError, ValueError, subprocess.TimeoutExpired) as error:
        return {**result, "code": type(error).__name__, "detail": str(error)}
    result["outcome"] = "passed" if all(row["outcome"] == "passed" for row in result["checks"]) else "failed"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check",))
    parser.add_argument("root", type=Path)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--resume-of", type=Path)
    args = parser.parse_args(argv)
    result = check(args.root)
    if args.resume_of:
        try:
            raw = args.resume_of.read_bytes()
            previous = json.loads(raw)
            # Includes format, exact sources, complete checks, and the instrument which decided them.
            matches = result["outcome"] == "passed" and result == previous
            result.update(previous_sha256=digest(raw), resume="resume:matched" if matches else "resume:mismatch")
        except (OSError, ValueError):
            result["resume"] = "resume:receipt_invalid"
    with args.receipt.open("x") as stream:
        json.dump(result, stream, indent=2)
        stream.write("\n")
    print(json.dumps({key: result[key] for key in ("outcome", "code", "resume") if key in result}))
    return int(result["outcome"] != "passed" or result.get("resume", "resume:matched") != "resume:matched")


if __name__ == "__main__":
    raise SystemExit(main())
