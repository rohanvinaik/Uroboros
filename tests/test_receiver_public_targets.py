"""Public receiver membership should survive independent source and rival decisions."""

import json
from copy import deepcopy

import pytest

from scripts import record_run
from tests.test_receiver_coverage import PROSE, SIGNATURES, _fresh_witnesses, _script
from uroboros.harness import (
    contract,
    detective,
    interface_calls,
    model,
    receiver_coverage,
    receiver_semantic,
    receiver_semantic_authoring,
    state_contract,
    state_proposal,
)


def _eq(role, value):
    return {"op": "eq", "args": [{"ref": role}, {"literal": value}]}


def _frame():
    outcomes = [{"return": True}, {"return": 1}, {"raises": "LookupError"}, {"return": None}]
    read = _eq("result", outcomes[0])
    return {
        "contract": {
            "format": "semantic.contract/1", "id": "receiver_membership",
            "roles": {"slot": {"sort": "int", "domain": [0, 1]},
                      "result": {"sort": "receiver_outcome", "domain": outcomes}},
            "definitions": {},
            "obligations": [
                {"id": "read", "source": "Read zero returns True.",
                 "predicate": {"op": "implies", "args": [_eq("slot", 0), read]}},
                {"id": "choice", "source": "Read one returns True or one, or raises LookupError.",
                 "predicate": {"op": "implies", "args": [_eq("slot", 1), {
                     "op": "or", "args": [read, {"op": "or", "args": [_eq("result", outcomes[1]),
                                                                     _eq("result", outcomes[2])]}],
                 }]}},
            ],
        },
        "authority": {"kind": "authored", "source": "Supplied operation contract."},
        "policy": {"format": "semantic.policy/1", "sites": [
            {"id": "wrong_zero", "operator": "replace_relation", "owner": "obligation",
             "name": "read", "path": ["args", 1], "alternatives": [_eq("result", outcomes[3])]},
        ]},
        "probes": [
            {"id": f"slot_{slot}", "mode": "receiver", "bind": {"slot": slot}, "output": "result",
             "execution": {"history": {"steps": [{"method": "read", "args": [slot]}]}, "point": 0}}
            for slot in [0, 1]
        ],
    }


