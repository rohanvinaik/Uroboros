"""Fixed-definition writer repairs through the production play and line."""

import json

import pytest

from tests.detective_replay import fixture
from tests.test_budget_inquiry import TruncatedWire, initial_is_unmeasured
from tests.test_inquiry_candidate_line import experiment, whole_body
from tests.test_loop import WRITER, Junctions, Rounds, written
from tests.test_repair_line import checked_admission, replay_round
from uroboros.harness import (
    contract,
    inquiry_slots,
    junction,
    learning,
    line,
    local_calls,
    project,
)

GOOD = "return min(max(value, low), high)"


def _source(body):
    frame = inquiry_slots.frame(whole_body(), "clamp")
    return frame["preview"].splitlines()[0] + "\n    " + body


@pytest.mark.parametrize("source,code", [
    (_source(GOOD), "writer_source:checked"),
    (_source("return high"), "writer_source:repeated"),
    (_source("return high + 1"), "writer_source:contradicts"),
    ("def clamp(value, low, high) -> int:\n    " + GOOD, "writer_source:signature_envelope"),
    (_source(GOOD) + "\n\nx = 1", "writer_source:definition_shape"),
])
def test_source_repair_uses_checked_transport_then_normal_writer_path(tmp_path, monkeypatch, source, code):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    out = tmp_path / "run"
    native = {"definition": source}
    ordinary = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    wire = TruncatedWire(experiment("return high"), json.dumps(native), json.dumps(ordinary))
    result = line.execute_line(
        written(tmp_path, whole_body()), out, WRITER, "local", 2, chat=wire,
        runner=Rounds(out, initial_is_unmeasured, replay_round(fixture("clamp"))),
        inquiry_budget=1, repair_render="compact",
    )
    assert result["outcome"] == "done"
    rows = [json.loads(row) for row in (out / "round_01" / "calls.jsonl").read_text().splitlines()]
    assert len(rows) == (1 if code == "writer_source:checked" else 2)
    entry = rows[0]
    assert entry["write_budget"]["form"] == "source_definition:v2"
    assert entry["write_budget"]["repair_space_sigma"] is None
    assert entry["write_budget"]["checked_repair_points"]["contradicted_witnesses"]
    assert json.loads(entry["reply"]) == native
    assert entry["source_repair"]["code"] == code
    form = entry["request"]["format"]
    assert form["properties"]["definition"]["x-uroboros-string-encoding"] == "canonical-json/1"
    assert not local_calls.matches({"holes": {"body": _source(GOOD)}}, form)
    assert not local_calls.matches({"definition": "def clamp():\n    return 1"}, form)
    if code == "writer_source:checked":
        assert entry["fill"] == "filled" and entry["source_repair"]["typed_reply"]
        assert entry["source_repair"]["witnesses"][0]["verdict"] == "entailed"
    else:
        repair = json.loads(rows[1]["request"]["messages"][0]["content"])["repair"]
        assert repair["source_repair"]["code"] == code
        if code == "writer_source:contradicts":
            assert repair["source_repair"]["witnesses"][0]["verdict"].startswith("contradicts:")
        assert rows[1]["fill"] == "filled"


@pytest.mark.parametrize("compact", [False, True])
def test_broader_retained_refusal_keeps_effective_typed_reply(tmp_path, compact):
    unit = whole_body()
    original = written(tmp_path, unit)
    ledger = learning.retain(learning.empty(), unit, "clamp", {
        "id": "broader", "call": "clamp(5, 1, 3)", "observed": {"returns": "1"},
    })["memory"]
    repair = {"judgment": "code_wrong", "ending": "learning:contradicts", "witnesses": [
        {"call": "clamp(0, 1, 3)", "observed": {"returns": "3"}, "expected": "1"},
    ]}
    typed = {"holes": {"body": [{"_type": "Return", "value": {"_type": "Name", "id": "low", "ctx": "Load"}}]}}
    raw = json.dumps({"definition": _source("return low")} if compact else typed)
    out = tmp_path / "source"
    result = contract.play(original, out, WRITER, chat=lambda *_: (raw, {"done_reason": "stop"}),
                           runner=object(), repairs={"clamp": repair}, compact_writer=compact, learning_memory=ledger)
    [entry] = [json.loads(row) for row in (out / "calls.jsonl").read_text().splitlines()]
    assert result["skipped"] == ["learning:contradicts@clamp"]
    assert entry["fill"] == "learning:contradicts" and entry["reply"] == raw
    if compact:
        assert entry["source_repair"]["code"] == "writer_source:checked"
        typed = entry["source_repair"]["typed_reply"]
    else:
        assert "source_repair" not in entry and "holes" in entry["request"]["format"]["properties"]
    assert line._refused_reply({"fill_failure": entry}) == typed


def test_closed_project_restores_source_repair_without_another_call(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    source = written(tmp_path, whole_body())
    out = tmp_path / "project"
    wire = TruncatedWire(experiment("return high"), json.dumps({"definition": _source(GOOD)}))
    options = {"design_budget": 0, "inquiry_budget": 1, "repair_render": "compact",
               "chat": wire, "runner": Rounds(out / "attempt_00", initial_is_unmeasured, replay_round(fixture("clamp")))}
    result = project.run(source, out, WRITER, **options)
    assert result["outcome"] == "done" and wire.calls == 4
    relative = "attempt_00/round_01/calls.jsonl"
    evidence = (out / relative).read_bytes()
    assert json.loads(evidence)["source_repair"]["code"] == "writer_source:checked"
    restored = project.run(source, out, WRITER, resume=True, **options)
    assert restored["restored"] and restored["outcome"] == "done" and wire.calls == 4
    assert (out / relative).read_bytes() == evidence
