"""Read-only, advisory source observations from installed ty and Ruff.

observe(path, *, support_paths=()) checks a byte-for-byte snapshot in a temporary
project. Explicit support modules are available for import resolution. Neither
candidate nor support code is imported by the harness. Findings carry the target
source hash, each support hash, target Python version and actual analyzer version.
The two instruments report their own standing. Only the target's primary SARIF
locations are projected, with one-based tool-reported line and column values.
"""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory, TemporaryFile
from urllib.parse import unquote, urlsplit

_RULES = "E4,E7,E9,F"
_TOOLS = ("ty", "ruff")
_MAX_REPORT = 2 * 1024 * 1024
_MAX_FINDINGS = 24
_MAX_MESSAGE = 500


def _empty(standing, reason):
    return {
        "standing": standing,
        "reason": reason,
        "version": None,
        "findings": [],
        "omitted": None,
    }


def _finding(record, target):
    physical = record["locations"][0]["physicalLocation"]
    uri = urlsplit(physical["artifactLocation"]["uri"])
    if (
        uri.scheme != "file"
        or uri.netloc
        or Path(unquote(uri.path)).resolve() != target
    ):
        raise ValueError("unexpected_artifact")
    code = record["ruleId"]
    message = record["message"]["text"]
    severity = record["level"]
    region = physical["region"]
    start = {"line": region["startLine"], "column": region["startColumn"]}
    end = {"line": region["endLine"], "column": region["endColumn"]}
    if not all(isinstance(s, str) and s for s in (code, message, severity)):
        raise ValueError("invalid_diagnostic")
    if any(type(n) is not int or n < 1 for n in (*start.values(), *end.values())):
        raise ValueError("invalid_span")
    if (end["line"], end["column"]) < (start["line"], start["column"]):
        raise ValueError("reversed_span")
    return {
        "code": code,
        "path": target.name,
        "severity": severity,
        "message": message[:_MAX_MESSAGE],
        "message_omitted_chars": max(0, len(message) - _MAX_MESSAGE),
        "start": start,
        "end": end,
    }


def _report(data, name, target, exit_code):
    try:
        document = json.loads(data)
        if document["version"] != "2.1.0":
            raise ValueError("unsupported_sarif")
        [run] = document["runs"]
        driver = run["tool"]["driver"]
        version = driver["version"]
        if driver["name"] != name or not isinstance(version, str) or not version:
            raise ValueError("unexpected_driver")
        results = run["results"]
        if not isinstance(results, list) or (not results and exit_code != 0):
            raise ValueError("inconsistent_results")
        findings = [_finding(row, target) for row in results[:_MAX_FINDINGS]]
    except (KeyError, IndexError, TypeError, ValueError, UnicodeError, RecursionError):
        return _empty("incomplete", "invalid_sarif")
    return {
        "standing": "findings" if results else "clean",
        "version": version,
        "exit_code": exit_code,
        "findings": findings,
        "omitted": len(results) - len(findings),
    }


def _run(name, flags, target, scratch):
    binary = shutil.which(name)
    if not binary or not Path(binary).is_absolute():
        return _empty("unavailable", "binary_not_found")
    # Ambient editor, user, and project settings cannot select rules, force a
    # fix, redirect our output, or choose a project environment.
    env = {
        k: str(scratch) for k in ("HOME", "XDG_CONFIG_HOME", "XDG_CACHE_HOME", "TMPDIR")
    }
    env["PATH"] = os.defpath
    try:
        with TemporaryFile() as stdout:
            completed = subprocess.run(
                [binary, "check", *flags, "--output-format", "sarif", str(target)],
                stdin=subprocess.DEVNULL,
                stdout=stdout,
                stderr=subprocess.DEVNULL,
                cwd=scratch,
                env=env,
                timeout=10,
                check=False,
            )
            if completed.returncode not in (0, 1):
                return {
                    **_empty("incomplete", "tool_exit"),
                    "exit_code": completed.returncode,
                }
            if stdout.tell() > _MAX_REPORT:
                return _empty("incomplete", "report_too_large")
            stdout.seek(0)
            return _report(stdout.read(), name, target, completed.returncode)
    except subprocess.TimeoutExpired:
        return _empty("incomplete", "timeout")
    except OSError:
        return _empty("incomplete", "tool_io")


def undefined_reference(receipt, source, filename, site, *, support):
    """Match only an analyzer's actual undefined-reference report at the runtime token."""
    if (receipt.get("source_sha256") != hashlib.sha256(source.encode()).hexdigest()
            or receipt.get("support_sha256") != support):
        return []
    try:
        line = site["line"]
        if line < 1 or site["end_line"] != line:
            return []
        text = source.splitlines()[line - 1].encode()
        start = {"line": line, "column": len(text[:site["column"]].decode()) + 1}
        end = {"line": line, "column": len(text[:site["end_column"]].decode()) + 1}
        if text[site["column"]:site["end_column"]].decode() != site["name"]:
            return []
    except (IndexError, KeyError, TypeError, UnicodeError):
        return []
    matches = []
    for tool, code in (("ruff", "F821"), ("ty", "unresolved-reference")):
        report = receipt.get("tools", {}).get(tool, {})
        if report.get("standing") != "findings" or not report.get("version"):
            continue
        for finding in report["findings"]:
            if (finding["code"] == code and finding["path"] == filename
                    and finding["start"] == start and finding["end"] == end):
                matches.append({"tool": tool, "version": report["version"], **finding})
    return matches


def observe(path, *, support_paths=()):
    """Return per-instrument findings for one source under the recorded basic rules."""
    version = f"{sys.version_info.major}.{sys.version_info.minor}"
    receipt = {
        "scope": "advisory_source_diagnostics",
        "source_sha256": None,
        "support_sha256": {},
        "python_version": version,
        "rules": {"ty": "defaults", "ruff": _RULES},
        "tools": {},
    }
    try:
        source = Path(path)
        if source.suffix != ".py":
            raise ValueError("expected_python_file")
        data = source.read_bytes()
        receipt["source_sha256"] = hashlib.sha256(data).hexdigest()
        with TemporaryDirectory() as folder:
            scratch = Path(folder).resolve()
            project = scratch / "source"
            project.mkdir()
            target = project / source.name
            target.write_bytes(data)
            for given in support_paths:
                support = Path(given)
                copy = project / support.name
                if (
                    support.suffix not in {".py", ".pyi"}
                    or copy.exists()
                    or support.stem == source.stem
                ):
                    raise ValueError("invalid_support")
                contents = support.read_bytes()
                copy.write_bytes(contents)
                receipt["support_sha256"][support.name] = hashlib.sha256(
                    contents
                ).hexdigest()
            config = scratch / "ty.toml"
            config.write_text("")
            flags = {
                "ty": [
                    "--project",
                    str(project),
                    "--config-file",
                    str(config),
                    "--python",
                    sys.base_prefix,
                    "--python-version",
                    version,
                    "--no-respect-ignore-files",
                    "--no-force-exclude",
                ],
                "ruff": [
                    "--isolated",
                    "--no-cache",
                    "--no-fix",
                    "--no-respect-gitignore",
                    "--select",
                    _RULES,
                    "--target-version",
                    "py" + version.replace(".", ""),
                ],
            }
            receipt["tools"] = {
                name: _run(name, flags[name], target, scratch) for name in _TOOLS
            }
    except (TypeError, OSError, ValueError) as error:
        reason = "snapshot_io" if isinstance(error, OSError) else "invalid_snapshot"
        receipt["tools"] = {name: _empty("incomplete", reason) for name in _TOOLS}
    return receipt
