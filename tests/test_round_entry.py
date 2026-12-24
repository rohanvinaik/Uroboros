"""The line saves what it holds at the instant it decides to play a round, apart from what the round then produces.

The model and Detective boundary is scripted here; the line, its ledger, repair records and routing are production."""

import hashlib
import json
from types import SimpleNamespace

import pytest

from uroboros.harness import admission, contract, learning, line, run

UNIT = {"body": [{"function": "worker", "code": None}]}


def handback(function, ending, decision=None):
    return {"function": function, "ending": ending, "decision": decision, "doctor": None, "receivers": ["admission"]}


def scripted(monkeypatch, plays):
    """contract.play over a list of behaviours; each receives (path, folder, options) and returns the record."""
    seen = []

    def play(path, folder, model, **options):
        seen.append((path, folder))
        return plays[len(seen) - 1](path, folder, options)

    monkeypatch.setattr(contract, "play", play)
    return seen


def after(path, folder, options, *, code, rows, marker=0):
    """What a round produces: a filled contract, hand-backs and an enlarged ledger."""
    folder.mkdir(exist_ok=True)
    filled = json.loads(path.read_text())
    filled["body"][0]["code"] = code
    (folder / "contract.json").write_text(json.dumps(filled))
    (folder / "handbacks.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    options["learning_memory"]["after_marker"] = marker
    (folder / "play.json").write_text(json.dumps({"outcome": f"AFTER-{marker}"}))
    return {"done": not rows}


def entry(out, index):
    return json.loads((out / f"round_{index:02d}/entry.json").read_text())


def source(tmp_path):
    path = tmp_path / "input.json"
    path.write_text(json.dumps(UNIT))
    return path


def test_each_round_holds_its_own_entering_state_and_not_the_after_state(tmp_path, monkeypatch):
    rows = [handback("worker", "transport")]
    plays = [lambda p, f, o: after(p, f, o, code="A", rows=rows, marker=1), lambda p, f, o: after(p, f, o, code="B", rows=rows, marker=2)]
    scripted(monkeypatch, plays)
    out = tmp_path / "line"
    src = source(tmp_path)
    line.execute_line(src, out, "qwen3.5-4b", "local", 2)
    first, second = entry(out, 0), entry(out, 1)
    assert first["format"] == "uroboros-round-entry/1" and "not a record of any model request" in first["standing"]
    assert first["contract"]["value"] == UNIT
    assert first["contract"]["sha256"] == hashlib.sha256(src.read_bytes()).hexdigest()
    assert first["contract"]["digest"] == contract.contract_digest(UNIT)
    assert first["action"] == {"step": "initial"} and first["open_findings"] == {} and first["excluded"] == []
    assert first["learning"] == learning.empty() and first["prior_rounds"] == []
    assert first["grant"] == {"model": "qwen3.5-4b", "contract_writer": None, "admission": "local-harness"}
    # The second round is a replay of the first: it enters on the first round's filled contract and ledger.
    assert second["action"] == {"step": "replay", "of": str(out / "round_00")}
    assert second["contract"]["path"] == str(out / "round_00/contract.json")
    assert second["contract"]["value"]["body"][0]["code"] == "A"
    assert second["learning"] == {**learning.empty(), "after_marker": 1}
    assert second["prior_rounds"] == ["round_00"] and second["replay_of"] == str(out / "round_00")
    assert second["open_findings"]["worker"]["ending"] == "transport"
    assert second["open_findings"]["worker"]["round"] == "round_00"
    # What a round produced is in its own files, never in its entry.
    assert "AFTER" not in json.dumps(first) and json.loads((out / "round_00/play.json").read_text())["outcome"] == "AFTER-1"
    assert first["contract"]["value"]["body"][0]["code"] is None


def test_two_futures_with_the_same_entering_state_save_the_same_entry(tmp_path, monkeypatch):
    src = source(tmp_path)
    futures = {
        "stops": [lambda p, f, o: after(p, f, o, code="X", rows=[], marker=7)],
        "continues": [
            lambda p, f, o: after(p, f, o, code="Y", rows=[handback("worker", "transport")], marker=9),
            lambda p, f, o: after(p, f, o, code="Z", rows=[], marker=10),
        ],
    }
    for name, plays in futures.items():
        scripted(monkeypatch, plays)
        line.execute_line(src, tmp_path / name, "qwen3.5-4b", "local", 2)
    stops, continues = entry(tmp_path / "stops", 0), entry(tmp_path / "continues", 0)
    assert stops == continues
    assert not (tmp_path / "stops/round_01").exists() and (tmp_path / "continues/round_01").exists()
    assert json.loads((tmp_path / "stops/round_00/play.json").read_text()) != json.loads(
        (tmp_path / "continues/round_00/play.json").read_text()
    )


def test_a_reissue_names_its_cause_the_open_finding_and_the_repair_record(tmp_path, monkeypatch):
    def function(name, children):
        return {
            "function": name, "functions": children,
            "doc": {"prose": "Return a value.", "operations": []},
            "signature": {"args": {}},
            "code": [{"_type": "Return", "value": {"_type": "Constant", "value": 0}}],
            "intent_test": {"source": f"def test_{name}(): pass"},
        }

    src = tmp_path / "input.json"
    src.write_text(json.dumps({"path": "unit.py", "body": [function("total", [])]}))
    failure = {"failing_tests": ["tests/test_unit.py::test_total"]}
    decision = {"code": "fix_failing_test"}

    def first(path, folder, options):
        folder.mkdir()
        (folder / "contract.json").write_text(path.read_text())
        (folder / "handbacks.jsonl").write_text(json.dumps(handback("total", "audit:fix_failing_test", decision)) + "\n")
        options["learning_memory"]["after_marker"] = 1
        return {"done": False, "detective": {"functions": {"total": {"runs": [failure]}}}}

    def second(path, folder, options):
        folder.mkdir()
        (folder / "contract.json").write_text(path.read_text())
        (folder / "handbacks.jsonl").write_text("")
        return {"done": True}

    scripted(monkeypatch, [first, second])
    monkeypatch.setattr(contract, "reissue", lambda unit, _target: ("unwritten", unit, {}))
    monkeypatch.setattr(admission, "admit", lambda *_a, **_k: {"outcome": "checked"})
    monkeypatch.setattr(run, "invoke", lambda *_a, **_k: SimpleNamespace(status="admitted", values={"decision": "code_wrong"}, to_dict=dict))
    out = tmp_path / "line"
    line.execute_line(src, out, "qwen3.5-4b", "local", 2)
    start, again = entry(out, 0), entry(out, 1)
    assert start["repairs"] == {} and start["action"]["step"] == "initial"
    assert again["action"]["step"] == "reissue" and again["action"]["function"] == "total"
    assert again["action"]["ending"] == "audit:fix_failing_test" and again["action"]["judgment"] == "code_wrong"
    assert again["contract"]["path"] == str(out / "reissue_01.json")
    assert again["repairs"]["total"]["observations"] == failure
    assert again["repairs"]["total"]["prior_code"] == "def total():\n    return 0"
    assert again["open_findings"]["total"] == {
        "ending": "audit:fix_failing_test", "decision": decision, "observations": failure,
        "round": "round_00", "snapshot_digest": again["open_findings"]["total"]["snapshot_digest"],
    }
    assert again["learning"]["after_marker"] == 1 and "after_marker" not in start["learning"]


def test_an_interrupted_round_still_has_its_entry(tmp_path, monkeypatch):
    def interrupted(path, folder, options):
        folder.mkdir()
        raise KeyboardInterrupt

    scripted(monkeypatch, [interrupted])
    out = tmp_path / "line"
    with pytest.raises(KeyboardInterrupt):
        line.execute_line(source(tmp_path), out, "qwen3.5-4b", "local", 2)
    assert entry(out, 0)["contract"]["value"] == UNIT and not (out / "round_00/play.json").exists()


def test_a_receipt_that_cannot_be_written_leaves_the_round_unrecorded(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(line, "round_entry", lambda *a, **k: (_ for _ in ()).throw(ValueError("not strict json")))
    scripted(monkeypatch, [lambda p, f, o: after(p, f, o, code="A", rows=[], marker=0)])
    out = tmp_path / "line"
    result = line.execute_line(source(tmp_path), out, "qwen3.5-4b", "local", 2)
    assert result["rounds"] == [] and (out / "round_00/play.json").exists()
    assert not (out / "round_00/entry.json").exists()
    assert "round entry not recorded" in capsys.readouterr().err
