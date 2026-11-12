"""Intent-authored tests for containment (docs/ARCHITECTURE.md, The build, item 5): every subprocess that can run
model-written code through Detective runs under an operating-system sandbox that denies the network and every file
write outside its own folder, the system temporary directory, ``/dev`` and Detective's telemetry. Where there is no
sandbox the run goes ahead and its record names why. The profile and the disposition are pure and pinned here; one real
check, on macOS, runs a contained process against the kernel."""

from __future__ import annotations

import json
import os
import re
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

from uroboros.harness import detective

RULE = re.compile(r'\((subpath|literal|prefix) "((?:[^"\\]|\\.)*)"\)')
TEMPS = ["/private/var/folders/xy/abc/T", "/private/tmp"]
HOME = "/Users/someone"
TELEMETRY = {
    ("literal", "/Users/someone/.detective"),
    ("literal", "/Users/someone/.detective/telemetry.json"),
    ("prefix", "/Users/someone/.detective/telemetry.json.tmp-"),
}


def allowed(profile: str) -> list:
    """The write rules a profile carves out, each ``(filter, path)`` with its string literal read back."""
    return [(kind, re.sub(r"\\(.)", r"\1", text)) for kind, text in RULE.findall(profile)]


# ── Whether a run is contained ───────────────────────────────────────────────────────────────────────────────────────


def test_a_run_is_sandboxed_only_where_every_fact_allows_it_and_otherwise_names_why():
    case = detective.sandbox_disposition
    assert case("darwin", "", True, True) == "sandboxed"
    assert case("darwin", "0", True, True) == "opted_out"  # the person's choice, said first, even where one is available
    assert case("linux", "0", False, False) == "opted_out"
    assert case("linux", "", False, False) == "unavailable:platform"
    assert case("win32", "", True, True) == "unavailable:platform"
    assert case("darwin", "", False, False) == "unavailable:no_sandbox_exec"
    assert case("darwin", "", True, False) == "unavailable:refused"  # present, but no sandbox could be applied
    assert case("darwin", "1", True, True) == case("darwin", "off", True, True) == "sandboxed"  # only "0" opts out


def test_an_explicit_opt_out_is_read_from_the_environment_without_probing(monkeypatch):
    monkeypatch.setenv("UROBOROS_SANDBOX", "0")
    monkeypatch.setattr(detective, "_sandbox_applies", lambda: pytest.fail("probed a sandbox the person opted out of"))
    assert detective.sandbox_state() == "opted_out"
    assert detective.sandboxed(["python", "-V"], Path("/anywhere")) == ["python", "-V"]


# ── The profile ──────────────────────────────────────────────────────────────────────────────────────────────────────


def test_the_profile_denies_the_network_and_every_write_but_the_run_the_temporary_directory_dev_and_telemetry():
    profile = detective.sandbox_profile("/work/run", TEMPS, HOME)
    lines = profile.splitlines()
    assert lines[:5] == ["(version 1)", "(allow default)", "(deny network*)", "(deny file-write*)", "(allow file-write*"]
    assert set(allowed(profile)) == {
        ("subpath", "/work/run"),
        ("subpath", "/private/var/folders/xy/abc/T"),
        ("subpath", "/private/tmp"),
        ("subpath", "/dev"),
        *TELEMETRY,
    }
    assert "(allow network" not in profile and profile.count("(allow") == 2  # the default, and the writes carved out
    assert ("subpath", HOME) not in allowed(profile) and ("subpath", HOME + "/.detective") not in allowed(profile)


def test_a_run_with_no_folder_of_its_own_writes_only_the_temporary_directory_dev_and_telemetry():
    profile = detective.sandbox_profile("", [*TEMPS, "/private/tmp"], HOME)
    assert allowed(profile) == [
        ("subpath", "/private/var/folders/xy/abc/T"),
        ("subpath", "/private/tmp"),
        ("subpath", "/dev"),
        ("literal", "/Users/someone/.detective"),
        ("literal", "/Users/someone/.detective/telemetry.json"),
        ("prefix", "/Users/someone/.detective/telemetry.json.tmp-"),
    ]


def test_a_quote_or_backslash_in_a_path_cannot_close_its_string_and_write_a_rule_of_its_own():
    hostile = '/work/a") (subpath "/'
    profile = detective.sandbox_profile(hostile, TEMPS, HOME)
    assert ("subpath", hostile) in allowed(profile) and ("subpath", "/") not in allowed(profile)
    assert len(allowed(profile)) == 7
    odd = "/work/back\\slash \"and\" quote"
    assert ("subpath", odd) in allowed(detective.sandbox_profile(odd, TEMPS, HOME))


# ── Where the sandbox is applied ─────────────────────────────────────────────────────────────────────────────────────


def ran(monkeypatch, state: str, returncode: int = 0, stdout: str = "") -> list:
    """Every command ``detective`` hands to ``subprocess.run`` under ``state``; each is answered ``returncode``."""
    monkeypatch.setattr(detective, "sandbox_state", lambda: state)
    seen: list = []

    def fake(command, **kwargs):
        seen.append(command)
        return subprocess.CompletedProcess(command, returncode, stdout, "")

    monkeypatch.setattr(detective.subprocess, "run", fake)
    return seen


