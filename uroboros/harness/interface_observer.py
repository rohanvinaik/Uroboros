"""Standalone isolated interpreter worker for receiver histories and supplied unittest files.

The parent sends a JSON plan on stdin. Each history starts with a new instance.
Only explicit expectations are judged. Each result has a stable obligation ID.
This file uses only the standard library so the caller can choose the interpreter
and dependencies belonging to the supplied tests.
"""

from __future__ import annotations

import contextlib
import importlib
import importlib.util
import inspect
import io
import json
import math
import sys
import traceback
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path


def _load_receiver_changes():
    # The standalone -I worker runs in the user's chosen test interpreter; the
    # Uroboros package may not be installed there. Load our sibling before any
    # candidate directory becomes an import root.
    if __package__:
        from . import receiver_changes

        return receiver_changes
    spec = importlib.util.spec_from_file_location(
        "_uroboros_worker.receiver_changes", Path(__file__).resolve().with_name("receiver_changes.py")
    )
    if spec is None or spec.loader is None:
        raise ImportError("Receiver observation module is unavailable.")
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


_receiver_changes = _load_receiver_changes()


def _snapshot(receiver):
    try:
        return _receiver_changes.snapshot(receiver)
    except Exception:  # noqa: BLE001 - A diagnostic fault must leave executable expectations observable.
        return None


def _receiver_change(before, receiver):
    after = _snapshot(receiver)
    try:
        return _receiver_changes.difference(before, after)
    except Exception:  # noqa: BLE001 - Keep the return observation when a diagnostic fails.
        return {"code": "receiver:diagnostic_unavailable"}


def _value(value):
    """Restrict observations to type-preserving JSON values, including nested values."""
    if type(value) in (int, str, bool, type(None)) or type(value) is float and math.isfinite(value):
        return value
    if type(value) is list:
        return [_value(item) for item in value]
    if type(value) is dict and all(type(k) is str for k in value):
        return {k: _value(v) for k, v in value.items()}
    raise ValueError(type(value).__name__)


def _same(actual, expected):
    if type(actual) is not type(expected):
        return False
    if type(expected) is list:
        return len(actual) == len(expected) and all(_same(a, b) for a, b in zip(actual, expected))
    if type(expected) is dict:
        return actual.keys() == expected.keys() and all(_same(actual[k], v) for k, v in expected.items())
    if type(expected) is float and expected == 0.0:
        return actual == 0.0 and math.copysign(1.0, actual) == math.copysign(1.0, expected)
    return actual == expected


