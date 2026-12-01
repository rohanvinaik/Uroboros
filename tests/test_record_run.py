"""Lossless raw packing, deterministic event references and exact verification."""

import hashlib
import json
import os
import subprocess
import sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

import pytest

from scripts import record_run, session_arc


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


def test_workflow_revision_links_native_decisions_without_adding_a_writer_call(inputs):
    root, case, dest = inputs
    reviewer = {"kind": "model", "model": "local", "call": "review:1"}
    put(root, "build.json", {
        "calls": [{"operation": "build_frame_review", "identity": reviewer,
                   "outcome": "admitted"}],
        "framing": [{"action": "revise_frame", "reviewer": reviewer}],
    })
    put(root, "revision.json", {
        "format": "uroboros.project-diagnostic-revision/1", "code": "project:diagnostic_revised",
        "change": {"fields": {"error_exit": 3}}, "checks": {"integration": {"outcome": "checked"}},
    })
    record = record_run.pack(root, case, dest)
    assert record_run.verify(dest) == record
    [event] = record["iterations"]
    assert event["kind"] == "design_call"
    assert event["evidence"]["framing_decision"] == [{"artifact": "build.json", "pointer": "/framing/0"}]
    [episode] = record["semantic"]["episodes"]
    assert episode["kind"] == "project" and "event" not in episode
    assert episode["evidence"]["observation"] == [{"artifact": "revision.json", "pointer": "/checks/integration"}]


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
        ("line/round_00/semantic-checks.json", [], "expected object receipt"),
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


def _case_roots(case, *roots, **fields):
    case.write_text(json.dumps({**json.loads(case.read_bytes()), "execution_roots": roots, **fields}))


def _ref(name, pointer=None):
    return {"artifact": name, **({"pointer": pointer} if pointer else {})}


def _episodes(bundle, record):
    by_id = {e["id"]: e for e in record["iterations"]}
    episodes = record["semantic"]["episodes"]
    for row in episodes:
        if "event" in row:
            assert row["event"] in by_id
        for refs in row["evidence"].values():
            for ref in refs:
                assert ref["artifact"] in record["artifacts"]
                file = bundle / "raw" / ref["artifact"]
                assert file.is_file()
                if "pointer" in ref:
                    value = json.loads(file.read_bytes())
                    for key in ref["pointer"].split("/")[1:]:
                        value = value[int(key)] if isinstance(value, list) else value[key]
    return episodes


