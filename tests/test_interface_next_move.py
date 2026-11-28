"""Prove the stock build carries an accepted incumbent's failing history into scoped repair.

The build cases run through build.build with a fake writer. No production code is
changed, no intake is mocked, and no independent grader is involved.
"""

import ast
import json
from pathlib import Path

import pytest

from uroboros.harness import build, detective, interface_build, receiver_inquiry

BOARD = """class DispatchBoard:
    def __init__(self):
        self.display = \"\"

    def post(self, label: str) -> int:
        self.display = label.upper()
        return len(label)

    def read(self) -> str:
        return self.display
"""

# The patch emits ast.unparse form, so an unchanged post() must hash like the starter.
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


def test_failing_ordered_history_reaches_group_schema(tmp_path):
    _need_sandbox()
    payloads = []
    post_def = "def post(self, label: str) -> int:\n    self.display = label.upper()\n    return len(label)\n"

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if "format" in payload:
            return json.dumps({"post": "self.display = label\nreturn len(label)"}), {}
        # First (free-form) reply returns the existing post definition unchanged.
        return post_def, {}

    spec = {
        "path": "board.py",
        "prose": BOARD_PROSE,
        "interface": {"source": BOARD, "starter": STARTER, "module": None},
    }
    out = tmp_path / "run"
    result = build.build(spec, out, "qwen3.5-4b", chat=writer, interface_attempts=2)

    assert len(payloads) == 2, result
    assert "format" not in payloads[0]
    wire = payloads[1]["format"]
    assert set(wire["properties"]) == {"post", "read"}
    assert wire["additionalProperties"] is False

    first, second = result["attempts"]
    # The no-op edit is exact: identical digest, nothing gained or lost, retained.
    assert first["candidate"] == first["baseline"]
    assert first["selected"] is True
    assert first["gained"] == [] and first["lost"] == []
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


def test_original_pass_with_checked_inquiry_contradiction_gets_one_repair(tmp_path):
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
    fixed_body = "self.counter += 1\nself.items.append([priority, self.counter, label, 1])"

    def writer(endpoint, payload, timeout, api):
        payloads.append(payload)
        if "format" in payload:
            props = payload["format"].get("properties", {})
            if "body" in props:
                return json.dumps({"body": fixed_body}), {}
            name = min(props)
            return json.dumps({name: fixed_body}), {}
        return stale, {}

    spec = {
        "path": "jobs.py",
        "prose": QUEUE_PROSE,
        "interface": {"source": QUEUE, "starter": QUEUE, "module": None},
    }
    out = tmp_path / "queue"
    result = build.build(spec, out, "qwen3.5-4b", chat=writer, interface_attempts=1)

    # Exactly one writer call: the budget is respected, no second callback.
    assert len(payloads) == 1, result
    assert "format" not in payloads[0]
    assert len(result["attempts"]) == 1
    assert "independent_grader" not in json.dumps(result)
    first = result["attempts"][0]
    assert first["selected"] is True
    # The stale candidate passes the original histories; coverage runs afterwards.
    assert first["next_action"] == "check_open_coverage"

    assert result["outcome"] == "refused"
    assert result.get("selected") is None
    assert any(r["code"] == "interface:repair_ceiling" for r in result["residuals"])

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
