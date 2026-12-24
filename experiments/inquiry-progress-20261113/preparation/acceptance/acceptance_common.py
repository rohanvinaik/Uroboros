"""Held-out acceptance execution, isolated from candidate-generation inputs.

Each task script accepts MODULE.py --receipt NEW_RECEIPT.json, or --describe.
The controller imports no candidate. It executes a worker through Uroboros's
existing OS sandbox, with a 60-second timeout, records source/script/case hashes,
and refuses execution if that sandbox is unavailable. The worker imports the
exact module supplied; no generated intent tests or premise references are read.
Finite acceptance observations are not new mutation certificates.
"""

import argparse
import contextlib
import copy
import hashlib
import importlib.util
import json
import platform
import subprocess
import sys
import tempfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def describe(task, cases, oracle):
    counts = Counter(case["class"] for case in cases)
    representation = [{"class": c["class"], "args": repr(c["args"]),
                       "expected": repr(c.get("expected")), "raises": c.get("raises")} for c in cases]
    return {"task": task, "oracle": oracle, "case_count": len(cases), "classes": dict(counts),
            "cases_sha256": hashlib.sha256(json.dumps(representation, sort_keys=True).encode()).hexdigest(),
            "scope": "Finite held-out cases over the stated input domain; no assertion of universal correctness."}


def check(function, cases, shape, unchanged):
    classes, failures = {}, []
    for index, case in enumerate(cases):
        group = classes.setdefault(case["class"], {"checked": 0, "passed": 0, "failed": 0})
        group["checked"] += 1
        args = copy.deepcopy(case["args"])
        before = copy.deepcopy(args)
        actual, error = None, None
        try:
            actual = function(*args)
        except Exception as caught:
            error = caught
        issues = []
        if any(args[position] != before[position] for position in unchanged):
            issues.append("input_modified")
        if case.get("raises") == "ValueError":
            if not isinstance(error, ValueError):
                issues.append("expected_ValueError")
        elif error is not None:
            issues.append("unexpected_exception")
        elif not shape(actual):
            issues.append("result_type")
        elif actual != case["expected"]:
            issues.append("result_value")
        if issues:
            group["failed"] += 1
            if len(failures) < 20:
                failures.append({"index": index, "class": case["class"], "issues": issues,
                                 "args": repr(before), "expected": repr(case.get("expected")),
                                 "expected_exception": case.get("raises"), "actual": repr(actual),
                                 "exception": type(error).__name__ if error else None,
                                 "detail": str(error) if error else None})
        else:
            group["passed"] += 1
    failed = sum(group["failed"] for group in classes.values())
    return {"outcome": "passed" if not failed else "failed", "classes": classes,
            "total": {"checked": len(cases), "passed": len(cases) - failed, "failed": failed},
            "failures": failures, "omitted_failure_details": max(0, failed - len(failures))}


def main(task, make_cases, shape, *, unchanged=(), oracle):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", nargs="?")
    parser.add_argument("--receipt")
    parser.add_argument("--describe", action="store_true")
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    cases = list(make_cases())
    description = describe(task, cases, oracle)
    if args.describe:
        print(json.dumps(description, indent=2))
        return 0
    if not args.source:
        parser.error("MODULE.py is required unless --describe is used")
    source = Path(args.source).resolve()
    if args.worker:
        try:
            with contextlib.redirect_stdout(sys.stderr):
                spec = importlib.util.spec_from_file_location("fresh_independent_candidate", source)
                if spec is None or spec.loader is None:
                    raise ValueError("module_unloadable")
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                result = check(getattr(module, task), cases, shape, unchanged)
        except Exception as error:
            result = {"outcome": "unresolved", "code": "candidate_load_failed",
                      "exception": type(error).__name__, "detail": str(error)}
        print(json.dumps(result))
        return 0
    if not args.receipt:
        parser.error("--receipt NEW_RECEIPT.json is required")
    receipt_path = Path(args.receipt).resolve()
    if receipt_path.exists():
        parser.error("receipt already exists")
    from uroboros.harness import detective

    script = Path(sys.argv[0]).resolve()
    receipt = {**description, "timestamp_utc": datetime.now(timezone.utc).isoformat(),
               "script": str(script), "script_sha256": digest(script),
               "driver_sha256": digest(__file__), "source": str(source), "source_sha256": digest(source),
               "invocation": {"argv": sys.orig_argv, "cwd": str(Path.cwd())},
               "runtime": {"executable": sys.executable, "version": sys.version, "platform": platform.platform()},
               "sandbox": detective.sandbox_state()}
    if receipt["sandbox"] != "sandboxed":
        result = {"outcome": "unresolved", "code": "sandbox_unavailable"}
    else:
        with tempfile.TemporaryDirectory(prefix="uroboros-independent-") as temporary:
            argv = detective.sandboxed([sys.executable, "-B", str(script), str(source), "--worker"], Path(temporary))
            try:
                completed = subprocess.run(argv, cwd=temporary, capture_output=True, text=True, timeout=60, check=False)
                result = json.loads(completed.stdout)
                if completed.returncode != 0 or not isinstance(result, dict) or result.get("outcome") not in {"passed", "failed", "unresolved"}:
                    raise ValueError("worker_result_invalid")
                receipt["worker"] = {"returncode": completed.returncode, "stderr": completed.stderr}
            except subprocess.TimeoutExpired:
                result = {"outcome": "unresolved", "code": "acceptance_timeout"}
            except (OSError, ValueError) as error:
                result = {"outcome": "unresolved", "code": "acceptance_worker_failed", "detail": str(error)}
    if digest(source) != receipt["source_sha256"]:
        result = {"outcome": "unresolved", "code": "source_changed_during_acceptance"}
    receipt.update(result)
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n")
    print(json.dumps({"outcome": receipt["outcome"], "total": receipt.get("total"),
                      "code": receipt.get("code"), "source_sha256": receipt["source_sha256"],
                      "receipt": str(receipt_path)}, indent=2))
    return 0 if receipt["outcome"] == "passed" else 1