@pytest.mark.parametrize("version", ["uroboros-run-record-v1", "uroboros-run-record-v2"])
def test_old_archive_projection_stays_exact_even_with_semantic_native_bytes(inputs, version):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    put(raw, "run/receiver_semantic_authoring.json", {"code": "receiver_semantic_authoring:ready"})
    put(raw, "run/receiver_semantic.json", {"code": "semantic_seat:ready"})
    put(raw, "run/semantic_question_01.json", {"plan": {"code": "semantic_questions:open"}})
    put(raw, "run/line/line.json", {"rounds": [], "semantic_checks": [{"future": True}]})
    native = "run/line/round_00/semantic-checks.json"
    put(raw, native, {"round": "/original/out/line/round_00", "checks": []})
    put(raw, "run/calls.jsonl", b'{"qualname":"wave","request":{"messages":[]}}\n')
    current = record_run.pack(raw, case, bundle)
    assert current["format"] == "uroboros-run-record-v3"
    assert {"kind": "module", "scope": "run/line", "event": "run/line:line_round:0",
            "evidence": {"observation": [_ref(native)]}} in _episodes(bundle, current)
    event_id = "run:writer_call:0"
    receipt = {"artifact": "run/calls.jsonl", "line": 1}
    writer = {
        "id": event_id, "scope": "run", "kind": "writer_call", "ordinal": 0,
        "successor": None,
        "evidence": {"receipt": [receipt], "request": [{**receipt, "pointer": "/request"}]},
    }
    line_round = {
        "id": "run/line:line_round:0", "scope": "run/line", "kind": "line_round",
        "ordinal": 0, "successor": None, "evidence": {},
    }
    archived = {
        "format": version,
        "case": json.loads(case.read_bytes()),
        "artifacts": {
            p.relative_to(raw).as_posix(): {
                "sha256": hashlib.sha256(p.read_bytes()).hexdigest(), "bytes": p.stat().st_size,
            }
            for p in raw.rglob("*") if p.is_file()
        },
        "iterations": [writer, line_round],
    }
    if version.endswith("v2"):
        archived["trajectory"] = {
            "steps": [
                {"event": event_id, "scope": "run", "kind": "writer_call",
                 "next_in_scope": None, "decision_receipt": receipt, "qualname": "wave"},
                {"event": "run/line:line_round:0", "scope": "run/line", "kind": "line_round",
                 "next_in_scope": None, "decision_receipt": None},
            ],
            "endings": [], "learning_plans": [], "provenance": _ref("provenance.json"),
            "channels": {k: [] for k in (
                "contract", "organization", "implementation_measurement", "static_guidance", "taste",
                "precode_and_residual_complexity", "model_effort", "inquiry", "retained_learning",
                "admission", "placement", "independent_evaluation",
            )},
        }
    frozen = (json.dumps(archived, indent=2, sort_keys=True) + "\n").encode()
    stored = put(bundle, "record.json", frozen)
    historical = record_run.verify(bundle)
    assert historical == archived and stored.read_bytes() == frozen
    before = session_arc.question(bundle, historical, event_id)
    assert before == session_arc.question(bundle, current, event_id)
    assert before["view"] == "uroboros-question/2" and before["requests"] == [{"messages": []}]
    with pytest.raises(ValueError, match="unknown event"):
        session_arc.question(bundle, historical, "run:semantic_question:1")
    put(bundle, "record.json", {**archived, "semantic": {"episodes": []}})
    with pytest.raises(ValueError, match="projection"):
        record_run.verify(bundle)
    put(bundle, "record.json", {**archived, "iterations": current["iterations"]})
    with pytest.raises(ValueError, match="projection"):
        record_run.verify(bundle)


def test_v3_semantic_empty_and_required(inputs):
    raw, case, bundle = inputs
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle)["semantic"] == {
        "receiver_projection": record_run.RECEIVER_PROJECTION, "episodes": [],
    }
    unknown = {**record, "semantic": {**record["semantic"], "receiver_projection": "unknown/1"}}
    put(bundle, "record.json", unknown)
    with pytest.raises(ValueError, match="unknown receiver projection policy"):
        record_run.verify(bundle)
    for field in ("semantic", "trajectory"):
        put(bundle, "record.json", {k: v for k, v in record.items() if k != field})
        with pytest.raises(ValueError, match="projection"):
            record_run.verify(bundle)


def test_native_ordinary_coverage_links_checked_scope_and_observer(inputs):
    from uroboros.harness import build as native

    raw, case, bundle = inputs
    _case_roots(case, "run", entrypoint="build")
    source = "class Meter:\n    def reset(self):\n        pass\n\n    def read(self):\n        return 1\n"
    spec = {"path": "meter.py", "prose": "Report the current reading.", "interface": {
        "source": source, "starter": source, "module": None,
        "histories": [{"steps": [
            {"method": "reset", "args": []}, {"method": "read", "args": [], "expect": {"return": 1}},
        ]}],
    }}

    def no_writer(*_args):
        pytest.fail("the supplied source already satisfies the receiver contract")

    result = native.build(spec, str(raw / "run"), "qwen3.5-4b", chat=no_writer, interface_attempts=1)
    assert result["outcome"] == "checked_histories", result.get("residuals")
    rec = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == rec
    episodes = _episodes(bundle, rec)
    assert any(e["evidence"].get("coverage") == [_ref("run/receiver_coverage.json")] for e in episodes)
    checked = next(e["evidence"] for e in episodes if "reviewed_checks" in e["evidence"])
    assert checked["reviewed_checks"] == [_ref("run/receiver_coverage_checked.json", "/reviewed_checks")]
    assert checked["candidate_source"] == [_ref("run/baseline/meter.py")]
    assert checked["observation"] == [_ref("run/baseline/observations.json")]
    assert {rec["artifacts"][r["artifact"]]["sha256"] for r in checked["observer"]} == set(
        result["observer_sha256"].values()
    )
    assert rec["iterations"] == []
    checked["observation"] = [_ref("run/receiver_coverage_checked.json")]
    put(bundle, "record.json", rec)
    with pytest.raises(ValueError, match="projection"):
        record_run.verify(bundle)


