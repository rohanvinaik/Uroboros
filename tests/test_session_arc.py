import hashlib
import json
from pathlib import Path

import pytest

from scripts.record_run import FORMAT, LEGACY, TRAJECTORY, pack, verify
from scripts.session_arc import outcome, question

SRC = {
    "base": "def f():\n    return 1\n",
    "writer": "def f():\n    return 2\n",
    "probe": "def f():\n    return 3\n",
    "next": "def f():\n    return 4\n",
}
H = {k: hashlib.sha256(v.encode()).hexdigest() for k, v in SRC.items()}


def w(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data, sort_keys=True))


def measured(folder, name, key):
    w(folder / f"{name}.py", SRC[key])
    w(folder / "observations.json", {"outcome": key})


def obs_digest(obj):
    return hashlib.sha256(
        json.dumps(obj, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()


def make_case(tmp, raw_rel="raw_in"):
    raw = tmp / raw_rel
    w(raw / "input.txt", "task")
    w(raw / "provenance.json", {"source": "test"})
    w(
        tmp / "case.json",
        {
            "run_id": "r1",
            "project_id": "p",
            "family_id": "f",
            "split": "development",
            "mode": "scripted",
            "entrypoint": "build",
            "inputs": ["input.txt"],
            "execution_roots": ["run"],
            "provenance": "provenance.json",
        },
    )
    return raw, tmp / "case.json"


def make_arc(raw, probe_obs_digest=None):
    run = raw / "run"
    measured(run / "baseline", "base", "base")
    a1, a2 = run / "attempt_1", run / "attempt_2"
    measured(a1 / "candidate", "cand", "writer")
    probe_obs = {"outcome": "probe"}
    measured(a1 / "probe_01", "probe", "probe")
    w(a1 / "probe_01" / "observations.json", probe_obs)
    digest = probe_obs_digest or obs_digest(probe_obs)
    tr = {
        "baseline": H["base"],
        "candidate": H["probe"],
        "basis": "b",
        "candidate_basis": "b",
        "baseline_observation": "bo",
        "candidate_observation": digest,
    }
    w(
        a1 / "decision.json",
        {
            "number": 1,
            "baseline": H["base"],
            "candidate": H["writer"],
            "selected": False,
            "transition": {
                "code": "interface:probe_mixed",
                "basis": "b",
                "baseline_observation": "bo",
                "gained": ["restore"],
                "lost": ["delete"],
            },
            "experiment": {
                "baseline": H["base"],
                "candidate": H["writer"],
                "code": "interface:probe_selected",
                "selected": H["probe"],
                "probes": [
                    {
                        "candidate": H["probe"],
                        "transition": tr,
                        "code": "interface:probe_selected",
                    }
                ],
            },
        },
    )
    w(a1 / "request.json", {"n": 1})
    w(a2 / "request.json", {"n": 2})
    w(
        a2 / "decision.json",
        {"number": 2, "baseline": H["probe"], "candidate": H["next"], "selected": True},
    )
    measured(a2 / "candidate", "cand", "next")
    w(run / "build.json", {"attempts": [{"number": 1}, {"number": 2}]})


def build(tmp, **kw):
    raw, case = make_case(tmp)
    make_arc(raw, **kw)
    return pack(raw, case, tmp / "bundle")


def test_probe_overrides_writer_and_next_attempt_uses_it(tmp_path):
    rec = build(tmp_path)
    assert rec["format"] == FORMAT
    ev = {e["id"]: e for e in rec["iterations"]}
    first = ev["run:receiver_attempt:1"]["evidence"]["selected_source"][0]["artifact"]
    assert first == "run/attempt_1/probe_01/probe.py"
    assert Path(tmp_path / "bundle/raw" / first).read_text() == SRC["probe"]
    steps = {s["event"]: s for s in rec["trajectory"]["steps"]}
    s1 = steps["run:receiver_attempt:1"]
    assert s1["writer_proposal_selected"] is False
    assert s1["incumbent_after"]["sha256"] == H["probe"]
    assert s1["next_baseline_match"]["event"] == "run:receiver_attempt:2"
    assert verify(tmp_path / "bundle") == rec


def test_tampered_probe_rejected(tmp_path):
    with pytest.raises(ValueError, match="observation digest differs"):
        build(tmp_path, probe_obs_digest="0" * 64)


def test_tampered_bundle_rejected(tmp_path):
    build(tmp_path)
    (tmp_path / "bundle/raw/run/attempt_1/probe_01/probe.py").write_text("x = 1\n")
    with pytest.raises(ValueError):
        verify(tmp_path / "bundle")


def test_v1_historical_projection_verifies(tmp_path):
    from scripts.record_run import _record

    build(tmp_path)
    b = tmp_path / "bundle"
    rec = _record(b / "raw", json.loads((b / "case.json").read_text()), LEGACY)
    (b / "record.json").write_text(json.dumps(rec))
    assert verify(b) == rec
    assert "trajectory" not in rec


def test_empty_run_is_valid_v2_bundle(tmp_path):
    raw, case = make_case(tmp_path)
    (raw / "run").mkdir()
    rec = pack(raw, case, tmp_path / "bundle")
    assert rec["format"] == FORMAT
    assert rec["iterations"] == []
    assert rec["trajectory"]["steps"] == []
    assert verify(tmp_path / "bundle") == rec


def test_decision_view_withholds_the_subsequent_experiment(tmp_path):
    rec = build(tmp_path)
    view = question(tmp_path / "bundle", rec, "run:receiver_attempt:1")
    assert view["cut"] == "after_proposal_measurement"
    assert view["comparison"]["lost"] == ["delete"]
    assert view["candidate_source"][0]["source"] == SRC["writer"]
    assert view["baseline_source"][0]["source"] == SRC["base"]
    assert H["probe"] not in json.dumps(view)
    assert "next_action" not in view["comparison"]


def test_grade_bound_to_grader_receipt_and_actual_subject(tmp_path):
    raw, case_path = make_case(tmp_path)
    make_arc(raw)
    w(raw / "grading/check.py", "# independent")
    w(raw / "grading/result.json", {"source_sha256": H["probe"], "passed": 0})
    case = json.loads(case_path.read_text())
    case["evaluation"] = {
        "checker": "grading/check.py",
        "receipt": "grading/result.json",
        "subjects": {"run/attempt_1/probe_01/probe.py": H["probe"]},
    }
    w(case_path, case)
    rec = pack(raw, case_path, tmp_path / "bundle")
    assert rec["trajectory"]["channels"]["independent_evaluation"] == [
        {"artifact": "grading/result.json"}
    ]
    bundle = tmp_path / "bundle"
    first = "run:receiver_attempt:1"
    assert "grading" not in json.dumps(question(bundle, rec, first))
    grade = outcome(bundle, rec, first)["independent_evaluation"]
    assert grade == {"ref": {"artifact": "grading/result.json"},
                     "value": {"source_sha256": H["probe"], "passed": 0},
                     "checker": {"artifact": "grading/check.py"},
                     "matched_subjects": {"run/attempt_1/probe_01/probe.py": H["probe"]}}
    assert "independent_evaluation" not in outcome(bundle, rec, "run:receiver_attempt:2")
    w(raw / "grading/result.json", {"source_sha256": H["writer"]})
    with pytest.raises(ValueError, match="different source"):
        pack(raw, case_path, tmp_path / "invalid")


def chat(text):
    """The bare payload the writer, receiver and inquiry paths actually record."""
    return {"model": "m", "messages": [{"role": "user", "content": text}], "stream": False}


def plan(text, **extra):
    """The call plan that design and inquiry calls record around their payload."""
    return {
        "cassette": "c",
        "verdict": "ok",
        "invocation": "ok",
        "missing_evidence": [],
        "missing_vocabulary": [],
        "api": "ollama",
        "endpoint": "http://x",
        "payload": chat(text),
        "slots": ["LEAK-slots"],
        "context": {"x": "LEAK-context"},
        **extra,
    }


def call(text, **extra):
    return {
        "operation": "design",
        "request": plan(text),
        "value": "LEAK-value",
        "outcome": "LEAK-outcome",
        "records": {"records": [{"content": "LEAK-reply"}]},
        **extra,
    }


def view(tmp_path, event):
    rec = verify(tmp_path / "bundle")
    return question(tmp_path / "bundle", rec, event)


def test_writer_question_returns_the_bare_payload_and_names_the_gap(tmp_path):
    raw, case = make_case(tmp_path)
    rows = [
        {
            "qualname": "f",
            "write_budget": {"num_predict": 7},
            "context": {"num_ctx": 9},
            "request": chat("write f"),
            "reply": "LEAK-reply",
            "fill": "LEAK-fill",
            "telemetry": {"output_tokens": 1},
            "learning": {"status": "LEAK-learning"},
        },
        {"qualname": "g", "transport": "LEAK-timeout"},
    ]
    w(raw / "run/round_00/calls.jsonl", "\n".join(json.dumps(r) for r in rows) + "\n")
    pack(raw, case, tmp_path / "bundle")
    first = view(tmp_path, "run/round_00:writer_call:0")
    assert first["view"] == "uroboros-question/2"
    assert first["requests"] == [chat("write f")]
    assert first["request_basis"][0]["sha256"] == obs_digest(chat("write f"))
    assert (first["qualname"], first["write_budget"]) == ("f", {"num_predict": 7})
    assert first["missing"] == []
    assert "linked" not in first and "LEAK" not in json.dumps(first)
    second = view(tmp_path, "run/round_00:writer_call:1")
    assert second["cut"] == "no_recorded_request" and second["requests"] == []
    assert second["missing"] == [{"evidence": "writer_call_request", "reason": "not_recorded"}]
    assert "LEAK" not in json.dumps(second)


def test_design_call_question_keeps_the_payload_and_plan_not_the_outcome(tmp_path):
    raw, case = make_case(tmp_path)
    w(
        raw / "run/design_00/calls.json",
        [call("p0"), {"operation": "design", "request": {"context": "choose"}, "value": "LEAK-v"}],
    )
    pack(raw, case, tmp_path / "bundle")
    first = view(tmp_path, "run/design_00:design_call:0")
    assert first["requests"] == [chat("p0")]
    assert first["request_basis"][0]["plan"]["verdict"] == "ok"
    assert first["request_basis"][0]["plan"]["endpoint"] == "http://x"
    assert "LEAK" not in json.dumps(first)
    second = view(tmp_path, "run/design_00:design_call:1")
    assert second["requests"] == []
    assert second["missing"] == [
        {
            "evidence": "design_call_request",
            "reason": "no_wire_payload",
            "ref": {"artifact": "run/design_00/calls.json", "pointer": "/1/request"},
        }
    ]
    assert "LEAK" not in json.dumps(second)


def test_project_design_is_bound_to_its_own_opening_call_only(tmp_path):
    raw, case = make_case(tmp_path)
    for n in (0, 1):
        folder = raw / f"run/design_0{n}"
        w(folder / "calls.json", [call(f"open {n}"), call(f"review {n}")])
        w(folder / "report.json", {"outcome": f"LEAK-report-{n}"})
        w(folder / "contract.json", {"verdict": f"LEAK-contract-{n}"})
    w(raw / "run/project.json", {"format": "uroboros.module-project/1", "sealed": [
        {"directory": "design_00"}, {"directory": "design_01"}], "running": None})
    pack(raw, case, tmp_path / "bundle")
    second = view(tmp_path, "run:project_design:1")
    assert second["requests"] == [chat("open 1")]
    text = json.dumps(second)
    for leaked in ("LEAK", "review 1", "open 0", "design_call"):
        assert leaked not in text
    rec = verify(tmp_path / "bundle")
    assert outcome(tmp_path / "bundle", rec, "run:project_design:1")["design_calls"] == [
        "run/design_01:design_call:0",
        "run/design_01:design_call:1",
    ]


def test_an_absent_opening_request_has_one_neutral_reason_whatever_happened_next(tmp_path):
    raw, case = make_case(tmp_path)
    w(raw / "run/project.json", {"proposals": [{"index": 0}, {"index": 1}, {"index": 2}]})
    w(raw / "run/proposal_00.json", {"outcome": "refused", "call": None, "code": "LEAK-code"})
    w(raw / "run/proposal_01.json", {"outcome": "proposed", "call": call("design p")})
    pack(raw, case, tmp_path / "bundle")
    refused = view(tmp_path, "run:project_design:0")
    unrecorded = view(tmp_path, "run:project_design:2")
    assert refused["missing"] == unrecorded["missing"] == [
        {"evidence": "project_design_request", "reason": "not_recorded"}
    ]
    assert refused["cut"] == unrecorded["cut"] == "no_recorded_request"
    proposed = view(tmp_path, "run:project_design:1")
    assert proposed["requests"] == [chat("design p")] and proposed["missing"] == []
    for shown in (refused, proposed, unrecorded):
        assert "LEAK" not in json.dumps(shown)


def test_inquiry_question_is_the_selection_request_without_its_observation(tmp_path):
    raw, case = make_case(tmp_path)
    w(
        raw / "run/inquiry_01/inquiry.json",
        {
            "episodes": [
                {
                    "index": 0,
                    "selection": call("which test"),
                    "observation": "LEAK-obs",
                    "feedback": "LEAK-fb",
                    "status": "LEAK-status",
                },
                {"index": 1, "status": "partial"},
            ]
        },
    )
    pack(raw, case, tmp_path / "bundle")
    first = view(tmp_path, "run/inquiry_01:inquiry_episode:0")
    assert first["requests"] == [chat("which test")]
    assert "LEAK" not in json.dumps(first)
    second = view(tmp_path, "run/inquiry_01:inquiry_episode:1")
    assert second["missing"] == [{"evidence": "inquiry_selection_request", "reason": "not_recorded"}]


@pytest.mark.usefixtures("archived_receiver_wire")
def test_native_receiver_construction_refusal_links_only_the_issued_legal_form(tmp_path):
    from uroboros.harness import build as native

    raw, case = make_case(tmp_path)
    source = "class Meter:\n    def reset(self):\n        pass\n\n    def read(self):\n        return 0\n"
    requests = []

    def script(_endpoint, request, _timeout, _api):
        requests.append(request)
        if len(requests) <= 2:
            return "```python\ndef read(self):\n    import math\n    return math.floor(1.5)\n```", {}
        raise TimeoutError("withheld successor reply")

    spec = {"path": "meter.py", "prose": "Report the current reading.", "interface": {
        "source": source, "starter": source, "module": None,
        "histories": [{"steps": [
            {"method": "reset", "args": []}, {"method": "read", "args": [], "expect": {"return": 1}},
        ]}],
    }}
    result = native.build(spec, str(raw / "run"), "qwen3.5-4b", chat=script, interface_attempts=3)
    assert len(requests) == 3, result.get("residuals")
    first, refused, retry = result["attempts"]
    assert first["next_action"] == "correct_statement_placement"
    assert refused["next_action"] == "construct_module_binding"
    assert retry["construction"]["warrant"] == refused["construction_move"]
    # A stray file cannot turn the grammar refusal into a Python judgment.
    w(raw / "run/attempt_02/candidate/observations.json", {"rows": [{"observed": "stray"}]})
    bundle = tmp_path / "bundle"
    rec = pack(raw, case, bundle)
    assert verify(bundle) == rec
    initial = outcome(bundle, rec, "run:receiver_attempt:1")["answers"]
    assert initial["next_request"][0]["value"] == requests[1]
    assert "construction_move" not in initial
    event = "run:receiver_attempt:2"
    before = question(bundle, rec, event)
    assert before["requests"] == [requests[1]] and "next_request" not in before
    answers = outcome(bundle, rec, event)["answers"]
    assert answers["refusal"][0]["value"] == refused["construction_refusal"]
    assert answers["construction_move"][0]["value"]["behavior_authority"] is False
    assert answers["next_request"][0]["value"] == requests[2]
    assert not {"observation", "candidate_observation", "candidate_source"} & answers.keys()
    assert question(bundle, rec, "run:receiver_attempt:3")["requests"] == [requests[2]]

    # Keep the recommendation and adjacency but remove binding from the wire.
    w(raw / "run/attempt_03/request.json", chat("unrelated request"))
    other = tmp_path / "other"
    changed = pack(raw, case, other)
    assert question(other, changed, event) == before
    assert "next_request" not in outcome(other, changed, event)["answers"]


@pytest.mark.usefixtures("archived_receiver_wire")
def test_native_blocked_probe_keeps_its_prefix_separate_from_the_later_result(tmp_path):
    from uroboros.harness import build as native

    raw, case = make_case(tmp_path)
    source = ("class Meter:\n    def reset(self):\n        raise ValueError('not ready')\n"
              "\n    def read(self):\n        return 0\n\n    def other(self):\n        return 0\n")
    reset = {"method": "reset", "args": []}

    def equal(value):
        return {"op": "eq", "args": [{"ref": "result"}, {"literal": value}]}

    semantic = {
        "authority": {"kind": "authored", "source": "task"},
        "contract": {"format": "semantic.contract/1", "id": "meter", "definitions": {},
                     "roles": {"result": {"sort": "int", "domain": [0, 1]}},
                     "obligations": [{"id": "read-after-reset", "predicate": equal(1), "source": "task"}]},
        "policy": {"format": "semantic.policy/1", "sites": [{"id": "wrong-reading",
                    "operator": "replace_relation", "owner": "obligation", "name": "read-after-reset",
                    "path": [], "alternatives": [equal(0)]}]},
        "probes": [{"id": "read-after-reset", "mode": "receiver", "bind": {}, "output": "result",
                    "execution": {"history": {"steps": [reset, {"method": "read", "args": []}]}, "point": 1}}],
    }
    spec = {"path": "meter.py", "prose": "After resetting, read returns 1.", "interface": {
        "source": source, "starter": source, "module": None, "semantic": semantic,
        "histories": [{"steps": [{**reset, "expect": {"return": None}},
                                  {"method": "other", "args": [], "expect": {"return": 0}}]}],
    }}
    requests = []

    def script(_endpoint, request, _timeout, _api):
        requests.append(request)
        if len(requests) == 1:
            return json.dumps({"body": "return None"}), {}
        raise TimeoutError("withheld post-observation reply")

    result = native.build(spec, str(raw / "run"), "qwen3.5-4b", chat=script, interface_attempts=2)
    assert len(requests) == 2, result.get("residuals")
    bundle = tmp_path / "bundle"
    rec = pack(raw, case, bundle)
    assert verify(bundle) == rec
    blocked = "run/baseline:semantic_question:0"
    entering = question(bundle, rec, blocked)
    assert entering["admitted_probe"]["id"] == "read-after-reset"
    assert entering["plan"]["selected"] is None and entering["requests"] == []
    assert {"question", "checked", "next_request", "prior_observation"}.isdisjoint(entering)
    answers = outcome(bundle, rec, blocked)["answers"]
    assert answers["question_action"][0]["value"]["action"] == "repair_prerequisite"
    assert answers["blocked_prefix"][0]["value"]["reason"] == "raise_without_expectation"
    assert answers["next_request"][0]["value"] == requests[0]
    assert len(answers["observer"]) == 2 and "observation" not in answers
    assert answers["prior_observation"][0]["ref"]["artifact"] == "run/baseline/observations.json"
    measured = "run:semantic_question:1"
    assert question(bundle, rec, measured)["plan"]["selected"]["id"] == "read-after-reset"
    later = outcome(bundle, rec, measured)["answers"]
    assert later["checked_action"][0]["value"]["action"] == "repair"
    assert later["observation"][0]["value"]["semantic_execution"]["source"] != entering["source_sha256"]

    # Same source with foreign observer metadata cannot support the new causal link.
    path = raw / "run/baseline/observations.json"
    runtime = json.loads(path.read_bytes())
    runtime["semantic_execution"]["observer"] = "0" * 64
    w(path, runtime)
    other = tmp_path / "other"
    changed = pack(raw, case, other)
    assert question(other, changed, blocked) == entering
    stale = outcome(other, changed, blocked)["answers"]
    assert {"prior_observation", "next_request"}.isdisjoint(stale)


def test_receiver_request_file_is_the_payload_and_replies_stay_out(tmp_path):
    raw, case = make_case(tmp_path)
    w(raw / "run/build.json", {"attempts": [{"number": 1}]})
    w(raw / "run/attempt_01/request.json", chat("repair f"))
    w(raw / "run/attempt_01/reply.txt", "LEAK-reply")
    w(raw / "run/attempt_01/decision.json", {"number": 1, "outcome": "LEAK-outcome"})
    pack(raw, case, tmp_path / "bundle")
    shown = view(tmp_path, "run:receiver_attempt:1")
    assert shown["requests"] == [chat("repair f")] and shown["missing"] == []
    assert "LEAK" not in json.dumps(shown)


def test_mixed_cut_still_withholds_probe_and_adds_the_request(tmp_path):
    rec = build(tmp_path)
    shown = question(tmp_path / "bundle", rec, "run:receiver_attempt:1")
    assert shown["cut"] == "after_proposal_measurement"
    assert shown["missing"] == [
        {
            "evidence": "receiver_attempt_request",
            "reason": "no_wire_payload",
            "ref": {"artifact": "run/attempt_1/request.json"},
        }
    ]
    assert "probe" not in json.dumps(shown) and H["probe"] not in json.dumps(shown)


ENTRY = {
    "format": "uroboros-round-entry/1",
    "round": 0,
    "contract": {"path": "/p/input.json", "sha256": "0" * 64, "value": {"spec": "entering"}},
    "grant": {"model": "m", "contract_writer": None, "admission": "local-harness"},
    "action": {"step": "initial"},
    "open_findings": {},
    "learning": {"rules": ["entering-rule"]},
    "repairs": {},
}


def write_round(raw, n, *, entry, outcome_, rows, filled="after"):
    folder = raw / f"run/round_0{n}"
    if entry is not None:
        w(folder / "entry.json", entry)
    w(folder / "contract.json", {"spec": f"LEAK-{filled}"})
    w(folder / "learning-memory.json", {"rules": ["entering-rule", f"LEAK-new-{filled}"]})
    w(folder / "play.json", {"outcome": outcome_, "done": False, "calls": len(rows), "model": "m"})
    if rows:
        w(folder / "calls.jsonl", "\n".join(json.dumps(r) for r in rows) + "\n")


def test_line_round_view_is_the_saved_entry_and_nothing_the_round_wrote(tmp_path):
    raw, case = make_case(tmp_path)
    write_round(raw, 0, entry=ENTRY, outcome_="LEAK-play", rows=[{"qualname": "f", "request": chat("open")}])
    write_round(raw, 1, entry={**ENTRY, "round": 1}, outcome_="LEAK-second", rows=[], filled="second")
    rec = pack(raw, case, tmp_path / "bundle")
    first = view(tmp_path, "run:line_round:0")
    assert first["cut"] == "round_start" and first["requests"] == [] and first["missing"] == []
    assert first["entry"]["value"] == ENTRY and first["entry"]["artifact"] == "run/round_00/entry.json"
    assert first["entry"]["sha256"] == rec["artifacts"]["run/round_00/entry.json"]["sha256"]
    assert "preceding_round" not in first and "linked" not in first
    assert "LEAK" not in json.dumps(first)
    second = view(tmp_path, "run:line_round:1")
    assert second["preceding_round"] == {
        "event": "run:line_round:0", "order": "adjacent_in_scope", "outcome": "LEAK-play", "done": False, "calls": 1,
    }
    assert "LEAK-second" not in json.dumps(second) and "LEAK-after" not in json.dumps(second)
    assert rec["iterations"][0]["evidence"]["entry"] == [{"artifact": "run/round_00/entry.json"}]


def test_line_round_without_an_entry_abstains_rather_than_read_the_after_state(tmp_path):
    raw, case = make_case(tmp_path)
    write_round(raw, 0, entry=None, outcome_="LEAK-play", rows=[{"qualname": "f", "request": chat("open")}])
    pack(raw, case, tmp_path / "bundle")
    shown = view(tmp_path, "run:line_round:0")
    assert shown["missing"] == [{"evidence": "line_round_entry", "reason": "not_recorded"}]
    assert "entry" not in shown and shown["requests"] == []
    assert "LEAK" not in json.dumps(shown) and "open" not in json.dumps(shown)


def test_v1_projection_ignores_the_entry_receipt_and_still_verifies(tmp_path):
    from scripts.record_run import _record

    raw, case = make_case(tmp_path)
    write_round(raw, 0, entry=ENTRY, outcome_="x", rows=[])
    pack(raw, case, tmp_path / "bundle")
    b = tmp_path / "bundle"
    legacy = _record(b / "raw", json.loads((b / "case.json").read_text()), LEGACY)
    assert "entry" not in legacy["iterations"][0]["evidence"]
    (b / "record.json").write_text(json.dumps(legacy))
    assert verify(b) == legacy


def build_a(tmp_path, name, make):
    folder = tmp_path / name
    folder.mkdir()
    raw, case = make_case(folder)
    make(raw)
    pack(raw, case, folder / "bundle")
    rec = verify(folder / "bundle")
    return folder / "bundle", rec


def futures(tmp_path, event, first, second):
    """Two futures that share the evidence at the cut and diverge after it."""
    seen = []
    for name, make in (("a", first), ("b", second)):
        bundle, rec = build_a(tmp_path, name, make)
        seen.append((question(bundle, rec, event), outcome(bundle, rec, event), rec))
    (view_a, answer_a, rec_a), (view_b, answer_b, rec_b) = seen
    assert view_a == view_b, "the blinded view must not depend on the future"
    assert json.dumps(view_a, sort_keys=True) == json.dumps(view_b, sort_keys=True)
    assert answer_a != answer_b, "the outcomes stay separately retrievable and different"
    assert rec_a["iterations"] != rec_b["iterations"], "the futures really differ in the record"
    assert not {"linked", "next_event", "answer_refs", "design_calls"} & set(view_a)
    return view_a, answer_a, answer_b


def test_writer_call_futures_with_the_same_request_have_identical_views(tmp_path):
    cut = {"qualname": "f", "write_budget": {"n": 1}, "request": chat("same request")}

    def stops(raw):
        w(raw / "run/round_00/calls.jsonl", json.dumps({**cut, "reply": "A", "fill": "filled"}) + "\n")

    def goes_on(raw):
        rows = [{**cut, "transport": "timeout"}, {"qualname": "f", "request": chat("retry after timeout")},
                {"qualname": "g", "request": chat("other")}]
        w(raw / "run/round_00/calls.jsonl", "\n".join(json.dumps(r) for r in rows) + "\n")

    shown, ans_a, ans_b = futures(tmp_path, "run/round_00:writer_call:0", stops, goes_on)
    assert shown["requests"] == [chat("same request")]
    assert ans_a["successor"] is None and ans_b["successor"] == "run/round_00:writer_call:1"
    assert ans_a["answers"]["reply"][0]["value"] == "A"


def test_design_call_futures_with_the_same_request_have_identical_views(tmp_path):
    def short(raw):
        w(raw / "run/design_00/calls.json", [call("open")])

    def long(raw):
        w(raw / "run/design_00/calls.json", [call("open", value="other"), call("review"), call("confirm")])

    shown, ans_a, ans_b = futures(tmp_path, "run/design_00:design_call:0", short, long)
    assert shown["requests"] == [chat("open")]
    assert ans_a["successor"] is None and ans_b["successor"] == "run/design_00:design_call:1"


def test_project_design_futures_have_identical_views(tmp_path):
    def checked(raw):
        w(raw / "run/design_00/calls.json", [call("open"), call("review"), call("confirm"), call("confirm again")])
        w(raw / "run/design_00/report.json", {"outcome": "done", "code": "project:checked"})
        w(raw / "run/design_00/integration.json", {"outcome": "checked"})
        w(raw / "run/project.json", {"format": "uroboros.module-project/1", "sealed": [{"directory": "design_00"}], "running": None})

    def refused(raw):
        w(raw / "run/design_00/calls.json", [call("open")])
        w(raw / "run/design_00/report.json", {"outcome": "unresolved", "code": "project:semantic_residual"})
        w(raw / "run/project.json", {"format": "uroboros.module-project/1", "sealed": [{"directory": "design_00"}], "running": None})

    shown, ans_a, ans_b = futures(tmp_path, "run:project_design:0", checked, refused)
    assert shown["requests"] == [chat("open")]
    assert len(ans_a["design_calls"]) == 4 and len(ans_b["design_calls"]) == 1


def test_inquiry_futures_have_identical_views(tmp_path):
    def goes_on(raw):
        w(raw / "run/inquiry_01/inquiry.json", {"episodes": [
            {"index": 0, "selection": call("which"), "observation": "seen A", "feedback": "fb A", "status": "ok"},
            {"index": 1, "selection": call("next"), "status": "ok"}]})

    def ends(raw):
        w(raw / "run/inquiry_01/inquiry.json", {"episodes": [
            {"index": 0, "selection": call("which"), "observation": "seen B", "feedback": "fb B", "status": "refused"}]})

    shown, ans_a, ans_b = futures(tmp_path, "run/inquiry_01:inquiry_episode:0", goes_on, ends)
    assert shown["requests"] == [chat("which")]
    assert ans_a["successor"] and ans_b["successor"] is None


def test_receiver_futures_have_identical_views(tmp_path):
    def selected(raw):
        w(raw / "run/build.json", {"attempts": [{"number": 1}, {"number": 2}]})
        w(raw / "run/attempt_01/request.json", chat("repair"))
        w(raw / "run/attempt_01/decision.json", {"number": 1, "selected": True})
        w(raw / "run/attempt_02/request.json", chat("again"))

    def rejected(raw):
        w(raw / "run/build.json", {"attempts": [{"number": 1}]})
        w(raw / "run/attempt_01/request.json", chat("repair"))
        w(raw / "run/attempt_01/decision.json", {"number": 1, "selected": False})

    shown, _a, _b = futures(tmp_path, "run:receiver_attempt:1", selected, rejected)
    assert shown["requests"] == [chat("repair")]


def test_mixed_receiver_cut_futures_have_identical_views(tmp_path):
    declared = [{"id": "base_history"}]
    observed = {"rows": [{"id": "expanded_history"}]}

    def probed(raw):
        make_arc(raw)
        run = raw / "run"
        w(run / "receiver_contract.json", {"semantics": {"histories": declared}})
        w(run / "receiver_semantic.json", {"seated": {}})
        w(run / "semantic_observations_01/base.py", SRC["base"])
        w(run / "semantic_observations_01/observations.json", observed)
        path = run / "attempt_1/decision.json"
        decision = json.loads(path.read_text())
        identity = obs_digest(observed)
        decision["transition"].update(baseline=H["base"], baseline_observation=identity)
        decision["experiment"]["probes"][0]["transition"]["baseline_observation"] = identity
        w(path, decision)

    def adopted(raw):
        probed(raw)
        decision = json.loads((raw / "run/attempt_1/decision.json").read_text())
        decision.pop("experiment")
        decision["selected"] = True
        w(raw / "run/attempt_1/decision.json", decision)

    shown, _a, _b = futures(tmp_path, "run:receiver_attempt:1", probed, adopted)
    assert shown["cut"] == "after_proposal_measurement" and H["probe"] not in json.dumps(shown)
    assert shown["histories"] == declared and shown["histories_origin"] == "receiver_contract_declarations"
    assert shown["baseline_observation"] == observed


def test_line_round_futures_sharing_an_entry_have_identical_views(tmp_path):
    def one_round(raw):
        write_round(raw, 0, entry=ENTRY, outcome_="done", rows=[{"qualname": "f", "request": chat("open")}], filled="a")

    def three_calls_and_another_round(raw):
        rows = [{"qualname": "f", "request": chat("open")}, {"qualname": "f", "request": chat("retry")},
                {"qualname": "g", "request": chat("other")}]
        write_round(raw, 0, entry=ENTRY, outcome_="handed back", rows=rows, filled="b")
        write_round(raw, 1, entry={**ENTRY, "round": 1}, outcome_="again", rows=[], filled="c")

    shown, ans_a, ans_b = futures(tmp_path, "run:line_round:0", one_round, three_calls_and_another_round)
    assert shown["entry"]["value"] == ENTRY and shown["requests"] == []
    assert ans_a["successor"] is None and ans_b["successor"] == "run:line_round:1"
    assert ans_a["answers"]["decision"][0]["value"]["outcome"] == "done"
    assert ans_b["answers"]["decision"][0]["value"]["outcome"] == "handed back"
    assert "LEAK" not in json.dumps(shown)


def extract(archive, destination):
    import tarfile

    with tarfile.open(archive) as tar:
        tar.extractall(destination, filter="data")


ROOT = Path(__file__).resolve().parents[1]


def escaped(text):
    """The text as it appears inside a JSON string, so a search for it is not vacuous."""
    return json.dumps(text)[1:-1]


def test_archived_project_decisions_do_not_leak_their_own_outcome(tmp_path):
    extract(ROOT / "experiments/project-20261118/results/local4b-control-13/project-corpus-v1.tar.gz", tmp_path)
    bundle = tmp_path / "bundle"
    rec = verify(bundle)
    assert rec["format"] == LEGACY
    for event in rec["iterations"]:
        shown = question(bundle, rec, event["id"])
        assert shown["view"] == "uroboros-question/2"
        assert shown["requests"] or event["kind"] == "line_round", event["id"]
    raw = bundle / "raw/project/design_01"
    calls = json.loads((raw / "calls.json").read_text())
    for index, row in enumerate(calls):
        shown = json.dumps(question(bundle, rec, f"project/design_01:design_call:{index}"))
        for sealed in (row["records"]["records"][0]["content"], json.dumps(row["value"], indent=2)):
            assert escaped(sealed) not in shown
    design = json.dumps(question(bundle, rec, "project:project_design:1"))
    assert escaped(calls[0]["records"]["records"][0]["content"]) not in design
    assert escaped((raw / "report.json").read_text()) not in design
    assert escaped((raw / "contract.json").read_text()) not in design
    unit = raw / "unit/attempt_00"
    rows = [json.loads(x) for x in (unit / "round_00/calls.jsonl").read_text().splitlines()]
    shown = json.dumps(question(bundle, rec, "project/design_01/unit/attempt_00/round_00:writer_call:0"))
    assert escaped(rows[0]["reply"]) not in shown and escaped(rows[0]["fill"]) not in shown
    round_view = question(bundle, rec, "project/design_01/unit/attempt_00:line_round:1")
    own = json.loads((unit / "round_01/calls.jsonl").read_text().splitlines()[0])
    assert round_view["missing"][0] == {"evidence": "line_round_entry", "reason": "not_recorded"}
    assert "entry" not in round_view and round_view["requests"] == []
    assert escaped(own["reply"]) not in json.dumps(round_view) and escaped(own["fill"]) not in json.dumps(round_view)
    answer = outcome(bundle, rec, "project/design_01/unit/attempt_00:line_round:1")
    assert answer["successor"] == "project/design_01/unit/attempt_00:line_round:2" and answer["answers"]["decision"]
    episode = json.loads((unit / "inquiry_01/inquiry.json").read_text())["episodes"][0]
    shown = json.dumps(question(bundle, rec, "project/design_01/unit/attempt_00/inquiry_01:inquiry_episode:0"))
    assert escaped(episode["feedback"]) not in shown
    assert escaped(json.dumps(episode["observation"])) not in shown


def test_archived_published_v2_receiver_cut_is_unchanged_and_still_verifies(tmp_path):
    extract(ROOT / "experiments/stateful-build-20261127/results/checked-transition-corpus-v2.tar.gz", tmp_path)
    bundle = tmp_path / "bundle"
    rec = verify(bundle)
    assert rec["format"] == TRAJECTORY
    shown = question(bundle, rec, "build:receiver_attempt:5")
    assert shown["cut"] == "after_proposal_measurement"
    assert shown["comparison"]["lost"] and shown["histories"]
    assert {"baseline_observation", "histories_origin"}.isdisjoint(shown)
    for role in ("probe_01_source", "probe_02_source"):
        for ref in rec["iterations"][-1]["evidence"][role]:
            text = (bundle / "raw" / ref["artifact"]).read_text()
            assert text not in json.dumps(shown)
    assert "next_action" not in shown["comparison"]
    assert shown["requests"] and shown["missing"] == []


FOLIO = ROOT / "experiments/project-20261118/results/folio-fee-design-transition-corpus-v1.tar.gz"


@pytest.mark.skipif(not FOLIO.exists(), reason="the folio archive is not in this checkout")
def test_archived_folio_before_and_after_the_checked_design_transition(tmp_path):
    """The design that discovers the contradiction cannot see it; the next design's request carries it."""
    import tarfile

    bundle = tmp_path / "bundle"
    bundle.mkdir()
    with tarfile.open(FOLIO) as tar:
        tar.extractall(bundle, filter="data")
    rec = verify(bundle)
    learned = json.loads((bundle / "raw/project/design_01/design-learning.json").read_text())
    rule = learned["retained_rule"]
    before = question(bundle, rec, "project:project_design:1")
    after = question(bundle, rec, "project:project_design:2")
    assert rule not in json.dumps(before) and "rule:" not in json.dumps(before)
    assert "rule:" in json.dumps(after)
    answer = outcome(bundle, rec, "project:project_design:1")
    assert answer["successor"] == "project:project_design:2"
    assert rule in json.dumps(answer["answers"]["comparison"])
    scripted = question(bundle, rec, "project/design_02/unit/attempt_00:line_round:0")
    assert scripted["requests"] == [] and "entry" not in scripted
    assert scripted["missing"] == [{"evidence": "line_round_entry", "reason": "not_recorded"}]
