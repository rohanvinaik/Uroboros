"""Lossless raw packing, deterministic event references and exact verification."""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts import record_run


def put(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(
        content if type(content) is bytes else json.dumps(content).encode()
    )
    return path


@pytest.fixture
def inputs(tmp_path):
    root = tmp_path / "raw"
    put(root, "brief.txt", b"\xf0\x9f\x8c\x8a\r\n")
    put(root, "provenance.json", {"argv": ["uroboros", "build", "brief.txt"]})
    c = put(
        tmp_path,
        "case.json",
        {
            "project_id": "waves",
            "family_id": "currents",
            "run_id": "tide-1",
            "split": "development",
            "mode": "scripted",
            "entrypoint": "project",
            "inputs": ["brief.txt"],
            "execution_roots": ["."],
            "provenance": "provenance.json",
        },
    )
    return root, c, tmp_path / "packed"


def test_projects_partial_attempts_byte_preservation_and_links(inputs):
    root, case, bundle = inputs
    case.write_text(
        json.dumps(
            {**json.loads(case.read_bytes()), "execution_roots": ["run", "class/build"]}
        )
    )
    put(root, "run/design_00/report.json", {"outcome": "refused"})
    (root / "run/design_01").mkdir()
    put(
        root,
        "run/project.json",
        {
            "format": "uroboros.module-project/1",
            "sealed": [{"directory": "design_00"}],
            "running": "design_01",
        },
    )
    dispatch = {
        "operation": "verify",
        "request": {"a": 1},
        "value": {"x": 1},
        "records": {"records": [{"content": "unparsed reply"}]},
    }
    put(root, "run/design_00/calls.json", [dispatch])
    folder = "run/design_00/unit/attempt_00"
    (root / folder / "round_01").mkdir(parents=True)
    put(root, folder + "/round_00/play.json", {"outcome": "incomplete"})
    put(
        root,
        folder + "/round_00/calls.jsonl",
        b'{"qualname":"wave","request":{"n":1},"reply":"no"}\r\n{"qualname":"wave","transport":"timeout"}\n',
    )
    put(
        root,
        folder + "/inquiry_01/inquiry.json",
        {
            "episodes": [
                {"index": 0, "selection": dispatch, "feedback": "refusal"},
                {"index": 1, "status": "partial"},
            ]
        },
    )
    put(root, "class/build/receiver_contract.json", {"semantics": {}})
    put(root, "class/build/build.json", {"attempts": [{"number": 1}, {"number": 2}]})
    put(root, "class/build/attempt_01/request.json", {"messages": []})
    put(
        root,
        "class/build/attempt_01/decision.json",
        {"number": 1, "code": "interface:import"},
    )
    put(root, "class/build/attempt_01/reply.txt", b"\xff\x00")
    put(
        root,
        "class/build/attempt_01/candidate/sample.py",
        b"raise RuntimeError('never execute')\n",
    )
    put(root, "extra.bin", bytes(range(256)))
    (root / "empty").mkdir()
    record = record_run.pack(root, case, bundle)
    assert record_run.verify(bundle) == record
    assert (bundle / "raw/extra.bin").read_bytes() == bytes(range(256))
    assert (bundle / "raw/empty").is_dir() and (
        bundle / "case.json"
    ).read_bytes() == case.read_bytes()
    assert Counter(e["kind"] for e in record["iterations"]) == {
        "project_design": 2,
        "design_call": 1,
        "line_round": 2,
        "inquiry_episode": 2,
        "writer_call": 2,
        "receiver_attempt": 2,
    }
    writer = [e for e in record["iterations"] if e["kind"] == "writer_call"]
    assert writer[0]["successor"] == writer[1]["id"] and writer[1]["successor"] is None
    assert writer[0]["evidence"]["reply"] == [
        {"artifact": folder + "/round_00/calls.jsonl", "line": 1, "pointer": "/reply"}
    ]
    assert "request" not in writer[1]["evidence"]
    late = next(
        e
        for e in record["iterations"]
        if e["kind"] == "receiver_attempt" and e["ordinal"] == 2
    )
    assert set(late["evidence"]) == {"build_decision"}
    for event in record["iterations"]:
        for refs in event["evidence"].values():
            for ref in refs:
                path = bundle / "raw" / ref["artifact"]
                assert path.is_file()
                if "pointer" in ref:
                    data = path.read_bytes()
                    obj = json.loads(
                        data.splitlines()[ref["line"] - 1] if "line" in ref else data
                    )
                    for key in ref["pointer"].removeprefix("/").split("/"):
                        obj = obj[
                            int(key)
                            if isinstance(obj, list)
                            else key.replace("~1", "/").replace("~0", "~")
                        ]
    invoke = subprocess.run(
        [sys.executable, "scripts/record_run.py", "verify", str(bundle)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(invoke.stdout)["iterations"] == 11


@pytest.mark.parametrize(
    "name,value,reason",
    [
        ("calls.jsonl", b'{"qualname":"f"}\n{"qualname":', "line 2"),
        ("calls.json", [3], "receipt objects"),
        ("calls.json", [{"operation": None}], "operation"),
        (
            "build.json",
            {"attempts": [{"number": 0}, {"number": 0}]},
            "duplicate attempt",
        ),
        ("line.json", {"rounds": False}, "receipt objects"),
        ("inquiry.json", {"episodes": [{"index": True}]}, "ordinal"),
        ("provenance.json", [], "provenance"),
        ("provenance.json", b'{"a":1,"a":4}', "duplicate"),
    ],
)
def test_corrupt_known_receipts_refuse_without_publishing(inputs, name, value, reason):
    raw, case, bundle = inputs
    put(raw, name, value)
    with pytest.raises(ValueError, match=reason):
        record_run.pack(raw, case, bundle)
    assert not bundle.exists()


@pytest.mark.parametrize(
    "fault",
    [
        "file_link",
        "directory_link",
        "fifo",
        "raw_link",
        "inside",
        "existing",
        "missing",
        "traversal",
        "unknown_key",
        "invalid_split",
    ],
)
def test_non_regular_inputs_and_invalid_cases(inputs, tmp_path, fault):
    raw, case, bundle = inputs
    metadata = json.loads(case.read_bytes())
    if fault == "file_link":
        (raw / "link").symlink_to(case)
    elif fault == "directory_link":
        (raw / "link").symlink_to(tmp_path, target_is_directory=True)
    elif fault == "fifo":
        os.mkfifo(raw / "pipe")
    elif fault == "raw_link":
        link = tmp_path / "linked"
        link.symlink_to(raw, target_is_directory=True)
        raw = link
    elif fault == "inside":
        bundle = raw / "child" / "bundle"
    elif fault == "existing":
        bundle.mkdir()
    elif fault == "missing":
        metadata.update(inputs=["absent.py"])
    elif fault == "traversal":
        metadata.update(provenance="../case.json")
    elif fault == "unknown_key":
        metadata.update(other="label")
    elif fault == "invalid_split":
        metadata.update(split="gold")
    case.write_text(json.dumps(metadata))
    with pytest.raises((ValueError, OSError)):
        record_run.pack(raw, case, bundle)


@pytest.mark.parametrize(
    "tamper",
    [
        "append_raw",
        "extra_raw",
        "missing_raw",
        "case",
        "successor",
        "digest",
        "boolean_bytes",
        "symlink",
    ],
)
def test_verify_recomputes_metadata_inventory_and_projection(inputs, tamper):
    raw, case, bundle = inputs
    put(raw, "calls.jsonl", b'{"qualname":"wave","reply":null}\n')
    record = record_run.pack(raw, case, bundle)
    if tamper == "append_raw":
        (bundle / "raw/brief.txt").write_bytes(b"changed")
    elif tamper == "extra_raw":
        put(bundle / "raw", "extra", b"z")
    elif tamper == "missing_raw":
        (bundle / "raw/brief.txt").unlink()
    elif tamper == "case":
        put(bundle, "case.json", {**record["case"], "run_id": "other"})
    elif tamper == "successor":
        record["iterations"][0]["successor"] = record["iterations"][0]["id"]
        put(bundle, "record.json", record)
    elif tamper == "digest":
        record["artifacts"]["brief.txt"]["sha256"] = "0" * 64
        put(bundle, "record.json", record)
    elif tamper == "boolean_bytes":
        record["artifacts"]["brief.txt"]["bytes"] = True
        put(bundle, "record.json", record)
    else:
        (bundle / "raw/link").symlink_to(case)
    with pytest.raises((OSError, ValueError)):
        record_run.verify(bundle)


def test_two_packers_publish_one_complete_result(inputs):
    raw, case, bundle = inputs

    def run():
        try:
            return record_run.pack(raw, case, bundle)["format"]
        except ValueError as exc:
            return str(exc)

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(lambda _: run(), range(2)))
    assert sorted(outcomes) == sorted(
        [record_run.FORMAT, "bundle destination already exists"]
    )
    assert record_run.verify(bundle)["format"] == record_run.FORMAT


def test_controller_proposals_keep_preflight_distinct_from_recorded_calls(inputs):
    raw, case, bundle = inputs
    put(
        raw,
        "project.json",
        {
            "proposals": [
                {"index": 0, "status": "completed"},
                {"index": 1, "status": "completed"},
                {"index": 2, "status": "running"},
            ]
        },
    )
    put(raw, "proposal_00.json", {"outcome": "refused", "call": None})
    put(
        raw,
        "proposal_01.json",
        {
            "outcome": "proposed",
            "call": {"request": {"context": "choose"}, "value": "shape"},
        },
    )
    events = record_run.pack(raw, case, bundle)["iterations"]
    assert Counter(e["kind"] for e in events) == {"project_design": 3, "design_call": 1}
    call = next(e for e in events if e["kind"] == "design_call")
    assert call["evidence"]["request"] == [
        {"artifact": "proposal_01.json", "pointer": "/call/request"}
    ]
    assert "reply" not in call["evidence"]


def test_output_roots_isolate_input_and_external_receipts(inputs):
    raw, case, bundle = inputs
    for name in [
        "calls.json",
        "tests/calls.json",
        "delivery/project.json",
        "declared/round_03/candidate/calls.json",
        "declared/project.json",
    ]:
        put(raw, name, b"arbitrary non-receipt bytes")
    put(raw, "declared/calls.jsonl", b'{"qualname":"wave","reply":"ok"}\n')
    (raw / "external/attempt_01").mkdir(parents=True)
    data = json.loads(case.read_bytes())
    data.update(
        execution_roots=["declared", "absent"],
        inputs=["brief.txt", "declared/project.json"],
    )
    case.write_text(json.dumps(data))
    record = record_run.pack(raw, case, bundle)
    assert {row["id"] for row in record["iterations"]} == {
        "declared:writer_call:0",
        "declared:line_round:3",
    }
    assert "declared/round_03/candidate/calls.json" in record["artifacts"]
    assert record_run.verify(bundle) == record


@pytest.mark.parametrize(
    "roots",
    [
        [],
        [".", "nested"],
        ["out", "out"],
        ["out", "out/job"],
        ["a//b"],
        ["x/../y"],
        ["brief.txt"],
        ["brief.txt/nested"],
        ["/output"],
    ],
)
def test_invalid_execution_boundaries_refused(inputs, roots):
    raw, case, bundle = inputs
    case.write_text(
        json.dumps({**json.loads(case.read_bytes()), "execution_roots": roots})
    )
    with pytest.raises(ValueError):
        record_run.pack(raw, case, bundle)


def test_duplicate_inputs_refused(inputs):
    raw, case, bundle = inputs
    case.write_text(
        json.dumps(
            {**json.loads(case.read_bytes()), "inputs": ["brief.txt", "brief.txt"]}
        )
    )
    with pytest.raises(ValueError):
        record_run.pack(raw, case, bundle)


def test_rollback_binds_the_next_request_to_exact_retained_source(inputs):
    raw, case, bundle = inputs

    def measured(folder, code):
        blob = code.encode()
        digest = hashlib.sha256(blob).hexdigest()
        put(raw, folder + "/waves.py", blob)
        put(raw, folder + "/observations.json", {"outcome": "checked"})
        put(raw, folder + "/specification_complexity.json", {"source_sha256": digest})
        put(raw, folder + "/repair_guidance.json", {"source_sha256": digest})
        return digest

    before = measured("baseline", "before")
    kept = measured("attempt_01/candidate", "kept")
    failed = measured("attempt_02/candidate", "failed")
    put(raw, "receiver_contract.json", {})
    put(raw, "specification_complexity.json", {})
    put(
        raw,
        "build.json",
        {
            "attempts": [
                {"number": 1, "baseline": before, "candidate": kept, "selected": True},
                {"number": 2, "baseline": kept, "candidate": failed, "selected": False},
                {"number": 3, "baseline": kept},
            ]
        },
    )
    put(raw, "attempt_03/request.json", {})
    for n in (1, 2, 3):
        put(raw, f"attempt_{n:02}/budget.json", {"routing": {"decision": "propose"}})
    events = record_run.pack(raw, case, bundle)["iterations"]
    a, b, c = [event["evidence"] for event in events]
    assert a["baseline_source"] == [{"artifact": "baseline/waves.py"}]
    assert b["selected_source"] == c["baseline_source"] == a["candidate_source"]
    assert b["candidate_source"] != c["baseline_source"]
    assert c["baseline_sigma"] == a["candidate_sigma"]
    assert c["baseline_guidance"] == a["candidate_guidance"]
    assert c["contract"] == [{"artifact": "receiver_contract.json"}]
    assert c["precode_sigma"] == [{"artifact": "specification_complexity.json"}]
    assert c["decomposition"] == [
        {"artifact": "attempt_03/budget.json", "pointer": "/routing"}
    ]
    assert "candidate_source" not in c and "selected_source" not in c
