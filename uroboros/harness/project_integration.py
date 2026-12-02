"""Run the selected contract's tests against its assembled module bindings.

check(unit, layout, cli, delivery) returns a sandboxed integration record. It
rebinds only the generated test imports. Authored and derived observations run
unchanged. The CLI's arity check separately observes exit status and both
streams. When return_type is declared, teaching checks every decided return
before the smoke sample is selected. The public import must expose that
annotation and return the exact built-in type at each successful observation.
Function mutation certificates continue to identify their selected
source unit. Held-out end-user acceptance is a separate campaign measurement.

check_semantic observes declaration-bound calls in fresh snapshots, grades
their exact typed returns against allowed sets, and carries unavailable
observations alongside measured outcomes.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from functools import partial
from pathlib import Path

from . import contract, detective

_PUBLIC_FLAGS = ("-E", "-s", "-S", "-B", "-X", "utf8")
_API = """
import importlib, json, sys
fn = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])
semantic = len(sys.argv) == 6 and sys.argv[5] == "semantic"
required = {"int": int, "str": str}.get(sys.argv[4]) if len(sys.argv) >= 5 else None
call = json.loads(sys.argv[3]) if semantic else {"args": [sys.argv[3]], "kwargs": {}}
try:
    returned = fn(*call["args"], **call["kwargs"])
except Exception as error:
    result = {"kind": "raises", "value": type(error).__name__, "builtin": type(error) is ValueError}
else:
    if required is not None and type(returned) is not required:
        result = {"kind": "wrong_type", "type": type(returned).__name__}
    elif semantic and all(type(returned) is not kind for kind in (str, int, bool, float, type(None))):
        result = {"kind": "wrong_type", "type": type(returned).__name__}
    elif semantic and type(returned) is float and not -float("inf") < returned < float("inf"):
        result = {"kind": "wrong_value", "type": "float", "value": repr(returned)}
    else:
        result = {"kind": "returns", "value": returned, "type": type(returned).__name__}
if required is not None:
    annotation = fn.__annotations__.get("return")
    result["annotation_matches"] = annotation is required or (type(annotation) is str and annotation == required.__name__)
