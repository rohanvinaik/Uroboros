"""Answer-withheld module runs: only inference is scripted, never the grade."""

import copy
import json
from pathlib import Path

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry_slots import expression_unit
from uroboros.harness import contract, inquiry, inquiry_candidate, inquiry_definition, inquiry_slots, learning, line, premises, teaching


RUN = (Path(__file__).parents[1] / "experiments/corpus-20261128-full-v3-d0973f5/runs/"
       "19-wave1-06-transfer-sham-donor/raw/run")
MODEL = "qwen3.5-4b"


def _read(path):
    return json.loads(path.read_text())


def _dump(path, value):
    path.write_text(json.dumps(value))
    return path


@pytest.fixture(scope="module")
def recorded():
    unit = _read(RUN / "contract.json")
    report = _read(RUN / "project/attempt_00/inquiry_01/inquiry.json")
    return unit, report


def _assert_checked_admission(out, result, name):
    assert result == _read(out / "line.json")
    assert result["outcome"] == "done", result
    play = Path(result["played"])
    assert _read(play / "play.json")["done"]
    assert _read(play / "admission.json") == result["admission"]
    snapshot = _read(play / "contract.json")
    admitted = result["admission"]
    assert admitted["bar"] == "pass" and admitted["outcome"] == "checked"
    assert admitted["contract_digest"] == contract.contract_digest(snapshot)
    assert name in admitted["premises"]


@pytest.mark.parametrize("implementation", ["recorded", "one_point"])
def test_recorded_execute_proposes_into_the_real_line_with_later_replies_withheld(recorded, tmp_path, implementation):
    unit, archived = recorded
    [original_fact] = archived["knowledge"]["facts"]
    name = "double_plus_one"
    [prior] = archived["repair"]["rejected"]
    selected = archived["episodes"][0]["selection"]["value"]
    if implementation == "one_point":
        selected = {**selected, "definition": "def double_plus_one(units: int):\n    return 1"}
    chat = FakeChat(json.dumps(prior), json.dumps({"decision": "code_wrong"}), json.dumps({"answer": selected}))
    out = tmp_path / "line"
    result = line.execute_line(_dump(tmp_path / "contract.json", unit), out, MODEL, "local", 1,
                               chat=chat, inquiry_budget=1)
    assert chat.calls == 3
    report = _read(out / "inquiry_01/inquiry.json")
    candidate = _read(out / "inquiry_01/candidate.json")
    [episode] = report["episodes"]
    [fact] = report["knowledge"]["facts"]
    assert episode["selection"]["value"] == selected
    assert fact["observation"] == original_fact["observation"] == {"status": "returned", "value": {"type": "int", "value": "1"}}
    assert candidate["status"] == "proposed" and candidate["disposition"] == "proposed_for_play"
    provenance = candidate["provenance"]
    assert provenance["standing"] == "proposed"
    assert provenance["definition"] == selected["definition"] and provenance["call"] == selected["call"]
    assert provenance["source"] == fact["source"] and provenance["observation"] == fact["observation"]
    assert provenance["representation"] == fact["representation"] and provenance["origin"] == fact["provenance"]
    assert candidate["learning"]["status"] == "compatible"
    assert candidate["learning"]["checks"][0]["judgment"]["verdict"] == "entailed"
    checked = inquiry_slots.extract(unit, name, selected["definition"])
    assert checked["reply"] == candidate["reply"] and contract.fill(unit, name, candidate["reply"]) == ("filled", candidate["contract"])
    entry = _read(out / "round_01/entry.json")
    assert entry["contract"]["value"] == candidate["contract"]
    assert not (out / "round_01/calls.jsonl").exists()
    if implementation == "recorded":
        assert fact["source"] == original_fact["source"]
        assert _read(out / "round_01/play.json")["done"]
        _assert_checked_admission(out, result, name)
    else:
        assert result["outcome"] == "escalated"
        assert result["escalated"][0]["handback"]["ending"] == "audit:fix_failing_test"
        assert not (out / "round_01/admission.json").exists()


