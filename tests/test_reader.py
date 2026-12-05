"""Tests for uroboros/reader.py: the messages, the schema and the reading of one span, with a fake chat."""

import json

from uroboros import model_client
from uroboros.brief import read_brief
from uroboros.checker import Entry
from uroboros.obligations import SIGNS
from uroboros.reader import declaration_headers, propose, reader_messages, reader_schema, scope_paths

SOURCE = '''
class DocStore:
    def __init__(self, capacity: int = 8) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def get(self, key: str) -> int: ...


def total(xs: list) -> float: ...
'''

TEXT = "The store keeps each key. Its size never goes below zero."


def _brief():
    return read_brief(TEXT, "store", SOURCE)


def _reply(code: str, text: str = "", error: str | None = None) -> model_client.Reply:
    return model_client.Reply(code=code, text=text, done_reason=None, prompt_tokens=None, reply_tokens=None,
                              request={}, error=error)


class _Chat:
    """A fake model_client.chat that returns one fixed reply and records the call."""

    def __init__(self, reply: model_client.Reply):
        self.reply = reply
        self.calls: list[dict] = []

    def __call__(self, messages, **kwargs):
        self.calls.append({"messages": messages, **kwargs})
        return self.reply


def _json(entries: list, abstain: bool) -> str:
    return json.dumps({"entries": entries, "abstain": abstain})


_ENTRY = {"sign": "required", "scope": "store.DocStore.get", "event": None, "form": "expr", "body": "len(key) > 0"}


def test_declaration_headers_are_python_headers():
    headers = declaration_headers(_brief().declarations)
    assert headers.splitlines() == [
        "class DocStore:",
        "    def __init__(self, capacity: int = ...) -> None: ...",
        "    def put(self, key: str, value: int) -> None: ...",
        "    def get(self, key: str) -> int: ...",
        "def total(xs: list) -> float: ...",
    ]


def test_scope_paths_list_the_module_classes_and_callables():
    assert scope_paths(_brief().declarations) == [
        "store", "store.DocStore", "store.DocStore.put", "store.DocStore.get", "store.total",
    ]


def test_reader_messages_hold_the_span_declarations_and_roles_only():
    brief = _brief()
    messages = reader_messages(brief, brief.spans[0])
    assert [message["role"] for message in messages] == ["system", "user"]
    user = messages[1]["content"]
    assert brief.spans[0].text in user
    assert brief.spans[1].text not in user
    assert "    def get(self, key: str) -> int: ..." in user
    assert "store.DocStore.get: key: str, result: int" in user
    assert "store.total: xs: list, result: float" in user
    assert "store.DocStore: class, no names in an expression" in user


def test_system_message_names_the_signs_the_operations_and_the_two_examples():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    for sign in SIGNS:
        assert sign in system
    assert "+ - * / // % and unary -" in system
    assert "restored_expiry == restore_time + (original_expiry - capture_time)" in system
    assert 's.put("k", 7)' in system
    assert "assert s.size() == n - 1" in system
    assert "abstain to true" in system


def test_schema_enumerates_signs_scopes_and_forms_with_abstain_required():
    schema = reader_schema(_brief())
    entry = schema["properties"]["entries"]["items"]
    assert entry["properties"]["sign"]["enum"] == list(SIGNS)
    assert entry["properties"]["scope"]["enum"] == scope_paths(_brief().declarations)
    assert entry["properties"]["form"]["enum"] == ["expr", "history"]
    assert entry["properties"]["event"]["type"] == ["string", "null"]
    assert set(entry["required"]) == {"sign", "scope", "event", "form", "body"}
    assert entry["properties"]["when"]["type"] == ["string", "null"]
    assert schema["required"] == ["entries", "abstain"]


def test_a_proposal_becomes_entries_carrying_the_span_id():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([_ENTRY], abstain=False)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert result.source == "reader" and result.code == "proposed"
    assert result.entries == (Entry("s1", "required", "store.DocStore.get", None, "expr", "len(key) > 0", None),)
    call = chat.calls[0]
    assert call["think"] is False
    assert call["num_predict"] == 400 and call["timeout"] == 30.0
    assert call["format"] == reader_schema(brief)


def test_an_entry_may_carry_a_when_and_it_is_kept_on_the_entry():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([dict(_ENTRY, when="len(key) > 0")], abstain=False)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert result.entries[0].when == "len(key) > 0"


