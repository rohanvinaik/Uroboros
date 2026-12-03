"""Current captures check the actual premise review and blind the next choice."""

import hashlib
import json

import pytest

from scripts import record_run, session_arc
from tests.test_build import AGREE, MODEL, _capture_line, _chat, _spec
from tests.test_record_run import inputs, put
from uroboros.harness import build, local_calls


@pytest.fixture
def captured(inputs, monkeypatch):
    raw, case, packed = inputs
    spec = _spec()
    declaration = spec["functions"][0]
    declaration.update(prose="Return spent minus received.", inputs={"received": "int", "spent": "int"})
    dissent = {"decision": "dissent", "reason": "The inputs are reversed.",
               "objection": {"kind": "positional_order", "declared": ["received", "spent"], "compiled": ["spent", "received"]}}
    metadata = json.loads(case.read_bytes())
    metadata.update(entrypoint="build", execution_roots=["run"])
    case.write_text(json.dumps(metadata))
    played = _capture_line(monkeypatch)
    result = build.build(spec, raw / "run", MODEL, chat=_chat(dissent, AGREE))
    assert result["outcome"] == "done" and len(played) == 1
    return raw, case, packed


def test_premise_capture_links_predecision_request_and_checked_outcome(captured):
    raw, case, packed = captured
    record = record_run.pack(raw, case, packed)
    assert record_run.verify(packed) == record
    first, second = [event for event in record["iterations"] if event["kind"] == "design_call"]
    initial = session_arc.question(packed, record, first["id"])
    retry = session_arc.question(packed, record, second["id"])
    prior = session_arc.outcome(packed, record, first["id"])
    final = session_arc.outcome(packed, record, second["id"])
    initial_payload, retry_payload = initial["requests"][0], retry["requests"][0]
    initial_prompt = json.loads(initial_payload["messages"][0]["content"])
    retry_prompt = json.loads(retry_payload["messages"][0]["content"])
    assert "recheck" not in initial_prompt and "premise_review" not in initial
    assert prior["answers"]["premise_recheck_request"][0]["value"]["payload"] == retry_payload
    assert retry_prompt.pop("recheck")["finding"] == prior["answers"]["premise_review"][0]["value"]["grounding"]
    assert retry_prompt == initial_prompt and retry_payload["format"] == initial_payload["format"]
    assert "premise_confirmation" not in retry and final["answers"]["premise_confirmation"][0]["value"]["outcome"] == "confirmed"


@pytest.mark.parametrize("edit", ["sheet", "finding", "archive", "first_dissent", "system_role", "schema",
                                  "drop_build", "withdraw_protocol", "false_terminal"])
