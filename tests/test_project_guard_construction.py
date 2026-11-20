"""Check the bounded guard choices against native decoding and executable premises."""

import json
import os
import subprocess

import pytest

from uroboros.harness import authoring, local_calls, premises, project_formula
from uroboros.harness import project_guard_construction as construction
from uroboros.semantics import formal

CURRENT: dict = {"name": "weigh", "inputs": {"batch": "str", "weight": "int"}, "returns": "int"}
FIELD = 'component(batch, "|", 1)'
AMOUNT = f"integer({FIELD})"
VALIDATION = f"ascii_decimal({FIELD}, 2)"
NEGATIVE = "not " + VALIDATION
RESULT = f"({AMOUNT}  - weight) * -2"


def _express(result=RESULT, guards=(NEGATIVE, VALIDATION)):
    return {"outcome": "express", "result": result, "refuse_when": list(guards)}


def _construct(count, *comparisons):
    return {"outcome": "construct", "field_count": count, "comparisons": list(comparisons)}


def _compare(left, op, right):
    return {"left": left, "operator": op, "right": right}


def _reference(choice):
    prose = project_formula.lower(choice)["behavior"]["text"]
    spec = {"doc": "Weigh a batch.", "path": "batch.py", "functions": [{**CURRENT, "prose": prose}]}
    draft = authoring.draft(spec, {"kind": "model", "model": "fixture", "call": "weigh-test"})
    assert draft["outcome"] == "drafted", draft["residuals"]
    reference = premises.reference(draft["contract"], CURRENT["name"])
    assert reference is not None
    return reference


def test_selected_count_comparison_and_authored_digit_bound_change_behavior():
    proposal = construction.offer(CURRENT, _express())
    assert proposal["guidance"]["numeric_operands"] == [AMOUNT, "weight", "-2"]
    assert proposal["guidance"]["retained_digit_guards"] == [NEGATIVE]
    assert proposal["guidance"]["removed_positive_guards"] == [VALIDATION]
    assert proposal["form"]["properties"]["field_count"]["enum"] == list(range(2, formal.MAX_PARTS + 1))
    above = _compare(AMOUNT, ">", "weight")
    below = _compare(AMOUNT, "<", "weight")
    first = construction.lower(proposal, _construct(2, above))
    assert first == _express(RESULT, ("split_count(batch, '|', 2) != 2", NEGATIVE, f"{AMOUNT} > weight"))
    reference = _reference(first)
    assert reference("A|08", 10) == 4
    for batch, weight in [("A|08", 3), ("A", 10), ("A|08|X", 10), ("A|111", 120), ("A|٢", 10)]:
        with pytest.raises(ValueError):
            reference(batch, weight)
    alternative = _reference(construction.lower(proposal, _construct(3, below)))
    assert alternative("A|08|X", 3) == -10
    for batch, weight in [("A|08", 3), ("A|08|X", 10)]:
        with pytest.raises(ValueError):
            alternative(batch, weight)
    plain = {"outcome": "construct", "field_count": 2}
    assert construction.lower(proposal, plain) == construction.lower(proposal, _construct(2))
    assert _reference(construction.lower(proposal, plain))("A|08", 3) == -10


def test_guard_order_and_unique_authored_numeric_leaves():
    first = "component(batch,'|',0)"
    other_digit = f"not ascii_decimal({first}, 4)"
    original = _express(f"({AMOUNT} * {AMOUNT}) - integer({first})", [other_digit, NEGATIVE, VALIDATION, NEGATIVE])
    proposal = construction.offer(CURRENT, original)
    assert proposal["guidance"]["numeric_operands"] == [AMOUNT, f"integer({first})"]
    assert proposal["guidance"]["retained_digit_guards"] == [other_digit, NEGATIVE, NEGATIVE]
    assert proposal["form"]["properties"]["comparisons"]["maxItems"] == project_formula.MAX_GUARDS - 4
    equal, greater = _compare(AMOUNT, "==", f"integer({first})"), _compare(f"integer({first})", ">", AMOUNT)
    lowered = construction.lower(proposal, _construct(2, equal, greater))
    assert lowered["refuse_when"][1:] == [other_digit, NEGATIVE, NEGATIVE,
                                            f"{AMOUNT} == integer({first})", f"integer({first}) > {AMOUNT}"]
    assert lowered["result"] == original["result"]
    assert _reference(lowered)("9|11", 0) == 112


