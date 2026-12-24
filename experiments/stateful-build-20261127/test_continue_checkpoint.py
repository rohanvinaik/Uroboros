"""--prepare checks the frozen L3 selection independently and prepares L4 without any model call.

The evidence is the original native Integer Container sitting, read in place (its receipts hold absolute
paths), and the CodeSignal practice replica for unlocks and grades. The tests skip where either is absent.
They never start a build: any ``uroboros`` command would fail them.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import continue_checkpoint
import pytest
import run

PRACTICE = Path(os.environ.get("UROBOROS_PRACTICE", Path.home() / "Projects/CodeSignal_Practice"))
PRIOR = run.ROOT / ".detective/campaigns/native-stateful-4b-02/integer_container"
TASK = "integer_container"
L3_SOURCE = "fd1964d6ea5ab0661a2a3afce98828027e2f1b1f10d703a977d26e0261919d62"

needs_evidence = pytest.mark.skipif(
    not (PRACTICE / ".venv/bin/python").exists() or not (PRIOR / "result.json").is_file(),
    reason="needs the practice replica and the original frozen sitting in place",
)


@pytest.fixture
def practice(monkeypatch):
    """Import the replica's modules for one test and leave sys.path and sys.modules as they were."""
    before = set(sys.modules)
    monkeypatch.setattr(sys, "path", [str(PRACTICE), *sys.path])
    from app import workspace
    from app.problems import load

    yield workspace, load(TASK)
    for name in set(sys.modules) - before:
        if name.split(".")[0] in ("app", "tools"):
            del sys.modules[name]


def no_build(monkeypatch):
    commands = []
    real = subprocess.run

    def watch(command, *args, **kwargs):
        commands.append(command)
        assert not str(command[0]).endswith("uroboros"), command
        return real(command, *args, **kwargs)

    monkeypatch.setattr(subprocess, "run", watch)
    return commands


@needs_evidence
def test_prepare_regrades_l3_and_stops_before_any_build(tmp_path, monkeypatch, practice):
    commands = no_build(monkeypatch)
    out = tmp_path / "prepared"
    argv = ["continue_checkpoint.py", "--practice", str(PRACTICE), "--prior", str(PRIOR), "--task", TASK]
    monkeypatch.setattr(sys, "argv", [*argv, "--out", str(out), "--prepare"])
    assert continue_checkpoint.main() == 0
    result = json.loads((out / "result.json").read_text())
    assert result["outcome"] == "prepared"
    assert result["levels"] == [{"outcome": "prepared", "level": 4}]
    assert result["prior"]["source_sha256"] == L3_SOURCE
    # Observed here: each earlier level's unlock was independently regraded on the frozen bytes.
    assert [u["level"] for u in result["unlocks"]] == [1, 2, 3]
    assert all(u["source_sha256"] == L3_SOURCE for u in result["unlocks"])
    assert all(row["passed"] == row["total"] > 0 for u in result["unlocks"] for row in u["tests"])
    entry = json.loads((out / "L4/input.json").read_text())
    assert entry["level"] == 4 and entry["starter_sha256"] == L3_SOURCE
    assert [c for c in entry["command"] if c.endswith("_tests.py")] == [
        str(out / f"workspaces/{TASK}/tests/level_{n}_tests.py") for n in (1, 2, 3, 4)
    ]
    assert not (out / "L4/build").exists()
    assert not any(str(c[0]).endswith("uroboros") for c in commands)


@needs_evidence
@pytest.mark.parametrize(
    ("path", "edit", "message"),
    [
        ("result.json", lambda d: d["levels"][2].update(selected_sha256="0" * 64), "source receipts disagree"),
        ("result.json", lambda d: d["levels"][2].update(outcome="external_grade_failed"), "did not unlock"),
        ("result.json", lambda d: d.update(passed_levels=2), "Wrong native sitting"),
    ],
)
def test_a_prior_receipt_that_does_not_support_the_selection_is_refused(monkeypatch, practice, path, edit, message):
    _, problem = practice
    original = continue_checkpoint.read

    def tampered(file):
        data = original(file)
        if file.name == path:
            edit(data)
        return data

    monkeypatch.setattr(continue_checkpoint, "read", tampered)
    with pytest.raises(ValueError, match=message):
        continue_checkpoint.checkpoint(PRIOR, problem)


@needs_evidence
def test_the_untouched_checkpoint_binds_the_l3_selection(practice):
    _, problem = practice
    source, origin = continue_checkpoint.checkpoint(PRIOR, problem)
    assert origin["source_sha256"] == run.digest(source) == L3_SOURCE
    assert source.parent.name == "candidate" and sorted(origin["level_receipts"]) == ["L1", "L2", "L3"]
