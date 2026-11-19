"""Verify frozen inputs or independently score selected Python source.

`describe` verifies the predeclared workload without invoking a model. `check`
scores one selected source file (single unit) or delivery directory (project).
Cases and expected values stay in this post-run instrument. Each observation
gets a fresh macOS sandbox with networking denied. A scored delivery requires
the controller's separate admission receipt as well as this verifier's result.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = HERE / "breadth_manifest.json"
CASES = HERE / "breadth_cases.json"
SANDBOX = Path("/usr/bin/sandbox-exec")
CASE_TIMEOUT = 3
CALLABLE_PROBE = r"""
import contextlib
import importlib
import io
import json
import sys
from pathlib import Path

module, function, encoded_argument = sys.argv[1:]
argument = json.loads(encoded_argument)
target = Path.cwd() / (module + ".py")
helpers = {str(path) for path in Path.cwd().glob("*.py") if path != target}
calls = set()

def trace(frame, event, arg):
    if event == "call" and frame.f_code.co_filename in helpers and frame.f_code.co_name != "<module>":
        calls.add(frame.f_code.co_filename)

before = json.dumps(argument, ensure_ascii=True, allow_nan=False)
out, err = io.StringIO(), io.StringIO()
exceptions = {TypeError: "TypeError", ValueError: "ValueError"}
with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
    run = getattr(importlib.import_module(module), function)
    sys.setprofile(trace)
    try:
        result = run(argument)
    except Exception as exc:
        observed = {"raises": exceptions.get(type(exc), "other")}
    else:
        observed = {"returns": result} if type(result) is int else {"return_type": "other"}
    finally:
        sys.setprofile(None)

