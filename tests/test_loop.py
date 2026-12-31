"""The line's closed loop (docs/ARCHITECTURE.md, The build, items 1-3, and the write call's half of item 4).

The play reads each done function at its junction. A truncated reply gets one larger retry, a repeated fill is
refused before Detective, and a form measured never to complete is not asked. Every write call logs the request it sent
and its calibration row. The line routes what an ending decides without a model, repairs callees before the functions
that call them, stops for the teacher's questions, and writes each function's completeness map and its DO THIS block.

The model, the junction, the σ-router and the question writer are scripted. Detective is replayed from its recordings,
except in the one test that says it runs the real engine. Every contract the line runs carries premises the teacher
confirmed (``premises.confirm``): by the owner's strict decision, the line runs nothing else."""

from __future__ import annotations

import ast
import copy
import json
import os
from pathlib import Path

import pytest

from tests.detective_replay import (
    FakeChat,
    Replay,
    crafted,
    doctor_step,
    fixture,
    result,
)
from tests.test_premises import BILL, RANGES, confirmed
from tests.test_premises import seated as premised
from uroboros.harness import (
    admission,
    answer,
    budget,
    contract,
    decisions,
    detective,
    junction,
    line,
    residual,
    run,
    sigma,
)
from uroboros.harness.model import TransportError

WRITER = contract.LINE_MODEL
EXAMPLES = Path(__file__).resolve().parent.parent / "examples"
ROW_KEYS = {"model", "form", "qualname", "score", "prompt_chars", "thinking", "output_tokens", "prompt_tokens", "done_reason", "fill", "route", "ending", "sigma", "sigma_reference", "sigma_regime", "route_by", "correct"}
PIN = "tests/detective/test_clamp_clamp_99f11e24e7_synth.py"


# ── Scaffolding ──────────────────────────────────────────────────────────────────────────────────────────────────


@pytest.fixture(autouse=True)
def asked_forms(monkeypatch):
    """The σ-router says ``call`` for every form; each question it is asked is kept. σ is not measured here
    (``sigma.measure`` stubbed to unmeasured): these tests replay Detective, and σ-routing has its own tests."""
    asked = []
    monkeypatch.setattr(sigma, "measure", lambda *args, **kwargs: {"sigma": None, "why": "stubbed", "digest": ""})

    def route(model_key, record, form, *, sigma=None, regime=None):
        assert record is contract.MODELS[model_key]  # the profile itself, not the copy with the merged calibration
        asked.append((model_key, form))
        return "call"

    monkeypatch.setattr(budget, "route", route)
    return asked


# The premises each example these tests seat carries, confirmed (tests/test_premises.py owns them).
PREMISED = {"usage-bill.form.json": BILL, "ranges.form.json": {"merge_ranges": RANGES}}
# clamp's premises: bounds out of order refused, the value otherwise held within them.
CLAMP_PREMISES = {
    "status": "proposed",
    "inputs": {"value": "float", "low": "float", "high": "float"},
    "relations": [
        {"id": "refuses", "when": [], "holds": "(raised == 'ValueError') == (low > high)", "clause": "bounds out of order are refused with ValueError"},
        {"id": "clamped", "when": [], "holds": "raised is not None or result == max(low, min(value, high))", "clause": "the value held within its bounds"},
    ],
}


def seated(name: str) -> dict:
    """The example seated with its premises confirmed, the example's declared domains kept."""
    return confirmed(premised(name, PREMISED.get(name, {})))


def clamp_premised(unit: dict) -> dict:
    """The recorded clamp contract with clamp's premises, confirmed for the teacher."""
    unit = copy.deepcopy(unit)
    contract._find(unit, "clamp")[0]["premises"] = copy.deepcopy(CLAMP_PREMISES)
    return confirmed(unit)


def expr(source: str) -> dict:
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


def stmts(source: str) -> list:
    return [contract.json_from_ast(node)[1] for node in ast.parse(source).body]


def written(tmp: Path, unit: dict, name: str = "contract.json") -> Path:
    path = tmp / name
    path.write_text(json.dumps(unit))
    return path


def jsonl(path: Path) -> list:
    return [json.loads(row) for row in path.read_text().splitlines()]


