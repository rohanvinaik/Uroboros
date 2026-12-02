"""Stock receiver builds with source-linked coverage, no later corpus answers."""

import json

import pytest

from scripts import record_run, session_arc
from tests.test_receiver_coverage import PROSE, STATE_PROSE, _fresh_witnesses
from tests.test_receiver_inquiry import PROSE as FIFO_PROSE
from uroboros.harness import build, detective

PARTITION = '''class Counter:
    def __init__(self):
        self.total = 0
    def actuate(self, route, /) -> bool:
        return False
    def count(self) -> int:
        return self.total
'''


def _build(tmp_path, source, prose, chat, *, attempts=3):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires candidate isolation")
    spec = {"path": "receiver.py", "prose": prose,
            "interface": {"module": None, "source": source, "starter": source}}
    return build.build(spec, tmp_path / "run", "qwen3.5-4b", chat=chat, interface_attempts=attempts)


@pytest.mark.parametrize("review", ["confirm", "dissent", "abstain"])
def test_ordinary_build_reviews_the_missing_compound_case_then_checks_it(tmp_path, review, typed_receiver_reply):
    seen = []

    def chat(_endpoint, payload, _timeout, _api):
        seen.append(payload)
        if len(seen) <= 2:
            prompt = json.loads(payload["messages"][-1]["content"])
            assert "coverage" in prompt
            assert "Current editable module" not in str(prompt)
            assert prompt["coverage"]["missing_observations"][0]["case"] is True
            answer = ({"decision": "propose", "witnesses": _fresh_witnesses()}
                      if len(seen) == 1 else {"decision": review, "reason": "Scripted independent review."})
            return json.dumps({"answer": answer}), {"scripted": True}
        assert review == "confirm"
        assert len(seen) == 3
        handoff = payload["messages"][-1]["content"]
        assert "Grounded public relations and enrolled history identities" in handoff
        assert '"type": "checked_opening_relation"' in handoff
        assert '"row": "history:1:0"' in handoff
        [method] = payload["format"]["properties"]["bodies"]["properties"]
        return typed_receiver_reply(f"def {method}(self, route):\n    if route is True:\n        self.total += 1\n"
                                    "        return True\n    return False")

    result = _build(tmp_path, PARTITION, PROSE, chat)
    assert (tmp_path / "run" / "receiver_coverage_checked.json").exists(), result["residuals"]
    receipt = json.loads((tmp_path / "run" / "receiver_coverage_checked.json").read_text())
    assert {"history:0:0", "history:0:1"} <= set(receipt["checked_scope"]["passed_ids"])
    if review != "confirm":
        assert result["outcome"] != "checked_histories" and len(seen) == 2
        assert receipt["residual"]["code"] == "receiver_semantic_authoring:review_" + review
        assert result["attempts"] == []
        return
    assert result["outcome"] == "checked_histories", result["residuals"]
    [finding] = receipt["reviewed_checks"]
    assert finding["standing"] == "checked"
    assert finding["witnesses"][0]["passed_ids"] == ["history:1:0", "history:1:1"]
    assert result["attempts"][0]["lost"] == []
    warrant = result["attempts"][0]["construction"]["warrant"]
    assert warrant["protected"] == ["history:0:0", "history:0:1"]


