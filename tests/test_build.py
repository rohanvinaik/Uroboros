"""Public brief-to-line wiring retains intent review, call identity and refusals."""

import copy
import json
from pathlib import Path

import pytest

from uroboros.harness import admission, contract, daemon, line, local_calls, premises
from uroboros.harness import build as builds

MODEL = "qwen3.5-4b"
AGREE = {"decision": "confirm", "reason": "The original arithmetic and generated restatement agree."}


def _spec():
    return {"path": "offsets.py", "doc": "Offsets from supplied intent.", "functions": [
        {"name": "offset", "prose": "Return x plus 7.", "inputs": {"x": "int"}}
    ]}


def _chat(*values):
    replies = iter(values)

    def chat(_endpoint, _payload, _timeout, _api):
        return json.dumps({"answer": next(replies)}), {"scripted": True}

    return chat


def _capture_line(monkeypatch, outcome="done"):
    calls = []

    def execute(source, out, model_key, mode, ceiling, **options):
        calls.append({"source": source, "out": out, "model": model_key, "mode": mode, "ceiling": ceiling, **options})
        out.mkdir()
        result = {"outcome": outcome, "contract": str(source), "rounds": [], "escalated": []}
        if outcome == "done":
            result["admission"] = {"outcome": "checked"}
        elif outcome == "questions":
            result["questions"] = str(out / "questions.json")
        (out / "line.json").write_text(json.dumps(result))
        return result

    monkeypatch.setattr(line, "execute_line", execute)
    return calls


def _proposal():
    return {"outcome": "proposed", "reason": "One arithmetic function is specified.", "doc": "An offset.", "functions": _spec()["functions"]}