class Wire:
    """A scripted write wire: each call takes the next ``(content, done_reason)``; an exception is raised. Every request
    sent is kept, and a call with no reply left fails the test."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.payloads: list = []

    def __call__(self, endpoint, payload, timeout_s, api="ollama"):
        self.payloads.append(payload)
        assert self.replies, "a write call was made that the test did not expect"
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        content, reason = reply
        return content, {"done_reason": reason, "output_tokens": 7, "prompt_tokens": 70}


EXCESS = json.dumps({"holes": {"result": expr("0 if used <= included else used - included")}})
METERED = json.dumps({"holes": {"metered_charge": expr("excess_units(used, included) * rate_cents")}})

RECORD = {"id": "r0", "call": "clamp(value=0, low=1, high=3)", "observed": {"returns": "0"}, "mutant_id": "BOUNDARY_x", "category": "BOUNDARY", "source": "detective_store"}
JUDGED = {"verdict": "contradicts:relation:clamped", "expected": "!=0", "clause": "the value held within its bounds", "by": ["clamped"]}
DERIVED = {"call": "clamp(value=0, low=1, high=3)", "expected": "!=0", "clause": "the value held within its bounds", "provenance": "premise", "witness": {"record": "r0"}}
# A derived test the first stage's model judge proposed: the teacher's to confirm, so a question.
JUDGE_DERIVED = {"call": "clamp(value=0, low=1, high=3)", "expected": "1", "clause": "the low bound when it is below", "provenance": "judge", "witness": {"record": "r0"}}
ENTAILED = {"verdict": "entailed", "expected": None, "clause": "the value held within its bounds", "by": ["clamped"]}


def contradiction(qualname: str = "clamp") -> dict:
    return {
        "function": qualname,
        "ending": decisions.INTENT_CONTRADICTS,
        "evidence": {"record": RECORD, "judged": JUDGED, "derived": DERIVED},
        "receivers": decisions.handback_receivers(decisions.INTENT_CONTRADICTS),
        "decisions": list(decisions.RECEIVER_DECISIONS),
    }


def junction_record(pin_file: str, contradicts: bool) -> dict:
    """A junction as ``junction.run`` leaves it (junction.py, ``junction``): one record, decided contradicting or
    entailed by the premises."""
    return {
        "judge": "premises",
        "writer": WRITER,
        "self_judged": False,
        "pin_file": pin_file,
        "pin_digest": "0" * 64,
        "check": "checked",
        "records": [RECORD],
        "judged": {"r0": JUDGED if contradicts else ENTAILED},
        "derived": [DERIVED] if contradicts else [],
        "handbacks": [contradiction()] if contradicts else [],
    }


class Junctions:
    """``junction.run`` scripted: each call answers with the next verdict (True: a contradiction), and is kept."""

    def __init__(self, *contradicts):
        self.contradicts = list(contradicts)
        self.calls: list = []

    def __call__(self, unit, unit_contract, qualname, pin_file, writer_key, chat=None, eng=None):
        self.calls.append((unit, qualname, pin_file, writer_key))
        return junction_record(pin_file, self.contradicts.pop(0))


class Rounds:
    """Detective's CLI over a whole line: each play folder's commands are answered by that folder's own replay, by the
    project root each command names."""

    def __init__(self, out: Path, *plays):
        self.replays = {}
        for i, make in enumerate(plays):
            root = os.path.realpath(out / f"round_{i:02d}")
            self.replays[root] = make(root)

    def __call__(self, argv):
        return self.replays[argv[argv.index("--project-root") + 1]](argv)


def reissued_clamp() -> dict:
    """The recorded clamp contract with its cells cleared, so that a play asks for it, and its premises confirmed."""
    code, unit, _done = contract.reissue(fixture("clamp")["contract"], "clamp")
    assert code == "reissued"
    return clamp_premised(unit)


def clamp_reply(code: list | None = None) -> str:
    node = fixture("clamp")["contract"]["body"][0]
    return json.dumps({"signature": node["signature"], "code": code or node["code"], "imports": [], "new_objects": []})


WRONG_CLAMP = clamp_reply([{"_type": "Return", "value": {"_type": "Name", "id": "value", "ctx": "Load"}}])


# ── The write call: one larger retry, the request logged, a calibration row per call ─────────────────────────────


def test_a_truncated_reply_is_asked_once_more_with_twice_the_allowance_and_both_calls_are_logged(tmp_path, asked_forms):
    """A reply cut at its allowance is asked once more, the same request with double the reply allowance. Both calls are
    in calls.jsonl with the exact request each sent, and each has its calibration row, in the same order."""
    wire = Wire((EXCESS[:20], "length"), (EXCESS, "stop"), TransportError("down"))
    out = tmp_path / "play"
    record = contract.play(written(tmp_path, seated("usage-bill.form.json")), out, WRITER, chat=wire)
    first, retry = (payload["options"]["num_predict"] for payload in wire.payloads[:2])
    assert retry == 2 * first
    assert asked_forms == [(WRITER, "holes:expr"), (WRITER, "holes:expr")]
    calls = jsonl(out / "calls.jsonl")
    assert [call.get("fill", "transport") for call in calls] == ["truncated", "filled", "transport"]
    assert [call["request"] for call in calls] == wire.payloads
    assert calls[1]["write_budget"]["truncated_at"] == first and calls[1]["write_budget"]["num_predict"] == retry
    assert (record["outcome"], record["skipped"], record["calls"]) == ("incomplete", ["transport@total_cents"], 2)
    rows = jsonl(out / "calibration.jsonl")
    assert all(set(row) == ROW_KEYS for row in rows)
    assert [(r["qualname"], r["fill"], r["done_reason"], r["route"], r["ending"], r["correct"]) for r in rows] == [
        ("total_cents.excess_units", "truncated", "length", "skipped", "incomplete", False),
        ("total_cents.excess_units", "filled", "stop", "skipped", "incomplete", False),
        ("total_cents", "transport", None, "skipped", "transport", False),
    ]
    assert rows[0]["form"] == "holes:expr" and rows[0]["output_tokens"] == 7 and rows[0]["sigma"] == {"total_mutants": None, "killed": None, "minimal_test_count": None}


def test_a_reply_truncated_again_on_its_retry_is_handed_back_as_reply_budget(tmp_path):
    """The one retry is the only one: a second truncation skips the function as ``reply_budget``, for the founder."""
    wire = Wire((EXCESS[:20], "length"), (EXCESS[:30], "length"), (METERED, "stop"))
    out = tmp_path / "play"
    record = contract.play(written(tmp_path, seated("usage-bill.form.json")), out, WRITER, chat=wire)
    assert record["skipped"] == ["reply_budget@total_cents.excess_units"] and len(wire.payloads) == 3
    [handback] = jsonl(out / "handbacks.jsonl")
    assert (handback["ending"], handback["receivers"], handback["evidence"]["fill"]) == ("reply_budget", ["founder"], "truncated")


def test_a_truncated_reply_with_no_larger_allowance_left_is_reply_budget_without_a_retry(tmp_path, monkeypatch):
    monkeypatch.setattr(contract, "_larger_reply", lambda request, record: None)
    wire = Wire((EXCESS[:20], "length"), (METERED, "stop"))
    out = tmp_path / "play"
    record = contract.play(written(tmp_path, seated("usage-bill.form.json")), out, WRITER, chat=wire)
    assert record["skipped"] == ["reply_budget@total_cents.excess_units"] and len(wire.payloads) == 2
    assert jsonl(out / "calls.jsonl")[0]["retry"] == "no_larger_reply"


def test_the_larger_allowance_doubles_within_what_the_window_leaves():
    """Twice the allowance, held to the window less the prompt (a byte a token) and the chat framing; none when no larger
    one fits or the call had none."""
    adaptive = {"write_budget": {"num_predict": 500}, "context": {"maximum": 262_144, "prompt_bytes": 3000}, "payload": {"messages": []}}
    assert contract._larger_reply(adaptive, {}) == 1000
    assert contract._larger_reply({**adaptive, "context": {"maximum": 5000, "prompt_bytes": 3000}}, {}) == 976
    assert contract._larger_reply({**adaptive, "context": {"maximum": 4500, "prompt_bytes": 3000}}, {}) is None
    fixed = {"write_budget": {"num_predict": 500}, "payload": {"messages": [{"role": "user", "content": "x" * 3000}]}}
    assert contract._larger_reply(fixed, {"options": {"num_ctx": 4096}}) is None
    assert contract._larger_reply(fixed, {"options": {}}) == 1000
    assert contract._larger_reply({"write_budget": {"num_predict": None}, "payload": {}}, {}) is None


def test_a_retry_request_is_the_same_call_with_the_larger_allowance_in_a_window_that_fits_it():
    unit = seated("usage-bill.form.json")
    record = contract.MODELS[WRITER]
    first = contract.call_payload(unit, "total_cents.excess_units", record, "ollama")
    retry = contract.call_payload(unit, "total_cents.excess_units", record, "ollama", reply_tokens=50_000)
    assert retry["payload"]["messages"] == first["payload"]["messages"] and retry["payload"]["format"] == first["payload"]["format"]
    assert retry["payload"]["options"]["num_predict"] == 50_000 and retry["write_budget"]["truncated_at"] == first["write_budget"]["num_predict"]
    assert retry["payload"]["options"]["num_ctx"] > first["payload"]["options"]["num_ctx"]


# ── Refused before the call or before Detective ───────────────────────────────────────────────────────────────────


def test_a_reply_identical_to_a_rejected_one_is_refused_before_it_is_filled_and_detective_never_runs(tmp_path):
    wrong = {"holes": {"result": expr("used - included")}}
    wire = Wire((json.dumps(wrong), "stop"), (METERED, "stop"))
    out = tmp_path / "play"
    repairs = {"total_cents.excess_units": {"rejected": [wrong]}}
    record = contract.play(written(tmp_path, seated("usage-bill.form.json")), out, WRITER, chat=wire, repairs=repairs)
    assert (record["outcome"], record["skipped"]) == ("incomplete", ["bad_reply:repeated@total_cents.excess_units"])
    assert contract._find(json.loads((out / "contract.json").read_text()), "total_cents.excess_units")[0]["code"] is None
    assert not list(out.glob("step_*")) and "detective" not in record
    assert jsonl(out / "calls.jsonl")[0]["fill"] == "bad_reply:repeated"
    assert '"rejected"' in wire.payloads[0]["messages"][0]["content"]  # the call was shown what was rejected


def test_a_form_measured_never_to_complete_is_handed_back_to_be_split_and_never_asked(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "route", lambda model_key, record, form, *, sigma=None, regime=None: "decompose" if form == "holes:body" else "call")
    wire = Wire()
    out = tmp_path / "play"
    record = contract.play(written(tmp_path, seated("ranges.form.json")), out, WRITER, chat=wire)
    assert (record["skipped"], record["calls"], wire.payloads) == (["decompose@merge_ranges"], 0, [])
    [handback] = jsonl(out / "handbacks.jsonl")
    assert (handback["ending"], handback["receivers"]) == ("decompose", ["contract_author"])
    assert not (out / "calls.jsonl").exists() and not (out / "calibration.jsonl").exists()


def test_rejected_whole_replies_take_their_labels_out_of_a_single_finite_choice():
    unit = seated("pairs.form.json")
    record = contract.MODELS[WRITER]
    request = contract.call_payload(unit, "read_settings.read_pair", record, "ollama", {"rejected": [{"choices": {"split_at": "first"}}]})
    assert request["payload"]["format"]["properties"]["choices"]["properties"]["split_at"]["enum"] == ["last"]
    both = {"rejected": [{"choices": {"split_at": "first"}}, {"choices": {"split_at": "last"}}]}
    assert contract.call_payload(unit, "read_settings.read_pair", record, "ollama", both) == "no_remaining_choices"


# ── The junction inside the play ──────────────────────────────────────────────────────────────────────────────────


def test_each_function_detective_brings_to_done_is_read_at_its_junction_against_the_pin_file_it_wrote(tmp_path, monkeypatch):
    """The junction reads the pin file the function's converge wrote, relative to the play. Its hand-backs join the
    routed ones in the routed shape, and a play whose junction handed one back is not done."""
    judge = Junctions(True)
    monkeypatch.setattr(junction, "run", judge)
    case = fixture("clamp")
    out = tmp_path / "out"
    out.mkdir()
    record = contract.play(written(tmp_path, case["contract"]), out, WRITER, chat=FakeChat(), runner=Replay.of(case, os.path.realpath(out)))
    assert judge.calls == [(out, "clamp", PIN, WRITER)]
    assert record["junction"] == {"clamp": junction_record(PIN, True)}
    routed = jsonl(out / "handbacks.jsonl")
    assert [list(h) for h in routed] == [["function", "ending", "decision", "doctor", "receivers", "decisions", "evidence"]]
    assert (routed[0]["ending"], routed[0]["decision"], routed[0]["doctor"], routed[0]["receivers"]) == ("intent:contradicts", None, None, ["lead", "sol"])
    assert record["detective"]["functions"]["clamp"]["route"] == "done" and record["done"] is False


def test_a_function_whose_converge_wrote_no_pins_has_no_junction(tmp_path, monkeypatch):
    """grades' ``passes`` settles on its intent tests alone (no pin file); only ``pass_rate`` is read."""
    judge = Junctions(False)
    monkeypatch.setattr(junction, "run", judge)
    case = fixture("grades")
    out = tmp_path / "out"
    out.mkdir()
    record = contract.play(written(tmp_path, case["contract"]), out, WRITER, chat=FakeChat(), runner=Replay.of(case, os.path.realpath(out)))
    assert [call[1] for call in judge.calls] == ["pass_rate"] and set(record["junction"]) == {"pass_rate"}
    assert record["done"] is True


def test_a_calls_row_is_completed_by_what_detective_and_the_junction_made_of_its_function(tmp_path, monkeypatch):
    """σ comes from the function's final converge. A fill is ``correct`` only when its function routed done and the
    junction found nothing against it."""
    case = fixture("clamp")
    for contradicts, route, ending, correct in ((True, "handback", "intent:contradicts", False), (False, "done", "converge:settled", True)):
        monkeypatch.setattr(junction, "run", Junctions(contradicts))
        out = tmp_path / f"out_{contradicts}"
        out.mkdir()
        contract.play(written(tmp_path, reissued_clamp()), out, WRITER, chat=FakeChat(clamp_reply()), runner=Replay.of(case, os.path.realpath(out)))
        [row] = jsonl(out / "calibration.jsonl")
        assert (row["fill"], row["route"], row["ending"], row["correct"]) == ("filled", route, ending, correct)
        assert row["sigma"] == {"total_mutants": 40, "killed": 37, "minimal_test_count": 6}
        assert row["form"] == "ast" and row["model"] == WRITER


