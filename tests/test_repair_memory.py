"""Repair history preserves the evidence a repetition otherwise erases.

The pure memory owns no verdict: these obligations require exact candidate and basis
scoping, distinguish missing observations from measured outcomes, and check isolation
across the line's mutable records and serialized round artifacts.
"""

import copy
import json

import pytest

from uroboros.harness import repair
from uroboros.harness.decisions import REPEATED


def candidate(value=0, choice="first"):
    return {"holes": {"result": {"_type": "Constant", "value": value}}, "choices": {"position": choice}}


def diagnosis():
    return {
        "judgment": "code_wrong",
        "ending": "intent:contradicts",
        "decision": {"verb": "converge", "code": "done"},
        "observations": {"failing_tests": ["tests/test_unit.py::test_result"]},
        "witnesses": [{"call": "f(1)", "observed": {"returns": "0"}, "expected": "1", "clause": "Return its input."}],
        "prior_code": "def f(x):\n    return 0",
    }


def test_a_repeat_keeps_the_original_diagnosis_and_its_witness():
    original = diagnosis()
    memory = repair.remember(None, "basis-a", candidate(), original)
    repeated = {"ending": REPEATED, "observations": {}, "prior_code": None}
    memory = repair.remember(memory, "basis-a", candidate(), repeated)
    assert repair.recall(memory, "basis-a", candidate()) == original
    assert repeated == {"ending": REPEATED, "observations": {}, "prior_code": None}


def test_a_repeat_without_earlier_measurement_has_no_diagnosis_to_recover():
    memory = repair.remember({}, "basis-a", candidate(), {"ending": REPEATED})
    assert repair.recall(memory, "basis-a", candidate()) is None


def test_another_complete_assignment_does_not_inherit_the_observed_outcome():
    memory = repair.remember(None, "basis-a", candidate(), diagnosis())
    assert repair.recall(memory, "basis-a", candidate(value=1)) is None
    assert repair.recall(memory, "basis-a", candidate(choice="last")) is None
    assert repair.recall(memory, "basis-a", {"holes": candidate()["holes"]}) is None


def test_object_key_order_does_not_change_candidate_identity():
    memory = repair.remember({}, "basis-a", candidate(), diagnosis())
    reordered = {"choices": {"position": "first"}, "holes": {"result": {"value": 0, "_type": "Constant"}}}
    assert repair.recall(memory, "basis-a", reordered) == diagnosis()


def test_json_type_and_list_order_are_part_of_the_complete_assignment():
    memory = repair.remember(None, "basis-a", candidate(value=True), diagnosis())
    assert repair.recall(memory, "basis-a", candidate(value=1)) is None
    assert repair.recall(memory, "basis-a", candidate(value=1.0)) is None
    memory = repair.remember(memory, "basis-a", {"holes": {"body": ["first", "last"]}}, diagnosis())
    assert repair.recall(memory, "basis-a", {"holes": {"body": ["last", "first"]}}) is None


def test_changing_basis_removes_old_observations_even_when_the_reply_repeats():
    old = repair.remember(None, "old-contract-and-dependencies", candidate(), diagnosis())
    assert repair.recall(old, "new-contract-and-dependencies", candidate()) is None
    new = repair.remember(old, "new-contract-and-dependencies", candidate(), {"ending": REPEATED})
    assert repair.recall(new, "new-contract-and-dependencies", candidate()) is None
    assert repair.recall(old, "old-contract-and-dependencies", candidate()) == diagnosis()


def test_a_new_basis_retains_only_observations_made_under_that_basis():
    old = repair.remember(None, "basis-a", candidate(0), diagnosis())
    new_record = {"ending": "bad_reply:scope:missing", "observations": {}}
    new = repair.remember(old, "basis-b", candidate(1), new_record)
    assert repair.recall(new, "basis-b", candidate(0)) is None
    assert repair.recall(new, "basis-b", candidate(1)) == new_record


