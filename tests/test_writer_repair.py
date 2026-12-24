"""Compact presentation through public line repair, the adaptive retry and an archived production request."""

import hashlib
import json
import tarfile
from pathlib import Path

from tests.detective_replay import fixture
from tests.test_budget_inquiry import PARTIALS, TruncatedWire, initial_is_unmeasured
from tests.test_inquiry_candidate_line import experiment, whole_body
from tests.test_loop import WRITER, Junctions, Rounds, written
from tests.test_repair_line import checked_admission, replay_round
from tests.test_repair_prompt import seated
from uroboros.harness import (
    budget,
    contract,
    inquiry_slots,
    junction,
    line,
    writer_repair,
)


def test_line_sends_compact_witnesses_and_preserves_complete_repair(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", Junctions(False))
    good = {"holes": {"body": fixture("clamp")["contract"]["body"][0]["code"]}}
    frame = inquiry_slots.frame(whole_body(), "clamp")
    prefix = frame["preview"].splitlines()[0] + "\n    "
    source = json.dumps({"definition": prefix + 'return f"{low}"'})
    wire = TruncatedWire(experiment("return high"), source, json.dumps(good))
    out = tmp_path / "run"
    result = line.execute_line(
        written(tmp_path, whole_body()), out, WRITER, "local", 2, chat=wire,
        runner=Rounds(out, initial_is_unmeasured, replay_round(fixture("clamp"))),
        inquiry_budget=1, repair_render="compact",
    )
    assert result["outcome"] == "done" and wire.calls == 5
    initial, _, inquiry, source_request, writer = [json.loads(payload["messages"][0]["content"]) for payload in wire.payloads]
    assert source_request["reply"]["prefix"] == prefix
    assert "repair" not in initial and "record" not in inquiry["repair"]
    brief = writer["repair"]
    assert brief["source_repair"]["code"].startswith("writer_source:execution_policy:")
    assert brief["ending"] == "learning:contradicts"
    assert brief["origin"] == {"ending": "reply_budget", "judgment": "representation_incomplete"}
    assert brief["latest_rejected_cells"] == [{"cell": "body", "source": "return high"}]
    evidence = (out / "round_01" / brief["record"]["file"]).read_bytes()
    assert len(evidence) == brief["record"]["bytes"]
    assert hashlib.sha256(evidence).hexdigest() == brief["record"]["sha256"]
    full = json.loads(evidence)
    assert full["fill_failure"]["reply"] == PARTIALS[-1]
    assert full["learning_check"]["status"] == "contradicts"
    assert brief["witnesses"] == full["witnesses"] and brief["witnesses"]
    assert writer["learning"] == full["learning"]


def test_compact_retry_preserves_schema_exclusions_prompt_and_larger_allowance():
    unit = seated("pairs.form.json")
    name = next(q for q in contract.call_order(unit) if q.endswith("read_pair"))
    model = contract.MODELS["qwen3.5-4b"]
    repair = {"ending": "intent:contradicts", "rejected": [{"choices": {"split_at": "first"}}]}
    brief = writer_repair.project(repair, {})
    request = contract.call_payload(unit, name, model, "ollama", repair, writer_brief=brief)
    sends = []

    def truncated_once(_endpoint, payload, _timeout, _api):
        sends.append(payload)
        if len(sends) == 1:
            return "{", {"done_reason": "length"}
        return '{"choices":{"split_at":"last"}}', {"done_reason": "stop"}

    entries, reply, code = contract._ask(truncated_once, "", "ollama", 1, unit, name, model, repair, request, writer_brief=brief)
    assert code == "" and reply == {"choices": {"split_at": "last"}}
    assert len(entries) == len(sends) == 2
    initial, retry = sends
    assert initial["format"]["properties"]["choices"]["properties"]["split_at"]["enum"] == ["last"]
    assert initial["messages"] == retry["messages"] and initial["format"] == retry["format"]
    assert json.loads(retry["messages"][0]["content"])["repair"] == brief
    assert initial["options"]["num_predict"] < retry["options"]["num_predict"]


def test_whole_witnesses_fit_independently_and_oversized_fields_are_counted():
    original = {"call": "f(1)", "observed": {"returns": "True"}, "expected": "1"}
    repair = {
        "ending": "bad_reply:repeated",
        "diagnosis": {"ending": "intent:contradicts", "witnesses": [{"call": "Ω" * 4000}, original]},
        "rejected": [None, {"choices": {"slot": "Ω" * 2048}}],
    }
    brief = writer_repair.project(repair, {})
    assert brief["previous_ending"] == "intent:contradicts" and brief["witnesses"] == [original]
    assert brief["omitted"] == {"witnesses": 1, "latest_rejected_cells": 1, "rejected_assignments": 2}
    assert "latest_rejected_cells" not in brief
    assert writer_repair.project({}, {})["format"] == "uroboros.writer-repair/1"


def test_malformed_optional_evidence_is_preserved_on_disk(tmp_path):
    repair = {
        "ending": "bad_reply:repeated", "diagnosis": 1, "fill_failure": "unknown",
        "origin": False, "witnesses": 9, "rejected": {"unknown": True},
        "prior_code": chr(0xD800),
    }
    brief = writer_repair.capture(tmp_path, repair, {})
    assert brief["omitted"] == {"witnesses_field": 1, "rejected_field": 1}
    assert "witnesses" not in brief and "latest_rejected_cells" not in brief
    assert json.loads((tmp_path / brief["record"]["file"]).read_bytes()) == repair
    repair["witnesses"] = [None, {"call": chr(0xD800)}]
    assert writer_repair.project(repair, {})["omitted"]["witnesses"] == 2


def test_archived_field_lengths_record_and_compact_requests(tmp_path, historic_4b_profile):
    archive = Path(__file__).resolve().parents[1] / "experiments/transfer-20261113/results/local4b-construction-03/evidence.tar.gz"
    base = "campaign/recipients/17-field_lengths-relevant/"
    with tarfile.open(archive) as tar:
        row = json.load(tar.extractfile(base + "process/wire/call_0004.json"))
        unit = json.load(tar.extractfile(base + "project/attempt_00/round_01/contract.json"))
    actual = row["request"]
    original = json.loads(actual["messages"][0]["content"])
    repair = {**original["repair"], "learning": original["learning"]}
    name = original["target"]
    key = "qwen3.5-4b"
    profile = contract.MODELS[key]
    model = {**profile, "write_calibration": budget.profile_calibration(key, profile)}
    record = contract.call_payload(unit, name, model, "ollama", repair)["payload"]
    current = json.loads(record["messages"][0]["content"])
    intent = current["function"]["writer_intent"]
    assert intent["relations"] and intent["restatement"]
    current["function"].pop("writer_intent")
    assert current == original
    assert {key: value for key, value in record.items() if key != "messages"} == {
        key: value for key, value in actual.items() if key != "messages"
    }
    holes = contract._find(unit, name)[0]["ast_template"]["holes"]
    brief = writer_repair.capture(tmp_path, repair, holes)
    assert brief == writer_repair.project(repair, holes)
    assert json.loads((tmp_path / brief["record"]["file"]).read_bytes()) == repair
    compact = contract.call_payload(unit, name, model, "ollama", repair, writer_brief=brief)["payload"]
    assert actual["format"] == compact["format"]
    assert actual["options"]["num_predict"] == compact["options"]["num_predict"]
    assert actual["options"]["temperature"] == compact["options"]["temperature"] == 0
    projected = json.loads(compact["messages"][0]["content"])
    assert projected == {**original, "function": {**original["function"], "writer_intent": intent}, "repair": brief}
    assert brief["witnesses"] == original["repair"]["witnesses"] and len(brief["witnesses"]) == 2
    assert brief["latest_rejected_cells"] and "omitted" not in brief
    assert len(compact["messages"][0]["content"].encode()) < len(actual["messages"][0]["content"].encode()) // 8
