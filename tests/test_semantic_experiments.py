"""Independent receiver acceptance for synthesized and returned-handle histories."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from uroboros.harness import (
    contract,
    detective,
    interface_observer,
    model,
    receiver_ast,
)
from uroboros.semantics import relational_contract, semantic_operators

FIXTURE = Path(__file__).parent / "fixtures" / "semantic_evaluator.json"

LIFETIME_PROSE = """put sets an expiry and returns None.
save records the remaining lifetime and returns None.
restore starts the saved remaining lifetime at restore time and returns None.
visible_at returns whether the requested time precedes the current expiry.

put(10) returns None
save(2) returns None
restore(20) returns None
visible_at(20) returns True
"""

LIFETIME_SOURCE = """class Lifetime:
    def __init__(self):
        self.expiry = 0
        self.remaining = 0
        self.original = 0

    def put(self, expiry: int) -> None:
        self.expiry = expiry
        self.original = expiry

    def save(self, now: int) -> None:
        self.remaining = self.expiry - now

    def restore(self, now: int) -> None:
        self.expiry = now + self.original

    def visible_at(self, now: int) -> bool:
        return now < self.expiry
"""

VIEW_PROSE = """snapshot returns an independent copy of the rows and their values.
read returns the value at the supplied row index.

snapshot() returns [{"value": 1}]
read(0) returns 1
"""

SHARED_VIEW = """class Rows:
    def __init__(self):
        self.rows = [{"value": 1}]

    def snapshot(self) -> list:
        return self.rows

    def read(self, index: int) -> int:
        return self.rows[index]["value"]
