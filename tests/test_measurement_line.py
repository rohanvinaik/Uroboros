"""Measurement refusals preserve candidates instead of authorizing code repair.

Stage 23r: a typed instrument stop, including a missing or malformed supporting
record, outranks code-repair ceilings. The installed line/project entry point must
retain the candidate without asking a receiver, writer or construction designer.
Engine and transport boundaries are scripted; this is routing evidence only.
"""

import copy
import importlib.metadata
import json

import pytest

from tests.test_harness_line import World, hb, never, res
from tests.test_inquiry_candidate_line import whole_body
from tests.test_loop import WRITER, written
from uroboros.harness import (
    admission,
    contract,
    design,
    detective,
    inquiry,
    line,
    model,
)
from uroboros.harness import run as run_calls


def stopped(verb="audit", route="execution_budget"):
    return {"verb": verb, "code": "repair_measurement", "route": route,
            "step": {"kind": "stop", "argv": None, "then": None,
                     "remedy": "repair_measurement" if verb == "audit" else route}}


@pytest.mark.parametrize("verb", ["audit", "converge"])
@pytest.mark.parametrize("route", ["execution_budget", "memory_cap", "inspect_refusal", "future_route"])
def test_measurement_stop_keeps_its_exact_instrument_route(verb, route):
    ending = f"{verb}:repair_measurement:{route}"
    assert line.route_handback(ending, stopped(verb, route)) == "escalate:measurement:" + ending


@pytest.mark.parametrize("decision", [None, {}, [],
    {"verb": "converge", "code": "repair_measurement", "route": "execution_budget", "step": {"kind": "stop"}},
    stopped("audit", "memory_cap"),
    {**stopped(), "step": {"kind": "run", "argv": ["audit", "clamp.py::clamp"], "then": None, "remedy": ""}},
])
def test_named_measurement_with_unusable_evidence_cannot_reach_the_receiver(decision):
    ending = "audit:repair_measurement:execution_budget"
    route = line.route_handback(ending, decision)
    assert route.startswith("escalate:measurement:")
    assert ending in route


@pytest.mark.parametrize("ending", [None, "", "audit:fix_failing_test", "converge:repair_measurement:execution_budget"])
def test_measurement_record_disagreement_cannot_become_a_code_repair(ending):
    assert line.route_handback(ending, stopped()).startswith("escalate:measurement:invalid_record:")


def test_measurement_routing_precedes_an_already_spent_code_repair_ceiling():
    ending = "audit:repair_measurement:execution_budget"
    world = World([res("first", [hb("clamp", "bad_reply:first")]), res("second", [hb("clamp", ending)])])
    result = line.run_line("source.json", "local", 1, world.play, never,
                           lambda *_args: "reissue", never, world.reissue, never,
                           route=lambda h: (line.route_handback(h["ending"], stopped())
                                            if h["ending"] == ending else "code_wrong"),
                           ceiling_why=lambda _name: "decompose")
    assert result["escalated"] == [{"function": "clamp", "why": "measurement:" + ending}]
    assert len(result["rounds"]) == 1
    assert [call[0] for call in world.calls] == ["play", "reissue", "play"]


