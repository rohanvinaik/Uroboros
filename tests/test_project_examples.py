"""Only confirmed and premise-decided string calls can witness a public command."""

import ast
from copy import deepcopy

import pytest

from tests.test_module_layout import node, unit_for
from uroboros.harness import contract, detective, project_examples, teaching


def entry(*, rules=(), relations=()):
    root = node("measure", "return 'candidate answer'")
    root["premises"].update(rules=list(rules), relations=list(relations))
    return unit_for(root)


def rule(identifier, text, outcome):
    return {"id": identifier, "when": [["text", "==", text]], "then": outcome, "clause": "Decide this input."}


def relation(identifier, holds):
    return {"id": identifier, "when": [], "holds": holds, "clause": "Obligation over supplied text."}


@pytest.fixture
def sandbox():
    if detective.sandbox_state() != "sandboxed":
        pytest.skip("Confirmed premise examples run in Detective's sandbox")


def test_real_derived_rules_keep_each_exact_sign_type_and_origin(sandbox):
    rules = [rule("number", "one", "returns:1"), rule("literal", "code", "returns:'1'"),
             rule("refusal", "bad", "raises:ValueError")]
    unit = entry(rules=rules)
    result = project_examples.examples(unit, "measure")
    assert result["outcome"] == "ready", result
    assert result["cases"] == [
        {"argument": "one", "kind": "returns", "value": 1},
        {"argument": "code", "kind": "returns", "value": "1"},
        {"argument": "bad", "kind": "raises", "name": "ValueError"},
    ]
    assert result["origins"] == [{"argument": s, "premises": [p]} for s, p in (("one", "number"), ("code", "literal"), ("bad", "refusal"))]
    assert result["refusal_evidence"] == "present"
    assert result["omissions"]["teaching_undecided"] > 0
    assert len(result["digest"]) == 64
    changed = deepcopy(unit)
    changed["body"][0]["code"] = contract.json_from_ast(ast.parse("raise RuntimeError()").body)[1]
    assert project_examples.examples(changed, "measure") == result


def test_definitions_and_refusals_supply_bounded_shared_cases(sandbox):
    unit = entry(relations=[
        relation("empty", "(raised == 'ValueError') == (text == '')"),
        relation("count", "result == len(text)"),
    ])
    result = project_examples.examples(unit, "measure")
    assert result["outcome"] == "ready", result
    returns = [row for row in result["cases"] if row["kind"] == "returns"]
    assert len(returns) == 3 and len({row["value"] for row in returns}) == 3
    assert all(row["value"] == len(row["argument"]) for row in returns)
    assert [row for row in result["cases"] if row["kind"] == "raises"] == [{"argument": "", "kind": "raises", "name": "ValueError"}]
    assert result["omissions"]["selection_budget"] and result["omissions"]["nondeciding_beside"]


def test_properties_and_beside_refusal_cannot_create_success(sandbox):
    unit = entry(relations=[relation("property", "raised is not None or result >= 0"),
                            relation("empty", "(raised == 'ValueError') == (text == '')")])
    result = project_examples.examples(unit, "measure")
    assert result["outcome"] == "refused" and result["code"] == "project:examples_no_success", result
    assert result["cases"] == [{"argument": "", "kind": "raises", "name": "ValueError"}]
    assert result["omissions"]["nondeciding_holds"] and result["omissions"]["nondeciding_beside"]


@pytest.mark.parametrize("incompatible", ["returns:True", "returns:1.0", "raises:TypeError"])
def test_known_incompatible_outcomes_cannot_hide_behind_one_usable_return(sandbox, incompatible):
    unit = entry(rules=[rule("ok", "one", "returns:1"), rule("other", "other", incompatible)])
    result = project_examples.examples(unit, "measure")
    assert result["code"] == "project:examples_incompatible_outcome", result
    assert result["omissions"]["incompatible_outcome"] > 0


def test_unavailable_refusal_and_unsupported_arguments_have_separate_signs(sandbox):
    unit = entry(rules=[rule("ok", "one", "returns:1"), rule("null", "\0", "raises:ValueError")])
    result = project_examples.examples(unit, "measure")
    assert result["outcome"] == "ready" and result["refusal_evidence"] == "none_usable", result
    assert result["omissions"]["unavailable_argv"] == 1


def test_unconfirmed_entry_and_missing_function_have_specific_residuals(sandbox):
    unit = entry(rules=[rule("ok", "one", "returns:1")])
    assert project_examples.examples(unit, "other")["code"] == "project:examples_entry"
    unit["body"][0]["premises"]["confirmation"]["restatement"] = "0" * 64
    result = project_examples.examples(unit, "measure")
    assert result["code"] == "project:examples_teaching" and result["detail"] == "premises:unconfirmed"
    assert not result["cases"]


def test_broken_or_duplicate_teaching_decisions_do_not_become_new_oracles(sandbox, monkeypatch):
    unit = entry(rules=[rule("ok", "one", "returns:1")])
    taught = teaching.derive(unit, "measure")
    first = taught["tests"][0]["cases"][0]
    taught["tests"][0]["cases"].append({**first, "value": "'1'"})
    monkeypatch.setattr(teaching, "derive", lambda *_: taught)
    assert project_examples.examples(unit, "measure")["code"] == "project:examples_conflicting_outcomes"
    taught["tests"][0]["cases"] = [{**first, "value": "unknown()"}]
    assert project_examples.examples(unit, "measure")["code"] == "project:examples_invalid_teaching_case"


def test_declared_type_checks_even_a_teaching_case_outside_the_smoke_selection(sandbox):
    unit = entry(rules=[rule("one", "a", "returns:1"), rule("two", "b", "returns:2"),
                        rule("three", "c", "returns:3"), rule("wrong", "d", "returns:'4'")])
    legacy = project_examples.examples(unit, "measure")
    assert legacy["outcome"] == "ready" and [c["value"] for c in legacy["cases"]] == [1, 2, 3]
    typed = project_examples.examples(unit, "measure", return_type="int")
    assert typed["code"] == "project:examples_return_type_mismatch"
    witness = typed["finding"]["counterexample"]
    assert witness["call"] == {"args": ["'d'"], "kwargs": {}} and witness["expected_type"] == "int" and witness["decided_type"] == "str"
    assert witness["premise"] == "wrong"


@pytest.mark.parametrize(("outcome", "decided"), [("returns:True", "bool"), ("returns:1.0", "float"), ("returns:'0'", "str")])
def test_even_an_argv_unrepresentable_argument_can_disprove_the_callable_type(sandbox, outcome, decided):
    unit = entry(rules=[rule("ok", "one", "returns:1"), rule("null", "\0", outcome)])
    result = project_examples.examples(unit, "measure", return_type="int")
    assert result["code"] == "project:examples_return_type_mismatch"
    witness = result["finding"]["counterexample"]
    assert witness["premise"] == "null" and witness["decided_type"] == decided


def test_declared_type_needs_an_actual_success_and_is_not_a_return_oracle(sandbox):
    unit = entry(rules=[rule("refusal", "bad", "raises:ValueError")])
    result = project_examples.examples(unit, "measure", return_type="int")
    assert result["code"] == "project:examples_no_success"
    assert result["cases"] == [{"argument": "bad", "kind": "raises", "name": "ValueError"}]
