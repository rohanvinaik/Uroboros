import hashlib
import json
from pathlib import Path

import pytest

from scripts.record_run import FORMAT, LEGACY, pack, verify
from scripts.session_arc import question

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
    w(raw / "grading/result.json", {"source_sha256": H["writer"]})
    with pytest.raises(ValueError, match="different source"):
        pack(raw, case_path, tmp_path / "invalid")
