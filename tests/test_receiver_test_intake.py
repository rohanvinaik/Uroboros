"""Native unittest evidence keeps the suite's original comparison rules."""

import json
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import (
    build,
    contract,
    detective,
    interface_calls,
    interface_shape,
    model,
    receiver_norms,
    receiver_test_intake,
    state_contract,
)

STARTER = """\
class Gauge:
    def __init__(self): pass
    def mark(self): raise NotImplementedError
    def check(self) -> int: raise NotImplementedError
    def invalid(self) -> None: raise NotImplementedError
"""
TESTS = """\
import unittest
from gauge import Gauge

class GaugeFacts(unittest.TestCase):
    def test_limits(self):
        gauge = Gauge()
        gauge.mark()
        self.assertEqual(gauge.check(), 1)
        with self.assertRaises(ValueError):
            gauge.invalid()
"""
PROSE = "Make a gauge that can be marked, checked and exercised at its boundary."
REPLY = """\
def __init__(self):
    self.marked = False

def mark(self):
    self.marked = True

def check(self) -> int:
    return self.marked

def invalid(self) -> None:
    raise UnicodeError()
"""


def _intake(tests=TESTS, prose=PROSE, norms=False):
    frame = {"source": STARTER, "starter": STARTER, "module": None, "tests": {"test_gauge.py": tests}}
    spec = {"path": "gauge.py", "interface": frame, "prose": prose}
    shape = interface_shape.inspect_interface(STARTER, STARTER, None)
    signatures = shape["signatures"]
    catalog = receiver_norms.catalog(prose, signatures, whole_clauses=True, include_context=True) if norms else None
    given = state_contract.derive(prose, signatures, norm_lines=catalog["excluded"] if catalog else ())
    return receiver_test_intake.prepare(spec, shape, given, norms=catalog)


def test_native_equal_does_not_claim_typed_equality_or_exact_exception():
    intake = _intake()
    case, = intake["cases"]
    predicate = case["steps"][1]["predicate"]
    assert receiver_test_intake.holds(predicate, {"return": 1.0}) is True
    assert receiver_test_intake.holds(predicate, {"return": True}) is True
    assert receiver_test_intake.holds(predicate, {"return": 2}) is False
    exception = case["steps"][2]["predicate"]
    assert exception == {"relation": "exception_instance", "assertion": "assertRaises", "class": "ValueError"}
    assert receiver_test_intake.holds(exception, {"raises": "UnicodeError"}) is None
    h, = intake["semantics"]["histories"]
    assert [step["method"] for step in h["steps"]] == ["mark", "check"]
    assert all("expect" not in step for step in h["steps"])


def test_existing_prose_history_keeps_exact_typed_value_and_adds_only_novel_cases():
    prose = """\
- check(self) -> int:
  Return the current mark.
- invalid(self) -> None:
  Raise ValueError for an invalid operation.

mark() returns None
check() returns 1
"""
    equal_only = TESTS.split("        with self.assertRaises")[0]
    assert _intake(equal_only, prose, norms=True) is None
    intake = _intake(TESTS, prose, norms=True)
    assert intake["semantics"]["histories"][0] == intake["original"]["histories"][0]
    assert intake["semantics"]["histories"][0]["steps"][1]["expect"] == {"return": 1}


def test_dynamic_unittest_assertion_override_does_not_act_as_intake_authority():
    overridden = TESTS.replace("    def test_limits(self):", "    def __getattribute__(self): pass\n    def test_limits(self):")
    assert _intake(overridden) is None
    assert _intake(TESTS.replace("import unittest", "import unittest\nValueError = KeyError")) is None


