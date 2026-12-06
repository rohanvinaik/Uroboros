"""Tests for uroboros/clauses.py (docs/BUILD_SPEC.md, 2C unit 16): the 4B's plain-English clauses for a span the deterministic reader
refused, each clause citing the span's words, with a scripted chat (no live model call) and the fixture lexicon."""

import json

import pytest

from gse_code_fixtures import fixture_lexicon
from uroboros import codes, model_client, terms, values
from uroboros.brief import Span, read_brief
from uroboros.clauses import (
    SOURCE, ClausesResult, Restated, clauses_messages, clauses_schema, propose, read_clauses)
from uroboros.gse_code import Reading

BRIEF_AGE = '''
def age_group(age: int) -> str:
    return "x"
'''

BRIEF_TWO = '''
def age_group(age: int) -> str:
    return "child"

def cap(limit: int) -> str:
    return "x"
'''

RAISE = "It raises ValueError when age is negative."
UNREAD = "If age is under 13 and limit is over 5, the result is 'child'."
SENTENCE = "If age is under 13, the result is 'child'."


def _span(text: str, id_: str = "s2") -> Span:
    return Span(id_, 0, len(text), text)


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


def _clauses(*pairs, abstain: bool = False) -> str:
    return json.dumps({"clauses": [{"source": s, "text": t} for s, t in pairs], "abstain": abstain})


def _run(text: str, reply: model_client.Reply, brief_source: str = BRIEF_AGE) -> ClausesResult:
    brief = read_brief(text, "m", brief_source)
    return propose(brief, _span(text), num_predict=200, timeout=30.0, chat=_Chat(reply))


# The rows of unit 16's table, in order.

def test_two_clauses_each_citing_the_span_are_proposed():
    span_text = f"{SENTENCE} {RAISE}"
    result = _run(span_text, _reply("replied", _clauses((SENTENCE, SENTENCE), (RAISE, RAISE))), BRIEF_TWO)
    assert (result.source, result.code) == (SOURCE, "proposed")
    assert [c.source for c in result.clauses] == [SENTENCE, RAISE]
    assert [c.text for c in result.clauses] == [SENTENCE, RAISE]


def test_a_clause_whose_source_is_not_in_the_span_is_unattested_and_no_clause_is_read():
    chat = _Chat(_reply("replied", _clauses((SENTENCE, SENTENCE), ("never said", "Something."))))
    brief = read_brief(SENTENCE, "m", BRIEF_AGE)
    result = propose(brief, _span(SENTENCE), num_predict=200, timeout=30.0, chat=chat)
    assert (result.source, result.code) == (SOURCE, "unattested")
    assert len(result.clauses) == 2  # kept for the record


def test_abstain_true_with_no_clauses_is_abstained():
    result = _run(SENTENCE, _reply("replied", _clauses(abstain=True)))
    assert (result.source, result.code) == (SOURCE, "abstained")
    assert result.clauses == ()


def test_reply_incomplete_is_a_writer_fault_with_its_code():
    result = _run(SENTENCE, _reply("reply_incomplete"))
    assert (result.source, result.code) == ("writer", "reply_incomplete")


def test_a_reply_that_is_not_json_is_a_writer_fault_unavailable():
    result = _run(SENTENCE, _reply("replied", "not json"))
    assert (result.source, result.code) == ("writer", "unavailable")


def test_a_reply_of_the_wrong_shape_is_a_writer_fault_unavailable():
    result = _run(SENTENCE, _reply("replied", json.dumps({"clauses": "no", "abstain": False})))
    assert (result.source, result.code) == ("writer", "unavailable")


def test_previous_adds_the_header_and_its_lines_to_the_user_message():
    brief = read_brief(SENTENCE, "m", BRIEF_AGE)
    messages = clauses_messages(brief, _span(SENTENCE), previous=("first try", "second try"))
    user = messages[-1]["content"]
    assert user.endswith("Your last restatement for this sentence was not accepted:\nfirst try\nsecond try")


def test_without_previous_the_user_message_has_no_header():
    brief = read_brief(SENTENCE, "m", BRIEF_AGE)
    user = clauses_messages(brief, _span(SENTENCE))[-1]["content"]
    assert "was not accepted" not in user


