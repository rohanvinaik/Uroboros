"""Receiver coverage compiler: derives a same-priority retry history from authored clauses."""

import copy
import json

from uroboros.harness import receiver_inquiry, state_contract

SUBMIT = "def submit_priority(self, job_id: str, duration: int, priority: int) -> None:"
SIG = {
    "submit_priority": SUBMIT,
    "start_next": "def start_next(self, now: int) -> str | None:",
    "fail": "def fail(self, job_id: str, now: int) -> bool:",
    "status": "def status(self, job_id: str) -> str:",
}
CHOOSE = "start_next picks the queued job with lowest integer priority, breaking ties by FIFO insertion order."
RETRY = (
    'Each job starts with 1 retry remaining. If retries_left > 0, decrement retries_left, set status back to '
    '"queued" and re-enqueue it (at the back for its priority), and return True.'
)
CALLS = (
    'submit_priority("b", 5, 9) -> None\n'
    'submit_priority("a", 5, 1) -> None\n'
    'start_next(0) -> "a"\n'
    'fail("a", 1) -> True\n'
    'status("a") -> "queued"\n'
    'start_next(2) -> "a"\n'
)
PROSE = f"- {SIG['fail'].removeprefix('def ')}\n  {RETRY}\n- {CHOOSE}\n{CALLS}"


def _sem(prose=PROSE, sig=SIG):
    sem = state_contract.derive(prose, sig)
    assert sem["code"] == "state_contract:ready", sem
    return sem


def test_ready_derives_equal_priority_fifo_then_requeue():
    sem = _sem()
    original = copy.deepcopy(sem)
    out = receiver_inquiry.plan(PROSE, SIG, sem)
    assert out["code"] == "receiver_inquiry:ready"
    json.dumps(out)
    new = out["semantics"]
    assert new["histories"][:1] == original["histories"]
    steps = new["histories"][1]["steps"]
    enq = [s for s in steps if s["method"] == "submit_priority"]
    assert [s["args"][0] for s in enq] == ["a", "b"]
    assert enq[0]["args"][2] == enq[1]["args"][2] == 9
    chooses = [s for s in steps if s["method"] == "start_next"]
    assert [s["expect"] for s in chooses] == [{"return": "a"}, {"return": "b"}]
    assert [s["args"] for s in chooses] == [[0], [2]]
    assert not any(s["method"] == "status" for s in steps)
    assert any(s["method"] == "fail" and s["expect"] == {"return": True} for s in steps)
    assert new["basis"] != original["basis"]
    assert sem == original


def test_equivalent_to_repeated_derive_of_fresh_history():
    out = receiver_inquiry.plan(PROSE, SIG, _sem())
    fresh = out["checks"][0]["history"]["steps"]
    rebuilt = [{k: s[k] for k in ("method", "args", "kwargs", "expect") if k in s} for s in fresh]
    again = state_contract.derive("", SIG, [{"steps": rebuilt}])
    assert again["code"] == "state_contract:ready"


def test_extending_a_history_basis_preserves_the_captured_return_and_action():
    signatures = {
        **SIG,
        "view": "def view(self) -> list[int]:",
        "read_value": "def read_value(self) -> int:",
    }
    history = {
        "steps": [
            {"method": "view", "args": [], "capture": "items"},
            {"action": "set_item", "handle": "items", "path": [0], "value": 7},
            {"method": "read_value", "args": [], "expect": {"return": 7}},
        ]
    }
    baseline = state_contract.derive(PROSE, signatures, [history])
    assert baseline["code"] == "state_contract:ready", baseline
    original = json.dumps(baseline["histories"])

    extended = receiver_inquiry.plan(PROSE, signatures, baseline)

    assert extended["code"] == "receiver_inquiry:ready", extended
    assert json.dumps(extended["semantics"]["histories"][:-1]) == original
    assert json.dumps(baseline["histories"]) == original


def test_named_retry_sentence_and_renamed_methods():
    sig = {
        "push": "def push(self, tag: str, cost: int, priority: int) -> None:",
        "pop": "def pop(self, t: int) -> str | None:",
        "redo": "def redo(self, tag: str, t: int) -> bool:",
    }
    prose = (
        "pop picks the queued job with lowest integer priority, breaking ties by FIFO insertion order.\n"
        f"redo {RETRY}\n"
        'push("y", 1, 4) -> None\npush("x", 1, 0) -> None\npop(0) -> "x"\nredo("x", 1) -> True\npop(2) -> "x"\n'
    )
    out = receiver_inquiry.plan(prose, sig, _sem(prose, sig))
    assert out["code"] == "receiver_inquiry:ready"
    assert out["semantics"]["histories"][-1]["steps"][-1]["expect"] == {"return": "y"}


