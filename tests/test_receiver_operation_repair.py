"""Checked constructor failures change the actual typed repair request."""

import json
import shutil
from copy import deepcopy
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import (
    build,
    detective,
    interface_repair,
    receiver_ast,
    receiver_operation_repair,
)

SUPPORT = """from abc import ABC

class MeterBase(ABC):
    def read(self, value): ...
    def fixed(self): ...
"""
STARTER = """from meter_base import MeterBase

class Meter(MeterBase):
    def read(self, value): return MeterBase(missing)
    def fixed(self): return 8
"""


@pytest.fixture
def checked_trial(tmp_path, monkeypatch, typed_receiver_reply):
    if detective.sandbox_state() != "sandboxed" or not any(shutil.which(t) for t in ("ruff", "ty")):
        pytest.skip("requires candidate isolation and a local analyzer")
    calls, wires = [], []
    prepare = receiver_operation_repair.prepare

    def capture(*args):
        calls.append(args)
        return prepare(*args)

    monkeypatch.setattr(receiver_operation_repair, "prepare", capture)
    frame = {"module": "meter_base", "source": SUPPORT, "starter": STARTER}
    spec = {"path": "meter.py", "prose": "read(0) returns 4\nfixed() returns 8", "interface": frame}

    def writer(_endpoint, payload, _timeout, _api):
        wires.append(payload)
        if len(wires) == 1:
            assert set(payload["format"]["properties"]) == {"replacement"}
            return json.dumps({"replacement": {"_type": "Constant", "value": 0}}), {}
        bodies = payload["format"]["properties"]["bodies"]
        assert set(bodies["properties"]) == {"read"}
        assert bodies["properties"]["read"]["items"] == {"$ref": "#/$defs/stmt"}
        # The same call AST is valid when it resolves to another lexical binding.
        return typed_receiver_reply("def read(self, value):\n    MeterBase = lambda operand: operand + 4\n"
                                    "    return MeterBase(0)")

    result = build.build(spec, tmp_path / "run", "qwen3.5-4b", chat=writer, interface_attempts=2)
    return result, calls, wires


def test_call_obstruction_reopens_owning_method_on_retained_source(checked_trial):
    result, calls, wires = checked_trial
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert len(calls) == 1
    trial, repair = result["attempts"]
    move = trial["repair_move"]
    warrant = move["warrant"]
    prior = trial["construction"]["warrant"]
    assert trial["selected"] is False and trial["gained"] == trial["lost"] == []
    assert trial["baseline"] == move["source_sha256"] == repair["baseline"]
    assert trial["candidate"] == warrant["trial"]["source_sha256"] != repair["baseline"]
    assert warrant["trial"]["adopted"] is False and warrant["behavior_authority"] is False
    assert warrant["row"] == prior["row"] and warrant["prefix"] == prior["prefix"]
    assert warrant["observer_sha256"] == result["observer_sha256"]
    assert warrant["protected"] == prior["protected"] == ["history:0:1"]
    assert warrant["blocked_call"]["path"] == [0, "value"]
    assert warrant["proof"]["accepts"] == [0, 0]
    assert repair["construction"]["warrant"] == warrant
    assert repair["wire_construction"]["scope"] == ["read"] and repair["wire_construction"]["site"] is None
    assert repair["wire_construction"]["schema_sha256"] == receiver_ast.schema_sha256(wires[1]["format"])
    assert repair["selected"] and repair["lost"] == [] and repair["gained"] == [warrant["row"]]
    assert "return MeterBase(0)" in Path(result["selected"]).read_text()