@pytest.mark.parametrize("fields", [{}, {"observations": {}}, {"observations": {"availability": "unavailable"}}, {"observations": {"failing_tests": []}}])
def test_missing_and_unavailable_observations_are_preserved_without_an_inferred_verdict(fields):
    record = {"ending": "intent:cannot_tell", **fields}
    memory = repair.remember(None, "basis-a", candidate(), record)
    memory = repair.remember(memory, "basis-a", candidate(), {"ending": REPEATED})
    assert repair.recall(memory, "basis-a", candidate()) == record


def test_later_substantive_evidence_replaces_only_that_candidates_diagnosis():
    memory = repair.remember(None, "basis-a", candidate(0), diagnosis())
    second_candidate = {"ending": "bad_reply:result_type:result", "observations": {}}
    memory = repair.remember(memory, "basis-a", candidate(1), second_candidate)
    latest = {"ending": "audit:fix_failing_test", "observations": {"failing_tests": ["tests/test_unit.py::test_other"]}}
    memory = repair.remember(memory, "basis-a", candidate(0), latest)
    assert repair.recall(memory, "basis-a", candidate(0)) == latest
    assert repair.recall(memory, "basis-a", candidate(1)) == second_candidate


def test_candidate_and_evidence_inputs_do_not_alias_the_memory():
    reply, record = candidate(), diagnosis()
    memory = repair.remember(None, "basis-a", reply, record)
    reply["holes"]["result"]["value"] = 9
    record["observations"]["failing_tests"].clear()
    record["witnesses"][0]["expected"] = "9"
    assert repair.recall(memory, "basis-a", candidate()) == diagnosis()
    assert repair.recall(memory, "basis-a", reply) is None


def test_returned_records_and_successive_memories_are_independent_copies():
    first = repair.remember(None, "basis-a", candidate(), diagnosis())
    second = repair.remember(first, "basis-a", candidate(), {"ending": REPEATED})
    returned = repair.recall(second, "basis-a", candidate())
    assert returned is not None
    witnesses = returned["witnesses"]
    assert isinstance(witnesses, list)
    witnesses.clear()
    observations = next(iter(first["records"].values()))["observations"]
    assert isinstance(observations, dict)
    failing_tests = observations["failing_tests"]
    assert isinstance(failing_tests, list)
    failing_tests.clear()
    assert repair.recall(second, "basis-a", candidate()) == diagnosis()


def test_memory_survives_round_artifact_serialization():
    memory = repair.remember(None, "basis-a", candidate(value="é"), diagnosis())
    restored = json.loads(json.dumps(memory))
    assert repair.recall(restored, "basis-a", candidate(value="é")) == diagnosis()


@pytest.mark.parametrize("basis", [None, "", 1, False])
def test_an_absent_basis_cannot_authorize_reusing_evidence(basis):
    with pytest.raises(ValueError, match="^repair_basis_invalid$"):
        repair.remember(None, basis, candidate(), diagnosis())
    with pytest.raises(ValueError, match="^repair_basis_invalid$"):
        repair.recall(None, basis, candidate())


@pytest.mark.parametrize("reply", [{"holes": {1: "x"}}, {"holes": {"result": (1, 2)}}, {"holes": {"result": float("nan")}}, {"holes": {"result": float("inf")}}])
def test_non_json_candidates_are_refused_instead_of_coerced_to_another_candidate(reply):
    with pytest.raises(ValueError, match="^repair_candidate_invalid$"):
        repair.remember(None, "basis-a", reply, diagnosis())


@pytest.mark.parametrize("record", [None, {}, {"ending": None}, {"ending": ""}])
def test_a_record_without_its_typed_ending_is_refused(record):
    with pytest.raises(ValueError, match="^repair_record_invalid$"):
        repair.remember(None, "basis-a", candidate(), record)


@pytest.mark.parametrize("records", [None, {"not-json": {"ending": "intent:contradicts"}}, {"{}": {"ending": REPEATED}}, {"{}": {"ending": None}}])
def test_corrupt_same_basis_memory_is_not_reported_as_no_diagnosis(records):
    memory = {"format": repair.FORMAT, "basis": "basis-a", "records": records}
    before = copy.deepcopy(memory)
    with pytest.raises(ValueError, match="^repair_memory_invalid$"):
        repair.recall(memory, "basis-a", candidate())
    assert memory == before


