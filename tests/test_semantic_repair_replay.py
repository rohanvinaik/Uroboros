"""Offline receiver acceptance: replay a source proposal, not a writer capability.

Only reply 1 is applicable to this replay prefix. Replies 2 and 3 used the
opposite return guard (accepting absent, hence also unknown, kit names). Reply 4
inverted the availability query without restoring a valid loan. None of those
is an answer to the new request, and no historical green count is a verdict.
"""

import hashlib
import json
import tarfile
from copy import deepcopy
from pathlib import Path

import pytest

from uroboros.harness import build, detective, model, semantic_epoch, semantic_questions

pytestmark = pytest.mark.usefixtures("archived_receiver_wire")


EXPERIMENT = Path(__file__).parents[1] / "experiments" / "naive-workflows-20261128"
ARCHIVE = EXPERIMENT / "follow-up-runs.tar.gz"
SHELF = EXPERIMENT / "shelf-repair.semantic.json"
MEMBERS = {
    "brief": "shelf-state-contrast-directed/raw/run/brief.json",
    "reply": "shelf-state-contrast-directed/raw/run/attempt_01/reply.txt",
    "telemetry": "shelf-state-contrast-directed/raw/run/attempt_01/decision.json",
}
STOP = "acceptance sentinel: next writer reply withheld"

# Predictions from the public relation, before running any receiver. Columns
# are target, accepts absent, accepts listed, accepts registered, refuses all.
PREDICTIONS = {
    "worked_borrowed_return": (True, True, False, True, False),
    "reborrow_after_return": (True, True, False, True, False),
    "unborrowed_return": (False, False, True, True, False),
    "unknown_return": (False, True, False, False, False),
}
# These predictions are about the finite projections only. For the reborrow
# probe, checking out again tests the effect, not just the return's success bit
# or the result of is_available().
REPLY_ONE_OUTCOMES = {
    "reborrow_after_return": False,
    "unborrowed_return": True,
}


def _read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _shelf_inputs():
    def read(name):
        member = archive.getmember(MEMBERS[name])
        assert member.isfile(), member.name
        with archive.extractfile(member) as stream:
            return stream.read().decode("utf-8")

    with tarfile.open(ARCHIVE, "r:gz") as archive:
        # Do not extract the archive, enumerate trials as inputs, or use an
        # archived decision as evidence. Only the wire telemetry is replayed.
        return (
            json.loads(read("brief")),
            read("reply"),
            json.loads(read("telemetry"))["telemetry"],
        )


@pytest.fixture(autouse=True)
def no_inference(monkeypatch):
    def forbidden(*_args, **_kwargs):
        pytest.fail("Acceptance may use only the archived reply or the sentinel")

    monkeypatch.setattr(model, "chat", forbidden)


@pytest.fixture
def sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")


def _run(spec, out, replies=()):
    requests = []

    def chat(_endpoint, payload, _timeout, _api):
        index = len(requests)
        requests.append(deepcopy(payload))
        if index < len(replies):
            raw, telemetry = replies[index]
            return raw, deepcopy(telemetry)
        raise TimeoutError(STOP)

    receipt = build.build(
        spec, str(out), "qwen3.5-4b", chat=chat, interface_attempts=len(replies) + 1
    )
    assert receipt["outcome"] == "refused", receipt
    assert receipt["residuals"][-1] == {
        "code": "interface:transport_unavailable", "detail": STOP,
    }, receipt["residuals"]
    assert len(requests) == len(replies) + 1
    attempt = receipt["attempts"][-1]
    assert attempt["counters"]["completed_replies"] == len(replies)
    directory = out / f"attempt_{len(requests):02d}"
    assert _read(directory / "request.json") == requests[-1]
    assert not (directory / "reply.txt").exists()
    assert not (directory / "candidate").exists()
    return receipt, requests[-1]


def _questions(out):
    return [
        record
        for path in sorted(out.glob("semantic_question_*.json"))
        if (record := _read(path))["plan"]["selected"] is not None
    ]


