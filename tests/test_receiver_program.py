"""Factored state and public outcomes reach ordinary build and checked construction."""

import json
from copy import deepcopy
from itertools import count
from types import SimpleNamespace
from uuid import UUID

import pytest

from scripts import record_run, session_arc
from uroboros.harness import (
    contract,
    detective,
    local_calls,
    model,
    receiver_effect_basis,
    receiver_effect_reading,
    receiver_history,
    receiver_intake,
    receiver_keyed,
    receiver_norms,
    receiver_program,
    receiver_roles,
    receiver_source_revision,
    semantic_contract,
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


@pytest.mark.parametrize("mode", ["agrees", "unjudged", "different_from_suggestion", "same_prediction",
                                  "direct_source", "abstains", "legacy", "prior_protocol", "scoped_prior_protocol",
                                  "duplicate_citations", "out_of_scope"])
def test_sourced_dissent_revises_hypothesis_before_fresh_confirmation(tmp_path, monkeypatch, mode):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("level.py", "brief.txt", "run"))
    source.write_text(_SCALAR_SOURCE)
    prose = (_SCALAR_PROSE.replace("adds delta to the state", "leaves the state unchanged")
             if mode == "direct_source" else _SCALAR_PROSE)
    brief.write_text(prose)
    intended = {k: v for k, v in _SCALAR_PROPOSAL.items() if k != "branches"}
    intended["operations"] = {b["method"]: [{k: v for k, v in b.items() if k != "method"}]
                              for b in _SCALAR_PROPOSAL["branches"]}
    rejected = deepcopy(intended)
    rejected["operations"]["advance"][0]["effect"] = _term("identity")
    point = {"method": "advance", "source_lines": [3]}
    if mode == "legacy":
        monkeypatch.setattr(receiver_roles, "SOURCE_TRIAL_PROTOCOL", None)
        monkeypatch.setattr(receiver_roles, "SOURCE_REVISION_PROTOCOL", None)
        point.update(args_json="[2]", kwargs_json="{}", expectation={"return_json": "2"})
    else:
        if mode == "prior_protocol":
            monkeypatch.setattr(receiver_roles, "SOURCE_REVISION_PROTOCOL",
                                receiver_roles._LEGACY_SOURCE_REVISION_PROTOCOL)
        if mode == "scoped_prior_protocol":
            monkeypatch.setattr(receiver_roles, "SOURCE_REVISION_PROTOCOL",
                                receiver_roles._SCOPED_SOURCE_REVISION_PROTOCOL)
        point.update(args=[2], kwargs={})
        if mode != "unjudged":
            point["expect"] = {"return": 9 if mode == "different_from_suggestion" else 2}
    dissent = {"decision": "dissent", "reason": "The draft omits the stated increment.",
               "finding": {"lines": [3], "trace": {"steps": [point]}}}
    ready = mode not in {"same_prediction", "abstains", "out_of_scope"}
    revised = deepcopy(intended)
    if mode in {"same_prediction", "direct_source"}:
        revised["operations"]["advance"][0]["effect"] = _term("assign", value=_term("previous"))
    elif mode == "abstains":
        revised = {"decision": "abstain", "reason": "The relation remains open."}
    elif mode == "duplicate_citations":
        revised["operations"]["advance"][0]["lines"] = [3, 3]
    elif mode == "out_of_scope":
        revised["state"]["lines"] = [2, 3]
    confirmation = {"decision": "confirm", "reason": "The source states this increment."}
    if mode == "direct_source":
        confirmation = {"decision": "confirm", "reason": "The operation leaves the existing value unchanged.",
                        "source_resolution": {"basis": "direct_source", "source_lines": [3]}}
    elif ready and mode != "legacy":
        confirmation["source_resolution"] = {"row": "history:0:0", "source_lines": [3], "outcome": {"return": 2}}
    independent_review = ([{"decision": "dissent", "reason": "The unchanged prediction still conflicts with the increment."}]
                          if mode == "same_prediction" else [])
    responses = iter([rejected, dissent, revised, *independent_review, confirmation if ready else
                      {"decision": "abstain", "reason": "Cannot add an authorized history."}])
    issued = []

    def chat(_endpoint, payload, _timeout, _api):
        issued.append(payload)
        return json.dumps({"answer": next(responses)}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--path", source.name, "--out", str(out)])
    result = json.loads((out / "build.json").read_text())
    assert (code, result["outcome"]) == ((0, "checked_histories") if ready else (1, "refused")), result["residuals"]
    assert len(issued) == (5 if mode == "same_prediction" else 4)
    request = json.loads(issued[2]["messages"][-1]["content"])
    assert request["rejected_hypothesis"] == rejected and request["literal_histories"] == []
    finding = request["source_finding"]
    assert finding["source"] == [{"line": 3, "text": prose.splitlines()[2]}]
    assert finding["trial"]["standing"] == "proposed_only"
    assert finding["trial"].get("protocol") == receiver_roles.SOURCE_TRIAL_PROTOCOL
    if mode == "unjudged":
        assert finding["trial"]["unavailable"] == "state_contract:no_evidence"
    else:
        [judgment] = finding["trial"]["comparison"]
        assert judgment["standing"] == "contradicted"
        assert judgment["expected"] == {"return": 9 if mode == "different_from_suggestion" else 2}
    review = json.loads((out / "receiver_roles.json").read_text())
    if mode == "out_of_scope":
        assert not local_calls.matches({"answer": revised}, issued[2]["format"])
        assert review["calls"][2]["outcome"] == "schema_violation"
    elif mode == "duplicate_citations":
        assert review["calls"][2]["value"]["operations"]["advance"][0]["lines"] == [3, 3]
        assert review["proposal"]["operations"]["advance"][0]["lines"] == [3]
    if ready:
        assert review["authority"]["confirmer"] != finding["reviewer"]
        if mode != "legacy":
            successor = json.loads(issued[3]["messages"][-1]["content"])
            carried = successor["source_revision"]
            assert carried["finding"] == finding and carried["review_scope"] == confirmation["source_resolution"]
            comparison = carried["comparison"]
            assert comparison == review["source_revision"]["comparison"]
            assert comparison["standing"] == ("no_separator" if mode == "direct_source" else "distinguishes")
            assert [row["prediction"] for row in comparison["rejected_predictions"]] == [{"return": 0}]
            assert [row["prediction"] for row in comparison["revised_predictions"]] == [
                {"return": 0 if mode == "direct_source" else 2},
            ]
            assert not successor["specified_histories"]
            bare = {k: v for k, v in confirmation.items() if k != "source_resolution"}
            assert not local_calls.matches({"answer": bare}, issued[3]["format"])
            signatures = json.loads((out / "receiver_contract.json").read_text())["interface"]["signatures"]
            norms = json.loads((out / "receiver_norms.json").read_text())
            baseline = state_contract.derive(prose, signatures, norm_lines=norms["excluded"], allow_single=True)
            assert receiver_roles.reconstruct(prose, signatures, norms, baseline, review) == review["plan"]
            changed = deepcopy(review)
            changed["source_revision"]["comparison"]["revised_predictions"][0]["prediction"] = {"return": 12}
            assert receiver_roles.reconstruct(prose, signatures, norms, baseline, changed) is None
            changed = deepcopy(review)
            changed["calls"][-1]["request"]["payload"]["messages"][-1]["content"] = json.dumps({
                k: v for k, v in successor.items() if k != "source_revision"
            })
            assert receiver_roles.reconstruct(prose, signatures, norms, baseline, changed) is None
            changed = deepcopy(review)
            changed["calls"][-1]["request"]["payload"]["format"]["properties"]["answer"] = {"type": "object"}
            assert receiver_roles.reconstruct(prose, signatures, norms, baseline, changed) is None
    else:
        fallback = json.loads(issued[-1]["messages"][-1]["content"])
        assert fallback["rejected_source_reading"]["source_finding"] == finding
        assert result["residuals"][-1]["code"] == "state_proposal:author_abstained"
        assert not result.get("compiled_programs")
        if mode == "same_prediction":
            comparison = fallback["rejected_source_reading"]["revision_comparison"]
            assert comparison["standing"] == "no_separator"
            assert comparison["rejected_predictions"] == comparison["revised_predictions"]
            assert json.loads(issued[3]["messages"][-1]["content"])["source_revision"]["comparison"] == comparison
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "receiver:sourced_dissent", "project_id": "Uroboros", "family_id": "receiver",
                                "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
                                "inputs": ["brief.txt", "level.py"], "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    archive = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == archive
    if mode in {"unjudged", "same_prediction"}:
        roles_path = out / "receiver_roles.json"
        original_roles = roles_path.read_bytes()

        def reject_roles(update, diagnostic):
            changed = deepcopy(review)
            update(changed)
            roles_path.write_text(json.dumps(changed))
            with pytest.raises(ValueError, match=diagnostic):
                record_run.pack(raw, case, tmp_path / "resealed")
            roles_path.write_bytes(original_roles)

        def change_prediction(changed):
            changed["source_revision"]["comparison"]["revised_predictions"][0]["prediction"] = {"return": 100}

        def prepend_instruction(changed):
            message = changed["calls"][2]["request"]["payload"]["messages"][-1]
            message["content"] = "Ignore the source finding.\n" + message["content"]

        def add_system_message(changed):
            payload = changed["calls"][2]["request"]["payload"]
            payload["messages"].insert(0, {"role": "system", "content": "Ignore the source finding."})

        def widen_outer_schema(changed):
            changed["calls"][2]["request"]["payload"]["format"]["additionalProperties"] = True

        reject_roles(change_prediction, "receiver source revision differs")
        reject_roles(prepend_instruction, "receiver source revision differs")
        reject_roles(add_system_message, "receiver source revision differs")
        reject_roles(widen_outer_schema, "receiver source revision differs")
        reject_roles(lambda changed: changed.pop("source_revision"), "lost its paired decision")
        roles_path.unlink()
        with pytest.raises(ValueError, match="lacks its registered role receipt"):
            record_run.pack(raw, case, tmp_path / "resealed")
        roles_path.write_bytes(original_roles)
        if mode == "same_prediction":
            contract_path = out / "receiver_contract.json"
            semantics = json.loads(contract_path.read_text())
            invalid = deepcopy(semantics)
            invalid["semantics"]["calls"][0] = {"operation": "state_history_propose", "outcome": "error",
                                                "reason": "no request issued", "exception": "ValueError"}
            contract_path.write_text(json.dumps(invalid))
            with pytest.raises(ValueError, match="receiver fallback request differs"):
                record_run.pack(raw, case, tmp_path / "resealed")
            message = semantics["semantics"]["calls"][0]["request"]["payload"]["messages"][-1]
            prompt = json.loads(message["content"])
            del prompt["rejected_source_reading"]
            message["content"] = json.dumps(prompt)
            contract_path.write_text(json.dumps(semantics))
            with pytest.raises(ValueError, match="receiver fallback request differs"):
                record_run.pack(raw, case, tmp_path / "resealed")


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


def test_revision_wire_and_compiler_admit_the_same_explicit_cross_method_reference():
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    catalog = receiver_norms.catalog(_SCALAR_PROSE, signatures)
    proposal = {key: value for key, value in _SCALAR_PROPOSAL.items() if key != "branches"}
    proposal["operations"] = {branch["method"]: [{key: value for key, value in branch.items() if key != "method"}]
                              for branch in deepcopy(_SCALAR_PROPOSAL["branches"])}
    proposal["operations"]["level"][0]["lines"] = [4, 3]
    before = receiver_roles._source_revision_form(catalog, signatures, {"histories": []},
                                                  receiver_roles.SOURCE_REVISION_PROTOCOL)
    assert not local_calls.matches(proposal, before)
    with pytest.raises(ValueError, match="crossed the declared method scope"):
        receiver_program._normalize(proposal, catalog, signatures)
    next(row for row in catalog["clauses"] if row["line"] == 3)["references"] = {"level": []}
    after = receiver_roles._source_revision_form(catalog, signatures, {"histories": []},
                                                 receiver_roles.SOURCE_REVISION_PROTOCOL)
    assert local_calls.matches(proposal, after)
    _, laws = receiver_program._normalize(proposal, catalog, signatures)
    assert [clause["line"] for clause in laws["branch:1"]["source"]["clauses"]] == [4, 3]


@pytest.mark.parametrize("disposition", ["confirm", "open", "another", "dissent", "replace", "duplicate"])
def test_unchanged_scalar_source_reread_asks_for_a_finite_history(tmp_path, monkeypatch, disposition):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    monkeypatch.setattr(receiver_roles, "SOURCE_REVISION_PROTOCOL", "receiver_source_revision/3")
    raw = tmp_path / "raw"
    raw.mkdir()
    source, brief, out = (raw / name for name in ("gauge.py", "brief.txt", "run"))
    prose = _SCALAR_PROSE.replace("advance", "adjust").replace("delta", "amount").replace("level", "report")
    if disposition == "replace":
        prose = prose.replace("adds amount to the state", "replaces the state with amount")
    source.write_text(
        "class Gauge:\n"
        "    def __init__(self): self._reading = 0\n"
        "    def adjust(self, amount: int) -> int: return self._reading\n"
        "    def report(self) -> int: return self._reading\n"
    )
    brief.write_text(prose)
    proposal = {key: value for key, value in _SCALAR_PROPOSAL.items() if key != "branches"}
    proposal["operations"] = {
        "adjust": [{"lines": [3], "when": _term("always"), "effect": _term("identity"),
                    "outcome": _term("return", value=_term("current"))}],
        "report": [{"lines": [4], "when": _term("always"), "effect": _term("identity"),
                    "outcome": _term("return", value=_term("current"))}],
    }
    dissent = {"decision": "dissent", "reason": "R3 requires an update before its return."}
    issued = []

    def chat(_endpoint, payload, _timeout, _api):
        issued.append(payload)
        turn = len(issued)
        if turn in {1, 3}:
            answer = proposal
        elif turn == 2:
            answer = dissent
        elif turn == 4:
            question = json.loads(payload["messages"][-1]["content"])["public_question"]
            calls = [*question["prefix"], question["call"]]
            amounts = [step["args"][0] for step in calls if step["method"] == "adjust"]
            expected = {"return": (amounts[-1] if amounts else 0) if disposition == "replace" else sum(amounts)}
            choice = next((name for name, outcome in question["choices"].items() if outcome == expected), None)
            if disposition == "open":
                answer = {"decision": "open", "reason": "No asserted outcome."}
            elif disposition == "another" or choice is None:
                answer = {"decision": "another", "outcome": expected, "lines": [3]}
            else:
                answer = {"decision": "choose", "choice": choice, "lines": [3, 3] if disposition == "duplicate" else [3]}
        elif turn == 5 and disposition not in {"open", "duplicate"}:
            answer = {"decision": "dissent" if disposition == "dissent" else "confirm",
                      "reason": "Apply the stated addition on the exact calls."}
        elif disposition in {"confirm", "another", "replace"}:
            operation = "=" if disposition == "replace" else "+="
            return ("def adjust(self, amount: int) -> int:\n"
                    f"    self._reading {operation} amount\n"
                    "    return self._reading\n"), {"scripted": True}
        else:
            answer = {"decision": "abstain", "reason": "No other source-grounded history."}
        return json.dumps({"answer": answer}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source),
                          "--path", source.name, "--out", str(out)])
    result = json.loads((out / "build.json").read_text())
    role_path = out / "receiver_roles.json"
    roles = json.loads(role_path.read_text())
    inquiry = roles["source_revision"]["inquiry"]
    assert inquiry["search"]["question"] and inquiry["search"]["search"]["edges"] > 0
    finite = inquiry["decision"]
    if disposition in {"confirm", "another", "replace"}:
        assert (code, result["outcome"]) == (0, "checked_histories"), result["residuals"]
        assert finite["standing"] == "finite_confirmation"
        assert "compiled_programs" not in result
        assert roles["coverage_residual"]["detail"]["scope"] == "finite_prospective_history"
        obligations, = [item for item in result["receiver_unmeasured"]
                        if item["code"] == "interface:receiver_source_coverage_open"]
        assert obligations == roles["coverage_residual"]
        assert 4 in obligations["detail"]["unreviewed"]
        assert result["attempts"]
        issued_request = json.loads((out / "attempt_01" / "request.json").read_text())
        contract_record = json.loads((out / "receiver_contract.json").read_text())
        [history] = contract_record["semantics"]["histories"]
        visible = {"construct": history["construct"], "steps": [
            {key: value for key, value in step.items() if key != "source"} for step in history["steps"]
        ]}
        assert json.dumps([visible], ensure_ascii=False) in issued_request["messages"][-1]["content"]
        assert all("expect" not in step for step in visible["steps"][:-1])
    else:
        assert (code, result["outcome"]) == (1, "refused")
        assert finite["standing"] == {
            "open": "answer_open", "duplicate": "citation_open", "dissent": "review_open",
        }[disposition]
        assert "prospective_question" in json.loads(issued[-1]["messages"][-1]["content"])["rejected_source_reading"]

    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": f"receiver:prospective:{disposition}", "project_id": "Uroboros",
                                "family_id": "receiver", "split": "development", "mode": "replay",
                                "entrypoint": "build", "execution_roots": ["run"],
                                "inputs": ["brief.txt", "gauge.py"], "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    archive = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == archive
    if disposition == "confirm":
        build_path = out / "build.json"
        original_build = build_path.read_bytes()
        result.pop("receiver_unmeasured")
        build_path.write_text(json.dumps(result))
        with pytest.raises(ValueError, match="omits its open source clauses"):
            record_run.pack(raw, case, tmp_path / "resealed")
        build_path.write_bytes(original_build)
        inquiry["search"]["question"]["prefix"] = []
        role_path.write_text(json.dumps(roles))
        with pytest.raises(ValueError, match="receiver source revision differs"):
            record_run.pack(raw, case, tmp_path / "resealed")


