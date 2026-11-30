"""Measure method subsets through the public receiver build."""

import json
from pathlib import Path

import pytest

from uroboros.harness import build, detective

STARTER = """class DispatchQueue:
    def __init__(self):
        self.waiting = 0

    def label(self):
        return "dispatch"

    def enqueue(self, message):
        pass

    def pending(self):
        return 0
"""

MIXED_EDIT = """def enqueue(self, message):
    self.waiting += 1

def label(self):
    return "broken"

def pending(self):
    return self.waiting
"""

PUBLIC_TESTS = """import unittest

from dispatch_queue import DispatchQueue


class PublicTests(unittest.TestCase):
    def test_label(self):
        self.assertEqual(DispatchQueue().label(), "dispatch")

    def test_enqueue(self):
        queue = DispatchQueue()
        queue.enqueue("email")
        queue.enqueue("letter")
        self.assertEqual(queue.pending(), 2)
"""

INVENTORY_CHANGE = """
    def test_additional(self):
        self.assertEqual(DispatchQueue().pending(), 0)


def load_tests(loader, tests, pattern):
    names = ["test_label", "test_enqueue"]
    if DispatchQueue().label() == "dispatch":
        names.append("test_additional")
    return unittest.TestSuite(PublicTests(name) for name in names)
"""

UNOBSERVED = """
    def test_additional(self):
        if DispatchQueue().label() != "dispatch":
            self.skipTest("label changed")
        self.assertEqual(DispatchQueue().pending(), 0)
"""


def _run(out, encode, *edits, extra_tests="", extra_methods=""):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    starter = STARTER + extra_methods
    spec = {
        "path": "dispatch_queue.py",
        "prose": (
            "A dispatch queue always reports its label as dispatch. Each enqueue "
            "adds a pending message. The pending count starts at zero.\n\n"
            'label() returns "dispatch"\n'
            'pending() returns 0\nenqueue("sample") returns None\npending() returns 1'
        ),
        "interface": {
            "module": None,
            "source": starter,
            "starter": starter,
            "tests": {"public_checks.py": PUBLIC_TESTS + extra_tests},
        },
    }
    calls = []

    def writer(endpoint, payload, timeout, api):
        calls.append(payload)
        assert "bodies" in payload["format"]["properties"]
        return encode(edits[len(calls) - 1])

    result = build.build(
        spec, out, "qwen3.5-4b", chat=writer, interface_attempts=len(edits)
    )
    assert len(calls) == len(edits), result
    return result, calls


def _observe(directory):
    return json.loads((directory / "observations.json").read_text())


def _passed(observation):
    return {row["id"] for row in observation["rows"] if row["status"] == "passed"}


def _assert_kept_starter(result, out):
    assert result["outcome"] == "refused"
    assert "selected" not in result
    [attempt] = result["attempts"]
    assert not attempt["selected"]
    assert not result.get("transition_learning")
    [residual] = result["residuals"]
    assert (
        Path(residual["detail"]["last_baseline"])
        == out / "baseline" / "dispatch_queue.py"
    )


