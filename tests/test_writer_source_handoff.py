"""Archived fixed-definition failures reach the ordinary writer and later inquiry."""

from __future__ import annotations

import hashlib
import importlib
import json
from pathlib import Path

import pytest

from uroboros.harness import contract, detective, line, model, writer_source

EXPERIMENTS = Path(__file__).resolve().parents[1] / "experiments" / "transfer-20261113"
# These replay archived requests, which were recorded under the 4B profile without the output-headroom policy.
pytestmark = pytest.mark.usefixtures("historic_4b_profile")


@pytest.fixture
def archived(monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Archived source handoff requires the bounded observer")
    monkeypatch.syspath_prepend(str(EXPERIMENTS))
    probe = importlib.import_module("probe_writer_source_handoff")
    return probe, probe.writer.inputs()


@pytest.mark.parametrize(("arm", "code", "standing"), [
    ("syntax", "writer_source:execution_policy:inquiry:syntax_not_allowed:JoinedStr", "no_behavioral_judgment"),
    ("literal", "writer_source:contradicts", "fresh_contradiction"),
])
def test_archived_source_handoff_preserves_ordinary_schema_and_evidence(tmp_path, archived, arm, code, standing):
    probe, frozen = archived
    raw = probe._source(arm)
    source = json.loads(raw)["definition"]
    wire, original, handoff = probe.replay(frozen, raw, tmp_path / "replay")
    assert original["reply"] == raw
    assert handoff["code"] == code and handoff["standing"] == standing
    assert handoff["source"]["definition"] == source
    assert handoff["source"]["sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert list(wire["format"]["properties"]) == ["holes"]
    assert wire["format"] == frozen["wire"]["request"]["format"]
    assert wire["options"] == probe.writer.OPTIONS
    if arm == "syntax":
        assert handoff["source"]["denied_syntax"]["source"] == "f'invalid escape {a!r}'"
        assert "witnesses" not in handoff
    else:
        assert [row["expected"] for row in handoff["witnesses"]] == ["[3, 1]", "[3, 0]"]
        assert all(row["verdict"].startswith("contradicts:") for row in handoff["witnesses"])


def test_archived_source_survives_ast_truncation_to_real_inquiry(tmp_path, monkeypatch, archived):
    probe, frozen = archived
    writer = probe.writer
    path, seed = tmp_path / "contract.json", tmp_path / "learning.json"
    path.write_text(json.dumps(frozen["unit"]))
    seed.write_text(json.dumps(frozen["memory"]))
    profile = contract.MODELS[writer.KEY]
    monkeypatch.setitem(contract.MODELS, writer.KEY, {
        **profile, "options": {**profile["options"], **writer.OPTIONS}, "context_limit": writer.OPTIONS["num_ctx"],
    })
    real_play = contract.play

    def initial_replay(path, folder, *args, **options):
        if folder.name == "round_00":
            options["repairs"] = {writer.TARGET: frozen["repair"]}
        return real_play(path, folder, *args, **options)

    monkeypatch.setattr(contract, "play", initial_replay)
    calls = []
    archived_raw = probe._source("syntax")

    def chat(_endpoint, payload, *_):
        calls.append(payload)
        if len(calls) == 1:
            return archived_raw, {"done_reason": "stop"}
        if len(calls) in (2, 3):
            return "{", {"done_reason": "length"}
        assert len(calls) == 4
        return json.dumps({"answer": {"operation": "stop", "source": "", "claim": "", "revision_of": None}}), {"done_reason": "stop"}

    output = tmp_path / "line"
    with model.temperature_policy(0):
        result = line.execute_line(path, output, writer.KEY, "local", 1, chat=chat, runner=object(), repair_render="compact",
                                   inquiry_budget=1, learning_budget=0, learning_memory_file=seed)
    assert result["rounds"][0]["ending"] == "reply_budget"
    assert len(calls) == 4
    assert calls[1]["format"] == calls[2]["format"]
    assert calls[1]["messages"] == calls[2]["messages"]
    assert [row["options"]["num_predict"] for row in calls[:3]] == [2048, 2048, 4096]
    next_ast = json.loads(calls[1]["messages"][0]["content"])["repair"]["source_repair"]
    next_inquiry = json.loads(calls[3]["messages"][0]["content"])["repair"]
    assert next_inquiry["source_repair"] == next_ast
    sealed = json.loads((output / "inquiry_01" / "inquiry.json").read_text())["repair"]
    assert sealed["source_repair"] == next_ast
    assert "prior_source_repair" not in sealed["fill_failure"]
    rows = [json.loads(row) for row in (output / "round_00" / "calls.jsonl").read_text().splitlines()]
    assert rows[0]["reply"] == archived_raw
    assert not any("prior_source_repair" in row for row in rows[:-1])
    assert rows[-1]["prior_source_repair"] == next_ast


def test_long_definition_displays_bounded_prefix_and_identifies_full_source():
    source = "def sample():\n    return " + repr("\x01" * 2000)
    shown = writer_source.feedback({
        "qualname": "sample", "reply": json.dumps({"definition": source}),
        "source_repair": {"code": "writer_source:definition_shape"},
    }, "fixed-basis", "round_01")
    display = shown["source"]
    assert display["sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert display["bytes"] == len(source.encode())
    assert "definition" not in display
    assert source.startswith(display["prefix"])
    assert len(json.dumps(display["prefix"]).encode()) <= writer_source.MAX_DISPLAY_BYTES
