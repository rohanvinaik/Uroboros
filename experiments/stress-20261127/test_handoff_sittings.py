"""The sitting adapter attributes a grade only to the bytes it graded, and keeps stops as results.

Fixture cases are synthetic and say so. The last two tests run the adapter on the repository's archived frozen
sittings (live evidence plus raw run files), which are real model sittings relocated away from where they ran.
"""

import hashlib
import json
import sys
import tarfile
from pathlib import Path

import handoff_sittings as handoff
import pytest

ROOT = Path(__file__).resolve().parents[2]
FROZEN = ROOT / "experiments/stateful-build-20261127/results/frozen"
SOURCE = "class Impl:\n    pass\n"


def put(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(value if isinstance(value, str) else json.dumps(value))


def sitting(root, graded=None, claim=None, selected=None, moved_from=None):
    """One level. graded=None is a stopped sitting, otherwise a graded one."""
    folder = root / "task_a"
    ep = folder / "L1"
    put(ep / "brief.txt", "brief")
    put(ep / "impl.py", "stub")
    put(
        ep / "input.json",
        {
            "command": [
                "uroboros",
                "--behavior-python",
                "/abs/py",
                "--path",
                "impl.py",
            ],
            "brief_sha256": hashlib.sha256(b"brief").hexdigest(),
        },
    )
    put(ep / "build.log", "log")
    build = ep / "build"
    put(build / "attempt_01" / "request.json", {})
    put(build / "attempt_01" / "decision.json", {"number": 1})
    row = {
        "level": 1,
        "seconds": 1.0,
        "build_exit": 0,
        "implementation_changed_during_build": False,
        "outcome": "build_stopped",
    }
    if graded is None:
        put(build / "build.json", {"outcome": "refused", "stage": "x"})
        row["build_outcome"] = "refused"
    else:
        source = build / "attempt_01" / "candidate" / "impl.py"
        put(source, SOURCE)
        digest = hashlib.sha256(SOURCE.encode()).hexdigest()
        where = selected or str(source)
        receipt = {
            "outcome": "checked_histories",
            "stage": "x",
            "selected": where,
            "selected_sha256": digest,
        }
        if moved_from:  # the tree was relocated: the receipt names the old place, and says where its build was
            receipt = {
                **receipt,
                "selected": f"{moved_from}/L1/build/attempt_01/candidate/impl.py",
                "artifacts": {"build": f"{moved_from}/L1/build/build.json"},
            }
        put(build / "build.json", receipt)
        put(ep / "submission.json", {"score": 1.0, "levels": [], "verdict": ""})
        row.update(
            outcome="passed",
            build_outcome="checked_histories",
            selected=where,
            selected_sha256=claim or digest,
            score=1.0,
            tests=[],
            verdict="",
        )
    put(
        folder / "result.json",
        {
            "task": "task_a",
            "profile": "p",
            "mode": "native_build",
            "passed_levels": 0,
            "levels": [row],
            "outcome": row["outcome"],
        },
    )
    return folder


def raw(out, name):
    return (out / "task_a" / "raw" / name).read_text()


def test_stopped_sitting_has_no_grade_and_keeps_its_stop(tmp_path):
    sitting(tmp_path / "c")
    record = handoff.convert(
        tmp_path / "c" / "task_a", tmp_path / "out", "run", "unassigned"
    )
    assert "evaluation" not in record["case"]
    assert record["case"]["family_id"] == "task_a" and record["case"][
        "execution_roots"
    ] == ["L1/build"]
    assert any(e["kind"] == "receiver_attempt" for e in record["iterations"])
    assert (
        "L1/build/build.json" in record["artifacts"]
    )  # the refusal itself is evidence
    assert not (tmp_path / "out" / "task_a" / "raw" / "evaluation").exists()
    assert (
        "result.json" not in record["artifacts"]
        and "L1/submission.json" not in record["artifacts"]
    )


def test_graded_subject_is_identified_and_the_grade_is_not_an_input(tmp_path):
    sitting(tmp_path / "c", graded=True)
    record = handoff.convert(
        tmp_path / "c" / "task_a", tmp_path / "out", "run", "evaluation"
    )
    subjects = record["case"]["evaluation"]["subjects"]
    assert list(subjects) == ["L1/build/attempt_01/candidate/impl.py"]
    assert subjects[next(iter(subjects))] == hashlib.sha256(SOURCE.encode()).hexdigest()
    assert (
        "evaluation/receipt.json" not in record["case"]["inputs"]
        and record["case"]["split"] == "evaluation"
    )
    assert json.loads(raw(tmp_path / "out", "evaluation/checker.json"))[
        "instruments_bundled"
    ].keys() == {"holdout.py", "run.py"}


def test_relocated_tree_still_attributes_by_recorded_build_location(tmp_path):
    sitting(tmp_path / "c", graded=True, moved_from="/original/place")
    record = handoff.convert(
        tmp_path / "c" / "task_a", tmp_path / "out", "run", "unassigned"
    )
    assert list(record["case"]["evaluation"]["subjects"]) == [
        "L1/build/attempt_01/candidate/impl.py"
    ]


def test_changed_source_is_not_attributed(tmp_path):
    sitting(tmp_path / "c", graded=True, claim="0" * 64)
    record = handoff.convert(
        tmp_path / "c" / "task_a", tmp_path / "out", "run", "unassigned"
    )
    assert "evaluation" not in record["case"]
    withheld = json.loads(raw(tmp_path / "out", "handoff/provenance.json"))[
        "grades_withheld_unattributed"
    ]
    assert withheld[0]["level"] == 1 and "digest" in withheld[0]["reason"]


def test_foreign_source_is_not_attributed(tmp_path):
    sitting(tmp_path / "c", graded=True, selected="/elsewhere/impl.py")
    record = handoff.convert(
        tmp_path / "c" / "task_a", tmp_path / "out", "run", "unassigned"
    )
    assert "evaluation" not in record["case"]
    assert (
        "outside"
        in json.loads(raw(tmp_path / "out", "handoff/provenance.json"))[
            "grades_withheld_unattributed"
        ][0]["reason"]
    )


def test_tampered_brief_refuses_to_pack(tmp_path):
    sitting(tmp_path / "c", graded=True)
    (tmp_path / "c" / "task_a" / "L1" / "brief.txt").write_text(
        "edited after the build"
    )
    with pytest.raises(ValueError, match="original brief changed"):
        handoff.convert(
            tmp_path / "c" / "task_a", tmp_path / "out", "run", "unassigned"
        )


@pytest.fixture(scope="module")
def frozen(tmp_path_factory):
    folder = tmp_path_factory.mktemp("frozen")
    for archive in ("live-evidence.tar.gz", "raw-run-files.tar.gz"):
        with tarfile.open(FROZEN / archive) as saved:
            saved.extractall(folder, filter="data")
    out = folder / "bundles"
    assert (
        handoff.main(
            [str(folder), str(out), "--label", "frozen-test", "--split", "development"]
        )
        == 0
    )
    return folder, out


def test_frozen_integer_container_grade_is_bound_to_the_delivered_bytes(frozen):
    _, out = frozen
    record = json.loads((out / "integer_container" / "record.json").read_text())
    subjects = record["case"]["evaluation"]["subjects"]
    delivered = json.loads((FROZEN / "integer_container" / "receipt.json").read_text())[
        "selected"
    ]["sha256"]
    assert len(subjects) == 4 and list(subjects.values())[-1] == delivered
    receipt = json.loads(
        (out / "integer_container" / "raw" / "evaluation" / "receipt.json").read_text()
    )
    holdout = receipt["fresh_replay"]["record"]["holdout"]
    assert (
        receipt["fresh_replay"]["attributed"]
        and holdout["mismatches"] == 0
        and holdout["checks"] == 7680
    )
    assert holdout["source_sha256"] == delivered


def test_frozen_database_stop_is_a_result_and_level_four_has_no_grade(frozen):
    _, out = frozen
    record = json.loads((out / "in_memory_database" / "record.json").read_text())
    assert len(record["case"]["evaluation"]["subjects"]) == 3
    assert (
        json.loads(
            (
                out / "in_memory_database" / "raw" / "L4" / "build" / "build.json"
            ).read_text()
        )["outcome"]
        == "refused"
    )
    levels = json.loads(
        (out / "in_memory_database" / "raw" / "evaluation" / "receipt.json").read_text()
    )["levels"]
    assert [row["level"] for row in levels] == [1, 2, 3]
    attempts = [e for e in record["iterations"] if e["scope"] == "L4/build"]
    assert attempts, "the refused level keeps its attempts"
    sys.path.insert(0, str(ROOT / "scripts"))
    import session_arc

    projected = session_arc.question(
        out / "in_memory_database", record, attempts[0]["id"]
    )
    assert isinstance(projected, dict)