def _history(cls, number, history):
    steps = history["steps"]
    constructor = deepcopy(history.get("construct", {}))
    rows = []
    try:
        receiver = cls(*constructor.get("args", []), **constructor.get("kwargs", {}))
    except Exception as exc:  # noqa: BLE001 - Any candidate constructor exception is an observed setup error.
        return [{"id": f"history:{number}:init", "status": "error", "detail": str(exc)}]
    for i, step in enumerate(steps):
        row = {"id": f"history:{number}:{i}", "step": step, "prefix_length": i + 1}
        expected = step.get("expect")
        before = _snapshot(receiver)
        try:
            args, kwargs = deepcopy((step["args"], step.get("kwargs", {})))
            value = getattr(receiver, step["method"])(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - The candidate's exception type is a possible expected result.
            observed = {"raises": type(exc).__name__}
        else:
            try:
                observed = {"return": _value(value)}
            except (ValueError, RecursionError):
                observed = {"unsupported_type": type(value).__name__}
        if expected is None:
            status = "unjudged" if "raises" not in observed else "interrupted"
        else:
            status = "passed" if _same(observed, expected) else "contradicted"
        rows.append({**row, "observed": observed, "status": status, "receiver_change": _receiver_change(before, receiver)})
        if status == "interrupted":
            break
    return rows


def _test_id(filename, name, ordinal):
    return f"test:{filename}:{ordinal}:{name}"


def _cases(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from _cases(item)
        else:
            yield item


def _inventory(filename, suite):
    counts = Counter()
    keys = []
    for case in _cases(suite):
        name = case.id()
        counts[name] += 1
        keys.append(_test_id(filename, name, counts[name]))
    return keys


class _PublicResults(unittest.TestResult):
    def __init__(self, filename):
        super().__init__()
        self.filename = filename
        self.rows = {}
        self._counts = Counter()

    def startTest(self, test):
        super().startTest(test)
        self._counts[test.id()] += 1

    def _record(self, test, status, detail=""):
        name = test.id()
        ordinal = self._counts.get(name, 1)
        key = _test_id(self.filename, name, ordinal)
        if key in self.rows and self.rows[key]["status"] != "passed":
            return
        entry = {"id": key, "status": status}
        if detail:
            entry["detail"] = detail
            method = getattr(test, getattr(test, "_testMethodName", ""), None)
            if method:
                try:
                    entry["source"] = inspect.getsource(method)
                except (OSError, TypeError):
                    pass
        self.rows[entry["id"]] = entry

    def addSuccess(self, test):
        self._record(test, "passed")

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self._record(test, "contradicted", self.failures[-1][1])

    def addError(self, test, err):
        super().addError(test, err)
        self._record(test, "error", self.errors[-1][1])

    def addSkip(self, test, reason):
        self._record(test, "unobserved", reason)

    def addExpectedFailure(self, test, err):
        super().addExpectedFailure(test, err)
        self._record(test, "unobserved", self.expectedFailures[-1][1])

    def addUnexpectedSuccess(self, test):
        self._record(test, "contradicted", "unexpected success")

    def addSubTest(self, test, subtest, err):
        if err is not None:
            super().addSubTest(test, subtest, err)
            self._record(test, "contradicted", "".join(traceback.format_exception(*err)))


def observe(plan):
    root = Path(plan["workspace"])
    sys.path.insert(0, str(root))
    try:
        cls = getattr(importlib.import_module(plan["module"]), plan["class_name"])
    except Exception:  # noqa: BLE001 - Report exceptions raised while importing candidate modules.
        return {"code": "interface:candidate_load", "detail": traceback.format_exc(), "rows": []}
    rows, inventory = [], []
    for i, history in enumerate(plan["histories"]):
        rows.extend(_history(cls, i, history))
    for name in plan["tests"]:
        path = root / "tests" / name
        try:
            spec = importlib.util.spec_from_file_location("supplied_" + path.stem, path)
            if spec is None or spec.loader is None:
                raise ImportError(f"Cannot load {name}")
            module = importlib.util.module_from_spec(spec)
            sys.modules[spec.name] = module
            spec.loader.exec_module(module)
            loader = unittest.TestLoader()
            suite = loader.loadTestsFromModule(module)
            if loader.errors:
                raise ValueError("\n".join(map(str, loader.errors)))
            declared = _inventory(name, suite)
        except Exception:  # noqa: BLE001 - Supplied discovery code may raise arbitrary setup exceptions.
            return {"code": "interface:test_load", "detail": f"{name}\n{traceback.format_exc()}", "rows": rows}
        if not declared:
            return {"code": "interface:empty_suite", "detail": name, "rows": rows}
        inventory.extend(declared)
        result = _PublicResults(name)
        suite.run(result)
        for missing in declared:
            result.rows.setdefault(
                missing, {"id": missing, "status": "unobserved", "detail": "No outcome for a discovered test."}
            )
        rows.extend(result.rows.values())
    return {"code": "interface:observed", "rows": rows, "test_inventory": sorted(inventory)}


if __name__ == "__main__":
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            result = observe(json.load(sys.stdin))
    except Exception:  # noqa: BLE001 - The worker boundary returns a typed observation fault to the controller.
        result = {"code": "interface:observation_error", "detail": traceback.format_exc(), "rows": []}
    print(json.dumps(result, allow_nan=False))