def test_missing_clause_abstains_unchanged():
    for drop in (CHOOSE, RETRY):
        prose = PROSE.replace(drop, "")
        sem = _sem(prose)
        out = receiver_inquiry.plan(prose, SIG, sem)
        assert out["code"] == "receiver_inquiry:missing_premise"
        assert out["checks"] == [] and out["semantics"] is sem


def test_negated_competing_or_unknown_text_abstains():
    neg = PROSE.replace("breaking ties by FIFO", "never breaking ties by FIFO")
    assert receiver_inquiry.plan(neg, SIG, _sem(neg))["code"] == "receiver_inquiry:ambiguous"
    twin = PROSE + CHOOSE.replace("start_next", "status") + "\n"
    assert receiver_inquiry.plan(twin, SIG, _sem(twin))["code"] == "receiver_inquiry:competing_authority"
    ghost = PROSE.replace(CHOOSE, CHOOSE.replace("start_next", "ghost"))
    assert receiver_inquiry.plan(ghost, SIG, _sem())["code"] == "receiver_inquiry:unknown_method"


def test_malformed_inputs():
    assert receiver_inquiry.plan(1, SIG, {})["code"] == "receiver_inquiry:unsupported_input"
    assert receiver_inquiry.plan(PROSE, [], _sem())["code"] == "receiver_inquiry:unsupported_input"
    bad = {"code": "state_contract:syntax"}
    assert receiver_inquiry.plan(PROSE, SIG, bad)["code"] == "receiver_inquiry:unsupported_input"


def test_other_declared_unicode_method_does_not_interrupt_clause_reading():
    signatures = {**SIG, "état": "def état(self) -> str:"}
    prose = "- état(self) -> str:\n  Return the state.\n" + PROSE
    assert receiver_inquiry.plan(prose, signatures, _sem(prose, signatures))["code"] == receiver_inquiry.READY


def test_typed_ids_and_priority_name_required():
    sig = dict(SIG, submit_priority=SUBMIT.replace("job_id: str", "job_id: int"))
    prose = PROSE.replace('"b"', "7").replace('"a"', "3")
    sem = _sem(prose, sig)
    out = receiver_inquiry.plan(prose, sig, sem)
    assert out["code"] == "receiver_inquiry:no_example" and out["semantics"] is sem
    sig = dict(SIG, submit_priority=SUBMIT.replace("priority: int", "rank: int"))
    sem = _sem(PROSE, sig)
    assert receiver_inquiry.plan(PROSE, sig, sem)["code"] == "receiver_inquiry:no_example"


def test_bool_is_not_an_int_priority():
    prose = PROSE.replace('"b", 5, 9', '"b", 5, True').replace('"a", 5, 1', '"a", 5, False')
    sem = _sem(prose)
    assert receiver_inquiry.plan(prose, SIG, sem)["code"] == "receiver_inquiry:no_example"


def test_no_matching_example_abstains():
    prose = PROSE.replace('fail("a", 1) -> True', 'fail("a", 1) -> False')
    assert receiver_inquiry.plan(prose, SIG, _sem(prose))["code"] == "receiver_inquiry:no_example"


def test_already_represented_abstains():
    first = receiver_inquiry.plan(PROSE, SIG, _sem())
    again = receiver_inquiry.plan(PROSE, SIG, first["semantics"])
    assert again["code"] == "receiver_inquiry:already_represented"
    assert again["semantics"] is first["semantics"]


def test_unrelated_history_prefix_cannot_anchor():
    prose = PROSE.replace(CALLS, 'status("z") -> "queued"\n' + CALLS)
    sem = _sem(prose)
    assert receiver_inquiry.plan(prose, SIG, sem)["code"] == "receiver_inquiry:no_example"


def test_pre_retry_tie_alone_is_not_completion():
    tie = (
        'submit_priority("a", 5, 9) -> None\n'
        'submit_priority("b", 5, 9) -> None\n'
        'start_next(0) -> "a"\n'
    )
    prose = PROSE + "\n" + tie
    out = receiver_inquiry.plan(prose, SIG, _sem(prose))
    assert out["code"] == "receiver_inquiry:ready"


def test_unrelated_top_level_heading_resets_retry_scope():
    prose = PROSE.replace(f"  {RETRY}\n", f"Notes\n  {RETRY}\n")
    sem = _sem(prose)
    out = receiver_inquiry.plan(prose, SIG, sem)
    assert out["code"] == "receiver_inquiry:ambiguous"
    assert out["checks"] == []