@pytest.mark.parametrize("mismatch", [None, "basis", "source"])
def test_coverage_review_is_linked_only_to_its_own_request(inputs, mismatch):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    coverage = "run/receiver_coverage.json"
    review = "run/receiver_semantic_authoring.json"
    source = {"line": 3, "text": "Return the removed value, then read the new state."}
    witness = {"obligation": "remove-present", "source": source, "witnesses": [
        {"probe": "remove-and-read", "separates": ["wrong_removal"], "action_point": 1, "terminal_point": 2},
    ]}
    digest = hashlib.sha256(source["text"].encode()).hexdigest()
    put(raw, coverage, {"basis": "coverage", "review_needed": {"basis": "requested", "source_sha256": digest},
                        "obligations": [{"id": "remove-present", "source": source}]})
    put(raw, review, {"code": "receiver_semantic_authoring:ready", "coverage": {
        "basis": "other request" if mismatch == "basis" else "requested", "witnesses": [witness],
    }, "source": {"sha256": "0" * 64 if mismatch == "source" else digest},
        "authority": {"standing": "independent_model_confirmation", "independence": "known"}})
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    grounding, linked = _episodes(bundle, record)
    assert grounding["evidence"]["grounding"] == [_ref(review)]
    assert linked["evidence"]["coverage"] == [_ref(coverage)]
    if mismatch is None:
        assert linked["evidence"]["authority"] == [_ref(review, "/authority")]
        assert linked["evidence"]["reviewed_witnesses"] == [_ref(review, "/coverage/witnesses")]
    else:
        assert set(linked["evidence"]) == {"coverage"}
    assert "observation" not in linked["evidence"]


def test_refused_receiver_authoring_is_grounding_without_a_question(inputs):
    raw, case, bundle = inputs
    actual = "run/receiver_semantic_authoring.json"
    supplied = "input-only/receiver_semantic_authoring.json"
    _case_roots(case, "run", "input-only", inputs=["brief.txt", supplied])
    refusal = {
        "outcome": "refused",
        "code": "receiver_semantic_authoring:review_dissent",
        "authority": {"standing": "review_dissent"},
        "calls": [],
    }
    put(raw, actual, refusal)
    put(raw, supplied, b"supplied input, not a receipt")
    put(raw, "run/delivery/receiver_semantic_authoring.json", b"not a producer receipt")
    put(raw, "external/receiver_semantic_authoring.json", b"outside execution roots")

    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    assert record["iterations"] == record["trajectory"]["steps"] == []
    assert _episodes(bundle, record) == [{
        "kind": "receiver", "scope": "run", "evidence": {"grounding": [_ref(actual)]},
    }]
    assert json.loads((bundle / "raw" / actual).read_bytes()) == refusal


