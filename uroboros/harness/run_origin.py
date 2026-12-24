"""Best-effort run-origin sidecar for coding CLI invocations.

Writes OUT.invocations/<id>/invocation.json (sibling of OUT) plus exact bytes
of named public input files. Never alters dispatch behaviour or exit code.
"""

import hashlib
import json
import os
import platform
import stat
import sys
import uuid
from datetime import UTC, datetime
from pathlib import Path

COMMANDS = ("build", "line", "play", "project")
INPUT_ARGS = (
    "input",
    "source",
    "contract",
    "interface",
    "starter",
    "behavior_test",
    "organization",
    "repair_memory",
    "learning_memory",
)
SECRET_HINTS = ("key", "token", "secret", "password", "credential")


def _now():
    return datetime.now(UTC).isoformat()


def _warn(msg):
    print(f"run_origin: {msg}", file=sys.stderr)


def _plain(v):
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    if isinstance(v, (list, tuple)):
        return [_plain(x) for x in v]
    return str(v)


def _options(args):
    return {
        k: _plain(v)
        for k, v in sorted(vars(args).items())
        if not any(h in k.lower() for h in SECRET_HINTS)
    }


def _capture_file(path, name, inv_dir):
    """Copy exact bytes of an ordinary file; record failure rather than empty."""
    rec = {"field": name, "path": str(path)}
    try:
        st = os.lstat(path)
        if not stat.S_ISREG(st.st_mode):
            rec["status"] = "skipped_not_regular_file"
            return rec
        flags = (
            os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0)
        )
        fd = os.open(path, flags)
        with os.fdopen(fd, "rb") as f:
            opened = os.fstat(f.fileno())
            if not stat.S_ISREG(opened.st_mode) or not os.path.samestat(st, opened):
                raise OSError("input changed before reading")
            data = f.read()
            if (
                len(data) != opened.st_size
                or opened.st_mtime_ns != os.fstat(f.fileno()).st_mtime_ns
            ):
                raise OSError("input changed during reading")
        (inv_dir / "inputs").mkdir(exist_ok=True)
        (inv_dir / "inputs" / name).write_bytes(data)
        rec.update(
            status="captured",
            size=len(data),
            sha256=hashlib.sha256(data).hexdigest(),
            copy=f"inputs/{name}",
        )
    except OSError as e:
        rec.update(status="unreadable", error=f"{type(e).__name__}: {e}")
    return rec


def _inputs(args, inv_dir):
    out = []
    for arg in INPUT_ARGS:
        val = getattr(args, arg, None)
        if val is None:
            continue
        vals = val if isinstance(val, (list, tuple)) else [val]
        for i, v in enumerate(vals):
            if v is None:
                continue
            name = f"{arg}.{i}" if isinstance(val, (list, tuple)) else arg
            out.append(_capture_file(v, name, inv_dir))
    return out


def _write(inv_dir, record):
    tmp = inv_dir / f".invocation.json.{uuid.uuid4().hex}.tmp"
    tmp.write_text(json.dumps(record, sort_keys=True, separators=(",", ":")))
    os.replace(tmp, inv_dir / "invocation.json")


def _start(args):
    """Return (inv_dir, record) or (None, None) when journaling is impossible."""
    try:
        out = getattr(args, "out", None)
        if not out:
            return None, None
        out = Path(out)
        parent = out.parent / (out.name + ".invocations")
        if parent.is_symlink():
            _warn(f"refusing symlink journal parent {parent}")
            return None, None
        parent.mkdir(parents=True, exist_ok=True)
        inv_id = f"{datetime.now(UTC):%Y%m%dT%H%M%S%fZ}-{uuid.uuid4().hex[:8]}"
        inv_dir = parent / inv_id
        inv_dir.mkdir()
        record = {
            "format": "uroboros-invocation/1",
            "id": inv_id,
            "status": "started",
            "started_utc": _now(),
            "command": getattr(args, "command", None),
            "options": _options(args),
            "python": platform.python_version(),
            "cwd": os.getcwd(),
            "inputs": _inputs(args, inv_dir),
        }
        _write(inv_dir, record)
        return inv_dir, record
    except (OSError, ValueError, TypeError) as e:
        _warn(f"could not start journal: {type(e).__name__}: {e}")
        return None, None


def _finish(inv_dir, record, status, **extra):
    if inv_dir is None:
        return
    try:
        record.update(status=status, finished_utc=_now(), **extra)
        _write(inv_dir, record)
    except (OSError, ValueError, TypeError) as e:
        _warn(f"could not finalize journal: {type(e).__name__}: {e}")


def invoke(args, dispatch):
    """Run dispatch(args) once, journaling start and outcome; return its exit."""
    if getattr(args, "command", None) not in COMMANDS:
        return dispatch(args)
    inv_dir, record = _start(args)
    try:
        code = dispatch(args)
    except KeyboardInterrupt:
        _finish(inv_dir, record, "interrupted")
        raise
    except BaseException as e:
        _finish(inv_dir, record, "exception", exception=f"{type(e).__name__}: {e}")
        raise
    _finish(inv_dir, record, "exited", exit_code=_plain(code))
    return code