@pytest.mark.usefixtures("archived_v6_receiver_wire")
@pytest.mark.parametrize(("fault", "code"), [
    ("malformed_json", "call:failed"),
    ("duplicate_step_field", "invalid_reply"),
    ("legacy_wire", "call:schema_violation"),
    ("former_structured_wire", "call:schema_violation"),
    ("string_witness", "call:schema_violation"),
    ("foreign_authority", "call:schema_violation"),
    ("foreign_citation", "call:schema_violation"),
    ("author_abstains", "author_abstained"),
])
def test_archived_coverage_refusal_cannot_seat_or_request_review(tmp_path, fault, code):
    witnesses = _fresh_witnesses()
    answer = {"decision": "propose", "witnesses": witnesses}
    if fault == "legacy_wire":
        answer = {"decision": "propose", "semantic_json": "{}"}
    elif fault == "former_structured_wire":
        answer = {"decision": "propose", "semantic": {}}
    elif fault == "string_witness":
        answer["witnesses"] = json.dumps(witnesses)
    elif fault == "foreign_authority":
        witnesses[0]["authority"] = {"kind": "authored", "source": "model claim"}
    elif fault == "foreign_citation":
        witnesses[0]["steps"][0]["source_lines"] = [1000]
    elif fault == "author_abstains":
        answer = {"decision": "abstain", "reason": "No supported contrast."}
    raw = json.dumps({"answer": answer})
    if fault == "malformed_json":
        raw = raw.replace('"args": [true], "source_lines"', '"args": [true] "source_lines"', 1)
    elif fault == "duplicate_step_field":
        raw = raw.replace('"args": [true]', r'"\u0061rgs": [1], "args": [true]', 1)
    seen = []

    def chat(_endpoint, payload, _timeout, _api):
        assert not seen, "refused author proposal must not be retried, reviewed or sent to a writer"
        seen.append(payload)
        return raw, {"scripted": True}

    result = _build(tmp_path, PARTITION, PROSE, chat)
    out = tmp_path / "run"
    authored = json.loads((out / "receiver_semantic_authoring.json").read_text())
    checked = json.loads((out / "receiver_coverage_checked.json").read_text())
    assert authored["code"] == "receiver_semantic_authoring:" + code, authored
    assert checked["residual"]["code"] == authored["code"]
    assert checked["checked_scope"]["passed_ids"] == ["history:0:0", "history:0:1"]
    assert len(seen) == len(authored["calls"]) == 1
    assert "document" not in authored and "confirmer" not in authored["authority"]
    assert result["outcome"] == "refused" and not result["attempts"]
    assert result["residuals"] == [checked["residual"]]
    assert not list(out.glob("semantic_question_*.json"))


def test_unsupported_read_preserves_checked_scope_without_authoring(tmp_path):
    def no_call(*_args):
        pytest.fail("an unsupported guard has no warrant for an extra call")

    prose = PROSE.replace("`route` is True", "`unbound` is True")
    result = _build(tmp_path, PARTITION, prose, no_call)
    assert result["outcome"] == "checked_histories"
    checked = json.loads((tmp_path / "run" / "receiver_coverage_checked.json").read_text())
    assert checked["residual"]["code"] == "interface:receiver_coverage_open"
    assert checked["residual"] in result["receiver_unmeasured"]
    assert checked["checked_scope"]["passed_ids"] == ["history:0:0", "history:0:1", "history:1:0"]
    contract = json.loads((tmp_path / "run" / "receiver_contract.json").read_text())
    authored = contract["semantics"]["histories"][1]["steps"][0]
    assert authored["args"] == [1] and type(authored["args"][0]) is int
    assert authored["source"]["source"]["kind"] == "exact_literal_branch"


@pytest.mark.parametrize("source_read", ["abstain", "transport"])
def test_ordinary_build_repairs_the_signed_branch_and_keeps_the_unmeasured_effect(tmp_path, source_read):
    from uroboros.harness import model

    seen = []

    def writer(_endpoint, payload, _timeout, _api):
        seen.append(payload)
        if len(seen) == 1:
            prompt = json.loads(payload["messages"][-1]["content"])
            assert prompt["protocol"] == "receiver.coverage.witness/2"
            if source_read == "transport":
                raise model.TransportError("Missing source-review transport")
            return json.dumps({"answer": {"decision": "abstain", "reason": "No grounded continuation"}}), {}
        assert len(seen) == 2
        assert "Define only these methods: actuate." in payload["messages"][0]["content"]
        return "def actuate(self, route, /):\n    return route is True\n", {"done_reason": "stop"}

    result = _build(tmp_path, PARTITION, PROSE, writer, attempts=1)
    assert result["outcome"] == "checked_histories", result["residuals"]
    [attempt] = result["attempts"]
    assert attempt["selected"] and "history:2:0" in attempt["gained"] and not attempt["lost"]
    assert {row["code"] for row in result["receiver_unmeasured"]} == {
        "interface:receiver_coverage_reading_open", "interface:receiver_source_coverage_open",
    }
    authoring = json.loads((tmp_path / "run" / "receiver_semantic_authoring.json").read_text())
    expected = "author_abstained" if source_read == "abstain" else "call:failed"
    assert authoring["code"] == f"receiver_semantic_authoring:{expected}"


