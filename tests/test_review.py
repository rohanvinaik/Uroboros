"""Tests for uroboros/review.py: the rendered proposal (the reviewer calls were retired in Phase 2L unit 15)."""

import dataclasses
from typing import cast

from uroboros.brief import read_brief
from uroboros.checker import Entry, check
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.review import input_names, render_proposal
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
