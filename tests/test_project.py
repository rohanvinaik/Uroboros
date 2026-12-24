"""Outer-loop obligations, using the production API and scripted line evidence.

These tests establish persistence and authority transport, not certification or
model capability. The line and proposal transport are replaced where stated;
contract validation and construction identities remain real. No live model,
Detective invocation or mutation measurement is performed.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import pytest

from tests.test_taste_run import source_contract
from uroboros.harness import contract, learning

MODEL = contract.DEFAULT_MODEL


@pytest.fixture
def controller():
    from uroboros.harness import project
    return project


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2))
    return path


@pytest.fixture
def source(tmp_path):
    unit = source_contract()
    assert contract.contract_verdict(unit) == "ok"
    return _write(tmp_path / "source.json", unit)


def _line_result(source, destination, outcome="done", *, why="decompose"):
    played = destination / "round_00"
    played.mkdir(parents=True)
    unit = json.loads(source.read_text())
    _write(played / "contract.json", unit)
    (played / unit["path"]).write_text("# scripted artifact, not certified code\n")
    result = {"outcome": outcome, "played": str(played), "contract": str(played / "contract.json"),
              "rounds": [], "escalated": []}
    if outcome == "done":
        result["admission"] = {"outcome": "checked"}
    elif outcome == "escalated":
        result["escalated"] = [{"function": "polarity", "why": why}]
    _write(destination / "line.json", result)
    return result


def _stub_line(controller, monkeypatch, outcomes=("done",)):
    calls = []

    def execute(source, destination, *args, **kwargs):
        index = len(calls)
        calls.append({"source": source, "destination": destination, "unit": json.loads(source.read_text()),
                      "args": args, "kwargs": kwargs})
        return _line_result(source, destination, outcomes[min(index, len(outcomes) - 1)])

    monkeypatch.setattr(controller.line, "execute_line", execute)
    return calls


@pytest.mark.parametrize("result", [None, [], {}, {"outcome": None}, {"outcome": "escalated", "escalated": []}])
def test_unknown_or_malformed_line_evidence_never_authorizes_a_revision(controller, result):
    action = controller.next_action(result)
    assert action["action"] == "stop"
    assert isinstance(action["code"], str)


@pytest.mark.parametrize("admission", [None, {}, {"outcome": "failed"}, {"outcome": "unchecked"}, []])
def test_done_requires_checked_or_admitted_admission(controller, admission):
    result = {"outcome": "done", "admission": admission}
    assert controller.next_action(result)["action"] == "stop"


@pytest.mark.parametrize("outcome", ["checked", "admitted"])
def test_actual_admission_state_authorizes_done(controller, outcome):
    assert controller.next_action({"outcome": "done", "admission": {"outcome": outcome}})["action"] == "done"


def test_independent_intent_residual_prevents_design_call(controller):
    result = {"outcome": "escalated", "escalated": [
        {"function": "polarity", "why": "decompose"},
        {"function": "caller", "why": "contract_wrong"},
    ]}
    assert controller.next_action(result)["action"] == "stop"


@pytest.mark.parametrize("options", [
    {"design_budget": True}, {"design_budget": -1}, {"design_budget": 9},
    {"inquiry_budget": None}, {"learning_budget": 9}, {"resume": None},
    {"ceiling": True}, {"taste": "yes"}, {"source_expressions": 1},
])
def test_invalid_options_refuse_before_output_or_line(controller, source, tmp_path, monkeypatch, options):
    calls = _stub_line(controller, monkeypatch)
    destination = tmp_path / "out"
    result = controller.run(source, destination, MODEL, **options)
    assert result["outcome"] == "refused"
    assert isinstance(result["code"], str)
    assert calls == []
    assert not destination.exists()


def test_unhashable_model_name_is_named_refusal(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch)
    result = controller.run(source, tmp_path / "out", [])
    assert result["outcome"] == "refused"
    assert calls == []


def test_serialized_path_options_are_paths_when_line_is_invoked(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch)
    memory = _write(tmp_path / "learning.json", learning.empty())
    target = tmp_path / "target"
    result = controller.run(source, tmp_path / "out", MODEL, target=target, learning_memory_file=memory)
    assert result["outcome"] == "done"
    assert calls[0]["kwargs"]["target"] == target.resolve()
    restored = calls[0]["kwargs"]["learning_memory_file"]
    assert isinstance(restored, Path)
    assert json.loads(restored.read_text()) == learning.empty()


def test_finished_resume_does_not_claim_a_new_measurement(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch)
    destination = tmp_path / "out"
    first = controller.run(source, destination, MODEL)
    resumed = controller.run(source, destination, MODEL, resume=True)
    assert first["outcome"] == resumed["outcome"] == "done"
    assert resumed["restored"] is True
    assert len(calls) == 1


def test_changed_selected_artifact_is_refused_on_resume(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch)
    destination = tmp_path / "out"
    assert controller.run(source, destination, MODEL)["outcome"] == "done"
    (calls[0]["destination"] / "round_00" / "unit.py").write_text("tampered\n")
    result = controller.run(source, destination, MODEL, resume=True)
    assert result["outcome"] == "refused"
    assert len(calls) == 1


def test_external_learning_bytes_are_part_of_checkpoint_basis(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch)
    destination = tmp_path / "out"
    memory = _write(tmp_path / "memory.json", learning.empty())
    assert controller.run(source, destination, MODEL, learning_memory_file=memory)["outcome"] == "done"
    memory.write_text(memory.read_text() + "\n")
    result = controller.run(source, destination, MODEL, resume=True, learning_memory_file=memory)
    assert result["outcome"] == "refused"
    assert len(calls) == 1


@pytest.mark.parametrize("changes", [
    {"phase": "invented"}, {"attempts": None}, {"decisions": None},
    {"design_calls": -1}, {"design_calls": True}, {"constructions": []},
    {"phase": "running_line", "attempts": []},
    {"phase": "ready", "current": "../source.json"},
])
def test_malformed_checkpoint_state_never_reaches_line(controller, source, tmp_path, monkeypatch, changes):
    calls = _stub_line(controller, monkeypatch)
    destination = tmp_path / "out"
    controller.run(source, destination, MODEL)
    checkpoint = destination / "project.json"
    state = json.loads(checkpoint.read_text())
    state.update(changes)
    _write(checkpoint, state)
    result = controller.run(source, destination, MODEL, resume=True)
    assert result["outcome"] == "refused"
    assert isinstance(result["code"], str)
    assert len(calls) == 1


@pytest.mark.parametrize("value", [None, [], 1, "checkpoint"])
def test_nonobject_checkpoint_is_named_refusal(controller, source, tmp_path, monkeypatch, value):
    calls = _stub_line(controller, monkeypatch)
    destination = tmp_path / "out"
    controller.run(source, destination, MODEL)
    _write(destination / "project.json", value)
    result = controller.run(source, destination, MODEL, resume=True)
    assert result["outcome"] == "refused"
    assert len(calls) == 1


def test_interrupted_line_is_retained_and_retried_in_new_directory(controller, source, tmp_path, monkeypatch):
    destination = tmp_path / "out"
    seen = []

    def execute(source, out, *args, **kwargs):
        seen.append(out)
        if len(seen) == 1:
            out.mkdir()
            (out / "partial.txt").write_text("retained interrupted evidence")
            raise KeyboardInterrupt
        return _line_result(source, out)

    monkeypatch.setattr(controller.line, "execute_line", execute)
    with pytest.raises(KeyboardInterrupt):
        controller.run(source, destination, MODEL)
    result = controller.run(source, destination, MODEL, resume=True)
    assert result["outcome"] == "done"
    assert [entry["status"] for entry in result["attempts"]] == ["interrupted", "completed"]
    assert seen[0] != seen[1]
    assert (seen[0] / "partial.txt").read_text() == "retained interrupted evidence"


def test_interrupted_proposal_spends_allowance_before_call(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch, ("escalated",))
    proposal_calls = []
    destination = tmp_path / "out"

    def propose(*args, **kwargs):
        proposal_calls.append(1)
        checkpoint = json.loads((destination / "project.json").read_text())
        assert checkpoint["design_calls"] == 1
        assert checkpoint["phase"] == "proposing"
        raise KeyboardInterrupt

    monkeypatch.setattr(controller.design, "propose", propose)
    with pytest.raises(KeyboardInterrupt):
        controller.run(source, destination, MODEL, design_budget=1)
    result = controller.run(source, destination, MODEL, design_budget=1, resume=True)
    assert result["outcome"] == "unresolved"
    assert result["code"] == "design:budget"
    assert len(proposal_calls) == len(calls) == 1
    assert any(item["code"] == "design:interrupted_proposal" for item in result["residuals"])


@pytest.mark.parametrize("kind", ["missing", "foreign", "changed_parent"])
def test_revision_requires_retained_snapshot_with_original_parent_authority(controller, source, tmp_path, monkeypatch, kind):
    seen = []

    def execute(source, out, *args, **kwargs):
        result = _line_result(source, out, "escalated")
        snapshot = Path(result["played"]) / "contract.json"
        if kind == "missing":
            snapshot.unlink()
        elif kind == "foreign":
            foreign = tmp_path / "foreign"
            _write(foreign / "contract.json", json.loads(source.read_text()))
            result["played"] = str(foreign)
            result["contract"] = str(foreign / "contract.json")
        else:
            changed = json.loads(snapshot.read_text())
            changed["body"][0]["doc"]["prose"] = "Different authority"
            _write(snapshot, changed)
        return result

    def propose(*args, **kwargs):
        seen.append(args)
        return {"outcome": "refused", "residuals": [{"code": "test:proposer_reached"}]}

    monkeypatch.setattr(controller.line, "execute_line", execute)
    monkeypatch.setattr(controller.design, "propose", propose)
    result = controller.run(source, tmp_path / "out", MODEL)
    assert result["outcome"] in ("refused", "unresolved")
    assert seen == []


def test_construction_cycle_ignores_changes_to_filled_body(controller, source, tmp_path, monkeypatch):
    original = json.loads(source.read_text())
    revised = copy.deepcopy(original)
    revised["body"][0]["code"] = [{"_type": "Return", "value": {"_type": "Constant", "value": "negative"}}]
    assert controller.design.construction_key(original) == controller.design.construction_key(revised)
    calls = _stub_line(controller, monkeypatch, ("escalated", "done"))
    monkeypatch.setattr(controller.design, "propose", lambda *args, **kwargs: {
        "outcome": "proposed", "contract": revised, "residuals": [], "revision": {"standing": "proposed"},
    })
    result = controller.run(source, tmp_path / "out", MODEL)
    assert result["outcome"] == "unresolved"
    assert result["code"] == "design:repeated_construction"
    assert len(calls) == 1


def test_real_design_proposal_reenters_whole_unit_line(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch, ("escalated", "done"))
    selection = {"shape": "guard_then_compute", "params": {"subject": "clause_sign"}}

    def propose(unit, name, evidence, model_key, **kwargs):
        return controller.design.apply(unit, name, selection)

    monkeypatch.setattr(controller.design, "propose", propose)
    result = controller.run(source, tmp_path / "out", MODEL)
    assert result["outcome"] == "done", result
    assert len(calls) == 2
    assert calls[0]["unit"]["body"][0]["premises"] == calls[1]["unit"]["body"][0]["premises"]
    assert calls[0]["unit"]["body"][0]["intent_test"] == calls[1]["unit"]["body"][0]["intent_test"]
    assert calls[1]["unit"]["body"][0]["code"] is None
    assert result["attempts"][-1]["result"]["admission"]["outcome"] == "checked"
