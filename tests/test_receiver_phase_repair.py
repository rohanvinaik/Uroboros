"""A measured rejected return can authorize a typed phase trial."""

from __future__ import annotations

import copy
import json
import textwrap
from pathlib import Path

import pytest

from scripts import record_run
from uroboros.harness import build, detective, interface_calls, receiver_phase_repair

SOURCE = """\
class Rail:
    def __init__(self):
        self.level = 8
        self.latched = False

    def shift(self, distance: int) -> int:
        self.level -= distance
        return 8 if distance == 0 else -1

    def latch(self) -> None:
        self.latched = True

    def read(self) -> int:
        return self.level

    def active(self) -> bool:
        return self.latched
"""
PROSE = """\
An unused rail starts at level eight with its latch unset.
Shift subtracts the distance and reports the level at the selected phase.
Reading reports the running level, and latch activates the latch independently.

Worked example:
shift(0) returns 8
read() returns 8
latch() returns None
active() returns True
"""


def _frame(phase):
    def predicate(level):
        return {"op": "eq", "args": [{"ref": "reported"}, {"literal": level}]}

    expected, rival = (8, 5) if phase == "before" else (5, 8)
    return {"path": "rail.py", "prose": PROSE,
            "interface": {"source": SOURCE, "starter": SOURCE, "module": None, "semantic": {
                "authority": {"kind": "authored", "source": "rail phase"},
                "contract": {"format": "semantic.contract/1", "id": "rail", "definitions": {},
                             "roles": {"reported": {"sort": "int", "domain": [5, 8]}},
                             "obligations": [{"id": "phase", "source": "The selected observation phase.",
                                              "predicate": predicate(expected)}]},
                "policy": {"format": "semantic.policy/1", "sites": [
                    {"id": "rival_phase", "operator": "replace_relation", "owner": "obligation",
                     "name": "phase", "path": [], "alternatives": [predicate(rival)]}
                ]},
                "probes": [{"id": "after_latch", "mode": "receiver", "output": "reported", "bind": {},
                            "execution": {"point": 1, "history": {"steps": [
                                {"method": "latch", "args": [], "expect": {"return": None}},
                                {"method": "shift", "args": [3]},
                            ]}}}],
            }}}


def _read(path):
    return json.loads(path.read_bytes())


