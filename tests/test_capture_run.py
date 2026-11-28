"""Exercise the corpus launcher through the installed CLI without inference."""

import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tarfile
import threading
import time
from pathlib import Path

import pytest

from scripts.record_run import _tree, verify
from scripts.resume_native import sidecar
from scripts.session_arc import outcome, question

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
    assert record["iterations"][0]["evidence"]["entry"] == [{"artifact": "run/round_00/entry.json"}]
    # The installed line saved what it held before the round, apart from the round's own refusal.
    asked = question(folder, record, "run:line_round:0")
    saved = asked["entry"]["value"]
    assert saved["contract"]["sha256"] == hashlib.sha256(b"{").hexdigest() and saved["contract"]["value"] is None
    assert saved["action"] == {"step": "initial"} and saved["learning"]["rules"] == [] and asked["missing"] == []
    assert "unreadable" not in json.dumps(asked)
    assert outcome(folder, record, "run:line_round:0")["answers"]["decision"][0]["value"]["outcome"] == "unreadable"


def test_reject_user_supplied_output_before_launch(tmp_path):
    result = capture(tmp_path, "build", "broken.json", "--out=elsewhere")
    assert result.returncode != 0
    assert not (tmp_path / "bundle.capture").exists()


# --- paired resume -----------------------------------------------------------------------------
# These run the real launcher and the installed CLI. The model endpoint is a closed port, so the
# native project controller writes and restores real checkpoints without any inference.

SCRIPT = ROOT / "scripts/capture_run.py"
FOLIO = ROOT / "experiments/project-20261118/results/folio-fee-design-transition-corpus-v1.tar.gz"
DEAD = {**os.environ, "UROBOROS_LLM_API": "ollama", "UROBOROS_LLM_ENDPOINT": "http://127.0.0.1:9"}
PROJECT = ("--model", "qwen3.5-4b", "project", "--from-brief", "brief.txt")


def launch(folder, out, *options, run_id="run-1", project="proj", split="development", inputs="public",
           resume=None, at=None, env=DEAD, extra=()):
    command = [
        sys.executable, str(SCRIPT), "--inputs", str(folder / inputs), "--out", str(folder / out),
        "--run-id", run_id, "--project-id", project, "--family-id", "fam", "--split", split, *extra,
    ]
    if resume is not None:
        command += ["--resume-from", str(resume), "--resume-at", str(at)]
    return subprocess.run([*command, "--", *options], capture_output=True, text=True, check=False, env=env)


def tree_of(path):
    return _tree(path)


@pytest.fixture
def first(tmp_path):
    folder = tmp_path.resolve()
    (folder / "public").mkdir()
    (folder / "public/brief.txt").write_text("Write a small command that prints one word in upper case.\n")
    done = launch(folder, "first", *PROJECT)
    assert done.returncode == 1, done.stderr
    verify(folder / "first")
    return folder, folder / "first.capture/run"


def relocate(folder, name="moved"):
    """Move the verified bundle elsewhere, leaving the live directory where it was."""
    (folder / "archive").mkdir()
    shutil.move(folder / "first", folder / "archive" / name)
    return folder / "archive" / name


def untouched(folder, *names):
    return [n for n in names if (folder / n).exists() or (folder / (n + ".capture")).exists()]


def test_resume_flags_are_a_pair_and_resume_needs_them(first):
    folder, native = first
    bundle = relocate(folder)
    for extra in (["--resume-from", str(bundle)], ["--resume-at", str(native)]):
        result = subprocess.run(
            [sys.executable, str(SCRIPT), "--inputs", str(folder / "public"), "--out", str(folder / "x"),
             "--run-id", "r", "--project-id", "proj", "--family-id", "fam", "--split", "development", *extra,
             "--", *PROJECT, "--resume"], capture_output=True, text=True, check=False, env=DEAD)
        assert result.returncode == 2 and "used together" in result.stderr
    for options in ((*PROJECT, "--resume"), (*PROJECT, "--res"), ("line", "brief.txt", "--resume")):
        result = launch(folder, "x", *options, run_id="r3")
        assert result.returncode == 2 and "Resume needs" in result.stderr, options
    paired = launch(folder, "x", *PROJECT, run_id="r4", resume=bundle, at=native)
    assert paired.returncode == 2 and "Resume needs" in paired.stderr
    wrong = launch(folder, "x", "line", "brief.txt", "--resume", run_id="r5", resume=bundle, at=native)
    assert wrong.returncode == 2 and "project command" in wrong.stderr
    assert untouched(folder, "x") == []