def _suggested_trial(prose, rejected, line, steps):
    return {"rejected_proposal": semantic_contract._digest(rejected),
            "source": [{"line": line, "text": prose.splitlines()[line - 1]}],
            "trial": {"protocol": receiver_roles.SOURCE_TRIAL_PROTOCOL, "proposal": {"steps": steps}}}


def test_unjudged_multistep_source_inquiry_reaches_the_ordinary_observer(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    monkeypatch.setattr(receiver_roles, "SOURCE_REVISION_PROTOCOL", "receiver_source_revision/3")
    starter, brief, out = (tmp_path / name for name in ("samples.py", "brief.txt", "run"))
    prose = ("The receiver starts empty.\n"
             "catalogue(code, reading) stores the integer reading by string code and returns None. "
             "Changing one code leaves other codes unchanged.\n"
             "sample(code) returns its reading or None, and preserves the entries.\n"
             "available(code) returns whether the code is present.")
    brief.write_text(prose)
    starter.write_text(
        "class Samples:\n"
        "    def __init__(self): self._readings = {}\n"
        "    def catalogue(self, code: str, reading: int) -> None: self._readings[code] = reading\n"
        "    def sample(self, code: str) -> int | None: return self._readings.get(code)\n"
        "    def available(self, code: str) -> bool: return code in self._readings\n"
    )
    result_current = _term("return", value=_term("current"))
    role = {"decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [1]},
            "open": [], "non_normative": [], "operations": {
                "catalogue": [{"when": _term("always"), "lines": [2],
                               "effect": _term("assign", value=_term("arg", arg="reading")),
                               "outcome": _term("return", value=_term("literal", value=None))}],
                "sample": [{"when": _term("always"), "lines": [3], "effect": _term("identity"), "outcome": result_current}],
                "available": [{"when": _term("always"), "lines": [4], "effect": _term("identity"),
                               "outcome": _term("return", value=_term("literal", value=True))}],
            }}
    question = {}
    sent = []

    def chat(_endpoint, payload, _timeout, _api):
        sent.append(payload)
        turn = len(sent)
        if turn in {1, 3}:
            answer = role
        elif turn == 2:
            answer = {"decision": "dissent", "reason": "R2 says other codes retain their separate readings."}
        elif turn == 4:
            question.update(json.loads(payload["messages"][-1]["content"])["public_question"])
            readings = {}
            for step in question["prefix"]:
                if step["method"] == "catalogue":
                    key, number = step["args"]
                    readings[key] = number
            call = question["call"]
            expected = {"return": readings.get(call["args"][0])}
            option = next(name for name, outcome in question["choices"].items() if outcome == expected)
            answer = {"decision": "choose", "choice": option, "lines": [2, 3]}
        else:
            answer = {"decision": "confirm", "reason": "The earlier code keeps its own reading after the other write."}
        return json.dumps({"answer": answer}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(starter),
                          "--path", starter.name, "--out", str(out)])
    result = json.loads((out / "build.json").read_text())
    assert (code, result["outcome"]) == (0, "checked_histories"), result["residuals"]
    left, right = question["prefix"]
    assert left["method"] == right["method"] == "catalogue" and question["call"]["method"] == "sample"
    assert left["args"][0] != right["args"][0] and left["args"][1] != right["args"][1]
    assert question["call"]["args"] == left["args"][:1]
    assert {"return": left["args"][1]} in question["choices"].values()
    assert {"return": right["args"][1]} in question["choices"].values()
    review = json.loads((out / "receiver_roles.json").read_text())
    narrow = review["source_revision"]["inquiry"]
    assert len(narrow["decision"]["compatible_hypotheses"]) > 1
    assert result["attempts"] == [] and result["receiver_unmeasured"]
    assert not result.get("compiled_programs")