def test_an_entry_without_a_when_has_none():
    brief = _brief()
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0,
                     chat=_Chat(_reply("replied", _json([_ENTRY], abstain=False))))
    assert result.entries[0].when is None


def test_a_when_that_is_neither_a_string_nor_null_is_an_instrument_fault():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([dict(_ENTRY, when=3)], abstain=False)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert (result.source, result.code) == ("writer", "unavailable")


def test_abstain_true_is_abstained_with_no_entries():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([], abstain=True)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert (result.source, result.code, result.entries) == ("reader", "abstained", ())


def test_entries_with_abstain_true_are_kept_and_proposed():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([_ENTRY], abstain=True)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert result.code == "proposed"
    assert len(result.entries) == 1


def test_history_example_is_one_statement_per_line_with_the_with_block_split():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    assert 's.remove("k")\n' in system
    assert "with raises(KeyError):\n    s.get(\"k\")\n" in system
    assert 's.remove("k"); ' not in system
    assert "one statement per line" in system
    assert "write declared names without the module prefix; the dotted paths are only for the scope field" in system
    assert "Leave event null unless you mean one call of your own history, named e1, e2, ... in order." in system
    assert ('Sentence: "The restored document keeps the lifetime it had left when it was captured." '
            "Expression form: restored_expiry == restore_time + (original_expiry - capture_time).") in system
    assert ('Sentence: "Removing a stored key makes a later get of it raise KeyError and reduces the size by one." '
            "History form:") in system
    assert "Write only what the sentence states. Do not add calls or asserts the sentence does not mention." in system


def test_system_message_carries_the_when_sentence_and_its_example():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    assert "An expression entry may carry when: one Python expression over the same roles" in system
    assert ('Sentence: "clamp returns low when value is less than low." '
            "Expression form with when: value < low; body: result == low.") in system


def test_no_entries_is_abstained_even_without_the_flag():
    brief = _brief()
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0,
                     chat=_Chat(_reply("replied", _json([], abstain=False))))
    assert result.code == "abstained"


def test_reply_incomplete_is_a_writer_fault():
    brief = _brief()
    result = propose(brief, brief.spans[0], num_predict=10, timeout=30.0, chat=_Chat(_reply("reply_incomplete")))
    assert (result.source, result.code, result.entries) == ("writer", "reply_incomplete", ())


def test_unavailable_is_a_writer_fault():
    brief = _brief()
    reply = _reply("unavailable", error="ConnectionRefusedError: refused")
    result = propose(brief, brief.spans[0], num_predict=10, timeout=30.0, chat=_Chat(reply))
    assert (result.source, result.code) == ("writer", "unavailable")
    assert result.reply is reply


def test_malformed_json_is_an_instrument_fault_reported_as_unavailable():
    brief = _brief()
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=_Chat(_reply("replied", "{not json")))
    assert (result.source, result.code) == ("writer", "unavailable")


def test_wrong_shape_is_an_instrument_fault_reported_as_unavailable():
    brief = _brief()
    bad_shapes = [
        json.dumps({"entries": "none", "abstain": False}),
        json.dumps({"entries": [], "abstain": "no"}),
        json.dumps({"entries": [{"sign": "required"}], "abstain": False}),
        json.dumps([]),
    ]
    for text in bad_shapes:
        result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=_Chat(_reply("replied", text)))
        assert (result.source, result.code) == ("writer", "unavailable"), text


def test_event_must_be_a_string_or_null():
    brief = _brief()
    bad = dict(_ENTRY, event=3)
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0,
                     chat=_Chat(_reply("replied", _json([bad], abstain=False))))
    assert result.code == "unavailable"


def test_a_re_read_user_message_ends_with_the_last_proposals_refusals():
    brief = _brief()
    lines = ("len(key) > 0 — refused: syntax: invalid syntax", "result == n — an independent check found it does not say so")
    user = reader_messages(brief, brief.spans[0], previous=lines)[1]["content"]
    assert user.endswith("Your last proposal for this sentence was not accepted:\n" + "\n".join(lines))


def test_a_first_read_user_message_has_no_last_proposal_section():
    brief = _brief()
    user = reader_messages(brief, brief.spans[0])[1]["content"]
    assert "Your last proposal" not in user


def test_propose_passes_the_previous_lines_into_the_user_message():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([], abstain=True)))
    propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat, previous=("a refused body",))
    assert chat.calls[0]["messages"][1]["content"].endswith("was not accepted:\na refused body")
