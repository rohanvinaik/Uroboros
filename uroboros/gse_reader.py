"""GSE as a reader source: the structure GSE recovers from one span (docs/RULINGS, 2026-12-04 approval of GSE called as a
subprocess in its own environment, returning JSON, `unread` if it fails or is absent; docs/BUILD_SPEC.md, L2).

Frozen interface (L2, part 2):
    GSE_PROJECT: Path, the GSE checkout (Path.home() / "Projects" / "GSE").
    GseResult(code, propositions, detail): frozen dataclass. code is a gse_reader code: "structured", "partial" or
        "unread". propositions is a tuple of {"kind": str, "commitment": str} dicts, empty when unread. detail says why
        a span is unread, else how many propositions were read.
    SCRIPT: the Python program run inside GSE's environment. It reads the span on stdin, encodes it with GSEEncoder,
        and prints one JSON list of {"kind", "commitment"} objects.
    read_span(text, *, timeout, project=GSE_PROJECT, run=subprocess.run) -> GseResult. It runs
        `uv run --project <project> --locked python -c SCRIPT` with the span on stdin, captured output and the timeout.
        A missing project directory, a failed or absent run, a timeout, output that is not the JSON list, or an empty
        list is "unread". Otherwise "structured" when any proposition is a Conditional or is committed, else "partial".

GSE is a source, not a judge: "structured" is a proposal source (Phase 2L; the per-span reviewer is retired), "unread" carries no evidence.
Standard library only.
"""

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path

GSE_PROJECT: Path = Path.home() / "Projects" / "GSE"

SCRIPT = '''
import contextlib
import io
import json
import sys

from GSE.api import GSEEncoder
from GSE.symbolic import from_trace, resolve, evaluate_tree, propositions, commitment

text = sys.stdin.read()
encoder = GSEEncoder()
try:
    with contextlib.redirect_stdout(io.StringIO()):
        trace = encoder.encode(text)
        tree = evaluate_tree(resolve(from_trace(trace)))
        found = propositions(tree)
    print(json.dumps([{"kind": p.kind, "commitment": commitment(p)} for p in found]))
finally:
    encoder.close()
'''


@dataclass(frozen=True)
class GseResult:
    code: str
    propositions: tuple[dict, ...]
    detail: str


def read_span(text: str, *, timeout: float, project: Path = GSE_PROJECT, run=subprocess.run) -> GseResult:
    if not project.is_dir():
        return _unread(f"GSE project not found at {project}")
    argv = ["uv", "run", "--project", str(project), "--locked", "python", "-c", SCRIPT]
    try:
        completed = run(argv, input=text, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return _unread(f"GSE timed out after {timeout} seconds")
    except OSError as exc:
        return _unread(f"GSE could not be run: {exc}")
    if completed.returncode != 0:
        return _unread(f"GSE exited {completed.returncode}: {_last_line(completed.stderr)}")
    propositions = _propositions(completed.stdout)
    if propositions is None:
        return _unread("GSE output is not a JSON list of propositions")
    if not propositions:
        return _unread("GSE read no propositions")
    code = "structured" if any(_structured(item) for item in propositions) else "partial"
    return GseResult(code, propositions, f"{len(propositions)} propositions read")


def _unread(detail: str) -> GseResult:
    return GseResult("unread", (), detail)


def _last_line(text: str | None) -> str:
    lines = (text or "").strip().splitlines()
    return lines[-1] if lines else ""


def _propositions(stdout: str | None) -> tuple[dict, ...] | None:
    try:
        data = json.loads(stdout or "")
    except ValueError:
        return None
    if not isinstance(data, list):
        return None
    valid = all(isinstance(item, dict) and isinstance(item.get("kind"), str)
                and isinstance(item.get("commitment"), str) for item in data)
    if not valid:
        return None
    return tuple({"kind": item["kind"], "commitment": item["commitment"]} for item in data)


def _structured(item: dict) -> bool:
    return item["kind"] == "Conditional" or item["commitment"] == "committed"
