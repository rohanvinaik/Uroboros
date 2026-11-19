"""Ordinary multiplication grounds finite spellings without rebinding names."""

import pytest

from uroboros.harness import authoring, detective, premises
from uroboros.semantics.read import read

AUTHOR = {"kind": "person", "model": None, "call": "spelled-multiplier-author"}
REVIEWER = {"kind": "person", "model": None, "call": "spelled-multiplier-reviewer"}


@pytest.mark.parametrize(("word", "number"), [("two", 2), ("three", 3), ("seven", 7), ("ten", 10)])
@pytest.mark.parametrize("kind", ["str", "list", "tuple", "dict"])
def test_numeral_and_spelled_multiplier_read_the_same_exact_collection_relation(word, number, kind):
    prose = f"Return {word} times the length of payload."
    frame = {"inputs": {"payload": kind}, "registers": ("arithmetic", "transforms")}
    spelled, numeral = [read(text, frame) for text in (prose, prose.replace(word, str(number), 1))]
    assert not spelled.refused and not numeral.refused
    [relation] = spelled.premises["relations"]
    assert relation["holds"] == numeral.premises["relations"][0]["holds"] == f"result == {number} * len(payload)"
    assert relation["clause"] == prose.removesuffix(".")


@pytest.mark.parametrize(("prose", "holds"), [
    ("Return seven * the length of sample_text.", "result == 7 * len(sample_text)"),
    ("Return seven times the length of sample text.", "result == 7 * len(sample_text)"),
    ("Return the length of sample_text times seven.", "result == len(sample_text) * 7"),
    ("Return seven times, the length of sample_text.", "result == 7 * len(sample_text)"),
    ("Return seven times the length of sample_text plus 2.", "result == (7 * len(sample_text)) + 2"),
    ("Return seven times (the length of sample_text plus 2).", "result == 7 * (len(sample_text) + 2)"),
])
def test_existing_factor_names_punctuation_and_precedence_remain(prose, holds):
    reading = read(prose, {"inputs": {"sample_text": "str", "other": "str"}})
    assert not reading.refused
    assert [relation["holds"] for relation in reading.premises["relations"]] == [holds]


@pytest.mark.parametrize(("prose", "why"), [
    ("Return three.", "outcome_not_literal"),
    ("Return three plus 1.", "outcome_not_literal"),
    ("Return 8 divided by three times the length of text.", "unread"),
    ("Return three hundred times the length of text.", "outcome_not_literal"),
    ("Return eleven times the length of text.", "outcome_not_literal"),
    ("Return -three times the length of text.", "outcome_not_literal"),
    ("Return negative three times the length of text.", "outcome_not_literal"),
    ("Return True times the length of text.", "constant_type"),
    ("Return three times the length of absent.", "outcome_not_literal"),
    ("Return three times the length of text; print it.", "unread"),
    ("Return three times the length of text. Print it.", "no_outcome"),
])
def test_other_numeric_positions_unknown_operands_and_unread_clauses_still_refuse(prose, why):
    reading = read(prose, {"inputs": {"text": "str"}})
    assert reading.premises is None and [row["why"] for row in reading.refused] == [why]


@pytest.mark.parametrize("kind", ["int", "float", "bool"])
def test_spelled_multiplication_does_not_assign_length_to_a_scalar(kind):
    reading = read("Return three times the length of payload.", {"inputs": {"payload": kind}})
    assert reading.premises is None and [row["why"] for row in reading.refused] == ["constant_type"]


def test_declared_parameters_and_helpers_win_over_number_words():
    prose = "Return three times the length of text."
    numeric = read(prose, {"inputs": {"text": "str", "three": "int"}})
    assert numeric.premises["relations"][0]["holds"] == "result == three * len(text)"
    nonnumeric = read(prose, {"inputs": {"text": "str", "three": "str"}})
    assert nonnumeric.premises is None and [row["why"] for row in nonnumeric.refused] == ["constant_type"]
    frame = {"inputs": {"text": "str"}, "functions": ["three"]}
    bare, called = [read(text, frame) for text in (prose, prose.replace("three", "three(text)"))]
    assert bare.premises is None and bare.refused[0]["why"] == "outcome_not_literal"
    assert called.premises["relations"][0]["holds"] == "result == three(text) * len(text)"


@pytest.mark.parametrize(("word", "coefficient", "kind", "samples"), [
    ("three", 3, "str", ["", "é", "a\u0301😀"]),
    ("seven", 7, "tuple", [(), ("é",), (1, None, "z")]),
])
def test_confirmed_authoring_and_sandboxed_reference_agree_with_independent_length_cases(word, coefficient, kind, samples):
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Independent reference check requires Detective containment")
    prose = f"Return {word} times the length of sequence."
    frame = {"path": "charge.py", "doc": "Length calculation.", "functions": [
        {"name": "charge", "inputs": {"sequence": kind}, "returns": "int", "prose": prose},
    ]}
    draft = authoring.draft(frame, AUTHOR)
    assert draft["outcome"] == "drafted", draft["residuals"]
    status, confirmed = premises.confirm(draft["contract"], "charge", "Independent literal length check.", REVIEWER)
    assert status == "confirmed"
    result = authoring.finalize(confirmed)
    if kind == "tuple":
        assert result["outcome"] == "refused"
        assert [row["code"] for row in result["residuals"]] == ["teaching:ungenerable:sequence"]
        unit = confirmed
    else:
        assert result["outcome"] == "written", result["residuals"]
        unit = result["contract"]
    reference = premises.reference(unit, "charge")
    assert reference is not None
    expected = [coefficient * sum(1 for _ in value) for value in samples]
    assert list(map(reference, samples)) == expected
    checks = [
        {"id": f"{i}:{tag}", "call": f"charge({value!r})", "observed": {"returns": str(outcome)}}
        for i, (value, target) in enumerate(zip(samples, expected, strict=True))
        for tag, outcome in (("intended", target), ("wrong", target + 1))
    ]
    status, verdicts = premises.decide_records(unit, "charge", checks)
    assert status == "checked"
    assert all(verdicts[f"{i}:intended"]["verdict"] == "entailed" for i in range(len(samples)))
    assert all(verdicts[f"{i}:wrong"]["verdict"].startswith("contradicts:relation:") for i in range(len(samples)))
