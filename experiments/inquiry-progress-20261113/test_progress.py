"""Pure/mock package checks; no model, server, candidate or Detective execution."""

import argparse
import copy
import importlib.util
import os
import subprocess
import sys
import urllib.request
from pathlib import Path
from types import SimpleNamespace

import pytest

HERE = Path(__file__).resolve().parent


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def modules(monkeypatch):
    bundle = load("progress_bundle_test", HERE / "bundle.py")
    monkeypatch.setitem(sys.modules, "bundle", bundle)
    progress = load("progress_runner_test", HERE / "run_progress.py")
    base = bundle.load("progress_base_test", "helpers/followup.py")
    retained = bundle.load("progress_retained_test", "helpers/retained.py")
    postfix = bundle.load("progress_postfix_test", "helpers/postfix.py")
    return bundle, progress, base, retained, postfix


def basis():
    return {"implementation": {"sha256": "old", "files": {"Uroboros/uroboros/harness/inquiry.py": "old",
             "experiments/fresh-campaign-20261113/run_campaign.py": "observer", "Detective/Detective/engine.py": "same",
             "Wesker/Wesker/engine.py": "same", "Uroboros/uv.lock": "same", "owned-run": "same"}},
            "runtime": {"python": "fixture"}, "files": {},
            "environment_value_sha256": {"PATH": "same", "CODEX_TOOL_CALL_ID": "a" * 64},
            "server": {"version": "fixture"}, "model": {"profile_key": "qwen3.5-4b", "profile": {},
            "api": "ollama", "endpoint": "http://localhost", "digest": "same"}}


def current_basis():
    current = basis()
    current["implementation"]["sha256"] = "new"
    current["implementation"]["files"].pop("experiments/fresh-campaign-20261113/run_campaign.py")
    current["implementation"]["files"][".detective/new/wire_cli.py"] = "launcher"
    current["implementation"]["files"]["Uroboros/uroboros/harness/inquiry.py"] = "new"
    current["environment_value_sha256"]["CODEX_TOOL_CALL_ID"] = "b" * 64
    current["progress"] = {"head": "c" * 40, "seed_sha256": "fixture", "inquiry_policy": {"policy": "new"}}
    return current


def helper_fixture():
    root = Path("/fixture/Uroboros")
    return SimpleNamespace(ROOT=root, SCRIPT=root / ".detective/new/wire_cli.py", OWNED=Path("/fixture/owned-run"),
                           CLI=root / ".venv/bin/uroboros", contract=SimpleNamespace(contract_verdict=lambda _: "ok"))


def test_import_help_and_location_binding_have_no_calls(modules, monkeypatch, capsys):
    bundle, progress, *_ = modules

    def forbidden(*args, **kwargs):
        pytest.fail("unexpected process or endpoint call")

    monkeypatch.setattr(subprocess, "Popen", forbidden)
    monkeypatch.setattr(subprocess, "run", forbidden)
    monkeypatch.setattr(urllib.request, "urlopen", forbidden)
    environment, paths = dict(os.environ), list(sys.path)
    _base, _retained, _postfix, helper = bundle.helpers()
    assert helper.SCRIPT == HERE / "wire_cli.py"
    assert helper.ROOT == bundle.repository()
    assert os.environ == environment and sys.path == paths
    monkeypatch.setattr(sys, "argv", ["run_progress.py", "--help"])
    with pytest.raises(SystemExit) as stopped:
        progress.main()
    assert stopped.value.code == 0
    assert "--expected-head" in capsys.readouterr().out
    assert os.environ == environment


def test_fixed_inputs_and_seed_are_byte_identical_and_valid(modules, tmp_path):
    bundle, _, base, *_ = modules
    from uroboros.harness import contract, learning

    inputs, seed, information = bundle.fixed_inputs(base, SimpleNamespace(contract=contract), tmp_path)
    assert seed.is_absolute() and bundle.digest(seed) == bundle.SEED_SHA
    assert information["rules"] == len(learning.validate(bundle.read(seed))["rules"]) == 3
    for task, record in inputs.items():
        assert record["sha256"] == base.FIXED[task]
        assert Path(record["copy"]).read_bytes() == (HERE / "inputs" / (task + ".json")).read_bytes()
        assert record["functions"] and all(row["state"] == "known" for row in record["functions"].values())


