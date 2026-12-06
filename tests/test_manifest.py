"""The corpus manifest chains each progressive task's levels (docs/BUILD_SPEC.md, Phase 2S unit 11).

A level 2 to 4 carries the previous level's delivered module and handed-back module as two candidate paths; every
other entry carries null in both. RUN.md section 2 picks between the two candidates by the previous level's exit code.
"""

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "experiments" / "stress-20261205" / "MANIFEST.json"
KEYS = ("from_delivered", "from_handed_back")


@pytest.fixture(scope="module")
def entries() -> list[dict]:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _previous(entries: list[dict], entry: dict) -> dict:
    matches = [e for e in entries if e["task"] == entry["task"] and e["level"] == entry["level"] - 1]
    assert len(matches) == 1, f"no single previous level for {entry['task']} level {entry['level']}"
    return matches[0]


def test_every_entry_has_both_candidate_keys(entries):
    for entry in entries:
        for key in KEYS:
            assert key in entry, f"{entry['out']} has no {key}"


def test_entries_that_do_not_chain_carry_null(entries):
    for entry in entries:
        if entry["level"] is None or entry["level"] == 1:
            for key in KEYS:
                assert entry[key] is None, f"{entry['out']} {key} is not null"


def test_level_two_to_four_point_at_the_previous_level(entries):
    chained = [e for e in entries if e["level"] is not None and e["level"] >= 2]
    assert len(chained) == 18
    for entry in chained:
        previous = _previous(entries, entry)
        base = f"{previous['out']}/{previous['module']}"
        assert entry["from_delivered"] == f"{base}.py", entry["out"]
        assert entry["from_handed_back"] == f"{base}.handed_back.py", entry["out"]


def test_briefs_and_declarations_exist(entries):
    for entry in entries:
        assert (ROOT / entry["brief"]).is_file(), entry["brief"]
        assert (ROOT / entry["decl"]).is_file(), entry["decl"]
