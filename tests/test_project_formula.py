"""Lexical decoding and ordinary GSE reading of a scoped formula choice."""

import json
import os
import re
import subprocess

import pytest

from tests.test_project_hard_expressivity import _guarded_span
from uroboros import semantics
from uroboros.harness import local_calls, project_behavior, project_formula
from uroboros.semantics import formal

CURRENT = {"name": "measure", "inputs": {"text": "str", "flag": "bool"}, "returns": "int"}
ARCHIVED_PROSE = (
    "The function \x60parse_span\x60 must validate the input format and order before returning a result. "
    "It refuses with a ValueError if the text does not contain exactly one colon, or if the resulting "
    "start position is greater than the stop position. On success, it returns the difference between "
    "the stop and start positions as an integer."
)


def _choice(result, guards=()):
    return {"outcome": "express", "refuse_when": list(guards), "result": result}


def _specimens():
    compiled = project_behavior.compile_behavior(_guarded_span(), function="measure", functions={"measure": CURRENT})
    refusal, result = compiled["prose"].splitlines()
    cases = [
        (_choice(result.removeprefix(formal.RETURN), [refusal.removeprefix(formal.REFUSE)]), True),
        (_choice("0"), True), (_choice("text"), True), (_choice("size(text)"), True),
        (_choice("integer(text)", ["not ascii_decimal(text, 3)"]), True),
        (_choice("1", ["not ascii_decimal(component(text, ':', 0), 3)"]), True),
        (_choice("size(text) * (1 - -2)"), True), (_choice("2147483648"), True),
        (_choice("1 + 2 * size(text) if flag else size(text)"), True),
        (_choice("2 + 1"), True), (_choice("1", ["True and not False"]), True),
        (_choice("True"), True), (_choice("False"), True),
        (_choice("1", ["flag and not flag or (1 <= 2)"]), True),
        (_choice("1", ["text != 2"]), True), (_choice("flag"), True),
        (_choice("1", ["flag"] * project_formula.MAX_GUARDS), True),
        (_choice("1", ["flag"] * (project_formula.MAX_GUARDS + 1)), False),
        (_choice("1*" * project_formula.MAX_SEPARATORS + "1"), True),
        (_choice("1*" * (project_formula.MAX_SEPARATORS + 1) + "1"), False),
    ]
    for delimiter in ("':'", '","', "'a b'", "'!?#|./'", "'12345678'", r"'\\'", r"'\''", r'"\""', """'"'""", '''"'"'''):
        cases.append((_choice(f"split_count(text, {delimiter}, 1)"), True))
    for bad in (
        ARCHIVED_PROSE, "another", "textsize", "text1", "size2(text)", "", " ", ")",
        "000", "12345678901", "1; return 2", "1 # typed", "2 / 1", "text.title()", "1\n2", "1\r2",
        r"1\n2", r"1\u000a2", "1\t2", "text\u20282", "1\x002", "split_count(text, '', 1)",
        "split_count(text, '123456789', 1)", 'split_count(text, "a\nb", 2)', r"""split_count(text, '\n', 1)""",
    ):
        cases.append((_choice(bad), False))
    cases.extend([(_choice(True), False), (_choice(1), False), (_choice("1", [True]), False),
                  ({"outcome": "express", "result": "0"}, False),
                  ({"outcome": "express", "refuse_when": [], "result": "0", "reason": "extra"}, False)])
    return cases


def test_lexical_wire_and_decoded_values():
    form = project_formula.form(CURRENT)
    assert len(json.dumps(form).encode()) < 4096
    expr = form["properties"]["result"]
    for choice, expected in _specimens():
        assert local_calls.matches(choice, form) is expected, choice
        if set(choice) == {"outcome", "refuse_when", "result"} and not choice["refuse_when"] and isinstance(choice["result"], str):
            raw = json.dumps(choice["result"], ensure_ascii=False)[1:-1]
            assert bool(re.fullmatch(expr["pattern"], raw)) is expected, raw
    # The native dialect can refuse a noncanonical raw spelling of a valid
    # decoded variable. Standard JSON decoding alone erases that distinction.
    assert json.loads(r'"\u0074ext"') == "text"
    assert re.fullmatch(expr["pattern"], r"\u0074ext") is None
    with pytest.raises(ValueError, match="invalid_parameter"):
        project_formula.form({"inputs": {"text|.*": "str"}})