def test_same_location_resume_of_a_relocated_bundle_and_a_chain(first):
    folder, native = first
    before_record = (folder / "first/record.json").read_bytes()
    bundle = relocate(folder)
    live_before = tree_of(native)
    assert tree_of(bundle / "raw/run") == live_before
    result = launch(folder, "second", *PROJECT, "--resume", run_id="run-2", resume=bundle, at=native)
    assert result.returncode == 1, result.stderr
    second = folder / "second"
    record = verify(second)
    assert (bundle / "record.json").read_bytes() == before_record
    assert tree_of(bundle / "raw/run") == live_before, "the before-state stays in the predecessor"
    assert tree_of(second / "raw/run") == tree_of(native), "the new capture holds the live after-state"
    provenance = json.loads((second / "raw/invocation.json").read_text())
    assert provenance["argv"][-2:] == ["--out", str(native)]
    resume = provenance["resume"]
    assert resume["predecessor_record_sha256"] == hashlib.sha256(before_record).hexdigest()
    assert resume["predecessor_run_id"] == "run-1" and resume["snapshot"]["status"] == "copied"
    assert resume["native_out"] == str(native) and resume["predecessor_status"] == "exited"
    assert json.loads((second / "raw/stdout.log").read_text())["restored"] is True
    assert record["case"]["run_id"] == "run-2"
    journal = sorted((second / "raw/run.invocations").iterdir())
    assert len(journal) == 2 and [p.name for p in journal] == sorted(p.name for p in sidecar(native).iterdir())
    assert all((p / "invocation.json").is_file() for p in journal)
    assert (second / "raw/inputs/brief.txt").read_bytes() == (folder / "public/brief.txt").read_bytes()
    # The result is itself resumable: the live directory is exactly the new bundle's raw/run.
    again = launch(folder, "third", *PROJECT, "--resume", run_id="run-3", resume=second, at=native)
    assert again.returncode == 1, again.stderr
    assert len(list((folder / "third/raw/run.invocations").iterdir())) == 3
    assert json.loads((folder / "third/raw/invocation.json").read_text())["resume"]["predecessor_run_id"] == "run-2"


def mutate_extra_file(native):
    (native / "stray.txt").write_text("x")


def mutate_changed(native):
    target = native / "project.json"
    target.write_bytes(target.read_bytes() + b" ")


def mutate_missing(native):
    (native / "design_00/calls.json").unlink()


def mutate_empty_directory(native):
    (native / "design_00/empty").mkdir()


def mutate_journal(native):
    (sidecar(native) / "stray").mkdir()


@pytest.mark.parametrize(
    ("mutate", "words"),
    [
        (mutate_extra_file, ("extra 1", "stray.txt")),
        (mutate_changed, ("changed 1", "project.json")),
        (mutate_missing, ("missing 1", "design_00/calls.json")),
        (mutate_empty_directory, ("directories_extra", "design_00/empty")),
        (mutate_journal, ("invocation journal", "directories_extra")),
    ],
)
def test_resume_refuses_a_native_tree_that_is_not_the_verified_bytes(first, mutate, words):
    folder, native = first
    bundle = relocate(folder)
    mutate(native)
    before = tree_of(native)
    result = launch(folder, "second", *PROJECT, "--resume", run_id="run-2", resume=bundle, at=native)
    assert result.returncode == 2
    for word in words:
        assert word in result.stderr
    assert untouched(folder, "second") == [] and tree_of(native) == before


def test_resume_refuses_absent_aliased_and_foreign_locations(first):
    folder, native = first
    bundle = relocate(folder)
    alias = folder / "alias"
    alias.symlink_to(native)
    copy = folder / "copy"
    shutil.copytree(native, copy)
    cases = [
        (folder / "nowhere", "canonical absolute|absent"),
        (alias, "canonical absolute"),
        (copy, "not the output directory the predecessor recorded"),
        (bundle / "raw/run", "must lie outside the predecessor bundle"),
        (Path("first.capture/run"), "canonical absolute"),
    ]
    for at, message in cases:
        result = launch(folder, "second", *PROJECT, "--resume", run_id="run-2", resume=bundle, at=at)
        assert result.returncode == 2, at
        assert any(part in result.stderr for part in message.split("|")), (at, result.stderr)
    shutil.rmtree(native)
    shutil.rmtree(sidecar(native))
    result = launch(folder, "second", *PROJECT, "--resume", run_id="run-2", resume=bundle, at=native)
    assert result.returncode == 2 and "absent" in result.stderr
    assert untouched(folder, "second") == [] and not native.exists()


