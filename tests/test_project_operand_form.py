"""Probe decoded and native operand forms and their production repair handoff."""

import json
import os
import subprocess

import pytest

from tests.test_build import AGREE, MODEL, _chat
from tests.test_project_behavior_repair import BRIEF, PUBLIC, _past
from tests.test_project_construction_question import REDESIGN
from uroboros import semantics
from uroboros.harness import (
    local_calls,
    project_behavior_inquiry,
    project_formula,
    project_operand_form,
    project_translation,
)

CURRENT = {"name": "amount", "inputs": {"text": "str", "n": "int", "flag": "bool", "items": "list"}, "returns": "int"}


def _express(result, *guards):
    return {"outcome": "express", "refuse_when": list(guards), "result": result}


def _samples():
    component = "component(text, '|', 0)"
    arity = "split_count(text, '|', 1) != 1"
    decimal = f"not ascii_decimal({component}, 128)"
    return [
        (_express(f"integer({component}) - -2", arity, decimal), True),
        (_express("size(items)*n", "flag", "not flag", "size(text)<=n"), True),
        (_express("integer(text)", "ascii_decimal(text, 1)"), True),  # still needs a semantic warrant
        (_express("0", "not n < 1"), True),
        (_express("1", "component(text, '|', 15) == ':'"), False),
        (_express("ascii_decimal(text, 2) - n"), False),
        (_express("integer(component(text, 0))"), False),
        (_express("split_count(text, '|', 17)"), False),
        (_express("integer(n)"), False), (_express("size(flag)"), False),
        (_express("0", "ascii_decimal(text, 129)"), False), (_express("0", "ascii_decimal(text, 0)"), False),
        (_express("text"), False), (_express("flag"), False), (_express(""), False),
        (_express(True), False), (_express(None), False), (_express("other"), False), (_express("0", ""), False),
        (_express("0", "n"), False), (_express("0", *(["flag"] * 9)), False),
    ]


def test_form_follows_input_and_result_types():
    form = project_operand_form.form(CURRENT, "int")
    for value, expected in _samples():
        assert local_calls.matches(value, form) is expected, value
    strings = project_operand_form.form(CURRENT, "str")
    assert local_calls.matches(_express("text"), strings)
    assert local_calls.matches(_express("component(text, ':', 15)"), strings)
    assert not local_calls.matches(_express("0"), strings)
    assert not local_calls.matches(_express("component(text, ':', 16)"), strings)
    assert project_operand_form.form({"inputs": {"flag": "bool"}}, "str") is None
    assert project_operand_form.form(CURRENT, "tuple") is None
    with pytest.raises(ValueError, match="invalid_parameter"):
        project_operand_form.form({"inputs": {"x|y": "str"}}, "int")
    for value, code in [(_samples()[0][0], []), (_samples()[2][0], ["typed_unchecked_integer"])]:
        text = project_formula.lower(value)["behavior"]["text"]
        reading = semantics.read(text, {"inputs": CURRENT["inputs"], "functions": ["amount"]})
        assert [r["why"] for r in reading.refused] == code


def test_native_converter_decodes_operand_types():
    probe = os.environ.get("UROBOROS_NATIVE_GRAMMAR_PROBE")
    if not probe:
        pytest.skip("Set UROBOROS_NATIVE_GRAMMAR_PROBE to the native character-grammar probe")
    samples = [{"id": str(i), "json": json.dumps(value, ensure_ascii=False, separators=(",", ":"))}
               for i, (value, _) in enumerate(_samples())]
    request = {"schema": project_operand_form.form(CURRENT, "int"), "samples": samples}
    done = subprocess.run([probe], input=json.dumps(request), capture_output=True, text=True, timeout=30, check=True)
    assert not done.stderr
    assert [r["accepted"] for r in json.loads(done.stdout)["samples"]] == [accepted for _, accepted in _samples()]


@pytest.mark.parametrize(("reply", "code"), [
    (_express("size(word)"), "project:ready"),
    (_express("integer(word)"), "project:semantic_residual"),
    ({"outcome": "abstain", "reason": "I cannot justify the conversion."}, "project:behavior_revision_abstained"),
])
def test_operand_retry_is_scoped_and_keeps_each_authors_findings(tmp_path, reply, code):
    _, previous = _past(tmp_path)
    helper = next(row for row in previous["functions"] if row["name"] == "character_count")
    prefix = project_behavior_inquiry.offer(helper)["frame"]["prefix"]
    experiment = {"outcome": "experiment", "definition": prefix + "    return len(word)", "calls": ['character_count("xy")']}
    prose = {"outcome": "replace", "return_type": "int", "behavior": {"kind": "prose", "text": "It must calculate the quantity."}}
    refused = _express("ascii_decimal(word, 3) - 1")
    directory = tmp_path / "repair"
    directory.mkdir()
    result = project_translation.translate(BRIEF, directory, MODEL, [previous], _chat(
        experiment, REDESIGN, prose, refused, reply, PUBLIC, AGREE, AGREE, AGREE), design_inquiry_budget=1, reconsider_objection=True)
    assert result["code"] == code, result["residuals"]
    record = result["behavior_revision"]["construction"]
    assert record["formula_refusal"]["origin"] == record["formula"]["origin"]
    assert record["formula_refusal"]["selection"] == refused
    assert [r["code"] for r in record["formula_refusal"]["findings"]] == ["semantics:typed_operand"]
    operand, = [c for c in result["calls"] if c["operation"] == "project_behavior_operands"]
    assert record["operands"] == {"selection": reply, "origin": operand["identity"]}
    assert operand["identity"] != record["formula"]["origin"]
    if reply["outcome"] == "express":
        assert record["operand_check"]["outcome"] == ("readable" if code == "project:ready" else "refused")
    else:
        assert "operand_check" not in record
    if code == "project:ready":
        assert result["proposal"]["helpers"][0]["prose"] == "Return typed result: size(word)"
        assert [r["operation"] for r in result["calls"][-3:]] == ["project_translation_review", "build_confirm", "build_confirm"]
