"""Framed prose reaches real contracts; missing meaning never becomes a fake test."""

import ast
import copy

import pytest

from uroboros.harness import authoring, premises, teaching
from uroboros.harness import contract as contracts

AUTHOR = {"kind": "model", "model": "tiny-local", "call": "read-brief"}
CONFIRMER = {"kind": "model", "model": "tiny-local", "call": "independent-read"}


def _spec(prose="The result is x plus 7.", name="offset", inputs=None):
    return {"path": "fresh_math.py", "doc": "Arithmetic from a new brief.", "functions": [
        {"name": name, "prose": prose, "inputs": {"x": "int"} if inputs is None else inputs}
    ]}


def _draft(spec=None):
    result = authoring.draft(_spec() if spec is None else spec, AUTHOR)
    assert result["outcome"] == "drafted", result["residuals"]
    return result["contract"]


def _confirm(contract):
    for qualname in contracts.call_order(contract):
        status, contract = premises.confirm(contract, qualname, "independent restatement review", CONFIRMER)
        assert status == "confirmed", status
    return contract


def _written(spec=None):
    result = authoring.finalize(_confirm(_draft(spec)))
    assert result["outcome"] == "written", result["residuals"]
    return result


def _fill(contract, qualname, expression):
    status, subtree = contracts.json_from_ast(ast.parse(expression, mode="eval").body)
    assert status == "ok"
    status, contract = contracts.fill(contract, qualname, {"holes": {"result": subtree}})
    assert status == "filled", status
    return contract


def _module(contract):
    status, source = contracts.render_module(contract)
    assert status == "ok", status
    namespace = {}
    exec(compile(source, contract["path"], "exec"), namespace)  # noqa: S102 — compiler output from authored test fixtures
    return namespace


def test_draft_retains_prose_trace_and_domain_without_inventing_confirmation_or_tests():
    spec = _spec("x is a non-negative integer. The result is x plus 7.")
    before = copy.deepcopy(spec)
    result = authoring.draft(spec, AUTHOR)
    assert spec == before
    assert result["outcome"] == "drafted"
    node = result["contract"]["body"][0]
    assert node["domain"] == "x >= 0"
    assert node["premises"]["relations"][0]["holds"] == "result == x + 7"
    assert node["premises"]["authored"] == AUTHOR
    assert node["premises"]["status"] == "proposed"
    assert "confirmation" not in node["premises"]
    assert node["intent_test"] == {"source": None, "covers": []}
    assert node["doc"]["operations"] == []
    assert contracts.contract_verdict(result["contract"]) != "ok"
    assert result["readings"][0]["trace"]["tokens"]
    assert result["readings"][0]["refused"] == []


@pytest.mark.parametrize("spec", [None, {}, [], _spec(inputs={}), _spec(inputs={"x": "number"}), _spec(inputs={"class": "int"})])
def test_empty_and_malformed_frames_are_refused(spec):
    result = authoring.draft(spec, AUTHOR)
    assert result["outcome"] == "refused"
    assert result["contract"] is None
    assert result["residuals"]


@pytest.mark.parametrize("path", ["../outside.py", "/tmp/outside.py", "a/../../outside.py", "mod-name.py", "class.py", "x.py/other.py", "nested\\escape.py", ""])
def test_unsafe_or_non_importable_paths_are_refused(path):
    result = authoring.draft({**_spec(), "path": path}, AUTHOR)
    assert result["residuals"][0]["code"] == "authoring:path"


def test_identity_and_duplicate_function_names_have_distinct_remedies():
    assert authoring.draft(_spec(), None)["residuals"][0]["code"] == "authoring:identity"
    spec = _spec()
    spec["functions"].append(copy.deepcopy(spec["functions"][0]))
    result = authoring.draft(spec, AUTHOR)
    assert result["residuals"][0]["code"] == "name_clash:offset"


def test_ambiguous_prose_preserves_refused_spans_and_does_not_admit_partial_claims():
    spec = _spec("The gross total is x plus y. The net total is x minus y. Return the total.", inputs={"x": "int", "y": "int"})
    result = authoring.draft(spec, AUTHOR)
    assert result["outcome"] == "refused"
    assert result["contract"] is None
    assert any(r["code"] == "semantics:anaphor_ambiguous" for r in result["residuals"])
    assert {"span": "the total", "why": "anaphor_ambiguous"} in result["readings"][0]["refused"]


def test_confirmation_must_come_from_an_independent_call_and_still_match():
    contract = _draft()
    status, unchanged = premises.confirm(contract, "offset", "self", AUTHOR)
    assert status == "premises:not_independent"
    assert unchanged == contract
    assert authoring.finalize(contract)["residuals"][0]["code"] == premises.UNCONFIRMED
    confirmed = _confirm(contract)
    confirmed["body"][0]["premises"]["relations"][0]["holds"] = "result == x + 8"
    assert authoring.finalize(confirmed)["residuals"][0]["code"] == premises.UNCONFIRMED


