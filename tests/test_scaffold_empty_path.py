"""Empty-input structural derivations do not borrow meaning from annotations."""

from __future__ import annotations

import ast
import copy

import pytest

from uroboros.harness import archetypes, contract, premises, scaffold_applicability

DOMAIN = (
    "isinstance(intervals, list) and all(isinstance(pair, tuple) for pair in intervals) and "
    "all(isinstance(lo, int) and not isinstance(lo, bool) and isinstance(hi, int) and "
    "not isinstance(hi, bool) and 0 <= lo <= hi <= 12 for lo, hi in intervals)"
)
DEFINITION = "result == sum(any(lo <= i < hi for lo, hi in intervals) for i in range(12))"


def expression(source):
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


def statements(source):
    return contract.json_from_ast(ast.parse(source).body)[1]


def covered_unit(*, domain=DOMAIN, relation=DEFINITION, return_kind="int", shape=True):
    """Self-contained construction02 frame, domain, relations and scan_merge shape."""
    parsed = ast.parse(f"def covered_length(intervals: list) -> {return_kind}:\n    pass").body[0]
    signature = {"args": contract.json_from_ast(parsed.args)[1],
                 "returns": contract.json_from_ast(parsed.returns)[1], "decorator_list": []}
    relations = [{"id": "definition", "when": [], "holds": relation,
                  "clause": "The result is exactly the stated mathematical value."}]
    if shape:
        relations.append({"id": "shape", "when": [],
                          "holds": "raised is not None or (isinstance(result, int) and not isinstance(result, bool))",
                          "clause": "Return the exact stated Python result types."})
    relations.append({"id": "unchanged", "when": [], "holds": "after.intervals == intervals",
                      "clause": "Do not modify the input list."})
    empty_result = "[]" if relation == "result == intervals" else "0"
    node = {
        "function": "covered_length", "doc": {"prose": f"Follow the mathematical definition; empty input returns {empty_result}.",
            "operations": [{"category": "BOUNDARY", "what": "Follow the mathematical definition."}]},
        "intent_test": {"source": f"def test_covered_length():\n    assert covered_length([]) == {empty_result}\n",
                        "covers": [{"category": "BOUNDARY"}], "never": [{"category": "OUTPUT", "operator": "none"}]},
        "objects": [], "combines": [], "signature": None, "code": None, "domain": domain,
        "ast_template": {"signature": signature, "code": {"$slot": "body"}, "choices": {}, "holes": {"body": "body"}},
        "premises": {"status": "proposed", "inputs": {"intervals": "list"}, "relations": relations,
                     "authored": {"kind": "model", "model": "fixture-author", "call": "authored"}},
    }
    archetype = {"name": "scan_merge", "params": {"args": ["intervals"], "items": "intervals", "fields": ["design_fields_0", "design_fields_1"]}}
    status, template = archetypes.expand(archetype, node)
    assert status == "expanded"
    template["signature"] = signature
    node.update(ast_template=template)
    form = {"format": contract.FORMAT, "path": "covered_length.py", "doc": "Empty-path applicability fixture.",
            "imports": [], "objects": [], "test_imports": ["from covered_length import covered_length"], "body": [node]}
    status, seated = contract.seat_contract(form)
    assert status == "ok" and contract.contract_verdict(seated) == "ok"
    seated["body"][0]["archetype"] = archetype
    status, confirmed = premises.confirm(seated, "covered_length", "Independent fixture confirmation",
                                         {"kind": "model", "model": "fixture-confirmer", "call": "confirmed"})
    assert status == "confirmed"
    return confirmed


def assess(supplied, template=None):
    return scaffold_applicability.assess(supplied, "covered_length", template or supplied["body"][0]["ast_template"])