@pytest.mark.parametrize("control", [
    "source", "observer", "basis", "prefix", "ambiguous", "non_call", "internal", "expected_type_error",
    "protected_loss", "unknown_abc", "unknown_binding", "accepts", "support_snapshot",
])
def test_exact_obstruction_refuses_uncorroborated_evidence(checked_trial, control):
    _, calls, _ = checked_trial
    frame, shape, incumbent, base, trial, measured, warrant, histories, basis, observer, path, _ = deepcopy(calls[0])
    row = next(row for row in measured["rows"] if row["id"] == warrant["row"])
    assert receiver_operation_repair.prepare(
        frame, shape, incumbent, base, trial, measured, warrant, histories, basis, observer, path, set(),
    )
    if control == "source":
        measured["receiver_execution"]["source_sha256"] = "stale"
    elif control == "observer":
        observer = {"observer": "stale"}
    elif control == "basis":
        basis = "stale"
    elif control == "prefix":
        row["prefix_length"] += 1
    elif control == "ambiguous":
        measured["rows"].append(deepcopy(row))
    elif control == "non_call":
        del row["failed_call"]
    elif control == "internal":
        row["failed_call"]["qualname"] = "MeterBase.__init__"
    elif control == "expected_type_error":
        warrant["expected"] = {"raises": "TypeError"}
        histories[0]["steps"][0]["expect"] = warrant["expected"]
        warrant["prefix"][-1]["expect"] = warrant["expected"]
        row["step"]["expect"] = warrant["expected"]
        measured["receiver_execution"]["histories_sha256"] = interface_repair.histories_sha256(histories)
    elif control == "protected_loss":
        next(r for r in measured["rows"] if r["id"] in warrant["protected"])["status"] = "contradicted"
    elif control == "unknown_abc":
        frame["source"] = SUPPORT.replace("from abc import ABC", "from unknown import ABC")
    elif control == "unknown_binding":
        incumbent = incumbent.replace("return MeterBase(missing)", "MeterBase = factory\n        return MeterBase(missing)")
    elif control == "accepts":
        frame["source"] = SUPPORT.replace("    def read", "    def __init__(self, value): ...\n    def read")
    elif control == "support_snapshot":
        path.with_name("meter_base.py").write_text(SUPPORT + "\n")
    assert not receiver_operation_repair.prepare(
        frame, shape, incumbent, base, trial, measured, warrant, histories, basis, observer, path, set(),
    )


def test_v3_links_only_the_verified_obstruction_and_issued_request(checked_trial, tmp_path):
    result, _, wires = checked_trial
    raw = tmp_path / "raw"
    shutil.copytree(Path(result["artifacts"]["build"]).parent, raw / "run")
    (raw / "brief.txt").write_text(result["original"]["prose"])
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "run_id": "checked-call-obstruction", "project_id": "Uroboros", "family_id": "receiver",
        "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
        "inputs": ["brief.txt"], "provenance": "run/brief.json",
    }))

    def pack(label):
        bundle = tmp_path / label
        record = record_run.pack(raw, case, bundle)
        assert record_run.verify(bundle) == record
        before = session_arc.question(bundle, record, "run:receiver_attempt:2")
        after = session_arc.outcome(bundle, record, "run:receiver_attempt:1")["answers"]
        return before, after

    before, after = pack("valid")
    assert after["obstruction_observation"][0]["value"]["observed"] == {"raises": "TypeError"}
    assert after["repair_move"][0]["value"]["warrant"] == before["construction_warrant"]
    assert after["next_request"][0]["value"] == wires[1] == before["requests"][0]
    assert before["cut"] == "recorded_request"

    second = raw / "run" / "attempt_02"
    (second / "reply.txt").write_text("future reply")
    assert pack("future")[0] == before

    decision, build_path = second / "decision.json", raw / "run" / "build.json"
    decision_bytes, build_bytes = decision.read_bytes(), build_path.read_bytes()
    changed_decision, changed_build = json.loads(decision_bytes), json.loads(build_bytes)
    changed_decision["transition"]["code"] = "interface:probe_mixed"
    changed_build["attempts"][1]["transition"]["code"] = "interface:probe_mixed"
    decision.write_text(json.dumps(changed_decision))
    build_path.write_text(json.dumps(changed_build))
    with pytest.raises(ValueError, match="receiver progress differs from the checked observations"):
        pack("different-transition")
    decision.write_bytes(decision_bytes)
    build_path.write_bytes(build_bytes)

    request = second / "request.json"
    changed_request = json.loads(request.read_text())
    changed_request["format"]["additionalProperties"] = True
    request.write_text(json.dumps(changed_request))
    bad_before, bad_after = pack("different-wire")
    assert "obstruction_observation" in bad_after
    assert "next_request" not in bad_after and "construction_warrant" not in bad_before

    request.write_text(json.dumps(wires[1]))
    trial = raw / "run" / "attempt_01" / "candidate" / "observations.json"
    changed_trial = json.loads(trial.read_text())
    changed_trial["receiver_execution"]["observer_sha256"] = {}
    trial.write_text(json.dumps(changed_trial))
    with pytest.raises(ValueError, match="unbound receiver progress sources"):
        pack("different-observer")
