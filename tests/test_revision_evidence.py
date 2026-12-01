"""Scoped retry evidence through the ordinary line, saved requests and compact repair."""

import json
from pathlib import Path

import pytest

from tests.detective_replay import FakeChat
from tests.test_loop import WRITER, Rounds, jsonl, written
from tests.test_premises import confirmed
from tests.test_reissue_learning import (
    POSTCARD,
    no_junction_rules,
    postcard_replay,
    response,
)
from tests.test_repair_line import checked_admission, no_detective, writer_request
from uroboros.harness import (
    contract,
    decisions,
    inquiry,
    junction,
    learning,
    line,
    premises,
    repair,
    writer_repair,
)

INITIAL = response("17 // postcards")
GUARDED = response("0 if postcards == 0 else 17 // postcards")
CORRECT = response("(postcards + 16) // 17")
WRONG = json.dumps({"decision": "code_wrong"})


@pytest.mark.parametrize("render", ["record", "compact", "plain", "prompt"])
def test_mixed_junction_revision_carries_both_measured_proposal_points(tmp_path, monkeypatch, render):
    checked_admission(monkeypatch)
    monkeypatch.setattr(contract, "_pin_file", lambda *_: "tests/detective/scripted.py")
    initial = response("17 // postcards if postcards == 0 else 1")

    def scripted_junction(folder, unit, name, *_):
        if folder.name != "round_00":
            return no_junction_rules()
        records = [learning.observe(unit, name, json.loads(initial), call)["record"]
                   for call in ("sheets(0)", "sheets(1)")]
        code, judgments = premises.decide_records(unit, name, records)
        derived = junction.derived(records, judgments)
        return {"check": code, "records": records, "judged": judgments, "derived": derived,
                "handbacks": junction.handbacks(name, records, judgments, derived), "pin_digest": "scripted"}

    monkeypatch.setattr(junction, "run", scripted_junction)
    out = tmp_path / "run"
    clean = postcard_replay("clamp")
    stop = json.dumps({"answer": {"operation": "stop", "source": "", "claim": "", "revision_of": None}})
    chat = FakeChat(initial, stop, GUARDED, stop, CORRECT)
    result = line.execute_line(
        written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", 2, chat=chat,
        runner=Rounds(out, clean, no_detective, clean), repair_render=render, inquiry_budget=1,
    )
    assert result["outcome"] == "done" and chat.calls == 5
    assert [row["ending"] for row in result["rounds"]] == ["intent:contradicts", "learning:contradicts"]
    current = json.loads((out / "round_01/contract.json").read_text())
    assert contract._find(current, "sheets")[0]["code"] is None
    request, _ = writer_request(out, 2)
    evidence = request.get("repair", request)["proposal_points"]
    assert json.loads(chat.payloads[3]["messages"][0]["content"])["proposal_points"] == evidence
    assert evidence["basis"] == contract.contract_digest(current)
    assert evidence["standing"] == "rejected_proposal"
    assert evidence["target"] == "sheets"
    assert [(point["call"], point["standing"], point["observed"], point["result_type"])
            for point in evidence["points"]] == [
        ("sheets(postcards=0)", "compatible", {"returns": "0"}, "int"),
        ("sheets(postcards=1)", "contradicts", {"returns": "17"}, "int"),
    ]
    [call] = jsonl(out / "round_01/calls.jsonl")
    guarded = json.loads(GUARDED)
    checked = call["learning"]
    assert learning.display_proposal(learning.proposal_points(current, "sheets", guarded, checked)) == {
        key: value for key, value in evidence.items() if key != "comparison"
    }
    assert learning.proposal_points(current, "sheets", json.loads(INITIAL), checked) is None
    assert learning.proposal_points(json.loads(POSTCARD.read_text()), "sheets", guarded, checked) is None
    assert learning.proposal_points(current, "another_target", guarded, checked) is None
    comparison = evidence["comparison"]
    prior = json.loads((out / "round_00/contract.json").read_text())
    assert comparison["earlier_source_basis"] == contract.contract_digest(prior) != evidence["basis"]
    assert [(row["call"], row["change"], row["earlier"]["observed"]) for row in comparison["changes"]] == [
        ("sheets(postcards=0)", "gain", {"raises": "ZeroDivisionError"}),
        ("sheets(postcards=1)", "loss", {"returns": "1"}),
    ]


