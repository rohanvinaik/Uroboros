"""Fixed-prefix witnesses prune designs without generalizing failed fills."""

from __future__ import annotations

import ast
import copy
import json

import pytest

from uroboros.harness import (
    archetypes,
    contract,
    design,
    premises,
    scaffold_applicability,
)


def unit(*, domain="isinstance(text, str)", input_kind="str", permits_exception=False):
    parsed = ast.parse("def f(text: str) -> int:\n    pass").body[0]
    assert isinstance(parsed, ast.FunctionDef)
    signature = {"args": contract.json_from_ast(parsed.args)[1],
                 "returns": contract.json_from_ast(parsed.returns)[1], "decorator_list": []}
    relation = "(raised == 'ValueError') == True" if permits_exception else "result == len(text)"
    node = {
        "function": "f", "doc": {"prose": "Return the length of text.",
                                 "operations": [{"category": "BOUNDARY", "what": "Return the string length."}]},
        "intent_test": {"source": "def test_f():\n    assert f('a') == 1\n",
                        "covers": [{"category": "BOUNDARY"}], "never": [{"category": "OUTPUT", "operator": "none"}]},
        "objects": [], "combines": [], "signature": None, "code": None, "domain": domain,
        "ast_template": {"signature": signature, "code": {"$slot": "body"}, "choices": {}, "holes": {"body": "body"}},
        "premises": {"status": "proposed", "inputs": {"text": input_kind},
                     "authored": {"kind": "model", "model": "fixture-author", "call": "authored"},
                     "relations": [{"id": "definition", "when": [], "holds": relation,
                                    "clause": "Synthetic test obligation."}]},
    }
    form = {"format": contract.FORMAT, "path": "fixture.py", "doc": "Synthetic applicability fixture.",
            "imports": [], "objects": [], "test_imports": ["from fixture import f"], "body": [node]}
    status, seated = contract.seat_contract(form)
    assert status == "ok" and contract.contract_verdict(seated) == "ok"
    status, confirmed = premises.confirm(seated, "f", "Independent test fixture",
                                         {"kind": "model", "model": "fixture-confirmer", "call": "confirmed"})
    assert status == "confirmed"
    return confirmed


def scan(supplied):
    node = supplied["body"][0]
    status, template = archetypes.expand({"name": "scan_merge", "params": {"items": "text", "fields": ["left", "right"]}}, node)
    assert status == "expanded"
    template["signature"] = copy.deepcopy(node["ast_template"]["signature"])
    return template


def test_real_decider_contradiction_is_a_structural_warrant_not_an_observation():
    supplied = unit()
    template = scan(supplied)
    before = copy.deepcopy((supplied, template))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "ruled_out"
    assert result["code"] == "scaffold:fixed_unpack_contradiction"
    warrant = result["warrant"]
    assert warrant["standing"] == "structural_derivation"
    assert warrant["record"]["call"] == "f(text='a')"
    assert warrant["record"]["observed"] == {"raises": "ValueError"}
    assert warrant["prefix"] == {"parameter": "text", "width": 2, "path": ["code", 0, "target"]}
    assert warrant["check"] == "checked"
    assert warrant["judgment"]["verdict"] == "contradicts:relation:definition"
    assert warrant["judgment"]["expected"] == "1"
    assert (supplied, template) == before


@pytest.mark.parametrize("domain,status,code", [
    ("len(text) == 0", "not_ruled_out", "witness_outside_domain"),
    ("text == 'another permitted string'", "not_ruled_out", "witness_outside_domain"),
    ("missing_name == 1", "unresolved", "domain_unknown"),
    ("1", "unresolved", "domain_unknown"),
])
def test_domain_must_admit_this_exact_witness(monkeypatch, domain, status, code):
    supplied = unit(domain=domain)
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No judgment for an unadmitted witness"))
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert (result["status"], result["code"]) == (status, "scaffold:" + code)
    assert result["warrant"] is None


def test_missing_domain_has_no_invented_full_domain():
    supplied = unit()
    del supplied["body"][0]["domain"]
    # Reconfirm the changed declaration; the domain itself remains absent.
    status, supplied = premises.confirm(supplied, "f", "Independent fixture without a domain",
                                        {"kind": "model", "model": "fixture-confirmer", "call": "no-domain"})
    assert status == "confirmed"
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert result["status"] == "unresolved" and result["code"] == "scaffold:domain_unknown"


