"""Standalone isolated interpreter worker for receiver histories and supplied unittest files.

The parent sends a JSON plan on stdin. Each history starts with a new instance.
Only explicit expectations are judged. Each result has a stable obligation ID.
This file uses only the standard library so the caller can choose the interpreter
and dependencies belonging to the supplied tests.

A history row whose call raised carries optional diagnostics beside the public
observation. ``undefined_load`` is a NameError at a name-lookup instruction.
``failed_call`` is a TypeError whose innermost frame is at a CALL-family
instruction: ``{exception, opname, path, qualname, frames, line, column,
end_line, end_column}`` (PEP 657 byte columns). It is an occurrence, not a cause.
``missing_receiver_member`` attests that an AttributeError at LOAD_ATTR or
LOAD_METHOD concerned the exact observed receiver and had no static member.
``scalar_state`` records before/after tagged digests for complete native
scalar storage on a plain instance. No values or hidden state are projected.
The public_projection record retains the declared after-call relation with its
event and capture origins. A closed data reading and a direct storage root
are separate evidence. An unavailable relation interrupts the history.
An unencoded return retains its nominal type and exact built-in kind. A
judged call can independently contradict the expected outcome channel or
outer type. Otherwise its value comparison is unavailable.
"""

from __future__ import annotations

import contextlib
import dis
import importlib
import importlib.util
import inspect
import io
import json
import math
import sys
import traceback
import types
import unittest
from collections import Counter
from copy import deepcopy
from pathlib import Path

# The frozen worker identifies the receiver context consumed by the current writer.
WRITER_CONTEXT_RECEIPT = "receiver_complete_request/1"
REPAIR_FEEDBACK_RECEIPT = "receiver_repair_feedback/1"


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


def _receiver_change(before, after):
    try:
        return _receiver_changes.difference(before, after)
    except Exception:  # noqa: BLE001 - Keep the return observation when a diagnostic fails.
        return {"code": "receiver:diagnostic_unavailable"}


def _plain_state(cls, receiver, snapshot):
    """Attest scalar storage under ordinary object attribute lookup."""
    if not _plain_receiver(cls, receiver):
        return None
    state = _receiver_changes.scalar_state(snapshot)
    names = vars(cls)
    if state is None or names.keys() & state.keys():
        return None
    return state


def _plain_receiver(cls, receiver):
    return (type(receiver) is cls and type(cls) is type and cls.__bases__ == (object,)
            and not {"__getattr__", "__getattribute__"} & vars(cls).keys())


def _project(row, value, handles, capture_events, cls, receiver):
    step = row["step"]
    projection = step["projection"]
    receipt = {"event": _event(row), "declaration": projection}
    row["public_projection"] = receipt
    targets = projection.get("targets") or [
        projection["target"], *([projection["other"]] if "other" in projection else [])
    ]
    receipt["captures"] = {target["handle"]: capture_events.get(target["handle"])
                           for target in targets if "handle" in target}
    try:
        reading, dependencies = _receiver_changes.public_projection(projection, value, handles)
    except _receiver_changes._Unknown as error:
        receipt["gap"] = error.args[0]
        return {"unavailable": receipt["gap"]}
    except (RuntimeError, ValueError, OverflowError, RecursionError):
        receipt["gap"] = "projection_value_unavailable"
        return {"unavailable": receipt["gap"]}
    receipt["dependencies"] = dependencies
    if not any(target["root"] == "return" for target in targets) or not _plain_receiver(cls, receiver):
        receipt["root_gap"] = "projection_observer_dependency_unproved"
    else:
        try:
            receipt["return_fields"] = _receiver_changes.returned_fields(receiver, value, vars(cls))
        except (AttributeError, RuntimeError, TypeError, ValueError, OSError, _receiver_changes._Unknown):
            receipt["root_gap"] = "projection_storage_unavailable"
    return {"projected": reading}


def _event(row):
    return {"name": row["step"].get("event", row["id"]), "row": row["id"], "phase": "after"}


def _method_position(method, receiver):
    if type(method) is not types.MethodType or method.__self__ is not receiver:
        return None
    code = method.__func__.__code__
    return {"qualname": code.co_qualname, "path": code.co_filename, "line": code.co_firstlineno}


def _value(value, depth=None):
    """Copy type-preserving JSON values, including nested values."""
    if depth is not None and depth < 0:
        raise ValueError("literal depth")
    nested = None if depth is None else depth - 1
    kind = type(value)
    if value is None or kind is int or kind is str or kind is bool or kind is float and math.isfinite(value):
        return value
    if kind is list:
        return [_value(item, nested) for item in value]
    if kind is dict and all(type(k) is str for k in value):
        return {k: _value(v, nested) for k, v in value.items()}
    raise ValueError("unsupported literal")