@pytest.mark.parametrize("contradiction_size", [1000, 4000])
def test_mixed_projection_preserves_both_channels_at_capacity(contradiction_size):
    compatible = {"standing": "compatible", "record_id": "observation:compatible",
                  "call": "f(0)", "observed": {"returns": "x" * 4000}}
    contradiction = {"standing": "contradicts", "record_id": "observation:contradiction",
                     "call": "f(1)", "observed": {"returns": "y" * contradiction_size}}
    proposal = {"points": [compatible, contradiction]}
    displayed = learning.display_proposal(proposal)
    assert displayed["points"][0] == {"standing": "compatible", "record_id": compatible["record_id"],
                                      "summary": "see_full_checked_record"}
    assert displayed["points"][1]["standing"] == "contradicts"
    assert displayed["points"][1]["record_id"] == contradiction["record_id"]
    assert displayed["omitted_points"] == (1 if contradiction_size == 1000 else 2)
    assert "call" in proposal["points"][0] and "call" in proposal["points"][1]


@pytest.mark.parametrize("sibling", [False, True], ids=["solitary", "independent_sibling"])
def test_rejected_proposal_is_reobserved_after_independent_function_fill(tmp_path, monkeypatch, sibling):
    unit = json.loads(POSTCARD.read_text())
    if sibling:
        unit["body"].append(json.loads(json.dumps(unit["body"][0]).replace("sheets", "copies")))
        unit = confirmed(unit)
    ledger = learning.empty()
    for point in (0, 1):
        observed = learning.observe(unit, "sheets", json.loads(INITIAL), f"sheets({point})")
        ledger = learning.retain(ledger, unit, "sheets", observed["record"])["memory"]
    monkeypatch.setattr(junction, "run", no_junction_rules)

    def unavailable(_argv):
        decision = {"verb": "regime", "code": "unavailable", "step": {"kind": "stop"}}
        return {"exit": 2, "payload": {"decision": decision}, "stdout": "", "stderr": "", "ledger": {}}

    out = tmp_path / "run"
    replies = [GUARDED, CORRECT, CORRECT] if sibling else [GUARDED, CORRECT]
    line.execute_line(
        written(tmp_path, unit), out, WRITER, "local", 1, chat=FakeChat(*replies, "{}"),
        runner=unavailable, learning_memory_file=written(tmp_path, ledger, "ledger.json"), repair_render="compact",
    )
    original = json.loads((out / "round_00/learning.json").read_text())
    checked_basis = contract.contract_digest(original["check_bases"]["sheets"])
    final = json.loads((out / "round_00/contract.json").read_text())
    final_basis = contract.contract_digest(final)
    assert checked_basis == contract.contract_digest(unit)
    assert (checked_basis != final_basis) == sibling
    request, _ = writer_request(out, 1)
    proposal = request["repair"]["proposal_points"]
    assert proposal["basis"] == final_basis
    assert [(row["call"], row["standing"]) for row in proposal["points"]] == [
        ("sheets(postcards=0)", "compatible"), ("sheets(postcards=1)", "contradicts"),
    ]
    substantive = json.loads((out / "repair-memory.json").read_text())["sheets"]
    checked = repair.recall(substantive, final_basis, json.loads(GUARDED))["learning_check"]
    assert all(row["representation"]["attestation"]["contract_digest"] == final_basis for row in checked["checks"])