def test_permitted_exception_does_not_rule_out_scaffold():
    supplied = unit(permits_exception=True)
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert result["status"] == "not_ruled_out"
    assert result["code"] == "scaffold:witness_not_contradicted"
    assert not result["warrant"]["judgment"]["verdict"].startswith("contradicts:")


@pytest.mark.parametrize("kind", ["list", "tuple", "any", {"enum": ["a", "b"]}])
def test_collection_element_width_and_unknown_input_types_are_not_invented(monkeypatch, kind):
    supplied = unit(input_kind=kind)
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No judgment for unknown shape"))
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert result["status"] == "unresolved" and result["code"] == "scaffold:input_shape_unknown"


@pytest.mark.parametrize("change", ["leading_hole", "iterable_hole", "scalar_target", "preceding_statement", "other_parameter"])
def test_holes_and_unsupported_prefixes_cannot_borrow_fixed_unpack_proof(monkeypatch, change):
    supplied = unit()
    template = scan(supplied)
    if change == "leading_hole":
        template["code"].insert(0, {"$slot": "prefix"})
        template["holes"]["prefix"] = "body"
    elif change == "iterable_hole":
        template["code"][0]["iter"] = {"$slot": "fresh"}
    elif change == "scalar_target":
        template["code"][0]["target"] = {"_type": "Name", "id": "left", "ctx": "Store"}
    elif change == "preceding_statement":
        template["code"].insert(0, {"_type": "Pass"})
    else:
        template["code"][0]["iter"]["id"] = "other"
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No judgment without a structural proof"))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "unresolved"


def test_single_character_iteration_and_scalar_fold_remain_available():
    supplied = unit()
    schema = design.choice_form(supplied, "f")
    assert isinstance(schema, dict)
    assert {"shape": "fold", "params": {"items": "text", "item": 1, "initial": "zero"}} in schema["enum"]
    assert {"shape": "search_first", "params": {"items": "text", "item": 1, "missing": "none"}} in schema["enum"]
    assert {"shape": "scan_merge", "params": {"items": "text", "fields": 2}} not in schema["enum"]


@pytest.mark.parametrize("change", ["stale_confirmation", "changed_signature", "multiple_args", "default"])
def test_unknown_or_changed_frame_does_not_exclude(monkeypatch, change):
    supplied = unit()
    template = scan(supplied)
    node = supplied["body"][0]
    if change == "stale_confirmation":
        node["premises"]["relations"][0]["holds"] = "result == 2"
    elif change == "changed_signature":
        template["signature"]["returns"] = None
    elif change == "multiple_args":
        node["ast_template"]["signature"]["args"]["args"].append({"arg": "other"})
        template["signature"] = copy.deepcopy(node["ast_template"]["signature"])
    else:
        node["ast_template"]["signature"]["args"]["defaults"] = [{"_type": "Constant", "value": "a"}]
        template["signature"] = copy.deepcopy(node["ast_template"]["signature"])
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No judgment for changed authority/frame"))
    assert scaffold_applicability.assess(supplied, "f", template)["status"] == "unresolved"


@pytest.mark.parametrize("unit_value,template", [(None, None), ({}, {}), ([], {}), ({"body": None}, {}), ({1: "coerced"}, {})])
def test_malformed_inputs_return_named_residuals(unit_value, template):
    result = scaffold_applicability.assess(unit_value, "f", template)
    assert result["status"] == "unresolved" and result["code"].startswith("scaffold:")


def test_unavailable_premise_worker_never_becomes_an_exclusion(monkeypatch):
    supplied = unit()
    monkeypatch.setattr(premises, "decide_records", lambda *args: ("relations_failed:timeout", {}))
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert result["status"] == "unresolved"
    assert result["warrant"]["check"] == "relations_failed:timeout"


@pytest.mark.parametrize("verdict", ["cannot_tell", "spec_conflict", "not_entailed", "outside_domain"])
def test_unresolved_destination_judgment_stays_named(monkeypatch, verdict):
    supplied = unit()
    monkeypatch.setattr(premises, "decide_records", lambda *args: ("checked", {"scaffold_witness": {"verdict": verdict}}))
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert result["status"] == "unresolved" and result["code"] == "scaffold:judgment_undecided"
    assert result["warrant"]["judgment"]["verdict"] == verdict


def test_owned_object_initializer_precedes_code_and_blocks_prefix_warrant(monkeypatch):
    supplied = unit()
    supplied["body"][0]["objects"] = [{"object": "state", "intent": "1 / 0", "doc": "Earlier initialization.",
                                       "value": None, "used_by": []}]
    assert contract.contract_verdict(supplied) == "ok"
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Initializer runs before code[0]"))
    result = scaffold_applicability.assess(supplied, "f", scan(supplied))
    assert result["status"] == "unresolved" and result["code"] == "scaffold:frame_unsupported"


