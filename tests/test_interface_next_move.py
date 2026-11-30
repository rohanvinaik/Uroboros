"""Prove the stock build carries an accepted incumbent's failing history into scoped repair.

The build cases run through build.build with a fake writer. No production code is
changed, no intake is mocked, and no independent grader is involved.
"""

import ast
import json
from pathlib import Path

import pytest

from scripts import record_run
from uroboros.harness import build, detective, interface_build, model, receiver_inquiry

BOARD = """class DispatchBoard:
    def __init__(self):
        self.display = \"\"

    def post(self, label: str) -> int:
        self.display = label.upper()
        return len(label)

    def read(self) -> str:
        return self.display
"""

# An unchanged post() should be a no-op even if the source is rendered differently.
STARTER = ast.unparse(ast.parse(BOARD)) + "\n"

BOARD_PROSE = 'read() returns ""\n\npost("lime") returns 4\nread() returns "lime"'

QUEUE = """class JobQueue:
    def __init__(self):
        self.items = []
        self.counter = 0

    def offer(self, label: str, priority: int) -> None:
        pass

    def take(self) -> str:
        return \"\"

    def again(self, label: str) -> bool:
        return False
"""

QUEUE_PROSE = """A job queue.

- offer(self, label: str, priority: int) -> None:
  take picks the queued job with lowest integer priority, breaking ties by FIFO insertion order.
- take(self) -> str:
  Removes and returns the next job label.
- again(self, label: str) -> bool:
  Each job starts with 1 retry remaining. If retries_left > 0, decrement retries_left, set status back to "queued" and re-enqueue it (at the back for its priority), and return True.

offer("later", 3) returns None
offer("lead", 1) returns None
take() returns "lead"
again("lead") returns True
take() returns "lead"
"""


def _need_sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")


def _read(path):
    return json.loads(Path(path).read_text())


def test_failing_ordered_history_reaches_group_schema(tmp_path, typed_receiver_reply):
    _need_sandbox()
    payloads = []
    post_def = "def post(self, label: str) -> int:\n    self.display = label.upper()\n    return len(label)\n"

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if len(payloads) == 2:
            return typed_receiver_reply("def post(self, label):\n    self.display = label\n    return len(label)")
        return typed_receiver_reply(post_def)

    spec = {
        "path": "board.py",
        "prose": BOARD_PROSE,
        "interface": {"source": BOARD, "starter": STARTER, "module": None},
    }
    out = tmp_path / "run"
    result = build.build(spec, out, "qwen3.5-4b", chat=writer, interface_attempts=2)

    assert len(payloads) == 2, result
    assert "helpers" in payloads[0]["format"]["properties"]
    wire = payloads[1]["format"]["properties"]["bodies"]
    assert set(wire["properties"]) == {"post", "read"}
    assert wire["additionalProperties"] is False

    first, second = result["attempts"]
    # The no-op edit is checked structurally without a redundant observation.
    assert first["code"] == "construction:no_op"
    assert "candidate" not in first and first["behavioral_observation"] is None
    assert first["next_action"] == "construct_scoped_repair"
    # The recorded move, the receipt scope and the request program agree.
    move = first["repair_move"]
    assert set(move["scope"]) == set(wire["properties"])
    assert set(second["construction"]["scope"]) == set(wire["properties"])
    assert move["source_sha256"] == first["baseline"]
    assert move["warrant"] is not None

    # The group edit is delivered normally and gains the contradicted obligation.
    assert second["selected"] is True
    assert second["gained"]
    assert second["lost"] == []
    assert second["next_action"] == "deliver"
    assert result["outcome"] == "checked_histories"
    assert Path(result["selected"]).exists()


