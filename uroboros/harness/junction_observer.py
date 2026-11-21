"""Fresh bounded observations of one verified Detective boundary property.

``boundary_calls(assertion_code, owner)`` is pure. It recognizes ONLY the three
statements ``result_at = f(<literals>)``, ``result_before = f(<literals>)``,
``assert result_at != result_before`` (with an optional literal message), where
both calls name the same simple function in ``owner``. Its result is
``{status: 'recognized', calls: [{source_call, args, kwargs}, ...]}`` or
``{status: 'unread', code: 'boundary:<reason>'}``. It infers no returned values.

``observe(root, owner, property, pin)`` runs ONLY in the junction's existing
sandboxed engine worker, AFTER Detective revalidates the stored properties and
its renderer reproduces the certified pin bytes exactly. ``pin`` records the
path and sha256 of those bytes and the source_sha256 captured BEFORE property
verification. The function validates the property's owner
import, loads that canonical import under Detective's bounded worker and suite
path policy, and invokes the SAME target
in call order through ``Detective.equivalence._outcome``. Each bounded invocation
retains its immediate entry/result snapshot before the next call starts.

An observed result has ``status: 'observed', records: [{call, observed,
provenance}, ...]``; an unread result has ``status: 'unread', code, provenance``.
Only bounded built-in literal returns are supported. Exceptions, unavailable
observations, unsupported values/interfaces and changed source remain named
unread results. Provenance keeps the original property separate from fresh
point observations, with source/pin identities, source text, original calls,
canonical calls and the observer's limits. Neither a passing relation nor an
observed return is an intent verdict: existing ``premises.decide_records`` owns
that decision. The pure file reader still cannot materialize this relation.

This module imports only the standard library and, at the execution boundary,
Detective. The worker loads this EXACT file by path, so a separately configured
engine interpreter need not have Uroboros installed. No learning dependency or
alternate evaluator is introduced.

``typed_returns(root, owner, calls, source_sha256)`` uses a fresh sandbox
worker and an empty cache prefix to replay up to ``MAX_TYPE_CALLS`` distinct
literal calls of one certified module-level function. The caller retains the
pin identity. The observer checks the source around the replay and records exact
built-in return kinds, with a named unread response when evidence is missing.

The load intentionally does not use ``engine._load_original``: that helper
deletes bytecode caches, which the speculative write guard correctly refuses.
The owner import keeps writes guarded and disables bytecode writes, just as
Detective's ``property_holds`` does. The worker keeps an empty temporary
``sys.pycache_prefix`` through verification and observation, so normal import
cannot borrow an existing stale pyc; existing caches are untouched. This API
requires that fresh import context and refuses changed source/pin identities;
it is not a general cache-refresh API.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import importlib
import inspect
import math
import sys
from pathlib import Path
from typing import Any

FORMAT = "uroboros.junction-observation/1"
WALL_SECONDS = 2.0
STEP_CAP = 10_000
MAX_LITERAL = 4096
MAX_NODES = 256
MAX_DEPTH = 16
MAX_TYPE_CALLS = 16


def _unread(code: str, provenance: dict | None = None) -> dict:
    return {"status": "unread", "code": f"boundary:{code}", **({"provenance": provenance} if provenance is not None else {})}


def _literal_code(value: Any, depth: int = 0, remaining: list | None = None) -> str | None:
    """Bound the exact built-in literal family before rendering; subclasses do not qualify."""
    remaining = [MAX_NODES] if remaining is None else remaining
    remaining[0] -= 1
    if remaining[0] < 0 or depth > MAX_DEPTH:
        return "literal_limit"
    kind = type(value)
    if value is None or kind is bool:
        return None
    if kind is int:
        return None if value.bit_length() <= MAX_LITERAL else "literal_limit"
    if kind is float:
        return None if math.isfinite(value) else "literal_unsupported"
    if kind in (str, bytes):
        return None if len(value) <= MAX_LITERAL else "literal_limit"
    if kind not in (tuple, list, dict, set):
        return "literal_unsupported"
    if len(value) > MAX_NODES:
        return "literal_limit"
    children = (*value.keys(), *value.values()) if kind is dict else value
    for child in children:
        code = _literal_code(child, depth + 1, remaining)
        if code:
            return code
    return None


def _literal(node: ast.AST) -> object:
    """Only literal syntax, never a constructor, name, unpacking or executable expression."""
    allowed = (ast.Constant, ast.Tuple, ast.List, ast.Set, ast.Dict, ast.UnaryOp, ast.USub, ast.UAdd, ast.Load)
    if any(not isinstance(part, allowed) for part in ast.walk(node)):
        raise ValueError("literal_unsupported")
    value = ast.literal_eval(node)
    code = _literal_code(value)
    if code or len(repr(value)) > MAX_LITERAL:
        raise ValueError(code or "literal_limit")
    return value


def boundary_calls(assertion_code: object, owner: object) -> dict:
    """Recognize the exact producer's boundary relation without executing its calls or assertion."""
    if not isinstance(owner, str) or "::" not in owner or not owner.rpartition("::")[2].isidentifier():
        return _unread("owner")
    if not isinstance(assertion_code, str) or len(assertion_code) > MAX_LITERAL * 2:
        return _unread("syntax")
    try:
        body = ast.parse(assertion_code).body
    except (SyntaxError, ValueError, RecursionError):
        return _unread("syntax")
    if len(body) != 3:
        return _unread("form")
    assertion = body[2]
    if not (
        isinstance(assertion, ast.Assert)
        and isinstance(assertion.test, ast.Compare)
        and len(assertion.test.ops) == 1
        and isinstance(assertion.test.ops[0], ast.NotEq)
        and isinstance(assertion.test.left, ast.Name)
        and assertion.test.left.id == "result_at"
        and len(assertion.test.comparators) == 1
        and isinstance(assertion.test.comparators[0], ast.Name)
        and assertion.test.comparators[0].id == "result_before"
    ):
        return _unread("form")
    calls = []
    try:
        if assertion.msg is not None:
            _literal(assertion.msg)
        for statement, name in zip(body[:2], ("result_at", "result_before"), strict=True):
            if not (isinstance(statement, ast.Assign) and len(statement.targets) == 1 and isinstance(statement.targets[0], ast.Name) and statement.targets[0].id == name and isinstance(statement.value, ast.Call)):
                return _unread("form")
            call = statement.value
            if not isinstance(call.func, ast.Name) or call.func.id != owner.rpartition("::")[2]:
                return _unread("target")
            if any(keyword.arg is None for keyword in call.keywords) or len({keyword.arg for keyword in call.keywords}) != len(call.keywords):
                return _unread("arguments")
            calls.append({"source_call": ast.unparse(call), "args": tuple(_literal(arg) for arg in call.args), "kwargs": {keyword.arg: _literal(keyword.value) for keyword in call.keywords}})
    except (ValueError, TypeError, SyntaxError, RecursionError):
        return _unread("literal_arguments")
    return {"status": "recognized", "calls": calls}