@pytest.mark.parametrize("damage", ["origin", "stale", "selection", "representation", "observation", "missing_episode"])
def test_archived_envelope_requires_the_linked_origin_and_exact_attestation(recorded, damage):
    unit, archived = recorded
    name = "double_plus_one"
    intact = inquiry_candidate.select(unit, name, archived)
    assert intact["status"] == "proposed", intact
    damaged = copy.deepcopy(archived)
    [fact] = damaged["knowledge"]["facts"]
    if damage == "origin":
        fact["provenance"]["transcript"] = "/foreign/inquiry.json"
    elif damage == "stale":
        unit = copy.deepcopy(unit)
        unit["doc"] += " A different contract basis."
    elif damage == "selection":
        damaged["episodes"][0]["selection"]["value"]["call"] = f"{name}(3)"
    elif damage == "representation":
        fact["representation"]["attestation"]["rendered_sha256"] = "0" * 64
    elif damage == "observation":
        fact["observation"]["value"] = {"type": "bool", "value": True}
    else:
        damaged["episodes"].clear()
    selected = inquiry_candidate.select(unit, name, damaged)
    assert selected["status"] == "unavailable" and selected["contract"] is None


def test_the_harness_does_not_remove_model_supplied_top_level_statements(recorded, tmp_path):
    unit, archived = recorded
    first, appended = [row["selection"]["value"] for row in archived["episodes"]]
    report = inquiry.investigate(unit, "double_plus_one", {}, tmp_path, MODEL, budget=1,
                                 chat=FakeChat(json.dumps({"answer": appended})))
    assert report["episodes"][0]["observation"] == {"status": "refused", "code": "inquiry_schema:definition_shape"}
    assert report["knowledge"]["facts"] == []
    assert inquiry_candidate.select(unit, "double_plus_one", report)["status"] == "unavailable"
    assert first["definition"] != appended["definition"]


def _integer_unit(expression="cargo * 4 - 7", clause="Charge four per cargo unit, less seven."):
    unit = expression_unit("def f(cargo: int) -> int:\n    pass")
    node = unit["body"][0]
    node.update(domain="11 <= cargo <= 13", premises={
        "status": "proposed", "inputs": {"cargo": "int"}, "rules": [],
        "authored": {"kind": "person", "call": "typed-fixture-author", "model": None},
        "relations": [{"id": "fee", "when": [], "holds": f"result == {expression}", "clause": clause}],
    })
    node["doc"]["prose"] = f"For an integer cargo count from 11 to 13 inclusive: {clause}"
    status, unit = premises.confirm(unit, "f", "fixture reviewer", {"kind": "person", "call": "typed-fixture-review", "model": None})
    assert status == "confirmed"
    status, source = teaching.intent_tests(unit, "f")
    assert status == "ok"
    unit["body"][0]["intent_test"]["source"] = source
    unit["detective"] = ["regime", "audit"]
    assert contract.contract_verdict(unit) == "ok"
    return unit


def _reply(unit, expression):
    rendered = inquiry_slots.render(unit, "f", {"value": expression})
    assert rendered["status"] == "rendered"
    return rendered["reply"]