def test_current_premise_capture_refuses_resealed_edits(captured, edit):
    raw, case, packed = captured
    record_run.pack(raw, case, packed)
    stored = json.loads((packed / "record.json").read_bytes())
    packed_raw = packed / "raw"
    result = json.loads((packed_raw / "run/build.json").read_bytes())
    calls = result["calls"]
    if edit == "drop_build":
        journal = put(packed_raw, "run.invocations/one/invocation.json", {"command": "build", "status": "exited", "exit_code": 0})
        stored["artifacts"][journal.relative_to(packed_raw).as_posix()] = {}
        (packed_raw / "run/build.json").unlink()
        stored["artifacts"].pop("run/build.json")
    elif edit in {"archive", "withdraw_protocol"}:
        (packed_raw / "run/confirmation-reviews.json").unlink()
        stored["artifacts"].pop("run/confirmation-reviews.json")
        result.pop("premise_reviews")
        result["artifacts"].pop("confirmation-reviews")
        if edit == "withdraw_protocol":
            result.pop("premise_review_protocol")
    elif edit == "false_terminal":
        result.update(stage="confirmation", outcome="refused", finalized=None, residuals=[{"code": "contrived"}])
    elif edit == "first_dissent":
        calls.pop(0)
        reviews = result["premise_reviews"]
        reviews.pop(0)
        put(packed_raw, "run/confirmation-reviews.json", reviews)
    else:
        payload = calls[1]["request"]["payload"]
        message = payload["messages"][0]
        prompt = json.loads(message["content"])
        if edit == "sheet":
            prompt["sheet"]["supplied_intent"]["functions"][0]["prose"] = "Return received minus spent."
            digest = hashlib.sha256(json.dumps(prompt["sheet"], ensure_ascii=False).encode()).hexdigest()
            result["premise_reviews"][1]["sheet_sha256"] = digest
            put(packed_raw, "run/confirmation-reviews.json", result["premise_reviews"])
        elif edit == "finding":
            prompt["recheck"]["finding"]["code"] = "made_up_finding"
        elif edit == "system_role":
            message["role"] = "system"
        elif edit == "schema":
            payload["format"] = {"type": "object"}
        message["content"] = json.dumps(prompt, ensure_ascii=False)
        result["confirmations"][0]["review"]["wire_sha256"] = hashlib.sha256(message["content"].encode()).hexdigest()
        put(packed_raw, "run/confirmations.json", result["confirmations"])
    put(packed_raw, "run/calls.json", calls)
    if edit != "drop_build":
        put(packed_raw, "run/build.json", result)
    for name, artifact in stored["artifacts"].items():
        data = (packed_raw / name).read_bytes()
        artifact.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    put(packed, "record.json", stored)
    with pytest.raises(ValueError, match="ordinary premise review"):
        record_run.pack(packed_raw, case, packed.parent / "repacked")
    with pytest.raises(ValueError, match="ordinary premise review"):
        record_run.verify(packed)


@pytest.mark.parametrize(("fault", "code"), [
    ("first_unavailable", "build:call:error"),
    ("retry_unavailable", "build:call:error"),
    ("not_independent", "premises:not_independent"),
    ("abstain", "build:build_confirm:abstain"),
])
def test_genuine_terminal_reviews_remain_archivable(inputs, monkeypatch, fault, code):
    raw, case, packed = inputs
    metadata = json.loads(case.read_bytes())
    metadata.update(entrypoint="build", execution_roots=["run"])
    case.write_text(json.dumps(metadata))
    dissent = {"decision": "dissent", "reason": "The displayed name differs.",
               "objection": {"kind": "positional_order", "declared": ["x"], "compiled": ["y"]}}
    decline = {"decision": "abstain", "reason": "The material distinction remains open."}
    failures = ["first_unavailable", "retry_unavailable"]
    first_identity = None
    original = local_calls.ask

    def ask(*args, **kwargs):
        nonlocal first_identity
        if fault in failures and ((first_identity is None) == (fault == "first_unavailable")):
            raise RuntimeError("The transport adapter stopped.")
        reply = original(*args, **kwargs)
        if first_identity is not None and fault == "not_independent":
            reply["identity"] = first_identity
        first_identity = reply["identity"]
        return reply

    monkeypatch.setattr(local_calls, "ask", ask)
    answers = (decline,) if fault == "abstain" else (dissent, AGREE)
    result = build.build(_spec(), raw / "run", MODEL, chat=_chat(*answers))
    assert result["stage"] == "confirmation" and result["outcome"] == "refused"
    assert result["residuals"][0]["code"] == code and not result["confirmations"]
    record = record_run.pack(raw, case, packed)
    assert record_run.verify(packed) == record
    assert record["iterations"]
    assert all("premise_confirmation" not in event["evidence"] for event in record["iterations"])
    for event in record["iterations"]:
        session_arc.outcome(packed, record, event["id"])
    result["residuals"][0]["code"] = "rewritten:terminal"
    put(raw, "run/build.json", result)
    with pytest.raises(ValueError, match="terminal refusal differs"):
        record_run.pack(raw, case, packed.parent / "false-terminal")