def test_checked_proper_subset_preserves_label_and_accumulates_messages(tmp_path, typed_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(out, typed_receiver_reply, MIXED_EDIT)
    baseline = _observe(out / "baseline")
    attempted = _observe(out / "attempt_01" / "candidate")
    assert _passed(attempted) - _passed(baseline)
    assert _passed(baseline) - _passed(attempted)

    assert result["outcome"] == "checked_histories", result
    selected = Path(result["selected"])
    [attempt] = result["attempts"]
    experiment = attempt["experiment"]
    assert experiment["code"] == "interface:probe_selected"
    assert Path(experiment["selected_path"]) == selected
    assert experiment["probes"][-1]["methods"] == ["enqueue", "pending"]
    observed = _observe(selected.parent)
    assert observed["test_inventory"] == baseline["test_inventory"]
    assert _passed(baseline) < _passed(observed)
    assert any(item.endswith(".test_label") for item in _passed(observed))
    assert all(row["status"] in {"passed", "unjudged"} for row in observed["rows"])
    source = selected.read_text()
    assert "self.waiting += 1" in source
    assert "return self.waiting" in source


def test_regression_without_any_gain_keeps_the_starter(tmp_path, typed_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(
        out, typed_receiver_reply,
        'def label(self): return "broken"\ndef enqueue(self, message): return None',
    )
    original = _passed(_observe(out / "baseline"))
    attempted = _passed(_observe(out / "attempt_01" / "candidate"))
    assert attempted < original
    _assert_kept_starter(result, out)


def test_changed_inventory_cannot_seed_subset_selection(tmp_path, typed_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(out, typed_receiver_reply, MIXED_EDIT, extra_tests=INVENTORY_CHANGE)
    baseline = _observe(out / "baseline")
    attempted = _observe(out / "attempt_01" / "candidate")
    assert set(attempted["test_inventory"]) < set(baseline["test_inventory"])
    _assert_kept_starter(result, out)


def test_unobserved_test_cannot_be_learned_as_a_behavioral_loss(tmp_path, typed_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(out, typed_receiver_reply, MIXED_EDIT, extra_tests=UNOBSERVED)
    baseline = _observe(out / "baseline")
    attempted = _observe(out / "attempt_01" / "candidate")
    assert attempted["test_inventory"] == baseline["test_inventory"]
    [unknown] = [
        row["id"]
        for row in attempted["rows"]
        if row["status"] == "unobserved" and row["id"].endswith(".test_additional")
    ]
    assert unknown in _passed(baseline)
    [attempt] = result["attempts"]
    transition = attempt["transition"]
    assert {row["id"]: row for row in transition["unavailable"]}[unknown][
        "after"
    ] == "unobserved"
    assert unknown not in transition["lost"]
    assert unknown not in {change["id"] for change in transition["changes"]}


def test_next_writer_starts_from_the_checked_subset(tmp_path, typed_receiver_reply):
    extra_methods = """
    def next_message(self):
        return ""
"""
    extra_tests = """
    def test_next_message(self):
        queue = DispatchQueue()
        queue.enqueue("mail")
        self.assertEqual(queue.next_message(), "mail")
"""
    finish = """def enqueue(self, message):
    self.waiting += 1
    self.message = message

def next_message(self):
    return self.message
"""
    out = tmp_path / "run"
    result, calls = _run(
        out, typed_receiver_reply, MIXED_EDIT, finish, extra_tests=extra_tests, extra_methods=extra_methods
    )

    assert result["outcome"] == "checked_histories", result
    second_prompt = calls[1]["messages"][-1]["content"]
    experiment = result["attempts"][0]["experiment"]
    retained_path = Path(experiment["selected_path"])
    incumbent = retained_path.read_text()
    assert second_prompt.split("Current editable module:\n", 1)[1].startswith(incumbent)
    assert "self.waiting += 1" in incumbent
    assert "return self.waiting" in incumbent
    assert ".test_next_message" in second_prompt
    checked = experiment["probes"][-1]["transition"]
    assert checked["candidate"] in second_prompt
    assert all(item in second_prompt for item in checked["gained"])
    observed = _observe(Path(result["selected"]).parent)
    assert any(
        row["status"] == "passed" and row["id"].endswith(".test_next_message")
        for row in observed["rows"]
    )


def test_repeated_mixed_fill_retains_exact_probe_evidence_without_reexecution(tmp_path, typed_receiver_reply):
    mixed = """def enqueue(self, message):
    self.waiting += 1

def pending(self):
    return self.waiting if self.waiting else -1
"""
    out = tmp_path / "run"
    result, _ = _run(out, typed_receiver_reply, mixed, mixed)

    assert result["outcome"] == "refused", result
    assert "selected" not in result
    first, second = result["attempts"]
    assert first["baseline"] == second["baseline"]
    assert second["code"] == "construction:checked_rejected_ast" and second["behavioral_observation"] is None
    assert not {"candidate", "transition", "experiment"} & second.keys()
    assert second["construction_refusal"]["proposal_sha256"] == first["receiver_reasoning"]["rejected_ast_sha256"]
    assert first["transition"]["gained"]
    assert first["transition"]["lost"]
    first_probes = first["experiment"]["probes"]
    assert {tuple(probe["methods"]) for probe in first_probes} == {
        ("enqueue",),
        ("pending",),
    }
    assert all(not probe["transition"]["gained"] for probe in first_probes)
    assert not any(probe.get("reused") for probe in first_probes)
    assert result["transition_learning"] == first_probes
    assert not any(p.is_dir() for p in (out / "attempt_02").iterdir())


def test_skipped_previously_passing_test_routes_to_measurement(tmp_path, typed_receiver_reply):
    extra_tests = """

class ExtraTests(unittest.TestCase):
    def test_fresh_queue_observed_value(self):
        queue = DispatchQueue()
        queue.enqueue("sample")
        if queue.pending() > 0:
            self.skipTest("pending is positive; no observation for this test")
        self.assertEqual(queue.pending(), 0)
"""
    edit = """def enqueue(self, message):
    self.waiting += 1

def pending(self):
    return self.waiting
"""
    out = tmp_path / "out"
    result, calls = _run(out, typed_receiver_reply, edit, edit, extra_tests=extra_tests)

    assert result["outcome"] == "refused"
    assert "selected" not in result
    assert not result["transition_learning"]
    for attempt in result["attempts"]:
        assert not attempt["selected"]
        transition = attempt["transition"]
        [unobserved] = [
            row
            for row in transition["unavailable"]
            if row["id"].endswith(".test_fresh_queue_observed_value")
        ]
        assert unobserved["before"] == "passed"
        assert unobserved["after"] == "unobserved"
        assert transition["gained"]
        assert not transition["lost"]
        assert attempt["receiver_reasoning"]["rejected_ast_sha256"] is None
        assert not attempt["receiver_reasoning"]["propagation"]["exclusions"]
        assert attempt["next_action"] == "inspect_missing_observation"

    [residual] = result["residuals"]
    assert (
        Path(residual["detail"]["last_baseline"])
        == out / "baseline" / "dispatch_queue.py"
    )
    successor_prompt = calls[1]["messages"][-1]["content"]
    assert "previously passing obligation was not observed" in successor_prompt
    assert "Inspect why the observer could not check" in successor_prompt