def test_receiver_semantic_question_has_stable_view_across_two_futures(inputs):
    raw, case, bundle = inputs
    _case_roots(case, "receiver", mode="replay")
    scope = "receiver"
    seed = f"{scope}/semantic_question_01.json"
    qpath = f"{scope}/semantic_question_02.json"
    public = {"code": "semantic_questions:ready", "basis": "seat", "selected": {
        "id": "probe", "mode": "receiver", "execution": {"prefix": ["put", "take"]}, "expected": 1,
    }, "comparisons": [], "residuals": []}
    blob = b"class Wave: pass\n"
    digest = hashlib.sha256(blob).hexdigest()
    before = {"plan": public, "source_sha256": digest, "behavior_basis": "a" * 64}
    put(raw, seed, {"seed": True, "checked": {"unreplayable": True}})
    authoring = f"{scope}/receiver_semantic_authoring.json"
    put(raw, authoring, {
        "outcome": "ready", "authority": {"standing": "independent_model_confirmation"},
        "calls": [{"value": "native authoring reply, not question input"}],
    })
    put(raw, f"{scope}/receiver_semantic.json", {"seated": {"basis": "seat"}})
    put(raw, f"{scope}/receiver_contract.json", {"semantics": {"histories": []}})
    put(raw, f"{scope}/semantic_synthesis.json", {"probes": []})
    put(raw, f"{scope}/semantic_observations_02/waves.py", blob)
    put(raw, f"{scope}/tests/semantic_question_99.json", {"plan": public})
    put(raw, "external/semantic_question_99.json", {"plan": public})
    checked = {"code": "semantic_epoch:ready", "action": "deliver", "evidence": {"secret": "pass"}}
    a = {**before, "question": {"action": "observe"}, "checked": checked, "coverage": {"source_sha256": digest}}
    put(raw, qpath, a)
    obs_path = f"{scope}/semantic_observations_02/observations.json"
    pass_rows = {"code": "interface:observed", "rows": [{"observed": {"return": 1}}]}
    put(raw, obs_path, pass_rows)
    first = record_run.pack(raw, case, bundle)
    event_id = f"{scope}:semantic_question:2"
    first_question = session_arc.question(bundle, record_run.verify(bundle), event_id)
    first_answer = session_arc.outcome(bundle, first, event_id)
    assert first_question == {
        "view": "uroboros-question/2", "event": event_id, "scope": scope,
        "kind": "semantic_question", "cut": "before_observation", "requests": [],
        "request_basis": [], "missing": [], **before,
    }
    assert first_answer["successor"] is None
    assert first_answer["answers"]["checked_action"] == [{"ref": _ref(qpath, "/checked"), "value": checked}]
    assert first_answer["answers"]["observation"][0]["value"] == pass_rows
    assert first_answer["answers"]["entering_source"][0]["value"] == blob.decode()
    episodes = _episodes(bundle, first)
    assert episodes[0]["evidence"] == {
        "grounding": [_ref(authoring), _ref(f"{scope}/receiver_semantic.json"), _ref(f"{scope}/semantic_synthesis.json")],
        "contract": [_ref(f"{scope}/receiver_contract.json")],
    }
    assert episodes[1] == {"kind": "receiver", "scope": scope, "evidence": {"grounding": [_ref(seed)]}}
    assert episodes[2]["event"] == event_id and episodes[2]["evidence"]["plan"] == [_ref(qpath, "/plan")]
    assert first["trajectory"]["steps"] == []

    # A different checked result, a later question, an exact writer request and
    # a separate grade all exist only in the other future.
    failed = {"code": "interface:observed", "rows": [{"observed": {"return": 7}}]}
    put(raw, obs_path, failed)
    repair = {**checked, "action": "repair", "evidence": {"secret": "repair-this"}}
    put(raw, qpath, {**a, "checked": repair})
    for n, code in ((10, "semantic_questions:exhausted"), (3, "semantic_questions:open")):
        put(raw, f"{scope}/semantic_question_{n:02}.json", {
            "plan": {"code": "semantic_questions:open", "selected": None, "residuals": [{"code": code}]},
            "question": {"action": "open"},
        })
    writer = {"messages": [{"role": "user", "content": "later wire only"}]}
    put(raw, f"{scope}/attempt_01/request.json", writer)
    decision = put(raw, f"{scope}/attempt_01/decision.json", {"number": 1, "semantic_request": repair})
    put(raw, f"{scope}/attempt_01/reply.txt", b"later reply only")
    put(raw, "grade/result.json", {"source_sha256": digest, "secret": "grader"})
    put(raw, "grade/check.py", b"# independent checker\n")
    _case_roots(case, scope, mode="replay", evaluation={
        "receipt": "grade/result.json", "checker": "grade/check.py",
        "subjects": {f"{scope}/semantic_observations_02/waves.py": digest},
    })
    other = bundle.with_name("other")
    second = record_run.pack(raw, case, other)
    assert session_arc.question(other, record_run.verify(other), event_id) == first_question
    answer = session_arc.outcome(other, second, event_id)
    assert answer["successor"] == f"{scope}:semantic_question:3"
    assert answer["answers"]["observation"][0]["value"] == failed
    assert answer["answers"]["checked_action"][0]["value"] == repair
    assert [e["ordinal"] for e in second["iterations"] if e["kind"] == "semantic_question"] == [2, 3, 10]
    assert second["trajectory"]["channels"]["independent_evaluation"] == [_ref("grade/result.json")]
    second_episodes = _episodes(other, second)
    attempt_id = f"{scope}:receiver_attempt:1"
    assert {"kind": "receiver", "scope": scope, "event": attempt_id, "evidence": {
        "subsequent_action": [_ref(decision.relative_to(raw).as_posix(), "/semantic_request")],
    }} in second_episodes
    assert session_arc.question(other, second, attempt_id)["requests"] == [writer]
    for ordinal in (3, 10):
        end = session_arc.outcome(other, second, f"{scope}:semantic_question:{ordinal}")
        assert set(end["answers"]) == {"receipt", "plan", "question_action"}
    with pytest.raises(ValueError, match="unknown event"):
        session_arc.outcome(other, second, f"{scope}:semantic_question:1")


