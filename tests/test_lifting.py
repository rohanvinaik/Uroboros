"""Tests for uroboros/lifting.py: literals lifted to roles, co-reference, expectation literals and refusals."""

from uroboros import codes
from uroboros.brief import read_declarations
from uroboros.histories import Call, Expect, History
from uroboros.lifting import lift
from uroboros.proposal_history import parse_history
from uroboros.terms import Lit, Op, Role

SOURCE = '''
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

class Box:
    def put(self, item: Thing, weight: float) -> None:
        pass

    def tag(self, label, other: int) -> None:
        pass

    def fill(self, items: list, n: int) -> int:
        return 0

def pair(a: int, b: float) -> int:
    return 0

def ident(x: int) -> int:
    return x
'''

DECL = read_declarations("store", SOURCE)

# The approved example: s is an implicit DocStore() (event e0), so the explicit events start at e1.
EXAMPLE = """s.put("k", 1); n = s.size(); s.remove("k")
with raises(KeyError): s.get("k")
assert s.size() == n - 1
"""


def _history(text):
    code, history, detail = parse_history(text, DECL)
    assert code == "admitted", detail
    return history


def test_the_approved_example_lifts_its_literals():
    lifted = lift(_history(EXAMPLE), DECL)
    assert lifted.code == "admitted" and lifted.detail == ""
    assert lifted.params == (("key_e1", "str"), ("value_e1", "int"))
    assert lifted.grounding == (("key_e1", "k"), ("value_e1", 1))
    assert codes.is_code("checker", lifted.code)
    calls = {call.event: call for call in lifted.history.calls}
    assert calls["e0"].args == ()
    assert calls["e1"].args == (Role("key_e1", "str"), Role("value_e1", "int"))


def test_an_equal_literal_is_the_same_role_at_a_later_call():
    lifted = lift(_history(EXAMPLE), DECL)
    calls = {call.name: call for call in lifted.history.calls}
    assert calls["remove"].args == (Role("key_e1", "str"),)
    assert calls["get"].args == (Role("key_e1", "str"),)
    assert [name for name, _sort in lifted.params].count("key_e1") == 1


def test_an_expectation_literal_equal_to_a_lifted_literal_becomes_its_role():
    # By rule 3 the 1 in `n - 1` is replaced by value_e1, because 1 is the lifted literal of value_e1. The 1 there
    # is a count, not the stored value: reported to the lead as a question.
    lifted = lift(_history(EXAMPLE), DECL)
    (assertion,) = [expect for expect in lifted.history.expects if expect.kind == "assert"]
    assert assertion.term == Op("eq", (Role("_r1", "int"), Op("sub", (Role("n", "int"), Role("value_e1", "int")))))


def test_an_expectation_literal_with_no_lifted_match_stays_a_constant():
    text = 's = DocStore()\ns.put("k", 5)\nassert s.size() == 0\n'
    lifted = lift(_history(text), DECL)
    (assertion,) = lifted.history.expects
    assert assertion.term == Op("eq", (Role("_r1", "int"), Lit(0)))


def test_order_and_events_are_unchanged():
    history = _history(EXAMPLE)
    lifted = lift(history, DECL)
    assert [(call.event, call.name) for call in lifted.history.calls] == [(call.event, call.name) for call in history.calls]
    assert [(e.event, e.kind) for e in lifted.history.expects] == [(e.event, e.kind) for e in history.expects]


def test_an_unannotated_parameter_is_unlifted():
    history = History((Call("e0", None, "Box", (), (), "b"), Call("e1", "b", "tag", (Lit("x"), Lit(1)))))
    lifted = lift(history, DECL)
    assert lifted.code == "unlifted" and lifted.history is None
    assert "e1" in lifted.detail and "tag" in lifted.detail and "label" in lifted.detail


def test_a_str_for_an_int_parameter_is_a_type_mismatch():
    lifted = lift(History((Call("e1", None, "ident", (Lit("x"),), (), "r"),)), DECL)
    assert lifted.code == "type_mismatch" and lifted.history is None
    assert "x" in lifted.detail and "str" in lifted.detail and "int" in lifted.detail
    assert codes.is_code("checker", lifted.code)


def test_a_bool_is_never_an_int_and_an_int_is_a_float():
    assert lift(History((Call("e1", None, "ident", (Lit(True),), (), "r"),)), DECL).code == "type_mismatch"
    lifted = lift(History((Call("e1", None, "pair", (Lit(1), Lit(2)), (), "r"),)), DECL)
    assert lifted.code == "admitted"
    assert lifted.params == (("a_e1", "int"), ("b_e1", "float"))


def test_a_nominal_sort_accepts_any_literal():
    history = History((Call("e0", None, "Box", (), (), "b"), Call("e1", "b", "put", (Lit("gear"), Lit(2.5)))))
    lifted = lift(history, DECL)
    assert lifted.code == "admitted"
    assert lifted.params == (("item_e1", "Thing"), ("weight_e1", "float"))


def test_a_container_literal_is_one_role_and_its_elements_are_not_lifted():
    history = History((Call("e0", None, "Box", (), (), "b"),
                       Call("e1", "b", "fill", (Lit([1, 2, 3]), Lit(1)), (), "r")), ())
    lifted = lift(history, DECL)
    assert lifted.code == "admitted"
    assert lifted.params == (("items_e1", "list"), ("n_e1", "int"))
    assert lifted.grounding == (("items_e1", [1, 2, 3]), ("n_e1", 1))


def test_a_keyword_argument_fills_its_declared_parameter():
    history = History((Call("e1", None, "pair", (Lit(1),), (("b", Lit(2.0)),), "r"),))
    lifted = lift(history, DECL)
    assert lifted.code == "admitted"
    assert lifted.params == (("a_e1", "int"), ("b_e1", "float"))
    assert lifted.history.calls[0].kwargs == (("b", Role("b_e1", "float")),)


def test_equal_literals_of_different_role_sorts_are_different_roles():
    history = History((Call("e1", None, "pair", (Lit(1), Lit(1)), (), "r"),))
    lifted = lift(history, DECL)
    assert lifted.params == (("a_e1", "int"), ("b_e1", "float"))


def test_an_expectation_literal_matching_two_roles_is_ambiguous():
    history = History((Call("e1", None, "pair", (Lit(1), Lit(1)), (), "r"),),
                      (Expect("e1", "assert", term=Op("eq", (Role("r", "int"), Lit(1)))),))
    lifted = lift(history, DECL)
    assert lifted.code == "unlifted"
    assert "a_e1" in lifted.detail and "b_e1" in lifted.detail


def test_an_undeclared_call_or_too_many_arguments_is_unlifted():
    assert lift(History((Call("e1", None, "nothing"),)), DECL).code == "unlifted"
    assert lift(History((Call("e1", None, "ident", (Lit(1), Lit(2)), (), "r"),)), DECL).code == "unlifted"
