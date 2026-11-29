"""Exact executable prefixes must not borrow continuation from another judgment."""

import copy
import json

import pytest

from tests.test_semantic_receiver import RETURN_PROSE, RETURN_STARTER, _return_frame
from uroboros.harness import build, detective, receiver_semantic, semantic_questions


@pytest.mark.parametrize(("outcome", "expect", "continues"), [
    ({"raises": "ValueError"}, None, False),
    ({"raises": "ValueError"}, {"raises": "ValueError"}, True),
    ({"raises": "ValueError"}, {"return": False}, True),
    ({"return": True}, None, True),
    ({"return": True}, {"return": False}, True),
])
def test_prefix_execution_is_separate_from_subject_outcome(outcome, expect, continues):
    steps = [{"method": "setup"}, {"method": "read"}]
    if expect is not None:
        steps[0]["expect"] = expect
    execution = {"history": {"steps": steps}, "point": 1}
    keys = semantic_questions.execution_keys(execution["history"], 1)
    points = {
        keys[0]: [{"standing": "passed"}],
        keys[1]: [{"standing": "contradicted", "expected": {"return": 3}, "outcome": outcome}],
    }
    reached, blocked, unknown = semantic_questions._reachability(execution, keys, points)
    assert (keys[1] in reached) is continues
    assert not unknown
    if continues:
        assert blocked == []
    else:
        assert blocked[0]["key"] == keys[1]
        assert blocked[0]["reason"] == "raise_without_expectation"


def test_unknown_constructor_and_interrupted_handle_are_not_failed_expectations():
    execution = {"history": {"steps": [
        {"method": "view", "capture": "v"},
        {"action": "set_item", "handle": "v", "path": [0], "value": 1},
        {"method": "read"},
    ]}, "point": 2}
    keys = semantic_questions.execution_keys(execution["history"], 2)
    reached, blocked, unknown = semantic_questions._reachability(execution, keys, {
        keys[1]: [{"standing": "unavailable"}], keys[2]: [{"standing": "interrupted"}],
    })
    assert not reached
    assert [(row["key"], row["reason"]) for row in unknown] == [(keys[0], "unmatched_execution"), (keys[1], "unavailable")]
    assert [(row["key"], row["reason"]) for row in blocked] == [(keys[2], "interrupted")]


def test_stock_build_repairs_blocked_checked_prerequisite_before_observing(tmp_path, typed_receiver_reply):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    dest = tmp_path / "run"
    source = RETURN_STARTER.replace("self.requested = item == 'known'", "if item == 'known':\n            raise ValueError('not restored')")
    frame = {"module": None, "source": source, "starter": source, "semantic": _return_frame()}
    spec = {"path": "pool.py", "prose": RETURN_PROSE, "interface": frame}
    requests = []

    def writer(_endpoint, payload, _timeout, _api):
        requests.append(payload)
        assert len(requests) == 1
        assert not list(dest.glob("semantic_observations_*"))
        receipt = json.loads((dest / "baseline" / "semantic_remaining.json").read_text())
        assert receipt["plan"]["selected"] is None
        question = receipt["question"]
        assert question["action"] == "repair_prerequisite" and question["epoch"]["asked"] == []
        witness = question["evidence"]["witness"]
        assert witness["row"] == "history:0:1" and witness["expected"] == {"return": True}
        assert witness["outcome"] == {"raises": "ValueError"}
        prompt = payload["messages"][-1]["content"]
        assert 'blocked_question_prerequisite' in prompt and witness["key"] in prompt
        assert set(payload["format"]["properties"]["bodies"]["properties"]) == {"withdraw", "restore"}
        return typed_receiver_reply(
            "def restore(self, item):\n    if item != 'known' or item in self.free:\n        return False\n"
            "    self.free.add(item)\n    return True"
        )

    result = build.build(spec, dest, "qwen3.5-4b", chat=writer, interface_attempts=2)
    assert result["outcome"] == "checked_histories", result["residuals"]
    assert result["attempts"][0]["lost"] == []
    receipt = json.loads((dest / "baseline" / "semantic_remaining.json").read_text())
    prepared = json.loads((dest / "receiver_semantic.json").read_text())
    session = receiver_semantic.Session(prepared["seated"], prepared["family"], epoch=receipt["question"]["epoch"])
    foreign = copy.deepcopy(receipt["plan"])
    foreign["receiver_prerequisite"]["source"] = "f" * 64
    assert session.advance("question", plan=foreign)["code"] == "semantic_epoch:stale_receiver_question"
