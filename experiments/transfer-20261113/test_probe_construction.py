"""Pure instrument boundaries; no model, engine, or candidate execution."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
from types import SimpleNamespace

import pytest


@pytest.fixture
def probe():
    path = Path(__file__).with_name("probe_construction.py")
    spec = importlib.util.spec_from_file_location("test_construction_probe_instrument", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value))


def test_fragment_preserves_leading_comments_and_statement_text(probe):
    source = "def f(items: list) -> int:\n    # explain this candidate\n\n    n = len(items)  # inline\n    return n\n"
    assert probe.body_fragment(source, "f") == "# explain this candidate\n\nn = len(items)  # inline\nreturn n\n"


@pytest.mark.parametrize("source,code", [
    (None, "source_invalid"),
    ("", "definition_shape"),
    ("def g():\n    return 1\n", "definition_shape"),
    ("@decorator\ndef f():\n    return 1\n", "definition_shape"),
    ("def f():\n    return 1\nprint('extra')\n", "definition_shape"),
    ("async def f():\n    return 1\n", "definition_shape"),
    ("def f(): return 1\n", "body_span"),
    ("def f():\n    return (\n", "source_invalid"),
    ('def f():\n    return """first\n    second"""\n', "body_changed"),
    ("def f(\n    items\n):\n    return items\n", "source_invalid"),
])
def test_fragment_does_not_repair_or_silently_change_source(probe, source, code):
    with pytest.raises(ValueError, match="construction_probe:" + code):
        probe.body_fragment(source, "f")


@pytest.mark.parametrize("change", ["edit", "add", "remove", "symlink"])
def test_original_inventory_detects_all_artifact_changes(probe, tmp_path, change):
    original = tmp_path / "original"
    original.mkdir()
    artifact = original / "input.json"
    artifact.write_text("original bytes")
    plan = {"campaign": str(original), "original_files": probe._inventory(original)}
    probe._unchanged(plan)
    if change == "edit":
        artifact.write_text("changed")
    elif change == "add":
        (original / "new.json").write_text("new")
    elif change == "remove":
        artifact.unlink()
    else:
        (original / "alias").symlink_to(artifact)
    with pytest.raises(ValueError, match="construction_probe:original_"):
        probe._unchanged(plan)


def test_scripted_transport_preserves_exact_selection_and_request(probe):
    selection = {"operation": "construct", "holes": {"body": "return 'x'\n"}, "claim": "claim", "revision_of": None}
    transport = probe.Scripted([selection])
    selection["holes"]["body"] = "mutated"
    payload = {"format": {"type": "object"}, "messages": [{"content": "original"}]}
    answer, usage = transport("http://test.invalid", payload, 9, api="ollama")
    payload["messages"][0]["content"] = "mutated"
    assert json.loads(answer)["answer"]["holes"]["body"] == "return 'x'\n"
    assert usage == {}
    assert transport.requests == [{"endpoint": "http://test.invalid", "api": "ollama", "timeout_s": 9,
                                   "payload": {"format": {"type": "object"}, "messages": [{"content": "original"}]}}]
    with pytest.raises(ValueError, match="unexpected_scripted_call"):
        transport("http://test.invalid", {}, 9)


@pytest.mark.parametrize("case", ["null", "empty", "relative", "changed", "conflict"])
def test_file_bindings_cannot_be_missing_or_replaced(probe, tmp_path, case):
    path = tmp_path / "evidence.json"
    path.write_text("{}")
    files = {}
    additional = {str(path): probe._sha(path)}
    if case == "null":
        additional = None
    elif case == "empty":
        additional = {}
    elif case == "relative":
        additional = {"evidence.json": probe._sha(path)}
    elif case == "changed":
        path.write_text("[]")
    else:
        files[str(path)] = "different previously bound digest"
    with pytest.raises(ValueError, match="construction_probe:evidence_source_"):
        probe._files_into(files, additional)


def live_fixture(probe, tmp_path, monkeypatch):
    original = tmp_path / "original"
    original.mkdir()
    rows = []
    for index, task, arm in probe.CELLS:
        contract = original / f"{index}.contract.json"
        seed = original / f"{index}.seed.json"
        save(contract, {"task": task})
        save(seed, {"fixture": "synthetic; never live evidence", "arm": arm})
        rows.append({"cell": {"index": index, "task": task, "arm": arm, "family": task},
                     "contract": str(contract), "contract_sha256": probe._sha(contract),
                     "seed": str(seed), "seed_sha256": probe._sha(seed)})
    plan = {"format": probe.FORMAT, "campaign": str(original), "original_files": probe._inventory(original),
            "transfer": {"files": {}, "expected_head": "a" * 40}, "cells": rows, "scope": "fixture mechanism only"}
    plan_file, clearance = tmp_path / "plan.json", tmp_path / "clearance.json"
    save(plan_file, plan)
    save(clearance, {"status": "synthetic fixture"})
    calls, snapshots = [], []

    def snapshot(runtime):
        snapshots.append(copy.deepcopy(runtime))
        return {"files": {**runtime["files"], **runtime["runtime_files"]}}

    def stage(runtime, baseline, state, out, name, action):
        state["steps"].append({"name": name})
        return action()

    def recipient(runtime, cell, contract, seeds, out, readiness):
        calls.append({"cell": cell, "contract": contract, "seeds": seeds, "out": out, "readiness": readiness})
        return {"status": "fixture_result", "index": cell["index"]}

    runner = SimpleNamespace(save=save, snapshot=snapshot, _stage=stage, _recipient_cell=recipient)
    monkeypatch.setattr(probe, "_runner", lambda: runner)
    monkeypatch.setattr(probe, "_planned", lambda value: None)
    monkeypatch.setattr(probe, "_clearance", lambda *args: {"engine_basis": "synthetic", "runtime_files": {}})
    return SimpleNamespace(plan=plan, plan_file=plan_file, clearance=clearance, runner=runner,
                           calls=calls, snapshots=snapshots, out=tmp_path / "out")


def test_run_delegates_exact_three_cells_with_original_hash_bound_inputs(probe, tmp_path, monkeypatch):
    fixture = live_fixture(probe, tmp_path, monkeypatch)
    result = probe.run(fixture.plan_file, fixture.out, clearance=fixture.clearance)
    assert result["status"] == "completed"
    assert [row["cell"]["index"] for row in fixture.calls] == [10, 13, 17]
    for actual, expected in zip(fixture.calls, fixture.plan["cells"], strict=True):
        cell = expected["cell"]
        assert actual["contract"] == expected["contract"]
        assert actual["seeds"][cell["family"]] == {
            "files": {cell["arm"]: expected["seed"]}, "hashes": {cell["arm"]: expected["seed_sha256"]},
            "status": "frozen_historical_points"}
        assert actual["readiness"] == {"recipient_contracts": {cell["task"]: {"sha256": expected["contract_sha256"]}}}
    assert json.loads((fixture.out / "campaign.json").read_text()) == result
    probe._unchanged(fixture.plan)


def test_run_stops_after_stage_drift_without_retry(probe, tmp_path, monkeypatch):
    fixture = live_fixture(probe, tmp_path, monkeypatch)

    def drifted(runtime, baseline, state, out, name, action):
        result = action()
        state["status"] = "drifted"
        return result

    fixture.runner._stage = drifted
    result = probe.run(fixture.plan_file, fixture.out, clearance=fixture.clearance)
    assert result["status"] == "drifted"
    assert len(fixture.calls) == 1
    assert len(result["cells"]) == 1


def test_original_change_interrupts_before_second_cell_and_retains_first(probe, tmp_path, monkeypatch):
    fixture = live_fixture(probe, tmp_path, monkeypatch)
    original_recipient = fixture.runner._recipient_cell

    def mutate(*args):
        result = original_recipient(*args)
        Path(fixture.plan["cells"][0]["seed"]).write_text("changed")
        return result

    fixture.runner._recipient_cell = mutate
    with pytest.raises(ValueError, match="original_artifacts_changed"):
        probe.run(fixture.plan_file, fixture.out, clearance=fixture.clearance)
    saved = json.loads((fixture.out / "campaign.json").read_text())
    assert saved["status"] == "interrupted"
    assert saved["cells"][0]["result"]["index"] == 10
    assert len(fixture.calls) == 1


def test_preflight_file_change_never_enters_recipient_stage(probe, tmp_path, monkeypatch):
    fixture = live_fixture(probe, tmp_path, monkeypatch)
    fixture.runner.snapshot = lambda runtime: {"files": {}}
    with pytest.raises(ValueError, match="preflight_files_changed"):
        probe.run(fixture.plan_file, fixture.out, clearance=fixture.clearance)
    assert fixture.calls == []
    assert not fixture.out.exists()


@pytest.mark.parametrize("inside_original", [False, True])
def test_invalid_output_refuses_before_metadata(probe, tmp_path, monkeypatch, inside_original):
    fixture = live_fixture(probe, tmp_path, monkeypatch)
    if inside_original:
        output = Path(fixture.plan["campaign"]) / "new"
    else:
        fixture.out.mkdir()
        output = fixture.out
    with pytest.raises(ValueError, match="output_invalid"):
        probe.run(fixture.plan_file, output, clearance=fixture.clearance)
    assert fixture.calls == fixture.snapshots == []


def test_main_runs_only_selected_command_and_reports_named_refusal(probe, tmp_path, monkeypatch, capsys):
    def refused(*args, **kwargs):
        raise ValueError("construction_probe:gate_unpassed_or_changed")

    monkeypatch.setattr(probe, "run", refused)
    assert probe.main(["run", "--plan", str(tmp_path / "plan"), "--out", str(tmp_path / "out"),
                       "--clearance", str(tmp_path / "clearance")]) == 2
    assert json.loads(capsys.readouterr().out) == {
        "status": "refused", "code": "construction_probe:gate_unpassed_or_changed", "error": "ValueError"}


def clearance_fixture(probe, tmp_path, monkeypatch):
    source, artifact, library, binary = [tmp_path / name for name in ("source.py", "request.json", "library", "probe")]
    for path in (source, artifact, library, binary):
        path.write_text("synthetic no-execution fixture")
    source_files = {str(source): probe._sha(source)}
    artifacts = {str(artifact): probe._sha(artifact)}
    replay_file, native_file, gate_file = [tmp_path / name for name in ("replay.json", "native.json", "gate.json")]
    engines = tmp_path / "engines.json"
    save(engines, {"before": {"synthetic": "engine"}, "after": {"synthetic": "engine"}})
    save(gate_file, {"outcome": "passed", "source_unchanged": True, "commit": "a" * 40, "tree": "b" * 40,
                     "checks": [{"required": True, "exit": 0, "argv": ["scripts/ci_local.sh"]}],
                     "engines": {"path": str(engines), "sha256": probe._sha(engines), "stable": True}})
    save(replay_file, {"format": probe.FORMAT, "status": "passed", "model_calls": 0, "production_files": source_files,
                       "original_files": {}, "artifacts": artifacts,
                       "results": [{"cell": {"index": index, "task": task, "arm": arm},
                                    "ordering": "reordered_second_first", "counterexample_in_second_request": True}
                                   for index, task, arm in probe.CELLS]})
    save(native_file, {"status": "passed", "model_calls": 0, "production_files": source_files, "artifacts": artifacts,
                       "native": {"probe": str(binary), "probe_sha256": probe._sha(binary),
                                  "libs": {str(library): probe._sha(library)}}})
    clearance = tmp_path / "clearance.json"

    def refresh():
        save(clearance, {"status": "passed", "model_calls": 0,
                         **{name: {"path": str(path), "sha256": probe._sha(path)} for name, path in
                            (("gate", gate_file), ("replay", replay_file), ("native", native_file))}})

    refresh()

    def command(argv, **kwargs):
        value = "a" * 40 if argv == ["git", "rev-parse", "HEAD"] else "b" * 40 if argv == ["git", "rev-parse", "HEAD^{tree}"] else ""
        return SimpleNamespace(stdout=value)

    monkeypatch.setattr(probe.subprocess, "run", command)
    monkeypatch.setattr(probe, "_source_files", lambda runner: source_files)
    return SimpleNamespace(runner=SimpleNamespace(_verify_engines=lambda value: value),
                           planned={"transfer": {"expected_head": "a" * 40}, "original_files": {}},
                           clearance=clearance, replay=replay_file, native=native_file, gate=gate_file,
                           source=source, artifact=artifact, refresh=refresh)


def test_clearance_binds_replay_artifacts_and_native_sources(probe, tmp_path, monkeypatch):
    fixture = clearance_fixture(probe, tmp_path, monkeypatch)
    checked = probe._clearance(fixture.runner, fixture.planned, fixture.clearance)
    assert checked["runtime_files"][str(fixture.artifact)] == probe._sha(fixture.artifact)
    assert checked["runtime_files"][str(fixture.source)] == probe._sha(fixture.source)
    assert checked["engine_basis"] == {"synthetic": "engine"}


@pytest.mark.parametrize("case", ["artifact_changed", "artifact_missing", "source_rebound", "no_exposure", "gate_failed", "boolean_calls"])
def test_clearance_rejects_changed_or_incomplete_evidence(probe, tmp_path, monkeypatch, case):
    fixture = clearance_fixture(probe, tmp_path, monkeypatch)
    if case == "artifact_changed":
        fixture.artifact.write_text("changed artifact after passing receipt")
    elif case in {"artifact_missing", "source_rebound", "no_exposure"}:
        replayed = json.loads(fixture.replay.read_text())
        if case == "artifact_missing":
            del replayed["artifacts"]
        elif case == "source_rebound":
            replayed["production_files"][str(fixture.source)] = "stale replay digest"
        else:
            replayed["results"][0]["counterexample_in_second_request"] = False
        save(fixture.replay, replayed)
    elif case == "gate_failed":
        gate = json.loads(fixture.gate.read_text())
        gate["checks"][0]["exit"] = 1
        save(fixture.gate, gate)
    else:
        native = json.loads(fixture.native.read_text())
        native["model_calls"] = False
        save(fixture.native, native)
    fixture.refresh()
    with pytest.raises(ValueError, match="construction_probe:"):
        probe._clearance(fixture.runner, fixture.planned, fixture.clearance)
