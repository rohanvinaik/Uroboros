"""Policy obligations: retain raw identities; refuse stable configuration drift."""

import copy

import pytest
from environment_policy import VOLATILE_IDENTIFIERS, compare, fingerprint


@pytest.mark.parametrize("name", VOLATILE_IDENTIFIERS)
def test_only_enumerated_identifier_changes_are_excluded(name):
    before = fingerprint({name: "first", "PYTHONHASHSEED": "0"})
    after = fingerprint({name: "second", "PYTHONHASHSEED": "0"})
    assert before["raw_digest"] != after["raw_digest"]
    assert before["stable_digest"] == after["stable_digest"]
    assert compare(before, after) == {"status": "matched", "configuration_changed": [], "volatile_changed": [name]}


@pytest.mark.parametrize("name", ["PYTHONPATH", "OLLAMA_HOST", "CODEX_UNKNOWN_FLAG", "SANDBOX", "LANG"])
def test_configuration_and_unknown_names_are_not_waived(name):
    before = fingerprint({name: "first"})
    after = fingerprint({name: "second"})
    assert before["stable_digest"] != after["stable_digest"]
    assert compare(before, after)["configuration_changed"] == [name]
    assert compare(before, after)["status"] == "drifted"


def test_raw_inventory_is_hashed_and_input_is_unchanged():
    environment = {"TOKEN": "secret-never-print", "CODEX_TOOL_CALL_ID": "call-a"}
    before = copy.deepcopy(environment)
    result = fingerprint(environment)
    assert environment == before
    assert "secret-never-print" not in str(result)
    assert set(result["raw"]) == set(environment)
    assert set(result["stable"]) == {"TOKEN"}


def test_removal_is_drift_and_policy_change_is_not_silently_accepted():
    before = fingerprint({"PYTHONPATH": "source"})
    after = fingerprint({})
    assert compare(before, after)["configuration_changed"] == ["PYTHONPATH"]
    after["policy"] = "another-policy"
    assert compare(before, after) == {"status": "drifted", "code": "campaign:environment_policy_changed"}


@pytest.mark.parametrize("environment", [None, [], {1: "value"}, {"key": None}])
def test_unread_or_malformed_environment_is_not_an_empty_environment(environment):
    with pytest.raises(ValueError, match="campaign:environment_invalid"):
        fingerprint(environment)