after = json.dumps(argument, ensure_ascii=True, allow_nan=False)
facts = {
    **observed,
    "unchanged_input": before == after,
    "quiet": not (out.getvalue() or err.getvalue()),
    "helper_called": bool(calls),
}
print(json.dumps(facts))
"""


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def frozen():
    manifest = read(MANIFEST)
    artifacts = [manifest["cases"], *manifest["instruments"], *(row["brief"] for row in manifest["tasks"])]
    for artifact in artifacts:
        path = HERE / artifact["path"]
        if digest(path.read_bytes()) != artifact["sha256"]:
            raise ValueError("breadth:identity_changed:" + path.name)
    cases = read(CASES)
    if list(cases) != [row["task"] for row in manifest["tasks"]]:
        raise ValueError("breadth:case_tasks_changed")
    return manifest, cases


def selected(task, path):
    public = task["module"] + ".py"
    if task["scope"] == "single_unit":
        if path.name != public:
            raise ValueError("breadth:module_name")
        sources = [path]
    elif task["scope"] == "unary_project":
        if path.is_symlink() or not path.is_dir():
            raise ValueError("breadth:delivery_directory")
        sources = sorted(entry for entry in path.glob("*.py") if not entry.name.startswith("test_"))
        if len(sources) not in (2, 3) or public not in {entry.name for entry in sources}:
            raise ValueError("breadth:project_modules")
    else:
        raise ValueError("breadth:unknown_scope")
    if any(source.is_symlink() or not source.is_file() for source in sources):
        raise ValueError("breadth:source_not_regular")
    return {source.name: source.read_bytes() for source in sources}


def _callable_matches(task, case, done):
    try:
        facts = json.loads(done.stdout)
    except (ValueError, UnicodeError):
        return False, {}
    if (done.returncode != 0 or done.stderr or not isinstance(facts, dict)
            or facts.get("unchanged_input") is not True or facts.get("quiet") is not True):
        return False, facts
    if "raises" in case:
        return facts.get("raises") == case["raises"], facts
    value = facts.get("returns")
    helper_required = task["scope"] == "unary_project"
    return (type(value) is int and value == case["returns"]
            and (not helper_required or facts.get("helper_called") is True)), facts


def observe(task, case, data):
    with tempfile.TemporaryDirectory(prefix="uroboros-breadth-") as scratch:
        root = Path(scratch).resolve()
        for name, contents in data.items():
            (root / name).write_bytes(contents)
        child = [sys.executable, "-E", "-s", "-S", "-B"]
        if case["interface"] == "api":
            child.extend(["-c", CALLABLE_PROBE, task["module"], task["function"],
                          json.dumps(case["argument"], ensure_ascii=True)])
        else:
            child.extend(["-m", task["module"], *case["args"]])
        profile = ("(version 1) (allow default) (deny network*) (deny file-write*) "
                   f'(allow file-write* (subpath {json.dumps(str(root))}) (literal "/dev/null"))')
        env = {"PATH": "/usr/bin:/bin", "HOME": str(root), "TMPDIR": str(root), "LC_ALL": "C"}
        done = subprocess.run([SANDBOX, "-p", profile, *child], cwd=root, env=env, stdin=subprocess.DEVNULL,
                              capture_output=True, timeout=CASE_TIMEOUT, check=False)
    measured = {"exit": done.returncode, "stdout_sha256": digest(done.stdout), "stderr_sha256": digest(done.stderr)}
    if case["interface"] == "api":
        matched, facts = _callable_matches(task, case, done)
        measured["observation"] = facts
    else:
        matched = (done.returncode, done.stdout, done.stderr) == (
            case["exit"], case["stdout"].encode("utf-8"), case["stderr"].encode("utf-8"))
    return {**measured, "outcome": "passed" if matched else "failed"}


def sandbox_ready():
    if sys.platform != "darwin" or not os.access(SANDBOX, os.X_OK):
        return False
    probe = subprocess.run([SANDBOX, "-p", "(version 1) (allow default) (deny network*)", "/usr/bin/true"],
                           capture_output=True, timeout=CASE_TIMEOUT, check=False)
    return probe.returncode == 0


def check(task, cases, path):
    result = {"format": "uroboros.breadth-acceptance/1", "outcome": "unresolved", "task": task["task"],
              "scope": task["scope"], "python": sys.version, "sources": {}, "checks": [],
              "manifest_sha256": digest(MANIFEST.read_bytes()), "cases_sha256": digest(CASES.read_bytes()),
              "instrument_sha256": digest(Path(__file__).read_bytes())}
    if not path.exists():
        return {**result, "outcome": "no_code"}
    try:
        if not sandbox_ready():
            return {**result, "code": "breadth:sandbox_unavailable"}
        data = selected(task, path)
        result["sources"] = {name: digest(body) for name, body in data.items()}
        for case in cases:
            observed = observe(task, case, data)
            result["checks"].append({"id": case["id"], "interface": case["interface"], **observed})
    except ValueError as error:
        return {**result, "outcome": "failed", "code": str(error)}
    except (OSError, subprocess.TimeoutExpired) as error:
        return {**result, "code": type(error).__name__, "detail": str(error)}
    result["outcome"] = "passed" if all(row["outcome"] == "passed" for row in result["checks"]) else "failed"
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("describe")
    action = actions.add_parser("check")
    action.add_argument("task")
    action.add_argument("selected", type=Path)
    action.add_argument("--receipt", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        manifest, cases = frozen()
        if args.action == "describe":
            print(json.dumps({"status": "frozen", "manifest_sha256": digest(MANIFEST.read_bytes()),
                              "tasks": {name: len(rows) for name, rows in cases.items()}}, indent=2))
            return 0
        task = next((row for row in manifest["tasks"] if row["task"] == args.task), None)
        if task is None:
            raise ValueError("breadth:unknown_task")
        result = check(task, cases[args.task], args.selected)
        with args.receipt.open("x") as receipt:
            json.dump(result, receipt, indent=2)
            receipt.write("\n")
        print(json.dumps({key: result[key] for key in ("task", "outcome", "code") if key in result}))
        return int(result["outcome"] != "passed")
    except (OSError, ValueError) as error:
        print(json.dumps({"status": "refused", "code": str(error)}))
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
