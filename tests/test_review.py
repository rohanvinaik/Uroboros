"""Tests for uroboros/review.py: the rendered proposal, the messages, the schema and the verdict, with a fake chat."""

import dataclasses
import json
from typing import cast

from uroboros import model_client
from uroboros.gse_reader import GseResult
from uroboros.brief import read_brief
from uroboros.checker import Entry, check
from uroboros.obligations import HistoryObligation, Obligation
from uroboros import review as review_module
from uroboros.review import (
    VERDICTS, abstention_messages, input_names, render_proposal, review, review_abstention, review_messages, review_schema)
from uroboros.terms import Lit, Op, Role

SOURCE = '''
class DocStore:
    def __init__(self, capacity: int = 8) -> None: ...
    def put(self, key: str, value: int) -> None: ...
    def size(self) -> int: ...
    def get(self, key: str) -> int: ...
    def remove(self, key: str) -> None: ...
'''

TEXT = "The store keeps each key. Its size never goes below zero."

_HISTORY = (
    's.put("k", 7)\n'
    "n = s.size()\n"
    's.remove("k")\n'
    'with raises(KeyError): s.get("k")\n'
    "assert s.size() == n - 1\n"
)


def _brief():
    return read_brief(TEXT, "store", SOURCE)


def _obligation(**changes) -> Obligation:
    brief = _brief()
    entry = Entry("s1", "required", "store.DocStore.get", None, "expr", "len(key) > 0", None)
    made = cast(Obligation, check(entry, brief, 1).obligation)
    return dataclasses.replace(made, **changes) if changes else made


def _history_obligation() -> HistoryObligation:
    brief = _brief()
    entry = Entry("s2", "forbidden", "store.DocStore", None, "history", _HISTORY, None)
    result = check(entry, brief, 1)
    assert result.code == "admitted", result.detail
    return cast(HistoryObligation, result.obligation)


class _Chat:
    def __init__(self, reply: model_client.Reply):
        self.reply = reply
        self.calls: list[dict] = []

    def __call__(self, messages, **kwargs):
        self.calls.append({"messages": messages, **kwargs})
        return self.reply


def _reply(code: str, text: str = "", error: str | None = None) -> model_client.Reply:
    return model_client.Reply(code=code, text=text, done_reason=None, prompt_tokens=None, reply_tokens=None,
                              request={}, error=error)


def _verdict(verdict: str, reason: str = "It says that.") -> str:
    return json.dumps({"verdict": verdict, "reason": reason})


def test_expression_proposal_renders_sign_scope_and_body():
    assert render_proposal(_obligation()) == "sign: required\nscope: store.DocStore.get\nbody: (len(key) > 0)"


def test_precondition_renders_as_an_assumption_about_the_inputs():
    brief = _brief()
    obligation = _obligation()
    assert render_proposal(obligation, input_names(brief, obligation)) == (
        "scope: store.DocStore.get\n"
        "assumes: (len(key) > 0)\n"
        "(an assumption about the inputs: the function is never called where it is false)"
    )


def test_precondition_with_an_applicability_renders_it_as_when_before_the_assumption():
    brief = _brief()
    obligation = _obligation(applicability=Op("eq", (Role("key", "str"), Lit("k"))))
    assert render_proposal(obligation, input_names(brief, obligation)).splitlines() == [
        "scope: store.DocStore.get",
        "when: (key == 'k')",
        "assumes: (len(key) > 0)",
        "(an assumption about the inputs: the function is never called where it is false)",
    ]


def test_forbidden_precondition_renders_its_claim_with_the_not():
    obligation = _obligation(sign="forbidden", body=Op("eq", (Role("key", "str"), Lit(""))))
    text = render_proposal(obligation, ("key",))
    assert text.splitlines()[1] == "assumes: (not (key == ''))"
    assert "sign:" not in text
    assert text.splitlines()[-1] == "(an assumption about the inputs: the function is never called where it is false)"


def test_ordinary_obligation_with_a_result_role_renders_as_before():
    obligation = _obligation(body=Op("eq", (Role("result", "int"), Lit(1))))
    assert render_proposal(obligation, ("key",)) == (
        "sign: required\nscope: store.DocStore.get\nbody: (result == 1)"
    )


def test_anchored_obligation_names_its_event_and_a_nontrivial_applicability_as_when():
    made = _obligation(
        scope=dataclasses.replace(_obligation().scope, event="e2"),
        applicability=Op("eq", (Role("key", "str"), Lit("k"))),
    )
    assert render_proposal(made) == (
        "sign: required\nscope: store.DocStore.get at e2\nwhen: (key == 'k')\nbody: (len(key) > 0)"
    )


