"""Frozen writer basis, scripted transport, real source bridge and retained deciders."""

import json

import probe_writer_source as probe
import pytest

from uroboros.harness import inquiry, local_calls, model

REPLACEMENT = r"""acc = []
count = 0
found = False
for ch in text:
    if found:
        if ch != ',' and ch != '\\':
            raise ValueError('invalid escape')
        count += 1
        found = False
    elif ch == '\\':
        found = True
    elif ch == ',':
        acc.append(count)
        count = 0
    else:
        count += 1
if found:
    raise ValueError('trailing backslash')
acc.append(count)
return acc
"""


def read(path):
    return json.loads(path.read_text())


def never(*_args, **_kwargs):
    pytest.fail("An offline probe called a live instrument")


def test_replay_preserves_archive_and_only_changes_encoding(tmp_path, monkeypatch):
    monkeypatch.setattr(probe, "environment", never)
    monkeypatch.setattr(model, "_post", never)
    out = tmp_path / "replay"
    status = probe.execute(out)
    assert status["status"] == "replayed" and status["model_calls_started"] == 0
    typed, source = [read(out / arm / "planned-request.json") for arm in probe.ARMS]
    assert typed["options"] == source["options"] == probe.writer.OPTIONS
    assert probe.request_digest(typed) == probe.COMPACT_SHA256
    ast_context = json.loads(typed["messages"][0]["content"])
    source_context = json.loads(source["messages"][0]["content"])
    assert source_context["repair"]["instruction"] == probe.SOURCE_INSTRUCTION
    source_context["repair"]["instruction"] = ast_context["repair"]["instruction"]
    assert source_context["reply"]["holes"] == {
        "body": "Python function body as a string, without the def line or common indentation"
    }
    source_context["reply"] = ast_context["reply"]
    assert source_context == ast_context
    ast_cells = typed["format"]["properties"]["holes"]["properties"]
    source_cells = source["format"]["properties"]["holes"]["properties"]
    body_form = source_cells["body"]
    assert body_form["x-uroboros-string-encoding"] == "canonical-json/1"
    assert local_calls.matches("x" * inquiry.MAX_SOURCE, body_form)
    assert not local_calls.matches("x" * (inquiry.MAX_SOURCE + 1), body_form)
    assert not local_calls.matches("", body_form)
    source_cells["body"] = ast_cells["body"]
    source["messages"][0]["content"] = typed["messages"][0]["content"]
    assert source == typed
    assert any(row["status"] == "contradicts" for row in read(out / "historical-check.json")["checks"])


@pytest.mark.parametrize(("reply", "route", "complete"), [
    ({"holes": {"body": []}}, "writer_source:reply_shape", False),
    ({"holes": {"body": "return []", "other": "return []"}}, "writer_source:reply_shape", False),
    ({"holes": {"body": " "}}, "writer_source:reply_bounds", False),
    ({"holes": {"body": "x" * (inquiry.MAX_SOURCE + 1)}}, "writer_source:reply_bounds", False),
    ({"holes": {"body": "return ["}}, "inquiry_slots:fragment_syntax", True),
    ({"holes": {"body": "fresh_local = 1\nreturn [fresh_local]"}}, "writer_source:local_name_out_of_scope", True),
])
def test_incomplete_or_infeasible_reply_cannot_create_observations(reply, route, complete):
    result = probe.evaluate(probe.writer.inputs(), "source", reply, "")
    assert result["route"] == route and result["fill"] == "not_attempted"
    assert result["complete_source_reply"] is complete
    assert all(row["status"] == "not_observed" for row in result["witnesses"])


def test_existing_observer_policy_and_exact_repeat_survive_conversion(tmp_path):
    frozen = probe.writer.inputs()
    refused = probe.evaluate(frozen, "source", {"holes": {"body": "return f'{text}'"}}, "")
    assert "execution_policy" in refused["route"] and refused["fill"] == "not_attempted"
    compact = probe.requests(frozen, tmp_path)["ast"]
    feedback = json.loads(compact["payload"]["messages"][0]["content"])["repair"]
    [old] = feedback["latest_rejected_cells"]
    repeated = probe.evaluate(frozen, "source", {"holes": {"body": old["source"]}}, "")
    assert repeated["conversion"] == "typed" and repeated["route"] == "bad_reply:repeated"
    assert all(row["status"] == "not_observed" for row in repeated["witnesses"])


def test_paired_transport_distinguishes_completion_check_and_delivery(tmp_path, monkeypatch):
    frozen = probe.writer.inputs()
    head = probe.writer._head()
    monkeypatch.setattr(probe, "environment", lambda *_: {"head": head, "model": frozen["model"]})
    monkeypatch.setattr(model, "_used", set())
    requests = []

    def scripted(url, payload, _timeout):
        assert url == frozen["wire"]["endpoint"] + "/api/chat"
        requests.append(payload)
        typed = len(requests) == 1
        return {"message": {"content": "{" if typed else json.dumps({"holes": {"body": REPLACEMENT}})},
                "done": True, "done_reason": "length" if typed else "stop",
                "prompt_eval_count": 10, "eval_count": 5}

    monkeypatch.setattr(model, "_post", scripted)
    out = tmp_path / "scripted"
    status = probe.execute(out, expected_head=head)
    assert status["status"] == "completed" and status["model_calls_started"] == 2
    typed, source = [status["arms"][arm] for arm in probe.ARMS]
    assert typed["route"] == "truncated" and typed["fill"] == "not_attempted"
    assert source["complete_source_reply"] and source["conversion"] == "typed" and source["fill"] == "filled"
    assert len(source["retained_points"]) == 4
    assert all(row["status"] == "compatible" for row in source["retained_points"])
    for index, arm in enumerate(probe.ARMS):
        event = read(out / arm / "wire/call_0000.json")
        assert event["request"] == requests[index] == read(out / arm / "planned-request.json")
        assert status["arms"][arm]["admission"] == status["arms"][arm]["independent_delivery"] == "unmeasured"
