"""Scripted proposal/review at the prose-only receiver semantic entrance."""

import hashlib
import json

import pytest

from uroboros.harness import (
    build,
    contract,
    detective,
    local_calls,
    model,
    receiver_semantic,
    receiver_semantic_authoring,
    semantic_questions,
)

MODEL = "qwen3.5-4b"
NS = "receiver_semantic_authoring:"
PROSE = """stage sets the pending gain and returns None.
latch fixes the pending gain as the audible gain at that event.
level returns the audible gain; later staging does not change it.
"""
SIGNATURES = {
    "stage": "def stage(self, gain: int, /) -> None:",
    "latch": "def latch(self) -> None:",
    "level": "def level(self) -> int:",
}


def _citation(*numbers):
    return [{"line": n, "text": PROSE.splitlines()[n - 1]} for n in numbers]


def _proposal():
    return {
        "contract": {
            "format": "semantic.contract/1",
            "id": "latched_gain",
            "roles": {
                "at_latch": {"sort": "int", "domain": [2]},
                "after_latch": {"sort": "int", "domain": [6]},
                "audible": {"sort": "int", "domain": [2, 6]},
            },
            "definitions": {
                "audible_gain": {
                    "parameters": ["at_latch", "after_latch"],
                    "body": {"ref": "at_latch"},
                },
            },
            "obligations": [{
                "id": "audible_uses_latched_gain",
                "predicate": {"op": "eq", "args": [
                    {"ref": "audible"},
                    {"call": "audible_gain", "args": [{"ref": "at_latch"}, {"ref": "after_latch"}]},
                ]},
            }],
        },
        "policy": {
            "format": "semantic.policy/1",
            "sites": [{
                "id": "use_later_stage_instead",
                "owner": "definition",
                "name": "audible_gain",
                "path": [],
                "operator": "substitute_reference",
                "alternatives": [{"ref": "after_latch"}],
            }],
        },
        "probes": [],
        "experiments": [{
            "id": "stage_without_relatch",
            "roles": ["at_latch", "after_latch"],
            "output": "audible",
            "observe": "hear",
            "actions": [
                {"id": "before", "method": "stage", "requires": [],
                 "args": [{"ref": "at_latch"}], "expect": {"return": None}},
                {"id": "commit", "method": "latch", "requires": ["before"], "args": []},
                {"id": "later", "method": "stage", "requires": ["commit"],
                 "args": [{"ref": "after_latch"}]},
                {"id": "hear", "method": "level", "requires": ["later"], "args": []},
            ],
        }],
        "citations": {
            "obligations": {"audible_uses_latched_gain": _citation(2, 3)},
            "definitions": {"audible_gain": _citation(2, 3)},
            "probes": {},
            "experiments": {"stage_without_relatch": {"actions": {
                "before": _citation(1), "commit": _citation(2),
                "later": _citation(1, 3), "hear": _citation(3),
            }}},
        },
    }


def _script(*answers):
    requests = []

    def chat(_endpoint, payload, _timeout, _api):
        requests.append(payload["messages"][-1]["content"])
        assert len(requests) <= len(answers), "unexpected model call"
        answer = answers[len(requests) - 1]
        content = answer if isinstance(answer, str) else json.dumps({"answer": answer})
        return content, {"scripted": True}

    return requests, chat


def _propose(frame):
    return {"decision": "propose", "semantic_json": json.dumps(frame)}


def _review(decision="confirm"):
    return {"decision": decision, "reason": "Scripted verdict on the exact finite reading."}


def _seat(chat, *, prose=PROSE):
    return receiver_semantic_authoring.seat(prose, SIGNATURES, MODEL, chat=chat)


@pytest.mark.parametrize("derive", [False, True])
def test_build_attaches_receiver_semantic_opt_in(tmp_path, monkeypatch, derive):
    brief = tmp_path / "brief.txt"
    brief.write_text(PROSE)
    interface = tmp_path / "receiver.py"
    source = "class Receiver:\n    def level(self) -> int: ...\n"
    interface.write_text(source)
    received = []

    def fake_build(spec, *_args, **_kwargs):
        received.append(spec)
        return {"outcome": "done", "stage": "test"}

    monkeypatch.setattr(build, "build", fake_build)
    argv = ["build", str(brief), "--out", str(tmp_path / "run"),
            "--interface", str(interface), "--path", interface.name]
    if derive:
        argv.append("--derive-receiver-semantics")
    assert contract.main(argv) == 0
    [spec] = received
    assert spec["path"] == interface.name
    assert spec["prose"] == PROSE
    assert spec["interface"]["source"] == source
    if derive:
        assert spec["interface"]["derive_receiver_semantics"] is True
    else:
        assert "derive_receiver_semantics" not in spec["interface"]


