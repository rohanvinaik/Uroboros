"""Tests for uroboros/proposal_history.py: straight-line histories, their refusals, and assert extraction."""

from typing import cast

import pytest

from uroboros import codes
from uroboros.brief import read_declarations
from uroboros.histories import Call, Expect, History
from uroboros.proposal_history import parse_history
from uroboros.terms import Lit, Op, Role

STORE_SOURCE = '''
class DocStore:
    def __init__(self, capacity: int = 8):
        self.capacity = capacity

    def put(self, key: str, value: int) -> None:
        pass

    def size(self) -> int:
        return 0

    def remove(self, key: str) -> None:
        pass

    def get(self, key: str) -> int:
        return 0

def total(xs: list) -> float:
    return 0.0
'''

DECL = read_declarations("store", STORE_SOURCE)

# The approved example, with the constructor that binds s (a method call needs a receiver bound by a constructor).
EXAMPLE = """s = DocStore()
s.put("k", 1); n = s.size(); s.remove("k")
with raises(KeyError): s.get("k")
assert s.size() == n - 1
"""


def _parse(text: str):
    code, history, detail = parse_history(text, DECL)
    if code == "admitted":
        assert isinstance(history, History)
        assert detail == ""
    else:
        assert history is None
        assert detail != ""
    assert code in codes.codes_of("checker")
    return code, cast(History, history), detail


def test_approved_example_becomes_events_and_expectations():
    code, history, _ = _parse(EXAMPLE)
    assert code == "admitted"
    assert history == History(
        calls=(
            Call("e1", None, "DocStore", (), (), "s"),
            Call("e2", "s", "put", (Lit("k"), Lit(1))),
            Call("e3", "s", "size", (), (), "n"),
            Call("e4", "s", "remove", (Lit("k"),)),
            Call("e5", "s", "get", (Lit("k"),)),
            Call("e6", "s", "size", (), (), "_r1"),
        ),
        expects=(
            Expect("e5", "raise", exception="KeyError"),
            Expect("e6", "assert", term=Op("eq", (Role("_r1", "int"), Op("sub", (Role("n", "int"), Lit(1)))))),
        ),
    )


def test_semicolon_statements_are_separate_events():
    code, history, _ = _parse('s = DocStore(); s.put("a", 1); s.put("b", 2)')
    assert code == "admitted"
    assert [call.event for call in history.calls] == ["e1", "e2", "e3"]


def test_constructor_keyword_must_name_a_declared_parameter():
    code, history, _ = _parse("s = DocStore(capacity=3)")
    assert code == "admitted"
    assert history.calls[0].kwargs == (("capacity", Lit(3)),)
    assert _parse("s = DocStore(size=3)")[0] == "undeclared_call"


def test_top_level_function_is_a_call_with_a_result():
    code, history, _ = _parse("t = total([1, 2])")
    assert code == "admitted"
    assert history.calls == (Call("e1", None, "total", (Lit([1, 2]),), (), "t"),)


def test_loop_is_unsupported_form():
    code, history, detail = _parse('s = DocStore()\nfor k in ["a"]:\n    s.put(k, 1)\n')
    assert code == "unsupported_form"
    assert history is None
    assert "For" in detail


def test_undeclared_method_is_undeclared_call():
    code, _, detail = _parse('s = DocStore()\ns.clear()')
    assert code == "undeclared_call"
    assert "s.clear" in detail


def test_undeclared_function_is_undeclared_call():
    code, _, detail = _parse("y = frobnicate(1)")
    assert code == "undeclared_call"
    assert detail == "frobnicate"


def test_method_on_a_role_not_bound_by_a_constructor_is_undeclared():
    code, _, detail = _parse("t = total([1])\nt.put('a', 1)")
    assert code == "undeclared_call"
    assert detail == "t.put"


def test_call_inside_assert_is_extracted_as_its_own_event():
    code, history, _ = _parse("s = DocStore()\nassert s.size() == 0")
    assert code == "admitted"
    assert history.calls == (
        Call("e1", None, "DocStore", (), (), "s"),
        Call("e2", "s", "size", (), (), "_r1"),
    )
    assert history.expects == (
        Expect("e2", "assert", term=Op("eq", (Role("_r1", "int"), Lit(0)))),
    )


def test_nested_calls_in_an_assert_are_extracted_arguments_first():
    code, history, _ = _parse('s = DocStore()\nassert s.get("k") == s.get(s.get("j"))')
    assert code == "admitted"
    assert [call.event for call in history.calls] == ["e1", "e2", "e3", "e4"]
    assert history.calls[1] == Call("e2", "s", "get", (Lit("k"),), (), "_r1")
    assert history.calls[2] == Call("e3", "s", "get", (Lit("j"),), (), "_r2")
    assert history.calls[3] == Call("e4", "s", "get", (Role("_r2", "int"),), (), "_r3")
    assert history.expects == (
        Expect("e4", "assert", term=Op("eq", (Role("_r1", "int"), Role("_r3", "int")))),
    )


def test_assert_before_any_call_is_unsupported_form():
    code, _, detail = _parse("assert 1 == 1")
    assert code == "unsupported_form"
    assert "before any call" in detail


def test_undeclared_name_in_an_assert_is_undeclared_call():
    code, _, detail = _parse("s = DocStore()\nassert s.size() == m")
    assert code == "undeclared_call"
    assert detail == "m"


