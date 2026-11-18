"""Run the selected contract's tests against its assembled module bindings.

check(unit, layout, cli, delivery) returns a sandboxed integration record. It
rebinds only the generated test imports. Authored and derived observations run
unchanged. The CLI's arity check separately observes exit status and both
streams. When return_type is declared, teaching checks every decided return
before the smoke sample is selected. The public import must expose that
annotation and return the exact built-in type at each successful observation.
Function mutation certificates continue to identify their selected
source unit. Held-out end-user acceptance is a separate campaign measurement.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from . import contract, detective

_API = """
import importlib, json, sys
fn = getattr(importlib.import_module(sys.argv[1]), sys.argv[2])
required = {"int": int, "str": str}.get(sys.argv[4]) if len(sys.argv) == 5 else None
try:
    returned = fn(sys.argv[3])
except Exception as error:
    result = {"kind": "raises", "value": type(error).__name__, "builtin": type(error) is ValueError}
else:
    if required is not None and type(returned) is not required:
        result = {"kind": "wrong_type", "type": type(returned).__name__}
    else:
        result = {"kind": "returns", "value": returned, "type": type(returned).__name__}
if required is not None:
    annotation = fn.__annotations__.get("return")
    result["annotation_matches"] = annotation is required or (type(annotation) is str and annotation == required.__name__)
print(json.dumps(result, ensure_ascii=True, allow_nan=False))
"""


def _public_case(observe, cli, case):
    flags = ["-E", "-s", "-S", "-B", "-X", "utf8"]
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


def check(unit: dict, layout: dict, cli: dict, delivery: Path, *, parent=None) -> dict:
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
        env = {**os.environ, "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "PYTHONDONTWRITEBYTECODE": "1"}
        env.pop("PYTEST_ADDOPTS", None)
        def observe(args):
            argv = detective.sandboxed([sys.executable, *args], work)
            if argv[0] != detective.SANDBOX_EXEC:
                return {"code": "project:sandbox_unavailable"}
            try:
                run = subprocess.run(argv, cwd=work, env=env, stdin=subprocess.DEVNULL, capture_output=True, timeout=45, check=False)
            except subprocess.TimeoutExpired:
                return {"code": "project:integration_timeout"}
            try:
                return {"exit": run.returncode, "stdout": run.stdout.decode(), "stderr": run.stderr.decode()}
            except UnicodeDecodeError:
                return {"code": "project:integration_invalid_utf8", "exit": run.returncode}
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
            original_tests = "\n\n".join([f"from {cli['module']} import {cli['function']}",
                                          entry["intent_test"]["source"], contract._derived_tests(entry)])
            (suite / "test_parent.py").write_text(original_tests)
            parent_intent = observe(["-I", "-B", "-c", bootstrap, "obligations/test_parent.py"])
            receipt["parent_intent"] = parent_intent
            if parent_intent.get("exit") != 0:
                return {"outcome": "refused", "code": parent_intent.get("code", "project:parent_intent_failed"), **receipt}
            prior = project_examples.examples(parent, cli["function"], return_type=cli.get("return_type"))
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