def test_resume_refuses_changed_identity_inputs_study_and_run_id(first):
    folder, native = first
    bundle = relocate(folder)
    before = tree_of(native)
    (folder / "other").mkdir()
    (folder / "other/brief.txt").write_text("a different request\n")
    (folder / "study.json").write_text(json.dumps({
        "format": "uroboros-study/1", "operation_types": ["x"], "comparison_axes": ["a"],
        "comparison_group": "g", "conditions": {"a": "b"}}))
    cases = [
        ({"project": "elsewhere"}, "project_id"),
        ({"split": "evaluation"}, "split"),
        ({"run_id": "run-1"}, "own run identifier"),
        ({"inputs": "other"}, "public inputs differ"),
        ({"extra": ["--study", str(folder / "study.json")]}, "study conditions differ"),
    ]
    for override, message in cases:
        settings = {"run_id": "run-2", **override}
        result = launch(folder, "second", *PROJECT, "--resume", resume=bundle, at=native, **settings)
        assert result.returncode == 2 and message in result.stderr, (override, result.stderr)
    assert untouched(folder, "second") == [] and tree_of(native) == before


def test_resume_never_writes_into_an_ancestor_or_inside_existing_locations(first):
    folder, native = first
    bundle = relocate(folder)
    before = tree_of(native)
    for out in ("first", "first.capture/run/inner", "first.capture/run.invocations/inner"):
        result = launch(folder, out, *PROJECT, "--resume", run_id="run-2", resume=bundle, at=native)
        assert result.returncode == 2, out
        assert "already exists" in result.stderr or "overlap" in result.stderr, result.stderr
    assert not (folder / "first").exists() and not (folder / "first.capture/run/inner").exists()
    assert not (folder / "first.capture/run.invocations/inner").exists()
    assert tree_of(native) == before


def test_native_refusal_is_recorded_and_the_before_state_survives(first):
    folder, native = first
    bundle = relocate(folder)
    before = tree_of(native)
    result = launch(folder, "second", *PROJECT, "--resume", "--design-budget", "1",
                    run_id="run-2", resume=bundle, at=native)
    assert result.returncode == 2
    receipt = json.loads((folder / "second/raw/stdout.log").read_text())
    assert receipt["code"] == "project:checkpoint_basis_changed" and receipt["restored"] is False
    assert tree_of(folder / "second/raw/run")[0] == before[0], "a refusal leaves the checkpoint bytes alone"
    ledger = sorted((folder / "second/raw/run.invocations").iterdir())
    assert len(ledger) == 2
    refused = json.loads((ledger[-1] / "invocation.json").read_text())
    assert refused["exit_code"] == 2 and refused["options"]["design_budget"] == 1
    assert verify(folder / "second")["case"]["run_id"] == "run-2"


def test_restore_helper_places_the_verified_before_state_at_the_original_location(first):
    folder, native = first
    bundle = relocate(folder)
    expected = tree_of(native)
    shutil.rmtree(native.parent)
    helper = [sys.executable, str(ROOT / "scripts/resume_native.py"), "restore", str(bundle)]
    wrong = subprocess.run([*helper, "--at", str(folder / "elsewhere/run")], capture_output=True, text=True, check=False)
    assert wrong.returncode == 1 and "not the output directory" in wrong.stderr
    assert not (folder / "elsewhere").exists()
    placed = subprocess.run([*helper, "--at", str(native)], capture_output=True, text=True, check=False)
    assert placed.returncode == 0, placed.stderr
    assert json.loads(placed.stdout)["invocations"] is True
    assert tree_of(native) == expected
    again = subprocess.run([*helper, "--at", str(native)], capture_output=True, text=True, check=False)
    assert again.returncode == 1 and "Refusing to overwrite" in again.stderr
    result = launch(folder, "second", *PROJECT, "--resume", run_id="run-2", resume=bundle, at=native)
    assert result.returncode == 1, result.stderr
    assert json.loads((folder / "second/raw/stdout.log").read_text())["restored"] is True