# ── Deterministic routing ─────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "ending, step",
    [
        ("intent:contradicts", "code_wrong"),
        ("bad_reply:repeated", "code_wrong"),
        ("intent:not_entailed", "escalate:question"),
        ("intent:cannot_tell", "escalate:intent:cannot_tell"),
        ("intent:unread", "escalate:intent:unread"),
        ("intent:unchecked", "machine_wrong"),
        ("intent:spec_conflict", "escalate:intent:spec_conflict"),
        ("premises:missing", "escalate:premises:missing"),
        ("premises:unconfirmed", "escalate:premises:unconfirmed"),
        ("reply_budget", "escalate:reply_budget"),
        ("decompose", "escalate:decompose"),
        ("audit:fix_failing_test", ""),
        ("transport", ""),
        (None, ""),
    ],
)
def test_each_ending_that_names_its_remedy_is_routed_without_a_model(ending, step):
    assert line.route_handback(ending, None) == step


def test_model_code_that_recursed_without_bound_is_code_wrong_and_another_observer_failure_is_the_receivers():
    """The record Detective printed, measured on 2026-11-12 for a fill that called itself."""
    recursed = {"verdict": "INVALID_MEASUREMENT", "reason": "observer_failed", "detail": "observer_failed:RecursionError (subscription=11)", "exit_code": 3}
    assert line.observer_fault(recursed) == "RecursionError"
    assert line.route_handback("audit:no_decision", recursed) == "code_wrong"
    assert line.route_handback("audit:no_decision", {**recursed, "detail": "observer_failed:OSError"}) == ""
    assert line.route_handback("audit:no_decision", {**recursed, "reason": "cut"}) == ""
    assert line.observer_fault({"code": "fix_failing_test"}) == line.observer_fault("x") == ""


@pytest.mark.parametrize("holes, why", [({"step": "body"}, "decompose"), ({"a": "expr", "b": "stmt"}, "decompose"), ({"a": "expr"}, "ceiling"), (None, "ceiling")])
def test_a_statement_or_body_hole_at_its_ceiling_goes_back_to_be_split(holes, why):
    assert line.ceiling_why({"holes": holes} if holes is not None else None) == why


def test_callees_are_repaired_before_the_functions_that_call_them_unless_their_failure_is_anothers_test():
    records = [{"function": f, "ending": "e", "evidence": "x"} for f in ("outer", "outer.inner", "")]
    order = ["outer.inner", "outer"]
    assert [r["function"] for r in line.repair_order(records, order, set())] == ["", "outer.inner", "outer"]
    assert [r["function"] for r in line.repair_order(records, order, {"outer.inner"})] == ["", "outer", "outer.inner"]


def test_who_receives_each_escalation():
    writer, earlier = ["frontier"], {"f": ["founder"]}
    assert line.escalation_receivers("question", ["contract_author"], writer, earlier) == ["frontier"]
    for why in ("premises:missing", "premises:unconfirmed", "premises:uncompilable:inputs", "intent:spec_conflict"):
        assert line.escalation_receivers(why, ["contract_author"], writer, earlier) == ["frontier"], why
    assert line.escalation_receivers("decompose", None, writer, earlier) == ["frontier"]
    assert line.escalation_receivers("blocked_by:f", ["lead"], writer, earlier) == ["founder"]
    assert line.escalation_receivers("second_machine_fault", ["admission"], writer, earlier) == ["founder"]
    assert line.escalation_receivers("ceiling", ["lead", "sol"], writer, earlier) == ["lead", "sol"]
    assert line.escalation_receivers("ceiling", None, writer, earlier) == ["founder"]


def test_a_reissue_merges_each_derived_test_once_and_shows_the_witness():
    unit = fixture("clamp")["contract"]
    merged = line.with_derived(unit, "clamp", [DERIVED, DERIVED, None])
    assert merged["body"][0]["intent_test"]["derived"] == [DERIVED] and "derived" not in unit["body"][0]["intent_test"]
    assert contract.contract_verdict(merged) == "ok"
    assert line.witness(contradiction()) == {"call": RECORD["call"], "observed": {"returns": "0"}, "expected": "!=0", "clause": JUDGED["clause"]}


# ── The completeness map ──────────────────────────────────────────────────────────────────────────────────────────


def test_the_completeness_map_counts_what_each_kind_of_test_pins_from_detectives_own_credits():
    """The intent suite's kills from the first audit; Detective's own, the kills its converge adds; the residual classes
    from the converge's state."""
    steps = fixture("clamp")["steps"]
    audit, converge = steps[2]["payload"], steps[3]["payload"]
    assert line.completeness(audit, converge, "tests/test_clamp.py", set(), 2) == {
        "behaviours": 40,
        "pinned_by_intent": 32,
        "pinned_by_derived": 0,
        "pinned_by_detective": 5,
        "residual": {"killable": 0, "candidate_equivalent": 3, "crash_only": 2},
        "completion_state": None,
        "open_questions": 2,
    }
    by_derived = {"function_basis": {"admitted": [
        {"test": "tests/test_clamp.py::test_clamp", "discharged": {"mutation_dims": ["A", "B"]}},
        {"test": "tests/test_clamp.py::test_clamp_derived_0", "discharged": {"mutation_dims": ["C"]}},
        {"test": "tests/test_clamp_asked.py::test_asked", "discharged": {"mutation_dims": ["D"]}},
    ]}, "total_mutants": 9}
    got = line.completeness(by_derived, None, "tests/test_clamp.py", {"test_clamp_derived_0"}, 0)
    assert (got["behaviours"], got["pinned_by_intent"], got["pinned_by_derived"], got["pinned_by_detective"], got["residual"]) == (9, 2, 1, None, None)


def test_a_function_never_measured_has_every_count_unknown():
    assert line.completeness(None, None, "tests/test_x.py", set(), 1) == dict.fromkeys(line.COMPLETENESS_KEYS[:-1]) | {"open_questions": 1}


def test_a_candidate_equivalent_only_converge_is_unknown_not_complete():
    """Detective's three-valued verdict reaches the line as the function's completion_state. A converge whose only
    survivor is candidate-equivalent is "unknown" (its residual keeps the class), never "complete"; a converge that
    carries no verdict reads None."""
    state = {"killable": [], "candidate_equivalent": ["OUTPUT_e"], "proven_equivalent": [], "crash_only": [], "history_dependent": [], "step_budget_divergent": []}
    converge = {"total_mutants": 9, "decision": {"state": state}, "completion_state": "unknown"}
    got = line.completeness(None, converge, "tests/test_x.py", set(), 0)
    assert (got["completion_state"], got["residual"]["candidate_equivalent"], got["residual"]["killable"]) == ("unknown", 1, 0)
    assert line.completeness(None, {**converge, "completion_state": "complete"}, "tests/test_x.py", set(), 0)["completion_state"] == "complete"
    assert line.completeness(None, {k: v for k, v in converge.items() if k != "completion_state"}, "tests/test_x.py", set(), 0)["completion_state"] is None


def test_open_questions_are_the_asks_a_junction_left_and_the_derived_tests_awaiting_confirmation():
    """A derived test a model judge proposed awaits the teacher; one computed from confirmed premises does not."""
    node = {"intent_test": {"derived": [JUDGE_DERIVED, JUDGE_DERIVED, DERIVED]}}
    asked = {"handbacks": [{"ending": "intent:not_entailed"}, {"ending": "intent:contradicts"}]}
    assert line.open_questions(node, asked) == 3 and line.open_questions({}, None) == 0
    assert line.open_questions({"intent_test": {"derived": [DERIVED]}}, None) == 0


# ── The μ⁻ survivors, surfaced (docs/BUILD.md §B2) ───────────────────────────────────────────────────────────────────

STATE_NAMES = ("killable", "candidate_equivalent", "proven_equivalent", "crash_only", "history_dependent", "step_budget_divergent")


def converge_of(function: str, state: dict, witnesses: dict | None = None) -> dict:
    """A settled two-sign converge payload for ``function``, crafted as in test_residual.py: the state's lists (the rest
    empty), the killable witnesses, and a function basis naming every mutant of the state. Every witnessed mutant here is a
    μ⁻ survivor, so its verdict carries the sign the lower emits: negative, with the representative operator none."""
    full = {name: [] for name in STATE_NAMES} | state
    verdicts = [
        {"mutant_id": m, "killable": True, "witness": w, "polarity": "negative", "operator": "none", "mode": "return_none"}
        for m, w in (witnesses or {}).items()
    ]
    return {
        "function": function,
        "policy_id": "10+neg.test",
        "decision": {"state": full},
        "survivor_report": {"verdicts": verdicts, "unclassified": []},
        "function_basis": {"obligations": {"mutation_dims": [m for name in STATE_NAMES for m in full[name]]}},
    }


def cert_of(standing: str, candidate_equivalent: tuple = (), crash_class: tuple = ()) -> dict:
    return {"standing": standing, "modulo": {"candidate_equivalent": list(candidate_equivalent), "crash_class": list(crash_class)}}


