"""Factored state and public outcomes reach ordinary build and checked construction."""

import json

import pytest

from scripts import record_run
from uroboros.harness import (
    contract,
    detective,
    model,
    receiver_norms,
    receiver_program,
)


def _term(op, **values):
    return {"op": op, **values}


def _branch(method, line, effect, outcome, when=None):
    return {"method": method, "lines": [line], "when": when or _term("always"),
            "effect": effect, "outcome": outcome}


_SCALAR_SOURCE = """\
class Level:
    def __init__(self): pass
    def advance(self, delta: int) -> int: raise NotImplementedError
    def level(self) -> int: raise NotImplementedError
"""
_SCALAR_PROSE = """\
Requirements:
The new receiver starts at integer zero.
advance(delta) adds delta to the state and returns the current value.
level() returns the state and leaves it unchanged.
"""
_SCALAR_PROPOSAL = {
    "decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [2]},
    "branches": [
        _branch("advance", 3, _term("assign", value=_term("add", arg="delta")), _term("return", value=_term("current"))),
        _branch("level", 4, _term("identity"), _term("return", value=_term("current"))),
    ], "non_normative": [], "open": [],
}


@pytest.mark.parametrize("initial", [0, 17])
def test_ordinary_scalar_program_constructs_an_observed_python_hypothesis(tmp_path, monkeypatch, initial):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("level.py", "brief.txt", "run"))
    source.write_text(_SCALAR_SOURCE)
    brief.write_text(_SCALAR_PROSE if initial == 0 else _SCALAR_PROSE.replace("integer zero", f"integer {initial}"))
    sent = []
    proposal = {k: v for k, v in _SCALAR_PROPOSAL.items() if k != "branches"}
    proposal["state"] = {**proposal["state"], "initial": initial}
    proposal["operations"] = {b["method"]: [{k: v for k, v in b.items() if k != "method"}] for b in _SCALAR_PROPOSAL["branches"]}
    replies = iter([proposal, {"decision": "confirm", "reason": "These are the states and operations in the brief."}])

    def chat(_endpoint, payload, _timeout, _api):
        sent.append(payload)
        return json.dumps({"answer": next(replies)}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--path", source.name, "--out", str(out), "--interface-attempts", "1"])
    build = json.loads((out / "build.json").read_text())
    assert code == 0, build["residuals"]
    assert len(sent) == 2 and build["attempts"] == []
    [trial] = build["compiled_programs"]
    assert trial["selected"] and trial["warrant"]["standing"] == "implementation_hypothesis"
    assert trial["warrant"]["candidate_sha256"] == build["selected_sha256"]
    assert trial["receiver_progress"]["completed_prefix_gains"]
    receipt = json.loads((out / "program_trial_01" / "observations.json").read_text())
    assert any(row.get("step", {}).get("method") == "level" and row.get("observed") == {"return": initial}
               and row["status"] == "passed" for row in receipt["rows"])
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "run_id": "program", "project_id": "Uroboros", "family_id": "receiver", "split": "development",
        "mode": "replay", "entrypoint": "build", "execution_roots": ["run"], "inputs": ["brief.txt", "level.py"],
        "provenance": "run/brief.json",
    }))
    bundle = tmp_path / "bundle"
    archive = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == archive
    native = out / "program_trial_01" / "decision.json"
    trial["warrant"]["field"] = "tampered"
    native.write_text(json.dumps(trial))
    (out / "build.json").write_text(json.dumps(build))
    with pytest.raises(ValueError, match="Compiled receiver trial differs from its grounded program"):
        record_run.pack(raw, case, tmp_path / "forged")


def test_program_cannot_store_the_wrong_sort_on_a_guarded_refusal():
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    prose = _SCALAR_PROSE.replace("adds delta", "rejects nonintegers and adds delta")
    put = _branch("advance", 3, _term("assign", value=_term("arg", arg="delta")),
                  _term("raise", exception="ValueError"), _term("invalid_exact_int", arg="delta", limit=0))
    proposal = {**_SCALAR_PROPOSAL, "branches": [put, *_SCALAR_PROPOSAL["branches"]]}
    plan = receiver_program.prepare(prose, signatures, receiver_norms.catalog(prose, signatures), proposal, {"review": "fixture"})
    assert plan["code"] == "receiver_program:open" and "crosses the scalar state sort" in plan["detail"]


@pytest.mark.parametrize("initial", [-3, 0, 9])
def test_preservation_separator_starts_away_from_the_initializer(initial):
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    prose = _SCALAR_PROSE.replace("zero", str(initial)).replace("adds delta", "rejects negative delta unchanged, otherwise adds delta")
    preserve = _branch("advance", 3, _term("identity"), _term("raise", exception="ValueError"),
                       _term("invalid_exact_int", arg="delta", limit=0))
    proposal = {**_SCALAR_PROPOSAL, "state": {**_SCALAR_PROPOSAL["state"], "initial": initial},
                "branches": [preserve, *_SCALAR_PROPOSAL["branches"]]}
    plan = receiver_program.prepare(prose, signatures, receiver_norms.catalog(prose, signatures), proposal, {"review": "fixture"})
    assert plan["code"] == "receiver_keyed:ready", plan
    assert "branch:0:reset" not in plan["unseparated"]
    assert any(trace["steps"][-1]["expect"].get("return") != initial and trace["steps"][-1]["method"] == "level"
               and len(trace["steps"]) >= 3 and trace["steps"][-2]["expect"] == {"raises": "ValueError"}
               and "branch:0:reset" in plan["comparisons"][name] for name, trace in plan["traces"].items())


def test_erasure_and_boolean_result_are_independent_obligations():
    signatures = {"__init__": "def __init__(self):", "place": "def place(self, name: str, units: int) -> None:",
                  "take": "def take(self, name: str) -> bool:", "stored": "def stored(self, name: str) -> bool:"}
    prose = """\
Requirements:
The keyed state starts empty.
place(name, units) stores units by name and returns None.
take(name) erases the requested name if present but always returns False.
stored(name) returns whether the name is present and leaves state unchanged.
"""
    proposal = {"decision": "program", "state": {"kind": "keyed", "sort": "int", "key_sort": "str", "lines": [2]},
                "non_normative": [], "open": [], "branches": [
                    _branch("place", 3, _term("store", key="name", value=_term("arg", arg="units")),
                            _term("return", value=_term("literal", value=None))),
                    _branch("take", 4, _term("erase", key="name"), _term("return", value=_term("literal", value=False)),
                            _term("present", arg="name")),
                    _branch("take", 4, _term("identity"), _term("return", value=_term("literal", value=False))),
                    _branch("stored", 5, _term("identity"), _term("return", value=_term("member", arg="name"))),
                ]}
    plan = receiver_program.prepare(prose, signatures, receiver_norms.catalog(prose, signatures), proposal, {"review": "fixture"})
    assert plan["code"] == "receiver_keyed:ready", plan
    assert {"branch:1:preserve", "branch:1:invert_result"} <= set(plan["variants"])
    assert "branch:1:preserve" not in plan["unseparated"]
    probes = [plan["traces"][name]["steps"] for name in plan["selected"]]
    values = {history[-1]["expect"]["return"] for history in probes if len(history) >= 3
              and history[-2]["method"] == "take" and history[-2]["expect"] == {"return": False}
              and history[-1]["method"] == "stored"}
    assert values == {False, True}
