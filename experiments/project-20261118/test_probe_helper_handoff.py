"""The matched helper exposure and both outcome measurements are reproducible offline."""

import copy
import json

import probe_helper_handoff as probe
import pytest

from uroboros.harness import local_calls, project_partition, project_translation
from uroboros.semantics.interface import read_interface


@pytest.fixture
def frozen():
    return probe.recorded_pair()[0]


def _proposal(frozen):
    choice = copy.deepcopy(frozen["historical_full"])
    choice["public"]["behavior"] = {"kind": "prose", "text": "Return charge_impl(text)."}
    helper, size = choice["helpers"]
    helper["behavior"] = {"kind": "prose", "text": frozen["helper"]["rendered"]}
    size.update(name="length", behavior={"kind": "prose", "text": "Return the length of text."})
    return choice


def _grade(frozen, choice):
    return probe.grade(frozen, json.dumps({"answer": choice}), frozen["historical_author"])


def test_pair_uses_exact_archived_authors_and_removes_one_field(frozen):
    no, yes = (frozen["payloads"][arm] for arm in probe.ARMS)
    intervention = copy.deepcopy(yes)
    prompt = json.loads(intervention["messages"][0]["content"])
    evidence = prompt["behavior_redesign"]
    assert evidence["requested_by"]["call"] == "project_behavior_revision:e749b18f05174207bb53076958984005"
    [helper] = evidence.pop("earlier_hypotheses")["hypotheses"]
    assert helper["origin"]["call"] == "project_behavior_revision:77a7ccfc6e4d45e699d6968db727ed97"
    assert helper["rendered"] == "Return (length(text) times 3)."
    intervention["messages"][0]["content"] = json.dumps(prompt, ensure_ascii=False)
    assert intervention == no
    assert no["options"] == {"temperature": 0, "num_ctx": 16384, "num_predict": 2048}


def test_current_semantics_reaches_review_before_the_archived_length_redesign(tmp_path, monkeypatch):
    monkeypatch.setattr(probe.model, "chat", lambda *_: pytest.fail("the historical redesign no longer applies"))
    monkeypatch.setattr(probe, "_basis", lambda: pytest.fail("no live preflight is needed after path divergence"))
    out = tmp_path / "current"
    result = probe.execute(out, "a-live-run-was-requested")
    assert result["status"] == "not_applicable" and result["model_calls"] == 0 and result["arms"] == {}
    observed = result["applicability"]
    assert observed["expected"] == {"operation": "project_behavior_revision", "function": "length"}
    assert observed["actual"] == {"operation": "project_translation_review", "function": None}
    assert observed["answered"] == 1 and observed["completed"][0]["function"] == "charge_impl"
    calls = json.loads((out / "scripted-replay/calls.json").read_bytes())
    assert [row["value"]["outcome"] for row in calls] == ["replace"]
    current = json.loads((out / "scripted-replay/changed-request.json").read_bytes())
    assert "rendered_functions" in json.loads(current["payload"]["messages"][0]["content"])
    archive = result["recorded"]
    assert archive["revision"] == probe.MEASURED_REVISION
    assert archive["report"]["arms"]["without_helper"]["stage"] == "bindings"
    assert archive["report"]["arms"]["with_helper"]["helper"]["status"] == "unreadable"
    assert not list(out.rglob("call_*.json"))


def test_grade_distinguishes_changed_behavior_frame_and_scope(frozen):
    old = _grade(frozen, frozen["historical_full"])
    assert old["stage"] == "behavior" and old["helper"]["status"] == "unreadable"
    assert [f["code"] for f in old["findings"]] == ["project:behavior_call_arity", "project:behavior_operand_count"]
    choice = _proposal(frozen)
    good = _grade(frozen, choice)
    assert good["stage"] == "graph_ready" and good["helper"]["status"] == "retained"
    assert good["edges"]["edges"] == {"stamp_rate": ["stamp_rate_impl"], "stamp_rate_impl": []}
    assert good["admission"] == good["independent_acceptance"] == "unmeasured"
    choice["helpers"][0]["behavior"]["text"] = "Return length(text)."
    changed = _grade(frozen, choice)["helper"]
    assert changed["status"] == "revised" and not changed["matched_claims"] and changed["matched_frame"]
    choice = _proposal(frozen)
    choice["helpers"][-1]["implementation_module"] = "support"
    moved = _grade(frozen, choice)["helper"]
    assert moved["status"] == "revised" and moved["matched_claims"] and not moved["matched_frame"]
    choice["helpers"] = []
    assert _grade(frozen, choice)["helper"]["status"] == "omitted"
    assert probe.grade(frozen, "not a reply", frozen["historical_author"])["stage"] == "invalid_reply"
    assert _grade(frozen, {"outcome": "abstain", "reason": "Unsettled."})["stage"] == "abstained"


