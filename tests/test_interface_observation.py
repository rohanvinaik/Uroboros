"""A receiver verdict belongs to immutable inputs, an observed suite and the selected file."""

import json
from copy import deepcopy

import pytest

from tests.test_interface_build import _spec
from uroboros.harness import build, detective, interface_observer


def _run(spec, directory, **kw):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    return build.build(spec, directory, "qwen3.5-4b", **kw)


@pytest.fixture
def solution(python_receiver_reply):
    def reply(*unused):
        return python_receiver_reply(
            "def __init__(self): self.on = False\ndef press(self): self.on = not self.on\ndef read(self): return self.on"
        )

    return reply


@pytest.mark.parametrize("legacy_passed", [False, True])
def test_vanishing_discovered_test_blocks_selection_even_when_every_remaining_row_passed(tmp_path, legacy_passed, solution):
    spec = _spec()
    spec["interface"]["tests"] = {
        "catalog.py": f"""import unittest
from lamp_impl import DeskLamp
class Public(unittest.TestCase):
    def test_stable(self): pass
    def test_legacy(self): self.assertTrue({legacy_passed!r})
def load_tests(loader, tests, pattern):
    names = ['test_stable']
    if DeskLamp().read() is None:
        names.append('test_legacy')
    return unittest.TestSuite(Public(name) for name in names)
"""
    }
    result = _run(spec, tmp_path / "build", chat=solution, interface_attempts=1)
    assert result["outcome"] == "refused" and "selected" not in result
    [(decision)] = result["attempts"]
    assert decision["code"] == "interface:test_inventory_changed"
    assert decision["selected"] is False
    assert decision["inventory_change"]["missing"][0].endswith("Public.test_legacy")
    assert decision["inventory_change"]["added"] == []
    assert result["residuals"][0]["detail"]["last_baseline"].endswith("baseline/lamp_impl.py")


def test_full_public_suite_can_repair_then_select(tmp_path, solution):
    spec = _spec()
    spec["interface"]["tests"] = {
        "inventory.py": """import unittest
from lamp_impl import DeskLamp
class Public(unittest.TestCase):
    def test_dark(self): self.assertIs(DeskLamp().read(), False)
def load_tests(loader, tests, pattern):
    return unittest.TestSuite([Public('test_dark'), Public('test_dark')])
"""
    }
    out = tmp_path / "build"
    result = _run(spec, out, chat=solution, interface_attempts=1)
    assert result["outcome"] == "checked_histories"
    selected = json.loads((out / "attempt_01/candidate/observations.json").read_text())
    assert selected["test_inventory"] == json.loads((out / "baseline/observations.json").read_text())["test_inventory"]
    assert len(set(selected["test_inventory"])) == 2
    assert all(row["status"] == "passed" for row in selected["rows"])
    assert result["selected"].endswith("attempt_01/candidate/lamp_impl.py")


def test_discovered_test_without_an_outcome_stays_open(tmp_path, solution):
    spec = _spec()
    spec["interface"]["tests"] = {
        "silent.py": """import unittest
class Public(unittest.TestCase):
    def run(self, result=None): return result
    def test_conserve(self): pass
"""
    }
    result = _run(spec, tmp_path / "build", chat=solution, interface_attempts=1)
    assert result["outcome"] == "refused"
    info = json.loads((tmp_path / "build/attempt_01/candidate/observations.json").read_text())
    assert any(row["status"] == "unobserved" and row["id"].endswith("Public.test_conserve") for row in info["rows"])


def test_observed_inputs_survive_mutation_by_constructor_and_later_methods():
    class Jar:
        def __init__(self, seed):
            seed.clear()

        def put(self, *, data):
            self.data = data

        def used(self):
            self.data["items"].clear()
            return 1

    history = {
        "construct": {"args": [["initial"]]},
        "steps": [
            {"method": "put", "args": [], "kwargs": {"data": {"items": ["seed"]}}},
            {"method": "used", "args": [], "expect": {"return": 1}},
        ],
    }
    original = deepcopy(history)
    rows = interface_observer._history(Jar, 0, history)
    assert history == original
    assert [r["step"] for r in rows] == original["steps"]
    assert rows[-1]["status"] == "passed"


@pytest.mark.parametrize(
    ("actual", "expected", "status"),
    [
        (0.0, -0.0, "contradicted"),
        (-0.0, 0.0, "contradicted"),
        (-0.0, -0.0, "passed"),
        (0, 0.0, "contradicted"),
        (True, 1, "contradicted"),
    ],
)
def test_exact_observed_value_inside_nested_return(actual, expected, status):
    class Reading:
        def sample(self):
            return {"channel": [actual]}

    [row] = interface_observer._history(
        Reading, 0, {"steps": [{"method": "sample", "args": [], "expect": {"return": {"channel": [expected]}}}]}
    )
    assert row["status"] == status


@pytest.mark.parametrize(
    ("source", "detail"),
    [
        ("this is invalid !!", "SyntaxError"),
        ("from unittest import MissingAttribute", "ImportError"),
        ("def load_tests(loader, tests, pattern): raise ValueError('bad suite')", "bad suite"),
    ],
)
def test_supplied_test_load_fault_preserves_detail_without_writer(tmp_path, source, detail):
    spec = _spec()
    spec["interface"]["tests"] = {"external.py": source}
    result = _run(spec, tmp_path / "build", chat=lambda *a: pytest.fail("no runnable suite to grade"), interface_attempts=1)
    assert result["outcome"] == "refused" and result["attempts"] == []
    [fault] = result["residuals"]
    assert fault["code"] == "interface:test_load" and detail in fault["detail"] and "external.py" in fault["detail"]


def test_isolated_worker_observes_receiver_even_when_candidate_module_shares_diagnostic_name(tmp_path, solution):
    spec = _spec()
    spec["path"] = "receiver_changes.py"
    out = tmp_path / "checked"
    result = _run(spec, out, chat=solution, interface_attempts=1)
    assert result["outcome"] == "checked_histories"
    rows = json.loads((out / "attempt_01/candidate/observations.json").read_text())["rows"]
    assert rows[0]["receiver_change"]["equal"] == ["on"]
    assert rows[1]["receiver_change"]["changed"] == ["on"]


def test_raising_after_state_change_and_unavailable_diagnostic_are_independent(monkeypatch):
    class Valve:
        def close(self):
            self.shut = True
            raise ValueError("stuck")

    history = {"steps": [{"method": "close", "args": [], "expect": {"raises": "ValueError"}}]}
    [observed] = interface_observer._history(Valve, 0, history)
    assert observed["receiver_change"]["created"] == ["shut"]
    assert observed["status"] == "passed"

    def fail(*unused):
        raise RuntimeError("diagnostic unavailable")

    monkeypatch.setattr(interface_observer._receiver_changes, "difference", fail)
    [observed] = interface_observer._history(Valve, 0, history)
    assert observed["receiver_change"]["code"] == "receiver:diagnostic_unavailable"
    assert observed["status"] == "passed"