def test_installed_native_test_intake_roundtrips_actual_request_and_check(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    output = raw / "run"
    source, brief, unit = raw / "gauge.py", raw / "brief.txt", raw / "test_gauge.py"
    source.write_text(STARTER)
    brief.write_text(PROSE)
    unit.write_text(TESTS)
    calls, original = [], build.build

    def chat(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        assert "format" not in payload
        return REPLY, {}

    monkeypatch.setattr(build, "build", lambda *args, **kwargs: original(*args, **kwargs, chat=chat))
    monkeypatch.setattr(model, "chat", lambda *args, **kwargs: pytest.fail("unexpected live transport"))
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source), "--behavior-test",
                   str(unit), "--path", "gauge.py", "--out", str(output), "--interface-attempts", "1"])
    result = json.loads((output / "build.json").read_text())
    assert len(calls) == 1
    assert calls[0]["messages"][0]["content"] == interface_calls.OPEN_CLASS_INSTRUCTION
    assert "Implement the general requirements for arbitrary valid inputs." in calls[0]["messages"][0]["content"]
    assert receiver_test_intake.MESSAGE in calls[0]["messages"][-1]["content"]
    assert result["outcome"] == "checked_histories", result.get("residuals")
    assert Path(result["selected"]).is_file()
    checked_path = output / "receiver_test_intake_checked.json"
    checked = json.loads(checked_path.read_text())
    native, = checked["cases"]
    assert native["native_status"] == "passed"
    assert native["assertions"][0]["public_replay"] == {"observed": {"return": True}, "holds": True}
    assert native["assertions"][1]["public_replay"] is None
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "native-unittest", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "scripted", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": [source.name, brief.name, unit.name],
                                "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    record = record_run.pack(raw, case, bundle)
    assert record == record_run.verify(bundle)
    question = session_arc.question(bundle, record, "run:receiver_attempt:1")
    assert question["wire_construction"]["rendering"]["policy"] == interface_calls.PUBLIC_OPENING
    assert question["requests"] == calls
    request_path = output / "attempt_01" / "request.json"
    decision_path = request_path.with_name("decision.json")
    build_path = output / "build.json"
    saved_request, saved_decision, saved_build = (path.read_text() for path in (request_path, decision_path, build_path))
    forged_request, forged_decision = json.loads(saved_request), json.loads(saved_decision)
    forged_build = json.loads(saved_build)
    forged_request["messages"][0]["content"] = "Implement only the displayed examples."
    new_digest = interface_calls.request_sha256(forged_request)
    for decision in (forged_decision, forged_build["attempts"][0]):
        decision["wire_construction"]["rendering"]["request_sha256"] = new_digest
    request_path.write_text(json.dumps(forged_request))
    decision_path.write_text(json.dumps(forged_decision))
    build_path.write_text(json.dumps(forged_build))
    with pytest.raises(ValueError, match="Unbound receiver request rendering"):
        record_run.pack(raw, case, tmp_path / "changed_system")
    request_path.write_text(saved_request)
    decision_path.write_text(saved_decision)
    build_path.write_text(saved_build)
    checked["cases"][0]["assertions"][0]["public_replay"]["observed"]["return"] = 1
    checked_path.write_text(json.dumps(checked))
    with pytest.raises(ValueError, match="assertions differ"):
        record_run.pack(raw, case, tmp_path / "forged")


@pytest.mark.parametrize(("first", "last", "editable"), [(2, 1, "check"), (1, 2, "other")])
def test_native_failed_comparison_changes_the_actual_successor_scope(tmp_path, first, last, editable):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    source = """\
class Gauge:
    def mark(self): return None
    def check(self) -> int: return 1
    def other(self) -> int: return 1
"""
    tests = TESTS.split("        with self.assertRaises")[0].replace(
        "self.assertEqual(gauge.check(), 1)",
        f"self.assertEqual(gauge.check(), {first})\n        self.assertEqual(gauge.other(), {last})",
    )
    replies = iter(["def mark(self): return None", f"def {editable}(self) -> int: return 2"])
    requests = []

    def chat(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        return next(replies), {}

    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "brief.txt").write_text(PROSE)
    (raw / "gauge.py").write_text(source)
    (raw / "test_gauge.py").write_text(tests)
    (raw / "provenance.json").write_text(json.dumps({"argv": ["uroboros", "build", "brief.txt"]}))
    result = build.build({"path": "gauge.py", "prose": PROSE, "interface": {
        "source": source, "starter": source, "module": None, "tests": {"test_gauge.py": tests},
    }}, raw / "run", "qwen3.5-4b", chat=chat, interface_attempts=2)
    assert result["outcome"] == "checked_histories", result.get("residuals")
    before, after = result["attempts"]
    assert before["code"] == "construction:no_op"
    assert before["behavioral_observation"] is None
    assert before["repair_move"]["scope"] == after["wire_construction"]["scope"] == [editable]
    assert before["repair_move"]["warrant"]["type"] == receiver_test_intake.TRIAL
    assert receiver_test_intake.TRIAL_MESSAGE in requests[1]["messages"][-1]["content"]
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "native-unittest-scope", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "scripted", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": ["brief.txt", "gauge.py", "test_gauge.py"],
                                "provenance": "provenance.json"}))
    bundle = tmp_path / "bundle"
    assert record_run.pack(raw, case, bundle) == record_run.verify(bundle)