class _Invocation:
    """Carry keywords through Detective's positional observer while retaining its target-code budget."""

    def __init__(self, target, return_types: list[type] | None = None):
        self.__wrapped__ = target
        self._return_types = return_types

    def __call__(self, args, kwargs):
        result = self.__wrapped__(*args, **kwargs)
        if self._return_types is not None:
            self._return_types.append(type(result))
        return result


def _canonical_call(target, name: str, call: dict) -> str:
    """Name supplied arguments where the real signature permits; never insert omitted defaults."""
    signature = inspect.signature(target, follow_wrapped=False)
    if any(p.kind in (p.VAR_POSITIONAL, p.VAR_KEYWORD) for p in signature.parameters.values()):
        raise ValueError("signature")
    bound = signature.bind(*call["args"], **call["kwargs"])
    pieces = [repr(value) if signature.parameters[key].kind == inspect.Parameter.POSITIONAL_ONLY else f"{key}={value!r}" for key, value in bound.arguments.items()]
    return f"{name}({', '.join(pieces)})"


def _load_target(root: str, module: str, name: str):
    """Use the same import paths and bytecode-write policy as Detective.property_holds."""
    from Detective.engine import _suite_path

    added = [path for path in _suite_path(root) if path not in sys.path]
    sys.path[:0] = added
    bytecode_writes = sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        return getattr(importlib.import_module(module), name, None)
    finally:
        sys.dont_write_bytecode = bytecode_writes
        for path in added:
            if path in sys.path:
                sys.path.remove(path)