@pytest.mark.parametrize("expression,clause,expected", [
    ("cargo * 4 - 7", "Charge four per cargo unit, less seven.", "41"),
    ("(cargo + 3) // 4 * 4 - cargo", "Count the unused spaces in groups of four.", "0"),
], ids=["linear", "floor_division"])
def test_bounded_integer_offer_uses_a_rechecked_retained_point_and_real_module_route(tmp_path, expression, clause, expected):
    unit = _integer_unit(expression, clause)
    rejected = _reply(unit, "cargo - 7")
    # Measure a lawful point on the original wrong source. Its contradiction is
    # retained through the ordinary ledger; the next source is freshly rechecked.
    original = learning.observe(unit, "f", _reply(unit, "cargo * 4 + 7"), "f(12)")
    assert original["status"] == "observed"
    retained = learning.retain(learning.empty(), unit, "f", original["record"], origin={
        "kind": "fixture_observation", "representation": original["representation"],
        "source": original["representation"]["rendered_source"],
    })
    assert retained["status"] == "retained" and retained["judgment"]["verdict"] == "contradicts:relation:fee"
    ledger = retained["memory"]
    [rule] = ledger["rules"]
    # Without repair witnesses the offer must pick and reobserve the ledger point.
    repair = {"basis": contract.contract_digest(unit), "judgment": "code_wrong", "rejected": [rejected]}
    direct = inquiry_definition.offer(unit, "f", repair, learning_memory=ledger)
    assert direct["status"] == "offered"
    assert direct["point_origin"] == {"kind": "retained_point", "rule": rule["id"]}
    assert direct["previous"]["record"]["call"] == direct["proposed"]["record"]["call"] == "f(cargo=12)"
    memory = _dump(tmp_path / "learning.json", ledger)
    choice = {"operation": "try_definition", "relation": "fee", "claim": "Try the confirmed expression.", "revision_of": None}
    chat = FakeChat(json.dumps(rejected), json.dumps({"answer": choice}))
    out = tmp_path / "line"
    result = line.execute_line(_dump(tmp_path / "contract.json", unit), out, MODEL, "local", 1,
                               chat=chat, inquiry_budget=2, learning_memory_file=memory)
    assert chat.calls == 2
    report = _read(out / "inquiry_01/inquiry.json")
    assert report["status"] == "construction_proposed" and len(report["episodes"]) == 1
    offered = report["definition_offer"]
    assert offered["holes"] == direct["holes"] == {"value": expression}
    assert offered["previous"]["judgment"]["verdict"] == "contradicts:relation:fee"
    call = offered["previous"]["record"]["call"]
    assert call in {"f(12)", "f(cargo=12)"} and offered["proposed"]["record"]["call"] == call
    assert offered["previous"]["record"]["observed"] == {"returns": "5"}
    assert offered["proposed"]["record"]["observed"] == {"returns": expected}
    assert offered["proposed"]["judgment"]["verdict"] == "entailed"
    assert offered["proposed"]["observation"]["value"] == {"type": "int", "value": expected}
    assert offered["restatement"] == unit["body"][0]["premises"]["confirmation"]["restatement"]
    candidate = _read(out / "inquiry_01/candidate.json")
    assert candidate["reply"] == _reply(unit, expression)
    assert candidate["disposition"] == "proposed_for_play" and candidate["provenance"]["standing"] == "proposed"
    assert not (out / "round_01/calls.jsonl").exists()
    assert _read(out / "round_01/play.json")["done"]
    _assert_checked_admission(out, result, "f")


def test_retained_point_cannot_replace_domain_or_reobservation():
    unit = _integer_unit()
    rejected = _reply(unit, "cargo * 4 - 8")
    repair = {"basis": contract.contract_digest(unit), "judgment": "code_wrong", "rejected": [rejected],
              "witnesses": [{"call": "f(True)"}, {"call": "f(10)"}, {"call": "other(12)"}]}
    offer = inquiry_definition.offer(unit, "f", repair)
    assert offer["status"] == "offered" and offer["point_origin"]["kind"] == "teaching_point"
    observed_call = offer["previous"]["record"]["call"]
    assert observed_call in {"f(11)", "f(12)", "f(13)"}
    assert offer["previous"]["judgment"]["verdict"] == "contradicts:relation:fee"


def test_agreement_on_the_bounded_points_is_not_a_distinguishing_witness():
    unit = _integer_unit()
    repair = {"basis": contract.contract_digest(unit), "judgment": "code_wrong",
              "rejected": [_reply(unit, "4 * cargo - 7")]}
    assert inquiry_definition.offer(unit, "f", repair)["code"] == "inquiry_definition:failure_unobserved"


def test_mapped_transfer_point_is_input_only_and_rejudged_against_destination():
    unit = _integer_unit()
    origin = learning.observe(unit, "f", _reply(unit, "cargo"), "f(13)")
    assert origin["status"] == "observed"
    retained = learning.retain(learning.empty(), unit, "f", origin["record"], origin={
        "kind": "fixture_observation", "representation": origin["representation"],
        "source": origin["representation"]["rendered_source"],
    })
    [rule] = retained["memory"]["rules"]
    repair = {"basis": contract.contract_digest(unit), "judgment": "code_wrong",
              "rejected": [_reply(unit, "False")]}
    offer = inquiry_definition.offer(unit, "f", repair, learning_memory=retained["memory"])
    assert offer["point_origin"] == {"kind": "retained_point", "rule": rule["id"]}
    assert offer["previous"]["record"]["call"] == offer["proposed"]["record"]["call"] == "f(cargo=13)"
    assert offer["previous"]["observation"]["value"] == {"type": "bool", "value": False}
    assert offer["previous"]["judgment"]["verdict"] == "contradicts:relation:fee"
    assert offer["proposed"]["observation"]["value"] == {"type": "int", "value": "45"}