"""

INDEPENDENT_VIEW = SHARED_VIEW.replace(
    "return self.rows\n", "return [dict(row) for row in self.rows]\n"
)


def _read(path):
    return json.loads(path.read_text())


def _build(tmp_path, name, prose, source, semantic=None):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    interface = {"module": None, "source": source, "starter": source}
    if semantic is not None:
        interface["semantic"] = semantic
    frame = {"path": "receiver.py", "prose": prose, "interface": interface}
    brief = tmp_path / f"{name}.json"
    brief.write_text(json.dumps(frame))
    out = tmp_path / name
    code = contract.main(
        [
            "--model",
            "qwen3.5-4b",
            "build",
            str(brief),
            "--out",
            str(out),
            "--interface-attempts",
            "2",
        ]
    )
    return code, _read(out / "build.json"), out


def _no_writer(*_args, **_kwargs):
    pytest.fail("No writer reply should be needed for this verdict")


def _withhold_reply(monkeypatch):
    requests = []

    def withhold(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        raise model.TransportError("writer reply withheld for acceptance")

    monkeypatch.setattr(model, "chat", withhold)
    return requests


def _call(identifier, method, requires, *args, **fields):
    return {
        "id": identifier,
        "method": method,
        "requires": requires,
        "args": list(args),
        **fields,
    }


def _lifetime_frame():
    fixture = _read(FIXTURE)
    return {
        "authority": {"kind": "authored", "source": "lifetime dependency experiment"},
        "contract": fixture["contract"],
        "policy": fixture["policy"],
        "probes": [],
        "experiments": [
            {
                "id": "lifetime",
                "roles": [
                    "original_expiry",
                    "capture_time",
                    "restore_time",
                    "read_time",
                ],
                "output": "visible",
                "actions": [
                    _call("observe", "visible_at", ["thaw"], {"ref": "read_time"}),
                    _call("thaw", "restore", ["freeze"], {"ref": "restore_time"}),
                    _call("insert", "put", [], {"ref": "original_expiry"}),
                    _call(
                        "freeze",
                        "save",
                        ["insert"],
                        {"ref": "capture_time"},
                        when={
                            "op": "lt",
                            "args": [
                                {"ref": "capture_time"},
                                {"ref": "original_expiry"},
                            ],
                        },
                    ),
                ],
                "observe": "observe",
            }
        ],
    }


def _view_frame():
    value = {"ref": "observed_value"}

    def equals(reading):
        return {"op": "eq", "args": [value, {"literal": reading}]}

    return {
        "authority": {"kind": "authored", "source": "independent returned view"},
        "contract": {
            "format": "semantic.contract/1",
            "id": "returned_view",
            "roles": {
                "observed_value": {"sort": "int", "domain": [1, 7]},
                "index": {"sort": "int", "domain": [0]},
            },
            "definitions": {},
            "obligations": [
                {
                    "id": "isolated_read",
                    "predicate": equals(1),
                    "source": "Writing through the returned view leaves the receiver unchanged.",
                }
            ],
        },
        "policy": {
            "format": "semantic.policy/1",
            "sites": [
                {
                    "id": "shared_view",
                    "operator": "replace_relation",
                    "owner": "obligation",
                    "name": "isolated_read",
                    "path": [],
                    "alternatives": [equals(7)],
                }
            ],
        },
        "probes": [],
        "experiments": [
            {
                "id": "mutate_returned_view",
                "roles": ["index"],
                "output": "observed_value",
                "actions": [
                    _call("return_view", "snapshot", [], capture="view"),
                    {
                        "id": "write_child",
                        "requires": ["return_view"],
                        "action": "set_item",
                        "handle": "view",
                        "path": [0, "value"],
                        "value": 7,
                    },
                    _call("read_back", "read", ["write_child"], {"ref": "index"}),
                ],
                "observe": "read_back",
            }
        ],
    }


def _assert_needs_repair(code, result, out, requests, scope, *, native=False):
    assert code == 1 and result["outcome"] == "refused", result
    [attempt] = result["attempts"]
    assert attempt["code"] == "interface:transport_unavailable"
    assert attempt["semantic_request"]["action"] == "repair"
    assert attempt["construction"]["scope"] == scope
    assert attempt["counters"]["completed_replies"] == 0
    [request] = requests
    if native:
        _assert_checked_opening_scope(result, out, attempt, request, scope)
    else:
        assert request["format"]["additionalProperties"] is False
        assert request["format"]["properties"] == {name: {"type": "string", "minLength": 1} for name in scope}
    attempt_path = out / "attempt_01"
    assert _read(attempt_path / "request.json") == request
    assert not (attempt_path / "reply.txt").exists()
    assert not (attempt_path / "candidate").exists()


def _assert_checked_opening_scope(result, out, attempt, request, scope):
    wire, route = attempt["wire_construction"], attempt["construction"]
    warrant = route["warrant"]
    assert warrant["type"] == "checked_opening_relation" and warrant["scope"] == scope
    assert warrant["behavior_basis"] == wire["behavior_basis"] and warrant["source_sha256"] == attempt["baseline"]
    entering = out / wire["rendering"]["entering_source"]
    observed = _read(entering / "observations.json")
    witnessed = next(row for row in observed["rows"] if row["id"] == warrant["row"])
    assert warrant["observation"] == witnessed and witnessed["status"] == "contradicted"
    assert warrant["link"]["expected"] == witnessed["step"]["expect"] == {"return": False}
    assert warrant["link"]["support"] and warrant["protected"]
    assert set(warrant["protected"]) <= {row["id"] for row in observed["rows"] if row["status"] == "passed"}
    assert "format" not in request and "response_format" not in request
    assert "Define only these methods: " + ", ".join(scope) + "." in request["messages"][0]["content"]
    assert json.dumps(warrant, ensure_ascii=False) in request["messages"][-1]["content"]
    spec = result["original"]
    source = (entering / spec["path"]).read_text()
    basis = wire["behavior_basis"]
    plan = receiver_ast.plan(spec["interface"], source, {**route, "behavior_basis": basis}, basis,
                             version=receiver_ast.CURRENT_VERSION, exclusions=wire.get("exclusions", []))
    assert plan["schema"]["methods"] == scope and plan["schema"]["helpers"] is False
    assert receiver_ast.schema_sha256(plan["schema"]) == wire["schema_sha256"]
    fill = f"{wire['headers'][scope[-1]]}\n    return False"
    compiled = receiver_ast.decode(spec["interface"], source, fill, plan, basis=basis)
    assert compiled["outcome"] == "written" and compiled["methods"] == [scope[-1]]
    refused = receiver_ast.decode(spec["interface"], source, fill + "\ndef extra(self): pass", plan, basis=basis)
    assert refused["code"] == "construction:scope" and refused["method"] == "extra"


def test_synthesized_sweep_checks_the_fills_when_the_final_quote_matches(tmp_path, monkeypatch):
    frame = _read(Path(__file__).parents[1] / "examples" / "orderbook-sweep.semantic.json")
    source = """class OrderBook:
    def add_order(self, oid, side, price, qty):
        return []
    def best_bid(self):
        return 99