def test_sandboxed_wraps_a_command_in_sandbox_exec_with_the_profile_for_its_resolved_folder(monkeypatch, tmp_path):
    monkeypatch.setattr(detective, "sandbox_state", lambda: "sandboxed")
    (tmp_path / "run").mkdir()
    (tmp_path / "alias").symlink_to(tmp_path / "run")
    command = detective.sandboxed(["python", "-m", "Detective"], tmp_path / "alias")
    assert command[:2] == [detective.SANDBOX_EXEC, "-p"] and command[3:] == ["python", "-m", "Detective"]
    assert ("subpath", os.path.realpath(tmp_path / "run")) in allowed(command[2])  # the kernel matches the real path


@pytest.mark.parametrize("state", ["opted_out", "unavailable:platform", "unavailable:no_sandbox_exec", "unavailable:refused"])
def test_without_a_sandbox_the_command_runs_as_it_was_and_the_run_records_why(monkeypatch, tmp_path, state):
    seen = ran(monkeypatch, state)
    record = detective.run(["regime", "."], tmp_path, {"pythonpath": "", "python": "python"})
    assert seen == [["python", "-m", "Detective", "regime", ".", "--json"]]
    assert record["sandbox"] == state


def test_every_subprocess_that_can_run_model_code_is_contained(monkeypatch, tmp_path):
    seen = ran(monkeypatch, "sandboxed", stdout="{}")
    eng = {"pythonpath": "", "python": "python"}
    record = detective.run(["regime", "."], tmp_path, eng)
    detective.pins_integrity([str(tmp_path / "tests" / "test_x.py")], eng)
    detective.place_certificates(tmp_path / "target", "m.py", {}, eng)
    assert record["sandbox"] == "sandboxed" and [command[0] for command in seen] == [detective.SANDBOX_EXEC] * 3
    detective_run, integrity, placement = (allowed(command[2]) for command in seen)
    assert ("subpath", os.path.realpath(tmp_path)) in detective_run
    assert not [rule for rule in integrity if rule[1].startswith(os.path.realpath(tmp_path))]  # it only reads
    assert ("subpath", os.path.realpath(tmp_path / "target")) in placement


# ── The kernel, for real ─────────────────────────────────────────────────────────────────────────────────────────────

PROBE = r"""
import errno, json, os, socket, sys

outside, sibling, port = sys.argv[1], sys.argv[2], int(sys.argv[3])


def attempt(act):
    try:
        act()
        return "written"
    except OSError as exc:
        return errno.errorcode.get(exc.errno, str(exc.errno))


def connect():
    with socket.create_connection(("127.0.0.1", port), timeout=5):
        pass


print(json.dumps({
    "inside": attempt(lambda: open("inside.txt", "w").write("in")),
    "outside": attempt(lambda: os.mkdir(outside)),
    "sibling": attempt(lambda: open(os.path.join(sibling, "x"), "w").write("x")),
    "link": attempt(lambda: os.symlink(os.path.dirname(outside), "up")),
    "through_link": attempt(lambda: open(os.path.join("up", os.path.basename(outside)), "w").write("x")),
    "network": attempt(connect),
}))
"""


@pytest.mark.skipif(sys.platform != "darwin", reason="the operating-system sandbox is built for macOS only")
def test_a_sandboxed_process_writes_inside_its_folder_and_nowhere_outside_it(monkeypatch, tmp_path):
    """The system temporary directory is moved to a folder of its own beside the run, so the run's own rule is the only
    one that can let a write in: the contrast, the same probe contained with no folder of its own, is refused inside
    too. The run folder has a space and a quote in its name and is handed over by a symlink's spelling, so the
    profile's escaping and its resolution both meet the real kernel; a sibling whose name begins with the run folder's
    is outside it. EPERM is the sandbox's own answer: an ordinary mkdir here succeeds, and a refused connection is
    ECONNREFUSED."""
    monkeypatch.delenv("UROBOROS_SANDBOX", raising=False)
    state = detective.sandbox_state()
    if state != "sandboxed":
        pytest.skip(f"no sandbox on this machine: {state}")
    moved = tmp_path / "tmp"
    moved.mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(moved))
    monkeypatch.setenv("TMPDIR", str(moved))
    workspace = tmp_path / 'run "one" here'
    sibling = tmp_path / 'run "one" here-x'
    workspace.mkdir()
    sibling.mkdir()
    (tmp_path / "alias").symlink_to(workspace)
    outside = tmp_path / "outside"
    with socket.create_server(("127.0.0.1", 0)) as listener:
        probe = [sys.executable, "-c", PROBE, str(outside), str(sibling), str(listener.getsockname()[1])]
        done = subprocess.run(detective.sandboxed(probe, tmp_path / "alias"), cwd=tmp_path / "alias", capture_output=True, text=True, check=False, timeout=60)
        assert done.returncode == 0, done.stderr
        assert json.loads(done.stdout) == {
            "inside": "written",
            "outside": "EPERM",
            "sibling": "EPERM",
            "link": "written",
            "through_link": "EPERM",
            "network": "EPERM",
        }
        assert (workspace / "inside.txt").read_text() == "in" and not outside.exists() and not list(sibling.iterdir())
        (workspace / "inside.txt").unlink()
        bare = subprocess.run(detective._contained(probe, None)[0], cwd=workspace, capture_output=True, text=True, check=False, timeout=60)
        assert json.loads(bare.stdout)["inside"] == "EPERM" and not (workspace / "inside.txt").exists()
