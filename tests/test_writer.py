"""The writer call (uroboros/writer.py). A fake chat stands in for the model; no test calls a real Ollama."""

import pytest

from uroboros import codes, model_client, python_compiler, writer
from uroboros.model_client import Reply


def _reply(code: str, text: str = "") -> Reply:
    done = {"replied": "stop", "reply_incomplete": "length"}.get(code)
    error = "HTTP 500: boom" if code == "unavailable" else None
    return Reply(code=code, text=text, done_reason=done, prompt_tokens=None, reply_tokens=None, request={}, error=error)


def _fake(reply: Reply):
    calls: list[dict] = []

    def chat(messages, **kwargs):
        calls.append({"messages": messages, **kwargs})
        return reply

    return chat, calls


def _write(text: str, slots, code: str = "replied"):
    chat, calls = _fake(_reply(code, text))
    result = writer.write("the request", slots, num_predict=40, timeout=9.0, chat=chat)
    return result, calls


def _slot(*path: str) -> python_compiler.Slot:
    return python_compiler.Slot(path, "def ...")


def test_the_request_is_one_user_message_with_think_false_and_the_limits_passed_through():
    _, calls = _write("def f(): return 1", (_slot("m", "f"),))
    assert calls == [
        {"messages": [*writer.EXAMPLE, {"role": "user", "content": "the request"}], "num_predict": 40, "timeout": 9.0,
         "think": False}
    ]


def test_a_top_level_def_is_found_with_its_source():
    result, _ = _write("def f(x):\n    return x + 1\n", (_slot("m", "f"),))
    assert result.code == "replied"
    assert result.defs == ((("m", "f"), "def f(x):\n    return x + 1"),)
    assert result.missing == ()


def test_a_slot_with_no_def_is_missing():
    result, _ = _write("def f(): return 1", (_slot("m", "f"), _slot("m", "g")))
    assert [d[0] for d in result.defs] == [("m", "f")]
    assert result.missing == (("m", "g"),)


def test_fenced_blocks_are_joined_and_the_info_string_is_dropped():
    text = "Here it is.\n```python\ndef f():\n    return 1\n```\nand\n```\ndef g():\n    return 2\n```\n"
    result, _ = _write(text, (_slot("m", "f"), _slot("m", "g")))
    assert result.defs == ((("m", "f"), "def f():\n    return 1"), (("m", "g"), "def g():\n    return 2"))


def test_without_a_fence_the_whole_text_is_the_python():
    result, _ = _write("def f():\n    return 1", (_slot("m", "f"),))
    assert result.defs == ((("m", "f"), "def f():\n    return 1"),)


def test_a_method_is_found_inside_its_class_and_dedented():
    text = "class K:\n    def put(self, k):\n        return k\n"
    result, _ = _write(text, (_slot("m", "K", "put"),))
    assert result.defs == ((("m", "K", "put"), "def put(self, k):\n    return k"),)


def test_a_method_slot_prefers_the_method_over_a_top_level_def_of_the_same_name():
    text = "def put(x):\n    return 0\n\nclass K:\n    def put(self, k):\n        return k\n"
    result, _ = _write(text, (_slot("m", "K", "put"),))
    assert result.defs == ((("m", "K", "put"), "def put(self, k):\n    return k"),)


def test_a_method_slot_falls_back_to_a_top_level_def_of_the_same_name():
    result, _ = _write("def put(x):\n    return 0\n", (_slot("m", "K", "put"),))
    assert result.defs == ((("m", "K", "put"), "def put(x):\n    return 0"),)


def test_an_async_def_is_found():
    result, _ = _write("async def f():\n    return 1\n", (_slot("m", "f"),))
    assert result.defs == ((("m", "f"), "async def f():\n    return 1"),)


def test_a_reply_that_does_not_parse_is_replied_with_no_defs_and_the_raw_text_kept():
    text = "def f(:\n    return 1"
    result, _ = _write(text, (_slot("m", "f"),))
    assert (result.code, result.text, result.defs) == ("replied", text, ())
    assert result.missing == (("m", "f"),)


def test_a_reply_incomplete_has_its_code_no_defs_and_every_slot_missing():
    result, _ = _write("def f():", (_slot("m", "f"),), code="reply_incomplete")
    assert result.code == "reply_incomplete"
    assert result.defs == ()
    assert result.missing == (("m", "f"),)


def test_an_unavailable_reply_has_its_code_and_the_reply_it_came_from():
    result, _ = _write("", (_slot("m", "f"),), code="unavailable")
    assert result.code == "unavailable"
    assert result.reply.error == "HTTP 500: boom"
    assert result.missing == (("m", "f"),)