def _point(target, call: dict, provenance: dict, *, typed: bool = False) -> dict:
    """Retain one actual literal return before the next invocation can mutate it."""
    from Detective.capture import ObservationIncomplete
    from Detective.equivalence import _ObservedOutcome, _outcome

    snapshots: list = []
    effects: list = []
    return_types: list[type] | None = [] if typed else None
    try:
        outcome = _outcome(_Invocation(target, return_types), (call["args"], call["kwargs"]), timeout_s=WALL_SECONDS, cap=STEP_CAP, observations=snapshots, refused_effects=effects)
    except ObservationIncomplete as exc:
        return _unread(f"observation:{exc.code}", provenance)
    except Exception as exc:  # noqa: BLE001 — an engine fault is not a return value
        return _unread(f"observation:{type(exc).__name__}", provenance)
    if not isinstance(outcome, str):
        return _unread("observation_invalid", provenance)
    provenance = {**provenance, "engine_outcome": outcome, "refused_effects": effects}
    if outcome.startswith("<raised"):
        return _unread("raised_unsupported", provenance)
    if len(snapshots) != 1:
        return _unread("observation_unavailable", provenance)
    snapshot = snapshots[0]
    if not isinstance(snapshot, _ObservedOutcome):
        return _unread("observation_invalid", provenance)
    code = _literal_code(snapshot.value)
    if code:
        return _unread(code, provenance)
    rendered = repr(snapshot.value)
    if len(rendered) > MAX_LITERAL:
        return _unread("literal_limit", provenance)
    if rendered != outcome or snapshot.outcome != outcome:
        return _unread("observation_mismatch", provenance)
    record = {"call": provenance["canonical_call"], "observed": {"returns": rendered}, "provenance": provenance}
    if return_types is not None:
        if len(return_types) != 1 or return_types[0] is not type(snapshot.value):
            return _unread("observation_type_mismatch", provenance)
        record["result_type"] = type(snapshot.value).__name__
    return record


def _type_unread(code: str) -> dict:
    return {"status": "unread", "code": f"result_type:{code}"}


def _type_call(source: str, target, name: str) -> dict:
    try:
        call = ast.parse(source, mode="eval").body
    except (SyntaxError, ValueError, RecursionError):
        return _type_unread("syntax")
    if not isinstance(call, ast.Call) or not isinstance(call.func, ast.Name) or call.func.id != name:
        return _type_unread("target")
    if len(call.args) + len(call.keywords) > MAX_NODES:
        return _type_unread("arguments")
    if any(key.arg is None for key in call.keywords) or len({key.arg for key in call.keywords}) != len(call.keywords):
        return _type_unread("arguments")
    try:
        bound = {
            "args": tuple(_literal(arg) for arg in call.args),
            "kwargs": {key.arg: _literal(key.value) for key in call.keywords},
        }
    except (ValueError, TypeError, SyntaxError, RecursionError):
        return _type_unread("literal_arguments")
    try:
        canonical = _canonical_call(target, name, bound)
    except (TypeError, ValueError):
        return _type_unread("signature")
    point = _point(target, bound, {"canonical_call": canonical}, typed=True)
    if point.get("status") == "unread":
        return _type_unread(point["code"].removeprefix("boundary:"))
    return {"call": source, "observed": point["observed"], "result_type": point["result_type"]}


def typed_returns(root: str, owner: str, calls: list[str], source_sha256: str) -> dict:
    """Replay bounded literal calls under the caller's existing sandbox and fresh cache prefix."""
    from Detective.converge import _bounded_work
    from Detective.synthesis.oracle_light import importable_module

    if not isinstance(root, str) or not Path(root).is_absolute():
        return _type_unread("root")
    if not isinstance(owner, str) or owner.count("::") != 1:
        return _type_unread("owner")
    module, _, name = owner.rpartition("::")
    relative = Path(module)
    if not name.isidentifier() or relative.is_absolute() or ".." in relative.parts or relative.suffix != ".py":
        return _type_unread("owner")
    if not isinstance(calls, list) or not all(isinstance(call, str) for call in calls):
        return _type_unread("calls")
    if not 0 < len(calls) <= MAX_TYPE_CALLS or any(len(call) > MAX_LITERAL for call in calls):
        return _type_unread("call_limit")
    if not isinstance(source_sha256, str) or len(source_sha256) != 64 or any(c not in "0123456789abcdef" for c in source_sha256):
        return _type_unread("source_digest")
    try:
        base = Path(root).resolve(strict=True)
        if not base.is_dir():
            return _type_unread("root")
        path = (base / relative).resolve(strict=True)
        if not path.is_relative_to(base) or not path.is_file() or path.suffix != ".py":
            return _type_unread("path")
        if hashlib.sha256(path.read_bytes()).hexdigest() != source_sha256:
            return _type_unread("source_changed")
    except (OSError, RuntimeError, ValueError):
        return _type_unread("source_unavailable")
    try:
        module_name = importable_module(module, str(base))
        if module_name in sys.modules:
            return _type_unread("owner_preloaded")
        target = _bounded_work(lambda: _load_target(str(base), module_name, name), WALL_SECONDS, phase="result_type_load")
        if not inspect.isfunction(target) or Path(target.__code__.co_filename).resolve() != path or target.__code__.co_qualname != name:
            return _type_unread("target_unavailable")
    except Exception as exc:  # noqa: BLE001 — a load failure supplies no result type
        return _type_unread(f"load:{getattr(exc, 'code', type(exc).__name__)}")
    records = {call: _type_call(call, target, name) for call in dict.fromkeys(calls)}
    try:
        if (base / relative).resolve(strict=True) != path or hashlib.sha256(path.read_bytes()).hexdigest() != source_sha256:
            return _type_unread("source_changed")
    except (OSError, RuntimeError, ValueError):
        return _type_unread("source_unavailable")
    return {"status": "observed", "source_sha256": source_sha256, "records": records}


