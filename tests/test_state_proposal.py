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
    assert state_proposal.reconstruct(PROSE, METHODS, result) == result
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


LOCKER_BASE = '''from abc import ABC, abstractmethod


class LeaseLockerBase(ABC):
    @abstractmethod
    def put(self, key: str, value: int, now: int, ttl: int) -> None:
        raise NotImplementedError

    @abstractmethod
    def take_oldest(self, key: str, now: int) -> int | None:
        raise NotImplementedError

    @abstractmethod
    def snapshot(self, now: int) -> dict[str, list[int]]:
        raise NotImplementedError
'''
LOCKER_STARTER = '''from lease_locker_base import LeaseLockerBase


class LeaseLocker(LeaseLockerBase):
    def put(self, key: str, value: int, now: int, ttl: int) -> None:
        raise NotImplementedError

    def take_oldest(self, key: str, now: int) -> int | None:
        raise NotImplementedError

    def snapshot(self, now: int) -> dict[str, list[int]]:
        raise NotImplementedError
'''
LOCKER_BRIEF = """Implement LeaseLocker by completing the subclass in lease_locker.py against LeaseLockerBase.

Requirements:
- put(key: str, value: int, now: int, ttl: int) -> None:
  Store value under key so it is live for timestamps t with now <= t < now + ttl.
- take_oldest(key: str, now: int) -> int | None:
  Remove and return the earliest live value for key, or None if it has none.
- snapshot(now: int) -> dict[str, list[int]]:
  Return a fresh mapping of live values.
"""


def _route(brief, *replies):
    """The prewriter route of interface_build.run: derive, then author from prose when there is no evidence."""
    from uroboros.harness import interface_shape, state_contract

    shape = interface_shape.inspect_interface(LOCKER_BASE, LOCKER_STARTER, "lease_locker_base")
    assert shape["outcome"] == "ready"
    semantics = state_contract.derive(brief, shape["signatures"])
    seen, script = [], _chat(*replies)

    def chat(endpoint, payload, timeout, api):
        seen.append(payload)
        return script(endpoint, payload, timeout, api)

    if semantics["code"] == "state_contract:no_evidence":
        semantics = state_proposal.derive_from_prose(brief, shape["signatures"], "qwen3.5-4b", chat)
    return semantics, seen


def test_annotated_declaration_headings_reach_the_state_history_author():
    step = {"args_json": '["a", 7, 0, 5]', "kwargs_json": "{}", "expectation": {"unspecified": True}}
    step = {"method": "put", "source_lines": [5], **step}
    take = {
        "method": "take_oldest",
        "args_json": '["a", 3]',
        "kwargs_json": "{}",
        "expectation": {"return_json": "7"},
        "source_lines": [7],
    }
    construct = {"args_json": "[]", "kwargs_json": "{}", "source_lines": [1]}
    reply = {"decision": "propose", "histories": [{"construct": construct, "steps": [step, take]}]}
    result, seen = _route(LOCKER_BRIEF, reply, {"decision": "confirm", "reason": "Within the lease."})
    assert result["outcome"] == "ready", result.get("detail")
    assert [c["operation"] for c in result["calls"]] == ["state_history_propose", "state_history_review"]
    assert result["histories"][0]["steps"][1]["expect"] == {"return": 7}
    # The author saw the original numbered lines, declarations included.
    assert len(seen) == 2 and "put(key: str, value: int, now: int, ttl: int) -> None:" in json.dumps(seen[0])
    abstained, _ = _route(LOCKER_BRIEF, {"decision": "abstain", "reason": "No numeric example."})
    assert abstained["code"] == "state_proposal:author_abstained" and len(abstained["calls"]) == 1