def test_the_messages_hold_the_span_the_headers_and_no_other_brief_text_and_no_example_turn():
    text = f"{SENTENCE} {RAISE}"
    brief = read_brief(f"Intro words only here. {text}", "m", BRIEF_TWO)
    messages = clauses_messages(brief, _span(SENTENCE))
    assert [m["role"] for m in messages] == ["system", "user"]
    user = messages[-1]["content"]
    assert SENTENCE in user and "def age_group(age: int) -> str" in user
    assert "Intro words only here" not in user and RAISE not in user


def test_the_system_message_is_the_lead_draft_verbatim():
    brief = read_brief(SENTENCE, "m", BRIEF_AGE)
    system = clauses_messages(brief, _span(SENTENCE))[0]["content"]
    assert system.startswith("You restate one sentence of a request for Python code as short plain-English clauses.")
    assert system.endswith("Return only the JSON the schema asks for.")


def test_the_schema_requires_clauses_with_source_and_text_and_abstain():
    schema = clauses_schema()
    assert set(schema["required"]) == {"clauses", "abstain"}
    item = schema["properties"]["clauses"]["items"]
    assert set(item["required"]) == {"source", "text"}


def test_two_clauses_where_the_second_is_refused_by_the_reader_read_refused_with_no_obligation():
    span = _span(f"{SENTENCE} {UNREAD}")
    result = ClausesResult(SOURCE, "proposed", (Restated(SENTENCE, SENTENCE), Restated(UNREAD, UNREAD)), None)
    brief = read_brief(span.text, "m", BRIEF_TWO)
    reading = read_clauses(result, brief, span, fixture_lexicon())
    assert reading.code == "refused"
    assert reading.obligations == ()


def test_a_raise_clause_reads_to_one_obligation_with_applicability_and_body():
    span = _span(RAISE, "s1")
    result = ClausesResult(SOURCE, "proposed", (Restated(RAISE, RAISE),), None)
    brief = read_brief(RAISE, "m", BRIEF_AGE)
    reading = read_clauses(result, brief, span, fixture_lexicon())
    assert reading.code == "read"
    assert len(reading.obligations) == 1
    ob = reading.obligations[0]
    assert ob.applicability == terms.Op("lt", (terms.Role("age", "int"), terms.Lit(0)))
    assert ob.body == terms.Op("eq", (terms.Role("result", "str"), terms.Lit(values.Raised("ValueError"))))


def test_obligations_from_two_clauses_are_numbered_in_order_with_the_whole_span_as_provenance():
    span = _span(f"{SENTENCE} {RAISE}", "s2")
    result = ClausesResult(SOURCE, "proposed", (Restated(SENTENCE, SENTENCE), Restated(RAISE, RAISE)), None)
    brief = read_brief(span.text, "m", BRIEF_TWO)
    reading = read_clauses(result, brief, span, fixture_lexicon())
    assert reading.code == "read"
    assert [ob.id for ob in reading.obligations] == ["s2.1", "s2.2"]
    assert all(ob.provenance.span == (span.start, span.end) for ob in reading.obligations)


def test_read_clauses_refuses_a_span_with_no_callable_to_read_it_for():
    span = _span("Keep a key.", "s1")
    result = ClausesResult(SOURCE, "proposed", (Restated("Keep a key.", "Keep a key."),), None)
    brief = read_brief(span.text, "m", "")
    with pytest.raises(ValueError, match="no callable"):
        read_clauses(result, brief, span, fixture_lexicon())


def test_read_clauses_of_a_result_that_is_not_proposed_is_the_callers_fault():
    span = _span(SENTENCE, "s1")
    result = ClausesResult(SOURCE, "abstained", (), None)
    brief = read_brief(SENTENCE, "m", BRIEF_AGE)
    with pytest.raises(ValueError):
        read_clauses(result, brief, span, fixture_lexicon())


def test_the_source_is_clauses_and_each_code_is_a_row_of_it():
    assert SOURCE == "clauses"
    for code in ("proposed", "abstained", "unattested"):
        assert codes.is_code(SOURCE, code)


def test_a_clause_refused_by_the_reader_is_the_span_refused_not_read_in_part():
    span = _span(f"{RAISE} {UNREAD}", "s1")
    result = ClausesResult(SOURCE, "proposed", (Restated(RAISE, RAISE), Restated(UNREAD, UNREAD)), None)
    brief = read_brief(span.text, "m", BRIEF_TWO)
    reading: Reading = read_clauses(result, brief, span, fixture_lexicon())
    assert reading.code == "refused"
    assert reading.obligations == ()