def test_conflicting_source_guard_still_blocks_passing_literal_histories(tmp_path):
    source = """\
class Receiver:
    def __init__(self):
        self.active = True

    def close(self, token) -> bool:
        prior = self.active
        self.active = False
        return prior if prior else 0

    def read(self, token) -> str:
        return "active" if self.active else "closed"
"""
    prose = STATE_PROSE.replace("close(1) returns False", "close(1) returns 0")
    result = _build(tmp_path, source, prose, lambda *_: pytest.fail("the source conflict is already explicit"))
    assert result["outcome"] == "refused" and "selected" not in result
    assert "receiver_unmeasured" not in result
    reason, = result["residuals"]
    assert reason["code"] == "interface:receiver_coverage_open"
    assert any(row["standing"] == "conflict" for row in reason["detail"])


@pytest.mark.usefixtures("archived_v6_receiver_wire")
def test_replay_cannot_turn_an_older_refusal_into_finite_delivery(tmp_path):
    def no_call(*_args):
        pytest.fail("the unsupported guard has no model call")

    raw = tmp_path / "raw"
    raw.mkdir()
    prose = PROSE.replace("`route` is True", "`unbound` is True")
    (raw / "brief.txt").write_text(prose)
    (raw / "receiver.py").write_text(PARTITION)
    result = _build(raw, PARTITION, prose, no_call)
    assert result["outcome"] == "refused" and not result["attempts"]
    run = raw / "run"
    checked = json.loads((run / "receiver_coverage_checked.json").read_text())
    subject = checked["checked_scope"]
    result.update(outcome="checked_histories", selected=subject["path"], selected_sha256=subject["source_sha256"],
                  receiver_admission_policy="receiver_ordinary_finite/1", receiver_unmeasured=result["residuals"],
                  residuals=[])
    (run / "build.json").write_text(json.dumps(result))
    case = tmp_path / "case.json"
    case.write_text(json.dumps({
        "run_id": "forged-admission", "project_id": "Uroboros", "family_id": "receiver", "split": "development",
        "mode": "replay", "entrypoint": "build", "execution_roots": ["run"], "inputs": ["brief.txt", "receiver.py"],
        "provenance": "run/brief.json",
    }))
    with pytest.raises(ValueError, match="receiver guard standing differs"):
        record_run.pack(raw, case, tmp_path / "forged")
    recorded_contract = run / "receiver_contract.json"
    contract = json.loads(recorded_contract.read_text())
    disposition = contract.pop("method_disposition", None)
    contract["admission_policy"] = result["receiver_admission_policy"]
    if disposition is not None:
        contract["method_disposition"] = disposition
    recorded_contract.write_text(json.dumps(contract))
    with pytest.raises(ValueError, match="unbound finite receiver admission observation"):
        record_run.pack(raw, case, tmp_path / "forged_two_receipts")


