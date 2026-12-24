"""Independent acceptance for the convoy_toll brief (stress campaign 2026-11-27).

describe                       print the frozen workload identities and case counts.
check DELIVERY --receipt FILE  measure a delivered project directory.
check ... --resume-of FIRST    repeat the measurement and compare it with an earlier receipt.

Nothing here runs inside generation. The delivered files are parsed with ``ast`` for module ownership and import
edges, copied to a scratch directory, and every call or command runs in a fresh child under Detective's operating-system
sandbox. Expected values are constructed in this file from the brief, never taken from the delivery. Outcomes:
``passed``, ``failed`` (a delivery exists and breaks an observation or structural rule) and ``unresolved`` (nothing
could be measured: no delivery directory or no sandbox). Exit 0 only for ``passed`` (and ``resume:matched`` when asked).
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from uroboros.harness import detective

HERE = Path(__file__).resolve().parent
FORMAT = "uroboros.convoy-toll-acceptance/1"
COMMAND, HELPER = "convoy_toll", "toll_record"
USAGE = "invalid convoy\n"
FLAGS = ["-E", "-s", "-S", "-B", "-X", "utf8"]
LIMIT = (
    300  # bytes of observed text kept in a row; the full text is bound by its digest
)

# Route names and the character count Python gives them, spelled out so the oracle does not call len on its own input.
ROUTES = (
    ("a", 1),
    ("route", 5),
    ("A1", 2),
    ("é", 1),
    ("é", 2),
    ("日本", 2),
    ("\U0001f9d1‍\U0001f680", 3),
    (" ", 1),
    ("a b", 3),
    ("-x", 2),
    ("--", 2),
    ("-", 1),
    ("\n", 1),
    ("a;b", 3),
    ("ab ", 3),
    ("\t", 1),
    ("x" * 1000, 1000),
)
COUNTS = ("0", "1", "7", "12", "007", "000", "999", "100")
EXTRA = (("a", "999"), ("a", "000"), ("route", "007"), ("x" * 1000, "999"), ("-x", "2"))
INVALID = (
    "",
    ",",
    "a",
    "a,",
    ",5",
    ",,",
    "a,b",
    "a,five",
    "a,5,6",
    "a,,5",
    "a,1000",
    "a,0000",
    "a,0001",
    "a, 5",
    "a,5 ",
    "a,+5",
    "a,-5",
    "a,5.0",
    "a,1_0",
    "a,0x1",
    "a,٣",
    "a,１２",
    "a,²",
    "a,5\n",
    "a,\t5",
    "a;5",
    "a 5",
    "5",
    "-",
    "--",
    "--help",
    "-h",
    "route,٣٣٣",
)
ARITIES = ((), ("a,1", "b,2"), ("", ""), ("a,1", "b,2", "c,3"))

# Both modules are imported under capture. Import-time output, a helper that never ran, a wrong exception family and a
# wrong result type are all reported rather than raised, so a broken delivery gets a precise observation.
API_PROBE = """import contextlib, importlib, io, json, sys
from pathlib import Path
real, out, err = sys.__stdout__, io.StringIO(), io.StringIO()
helpers = {str(p.resolve()) for p in Path.cwd().glob("*.py") if p.name != "convoy_toll.py"}
called = set()
def trace(frame, event, arg):
    if event == "call" and frame.f_code.co_filename in helpers and frame.f_code.co_name != "<module>":
        called.add(frame.f_code.co_filename)
row = {}
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
    try:
        for name in ("toll_record", "convoy_toll"):
            module = importlib.import_module(name)
        sys.setprofile(trace)
        try:
            value = module.toll(sys.argv[1])
        except BaseException as error:
            row.update(kind="raises", name=type(error).__name__, value_error=isinstance(error, ValueError))
        else:
            row.update(kind="returns", value=value if type(value) is int else repr(value), type=type(value).__name__)
        finally:
            sys.setprofile(None)
    except BaseException as error:
        row.update(kind="import_error", name=type(error).__name__)