def test_recorded_empty_path_has_a_fresh_structural_contradiction():
    supplied = covered_unit()
    before = copy.deepcopy(supplied)
    result = scaffold_applicability.assess(supplied, "covered_length", supplied["body"][0]["ast_template"])
    assert (result["status"], result["code"]) == ("ruled_out", "scaffold:fixed_empty_path_contradiction")
    warrant = result["warrant"]
    assert warrant["standing"] == "structural_derivation"
    assert warrant["input_type"] == "list" and warrant["domain_result"] is True
    assert warrant["record"] == {"id": "scaffold_witness", "call": "covered_length(intervals=[])", "observed": {"returns": "[]"}}
    assert [step["step"] for step in warrant["trace"]] == ["empty_loop", "assign", "empty_loop", "return"]
    assert [step["iterable"] for step in warrant["trace"] if step["step"] == "empty_loop"] == ["parameter", "builtin_sorted_parameter"]
    assert warrant["trace"][-1] == {"path": ["code", 3], "step": "return", "value": "[]"}
    assert warrant["check"] == "checked" and warrant["judgment"]["verdict"].startswith("contradicts:")
    assert warrant["judgment"]["expected"] == "0"
    assert supplied == before


def test_list_returning_scan_merge_is_not_excluded_even_with_integer_annotation():
    supplied = covered_unit(relation="result == intervals", shape=False)
    result = scaffold_applicability.assess(supplied, "covered_length", supplied["body"][0]["ast_template"])
    assert result["status"] == "not_ruled_out"
    assert result["code"] == "scaffold:witness_not_contradicted"
    assert result["warrant"]["judgment"]["verdict"] == "entailed"


@pytest.mark.parametrize("domain,status,code", [
    ("len(intervals) > 0", "not_ruled_out", "witness_outside_domain"),
    ("False", "not_ruled_out", "witness_outside_domain"),
    ("1", "unresolved", "domain_unknown"),
    ("missing_name == 0", "unresolved", "domain_unknown"),
])
def test_empty_witness_requires_exact_domain_true(monkeypatch, domain, status, code):
    supplied = covered_unit(domain=domain)
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No judgment without admitted witness"))
    result = assess(supplied)
    assert (result["status"], result["code"]) == (status, "scaffold:" + code)
    assert result["warrant"] is None


@pytest.mark.parametrize("verdict", ["cannot_tell", "spec_conflict", "not_entailed", "outside_domain"])
def test_undecided_empty_path_judgment_is_not_an_exclusion(monkeypatch, verdict):
    supplied = covered_unit()
    monkeypatch.setattr(premises, "decide_records", lambda *args: ("checked", {"scaffold_witness": {"verdict": verdict}}))
    result = assess(supplied)
    assert (result["status"], result["code"]) == ("unresolved", "scaffold:judgment_undecided")
    assert result["warrant"]["judgment"]["verdict"] == verdict


def test_changed_return_rechecks_the_actual_value_and_basis():
    supplied = covered_unit()
    first = assess(supplied)
    changed = copy.deepcopy(supplied["body"][0]["ast_template"])
    changed["code"][-1]["value"] = expression("0")
    second = scaffold_applicability.assess(supplied, "covered_length", changed)
    assert first["status"] == "ruled_out" and second["status"] == "not_ruled_out"
    assert second["warrant"]["record"]["observed"] == {"returns": "0"}
    assert second["basis"] != first["basis"]


def test_false_return_is_not_the_integer_zero():
    supplied = covered_unit()
    template = supplied["body"][0]["ast_template"]
    template["code"][-1]["value"] = expression("False")
    result = scaffold_applicability.assess(supplied, "covered_length", template)
    assert result["status"] == "ruled_out"
    assert result["warrant"]["record"]["observed"] == {"returns": "False"}
    assert result["warrant"]["judgment"]["verdict"] == "contradicts:relation:definition"


@pytest.mark.parametrize("change", ["return_hole", "assignment_hole", "unknown_name", "call", "loop_else", "effect", "nonempty_iterable"])
def test_reached_unknown_paths_never_borrow_skipped_holes(monkeypatch, change):
    supplied = covered_unit()
    template = supplied["body"][0]["ast_template"]
    if change == "return_hole":
        template["code"][-1]["value"] = {"$slot": "fresh"}
    elif change == "assignment_hole":
        template["code"][1]["value"] = {"$slot": "fresh"}
    elif change == "unknown_name":
        template["code"][-1]["value"] = expression("unknown")
    elif change == "call":
        template["code"][2]["iter"]["func"]["id"] = "untrusted"
    elif change == "loop_else":
        template["code"][0]["orelse"] = statements("return 0")
    elif change == "effect":
        template["code"].insert(1, statements("intervals.append((0, 1))")[0])
    else:
        template["code"][0]["iter"] = expression("[(0, 1)]")
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Path is not fully known"))
    result = assess(supplied)
    assert (result["status"], result["code"]) == ("unresolved", "scaffold:fixed_empty_path_unsupported")
    assert result["warrant"] is None