@pytest.mark.parametrize("render", ["record", "compact", "plain"])
def test_current_and_remaining_postcard_behavior_reach_next_wire(tmp_path, monkeypatch, render):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    failed, clean = postcard_replay("clamp_failing"), postcard_replay("clamp")
    successor = CORRECT if render == "plain" else json.dumps({"expression": "(postcards + 16) // 17"})
    wire = FakeChat(INITIAL, WRONG, GUARDED, WRONG, GUARDED, successor)
    runner = Rounds(out, failed, failed, no_detective, clean)
    unit = json.loads(POSTCARD.read_text())

    result = line.execute_line(
        written(tmp_path, unit), out, WRITER, "local", 3, chat=wire, runner=runner, repair_render=render,
    )

    assert result["outcome"] == "done", result
    assert wire.calls == 6 and all(replay.left == 0 for replay in runner.replays.values())
    [epoch] = result["semantic_decisions"]
    assert epoch["decision"]["action"] == "repair"
    evidence = epoch["decision"]["evidence"]
    assert evidence["gained"] == ["sheets(0)"]
    assert evidence["obligations"] == ["sheets(1)"]
    entry = json.loads((out / "round_02/entry.json").read_text())
    assert entry["action"]["semantic_action"] == "repair"
    first, _ = writer_request(out, 1)
    assert "revision_evidence" not in first.get("repair", first)
    request, prompt = writer_request(out, 2)
    shown = request.get("repair", request)["revision_evidence"]
    if render == "plain":
        assert "repair" not in request and prompt
        assert shown["instruction"] not in prompt
    assert "under 'current'" in shown["instruction"] and "under 'remaining'" in shown["instruction"]
    [change] = shown["changes"]
    [remaining] = shown["remaining"]
    assert "entire open cell" in shown["instruction"]
    assert change["call"] == "sheets(0)"
    assert change["earlier"]["observed"] == {"raises": "ZeroDivisionError"}
    assert change["earlier"]["verdict"] == "contradicts:relation:returns"
    assert change["current"]["observed"] == {"returns": "0"}
    assert change["current"]["verdict"] == "entailed"
    assert remaining["call"] == "sheets(1)"
    assert remaining["observed"] == {"returns": "17"}
    assert remaining["verdict"] == "contradicts:relation:minimal"
    assert "candidate_key" not in json.dumps(shown)
    assert all(row["clause"] for row in (change["earlier"], change["current"], remaining))
    memory = json.loads((out / "repair-memory.json").read_text())["sheets"]
    full = repair.recall(memory, memory["basis"], json.loads(GUARDED))["revision_evidence"]
    assert full["basis"] == contract.contract_digest(unit)
    if render == "compact":
        record = repair.recall(memory, memory["basis"], json.loads(GUARDED))
        brief = writer_repair.project(record, {"result": "expr"})
        assert brief["revision_evidence"] == shown
        mismatched = {**brief, "revision_evidence": {**shown, "current_round": "not-the-measured-round"}}
        omitted = {key: value for key, value in brief.items() if key != "revision_evidence"}
        for altered in (mismatched, omitted):
            payload = contract.call_payload(unit, "sheets", contract.MODELS[WRITER], "ollama", record,
                                            writer_brief=altered)["payload"]
            assert "revision_evidence" not in json.loads(payload["messages"][0]["content"])["repair"]
    assert full["candidate_key"] == repair.candidate_key(json.loads(GUARDED))
    earlier = full["changes"][0]["before"]
    assert earlier["candidate_key"] == repair.candidate_key(json.loads(INITIAL))
    for origin in (earlier, full):
        snapshot = json.loads((Path(origin["round"]) / "contract.json").read_text())
        assert origin["source_digest"] == contract.contract_digest(snapshot)
    assert change["earlier_evidence"] == {key: earlier[key] for key in ("round", "rule")}
    assert shown["current_round"] == full["round"]
    checked = json.loads((out / "round_01/learning.json").read_text())["checks"]["sheets"]
    assert checked["checks"][0]["judgment"] == full["changes"][0]["after"]["judgment"]
    [repeat] = jsonl(out / "round_02/calls.jsonl")
    assert repeat["fill"] == decisions.REPEATED
    assert "learning" not in repeat
    after_repeat, _ = writer_request(out, 3)
    assert "revision_evidence" not in json.dumps(after_repeat)
    if render != "plain":
        assert after_repeat["repair"]["previous_revision"] == shown


