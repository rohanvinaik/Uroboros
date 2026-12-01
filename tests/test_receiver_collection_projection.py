"""Declared collection relations through the public receiver compiler and observer."""

import json
from copy import deepcopy
from pathlib import Path

import pytest

from scripts import record_run, session_arc
from uroboros.harness import (
    contract,
    detective,
    interface_observer,
    model,
    receiver_reasoning,
    receiver_semantic,
    semantic_questions,
    state_bindings,
    state_contract,
)

ROUTE = """class Itinerary:
    def __init__(self):
        self.route = {"pier": 1, "market": 2}

    def advance(self):
        return None

    def view(self):
        return self.route
"""


def _target(*path, handle=None):
    target = {"root": "return"} if handle is None else {"root": "handle", "handle": handle}
    if path:
        target["path"] = list(path)
    return target


def _step(event, relation, expected, **operands):
    return {
        "method": "view", "args": [], "event": event,
        "projection": {"relation": relation, **operands},
        "expect": {"projected": expected},
    }


def _build(root, source, histories, monkeypatch, typed_reply=None, semantic=None):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the production candidate sandbox")
    interface = {"module": None, "source": source, "starter": source, "histories": histories}
    if semantic is not None:
        interface["semantic"] = semantic
    brief = root / "brief.json"
    brief.write_text(json.dumps({"path": "receiver.py", "prose": "Use the supplied public examples.", "interface": interface}))
    output = root / "run"
    requests = []

    def scripted(_endpoint, request, _timeout, _api):
        requests.append(deepcopy(request))
        if typed_reply is not None and len(requests) <= len(typed_reply):
            return typed_reply[len(requests) - 1]
        raise AssertionError("Unexpected writer inference")

    monkeypatch.setattr(model, "chat", scripted)
    status = contract.main(["--model", "qwen3.5-4b", "build", str(brief), "--out", str(output),
                            "--interface-attempts", "2"])
    return status, json.loads((output / "build.json").read_text()), output, requests


def test_order_collision_changes_the_next_compiler_request(tmp_path, monkeypatch, python_receiver_reply):
    histories = [
        {"steps": [_step("active route", "order", ["pier", "market"], target=_target())]},
        {"steps": [
            {"method": "advance", "args": [], "expect": {"return": None}},
            _step("active route", "order", ["market", "pier"], target=_target()),
            _step("market still belongs", "member", True, target=_target(), item="market"),
        ]},
    ]
    reply = [python_receiver_reply('def view(self): return {"market": 2, "pier": 1}'),
             python_receiver_reply('def advance(self): self.route = dict(reversed(list(self.route.items())))')]
    root = tmp_path / "input"
    root.mkdir()
    status, build, output, requests = _build(root, ROUTE, histories, monkeypatch, reply)
    assert status == 0, build["residuals"]
    assert build["outcome"] == "checked_histories"
    initial, final = build["attempts"]
    assert final["selected"] and not final["lost"]
    proof = next(item for item in initial["receiver_reasoning"]["findings"] if item["kind"] == "state_collision")
    assert proof["producer"] == "advance"
    assert proof["projection"]["kind"] == "declared_receiver_collection_component"
    assert proof["projection"]["declaration"]["relation"] == "order"
    assert all(point["observed"] == {"projected": ["pier", "market"]} for point in proof["obligations"])
    assert "format" not in requests[1]
    assert "Change these required method bodies: advance." in requests[1]["messages"][0]["content"]
    selected = Path(build["selected"])
    checked = json.loads((selected.parent / "observations.json").read_text())["rows"]
    assert all(row["status"] == "passed" for row in checked)
    assert output in selected.parents
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "project_id": "Uroboros", "family_id": "receiver_collection", "run_id": "order",
        "split": "development", "mode": "replay", "entrypoint": "build", "execution_roots": ["run"],
        "inputs": ["brief.json"], "provenance": "run/brief.json",
    }))
    bundle = tmp_path / "bundle"
    record = record_run.pack(root, case, bundle)
    assert record_run.verify(bundle) == record
    question = session_arc.question(bundle, record, "run:receiver_attempt:2")
    assert question["construction_warrant"]["issued_findings"] == [proof]
    assert question["requests"] == [requests[1]]