@pytest.mark.parametrize(("expression", "matches"), [
    ("return True", True), ("return 1", True), ("raise LookupError()", True), ("return 1.0", False),
])
def test_cli_observes_typed_plural_target_beside_separating_trial(tmp_path, monkeypatch, expression, matches):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    source = (
        "class Receiver:\n"
        "    def read(self, slot: int) -> object:\n"
        "        if slot == 0: return True\n"
        f"        {expression}\n"
    )
    brief = tmp_path / "brief.json"
    brief.write_text(json.dumps({"path": "receiver.py", "prose": "Read exact results per slot.",
                                "interface": {"source": source, "starter": source, "module": None,
                                              "semantic": _frame()}}))
    out = tmp_path / "out"
    requests = []

    def chat(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        raise model.TransportError("Observation complete")

    monkeypatch.setattr(model, "chat", chat)
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--out", str(out), "--interface-attempts", "1"])
    receipt = json.loads((out / "receiver_semantic_opening.json").read_text())
    rows = json.loads((out / "baseline/observations.json").read_text())["rows"]
    assert receipt["plan"]["coverage"]["chosen"] == ["slot_0"]
    assert {check["probe"]["id"] for check in receipt["checks"]} == {"slot_0", "slot_1"}
    assert [r["status"] for r in rows] == ["passed", "passed" if matches else "contradicted"]
    want = rows[1]["step"]["expect"]
    assert want == {"any_of": [{"return": True}, {"return": 1}, {"raises": "LookupError"}]}
    assert json.loads((out / "build.json").read_text())["outcome"] == ("checked_histories" if matches else "refused")
    if matches:
        assert not requests
    else:
        [request] = requests
        assert json.dumps(want) in request["messages"][-1]["content"]


def test_sampled_domain_preserves_negative_sign_and_leaves_outside_open():
    frame = _frame()
    frame["contract"]["obligations"][1]["predicate"]["args"][1] = {
        "op": "not", "args": [_eq("result", {"return": None})],
    }
    frame["probes"][0]["execution"]["history"]["steps"][0]["args"] = [1]  # mismatched role has its own residual
    signatures = {"read": "def read(self, slot: int) -> object:"}
    prepared = receiver_semantic.prepare(frame, signatures)
    opening = receiver_semantic.target_opening(
        receiver_semantic.Session(prepared["seated"], prepared["family"]), {"histories": []}, signatures,
    )
    [check] = opening["checks"]
    expected = check["probe"]["judgment"]
    assert state_contract.outcome_verdict({"return": 1}, expected) == "passed"
    assert state_contract.outcome_verdict({"return": None}, expected) == "contradicted"
    assert state_contract.outcome_verdict({"return": 1.0}, expected) == "unavailable"
    assert [item["code"] for item in opening["unresolved"]] == [
        "receiver_semantic:target_arguments", "receiver_semantic:target_domain_open",
    ]


def _opening(frame, signature="def read(self, slot: int) -> object:"):
    signatures = {"read": signature}
    prepared = receiver_semantic.prepare(frame, signatures)
    assert prepared["code"] == receiver_semantic.READY
    return receiver_semantic.target_opening(
        receiver_semantic.Session(prepared["seated"], prepared["family"]), {"histories": []}, signatures,
    )


@pytest.mark.parametrize(("default", "value", "refusal"), [
    ("0", 0, None),
    ("1", 0, "receiver_semantic:target_arguments"),
    ("DEFAULT_SLOT", 0, "receiver_semantic:target_default_ungrounded"),
    ("[]", 0, "receiver_semantic:target_default_ungrounded"),
    ("{}", 0, "receiver_semantic:target_default_ungrounded"),
])
def test_omitted_binding_uses_literal_default_or_reports_ungrounded(default, value, refusal):
    frame = _frame()
    [probe] = frame["probes"] = frame["probes"][:1]
    probe["execution"]["history"]["steps"][0]["args"] = []
    signature = f"def read(self, *, slot: int = {default}) -> object:"
    opening = _opening(frame, signature)
    if refusal is None:
        [check] = opening["checks"]
        assert check["probe"]["support"]["bound_arguments"] == {"slot": value}
        assert not opening["unresolved"]
    else:
        assert not opening["checks"] and [row["code"] for row in opening["unresolved"]] == [refusal]


def test_explicit_binding_ignores_unused_mutable_default():
    frame = _frame()
    [probe] = frame["probes"] = frame["probes"][:1]
    probe["execution"]["history"]["steps"][0]["args"] = []
    probe["execution"]["history"]["steps"][0]["kwargs"] = {"slot": 0}
    opening = _opening(frame, "def read(self, *, slot: int = []) -> object:")
    [check] = opening["checks"]
    assert check["probe"]["support"]["bound_arguments"] == {"slot": 0}
    assert not opening["unresolved"]


def test_conflicting_prefix_grounds_are_refused_in_either_order_across_event_labels():
    frame = _frame()
    direct, nested = frame["probes"]
    independent = deepcopy(nested)
    independent["id"] = "independent"
    direct["execution"]["history"]["steps"][0]["event"] = "direct"
    nested["execution"]["history"]["steps"].insert(
        0, {"method": "read", "args": [0], "event": "setup", "expect": {"return": False}},
    )
    nested["execution"]["point"] = 1
    results = []
    for order in ([direct, nested, independent], [independent, nested, direct]):
        frame["probes"] = order
        opening = _opening(frame)
        [check] = opening["checks"]
        assert check["probe"]["id"] == "independent"
        [conflict] = opening["unresolved"]
        assert {row["kind"] for row in conflict["supports"]} == {"relational_target", "authored_prefix_expectation"}
        assert conflict["code"] == "state_contract:conflicting_history"
        results.append(conflict)
    assert results[0] == results[1]


def test_shared_physical_point_intersects_sets_and_preserves_both_supports():
    frame = _frame()
    frame["contract"]["roles"]["phase"] = {"sort": "int", "domain": [0, 1]}
    frame["contract"]["obligations"].append({
        "id": "narrow", "source": "The second reading permits only the integer token.",
        "predicate": {"op": "implies", "args": [
            {"op": "and", "args": [_eq("slot", 1), _eq("phase", 1)]}, _eq("result", {"return": 1}),
        ]},
    })
    first = frame["probes"][1]
    first["bind"]["phase"] = 0
    first["execution"]["history"]["steps"][0]["event"] = "first reading"
    second = deepcopy(first)
    second["id"] = "narrow_target"
    second["bind"]["phase"] = 1
    second["execution"]["history"]["steps"][0]["event"] = "second reading"
    frame["probes"] = [first, second]
    opening = _opening(frame)
    assert not opening["unresolved"]
    for check in opening["checks"]:
        probe = check["probe"]
        assert probe["judgment"] == {"return": 1}
        assert {item["probe"] for item in probe["point_supports"][0]} == {"slot_1", "narrow_target"}


def test_combining_closed_and_sampled_grounds_preserves_unknown_outcomes():
    closed = {"any_of": [{"return": True}, {"return": 1}]}
    sampled = {"any_of": [{"return": True}], "domain": [{"return": True}, {"return": False}]}
    combined = state_contract.combine_expectations([closed, sampled])
    assert state_contract.outcome_verdict({"return": True}, combined) == "passed"
    assert state_contract.outcome_verdict({"return": 1}, combined) == "unavailable"
    assert state_contract.outcome_verdict({"return": False}, combined) == "contradicted"


def test_unavailable_observer_retains_exact_checked_return(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    frame = _frame()
    result = frame["contract"]["roles"]["result"]
    result["domain"] = [{"return": True}, {"return": None}, {"projected": True}]
    frame["contract"]["obligations"][1]["predicate"]["args"][1] = _eq("result", {"projected": True})
    frame["probes"][1]["execution"] = {
        "history": {"steps": [
            {"method": "read", "args": [0], "expect": {"return": True}},
            {"method": "read", "args": [1], "projection": {"relation": "member", "target": {"root": "return"}, "item": 2}},
        ]},
        "point": 1,
    }
    source = "class Receiver:\n    def read(self, slot):\n        return True if slot == 0 else object()\n"
    raw = tmp_path / "raw"
    raw.mkdir()
    brief = raw / "brief.json"
    brief.write_text(json.dumps({"path": "receiver.py", "prose": "Read a return then observe membership.",
                                "interface": {"source": source, "starter": source, "module": None, "semantic": frame}}))
    monkeypatch.setattr(model, "chat", lambda *args, **kwargs: pytest.fail("Instrument fault cannot authorize a repair"))
    out = raw / "out"
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--out", str(out)])
    output = json.loads((out / "build.json").read_text())
    assert output["outcome"] == "refused" and output["residuals"][-1]["code"] == "interface:coverage_unavailable"
    checked = json.loads((out / "receiver_public_targets_checked.json").read_text())
    assert [(row["link"]["expected"], row["standing"]) for row in checked["checks"].values()] == [
        ({"return": True}, "checked"), ({"return": True}, "checked"), ({"projected": True}, "unavailable"),
    ]
    assert checked["source_sha256"] == output["receiver_partial_source"]["source_sha256"]
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "receiver:projection_unavailable", "project_id": "Uroboros",
                                "family_id": "receiver", "split": "development", "mode": "replay",
                                "entrypoint": "build", "execution_roots": ["out"],
                                "inputs": ["brief.json"], "provenance": "out/brief.json"}))
    bundle = tmp_path / "bundle"
    packed = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == packed


