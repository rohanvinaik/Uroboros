"""Exercise the offline index against original bundle members and missing evidence."""

import hashlib
import io
import json
import tarfile
from pathlib import Path

import pytest
from experience import _request, index_bundle

RESULTS = Path(__file__).parent / "results"


def digest(data):
    return hashlib.sha256(data).hexdigest()


@pytest.mark.parametrize("sitting", ["exploratory", "frozen", "expanded"])
def test_index_links_each_transition_to_the_recorded_exchange(sitting):
    path = RESULTS / sitting / "live-evidence.tar.gz"
    record = index_bundle(path)
    assert record["bundle_sha256"] == digest(path.read_bytes())
    files = {}
    with tarfile.open(path) as archive:
        for member in archive:
            if member.isfile():
                stream = archive.extractfile(member)
                assert stream is not None
                files[member.name] = stream.read()
    for level in record["levels"]:
        build = json.loads(files[level["build"]])
        rows = level["attempts"]
        assert len(rows) == len(build["attempts"])
        for i, row in enumerate(rows):
            before, selected = row["baseline"], row["selected_after"]
            if i:
                assert before == rows[i - 1]["selected_after"]
            decision = json.loads(files[row["decision"]["member"]])
            assert decision["baseline"] == before["sha256"]
            if decision.get("selected"):
                assert (
                    selected == row["candidate"]
                    and selected["sha256"] == decision["candidate"]
                )
            else:
                assert selected == before
            obs_member = before["observations"]
            obs = json.loads(files[obs_member])
            for item in obs["rows"]:
                assert (
                    item["id"]
                    in level["measurements"][obs_member]["ids_by_status"][
                        item["status"]
                    ]
                )
            request, reply = row["request"], row["reply"]
            assert request["sha256"] == digest(files[request["member"]])
            assert reply["sha256"] == digest(files[reply["member"]])
            evidence = request["feedback"]
            assert evidence["standing"] == "located"
            message_index = int(evidence["pointer"].split("/")[2])
            sent = json.loads(files[request["member"]])["messages"][message_index][
                "content"
            ]
            shown = sent[evidence["start"] : evidence["end"]]
            assert digest(shown.encode()) == evidence["text_sha256"]
            assert all(
                json.dumps(key) in shown for key in evidence["quoted_obligation_ids"]
            )
            if i + 1 < len(rows):
                assert row["successor_request"] == {
                    "standing": "recorded",
                    "number": i + 2,
                    **rows[i + 1]["request"],
                }
            else:
                assert row["successor_request"] == {"standing": "no_successor_in_build"}


def test_source_changes_refusals_rollback_and_repetition_keep_individual_standing():
    index = index_bundle(RESULTS / "expanded" / "live-evidence.tar.gz")
    levels = {(level["task"], level["level"]): level for level in index["levels"]}
    edits = levels["integer_container", 4]["attempts"]
    assert (
        edits[1]["disposition"] == "rolled_back"
        and edits[1]["method_definition_changes"]["changed"]
    )
    assert (
        edits[2]["disposition"] == "retained_same_source"
        and edits[2]["methods_in_decision"]
    )
    assert edits[2]["method_definition_changes"] == {
        "added": [],
        "removed": [],
        "changed": [],
    }
    assert edits[1]["candidate"]["observations"] != edits[2]["baseline"]["observations"]
    refusals = levels["in_memory_database", 3]["attempts"]
    assert all(
        r["candidate"] is None
        and r["measurement"]["standing"] == "no_candidate_observation"
        for r in refusals
    )
    assert refusals[0]["reply"]["sha256"] == digest(b"")
    assert refusals[0]["request"]["num_predict"] == 8192
    assert refusals[0]["decision"]["done_reason"] == "length"
    assert refusals[0]["decision"]["output_tokens"] == 8192
    assert all(r["comparison"]["standing"] == "unmeasured" for r in refusals)
    assert all(
        r["baseline"]["observations"] in levels["in_memory_database", 3]["measurements"]
        for r in refusals
    )
    assert (
        levels["integer_container", 4]["holdout"]["source_sha256"]
        == edits[-1]["selected_after"]["sha256"]
    )
    assert levels["integer_container", 4]["grade"].endswith("/submission.json")
    assert levels["integer_container", 1]["holdout"] is None
    assert levels["in_memory_database", 3]["grade"] is None
    assert refusals[1]["decision"]["code"] == "interface:import"


