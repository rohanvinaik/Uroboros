"""Closed coverage recipe wire at the actual local-call boundary, no inference."""

import json
from copy import deepcopy

import pytest

from tests.test_receiver_coverage import PROSE, SIGNATURES, _fresh_witnesses, _prepare, _seat
from uroboros.harness import local_calls, receiver_semantic_authoring


def test_stock_author_call_sends_a_closed_bounded_decoder_schema():
    valid = {"answer": {"decision": "propose", "witnesses": _fresh_witnesses()}}
    sent = []

    def chat(_endpoint, payload, _timeout, _api):
        sent.append(payload["format"])
        if len(sent) == 1:
            return json.dumps(valid), {"scripted": True}
        return '{"answer":{"decision":"confirm","reason":"Scripted."}}', {"scripted": True}

    result = receiver_semantic_authoring.seat(PROSE, SIGNATURES, "qwen3.5-4b", chat=chat, coverage=_prepare())
    assert result["outcome"] == "ready", result
    author_form, review_form = sent
    assert local_calls.matches(valid, author_form)
    assert local_calls.matches({"answer": {"decision": "dissent", "reason": "Not supported."}}, review_form)
    assert not local_calls.matches(valid, review_form)
    for item in (1.25, 2**31, "x" * 121, [[[1]]], list(range(9)), {"ref": "role"}):
        invalid = deepcopy(valid)
        invalid["answer"]["witnesses"][0]["steps"][-1]["expect_return"] = item
        assert not local_calls.matches(invalid, author_form), item
    for extra in ("contract", "policy", "citations", "authority", "experiments"):
        invalid = deepcopy(valid)
        invalid["answer"][extra] = {}
        assert not local_calls.matches(invalid, author_form), extra
    invalid = deepcopy(valid)
    invalid["answer"]["witnesses"][0]["steps"] += invalid["answer"]["witnesses"][0]["steps"] * 6
    assert not local_calls.matches(invalid, author_form)


def _additional_cases(*guards):
    return PROSE.replace('  Observe the following state', ''.join(f'  {guard}\n' for guard in guards)
                         + '  Observe the following state')


def test_duplicate_covered_case_labels_are_refused_instead_of_collapsing_rows():
    prose = _additional_cases('If route is "next", return False.')
    coverage = _prepare(prose)
    assert len(coverage["review_needed"]["obligations"]) == 2
    [row] = _fresh_witnesses()
    result, calls = _seat([row, deepcopy(row)], prose, receipt=coverage)
    assert result["code"] == "receiver_semantic_authoring:duplicate_case", result
    assert len(calls) == 1 and "document" not in result


def test_missing_cases_cannot_be_partly_compiled_when_the_bound_is_reached():
    prose = _additional_cases(*(f'If route is "{i}", return False.' for i in range(4)))
    receipt = _prepare(prose)
    assert receipt["code"] == "receiver_coverage:bounded"
    assert receipt["limits"][-1]["code"] == "receiver_coverage:review_case_bound"
    assert "review_needed" not in receipt and "prepared" not in receipt


@pytest.mark.parametrize("assertion", ["unknown_method", "duplicate_source", "nonterminal_contrast", "uncited_contrast"])
def test_recipe_refuses_bad_grounding_before_review(assertion):
    rows = _fresh_witnesses()
    [row] = rows
    if assertion == "unknown_method":
        row["steps"][1]["method"] = "_private"
        code = "call:schema_violation"
    elif assertion == "duplicate_source":
        row["steps"][1]["source_lines"] = [4, 4]
        code = "source"
    elif assertion == "nonterminal_contrast":
        row["contrast_point"] = row["observed_point"]
        code = "no_grounded_alternative"
    else:
        row.update(contrast_point=0, required_point=1, observed_point=2)
        row["steps"].insert(0, {"method": "count", "args": [], "source_lines": [2], "expect_return": 0})
        code = "source"
    result, calls = _seat(rows)
    assert result["code"] == "receiver_semantic_authoring:" + code, result
    assert len(calls) == 1 and "document" not in result
