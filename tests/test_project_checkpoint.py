"""Additional persistence/CLI boundaries; external line evidence is scripted.

These are checkpoint consistency tests, not measurements of a model or engine.
Rehashed adversarial fixtures test internal consistency, not cryptographic trust.
"""

import argparse
import hashlib
import json
from pathlib import Path

import pytest

from tests import test_project as fixtures
from tests.test_project import (
    MODEL,
    _line_result,
    _stub_line,
    _write,
)
from uroboros.harness import contract

controller = fixtures.controller
source = fixtures.source


def _guard(controller, calls):
    def propose(unit, name, evidence, model_key, **kwargs):
        calls.append(1)
        return controller.design.apply(unit, name, {"shape": "guard_then_compute", "params": {"subject": "clause_sign"}})
    return propose


def _two_attempts(controller, source, out, monkeypatch):
    calls = _stub_line(controller, monkeypatch, ("escalated", "done"))
    proposals = []
    monkeypatch.setattr(controller.design, "propose", _guard(controller, proposals))
    result = controller.run(source, out, MODEL)
    assert result["outcome"] == "done", result
    assert len(calls) == 2 and proposals == [1]
    return calls, result


def test_empty_added_imports_are_not_generated_authority(controller, source, tmp_path, monkeypatch):
    seen = []
    proposals = []

    def execute(source, out, *args, **kwargs):
        result = _line_result(source, out, "escalated" if not seen else "done")
        seen.append(out)
        snapshot = Path(result["played"]) / "contract.json"
        unit = json.loads(snapshot.read_text())
        unit["added_imports"] = []
        _write(snapshot, unit)
        return result

    monkeypatch.setattr(controller.line, "execute_line", execute)
    monkeypatch.setattr(controller.design, "propose", _guard(controller, proposals))
    out = tmp_path / "out"
    result = controller.run(source, out, MODEL)
    assert result["outcome"] == "done", result
    assert len(seen) == 2 and proposals == [1]
    assert controller.run(source, out, MODEL, resume=True)["restored"] is True


def test_initial_source_is_read_once_and_that_exact_version_is_bound(controller, source, tmp_path, monkeypatch):
    original_bytes = source.read_bytes()
    replacement = json.loads(original_bytes)
    replacement["doc"] = "A concurrently changed source"
    reads = []
    read = Path.read_bytes

    def read_once(path):
        value = read(path)
        if path == source.resolve():
            reads.append(1)
            _write(source, replacement)
        return value

    monkeypatch.setattr(Path, "read_bytes", read_once)
    calls = _stub_line(controller, monkeypatch)
    out = tmp_path / "out"
    result = controller.run(source, out, MODEL)
    assert result["outcome"] == "done", result
    assert reads == [1]
    assert result["basis"]["source"] == hashlib.sha256(original_bytes).hexdigest()
    assert read(out / "original.json") == original_bytes
    assert calls[0]["unit"] == json.loads(original_bytes)


def test_changed_source_bytes_refuse_resume_without_any_new_line(controller, source, tmp_path, monkeypatch):
    calls = _stub_line(controller, monkeypatch)
    out = tmp_path / "out"
    assert controller.run(source, out, MODEL)["outcome"] == "done"
    source.write_text(source.read_text() + "\n")
    result = controller.run(source, out, MODEL, resume=True)
    assert result["outcome"] == "refused"
    assert result["code"] == "design:checkpoint_basis_changed"
    assert len(calls) == 1