@pytest.mark.parametrize("successor", [False, True])
def test_original_pass_with_checked_inquiry_contradiction_gets_one_repair(tmp_path, typed_receiver_reply, successor):
    _need_sandbox()
    payloads = []

    stale = (
        "def offer(self, label: str, priority: int) -> None:\n"
        "    self.counter += 1\n"
        "    self.items.append([priority, self.counter, label, 1])\n\n"
        "def take(self) -> str:\n"
        "    self.items.sort(key=lambda r: (r[0], r[1]))\n"
        "    return self.items.pop(0)[2]\n\n"
        "def again(self, label: str) -> bool:\n"
        "    self.items.append([1, 0, label, 0])\n"
        "    return True\n"
    )
    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if len(payloads) == 2:
            raise model.TransportError("successor reply withheld")
        return typed_receiver_reply(stale)

    spec = {
        "path": "jobs.py",
        "prose": QUEUE_PROSE,
        "interface": {"source": QUEUE, "starter": QUEUE, "module": None},
    }
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "brief.txt").write_text(QUEUE_PROSE)
    out = raw / "queue"
    count = 2 if successor else 1
    result = build.build(spec, out, "qwen3.5-4b", chat=writer, interface_attempts=count)

    assert len(payloads) == count, result
    assert "helpers" in payloads[0]["format"]["properties"]
    assert len(result["attempts"]) == count
    assert "independent_grader" not in json.dumps(result)
    first = result["attempts"][0]
    assert first["selected"] is True
    # The stale candidate passes the original histories; coverage runs afterwards.
    assert first["next_action"] == "check_open_coverage"

    assert result["outcome"] == "refused"
    assert result.get("selected") is None
    code = "interface:transport_unavailable" if successor else "interface:repair_ceiling"
    assert any(r["code"] == code for r in result["residuals"])

    inquiry = _read(out / "receiver_inquiry.json")
    assert inquiry["status"] == "contradicted"
    assert inquiry["contradicted"]
    before = inquiry["history_count"]["before"]
    assert inquiry["history_count"]["after"] > before
    standing = {s["id"] for s in inquiry["standings"]}
    for row in inquiry["contradicted"]:
        assert row["status"] == "contradicted"
        assert row["id"] in standing
        assert int(row["id"].split(":")[1]) >= before
    # Previously passed obligations are preserved by the extended measurement.
    assert set(inquiry["passed_ids"]["before"]) <= set(inquiry["passed_ids"]["after"])
    assert inquiry["next_action"] == "repair_contradicted_coverage"
    if successor:
        child = result["attempts"][1]
        basis = child["wire_construction"]["behavior_basis"]
        assert child["baseline"] == first["candidate"]
        assert child["baseline"] == inquiry["source_sha256"]
        assert basis == inquiry["behavior_basis"]["active"] != first["receiver_progress"]["behavior_basis"]

        case = tmp_path / "case.json"
        case.write_text(json.dumps({
            "project_id": "Uroboros", "family_id": "receiver_progress", "run_id": "extended-receiver",
            "split": "development", "mode": "scripted", "entrypoint": "build",
            "execution_roots": ["queue"], "inputs": ["brief.txt"], "provenance": "queue/brief.json",
        }))
        bundle = tmp_path / "bundle"
        record = record_run.pack(raw, case, bundle)
        assert record_run.verify(bundle) == record
        parent, following = (event["evidence"] for event in record["iterations"] if event["kind"] == "receiver_attempt")
        assert "receiver_progress" in parent and "receiver_progress_next_request" not in parent
        assert "wire_construction" in following


def _coverage_case(monkeypatch, tmp_path, status):
    step = {"method": "take", "args": [], "kwargs": {}, "expect": {"return": 1}}
    old = [{"steps": [{"method": "take", "args": [], "kwargs": {}}]}]
    added = {"steps": [step]}
    plan = {
        "code": receiver_inquiry.READY,
        "checks": [{"history": added}],
        "semantics": {"histories": old + [added], "basis": "extended"},
    }
    semantics = {"histories": old, "basis": "active"}
    measured = {
        "code": "interface:observed",
        "test_inventory": [],
        "rows": [
            {"id": "history:0:0", "status": "passed"},
            {"id": "history:1:0", "step": step, "observed": {"return": 2}, "status": status},
        ],
    }
    monkeypatch.setattr(interface_build, "_measure", lambda *a, **k: measured)
    return interface_build._coverage(
        tmp_path, plan, {}, {}, semantics, "x = 1\n", None, None, {"history:0:0"}, set()
    )


def test_coverage_separates_contradicted_from_unsupported(monkeypatch, tmp_path):
    record, _, code, _ = _coverage_case(monkeypatch, tmp_path, "contradicted")
    assert code is None
    assert record["status"] == "contradicted"
    assert [r["id"] for r in record["contradicted"]] == ["history:1:0"]
    assert record["next_action"] == "repair_contradicted_coverage"

    record, _, code, detail = _coverage_case(monkeypatch, tmp_path, "unsupported")
    assert code == "interface:coverage_unavailable"
    assert detail == {"id": "history:1:0", "status": "unsupported"}
    assert record["status"] == "refused"
    assert record["contradicted"] == []