def play_folder(root: Path, converges: list, certs: dict) -> Path:
    """A play folder as Detective leaves it: one ``step_NN_converge.txt`` per converge run, and the certificate store."""
    store = root / "tests" / "detective"
    store.mkdir(parents=True)
    for number, payload in enumerate(converges, start=1):
        (root / f"step_{number:02d}_converge.txt").write_text(json.dumps(payload))
    (store / "certificates.json").write_text(json.dumps(certs))
    return root


def test_a_settled_converge_with_a_mu_minus_survivor_gives_it_with_its_witness_as_a_fact():
    fact = {"args": [-5, -1, -10], "original": "-1", "mutant": "None", "state_pins": None}
    converge = converge_of("f.py::f", {"killable": ["OUTPUT_deadbeef", "BOUNDARY_11afab2a"]}, {"OUTPUT_deadbeef": fact})
    entry = line._negative_survivor_entry(converge, {"f.py::f": cert_of("incomplete")}, "f.py::f")
    assert entry == {"standing": "incomplete", "survivors": [{"mutant_id": "OUTPUT_deadbeef", "verdict_class": "killable", "witness": fact, "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"]}]}
    assert isinstance(entry["survivors"][0]["witness"], dict)


def test_a_positive_only_converge_has_no_survivors_and_takes_its_standing_from_the_cert():
    converge = converge_of("f.py::f", {"candidate_equivalent": ["BOUNDARY_b"]})
    assert line._negative_survivor_entry(converge, {"f.py::f": cert_of("complete", ("BOUNDARY_b",))}, "f.py::f") == {"standing": "complete", "survivors": []}


def test_a_function_not_measured_this_run_is_unmeasured_whatever_the_certs_say():
    assert line._negative_survivor_entry(None, {"f.py::f": cert_of("complete")}, "f.py::f") == {"standing": "unmeasured", "survivors": []}
    assert line._negative_survivor_entry([], {}, "f.py::f") == {"standing": "unmeasured", "survivors": []}


def test_a_converge_with_no_settled_decision_state_is_unparsed_when_its_cert_is_present():
    certs = {"f.py::f": cert_of("complete")}
    assert line._negative_survivor_entry({"function": "f.py::f", "policy_id": "p"}, certs, "f.py::f") == {"standing": "unparsed", "survivors": []}
    assert line._negative_survivor_entry({"function": "f.py::f", "policy_id": "p", "decision": {"state": None}}, certs, "f.py::f") == {"standing": "unparsed", "survivors": []}


def test_a_key_the_cert_store_does_not_hold_is_deferred():
    assert line._negative_survivor_entry(converge_of("f.py::f", {}), {}, "f.py::f") == {"standing": "deferred", "survivors": []}
    assert line._negative_survivor_entry(converge_of("f.py::f", {}), {"g.py::g": cert_of("complete")}, "f.py::f") == {"standing": "deferred", "survivors": []}


def test_a_modulo_disagreeing_with_the_state_or_a_cert_without_modulo_is_deferred_not_a_crash():
    settled = converge_of("f.py::f", {"candidate_equivalent": ["BOUNDARY_b"]})
    assert line._negative_survivor_entry(settled, {"f.py::f": cert_of("complete")}, "f.py::f") == {"standing": "deferred", "survivors": []}
    assert line._negative_survivor_entry(converge_of("f.py::f", {}), {"f.py::f": {"standing": "complete"}}, "f.py::f") == {"standing": "deferred", "survivors": []}


def test_a_structurally_malformed_converge_is_deferred_not_a_crash():
    """A present-but-null or list ``decision`` raises AttributeError in the residual; a null ``function_basis`` raises
    TypeError. Each of the three is deferred, and none escapes."""
    certs = {"f.py::f": cert_of("complete")}
    base = converge_of("f.py::f", {})
    for converge in ({**base, "decision": None}, {**base, "decision": []}, {**base, "function_basis": None}):
        assert line._negative_survivor_entry(converge, certs, "f.py::f") == {"standing": "deferred", "survivors": []}


def test_a_mu_minus_entry_round_trips_through_json_unchanged():
    converge = converge_of("f.py::f", {"killable": ["OUTPUT_deadbeef"]}, {"OUTPUT_deadbeef": {"args": [-5, -1, -10], "original": "-1", "mutant": "None", "state_pins": None}})
    entry = line._negative_survivor_entry(converge, {"f.py::f": cert_of("incomplete")}, "f.py::f")
    assert json.loads(json.dumps(entry)) == entry


def test_a_mu_minus_witness_carries_its_state_pins_as_json_lists_of_pairs():
    """The B2 mapping of a witness's ``state_pins``: a tuple of pairs in the residual, a list of two-element lists in the
    entry, so the entry round-trips through JSON unchanged."""
    fact = {"args": [2], "original": "2", "mutant": "None", "state_pins": [["n", "2"]]}
    converge = converge_of("f.py::f", {"killable": ["OUTPUT_deadbeef"]}, {"OUTPUT_deadbeef": fact})
    entry = line._negative_survivor_entry(converge, {"f.py::f": cert_of("incomplete")}, "f.py::f")
    assert entry["survivors"][0]["witness"] == fact
    assert json.loads(json.dumps(entry)) == entry


def test_each_mu_minus_survivor_means_its_operators_description_and_never_its_verdicts_diff_summary():
    """``meaning`` is ``OUTPUT_OPERATORS[operator]`` of the survivor's own verdict entry, and each survivor carries that
    ``operator``. A ``diff_summary`` on the verdict is not read, and an operator the table does not name gives ``""``."""
    converge = converge_of("f.py::f", {"killable": ["OUTPUT_a"], "candidate_equivalent": ["OUTPUT_b", "OUTPUT_c"]}, {"OUTPUT_a": {"args": [1], "original": "7", "mutant": "0", "state_pins": None}})
    converge["survivor_report"]["verdicts"] = [
        {"mutant_id": "OUTPUT_a", "killable": True, "witness": {"args": [1], "original": "7", "mutant": "0", "state_pins": None}, "polarity": "negative", "operator": "const", "mode": "return_const", "diff_summary": "DIFF_A"},
        {"mutant_id": "OUTPUT_b", "killable": False, "witness": None, "polarity": "negative", "operator": "none", "mode": "return_none", "diff_summary": "DIFF_B"},
        {"mutant_id": "OUTPUT_c", "killable": False, "witness": None, "polarity": "negative", "operator": "unlisted", "mode": "return_unlisted", "diff_summary": "DIFF_C"},
    ]
    entry = line._negative_survivor_entry(converge, {"f.py::f": cert_of("incomplete", ("OUTPUT_b", "OUTPUT_c"))}, "f.py::f")
    assert [(s["mutant_id"], s["operator"], s["meaning"]) for s in entry["survivors"]] == [
        ("OUTPUT_a", "const", contract.OUTPUT_OPERATORS["const"]),
        ("OUTPUT_b", "none", contract.OUTPUT_OPERATORS["none"]),
        ("OUTPUT_c", "unlisted", ""),
    ]


def test_a_survivor_with_no_usable_verdict_is_kept_unresolved_and_never_crashes_or_defers():
    """A ``verdicts`` key that is missing, a ``verdicts`` that is not a list, and a non-dict entry each leave the state-list
    survivor in the residual with an unknown sign (polarity, operator and mode ""): never a crash, never a deferral of the
    function. An unknown sign is not negative, so the μ⁻ record is complete and empty: the survivor is not claimed μ⁻."""
    base = converge_of("f.py::f", {"candidate_equivalent": ["OUTPUT_b"]})
    certs = {"f.py::f": cert_of("complete", ("OUTPUT_b",))}
    reports = (
        {"unclassified": []},
        {"verdicts": "x", "unclassified": []},
        {"verdicts": ["junk", {"mutant_id": "OUTPUT_b", "diff_summary": None}], "unclassified": []},
    )
    for report in reports:
        payload = {**base, "survivor_report": report}
        kept = residual.residual(payload, certs, "f.py::f").survivors
        assert [(s.mutant_id, s.polarity, s.verdict_class) for s in kept] == [("OUTPUT_b", "", "candidate_equivalent")]
        assert line._negative_survivor_entry(payload, certs, "f.py::f") == {"standing": "complete", "survivors": []}


def test_a_corrupt_operator_reads_as_unknown_and_never_escapes_the_negative_record():
    """A verdict whose ``operator`` is not a string (a list) is an unknown operator: the μ⁻ survivor is still built, with
    operator and meaning "", and nothing raises out of the negative record."""
    converge = converge_of("f.py::f", {"killable": ["OUTPUT_x"]})
    converge["survivor_report"]["verdicts"] = [
        {"mutant_id": "OUTPUT_x", "killable": True, "witness": {"args": [1], "original": "2", "mutant": "-2", "state_pins": None}, "polarity": "negative", "operator": ["x"], "mode": "return_none"},
    ]
    entry = line._negative_survivor_entry(converge, {"f.py::f": cert_of("incomplete")}, "f.py::f")
    assert entry == {"standing": "incomplete", "survivors": [{"mutant_id": "OUTPUT_x", "verdict_class": "killable", "witness": {"args": [1], "original": "2", "mutant": "-2", "state_pins": None}, "operator": "", "meaning": ""}]}