def test_semantic_repair_selects_writer_before_optional_inquiry(tmp_path, monkeypatch):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    failed, clean = postcard_replay("clamp_failing"), postcard_replay("clamp")
    investigated = []

    def limited_inquiry(_unit, _name, _repair, folder, *_args, **_kwargs):
        investigated.append(Path(folder).name)
        assert investigated == ["inquiry_01"]
        folder.mkdir()
        return {"status": "unresolved", "residuals": [{"code": "inquiry:withheld"}]}

    monkeypatch.setattr(inquiry, "investigate", limited_inquiry)
    response_to = FakeChat(INITIAL, WRONG, GUARDED, WRONG, CORRECT)

    def chat(*args, **kwargs):
        if response_to.calls == 4:
            context = json.loads(args[1]["messages"][0]["content"])
            assert context["repair"]["instruction"] == (
                "Preserve the checked behavior at the corrected call. Repair the remaining "
                "contradiction in the open cells under the confirmed contract."
            )
            assert context["repair"]["revision_evidence"]["remaining"][0]["call"] == "sheets(1)"
        return response_to(*args, **kwargs)

    result = line.execute_line(
        written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", 2,
        chat=chat, runner=Rounds(out, failed, failed, clean), inquiry_budget=1,
    )

    assert result["outcome"] == "done", result
    assert response_to.calls == 5
    assert investigated == ["inquiry_01"]
    assert not (out / "inquiry_02").exists()


@pytest.mark.parametrize("earlier", ["unavailable", "restored", "changed_basis", "changed_type"])
def test_unused_point_cannot_supply_a_revision(tmp_path, monkeypatch, earlier):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    source = written(tmp_path, json.loads(POSTCARD.read_text()))
    out = tmp_path / "run"
    failed, clean = postcard_replay("clamp_failing"), postcard_replay("clamp")
    if earlier == "restored":
        archive = tmp_path / "prior"
        archived = line.execute_line(source, archive, WRITER, "local", 1, chat=FakeChat(INITIAL, WRONG, CORRECT),
                                     runner=Rounds(archive, failed, clean))
        assert archived["outcome"] == "done"
        wire = FakeChat(GUARDED, WRONG, CORRECT)
        runner = Rounds(out, failed, clean)
        memory = archive / "learning-memory.json"
        guarded_round = 0
    else:
        observe = learning.observe

        def unavailable(unit, name, reply, call):
            if repair.candidate_key(reply) == repair.candidate_key(json.loads(GUARDED)) and call == "sheets(postcards=0)":
                return {"status": "unresolved", "code": "inquiry:runtime_unavailable"}
            return observe(unit, name, reply, call)

        if earlier == "unavailable":
            monkeypatch.setattr(learning, "observe", unavailable)
        else:
            play = contract.play

            def changed_receipt(*args, **kwargs):
                result = play(*args, **kwargs)
                checked = result["learning"]["checks"].get("sheets", {})
                if checked.get("candidate_key") == repair.candidate_key(json.loads(GUARDED)):
                    [row] = checked["checks"]
                    if earlier == "changed_basis":
                        row["representation"]["attestation"]["contract_digest"] = "different-basis"
                    else:
                        call = "sheets(postcards=False)"
                        row["call"] = row["record"]["call"] = checked["applicable_rules"][0]["call"] = call
                return result

            monkeypatch.setattr(contract, "play", changed_receipt)
        wire = FakeChat(INITIAL, WRONG, GUARDED, WRONG, CORRECT)
        runner = Rounds(out, failed, failed, clean)
        memory = None
        guarded_round = 1

    result = line.execute_line(
        source, out, WRITER, "local", 2, chat=wire, runner=runner, learning_memory_file=memory,
    )

    assert result["outcome"] == "done", result
    assert "semantic_decisions" not in result
    checked = json.loads((out / f"round_{guarded_round:02d}/learning.json").read_text())["checks"]["sheets"]
    assert checked["status"] == ("unresolved" if earlier == "unavailable" else "compatible")
    request, _ = writer_request(out, guarded_round + 1)
    assert "revision_evidence" not in request["repair"]
    assert request["repair"]["witnesses"][0]["verdict"] == "contradicts:relation:minimal"