class _Cast:
    def __init__(self):
        mold = {"shade": 1}
        self.rows = [mold, mold]

    def view(self):
        return self.rows

    def separate(self):
        self.rows[1] = self.rows[1].copy()

    def replace(self):
        self.rows = self.rows.copy()


def test_same_values_distinguish_alias_graph_and_capture_boundaries():
    histories = [{"steps": [
        {"method": "view", "args": [], "capture": "original", "event": "capture cast"},
        _step("original value", "state", {"shade": 1}, target=_target(1, handle="original")),
        _step("shared", "aliases", [0, 0, 0], targets=[_target(0), _target(1), _target(1, handle="original")]),
        {"method": "separate", "args": [], "expect": {"return": None}},
        _step("separate", "aliases", [0, 1, 1], targets=[_target(0), _target(1), _target(1, handle="original")]),
        _step("separate value", "state", {"shade": 1}, target=_target(1, handle="original")),
        _step("retained live list", "same_identity", True, target=_target(), other=_target(handle="original")),
        {"method": "replace", "args": [], "expect": {"return": None}},
        _step("independent list", "same_identity", False, target=_target(), other=_target(handle="original")),
    ]}]
    signatures = {"view": "def view(self):", "separate": "def separate(self):", "replace": "def replace(self):"}
    semantics = state_contract.derive("", signatures, histories)
    assert semantics["code"] == "state_contract:ready", semantics
    history, = semantics["histories"]
    rows = interface_observer._history(_Cast, 0, history)
    assert [row["status"] for row in rows] == ["unjudged", *["passed"] * 8]
    assert rows[1]["observed"] == rows[5]["observed"] == {"projected": {"shade": 1}}
    keys = semantic_questions.execution_keys(history, 6)
    assert keys[2] != keys[6]
    assert rows[2]["public_projection"]["dependencies"]["alias_partition"] == [0, 0, 0]
    assert rows[4]["public_projection"]["dependencies"]["alias_partition"] == [0, 1, 1]
    assert rows[-1]["public_projection"]["captures"]["original"] == {
        "row": "history:0:0", "name": "capture cast", "phase": "after",
    }


def test_bounded_membership_and_missing_path_have_distinct_standing():
    class Journal:
        def view(self):
            return {True: []}

    steps = [
        _step("bool", "member", True, target=_target(), item=True),
        _step("int", "member", False, target=_target(), item=1),
        _step("absent", "same_identity", False, target=_target("missing"), other=_target()),
    ]
    rows = interface_observer._history(Journal, 0, {"steps": steps})
    assert [row["observed"] for row in rows] == [
        {"projected": True}, {"projected": False}, {"unavailable": "projection_unsupported_key"},
    ]
    assert rows[-1]["status"] == "interrupted"


def test_event_names_cannot_authorize_conflicting_identical_executions():
    histories = [
        {"steps": [_step("old name", "member", False, target=_target(), item="pier")]},
        {"steps": [_step("new name", "member", True, target=_target(), item="pier")]},
    ]
    report = state_contract.derive("", {"view": "def view(self):"}, histories)
    assert report["code"] == "state_contract:conflicting_history"


