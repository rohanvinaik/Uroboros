"""Only actual, localized inquiry observations acquire scoped transfer warrants."""

import copy
import json

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate_line import whole_body
from tests.test_loop import WRITER, reissued_clamp
from uroboros.harness import (
    inquiry,
    inquiry_schema,
    learning,
    learning_inquiry,
    premises,
)


def investigate(tmp_path, source, operation="execute"):
    unit = whole_body()
    answer = {"operation": operation, "source": source, "claim": "This solves everything.", "revision_of": None}
    if operation == "execute":
        frame = inquiry_schema.frame(unit, "clamp")
        assert frame["status"] == "ready"
        del answer["source"]
        answer.update(definition=frame["prefix"] + source, call="clamp(0, 1, 3)")
    result = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER,
                                 chat=FakeChat(json.dumps({"answer": answer})), budget=1)
    return unit, result


def test_a_real_return_becomes_a_point_constraint_without_adopting_the_claim(tmp_path):
    unit, transcript = investigate(tmp_path, "return value")
    original = copy.deepcopy(transcript)
    result = learning_inquiry.harvest(learning.empty(), unit, "clamp", transcript)
    assert result["events"][0]["status"] == "retained"
    assert len(result["memory"]["rules"]) == 1
    calls = learning.points(result["memory"], unit, "clamp")
    assert len(calls) == 1
    checked, judgments = premises.decide_records(unit, "clamp", [{"id": "probe", "call": calls[0], "observed": {"returns": "0"}}])
    assert checked == "checked"
    assert judgments["probe"]["verdict"].startswith("contradicts:")
    assert "This solves everything." not in json.dumps(result["memory"])
    assert transcript == original


def test_an_earlier_assertion_failure_is_not_claimed_as_the_targets_exception(tmp_path):
    unit = reissued_clamp()
    source = "def clamp(x, lo, hi):\n    return x\nassert False\nresult = clamp(0, 1, 3)"
    observation = inquiry._execute(source)
    assert observation["status"] == "raised"
    assert observation["exception"]["type"] == "AssertionError"
    transcript = inquiry.investigate(unit, "clamp", {}, tmp_path, WRITER, budget=0)
    transcript["knowledge"]["facts"].append({
        "standing": "observed", "basis": transcript["basis"], "scope": transcript["scope"],
        "runtime": transcript["runtime"], "operation": "execute", "source": source,
        "experiment": inquiry._experiment_key(transcript["scope"], "execute", source),
        "observation": observation, "assumption_refs": [],
        "provenance": {"kind": "actual-runtime-test", "index": 0},
    })
    result = learning_inquiry.harvest(learning.empty(), unit, "clamp", transcript)
    assert result["memory"] == learning.empty()
    assert result["events"][0]["code"] == "learning:inquiry_unlocated_failure"


def test_language_equality_fact_does_not_become_project_intent(tmp_path):
    unit, transcript = investigate(tmp_path, "True == 1", "evaluate")
    assert transcript["knowledge"]["facts"][0]["observation"]["value"] == {"type": "bool", "value": True}
    result = learning_inquiry.harvest(learning.empty(), unit, "clamp", transcript)
    assert result["memory"] == learning.empty()
    assert result["events"][0]["code"] == "learning:inquiry_not_target_call"


def test_changed_intent_and_malformed_transcripts_do_not_import_observations(tmp_path):
    unit, transcript = investigate(tmp_path, "return value")
    changed = copy.deepcopy(unit)
    changed["doc"] += " Changed."
    result = learning_inquiry.harvest(learning.empty(), changed, "clamp", transcript)
    assert result["events"][0]["code"] == "learning:inquiry_basis_changed"
    assert learning_inquiry.harvest(learning.empty(), unit, "clamp", None)["memory"] == learning.empty()
    del transcript["knowledge"]["facts"][0]["observation"]
    result = learning_inquiry.harvest(learning.empty(), unit, "clamp", transcript)
    assert result["events"][0]["code"] == "inquiry:memory_invalid"