def test_refused_semantic_question_never_borrows_unassociated_runtime(inputs):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    qpath = "run/semantic_question_07.json"
    put(raw, qpath, {
        "plan": {"code": "semantic_questions:ready", "selected": {"id": "unsupported"}},
        "question": {"action": "observe"}, "refusal": {"code": "interface:semantic_history_unsupported"},
    })
    obs = "run/semantic_observations_07/observations.json"
    put(raw, obs, {"rows": [{"stale": True}]})
    record = record_run.pack(raw, case, bundle)
    episode, separate = _episodes(bundle, record)
    assert episode["event"] == "run:semantic_question:7"
    assert "observation" not in episode["evidence"]
    assert separate == {"kind": "receiver", "scope": "run", "evidence": {"observation": [_ref(obs)]}}
    question = session_arc.question(bundle, record, episode["event"])
    assert question["cut"] == "before_observation" and "refusal" not in question
    outcome = session_arc.outcome(bundle, record, episode["event"])
    assert outcome["successor"] is None
    assert outcome["answers"]["refusal"][0]["ref"] == _ref(qpath, "/refusal")


def test_planned_receiver_seed_uses_only_its_explicit_native_observation(inputs):
    raw, case, bundle = inputs
    _case_roots(case, "copied")
    original = "/where/the/run/was/made"
    source = b"class Wave: pass\n"
    digest = hashlib.sha256(source).hexdigest()
    put(raw, "copied/build.json", {
        "artifacts": {"build": f"{original}/build.json"},
        "original": {"path": "waves.py", "interface": {"starter": source.decode()}},
    })
    put(raw, "copied/baseline/waves.py", source)
    put(raw, "copied/baseline/copy.py", source)
    obs_path = "copied/baseline/observations.json"
    put(raw, obs_path, {"rows": []})
    plan = {"code": "semantic_questions:ready", "selected": {"id": "seed"}}
    put(raw, "copied/semantic_question_01.json", {
        "plan": plan, "source_sha256": digest, "observations": f"{original}/baseline/observations.json",
    })
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    episode, = _episodes(bundle, record)
    assert episode["event"] == "copied:semantic_question:1"
    assert episode["evidence"]["observation"] == [_ref(obs_path)]
    assert episode["evidence"]["entering_source"] == [_ref("copied/baseline/waves.py")]
    assert session_arc.question(bundle, record, episode["event"])["plan"] == plan