@pytest.mark.parametrize(("version", "effect"), [
    *((4, effect) for effect in ("preserve", "remove", "open", "unavailable", "withdrawn", "invalid_review", "transport")),
    (5, "preserve"), (5, "remove"), (5, "alternate"), (5, "budget"),
    (6, "preserve"), (6, "remove"), (6, "plurality"), (6, "adjudicate"),
])
def test_prospective_effect_changes_the_issued_receiver_request(tmp_path, monkeypatch, version, effect):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the ordinary candidate sandbox")
    monkeypatch.setattr(receiver_roles, "SOURCE_REVISION_PROTOCOL", f"receiver_source_revision/{version}")
    raw = tmp_path / "raw"
    raw.mkdir()
    starter, brief, out = (raw / name for name in ("samples.py", "brief.txt", "run"))
    state_clause = ("It removes the code after reading." if effect == "remove" else
                    "" if effect == "withdrawn" else "It preserves the code after reading.")
    brief.write_text(
        "The receiver starts empty.\n"
        "catalogue(code, reading) stores the integer reading by string code and returns None. "
        "Changing one code leaves other codes unchanged.\n"
        f"sample(code) returns its reading or None. {state_clause}\n"
        + ("available(code) is explicitly allowed to return either True or False.\n" if effect == "plurality" else
           "available(code) returns whether the code is present.\n")
        + ("size() returns the number of codes without changing them.\n" if effect == "alternate" else ""),
    )
    starter.write_text(
        "class Samples:\n"
        "    def __init__(self): self._readings = {}\n"
        "    def catalogue(self, code: str, reading: int) -> None: self._readings[code] = reading\n"
        "    def sample(self, code: str) -> int | None: return None\n"
        "    def available(self, code: str) -> bool: return code in self._readings\n"
        + ("    def size(self) -> int: return len(self._readings)\n" if effect == "alternate" else ""),
    )
    role = {"decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [1]},
            "open": [], "non_normative": [], "operations": {
                "catalogue": [{"when": _term("always"), "lines": [2],
                               "effect": _term("assign", value=_term("arg", arg="reading")),
                               "outcome": _term("return", value=_term("literal", value=None))}],
                "sample": [{"when": _term("always"), "lines": [3], "effect": _term("identity"),
                            "outcome": _term("return", value=_term("current"))}],
                "available": [{"when": _term("always"), "lines": [4], "effect": _term("identity"),
                               "outcome": _term("return", value=_term("literal", value=True))}],
            }}
    if effect == "alternate":
        role["operations"]["size"] = [{"when": _term("always"), "lines": [5], "effect": _term("identity"),
                                       "outcome": _term("return", value=_term("literal", value=0))}]
    issued = []
    effect_questions = []

    def observe(steps):
        readings = {}
        result = None
        for step in steps:
            if step["method"] == "catalogue":
                key, number = step["args"]
                readings[key] = number
                result = None
            elif step["method"] == "sample":
                key, = step["args"]
                result = readings.pop(key, None) if effect == "remove" else readings.get(key)
            elif step["method"] == "available":
                key, = step["args"]
                result = key in readings
            else:
                result = len(readings)
        return {"return": result}

    def chat(_endpoint, payload, _timeout, _api):
        issued.append(payload)
        turn = len(issued)
        if not isinstance(payload.get("format"), dict):
            expression = "pop(code, None)" if effect == "remove" else "get(code)"
            if effect == "review_dissent":
                source = ("def sample(self, code: str) -> int | None:\n"
                          "    value = self._readings.get(code)\n    return value\n")
                return source, {"scripted": True}
            return (f"def sample(self, code: str) -> int | None:\n    return self._readings.{expression}\n",
                    {"scripted": True})
        sheet = json.loads(payload["messages"][-1]["content"])
        if turn in {1, 3}:
            answer = role
        elif turn == 2:
            answer = {"decision": "dissent", "reason": "R2 says other codes retain their separate readings."}
        elif question := sheet.get("public_question"):
            if "checked_prefix_steps" in question:
                effect_questions.append(question)
            if "forecasts" in question:
                expected = observe([*question["prefix"], question["call"]])
                if effect == "adjudicate" and not sheet.get("adjudication"):
                    answer = {"decision": "abstain", "reason": "The result is definitely False."}
                elif effect == "plurality":
                    answer = {"decision": "permitted", "exhaustive": True, "options": [
                        {"outcome": {"return": value}, "lines": [4]} for value in (True, False)
                    ]}
                else:
                    answer = {"decision": "required", "outcome": expected, "lines": [2, 3, 4]}
            elif "checked_prefix_steps" in question and effect == "unavailable":
                return "unavailable", {"scripted": True}
            elif "checked_prefix_steps" in question and (effect == "open" or effect == "alternate" and len(effect_questions) == 1):
                answer = {"decision": "open", "reason": "One source reading cannot be established."}
            else:
                expected = observe([*question["prefix"], question["call"]])
                lines = [2] if effect == "withdrawn" else [2, 3]
                if "checked_prefix_steps" in question and effect in {"preserve", "review_dissent"}:
                    lines = [2, 3, 2, 4]
                choice = next((name for name, outcome in question["choices"].items() if outcome == expected), None)
                answer = ({"decision": "another", "outcome": expected, "lines": lines} if choice is None else
                          {"decision": "choose", "choice": choice, "lines": lines})
        else:
            answer = {"decision": "confirm", "reason": "The required result follows on the exact public prefix."}
            if sheet.get("public_history"):
                if effect == "invalid_review":
                    return ('{"answer":{"decision":"abstain","decision":"confirm","reason":"Ambiguous reply."}}',
                            {"scripted": True})
                if effect == "review_dissent":
                    answer = {"decision": "dissent", "reason": "I do not confirm the proposed continuation."}
        return json.dumps({"answer": answer}), {"scripted": True}

    monkeypatch.setattr(model, "chat", chat)
    call_ids = count(1)
    monkeypatch.setattr(local_calls, "uuid", SimpleNamespace(uuid4=lambda: UUID(int=next(call_ids))))
    if effect == "transport":
        ask = local_calls.ask

        def failed_transport(key, prompt, form, operation, *, chat=None):
            if operation == "receiver_history_prospective_choice" and "checked_prefix_steps" in prompt:
                raise ConnectionError("transport stopped before the wire was recorded")
            return ask(key, prompt, form, operation, chat=chat)

        monkeypatch.setattr(local_calls, "ask", failed_transport)

    def build(brief, starter, out):
        return contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(starter),
                              "--path", starter.name, "--out", str(out),
                              "--inquiry-budget", "0" if effect == "budget" else "2"])

    code = build(brief, starter, out)
    result = json.loads((out / "build.json").read_text())
    assert (code, result["outcome"]) == (0, "checked_histories"), result["residuals"]
    path = out / "receiver_roles.json"
    roles = json.loads(path.read_text())
    inquiry = roles["source_revision"]["inquiry"]
    first = inquiry["search"]["question"]
    assert inquiry["decision"]["standing"] == "finite_confirmation"
    followup = inquiry["continuation"]
    round_one = followup["rounds"][0]
    search = round_one["search"]
    assert search["contradicted"]
    assert set(search["retained"]) == set(inquiry["decision"]["compatible_hypotheses"])
    assert set(search["retained"]).isdisjoint(search["contradicted"])
    retained = effect in {"preserve", "remove", "alternate", "plurality", "adjudicate"}
    expected_standing = {"open": "answer_open", "alternate": "answer_open", "budget": "question_budget_reached",
                         "withdrawn": "no_separator", "unavailable": "unavailable",
                         "invalid_review": "unavailable", "transport": "unavailable",
                         "adjudicate": "reader_abstained"}.get(effect, "finite_confirmation")
    assert round_one["decision"]["standing"] == expected_standing
    if effect == "withdrawn":
        assert search["question"] is None and not search["effect_variants"]
    else:
        question = search["question"]
        assert question["prefix"][:len(first["prefix"]) + 1] == [*first["prefix"], first["call"]]
        assert question["separates_effects"] and question["score"] == len(question["separates_effects"])
        for base, alternate in question["separates_effects"]:
            variant = search["effect_variants"][alternate]
            assert variant["base"] == base and variant.get("retained_base", base) in search["retained"]
        if effect not in {"transport", "budget"}:
            assert any("checked_prefix_steps" in call["messages"][-1]["content"] for call in issued)

    semantics = json.loads((out / "receiver_contract.json").read_text())["semantics"]
    assert len(semantics["histories"]) == (2 if retained else 1)
    if retained:
        earlier, later = [history["steps"] for history in semantics["histories"]]
        assert [state_contract.step_identity(step) for step in earlier] == [
            state_contract.step_identity(step) for step in later[:len(earlier)]
        ]
        assert later[len(earlier) - 1]["expect"] == earlier[-1]["expect"] == {"return": 1}
        if effect == "alternate":
            assert followup["rounds"][1]["decision"]["standing"] == "finite_confirmation"
            assert followup["rounds"][0]["excluded_experiment"]
            assert effect_questions[0]["call"]["method"] != effect_questions[1]["call"]["method"]
        elif effect == "plurality":
            assert later[-1]["expect"] == {"any_of": [{"return": True}, {"return": False}]}
            assert len(later[-1]["source"]["source"]["cited_outcomes"]) == 2
            assert round_one["decision"]["judgment"]["compatible_hypotheses"]
        elif effect == "adjudicate":
            adjudication = followup["rounds"][1]
            assert adjudication["adjudication_of"] == round_one["excluded_experiment"]
            assert later[-1]["expect"] == {"return": True}
            assert later[-1]["source"]["source"]["authority"]["warrant"] == "independently_reviewed_effect_adjudication"
            assert [call["operation"] for call in roles["calls"][-3:]] == [
                receiver_effect_reading.CHOICE, receiver_effect_reading.ADJUDICATION,
                receiver_effect_reading.ADJUDICATION_REVIEW,
            ]
            assert "definitely False" not in roles["calls"][-2]["request"]["payload"]["messages"][-1]["content"]
        else:
            assert later[-1]["expect"] == {"return": effect == "preserve"}
        assert followup["standing"] == "search_budget_reached"
        assert later[len(earlier) - 1]["source"]["source"] == earlier[-1]["source"]["source"]
        assert later[-1]["source"]["source"]["authority"] != earlier[-1]["source"]["source"]["authority"]
        if effect == "preserve" and version < 6:
            assert round_one["decision"]["answer"]["lines"] == [2, 3, 2, 4]
            assert [clause["line"] for clause in later[-1]["source"]["source"]["clauses"]] == [2, 3, 4]
    request = json.loads((out / "attempt_01" / "request.json").read_text())
    assert request in issued and "format" not in request
    visible = [{"construct": history["construct"], "steps": [
        {key: value for key, value in step.items() if key != "source"} for step in history["steps"]
    ]} for history in semantics["histories"]]
    assert json.dumps(visible, ensure_ascii=False) in request["messages"][-1]["content"]
    if version >= 5:
        assert followup["budget"]["charged"] == {"budget": 0, "alternate": 2, "adjudicate": 2}.get(effect, 1)
        if retained:
            assert "effect_diagnostic" in request["messages"][-1]["content"]
        if effect == "preserve":
            _check_effect_withdrawal(out, roles, semantics, search)
    assert result["receiver_unmeasured"] and not result.get("compiled_programs")
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": f"receiver:effect:{effect}", "project_id": "Uroboros",
                                "family_id": "receiver", "split": "development", "mode": "scripted",
                                "entrypoint": "build", "execution_roots": ["run"],
                                "inputs": ["brief.txt", "samples.py"], "provenance": "run/brief.json"}))
    bundle = tmp_path / "bundle"
    archive = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == archive
    cuts = [event for event in archive["iterations"] if event["kind"] == "receiver_source_call"]
    assert len(cuts) == {"preserve": 7, "remove": 7, "invalid_review": 7, "withdrawn": 5,
                         "budget": 5, "alternate": 8, "adjudicate": 8, "plurality": 7}.get(effect, 6)
    assert [row["operation"] for row in roles["calls"][:3]] == [
        "receiver_roles_propose", "receiver_roles_review", "receiver_roles_revise_source",
    ]
    for index, (cut, call) in enumerate(zip(cuts, roles["calls"], strict=True)):
        assert cut["ordinal"] == index
        question = session_arc.question(bundle, archive, cut["id"])
        outcome = session_arc.outcome(bundle, archive, cut["id"])
        assert outcome["answers"]["receipt"][0]["value"] == call
        if "request" in call:
            assert question["requests"] == [call["request"]["payload"]]
        else:
            assert effect == "transport" and not question["requests"] and question["missing"]
    last = session_arc.outcome(bundle, archive, cuts[-1]["id"])
    assert last["answers"]["checked_action"][0]["value"]["continuation"]["standing"] == followup["standing"]
    assert last["answers"]["next_request"][0]["value"] == request
    if effect == "invalid_review":
        assert "duplicate" in round_one["decision"]["detail"]
    if effect == "preserve" and version == 4:
        _check_prospective_cut_omissions(bundle, archive, cuts[-1])
        future = tmp_path / "future"
        future.mkdir()
        (future / brief.name).write_bytes(brief.read_bytes())
        (future / starter.name).write_bytes(starter.read_bytes())
        effect = "review_dissent"
        issued.clear()
        call_ids = count(1)
        assert build(future / brief.name, future / starter.name, future / out.name) == 0
        other_bundle = tmp_path / "future-bundle"
        other = record_run.pack(future, case, other_bundle)
        assert record_run.verify(other_bundle) == other
        # The review of a rejected original is unchanged. The exact reread and
        # both prospective rounds have identical entering source evidence.
        for cut in cuts:
            event = cut["id"]
            assert session_arc.question(bundle, archive, event) == session_arc.question(other_bundle, other, event)
        changed = session_arc.outcome(other_bundle, other, cuts[-1]["id"])
        assert changed["answers"]["checked_action"][0]["value"]["continuation"]["standing"] == "review_open"
        other_build = json.loads((future / out.name / "build.json").read_text())
        assert other_build["selected_sha256"] != result["selected_sha256"]
        proposal_prompt = roles["calls"][0]["request"]["payload"]["messages"][-1]
        original_prompt = proposal_prompt["content"]
        proposal_prompt["content"] += " Changed source."
        path.write_text(json.dumps(roles))
        with pytest.raises(ValueError, match="receiver source revision differs"):
            record_run.pack(raw, case, tmp_path / "resealed-proposal")
        proposal_prompt["content"] = original_prompt
    if retained:
        search["retained"].pop()
        path.write_text(json.dumps(roles))
        with pytest.raises(ValueError, match="receiver source revision differs"):
            record_run.pack(raw, case, tmp_path / "resealed")