def _observed_point(out, module, index, question):
    selected = question["plan"]["selected"]
    [history] = question["coverage"]["checks"]
    assert history["warrant"]["probe"] == selected["id"]
    checked = question["checked"]
    assert question["question"]["action"] == "observe"
    assert checked["epoch"]["basis"] == selected["basis"] == history["warrant"]["basis"]
    directory = out / f"semantic_observations_{index:02d}"
    assert _digest(directory / module) == question["source_sha256"]
    receipt = _read(directory / "observations.json")
    assert receipt["code"] == "interface:observed"
    observed_on = receipt["semantic_execution"]
    incumbent = checked["epoch"]["incumbent"]
    assert observed_on["source"] == incumbent["source"] == question["source_sha256"]
    assert observed_on["observer"] == incumbent["observer"]
    assert observed_on["behavior_basis"] == incumbent["public"]["behavior_basis"]
    assert observed_on["behavior_basis"] != question["behavior_basis"]
    [row] = [
        row for row in receipt["rows"] if row.get("step") == history["history"]["steps"][-1]
    ]
    assert row["step"]["expect"] == {"return": selected["expected"]}
    assert row["prefix_length"] == selected["execution"]["point"] + 1
    return row, receipt


def _variant_ids(prepared):
    by_body = {
        json.dumps(variant["change"]["after"], sort_keys=True): variant["id"]
        for variant in prepared["family"]["variants"]
    }
    return [
        by_body[json.dumps(body, sort_keys=True)]
        for body in (
            {"op": "not", "args": [{"ref": "listed_before"}]},
            {"ref": "listed_before"},
            {"ref": "registered"},
            {"literal": False},
        )
    ]


def _comparison(plan, identifier):
    return next(row for row in plan["comparisons"] if row["probe"] == identifier)


def _user_text(request):
    return "\n".join(m["content"] for m in request["messages"] if m["role"] == "user")


def test_shelf_relational_predictions_precede_replay():
    from uroboros.harness import interface_shape, receiver_semantic

    spec, _, _ = _shelf_inputs()
    authored = _read(SHELF)
    assert all(point["source"] in spec["prose"] for point in authored["contract"]["obligations"])
    assert authored["authority"]["source"].split("original prose: ", 1)[1] in spec["prose"]
    frame = spec["interface"]
    shape = interface_shape.inspect_interface(frame["source"], frame["starter"], frame["module"])
    prepared = receiver_semantic.prepare(authored, shape["signatures"])
    assert prepared["code"] == receiver_semantic.READY, prepared
    plan = semantic_questions.plan(prepared["seated"], prepared["family"], {"asked": []})
    assert plan["code"] == "semantic_questions:ready", plan
    rivals = _variant_ids(prepared)
    assert len(set(rivals)) == 4
    for identifier, (target, *predictions) in PREDICTIONS.items():
        row = _comparison(plan, identifier)
        assert row["target"] == [target]
        assert row["rivals"] == dict(zip(rivals, ([v] for v in predictions), strict=True))
        assert set(row["separates"]) == {
            variant for variant, value in zip(rivals, predictions, strict=True) if value != target
        }
        [probe] = [item for item in authored["probes"] if item["id"] == identifier]
        assert all(step["args"] == [probe["bind"]["kit"]]
                   for step in probe["execution"]["history"]["steps"]
                   if step["method"] in {"put_back", "check_out"})
        assert "expect" not in probe["execution"]["history"]["steps"][-1]


