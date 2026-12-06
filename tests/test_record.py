"""The run record (uroboros/record.py): append-only JSONL, repeated requests, and the attribution of answers."""

import json

import pytest

from uroboros import codes, record
from uroboros.record import Record


def _request(request_digest: str, state_digest: str) -> dict:
    return {"request_digest": request_digest, "state_digest": state_digest}


def _answer(authority: str = "person", rival_ids=("r1",)) -> dict:
    return {"authority": authority, "rival_ids": list(rival_ids), "choice": "target"}


def test_open_record_creates_the_run_file_in_the_directory(tmp_path):
    opened = record.open_record(tmp_path / "run")
    assert opened.path == tmp_path / "run" / "run.jsonl"
    assert opened.path.exists() and opened.entries == []


def test_an_existing_non_empty_record_is_refused_and_never_overwritten(tmp_path):
    first = record.open_record(tmp_path)
    record.append(first, "move", {"kind": "read"})
    before = first.path.read_text(encoding="utf-8")
    with pytest.raises(FileExistsError):
        record.open_record(tmp_path)
    assert first.path.read_text(encoding="utf-8") == before


def test_an_existing_empty_record_is_opened(tmp_path):
    (tmp_path / "run.jsonl").write_text("", encoding="utf-8")
    assert record.open_record(tmp_path).entries == []


def test_append_writes_one_json_line_with_seq_kind_and_payload(tmp_path):
    opened = record.open_record(tmp_path)
    first = record.append(opened, "move", {"kind": "construct", "warrant": ["stated"]})
    second = record.append(opened, "reply", {"code": "replied"})
    assert (first.seq, second.seq) == (0, 1)
    lines = opened.path.read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == [
        {"seq": 0, "kind": "move", "payload": {"kind": "construct", "warrant": ["stated"]}},
        {"seq": 1, "kind": "reply", "payload": {"code": "replied"}},
    ]
    assert opened.entries == [first, second]


def test_the_in_memory_payload_is_its_json_form(tmp_path):
    opened = record.open_record(tmp_path)
    entry = record.append(opened, "move", {"slots": ("a", "b")})
    assert entry.payload == {"slots": ["a", "b"]}


def test_an_unknown_kind_is_refused_and_writes_nothing(tmp_path):
    opened = record.open_record(tmp_path)
    with pytest.raises(ValueError):
        record.append(opened, "guess", {})
    assert opened.path.read_text(encoding="utf-8") == "" and opened.entries == []


def test_a_payload_that_is_not_json_is_refused_and_writes_nothing(tmp_path):
    opened = record.open_record(tmp_path)
    with pytest.raises(TypeError):
        record.append(opened, "move", {"bad": object()})
    assert opened.path.read_text(encoding="utf-8") == "" and opened.entries == []


def test_a_refused_request_writes_nothing(tmp_path):
    opened = record.open_record(tmp_path)
    with pytest.raises(ValueError):
        record.append(opened, "request", {"request_digest": "x"})
    assert opened.entries == [] and opened.path.read_text(encoding="utf-8") == ""


def test_the_digest_is_the_sha256_hex_of_the_utf8_text():
    assert record.digest("abc") == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert len(record.digest("é")) == 64


def test_a_repeated_request_with_nothing_changed_is_detected_once_it_is_recorded(tmp_path):
    opened = record.open_record(tmp_path)
    assert not record.is_repeated(opened, "rq", "st")
    record.append(opened, "request", _request("rq", "st"))
    assert record.is_repeated(opened, "rq", "st")


def test_a_request_with_a_changed_state_is_not_a_repeat(tmp_path):
    opened = record.open_record(tmp_path)
    record.append(opened, "request", _request("rq", "st"))
    assert not record.is_repeated(opened, "rq", "other-state")
    assert not record.is_repeated(opened, "other-request", "st")


def test_a_repeat_is_detected_only_against_earlier_requests(tmp_path):
    opened = record.open_record(tmp_path)
    record.append(opened, "reply", {"request_digest": "rq", "state_digest": "st"})
    assert not record.is_repeated(opened, "rq", "st")


def test_an_answer_carries_its_authority_and_the_rivals_it_settles(tmp_path):
    opened = record.open_record(tmp_path)
    record.append(opened, "answer", _answer("person", ("r1", "r2")))
    record.append(opened, "answer", _answer("operator", ("r3",)))
    assert record.answers(opened) == (
        {"authority": "person", "rival_ids": ["r1", "r2"], "choice": "target"},
        {"authority": "operator", "rival_ids": ["r3"], "choice": "target"},
    )


@pytest.mark.parametrize("payload", [
    {"rival_ids": ["r1"]},
    {"authority": "brief", "rival_ids": ["r1"]},
    {"authority": "person", "rival_ids": []},
    {"authority": "person"},
    {"authority": "person", "rival_ids": [1]},
])
def test_an_answer_without_an_authority_or_its_rivals_is_refused(tmp_path, payload):
    opened = record.open_record(tmp_path)
    with pytest.raises(ValueError):
        record.append(opened, "answer", payload)
    assert opened.entries == [] and record.answers(opened) == ()


def test_the_kinds_include_the_entries_the_checks_read():
    assert set(record.KINDS) >= {"request", "answer", "move"}
    assert codes.codes_of("run_record") == ("repeated_request",)


def test_a_fresh_record_has_no_answers(tmp_path):
    assert record.answers(Record(tmp_path / "run.jsonl", [])) == ()


def test_examples_is_a_record_kind_and_its_entry_is_appended_like_any_other(tmp_path):
    assert "examples" in record.KINDS
    opened = record.open_record(tmp_path)
    entry = record.append(opened, "examples", {"blocks": [{"id": "x1", "line": 3, "code": "compiled", "obligation": "x1"}]})
    assert entry.kind == "examples" and entry.payload["blocks"][0]["obligation"] == "x1"


def test_a_confirmation_entry_is_a_kind_and_keeps_its_payload(tmp_path):
    opened = record.open_record(tmp_path)
    payload = {"unit": "m.f", "digest": "d", "code": "addition", "reason": "why", "brief_quote": None, "restatement_quote": "q",
               "broad": ["L1", "L2"], "acts": {"spans": ["s1"], "fact": "f"}}
    entry = record.append(opened, "confirmation", payload)
    assert "confirmation" in record.KINDS and entry.kind == "confirmation" and entry.payload == payload