def test_initial_memory_has_no_record():
    assert repair.recall(None, "basis-a", candidate()) is None
    assert repair.recall({}, "basis-a", candidate()) is None


def test_public_identity_preserves_typed_scalars_without_predicate_projection():
    values = [None, False, 0, 0.0, -0.0, True, 1, 1.0, "1", [], {}, {"bool": True}]
    keys = [repair.candidate_key({"cell": value}) for value in values]
    assert len(set(keys)) == len(values)
    assert repair.candidate_key({"a": 1, "b": [True, 2.0]}) == repair.candidate_key({"b": [True, 2.0], "a": 1})
    assert repair.candidate_key({"body": [1, 2]}) != repair.candidate_key({"body": [2, 1]})


def test_public_identity_is_the_key_persisted_by_memory():
    memory = repair.remember(None, "basis-a", candidate(True), diagnosis())
    assert list(memory["records"]) == [repair.candidate_key(candidate(True))]
    assert repair.candidate_key(candidate(1)) not in memory["records"]


def test_diagnoses_survive_serialization_between_alternating_candidates_and_repeats():
    first = diagnosis()
    second = {"ending": "intent:cannot_tell", "observations": {"availability": "unavailable"}}
    memory = None
    for value, record in [(True, first), (1, second), (True, {"ending": REPEATED}), (1, {"ending": REPEATED})]:
        memory = json.loads(json.dumps(repair.remember(memory, "basis-a", candidate(value), record)))
    assert repair.recall(memory, "basis-a", candidate(True)) == first
    assert repair.recall(memory, "basis-a", candidate(1)) == second
    assert repair.recall(memory, "basis-a", candidate(1.0)) is None
    changed = json.loads(json.dumps(repair.remember(memory, "basis-b", candidate(True), {"ending": REPEATED})))
    assert changed == {"format": repair.FORMAT, "basis": "basis-b", "records": {}}
    assert repair.recall(changed, "basis-b", candidate(1)) is None


@pytest.mark.parametrize("evidence", [{"value": (1, 2)}, {"value": float("nan")}, {"value": float("-inf")}, {1: "non-string key"}, {"value": object()}])
def test_unpersistable_records_are_refused_without_changing_retained_evidence(evidence):
    memory = repair.remember(None, "basis-a", candidate(), diagnosis())
    before = copy.deepcopy(memory)
    with pytest.raises(ValueError, match="^repair_record_invalid$"):
        repair.remember(memory, "basis-a", candidate(), {"ending": "intent:cannot_tell", "observations": evidence})
    assert memory == before


def test_cycles_are_named_boundary_refusals_for_candidates_and_records():
    cyclic = []
    cyclic.append(cyclic)
    with pytest.raises(ValueError, match="^repair_candidate_invalid$"):
        repair.candidate_key(cyclic)
    with pytest.raises(ValueError, match="^repair_record_invalid$"):
        repair.remember(None, "basis-a", candidate(), {"ending": "intent:cannot_tell", "observations": cyclic})


def test_python_subclasses_are_not_a_second_json_value_language():
    class Number(int):
        pass

    class Text(str):
        pass

    for value in [Number(1), Text("value"), {Text("key"): 1}]:
        with pytest.raises(ValueError, match="^repair_candidate_invalid$"):
            repair.candidate_key(value)


@pytest.mark.parametrize("key", ['{"b":2,"a":1}', '{"a": 1}', '{"a":1,"a":2}'])
def test_persisted_candidate_keys_must_be_canonical_whole_json_assignments(key):
    memory = {"format": repair.FORMAT, "basis": "basis-a", "records": {key: diagnosis()}}
    with pytest.raises(ValueError, match="^repair_memory_invalid$"):
        repair.recall(memory, "basis-a", candidate())


def test_same_basis_memory_cannot_carry_unpersistable_evidence_for_another_candidate():
    memory = {
        "format": repair.FORMAT, "basis": "basis-a",
        "records": {repair.candidate_key(candidate(1)): {"ending": "intent:cannot_tell", "observations": {"value": (1, 2)}}},
    }
    with pytest.raises(ValueError, match="^repair_memory_invalid$"):
        repair.remember(memory, "basis-a", candidate(), diagnosis())