@pytest.mark.parametrize("phase", ["before", "after"])
def test_rejected_writer_return_enables_a_measured_phase_trial(tmp_path, phase):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate observer")
    frame = _frame(phase)
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "brief.json").write_text(json.dumps(frame))
    (raw / "provenance.json").write_text(json.dumps({"argv": ["uroboros", "build", "brief.json"]}))
    calls = []

    def chat(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        body = ("self.level -= distance\nreturn self.level" if phase == "before" else
                "saved = self.level\nself.level -= distance\nreturn saved")
        if "format" in payload:
            assert "shift" in payload["format"]["properties"]
            return json.dumps({"shift": body}), {}
        return "def shift(self, distance):\n" + textwrap.indent(body, "    "), {}

    out = raw / "run"
    result = build.build(frame, out, "qwen3.5-4b", chat=chat, interface_attempts=1)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert len(calls) == 1
    attempt, = result["attempts"]
    trial, = result["compiled_phases"]
    warrant = trial["warrant"]
    assert attempt["selected"] is False
    assert attempt["candidate"] == warrant["proposal"]
    assert attempt["next_action"] == "checked_return_phase_successor"
    assert trial["selected"] and trial["after_attempt"]
    assert warrant["phase"] == phase and warrant["scope"] == ["shift"]
    assert warrant["observation"]["observed"] == {"return": 5 if phase == "before" else 8}
    assert trial["receiver_progress"]["completed_prefix_gains"] == [warrant["row"]]
    assert trial["receiver_progress"]["completed_prefix_losses"] == []
    assert "history:0:3" in warrant["protected"]
    assert result["selected_sha256"] == warrant["candidate"]
    assert Path(result["selected"]).parent.name == "phase_trial_01"

    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "project_id": "phase", "family_id": "plain-scalar", "run_id": phase,
        "split": "development", "mode": "scripted", "entrypoint": "build",
        "inputs": ["brief.json"], "provenance": "provenance.json", "execution_roots": ["run"],
    }))
    bundle = tmp_path / "bundle"
    assert record_run.pack(raw, case, bundle) == record_run.verify(bundle)
    grounds = attempt["semantic_request"]["enrolled_checks"]
    assert grounds[0]["grounds"][0]["kind"] == "authored_prefix_expectation"
    assert "relational_target" in {item["kind"] for item in grounds[-1]["grounds"]}
    request_path = out / "attempt_01" / "request.json"
    decision_path = request_path.with_name("decision.json")
    original = _read(request_path)
    supplied = copy.deepcopy(original)
    changed = copy.deepcopy(result)
    changed_attempt = changed["attempts"][0]
    changed_checks = changed_attempt["semantic_request"]["enrolled_checks"]
    changed_checks[0]["grounds"] = []
    message = supplied["messages"][-1]
    message["content"] = message["content"].replace(
        json.dumps(grounds, ensure_ascii=False), json.dumps(changed_checks, ensure_ascii=False),
    )
    assert supplied != original
    changed_attempt["wire_construction"]["rendering"]["request_sha256"] = interface_calls.request_sha256(supplied)
    request_path.write_text(json.dumps(supplied))
    decision_path.write_text(json.dumps(changed_attempt))
    (out / "build.json").write_text(json.dumps(changed))
    with pytest.raises(ValueError, match="Unbound receiver request rendering"):
        record_run.pack(raw, case, tmp_path / "tampered-grounds")
    request_path.write_text(json.dumps(original))
    decision_path.write_text(json.dumps(attempt))
    native = out / "phase_trial_01" / "decision.json"
    edited = copy.deepcopy(trial)
    edited["warrant"]["field"] = "latched"
    native.write_text(json.dumps(edited))
    result["compiled_phases"] = [edited]
    (out / "build.json").write_text(json.dumps(result))
    with pytest.raises(ValueError, match="differs from its checked proposal"):
        record_run.pack(raw, case, tmp_path / "tampered")


@pytest.mark.parametrize("body", [
    "self.level -= distance\nreturn self.other",
    "self.level -= int(distance)\nreturn self.level",
    "if distance: self.level -= distance\nreturn self.level",
    "saved = self.level\nself.level = saved - distance\nreturn saved",
    "self.level[0] -= distance\nreturn self.level[0]",
    "self.level -= distance\nself.latched = True\nreturn self.level",
])
def test_phase_shape_declines_unsupported_evaluation(body):
    source = SOURCE.replace("self.level -= distance\n        return 8 if distance == 0 else -1",
                            body.replace("\n", "\n        "))
    assert receiver_phase_repair._phase(source, "Rail", "shift") is None


def test_phase_shape_declines_dynamic_field_dispatch():
    source = SOURCE.replace("    def shift", "    @property\n    def level(self): return 8\n\n    def shift")
    assert receiver_phase_repair._phase(source, "Rail", "shift") is None


def test_phase_observation_keeps_exact_type_and_boundary():
    fingerprint = receiver_phase_repair._fingerprint
    row = {"step": {"expect": {"return": 8}}, "observed": {"return": 5},
           "receiver_change": {"code": "receiver:compared", "changed": ["level"]},
           "scalar_state": {"before": {"level": fingerprint(8)}, "after": {"level": fingerprint(5)}}}
    assert receiver_phase_repair._observed_phase(row, "level", "before", int)
    assert not receiver_phase_repair._observed_phase(row, "level", "after", int)
    wrong_type = {**row, "observed": {"return": True}}
    assert not receiver_phase_repair._observed_phase(wrong_type, "level", "before", int)
    stale = {**row, "scalar_state": {"before": {"level": fingerprint(9)}, "after": None}}
    assert not receiver_phase_repair._observed_phase(stale, "level", "before", int)