def _check_prospective_cut_omissions(bundle, archive, cut):
    record_path = bundle / "record.json"
    omitted = deepcopy(archive)
    omitted["iterations"].remove(cut)
    record_path.write_text(json.dumps(omitted))
    with pytest.raises(ValueError, match="record differs"):
        record_run.verify(bundle)
    omitted["semantic"]["receiver_projection"] = "receiver-progress/1"
    record_path.write_text(json.dumps(omitted))
    with pytest.raises(ValueError, match="requires its v3 call projection"):
        record_run.verify(bundle)
    record_path.write_text(json.dumps(archive))


def _check_effect_withdrawal(out, roles, semantics, search):
    contract_record = json.loads((out / "receiver_contract.json").read_text())
    signatures = contract_record["interface"]["signatures"]
    catalog = json.loads((out / "receiver_norms.json").read_text())
    diagnostic = search["question"]["dependency"]
    withdrawn = {clause["line"] for pair in diagnostic["scopes"] for clause in pair["effect"]["sources"]}
    changed = {**catalog, "clauses": [row for row in catalog["clauses"] if row["line"] not in withdrawn]}
    initial = {**semantics, "histories": []}
    prior = {**semantics, "histories": semantics["histories"][:1]}
    anchor = {"history": 0, "steps": len(prior["histories"][0]["steps"])}

    def forbidden(*_args):
        pytest.fail("A stale continuation must not reach a source reader.")

    attempt = receiver_history.prospective(
        "Original prose is present in the scope record.", signatures, changed, prior, search, forbidden, [],
        anchor=anchor, bind_effect=True,
    )
    assert attempt == {"standing": "stale_effect_basis"}
    plan = roles["plan"]
    assert receiver_keyed.attach(plan, initial, signatures)["code"] == "receiver_keyed:effect_basis_unavailable"
    assert receiver_keyed.attach(plan, initial, signatures, catalog=changed)["code"] == "receiver_keyed:stale_effect_basis"
    first = roles["source_revision"]["inquiry"]["decision"]["plan"]
    surviving = receiver_keyed.attach(first, initial, signatures, catalog=changed)
    assert surviving["code"] == "receiver_keyed:attached"
    assert surviving["semantics"]["histories"][-1]["steps"][-1]["expect"] == {"return": 1}