print(json.dumps(result, ensure_ascii=True, allow_nan=False))
"""


def _environment():
    env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1"}
    env.pop("PYTEST_ADDOPTS", None)
    return env


def _observe(work, env, args):
    argv = detective.sandboxed([sys.executable, *args], work)
    if argv[0] != detective.SANDBOX_EXEC:
        return {"code": "project:sandbox_unavailable"}
    try:
        run = subprocess.run(argv, cwd=work, env=env, stdin=subprocess.DEVNULL,
                             capture_output=True, timeout=45, check=False)
    except subprocess.TimeoutExpired:
        return {"code": "project:integration_timeout"}
    try:
        return {"exit": run.returncode, "stdout": run.stdout.decode(), "stderr": run.stderr.decode()}
    except UnicodeDecodeError:
        return {"code": "project:integration_invalid_utf8", "exit": run.returncode}


def _public_case(observe, cli, case):
    flags = _PUBLIC_FLAGS
    module, fn, arg = cli["module"], cli["function"], case["argument"]
    return_type = cli.get("return_type")
    api = observe([*flags, "-c", _API, module, fn, arg, *([return_type] if return_type is not None else [])])
    command = observe([*flags, "-m", module, arg])
    if case["kind"] == "raises":
        value = {"kind": "raises", "value": case["name"], "builtin": True}
        cli_expected = {"exit": cli["error_exit"], "stdout": "", "stderr": cli["error_text"] + "\n"}
    else:
        value = {"kind": "returns", "value": case["value"], "type": return_type or type(case["value"]).__name__}
        cli_expected = {"exit": 0, "stdout": str(case["value"]) + "\n", "stderr": ""}
    if return_type is not None:
        value["annotation_matches"] = True
    api_expected = {"exit": 0, "stdout": json.dumps(value, ensure_ascii=True) + "\n", "stderr": ""}
    return {"case": case, "api": api, "command": command, "passed": api == api_expected and command == cli_expected}


def _sha(data):
    return hashlib.sha256(data).hexdigest()


def _observer_basis():
    executable = Path(sys.executable).resolve()
    sandbox = shutil.which(detective.SANDBOX_EXEC)
    return {
        "mode": "project.public-call/1", "flags": list(_PUBLIC_FLAGS),
        "program": _sha(_API.encode()), "adapter": _sha(Path(__file__).read_bytes()),
        "runtime": {"executable": str(executable), "sha256": _sha(executable.read_bytes()),
                    "version": sys.version},
        "sandbox": {"command": detective.SANDBOX_EXEC,
                    "sha256": _sha(Path(sandbox).read_bytes()) if sandbox else None,
                    "adapter": _sha(Path(detective.__file__).read_bytes())},
    }


def _typed_equal(observed, expected):
    if type(observed) is not type(expected):
        return False
    return observed.hex() == expected.hex() if type(observed) is float else observed == expected


def _semantic_call(work, cli, execution):
    try:
        wire = json.dumps(execution, ensure_ascii=True, allow_nan=False)
        result = _observe(work, _environment(), [*_PUBLIC_FLAGS, "-c", _API, cli["module"], cli["function"],
                                                 wire, cli.get("return_type", ""), "semantic"])
    except OSError as exc:
        return None, {"code": "project:observer_launch_unavailable", "errno": exc.errno}
    if "code" in result:
        return None, {"code": result["code"]}
    if result.get("exit") != 0 or result.get("stderr"):
        return None, {"code": "project:observer_process_failed", "exit": result.get("exit")}
    try:
        observed = json.loads(result["stdout"])
    except (ValueError, KeyError, RecursionError):
        observed = None
    if not isinstance(observed, dict) or observed.get("kind") not in ("returns", "raises", "wrong_type", "wrong_value"):
        return None, {"code": "project:observer_invalid_outcome"}
    if observed["kind"] == "returns" and ("value" not in observed
            or type(observed["value"]) not in (str, int, bool, float, type(None))
            or observed.get("type") != type(observed["value"]).__name__):
        return None, {"code": "project:observer_invalid_outcome"}
    return observed, None


def check_semantic(cli, delivery, *, files, seat, plans):
    """Measure authored return obligations against the exact assembled Python files."""
    receipt = {"code": "project:semantic_checked", "seat": seat, "files": files,
               "source": _sha(json.dumps(files, sort_keys=True).encode()), "measurements": [], "residuals": []}
    unavailable = "project:semantic_observation_unavailable"
    unsupported = "project:semantic_probe_unsupported"
    contradicted = "project:semantic_probe_contradicted"
    try:
        sources = {path.name: path.read_bytes() for path in delivery.glob("*.py") if not path.is_symlink()}
        if not sources or {name: _sha(data) for name, data in sources.items()} != files:
            return {**receipt, "code": unavailable, "residuals": [{"code": "project:semantic_source_changed"}]}
        if detective.sandbox_state() != "sandboxed":
            return {**receipt, "code": unavailable, "residuals": [{"code": "project:sandbox_unavailable"}]}
        receipt["observer"] = _observer_basis()
    except OSError as exc:
        return {**receipt, "code": unavailable,
                "residuals": [{"code": "project:observer_basis_unavailable", "errno": exc.errno}]}
    for plan in plans:
        execution = plan["execution"]
        allowed = plan["allowed"]
        args, kwargs = execution["args"], execution["kwargs"]
        row = {"probe": plan["id"], "plan": plan, "seat": seat, "source": receipt["source"],
               "allowed": allowed, "observed": None}
        if "expected" in plan:
            row["expected"] = plan["expected"]
        receipt["measurements"].append(row)
        if (execution["name"] != cli["function"] or len(args) + len(kwargs) != 1
                or any(type(value) is not str for value in (*args, *kwargs.values()))):
            row.update(code=unsupported, standing="unavailable")
        else:
            # Each probe sees the same source snapshot, not another probe's working files.
            with tempfile.TemporaryDirectory(prefix="uroboros-project-semantic-") as temp:
                work = Path(temp)
                for name, data in sources.items():
                    (work / name).write_bytes(data)
                observed, cause = _semantic_call(work, cli, execution)
            row["observed"] = observed
            if cause is not None:
                row.update(code=unavailable, standing="unavailable", cause=cause)
            elif (observed["kind"] == "returns" and any(_typed_equal(observed["value"], value) for value in allowed)
                  and observed.get("annotation_matches", True) is True):
                row.update(code="project:semantic_probe_passed", standing="passed")
            else:
                row.update(code=contradicted, standing="contradicted")
        if row["standing"] != "passed":
            receipt["residuals"].append(row)
    if receipt["residuals"]:
        receipt["code"] = next((row["code"] for row in receipt["residuals"] if row["code"] == contradicted),
                               receipt["residuals"][0]["code"])
    return receipt


def _retained_parent(parent, cli, retired):
    from . import premises, project_examples, teaching

    qualname, entry = next((name, node) for name, kind, node, _ in contract.elements(parent)
                           if kind == "function" and node["function"] == cli["function"])
    taught = teaching.derive(parent, qualname)
    if isinstance(taught, str) or entry["intent_test"]["source"] != teaching.render(taught):
        return None
    compiled = premises.compile_premises(parent, qualname)
    if isinstance(compiled, str) or any(name not in {row["id"] for row in (*compiled["rules"], *compiled["relations"])}
                                        for name in retired):
        return None
    retained = {**taught, "tests": [test for test in taught["tests"] if test["premise"] not in retired]}
    examples = project_examples._receipt(retained, cli.get("return_type"))
    if examples["code"] == "project:examples_no_success":
        examples = {**examples, "outcome": "ready", "code": "project:retained_parent_examples"}
    return (teaching.render(retained) if retained["tests"] else ""), examples, {"retired": list(retired), "retained": [test["premise"] for test in retained["tests"]]}


def check(unit: dict, layout: dict, cli: dict, delivery: Path, *, parent=None, parent_retired=()) -> dict:
    from . import project_examples

    if detective.sandbox_state() != "sandboxed":
        return {"outcome": "refused", "code": "project:sandbox_unavailable"}
    if "return_type" in cli and cli["return_type"] not in ("int", "str"):
        return {"outcome": "refused", "code": "layout:return_type"}
    examples = project_examples.examples(unit, cli["function"], return_type=cli.get("return_type"))
    if examples["outcome"] != "ready":
        return {"outcome": "refused", "code": examples["code"], "examples": examples}
    imports = [f"from {owner} import {name}" for name, owner in sorted(layout.items())]
    status, tests = contract.render_tests({**unit, "test_imports": imports})
    if status != "ok":
        return {"outcome": "refused", "code": "project:integration_tests", "detail": status}
    with tempfile.TemporaryDirectory(prefix="uroboros-project-integration-") as temp:
        work = Path(temp)
        for source in delivery.glob("*.py"):
            (work / source.name).write_bytes(source.read_bytes())
        # Keep tests outside the application module namespace.
        suite = work / "obligations"
        suite.mkdir()
        (suite / "test_contract.py").write_text(tests)
        observe = partial(_observe, work, _environment())
        # Import the verifier in isolated mode. Application module names become
        # visible only after pytest and its installed dependencies resolve.
        bootstrap = ("import os, sys, pytest; "
                     f"collisions = set({sorted(set(layout.values()) | {cli['module']})!r}).intersection(sys.modules); "
                     "collisions and sys.exit('Verifier module already loaded: ' + repr(sorted(collisions))); "
                     "sys.path.insert(0, os.getcwd()); "
                     "raise SystemExit(pytest.main(['--noconftest', '-p', 'no:cacheprovider', sys.argv[1]]))")
        intent = observe(["-I", "-B", "-c", bootstrap, "obligations/test_contract.py"])
        if intent.get("exit") != 0:
            return {"outcome": "refused", "code": intent.get("code", "project:integration_intent_failed"), "intent": intent}
        command = observe(["-E", "-s", "-S", "-B", "-X", "utf8", "-m", cli["module"]])
        expected = {"exit": cli["error_exit"], "stdout": "", "stderr": cli["error_text"] + "\n"}
        if command != expected:
            return {"outcome": "refused", "code": command.get("code", "project:integration_cli_failed"), "intent": intent, "command": command}
        receipt = {"intent": intent, "command": command}
        suites = [("", examples)]
        if parent is not None:
            entry = next(node for _, kind, node, _ in contract.elements(parent)
                         if kind == "function" and node["function"] == cli["function"])
            retained_tests = entry["intent_test"]["source"]
            if parent_retired:
                preserved = _retained_parent(parent, cli, parent_retired)
                if preserved is None:
                    return {"outcome": "refused", "code": "project:parent_retirement_unavailable", **receipt}
                retained_tests, prior, receipt["parent_obligations"] = preserved
            else:
                prior = project_examples.examples(parent, cli["function"], return_type=cli.get("return_type"))
            original_tests = "\n\n".join([f"from {cli['module']} import {cli['function']}",
                                          retained_tests, contract._derived_tests(entry)])
            if retained_tests.strip() or contract._derived_tests(entry).strip():
                (suite / "test_parent.py").write_text(original_tests)
                parent_intent = observe(["-I", "-B", "-c", bootstrap, "obligations/test_parent.py"])
                receipt["parent_intent"] = parent_intent
                if parent_intent.get("exit") != 0:
                    return {"outcome": "refused", "code": parent_intent.get("code", "project:parent_intent_failed"), **receipt}
            if prior["outcome"] != "ready":
                return {"outcome": "refused", "code": prior["code"], "parent_examples": prior, **receipt}
            suites.append(("parent_", prior))
        for prefix, derived in suites:
            observations = [_public_case(observe, cli, case) for case in derived["cases"]]
            receipt[prefix + "examples"] = derived
            receipt[prefix + "observations"] = observations
            for row in observations:
                if not row["passed"]:
                    cause = row["api"].get("code") or row["command"].get("code") or "project:" + prefix + "public_case_failed"
                    return {"outcome": "refused", "code": cause, **receipt}
        return {"outcome": "checked", "code": "project:integration_checked", **receipt}