def test_checked_shelf_reply_changes_next_request_and_discharges_a_separator(tmp_path, sandbox):
    original, raw, telemetry = _shelf_inputs()
    framed = deepcopy(original)
    framed["interface"]["semantic"] = _read(SHELF)
    ablation = deepcopy(framed)
    # Same public rule and same worked example, but the probe now asks about
    # a different exact prefix. The existing return may not answer it by fiat.
    anchor, *_ = ablation["interface"]["semantic"]["probes"]
    execution = anchor["execution"]
    execution["history"]["steps"].insert(0, {"method": "is_available", "args": ["camera"]})
    execution["point"] += 1

    old_out, ablated_out, new_out = (tmp_path / name for name in (
        "archived-frame", "unobserved-prefix", "return-frame",
    ))
    control, old_request = _run(original, old_out, [(raw, telemetry)])
    missing, missing_request = _run(ablation, ablated_out, [(raw, telemetry)])
    revised, new_request = _run(framed, new_out, [(raw, telemetry)])

    module = framed["path"]
    candidate = Path("attempt_01") / "candidate"
    source = _digest(new_out / candidate / module)
    ordinary = _read(new_out / candidate / "observations.json")["rows"]
    rows = {row["id"]: row for row in ordinary}
    for key in ("history:0:4", "history:0:5"):
        assert rows[key]["status"] == "contradicted"
        assert rows[key]["step"]["expect"] == {"return": True}
        assert rows[key]["observed"] == {"return": False}
    assert rows["history:0:6"]["status"] == "passed"
    for out, run in ((old_out, control), (ablated_out, missing), (new_out, revised)):
        edit, successor = run["attempts"]
        assert edit["selected"], edit.get("semantic_decision", edit["code"])
        assert source == edit["candidate"] == successor["baseline"]
        assert _read(out / candidate / "observations.json")["rows"] == ordinary

    old_next = control["attempts"][-1]
    missing_edit, missing_next = missing["attempts"]
    new_edit, new_next = revised["attempts"]
    for out, successor in ((old_out, old_next), (ablated_out, missing_next)):
        assert not _questions(out)
        assert successor["semantic_request"]["action"] == "repair"
        assert set(successor["semantic_request"]["evidence"]["obligations"]) == {
            "history:0:4", "history:0:5",
        }
        assert "construction" not in successor

    prepared = _read(new_out / "receiver_semantic.json")
    absence, listed, registered, refuses_all = _variant_ids(prepared)
    active = new_edit["semantic_decision"]["behavioral"]
    absent_measurement = missing_edit["semantic_decision"]["behavioral"]
    assert active["source"] == absent_measurement["source"] == source
    assert active["basis"] != absent_measurement["basis"]
    assert set(active["live"]) == {listed, refuses_all}
    assert set(absent_measurement["live"]) == {absence, listed, registered, refuses_all}
    assert not absent_measurement["direct"] and not absent_measurement["inferred_exclusions"]
    assert any(
        blocker["probe"] == "worked_borrowed_return" and blocker["reason"] == "unmatched_execution"
        for blocker in absent_measurement["blockers"]
    )
    [direct] = active["direct"]
    assert direct["probe"] == "worked_borrowed_return"
    assert direct["outcome"] == {"return": False}
    assert any(point["row"] == "history:0:4" for point in direct["rows"])
    assert set(direct["refuted"]) == {None, absence, registered}
    assert "unknown_return" in active["inferred_exclusions"][absence]["covered"]

    questions = _questions(new_out)
    assert questions, "The runnable reply still fails; exact return evidence should warrant inquiry"
    observed = {}
    for index, question in enumerate(questions, 1):
        plan = question["plan"]
        identifier = plan["selected"]["id"]
        # Either fresh separator is lawful. Don't ask the matched example
        # again or use an unknown return to separate already refuted absence.
        assert identifier in REPLY_ONE_OUTCOMES
        assert identifier not in observed
        residual = plan["behavioral_residual"]
        assert residual["source"] == source == question["source_sha256"]
        assert residual["basis"] == active["basis"]
        assert residual["observer"] == active["observer"]
        assert not {absence, registered} & set(residual["live"])
        assert not {absence, registered} & set(plan["selected"]["separates"])
        row, receipt = _observed_point(new_out, module, index, question)
        assert receipt["rows"][:len(ordinary)] == ordinary
        assert row["observed"] == {"return": REPLY_ONE_OUTCOMES[identifier]}
        assert row["status"] == "contradicted"
        observed[identifier] = row

    # Check the actual new construction on the retained source and its
    # finite witness, rather than treating a changed prompt string as proof.
    request = new_next["semantic_request"]
    assert request["action"] == "repair"
    evidence = request["evidence"]
    assert evidence["basis"] == active["basis"]
    assert evidence["source"] == source
    assert evidence["observer"] == active["observer"]
    requirement = request["construction_requirement"]
    assert requirement["source"] == source
    assert requirement["basis"] == active["basis"]
    witnesses = {f"probe:{identifier}:{row['prefix_length'] - 1}": row
                 for identifier, row in observed.items()}
    witness = witnesses[requirement["obligation"]]
    assert requirement["observation"] == witness["observed"]
    assert requirement["expected"] == witness["step"]["expect"]
    assert requirement["obligation"] in evidence["obligations"]
    final = questions[-1]["checked"]["behavioral"]
    assert final["source"] == source and final["basis"] == active["basis"]
    assert final["observer"] == active["observer"]
    assert not {absence, registered} & set(final["live"])
    if "unborrowed_return" in observed:
        assert set(final["live"]) == {listed}
        assert final["rivals"][refuses_all]["exclusions"] == ["unborrowed_return"]

    scope = set(new_next["construction"]["scope"])
    assert "put_back" in scope
    assert new_next["construction"]["source_sha256"] == source
    assert set(new_request["format"]["properties"]) == (scope if len(scope) > 1 else {"body"})
    marker = "Semantic receiver decision from checked evidence:\n"
    for payload in (old_request, missing_request, new_request):
        wire_decision, _ = json.JSONDecoder().raw_decode(_user_text(payload).split(marker, 1)[1])
        assert wire_decision["action"] == "repair"
        assert wire_decision["evidence"]["source"] == source
        if payload is new_request:
            assert wire_decision["construction_requirement"] == requirement
        else:
            assert "construction_requirement" not in wire_decision