def test_unconditional_definition_leaves_only_expression_and_real_obligations():
    result = _written()
    contract = result["contract"]
    node = contract["body"][0]
    assert node["signature"] is None and node["code"] is None
    assert node["ast_template"]["holes"] == {"result": "expr"}
    assert node["ast_template"]["choices"] == {}
    assert "def test_" in node["intent_test"]["source"]
    assert any(c["category"] == "OUTPUT" for c in node["intent_test"]["covers"])
    assert any(c["category"] != "OUTPUT" for c in node["intent_test"]["covers"])
    assert contracts.contract_verdict(contract) == "ok"
    assert premises.authoring_gate(contract) == []
    assert result["derivations"][0]["kind"] == "definition"
    namespace = _module(_fill(contract, "offset", "x + 7"))
    assert [namespace["offset"](x) for x in [-19, 0, 91]] == [-12, 7, 98]


def test_finite_rules_fix_every_cell_and_survive_reseating():
    result = _written(_spec("If x is below 0, return -3. If x is at least 0, return 5."))
    contract = result["contract"]
    node = contract["body"][0]
    assert node["signature"] is not None and node["code"] is not None
    assert "ast_template" not in node
    assert result["derivations"][0]["kind"] == "finite_rules"
    assert result["derivations"][0]["premises"] == ["r1", "r2"]
    namespace = _module(contract)
    assert [namespace["offset"](x) for x in [-1, 0, 1]] == [-3, 5, 5]
    assert premises.state(contract, "offset") == "known"


def test_refusal_guards_are_fixed_and_open_expression_cannot_remove_them():
    spec = _spec("If text is without '=', it is refused with ValueError. Return the length of text.", name="measure", inputs={"text": "str"})
    result = _written(spec)
    contract = result["contract"]
    template = contract["body"][0]["ast_template"]
    assert template["code"][0]["_type"] == "If"
    assert template["code"][0]["body"][0]["_type"] == "Raise"
    namespace = _module(_fill(contract, "measure", "len(text)"))
    for text in ["", "abc"]:
        with pytest.raises(ValueError):
            namespace["measure"](text)
    assert namespace["measure"]("a=b") == 3
    assert result["derivations"][0]["kind"] == "refusal_definition"


def test_applications_derive_dependency_scope_and_confirmations_survive_reseating():
    spec = _spec("Return twice(x) plus 7.")
    spec["functions"].insert(0, {"name": "twice", "prose": "Return x times 2.", "inputs": {"x": "int"}})
    result = _written(spec)
    contract = result["contract"]
    assert contracts.call_order(contract) == ["offset.twice", "offset"]
    assert all(premises.state(contract, q) == "known" for q in contracts.call_order(contract))
    contract = _fill(contract, "offset.twice", "x * 2")
    contract = _fill(contract, "offset", "twice(x) + 7")
    assert _module(contract)["offset"](11) == 29


def test_shared_dependencies_and_recursive_applications_are_typed_tree_residuals():
    spec = _spec("Return twice(x) plus 7.")
    spec["functions"] += [
        {"name": "twice", "prose": "Return x times 2.", "inputs": {"x": "int"}},
        {"name": "other", "prose": "Return twice(x) minus 1.", "inputs": {"x": "int"}},
    ]
    result = authoring.draft(spec, AUTHOR)
    assert result["residuals"][0]["code"] == "combined_twice:twice"
    result = authoring.draft(_spec("Return offset(x)."), AUTHOR)
    assert result["residuals"][0]["code"] == "loop:offset"


def test_partial_definitions_are_a_named_residual():
    contract = _confirm(_draft(_spec("If x is below 0, return x plus 7.")))
    result = authoring.finalize(contract)
    assert result["residuals"][0]["code"] == "authoring:partial_definition"


def test_unexpressed_and_property_only_obligations_are_not_silently_lost():
    draft = _draft()
    draft["body"][0]["premises"]["unexpressed"] = [{"clause": "Use integer arithmetic only.", "held_by": "The implementation must be inspected."}]
    result = authoring.finalize(_confirm(draft))
    assert result["residuals"][0]["code"] == "authoring:unexpressed"
    draft = _draft()
    draft["body"][0]["premises"]["relations"][0]["holds"] = "result >= x"
    result = authoring.finalize(_confirm(draft))
    assert result["residuals"][0]["code"] == "authoring:unsupported_property"