def test_argument_over_an_unbound_role_is_undeclared_call():
    code, _, detail = _parse("s = DocStore()\ns.put(k, 1)")
    assert code == "undeclared_call"
    assert detail == "k"


def test_expression_refusal_passes_through_unchanged():
    code, _, detail = _parse("s = DocStore()\ns.put(s.size() + 1, 1)")
    assert code == "undeclared_call"
    assert detail == "s.size"
    code, _, detail = _parse("s = DocStore()\ns.put(1 ** 2, 1)")
    assert code == "unsupported_form"
    assert "Pow" in detail


def test_history_value_error_is_unsupported_form_with_its_message():
    code, _, detail = _parse("s = DocStore()\nn = s.size()\nn = s.size()")
    assert code == "unsupported_form"
    assert "duplicate result role" in detail


def test_raises_body_must_be_one_call_statement():
    code, _, detail = _parse('s = DocStore()\nwith raises(KeyError):\n    x = 1\n')
    assert code == "unsupported_form"
    assert "Assign" in detail


def test_with_other_than_raises_is_unsupported_form():
    code, _, detail = _parse('s = DocStore()\nwith open("f"):\n    s.size()\n')
    assert code == "unsupported_form"
    assert "raises" in detail


def test_raises_with_two_statements_is_unsupported_form():
    code, _, _ = _parse('s = DocStore()\nwith raises(KeyError):\n    s.get("a")\n    s.get("b")\n')
    assert code == "unsupported_form"


def test_assert_with_message_is_unsupported_form():
    code, _, _ = _parse('s = DocStore()\nassert s.size() == 0, "msg"')
    assert code == "unsupported_form"


def test_starred_argument_is_unsupported_form():
    code, _, detail = _parse('s = DocStore()\ns.put(*["a"], 1)')
    assert code == "unsupported_form"
    assert "starred" in detail


def test_syntax_error_is_syntax():
    code, history, detail = _parse("s = DocStore(")
    assert code == "syntax"
    assert history is None
    assert detail != ""


def test_bare_call_has_no_expectation():
    code, history, _ = _parse('s = DocStore()\ns.put("a", 1)')
    assert code == "admitted"
    assert history.expects == ()


@pytest.mark.parametrize("text", ["y = frobnicate(1)", "s.size()"])
def test_refusal_codes_are_checker_codes(text):
    code, _, _ = _parse(text)
    assert code in codes.codes_of("checker")


BARE_EXAMPLE = """s.put("k", 1); n = s.size(); s.remove("k")
with raises(KeyError): s.get("k")
assert s.size() == n - 1
"""


def test_bare_approved_example_opens_with_an_implicit_instance():
    code, history, _ = _parse(BARE_EXAMPLE)
    assert code == "admitted"
    assert history == History(
        calls=(
            Call("e0", None, "DocStore", (), (), "s"),
            Call("e1", "s", "put", (Lit("k"), Lit(1))),
            Call("e2", "s", "size", (), (), "n"),
            Call("e3", "s", "remove", (Lit("k"),)),
            Call("e4", "s", "get", (Lit("k"),)),
            Call("e5", "s", "size", (), (), "_r1"),
        ),
        expects=(
            Expect("e4", "raise", exception="KeyError"),
            Expect("e5", "assert", term=Op("eq", (Role("_r1", "int"), Op("sub", (Role("n", "int"), Lit(1)))))),
        ),
    )


def test_implicit_instance_needs_exactly_one_declaring_class():
    decl = read_declarations("store", STORE_SOURCE + "\nclass Other:\n    def size(self) -> int:\n        return 1\n")
    code, _, detail = parse_history("s.size()", decl)
    assert code == "undeclared_call"
    assert detail == "s"


def test_implicit_instance_needs_a_constructor_with_no_required_parameter():
    decl = read_declarations("store", STORE_SOURCE + "\nclass Needs:\n    def __init__(self, n: int):\n"
                                                   "        pass\n    def size(self) -> int:\n        return 1\n")
    code, _, detail = parse_history("s.size()", decl)
    assert code == "undeclared_call"
    assert detail == "s"


def test_only_the_first_unbound_receiver_is_implicit():
    code, _, detail = _parse("s.put('a', 1)\nq.put('b', 2)")
    assert code == "undeclared_call"
    assert detail == "q"


def test_unbound_receiver_with_a_non_method_name_is_undeclared():
    code, _, detail = _parse("s.frobnicate()")
    assert code == "undeclared_call"
    assert detail == "s"


def test_module_qualified_constructor_is_the_same_callee_as_the_bare_name():
    bare = _parse("s = DocStore()\ns.size()")
    qualified = _parse("s = store.DocStore()\ns.size()")
    assert qualified[0] == "admitted"
    assert qualified[1] == bare[1]


def test_module_qualified_function_is_the_same_callee_as_the_bare_name():
    bare = _parse("y = total([1])")
    qualified = _parse("y = store.total([1])")
    assert qualified[0] == "admitted"
    assert qualified[1] == bare[1]


def test_module_qualified_method_on_the_class_stays_undeclared_call():
    code, _, detail = _parse("s = store.DocStore.size()")
    assert code == "undeclared_call"
    assert "store.DocStore.size" in detail


def test_module_qualified_undeclared_name_is_undeclared_call():
    code, _, detail = _parse("y = store.frobnicate(1)")
    assert code == "undeclared_call"