@pytest.mark.parametrize("ambiguous", [False, True])
def test_receiver_same_source_does_not_attest_which_history_was_observed(inputs, ambiguous):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    source = b"class Wave: pass\n"
    digest = hashlib.sha256(source).hexdigest()
    put(raw, "run/receiver_semantic.json", {"seated": {}})
    baseline = {"code": "interface:observed", "rows": []}
    expanded = {"code": "interface:observed", "rows": [{"probe": "history:1:0"}]}
    put(raw, "run/baseline/waves.py", source)
    put(raw, "run/baseline/observations.json", baseline)
    put(raw, "run/baseline/specification_complexity.json", {"source_sha256": digest})
    put(raw, "run/baseline/repair_guidance.json", {"source_sha256": digest})
    put(raw, "run/semantic_observations_01/waves.py", source)
    put(raw, "run/semantic_observations_01/observations.json", expanded)
    put(raw, "run/semantic_observations_01/specification_complexity.json", {"source_sha256": digest})
    put(raw, "run/semantic_observations_01/repair_guidance.json", {"source_sha256": digest})
    if ambiguous:
        put(raw, "run/semantic_observations_02/waves.py", source)
        put(raw, "run/semantic_observations_02/observations.json", expanded)
    put(raw, "run/semantic_question_01.json", {
        "plan": {"code": "semantic_questions:ready", "selected": {"id": "new"}},
        "source_sha256": digest, "coverage": {"source_sha256": digest}, "checked": {"action": "repair"},
    })
    put(raw, "run/receiver_contract.json", {})
    missing = {**expanded, "rows": [{"probe": "unrecorded"}]}
    for ordinal, measured in ((1, baseline), (2, expanded), (3, missing)):
        identity = hashlib.sha256(json.dumps(measured, sort_keys=True).encode()).hexdigest()
        put(raw, f"run/attempt_{ordinal:02}/decision.json", {
            "number": ordinal, "baseline": digest,
            "transition": {"baseline": digest, "baseline_observation": identity, "basis": f"basis-{ordinal}"},
        })
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    current = {e["ordinal"]: e["evidence"] for e in record["iterations"] if e["kind"] == "receiver_attempt"}
    assert current[1]["baseline_observation"] == [_ref("run/baseline/observations.json")]
    if ambiguous:
        assert current[2]["baseline_source"] == [_ref("run/baseline/waves.py")]
        assert not ({"baseline_observation", "baseline_sigma", "baseline_guidance"} & current[2].keys())
    else:
        for role, leaf in (
            ("source", "waves.py"),
            ("observation", "observations.json"),
            ("sigma", "specification_complexity.json"),
            ("guidance", "repair_guidance.json"),
        ):
            assert current[2][f"baseline_{role}"] == [_ref(f"run/semantic_observations_01/{leaf}")]
    assert current[3]["baseline_source"] == [_ref("run/baseline/waves.py")]
    assert not ({"baseline_observation", "baseline_sigma", "baseline_guidance"} & current[3].keys())
    old = record_run._record(raw, json.loads(case.read_bytes()), record_run.TRAJECTORY)
    historical = old["iterations"][1]["evidence"]
    assert historical["baseline_observation"] == [_ref("run/baseline/observations.json")]
    assert historical["baseline_sigma"] == [_ref("run/baseline/specification_complexity.json")]
    question_episode = next(e for e in _episodes(bundle, record) if e.get("event") == "run:semantic_question:1")
    assert question_episode["evidence"]["observation"] == [_ref("run/semantic_observations_01/observations.json")]


@pytest.mark.parametrize("terminal", ["interrupted", "complete", "conflict"])
def test_module_round_uses_native_receipt_without_counting_terminal_copy(inputs, terminal):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    scope = "run/project/design_00/unit/attempt_01"
    folder = scope + "/round_02"
    native = folder + "/semantic-checks.json"
    source = folder + "/waves.py"
    test = folder + "/tests/test_waves.py"
    put(raw, source, b"# candidate\n")
    put(raw, test, b"# public semantic test\n")
    checked = {
        "round": "/original/out/round_02", "source": "waves.py", "test_file": "tests/test_waves.py",
        "source_sha256": hashlib.sha256((raw / source).read_bytes()).hexdigest(),
        "test_sha256": hashlib.sha256((raw / test).read_bytes()).hexdigest(),
        "checks": [{"probe": "short-probe", "tests": {"test_probe_0": "passed"}}],
    }
    put(raw, native, checked)
    if terminal != "interrupted":
        copy = checked if terminal == "complete" else {**checked, "checks": []}
        put(raw, scope + "/line.json", {"rounds": [], "played": None, "semantic_checks": [copy]})
    put(raw, "run/delivery/round_02/semantic-checks.json", b"not a native receipt")
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    assert _episodes(bundle, record) == [{
        "kind": "module", "scope": scope, "event": f"{scope}:line_round:2",
        "evidence": {"observation": [_ref(native)], "candidate_source": [_ref(source)], "test_source": [_ref(test)]},
    }]