def test_native_converter_agrees_on_the_wire():
    probe = os.environ.get("UROBOROS_NATIVE_GRAMMAR_PROBE")
    if not probe:
        pytest.skip("Set UROBOROS_NATIVE_GRAMMAR_PROBE to the native character-grammar probe")
    cases = _specimens()
    samples = [{"id": str(i), "json": json.dumps(choice, ensure_ascii=False, separators=(",", ":"))}
               for i, (choice, _) in enumerate(cases)]
    samples.append({"id": "raw_escape", "json": r'{"outcome":"express","refuse_when":[],"result":"\u0074ext"}'})
    request = {"schema": project_formula.form(CURRENT), "samples": samples}
    done = subprocess.run([probe], input=json.dumps(request), capture_output=True, text=True, timeout=30, check=True)
    assert not done.stderr
    actual = [(row["id"], row["accepted"]) for row in json.loads(done.stdout)["samples"]]
    assert actual == [*((str(i), expected) for i, (_, expected) in enumerate(cases)), ("raw_escape", False)]


def _read(choice):
    assert local_calls.matches(choice, project_formula.form(CURRENT))
    selection = project_formula.lower(choice)
    compiled = project_behavior.compile_behavior(selection["behavior"], function="measure", functions={"measure": CURRENT})
    assert compiled["outcome"] == "rendered" and selection["outcome"] == "replace"
    return semantics.read(compiled["prose"], {"inputs": CURRENT["inputs"], "functions": ["measure"]})


def test_existing_guarded_fixture_remains_expressible_as_written():
    compiled = project_behavior.compile_behavior(_guarded_span(), function="measure", functions={"measure": CURRENT})
    refusal, result = compiled["prose"].splitlines()
    choice = _choice(result.removeprefix(formal.RETURN), [refusal.removeprefix(formal.REFUSE)])
    read = _read(choice)
    assert read.premises is not None and not read.refused


def test_typed_prose_and_formula_share_arithmetic_and_conditional_results():
    expression = "1 + 2 * size(text) if flag else size(text)"
    choice = _choice(expression, ["False"])
    prose = project_formula.typed_prose()
    assert prose["lines"] == [formal.REFUSE + "<condition that raises>", formal.RETURN + "<successful result>"]
    assert prose["syntax"] in project_formula.SYNTAX
    selected = project_formula.lower(choice)
    assert selected["behavior"]["text"].splitlines() == [formal.REFUSE + "(False)", formal.RETURN + expression]
    read = _read(choice)
    assert read.premises is not None and not read.refused


def test_short_circuit_warrants_follow_the_order_of_the_selected_conditions():
    guards = ["split_count(text, '|', 2) != 2", "not ascii_decimal(component(text, '|', 1), 3)"]
    result = "integer(component(text, '|', 1))"
    choice = _choice(result, guards)
    assert project_formula.lower(choice)["behavior"]["text"] == (
        formal.REFUSE + "(" + guards[0] + ") or (" + guards[1] + ")\n" + formal.RETURN + result)
    assert not _read(choice).refused
    assert any(row["why"] == "typed_unchecked_component" for row in _read(_choice(result, reversed(guards))).refused)


def test_fields_cannot_borrow_parentheses_from_another_guard():
    choice = _choice("0", ["(1 == 1", "1 == 0)"])
    assert local_calls.matches(choice, project_formula.form(CURRENT))
    joined = formal.REFUSE + "((1 == 1) or (1 == 0))\n" + formal.RETURN + "0"
    reading = semantics.read(joined, {"inputs": CURRENT["inputs"], "functions": ["measure"]})
    assert reading.premises is not None and not reading.refused
    for selection, field in (
        (choice, "refuse_when[0]"),
        (_choice("0", ["flag", "1 == 0)"]), "refuse_when[1]"),
        (_choice("(text"), "result"),
        (_choice("1*" * project_formula.MAX_SEPARATORS + "1"), "result"),
    ):
        assert local_calls.matches(selection, project_formula.form(CURRENT))
        with pytest.raises(project_formula.FormulaSyntaxError) as failure:
            project_formula.lower(selection)
        assert failure.value.code == "project:formula_syntax" and failure.value.field == field


def test_decoded_form_leaves_types_partial_operations_and_bounds_to_gse():
    assert project_formula.lower(_choice("1")) == {"outcome": "replace", "behavior": {"kind": "prose", "text": formal.RETURN + "1"}}
    assert not _read(_choice("1", ["flag"])).refused
    for choice, code in [
        (_choice("flag"), "typed_result"),
        (_choice("integer(text)"), "typed_unchecked_integer"),
        (_choice("1", ["text != 2"]), "typed_operand"),
        (_choice("2147483648"), "typed_bound"),
    ]:
        assert [row["why"] for row in _read(choice).refused] == [code]