def observe(root: str, owner: str, prop: dict, pin: dict) -> dict:
    """Materialize only a revalidated, byte-corresponding relation; return observations or named unread."""
    from Detective.converge import _bounded_work
    from Detective.synthesis.oracle_light import _import_line

    if not isinstance(prop, dict) or not isinstance(pin, dict):
        return _unread("property")
    parsed = boundary_calls(prop.get("assertion_code"), owner)
    if parsed["status"] != "recognized":
        return parsed
    if prop.get("needs_oracle"):
        return _unread("needs_oracle")
    base = Path(root).resolve()
    module, _, name = owner.rpartition("::")
    path = (base / module).resolve()
    pin_path = (base / str(pin.get("path", ""))).resolve()
    if not path.is_relative_to(base) or path.suffix != ".py" or not pin_path.is_relative_to(base):
        return _unread("path")
    try:
        setup = ast.parse(prop.get("setup_code", ""))
        expected = ast.parse(_import_line(module, name, str(base)))
        if ast.dump(setup) != ast.dump(expected):
            return _unread("setup")
        source_bytes = path.read_bytes()
        source = source_bytes.decode("utf-8")
        source_digest = hashlib.sha256(source_bytes).hexdigest()
        if source_digest != pin.get("source_sha256"):
            return _unread("source_changed")
        if hashlib.sha256(pin_path.read_bytes()).hexdigest() != pin.get("sha256"):
            return _unread("pin_changed")
        import_node = expected.body[0]
        if not isinstance(import_node, ast.ImportFrom) or not isinstance(import_node.module, str):
            return _unread("setup")
        module_name = import_node.module
        target = _bounded_work(lambda: _load_target(str(base), module_name, name), WALL_SECONDS, phase="boundary_load")
        if not inspect.isfunction(target) or Path(target.__code__.co_filename).resolve() != path or target.__code__.co_qualname != name:
            return _unread("target_unavailable")
        calls = [{**call, "canonical_call": _canonical_call(target, name, call)} for call in parsed["calls"]]
    except Exception as exc:  # noqa: BLE001 — loading/binding failed, not a negative intent verdict
        code = getattr(exc, "code", type(exc).__name__)
        return _unread(f"load:{code}")
    provenance = {"format": FORMAT, "kind": "fresh_engine_observation", "observer": "Detective.equivalence._outcome", "owner": owner, "source": source, "source_sha256": source_digest, "pin": copy.deepcopy(pin), "property": copy.deepcopy(prop), "limits": {"wall_seconds": WALL_SECONDS, "step_cap": STEP_CAP, "literal_characters": MAX_LITERAL}}
    records = []
    for index, call in enumerate(calls):
        point = _point(target, call, {**provenance, "call_index": index, "source_call": call["source_call"], "canonical_call": call["canonical_call"]})
        if point.get("status") == "unread":
            return {**point, "prior_observations": records}
        records.append(point)
    try:
        if hashlib.sha256(path.read_bytes()).hexdigest() != source_digest:
            return _unread("source_changed", provenance)
        if hashlib.sha256(pin_path.read_bytes()).hexdigest() != pin.get("sha256"):
            return _unread("pin_changed", provenance)
    except OSError:
        return _unread("source_unavailable", provenance)
    return {"status": "observed", "records": records}