def test_supplied_test_intake_neither_replaces_explicit_derivation_nor_certifies_open_prose(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    source, brief, unit = tmp_path / "gauge.py", tmp_path / "brief.txt", tmp_path / "test_gauge.py"
    source.write_text(STARTER)
    unit.write_text(TESTS)
    brief.write_text("""\
Requirements:
- check(self) -> int:
  Return the number of previous marks at every call.
- invalid(self) -> None:
  Raise ValueError whenever invoked.
""")
    requests = []

    def chat(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        if "format" in payload:
            return json.dumps({"answer": {"decision": "abstain", "reason": "No derived frame."}}), {}
        return REPLY, {}

    monkeypatch.setattr(model, "chat", chat)
    base = ["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
            "--behavior-test", str(unit), "--path", source.name, "--interface-attempts", "1"]
    derived = tmp_path / "derive"
    contract.main([*base, "--out", str(derived), "--derive-receiver-semantics"])
    assert len(requests) == 1 and "format" in requests[0]
    assert not (derived / "receiver_test_intake.json").exists()
    assert json.loads((derived / "build.json").read_text())["residuals"][0]["code"].endswith("author_abstained")
    ordinary = tmp_path / "ordinary"
    contract.main([*base, "--out", str(ordinary)])
    result = json.loads((ordinary / "build.json").read_text())
    assert "format" not in requests[-1]
    assert result["outcome"] == "checked_histories"
    assert result["receiver_unmeasured"][0]["code"] == "interface:receiver_source_coverage_open"
    assert any(row["method"] == "check" for row in result["receiver_unmeasured"][0]["detail"])
    assert result["selected_sha256"] == json.loads(
        (ordinary / "receiver_test_intake_checked.json").read_text(),
    )["source_sha256"]


@pytest.mark.parametrize(("clause", "extra"), [
    ("Validate that level is an integer greater than zero (not a bool); otherwise raise ValueError.", {"wrong_type"}),
    ("If level <= 0 (or bool), raise ValueError.", set()),
])
@pytest.mark.parametrize("honor_guard", [True, False])
def test_source_guard_seats_independent_boundary_trials_on_native_setup(tmp_path, clause, extra, honor_guard):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    source = """\
class Dial:
    def set(self, level: int) -> None: raise NotImplementedError
    def read(self) -> int: raise NotImplementedError
"""
    cases = """\
import unittest
from dial import Dial
class Given(unittest.TestCase):
    def test_dial(self):
        dial = Dial()
        dial.set(3)
        self.assertEqual(dial.read(), 3)
"""
    statement = """\
def set(self, level: int) -> None:
    if type(level) is bool or (type(level) is int and level <= 0):
        raise ValueError()
    self.level = level

def read(self) -> int:
    return self.level
"""
    if extra:
        statement = statement.replace("type(level) is bool or (type(level) is int and level <= 0)", "type(level) is not int or level <= 0")
    if not honor_guard:
        statement = statement.replace("raise ValueError()", "pass")
    prose = f"""\
Requirements:
- set(self, level: int) -> None:
  {clause} Store the level.
- read(self) -> int:
  Return the most recently set level.
"""
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / "brief.txt").write_text(prose)
    (raw / "dial.py").write_text(source)
    (raw / "test_dial.py").write_text(cases)
    (raw / "provenance.json").write_text(json.dumps({"argv": ["uroboros", "build", "brief.txt"]}))

    def chat(_endpoint, payload, _timeout, _api):
        assert "format" not in payload
        assert receiver_test_intake.MESSAGE in payload["messages"][-1]["content"]
        return statement, {}

    result = build.build({"path": "dial.py", "prose": prose, "interface": {
        "source": source, "starter": source, "module": None, "tests": {"test_dial.py": cases},
    }}, raw / "run", "qwen3.5-4b", chat=chat, interface_attempts=1)
    relation = json.loads((raw / "run/receiver_public_relation.json").read_text())
    assert set(relation["plan"]["traces"]) == {
        f"relation1:{case}" for case in {"below", "zero", "boolean"} | extra
    }
    if not honor_guard:
        assert result["outcome"] == "refused"
        assert "receiver_unmeasured" not in result and "selected" not in result
        assert not (raw / "run/receiver_public_relation_checked.json").exists()
        return
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert result["receiver_unmeasured"][0]["code"] == "interface:receiver_source_coverage_open"
    checked = json.loads((raw / "run/receiver_public_relation_checked.json").read_text())
    assert all(row["standing"] == "checked" for row in checked["clauses"].values())
    native = json.loads((raw / "run/receiver_test_intake_checked.json").read_text())
    assert native["cases"][0]["native_status"] == "passed"
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "native-unittest-guard", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "scripted", "entrypoint": "build",
                                "execution_roots": ["run"], "inputs": ["brief.txt", "dial.py", "test_dial.py"],
                                "provenance": "provenance.json"}))
    bundle = tmp_path / "bundle"
    assert record_run.pack(raw, case, bundle) == record_run.verify(bundle)
