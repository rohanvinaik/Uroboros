"""The fleet's own commands, called from the laptop: `squishos-fleet run`, `get` and `put`. No raw ssh, scp or rsync."""
from __future__ import annotations

import subprocess

from config import FLEET


def run(node: str, script: str, timeout: int = 120) -> tuple:
    """Run a shell script on a node; return (exit code, stdout, stderr). One argument after `--` is a shell script."""
    done = subprocess.run([FLEET, "run", node, "--timeout", str(timeout), "--", script], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout, done.stderr


def get(node: str, remote: str, local: str, timeout: int = 900) -> tuple:
    """Fetch one file from a node, sha256-verified by the fleet; return (exit code, stdout, stderr)."""
    done = subprocess.run([FLEET, "get", node, remote, local, "--timeout", str(timeout)], capture_output=True, text=True, check=False)
    return done.returncode, done.stdout, done.stderr
