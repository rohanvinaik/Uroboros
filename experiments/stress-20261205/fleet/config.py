"""The fixed names of the fleet run: where the work lives on a node and on the laptop, and which nodes take part.

Standard library only. Read by answers.py and collect.py (run on the laptop); run_task.py (run on a node, Python 3.9)
carries its own copy of the two names it needs, because it is sent to the nodes alone.
"""
from __future__ import annotations

import os
from pathlib import Path

STRESS = Path(__file__).resolve().parent.parent          # experiments/stress-20261205 in the laptop's checkout
ROOT = STRESS.parent.parent                              # the repository root
MANIFEST = STRESS / "MANIFEST.json"
RUNS = STRESS / "runs"
SUMMARY = STRESS / "SUMMARY.md"

# on a node, relative to its home: the job's work dir (io/, questions/) and the staged Uroboros checkout
NODE_WORK = "uroboros-corpus-20261205"
NODE_URO = "tools/Uroboros"

# the four nodes other than the laptop (Rohan, 2026-12-05: "the other four computers"); the first is the pilot
NODES = ["squishhub", "homebridge", "sanjays-macbook-air", "sanjays-imac"]

FLEET = os.environ.get("SQUISHOS_FLEET") or str(Path.home() / "Projects/SquishOS/.venv/bin/squishos-fleet")
