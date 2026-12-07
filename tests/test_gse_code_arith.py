"""Tests for uroboros/gse_code_arith.py (docs/BUILD_SPEC.md, 2R unit 6): an operand of an outcome or of a comparison is one arithmetic operation over
parameters and number literals. The rows of the unit's table are tests of the tree, on `fixture_lexicon_second()` (the terms need unit 7: the rows
through `gse_code.read` that give a term are asserted there). Frames: `pay`: `def pay(hours: int, rate: int) -> int`; `grade`: `def grade(mark: int) -> str`."""

import pytest

from gse_code_fixtures import fixture_lexicon_second
from uroboros.gse_code import read
from uroboros.gse_code_arith import operand
from uroboros.gse_code_parse import Atom, Op, Reader, Unread, parse_condition, parse_outcome
from uroboros.gse_code_tokens import Frame, tokenize

PAY = Frame(("m", "pay"), "function", (("hours", "int"), ("rate", "int"), ("result", "int")), ("hours", "rate"), ("pay",), "result")
GRADE = Frame(("m", "grade"), "function", (("mark", "int"), ("result", "str")), ("mark",), ("grade",), "result")


def _atom(atom) -> tuple:
    assert isinstance(atom, Atom)
    return ({"INPUT": "role"}.get(atom.token.kind, "lit"), atom.token.value)


def _shape(node) -> tuple:
    """An atom's (kind, value), or (label, operand shapes) of an Op, with the sign kept for a comparison."""
    if isinstance(node, Op):
        return (node.label, tuple(_shape(x) for x in node.operands))
    return _atom(node)


def _outcome(text: str, frame: Frame = PAY):
    tokens = tokenize(text, frame)
    tree, after = parse_outcome(tokens, 0, fixture_lexicon_second(), frame)
    return tree, after, tokens


def _condition(text: str, frame: Frame = PAY):
    tokens = tokenize(text, frame)
    tree, after = parse_condition(tokens, 0, fixture_lexicon_second(), frame)
    return tree, after, tokens


def _value(text: str, frame: Frame = PAY):
    """The operand of `The result is <text>`: the one operand of the RETURN."""
    tree, _, _ = _outcome(f"The result is {text}", frame)
    assert isinstance(tree, Op), tree
    (value,) = tree.operands
    return value


HOURS, RATE = ("role", "hours"), ("role", "rate")


@pytest.mark.parametrize("text, shape", [
    ("hours times rate", ("MUL", (HOURS, RATE))),
    ("hours multiplied by rate", ("MUL", (HOURS, RATE))),
    ("hours plus 1", ("ADD", (HOURS, ("lit", 1)))),
    ("hours plus one", ("ADD", (HOURS, ("lit", 1)))),
    ("hours minus rate", ("SUB", (HOURS, RATE))),
    ("hours divided by 2", ("DIV", (HOURS, ("lit", 2)))),
    ("hours divided by 2 rounded down", ("ROUND_DOWN", (("DIV", (HOURS, ("lit", 2))),))),
    ("the integer part of hours divided by 2", ("INT_PART", (("DIV", (HOURS, ("lit", 2))),))),
    ("the hours plus the rate", ("ADD", (HOURS, RATE))),
])
def test_an_outcome_value_is_one_arithmetic_operation(text, shape):
    assert _shape(_value(text)) == shape


def test_a_plain_atom_is_still_an_atom():
    assert _shape(_value("hours")) == HOURS
    assert _shape(_value("5")) == ("lit", 5)


def test_the_return_op_keeps_its_span_over_the_whole_expression():
    tree, after, tokens = _outcome("The result is hours plus 1")
    assert isinstance(tree, Op) and after == len(tokens)
    assert tree.operands[0].span == (len("The result is "), len("The result is hours plus 1"))


def test_a_comparison_bound_may_be_an_arithmetic_operation():
    tree, _, _ = _outcome("The result is at least hours minus rate")
    assert isinstance(tree, Op) and tree.label == "COMPARE"
    assert _shape(tree.operands[1]) == ("SUB", (HOURS, RATE))


def test_a_condition_bound_may_be_an_arithmetic_operation_and_is_never_decided_empty():
    tree, _, _ = _condition("hours is over rate minus 1")
    assert isinstance(tree, Op) and _shape(tree.operands[1]) == ("SUB", (RATE, ("lit", 1)))
    tree, _, _ = _condition("hours is over rate minus 1 and under 0")
    assert isinstance(tree, Op) and tree.label == "AND"


@pytest.mark.parametrize("text, why", [
    ("hours plus rate plus 1", "arith_chain"),
    ("hours plus rate times 2", "arith_chain"),
    ("hours rounded down", "rounding_unread"),
    ("hours times rate rounded down", "rounding_unread"),
    ("hours divided by 0", "unparsed"),
    ("hours divided by zero", "unparsed"),
    ("the integer part of hours plus 2", "rounding_unread"),
    ("the integer part of hours", "rounding_unread"),
    ("the integer part of hours divided by 2 rounded down", "arith_chain"),
    ("hours plus", "unparsed"),
])
def test_a_second_arithmetic_word_or_a_misplaced_rounding_is_refused_by_name(text, why):
    tree, _, _ = _outcome(f"The result is {text}")
    assert isinstance(tree, Unread) and tree.why == why


def test_a_string_operand_of_an_arithmetic_word_is_a_type_mismatch():
    tree, _, _ = _outcome("The result is 'a' plus 'b'", GRADE)
    assert isinstance(tree, Unread) and tree.why == "type_mismatch"


def test_an_arithmetic_expression_is_an_operand_only_never_a_subject():
    tree, _, _ = _condition("hours plus rate is over 10")
    assert isinstance(tree, Unread) and tree.why == "unparsed"


def test_the_refusals_read_through_the_entry_are_refusals_with_their_names():
    for text, why in (("The result is hours plus rate plus 1.", "arith_chain"), ("The result is hours rounded down.", "rounding_unread"),
                      ("The result is hours divided by 0.", "unparsed")):
        reading = read(text, PAY, fixture_lexicon_second(), span=(0, len(text)), id_prefix="s1")
        assert reading.code == "refused" and [r.why for r in reading.refused] == [why]


def test_operand_called_on_tokens_gives_the_operand_and_the_index_after_it():
    tokens = tokenize("hours divided by 2 rounded down", PAY)
    reader = Reader(tokens, fixture_lexicon_second(), PAY)
    node, after = operand(reader, 0, len(tokens), 0)
    assert _shape(node) == ("ROUND_DOWN", (("DIV", (HOURS, ("lit", 2))),)) and after == len(tokens)


@pytest.mark.parametrize("text, sort", [("hours plus 1", "int"), ("hours divided by 2", "float"), ("hours divided by 2 rounded down", "int"),
                                        ("the integer part of hours divided by 2", "int"), ("hours times rate", "int")])
def test_the_sort_of_an_arithmetic_operand(text, sort):
    from uroboros.gse_code_arith import sort_of
    tokens = tokenize(text, PAY)
    reader = Reader(tokens, fixture_lexicon_second(), PAY)
    node, _ = operand(reader, 0, len(tokens), 0)
    assert not isinstance(node, Unread) and sort_of(reader, node) == sort