def test_history_fallback_keeps_normative_calls_out_of_literal_parser():
    prose = "collect(label) returns the stored integer for a present label."
    signatures = {"collect": "def collect(self, label: str) -> int:"}
    assert state_contract.derive(prose, signatures)["code"] == "state_contract:syntax"
    issued = []

    def chat(_endpoint, payload, _timeout, _api):
        issued.append(payload)
        return json.dumps({"answer": {"decision": "abstain", "reason": "No known initialization."}}), {}

    result = state_proposal.derive_from_prose(prose, signatures, "qwen3.5-4b", chat=chat, norm_lines=[1])
    assert result["code"] == "state_proposal:author_abstained" and len(issued) == 1


def test_unobserved_effect_can_leave_a_reviewed_action_return_without_a_rival():
    semantics = state_contract.derive(PROSE, SIGNATURES)
    coverage = receiver_coverage.prepare(PROSE, SIGNATURES, semantics, typed_outcomes=True)
    [witness] = _fresh_witnesses()
    witness["steps"] = witness["steps"][:1]
    witness["observed_point"] = witness["required_point"]
    _, chat = _script([witness], "confirm")
    receipt = receiver_semantic_authoring.seat(
        PROSE, SIGNATURES, "qwen3.5-4b", chat=chat, coverage=coverage, independent=True,
    )
    assert receipt["code"] == "receiver_semantic_authoring:ready", receipt.get("detail")
    [obligation] = receipt["coverage"]["witnesses"]
    [joined] = obligation["witnesses"]
    assert joined["channels"] == ["action_return"] and not joined["separates"]
    assert receiver_semantic_authoring.reconstruct(
        PROSE, SIGNATURES, receipt, coverage=coverage, independent=True,
    ) == receipt
    forged = deepcopy(receipt)
    forged["coverage"]["witnesses"][0]["witnesses"][0]["channels"].append("following_state")
    assert receiver_semantic_authoring.reconstruct(
        PROSE, SIGNATURES, forged, coverage=coverage, independent=True,
    ) is None


