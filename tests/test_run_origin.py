import argparse
import json

import pytest

from uroboros.harness import run_origin


def _args(tmp_path, **kw):
    base = {"command": "build", "out": str(tmp_path / "OUT"), "api_key": "test-value"}
    base.update(kw)
    return argparse.Namespace(**base)


def _record(tmp_path):
    dirs = list((tmp_path / "OUT.invocations").iterdir())
    assert len(dirs) == 1
    return dirs[0], json.loads((dirs[0] / "invocation.json").read_text())


def test_exit_code_bytes_and_secret_exclusion(tmp_path):
    src = tmp_path / "a.txt"
    src.write_bytes(b"\x00\xffraw")
    calls = []
    code = run_origin.invoke(
        _args(tmp_path, source=str(src)), lambda a: calls.append(1) or 7
    )
    assert code == 7 and len(calls) == 1
    d, rec = _record(tmp_path)
    assert rec["status"] == "exited" and rec["exit_code"] == 7
    assert "api_key" not in rec["options"]
    assert (d / "inputs" / "source").read_bytes() == b"\x00\xffraw"
    assert not (tmp_path / "OUT").exists()  # sidecar never touches target


def test_missing_input_recorded_as_unreadable(tmp_path):
    args = _args(tmp_path, source=str(tmp_path / "nope"))
    assert run_origin.invoke(args, lambda a: 2) == 2
    _, rec = _record(tmp_path)
    assert rec["inputs"][0]["status"] == "unreadable"
    assert rec["exit_code"] == 2


def test_two_invocations_distinct(tmp_path):
    for _ in range(2):
        run_origin.invoke(_args(tmp_path), lambda a: 0)
    dirs = list((tmp_path / "OUT.invocations").iterdir())
    assert len({d.name for d in dirs}) == 2


def test_keyboard_interrupt_finalizes(tmp_path):
    def boom(a):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        run_origin.invoke(_args(tmp_path), boom)
    _, rec = _record(tmp_path)
    assert rec["status"] == "interrupted"


def test_exception_rethrown_and_recorded(tmp_path):
    def boom(a):
        raise RuntimeError("bad")

    with pytest.raises(RuntimeError):
        run_origin.invoke(_args(tmp_path), boom)
    _, rec = _record(tmp_path)
    assert rec["status"] == "exception" and "bad" in rec["exception"]


def test_unwritable_out_still_dispatches(tmp_path):
    args = _args(tmp_path, out=str(tmp_path / "no" / "deep" / "OUT"))
    assert run_origin.invoke(args, lambda a: 3) == 3


def test_symlink_journal_parent_refused(tmp_path):
    target = tmp_path / "elsewhere"
    target.mkdir()
    (tmp_path / "OUT.invocations").symlink_to(target)
    assert run_origin.invoke(_args(tmp_path), lambda a: 0) == 0
    assert list(target.iterdir()) == []


def test_non_coding_command_passthrough(tmp_path):
    assert run_origin.invoke(_args(tmp_path, command="other"), lambda a: 5) == 5
    assert not (tmp_path / "OUT.invocations").exists()
