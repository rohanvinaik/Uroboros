"""Fixed empty paths constrain authored, proposed and restored constructions."""

import copy
import importlib.metadata
import json

import pytest

from tests.test_scaffold_empty_path import covered_unit
from uroboros.harness import contract, design, line, model, project

CODE = "scaffold:fixed_empty_path_contradiction"
SELECTION = {"shape": "scan_merge", "params": {"items": "intervals", "fields": 2}}


def test_empty_path_warrant_reaches_authoring_design_and_line(tmp_path, monkeypatch):
    supplied = covered_unit()
    [slip] = contract._authoring_slips(supplied)
    assert slip["code"] == CODE
    warrant = json.loads(slip["detail"])["warrant"]
    assert warrant["standing"] == "structural_derivation"
    assert warrant["record"]["observed"] == {"returns": "[]"}
    assert contract._authoring_slips(supplied, check_scaffolds=False) == []
    assert SELECTION not in design.choice_form(supplied, "covered_length")["enum"]
    refused = design.apply(supplied, "covered_length", SELECTION)
    assert refused["outcome"] == "refused" and refused["contract"] is None
    assert refused["residuals"][0]["code"] == CODE
    source = tmp_path / "contract.json"
    source.write_text(json.dumps(supplied))
    monkeypatch.setattr(model, "chat", lambda *args, **kwargs: pytest.fail("No writer before applicability"))
    result = line.execute_line(source, tmp_path / "line", contract.LINE_MODEL, "local", 1)
    assert result["played"] is None and result["rounds"] == []
    assert project.next_action(result)["action"] == "propose"
    proposed = design.apply(supplied, "covered_length", {"shape": "guard_then_compute", "params": {"subject": "intervals"}})
    assert proposed["outcome"] == "proposed"
    assert contract._authoring_slips(proposed["contract"]) == []


def test_installed_project_routes_and_restores_empty_path_warrant(tmp_path, monkeypatch):
    source, out = tmp_path / "contract.json", tmp_path / "project"
    source.write_text(json.dumps(covered_unit()))
    calls = []

    def chat(endpoint, payload, timeout_s, api="openai"):
        calls.append(copy.deepcopy(payload))
        context = json.loads(payload["messages"][0]["content"])
        assert context["evidence"]["why"] == CODE
        assert SELECTION not in payload["format"]["properties"]["answer"]["enum"]
        return json.dumps({"answer": design.ABSTAIN}), {}

    monkeypatch.setattr(model, "chat", chat)
    entry = importlib.metadata.entry_points(group="console_scripts")["uroboros"].load()
    argv = ["--model", contract.LINE_MODEL, "project", str(source), "--out", str(out), "--design-budget", "1"]
    assert entry(argv) == 1
    state = json.loads((out / "project.json").read_text())
    assert state["design_calls"] == len(calls) == 1
    assert state["code"] == "design:proposal_refused"
    assert state["attempts"][0]["result"]["played"] is None
    assert not list((out / "attempt_00").glob("round_*"))
    assert project._played_contract(out, state) == covered_unit()
    assert entry([*argv, "--resume"]) == 1
    assert len(calls) == 1


@pytest.mark.parametrize("damage", ["missing_warrant", "changed_warrant", "foreign_source", "invented_round"])
def test_empty_path_preflight_rejects_changed_evidence(tmp_path, monkeypatch, damage):
    source, out = tmp_path / "contract.json", tmp_path / "project"
    source.write_text(json.dumps(covered_unit()))
    assert project.run(source, out, contract.LINE_MODEL, design_budget=0)["outcome"] == "unresolved"
    state = json.loads((out / "project.json").read_text())
    attempt = copy.deepcopy(state["attempts"][0])
    monkeypatch.setattr(project, "_completed", lambda *args: None)
    if damage == "missing_warrant":
        monkeypatch.setattr(line, "premises_unready", lambda _: [])
    elif damage == "changed_warrant":
        attempt["result"]["escalated"][0]["detail"] = "{}"
    elif damage == "foreign_source":
        attempt["result"]["contract"] = str(source)
    else:
        attempt["result"]["rounds"] = [{"invented": True}]
    with pytest.raises(ValueError, match="design:preflight_"):
        project._played_contract(out, state, attempt)