@pytest.mark.parametrize("proposal_kind", ["proposed", "refused"])
def test_completed_pending_proposal_resumes_without_an_extra_model_call(controller, source, tmp_path, monkeypatch, proposal_kind):
    out = tmp_path / "out"
    calls = _stub_line(controller, monkeypatch, ("escalated", "done"))
    proposals = []
    guarded = _guard(controller, proposals)

    def propose(*args, **kwargs):
        if proposal_kind == "proposed":
            return guarded(*args, **kwargs)
        proposals.append(1)
        return {"outcome": "refused", "contract": None, "residuals": [{"code": "design:abstained"}]}

    monkeypatch.setattr(controller.design, "propose", propose)
    with monkeypatch.context() as interrupted:
        def crash(*args):
            raise KeyboardInterrupt
        interrupted.setattr(controller, "_apply_saved_proposal", crash)
        with pytest.raises(KeyboardInterrupt):
            controller.run(source, out, MODEL, design_budget=1)
    state = json.loads((out / "project.json").read_text())
    assert state["phase"] == "decide" and state["proposals"][0]["status"] == "completed"
    resumed = controller.run(source, out, MODEL, design_budget=1, resume=True)
    assert resumed["outcome"] == ("done" if proposal_kind == "proposed" else "unresolved"), resumed
    assert proposals == [1]
    assert len(calls) == (2 if proposal_kind == "proposed" else 1)
    if proposal_kind == "refused":
        assert resumed["code"] == "design:proposal_refused"
        assert {"code": "design:abstained"} in resumed["residuals"]


@pytest.mark.parametrize("mutation", ["attempt_contract", "proposal_target", "snapshot_fill", "proposal_attempt"])
def test_ordered_evidence_must_justify_each_construction(controller, source, tmp_path, monkeypatch, mutation):
    out = tmp_path / "out"
    calls, state = _two_attempts(controller, source, out, monkeypatch)
    if mutation == "attempt_contract":
        state["attempts"][1]["contract"] = "contract_00.json"
    elif mutation == "proposal_target":
        state["proposals"][0]["function"] = "invented_owner"
    elif mutation == "proposal_attempt":
        state["proposals"][0]["attempt"] = 1
    else:
        snapshot = out / "contract_01.json"
        unit = json.loads(snapshot.read_text())
        code, filled = contract.fill(unit, "polarity", {"holes": {
            "refused": {"_type": "Constant", "value": False},
            "result": {"_type": "Constant", "value": "positive"},
        }})
        assert code == "filled"
        assert controller.design.construction_key(filled) == state["constructions"][1]
        _write(snapshot, filled)
        state["artifacts"][snapshot.name] = hashlib.sha256(snapshot.read_bytes()).hexdigest()
    _write(out / "project.json", state)
    result = controller.run(source, out, MODEL, resume=True)
    assert result["outcome"] == "refused", result
    assert len(calls) == 2


@pytest.mark.parametrize("mutation", ["prose", "premise", "authored_test", "signature"])
def test_done_admission_cannot_replace_parent_authority(controller, source, tmp_path, monkeypatch, mutation):
    def execute(source, out, *args, **kwargs):
        result = _line_result(source, out)
        snapshot = Path(result["played"]) / "contract.json"
        unit = json.loads(snapshot.read_text())
        node = unit["body"][0]
        if mutation == "prose":
            node["doc"]["prose"] = "Changed intent"
        elif mutation == "premise":
            node["premises"]["rules"][0]["then"] = "returns:'negative'"
        elif mutation == "authored_test":
            node["intent_test"]["source"] = "def test_replacement():\n    assert True\n"
        else:
            node["signature"]["returns"] = {"_type": "Name", "id": "int", "ctx": "Load"}
        _write(snapshot, unit)
        return result

    monkeypatch.setattr(controller.line, "execute_line", execute)
    result = controller.run(source, tmp_path / "out", MODEL)
    assert result["outcome"] == "refused"
    assert result["code"] in ("design:authority_changed", "design:contract_invalid")


def test_successful_delivery_preserves_legal_generated_imports_and_objects(controller, source, tmp_path, monkeypatch):
    def execute(source, out, *args, **kwargs):
        result = _line_result(source, out)
        snapshot = Path(result["played"]) / "contract.json"
        unit = json.loads(snapshot.read_text())
        code, unit = contract.fill(unit, "polarity", {
            "imports": [{"_type": "Import", "names": [{"name": "math"}]}],
            "new_objects": [{"name": "hint", "doc": "A generated integer.", "value": {"_type": "Constant", "value": 3}}],
        })
        assert code == "filled", code
        assert unit["objects"][0]["intent"] == "3"
        assert unit["objects"][0]["added_by"] == "polarity"
        _write(snapshot, unit)
        return result

    monkeypatch.setattr(controller.line, "execute_line", execute)
    out = tmp_path / "out"
    result = controller.run(source, out, MODEL)
    assert result["outcome"] == "done", result
    assert controller.run(source, out, MODEL, resume=True)["restored"] is True