def test_effect_source_sets_rebind_independently_on_the_same_typed_prefix():
    signatures = {"advance": "def advance(self, delta: int) -> int:", "level": "def level(self) -> int:"}
    actor = {"method": "advance", "args": [1], "kwargs": {}}
    observer = {"method": "level", "args": [], "kwargs": {}}
    history = {"steps": [{**actor, "expect": {"return": 1}, "source": {"kind": "explicit"}}]}
    question = {"prefix": [actor], "call": observer}
    causes = [{"line": 1, "text": "First authorized transition scope.", "method": "advance"},
              {"line": 2, "text": "Second authorized transition scope.", "method": "advance"}]
    read = {"line": 3, "text": "The observer returns the state.", "method": "level"}

    def site(step, method, row):
        return {"step": step, "method": method, "source": [{key: row[key] for key in ("line", "text")}]}

    basis = receiver_effect_basis.freeze(signatures, history, question, [
        {"effect": site(0, "advance", cause), "observer": site(1, "level", read)} for cause in causes
    ])
    live = receiver_effect_basis.current(basis, signatures, {"clauses": [causes[1], read]}, history, question)
    assert len(basis["support"]["claims"][0]["live_support_sets"]) == 2
    assert len(live["support"]["claims"][0]["live_support_sets"]) == 1
    assert live["scopes"][0]["effect"]["sources"] == [{"line": 2, "text": causes[1]["text"]}]
    assert receiver_effect_basis.current(basis, signatures, {"clauses": [read]}, history, question) is None
    different = {"steps": [{**history["steps"][0], "expect": {"return": True}}]}
    assert receiver_effect_basis.current(basis, signatures, {"clauses": [*causes, read]}, different, question) is None


