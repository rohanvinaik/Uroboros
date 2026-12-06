"""Tests for uroboros/confirm.py (docs/BUILD_SPEC.md, 2C unit 18): the confirmer, one fresh call per unit, with a scripted chat (no live
model call). Every row of the unit's table is a test; the quotes are checked by substring, whitespace aside, before any dissent is
acted on."""

import json

import pytest

from uroboros import codes, model_client
from uroboros.brief import Brief, read_brief
from uroboros.confirm import (
    CLASSES, INSTRUCTIONS, SOURCE, Attested, ConfirmResult, Dissent, check_quotes, confirm, confirm_messages, confirm_schema, locate)
from uroboros.restatement import Line, Restatement

BRIEF_SRC = '''
def age_group(age: int) -> str:
    return "x"
'''

PROSE = "The result is never below zero. Percent off is at most 100."
EXAMPLE = ">>> age_group(5)\n'x'\n"
BRIEF_TEXT = PROSE + "\n\nWorked:\n\n" + EXAMPLE


def _brief() -> Brief:
    return read_brief(BRIEF_TEXT, "m", BRIEF_SRC)


def _restatement(numbered: tuple[str, ...], glossary: tuple[str, ...] = ()) -> Restatement:
    """A restatement whose numbered lines are the given strings, and whose glossary lines are the given strings (no offsets)."""
    head = "Callable: m.age_group\nDeclared:\n" + "\n".join(glossary)
    text = head + "\n" if glossary else "Callable: m.age_group\n"
    lines = []
    for n, line in enumerate(numbered, 1):
        start = len(text)
        text += f"{n}. [s{n}.1] {line}\n"
        lines.append(Line(f"L{n}", (f"s{n}.1",), start, start + len(f"{n}. [s{n}.1] {line}")))
    return Restatement("m.age_group", text, tuple(lines), "0" * 64)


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


def _verdict(decision: str, kind=None, brief_quote=None, restatement_quote=None, reason="It says that.") -> str:
    return json.dumps({"decision": decision, "kind": kind, "brief_quote": brief_quote,
                       "restatement_quote": restatement_quote, "reason": reason})


def _confirm(restatement: Restatement, text: str, brief: Brief | None = None) -> ConfirmResult:
    brief = brief or _brief()
    return confirm(brief, "m.age_group", restatement, num_predict=200, timeout=30.0, chat=_Chat(_reply("replied", text)))


# locate

def test_locate_finds_the_quote_in_the_text():
    assert locate("never below zero", PROSE) == ((PROSE.index("never"), PROSE.index("never") + len("never below zero")),)


def test_locate_treats_a_newline_as_a_space_when_it_matches_words():
    assert locate("Percent off\nis at most 100.", PROSE) == ((PROSE.index("Percent"), len(PROSE)),)


def test_locate_of_an_empty_quote_is_empty():
    assert locate("", PROSE) == ()


def test_locate_returns_every_non_overlapping_match():
    text = "a b a b"
    assert locate("a b", text) == ((0, 3), (4, 7))


# the messages and the schema

def test_the_messages_hold_the_brief_the_headers_and_the_restatement_and_no_example_turn():
    brief = _brief()
    restatement = _restatement(("Percent off is at most 100.",))
    messages = confirm_messages(brief, "m.age_group", restatement)
    assert [m["role"] for m in messages] == ["system", "user"]
    assert messages[0]["content"] == INSTRUCTIONS
    user = messages[1]["content"]
    assert brief.text in user
    assert "def age_group(age: int) -> str" in user
    assert restatement.text in user
    assert user.startswith("The request, in full:\n")


def test_the_instructions_are_the_lead_draft_verbatim():
    assert INSTRUCTIONS.startswith("You are an independent confirmer for Uroboros.")
    assert INSTRUCTIONS.endswith("Return only the JSON the schema asks for.")


def test_the_schema_has_the_decision_kind_and_quotes_and_reason_all_required():
    schema = confirm_schema()
    assert set(schema["required"]) == {"decision", "kind", "brief_quote", "restatement_quote", "reason"}
    assert schema["properties"]["decision"]["enum"] == ["confirm", "dissent", "abstain"]
    assert schema["properties"]["kind"]["enum"] == [*CLASSES, None]


# the verdicts

def test_confirm_is_confirmed_with_no_attested_quotes():
    result = _confirm(_restatement(("Percent off is at most 100.",)), _verdict("confirm"))
    assert (result.source, result.code, result.attested, result.dissent) == (SOURCE, "confirmed", None, None)


def test_abstain_is_abstained():
    result = _confirm(_restatement(("Percent off is at most 100.",)), _verdict("abstain"))
    assert (result.source, result.code) == (SOURCE, "abstained")


def test_a_dissent_addition_with_a_quote_in_a_numbered_line_is_addition_and_holds_that_line():
    restatement = _restatement(("Percent off is at most 100 and never negative.",))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="never negative"))
    assert result.code == "addition"
    assert result.attested is not None
    assert result.attested is not None and result.attested.lines == (restatement.lines[0],)


def test_the_same_addition_with_a_quote_not_in_the_restatement_is_unattested():
    restatement = _restatement(("Percent off is at most 100.",))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="never negative"))
    assert result.code == "unattested"


def test_the_same_addition_with_a_quote_inside_the_glossary_is_unattested():
    restatement = _restatement(("Percent off is at most 100.",), glossary=('- "result" is the value the call returns.',))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote='"result" is the value'))
    assert result.code == "unattested"