def test_symbolic_refusal_is_not_emitted_as_an_undefined_python_guard():
    spec = _spec("Return twice(x) plus 7.")
    spec["functions"].insert(0, {"name": "twice", "prose": "Return x times 2.", "inputs": {"x": "int"}})
    draft = _draft(spec)
    draft["body"][0]["premises"]["relations"].append({
        "id": "refusal", "when": [], "holds": "(raised == 'ValueError') == refuses(twice, x)",
        "clause": "Refuse when the dependency refuses.",
    })
    confirmed = _confirm(draft)
    before = copy.deepcopy(confirmed)
    result = authoring.finalize(confirmed)
    assert confirmed == before
    assert result["outcome"] == "refused" and result["contract"] is None
    assert result["residuals"] == [{
        "function": "offset", "code": "authoring:scaffold_scope", "detail": "refuses",
    }]


def test_fixed_finite_output_does_not_bypass_the_existing_syntax_policy():
    result = authoring.draft(_spec("If x is below 0, return '__class__'. If x is at least 0, return 'ok'."), AUTHOR)
    assert result["outcome"] == "drafted", result["residuals"]
    result = authoring.finalize(_confirm(result["contract"]))
    assert result["outcome"] == "refused" and result["contract"] is None
    assert result["residuals"] == [{
        "function": "offset", "code": "authoring:scaffold_policy", "detail": ["text:__class__"],
    }]


def test_missing_draft_template_is_a_named_residual():
    contract = _confirm(_draft())
    contract["body"][0].pop("ast_template")
    result = authoring.finalize(contract)
    assert result["outcome"] == "refused"
    assert result["residuals"][0]["code"] == "authoring:draft"


def test_teaching_and_authoring_gate_failures_retain_their_codes(monkeypatch):
    contract = _confirm(_draft())
    with monkeypatch.context() as patch:
        patch.setattr(teaching, "derive", lambda *_: "teaching:nothing")
        result = authoring.finalize(contract)
        assert result["residuals"][0]["code"] == "teaching:nothing"
    finding = {"function": "offset", "code": "premises:intent_unsatisfied:test_value", "detail": "generated tests disagreed"}
    monkeypatch.setattr(premises, "authoring_gate", lambda _, **kwargs: [finding])
    result = authoring.finalize(contract)
    assert result["outcome"] == "refused" and result["contract"] is None
    assert result["residuals"] == [finding]


@pytest.mark.parametrize("draft", [None, {}, {"format": contracts.FORMAT, "body": [None], "path": "x.py"}, {"format": contracts.FORMAT, "body": [{}], "path": "../x.py"}])
def test_finalize_refuses_malformed_drafts_before_teaching(draft):
    result = authoring.finalize(draft)
    assert result["outcome"] == "refused" and result["contract"] is None
    assert result["residuals"]


def test_declared_result_survives_finalization_and_appears_on_the_confirmation_sheet():
    from uroboros.harness import confirmation

    for prose, inputs, result_type in [
        ("Return the length of label.", {"label": "str"}, "int"),
        ("If size is negative, return 'small'. Otherwise, return 'large'.", {"size": "int"}, "str"),
    ]:
        spec = _spec(prose=prose, inputs=inputs)
        spec["functions"][0]["returns"] = result_type
        draft = _draft(spec)
        assert draft["body"][0]["ast_template"]["signature"]["returns"]["id"] == result_type
        confirmed = _confirm(draft)
        compiled = premises.compile_premises(confirmed, "offset")
        sheet = confirmation.request(spec, spec, "offset", premises.restatement(compiled))["sheet"]
        assert sheet["declared_frames"][0]["returns"] == result_type
        assert sheet["supplied_intent"]["functions"][0]["returns"] == result_type
        finalized = authoring.finalize(confirmed)
        assert finalized["outcome"] == "written", finalized["residuals"]
        node = finalized["contract"]["body"][0]
        signature = node["ast_template"]["signature"] if "ast_template" in node else node["signature"]
        assert signature["returns"] == {"_type": "Name", "id": result_type, "ctx": "Load"}
    untyped = _spec()
    sheet = confirmation.request(untyped, untyped, "offset", "restated")["sheet"]
    assert "returns" not in sheet["supplied_intent"]["functions"][0]
    assert "returns" not in sheet["declared_frames"][0]


def test_annotation_with_contradictory_premise_decided_value_refuses_before_admission():
    spec = _spec()
    spec["functions"][0]["returns"] = "str"
    result = authoring.finalize(_confirm(_draft(spec)))
    assert result["outcome"] == "refused" and result["contract"] is None
    assert result["residuals"][0]["code"] == "teaching:return_type_mismatch"
    assert result["residuals"][0]["function"] == "offset"


def test_unsupported_explicit_returns_are_a_typed_refusal():
    for invalid in (None, [], "float", "any", True):
        spec = _spec()
        spec["functions"][0]["returns"] = invalid
        result = authoring.draft(spec, AUTHOR)
        assert result["residuals"][0]["code"] == "authoring:returns"