def test_equal_projected_reading_without_direct_observer_dependency_stays_open():
    import ast

    source = ROUTE.replace("return self.route", "return self.route.copy()")
    path = str(Path(__file__).with_name("nonexistent_receiver.py"))
    namespace = {}
    exec(compile(source, path, "exec"), namespace)  # noqa: S102 - fixed fixture with an exact dispatch path
    histories = [
        {"steps": [_step("active route", "order", ["pier", "market"], target=_target())]},
        {"steps": [{"method": "advance", "args": [], "expect": {"return": None}},
                   _step("active route", "order", ["market", "pier"], target=_target())]},
    ]
    signatures = {"view": "def view(self):", "advance": "def advance(self):"}
    normalized = state_contract.derive("", signatures, histories)["histories"]
    rows = [row for index, history in enumerate(normalized)
            for row in interface_observer._history(namespace["Itinerary"], index, history)]
    assert rows[0]["observed"] == rows[-1]["observed"] == {"projected": ["pier", "market"]}
    assert rows[0]["status"] == "passed" and rows[-1]["status"] == "contradicted"
    members = {method.name: method for method in ast.parse(source).body[0].body}
    assert receiver_reasoning._collision(rows, {"rows": rows}, normalized, members, "Itinerary", path) == (
        [], "projection_observer_dependency_unproved",
    )


def test_bindings_ground_public_handle_and_exact_projected_expectation():
    document = {
        "format": state_bindings.FORMAT,
        "histories": [{"id": "casts", "cases": [{"expected": True}], "steps": [
            {"id": "cast", "method": "view", "capture": "first", "source_lines": [1]},
            {"id": "same cast", "method": "view", "source_lines": [2],
             "projection": {"relation": "same_identity", "target": _target(), "other": _target(handle="first")},
             "expect": {"projected": {"case": "expected"}}},
        ]}],
    }
    compiled = state_bindings.compile_bindings("Capture the cast.\nThe cast stays live.", {"view": "def view(self):"}, document)
    assert compiled["code"] == "state_bindings:ready", compiled
    history, = compiled["histories"]
    assert [step["event"] for step in history["steps"]] == ["cast", "same cast"]
    assert history["steps"][-1]["expect"] == {"projected": True}


def test_synthesized_projection_reuses_public_epoch_outcome_channel(tmp_path, monkeypatch):
    predicate = {"op": "eq", "args": [{"ref": "same"}, {"literal": True}]}
    frame = {
        "authority": {"kind": "authored", "source": "Itinerary view keeps its live identity."},
        "contract": {"format": "semantic.contract/1", "id": "itinerary", "definitions": {},
                     "roles": {"same": {"sort": "bool", "domain": [False, True]}},
                     "obligations": [{"id": "held_identity", "predicate": predicate, "source": "The view stays live."}]},
        "policy": {"format": "semantic.policy/1", "sites": [{
            "id": "copy", "operator": "replace_relation", "owner": "obligation", "name": "held_identity",
            "path": [], "alternatives": [{"op": "eq", "args": [{"ref": "same"}, {"literal": False}]}],
        }]},
        "probes": [],
        "experiments": [{
            "id": "view-lifetime", "roles": [], "output": "same", "observe": "read again",
            "actions": [
                {"id": "hold", "method": "view", "args": [], "requires": [], "capture": "original"},
                {"id": "read again", "method": "view", "args": [], "requires": ["hold"],
                 "projection": {"relation": "same_identity", "target": _target(), "other": _target(handle="original")}},
            ],
        }],
    }
    signatures = {"view": "def view(self):"}
    prepared = receiver_semantic.prepare(frame, signatures)
    assert prepared["code"] == receiver_semantic.READY, prepared
    histories = [{"steps": [{"method": "advance", "args": [], "expect": {"return": None}},
                            _step("membership", "member", True, target=_target(), item="market")]}]
    source = ROUTE.replace('"pier": 1', '"pier": object()')
    code, build, output, requests = _build(tmp_path, source, histories, monkeypatch, semantic=frame)
    assert code == 0 and not requests, build
    assert build["outcome"] == "checked_histories"
    rows = json.loads((Path(build["selected"]).parent / "observations.json").read_text())["rows"]
    row = next(row for row in rows if row.get("step", {}).get("event") == "read again")
    assert row["observed"] == {"projected": True}
    assert row["public_projection"]["event"]["name"] == "read again"
    assert row["public_projection"]["captures"]["original"]["name"] == "hold"
    assert any(r.get("observed") == {"unsupported_type": "dict"} and r["status"] == "unjudged" for r in rows)
    assert (output / "receiver_semantic.json").exists()
