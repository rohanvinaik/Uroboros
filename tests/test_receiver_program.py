"""Factored state and public outcomes reach ordinary build and checked construction."""

import json
from copy import deepcopy

import pytest

from scripts import record_run
from uroboros.harness import (
    contract,
    detective,
    local_calls,
    model,
    receiver_intake,
    receiver_norms,
    receiver_program,
    receiver_roles,
    state_contract,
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


@pytest.mark.parametrize(("initial", "revise"), [(0, False), (17, False), (0, True)])
def test_ordinary_scalar_program_constructs_an_observed_python_hypothesis(tmp_path, monkeypatch, initial, revise):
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
    revised = []
    if revise:
        rejected = deepcopy(proposal)
        rejected["operations"]["advance"][0]["lines"] = [3, 3]
        revised.append(rejected)
    replies = iter([*revised, proposal, {"decision": "confirm", "reason": "These are the states and operations in the brief."}])

    def chat(_endpoint, payload, _timeout, _api):
        sent.append(payload)
        return json.dumps({"answer": next(replies)}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--path", source.name, "--out", str(out), "--interface-attempts", "1"])
    build = json.loads((out / "build.json").read_text())
    assert code == 0, build["residuals"]
    assert len(sent) == (3 if revise else 2) and build["attempts"] == []
    if revise:
        assert sent[0]["format"] == sent[1]["format"]
        assert "repeated a citation" in sent[1]["messages"][-1]["content"]
        invalid = deepcopy(proposal)
        invalid["operations"]["advance"][0]["effect"]["value"]["arg"] = "not_an_operand"
        assert not local_calls.matches({"answer": invalid}, sent[1]["format"])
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


def test_typed_intake_tracks_selected_state_and_return_sorts():
    signatures = {"__init__": "def __init__(self):",
                  "record": "def record(self, label: str, units: int) -> None:",
                  "read": "def read(self, label: str) -> int | str | None:"}
    prose = ("The state starts empty.\nrecord(label, units) stores the supplied value.\n"
             "read(label) returns the stored value.\n")
    catalog = receiver_norms.catalog(prose, signatures)
    form = receiver_program.form(catalog, signatures, sourced_guards=True, typed_references=True)
    proposal = {
        "decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [1]},
        "operations": {
            "record": [{"when": _term("always"), "effect": _term("assign", value=_term("arg", arg="units")),
                        "outcome": _term("return", value=_term("literal", value=None)), "lines": [2]}],
            "read": [{"when": _term("always"), "effect": _term("identity"),
                      "outcome": _term("return", value=_term("current")), "lines": [3]}],
        },
        "non_normative": [], "open": [],
    }
    assert local_calls.matches(proposal, form)
    wrong = deepcopy(proposal)
    wrong["operations"]["record"][0]["effect"]["value"]["arg"] = "label"
    assert not local_calls.matches(wrong, form)
    refused = receiver_program.prepare(prose, signatures, catalog, wrong, {})
    assert refused["code"] == "receiver_program:open" and "crosses the state sort" in refused["detail"]
    wrong["state"].update(sort="str", initial="")
    assert local_calls.matches(wrong, form)
    approved = receiver_program.prepare(prose, signatures, catalog, wrong, {})
    assert approved["code"] == "receiver_keyed:ready"
    keyed = deepcopy(proposal)
    keyed["state"] = {"kind": "keyed", "sort": "int", "key_sort": "str", "lines": [1]}
    keyed["operations"]["record"][0]["effect"] = _term("store", key="label", value=_term("arg", arg="units"))
    keyed["operations"]["read"][0]["outcome"]["value"] = _term("item", arg="label")
    assert local_calls.matches(keyed, form)
    keyed["operations"]["record"][0]["effect"]["key"] = "units"
    assert not local_calls.matches(keyed, form)


@pytest.mark.parametrize(("revise", "legacy"), [(True, False), (False, False), (True, True)])
def test_sourced_dissent_revises_hypothesis_before_fresh_confirmation(tmp_path, monkeypatch, revise, legacy):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("level.py", "brief.txt", "run"))
    source.write_text(_SCALAR_SOURCE)
    brief.write_text(_SCALAR_PROSE)
    intended = {k: v for k, v in _SCALAR_PROPOSAL.items() if k != "branches"}
    intended["operations"] = {b["method"]: [{k: v for k, v in b.items() if k != "method"}]
                              for b in _SCALAR_PROPOSAL["branches"]}
    rejected = deepcopy(intended)
    rejected["operations"]["advance"][0]["effect"] = _term("identity")
    point = {"method": "advance", "source_lines": [3]}
    if legacy:
        monkeypatch.setattr(receiver_roles, "SOURCE_TRIAL_PROTOCOL", None)
        point.update(args_json="[2]", kwargs_json="{}", expectation={"return_json": "2"})
    else:
        point.update(args=[2], kwargs={}, expect={"return": 2})
    dissent = {"decision": "dissent", "reason": "The draft omits the stated increment.",
               "finding": {"lines": [3], "trace": {"steps": [point]}}}
    after = [intended, {"decision": "confirm", "reason": "The source states this increment."}] if revise else [
        {"decision": "abstain", "reason": "The relation remains open."},
        {"decision": "abstain", "reason": "Cannot add an authorized history."},
    ]
    responses = iter([rejected, dissent, *after])
    issued = []

    def chat(_endpoint, payload, _timeout, _api):
        issued.append(payload)
        return json.dumps({"answer": next(responses)}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--path", source.name, "--out", str(out)])
    result = json.loads((out / "build.json").read_text())
    assert (code, result["outcome"]) == ((0, "checked_histories") if revise else (1, "refused")), result["residuals"]
    assert len(issued) == 4
    request = json.loads(issued[2]["messages"][-1]["content"])
    assert request["rejected_hypothesis"] == rejected and request["literal_histories"] == []
    finding = request["source_finding"]
    assert finding["source"] == [{"line": 3, "text": _SCALAR_PROSE.splitlines()[2]}]
    assert finding["trial"]["standing"] == "proposed_only"
    assert finding["trial"].get("protocol") == receiver_roles.SOURCE_TRIAL_PROTOCOL
    [point] = finding["trial"]["comparison"]
    assert point["standing"] == "contradicted" and point["expected"] == {"return": 2}
    review = json.loads((out / "receiver_roles.json").read_text())
    if revise:
        assert review["authority"]["confirmer"] != finding["reviewer"]
    else:
        fallback = json.loads(issued[3]["messages"][-1]["content"])
        assert fallback["rejected_source_reading"]["source_finding"] == finding
        assert result["residuals"][-1]["code"] == "state_proposal:author_abstained"
        assert not result.get("compiled_programs")
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "receiver:sourced_dissent", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
                                "inputs": ["brief.txt", "level.py"], "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    archive = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == archive


def test_native_source_trial_decoder_refuses_malformed_or_undeclared_calls():
    signatures = {"__init__": "def __init__(self):",
                  "collect": "def collect(self, label, /, *, route=2):"}
    form = receiver_roles._native_trial_form(signatures, {"type": "array", "items": {"type": "integer"}})
    trace = {"steps": [{"method": "collect", "args": ["a"], "kwargs": {"route": 2}, "source_lines": [1]}]}
    assert local_calls.matches(trace, form)
    assert not local_calls.matches({**trace, "construct": {"args": ["a"]}}, form)
    for patch in (
        {"args": {"label": "a"}}, {"args": ["a", 2]}, {"args": []}, {"kwargs": {"label": "a"}},
        {"kwargs": {"route": 2, "other": 1}}, {"method": "__init__"},
    ):
        assert not local_calls.matches({"steps": [{**trace["steps"][0], **patch}]}, form)


@pytest.mark.parametrize(("default", "standing"), [("2", "consistent"), ("DEFAULT_DELTA", "unavailable")])
def test_hypothesis_replay_compares_only_immutable_known_defaults(default, standing):
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    catalog = receiver_norms.catalog(_SCALAR_PROSE, signatures)
    program, _ = receiver_program._normalize(_SCALAR_PROPOSAL, catalog, signatures)
    trial_signatures = {**signatures, "advance": f"def advance(self, delta: int = {default}) -> int:"}
    semantics = state_contract.derive("", trial_signatures, [{"steps": [
        {"method": "advance", "args": [], "expect": {"return": 2}},
    ]}], allow_single=True)
    [comparison] = receiver_intake.replay(program, trial_signatures, semantics["histories"], literal_defaults=True)
    assert comparison["standing"] == standing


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
