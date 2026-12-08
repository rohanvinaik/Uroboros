"""Tests for uroboros/example_compiler.py: each example block of a brief becomes a known obligation with no model call, or a
refusal that names its line (docs/BUILD_SPEC.md, 2C unit 3; docs/INTENT_LANGUAGE.md, Examples)."""

import ast
from pathlib import Path

import pytest

from uroboros import codes, example_compiler
from uroboros.brief import read_brief
from uroboros.example_compiler import Compiled, Group, compile_all, compile_block, groups, lower
from uroboros.histories import Call, Expect, History
from uroboros.obligations import HistoryObligation, Obligation, Provenance
from uroboros.scope import Scope, Unit
from uroboros.terms import Lit, Op, Role
from uroboros.values import Raised

PRICE_MODULE = "discount_price"
PRICE_SOURCE = '''
def price_after(price: int, percent_off: int, coupon: int) -> int:
    return 0

def discount(price: int, percent_off: int = 0) -> int:
    return 0

def log_price(price: int):
    pass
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

STACK_BLOCK = (">>> s = MinStack()\n>>> s.push(5)\n>>> s.size()\n1\n>>> s.pop()\n5\n"
               ">>> s.pop()\nTraceback (most recent call last):\nIndexError")


def _compiled(text, module=PRICE_MODULE, source=PRICE_SOURCE) -> Compiled:
    result = compile_all(read_brief(text, module, source))
    assert len(result) == 1
    return result[0]


def _history(compiled: Compiled) -> History:
    assert compiled.history is not None
    return compiled.history


def _obligation(compiled: Compiled) -> Obligation | HistoryObligation:
    assert compiled.obligation is not None
    return compiled.obligation


def _same_applicability(price=1000, percent_off=10, coupon=50):
    return Op("and", (Op("eq", (Role("price", "int"), Lit(price))),
                      Op("eq", (Role("percent_off", "int"), Lit(percent_off))),
                      Op("eq", (Role("coupon", "int"), Lit(coupon)))))


def test_a_single_call_with_a_value_is_a_point_obligation_on_its_function():
    text = ">>> price_after(1000, 10, 50)\n850"
    compiled = _compiled(text)
    assert compiled.code == "compiled" and compiled.detail == "" and compiled.line == 0
    obligation = compiled.obligation
    assert isinstance(obligation, Obligation)
    assert obligation.id == "x1"
    assert obligation.sign == "required"
    assert obligation.status == "known"
    assert obligation.scope == Scope(Unit("function", ("discount_price", "price_after")))
    assert obligation.provenance == Provenance("brief", (0, len(text)))
    assert obligation.body == Op("eq", (Role("result", "int"), Lit(850)))
    assert obligation.applicability == _same_applicability()
    assert [call.name for call in _history(compiled).calls] == ["price_after"]


def test_keyword_arguments_in_another_order_give_the_same_applicability_in_declared_order():
    obligation = _compiled(">>> price_after(coupon=50, price=1000, percent_off=10)\n850").obligation
    assert isinstance(obligation, Obligation)
    assert obligation.applicability == _same_applicability()


def test_a_call_that_leaves_a_defaulted_parameter_out_is_a_history_on_the_module():
    obligation = _compiled(">>> discount(1000)\n1000").obligation
    assert isinstance(obligation, HistoryObligation)
    assert obligation.scope == Scope(Unit("module", (PRICE_MODULE,)))
    assert obligation.params == ()


def test_two_calls_of_a_declared_function_in_one_block_are_one_point_obligation_per_call():
    """The lead's decision, 2026-12-06: a function has no receiver state for the calls to share."""
    compiled = _compiled(">>> price_after(1000, 10, 50)\n850\n>>> price_after(100, 0, 5)\n95")
    assert compiled.code == "compiled" and compiled.block_id == "x1"
    assert [ob.id for ob in compiled.obligations] == ["x1.1", "x1.2"] and compiled.obligation is compiled.obligations[0]
    assert all(isinstance(ob, Obligation) and ob.status == "known" and ob.sign == "required" for ob in compiled.obligations)
    points = [ob for ob in compiled.obligations if isinstance(ob, Obligation)]
    assert len(points) == 2
    assert [ob.applicability for ob in points] == [_same_applicability(), _same_applicability(100, 0, 5)]
    assert [ob.body for ob in points] == [Op("eq", (Role("result", "int"), Lit(850))), Op("eq", (Role("result", "int"), Lit(95)))]
    assert len({ob.provenance for ob in compiled.obligations}) == 1
    assert len(_history(compiled).calls) == 2


def test_a_block_of_calls_of_a_function_with_an_assignment_a_bare_call_or_a_method_stays_a_history():
    for text in (">>> r = price_after(1, 2, 3)\n>>> price_after(1, 2, 3)\n4",
                 ">>> price_after(1, 2, 3)\n>>> price_after(1, 2, 3)\n4",
                 ">>> price_after(1, 2, 3)\n4\n>>> discount(1000)\n1000"):
        compiled = _compiled(text)
        assert isinstance(compiled.obligation, HistoryObligation) and compiled.obligations == (compiled.obligation,), text
    stack = _compiled(">>> s = MinStack()\n>>> s.size()\n0\n>>> s.size()\n0", STACK_MODULE, STACK_SOURCE)
    assert isinstance(stack.obligation, HistoryObligation) and len(stack.obligations) == 1


def test_a_traceback_of_a_single_call_is_a_point_obligation_whose_body_is_a_raise():
    text = ">>> price_after(1, 2, 3)\nTraceback (most recent call last):\nValueError: bad"
    compiled = _compiled(text)
    obligation = compiled.obligation
    assert isinstance(obligation, Obligation)
    assert obligation.body == Op("eq", (Role("result", "int"), Lit(Raised("ValueError"))))
    assert obligation.applicability == Op("and", (Op("eq", (Role("price", "int"), Lit(1))),
                                                  Op("eq", (Role("percent_off", "int"), Lit(2))),
                                                  Op("eq", (Role("coupon", "int"), Lit(3)))))
    assert obligation.scope == Scope(Unit("function", ("discount_price", "price_after")))
    assert obligation.status == "known"
    assert _history(compiled).expects == (Expect("e1", "raise", exception="ValueError"),)


def test_a_traceback_of_a_function_with_no_declared_return_is_a_history_with_a_raise():
    compiled = _compiled(">>> log_price(1)\nTraceback (most recent call last):\nValueError")
    assert isinstance(compiled.obligation, HistoryObligation)
    assert _history(compiled).expects == (Expect("e1", "raise", exception="ValueError"),)


def test_a_traceback_and_a_second_call_of_a_declared_function_in_the_block_are_two_points_the_first_a_raise():
    text = ">>> price_after(1, 2, 3)\nTraceback (most recent call last):\nValueError\n>>> price_after(1, 2, 3)\n6"
    compiled = _compiled(text)
    first, second = compiled.obligations
    assert isinstance(first, Obligation) and first.body == Op("eq", (Role("result", "int"), Lit(Raised("ValueError"))))
    assert isinstance(second, Obligation) and second.body == Op("eq", (Role("result", "int"), Lit(6)))
    assert Expect("e1", "raise", exception="ValueError") in _history(compiled).expects


def test_a_method_call_with_a_value_is_a_history_on_its_class_never_a_point_obligation():
    compiled = _compiled(">>> s.size()\n0", STACK_MODULE, STACK_SOURCE)
    assert isinstance(compiled.obligation, HistoryObligation)
    assert _obligation(compiled).scope == Scope(Unit("class", ("min_stack", "MinStack")))


def test_a_method_call_with_a_traceback_is_a_history_never_a_point_obligation():
    compiled = _compiled(">>> s.pop()\nTraceback (most recent call last):\nIndexError", STACK_MODULE, STACK_SOURCE)
    assert isinstance(compiled.obligation, HistoryObligation)
    assert _history(compiled).expects == (Expect("e1", "raise", exception="IndexError"),)


def test_a_stack_example_lowers_to_straight_line_python_and_is_a_class_history():
    text = STACK_BLOCK
    brief = read_brief(text, STACK_MODULE, STACK_SOURCE)
    assert lower(groups(brief.examples[0], text)) == (
        "s = MinStack()\ns.push(5)\nassert s.size() == 1\nassert s.pop() == 5\n"
        "with raises(IndexError):\n    s.pop()")
    compiled = compile_block(brief.examples[0], brief)
    assert compiled.code == "compiled"
    assert _obligation(compiled).scope == Scope(Unit("class", ("min_stack", "MinStack")))
    assert [call.event for call in _history(compiled).calls] == ["e1", "e2", "e3", "e4", "e5"]


def test_a_method_call_without_a_constructor_line_takes_an_implicit_constructor_event():
    compiled = _compiled(">>> s.push(5)\n>>> s.size()\n1", STACK_MODULE, STACK_SOURCE)
    assert compiled.code == "compiled"
    assert _history(compiled).calls[0] == Call("e0", None, "MinStack", (), (), "s")
    assert _obligation(compiled).scope == Scope(Unit("class", ("min_stack", "MinStack")))


def test_the_message_of_a_traceback_is_ignored_and_its_class_is_taken():
    text = '>>> price_after(1, 2, 3)\nTraceback (most recent call last):\n  File "x", line 1\nValueError: bad value'
    compiled = _compiled(text)
    assert compiled.code == "compiled"
    assert _history(compiled).expects == (Expect("e1", "raise", exception="ValueError"),)


def test_a_str_literal_for_an_int_parameter_is_refused_as_a_type_mismatch_on_line_one():
    compiled = _compiled('>>> price_after(1000, 10, "50")\n850')
    assert (compiled.code, compiled.line, compiled.obligation) == ("type_mismatch", 1, None)
    assert "coupon" in compiled.detail and "str" in compiled.detail


def test_a_missing_argument_is_refused_as_undeclared_on_line_one():
    compiled = _compiled(">>> price_after(1000, 10)\n850")
    assert (compiled.code, compiled.line) == ("undeclared_call", 1)
    assert "argument coupon is missing" in compiled.detail


def test_an_undeclared_callee_is_refused_as_undeclared_on_line_one():
    compiled = _compiled(">>> mystery(1)\n2")
    assert (compiled.code, compiled.line) == ("undeclared_call", 1)


def test_an_unclosed_call_is_refused_as_syntax_on_line_one():
    compiled = _compiled(">>> price_after(1, 2, 3\n4")
    assert (compiled.code, compiled.line) == ("syntax", 1)


def test_an_example_with_no_expected_line_and_no_traceback_states_nothing_and_is_refused():
    compiled = _compiled(">>> price_after(1, 2, 3)")
    assert (compiled.code, compiled.line) == ("syntax", 1)
    assert "an example states nothing" in compiled.detail


def test_a_non_literal_expected_value_is_refused_on_its_own_line():
    compiled = _compiled(">>> price_after(1000, 10, 50)\nthirty")
    assert (compiled.code, compiled.line) == ("syntax", 2)


def test_a_second_group_that_is_refused_names_its_own_prompt_line():
    compiled = _compiled(">>> price_after(1000, 10, 50)\n850\n>>> price_after(1000, 10)\n850")
    assert (compiled.code, compiled.line) == ("undeclared_call", 3)


def test_an_assignment_with_an_expected_value_is_refused_as_a_statement_with_no_value():
    compiled = _compiled(">>> x = price_after(1, 2, 3)\n4")
    assert (compiled.code, compiled.line) == ("syntax", 1)
    assert "an expected value follows a statement that has no value" in compiled.detail


def test_a_brief_with_no_example_block_compiles_nothing():
    assert compile_all(read_brief("Prices are whole cents.", PRICE_MODULE, PRICE_SOURCE)) == ()


def test_every_compiled_obligation_is_known_with_the_brief_as_authority_and_its_blocks_span():
    text = ">>> price_after(1000, 10, 50)\n850\n\nA sentence between.\n\n>>> discount(1000)\n1000"
    brief = read_brief(text, PRICE_MODULE, PRICE_SOURCE)
    compiled = compile_all(brief)
    assert [c.code for c in compiled] == ["compiled", "compiled"]
    for block, result in zip(brief.examples, compiled):
        assert _obligation(result).status == "known"
        assert _obligation(result).provenance == Provenance("brief", (block.start, block.end))


def test_every_refusal_code_is_a_row_of_the_example_compiler_source():
    for text in ['>>> price_after(1000, 10, "50")\n850', ">>> price_after(1000, 10)\n850", ">>> price_after(1, 2, 3\n4",
                 ">>> price_after(1, 2, 3)"]:
        compiled = _compiled(text)
        assert codes.is_code("example_compiler", compiled.code)


def test_the_compiler_imports_no_model_module():
    tree = ast.parse(Path(example_compiler.__file__).read_text(encoding="utf-8"))
    imported = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported += [alias.name for alias in node.names]
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "")
    assert not any("model" in name for name in imported)


def test_lower_keeps_a_step_with_no_expected_line_as_it_stands():
    assert lower((Group(1, "x = f()", (), 0),)) == "x = f()"


def test_lower_writes_a_value_as_an_assert_and_a_none_as_none():
    assert lower((Group(1, "f()", ("850",), 2),)) == "assert f() == 850"
    assert lower((Group(1, "f()", ("None",), 2),)) == "assert f() == None"


def test_lower_parenthesises_a_tuple_expected_value_so_the_comma_is_not_a_message():
    assert lower((Group(1, "f()", ("1, 2",), 2),)) == "assert f() == (1, 2)"


def test_lower_writes_a_traceback_as_a_raises_block_and_takes_a_dotted_class_last_part():
    group = Group(1, "f()", ("Traceback (most recent call last):", "builtins.IndexError: empty"), 2)
    assert lower((group,)) == "with raises(IndexError):\n    f()"


def test_lower_refuses_a_raise_with_an_assignment_naming_its_line():
    group = Group(3, "x = f()", ("Traceback (most recent call last):", "IndexError"), 4)
    with pytest.raises(ValueError) as refused:
        lower((group,))
    assert refused.value.args[0] == 3


def test_lower_refuses_a_value_that_is_not_a_literal_on_its_first_expected_line():
    with pytest.raises(ValueError) as refused:
        lower((Group(1, "f()", ("thirty",), 2),))
    assert refused.value.args == (2, "an expected value is a Python literal")


def test_lower_refuses_a_source_of_two_statements_with_a_value():
    with pytest.raises(ValueError) as refused:
        lower((Group(3, "a = 1\nb", ("2",), 4),))
    assert refused.value.args == (3, "an expected value follows a statement that has no value")


def test_the_raw_compiled_record_is_frozen():
    compiled = Compiled("x1", "syntax", None, None, "detail", 1)
    with pytest.raises(AttributeError):
        compiled.line = 2  # type: ignore[misc]


# A unary minus on a numeric constant is the literal (the lead's decision, 2026-12-06; as ast.literal_eval reads it).

SCALE_MODULE = "scale"
SCALE_SOURCE = "def scale(x: float) -> float:\n    return x\n"


def test_a_negative_integer_argument_is_a_literal_so_the_call_is_a_point_obligation():
    compiled = _compiled(">>> price_after(-1, 10, 50)\n850")
    obligation = _obligation(compiled)
    assert isinstance(obligation, Obligation)
    assert Op("eq", (Role("price", "int"), Lit(-1))) in obligation.applicability.args  # type: ignore[union-attr]
    assert _history(compiled).calls[0].args[0] == Lit(-1)


def test_a_negative_float_argument_is_a_literal():
    compiled = _compiled(">>> scale(-1.5)\n-3.0", SCALE_MODULE, SCALE_SOURCE)
    obligation = _obligation(compiled)
    assert isinstance(obligation, Obligation)
    assert obligation.applicability == Op("eq", (Role("x", "float"), Lit(-1.5)))
    assert obligation.body == Op("eq", (Role("result", "float"), Lit(-3.0)))


def test_a_negative_argument_in_a_history_is_a_literal():
    compiled = _compiled(">>> s = MinStack()\n>>> s.push(-5)\n>>> s.size()\n1", STACK_MODULE, STACK_SOURCE)
    assert _history(compiled).calls[1].args == (Lit(-5),)


def test_a_negation_of_anything_but_a_numeric_constant_is_not_folded():
    compiled = _compiled(">>> price_after(-(1 + 2), 10, 50)\n850")
    assert isinstance(_obligation(compiled), HistoryObligation)


# A unary minus on a numeric constant inside a list, tuple, set or dict literal is the literal too (the lead's ruling,
# 2026-12-06; as ast.literal_eval reads it). Nothing more is folded.

SCORES_MODULE = "scores"
SCORES_SOURCE = "def normalize_scores(scores: list[int]) -> list[int]: ...\n"
TABLE_SOURCE = "def lookup(table: dict[str, int]) -> int: ...\n"


def test_a_negative_number_inside_a_list_literal_is_a_literal():
    compiled = _compiled(">>> normalize_scores([-10, 0, 10])\n[0, 50, 100]", SCORES_MODULE, SCORES_SOURCE)
    assert compiled.code == "compiled"
    assert _history(compiled).calls[0].args == (Lit([-10, 0, 10]),)


def test_a_negative_number_inside_a_dict_literal_is_a_literal():
    compiled = _compiled(">>> lookup({'a': -1})\n-1", SCORES_MODULE, TABLE_SOURCE)
    assert compiled.code == "compiled"
    assert _history(compiled).calls[0].args == (Lit({"a": -1}),)


def test_a_history_with_an_event_named_before_or_after_is_refused_as_syntax_on_its_line(monkeypatch):
    # Phase 2M, unit 5 rule 4: `before` and `after` are the call's own events; the parser never names one so, so the refusal is
    # pinned by giving the compiler a history that does.
    real = example_compiler.proposal_history.parse_history

    def reserved(text, decl):
        code, history, detail = real(text, decl)
        assert history is not None
        renamed = History(tuple(Call("before", c.receiver, c.name, c.args, c.kwargs, c.result) for c in history.calls[:1]) + history.calls[1:],
                          tuple(Expect("before", e.kind, e.term, e.exception) for e in history.expects[:1]) + history.expects[1:])
        return code, renamed, detail

    monkeypatch.setattr(example_compiler.proposal_history, "parse_history", reserved)
    compiled = _compiled(">>> price_after(1000, 10, 50)\n850")
    assert (compiled.code, compiled.line) == ("syntax", 1)
    assert "before" in compiled.detail
    assert codes.is_code("example_compiler", compiled.code)