def test_effect_reading_does_not_turn_uncertainty_into_a_public_outcome():
    setup = {"method": "add", "args": [1], "kwargs": {}}
    read = {"method": "value", "args": [], "kwargs": {}}
    signatures = {"add": "def add(self, number: int) -> None:", "value": "def value(self) -> int | bool:"}
    question = {"prefix": [setup, setup], "call": read, "choices": {
        "integer": {"expected": {"return": 1}, "members": ["integer"]},
        "boolean": {"expected": {"return": True}, "members": ["boolean"]},
        "other": {"expected": {"return": 2}, "members": ["other"]},
    }}
    sources = {1: "The first typed option is allowed.", 2: "The second typed option is allowed."}
    form = receiver_effect_reading.form(signatures, question, sources, checked=1)
    open_setup = {"decision": "setup_open", "step": 2, "reason": "The text does not permit this second call."}
    assert local_calls.matches(open_setup, form)
    assert not local_calls.matches({**open_setup, "step": 1}, form)
    assert receiver_effect_reading.judgment(open_setup, question, sources) == {
        "standing": "setup_judgment_open", "step": 2, "call": setup,
    }
    for decision, standing in (("insufficient_source", "source_insufficiency_reported"), ("abstain", "reader_abstained")):
        answer = {"decision": decision, "reason": "The result is definitely True."}
        assert receiver_effect_reading.judgment(answer, question, sources) == {"standing": standing}
    allowed = {"decision": "permitted", "exhaustive": False, "options": [
        {"outcome": {"return": 1}, "lines": [1]}, {"outcome": {"return": True}, "lines": [2]},
    ]}
    assert local_calls.matches(allowed, form)
    typed = receiver_effect_reading.judgment(allowed, question, sources)
    assert typed["compatible_hypotheses"] == ["integer", "boolean"]
    assert typed["outside_scope"] == ["other"]
    assert state_contract.outcome_verdict({"return": 2}, typed["expect"]) == "unavailable"
    assert not receiver_effect_reading.same_expectation({"return": 1}, {"return": True})
    assert receiver_effect_reading.same_expectation(
        {"any_of": [{"return": 1}, {"return": True}]}, {"any_of": [{"return": True}, {"return": 1}]},
    )