@pytest.mark.parametrize("change", ["changed_signature", "default", "extra_parameter", "malformed", "unconfirmed", "wrong_type"])
def test_empty_frame_and_authority_are_required(monkeypatch, change):
    supplied = covered_unit()
    node = supplied["body"][0]
    template = copy.deepcopy(node["ast_template"])
    if change == "changed_signature":
        template["signature"]["returns"] = None
    elif change == "default":
        node["ast_template"]["signature"]["args"]["defaults"] = [expression("[]")]
        template["signature"] = copy.deepcopy(node["ast_template"]["signature"])
    elif change == "extra_parameter":
        node["ast_template"]["signature"]["args"]["args"].append({"arg": "other"})
        template["signature"] = copy.deepcopy(node["ast_template"]["signature"])
    elif change == "malformed":
        template["signature"]["args"] = None
    elif change == "unconfirmed":
        node["premises"]["relations"][0]["holds"] = "result == 5"
    else:
        node["premises"]["inputs"] = {"intervals": "any"}
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("No judgment without supported authority"))
    assert assess(supplied, template)["status"] == "unresolved"


@pytest.mark.parametrize("change", ["hole", "fixed", "unreachable", "choice"])
@pytest.mark.parametrize("source", ["yield 1", "yield from [1]"])
def test_generator_entry_never_derives_an_empty_return(monkeypatch, change, source):
    supplied = covered_unit()
    template = supplied["body"][0]["ast_template"]
    statement = statements(source)[0]
    if change == "hole":
        template["syntax"]["expr"].append("Yield" if source == "yield 1" else "YieldFrom")
    elif change == "unreachable":
        template["code"].append({"_type": "If", "test": expression("False"), "body": [statement]})
    elif change == "choice":
        template["choices"] = {"later": {"ordinary": {"_type": "Pass"}, "generator": statement}}
        template["code"].append({"$slot": "later"})
    else:
        template["code"].append(statement)
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Generator call has no derived return"))
    result = assess(supplied)
    assert (result["status"], result["code"]) == ("unresolved", "scaffold:generator_possible")


@pytest.mark.parametrize("change", ["local_skipped", "local_later", "module_import", "named_expr_hole"])
def test_sorted_binding_must_be_fixed(monkeypatch, change):
    supplied = covered_unit()
    template = supplied["body"][0]["ast_template"]
    if change == "local_skipped":
        template["code"][0]["body"].extend(statements("sorted = 1"))
    elif change == "local_later":
        template["code"].extend(statements("sorted = 1"))
    elif change == "module_import":
        supplied["imports"] = ["from external import sorted"]
    else:
        template["syntax"]["expr"].append("NamedExpr")
    monkeypatch.setattr(premises, "decide_records", lambda *args: pytest.fail("Builtin sorted resolution is unknown"))
    result = assess(supplied)
    assert result["status"] == "unresolved" and result["warrant"] is None


def test_parameter_alias_and_fixed_reassignment_are_derived_without_running_code():
    supplied = covered_unit()
    template = copy.deepcopy(supplied["body"][0]["ast_template"])
    template["code"] = statements("alias = intervals\nresult = alias\nreturn result")
    template.update(holes={}, results={}, syntax={})
    result = scaffold_applicability.assess(supplied, "covered_length", template)
    assert result["status"] == "ruled_out"
    assert result["warrant"]["record"]["observed"] == {"returns": "[]"}


def test_worker_failure_retains_derived_record_without_exclusion(monkeypatch):
    supplied = covered_unit()
    monkeypatch.setattr(premises, "decide_records", lambda *args: ("relations_failed:timeout", {}))
    result = assess(supplied)
    assert result["status"] == "unresolved" and result["code"] == "scaffold:judgment_unavailable"
    assert result["warrant"]["record"]["observed"] == {"returns": "[]"}
