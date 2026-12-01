"""Bind receiver delivery paths to the inventoried native run."""

import json
import shutil
from pathlib import Path

import pytest

from scripts import record_run
from uroboros.harness import contract, detective, model

SOURCE = """\
class Dial:
    def adjust(self, level: int) -> None:
        if type(level) is not int or level < 0:
            raise ValueError
        self.level = level

    def read(self) -> int:
        return self.level
"""
PROSE = """\
Requirements:
- adjust(self, level: int) -> None:
  Validate level is non-negative int (not bool); else raise ValueError.

Worked example:
adjust(1) returns None
read() returns 1
"""


def _build_run(tmp_path, monkeypatch, *, relative):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    monkeypatch.chdir(raw)
    monkeypatch.setattr(model, "chat", lambda *args, **kwargs: pytest.fail("exact prose guard needs no model"))
    Path("brief.txt").write_text(PROSE)
    Path("dial.py").write_text(SOURCE)
    native = raw / "run"
    assert contract.main(["--model", "qwen3.5-4b", "build", "brief.txt", "--interface", "dial.py",
                          "--path", "dial.py", "--out", "run" if relative else str(native)]) == 0
    manifest = tmp_path / "case.json"
    case = {"run_id": "receiver-record-paths", "project_id": "Uroboros", "family_id": "receiver",
            "split": "development", "mode": "scripted", "entrypoint": "build",
            "execution_roots": ["run"], "inputs": ["brief.txt", "dial.py"], "provenance": "run/brief.json"}
    manifest.write_text(json.dumps(case))
    receipt = native / "build.json"
    build = json.loads(receipt.read_text())
    assert build["artifacts"]["build"] == str(receipt.resolve())
    assert Path(build["selected"]).parent == native / "baseline"
    assert (native / "receiver_public_relation_checked.json").is_file()
    return raw, manifest, case, receipt, build


def _roundtrip(tmp_path, raw, case):
    bundle = tmp_path / "bundle"
    record = record_run.pack(raw, case, bundle)
    moved = tmp_path / "relocated" / "bundle"
    moved.parent.mkdir()
    shutil.move(bundle, moved)
    assert record_run.verify(moved) == record


@pytest.mark.parametrize("relative", [True, False])
def test_normal_cli_records_one_canonical_artifact_root(tmp_path, monkeypatch, relative):
    raw, manifest, _, receipt, build = _build_run(tmp_path, monkeypatch, relative=relative)
    _roundtrip(tmp_path, raw, manifest)
    outside = tmp_path / "outside" / "run" / "baseline" / "dial.py"
    receipt.write_text(json.dumps({**build, "selected": str(outside)}))
    with pytest.raises(ValueError, match="unbound receiver relation delivery"):
        record_run.pack(raw, manifest, tmp_path / "forged")


@pytest.mark.parametrize("provenance", ["brief", "capture", "invocation"])
def test_legacy_relative_artifact_root_requires_independent_native_anchor(tmp_path, monkeypatch, provenance):
    raw, manifest, case, receipt, build = _build_run(tmp_path, monkeypatch, relative=True)
    build["artifacts"] = {name: Path(path).relative_to(raw).as_posix() for name, path in build["artifacts"].items()}
    receipt.write_text(json.dumps(build))
    if provenance == "invocation":
        invocation, = (raw / "run.invocations").glob("*/invocation.json")
        case["provenance"] = invocation.relative_to(raw).as_posix()
    elif provenance == "capture":
        (raw / "invocation.json").write_text(json.dumps({
            "format": "uroboros-run-provenance-v1", "status": "exited", "cwd": str(raw),
            "argv": ["/bin/uroboros", "--model", "qwen3.5-4b", "build", "brief.txt", "--out=run"],
        }))
        case["provenance"] = "invocation.json"
    else:
        shutil.rmtree(raw / "run.invocations")
    manifest.write_text(json.dumps(case))
    _roundtrip(tmp_path, raw, manifest)

    alternate = tmp_path / "outside" / "run" / "baseline" / "dial.py"
    alternate.parent.mkdir(parents=True)
    alternate.write_text(SOURCE)
    for n, bad in enumerate((alternate, raw / "run" / ".." / "run" / "baseline" / "dial.py")):
        receipt.write_text(json.dumps({**build, "selected": str(bad)}))
        with pytest.raises(ValueError, match="unbound receiver relation delivery"):
            record_run.pack(raw, manifest, tmp_path / f"forged_{n}")

    receipt.write_text(json.dumps(build))
    observation = raw / "run" / "baseline" / "observations.json"
    measured = json.loads(observation.read_text())
    measured["rows"][0]["method_position"]["path"] = str(alternate)
    observation.write_text(json.dumps(measured))
    with pytest.raises(ValueError, match="unbound receiver relation delivery"):
        record_run.pack(raw, manifest, tmp_path / "ambiguous_anchor")


def test_legacy_cli_journal_needs_actual_copied_inputs(tmp_path, monkeypatch):
    raw, manifest, _, receipt, build = _build_run(tmp_path, monkeypatch, relative=True)
    build["artifacts"] = {name: Path(path).relative_to(raw).as_posix() for name, path in build["artifacts"].items()}
    receipt.write_text(json.dumps(build))
    observation = raw / "run" / "baseline" / "observations.json"
    measured = json.loads(observation.read_text())
    for row in measured["rows"]:
        row.pop("method_position", None)
    observation.write_text(json.dumps(measured))
    _roundtrip(tmp_path, raw, manifest)
    interface_copy, = (raw / "run.invocations").glob("*/inputs/interface")
    interface_copy.write_text(SOURCE.replace("self.level = level", "self.level = 2"))
    with pytest.raises(ValueError, match="unbound receiver relation delivery"):
        record_run.pack(raw, manifest, tmp_path / "different_journal_input")
