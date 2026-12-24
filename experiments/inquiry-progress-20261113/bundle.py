"""Location adapter for byte-identical reviewed campaign helpers.

Only filesystem globals are rebound. No environment variable, prompt, return,
model option, acceptance case or measurement rule is changed. The package must
remain inside the selected repository and use its interpreter. Import is inert.
"""

from __future__ import annotations

import hashlib
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SEED_SHA = "6625f2840571a081340aa04e5c02043ed57266ef5fd3fdc13e943c8602aca423"
REQUIRED = frozenset({
    "bundle.py", "run_progress.py", "wire_cli.py", "PLAN.md", "seed.learning.json",
    "helpers/followup.py", "helpers/PLAN.md", "helpers/retained.py", "helpers/postfix.py", "helpers/campaign.py",
    "inputs/run_length_encode.json", "inputs/split_escaped.json", "provenance/inputs.json",
    "provenance/run_length_encode.confirmation.json", "provenance/split_escaped.confirmation.json",
    "provenance/previous-basis.json", "provenance/previous-inquiry-runtime.json",
    "provenance/seed-preparation.json", "provenance/copied-files.json",
    "preparation/acceptance/run_length_encode.py", "preparation/acceptance/split_escaped.py",
    "preparation/acceptance/acceptance_common.py",
})


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def repository():
    for parent in HERE.parents:
        if (parent / "pyproject.toml").is_file() and (parent / "uroboros/harness").is_dir():
            return parent
    raise ValueError("progress:repository_unavailable")


def verify():
    manifest = read(HERE / "manifest.json")
    if (not isinstance(manifest, dict) or manifest.get("format") != "uroboros.inquiry-progress-package/1"
            or not isinstance(manifest.get("files"), dict) or not REQUIRED <= manifest["files"].keys()):
        raise ValueError("progress:manifest_invalid")
    for relative, expected in manifest["files"].items():
        if (not isinstance(relative, str) or not isinstance(expected, str) or len(expected) != 64
                or set(expected) - set("0123456789abcdef")):
            raise ValueError("progress:manifest_invalid")
        part = Path(relative)
        path = HERE / part
        if (part.is_absolute() or part.as_posix() != relative or any(p in (".", "..") for p in part.parts)
                or not path.resolve().is_relative_to(HERE) or any(p.is_symlink() for p in [path, *path.parents] if p.is_relative_to(HERE))
                or digest(path) != expected):
            raise ValueError("progress:package_changed:" + relative)
    if digest(HERE / "seed.learning.json") != SEED_SHA:
        raise ValueError("progress:seed_changed")
    return manifest


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, HERE / relative)
    if spec is None or spec.loader is None:
        raise ValueError("progress:helper_unavailable")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def helpers(repo=None, owned=None):
    verify()
    repo = repository() if repo is None else Path(repo).resolve()
    if not HERE.is_relative_to(repo) or Path(sys.prefix).resolve() != (repo / ".venv").resolve():
        raise ValueError("progress:repository_interpreter_required")
    owned = Path.home() / "Projects/SquishOS/ops/agents/bin/owned-run" if owned is None else Path(owned).resolve()
    if not owned.is_file():
        raise ValueError("progress:owned_run_unavailable")
    base = load("_progress_followup", "helpers/followup.py")
    retained = load("_progress_retained", "helpers/retained.py")
    postfix = load("_progress_postfix", "helpers/postfix.py")
    original_path = list(sys.path)
    try:
        helper = load("_progress_campaign", "helpers/campaign.py")
    finally:
        sys.path[:] = original_path  # discard the copied helper's positional path guess
    base.ROOT, base.PACKAGE = repo, HERE
    postfix.ROOT = repo
    helper.ROOT, helper.OWNED = repo, owned
    helper.PYTHON, helper.CLI = repo / ".venv/bin/python", repo / ".venv/bin/uroboros"
    helper.SCRIPT = HERE / "wire_cli.py"
    return base, retained, postfix, helper


def fixed_inputs(base, helper, out):
    """Validate frozen confirmations at their archived location, without rewriting them."""
    from uroboros.harness import learning, premises

    origins = read(HERE / "provenance/inputs.json")
    inputs = {}
    for task in ("split_escaped", "run_length_encode"):
        source = HERE / "inputs" / (task + ".json")
        receipt_path = HERE / "provenance" / (task + ".confirmation.json")
        receipt, unit = read(receipt_path), read(source)
        if (digest(source) != base.FIXED[task] or receipt.get("status") != "confirmed"
                or receipt.get("contract_sha256") != base.FIXED[task]
                or receipt.get("contract") != origins[task]["confirmed"]
                or helper.contract.contract_verdict(unit) != "ok"):
            raise ValueError("progress:fixed_input_changed:" + task)
        functions = {}
        for name, kind, node, _ in helper.contract.elements(unit):
            if kind != "function":
                continue
            identity = node["premises"]["confirmation"]["confirmer"]
            rows = [r for r in receipt["confirmations"] if r["function"] == name]
            if (premises.state(unit, name) != "known" or len(rows) != 1
                    or rows[0]["identity"] != identity or rows[0]["decision"]["decision"] != "confirm"):
                raise ValueError("progress:fixed_premises_unready:" + name)
            functions[name] = {"state": "known", "identity": identity}
        target = out / "inputs" / source.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        inputs[task] = {"source": str(source), "confirmed": str(source), "copy": str(target),
                        "confirmation": str(receipt_path), "sha256": base.FIXED[task], "functions": functions}
    seed = out / "inputs/learning-seed.json"
    seed.write_bytes((HERE / "seed.learning.json").read_bytes())
    memory = learning.validate(read(seed))
    if digest(seed) != SEED_SHA:
        raise ValueError("progress:seed_changed")
    return inputs, seed.resolve(), {"sha256": SEED_SHA, "rules": len(memory["rules"]),
                                   "scope": "same-task RLE reuse; no held-out or split-derived seed"}