@pytest.mark.parametrize("mutation", ["missing_required", "bad_hash", "file_change", "symlink", "traversal", "root_null"])
def test_manifest_refuses_unfrozen_or_unsafe_contents(modules, tmp_path, monkeypatch, mutation):
    bundle, _, base, *_ = modules
    package = tmp_path / "package"
    package.mkdir()
    source = package / "code.py"
    source.write_text("pass\n")
    seed = package / "seed.learning.json"
    seed.write_bytes((HERE / "seed.learning.json").read_bytes())
    files = {"code.py": bundle.digest(source), "seed.learning.json": bundle.SEED_SHA}
    manifest = {"format": "uroboros.inquiry-progress-package/1", "files": files}
    if mutation == "missing_required":
        files.pop("code.py")
    elif mutation == "bad_hash":
        files["code.py"] = None
    elif mutation == "file_change":
        source.write_text("changed\n")
    elif mutation == "symlink":
        source.unlink()
        source.symlink_to(HERE / "bundle.py")
        files["code.py"] = bundle.digest(source)
    elif mutation == "traversal":
        files["../elsewhere"] = "a" * 64
    else:
        manifest = None
    base.save(package / "manifest.json", manifest)
    monkeypatch.setattr(bundle, "HERE", package)
    monkeypatch.setattr(bundle, "REQUIRED", frozenset(("code.py", "seed.learning.json")))
    with pytest.raises((ValueError, OSError), match="progress:"):
        bundle.verify()


def test_only_declared_source_and_invocation_change_are_exempt(modules):
    _, progress, base, retained, postfix = modules
    old, current = basis(), current_basis()
    originals = copy.deepcopy((old, current))
    result = progress.compare_original(base, retained, postfix, helper_fixture(), old, current)
    assert result["drift"] == []
    assert result["source_change"]["undeclared_files"] == []
    assert {row["category"] for row in result["source_change"]["files"]} == {"gated_uroboros_python_source", "declared_observer_relocation"}
    assert result["exceptions"][0]["key"] == "CODEX_TOOL_CALL_ID"
    assert result["exceptions"][0]["after_sha256"] == "b" * 64
    assert (old, current) == originals
    assert progress.drift(base, {**old, "progress": {}}, current)


@pytest.mark.parametrize("mutation", ["dependency", "wesker", "lock", "owned", "cassette", "profile", "runtime", "environment", "missing_id", "malformed_id", "new_environment"])
def test_other_cross_run_differences_are_not_exempt(modules, mutation):
    _, progress, base, retained, postfix = modules
    old, current = basis(), current_basis()
    name = {"dependency": "Detective/Detective/engine.py", "wesker": "Wesker/Wesker/engine.py",
            "lock": "Uroboros/uv.lock", "owned": "owned-run", "cassette": "/fixture/cassette/prompt.md"}.get(mutation)
    if name:
        current["implementation"]["files"][name] = "changed"
    elif mutation == "profile":
        current["model"]["profile"] = {"changed": True}
    elif mutation == "runtime":
        current["runtime"] = {"python": "changed"}
    elif mutation == "environment":
        current["environment_value_sha256"]["PATH"] = "changed"
    elif mutation == "new_environment":
        current["environment_value_sha256"]["NEW"] = "c" * 64
    elif mutation == "missing_id":
        current["environment_value_sha256"].pop("CODEX_TOOL_CALL_ID")
    else:
        current["environment_value_sha256"]["CODEX_TOOL_CALL_ID"] = None
    result = progress.compare_original(base, retained, postfix, helper_fixture(), old, current)
    assert result["drift"]


def test_inquiry_records_keep_constraints_refusals_and_facts_separate(modules, tmp_path):
    bundle, progress, base, *_ = modules
    prior = bundle.read(HERE / "provenance/previous-inquiry-runtime.json")
    runtime = {**prior, "policy": "new", "worker_digest": "new"}
    selection = {"outcome": "admitted", "identity": {"call": "fixture"}, "value": {"operation": "execute", "source": "module.py"}}
    report = {"format": "uroboros.inquiry/3", "status": "budget_exhausted", "runtime": runtime,
              "repair": {"fill_failure": {"raw": "full original"}}, "basis": "basis", "scope": "scope",
              "knowledge": {"constraints": [{"standing": "tool_constraint", "source": "module.py"}],
                            "facts": [], "hypotheses": [{"standing": "proposed"}], "checks": []},
              "episodes": [{"index": 0, "selection": selection, "status": "refused", "feedback": "inline source required",
                            "observation": {"status": "refused", "code": "inquiry:filename"}},
                           {"index": 1, "selection": selection, "status": "refusal_reused", "origin": {"episode": 0},
                            "observation": {"status": "refused", "code": "inquiry:filename"}}]}
    base.save(tmp_path / "attempt_00/inquiry/inquiry.json", report)
    result = progress.inquiry_records(base, tmp_path)
    assert result["episodes_by_status"] == {"refused": 1, "refusal_reused": 1}
    assert result["refusal_reused_episodes"] == 1
    assert result["knowledge_record_occurrences"]["constraints"] == 1
    assert result["knowledge_record_occurrences"]["facts"] == 0
    assert result["exact_source_occurrences"] == 2 and result["distinct_exact_sources"] == 1 and result["repeated_exact_sources"] == 1
    row = result["reports"][0]
    assert row["repair"] == report["repair"] and row["knowledge"] == report["knowledge"]
    assert row["runtime_changes_from_prior"] == ["policy", "worker_digest"]
    assert row["knowledge_counts"]["historical_checks"] is None
    assert row["episodes"][1]["product_fields"]["origin"] == {"episode": 0}