@pytest.mark.parametrize("options", [[], ["--interface", "receiver.py"], ["--path", "receiver.py"]])
def test_build_receiver_semantics_requires_interface_and_path(tmp_path, capsys, options):
    argv = ["build", str(tmp_path / "missing.txt"), "--out", str(tmp_path / "run"),
            "--derive-receiver-semantics", *options]
    with pytest.raises(SystemExit) as exc:
        contract.main(argv)
    assert exc.value.code == 2
    assert "--derive-receiver-semantics requires --interface and --path" in capsys.readouterr().err


@pytest.mark.parametrize("binding_options", [["--state-bindings", "bindings.json"], ["--derive-state-bindings"]])
def test_build_receiver_semantics_excludes_state_bindings(tmp_path, capsys, binding_options):
    argv = ["build", str(tmp_path / "missing.txt"), "--out", str(tmp_path / "run"),
            "--interface", "receiver.py", "--path", "receiver.py",
            "--derive-receiver-semantics", *binding_options]
    with pytest.raises(SystemExit) as exc:
        contract.main(argv)
    assert exc.value.code == 2
    error = capsys.readouterr().err
    assert "--derive-receiver-semantics is not allowed with" in error
    assert binding_options[0] in error


def test_build_uses_reviewed_receiver_frame_to_request_a_checked_repair(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")

    brief = tmp_path / "brief.txt"
    brief.write_text(PROSE)
    interface = tmp_path / "receiver.py"
    interface.write_text("""class Receiver:
    def stage(self, gain: int, /) -> None:
        self._pending = gain

    def latch(self) -> None:
        self._audible = self._pending

    def level(self) -> int:
        return self._pending
""")
    out = tmp_path / "run"
    proposal = _proposal()
    author_requests, author_chat = _script(_propose(proposal), _review())
    writer_requests = []

    def read(name):
        return json.loads((out / name).read_text())

    def chat(endpoint, payload, timeout, api):
        if len(author_requests) < 2:
            assert not (out / "baseline").exists()
            if not author_requests:
                proposal_fields = payload["format"]["properties"]["answer"]["anyOf"][0]["properties"]
                assert set(proposal_fields) == {"decision", "semantic_json"}
                assert proposal_fields["semantic_json"]["type"] == "string"
            return author_chat(endpoint, payload, timeout, api)
        assert not writer_requests, "unexpected second writer request"
        writer_requests.append(payload)
        # Stop at the real handoff, not at a plan or a fabricated repair reply.
        assert read("semantic_question_01.json")["checked"]["action"] == "repair"
        raise model.TransportError("writer reply withheld for acceptance")

    monkeypatch.setattr(model, "chat", chat)
    code = contract.main([
        "--model", MODEL, "build", str(brief), "--interface", str(interface),
        "--path", interface.name, "--out", str(out), "--derive-receiver-semantics",
        "--interface-attempts", "1",
    ])
    result = read("build.json")
    assert code == 1 and result["outcome"] == "refused", result["residuals"]

    authored = read("receiver_semantic_authoring.json")
    assert authored["code"] == NS + "ready", authored
    authority = authored["authority"]
    assert authority["standing"] == "independent_model_confirmation"
    assert authority["independence"] == "known"
    assert authority["author"]["call"] != authority["confirmer"]["call"]
    _, review_request = author_requests
    assert authority["sheet_sha256"] == hashlib.sha256(review_request.encode()).hexdigest()
    sheet = json.loads(review_request)
    assert sheet["supplied_intent"] == PROSE
    assert sheet["declared_methods"] == {**SIGNATURES, "__init__": "def __init__(self):"}
    document = authored["document"]
    assert sheet["frame"] == {key: value for key, value in document.items() if key != "authority"}
    assert document["authority"]["source"].startswith(NS + authority["standing"] + ":")
    seated = read("receiver_semantic.json")["seated"]
    assert seated["authority"] == document["authority"]

    receipt = read("semantic_question_01.json")
    probe = receipt["plan"]["selected"]
    assert receipt["question"]["action"] == "observe"
    assert receipt["question"]["evidence"]["probe"] == probe
    [seated_probe] = seated["probes"]
    assert probe["id"] == seated_probe["id"] and probe["id"].startswith("stage_without_relatch:")
    assert probe["mode"] == "receiver" and probe["expected"] == 2
    assert probe["execution"]["point"] == 3
    steps = probe["execution"]["history"]["steps"]
    assert steps == [
        {"method": "stage", "args": [2], "kwargs": {}, "expect": {"return": None}},
        {"method": "latch", "args": [], "kwargs": {}},
        {"method": "stage", "args": [6], "kwargs": {}},
        {"method": "level", "args": [], "kwargs": {}},
    ]
    checked = receipt["checked"]
    assert checked["code"] == "semantic_epoch:ready" and checked["action"] == "repair"
    assert checked["epoch"]["basis"] == probe["basis"] == seated["basis"]
    assert receipt["observations"] == str(out / "baseline/observations.json")
    observations = read("baseline/observations.json")
    assert observations["code"] == "interface:observed"
    *prefix, witness = observations["rows"]
    assert [(r["step"]["method"], r["step"]["args"]) for r in observations["rows"]] == [
        (step["method"], step["args"]) for step in steps
    ]
    assert [row["status"] for row in prefix] == ["passed", "unjudged", "unjudged"]
    assert witness["status"] == "contradicted"
    assert witness["step"]["expect"] == {"return": 2} and witness["observed"] == {"return": 6}
    incumbent = checked["epoch"]["incumbent"]
    [row] = [row for row in incumbent["rows"] if row["standing"] == "contradicted"]
    assert row["id"] == f"probe:{probe['id']}:3"
    assert row["witness"]["observation"] == witness

    baseline = out / "baseline" / interface.name
    assert baseline.read_bytes() == interface.read_bytes()
    digest = hashlib.sha256(baseline.read_bytes()).hexdigest()
    [attempt] = result["attempts"]
    assert receipt["source_sha256"] == incumbent["source"] == digest
    assert observations["semantic_execution"]["source"] == attempt["baseline"] == digest
    [request] = writer_requests
    assert read("attempt_01/request.json") == request
    assert set(request["format"]["properties"]) == set(SIGNATURES)
    assert all(header in request["messages"][-1]["content"] for header in SIGNATURES.values())
    handoff = request["messages"][-1]["content"].split("Semantic receiver decision from checked evidence:\n")[1]
    sent, _ = json.JSONDecoder().raw_decode(handoff)
    assert sent["action"] == "repair" and sent["evidence"]["source"] == digest
    assert row["id"] in sent["evidence"]["obligations"]
    assert attempt["code"] == "interface:transport_unavailable"
    assert attempt["counters"]["completed_replies"] == 0
    assert not (out / "attempt_01" / "reply.txt").exists()
    assert not (out / "attempt_01" / "candidate").exists()
    assert "selected" not in result


def test_an_independently_reviewed_frame_goes_to_normal_seating():
    proposal = _proposal()
    requests, chat = _script(_propose(proposal), _review())
    result = _seat(chat)

    assert result["code"] == NS + "ready", result
    assert len(requests) == 2
    authority = result["authority"]
    assert authority["standing"] == "independent_model_confirmation"
    assert authority["independence"] == "known"
    assert authority["author"]["call"].startswith("receiver_semantic_propose:")
    assert authority["confirmer"]["call"].startswith("receiver_semantic_review:")
    assert authority["sheet_sha256"] == hashlib.sha256(requests[1].encode()).hexdigest()
    assert result["source"] == {
        "sha256": hashlib.sha256(PROSE.encode()).hexdigest(),
        "citations": proposal["citations"],
    }
    assert [row["outcome"] for row in result["calls"]] == ["admitted", "admitted"]
    assert json.loads(requests[0])["declared_methods"] == SIGNATURES
    sheet = json.loads(requests[1])
    assert sheet["supplied_intent"] == PROSE
    assert sheet["declared_methods"] == SIGNATURES
    document = result["document"]
    assert sheet["frame"] == {key: value for key, value in document.items() if key != "authority"}
    assert document["authority"]["source"].startswith(NS + "independent_model_confirmation:")
    assert document["contract"]["obligations"][0]["source"].startswith("line 2: latch fixes")

    prepared = receiver_semantic.prepare(document, SIGNATURES)
    assert prepared["code"] == receiver_semantic.READY
    plan = semantic_questions.plan(prepared["seated"], prepared["family"], None)
    assert plan["code"] == "semantic_questions:ready"
    [row] = plan["comparisons"]
    [rival] = row["rivals"].values()
    assert row["target"] == [2] and rival == [6]
    assert type(plan["selected"]["expected"]) is int
    prefix = receiver_semantic.history(plan)["prefix"]
    assert [step["method"] for step in prefix["steps"]] == ["stage", "latch", "stage", "level"]
    assert [step["args"] for step in prefix["steps"]] == [[2], [], [6], []]
    assert prefix["steps"][0]["expect"] == {"return": None}
    assert prefix["steps"][-1]["expect"] == {"return": 2}


@pytest.mark.parametrize("decision", ["dissent", "abstain"])
def test_review_may_decline_an_exact_valid_proposal(decision):
    requests, chat = _script(_propose(_proposal()), _review(decision))
    result = _seat(chat)
    assert result["code"] == NS + "review_" + decision
    assert result["authority"]["standing"] == "review_" + decision
    assert len(requests) == len(result["calls"]) == 2
    assert "document" not in result


@pytest.mark.parametrize("identity", ["missing", "same"])
def test_review_must_have_known_independent_identity(monkeypatch, identity):
    requests, chat = _script(_propose(_proposal()), _review())
    ask = local_calls.ask
    identities = []

    def corrupted(*args, **kwargs):
        receipt = ask(*args, **kwargs)
        if identities:
            receipt["identity"] = None if identity == "missing" else identities[0]
        identities.append(receipt["identity"])
        return receipt

    monkeypatch.setattr(local_calls, "ask", corrupted)
    result = _seat(chat)
    assert result["code"] == NS + ("review_identity" if identity == "missing" else "independence")
    assert len(requests) == len(result["calls"]) == 2
    assert "document" not in result


def test_reader_abstention_never_falls_back_to_grant_an_obligation():
    requests, chat = _script({"decision": "abstain", "reason": "No supported history."})
    result = _seat(chat)
    assert result["code"] == NS + "author_abstained"
    assert len(requests) == 1
    assert "document" not in result


@pytest.mark.parametrize("wire", ['{"contract": {}, "contract": {}}', '{"contract": NaN}', '{"contract": {} "policy": {}}'])
def test_non_strict_model_json_is_refused(wire):
    requests, chat = _script({"decision": "propose", "semantic_json": wire})
    result = _seat(chat)
    assert result["code"] == NS + "invalid_proposal"
    assert len(requests) == 1
    assert "document" not in result


def test_a_duplicate_review_verdict_cannot_confirm():
    requests, chat = _script(_propose(_proposal()),
                             '{"answer":{"decision":"dissent","decision":"confirm","reason":"Ambiguous."}}')
    result = _seat(chat)
    assert result["code"] == NS + "invalid_reply", result
    assert len(requests) == len(result["calls"]) == 2
    assert "document" not in result


def test_exact_authored_example_trumps_a_compiler_prediction():
    frame = _proposal()
    frame["contract"]["roles"]["at_latch"]["domain"] = [1]
    frame["contract"]["roles"]["audible"]["domain"] = [1, 6]
    # True cannot be treated as the proposed integer outcome 1 on the same calls.
    prose = PROSE + "\nstage(1) returns None\nlatch() returns None\nstage(6) returns None\nlevel() returns True\n"
    requests, chat = _script(_propose(frame))
    result = _seat(chat, prose=prose)
    assert result["code"] == NS + "history_conflict", result
    assert result["compiler"]["code"] == "state_contract:conflicting_history"
    assert len(requests) == 1


def _mutate(frame, fault):
    graph = frame["experiments"][0]
    actions = graph["actions"]
    cited = frame["citations"]
    if fault == "obligation":
        cited["obligations"]["audible_uses_latched_gain"] = _citation(2)
        cited["obligations"]["audible_uses_latched_gain"][0]["line"] = 3
    elif fault == "definition":
        del cited["definitions"]["audible_gain"]
    elif fault == "expectation":
        cited["experiments"][graph["id"]]["actions"]["before"][0]["text"] += " revised"
    elif fault == "undeclared":
        # An action outside the observed dependency closure still must be admitted.
        actions.append({"id": "dead", "requires": [], "method": "secret", "args": []})
        cited["experiments"][graph["id"]]["actions"]["dead"] = _citation(1)
    elif fault == "binding":
        del actions[0]["args"][:]
        actions[0]["kwargs"] = {"gain": {"ref": "at_latch"}}
    elif fault == "cycle":
        actions[0]["requires"] = ["hear"]
    elif fault == "guard":
        # The audible value is not fixed by this probe's input alone once this
        # additional role is introduced. An open guard cannot authorize a call.
        frame["contract"]["roles"]["switch"] = {"sort": "bool", "domain": [False, True]}
        actions[0]["when"] = {"ref": "switch"}
    elif fault == "unsafe_action":
        actions[0]["capture"] = "raw"
        actions[1] = {"id": "commit", "requires": ["before"],
                      "action": "set_item", "handle": "raw", "path": [True], "value": 9}
    elif fault == "typed_domain":
        frame["contract"]["roles"]["after_latch"]["domain"] = [True]
    elif fault == "typed_alternative":
        frame["contract"]["roles"]["switch"] = {"sort": "bool", "domain": [False, True]}
        frame["policy"]["sites"][0]["alternatives"] = [{"ref": "switch"}]
    elif fault == "ungrounded_alternative":
        frame["contract"]["roles"]["after_latch"]["domain"] = [2]


@pytest.mark.parametrize(("fault", "code"), [
    ("obligation", "source"), ("definition", "source"), ("expectation", "source"),
    ("undeclared", "public_operation"), ("binding", "public_operation"),
    ("cycle", "ungrounded_graph"), ("guard", "ungrounded_graph"),
    ("unsafe_action", "ungrounded_graph"), ("typed_domain", "compiler_refused"),
    ("typed_alternative", "invalid_policy"), ("ungrounded_alternative", "insufficient_evidence"),
])
def test_no_reviewer_can_override_a_deterministic_refusal(fault, code):
    frame = _proposal()
    _mutate(frame, fault)
    requests, chat = _script(_propose(frame))
    result = _seat(chat)
    assert result["code"] == NS + code, result
    assert len(requests) == len(result["calls"]) == 1
    assert "document" not in result


@pytest.mark.parametrize("fault", ["foreign_source", "unbound_handle"])
def test_explicit_probe_cannot_smuggle_an_expectation_or_unsafe_action(fault):
    frame = _proposal()
    id_ = "literal_control"
    steps = [
        {"method": "stage", "args": [2], "expect": {"return": None}},
        {"method": "latch"}, {"method": "level"},
    ]
    frame["probes"] = [{
        "id": id_, "mode": "receiver", "bind": {"at_latch": 2, "after_latch": 6},
        "output": "audible", "execution": {"history": {"steps": steps}, "point": 2},
    }]
    frame["citations"]["probes"][id_] = _citation(1, 2, 3)
    if fault == "foreign_source":
        frame["citations"]["probes"][id_][0]["text"] = "stage returns 0."
        expected = "source"
    else:
        steps[1] = {"action": "set_item", "handle": "uncaptured", "path": [0], "value": 6}
        expected = "public_operation"
    requests, chat = _script(_propose(frame))
    result = _seat(chat)
    assert result["code"] == NS + expected, result
    assert "document" not in result and len(requests) == 1


def test_review_does_not_answer_a_pending_intent_probe():
    frame = _proposal()
    frame["probes"] = [{"id": "permission", "mode": "intent", "bind": {
        "at_latch": 2, "after_latch": 6,
    }, "output": "audible"}]
    frame["citations"]["probes"]["permission"] = _citation(3)
    [obligation] = frame["contract"]["obligations"]
    latched = obligation["predicate"]
    pending = {"op": "eq", "args": [{"ref": "audible"}, {"ref": "after_latch"}]}
    obligation["predicate"] = {"op": "or", "args": [latched, pending]}
    frame["policy"]["sites"] = [{
        "id": "only_latched", "operator": "replace_relation", "owner": "obligation",
        "name": obligation["id"], "path": [], "alternatives": [latched],
    }]
    new_line = "level may report either the latched audible gain or the pending gain."
    prose = PROSE.replace(PROSE.splitlines()[2], new_line)
    cited = frame["citations"]
    span_lists = [refs for section in ("obligations", "definitions", "probes") for refs in cited[section].values()]
    span_lists.extend(cited["experiments"]["stage_without_relatch"]["actions"].values())
    for refs in span_lists:
        for span in refs:
            if span["line"] == 3:
                span["text"] = new_line
    _, chat = _script(_propose(frame), _review())
    result = _seat(chat, prose=prose)
    assert result["code"] == NS + "ready", result
    assert result["document"]["probes"] == frame["probes"]
    prepared = receiver_semantic.prepare(result["document"], SIGNATURES)
    plan = semantic_questions.plan(prepared["seated"], prepared["family"], None)
    assert plan["selected"]["mode"] == "intent"
    assert "execution" not in plan["selected"]
    assert "expected" not in plan["selected"]
    assert all(row["target"] == [2, 6] for row in plan["comparisons"])
    assert receiver_semantic.Session(prepared["seated"], prepared["family"]).advance(
        "question", plan=plan
    )["action"] == "ask_intent"