@pytest.mark.parametrize("command", ["line", "project"])
@pytest.mark.parametrize("verb", ["audit", "converge"])
@pytest.mark.parametrize("corrupt_ending", [False, True])
def test_installed_command_preserves_candidate_and_stops_instrument_refusal(tmp_path, monkeypatch, capsys, command, verb, corrupt_ending):
    unit = whole_body()
    status, filled = contract.fill(unit, "clamp", {"holes": {"body": [
        {"_type": "Return", "value": {"_type": "Name", "id": "value", "ctx": "Load"}},
    ]}})
    assert status == "filled"
    source = written(tmp_path, filled)
    original = source.read_bytes()
    out = tmp_path / "run"
    calls = []

    def run(argv, _workspace, _engine, **_options):
        calls.append(list(argv))
        if argv[0] == "regime":
            decision = {"verb": "regime", "code": "clean", "step": {"kind": "done"}}
        elif argv[0] == "audit" and verb == "converge":
            decision = {"verb": "audit", "code": "close_the_gap", "step": {"kind": "run", "argv": ["converge", argv[1]]}}
        elif argv[0] in ("audit", "converge"):
            decision = stopped(verb)
        else:
            assert argv[0] == "doctor"
            return {"exit": 0, "payload": {}, "stdout": "{}", "stderr": "", "sandbox": "sandboxed"}
        return {"exit": 0, "payload": {"decision": decision}, "stdout": json.dumps({"decision": decision}),
                "stderr": "", "sandbox": "sandboxed"}

    monkeypatch.setattr(detective, "engine", lambda: {"state": "ok", "pythonpath": "", "python": "unused"})
    monkeypatch.setattr(detective, "sandbox_state", lambda: "sandboxed")
    monkeypatch.setattr(detective, "run", run)
    monkeypatch.setattr(contract, "coverage_gaps", lambda *_args: [])
    monkeypatch.setattr(contract, "_ask", never)
    monkeypatch.setattr(run_calls, "invoke", never)
    monkeypatch.setattr(model, "chat", never)
    monkeypatch.setattr(design, "propose", never)
    monkeypatch.setattr(inquiry, "investigate", never)
    monkeypatch.setattr(admission, "admit", never)
    if corrupt_ending:
        first_handback = contract._first_handback

        def inconsistent_record(found):
            return {**first_handback(found), "ending": "reply_budget"}

        monkeypatch.setattr(contract, "_first_handback", inconsistent_record)
    entry = importlib.metadata.entry_points(group="console_scripts")["uroboros"].load()
    assert entry is contract.main
    assert entry(["--model", WRITER, command, str(source), "--out", str(out), "--ceiling", "1", "--inquiry-budget", "1"]) == 1
    attempt = out if command == "line" else out / "attempt_00"
    result = json.loads((attempt / "line.json").read_text())
    ending = f"{verb}:repair_measurement:execution_budget"
    assert result["rounds"] == []
    [escalation] = result["escalated"]
    assert escalation["why"] == ("measurement:invalid_record:reply_budget" if corrupt_ending else "measurement:" + ending)
    assert escalation["handback"]["decision"] == stopped(verb)
    assert escalation["receivers"] == ["Detective"]
    assert json.loads((attempt / "round_00/contract.json").read_text()) == filled
    assert source.read_bytes() == original
    assert json.loads((attempt / "repair-memory.json").read_text()) == {}
    assert not list(attempt.glob("reissue_*.json"))
    assert not (attempt / "round_00/calls.jsonl").exists()
    if command == "project":
        controller = json.loads((out / "project.json").read_text())
        assert controller["design_calls"] == 0 and len(controller["attempts"]) == 1
        assert controller["code"] == "design:unresolved"
    assert [call[0] for call in calls] == (["regime", "audit", "doctor"] if verb == "audit"
                                          else ["regime", "audit", "converge", "doctor"])
    shown = capsys.readouterr().out
    assert "measurement:" in shown
    if command == "line":
        assert "who: Detective" in shown
        assert ("measurement record" if corrupt_ending else "execution and its allowance") in shown
        assert "split its hole" not in shown


def test_measurement_display_retains_instrument_ownership_for_invalid_records():
    escalation = {"function": "clamp", "why": "measurement:invalid_record:audit:repair_measurement:execution_budget"}
    assert line.escalation_receivers(escalation["why"], ["writer"], ["author"], {}) == ["Detective"]
    shown = line.do_this({"outcome": "escalated", "played": "run/round_00", "escalated": [copy.deepcopy(escalation)]})
    assert "measurement record" in shown
    assert "round_00/contract.json" in shown