@pytest.mark.parametrize("regresses", [False, True])
def test_expression_bridge_can_replace_guard_after_both_points_are_known(tmp_path, monkeypatch, regresses):
    checked_admission(monkeypatch)
    monkeypatch.setattr(junction, "run", no_junction_rules)
    out = tmp_path / "run"
    failed, clean = postcard_replay("clamp_failing"), postcard_replay("clamp")
    wire = FakeChat(
        json.dumps({"expression": "17 // postcards"}), WRONG,
        json.dumps({"expression": "0 if postcards == 0 else 17 // postcards"}), WRONG,
        json.dumps({"expression": "(postcards + 16) // 17 if postcards else 1 // postcards"}
                   if regresses else {"expression": "(postcards + 16) // 17"}),
        *([CORRECT] if regresses else []),
    )

    result = line.execute_line(
        written(tmp_path, json.loads(POSTCARD.read_text())), out, WRITER, "local", 2,
        chat=wire, runner=Rounds(out, failed, failed, clean), source_expressions=True,
    )

    assert result["outcome"] == "done", result
    assert wire.calls == (6 if regresses else 5)
    call, *fallback = jsonl(out / "round_02/calls.jsonl")
    request = json.loads(call["request"]["messages"][0]["content"])
    assert request["reply"]["scaffold"] == "def sheets(postcards):\n    return __inquiry_slot_0__"
    assert request["repair"]["revision_evidence"]["changes"][0]["call"] == "sheets(0)"
    assert call["request"]["format"]["required"] == ["expression"]
    points = call["write_budget"]["checked_repair_points"]
    assert points["preserve"] == ["sheets(0)"] and points["remaining"] == ["sheets(1)"]
    assert points["repair_space_sigma"] is None
    observed = {row["call"]: row["verdict"] for row in call["source_expression"]["witnesses"]}
    assert observed["sheets(1)"] == "entailed"
    if regresses:
        assert call["source_expression"]["standing"] == "fresh_contradiction"
        assert observed["sheets(0)"].startswith("contradicts:")
    else:
        assert call["source_expression"]["standing"] == "witnesses_checked"
        assert observed["sheets(0)"] == "entailed"
    checked = fallback[0] if regresses else call
    assert [(row["call"], row["status"]) for row in checked["learning"]["checks"]] == [
        ("sheets(postcards=0)", "compatible"),
        ("sheets(postcards=1)", "compatible"),
    ]


@pytest.mark.parametrize("restored", [False, True])
def test_legacy_repair_can_carry_a_malformed_optional_revision(restored):
    unit = json.loads(POSTCARD.read_text())
    basis = contract.contract_digest(unit)
    record = {
        "basis": basis,
        "judgment": "code_wrong",
        "ending": "audit:fix_failing_test",
        "restored": restored,
        "revision_evidence": {
            "basis": basis, "function": "sheets", "round": "round_00", "changes": [None], "remaining": [None],
        },
    }
    brief = writer_repair.project(record, {"result": "expr"})
    for projection in (None, brief):
        request = contract.call_payload(unit, "sheets", contract.MODELS[WRITER], "ollama", record, writer_brief=projection)
        context = json.loads(request["payload"]["messages"][0]["content"])
        assert context["repair"]["ending"] == record["ending"]
        assert "revision_evidence" not in context["repair"]