def test_framed_public_build_uses_real_authoring_and_confirmation_before_line(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    spec = _spec()
    before = copy.deepcopy(spec)
    runner = object()
    target = tmp_path / "target"
    result = builds.build(spec, tmp_path / "run", MODEL, chat=_chat(AGREE), runner=runner, target=target,
                          ceiling=3, inquiry_budget=4, taste=True, source_expressions=True)
    assert result["outcome"] == "done" and result["residuals"] == []
    assert spec == before and result["original"] == before
    [call] = calls
    assert (call["model"], call["mode"], call["ceiling"]) == (MODEL, "local", 3)
    assert call["runner"] is runner and call["target"] == target
    assert call["inquiry_budget"] == 4 and call["taste"] is True
    assert call["source_expressions"] is True
    finalized = json.loads(call["source"].read_text())
    assert contract.contract_verdict(finalized) == "ok"
    assert premises.authoring_gate(finalized) == []
    assert premises.state(finalized, "offset") == "known"
    assert result["author"]["by"] == "supplied intent; not a human confirmation"
    assert result["author"]["identity"]["call"].startswith("supplied-brief:")
    assert result["calls"][0]["identity"]["kind"] == "model"
    assert result["calls"][0]["identity"] != result["author"]["identity"]
    assert result["calls"][0]["request"] and result["calls"][0]["records"]
    assert json.loads(Path(result["artifacts"]["build"]).read_text()) == result
    assert json.loads(Path(result["artifacts"]["brief"]).read_text()) == before
    assert json.loads(Path(result["artifacts"]["calls"]).read_text()) == result["calls"]


@pytest.mark.parametrize(("exhibit", "name", "operation"), [
    ("assisted-print-shop", "sheets", "least_sufficient_count"),
    ("assisted-median", "lower_median", "lower_median"),
])
def test_explicit_operation_frame_reaches_independent_confirmation_and_writer(tmp_path, monkeypatch, exhibit, name, operation):
    calls = _capture_line(monkeypatch)
    framed = Path(__file__).resolve().parents[1] / "experiments" / exhibit / "framed-operation.json"
    spec = json.loads(framed.read_bytes())
    result = builds.build(spec, tmp_path / "run", MODEL, chat=_chat(AGREE), runner=object(), source_expressions=True)
    assert result["outcome"] == "done", result["residuals"]
    [review] = result["confirmations"]
    assert review["outcome"] == "confirmed" and review["identity"] != result["author"]["identity"]
    [call] = calls
    finalized = json.loads(call["source"].read_bytes())
    assert contract.contract_verdict(finalized) == "ok"
    assert premises.state(finalized, name) == "known"
    context = contract.call_context(finalized, name)["function"]
    [role] = context["writer_intent"]["operations"]
    assert role["operation"] == operation and role["cell"] == "result"
    assert call["source_expressions"] is True
    without_view = copy.deepcopy(finalized)
    original = contract._find(without_view, name)[0]
    view = original.pop("writer_test_view")
    assert context["intent_test"]["source"] == view["source"]
    assert context["intent_test"]["source_view"]["omitted_cases"] > 0
    assert len(view["source"]) < len(original["intent_test"]["source"])
    assert contract.contract_digest(without_view) == contract.contract_digest(finalized)
    assert contract.render_tests(without_view) == contract.render_tests(finalized)
    assert contract.call_schema(without_view, name) == contract.call_schema(finalized, name)
    original["writer_test_view"] = view
    original["intent_test"]["source"] += "\n# changed test source\n"
    assert "source_view" not in contract.call_context(without_view, name)["function"]["intent_test"]


@pytest.mark.parametrize("operation_frames", [False, True])
def test_free_prose_requires_independent_structure_and_premise_reviews(tmp_path, monkeypatch, operation_frames):
    calls = _capture_line(monkeypatch)
    original = {"path": "offsets.py", "prose": "Return x plus 7."}
    result = builds.build(original, tmp_path / "run", MODEL, chat=_chat(_proposal(), AGREE, AGREE),
                          operation_frames=operation_frames)
    assert result["outcome"] == "done", result["residuals"]
    assert len(calls) == 1
    assert [c["operation"] for c in result["calls"]] == ["build_frame", "build_frame_review", "build_confirm"]
    identities = [c["identity"] for c in result["calls"]]
    assert len({i["call"] for i in identities}) == 3
    assert result["author"]["identity"] == identities[0]
    compiled = premises.compile_premises(result["finalized"]["contract"], "offset")
    assert compiled["authored"] == identities[0]
    assert compiled["confirmation"]["confirmer"] == identities[2]
    for call in result["calls"][1:]:
        assert original["prose"] in json.dumps(call["request"])
    frame_wire = result["calls"][0]["request"]["payload"]
    properties = frame_wire["format"]["properties"]["answer"]["properties"]["functions"]["items"]["properties"]
    assert ("operation" in properties) is operation_frames
    assert ("returns" in properties) is operation_frames


def _operation_proposal(exhibit):
    folder = Path(__file__).resolve().parents[1] / "experiments" / exhibit
    frame = json.loads((folder / "framed-operation.json").read_bytes())
    original = {"path": frame["path"], "prose": (folder / "request.txt").read_text()}
    proposal = {"outcome": "proposed", "reason": "The brief states the operation.",
                "doc": frame["doc"], "functions": frame["functions"]}
    if exhibit == "assisted-median":
        clauses = proposal["functions"][0]["operation"]["clauses"]
        clauses["below"] = clauses["below"].replace("For a nonempty", "For a\nnonempty").replace("// 2 in", "// 2\nin")
        clauses["at_or_below"] = clauses["at_or_below"].replace("middle elements.", "middle\nelements.")
    return original, proposal


@pytest.mark.parametrize(("exhibit", "expression"), [
    ("assisted-print-shop", "(postcards + 16) // 17"),
    ("assisted-median", "sorted(values)[(len(values) - 1) // 2]"),
])
def test_raw_operation_frame_is_confirmed_before_the_writer_call(tmp_path, monkeypatch, exhibit, expression):
    original, proposal = _operation_proposal(exhibit)
    [function] = proposal["functions"]
    clauses = function["operation"]["clauses"]
    assert all(quote in function["prose"] and quote in original["prose"] for quote in clauses.values())
    calls = []
    replies = iter([{"answer": proposal}, {"answer": AGREE}, {"answer": AGREE}, {"expression": expression}])

    def chat(_endpoint, payload, _timeout, _api):
        calls.append(payload)
        return json.dumps(next(replies)), {"done_reason": "stop"}

    clean = {"route": "done", "ending": "done", "class": "clean"}
    monkeypatch.setattr(daemon, "drive", lambda *_args, **_kwargs: {
        "setup": clean, "functions": {function["name"]: clean},
    })
    monkeypatch.setattr(admission, "admit", lambda *_args, **_kwargs: {"outcome": "checked"})
    result = builds.build(original, tmp_path / "run", MODEL, chat=chat, runner=object(),
                          operation_frames=True, source_expressions=True)
    assert result["outcome"] == "done", result["residuals"]
    assert [row["operation"] for row in result["calls"]] == ["build_frame", "build_frame_review", "build_confirm"]
    assert len({row["identity"]["call"] for row in result["calls"]}) == 3
    assert result["calls"][0]["value"] == proposal
    assert "Do not implement code" in calls[0]["messages"][-1]["content"]
    [node] = result["draft"]["contract"]["body"]
    assert node["code"] is None and node["premises"]["status"] == "proposed"
    assert {row["id"]: row["clause"] for row in node["premises"]["relations"]} == clauses
    intent = json.loads(calls[-1]["messages"][0]["content"])["function"]["writer_intent"]
    [role] = intent["operations"]
    assert role["operation"] == function["operation"]["kind"] and role["cell"] == "result"
    assert calls[-1]["format"]["required"] == ["expression"]
    assert premises.state(result["finalized"]["contract"], function["name"]) == "known"


@pytest.mark.parametrize(("problem", "stage", "code"), [
    ("not_enabled", "framing", "build:call:schema_violation"),
    ("implementation", "framing", "build:call:schema_violation"),
    ("quote", "draft", "authoring:operation:clauses"),
    ("capacity", "framing", "build:call:schema_violation"),
])
def test_raw_operation_frame_refusals_stop_before_writing(tmp_path, monkeypatch, problem, stage, code):
    calls = _capture_line(monkeypatch)
    original, proposal = _operation_proposal("assisted-print-shop")
    [function] = proposal["functions"]
    if problem == "implementation":
        function["code"] = "return 1"
    elif problem == "quote":
        function["operation"]["clauses"]["minimal"] = "Pull only one sheet."
    elif problem == "capacity":
        function["operation"]["capacity_per_unit"] = False
    result = builds.build(original, tmp_path / "run", MODEL, chat=_chat(proposal, AGREE),
                          operation_frames=problem != "not_enabled")
    assert result["outcome"] == "refused" and result["stage"] == stage
    assert result["residuals"][0]["code"] == code
    assert result["confirmations"] == [] and calls == []


@pytest.mark.parametrize("decision", ["dissent", "abstain"])
def test_structure_review_refusal_stops_before_deriving_premises(tmp_path, monkeypatch, decision):
    calls = _capture_line(monkeypatch)
    result = builds.build({"path": "offsets.py", "prose": "Return x plus 7."}, tmp_path / "run", MODEL,
                          chat=_chat(_proposal(), {"decision": decision, "reason": "The decomposition is not settled."}))
    assert result["outcome"] == "refused" and result["stage"] == "framing"
    assert result["draft"] is None and calls == []
    assert result["residuals"][0]["code"] == "build:build_frame_review:" + decision
    assert len(result["calls"]) == 2


def test_attested_frame_objection_is_consumed_by_a_fresh_reviser(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    original = {"path": "offsets.py", "prose": "Return x plus 7."}
    wrong = _proposal()
    wrong["functions"][0]["inputs"]["extra"] = "int"
    objection = {
        "decision": "abstain",
        "reason": "The extra parameter has no supporting requirement.",
        "objection": {"kind": "structure", "source_excerpt": "Return x plus 7.",
                      "proposal_excerpt": "extra"},
    }
    result = builds.build(original, tmp_path / "run", MODEL,
                          chat=_chat(wrong, objection, _proposal(), AGREE, AGREE))
    assert result["outcome"] == "done", result["residuals"]
    assert len(calls) == 1 and not result["residuals"]
    assert [r["action"] for r in result["framing"]] == ["revise_frame", "accept_frame"]
    assert [r["operation"] for r in result["calls"]] == [
        "build_frame", "build_frame_review", "build_frame_revision", "build_frame_review", "build_confirm",
    ]
    request = result["calls"][2]["request"]["payload"]["messages"][0]["content"]
    assert "Return x plus 7." in request and objection["reason"] in request
    assert result["author"]["identity"] == result["calls"][2]["identity"]
    assert len({r["identity"]["call"] for r in result["calls"]}) == 5


@pytest.mark.parametrize(
    ("objection", "code"),
    [
        ({"kind": "intent", "source_excerpt": "Return x plus 7.", "question": "Which input is x?"},
         "build:frame:intent_open"),
        ({"kind": "structure", "source_excerpt": "Absent wording", "proposal_excerpt": "offset"},
         "build:frame:unattested_objection"),
    ],
)
def test_frame_intent_and_unattested_review_have_distinct_handbacks(tmp_path, objection, code):
    response = {"decision": "dissent", "reason": "More evidence is required.", "objection": objection}
    result = builds.build({"path": "offsets.py", "prose": "Return x plus 7."}, tmp_path / "run", MODEL,
                          chat=_chat(_proposal(), response))
    assert result["residuals"][0]["code"] == code
    assert len(result["calls"]) == 2 and result["draft"] is None


def test_reader_refusal_can_propose_a_source_linked_reading_for_fresh_review(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    prose = "Please give me x with seven added."
    proposal = _proposal()
    proposal["functions"][0]["prose"] = prose
    revised = {"outcome": "restated", "reason": "The customer requests addition.",
               "clauses": [{"source": prose, "read_as": "Return x plus 7."}]}
    result = builds.build({"path": "offsets.py", "prose": prose}, tmp_path / "run", MODEL,
                          chat=_chat(proposal, AGREE, revised, AGREE))
    assert result["outcome"] == "done", result["residuals"]
    assert len(calls) == 1
    assert result["reading_revision"]["prior_draft"]["outcome"] == "refused"
    assert result["spec"]["functions"][0]["prose"] == prose
    assert result["calls"][2]["operation"] == "build_reading_revision"
    assert result["calls"][3]["operation"] == "build_confirm"
    assert prose in json.dumps(result["calls"][3]["request"])
    compiled = premises.compile_premises(result["finalized"]["contract"], "offset")
    assert compiled["authored"] == result["calls"][2]["identity"]
    assert compiled["confirmation"]["confirmer"] == result["calls"][3]["identity"]


def test_frame_cannot_rewrite_or_invent_its_supporting_prose(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    proposal = _proposal()
    proposal["functions"][0]["prose"] = "Return x plus 8."
    result = builds.build({"path": "offsets.py", "prose": "Return x plus 7."}, tmp_path / "run", MODEL, chat=_chat(proposal))
    assert result["outcome"] == "refused" and result["draft"] is None
    assert result["residuals"][0]["code"] == "build:frame:unsupported_prose"
    assert len(result["calls"]) == 1 and calls == []


def test_frame_abstention_keeps_the_exact_local_record(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    answer = {"outcome": "abstain", "reason": "No function inputs are specified.", "doc": "", "functions": []}
    result = builds.build({"path": "todo.py", "prose": "Make something useful."}, tmp_path / "run", MODEL, chat=_chat(answer))
    assert result["outcome"] == "refused" and calls == []
    assert result["residuals"] == [{"code": "build:frame:abstain", "detail": answer["reason"]}]
    assert result["calls"][0]["value"] == answer


@pytest.mark.parametrize("decision", ["dissent", "abstain"])
def test_premise_review_refusal_never_finalizes_or_runs_line(tmp_path, monkeypatch, decision):
    calls = _capture_line(monkeypatch)
    reply = {"decision": decision, "reason": "The relation is not warranted."}
    if decision == "dissent":
        reply["objection"] = {"kind": "addition", "candidate": {"source": "restatement", "quote": "the result is x + 7."}}
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat(reply))
    assert result["outcome"] == "refused" and result["stage"] == "confirmation"
    assert result["finalized"] is None and calls == []
    assert result["residuals"][0]["code"] == "build:build_confirm:" + decision
    assert result["draft"]["contract"]["body"][0]["premises"]["status"] == "proposed"
    assert result["calls"][0]["value"]["reason"] == "The relation is not warranted."


def test_same_local_call_cannot_confirm_its_proposal(tmp_path, monkeypatch):
    identity = {"kind": "model", "model": "same-model", "call": "same-call"}
    replies = iter([_proposal(), AGREE])
    monkeypatch.setattr(local_calls, "ask", lambda *a, **k: {"outcome": "admitted", "identity": identity, "value": next(replies), "request": {}, "records": {}})
    calls = _capture_line(monkeypatch)
    result = builds.build({"path": "offsets.py", "prose": "Return x plus 7."}, tmp_path / "run", MODEL)
    assert result["outcome"] == "refused" and result["draft"] is None and calls == []
    assert result["residuals"][0]["code"] == "premises:not_independent"


def test_explicit_author_identity_is_preserved_and_cannot_self_confirm(tmp_path, monkeypatch):
    spec = _spec()
    identity = {"kind": "model", "model": "local-author", "call": "authored-call"}
    spec["authored"] = identity
    monkeypatch.setattr(local_calls, "ask", lambda *a, **k: {"outcome": "admitted", "identity": identity, "value": AGREE, "request": {}, "records": {}})
    calls = _capture_line(monkeypatch)
    result = builds.build(spec, tmp_path / "run", MODEL)
    assert result["outcome"] == "refused" and calls == []
    assert result["author"]["identity"] == identity
    assert result["residuals"][0]["code"] == "premises:not_independent"


def test_semantic_refusals_keep_the_reading_and_never_call_a_model(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    spec = _spec()
    spec["functions"][0]["prose"] = "Return the total."
    result = builds.build(spec, tmp_path / "run", MODEL, chat=_chat())
    assert result["outcome"] == "refused" and result["stage"] == "draft"
    assert calls == [] and result["calls"] == []
    assert result["residuals"][0]["code"] == "semantics:reference_unresolved"
    assert result["draft"]["readings"][0]["refused"]
    assert Path(result["artifacts"]["draft"]).exists()


def test_unsupported_confirmed_scaffold_is_not_promoted_to_a_line_input(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    spec = _spec()
    spec["functions"][0]["prose"] = "If x is below 0, return x plus 7."
    result = builds.build(spec, tmp_path / "run", MODEL, chat=_chat(AGREE))
    assert result["outcome"] == "refused" and result["stage"] == "finalization"
    assert result["residuals"][0]["code"] == "authoring:partial_definition"
    assert calls == [] and len(result["confirmations"]) == 1


def test_malformed_local_reply_keeps_raw_call_and_never_confirms(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat({**AGREE, "invented_authority": True}))
    assert result["outcome"] == "refused" and result["stage"] == "confirmation"
    assert result["residuals"][0]["code"] == "build:call:schema_violation"
    assert result["calls"][0]["records"] and result["calls"][0]["value"] is None
    assert result["confirmations"] == [] and calls == []


def test_unavailable_call_is_recorded_without_a_fabricated_identity(tmp_path, monkeypatch):
    calls = _capture_line(monkeypatch)

    def unavailable(*_args, **_kwargs):
        raise RuntimeError("local endpoint unavailable")

    monkeypatch.setattr(local_calls, "ask", unavailable)
    result = builds.build(_spec(), tmp_path / "run", MODEL)
    assert result["outcome"] == "refused" and calls == []
    assert result["residuals"][0]["code"] == "build:call:error"
    assert result["calls"][0]["reason"] == "local endpoint unavailable"
    assert "identity" not in result["calls"][0]


@pytest.mark.parametrize("spec", [None, [], {}, {"path": "x.py", "prose": ""}, {"path": "../x.py", "prose": "Return x plus 7."}, {"path": "x.py", "prose": "brief", "functions": []}, {**_spec(), "authored": {}}])
def test_malformed_root_and_path_stop_before_output_and_calls(tmp_path, spec):
    result = builds.build(spec, tmp_path / "run", MODEL, chat=_chat())
    assert result["outcome"] == "refused" and result["stage"] == "input"
    assert result["residuals"] and result["calls"] == []
    assert not (tmp_path / "run").exists()


@pytest.mark.parametrize("spec", [
    {"value": float("nan")}, {"value": object()},
    {**_spec(), "functions": tuple(_spec()["functions"])},
    {**_spec(), "functions": [{"name": "offset", "prose": "Return x plus 7.", "inputs": {1: "int"}}]},
])
def test_non_json_inputs_are_explicitly_refused(tmp_path, monkeypatch, spec):
    calls = []
    monkeypatch.setattr(local_calls, "ask", lambda *a, **k: calls.append((a, k)) or {"outcome": "unexpected"})
    result = builds.build(spec, tmp_path / "run", MODEL)
    assert result["residuals"][0]["code"] == "build:json"
    assert calls == []
    assert not (tmp_path / "run").exists()


@pytest.mark.parametrize("options", [{"model_key": "unknown"}, {"ceiling": 0}, {"ceiling": True}, {"inquiry_budget": -1},
                                    {"inquiry_budget": 9}, {"inquiry_budget": False}, {"taste": "yes"},
                                    {"source_expressions": 1}, {"operation_frames": 1}])
def test_invalid_options_have_named_residuals(tmp_path, monkeypatch, options):
    calls = []
    monkeypatch.setattr(local_calls, "ask", lambda *a, **k: calls.append((a, k)) or {"outcome": "unexpected"})
    result = builds.build(_spec(), tmp_path / "run", **{"model_key": MODEL, **options})
    assert result["outcome"] == "refused" and result["residuals"]
    assert calls == []
    assert not (tmp_path / "run").exists()


def test_existing_output_is_preserved_without_calls(tmp_path):
    marker = tmp_path / "marker.txt"
    marker.write_text("existing work")
    result = builds.build(_spec(), tmp_path, MODEL, chat=_chat())
    assert result["outcome"] == "out_exists"
    assert marker.read_text() == "existing work"
    assert result["calls"] == [] and not (tmp_path / "brief.json").exists()


@pytest.mark.parametrize("outcome", ["questions", "escalated", "admission_failed"])
def test_line_outcomes_and_qualifications_are_retained(tmp_path, monkeypatch, outcome):
    _capture_line(monkeypatch, outcome)
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat(AGREE))
    assert result["outcome"] == outcome and result["stage"] == "line"
    assert result["residuals"] == [{"code": "line:" + outcome, "detail": result["line"]}]
    assert json.loads(Path(result["artifacts"]["line"]).read_text()) == result["line"]


def test_line_exception_keeps_the_confirmed_contract_and_returns_a_named_residual(tmp_path, monkeypatch):
    def failed(*_args, **_kwargs):
        raise RuntimeError("measurement unavailable")

    monkeypatch.setattr(line, "execute_line", failed)
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat(AGREE))
    assert result["outcome"] == "refused" and result["stage"] == "line"
    assert result["residuals"][0]["code"] == "build:line:error"
    assert Path(result["artifacts"]["contract"]).exists()


def test_public_build_reaches_real_line_and_preserves_transport_escalation(tmp_path, monkeypatch):
    attempts = []

    def play(source, folder, model_key, **_options):
        attempts.append((source, model_key))
        folder.mkdir()
        (folder / "contract.json").write_text(source.read_text())
        handback = {"function": "offset", "ending": "transport", "decision": None, "doctor": None, "receivers": ["admission"]}
        (folder / "handbacks.jsonl").write_text(json.dumps(handback) + "\n")
        return {"done": False}

    monkeypatch.setattr(contract, "play", play)
    result = builds.build(_spec(), tmp_path / "run", MODEL, chat=_chat(AGREE))
    assert result["outcome"] == "escalated", result["residuals"]
    assert len(attempts) == 2
    assert result["line"]["escalated"][0]["why"] == "second_machine_fault"
    assert result["line"]["completeness"]["offset"]
    assert json.loads(Path(result["artifacts"]["build"]).read_text()) == result
