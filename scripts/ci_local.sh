#!/usr/bin/env bash
# The one gate, as the package now stands (docs/BUILD_SPEC.md, First unit: the old code was deleted and the gate
# covers only the new code as it lands). From the repository root, in order:
#   1. the revision, and the uv version;
#   2. the frozen sync: uv.lock must already hold what pyproject.toml asks for (--locked), and nothing is fetched;
#   3. the environment receipt: the interpreter, and the sibling engines Detective and Wesker by revision;
#   4. the fast suite, in parallel (pytest-xdist, the logical cores minus 2);
#   5. --help on each console script declared in pyproject.toml, as installed; with none declared, it says so and passes.
# What the gate covers grows with docs/BUILD_SPEC.md; a new step is added there in the same unit that needs it.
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
uv run --no-sync python -c 'import sys; print("python", sys.version.split()[0], sys.executable)'
for root in ../Detective ../Wesker; do
  rev="$(git -C "$root" rev-parse --short HEAD 2>/dev/null || true)"
  dirty=""
  if [ -n "$(git -C "$root" status --porcelain 2>/dev/null || true)" ]; then dirty=" +uncommitted"; fi
  echo "  ${root} ${rev:-unversioned}${dirty}"
done

step "fast suite"
# In parallel across the cores (Rohan, 2026-12-08, "Yes, parallel"): the logical cores minus 2, at least 1.
cores="$(sysctl -n hw.logicalcpu 2>/dev/null || nproc 2>/dev/null || echo 3)"
workers=$(( cores > 3 ? cores - 2 : 1 ))
uv run --no-sync pytest -q -rs -n "$workers"

step "entry points"
entries="$(uv run --no-sync python -c 'import tomllib; print("\n".join(tomllib.load(open("pyproject.toml", "rb")).get("project", {}).get("scripts", {})))')"
if [ -z "$entries" ]; then
  echo "entry points: none declared"
else
  while IFS= read -r entry; do
    current="entry point ${entry} --help"
    uv run --no-sync "${entry}" --help > /dev/null
    echo "${entry} --help: ok"
  done <<< "$entries"
fi

current="done"
echo
echo "gate: pass"