def test_basis_binds_template_and_authority_even_when_both_witnesses_contradict():
    supplied = unit()
    template = scan(supplied)
    first = scaffold_applicability.assess(supplied, "f", template)
    changed = copy.deepcopy(template)
    changed["code"][0]["target"]["elts"].append({"_type": "Name", "id": "third", "ctx": "Store"})
    second = scaffold_applicability.assess(supplied, "f", changed)
    assert first["status"] == second["status"] == "ruled_out"
    assert first["basis"] != second["basis"]


def test_two_different_fills_share_the_same_fixed_prefix_witness():
    supplied = unit()
    supplied["body"][0]["ast_template"] = scan(supplied)
    warrants = []
    for invalid in ("False", "True"):
        expressions = {"invalid": invalid, "empty": "False", "joins": "False",
                       "extended": "(left, right)", "fresh": "(left, right)"}
        reply = {"holes": {name: contract.json_from_ast(ast.parse(source, mode="eval").body)[1]
                           for name, source in expressions.items()}}
        status, filled = contract.fill(supplied, "f", reply)
        assert status == "filled"
        result = scaffold_applicability.assess(filled, "f", filled["body"][0]["ast_template"])
        assert result["status"] == "ruled_out"
        warrants.append(result["warrant"])
    assert warrants[0] == warrants[1]


def test_direct_apply_cannot_bypass_selection_filter_and_reconstruct_remains_structural():
    supplied = unit()
    before = copy.deepcopy(supplied)
    result = design.apply(supplied, "f", {"shape": "scan_merge", "params": {"items": "text", "fields": 2}})
    assert result["outcome"] == "refused" and result["contract"] is None
    assert result["residuals"][0]["code"] == "scaffold:fixed_unpack_contradiction"
    assert result["residuals"][0]["exclusions"][0]["selection"]["params"] == {"items": "text", "fields": 2}
    assert supplied == before
    legacy = copy.deepcopy(supplied)
    context = design._context(legacy, "f")
    archetype = design._parameters({"shape": "scan_merge", "params": {"items": "text", "fields": 2}}, context)
    status, template = archetypes.expand(archetype, legacy["body"][0])
    assert status == "expanded"
    template["signature"] = copy.deepcopy(legacy["body"][0]["ast_template"]["signature"])
    legacy["body"][0].update(archetype=archetype, ast_template=template)
    assert isinstance(design.binding_scaffold(legacy, "f"), dict)


def test_real_propose_wire_excludes_only_warranted_exact_selections():
    supplied = unit()
    seen = []

    def chat(endpoint, payload, timeout_s, api="openai"):
        seen.append(copy.deepcopy(payload))
        return json.dumps({"answer": {"shape": "abstain", "params": {}}}), {}

    result = design.propose(supplied, "f", {"why": "decompose"}, contract.LINE_MODEL, chat=chat)
    assert len(seen) == 1 and result["call"]["outcome"] == "admitted"
    assert result["residuals"][0]["code"] == "design:abstained"
    context = json.loads(seen[0]["messages"][0]["content"])
    excluded = [row for row in context["exclusions"] if "applicability" in row]
    assert excluded and all(row["applicability"]["status"] == "ruled_out" for row in excluded)
    forbidden = {"shape": "scan_merge", "params": {"items": "text", "fields": 2}}
    assert any(row["selection"] == forbidden for row in excluded)
    wire_schema = seen[0].get("format") or seen[0]["response_format"]["json_schema"]["schema"]
    assert forbidden not in wire_schema["properties"]["answer"]["enum"]
    assert {"shape": "fold", "params": {"items": "text", "item": 1, "initial": "zero"}} in wire_schema["properties"]["answer"]["enum"]


def entry_template(supplied, kind="expr"):
    """A fixed first unpacking loop with one deliberately unrestricted later cell."""
    statements = contract.json_from_ast(ast.parse("for left, right in text:\n    pass\nreturn 0").body)[1]
    if kind == "body":
        statements[0]["body"] = {"$slot": "open"}
    elif kind == "stmt":
        statements[0]["body"] = [{"$slot": "open"}]
    else:
        statements[1]["value"] = {"$slot": "open"}
    return {"signature": copy.deepcopy(supplied["body"][0]["ast_template"]["signature"]),
            "code": statements, "choices": {}, "holes": {"open": kind}}