def test_an_unclassified_mu_minus_survivor_is_kept_with_its_clean_id_and_operator_and_a_mu_plus_one_is_not():
    """The guardrail: the unclassified survivors of the recorded orders_failing run's shape, three μ⁻ and one μ⁺, read through
    their sign records. The negative record keeps the three, each under its clean id with its operator and that operator's
    meaning, and drops the μ⁺ one."""
    converge = converge_of("f.py::f", {})
    converge["survivor_report"] = {
        "verdicts": [],
        "unclassified": [
            "OUTPUT_baedfc3e: return value -> None (does any test pin that the output exists?)",
            "ARITHMETIC_1af49b17: replace arithmetic operator",
            "OUTPUT_65bdcbf4: return value -> 0 (does the output depend on the input?)",
            "OUTPUT_dd3b88e0: return value -> first argument (is the output a non-trivial transform?)",
        ],
        "unclassified_signs": [
            {"mutant_id": "OUTPUT_baedfc3e", "polarity": "negative", "operator": "none", "mode": "return_none"},
            {"mutant_id": "ARITHMETIC_1af49b17", "polarity": "positive", "operator": "", "mode": ""},
            {"mutant_id": "OUTPUT_65bdcbf4", "polarity": "negative", "operator": "const", "mode": "return_const"},
            {"mutant_id": "OUTPUT_dd3b88e0", "polarity": "negative", "operator": "id", "mode": "return_identity"},
        ],
    }
    entry = line._negative_survivor_entry(converge, {"f.py::f": cert_of("incomplete")}, "f.py::f")
    assert entry == {"standing": "incomplete", "survivors": [
        {"mutant_id": "OUTPUT_baedfc3e", "verdict_class": "unclassified", "witness": None, "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"]},
        {"mutant_id": "OUTPUT_65bdcbf4", "verdict_class": "unclassified", "witness": None, "operator": "const", "meaning": contract.OUTPUT_OPERATORS["const"]},
        {"mutant_id": "OUTPUT_dd3b88e0", "verdict_class": "unclassified", "witness": None, "operator": "id", "meaning": contract.OUTPUT_OPERATORS["id"]},
    ]}


def test_each_function_reads_its_converge_and_cert_from_the_folder_that_measured_it(tmp_path):
    """Two functions in two folders. Each folder also holds the other function's cert with the same modulo and the opposite
    standing, so a read from the wrong folder would change the standing reported."""
    final = seated("usage-bill.form.json")
    keys = dict(contract.detective_targets(final))
    x, y = "total_cents", "total_cents.excess_units"
    first = play_folder(tmp_path / "round_00", [converge_of(keys[x], {"killable": ["OUTPUT_ax"]}, {"OUTPUT_ax": {"args": [1, 2], "original": "7", "mutant": "None", "state_pins": None}})], {keys[x]: cert_of("complete"), keys[y]: cert_of("complete")})
    second = play_folder(tmp_path / "round_01", [converge_of(keys[y], {"killable": ["OUTPUT_by"]}, {"OUTPUT_by": {"args": [3], "original": "2", "mutant": "None", "state_pins": None}})], {keys[y]: cert_of("incomplete"), keys[x]: cert_of("incomplete")})
    assert line.negative_survivors_map(final, {x: first, y: second}) == {
        x: {"standing": "complete", "survivors": [{"mutant_id": "OUTPUT_ax", "verdict_class": "killable", "witness": {"args": [1, 2], "original": "7", "mutant": "None", "state_pins": None}, "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"]}]},
        y: {"standing": "incomplete", "survivors": [{"mutant_id": "OUTPUT_by", "verdict_class": "killable", "witness": {"args": [3], "original": "2", "mutant": "None", "state_pins": None}, "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"]}]},
    }


def test_the_last_converge_step_of_a_function_is_the_one_read(tmp_path):
    final = seated("usage-bill.form.json")
    keys = dict(contract.detective_targets(final))
    folder = play_folder(
        tmp_path / "round_00",
        [converge_of(keys["total_cents"], {"killable": ["OUTPUT_old"]}, {"OUTPUT_old": {"args": [9], "original": "2", "mutant": "None", "state_pins": None}}), converge_of(keys["total_cents"], {"killable": ["OUTPUT_new"]}, {"OUTPUT_new": {"args": [7], "original": "2", "mutant": "None", "state_pins": None}})],
        {keys["total_cents"]: cert_of("complete")},
    )
    assert line.negative_survivors_map(final, {"total_cents": folder}) == {
        "total_cents": {"standing": "complete", "survivors": [{"mutant_id": "OUTPUT_new", "verdict_class": "killable", "witness": {"args": [7], "original": "2", "mutant": "None", "state_pins": None}, "operator": "none", "meaning": contract.OUTPUT_OPERATORS["none"]}]},
        "total_cents.excess_units": {"standing": "unmeasured", "survivors": []},
    }


def test_a_contract_the_harness_cannot_play_has_no_negative_survivors(tmp_path):
    assert line.negative_survivors_map({}, {}) == {}
    assert line.negative_survivors_map({"format": "not-a-contract"}, {"total_cents": tmp_path}) == {}


# ── The fenceless candidate's standing (the 2026-12-29 rulings; slice 5.1-U1) ────────────────────────────────────────


def test_a_measured_empty_negative_channel_is_measured_complete():
    """The μ⁻ policy ran (``+neg``), no μ⁻ survivor is left, and the certificate is complete."""
    assert line.negative_standing_of(converge_of("f.py::f", {}), {"f.py::f": cert_of("complete")}, "f.py::f") == "measured_complete"


def test_a_vacuous_negative_channel_with_no_output_mutant_is_measured_complete():
    """No OUTPUT mutant at all (nothing forbiddable): zero is a substantive, vacuous complete, not an unknown."""
    converge = converge_of("f.py::f", {})
    assert not any(m.startswith("OUTPUT_") for m in converge["function_basis"]["obligations"]["mutation_dims"])
    assert line.negative_standing_of(converge, {"f.py::f": cert_of("complete")}, "f.py::f") == "measured_complete"


def test_output_mutants_all_killed_is_measured_complete():
    """OUTPUT mutants exist and every one is killed (none in a state list): a measured-empty complete."""
    converge = converge_of("f.py::f", {})
    converge["function_basis"]["obligations"]["mutation_dims"] = ["OUTPUT_killed_a", "OUTPUT_killed_b"]
    assert line.negative_standing_of(converge, {"f.py::f": cert_of("complete")}, "f.py::f") == "measured_complete"


def test_an_untriaged_mu_minus_survivor_keeps_the_candidate_unknown():
    fact = {"args": [-5], "original": "-1", "mutant": "None", "state_pins": None}
    converge = converge_of("f.py::f", {"killable": ["OUTPUT_deadbeef"]}, {"OUTPUT_deadbeef": fact})
    assert line.negative_standing_of(converge, {"f.py::f": cert_of("incomplete")}, "f.py::f") == "unknown"


def test_a_converge_without_the_mu_minus_policy_is_unknown():
    """No ``+neg`` in the policy id: the μ⁻ never ran, so an empty channel is unmeasured, not complete."""
    converge = {**converge_of("f.py::f", {}), "policy_id": "10.test"}
    assert line.negative_standing_of(converge, {"f.py::f": cert_of("complete")}, "f.py::f") == "unknown"


def test_a_missing_payload_or_certificate_or_incomplete_certificate_is_unknown_and_never_raises():
    certs = {"f.py::f": cert_of("complete")}
    assert line.negative_standing_of(None, certs, "f.py::f") == "unknown"
    assert line.negative_standing_of(converge_of("f.py::f", {}), {}, "f.py::f") == "unknown"
    assert line.negative_standing_of(converge_of("f.py::f", {}), {"f.py::f": cert_of("incomplete")}, "f.py::f") == "unknown"
    base = converge_of("f.py::f", {})
    for converge in ({**base, "decision": None}, {**base, "function_basis": None}):
        assert line.negative_standing_of(converge, certs, "f.py::f") == "unknown"


def test_the_standing_map_reads_only_fenceless_functions_from_the_folder_that_measured_them(tmp_path):
    """Fenced functions (an OUTPUT cover) have no standing here. A fenceless function reads its converge from the folder
    that measured it; an unmeasured one is unknown."""
    final = seated("usage-bill.form.json")
    names = {q for q, _k in contract.detective_targets(final)}
    fenced = {q for q in names if any(c["category"] == "OUTPUT" for c in contract._find(final, q)[0]["intent_test"]["covers"])}
    assert set(line.negative_standing_map(final, {})) == names - fenced
    assert set(line.negative_standing_map(final, {}).values()) <= {"unknown"}
    for qualname, _key in contract.detective_targets(final):
        node = contract._find(final, qualname)[0]
        node["intent_test"]["covers"] = [c for c in node["intent_test"]["covers"] if c["category"] != "OUTPUT"]
    keys = dict(contract.detective_targets(final))
    x, y = "total_cents", "total_cents.excess_units"
    folder = play_folder(tmp_path / "round_00", [converge_of(keys[x], {})], {keys[x]: cert_of("complete"), keys[y]: cert_of("complete")})
    assert line.negative_standing_map(final, {x: folder}) == {x: "measured_complete", y: "unknown"}
    assert line.negative_standing_map({}, {}) == {}


# ── The production line, scripted end to end ─────────────────────────────────────────────────────────────────────


