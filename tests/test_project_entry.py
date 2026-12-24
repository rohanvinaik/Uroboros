"""Installed command refusals and brief-to-controller wiring, with no live model."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tests.test_build import AGREE, MODEL, _chat, _spec
from uroboros.harness import build as builds
from uroboros.harness import contract, project


def test_build_enters_real_controller_and_retains_the_line_residual(tmp_path, monkeypatch):
    attempts = []

    def play(source, folder, model_key, **options):
        attempts.append(options["source_expressions"])
        folder.mkdir()
        (folder / "contract.json").write_text(source.read_text())
        handback = {"function": "offset", "ending": "transport", "decision": None,
                    "doctor": None, "receivers": ["admission"]}
        (folder / "handbacks.jsonl").write_text(json.dumps(handback) + "\n")
        return {"done": False}

    monkeypatch.setattr(contract, "play", play)
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat(AGREE), design_budget=2, source_expressions=True)
    assert result["outcome"] == "unresolved" and result["stage"] == "project", result
    state = json.loads(Path(result["artifacts"]["project"]).read_text())
    assert state == result["project"] and state["code"] == "design:unresolved"
    assert state["line"] == result["line"]
    assert state["line"]["escalated"][0]["why"] == "second_machine_fault"
    assert attempts == [True, True] and state["design_calls"] == 0
    assert state["basis"]["options"]["source_expressions"] is True
    restored = project.run(Path(result["artifacts"]["contract"]), tmp_path / "run/project", MODEL, resume=True,
                           source_expressions=True)
    assert restored["restored"] is True and restored["code"] == state["code"]
    assert len(attempts) == 2


@pytest.mark.parametrize("budget", [-1, 9, True, None, "2"])
def test_build_design_budget_refuses_before_any_output(tmp_path, budget):
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat(), design_budget=budget)
    assert result["outcome"] == "refused" and result["stage"] == "input"
    assert result["residuals"][0]["code"] == "build:design_budget"
    assert not (tmp_path / "run").exists()


@pytest.mark.parametrize("budget", [None, 0, 3])
@pytest.mark.parametrize("source_expressions", [False, True])
def test_build_cli_passes_its_construction_budget(tmp_path, monkeypatch, budget, source_expressions):
    path = tmp_path / "brief.json"
    path.write_text(json.dumps(_spec()))
    captured = []

    def build(*args, **kwargs):
        captured.append(kwargs)
        return {"outcome": "refused", "stage": "input", "residuals": []}

    monkeypatch.setattr(builds, "build", build)
    args = ["build", str(path), "--out", str(tmp_path / "run")]
    if budget is not None:
        args += ["--design-budget", str(budget)]
    if source_expressions:
        args.append("--source-expressions")
    if budget == 0:
        args.append("--operation-frames")
    assert contract.main(args) == 1
    assert captured[0]["design_budget"] == (2 if budget is None else budget)
    assert captured[0]["source_expressions"] is source_expressions
    assert captured[0]["operation_frames"] is (budget == 0)


@pytest.mark.parametrize("data", [None, "null", "[]", "{broken"])
def test_installed_project_command_names_missing_and_malformed_contracts(tmp_path, data):
    source = tmp_path / "contract.json"
    if data is not None:
        source.write_text(data)
    executable = Path(sys.executable).parent / "uroboros"
    result = subprocess.run([str(executable), "--model", MODEL, "project", str(source), "--out", str(tmp_path / "run")],
                            text=True, capture_output=True, check=False)
    assert result.returncode == 2, result.stderr
    receipt = json.loads(result.stdout)
    assert receipt["outcome"] == "refused" and receipt["code"]
    assert not (tmp_path / "run").exists()