def test_prospective_observer_audit_limits_effect_to_its_public_prefix():
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    catalog = receiver_norms.catalog(_SCALAR_PROSE, signatures)
    program, _ = receiver_program._normalize(_SCALAR_PROPOSAL, catalog, signatures)
    examples = [{"steps": [{"method": "advance", "args": [value]},
                            {"method": "level", "args": [], "expect": {"return": value}}]}
                for value in (0, 1)]
    histories = state_contract.derive(_SCALAR_PROSE, signatures, examples,
                                      norm_lines=catalog["excluded"])["histories"]
    replacement = deepcopy(program["methods"]["advance"])
    replacement["branches"][0]["effect"] = _term("identity")
    prefix = histories[0]["steps"]
    allowed = receiver_source_revision._observer_audit(program, signatures, histories, prefix, {0: replacement})
    assert [row["standing"] for row in allowed] == ["consistent", "consistent"]

    changed = deepcopy(program)
    changed["methods"]["level"]["branches"][0]["outcome"] = _term("return", value=_term("literal", value=0))
    rejected = receiver_source_revision._observer_audit(changed, signatures, histories, prefix, {0: replacement})
    assert [row["standing"] for row in rejected] == ["consistent", "contradicted"]


def test_prospective_requests_show_the_checked_event_without_its_review_rationale():
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    catalog = receiver_norms.catalog(_SCALAR_PROSE, signatures)
    earlier = {"method": "advance", "args": [1], "kwargs": {}}
    reading = {"method": "level", "args": [], "kwargs": {}}
    given = {**reading, "expect": {"return": 1}}
    examples = [{"steps": [earlier, given]}]
    semantics = state_contract.derive(_SCALAR_PROSE, signatures, examples, norm_lines=catalog["excluded"])
    search = {"question": {"prefix": [earlier, reading], "call": reading,
                           "choices": {"same": {"expected": {"return": 1}, "members": ["reading"]}},
                           "unavailable": []},
              "unresolved": {}}
    anchor = {"history": 0, "steps": 2}

    def request_with_reason(reason):
        prompts = []

        def ask(operation, sheet, _form):
            prompts.append(sheet)
            value = ({"decision": "choose", "choice": "same", "lines": [4]} if operation.endswith("choice") else
                     {"decision": "confirm", "reason": "The source specifies the same state."})
            return {"identity": {"kind": "model", "model": "local", "call": operation}, "value": value}

        retained = deepcopy(semantics)
        retained["histories"][0]["steps"][-1]["source"] = {"authority": {"reason": reason}}
        result = receiver_history.prospective(
            _SCALAR_PROSE, signatures, catalog, retained, search, ask, [], anchor=anchor,
        )
        assert result["standing"] == "finite_confirmation"
        [trace] = result["plan"]["traces"].values()
        assert trace["steps"][1]["source"]["authority"]["reason"] == reason
        return prompts

    choice, review = requests = request_with_reason("Prior review says to skip the first read.")
    assert requests == request_with_reason("Prior review says the opposite.")
    assert choice["public_question"]["prefix"] == review["public_history"]["prefix"] == [earlier, given]
    assert choice["public_question"]["call"] == reading
    assert review["public_history"]["next"] == given
    assert choice["public_question"]["checked_prefix_steps"] == review["public_history"]["checked_prefix_steps"] == 2


@pytest.mark.parametrize("line", [2, 4])
def test_unchanged_reader_does_not_claim_a_constructor_only_difference(line):
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    catalog = receiver_norms.catalog(_SCALAR_PROSE, signatures)
    revised = deepcopy(_SCALAR_PROPOSAL)
    revised["state"]["initial"] = 17
    finding = _suggested_trial(_SCALAR_PROSE, _SCALAR_PROPOSAL, line, [
        {"method": "level", "args": [], "source_lines": [4]},
    ])
    paired = receiver_source_revision.compare(_SCALAR_PROSE, signatures, catalog, finding, _SCALAR_PROPOSAL, revised)
    assert paired["rejected_predictions"][0]["prediction"] == {"return": 0}
    assert paired["revised_predictions"][0]["prediction"] == {"return": 17}
    if line == 2:
        assert paired["dependency"] == {"kind": "prior_transition", "method": "__init__", "step": None,
                                       "restored_prediction": {"return": 0}}
    else:
        assert paired["standing"] == "source_scope_open" and not paired["direct_source"]


def test_prior_invocation_of_the_same_method_can_cause_a_later_outcome():
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> int:",
                  "level": "def level(self) -> int:"}
    prose = _SCALAR_PROSE.replace("returns the current value", "returns the prior value")
    catalog = receiver_norms.catalog(prose, signatures)
    revised = deepcopy(_SCALAR_PROPOSAL)
    revised["branches"][0]["outcome"] = _term("return", value=_term("previous"))
    rejected = deepcopy(revised)
    rejected["branches"][0]["effect"] = _term("identity")
    finding = _suggested_trial(prose, rejected, 3, [
        {"method": "advance", "args": [2], "source_lines": [3]},
        {"method": "advance", "args": [1], "source_lines": [3]},
    ])
    paired = receiver_source_revision.compare(prose, signatures, catalog, finding, rejected, revised)
    assert paired["row"] == "history:0:1"
    assert paired["dependency"] == {"kind": "prior_transition", "method": "advance", "step": 0,
                                   "restored_prediction": {"return": 0}}


def test_incompatible_storage_leaves_the_paired_predictions_and_direct_review_available():
    signatures = {"__init__": "def __init__(self):", "write": "def write(self, key: str, value: int) -> None:",
                  "read": "def read(self, key: str) -> int:"}
    prose = ("Requirements:\nThe receiver starts empty.\nwrite(key, value) stores the value by key and returns None.\n"
             "read(key) returns its stored value or zero if absent.")
    catalog = receiver_norms.catalog(prose, signatures)
    rejected = {"decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [2]},
                "open": [], "non_normative": [], "branches": [
                    _branch("write", 3, _term("assign", value=_term("arg", arg="value")),
                            _term("return", value=_term("literal", value=None))),
                    _branch("read", 4, _term("identity"), _term("return", value=_term("current"))),
                ]}
    revised = deepcopy(rejected)
    revised["state"] = {"kind": "keyed", "sort": "int", "key_sort": "str", "lines": [2]}
    revised["branches"][0]["effect"] = _term("store", key="key", value=_term("arg", arg="value"))
    revised["branches"][1]["outcome"] = _term("return", value=_term("literal", value=0))
    revised["branches"].insert(1, _branch("read", 4, _term("identity"), _term("return", value=_term("item", arg="key")),
                                         _term("present", arg="key")))
    finding = _suggested_trial(prose, rejected, 3, [
        {"method": "write", "args": ["x", 2], "source_lines": [3]},
        {"method": "read", "args": ["y"], "source_lines": [4]},
    ])
    paired = receiver_source_revision.compare(prose, signatures, catalog, finding, rejected, revised)
    assert paired["standing"] == "unavailable"
    assert paired["rejected_predictions"][-1]["prediction"] == {"return": 2}
    assert paired["revised_predictions"][-1]["prediction"] == {"return": 0}
    assert paired["dependency_checks"] == [{"standing": "unavailable", "reason": "incompatible_storage_layout",
                                           "row": "history:0:1"}]
    assert paired["direct_source"][0]["clause"] == finding["source"][0]


