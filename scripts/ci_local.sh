#!/usr/bin/env bash
# The one gate (docs/ARCHITECTURE.md, The build, item 5). From the repository root, in order:
#   1. the setup receipt: the revision, the interpreter, the engines it measures with, and the sandbox it runs under;
#   2. the frozen sync: uv.lock must already hold what pyproject.toml asks for (--locked), and nothing is fetched;
#   3. the fast suite;
#   4. --help on each of the five console entry points, as installed;
#   5. the acceptance scenarios: the real line, with the Detective and Wesker checked out beside it, over a scripted
#      model. Each xfails until its build item lands, so an xfail is not a failure; an error or an unexpected failure is.
# It needs no network (UV_OFFLINE) and no model. Every step after the sync runs the environment the sync checked
# (--no-sync). The first failing step ends the gate, nonzero, and names itself.
set -euo pipefail
cd "$(dirname "$0")/.."

export UV_OFFLINE=1
current="start"
trap 'echo "gate: FAIL at ${current}" >&2' ERR

step() {
  current="$1"
  printf '\n== %s\n' "$1"
}

step "receipt"
echo "revision $(git rev-parse --short HEAD)$(git diff --quiet HEAD -- && echo '' || echo ' +uncommitted')"
uv --version

step "sync (frozen)"
uv sync --locked --extra dev

step "receipt (environment)"
uv run --no-sync python - <<'PY'
import os
import subprocess
import sys

from uroboros.harness import detective


def git(root, *args):
    return subprocess.run(["git", "-C", root, *args], capture_output=True, text=True).stdout.strip()


eng = detective.engine()
print("python", sys.version.split()[0], sys.executable)
print("engines", eng["state"])
for root in filter(None, eng["pythonpath"].split(os.pathsep)):
    print(" ", root, git(root, "rev-parse", "--short", "HEAD") or "unversioned", "+uncommitted" if git(root, "status", "--porcelain") else "")
print("sandbox", detective.sandbox_state())
PY

step "fast suite"
uv run --no-sync pytest -q -rs

step "entry points"
for entry in uroboros uroboros-admission uroboros-cassette uroboros-crawl uroboros-launch; do
  current="entry point ${entry} --help"
  uv run --no-sync "${entry}" --help > /dev/null
  echo "${entry} --help: ok"
done

step "scenarios"
uv run --no-sync pytest -m scenario -q -rsxX

current="done"
echo
echo "gate: pass"