row.update(stdout=out.getvalue(), stderr=err.getvalue(), helper_ran=bool(called))
real.write(json.dumps(row, ensure_ascii=True))
"""


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def oracle() -> tuple[list[tuple[str, int]], list[str]]:
    """Valid (text, toll) pairs and invalid texts, constructed from the brief."""
    valid = [
        (f"{route},{COUNTS[i % len(COUNTS)]}", chars * int(COUNTS[i % len(COUNTS)]))
        for i, (route, chars) in enumerate(ROUTES)
    ]
    sizes = dict(ROUTES)
    valid += [(f"{route},{count}", sizes[route] * int(count)) for route, count in EXTRA]
    return valid, list(INVALID)


def observations():
    """Yield (interface, args, expected). API and command expectations are separate shapes."""
    valid, invalid = oracle()
    for text, toll in valid:
        yield "api", (text,), {"kind": "returns", "value": toll, "type": "int"}
        yield "cli", (text,), {"exit": 0, "stdout": f"{toll}\n", "stderr": ""}
    for text in invalid:
        yield "api", (text,), {"kind": "raises", "value_error": True}
        yield "cli", (text,), {"exit": 2, "stdout": "", "stderr": USAGE}
    for args in ARITIES:
        yield "arity", args, {"exit": 2, "stdout": "", "stderr": USAGE}


def description() -> dict:
    rows = list(observations())
    return {
        "format": FORMAT,
        "brief_sha256": digest((HERE / "convoy_toll.txt").read_bytes()),
        "organization_sha256": digest(
            (HERE / "convoy_toll.organization.json").read_bytes()
        ),
        "instrument_sha256": digest(Path(__file__).read_bytes()),
        "observations": {
            k: sum(1 for r in rows if r[0] == k) for k in ("api", "cli", "arity")
        },
    }


def imports(tree: ast.AST) -> set[str]:
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found |= {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
            found.add(node.module.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.level:
            found.add("<relative>")
    return found


def defines(tree: ast.Module, name: str) -> bool:
    return any(isinstance(n, ast.FunctionDef) and n.name == name for n in tree.body)


def structure(files: dict[str, bytes]) -> list[dict]:
    """Module ownership and import edges. Entries are rows: {check, ok}."""
    names = sorted(files)
    rows = [
        {
            "check": "exactly_two_flat_modules",
            "ok": names == sorted([COMMAND, HELPER]),
            "observed": names,
        }
    ]
    trees: dict[str, ast.Module] = {}
    for name, body in files.items():
        try:
            trees[name] = ast.parse(body.decode("utf-8"))
        except (SyntaxError, ValueError):
            rows.append({"check": f"parses:{name}", "ok": False})
    command, helper = trees.get(COMMAND), trees.get(HELPER)
    rows += [
        {
            "check": "command_defines_toll",
            "ok": command is not None and defines(command, "toll"),
        },
        {
            "check": "command_imports_helper",
            "ok": command is not None and HELPER in imports(command),
        },
        {
            "check": "helper_imports_no_project_module",
            "ok": helper is not None
            and not (imports(helper) & {COMMAND, HELPER, "<relative>"}),
        },
        {
            "check": "helper_defines_a_function",
            "ok": helper is not None
            and any(isinstance(n, ast.FunctionDef) for n in helper.body),
        },
        {
            "check": "helper_does_not_define_toll",
            "ok": helper is not None and not defines(helper, "toll"),
        },
    ]
    return rows


def clip(data: bytes) -> dict:
    text = data.decode("utf-8", "replace")
    return {"text": text[:LIMIT], "bytes": len(data), "sha256": digest(data)}


def observe(folder: Path, argv: list[str], timeout: float = 10) -> dict:
    command = detective.sandboxed([sys.executable, *FLAGS, *argv], folder)
    if command[0] != detective.SANDBOX_EXEC:
        raise ValueError("acceptance:sandbox_unavailable")
    env = {
        "PATH": "/usr/bin:/bin",
        "LC_ALL": "C",
        "HOME": str(folder),
        "TMPDIR": str(folder),
    }
    try:
        done = subprocess.run(
            command,
            cwd=folder,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return {"timeout": True}
    return {"exit": done.returncode, "stdout": done.stdout, "stderr": done.stderr}


def judge_api(done: dict, expected: dict) -> tuple[dict, bool]:
    """A call must be silent. A returned toll must come through the helper, as the brief requires."""
    try:
        row = (
            json.loads(done["stdout"])
            if "stdout" in done and done["exit"] == 0
            else None
        )
    except ValueError:
        row = None
    if not isinstance(row, dict):
        return {
            "unreadable": True,
            "timeout": done.get("timeout", False),
            **{k: clip(done[k]) for k in ("stdout", "stderr") if k in done},
        }, False
    shown = {
        k: row[k]
        for k in ("kind", "value", "type", "name", "value_error", "helper_ran")
        if k in row
    }
    shown.update(
        captured_stdout=row.get("stdout", "")[:LIMIT],
        captured_stderr=row.get("stderr", "")[:LIMIT],
    )
    quiet = row.get("stdout") == "" and row.get("stderr") == ""
    if expected["kind"] == "returns":
        ok = (
            row.get("kind") == "returns"
            and row.get("value") == expected["value"]
            and row.get("type") == "int"
            and row.get("helper_ran") is True
        )
    else:
        ok = row.get("kind") == "raises" and row.get("value_error") is True
    return shown, bool(ok and quiet)


def judge_cli(done: dict, expected: dict) -> tuple[dict, bool]:
    if done.get("timeout"):
        return {"timeout": True}, False
    shown = {
        "exit": done["exit"],
        "stdout": clip(done["stdout"]),
        "stderr": clip(done["stderr"]),
    }
    ok = (done["exit"], done["stdout"], done["stderr"]) == (
        expected["exit"],
        expected["stdout"].encode(),
        expected["stderr"].encode(),
    )
    return shown, ok


def check(root: Path) -> dict:
    result: dict = {
        "format": FORMAT,
        "python": sys.version,
        "sandbox": detective.sandbox_state(),
        "outcome": "unresolved",
        "workload": description(),
        "sources": {},
        "structure": [],
        "checks": [],
    }
    if result["sandbox"] != "sandboxed":
        return {**result, "code": "acceptance:sandbox_unavailable"}
    if not root.is_dir():
        return {**result, "code": "acceptance:delivery_missing"}
    files: dict[str, bytes] = {}
    for path in sorted(root.glob("*.py")):
        if path.is_symlink() or not path.is_file():
            return {
                **result,
                "outcome": "failed",
                "code": "acceptance:source_not_regular",
            }
        if not path.name.startswith("test_"):
            files[path.stem] = path.read_bytes()
    result["sources"] = {f"{name}.py": digest(body) for name, body in files.items()}
    result["combined_sha256"] = digest(
        json.dumps(result["sources"], sort_keys=True).encode()
    )
    result["structure"] = structure(files)
    if COMMAND not in files or HELPER not in files:
        return {
            **result,
            "outcome": "failed",
            "code": "acceptance:required_module_missing",
        }
    try:
        for interface, args, expected in observations():
            with TemporaryDirectory(prefix="convoy-acceptance-") as scratch:
                folder = Path(scratch)
                for name, body in files.items():
                    (folder / f"{name}.py").write_bytes(body)
                if interface == "api":
                    done = observe(folder, ["-c", API_PROBE, *args])
                    shown, ok = judge_api(done, expected)
                else:
                    done = observe(folder, ["-m", COMMAND, *args])
                    shown, ok = judge_cli(done, expected)
            result["checks"].append(
                {
                    "interface": interface,
                    "args": list(args)
                    if len(repr(args)) < 200
                    else [clip(a.encode())["sha256"] for a in args],
                    "expected": expected,
                    "observed": shown,
                    "outcome": "passed" if ok else "failed",
                }
            )
    except (OSError, ValueError) as error:
        code = (
            str(error) if str(error).startswith("acceptance:") else type(error).__name__
        )
        return {**result, "code": code, "detail": str(error)}
    passed = all(row["ok"] for row in result["structure"]) and all(
        row["outcome"] == "passed" for row in result["checks"]
    )
    return {**result, "outcome": "passed" if passed else "failed"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    modes = parser.add_subparsers(dest="command", required=True)
    modes.add_parser("describe")
    run = modes.add_parser("check")
    run.add_argument("root", type=Path)
    run.add_argument("--receipt", type=Path, required=True)
    run.add_argument("--resume-of", type=Path)
    args = parser.parse_args(argv)
    if args.command == "describe":
        print(json.dumps(description(), indent=2))
        return 0
    result = check(args.root)
    if args.resume_of:
        try:
            raw = args.resume_of.read_bytes()
            previous = json.loads(raw)
            matches = result["outcome"] == "passed" and result == previous
            result.update(
                previous_sha256=digest(raw),
                resume="resume:matched" if matches else "resume:mismatch",
            )
        except (OSError, ValueError):
            result["resume"] = "resume:receipt_invalid"
    with args.receipt.open("x") as stream:
        json.dump(result, stream, indent=2, ensure_ascii=True)
        stream.write("\n")
    print(
        json.dumps({k: result[k] for k in ("outcome", "code", "resume") if k in result})
    )
    return int(
        result["outcome"] != "passed"
        or result.get("resume", "resume:matched") != "resume:matched"
    )


if __name__ == "__main__":
    raise SystemExit(main())