@pytest.mark.parametrize("supports", [("primary", "independent"), ("primary",), ("independent",), ()])
def test_shelf_indirect_authority_reaches_the_repair_request(tmp_path, sandbox, supports):
    spec, raw, telemetry = _shelf_inputs()
    frame = _read(SHELF)
    spec["interface"]["semantic"] = frame
    relation = frame["contract"]
    relation["roles"]["outstanding_status"] = {"sort": "bool", "domain": [False, True]}
    relation["definitions"]["may_return"]["body"]["args"][1] = {"ref": "outstanding_status"}
    for support in supports:
        operands = [{"ref": "outstanding_status"}, {"ref": "outstanding"}]
        relation["obligations"].append({
            "id": f"bind_{support}", "source": relation["obligations"][support == "independent"]["source"],
            "predicate": {"op": "eq", "args": operands if support == "primary" else operands[::-1]},
        })

    result, request = _run(spec, tmp_path / "run", [(raw, telemetry)])
    marker = "Semantic receiver decision from checked evidence:\n"
    wire, _ = json.JSONDecoder().raw_decode(_user_text(request).split(marker, 1)[1])
    assert wire["action"] == "repair"
    if not supports:
        assert "construction_requirement" not in wire
        assert set(wire["evidence"]["obligations"]) == {"history:0:4", "history:0:5"}
        return
    requirement = wire["construction_requirement"]
    assert requirement == result["attempts"][-1]["semantic_request"]["construction_requirement"]
    relations = requirement["relations"]
    assert {rule["id"] for rule in relations["obligations"] if rule["id"].startswith("bind_")} == {
        f"bind_{support}" for support in supports
    }
    assert relations["role_sorts"]["outstanding_status"] == "bool"
    assert relations["role_domains"]["outstanding_status"] == [False, True]


ROLLBACK_RULE = "Rolling back the inner transaction reveals the outstanding outer value."
ROLLBACK_PROSE = f"""{ROLLBACK_RULE}
Rolling back the outer transaction reveals the committed value.

put(11) returns None
begin() returns None
put(22) returns None
rollback() returns None
read() returns 11
"""

# Faulty but runnable starter, not an answer supplied in a writer callback.
ROLLBACK_STARTER = """class Register:
    def __init__(self):
        self.committed = 0
        self.pending = []

    def put(self, value: int) -> None:
        if self.pending:
            self.pending[-1] = value
        else:
            self.committed = value

    def begin(self) -> None:
        self.pending.append(self.read())

    def rollback(self) -> None:
        self.pending.clear()

    def read(self) -> int:
        return self.pending[-1] if self.pending else self.committed
"""