def test_the_reply_is_carried_in_the_result():
    chat, _ = _fake(_reply("replied", "def f(): return 1"))
    result = writer.write("r", (_slot("m", "f"),), num_predict=1, timeout=1.0, chat=chat)
    assert result.reply.text == "def f(): return 1"
    assert result.text == "def f(): return 1"


def test_an_unknown_writer_code_is_refused():
    chat, _ = _fake(_reply("replied", ""))
    result = writer.write("r", (), num_predict=1, timeout=1.0, chat=chat)
    with pytest.raises(ValueError):
        writer.WriterReply("nope", "", (), (), result.reply)


def test_every_writer_code_is_a_code_of_the_table():
    assert codes.codes_of(writer.SOURCE) == ("replied", "reply_incomplete", "unavailable")


def test_one_worked_example_precedes_the_request_as_a_user_and_an_assistant_turn():
    _, calls = _write("def f(): return 1", (_slot("m", "f"),))
    messages = calls[0]["messages"]
    assert [m["role"] for m in messages] == ["user", "assistant", "user"]
    assert messages[:2] == list(writer.EXAMPLE) and messages[2]["content"] == "the request"


def test_the_example_user_turn_is_in_the_real_request_format_and_the_assistant_turn_is_one_fenced_def():
    from uroboros import render_request

    user, assistant = writer.EXAMPLE
    assert user["content"].startswith(render_request._INSTRUCTIONS["construct"] + "\n\nFunctions to write:\n\n```python\n")
    assert "def fee(weight: int) -> int: ..." in user["content"] and "\n\nChecks:\n\n```python\n" in user["content"]
    assert "shipmod.fee(3)" in user["content"] and "shipmod.fee(20)" in user["content"]
    assert assistant["content"] == "```python\ndef fee(weight: int) -> int:\n    if weight <= 10:\n        return 5\n    return 8\n```"


def test_the_example_matches_no_brief_the_tests_use():
    text = " ".join(m["content"] for m in writer.EXAMPLE)
    for word in ("double", "inc", "Stack", "price", "docs", "calc"):
        assert word not in text


def test_the_example_s_checks_are_in_the_form_the_real_renderer_emits_for_a_decided_check():
    from uroboros import observer, separators
    from uroboros.brief import read_brief
    from uroboros.next_move import Move
    from uroboros.obligations import Obligation, Provenance
    from uroboros.render_enforcement import histories_as_python
    from uroboros.scope import Scope, Unit
    from uroboros.terms import Lit, Op, Role

    brief = read_brief("fee.", "shipmod", "def fee(weight: int) -> int: ...\n")
    for weight, fee in ((3, 5), (20, 8)):
        ob = Obligation("o1", "required", Op("eq", (Role("result", "int"), Lit(fee))), Scope(Unit("function", ("shipmod", "fee"))),
                        "known", Provenance("brief", (0, 3)))
        probe = separators.Probe(("shipmod", "fee"), (("weight", weight),), "expression", ())
        move = Move("construct", (), None, (), (observer.Test(observer.test_id(ob, probe), ob, probe),), (), (), (), (), None, None, ())
        (_id, source), = histories_as_python(move, "shipmod", brief)
        assert source in writer.EXAMPLE[0]["content"]


def test_a_cut_reply_whose_closed_fenced_def_is_complete_is_taken_for_its_slot_and_the_rest_are_missing():
    text = "```python\ndef f(x):\n    return x + 1\n```\nWait, let's re-examine the second one and"
    result, _ = _write(text, (_slot("m", "f"), _slot("m", "g")), code="reply_incomplete")
    assert result.code == "replied" and result.text == text
    assert result.defs == ((("m", "f"), "def f(x):\n    return x + 1"),) and result.missing == (("m", "g"),)


def test_a_cut_reply_stays_incomplete_when_no_closed_block_holds_a_def_for_any_slot():
    unclosed = "```python\ndef f(x):\n    return x +"
    for text in (unclosed, "Let me think about f first", "```python\ndef other():\n    return 1\n```\nand then"):
        result, _ = _write(text, (_slot("m", "f"),), code="reply_incomplete")
        assert result.code == "reply_incomplete" and result.defs == () and result.missing == (("m", "f"),)


def test_a_cut_reply_with_an_unparseable_closed_block_stays_incomplete():
    result, _ = _write("```python\ndef f(:\n```\ncut", (_slot("m", "f"),), code="reply_incomplete")
    assert result.code == "reply_incomplete" and result.defs == ()