def test_history_proposal_renders_python_calls_raises_asserts_and_grounding():
    text = render_proposal(_history_obligation())
    lines = text.splitlines()
    assert lines[:3] == ["sign: forbidden", "scope: store.DocStore", "history:"]
    assert "s = DocStore()" in lines
    assert "s.put(key_e1, value_e1)" in lines
    assert "with raises(KeyError):" in lines
    assert "    s.get(key_e1)" in lines
    assert "grounding:" in lines
    assert "key_e1 = 'k'" in lines and "value_e1 = 7" in lines
    assert lines[-1] == "each role stands for any value of its sort; the history is read for all such values."
    assert any(line.startswith("assert ") for line in lines)


def test_review_messages_hold_the_span_declarations_and_the_proposal_only():
    brief = _brief()
    obligation = _obligation()
    messages = review_messages(brief, brief.spans[0], obligation)
    assert [message["role"] for message in messages] == ["system", "user", "assistant", "user", "assistant", "user"]
    user = messages[-1]["content"]
    assert brief.spans[0].text in user
    assert "    def get(self, key: str) -> int: ..." in user
    assert render_proposal(obligation, input_names(brief, obligation)) in user
    assert brief.spans[1].text not in user
    system = messages[0]["content"]
    assert "The sentence is the authority." in system
    assert "Never judge whether the sentence is a good or correct requirement" in system
    assert "Read the proposal line by line." in system
    assert "Answer dissent when any line states something the sentence does not say" in system
    assert "when the sentence states something that no line covers" in system
    assert "when a line contradicts the sentence" in system
    assert "Name the line that decides the verdict in one sentence of reason." in system


def test_schema_has_the_three_verdicts_and_a_reason():
    schema = review_schema()
    assert schema["properties"]["verdict"]["enum"] == list(VERDICTS) == ["confirmed", "dissent", "abstained"]
    assert schema["properties"]["reason"]["type"] == "string"
    assert schema["required"] == ["verdict", "reason"]


def test_confirmed_dissent_and_abstained_verdicts_come_back_from_the_reviewer():
    brief = _brief()
    for verdict in VERDICTS:
        chat = _Chat(_reply("replied", _verdict(verdict, "One sentence.")))
        result = review(brief, brief.spans[0], _obligation(), num_predict=200, timeout=30.0, chat=chat)
        assert (result.source, result.code, result.reason) == ("reviewer", verdict, "One sentence.")
        call = chat.calls[0]
        assert call["think"] is False and call["format"] == review_schema()


def test_reply_incomplete_and_unavailable_are_writer_faults():
    brief = _brief()
    for code in ("reply_incomplete", "unavailable"):
        result = review(brief, brief.spans[0], _obligation(), num_predict=200, timeout=30.0,
                        chat=_Chat(_reply(code)))
        assert (result.source, result.code, result.reason) == ("writer", code, "")


def test_malformed_or_unknown_verdict_is_an_instrument_fault():
    brief = _brief()
    for text in ("{oops", json.dumps({"verdict": "maybe", "reason": "x"}), json.dumps({"verdict": "confirmed"})):
        result = review(brief, brief.spans[0], _obligation(), num_predict=200, timeout=30.0,
                        chat=_Chat(_reply("replied", text)))
        assert (result.source, result.code) == ("writer", "unavailable"), text


# GSE as a cross-check for the reviewer.

LINE = "A structural reader found a condition in this sentence; the proposal states none."


def _gse(code, *kinds):
    return GseResult(code, tuple({"kind": kind, "commitment": "committed"} for kind in kinds), "")


def _message(obligation, gse):
    return review_messages(_brief(), _brief().spans[0], obligation, gse)[-1]["content"]


def test_a_recovered_conditional_against_a_proposal_with_no_when_adds_the_line_at_the_end():
    plain = _obligation()
    assert plain.applicability == Lit(True)
    message = _message(plain, _gse("structured", "Conditional"))
    assert message.endswith(LINE)
    assert message == _message(plain, None) + "\n\n" + LINE


def test_every_other_gse_result_leaves_the_message_unchanged():
    plain = _obligation()
    unchanged = _message(plain, None)
    assert _message(plain, _gse("structured", "Comparison")) == unchanged  # not a Conditional: no evidence of no condition
    assert _message(plain, _gse("partial", "Conditional")) == unchanged
    assert _message(plain, GseResult("unread", (), "no GSE")) == unchanged
    with_when = _obligation(applicability=Op("gt", (Role("key", "str"), Lit(0))))
    assert _message(with_when, _gse("structured", "Conditional")) == _message(with_when, None)
    assert LINE not in _message(_history_obligation(), _gse("structured", "Conditional"))


def test_review_passes_gse_to_the_messages():
    seen = []

    def chat(messages, **kwargs):
        seen.append(messages[-1]["content"])
        return model_client.Reply(code="replied", text=json.dumps({"verdict": "confirmed", "reason": "r"}), done_reason="stop",
                                  prompt_tokens=None, reply_tokens=None, request={}, error=None)

    review(_brief(), _brief().spans[0], _obligation(), num_predict=10, timeout=1.0,
           gse=_gse("structured", "Conditional"), chat=chat)
    assert seen[0].endswith(LINE)