@pytest.mark.parametrize("effect", [1, 0, None])
def test_ordinary_prose_enrolls_each_reviewed_channel(tmp_path, monkeypatch, effect):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    prose = PROSE if effect != 0 else PROSE.replace("adds one activation", "leaves the count unchanged")
    [witness] = _fresh_witnesses()
    if effect is None:
        witness["steps"] = witness["steps"][:1]
        witness["observed_point"] = 0
    else:
        witness["steps"][-1]["expect_return"] = effect
    case, = receiver_coverage.prepare(prose, SIGNATURES, state_contract.derive(prose, SIGNATURES))[
        "review_needed"
    ]["obligations"]
    witness["case"] = case["id"]
    raw = tmp_path / "raw"
    raw.mkdir()
    brief = raw / "brief.txt"
    brief.write_text(prose)
    source = raw / "receiver.py"
    source.write_text(
        "class Receiver:\n"
        "    def __init__(self): self.total = 0\n"
        "    def actuate(self, route, /) -> bool:\n"
        "        if route is True: self.total += 1\n"
        "        return route is True\n"
        "    def count(self) -> int: return self.total\n"
    )
    out = raw / "out"
    calls, review = _script([witness], "confirm")
    writes = []

    def chat(endpoint, payload, timeout, api):
        if len(calls) < 2:
            return review(endpoint, payload, timeout, api)
        writes.append(payload)
        return "def actuate(self, route, /) -> bool:\n    return route is True", {}

    monkeypatch.setattr(model, "chat", chat)
    contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--interface", str(source), "--path",
                   source.name, "--out", str(out), "--interface-attempts", "1"])
    result = json.loads((out / "build.json").read_text())
    assert calls[0]["protocol"] == "receiver.coverage.witness/2", result
    opening = json.loads((out / "receiver_semantic_opening.json").read_text())
    [check] = opening["checks"]
    rows = json.loads((out / "baseline/observations.json").read_text())["rows"]
    action = next(r for r in rows if r["id"] == f"history:{check['history']}:0")
    assert action["status"] == "passed" and action["observed"] == {"return": True}
    if effect is None:
        assert not writes and result["outcome"] == "checked_histories"
        residuals = [item for row in result["receiver_unmeasured"] for item in row["detail"] if "channels" in item]
        assert any(item["channels"] == ["following_state"] for item in residuals)
    elif effect == 0:
        terminal = next(r for r in rows if r["id"] == f"history:{check['history']}:1")
        assert terminal["status"] == "contradicted" and terminal["observed"] == {"return": 1}
        [request] = writes
        assert '"expected": {"return": 0}' in request["messages"][-1]["content"]
        assert result["outcome"] == "checked_histories"
        selected = json.loads((out / "receiver_public_targets_checked.json").read_text())
        assert {row["standing"] for row in selected["checks"].values()} == {"checked"}
    else:
        assert not writes and result["outcome"] == "checked_histories"
        checked = json.loads((out / "receiver_coverage_checked.json").read_text())
        assert {(row["channel"], row["standing"]) for row in checked["reviewed_checks"]} == {
            ("action_return", "checked"), ("following_state", "checked"),
        }
        targets = json.loads((out / "receiver_public_targets_checked.json").read_text())["checks"]
        action_link = targets[f"history:{check['history']}:0"]["link"]
        term_link = targets[f"history:{check['history']}:1"]["link"]
        assert "relation" not in action_link
        [action_ground] = [item for item in action_link["support"] if item["kind"] == "reviewed_finite_prefix"]
        assert action_ground["source"]["kind"] == "exact_literal_source"
        [effect_ground] = [item for item in term_link["support"] if item["kind"] == "relational_target"]
        assert set(effect_ground["channel_authorities"]) == {"following_state"}
        assert effect_ground["channel_authorities"]["following_state"]["kind"] == "independently_reviewed_finite_assertion"
    case = tmp_path / "case.json"
    case.write_text(json.dumps({"run_id": "receiver:public_targets", "project_id": "Uroboros",
                                "family_id": "receiver", "split": "development", "mode": "replay",
                                "entrypoint": "build", "execution_roots": ["out"],
                                "inputs": ["brief.txt", "receiver.py"], "provenance": "out/brief.json"}))
    bundle = tmp_path / "bundle"
    packed = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == packed
    if effect == 0:
        request_path = out / "attempt_01" / "request.json"
        request = json.loads(request_path.read_text())
        content = request["messages"][-1]["content"]
        request["messages"][-1]["content"] = content.replace(receiver_semantic.COMPANION_REQUEST, "Remaining targets:\n")
        request_path.write_text(json.dumps(request))
        request_digest = interface_calls.request_sha256(request)
        decision_path = request_path.with_name("decision.json")
        decision = json.loads(decision_path.read_text())
        for row in (decision, result["attempts"][0]):
            row["wire_construction"]["rendering"]["request_sha256"] = request_digest
        decision_path.write_text(json.dumps(decision))
        (out / "build.json").write_text(json.dumps(result))
        with pytest.raises(ValueError, match="target grounds differ from the issued writer request"):
            record_run.pack(raw, case, tmp_path / "forged")
