"""The stress corpus's briefs carry their worked examples (2C unit 23; docs/BUILD_SPEC.md, Phase 2C, unit 23).

Every brief of experiments/stress-20261205/MANIFEST.json that has a `>>>` line compiles through example_compiler with no
refusal and no conflict (example_conflicts) against its own declarations. The one brief with no example (adjust_value: its
intent gives no intended call) is listed here, so a brief that loses its examples is seen.
"""

import json
from pathlib import Path

import pytest

from uroboros import example_compiler, example_conflicts
from uroboros.brief import read_brief

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "experiments" / "stress-20261205" / "MANIFEST.json"
NO_EXAMPLES = {"experiments/stress-20261205/tasks/adjust_value/brief.txt"}


def _entries():
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _text(entry):
    return (ROOT / entry["brief"]).read_text(encoding="utf-8")


def _with_examples():
    return [entry for entry in _entries() if ">>>" in _text(entry)]


def test_the_only_brief_with_no_example_is_the_listed_one():
    without = {entry["brief"] for entry in _entries() if ">>>" not in _text(entry)}
    assert without == NO_EXAMPLES


@pytest.mark.parametrize("entry", _with_examples(), ids=lambda entry: entry["brief"])
def test_every_example_compiles_with_no_refusal_and_no_conflict(entry):
    brief = read_brief(_text(entry), entry["module"], (ROOT / entry["decl"]).read_text(encoding="utf-8"))
    assert brief.examples, "a brief with a >>> line has an example block"
    compiled = example_compiler.compile_all(brief)
    assert [(c.block_id, c.code, c.detail) for c in compiled if c.code != "compiled"] == []
    assert len(compiled) == len(brief.examples)
    assert example_conflicts.conflicts(compiled, brief) == ()
