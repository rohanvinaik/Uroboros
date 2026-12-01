"""The natural opening and checked repair display preserve their causal basis."""

import json
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import build, detective, interface_calls, receiver_communication


SOURCE = """class Meter:
    def set(self, value):
        raise NotImplementedError
    def get(self):
        raise NotImplementedError
"""
TEST = """import unittest
from meter import Meter
class Public(unittest.TestCase):
    def test_meter(self):
        meter = Meter()
        meter.set(3)
        self.assertEqual(meter.get(), 3)
"""
REPLY = "def set(self, value): self.value = value\ndef get(self): return self.value"


def test_traceback_relocation_does_not_rewrite_user_values():
    root = Path("/run/native")
    detail = ('Traceback (most recent call last):\n  File "/run/native/baseline/meter.py", line 3, in set\n'
              '  File "/run/native-other/meter.py", line 8, in method\n'
              'ValueError: /run/native/a string supplied by the test\n'
              '  File "/run/native/a literal", line 2, in prose\n')
    feedback = {"history": {"observed": {"return": str(root)}}, "test": {"detail": detail, "source": str(root)}}
    output = receiver_communication.relative_traceback(feedback, root)
    assert output["test"]["detail"] == detail.replace('"/run/native/baseline/', '"baseline/')
    assert output["test"]["source"] == str(root)
    assert output["history"] == feedback["history"]
    assert feedback["test"]["detail"] == detail


def test_two_native_runs_issue_identical_natural_messages_and_bind_replay(tmp_path):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    prose = "Implement the meter.\nset(3) returns None\nget() returns 3"
    spec = {"path": "meter.py", "prose": prose, "interface": {
        "module": None, "source": SOURCE, "starter": SOURCE, "tests": {"public_meter.py": TEST},
    }}
    calls = []

    def writer(_endpoint, request, _deadline, _api):
        calls.append(request)
        return REPLY, {}

    for name in ("first", "different directory"):
        raw = tmp_path / name
        raw.mkdir()
        (raw / "brief.txt").write_text(prose)
        (raw / "provenance.json").write_text("{}")
        result = build.build(spec, raw / "run", "qwen3.5-4b", chat=writer, interface_attempts=1)
        assert result["outcome"] == "checked_histories", result["residuals"]
        wire = result["attempts"][0]["wire_construction"]
        assert wire["rendering"]["policy"] == interface_calls.NATURAL_OPENING
        assert "format" not in calls[-1]
        assert str(raw) not in calls[-1]["messages"][-1]["content"]
        assert "baseline/meter.py" in calls[-1]["messages"][-1]["content"]
    assert calls[0] == calls[1]

    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "native-opening", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "replay", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": ["brief.txt"], "provenance": "provenance.json"}))
    bundle = tmp_path / "bundle"
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, "run:receiver_attempt:1")
    assert question["requests"] == [calls[-1]]
    directory = raw / "run" / "attempt_01"
    request = json.loads((directory / "request.json").read_text())
    request["messages"][-1]["content"] = request["messages"][-1]["content"].replace("get() returns 3", "get() returns 4")
    (directory / "request.json").write_text(json.dumps(request))
    for path in (directory / "decision.json", raw / "run" / "build.json"):
        data = json.loads(path.read_text())
        attempt = data.get("attempts", [data])[0]
        attempt["wire_construction"]["rendering"]["request_sha256"] = interface_calls.request_sha256(request)
        path.write_text(json.dumps(data))
    with pytest.raises(ValueError, match="Unbound receiver request rendering"):
        record_run.pack(raw, case, tmp_path / "forged")
