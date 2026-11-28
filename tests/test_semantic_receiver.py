"""A named semantic distinction changes a real receiver move before a writer reply."""

import hashlib
import json
from pathlib import Path

import pytest

from uroboros.harness import contract, detective, model

FIXTURE = Path(__file__).parent / "fixtures" / "semantic_evaluator.json"

PROSE = """put sets an expiry and returns None.
save records the remaining lifetime and returns None.
restore starts the saved remaining lifetime at the restore time and returns None.
visible_at returns whether the requested time is earlier than the resulting expiry.

put(10) returns None
save(2) returns None
restore(20) returns None
visible_at(20) returns True
"""

SOURCE = """class SavedLifetime:
    def __init__(self):
        self.expiry = 0
        self.saved = 0
        self.original = 0

    def put(self, expiry: int) -> None:
        self.expiry = expiry
        self.original = expiry

    def save(self, now: int) -> None:
        self.saved = self.expiry - now

    def restore(self, now: int) -> None:
        self.expiry = now + self.original

    def visible_at(self, now: int) -> bool:
        return now < self.expiry
"""


def _read(path):
    return json.loads(path.read_text())


def _build(tmp_path, name, semantic=None, *, source=SOURCE):
    spec = {
        "path": "saved_lifetime.py",
        "prose": PROSE,
        "interface": {"module": None, "source": source, "starter": source},
    }
    if semantic is not None:
        spec["interface"]["semantic"] = semantic
    brief = tmp_path / f"{name}.json"
    brief.write_text(json.dumps(spec))
    out = tmp_path / name
    code = contract.main(
        [
            "--model",
            "qwen3.5-4b",
            "build",
            str(brief),
            "--out",
            str(out),
            "--interface-attempts",
            "2",
        ]
    )
    return code, _read(out / "build.json")


def _semantic(authored):
    return {
        **{key: authored[key] for key in ("contract", "probes", "policy")},
        "authority": {"kind": "authored", "source": "saved lifetime fixture"},
    }


def test_checked_semantic_probe_changes_delivery_to_repair_before_writer_reply(
    tmp_path, monkeypatch
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    authored = _read(FIXTURE)
    expected = authored["expected"]
    semantic = _semantic(authored)

    def unexpected_writer(*_args, **_kwargs):
        pytest.fail("The control has no disagreement in its ordinary histories")

    monkeypatch.setattr(model, "chat", unexpected_writer)
    code, control = _build(tmp_path, "control")
    assert code == 0 and control["outcome"] == "checked_histories", control
    assert not control["attempts"]

    out = tmp_path / "semantic"
    requested = []

    def withheld_writer(_endpoint, payload, _timeout, _api):
        requested.append(payload)
        assert len(requested) == 1
        first = _read(out / "semantic_question_01.json")
        second = _read(out / "semantic_question_02.json")
        assert first["question"]["action"] == "observe"
        assert second["question"]["action"] == "observe"
        assert first["plan"]["selected"]["id"] == expected["first_question"]
        late = second["plan"]["selected"]
        assert late["id"] == expected["second_question"]
        assert late["expected"] is expected["target"][late["id"]]
        assert first["checked"]["action"] == "inspect_observation"
        assert any(
            row["standing"] == "unreached"
            for row in first["checked"]["epoch"]["incumbent"]["rows"]
        )
        assert all(
            row["standing"] != "contradicted"
            for row in first["checked"]["epoch"]["incumbent"]["rows"]
        )
        changed = second["checked"]
        assert changed["action"] == "repair", second

        observations = _read(out / "semantic_observations_02" / "observations.json")
        [witness] = [
            row for row in observations["rows"] if row["status"] == "contradicted"
        ]
        assert witness["step"]["method"] == "visible_at"
        assert witness["step"]["args"] == [25]
        assert witness["step"]["expect"] == {"return": False}
        assert witness["observed"] == {"return": True}
        incumbent = changed["epoch"]["incumbent"]
        assert incumbent["source"] == hashlib.sha256(SOURCE.encode()).hexdigest()
        assert changed["epoch"]["basis"] == late["basis"]
        [checked_row] = [
            row for row in incumbent["rows"] if row["standing"] == "contradicted"
        ]
        assert checked_row["id"] == f"probe:{late['id']}:3"
        assert checked_row["witness"]["observation"] == witness
        assert checked_row["id"] in changed["evidence"]["obligations"]
        assert "Semantic receiver decision" in payload["messages"][-1]["content"]
        raise model.TransportError("writer reply withheld for acceptance")

    monkeypatch.setattr(model, "chat", withheld_writer)
    code, decision = _build(tmp_path, "semantic", semantic)

    assert code == 1 and decision["outcome"] == "refused", decision
    assert len(requested) == 1
    [attempt] = decision["attempts"]
    assert attempt["code"] == "interface:transport_unavailable"
    assert attempt["semantic_request"]["action"] == "repair"
    assert attempt["construction"]["scope"] == ["put", "save", "restore", "visible_at"]
    assert set(requested[0]["format"]["properties"]) == set(
        attempt["construction"]["scope"]
    )
    assert attempt["counters"]["completed_replies"] == 0
    assert _read(out / "attempt_01" / "request.json") == requested[0]
    assert not (out / "attempt_01" / "reply.txt").exists()
    assert not (out / "attempt_01" / "candidate").exists()
    assert (out / "baseline" / "saved_lifetime.py").read_bytes() == Path(
        control["selected"]
    ).read_bytes()


def test_satisfying_both_semantic_probes_reaches_existing_delivery_gate(
    tmp_path, monkeypatch
):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    authored = _read(FIXTURE)
    source = SOURCE.replace("now + self.original", "now + self.saved")

    def unexpected_writer(*_args, **_kwargs):
        pytest.fail("A conforming starter needs no writer after the probes")

    monkeypatch.setattr(model, "chat", unexpected_writer)
    code, result = _build(tmp_path, "correct", _semantic(authored), source=source)
    assert code == 0 and result["outcome"] == "checked_histories", result
    assert result["attempts"] == []
    out = tmp_path / "correct"
    late = _read(out / "semantic_question_02.json")
    assert late["checked"]["action"] == "deliver"
    assert late["checked"]["epoch"]["asked"] == [
        authored["expected"][key] for key in ("first_question", "second_question")
    ]
    assert result["selected_sha256"] == hashlib.sha256(source.encode()).hexdigest()


def test_receiver_hands_back_intent_without_running_its_writer(tmp_path, monkeypatch):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("requires the candidate sandbox")
    semantic = _semantic(_read(FIXTURE))
    for probe in semantic["probes"]:
        probe["mode"] = "intent"
        del probe["execution"]

    def unexpected_writer(*_args, **_kwargs):
        pytest.fail("The writer cannot answer an intent question")

    monkeypatch.setattr(model, "chat", unexpected_writer)
    code, result = _build(tmp_path, "intent", semantic)
    assert code == 1 and result["outcome"] == "refused", result
    assert result["attempts"] == []
    assert [row["code"] for row in result["residuals"]] == [
        "interface:semantic_intent_open"
    ]
    out = tmp_path / "intent"
    question = _read(out / "semantic_question_01.json")
    assert question["question"]["action"] == "ask_intent"
    assert not (out / "semantic_observations_01").exists()