def _return_kind(kind):
    for native in (type(None), bool, int, float, str, list, dict):
        if kind is native:
            return native.__name__
    return "other"


# Frozen state_contract action wire; this worker can run without the package installed.
_HANDLE_ACTION = "@set_item"
_MAX_HANDLE_DEPTH = 16


def _set_item(step, handles):
    """Mutate only the captured object along the permitted built-in path."""
    args, kwargs = step.get("args"), step.get("kwargs")
    if type(args) is not list or len(args) != 3 or type(kwargs) is not dict or kwargs or "expect" in step:
        return "invalid_handle_action"
    handle, path, literal = args
    if type(handle) is not str or handle not in handles:
        return "missing_handle"
    if type(path) is not list or not 0 < len(path) <= _MAX_HANDLE_DEPTH:
        return "invalid_handle_path"
    try:
        replacement = _value(literal, _MAX_HANDLE_DEPTH)
    except ValueError:
        return "invalid_handle_literal"
    container = handles[handle]
    for index, key in enumerate(path):
        if type(container) is list:
            if type(key) is not int:
                return "invalid_list_key"
            if not -len(container) <= key < len(container):
                return "list_index_out_of_range"
        elif type(container) is dict:
            if type(key) is not str:
                return "invalid_dict_key"
            # Even an exact string could collide with a candidate key. Iteration
            # itself does not hash keys or invoke their equality methods.
            if not all(type(existing) is str for existing in container):
                return "unsupported_dict_keys"
        else:
            return "unsupported_handle_container"
        if index + 1 == len(path):
            container[key] = replacement
            return None
        try:
            container = container[key]
        except KeyError:
            return "missing_path_key"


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


def _verdict(observed, expected):
    # The observer is copied as a standalone script. Match state_contract's typed judgment.
    if "all_of" in expected:
        standings = {_verdict(observed, member) for member in expected["all_of"]}
        if "contradicted" in standings:
            return "contradicted"
        return "unavailable" if "unavailable" in standings else "passed"
    if "any_of" not in expected:
        return "passed" if _same(observed, expected) else "contradicted"
    if any(_same(observed, member) for member in expected["any_of"]):
        return "passed"
    if "domain" in expected and not any(_same(observed, member) for member in expected["domain"]):
        return "unavailable"
    return "contradicted"


def _kind_refutes(value, expected):
    if "all_of" in expected:
        return any(_kind_refutes(value, member) for member in expected["all_of"])
    return "domain" not in expected and all(
        "raises" in member or "return" in member and type(value) is not type(member["return"])
        for member in expected.get("any_of", [expected])
    )


def _undefined_load(exc):
    """Report the actual throwing frame of a Python name lookup, not exception text."""
    if type(exc) is not NameError or type(exc.name) is not str or not exc.name.isidentifier():
        return None
    tb = exc.__traceback__
    if tb is None:
        return None
    while tb.tb_next is not None:
        tb = tb.tb_next
    code = tb.tb_frame.f_code
    # Do not mistake an explicitly raised NameError for a failed lookup.
    instruction = next((i for i in dis.get_instructions(code) if i.offset == tb.tb_lasti), None)
    if (instruction is None or instruction.opname not in {"LOAD_GLOBAL", "LOAD_NAME", "LOAD_DEREF"}
            or instruction.argval != exc.name):
        return None
    span = instruction.positions
    if span is None or any(type(n) is not int for n in span):
        return None
    # Byte columns match the AST; analyzers use their own one-based coordinates.
    return {"name": exc.name, "path": code.co_filename, "qualname": code.co_qualname,
            "line": span.lineno, "column": span.col_offset,
            "end_line": span.end_lineno, "end_column": span.end_col_offset}


def _failed_call(exc):
    """Report the throwing frame's call instruction (PEP 657 span) for a TypeError.

    Only a TypeError whose innermost traceback frame is executing a CALL family
    instruction is reported. An error raised deeper, or by an explicit raise, has
    a different innermost instruction or frame and yields no site. The report
    names the occurrence, not a cause; callers must prove the failure themselves."""
    if type(exc) is not TypeError:
        return None
    tb = exc.__traceback__
    if tb is None:
        return None
    frames = 1
    while tb.tb_next is not None:
        tb = tb.tb_next
        frames += 1
    code = tb.tb_frame.f_code
    instruction = next((i for i in dis.get_instructions(code) if i.offset == tb.tb_lasti), None)
    if instruction is None or not instruction.opname.startswith("CALL"):
        return None
    span = instruction.positions
    if span is None or any(type(n) is not int for n in span):
        return None
    return {"exception": "TypeError", "opname": instruction.opname, "path": code.co_filename,
            "qualname": code.co_qualname, "frames": frames, "line": span.lineno, "column": span.col_offset,
            "end_line": span.end_lineno, "end_column": span.end_col_offset}