@pytest.mark.parametrize("current,selected", [
    (None, _express()), ({**CURRENT, "returns": "str"}, _express()), (CURRENT, None), (CURRENT, {}),
    (CURRENT, {**_express(), "outcome": "abstain"}), (CURRENT, {**_express(), "refuse_when": None}),
    ({**CURRENT, "inputs": {"invalid name": "str"}}, _express()), ({**CURRENT, "inputs": {"batch": "int"}}, _express()),
    (CURRENT, _express("")), (CURRENT, _express("weight - 2")), (CURRENT, _express(AMOUNT + " * other")),
    (CURRENT, _express(AMOUNT + " - 2147483648")), (CURRENT, _express(AMOUNT + " - -2147483649")),
    (CURRENT, _express(AMOUNT + " - size(batch)")), (CURRENT, _express(AMOUNT + " - batch")),
    (CURRENT, _express(AMOUNT + " / weight")), (CURRENT, _express("integer(batch)")),
    (CURRENT, _express("integer(component(batch, '|', 16))")), (CURRENT, _express(AMOUNT, [])),
    (CURRENT, _express(AMOUNT, [VALIDATION])), (CURRENT, _express(guards=[NEGATIVE, "weight < 2"])),
    (CURRENT, _express(guards=[NEGATIVE.replace(", 2)", ", 0)")])),
    (CURRENT, _express(guards=[NEGATIVE, NEGATIVE.replace(", 2)", ", 3)")])),
    (CURRENT, _express(guards=[NEGATIVE, VALIDATION.replace(", 2)", ", 3)")])),
    (CURRENT, _express(guards=[NEGATIVE, "not " + NEGATIVE])), (CURRENT, _express(guards=[NEGATIVE] * project_formula.MAX_GUARDS)),
    (CURRENT, _express(guards=[NEGATIVE, "not ascii_decimal(component(batch, '|', 0), 2)"])),
    (CURRENT, _express(AMOUNT + " - integer(component(batch, '|', 0))")),
    (CURRENT, _express(AMOUNT + " - integer(component(batch, ':', 1))")),
    ({**CURRENT, "inputs": {**CURRENT["inputs"], "other": "str"}}, _express(AMOUNT + " - integer(component(other, '|', 1))")),
])
def test_unsupported_previous_selections_leave_the_ordinary_path(current, selected):
    assert construction.offer(current, selected) is None


def _samples():
    comparison = _compare(AMOUNT, ">=", "weight")
    return [
        (_construct(2), True), (_construct(16, comparison), True), ({"outcome": "construct", "field_count": 2}, True),
        *((_construct(2, _compare("weight", op, "-2")), True) for op in ["==", "!=", "<", "<=", ">", ">="]),
        (_construct(1), False), (_construct(17), False), (_construct(True), False), (_construct("2"), False),
        (_construct(2, _compare("1", "<", AMOUNT)), False), (_construct(2, _compare(AMOUNT, "in", "weight")), False),
        (_construct(2, _compare("weight", "==", FIELD)), False), (_construct(2, {"left": AMOUNT}), False),
        (_construct(2, *[comparison] * 6), True), (_construct(2, *[comparison] * 7), False),
        ({**_construct(2), "result": "2"}, False), ({"outcome": "construct"}, False),
    ]


def test_lowering_refuses_choices_outside_the_individual_offer():
    proposal = construction.offer(CURRENT, _express())
    for value, expected in _samples():
        assert local_calls.matches(value, proposal["form"]) is expected, value
        if not expected:
            with pytest.raises(ValueError, match="project:invalid_guard_construction"):
                construction.lower(proposal, value)


def test_native_converter_accepts_only_the_offered_choices():
    probe = os.environ.get("UROBOROS_NATIVE_GRAMMAR_PROBE")
    if not probe:
        pytest.skip("Set UROBOROS_NATIVE_GRAMMAR_PROBE to the native character-grammar probe")
    cases = _samples()
    samples = [{"id": str(i), "json": json.dumps(value, ensure_ascii=False, separators=(",", ":"))}
               for i, (value, _) in enumerate(cases)]
    request = {"schema": construction.offer(CURRENT, _express())["form"], "samples": samples}
    done = subprocess.run([probe], input=json.dumps(request), capture_output=True, text=True, timeout=30, check=True)
    assert not done.stderr
    assert [(r["id"], r["accepted"]) for r in json.loads(done.stdout)["samples"]] == [
        (str(i), valid) for i, (_, valid) in enumerate(cases)]