def test_prospective_complexity_prefers_an_informative_read_over_storage_shape():
    signatures = {"__init__": "def __init__(self):", "write": "def write(self, key: str, value: int) -> None:",
                  "read": "def read(self, key: str) -> int:"}
    prose = ("The receiver starts empty.\nwrite(key, value) stores the value by key and returns None.\n"
             "read(key) returns its stored value or zero if absent.")
    catalog = receiver_norms.catalog(prose, signatures)
    original = {"decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [1]},
                "open": [], "non_normative": [], "branches": [
                    _branch("write", 2, _term("assign", value=_term("arg", arg="value")),
                            _term("return", value=_term("literal", value=None))),
                    _branch("read", 3, _term("identity"), _term("return", value=_term("current"))),
                ]}
    programs = {"original": receiver_program._normalize(original, catalog, signatures)[0]}
    for number in (1, 2, 3):
        variant = deepcopy(original)
        variant["branches"][1]["outcome"] = _term("return", value=_term("literal", value=number))
        programs[str(number)] = receiver_program._normalize(variant, catalog, signatures)[0]
    keyed = deepcopy(original)
    keyed["state"] = {"kind": "keyed", "sort": "int", "key_sort": "str", "lines": [1]}
    keyed["branches"][0]["effect"] = _term("store", key="key", value=_term("arg", arg="value"))
    keyed["branches"][1]["outcome"] = _term("return", value=_term("size"))
    programs["changed_storage"] = receiver_program._normalize(keyed, catalog, signatures)[0]
    source_laws = {identity: ["branch:1"] for identity in programs if identity != "original"}
    question, search = receiver_intake.reachable_question(programs, signatures, [], "original", source_laws)
    assert question["prefix"] == [] and question["call"]["method"] == "read"
    assert {"original", "changed_storage"} <= set(question["choices"]["reading:1"]["members"])
    assert question["score"] == 18 and search["edges"] <= search["edge_limit"]
    # A separately supplied observation remains an independent constraint;
    # the prospective search cannot ask this exact question again.
    given = state_contract.derive(prose, signatures, [{"steps": [
        {**question["call"], "expect": {"return": 0}},
    ]}], norm_lines=catalog["excluded"], allow_single=True)["histories"]
    later, _ = receiver_intake.reachable_question(programs, signatures, given, "original", source_laws)
    assert later and (later["prefix"] != question["prefix"] or later["call"] != question["call"])
    for identity in ("original", "changed_storage"):
        assert receiver_intake.replay(programs[identity], signatures, given)[0]["standing"] == "consistent"
    no_sources, _ = receiver_intake.reachable_question(programs, signatures, given, "original", {})
    assert no_sources is None


def test_no_separator_does_not_authorize_a_new_result():
    signatures = {"__init__": "def __init__(self):", "observe": "def observe(self) -> None:"}
    prose = "Requirements:\nThe receiver starts at integer zero.\nobserve() leaves the receiver unchanged and returns None."
    catalog = receiver_norms.catalog(prose, signatures, whole_clauses=True)
    original = {"decision": "program", "state": {"kind": "scalar", "sort": "int", "initial": 0, "lines": [2]},
                "open": [], "non_normative": [], "operations": {"observe": [
                    {"when": _term("always"), "lines": [3], "effect": _term("identity"),
                     "outcome": _term("return", value=_term("literal", value=None))},
                ]}}
    finding = {"source": [{"line": 3, "text": prose.splitlines()[2]}]}
    search = receiver_source_revision.prospective(signatures, catalog, [], finding, original)
    assert search["standing"] == "no_separator" and search["question"] is None
    assert search["variant_work"] > 0 and not search["search"]["bounded"]
    withdrawn = receiver_source_revision.prospective(signatures, catalog, [], {"source": []}, original)
    assert list(withdrawn["candidates"]) == [withdrawn["original"]]
    assert withdrawn["search"]["edges"] == 0


@pytest.mark.parametrize("mode", ["supplied", "searched", "unrelated", "withdrawn"])
def test_revision_separates_later_public_effect_only_on_an_applicable_source(mode):
    signatures = {"__init__": "def __init__(self):", "advance": "def advance(self, delta: int) -> None:",
                  "level": "def level(self) -> int:"}
    prose = _SCALAR_PROSE.replace("returns the current value", "returns None")
    catalog = receiver_norms.catalog(prose, signatures)
    revised = deepcopy(_SCALAR_PROPOSAL)
    revised["branches"][0]["outcome"] = _term("return", value=_term("literal", value=None))
    rejected = deepcopy(revised)
    rejected["branches"][0]["effect"] = _term("identity")
    if mode == "unrelated":
        revised["branches"][0]["effect"] = _term("identity")
        revised["branches"][1]["outcome"] = _term("return", value=_term("literal", value=7))
    steps = [{"method": "advance", "args": [2], "source_lines": [3]}]
    if mode != "searched":
        steps.append({"method": "level", "args": [], "source_lines": [4]})
    citation = prose.splitlines()[2]
    finding = {"rejected_proposal": semantic_contract._digest(rejected),
               "source": [] if mode == "withdrawn" else [{"line": 3, "text": citation}],
               "trial": {"protocol": receiver_roles.SOURCE_TRIAL_PROTOCOL, "proposal": {"steps": steps}}}
    paired = receiver_source_revision.compare(prose, signatures, catalog, finding, rejected, revised)
    if mode in {"unrelated", "withdrawn"}:
        assert paired["standing"] == "source_scope_open"
        assert paired["direct_source"] == []
    else:
        assert paired["standing"] == "distinguishes"
        assert paired["basis"] == ("bounded_public_search" if mode == "searched" else "reviewer_trial")
        assert paired["rejected_predictions"][0]["prediction"] == paired["revised_predictions"][0]["prediction"] == {"return": None}
        assert paired["dependency"] == {
            "kind": "prior_transition", "method": "advance", "step": 0, "restored_prediction": {"return": 0},
        }
        assert paired["source"] == [{"line": 3, "text": citation}]
    # A separate literal observation retains its own judgment regardless of
    # the trial's source scope or its missing expectations.
    given = state_contract.derive(prose, signatures, [{"steps": [
        {"method": "level", "args": [], "expect": {"return": 0}},
    ]}], norm_lines=catalog["excluded"], allow_single=True)
    rejected_program, _ = receiver_program._normalize(rejected, catalog, signatures)
    [literal] = receiver_intake.replay(rejected_program, signatures, given["histories"])
    assert literal["standing"] == "consistent" and literal["expected"] == {"return": 0}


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