def test_malformed_report_cannot_leak_partial_counts(modules, tmp_path):
    _, progress, base, *_ = modules
    episode = {"status": "observed", "observation": {"status": "returned"},
               "selection": {"value": {"operation": "execute", "source": "result = 1"}}}
    base.save(tmp_path / "00/inquiry.json", {"episodes": [episode, None]})
    base.save(tmp_path / "01/inquiry.json", {"episodes": [episode]})
    result = progress.inquiry_records(base, tmp_path)
    assert len(result["unreadable"]) == 1
    assert result["episodes_by_status"] == {"observed": 1}
    assert result["exact_source_occurrences"] == result["distinct_exact_sources"] == 1
    assert result["repeated_exact_sources"] == 0
    assert result["reports"][0]["episodes"][0]["repeated_exact_source"] is False


def test_absent_transcripts_are_unavailable_not_zero_fact_claim(modules, tmp_path):
    _, progress, *_ = modules
    assert progress.inquiry_records(modules[2], tmp_path)["status"] == "no_reports"


def fake_run(modules, monkeypatch, *, snapshot_sequence=None, exit_code=1):
    bundle, progress, real, retained, postfix = modules
    base = SimpleNamespace(**{name: getattr(real, name) for name in ("save", "read", "digest", "key", "drift", "OPTIONS", "MODEL")})
    helper = helper_fixture()
    calls, heads, selections, acceptances = [], [], [], []
    monkeypatch.setattr(bundle, "helpers", lambda *args: (base, retained, postfix, helper))
    original_read = bundle.read
    monkeypatch.setattr(bundle, "read", lambda path: basis() if Path(path).name == "previous-basis.json" else original_read(path))
    base.preflight = lambda *args: None

    def inputs(ignored, ignored_helper, out):
        result = {}
        for task, _ in progress.ORDER:
            path = out / "inputs" / (task + ".json")
            base.save(path, {"task": task})
            result[task] = {"copy": str(path), "sha256": base.digest(path)}
        seed = out / "inputs/learning-seed.json"
        seed.write_bytes((HERE / "seed.learning.json").read_bytes())
        return result, seed.resolve(), {"sha256": bundle.SEED_SHA, "rules": 3}

    def process(ignored, label, argv, logs, *, timeout):
        calls.append({"argv": list(argv), "timeout": timeout, "label": label})
        return {"status": "exited", "exit_code": exit_code}

    def head(ignored_base, ignored_helper, out, phase, expected):
        heads.append(phase)
        return expected

    def select(project, sha, options, verdict):
        selections.append({"project": project, "options": options, "seed": None})
        return {"status": "unavailable", "code": "followup:admission_unchecked"}

    def select_seed(ignored_base, ignored_helper, project, input_record, options, seed):
        selections.append({"project": project, "options": options, "seed": seed})
        return {"status": "unavailable", "code": "retained:initial_learning_changed"}

    def accept(ignored_helper, task, selected, folder):
        acceptances.append(selected)
        assert selected["status"] == "unavailable"
        return {"status": "unavailable", "code": selected["code"]}

    monkeypatch.setattr(bundle, "fixed_inputs", inputs)
    monkeypatch.setattr(postfix, "check_head", head)
    monkeypatch.setattr(retained, "seeded_selection", select_seed)
    sequence = iter(snapshot_sequence) if snapshot_sequence is not None else None
    monkeypatch.setattr(progress, "snapshot", lambda *args: copy.deepcopy(next(sequence) if sequence else current_basis()))
    base.process, base.selected_delivery, base.accept = process, select, accept
    base.wire_summary = lambda *args: {"calls": 0, "scope": "mocked"}
    base.observations = lambda *args: {"scope": "mocked"}
    return progress, base, calls, heads, selections, acceptances