@pytest.fixture
def no_receiver(monkeypatch):
    """The receiver must not be asked: every step in these lines is decided by its ending."""
    monkeypatch.setattr(run, "invoke", lambda *args, **kwargs: pytest.fail("the receiver was asked"))


def test_a_contradiction_is_reissued_with_its_witness_and_the_computed_test_needs_no_confirmation(tmp_path, monkeypatch, no_receiver):
    """Round 0's fill reaches done, and its junction's premises refute a pin. The line reissues without the receiver.
    It merges the derived test into the contract and shows the witness and the rejected reply. Round 1 reaches done with
    its junction clear. The derived test was computed from confirmed premises, so it asks the teacher nothing: no
    questions are written, and the unit goes to admission."""
    judge = Junctions(True, False)
    monkeypatch.setattr(junction, "run", judge)
    admitted = []
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: admitted.append(args) or {"outcome": "checked"})
    monkeypatch.setattr(answer, "questions", lambda *args: pytest.fail("a computed derived test was asked"))
    case = fixture("clamp")
    out = tmp_path / "run"
    chat = FakeChat(WRONG_CLAMP, clamp_reply())
    runner = Rounds(out, lambda root: Replay.of(case, root), lambda root: Replay.of(case, root))
    got = line.execute_line(written(tmp_path, reissued_clamp()), out, WRITER, "local", 2, contract_writer="frontier", chat=chat, runner=runner)

    assert [(r["function"], r["ending"], r["decision"], r["step"], r["by"]) for r in got["rounds"]] == [("clamp", "intent:contradicts", "code_wrong", "reissue", "ending")]
    shown = json.loads(chat.payloads[1]["messages"][0]["content"])["repair"]
    assert shown["witnesses"] == [line.witness(contradiction())] and shown["rejected"] == [json.loads(WRONG_CLAMP)]
    assert "request" not in json.dumps(shown)
    final = out / "round_01" / "contract.json"
    assert json.loads(final.read_text())["body"][0]["intent_test"]["derived"] == [DERIVED]
    assert (got["outcome"], got["admission"], admitted) == ("done", {"outcome": "checked"}, [(out / "round_01", None, WRITER)])
    assert got["completeness"] == {"clamp": {"behaviours": 40, "pinned_by_intent": 32, "pinned_by_derived": 0, "pinned_by_detective": 5, "residual": {"killable": 0, "candidate_equivalent": 3, "crash_only": 2}, "completion_state": None, "open_questions": 0}}
    rows = [jsonl(out / f"round_{i:02d}" / "calibration.jsonl") for i in (0, 1)]
    assert [(r["route"], r["ending"], r["correct"]) for [r] in rows] == [("handback", "intent:contradicts", False), ("done", "converge:settled", True)]
    assert json.loads((out / "line.json").read_text()) == got
    assert set(got["negative_survivors"]) == {"clamp"} and set(got["negative_survivors"]["clamp"]) == {"standing", "survivors"}
    assert line.do_this(got).startswith("DO THIS: place the checked unit")


def clamp_line_with_survivors(tmp_path, monkeypatch, survivors):
    """The clamp line of the contradiction test above (zero open questions, admission-ready), with the μ⁻ survivors of its
    function given. The replayed clamp certificate carries no ``modulo``, so the real map would read this function's
    survivors as deferred; the map is the seam here, and the rest of the line is the real one."""
    monkeypatch.setattr(junction, "run", Junctions(True, False))
    monkeypatch.setattr(run, "invoke", lambda *args, **kwargs: pytest.fail("the receiver was asked"))
    monkeypatch.setattr(line, "negative_survivors_map", lambda final, measured: {"clamp": {"standing": "complete", "survivors": survivors}})
    admitted = []
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: admitted.append(args) or {"outcome": "checked"})
    case = fixture("clamp")
    out = tmp_path / "run"
    chat = FakeChat(WRONG_CLAMP, clamp_reply())
    runner = Rounds(out, lambda root: Replay.of(case, root), lambda root: Replay.of(case, root))
    got = line.execute_line(written(tmp_path, reissued_clamp()), out, WRITER, "local", 2, contract_writer="frontier", chat=chat, runner=runner)
    return got, out, admitted


def test_a_dispositionable_mu_minus_survivor_with_no_open_question_writes_questions_json_and_stops_before_admission(tmp_path, monkeypatch):
    """A candidate-equivalent μ⁻ survivor is the person's to settle. With no ask or confirm open and the unit otherwise
    admission-ready, the line writes questions.json with one fence for it (its id, verdict class, meaning and witness),
    takes the ``questions`` outcome, and never attempts admission."""
    survivor = {"mutant_id": "OUTPUT_e5ddc035", "verdict_class": "candidate_equivalent", "meaning": "- x >= 5\n+ x > 5", "witness": None}
    got, out, admitted = clamp_line_with_survivors(tmp_path, monkeypatch, [survivor])
    assert (got["outcome"], got["questions"], got["contract"], admitted) == ("questions", str(out / "questions.json"), str(out / "round_01" / "contract.json"), [])
    assert json.loads((out / "questions.json").read_text())["questions"] == [{"id": "q0", "kind": "fence", "function": "clamp", **survivor}]
    assert json.loads((out / "line.json").read_text()) == got


def test_instrument_gaps_alone_raise_no_question_and_the_admission_path_stays_reachable(tmp_path, monkeypatch):
    """A crash, history, step-budget or unclassified survivor is an instrument gap, not the person's call: with only such
    survivors the line writes no questions.json and reaches admission as it does with no survivors at all."""
    gaps = [
        {"mutant_id": "OUTPUT_x", "verdict_class": "crash_only", "meaning": "", "witness": None},
        {"mutant_id": "OUTPUT_y", "verdict_class": "history_dependent", "meaning": "", "witness": None},
        {"mutant_id": "OUTPUT_z", "verdict_class": "step_budget_divergent", "meaning": "", "witness": None},
        {"mutant_id": "OUTPUT_w", "verdict_class": "unclassified", "meaning": "", "witness": None},
    ]
    got, out, admitted = clamp_line_with_survivors(tmp_path, monkeypatch, gaps)
    assert (got["outcome"], got["admission"], admitted) == ("done", {"outcome": "checked"}, [(out / "round_01", None, WRITER)])
    assert not (out / "questions.json").exists()


def test_the_line_writes_the_derived_standing_into_the_play_record_of_the_folder_it_admits(tmp_path, monkeypatch):
    """The line derives each fenceless function's standing over its final converge and writes it into the play record of
    the folder it admits: admission reads that record, never line.json."""
    monkeypatch.setattr(line, "negative_standing_map", lambda final, measured: {"clamp": "measured_complete"})
    got, out, admitted = clamp_line_with_survivors(tmp_path, monkeypatch, [])
    assert got["outcome"] == "done" and admitted == [(out / "round_01", None, WRITER)]
    assert json.loads((out / "round_01" / "play.json").read_text())["negative_standing"] == {"clamp": "measured_complete"}


def test_a_witness_no_premise_decides_stops_the_line_for_the_teacher(tmp_path, monkeypatch, no_receiver):
    """A pin no confirmed premise decides is the teacher's question: the function goes up as ``question``, with no
    round, questions.json is written of the filled snapshot it was asked of, the outcome is ``questions``, and
    admission is never attempted."""
    undecided = {"function": "clamp", "ending": decisions.INTENT_NOT_ENTAILED, "evidence": {"record": RECORD, "judged": {"verdict": "not_entailed", "expected": None, "clause": None, "by": []}}, "receivers": ["contract_author"], "decisions": list(decisions.RECEIVER_DECISIONS)}

    def asks(unit, unit_contract, qualname, pin_file, writer_key, chat=None, eng=None):
        return {**junction_record(pin_file, False), "judged": {"r0": undecided["evidence"]["judged"]}, "handbacks": [undecided]}

    monkeypatch.setattr(junction, "run", asks)
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: pytest.fail("admission was attempted with a question open"))
    seen = []

    def questions(unit, path, junctions, negative_survivors=None):
        seen.append((path, junctions))
        return {"format": "uroboros.questions/1", "contract": path, "contract_digest": contract.contract_digest(unit), "questions": []}

    monkeypatch.setattr(answer, "questions", questions)
    case = fixture("clamp")
    out = tmp_path / "run"
    got = line.execute_line(written(tmp_path, reissued_clamp()), out, WRITER, "local", 2, contract_writer="frontier", chat=FakeChat(clamp_reply()), runner=Rounds(out, lambda root: Replay.of(case, root)))
    final = out / "round_00" / "contract.json"
    assert (got["outcome"], got["rounds"], [(e["function"], e["why"], e["receivers"]) for e in got["escalated"]]) == ("questions", [], [("clamp", "question", ["frontier"])])
    assert (got["contract"], got["questions"]) == (str(final), str(out / "questions.json"))
    assert seen[0][0] == str(final) and seen[0][1]["clamp"]["handbacks"] == [undecided]
    block = line.do_this(got)
    assert f"uv run uroboros answer {final} {out / 'questions.json'} ANSWERS.json --out NEXT.json" in block and "frontier" in block