def test_module_round_retains_empty_observation_without_unverified_sources(inputs):
    raw, case, bundle = inputs
    folder = "run/line/round_01"
    _case_roots(case, folder)
    native = folder + "/semantic-checks.json"
    source = b"# candidate\n"
    test = b"# public semantic test\n"
    put(raw, folder + "/waves.py", source)
    put(raw, folder + "/tests/test_waves.py", test)
    put(raw, native, {
        "round": "/original/out/round_01", "checks": [], "source": "waves.py",
        "source_sha256": hashlib.sha256(source + b"stale").hexdigest(),
        "test_file": "tests/test_waves.py", "test_file_sha256": hashlib.sha256(test).hexdigest(),
    })
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    assert _episodes(bundle, record) == [{
        "kind": "module", "scope": folder, "evidence": {"observation": [_ref(native)]},
    }]


def test_public_module_and_project_use_native_plan_and_measurement_episodes(inputs):
    raw, case, bundle = inputs
    _case_roots(case, "project-run", "module-run")
    plan = {"code": "semantic_questions:ready", "selected": {"id": "short-probe"}}
    module = "module-run/semantic.json"
    line = "module-run/line/line.json"
    play = "module-run/line/round_00"
    writer = {"messages": [{"role": "user", "content": "ordinary exact writer"}]}
    family = {"code": "semantic_variants:ready", "variants": []}
    planned = [{"code": "semantic_epoch:ready", "action": "observe"}]
    put(raw, module, {
        "frame": {"contract": {}}, "seated": {"basis": "seat"}, "plans": [plan], "lowered": [],
        "family": family, "question_decisions": planned,
    })
    script = put(raw, play + "/waves.py", b"# source\n")
    test_source = put(raw, play + "/tests/test_waves.py", b"# typed test\n")
    put(raw, play + "/play.json", {"done": True})
    put(raw, play + "/calls.jsonl", {"qualname": "wave", "request": writer})
    digest = hashlib.sha256(script.read_bytes()).hexdigest()
    checked = {
        "round": "/original/out/line/round_00", "source": "waves.py", "source_sha256": digest,
        "test_file": "tests/test_waves.py", "test_sha256": hashlib.sha256(test_source.read_bytes()).hexdigest(),
        "checks": [{"probe": "short-probe", "basis": "seat", "tests": {"test_probe_0": "passed"}}],
    }
    put(raw, line, {
        "rounds": [], "played": checked["round"],
        "semantic_checks": [checked, {**checked, "round": "/wrong/line/round_00"}],
        "semantic_decisions": [{"round": checked["round"], "action": "repair"}],
    })
    pinned = "project-run/semantic-contract.json"
    put(raw, pinned, {"contract": {}})
    design = "project-run/design_00"
    design_semantic = design + "/semantic.json"
    filenames = {"wave.py": digest, "cli.py": digest}
    for name in filenames:
        put(raw, f"{design}/delivery/{name}", script.read_bytes())
    put(raw, design_semantic, {
        "code": "project:semantic_checked", "seat": "seat", "files": filenames,
        "source": hashlib.sha256(json.dumps(filenames, sort_keys=True).encode()).hexdigest(),
        "observer": "native-observer", "measurements": [{"probe": "short-probe", "plan": plan,
                                                         "observed": {"kind": "returns", "value": 3}, "standing": "passed"}],
        "preparation": {"seated": {"basis": "seat"}, "plans": [plan], "family": family,
                        "question_decisions": planned},
    })
    report = design + "/report.json"
    put(raw, report, {"semantic_epoch": {"action": "deliver"}})
    refused = "project-run/design_01/semantic.json"
    put(raw, refused, {"code": "semantic_public:seat", "seated": None, "plans": [],
                       "question_decisions": [], "residuals": [{"code": "semantic_public:seat"}]})
    put(raw, "external/semantic.json", b"must not be parsed")
    put(raw, "module-run/delivery/semantic_question_01.json", b"must not be parsed")
    record = record_run.pack(raw, case, bundle)
    assert record_run.verify(bundle) == record
    assert _episodes(bundle, record) == [
        {"kind": "module", "scope": "module-run", "evidence": {
            "receipt": [_ref(module)], "contract": [_ref(module, "/frame")],
            "grounding": [_ref(module, "/seated")], "plan": [_ref(module, "/plans")],
            "lowering": [_ref(module, "/lowered")], "variant_family": [_ref(module, "/family")],
            "planned_actions": [_ref(module, "/question_decisions")],
        }},
        {"kind": "module", "scope": "module-run/line", "event": "module-run/line:line_round:0", "evidence": {
            "observation": [_ref(line, "/semantic_checks/0")], "candidate_source": [_ref(play + "/waves.py")],
            "test_source": [_ref(play + "/tests/test_waves.py")],
        }},
        {"kind": "module", "scope": "module-run/line", "evidence": {"observation": [_ref(line, "/semantic_checks/1")]}},
        {"kind": "module", "scope": "module-run/line", "event": "module-run/line:line_round:0", "evidence": {
            "checked_action": [_ref(line, "/semantic_decisions/0")],
        }},
        {"kind": "project", "scope": "project-run", "evidence": {"contract": [_ref(pinned)]}},
        {"kind": "project", "scope": design, "event": "project-run:project_design:0", "evidence": {
            "receipt": [_ref(design_semantic, "/preparation")],
            "grounding": [_ref(design_semantic, "/preparation/seated")], "plan": [_ref(design_semantic, "/preparation/plans")],
            "variant_family": [_ref(design_semantic, "/preparation/family")],
            "planned_actions": [_ref(design_semantic, "/preparation/question_decisions")],
        }},
        {"kind": "project", "scope": design, "event": "project-run:project_design:0", "evidence": {
            "receipt": [_ref(design_semantic)], "observation": [_ref(design_semantic, "/measurements")],
            "candidate_source": [_ref(design + "/delivery/cli.py"), _ref(design + "/delivery/wave.py")],
        }},
        {"kind": "project", "scope": design, "event": "project-run:project_design:0", "evidence": {
            "checked_action": [_ref(report, "/semantic_epoch")],
        }},
        {"kind": "project", "scope": "project-run/design_01", "event": "project-run:project_design:1", "evidence": {
            "receipt": [_ref(refused)], "plan": [_ref(refused, "/plans")],
            "planned_actions": [_ref(refused, "/question_decisions")],
        }},
    ]
    assert all(e["kind"] != "semantic_question" for e in record["iterations"])
    assert session_arc.question(bundle, record, play + ":writer_call:0")["requests"] == [writer]
    assert session_arc.question(bundle, record, "project-run:project_design:0")["requests"] == []