def test_resume_refuses_a_bundle_that_is_not_a_capture_of_a_project(tmp_path):
    folder = tmp_path.resolve()
    (folder / "public").mkdir()
    (folder / "public/broken.json").write_text("{")
    capture_one = subprocess.run(
        [sys.executable, str(SCRIPT), "--inputs", str(folder / "public"), "--out", str(folder / "line"),
         "--run-id", "l1", "--project-id", "proj", "--family-id", "fam", "--split", "development",
         "--", "line", "broken.json"], capture_output=True, text=True, check=False)
    assert capture_one.returncode != 0
    native = folder / "line.capture/run"
    result = launch(folder, "again", *PROJECT, "--resume", run_id="l2", resume=folder / "line", at=native)
    assert result.returncode == 2 and "not a live project capture" in result.stderr
    assert untouched(folder, "again") == []
    placed = subprocess.run([sys.executable, str(ROOT / "scripts/resume_native.py"), "restore", str(folder / "line"),
                             "--at", str(folder / "restored/run")], capture_output=True, text=True, check=False)
    assert placed.returncode == 1 and not (folder / "restored").exists()


def hanging_endpoint():
    """A server that accepts a connection and never answers, to hold a native call in flight."""
    server = socket.socket()
    server.bind(("127.0.0.1", 0))
    server.listen(4)
    arrived, held = threading.Event(), []

    def accept():
        while True:
            try:
                connection, _ = server.accept()
            except OSError:
                return
            held.append(connection)
            arrived.set()

    threading.Thread(target=accept, daemon=True).start()
    return server, arrived, f"http://127.0.0.1:{server.getsockname()[1]}"


def interrupted(folder, out, *options, **keywords):
    server, arrived, endpoint = hanging_endpoint()
    environment = {**DEAD, "UROBOROS_LLM_ENDPOINT": endpoint}
    command = [
        sys.executable, str(SCRIPT), "--inputs", str(folder / "public"), "--out", str(folder / out),
        "--run-id", keywords.pop("run_id"), "--project-id", "proj", "--family-id", "fam", "--split", "development",
        *keywords.pop("flags", []), "--", *options,
    ]
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=environment)
    try:
        assert arrived.wait(90), "the native call never reached the endpoint"
        time.sleep(0.5)
        process.send_signal(signal.SIGINT)
        stdout, stderr = process.communicate(timeout=90)
    finally:
        process.kill()
        server.close()
    return process.returncode, stdout, stderr


def test_interrupted_capture_and_interrupted_resume_stay_visible_and_resumable(tmp_path):
    folder = tmp_path.resolve()
    (folder / "public").mkdir()
    (folder / "public/brief.txt").write_text("Write a small command that prints one word in upper case.\n")
    code, _out, err = interrupted(folder, "first", *PROJECT, run_id="run-1")
    assert code != 0, err
    provenance = json.loads((folder / "first/raw/invocation.json").read_text())
    assert provenance["status"] == "interrupted"
    verify(folder / "first")
    native = folder / "first.capture/run"
    bundle = relocate(folder)
    code, _out, err = interrupted(
        folder, "second", *PROJECT, "--resume", run_id="run-2",
        flags=["--resume-from", str(bundle), "--resume-at", str(native)],
    )
    assert code != 0, err
    provenance = json.loads((folder / "second/raw/invocation.json").read_text())
    assert provenance["status"] == "interrupted" and provenance["resume"]["snapshot"]["status"] == "copied"
    assert provenance["resume"]["predecessor_status"] == "interrupted"
    verify(folder / "second")
    assert tree_of(folder / "second/raw/run") == tree_of(native)
    last = launch(folder, "third", *PROJECT, "--resume", run_id="run-3", resume=folder / "second", at=native)
    assert last.returncode in (1, 2), last.stderr
    assert verify(folder / "third")["case"]["run_id"] == "run-3"


@pytest.mark.skipif(not FOLIO.exists(), reason="the folio archive is not in this checkout")
def test_hand_assembled_archive_can_be_read_but_not_resumed(tmp_path):
    folder = tmp_path.resolve()
    (folder / "public").mkdir()
    (folder / "public/brief.txt").write_text("x\n")
    (folder / "archive").mkdir()
    with tarfile.open(FOLIO) as tar:
        tar.extractall(folder / "archive", filter="data")
    verify(folder / "archive")
    recorded = json.loads((folder / "archive/raw/project/project.json").read_text())["root"]
    result = launch(folder, "again", *PROJECT, "--resume", run_id="f2", resume=folder / "archive", at=recorded)
    assert result.returncode == 2 and "not a live project capture" in result.stderr
    assert untouched(folder, "again") == []
    placed = subprocess.run([sys.executable, str(ROOT / "scripts/resume_native.py"), "restore", str(folder / "archive"),
                             "--at", str(folder / "restored/run")], capture_output=True, text=True, check=False)
    assert placed.returncode == 1 and not (folder / "restored").exists()