def test_premises_the_teacher_has_not_confirmed_stop_the_line_before_any_call(tmp_path, monkeypatch):
    """Strict, by the owner's decision: no fallback. Each function whose premises are missing, unconfirmed (never, or
    edited since) or do not compile goes up to the contract writer with its premises state as its why, and the unit
    is never played: no write call, no Detective, no admission. DO THIS names the confirmation step."""
    monkeypatch.setattr(contract, "play", lambda *args, **kwargs: pytest.fail("a unit without confirmed premises was played"))
    unit = seated("usage-bill.form.json")
    contract._find(unit, "total_cents")[0]["premises"]["relations"][0]["clause"] = "edited after the teacher confirmed"
    del contract._find(unit, "total_cents.excess_units")[0]["premises"]
    out = tmp_path / "line"
    got = line.execute_line(written(tmp_path, unit), out, WRITER, "local", 2, contract_writer="frontier", chat=Wire())
    assert [(e["function"], e["why"], e["receivers"]) for e in got["escalated"]] == [
        ("total_cents.excess_units", "premises:missing", ["frontier"]),
        ("total_cents", "premises:unconfirmed", ["frontier"]),
    ]
    assert (got["outcome"], got["rounds"], got["played"], got["contract"]) == ("escalated", [], None, str(tmp_path / "contract.json"))
    assert got["negative_survivors"] == {}
    assert "is stale" in got["escalated"][1]["detail"] and got["escalated"][0]["detail"].startswith("the function states no premises")
    assert json.loads((out / "line.json").read_text()) == got and not list(out.glob("round_*"))
    block = line.do_this(got)
    assert f"uv run uroboros premises {tmp_path / 'contract.json'} --confirm --by WHO --kind person|model [--model M] --call ID --out NEXT.json" in block
    assert "write its premises in the form" in block and "frontier" in block
    assert line.premises_unready(seated("usage-bill.form.json")) == [] and line.premises_unready({"body": []}) == []


def test_confirmed_premises_that_slip_against_an_edited_contract_stop_the_line_before_any_call(tmp_path, monkeypatch):
    """The authoring gate reruns on the line. A contract edited after ``seat`` (here an intent test now expecting the
    wrong total) keeps its confirmation, since the intent tests are not in the restatement, but its premises' own
    reference now fails that test: the slip goes up to the contract writer before any call, and nothing is played."""
    monkeypatch.setattr(contract, "play", lambda *args, **kwargs: pytest.fail("a unit with an authoring slip was played"))
    unit = seated("usage-bill.form.json")
    node = contract._find(unit, "total_cents")[0]
    node["intent_test"]["source"] = node["intent_test"]["source"] + "\n\ndef test_total_cents_edited():\n    assert total_cents(15, 9, 12, 125) == 999\n"
    out = tmp_path / "line"
    got = line.execute_line(written(tmp_path, unit), out, WRITER, "local", 2, contract_writer="frontier", chat=Wire())
    assert [(e["function"], e["why"], e["receivers"]) for e in got["escalated"]] == [("total_cents", "premises:intent_unsatisfied:test_total_cents_edited", ["frontier"])]
    assert (got["outcome"], got["rounds"], got["played"]) == ("escalated", [], None) and not list(out.glob("round_*"))


def test_model_code_that_recursed_forever_is_reissued_without_the_receiver_and_admitted(tmp_path, monkeypatch, no_receiver):
    """Round 0's audit cannot observe the fill (observer_failed:RecursionError, as the real engine prints it). The line
    reissues it as code_wrong, round 1 reaches done with its junction clear, and the unit goes to admission."""
    monkeypatch.setattr(junction, "run", Junctions(False))
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: {"outcome": "checked"})
    case = fixture("clamp")
    out = tmp_path / "run"
    recursed = {"verdict": "INVALID_MEASUREMENT", "reason": "observer_failed", "detail": "observer_failed:RecursionError (subscription=11)", "exit_code": 3, "exit_meaning": "invalid_measurement_rerun"}

    def failing(root):
        audit = crafted(["audit", "clamp.py::clamp", "--project-root", root, "--two-sign", "--json"], recursed, exit_code=3)
        return Replay([result(case["steps"][0], root), result(case["steps"][1], root), audit, doctor_step(root, "clamp.py::clamp")])

    chat = FakeChat(WRONG_CLAMP, clamp_reply())
    got = line.execute_line(written(tmp_path, reissued_clamp()), out, WRITER, "local", 2, chat=chat, runner=Rounds(out, failing, lambda root: Replay.of(case, root)))
    assert [(r["ending"], r["step"], r["by"]) for r in got["rounds"]] == [("audit:no_decision", "reissue", "ending")]
    assert (got["outcome"], got["escalated"], got["admission"]) == ("done", [], {"outcome": "checked"})
    assert set(got["completeness"]["clamp"]) == set(line.COMPLETENESS_KEYS)


def test_a_fill_that_names_its_own_function_is_refused_before_detective_and_reissued(tmp_path):
    """Scenario S3's fill, ``merged = merge_ranges(ranges)`` inside merge_ranges, which once reached Detective as an
    observer failure (``observer_failed:RecursionError``): since a hole can name only what is in its scope (item 9) it
    is refused at fill, before Detective runs, and the ending routes as a code fault, with no receiver."""
    recursing = {"holes": {"step": stmts("merged = merge_ranges(ranges)")}}
    out = tmp_path / "play"
    record = contract.play(written(tmp_path, seated("ranges.form.json")), out, WRITER, chat=Wire((json.dumps(recursing), "stop")))
    [handback] = jsonl(out / "handbacks.jsonl")
    assert (record["outcome"], handback["function"], handback["ending"]) == ("incomplete", "merge_ranges", "bad_reply:scope:merge_ranges")
    assert not list(out.glob("step_*"))
    assert line.route_handback(handback["ending"], handback["decision"]) == "code_wrong"
    assert line.route_handback("bad_reply:policy", None) == ""


# ── DO THIS ───────────────────────────────────────────────────────────────────────────────────────────────────────


def test_do_this_names_the_outcome_the_next_command_and_who_runs_it():
    escalated = {
        "outcome": "escalated",
        "played": "RUN/round_02",
        "contract": "RUN/reissue_02.json",
        "escalated": [
            {"function": "merge_ranges", "why": "decompose", "receivers": ["frontier"]},
            {"function": "outer", "why": "blocked_by:merge_ranges", "receivers": ["frontier"]},
            {"function": "inner", "why": "reply_budget", "receivers": ["founder"]},
            {"function": "other", "why": "ceiling", "receivers": ["lead", "sol"]},
        ],
    }
    block = line.do_this(escalated)
    assert block.startswith("DO THIS: 4 function(s) escalated")
    assert "uv run uroboros seat FORM.json --out NEXT.json --revises RUN/round_02/contract.json" in block  # the filled snapshot
    assert "waits on merge_ranges" in block and "who: lead, sol" in block and "RUN/line.json (escalated: other)" in block
    assert "uv run uroboros --model PROFILE line RUN/round_02/contract.json" in block
    asked = {"outcome": "questions", "played": "RUN/round_01", "contract": "RUN/round_01/contract.json", "questions": "RUN/questions.json", "contract_writer": "frontier",
             "escalated": [{"function": "f", "why": "question", "receivers": ["frontier"]}, {"function": "g", "why": "ceiling", "receivers": ["lead", "sol"]}]}
    block = line.do_this(asked)
    assert "uv run uroboros answer RUN/round_01/contract.json RUN/questions.json ANSWERS.json --out NEXT.json" in block
    assert "1 function(s) escalated besides" in block and "  - g: ceiling" in block and "  - f: question" not in block
    assert line.do_this({"outcome": "done", "played": "RUN/round_00", "admission": {"outcome": "admitted"}}).startswith("DO THIS: nothing; admitted")
    assert "uroboros-admission admit RUN/round_00 --target REPO" in line.do_this({"outcome": "done", "played": "RUN/round_00", "admission": {"outcome": "checked"}})
    assert "RUN/round_00/admission.json" in line.do_this({"outcome": "admission_failed", "played": "RUN/round_00", "admission": {"outcome": "held_back"}})
    assert line.do_this(None).startswith("DO THIS: invalid")


def test_line_json_keeps_each_calls_evidence_without_the_request_it_sent():
    """calls.jsonl holds each request whole; an escalation in line.json carries the call's record without it."""
    call = {"fill": "truncated", "reply": "{", "request": {"messages": [{"role": "user", "content": "..."}]}}
    entry = {"handback": {"ending": "reply_budget", "evidence": call}, "handbacks": [{"ending": "x", "evidence": call}], "observations": {}}
    kept = line.without_request(entry)
    assert kept["handback"]["evidence"] == {"fill": "truncated", "reply": "{"} and kept["handbacks"][0]["evidence"] == {"fill": "truncated", "reply": "{"}
    assert entry["handback"]["evidence"]["request"] and line.without_request({"handback": {"evidence": None}}) == {"handback": {"evidence": None}}


# ── Deciders that left no verdict, the calibration and the sandbox ─────────────────────────────────────────────────


def unchecked(unit, unit_contract, qualname, pin_file, writer_key, chat=None, eng=None):
    """A junction whose deciders left no verdict (the sandboxed evaluation timed out), and it handed nothing back of its
    own."""
    return {"pin_file": pin_file, "check": "relations_failed:timeout", "records": [RECORD], "judged": {}, "derived": [], "handbacks": []}