"""
    requests = _withhold_reply(monkeypatch)
    prose = "add_order('b0', 'buy', 99, 1) returns []\nbest_bid() returns 99"
    code, result, out = _build(tmp_path, "sweep", prose, source, frame)
    assert code == 1 and result["outcome"] == "refused"
    [attempt] = result["attempts"]
    assert attempt["code"] == "interface:transport_unavailable"
    assert attempt["construction"]["scope"] == ["add_order"]
    assert requests[0]["format"]["properties"] == {"body": {"type": "string", "minLength": 1}}
    assert "replacement Python body of OrderBook.add_order" in requests[0]["messages"][0]["content"]
    question = _read(out / "semantic_question_01.json")
    assert question["plan"]["selected"]["expected"] == 99
    assert question["checked"]["action"] == "repair"
    observations = _read(out / "semantic_observations_01" / "observations.json")["rows"]
    fill, quote = observations[-2:]
    assert fill["step"]["expect"] == {"return": [["b1", "s1", 100, 2], ["b2", "s1", 99, 1]]}
    assert fill["status"] == "contradicted" and fill["observed"] == {"return": []}
    assert quote["status"] == "passed" and quote["observed"] == {"return": 99}


def test_synthesized_lifetime_histories_change_the_next_real_request(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(model, "chat", _no_writer)
    _, literal_examples = LIFETIME_PROSE.split("\n\n", 1)
    code, control, _ = _build(tmp_path, "control", literal_examples, LIFETIME_SOURCE)
    assert code == 0 and control["outcome"] == "checked_histories", control
    assert not control["attempts"]

    requests = _withhold_reply(monkeypatch)
    frame = _lifetime_frame()
    code, result, out = _build(
        tmp_path, "lifetime", LIFETIME_PROSE, LIFETIME_SOURCE, frame
    )
    _assert_needs_repair(
        code, result, out, requests, ["put", "save", "restore", "visible_at"], native=True,
    )
    assert (out / "baseline" / "receiver.py").read_bytes() == Path(
        control["selected"]
    ).read_bytes()

    expected = {2: True, 7: False}
    opening = _read(out / "receiver_semantic_opening.json")
    assert opening["policy"] == "receiver_public_targets/1" and not opening["unresolved"]
    assert not list(out.glob("semantic_question_*.json"))
    [attempt] = result["attempts"]
    rows = _read(out / attempt["wire_construction"]["rendering"]["entering_source"] / "observations.json")["rows"]
    observed = {row["id"]: row for row in rows}
    enrolled = {}
    for check in opening["checks"]:
        probe = check["probe"]
        capture = probe["bind"]["capture_time"]
        assert capture not in enrolled and probe["expected"] is expected[capture]
        steps = probe["execution"]["history"]["steps"]
        assert [step["method"] for step in steps] == [
            "put",
            "save",
            "restore",
            "visible_at",
        ]
        assert [step["args"] for step in steps] == [[10], [capture], [20], [25]]
        terminal = f"history:{check['history']}:3"
        row = observed[terminal]
        assert row["step"]["expect"] == {"return": expected[capture]}
        assert row["observed"] == {"return": True}
        assert row["status"] == ("passed" if capture == 2 else "contradicted")
        enrolled[capture] = terminal
    assert set(enrolled) == set(expected)
    warrant = attempt["construction"]["warrant"]
    assert enrolled[2] in warrant["protected"] and enrolled[7] == warrant["row"]


def test_normative_lifetime_clauses_remain_open_when_the_reader_abstains(tmp_path, monkeypatch):
    requests = []

    def open_history(_endpoint, payload, _timeout, _api):
        question = json.loads(payload["messages"][-1]["content"])
        requests.append(question)
        assert question["customer_request"] == LIFETIME_PROSE
        assert question["history"]["given"]
        reason = {"open": "The exact consequence is unsettled."}
        answer = reason if "effects" in question else {
            "answers": dict.fromkeys(question["history"]["probe"], reason),
        }
        return json.dumps({"answer": answer}), {}

    monkeypatch.setattr(model, "chat", open_history)
    code, result, _ = _build(tmp_path, "normative", LIFETIME_PROSE, LIFETIME_SOURCE)
    assert code == 0 and result["outcome"] == "checked_histories"
    assert len(requests) == 1 and not result["attempts"]
    assert Path(result["selected"]).read_text() == LIFETIME_SOURCE
    assert result["receiver_unmeasured"] == [{"code": "receiver_roles:intake_open", "detail": "receiver_history:open"}]


def test_open_experiment_guard_prevents_delivery_despite_passing_examples(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(model, "chat", _no_writer)
    frame = _lifetime_frame()
    frame["contract"]["roles"]["permission"] = {
        "sort": "bool",
        "domain": [False, True],
    }
    [experiment] = frame["experiments"]
    observe = next(
        action
        for action in experiment["actions"]
        if action["id"] == experiment["observe"]
    )
    observe["when"] = {"ref": "permission"}
    code, result, out = _build(tmp_path, "open", LIFETIME_PROSE, LIFETIME_SOURCE, frame)
    assert code == 1 and result["outcome"] == "refused", result
    assert not result.get("attempts") and not result.get("selected")
    assert [row["code"] for row in result["residuals"]] == [
        "interface:semantic_synthesis_open"
    ]
    receipt_path = Path(result["artifacts"]["semantic_synthesis"])
    assert receipt_path == out / "semantic_synthesis.json"
    receipt = _read(receipt_path)
    assert not receipt["probes"]
    assert any(
        row["code"] == "semantic_synthesis:guard_open" for row in receipt["residuals"]
    ), receipt


def test_returned_view_mutation_isolates_the_ownership_discriminator(
    tmp_path, monkeypatch
):
    frame = _view_frame()
    monkeypatch.setattr(model, "chat", _no_writer)
    code, control, _ = _build(tmp_path, "ordinary", VIEW_PROSE, SHARED_VIEW)
    assert code == 0 and control["outcome"] == "checked_histories", control
    code, copied, copied_out = _build(
        tmp_path, "copied", VIEW_PROSE, INDEPENDENT_VIEW, frame
    )
    assert code == 0 and copied["outcome"] == "checked_histories", copied
    assert not copied["attempts"]
    copied_rows = _read(copied_out / "semantic_observations_01" / "observations.json")[
        "rows"
    ]

    requests = _withhold_reply(monkeypatch)
    code, shared, out = _build(tmp_path, "shared", VIEW_PROSE, SHARED_VIEW, frame)
    _assert_needs_repair(code, shared, out, requests, ["snapshot", "read"])
    observation_path = out / "semantic_observations_01"
    shared_rows = _read(observation_path / "observations.json")["rows"]
    for rows, value, standing in (
        (copied_rows, 1, "passed"),
        (shared_rows, 7, "contradicted"),
    ):
        snapshot = next(row for row in rows if row["step"]["method"] == "snapshot")
        mutation = next(row for row in rows if row["step"]["method"] == "@set_item")
        assert snapshot["observed"] == {"return": [{"value": 1}]}
        assert mutation["step"]["args"] == ["view", [0, "value"], 7]
        assert mutation["status"] == "unjudged"
        last = rows[-1]
        assert last["step"]["method"] == "read"
        assert last["step"]["expect"] == {"return": 1}
        assert last["observed"] == {"return": value}
        assert last["status"] == standing

    measurement = _read(observation_path / "specification_complexity.json")
    [remaining] = measurement["residual"]["eligible_witness_ids"]
    witness = measurement["witnesses"][remaining]
    assert witness["status"] == "contradicted"
    assert witness["observed"] == {"return": 7}
    assert [step["method"] for step in witness["prefix"]] == [
        "snapshot",
        "@set_item",
        "read",
    ]
    assert witness["prefix"][0]["capture"] == "view"


@pytest.mark.parametrize(
    "override",
    [{"handle": "unbound"}, {"action": "invoke"}, {"path": []}],
    ids=["unbound-handle", "unsupported-action", "empty-path"],
)
def test_unsafe_returned_handle_experiment_has_a_named_refusal(
    tmp_path, monkeypatch, override
):
    monkeypatch.setattr(model, "chat", _no_writer)
    frame = _view_frame()
    frame["experiments"][0]["actions"][1].update(override)
    code, result, _ = _build(tmp_path, "unsafe", VIEW_PROSE, SHARED_VIEW, frame)
    assert code == 1 and result["outcome"] == "refused", result
    assert not result.get("attempts")
    assert result["residuals"]
    assert all(
        row["code"].startswith(
            ("semantic_", "receiver_semantic:", "interface:semantic")
        )
        for row in result["residuals"]
    )


def test_unavailable_returned_view_action_does_not_become_a_contradiction(
    tmp_path, monkeypatch
):
    monkeypatch.setattr(model, "chat", _no_writer)
    frame = _view_frame()
    frame["experiments"][0]["actions"][1]["path"] = [1, "value"]
    code, result, out = _build(tmp_path, "unavailable", VIEW_PROSE, SHARED_VIEW, frame)
    assert code == 1 and result["outcome"] == "refused", result
    assert not result["attempts"]
    assert [row["code"] for row in result["residuals"]] == [
        "interface:coverage_unavailable"
    ]
    rows = _read(out / "semantic_observations_01" / "observations.json")["rows"]
    action = rows[-1]
    assert action["step"]["method"] == "@set_item"
    assert action["status"] == "interrupted"
    assert action["observed"] == {"unavailable": "list_index_out_of_range"}
    assert all(row["status"] != "contradicted" for row in rows)


def test_returned_handle_never_calls_candidate_key_equality():
    comparisons = []

    class CandidateKey(str):
        __hash__ = str.__hash__

        def __eq__(self, other):
            comparisons.append(other)
            raise AssertionError("The observer invoked candidate key equality")

    class Receiver:
        def __init__(self):
            self.record = {}

        def snapshot(self):
            return self.record

        def add_candidate_key(self):
            self.record[CandidateKey("value")] = 1

    steps = [
        {"method": "snapshot", "args": [], "kwargs": {}, "capture": "view"},
        {"method": "add_candidate_key", "args": [], "kwargs": {}},
        {"method": "@set_item", "args": ["view", ["value"], 7], "kwargs": {}},
    ]
    observations = interface_observer._history(Receiver, 0, {"steps": steps})
    assert comparisons == []
    assert observations[0]["observed"] == {"return": {}}
    assert observations[-1]["status"] == "interrupted", observations
    assert observations[-1]["observed"] == {"unavailable": "unsupported_dict_keys"}
    assert all(row["status"] != "contradicted" for row in observations)


def test_derived_reference_rivals_respect_nominal_sort_and_lexical_scope():
    # The local "view" shadows a role with another sort.
    document = {
        "format": "semantic.contract/1",
        "id": "scope",
        "roles": {
            "outer": {"sort": "row", "domain": [1, 2]},
            "alpha": {"sort": "row", "domain": [1, 2]},
            "sequence": {"sort": "ordinal", "domain": [1, 2]},
            "view": {"sort": "label", "domain": ["a"]},
        },
        "definitions": {},
        "obligations": [
            {
                "id": "scoped",
                "source": "Only the left side's lexical view is in scope.",
                "predicate": {
                    "op": "and",
                    "args": [
                        {
                            "quantifier": "all",
                            "binder": "view",
                            "domain": "outer",
                            "body": {
                                "op": "eq",
                                "args": [{"ref": "outer"}, {"literal": 1}],
                            },
                        },
                        {
                            "quantifier": "all",
                            "binder": "sibling",
                            "domain": "outer",
                            "body": {"literal": True},
                        },
                    ],
                },
            }
        ],
    }
    checked = relational_contract.validate(document)
    assert checked["code"] == "semantic_contract:ready", checked
    policy = {
        "format": "semantic.policy/1",
        "sites": [
            {
                "id": "reference",
                "operator": "substitute_reference",
                "owner": "obligation",
                "name": "scoped",
                "path": ["args", 0, "body", "args", 0],
                "alternatives": "derive",
            }
        ],
    }
    family = semantic_operators.generate(checked, policy)
    assert family["code"] == "semantic_variants:ready", family
    assert family["residuals"] == []
    assert [variant["change"]["after"] for variant in family["variants"]] == [
        {"ref": "alpha"},
        {"ref": "view"},
    ]
    assert checked["contract"] == document


def test_derived_boundary_preserves_operands_and_arbitrary_rival_requires_authority():
    original = {
        "op": "lt",
        "args": [{"ref": "value"}, {"literal": 2}],
    }
    checked = relational_contract.validate(
        {
            "format": "semantic.contract/1",
            "id": "threshold",
            "roles": {"value": {"sort": "int", "domain": [1, 2]}},
            "definitions": {},
            "obligations": [
                {
                    "id": "threshold",
                    "source": "authored strict boundary",
                    "predicate": original,
                }
            ],
        }
    )
    site = {
        "id": "boundary",
        "owner": "obligation",
        "name": "threshold",
        "path": [],
        "alternatives": "derive",
    }
    policy = {
        "format": "semantic.policy/1",
        "sites": [dict(site, operator="vary_boundary")],
    }
    family = semantic_operators.generate(checked, policy)
    [boundary] = family["variants"]
    assert boundary["change"]["before"] == original
    assert boundary["change"]["after"] == {**original, "op": "le"}

    policy["sites"] = [dict(site, operator="replace_relation")]
    unsupported = semantic_operators.generate(checked, policy)
    assert unsupported["variants"] == []
    [residual] = unsupported["residuals"]
    assert residual["code"].startswith("semantic_variants:")
    assert residual["site"] == site["id"]


def test_synthesis_checks_guard_and_dependency_warrants_before_grounding():
    from uroboros.harness import semantic_synthesis

    frame = _lifetime_frame()
    frame["contract"]["roles"]["permission"] = {
        "sort": "bool",
        "domain": [False, True],
    }
    checked = relational_contract.validate(frame["contract"])
    assert checked["code"] == "semantic_contract:ready", checked
    [experiment] = frame["experiments"]

    def synthesize():
        return semantic_synthesis.synthesize(checked, [experiment])

    open_guard = {"ref": "permission"}
    unused = _call("side_branch", "visible_at", [], {"literal": 99}, when=open_guard)
    experiment["actions"].append(unused)
    result = synthesize()
    assert result["code"] == "semantic_synthesis:ready", result
    assert len(result["probes"]) == 2
    assert all(
        [step["method"] for step in probe["execution"]["history"]["steps"]]
        == ["put", "save", "restore", "visible_at"]
        for probe in result["probes"]
    )

    bounded = semantic_synthesis.synthesize(checked, [experiment], {"probes": 1})
    assert bounded["code"] == "semantic_synthesis:bounded", bounded
    assert not bounded["probes"] and bounded["residuals"]

    unused["requires"] = ["unknown"]
    malformed = synthesize()
    assert malformed["code"] != "semantic_synthesis:ready", malformed
    assert not malformed["probes"] and malformed["residuals"]

    unused["requires"] = ["side_branch"]
    cycle = synthesize()
    assert cycle["code"] != "semantic_synthesis:ready", cycle
    assert not cycle["probes"] and cycle["residuals"]

    unused["requires"] = []
    observe = next(
        step for step in experiment["actions"] if step["id"] == experiment["observe"]
    )
    observe["when"] = open_guard
    unresolved = synthesize()
    assert unresolved["probes"] == []
    assert unresolved["residuals"]
    assert all(
        row["code"].startswith("semantic_synthesis:") for row in unresolved["residuals"]
    )