def test_prose_choice_relative_owners_and_reply_envelope(frozen):
    raw = _proposal(frozen)
    raw["outcome"] = "proposed"
    for row in [raw["public"], *raw["helpers"]]:
        row["prose"] = row.pop("behavior")["text"]
    for row in raw["helpers"]:
        del row["return_type"]
    assert _grade(frozen, raw)["stage"] == "graph_ready"
    assert probe.grade(frozen, json.dumps(raw), frozen["historical_author"])["stage"] == "invalid_reply"
    assert probe.grade(frozen, json.dumps({"answer": raw, "extra": True}), frozen["historical_author"])["stage"] == "invalid_reply"
    branches = frozen["payloads"]["with_helper"]["format"]["properties"]["answer"]["anyOf"]
    assert {b["properties"]["outcome"]["enum"][0] for b in branches} == {"proposed", "composed", "abstain"}
    assert all("separate_module" not in b["properties"].get("public", {}).get("properties", {}) for b in branches)
    # When an actual layout repair did supply a relative role, use its existing resolver.
    relative = copy.deepcopy(frozen)
    form = project_partition.wire_form(project_translation.proposal_form(read_interface(frozen["brief"])))
    for payload in relative["payloads"].values():
        payload["format"]["properties"]["answer"] = form
    raw["public"]["separate_module"] = raw["public"].pop("implementation_module")
    assert local_calls.matches(raw, form)
    assert _grade(relative, raw)["stage"] == "graph_ready"


def test_scripted_http_pair_persists_both_wires_and_actual_counters(frozen, tmp_path, monkeypatch):
    # Exercise the transport on the sealed pair, independently of whether the
    # current controller still makes the historical paired decision.
    monkeypatch.setattr(probe, "prepare", lambda _out: frozen)
    basis = {"revision": "fixture", "model": frozen["model"]}
    monkeypatch.setattr(probe, "_basis", lambda: basis)
    monkeypatch.setattr(probe, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)
    replies = iter((frozen["historical_full"], _proposal(frozen)))

    def scripted(_url, _request, _timeout):
        return {"message": {"content": json.dumps({"answer": next(replies)})}, "eval_count": 23, "done_reason": "stop"}

    monkeypatch.setattr(probe.model, "_post", scripted)
    out = tmp_path / "pair"
    result = probe.execute(out, "fixture")
    assert result["status"] == "completed" and result["model_calls"] == 2
    assert [result["arms"][arm]["stage"] for arm in probe.ARMS] == ["behavior", "graph_ready"]
    for arm in probe.ARMS:
        assert result["arms"][arm]["reported_tokens"] == {"prompt": None, "output": 23}
        actual = json.loads((out / arm / "call_0000.json").read_bytes())
        assert actual["request"] == frozen["payloads"][arm] and actual["status"] == "returned"
        assert actual["timeout_seconds"] == frozen["timeout"]
    with pytest.raises(FileExistsError):
        probe.execute(out, "fixture")
    with pytest.raises(ValueError, match="environment_changed"):
        probe.execute(tmp_path / "wrong-basis", "unexpected")
    assert not (tmp_path / "wrong-basis" / probe.ARMS[0]).exists()


def test_missing_and_null_envelopes_keep_both_observations(frozen, tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "prepare", lambda _out: frozen)
    monkeypatch.setattr(probe, "_basis", lambda: {"revision": "fixture", "model": frozen["model"]})
    monkeypatch.setattr(probe, "_clean", lambda: True)
    monkeypatch.setattr(probe.model, "_note_used", lambda *_: None)
    calls = []

    def scripted(*_args):
        calls.append(True)
        if len(calls) == 1:
            raise probe.model.TransportError("scripted timeout")

    monkeypatch.setattr(probe.model, "_post", scripted)
    out = tmp_path / "faults"
    result = probe.execute(out, "fixture")
    assert result["model_calls"] == 2
    assert [result["arms"][a]["stage"] for a in probe.ARMS] == ["transport_fault", "invalid_transport_envelope"]
    assert all(row["reported_tokens"] == {"prompt": None, "output": None} for row in result["arms"].values())
    first, second = (json.loads((out / a / "call_0000.json").read_bytes()) for a in probe.ARMS)
    assert "raw_response" not in first and second["raw_response"] is None