def test_one_fixed_confirming_example_pair_precedes_the_real_user_message_and_holds_nothing_of_the_run():
    brief = _brief()
    messages = review_messages(brief, brief.spans[0], _obligation())
    example_user, example_answer = messages[1], messages[2]
    assert example_user["content"] == (
        "Sentence:\narea returns width times height.\n\nDeclarations:\n```python\n"
        "def area(width: int, height: int) -> int: ...\n```\n\nProposed obligation:\n"
        "sign: required\nscope: g.area\nbody: (result == (width * height))")
    assert json.loads(example_answer["content"]) == {
        "verdict": "confirmed", "reason": "The result equals width times height, which is what the sentence says area returns."}
    assert messages[1:3] == review_messages(brief, brief.spans[1], _obligation())[1:3]


def test_a_second_pair_a_dissent_over_remaining_follows_the_area_pair_and_holds_nothing_of_the_run():
    brief = _brief()
    messages = review_messages(brief, brief.spans[0], _obligation())
    assert messages[3]["content"] == (
        "Sentence:\nremaining returns total minus used.\n\nDeclarations:\n```python\n"
        "def remaining(total: int, used: int) -> int: ...\n```\n\nProposed obligation:\n"
        "sign: required\nscope: h.remaining\nbody: (result == (used - total))")
    assert json.loads(messages[4]["content"]) == {
        "verdict": "dissent", "reason": "The sentence says total minus used; the proposal subtracts in the other order."}
    assert messages[1:5] == review_messages(brief, brief.spans[1], _obligation())[1:5]


# A reader's abstention is checked by a direct question as its own fresh call (the lead's decision, from the held-out evaluation).

def _answer(answer: str, reason: str = "One sentence.") -> str:
    return json.dumps({"answer": answer, "reason": reason})


def test_the_abstention_messages_are_the_question_then_the_sentence_and_the_declarations_with_no_example_turns():
    brief = _brief()
    messages = abstention_messages(brief, brief.spans[0])
    assert [m["role"] for m in messages] == ["system", "user"]
    assert messages[0]["content"] == review_module.ABSTENTION_SYSTEM
    assert messages[0]["content"].startswith("You read one sentence from a request for Python code. Decide one thing:")
    assert messages[1]["content"] == (
        "Sentence:\nThe store keeps each key.\n\nDeclarations:\n```python\n"
        f"{review_module.declaration_headers(brief.declarations)}\n```")
    assert not hasattr(review_module, "ABSTENTION_RULE") and not hasattr(review_module, "ABSTENTION_LINE")


def test_an_abstention_answer_yes_is_dissent_no_is_confirmed_unsure_is_abstained():
    brief = _brief()
    for answer, verdict in (("yes", "dissent"), ("no", "confirmed"), ("unsure", "abstained")):
        chat = _Chat(_reply("replied", _answer(answer)))
        result = review_abstention(brief, brief.spans[0], num_predict=200, timeout=30.0, chat=chat)
        assert (result.source, result.code, result.reason) == ("reviewer", verdict, "One sentence.")
        call = chat.calls[0]
        assert call["think"] is False and call["format"] == review_module.abstention_schema() and call["num_predict"] == 200
    assert review_module.abstention_schema()["required"] == ["answer", "reason"]


def test_an_abstention_fault_or_a_malformed_answer_is_the_writers():
    brief = _brief()
    for code in ("reply_incomplete", "unavailable"):
        fault = review_abstention(brief, brief.spans[0], num_predict=200, timeout=30.0, chat=_Chat(_reply(code)))
        assert (fault.source, fault.code, fault.reason) == ("writer", code, "")
    for text in ("{oops", _answer("maybe"), json.dumps({"answer": "no"}), _verdict("confirmed")):
        bad = review_abstention(brief, brief.spans[0], num_predict=200, timeout=30.0, chat=_Chat(_reply("replied", text)))
        assert (bad.source, bad.code) == ("writer", "unavailable"), text


# 2C unit 0f: an obligation that states a raise is shown as raises: E in place of body: (S18).

def _raise_obligation(body=None):
    from uroboros.obligations import Provenance
    from uroboros.scope import Scope, Unit
    from uroboros.values import Raised

    body = Op("eq", (Role("result", "int"), Lit(Raised("ValueError")))) if body is None else body
    return Obligation("s1.1", "required", body, Scope(Unit("function", ("m", "f"))), "proposed",
                      Provenance("brief", (0, 5)), Op("lt", (Role("age", "int"), Lit(0))))


def test_a_raise_obligation_renders_when_and_raises_with_no_body_line():
    assert render_proposal(_raise_obligation()) == "sign: required\nscope: m.f\nwhen: (age < 0)\nraises: ValueError"


def test_a_ne_raise_body_renders_as_a_body_as_before():
    from uroboros.values import Raised

    body = Op("ne", (Role("result", "int"), Lit(Raised("ValueError"))))
    assert "body: (result != raises(ValueError))" in render_proposal(_raise_obligation(body))
    assert "raises:" not in render_proposal(_raise_obligation(body))