def test_dependency_reconstruction_reruns_the_whole_unit_and_cannot_reuse_prior_admission(controller, tmp_path, monkeypatch):
    from tests.test_authoring import _written

    unit = _written({"path": "arithmetic.py", "doc": "Two composed arithmetic functions.", "functions": [
        {"name": "twice", "prose": "Return x times 2.", "inputs": {"x": "int"}},
        {"name": "offset", "prose": "Return twice(x) plus 7.", "inputs": {"x": "int"}},
    ]})["contract"]
    path = _write(tmp_path / "dependency.json", unit)
    calls = []

    def execute(source, out, *args, **kwargs):
        supplied = json.loads(source.read_text())
        calls.append(contract.call_order(supplied))
        result = _line_result(source, out, "escalated" if len(calls) == 1 else "admission_failed")
        if len(calls) == 1:
            result["escalated"] = [{"function": "offset.twice", "why": "decompose"},
                                   {"function": "offset", "why": "blocked_by:offset.twice"}]
        else:
            result["admission"] = {"outcome": "failed"}
        _write(out / "line.json", result)
        return result

    monkeypatch.setattr(controller.line, "execute_line", execute)
    monkeypatch.setattr(controller.design, "propose", lambda current, target, *args, **kwargs:
                        controller.design.apply(current, target, {"shape": "guard_then_compute", "params": {"subject": "x"}}))
    result = controller.run(path, tmp_path / "out", MODEL)
    assert calls == [["offset.twice", "offset"], ["offset.twice", "offset"]]
    assert result["outcome"] == "unresolved"
    assert result["code"] == "line:admission_failed"


def _parser(controller):
    parser = argparse.ArgumentParser()
    controller.configure_parser(parser)
    return parser


@pytest.mark.parametrize("arguments", [["--design-budget", "9"], ["--inquiry-budget", "-1"], ["--learning-budget", "9"], ["--ceiling", "0"]])
def test_cli_rejects_invalid_budgets_before_run(controller, source, tmp_path, arguments):
    with pytest.raises(SystemExit) as raised:
        _parser(controller).parse_args([str(source), "--out", str(tmp_path / "out"), *arguments])
    assert raised.value.code == 2


def test_cli_adapter_runs_and_reports_restoration_compactly(controller, source, tmp_path, monkeypatch, capsys):
    calls = _stub_line(controller, monkeypatch)
    monkeypatch.setattr(controller.line, "do_this", lambda result: "DO THIS: inspect retained delivery")
    parser = _parser(controller)
    args = parser.parse_args([str(source), "--out", str(tmp_path / "out"), "--design-budget", "0", "--source-expressions"])
    assert controller.command(args, MODEL) == 0
    first = capsys.readouterr().out.splitlines()
    receipt = json.loads(first[0])
    assert receipt["outcome"] == "done" and receipt["restored"] is False
    assert Path(receipt["checkpoint"]).is_absolute()
    assert "attempts" not in receipt and len(first) == 2
    assert calls[0]["kwargs"]["source_expressions"] is True
    assert json.loads(Path(receipt["checkpoint"]).read_text())["basis"]["options"]["source_expressions"] is True
    args.resume = True
    args.source_expressions = False
    assert controller.command(args, MODEL) == 2
    assert json.loads(capsys.readouterr().out)["code"] == "design:checkpoint_basis_changed"
    args.source_expressions = True
    assert controller.command(args, MODEL) == 0
    assert json.loads(capsys.readouterr().out.splitlines()[0])["restored"] is True
    assert len(calls) == 1


@pytest.mark.parametrize("outcome,exit_code", [("unresolved", 1), ("refused", 2)])
def test_cli_named_outcomes_keep_their_exit_status(controller, source, tmp_path, monkeypatch, capsys, outcome, exit_code):
    monkeypatch.setattr(controller, "run", lambda *args, **kwargs: {"outcome": outcome, "code": "design:bounded"})
    args = _parser(controller).parse_args([str(source), "--out", str(tmp_path / "out")])
    assert controller.command(args, MODEL) == exit_code
    assert json.loads(capsys.readouterr().out)["code"] == "design:bounded"