@pytest.mark.parametrize("tamper", ["pointer", "raw", "forged_binding"])
def test_semantic_projection_is_verified(inputs, tamper):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    path = "run/semantic_question_01.json"
    put(raw, path, {"plan": {"code": "semantic_questions:open"}, "question": {"action": "open"}})
    record = record_run.pack(raw, case, bundle)
    evidence = record["semantic"]["episodes"][0]["evidence"]
    if tamper == "pointer":
        evidence["plan"] = [_ref(path, "/question")]
    elif tamper == "raw":
        put(bundle / "raw", path, {"plan": {"code": "changed"}})
    else:
        evidence["observation"] = [_ref(path, "/question")]
    put(bundle, "record.json", record)
    with pytest.raises(ValueError, match="projection"):
        record_run.verify(bundle)


@pytest.mark.parametrize("extra", [False, True])
def test_semantic_receipts_require_strict_json_and_unique_native_ordinals(inputs, extra):
    raw, case, bundle = inputs
    _case_roots(case, "run")
    if extra:
        put(raw, "run/semantic_question_01.json", {"plan": {"code": "native"}})
        put(raw, "run/semantic_question_1.json", {"plan": {"code": "duplicate ordinal"}})
        reason = "ambiguous semantic question ordinal"
    else:
        put(raw, "run/semantic_question_01.json", b'{"plan":{"selected":null,"selected":1}}')
        reason = "duplicate JSON field"
    with pytest.raises(ValueError, match=reason):
        record_run.pack(raw, case, bundle)
    assert not bundle.exists()