def _rollback_frame():
    bound = {"committed": 11, "outer": 22, "inner": 33}
    protocol = [
        ("commit_value", "put", "committed"),
        ("start_outer", "begin", None),
        ("write_outer", "put", "outer"),
        ("start_inner", "begin", None),
        ("write_inner", "put", "inner"),
        ("undo_inner", "rollback", None),
        ("read_visible", "read", None),
    ]
    actions = [
        {"id": identifier, "method": method,
         "requires": [protocol[n - 1][0]] if n else [],
         "args": [{"ref": role}] if role else []}
        for n, (identifier, method, role) in enumerate(protocol)
    ]
    return {
        "authority": {"kind": "authored", "source": ROLLBACK_RULE},
        "contract": {
            "format": "semantic.contract/1", "id": "nested_rollback",
            "roles": {
                **{role: {"sort": "int", "domain": [value]} for role, value in bound.items()},
                "visible": {"sort": "int", "domain": list(bound.values())},
            },
            "definitions": {},
            "obligations": [{
                "id": "read_after_inner_rollback", "source": ROLLBACK_RULE,
                "predicate": {"op": "eq", "args": [{"ref": "visible"}, {"ref": "outer"}]},
            }],
        },
        "policy": {"format": "semantic.policy/1", "sites": [{
            "id": "restored_scope", "operator": "substitute_reference",
            "owner": "obligation", "name": "read_after_inner_rollback", "path": ["args", 1],
            "alternatives": [{"ref": "inner"}, {"ref": "committed"}],
        }]},
        "probes": [],
        "experiments": [{
            "id": "rollback_inner", "roles": list(bound), "output": "visible",
            "actions": actions, "observe": "read_visible",
        }],
    }


def test_nested_rollback_uses_outer_scope_and_keeps_outer_rollback_check(tmp_path, sandbox):
    spec = {
        "path": "register.py", "prose": ROLLBACK_PROSE,
        "interface": {"module": None, "source": ROLLBACK_STARTER, "starter": ROLLBACK_STARTER},
    }
    plain = build.build(deepcopy(spec), str(tmp_path / "plain"), "qwen3.5-4b",
                        chat=lambda *_: pytest.fail("the ordinary example passes"))
    assert plain["outcome"] == "checked_histories", plain
    assert plain["attempts"] == []

    spec["interface"]["semantic"] = _rollback_frame()
    out = tmp_path / "nested"
    result, request = _run(spec, out)
    [question] = _questions(out)
    selected = question["plan"]["selected"]
    comparison = _comparison(question["plan"], selected["id"])
    assert comparison["target"] == [22]
    assert sorted(comparison["rivals"].values()) == [[11], [33]]
    [committed] = [rival for rival, values in comparison["rivals"].items() if values == [11]]
    [inner] = [rival for rival, values in comparison["rivals"].items() if values == [33]]
    residual = question["checked"]["behavioral"]
    assert set(residual["live"]) == {committed}
    assert residual["rivals"][inner]["exclusions"] == [selected["id"]]
    row, receipt = _observed_point(out, spec["path"], 1, question)
    assert row["step"]["method"] == "read"
    assert row["observed"] == {"return": 11}
    assert row["status"] == "contradicted"
    assert row["step"]["expect"] == {"return": 22}
    before = _read(tmp_path / "plain" / "baseline" / "observations.json")["rows"]
    assert all(r["status"] == "passed" for r in before)
    assert before[-1]["step"]["method"] == "read" and before[-1]["observed"] == {"return": 11}
    assert receipt["rows"][:len(before)] == before
    assert [(r["step"]["method"], r["step"]["args"]) for r in receipt["rows"][len(before):]] == [
        ("put", [11]), ("begin", []), ("put", [22]), ("begin", []),
        ("put", [33]), ("rollback", []), ("read", []),
    ]
    [attempt] = result["attempts"]
    assert attempt["baseline"] == plain["selected_sha256"] == question["source_sha256"]
    assert attempt["semantic_request"]["action"] == "repair"
    assert set(request["format"]["properties"]) == set(attempt["construction"]["scope"])
    assert "rollback" in attempt["construction"]["scope"]
    assert selected["id"] in _user_text(request)

    # Stale observer evidence: a genuine checked snapshot with foreign
    # observer identity cannot move the epoch or authorize an exclusion.
    prepared = _read(out / "receiver_semantic.json")
    prior = question["question"]["epoch"]
    snapshot = deepcopy(question["checked"]["epoch"]["incumbent"])
    assert prior["incumbent"]["observer"] == snapshot["observer"]
    snapshot["observer"] = "0" * 64
    foreign = semantic_epoch.advance(prior, {
        "kind": "checked", "basis": prior["basis"], "observation": snapshot,
    }, prepared["seated"])
    assert foreign["action"] == "inspect_observation"
    assert foreign["epoch"] == prior