def test_an_omission_with_a_brief_quote_in_a_prose_span_is_omission_and_names_that_span():
    result = _confirm(_restatement(("Percent off is at most 100.",)),
                      _verdict("dissent", "omission", brief_quote="never below zero"))
    assert result.code == "omission"
    assert result.attested is not None
    assert result.attested.spans == ("s1",)


def test_an_omission_with_the_brief_quote_only_in_an_example_block_names_the_example_and_no_span():
    result = _confirm(_restatement(("Percent off is at most 100.",)),
                      _verdict("dissent", "omission", brief_quote="age_group(5)"))
    assert result.code == "omission"
    assert result.attested is not None
    assert result.attested.spans == ()
    assert result.attested is not None
    assert result.attested.examples == ("x1",)


def test_a_contradiction_with_only_one_of_the_two_quotes_is_unattested():
    restatement = _restatement(("Percent off is at most 100.",))
    result = _confirm(restatement, _verdict("dissent", "contradiction", restatement_quote="at most 100",
                                            brief_quote=None))
    assert result.code == "unattested"


def test_an_addition_with_a_brief_quote_that_is_not_in_the_brief_is_unattested():
    restatement = _restatement(("Percent off is at most 100.",))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="at most 100",
                                            brief_quote="a sentence the brief does not hold"))
    assert result.code == "unattested"


def test_a_dissent_with_a_null_kind_is_unattested():
    restatement = _restatement(("Percent off is at most 100.",))
    result = _confirm(restatement, _verdict("dissent", None, restatement_quote="at most 100"))
    assert result.code == "unattested"


def test_a_quote_on_two_numbered_lines_holds_both_lines():
    restatement = _restatement(("Percent off is at most 100.", "Percent off is at most 100."))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="at most 100"))
    assert result.code == "addition"
    assert result.attested is not None
    assert result.attested.lines == restatement.lines


def test_a_quote_with_a_newline_for_a_space_is_located():
    restatement = _restatement(("Percent off is at most 100.",))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="Percent off\nis at most 100."))
    assert result.code == "addition"


def test_each_of_the_five_classes_with_the_quotes_it_needs_is_its_code():
    restatement = _restatement(("Percent off is at most 100.",))
    needs = {
        "addition": (None, "at most 100"),
        "omission": ("never below zero", None),
        "contradiction": ("never below zero", "at most 100"),
        "decided_but_open": ("never below zero", "at most 100"),
        "open_but_decided": ("never below zero", "at most 100"),
    }
    assert set(needs) == set(CLASSES)
    for kind, (brief_quote, restatement_quote) in needs.items():
        result = _confirm(restatement, _verdict("dissent", kind, brief_quote=brief_quote, restatement_quote=restatement_quote))
        assert result.code == kind, kind


def test_reply_incomplete_is_a_writer_fault():
    brief = _brief()
    result = confirm(brief, "m.age_group", _restatement(("Percent off is at most 100.",)), num_predict=200, timeout=30.0,
                     chat=_Chat(_reply("reply_incomplete")))
    assert (result.source, result.code) == ("writer", "reply_incomplete")


def test_a_reply_that_is_not_json_is_a_writer_fault_unavailable():
    result = _confirm(_restatement(("Percent off is at most 100.",)), "not json")
    assert (result.source, result.code) == ("writer", "unavailable")


def test_the_reason_is_kept_in_the_result():
    result = _confirm(_restatement(("Percent off is at most 100.",)), _verdict("confirm", reason="Nothing differs."))
    assert result.reason == "Nothing differs."


def test_every_confirmer_code_is_a_row_of_its_source():
    assert SOURCE == "confirmer"
    for code in ("confirmed", "abstained", "unattested", *CLASSES):
        assert codes.is_code(SOURCE, code)


@pytest.mark.parametrize("kind", CLASSES)
def test_check_quotes_returns_none_when_a_class_lacks_a_quote_it_needs(kind):
    brief = _brief()
    restatement = _restatement(("Percent off is at most 100.",))
    dissent = Dissent(kind, None, None, "reason")
    assert check_quotes(dissent, brief, restatement) is None


def test_attested_is_a_frozen_value_of_spans_examples_and_lines():
    brief = _brief()
    restatement = _restatement(("Percent off is at most 100.",))
    attested = check_quotes(Dissent("omission", "never below zero", None, "r"), brief, restatement)
    assert isinstance(attested, Attested)
    assert attested.lines == ()


def test_a_quote_on_every_numbered_line_is_broad_and_names_those_lines():
    restatement = _restatement(("Percent off is at most 100.", "Percent off is never negative."))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="Percent off"))
    assert result.code == "addition"
    assert result.attested is not None
    assert result.attested.broad == ("L1", "L2")


def test_a_quote_on_some_numbered_lines_is_not_broad_and_names_none():
    restatement = _restatement(("Percent off is at most 100.", "Price is never negative."))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="at most 100"))
    assert result.code == "addition"
    assert result.attested is not None
    assert result.attested.broad == ()


def test_a_quote_on_the_only_numbered_line_of_a_one_line_restatement_is_never_broad():
    restatement = _restatement(("Percent off is at most 100.",))
    result = _confirm(restatement, _verdict("dissent", "addition", restatement_quote="at most 100"))
    assert result.code == "addition"
    assert result.attested is not None
    assert result.attested.lines == (restatement.lines[0],)
    assert result.attested.broad == ()


def test_a_dissent_with_no_restatement_quote_names_no_broad_line():
    result = _confirm(_restatement(("Percent off is at most 100.",)),
                      _verdict("dissent", "omission", brief_quote="never below zero"))
    assert result.code == "omission"
    assert result.attested is not None
    assert result.attested.broad == ()
