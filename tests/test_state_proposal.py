"""Scripted local calls exercise independent state-history authoring without inference."""

import json

import pytest

from uroboros.harness import local_calls, state_proposal

PROSE = "The latch starts closed.\nPushing the lever opens it.\nThe indicator returns whether it is open."
METHODS = {"push": "(self)", "indicator": "(self) -> bool"}


def _proposal():
    return {
        "decision": "propose",
        "histories": [
            {
                "steps": [
                    {
                        "method": "indicator",
                        "args_json": "[]",
                        "kwargs_json": "{}",
                        "expectation": {"return_json": "false"},
                        "source_lines": [1, 3],
                    },
                    {
                        "method": "push",
                        "args_json": "[]",
                        "kwargs_json": "{}",
                        "expectation": {"unspecified": True},
                        "source_lines": [2],
                    },
                    {
                        "method": "indicator",
                        "args_json": "[]",
                        "kwargs_json": "{}",
                        "expectation": {"return_json": "true"},
                        "source_lines": [2, 3],
                    },
                ]
            }
        ],
    }


def _chat(*replies):
    it = iter(replies)

    def scripted(_endpoint, _payload, _timeout, _api):
        return json.dumps({"answer": next(it)}), {"scripted": True}

    return scripted


def _derive(*replies):
    return state_proposal.derive_from_prose(PROSE, METHODS, "qwen3.5-4b", _chat(*replies))


def test_independent_review_of_translated_prose_and_unknown_return():
    result = _derive(_proposal(), {"decision": "confirm", "reason": "Opening changes the indicator."})
    assert result["outcome"] == "ready", result.get("detail")
    assert [r["operation"] for r in result["calls"]] == ["state_history_propose", "state_history_review"]
    assert result["authority"]["author"] != result["authority"]["confirmer"]
    before, push, after = result["histories"][0]["steps"]
    assert before["expect"] == {"return": False} and after["expect"] == {"return": True}
    assert "expect" not in push
    assert push["source"] == {"kind": "proposed_from_prose", "clauses": [{"line": 2, "text": PROSE.splitlines()[1]}]}
    assert result["distinguishable_histories"] == [
        {"observer": "indicator", "first": {"history": 0, "step": 0}, "second": {"history": 0, "step": 2}}
    ]


@pytest.mark.parametrize("decision", ["dissent", "abstain"])
def test_dissent_suppresses_author_history(decision):
    result = _derive(_proposal(), {"decision": decision, "reason": "The outcome is unresolved."})
    assert result["code"] == "state_proposal:review_" + decision
    assert result["histories"] == [] and len(result["calls"]) == 2


def test_no_review_on_abstained_or_ill_typed_proposal():
    stopped = _derive({"decision": "abstain", "reason": "No warranted observation."})
    assert stopped["code"] == "state_proposal:author_abstained" and len(stopped["calls"]) == 1
    proposed = _proposal()
    proposed["histories"][0]["steps"][0]["args_json"] = '["extra"]'
    refused = _derive(proposed)
    assert refused["code"] == "state_contract:arguments" and len(refused["calls"]) == 1


def test_unattested_and_identical_calls_cannot_confirm(monkeypatch):
    ask = local_calls.ask

    def same(*args, **kwargs):
        called = ask(*args, **kwargs)
        called["identity"]["call"] = "one"
        return called

    monkeypatch.setattr(local_calls, "ask", same)
    result = _derive(_proposal(), {"decision": "confirm", "reason": "yes"})
    assert (result["code"], result["detail"]) == ("state_proposal:independence", "premises:not_independent")

    def absent(*args, **kwargs):
        called = ask(*args, **kwargs)
        called["identity"] = None
        return called

    monkeypatch.setattr(local_calls, "ask", absent)
    assert _derive(_proposal())["code"] == "state_proposal:identity"


def test_no_reauthoring_supplied_incompatible_examples():
    result = state_proposal.derive_from_prose("push() -> false\nindicator() -> True", METHODS, "qwen3.5-4b", _chat())
    assert result["code"] == "state_contract:syntax" and result["calls"] == []


def test_proposed_constructor_is_source_bound_and_reviewed():
    proposal = _proposal()
    proposal["histories"][0]["construct"] = {"args_json": "[false]", "kwargs_json": "{}", "source_lines": [1]}
    out = state_proposal.derive_from_prose(
        PROSE,
        {"__init__": "(self, initially_open: bool)", **METHODS},
        "qwen3.5-4b",
        _chat(proposal, {"decision": "confirm", "reason": "Starts closed."}),
    )
    assert out["outcome"] == "ready"
    history = out["histories"][0]
    assert history["construct"] == {"args": [False], "kwargs": {}}
    assert history["construct_source"] == {
        "kind": "proposed_from_prose",
        "clauses": [{"line": 1, "text": "The latch starts closed."}],
    }
