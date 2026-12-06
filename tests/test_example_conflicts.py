"""Tests for uroboros/example_conflicts.py: two compiled examples that make the same calls and expect different results
contradict the brief (docs/BUILD_SPEC.md, 2C unit 4)."""

from uroboros.brief import read_brief
from uroboros.example_compiler import Compiled, compile_all
from uroboros.example_conflicts import Conflict, conflicts
from uroboros.histories import Call, Expect, History
from uroboros.terms import Lit, Op, Role

PRICE_MODULE = "discount_price"
PRICE_SOURCE = '''
def price_after(price: int, percent_off: int, coupon: int) -> int:
    return 0
'''

STACK_MODULE = "min_stack"
STACK_SOURCE = '''
class MinStack:
    def __init__(self):
        pass

    def push(self, x: int) -> None:
        pass

    def pop(self) -> int:
        return 0

    def size(self) -> int:
        return 0
'''


def _conflicts(text, module=PRICE_MODULE, source=PRICE_SOURCE):
    brief = read_brief(text, module, source)
    return conflicts(compile_all(brief), brief)


def test_the_same_calls_expecting_different_values_are_one_conflict():
    found = _conflicts(">>> price_after(1, 2, 3)\n4\n\n>>> price_after(1, 2, 3)\n5")
    assert found == (Conflict("x1", "x2", "e1", "x1 (line 1) and x2 (line 4) make the same calls and expect 4 and 5"),)


def test_the_same_calls_with_equal_expected_values_are_no_conflict():
    assert _conflicts(">>> price_after(1, 2, 3)\n4\n\n>>> price_after(1, 2, 3)\n4") == ()


def test_different_calls_before_the_same_result_are_no_conflict():
    text = ">>> s.push(1)\n>>> s.size()\n1\n\n>>> s.push(1)\n>>> s.push(2)\n>>> s.size()\n2"
    assert _conflicts(text, STACK_MODULE, STACK_SOURCE) == ()


def test_an_expectation_on_an_earlier_prefix_is_no_conflict_with_a_later_one():
    text = ">>> s.size()\n0\n\n>>> s.push(1)\n>>> s.size()\n1"
    assert _conflicts(text, STACK_MODULE, STACK_SOURCE) == ()


def test_a_raise_and_a_value_after_the_same_calls_are_one_conflict():
    text = ">>> s.pop()\nTraceback (most recent call last):\nIndexError\n\n>>> s.pop()\n3"
    found = _conflicts(text, STACK_MODULE, STACK_SOURCE)
    assert len(found) == 1
    assert found[0].first == "x1" and found[0].second == "x2"
    assert found[0].detail == "x1 (line 1) and x2 (line 5) make the same calls and expect raise IndexError and 3"


def test_a_value_is_compared_exact_typed_so_one_is_not_true():
    # A brief whose two examples expect 1 and True of the same call. The parser refuses an int compared with a bool, so the
    # two compiled records are built directly: the question here is only what values.same says.
    call = Call("e1", None, "price_after", (Lit(1), Lit(2), Lit(3)), (), "_r1")
    one = Compiled("x1", "compiled", None, History((call,), (Expect("e1", "assert", Op("eq", (Role("_r1", "int"), Lit(1)))),)), "", 0)
    truth = Compiled("x2", "compiled", None, History((call,), (Expect("e1", "assert", Op("eq", (Role("_r1", "int"), Lit(True)))),)), "", 0)
    brief = read_brief(">>> price_after(1, 2, 3)\n1\n\n>>> price_after(1, 2, 3)\nTrue", PRICE_MODULE, PRICE_SOURCE)
    assert len(conflicts((one, truth), brief)) == 1


def test_a_refused_block_is_skipped():
    text = ">>> price_after(1, 2, 3)\n4\n\n>>> price_after(1, 2, 3)\n5\n\n>>> price_after(1, 2, \"3\")\n6"
    found = _conflicts(text)
    assert [(c.first, c.second) for c in found] == [("x1", "x2")]


def test_conflicts_are_returned_in_the_order_of_the_blocks():
    text = (">>> price_after(1, 2, 3)\n4\n\n>>> price_after(1, 2, 3)\n5\n\n>>> price_after(1, 2, 3)\n6")
    found = _conflicts(text)
    assert [(c.first, c.second) for c in found] == [("x1", "x2"), ("x1", "x3"), ("x2", "x3")]


def test_a_raise_is_equal_only_to_a_raise_of_the_same_class():
    call = Call("e1", None, "price_after", (Lit(1), Lit(2), Lit(3)), (), None)
    raising = Compiled("x1", "compiled", None, History((call,), (Expect("e1", "raise", exception="ValueError"),)), "", 0)
    same = Compiled("x2", "compiled", None, History((call,), (Expect("e1", "raise", exception="ValueError"),)), "", 0)
    other = Compiled("x3", "compiled", None, History((call,), (Expect("e1", "raise", exception="KeyError"),)), "", 0)
    brief = read_brief(">>> price_after(1, 2, 3)\nTraceback (most recent call last):\nValueError\n\n"
                       ">>> price_after(1, 2, 3)\nTraceback (most recent call last):\nValueError\n\n"
                       ">>> price_after(1, 2, 3)\nTraceback (most recent call last):\nKeyError", PRICE_MODULE, PRICE_SOURCE)
    assert conflicts((raising, same), brief) == ()
    assert len(conflicts((raising, other), brief)) == 1


def test_an_expected_none_is_a_claim_like_any_other_value():
    call = Call("e1", None, "price_after", (Lit(1), Lit(2), Lit(3)), (), "_r1")
    stated = Compiled("x1", "compiled", None, History((call,), (Expect("e1", "assert", Op("eq", (Role("_r1", "int"), Lit(None)))),)), "", 0)
    other = Compiled("x2", "compiled", None, History((call,), (Expect("e1", "assert", Op("eq", (Role("_r1", "int"), Lit(4)))),)), "", 0)
    brief = read_brief(">>> price_after(1, 2, 3)\nNone\n\n>>> price_after(1, 2, 3)\n4", PRICE_MODULE, PRICE_SOURCE)
    assert len(conflicts((stated, other), brief)) == 1