@pytest.mark.parametrize(("projection", "extra_guard", "outcome", "standing"), [
    ("Return the token's current state.", "", "checked_histories", "represented"),
    ("Return the token's display label.", "", "checked_histories", "state_guard_language_bound"),
    ("Return the token's current state.", "  If token is computed, return False.\n", "checked_histories", "represented"),
])
def test_stock_build_reports_unmeasured_scope_after_checked_state_history(
    tmp_path, projection, extra_guard, outcome, standing,
):
    source = '''class Receiver:
    def __init__(self):
        self.active = True
    def close(self, token) -> bool:
        was_active = self.active
        self.active = False
        return was_active
    def read(self, token) -> str:
        return "active" if self.active else "closed"
'''
    prose = STATE_PROSE.replace("Return the token's current state.", projection).replace("- read(", extra_guard + "- read(")

    def no_call(*_):
        pytest.fail("Original exact histories already passed; no author or writer warranted")

    result = _build(tmp_path, source, prose, no_call)
    assert result["outcome"] == outcome, result["residuals"]
    out = tmp_path / "run"
    receipt = json.loads((out / "receiver_coverage.json").read_text())
    [guard] = [row for row in receipt["obligations"] if row["kind"] == "current_state_guard"]
    assert guard["standing"] == standing
    checked = json.loads((out / "receiver_coverage_checked.json").read_text())
    assert checked["checked_scope"]["passed_ids"] == [f"history:0:{i}" for i in range(4)]
    assert not result["attempts"]
    if extra_guard:
        assert checked["residual"]["code"] == "interface:receiver_coverage_open"
    else:
        assert checked["residual"] is None


FIFO = '''class Queue:
    def __init__(self):
        self.order = []
        self.priorities = {}
        self.states = {}
    def submit_priority(self, job_id: str, duration: int, priority: int) -> None:
        self.priorities[job_id] = priority
        self.states[job_id] = 'queued'
        self.order.append(job_id)
    def start_next(self, now: int) -> str | None:
        ordered = [job for job in self.order if self.states[job] == 'queued']
        if not ordered:
            return None
        job = min(ordered, key=self.priorities.get)
        self.states[job] = 'running'
        return job
    def fail(self, job_id: str, now: int) -> bool:
        self.states[job_id] = 'queued'
        return True
    def status(self, job_id: str) -> str:
        return self.states[job_id]
'''


def test_checked_fifo_coverage_scopes_the_effect_before_writing(tmp_path, typed_receiver_reply):
    seen = []

    def writer(_endpoint, payload, _timeout, _api):
        seen.append(payload)
        assert len(seen) == 1
        assert set(payload["format"]["properties"]["bodies"]["properties"]) == {"submit_priority", "start_next", "fail"}
        prompt = payload["messages"][-1]["content"]
        assert 'priority_fifo_retry_requeue' in prompt
        return typed_receiver_reply("def fail(self, job_id):\n    self.states[job_id] = 'queued'\n"
                                    "    self.order.remove(job_id)\n    self.order.append(job_id)\n    return True")

    result = _build(tmp_path, FIFO, FIFO_PROSE, writer)
    assert result["outcome"] == "checked_histories", result["residuals"]
    [attempt] = result["attempts"]
    coverage = json.loads((tmp_path / "run" / "receiver_inquiry.json").read_text())
    assert coverage["status"] == "contradicted"
    warrant = attempt["construction"]["warrant"]
    assert warrant["behavior_basis"] == coverage["behavior_basis"]["active"]
    assert warrant["expected"] == {"return": "b"} and warrant["observed"] == {"return": "a"}
    assert warrant["source_sha256"] == attempt["baseline"]
    assert "history:0:5" in warrant["protected"] and attempt["lost"] == []


@pytest.mark.parametrize("native,reject", [(False, False), (True, False), (True, True)],
                         ids=["archived", "natural", "rejected-trial"])
