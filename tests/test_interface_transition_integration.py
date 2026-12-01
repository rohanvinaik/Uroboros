"""Measure method subsets through the public receiver build."""

import json
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import build, detective, interface_repair, interface_transition, receiver_progress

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
        assert "format" not in payload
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


def test_checked_proper_subset_preserves_label_and_accumulates_messages(tmp_path, python_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(out, python_receiver_reply, MIXED_EDIT)
    baseline = _observe(out / "baseline")
    attempted = _observe(out / "attempt_01" / "candidate")
    assert _passed(attempted) - _passed(baseline)
    assert _passed(baseline) - _passed(attempted)

    assert result["outcome"] == "checked_histories", result
    selected = Path(result["selected"])
    [attempt] = result["attempts"]
    checked = attempt["receiver_progress"]["checked_losses"]["standalone_test_losses"]
    [label_test] = [key for key in checked if key.endswith(".test_label")]
    assert checked[label_test] == label_test
    experiment = attempt["experiment"]
    assert experiment["code"] == "interface:probe_selected"
    assert Path(experiment["selected_path"]) == selected
    assert experiment["probes"][-1]["methods"] == ["enqueue", "pending"]
    assert experiment["probes"][-1]["receiver_progress"]["preserved"]
    observed = _observe(selected.parent)
    assert observed["test_inventory"] == baseline["test_inventory"]
    assert _passed(baseline) < _passed(observed)
    assert any(item.endswith(".test_label") for item in _passed(observed))
    assert all(row["status"] in {"passed", "unjudged"} for row in observed["rows"])
    source = selected.read_text()
    assert "self.waiting += 1" in source
    assert "return self.waiting" in source


def test_regression_without_any_gain_keeps_the_starter(tmp_path, python_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(
        out, python_receiver_reply,
        'def label(self): return "broken"\ndef enqueue(self, message): return None',
    )
    original = _passed(_observe(out / "baseline"))
    attempted = _passed(_observe(out / "attempt_01" / "candidate"))
    assert attempted < original
    _assert_kept_starter(result, out)


@pytest.mark.parametrize("standalone", [False, True])
def test_matching_empty_read_counts_by_its_observed_scope(tmp_path, python_receiver_reply, standalone):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    starter = """class Store:
    def remove(self, key):
        raise NotImplementedError

    def read(self, key):
        return "old"
"""
    spec = {
        "path": "store.py",
        "prose": 'remove("x") returns True\nread("x") returns None',
        "interface": {"module": None, "source": starter, "starter": starter},
    }
    if standalone:
        spec["interface"]["tests"] = {"test_store.py": """from unittest import TestCase
from store import Store

class StoreTests(TestCase):
    def test_fresh_read(self):
        self.assertIsNone(Store().read("x"))
"""}
    calls = []

    def writer(endpoint, payload, timeout, api):
        calls.append(payload)
        if len(calls) == 1:
            return python_receiver_reply("def read(self, key): return None")
        assert "def remove" in payload["messages"][-1]["content"]
        return python_receiver_reply("def remove(self, key): return True", payload)

    out = tmp_path / "run"
    result = build.build(spec, out, "qwen3.5-4b", chat=writer, interface_attempts=1 if standalone else 2)
    first = result["attempts"][0]
    assert "history:0:1" in first["transition"]["gained"]
    assert first["receiver_progress"]["raw_gains_outside_complete_prefixes"] == ["history:0:1"]
    assert _observe(out / "attempt_01" / "candidate")["rows"][1]["status"] == "passed"
    if standalone:
        assert first["selected"]
        [test_id] = first["receiver_progress"]["standalone_test_gains"]
        assert test_id.endswith(".test_fresh_read")
        return
    assert not first["selected"]
    second = result["attempts"][1]
    assert second["baseline"] == first["baseline"]
    assert second["receiver_progress"]["completed_prefix_gains"] == ["history:0:0"]
    assert second["selected"]


def _pack_progress(root, name):
    case = root.parent / "case.json"
    case.write_text(json.dumps({
        "project_id": "Uroboros", "family_id": "receiver_progress", "run_id": name,
        "split": "development", "mode": "scripted", "entrypoint": "build",
        "execution_roots": ["run"], "inputs": ["brief.txt"], "provenance": "run/brief.json",
    }))
    destination = root.parent / name
    record = record_run.pack(root, case, destination)
    assert record_run.verify(destination) == record
    return destination, record


@pytest.mark.parametrize("archival", [True, False])
def test_constructor_boundary_and_unused_opaque_return_are_checked_in_progress_archive(
        tmp_path, request, python_receiver_reply, archival):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    source = '''class Store:
    def __init__(self, enabled):
        if enabled:
            raise ValueError
        self.enabled = enabled

    def setup(self):
        return set()

    def value(self):
        return int(self.enabled)
'''
    histories = [{"construct": {"args": [value]}, "steps": [
        {"method": "setup", "args": []}, {"method": "value", "args": [], "expect": {"return": int(value)}},
    ]} for value in (False, True)]
    first = '''def __init__(self, enabled):
    if not enabled:
        raise ValueError
    self.enabled = enabled
'''
    final = '''def __init__(self, enabled):
    self.enabled = enabled
'''
    replies = iter((first, final))
    if archival:
        typed_reply = request.getfixturevalue("typed_receiver_reply")
        def chat(_endpoint, _payload, *_):
            return typed_reply(next(replies))
    else:
        def chat(_endpoint, payload, *_):
            return python_receiver_reply(next(replies), payload)
    prose = "Report 0 for a disabled instance and 1 for an enabled instance after setup."
    root = tmp_path / "raw"
    root.mkdir()
    (root / "brief.txt").write_text(prose)
    run = root / "run"
    result = build.build({"path": "store.py", "prose": prose, "interface": {
        "module": None, "source": source, "starter": source, "histories": histories,
    }}, run, "qwen3.5-4b", chat=chat, interface_attempts=2)
    first_attempt = result["attempts"][0]
    proof = first_attempt["receiver_progress"]
    assert not first_attempt["selected"] and proof["progress"] and not proof["preserved"]
    assert proof["runnable_boundary_losses"] == ["history:0"]
    assert proof["completed_prefix_losses"] == ["history:0:1"]
    if archival:
        assert proof["policy"] == receiver_progress.POLICY and "checked_losses" not in proof
    else:
        assert proof["checked_losses"]["completed_prefix_losses"] == {"history:0:1": "history:0:init"}
        assert proof["checked_losses"]["runnable_boundary_losses"] == {"history:0": "history:0:init"}
    assert proof["constructor_progress"] == ["history:1"]
    assert proof["completed_prefix_gains"] == ["history:1:1"]
    assert result["outcome"] == "checked_histories", result
    assert result["attempts"][1]["baseline"] == first_attempt["baseline"]

    bundle, record = _pack_progress(root, "opaque-setup")
    first_event = "run:receiver_attempt:1"
    answer = session_arc.outcome(bundle, record, first_event)["answers"]
    assert answer["receiver_progress"][0]["value"] == proof
    assert len(answer["receiver_progress_next_request"]) == 1
    question = session_arc.question(bundle, record, first_event)
    assert "receiver_progress" not in question
    assert "completed_prefix_losses" not in json.dumps(question)

    if archival:
        request_path = run / "attempt_02" / "request.json"
        original = request_path.read_bytes()
        request = json.loads(original)
        request["format"]["additionalProperties"] = True
        request_path.write_text(json.dumps(request))
        bundle, record = _pack_progress(root, "forged-successor-schema")
        altered = session_arc.outcome(bundle, record, first_event)["answers"]
        assert altered["receiver_progress"][0]["value"] == proof
        assert "receiver_progress_next_request" not in altered

        basis = proof["behavior_basis"]
        assert basis.encode() in original
        request_path.write_bytes(original.replace(basis.encode(), b"0" * 64))
        bundle, record = _pack_progress(root, "forged-successor-basis")
        assert "receiver_progress_next_request" not in session_arc.outcome(bundle, record, first_event)["answers"]
        request_path.write_bytes(original)

    for path in (run / "build.json", run / "attempt_01" / "decision.json"):
        artifact = json.loads(path.read_text())
        decision = artifact["attempts"][0] if path.name == "build.json" else artifact
        if archival:
            decision["receiver_progress"]["preserved"] = True
        else:
            decision["receiver_progress"]["checked_losses"]["completed_prefix_losses"]["history:0:1"] = "history:0:0"
        path.write_text(json.dumps(artifact))
    with pytest.raises(ValueError, match="receiver progress differs from the checked observations"):
        _pack_progress(root, "forged-progress")


def test_changed_inventory_cannot_seed_subset_selection(tmp_path, python_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(out, python_receiver_reply, MIXED_EDIT, extra_tests=INVENTORY_CHANGE)
    baseline = _observe(out / "baseline")
    attempted = _observe(out / "attempt_01" / "candidate")
    assert set(attempted["test_inventory"]) < set(baseline["test_inventory"])
    _assert_kept_starter(result, out)


def test_unobserved_test_cannot_be_learned_as_a_behavioral_loss(tmp_path, python_receiver_reply):
    out = tmp_path / "run"
    result, _ = _run(out, python_receiver_reply, MIXED_EDIT, extra_tests=UNOBSERVED)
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


def test_next_writer_starts_from_the_checked_subset(tmp_path, python_receiver_reply):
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
        out, python_receiver_reply, MIXED_EDIT, finish, extra_tests=extra_tests, extra_methods=extra_methods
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


def test_repeated_mixed_fill_retains_exact_probe_evidence_without_reexecution(tmp_path, python_receiver_reply):
    mixed = """def enqueue(self, message):
    self.waiting += 1

def pending(self):
    return self.waiting if self.waiting else -1
"""
    out = tmp_path / "run"
    result, _ = _run(out, python_receiver_reply, mixed, mixed)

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


def test_skipped_previously_passing_test_routes_to_measurement(tmp_path, python_receiver_reply):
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
    result, calls = _run(out, python_receiver_reply, edit, edit, extra_tests=extra_tests)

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
        proof = attempt["receiver_progress"]
        assert proof["policy"] == receiver_progress.CURRENT and not proof["preserved"]
        assert proof["unavailable"]["standalone_test_losses"] == [unobserved["id"]]
        assert not receiver_progress.checked_loss(proof)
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


@pytest.mark.parametrize("case", ["missing", "projection", "opaque", "raised", "contradicted"])
def test_prefix_loss_is_decided_only_at_an_exact_observed_prerequisite(case):
    setup = {"method": "prepare", "args": [], "expect": {"return": 1}}
    read = {"method": "read", "args": [], "expect": {"return": 2}}
    histories = [{"construct": {"args": [], "kwargs": {}}, "steps": [setup, read]}]
    point, suffix = "history:0:0", "history:0:1"
    before_rows = [
        {"id": point, "step": setup, "prefix_length": 1, "status": "passed", "observed": {"return": 1}},
        {"id": suffix, "step": read, "prefix_length": 2, "status": "passed", "observed": {"return": 2}},
    ]
    outcomes = {
        "projection": ("interrupted", {"unavailable": "missing handle"}),
        "opaque": ("contradicted", {"unsupported_type": "object"}),
        "raised": ("contradicted", {"raises": "RuntimeError"}),
        "contradicted": ("contradicted", {"return": 3}),
    }
    after_rows = before_rows[1:]
    if case in outcomes:
        status, observed = outcomes[case]
        after_rows = [{**before_rows[0], "status": status, "observed": observed}, *after_rows]

    def measure(source, rows):
        return {"code": "interface:observed", "test_inventory": [], "rows": rows,
                "receiver_execution": {"source_sha256": source, "observer_sha256": "observer",
                                       "histories_sha256": interface_repair.histories_sha256(histories),
                                       "histories_format": interface_repair.HISTORIES_FORMAT}}

    before, after = measure("before", before_rows), measure("after", after_rows)
    transition = interface_transition.compare(before, after, baseline="before", candidate="after",
                                              basis="basis", candidate_basis="basis", scope=["prepare"])
    legacy = receiver_progress.compare(before, after, transition, histories, "observer")
    current = receiver_progress.compare(before, after, transition, histories, "observer", policy=receiver_progress.CURRENT)
    assert not legacy["preserved"] and not current["preserved"]
    assert legacy["completed_prefix_losses"] == current["completed_prefix_losses"] == [point, suffix]
    assert "checked_losses" not in legacy
    measured_loss = case in {"raised", "contradicted"}
    assert current["checked_losses"]["completed_prefix_losses"] == (
        {point: point, suffix: point} if measured_loss else {}
    )
    assert current["unavailable"]["completed_prefix_losses"] == ([] if measured_loss else [point, suffix])
    assert current["unavailable"]["runnable_boundary_losses"] == (["history:0"] if case == "missing" else [])