def test_changed_observer_ids_cannot_establish_behavioral_regressions():
    index = index_bundle(RESULTS / "exploratory" / "live-evidence.tar.gz")
    level = next(
        v
        for v in index["levels"]
        if v["task"] == "in_memory_database" and v["level"] == 4
    )
    assert (
        level["implementation_changed_during_build"] is True
        and level["observer_sha256"] is None
    )
    assert level["attempts"][0]["comparison"]["standing"] == "unknown"
    for row in level["attempts"][6:8]:
        assert row["comparison"] == {
            "standing": "incomparable",
            "reason": "test_id_inventory_changed",
        }
        assert len(row["decision"]["lost"]) == len(row["decision"]["gained"]) == 34


def test_missing_reply_and_unrecognized_wire_format_remain_open(tmp_path):
    path = tmp_path / "partial.tar.gz"
    source = "class Box: pass"
    prefix = "ordinary/L1/build/"
    attempt = prefix + "attempt_01/"
    decision = {
        "number": 1,
        "baseline": digest(source.encode()),
        "code": "interface:transport_unavailable",
    }
    parts = {
        "campaign.json": [{"task": "ordinary", "levels": [{"level": 1}]}],
        prefix + "build.json": {"attempts": [decision]},
        prefix + "brief.json": {"interface": {"starter": source}},
        prefix + "receiver_contract.json": {"interface": {"class_name": "Box"}},
        prefix + "baseline/observations.json": {
            "code": "interface:observed",
            "rows": [{"id": "x", "status": "passed"}],
        },
        attempt + "decision.json": decision,
        attempt + "request.json": {
            "messages": [{"role": "user", "content": "A different presentation."}]
        },
    }
    with tarfile.open(path, "w:gz") as archive:
        for name, value in parts.items():
            data = json.dumps(value).encode()
            member = tarfile.TarInfo(name)
            member.size = len(data)
            archive.addfile(member, io.BytesIO(data))
    row = index_bundle(path)["levels"][0]["attempts"][0]
    assert row["reply"] == {"standing": "not_archived"}
    assert row["request"]["feedback"] == {"standing": "unlocated"}
    assert row["selected_after"] == row["baseline"]
    assert row["comparison"]["standing"] == "unmeasured" and row["candidate"] is None
    assert row["successor_request"] == {"standing": "no_successor_in_build"}


def test_index_uses_actual_method_submission_and_wire_budget():
    source = "class Box: pass"
    plan = {"method": "get", "source_sha256": digest(source.encode())}
    start = f"Current editable module:\n{source}\n\n"
    feedback = 'Measured "history:0:1" at π.'
    content = start + feedback + "\nSubmit the body for Box.get."
    payload = {"messages": [{"role": "user", "content": content}], "max_tokens": 400}
    files = {
        "a/request.json": json.dumps(payload).encode(),
        "a/budget.json": b'{"outcome":"ready"}',
    }
    request = _request(files, "a/request.json", source, "Box", ["history:0:1"], plan)
    basis = request["feedback"]
    assert content[basis["start"] : basis["end"]] == feedback
    assert basis["quoted_obligation_ids"] == ["history:0:1"]
    assert request["num_predict"] == 400
    assert request["budget"] == {
        "member": "a/budget.json",
        "sha256": digest(files["a/budget.json"]),
    }
    other = _request(
        files, "a/request.json", source, "Box", [], {**plan, "method": "set"}
    )
    assert other["feedback"]["standing"] == "unlocated"
