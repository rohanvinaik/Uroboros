"""Exercise the corpus launcher through the installed CLI without inference."""

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def capture(tmp_path, *arguments):
    source = tmp_path / "public"
    source.mkdir(exist_ok=True)
    (source / "broken.json").write_text("{")
    return subprocess.run(
        [
            sys.executable, str(ROOT / "scripts/capture_run.py"), "--inputs", str(source),
            "--out", str(tmp_path / "bundle"), "--run-id", "example-1", "--project-id", "example",
            "--family-id", "example-family", "--split", "development", "--", *arguments,
        ],
        capture_output=True, text=True, check=False,
    )


def test_refused_real_build_remains_recordable(tmp_path):
    run = capture(tmp_path, "line", "broken.json")
    assert run.returncode != 0
    folder = tmp_path / "bundle"
    record = json.loads((folder / "record.json").read_text())
    basis = json.loads((folder / "raw/invocation.json").read_text())
    assert record["case"]["entrypoint"] == "line"
    origin, = (folder / "raw/run.invocations").glob("*/invocation.json")
    ordinary = json.loads(origin.read_text())
    assert ordinary["command"] == "line" and ordinary["exit_code"] == run.returncode
    assert (origin.parent / ordinary["inputs"][0]["copy"]).read_bytes() == b"{"
    assert basis["status"] == "exited" and basis["exit_code"] == run.returncode
    assert basis["basis_before"]["packages"]["uroboros"]["standing"] == "observed"
    assert basis["argv"][1:3] == ["line", "broken.json"]
    assert (folder / "raw" / record["case"]["inputs"][0]).read_text() == "{"
    assert (folder / "raw/stdout.log").read_text() or (folder / "raw/stderr.log").read_text()
    assert [event["kind"] for event in record["iterations"]] == ["line_round"]
    assert record["iterations"][0]["evidence"]["decision"] == [{"artifact": "run/round_00/play.json"}]


def test_reject_user_supplied_output_before_launch(tmp_path):
    result = capture(tmp_path, "build", "broken.json", "--out=elsewhere")
    assert result.returncode != 0
    assert not (tmp_path / "bundle.capture").exists()
