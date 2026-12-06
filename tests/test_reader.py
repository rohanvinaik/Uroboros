"""Tests for uroboros/reader.py: the messages, the schema and the reading of one span, with a fake chat."""

import json

from uroboros import model_client, reader
from uroboros.brief import read_brief
from uroboros.checker import Entry, check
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


def _example(sentence_start: str) -> dict:
    """The approved example whose sentence starts with the given words, as its answer entries (reader._EXAMPLES)."""
    found = [example for example in reader._EXAMPLES if example.sentence.startswith(sentence_start)]
    assert len(found) == 1, sentence_start
    return {"entries": [dict(item) for item in found[0].entries]}


_TYPES = {"string": str, "null": type(None), "boolean": bool}


def _assert_matches(value, spec: dict) -> None:
    if "enum" in spec:
        assert value in spec["enum"], value
    kinds = spec["type"] if isinstance(spec["type"], list) else [spec["type"]]
    assert any(isinstance(value, _TYPES[kind]) for kind in kinds), (value, spec)


def _assert_answer_matches_schema(answer: dict, schema: dict) -> None:
    entry = schema["properties"]["entries"]["items"]
    assert set(answer) == {"entries", "abstain"}
    _assert_matches(answer["abstain"], schema["properties"]["abstain"])
    for item in answer["entries"]:
        assert set(entry["required"]) <= set(item) <= set(entry["properties"]), item
        for key, value in item.items():
            _assert_matches(value, entry["properties"][key])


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
    assert [message["role"] for message in messages] == ["system"] + ["user", "assistant"] * 3 + ["user"]
    user = messages[-1]["content"]
    assert brief.spans[0].text in user
    assert brief.spans[1].text not in user
    assert "    def get(self, key: str) -> int: ..." in user
    assert "store.DocStore.get: key: str, result: int" in user
    assert "store.total: xs: list, result: float" in user
    assert "store.DocStore: class, no names in an expression" in user


def test_system_message_names_the_signs_and_the_operations():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    for sign in SIGNS:
        assert sign in system
    assert "+ - * / // % and unary -" in system
    assert "Write only what the sentence states. Do not add calls or asserts the sentence does not mention." in system
    assert "abstain to true" in system


def test_system_message_holds_the_rules_and_no_example_text():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    assert 'Sentence: "' not in system
    assert "clamp" not in system
    assert "An expression entry may carry when: one Python expression over the same roles" in system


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


def test_system_message_states_the_history_and_event_rules():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    assert "one statement per line" in system
    assert "write declared names without the module prefix; the dotted paths are only for the scope field" in system
    assert "Leave event null unless you mean one call of your own history, named e1, e2, ... in order." in system


def test_the_history_example_is_one_statement_per_line_with_the_with_block_split():
    history = _example("Removing")["entries"][0]["body"]
    assert history.splitlines() == [
        "s = Store()", 's.put("k", 7)', "n = s.size()", 's.remove("k")', "with raises(KeyError):", '    s.get("k")',
        "assert s.size() == n - 1",
    ]


def test_the_when_example_is_limit_not_clamp_and_its_answer_carries_the_when():
    example = _example("limit returns")
    assert example["entries"] == [
        {"sign": "required", "scope": "limits.limit", "event": None, "form": "expr", "body": "result == low",
         "when": "value < low"},
    ]
    messages = reader_messages(_brief(), _brief().spans[0])
    assert not any("clamp" in message["content"] for message in messages)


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
    user = reader_messages(brief, brief.spans[0], previous=lines)[-1]["content"]
    assert user.endswith("Your last proposal for this sentence was not accepted:\n" + "\n".join(lines))


def test_a_first_read_user_message_has_no_last_proposal_section():
    brief = _brief()
    user = reader_messages(brief, brief.spans[0])[-1]["content"]
    assert "Your last proposal" not in user


def test_propose_passes_the_previous_lines_into_the_user_message():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([], abstain=True)))
    propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat, previous=("a refused body",))
    assert chat.calls[0]["messages"][-1]["content"].endswith("was not accepted:\na refused body")


def test_each_example_answer_matches_its_own_schema_and_is_admitted_by_the_checker():
    for example in reader._EXAMPLES:
        brief = read_brief(example.sentence, example.module, example.source)
        answer = {"entries": [dict(item) for item in example.entries], "abstain": False}
        _assert_answer_matches_schema(answer, reader_schema(brief))
        for number, item in enumerate(answer["entries"], start=1):
            result = check(reader._entry(brief.spans[0].id, item), brief, number)
            assert result.code == "admitted", (example.sentence, result.detail)


def test_three_example_pairs_precede_the_real_user_message_each_in_the_user_message_format():
    brief = _brief()
    messages = reader_messages(brief, brief.spans[0])
    for index, example in enumerate(reader._EXAMPLES):
        user, answer = messages[1 + 2 * index], messages[2 + 2 * index]
        assert user["role"] == "user" and answer["role"] == "assistant"
        assert user["content"].startswith(f"Sentence:\n{example.sentence}")
        assert json.loads(answer["content"]) == {"entries": [dict(item) for item in example.entries], "abstain": False}


def test_the_reader_s_rules_list_set_with_the_other_calls():
    system = reader_messages(_brief(), _brief().spans[0])[0]["content"]
    assert "sorted, sum, round and set only" in system


def test_a_declaration_header_keeps_the_declared_annotation_text_including_its_element_types():
    from uroboros.brief import read_declarations

    decl = read_declarations("m", "def f(scores: list[int], *, tag: dict[str, int] | None = None) -> tuple[int, ...]: ...\n"
                                  "class K:\n    def get(self, key: str) -> list[str]: ...\n")
    text = declaration_headers(decl)
    assert "def f(scores: list[int], tag: dict[str, int] | None = ...) -> tuple[int, ...]: ..." in text
    assert "def get(self, key: str) -> list[str]: ..." in text
    assert decl.callables[0].params[0].sort == "list"  # the sort is unchanged: the intent language still sees a list


# 2C unit 0f: the entry's raises field (S18), optional as when is.

def test_the_schema_gives_raises_a_string_or_null_and_does_not_require_it():
    entry = reader_schema(_brief())["properties"]["entries"]["items"]
    assert entry["properties"]["raises"] == {"type": ["string", "null"]}
    assert "raises" not in entry["required"]


def test_the_schema_validates_an_entry_with_raises_null_and_one_with_a_string():
    schema = reader_schema(_brief())
    _assert_answer_matches_schema({"abstain": False, "entries": [dict(_ENTRY, raises=None)]}, schema)
    _assert_answer_matches_schema({"abstain": False, "entries": [dict(_ENTRY, raises="ValueError")]}, schema)


def test_an_entry_may_carry_a_raises_and_it_is_kept_on_the_entry():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([dict(_ENTRY, raises="ValueError")], abstain=False)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert result.entries[0].raises == "ValueError"


def test_an_entry_without_a_raises_has_none():
    brief = _brief()
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0,
                     chat=_Chat(_reply("replied", _json([_ENTRY], abstain=False))))
    assert result.entries[0].raises is None


def test_a_raises_that_is_neither_a_string_nor_null_is_an_instrument_fault():
    brief = _brief()
    chat = _Chat(_reply("replied", _json([dict(_ENTRY, raises=3)], abstain=False)))
    result = propose(brief, brief.spans[0], num_predict=400, timeout=30.0, chat=chat)
    assert (result.source, result.code) == ("writer", "unavailable")