def test_a_junction_whose_check_left_no_verdict_is_handed_back_and_never_done(tmp_path, monkeypatch):
    monkeypatch.setattr(junction, "run", unchecked)
    case = fixture("clamp")
    out = tmp_path / "out"
    out.mkdir()
    record = contract.play(written(tmp_path, case["contract"]), out, WRITER, chat=FakeChat(), runner=Replay.of(case, os.path.realpath(out)))
    [handback] = jsonl(out / "handbacks.jsonl")
    assert (handback["ending"], handback["evidence"], handback["receivers"]) == ("intent:unchecked", {"check": "relations_failed:timeout"}, ["founder"])
    assert record["done"] is False and record["sandbox"] == detective.sandbox_state()


def test_deciders_that_left_no_verdict_replay_the_unit_once_then_go_up_as_intent_unchecked(tmp_path, monkeypatch, no_receiver):
    """A machine fault, never the receiver's: the unit is played again once, from the snapshot it played; when the
    deciders leave no verdict again, the function goes up as ``intent_unchecked``, to the founder."""
    monkeypatch.setattr(junction, "run", unchecked)
    monkeypatch.setattr(admission, "admit", lambda *args, **kwargs: pytest.fail("admission was attempted"))
    case = fixture("clamp")
    out = tmp_path / "run"
    replay = lambda root: Replay.of(case, root)
    got = line.execute_line(written(tmp_path, clamp_premised(case["contract"])), out, WRITER, "local", 2, chat=FakeChat(), runner=Rounds(out, replay, replay))
    assert [(r["ending"], r["decision"], r["step"], r["by"]) for r in got["rounds"]] == [
        ("intent:unchecked", "machine_wrong", "replay", "ending"),
        ("intent:unchecked", "machine_wrong", "escalate:intent_unchecked", "ending"),
    ]
    assert [(e["function"], e["why"], e["receivers"]) for e in got["escalated"]] == [("clamp", "intent_unchecked", ["founder"])]
    assert json.loads((out / "round_01" / "play.json").read_text())["replay_of"] == str(out / "round_00")
    assert json.loads((out / "line.json").read_text())["sandbox"] == got["sandbox"] == detective.sandbox_state()
    assert json.loads((out / "round_00" / "play.json").read_text())["sandbox"] == detective.sandbox_state()


def test_a_calibration_that_cannot_be_read_refuses_the_play_before_any_call(tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "profile_calibration", lambda model_key, record: "invalid")
    wire = Wire()
    record = contract.play(written(tmp_path, seated("usage-bill.form.json")), tmp_path / "play", WRITER, chat=wire)
    assert (record["outcome"], record["calls"], wire.payloads) == ("budget_calibration:invalid", 0, [])


def test_the_write_budget_reads_the_profile_merged_with_the_shipped_measurements(tmp_path, monkeypatch):
    row = {"score": 100, "output_tokens": 400, "prompt_chars": 900, "prompt_tokens": 300, "thinking": False, "correct": True}
    monkeypatch.setattr(budget, "profile_calibration", lambda model_key, record: {"holes:expr": {"margin": 1, "rows": [row]}})
    wire = Wire(TransportError("down"), TransportError("down"))
    contract.play(written(tmp_path, seated("usage-bill.form.json")), tmp_path / "play", WRITER, chat=wire)
    budget_read = jsonl(tmp_path / "play" / "calls.jsonl")[0]["write_budget"]
    # The measured cap (score x 4) is the original allowance; the 4B headroom policy doubles it once.
    assert (budget_read["source"], budget_read["rows"], budget_read["reply_allowance"]["original"]) == ("measured", 1, budget_read["score"] * 4)
    assert budget_read["num_predict"] == budget_read["reply_allowance"]["effective"] == budget_read["score"] * 8


def test_do_this_names_a_run_that_was_not_sandboxed_on_a_line_of_its_own():
    done = {"outcome": "done", "played": "RUN/round_00", "admission": {"outcome": "admitted"}}
    assert "sandbox" not in line.do_this({**done, "sandbox": "sandboxed"})
    block = line.do_this({**done, "sandbox": "opted_out"})
    assert block.splitlines()[-1].strip().startswith("sandbox: opted_out")


def test_a_junction_that_hands_back_its_own_unchecked_is_not_handed_back_twice(tmp_path, monkeypatch):
    """The junction's one ``intent:unchecked`` hand-back for a failed check (evidence ``{"check": code}``) is routed as
    it is. The play adds its own only when a failed check handed nothing back."""
    def own(unit, unit_contract, qualname, pin_file, writer_key, chat=None, eng=None):
        found = {"function": qualname, "ending": decisions.INTENT_UNCHECKED, "evidence": {"check": "relations_failed:timeout"}, "receivers": ["founder"], "decisions": list(decisions.RECEIVER_DECISIONS)}
        return {**unchecked(unit, unit_contract, qualname, pin_file, writer_key), "handbacks": [found]}

    monkeypatch.setattr(junction, "run", own)
    case = fixture("clamp")
    out = tmp_path / "out"
    out.mkdir()
    record = contract.play(written(tmp_path, case["contract"]), out, WRITER, chat=FakeChat(), runner=Replay.of(case, os.path.realpath(out)))
    assert [(h["ending"], h["evidence"]) for h in jsonl(out / "handbacks.jsonl")] == [("intent:unchecked", {"check": "relations_failed:timeout"})]
    assert record["done"] is False


# ── Blame follows the owner of the failing test, derived tests included ───────────────────────────────────────────

# The confirmed premises give 22 here. The first live run's judge had said 23, an impossible test the authoring gate
# now stops before any call; this one is possible, and the scripted plays below report the written code failing it.
TC_DERIVED = {"call": "total_cents(10, 9, 3, 19)", "expected": "22", "clause": "the metered charge", "provenance": "judge", "witness": {"record": "r0"}}


def test_a_functions_own_tests_include_its_derived_ones_by_the_names_they_render_under():
    node = contract._find(line.with_derived(seated("usage-bill.form.json"), "total_cents", [TC_DERIVED]), "total_cents")[0]
    assert line.test_names(node) == ["test_total_cents", "test_total_cents_derived_0"]
    assert line.derived_names(node) == ["test_total_cents_derived_0"] and line.derived_names({"function": "f"}) == []


def test_who_waits_on_whom_for_the_tests_they_report():
    owned = {"caller": {"t.py::test_caller", "t.py::test_caller_derived_0"}, "callee": {"t.py::test_callee"}}
    assert line.waiting_on({"callee": {"t.py::test_caller_derived_0"}, "caller": {"t.py::test_caller_derived_0"}}, owned) == {"callee": ["caller"]}
    assert line.waiting_on({"callee": {"t.py::test_caller_derived_0", "t.py::test_callee"}}, owned) == {}
    assert line.waiting_on({"callee": {"t.py::test_nobodys"}}, owned) == {} and line.waiting_on({"callee": set()}, owned) == {}
    assert line.test_id("legacy:tests/t.py::test_x[1-2]") == "tests/t.py::test_x"


def test_a_callee_failing_only_on_its_callers_derived_test_is_never_blamed(tmp_path, monkeypatch):
    """The live billing revision's shape: total_cents' written code fails its own derived test, and Detective's audit of
    the callee excess_units reports it too, since it runs the whole file. The caller owns the test, so it is the one received
    and reissued. The callee is never received or reissued; it goes up only behind its owner, and the owner's
    escalation is its own."""
    from types import SimpleNamespace

    unit = seated("usage-bill.form.json")
    for qualname, reply in (("total_cents.excess_units", EXCESS), ("total_cents", METERED)):
        code, unit = contract.fill(unit, qualname, json.loads(reply))
        assert code == "filled"
    unit = line.with_derived(unit, "total_cents", [TC_DERIVED])
    failing = {"failing_tests": ["tests/test_usage_bill.py::test_total_cents_derived_0"]}
    repaired = []

    def play(path, folder, model, **options):
        repaired.append(set(options["repairs"]))
        folder.mkdir()
        (folder / "contract.json").write_text(path.read_text())
        rows = [{"function": q, "ending": "audit:fix_failing_test", "decision": {"code": "fix_failing_test"}, "doctor": None, "receivers": ["lead", "sol"]} for q in ("total_cents.excess_units", "total_cents")]
        (folder / "handbacks.jsonl").write_text("".join(json.dumps(row) + "\n" for row in rows))
        return {"done": False, "skipped": [], "detective": {"functions": {q: {"runs": [failing]} for q in ("total_cents.excess_units", "total_cents")}}}

    monkeypatch.setattr(contract, "play", play)
    monkeypatch.setattr(run, "invoke", lambda *args, **kwargs: SimpleNamespace(status="admitted", values={"decision": "code_wrong"}, to_dict=dict))
    monkeypatch.setattr(answer, "questions", lambda unit, path, junctions, negative_survivors=None: {"format": "uroboros.questions/1", "contract": path, "questions": []})
    out = tmp_path / "line"
    got = line.execute_line(written(tmp_path, unit), out, WRITER, "local", 2)
    assert [r["function"] for r in got["rounds"]] == ["total_cents", "total_cents"]
    assert [row["function"] for row in jsonl(out / "receiver.jsonl")] == ["total_cents", "total_cents"]
    assert repaired == [set(), {"total_cents"}, {"total_cents"}]
    assert [(e["function"], e["why"]) for e in got["escalated"]] == [("total_cents", "ceiling"), ("total_cents.excess_units", "blocked_by:total_cents")]