def test_repeated_scope_reopens_the_settled_boundary_not_the_same_prompt(tmp_path, request, native, reject):
    import ast

    source = ast.unparse(ast.parse('''class Intervals:
    def __init__(self):
        self.spans = []
    def add(self, start, end):
        self.spans.append((start, end))
    def active(self, point):
        return sum(start <= point <= end for start, end in self.spans)
''')) + "\n"
    prose = "Spans are half-open: starts are active and ends are not.\n\nadd(2, 5) returns None\nactive(2) returns 1\nactive(5) returns 0"
    calls = []
    unchanged = "return sum(start <= point <= end for start, end in self.spans)"
    reply = request.getfixturevalue("python_receiver_reply" if native else "typed_receiver_reply")

    def writer(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        if native:
            if len(calls) != 2:
                assert "format" not in payload
            else:
                assert set(payload["format"]["properties"]) == {"add", "active"}
            if len(calls) == 3:
                prompt = payload["messages"][-1]["content"]
                assert "Edit only active." in prompt and "Current editable module:" not in prompt
                assert "assembled to the same Python AST" in prompt
                assert "active(5) must return 0. The retained source returned 1." in prompt
                assert "Read-only source context:" in prompt and "def add(self, start, end)" in prompt
            if len(calls) == 4:
                prompt = payload["messages"][-1]["content"]
                assert "Edit only active." in prompt and "Current editable module:" not in prompt
                assert "The retained source returned 1. The rejected trial returned 2." in prompt
        elif len(calls) == 1:
            assert "helpers" in payload["format"]["properties"]
        elif len(calls) == 2:
            assert set(payload["format"]["properties"]["bodies"]["properties"]) == {"add", "active"}
        else:
            assert len(calls) == 3 and list(payload["format"]["properties"]["bodies"]["properties"]) == ["active"]
            assert "witnessed_public_outcome_with_prefix_fixed" in payload["messages"][-1]["content"]
        if reject and len(calls) == 3:
            return reply("def active(self, point):\n    return 2 if point == 5 else " + unchanged.removeprefix("return "))
        body = unchanged.replace("point <= end", "point < end") if len(calls) >= 3 else unchanged
        source = "def active(self, point):\n    " + body
        return reply(source, payload) if native else reply(source)

    raw = tmp_path / "raw" if native else tmp_path
    raw.mkdir(exist_ok=True)
    result = _build(raw, source, prose, writer, attempts=4 if reject else 3)
    assert result["outcome"] == "checked_histories", result["residuals"]
    first, repeated, *rest = result["attempts"]
    final = rest[-1]
    if reject:
        trial, = rest[:-1]
        assert trial["selected"] is False and not trial["gained"] and not trial["lost"]
        comparison, = final["wire_construction"]["rendering"]["focus"]["comparison"]
        assert comparison["retained"] == {"return": 1} and comparison["rejected"] == {"return": 2}
    assert first["code"] == repeated["code"] == "construction:no_op"
    assert first["baseline"] == repeated["baseline"] == final["baseline"]
    assert "candidate" not in first and "candidate" not in repeated
    assert repeated["next_action"] == "construct_scoped_repair"
    assert repeated["semantic_remaining"]["plan"]["selected"] is None
    warrant = repeated["repair_move"]["warrant"]
    assert set(warrant["prior_scope"]) == {"add", "active"} and final["construction"]["scope"] == ["active"]
    assert warrant["expected"] == {"return": 0} and warrant["observed"] == {"return": 1}
    assert warrant["protected"] == ["history:0:0", "history:0:1"] and final["lost"] == []
    if native:
        assert first["wire_construction"]["rendering"]["policy"] == "receiver_natural_opening/1"
        assert final["wire_construction"]["rendering"]["policy"] == "receiver_checked_repair/1"
        (raw / "brief.txt").write_text(prose)
        (raw / "provenance.json").write_text("{}")
        case = tmp_path / "case.json"
        case.write_text(json.dumps({"run_id": "natural:no-op", "project_id": "Uroboros", "family_id": "receiver",
                                    "split": "development", "mode": "replay", "entrypoint": "build",
                                    "execution_roots": ["run"], "inputs": ["brief.txt"], "provenance": "provenance.json"}))
        bundle = tmp_path / "bundle"
        record = record_run.pack(raw, case, bundle)
        assert record_run.verify(bundle) == record
        outcome = session_arc.outcome(bundle, record, "run:receiver_attempt:2")["answers"]
        question = session_arc.question(bundle, record, "run:receiver_attempt:3")
        assert outcome["next_request"][0]["value"] == question["requests"][0] == calls[2]
        if reject:
            rejected = session_arc.outcome(bundle, record, "run:receiver_attempt:3")["answers"]
            fourth = session_arc.question(bundle, record, "run:receiver_attempt:4")
            assert rejected["next_request"][0]["value"] == fourth["requests"][0] == calls[3]