def _missing_receiver_member(exc, receiver):
    """Locate an exact absent receiver lookup using runtime object and bytecode identities."""
    if type(exc) is not AttributeError or exc.obj is not receiver or type(exc.name) is not str:
        return None
    name, absent = exc.name, object()
    if inspect.getattr_static(receiver, name, absent) is not absent:
        return None
    tb = exc.__traceback__
    if tb is None:
        return None
    while tb.tb_next is not None:
        tb = tb.tb_next
    code = tb.tb_frame.f_code
    instruction = next((item for item in dis.get_instructions(code) if item.offset == tb.tb_lasti), None)
    if (instruction is None or instruction.opname not in {"LOAD_ATTR", "LOAD_METHOD"}
            or instruction.argval != name):
        return None
    span = instruction.positions
    if span is None or any(type(n) is not int for n in span):
        return None
    return {"name": name, "path": code.co_filename, "qualname": code.co_qualname,
            "opname": instruction.opname, "line": span.lineno, "column": span.col_offset,
            "end_line": span.end_lineno, "end_column": span.end_col_offset}


def _history(cls, number, history):
    steps = history["steps"]
    constructor = deepcopy(history.get("construct", {}))
    rows, handles, capture_events = [], {}, {}
    has_projection = any("projection" in step for step in steps)
    try:
        receiver = cls(*constructor.get("args", []), **constructor.get("kwargs", {}))
    except Exception as exc:  # noqa: BLE001 - Any candidate constructor exception is an observed setup error.
        return [{"id": f"history:{number}:init", "status": "error", "detail": str(exc)}]
    for i, step in enumerate(steps):
        row = {"id": f"history:{number}:{i}", "step": step, "prefix_length": i + 1}
        if step["method"] == _HANDLE_ACTION:
            reason = _set_item(step, handles)
            if reason is not None:
                rows.append({**row, "observed": {"unavailable": reason}, "status": "interrupted"})
                break
            rows.append({**row, "observed": {"return": None}, "status": "unjudged"})
            continue
        expected = step.get("expect")
        before = _snapshot(receiver)
        before_state = _plain_state(cls, receiver, before)
        try:
            args, kwargs = deepcopy((step["args"], step.get("kwargs", {})))
            method = getattr(receiver, step["method"])
            if (before_state is not None or has_projection and _plain_receiver(cls, receiver)) and (
                position := _method_position(method, receiver)
            ):
                row["method_position"] = position
            value = method(*args, **kwargs)
        except Exception as exc:  # noqa: BLE001 - The candidate's exception type is a possible expected result.
            observed = {"raises": type(exc).__name__}
            try:
                site = _undefined_load(exc)
            except (AttributeError, IndexError, TypeError, ValueError):
                site = None  # Optional diagnostics must not change the public observation.
            if site is not None:
                row["undefined_load"] = site
            try:
                call = _failed_call(exc)
            except (AttributeError, IndexError, TypeError, ValueError):
                call = None
            if call is not None:
                row["failed_call"] = call
            try:
                member = _missing_receiver_member(exc, receiver)
            except (AttributeError, IndexError, TypeError, ValueError):
                member = None
            if member is not None:
                row["missing_receiver_member"] = member
        else:
            if "capture" in step:
                handles.setdefault(step["capture"], value)
                capture_events.setdefault(step["capture"], _event(row))
                if has_projection:
                    row["capture_event"] = capture_events[step["capture"]]
            if "projection" in step:
                observed = _project(row, value, handles, capture_events, cls, receiver)
            else:
                try:
                    observed = {"return": _value(value)}
                except (ValueError, RecursionError):
                    kind = type(value)
                    observed = {"unsupported_type": type.__getattribute__(kind, "__name__")}
                    row["return_kind"] = _return_kind(kind)
        if "unavailable" in observed:
            status = "interrupted"
        elif expected is None:
            status = "unjudged" if "raises" not in observed else "interrupted"
        elif "return_kind" in row:
            # An unencoded return cannot decide sampled membership. A closed
            # judgment can still exclude its exact kind.
            status = "contradicted" if _kind_refutes(value, expected) else "unavailable"
        else:
            status = _verdict(observed, expected)
        after = _snapshot(receiver)
        if before_state is not None:
            row["scalar_state"] = {"before": before_state, "after": _plain_state(cls, receiver, after)}
        rows.append({**row, "observed": observed, "status": status, "receiver_change": _receiver_change(before, after)})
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