@pytest.mark.parametrize("kind", ["stmt", "body"])
@pytest.mark.parametrize("yield_source", ["yield 1", "yield from [1]"])
def test_generator_capable_statement_holes_prevent_prefix_warrant(monkeypatch, kind, yield_source):
    supplied = unit()
    template = entry_template(supplied, kind)
    supplied["body"][0]["ast_template"] = template
    statements = ast.parse(yield_source).body
    fragment = statements if kind == "body" else statements[0]
    reply = {"holes": {"open": contract.json_from_ast(fragment)[1]}}
    status, filled = contract.fill(supplied, "f", reply)
    assert status == "filled"
    code, definition = contract._function_def(filled["body"][0], "f")
    assert code == "ok" and any(isinstance(node, (ast.Yield, ast.YieldFrom)) for node in ast.walk(definition))
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No exception record for generator-capable entry"))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "unresolved" and result["code"] == "scaffold:hole_scope_unsupported"
    assert result["warrant"] is None


@pytest.mark.parametrize("yield_source", ["(yield 1)", "(yield from [1])", "(yield 1) == 1"])
def test_expression_root_kind_does_not_prevent_nested_generator_effect(monkeypatch, yield_source):
    supplied = unit()
    template = entry_template(supplied)
    if yield_source.endswith("== 1"):
        template["results"] = {"open": "condition"}
    supplied["body"][0]["ast_template"] = template
    reply = {"holes": {"open": contract.json_from_ast(ast.parse(yield_source, mode="eval").body)[1]}}
    status, _filled = contract.fill(supplied, "f", reply)
    assert status == "filled"
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Result-kind filtering cannot prove eager entry"))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "unresolved" and result["code"] == "scaffold:generator_possible"
    assert result["warrant"] is None


@pytest.mark.parametrize("constructor", ["Yield", "YieldFrom"])
def test_allowing_either_generator_constructor_is_unresolved(monkeypatch, constructor):
    supplied = unit()
    template = entry_template(supplied)
    template["syntax"] = {"expr": ["Constant", constructor]}
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("An allowed generator constructor defeats entry proof"))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "unresolved" and result["code"] == "scaffold:generator_possible"


@pytest.mark.parametrize("yield_source", ["yield 1", "yield from [1]"])
@pytest.mark.parametrize("location", ["fixed_after", "unreachable", "choice"])
def test_fixed_and_finite_choice_generators_cannot_hide_after_prefix(monkeypatch, yield_source, location):
    supplied = unit()
    template = scan(supplied)
    statement = contract.json_from_ast(ast.parse(yield_source).body[0])[1]
    if location == "unreachable":
        statement = {"_type": "If", "test": {"_type": "Constant", "value": False}, "body": [statement]}
    if location == "choice":
        template["choices"] = {"later": {"ordinary": {"_type": "Pass"}, "generator": statement}}
        template["code"].append({"$slot": "later"})
    else:
        template["code"].append(statement)
    assert contract._expand_template(template, None)[0] == "expanded"
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Later fixed syntax still changes function entry"))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "unresolved" and result["code"] == "scaffold:generator_possible"
    assert result["warrant"] is None


@pytest.mark.parametrize("kind", ["Global", "Nonlocal"])
def test_fixed_later_binding_declarations_are_outside_initial_reader(monkeypatch, kind):
    supplied = unit()
    template = scan(supplied)
    template["code"].append({"_type": kind, "names": ["text"]})
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Unsupported whole-function binding effect"))
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "unresolved" and result["code"] == "scaffold:binding_scope_unsupported"


def test_recursive_catalogue_grammar_still_warrants_eager_entry(monkeypatch):
    supplied = unit()
    template = scan(supplied)
    _status, _holes, excluded, _results = contract._template_rules(template)
    assert {"Yield", "YieldFrom"} <= set(excluded)
    for expression in ("(yield 1)", "(yield from [1])", "(yield 1) == 1"):
        encoded = contract.json_from_ast(ast.parse(expression, mode="eval").body)[1]
        assert contract.ast_from_json(encoded, "expr", exclude=excluded)[0] != "ok"
    seen = []

    def decide(*args):
        seen.append(args[-1])
        return "checked", {"scaffold_witness": {"verdict": "contradicts:relation:fixture"}}

    monkeypatch.setattr(premises, "decide_records", decide)
    result = scaffold_applicability.assess(supplied, "f", template)
    assert result["status"] == "ruled_out" and len(seen) == 1
    assert seen[0] == [result["warrant"]["record"]]
    assert scaffold_applicability.POLICY["format"] == "uroboros.scaffold-applicability/3"