@pytest.mark.parametrize("exit_code", [0, 1])
def test_public_runner_fixes_order_options_and_seed_isolation(modules, tmp_path, monkeypatch, exit_code):
    progress, base, calls, heads, selections, acceptances = fake_run(modules, monkeypatch, exit_code=exit_code)
    out = tmp_path / "out"
    assert progress.run(out, "c" * 40) == 0
    report = base.read(out / "progress.json")
    assert report["status"] == "completed" and len(report["runs"]) == len(calls) == 2
    assert heads == ["initial", "before", "after", "before", "after"]
    assert [entry["task"] for entry in report["runs"]] == ["split_escaped", "run_length_encode"]
    seed = (out / "inputs/learning-seed.json").resolve()
    assert base.digest(seed) == modules[0].SEED_SHA
    for i, call in enumerate(calls):
        argv = call["argv"]
        assert call["timeout"] == 900
        for flag, value in (("--design-budget", "2"), ("--ceiling", "2"), ("--inquiry-budget", "2"),
                            ("--learning-budget", "0"), ("--repair-render", "record")):
            assert argv[argv.index(flag) + 1] == value
        assert "--taste" in argv
        assert ("--learning-memory" in argv) == bool(i)
        if i:
            assert argv[argv.index("--learning-memory") + 1] == seed
        assert report["runs"][i]["options"]["learning_memory_file"] == (str(seed) if i else None)
    assert len(acceptances) == 2
    assert len(selections) == (2 if exit_code == 0 else 0)
    if selections:
        assert selections[0]["seed"] is None and selections[1]["seed"] == seed


@pytest.mark.parametrize("moment", ["before", "after"])
def test_current_basis_drift_prevents_next_call(modules, tmp_path, monkeypatch, moment):
    initial, changed = current_basis(), current_basis()
    changed["environment_value_sha256"]["CODEX_TOOL_CALL_ID"] = "d" * 64
    sequence = [initial, changed] if moment == "before" else [initial, initial, changed]
    progress, base, calls, *_ = fake_run(modules, monkeypatch, snapshot_sequence=sequence)
    out = tmp_path / "out"
    assert progress.run(out, "c" * 40) == 1
    assert len(calls) == (0 if moment == "before" else 1)
    assert base.read(out / "progress.json")["status"] == "drifted"


def test_cross_run_environment_drift_spends_no_generation(modules, tmp_path, monkeypatch):
    current = current_basis()
    current["environment_value_sha256"]["PATH"] = "different"
    progress, base, calls, *_ = fake_run(modules, monkeypatch, snapshot_sequence=[current])
    out = tmp_path / "out"
    assert progress.run(out, "c" * 40) == 1 and calls == []
    assert base.read(out / "progress.json")["comparison"]["drift"] == ["environment_value_sha256"]


@pytest.mark.parametrize("head", [None, "", "abc123", "A" * 40, "a" * 39, "g" * 40])
def test_invalid_expected_head_does_not_create_output_or_call(modules, tmp_path, monkeypatch, head):
    progress, _, calls, *_ = fake_run(modules, monkeypatch)
    out = tmp_path / "out"
    with pytest.raises(argparse.ArgumentTypeError):
        progress.run(out, head)
    assert not out.exists() and calls == []


def test_wire_adapter_preserves_argv_and_environment(modules, tmp_path, monkeypatch):
    bundle, _, base, *_ = modules
    wire = load("progress_wire_test", HERE / "wire_cli.py")
    logs = tmp_path / "arm/process/wire"
    logs.mkdir(parents=True)
    base.save(tmp_path / "bindings.json", {"format": "uroboros.inquiry-progress-bindings/1", "package": str(HERE),
              "repository": "/fixture", "owned_run": "/fixture/owned", "manifest_sha256": bundle.digest(HERE / "manifest.json")})
    argv = [str(HERE / "wire_cli.py"), "_cli", "--wire-dir", str(logs), "--", "--model", "qwen3.5-4b", "project", "input.json"]
    monkeypatch.setattr(sys, "argv", argv[:])
    environment, calls = dict(os.environ), []

    def helpers(repo, owned):
        calls.append((repo, owned))
        return None, None, None, SimpleNamespace(main=lambda: 17)

    monkeypatch.setattr(wire, "helpers", helpers)
    assert wire.main() == 17
    assert calls == [("/fixture", "/fixture/owned")]
    assert sys.argv == argv and os.environ == environment
