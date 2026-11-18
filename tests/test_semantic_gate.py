"""Stage 19 obligations for the shared GSE prose/premises comparison."""

import copy
import json

from tests import test_authoring, test_premises
from uroboros.harness import authoring, brief, contract, premises
from uroboros.harness import semantic_gate as gate


def unit(prose, *, rules=(), relations=(), domain=None):
    node = {
        "function": "f", "doc": {"prose": prose, "operations": [{"category": "BOUNDARY", "what": "the stated boundary"}]},
        "intent_test": {"source": "def test_f():\n    assert True\n", "covers": [{"category": "BOUNDARY"}, {"category": "OUTPUT", "operator": "const"}]},
        "objects": [], "functions": [], "signature": None, "code": None,
        "ast_template": {"signature": {"args": {"args": [{"arg": "x"}]}, "returns": None, "decorator_list": []}, "code": {"$slot": "body"}, "choices": {}, "holes": {"body": "body"}},
        "premises": {"status": "proposed", "inputs": {"x": "int"}, "rules": list(rules), "relations": list(relations)},
    }
    if domain is not None:
        node["domain"] = domain
    result = {"format": contract.FORMAT, "path": "f.py", "doc": prose, "imports": [], "test_imports": ["from f import f"], "objects": [], "body": [node], "detective": list(contract.DETECTIVE_ORDER)}
    assert contract.contract_verdict(result) == "ok"
    return result


def rule(value):
    return {"id": "nonnegative", "when": [["x", ">=", 0]], "then": "returns:" + repr(value), "clause": "the nonnegative case"}


def definition(expression):
    return {"id": "value", "when": [], "holds": "result == " + expression, "clause": "the returned value"}


def compare(value):
    return gate.compare(value, "f", value["body"][0], premises.compile_premises(value, "f"))


def test_shared_reader_is_the_only_prose_reader_and_matching_rules_remain_valid(monkeypatch):
    monkeypatch.setattr(brief, "read", lambda *_: (_ for _ in ()).throw(AssertionError("legacy reader called")))
    value = unit("If x is at least 0, return 5.", rules=[rule(5)])
    before = copy.deepcopy(value)
    result = compare(value)
    assert result["status"] == "matched"
    assert result["reading"]["trace_hash"]
    assert value == before
    assert value["body"][0]["premises"]["status"] == "proposed"


def test_domain_sentence_cannot_hide_a_rule_disagreement():
    result = compare(unit("x is a non-negative integer. If x is at least 0, return 7.", rules=[rule(5)], domain="x >= 0"))
    assert result["status"] == "differs"
    assert any(finding["code"] == premises.READING_DIFFERS for finding in result["findings"])


def test_explicit_domain_boundary_is_compared_exactly():
    result = compare(unit("x is a non-negative integer. If x is at least 0, return 5.", rules=[rule(5)], domain="x > 0"))
    assert result["status"] == "differs"
    assert any("domain_differs" in finding["detail"] for finding in result["findings"])


def test_identical_relations_need_no_probe(monkeypatch):
    monkeypatch.setattr(premises, "_evaluate", lambda *_args, **_kwargs: (_ for _ in ()).throw(AssertionError("unexpected probe")))
    assert compare(unit("Return x plus 7.", relations=[definition("x + 7")]))["status"] == "matched"


def test_relation_difference_requires_an_actual_premise_observation():
    result = compare(unit("Return x plus 9.", relations=[definition("x + 7")]))
    assert result["status"] == "differs"
    assert any("defined_outcome_differs" in finding["detail"] for finding in result["findings"])


def test_sampling_agreement_never_becomes_universal_equivalence():
    result = compare(unit("Return x plus 7.", relations=[definition("7 + x")]))
    assert not result["findings"]
    assert result["status"] == "unresolved"
    assert any(item["why"] == "relation_equivalence_unresolved" for item in result["residuals"])


def test_whole_reader_refusal_is_visible_and_nonblocking():
    value = unit("Return x plus 7. Also do something whimsical.", relations=[definition("x + 7")])
    result = compare(value)
    assert not result["findings"]
    assert result["status"] == "unresolved"
    assert result["reading"]["refused"]
    assert result["residuals"][0]["why"] == "semantic_refusal"
    readings = {}
    findings = premises.authoring_gate(value, readings=readings)
    assert readings["f"] == result
    assert all(f["code"] != premises.READING_DIFFERS for f in findings)


def test_timeout_is_unresolved_not_a_semantic_contradiction(monkeypatch):
    monkeypatch.setattr(premises, "_evaluate", lambda *_args, **_kwargs: ("timeout", None))
    result = compare(unit("Return x plus 9.", relations=[definition("x + 7")]))
    assert not result["findings"]
    assert {item["why"] for item in result["residuals"]} >= {"probe_unavailable"}


def test_bad_probe_payload_is_named_unresolved(monkeypatch):
    monkeypatch.setattr(premises, "_evaluate", lambda *_args, **_kwargs: ("ok", None))
    result = compare(unit("Return x plus 9.", relations=[definition("x + 7")]))
    assert {item.get("cause") for item in result["residuals"]} >= {"shape"}
    assert not result["findings"]


def test_missing_prose_and_malformed_frame_do_not_invent_readings():
    value = unit("Return x plus 7.", relations=[definition("x + 7")])
    compiled = premises.compile_premises(value, "f")
    for prose in (None, "", " "):
        value["body"][0]["doc"]["prose"] = prose
        result = gate.compare(value, "f", value["body"][0], compiled)
        assert result["residuals"] == [{"why": "prose_missing"}]
    value["body"][0]["doc"]["prose"] = "Return x plus 7."
    result = gate.compare(value, "f", value["body"][0], {**compiled, "inputs": {}})
    assert result["residuals"][0]["why"] == "reading_frame_invalid"


def test_typed_scalar_identity_and_container_limit():
    assert gate._outcomes("returns:True", "returns:1") == "differs"
    assert gate._outcomes("returns:1", "returns:1.0") == "differs"
    assert gate._outcomes("returns:{'a': 1, 'b': 2}", "returns:{'b': 2, 'a': 1}") == "unresolved"
    assert gate._outcomes(None, "returns:1") == "unresolved"




def test_declared_dependency_names_are_the_reader_frame(monkeypatch):
    value = unit("Return helper(x).", relations=[definition("x + 7")])
    child = unit("Return x plus 7.", relations=[definition("x + 7")])["body"][0]
    child["function"] = "helper"
    value["body"][0]["functions"] = [child]
    value["body"][0]["premises"]["relations"] = [definition("helper(x)")]
    seen = []
    read = gate.semantics.read

    def capture(prose, frame):
        seen.append(frame)
        return read(prose, frame)

    monkeypatch.setattr(gate.semantics, "read", capture)
    result = compare(value)
    assert seen[0]["functions"] == ["f", "helper"]
    assert result["status"] == "matched"


def test_undeclared_function_is_uncertainty_not_a_new_dependency():
    result = compare(unit("Return helper(x).", relations=[definition("x + 7")]))
    assert result["status"] == "unresolved"
    assert not result["findings"]
    assert result["reading"]["refused"]


def test_reading_against_authored_domain_holds_only_on_accepted_inputs():
    value = unit("Return x plus 9.", relations=[definition("x + 7")], domain="x / 0 > 1")
    result = compare(value)
    assert result["status"] == "unresolved" and not result["findings"]
    assert result["residuals"] == [{"why": "no_comparable_probe_points"}]


def test_float_input_accepts_int_and_float_so_isinstance_is_mixed():
    claimed = {"domain": "isinstance(x, float)", "inputs": {"x": "float"}, "types": {"f.x": "float"}}
    read = {**claimed, "domain": "True"}
    assert gate._domain(claimed, read, "f") == ("unresolved", "domain_unsupported")


def test_additional_authored_behavior_where_the_reading_is_silent():
    value = unit("If x is at least 0, return 5.", rules=[rule(5), {
        "id": "negative", "when": [["x", "<", 0]], "then": "returns:9", "clause": "negative inputs give nine",
    }])
    assert compare(value)["status"] == "matched"


def test_existing_authored_contract_and_finalized_build_use_the_same_gate(tmp_path, capsys):
    finalized = test_authoring._written()
    assert finalized["readings"]["offset"]["status"] == "matched"
    value = finalized["contract"]
    node = value["body"][0]
    node["doc"]["prose"] = "Return x plus 9."
    path = tmp_path / "authored.json"
    path.write_text(json.dumps(value))
    assert premises.premises_command(path) == 1
    assert "defined_outcome_differs" in capsys.readouterr().out
    assert any(f["code"] == premises.READING_DIFFERS for f in contract._authoring_slips(value))
    node["doc"]["prose"] = "Return x plus 7. Also do something whimsical."
    path.write_text(json.dumps(value))
    assert premises.premises_command(path) == 0
    shown = capsys.readouterr().out
    assert "semantic_refusal" in shown and "ready_with_reading_residuals" in shown
    assert contract._authoring_slips(value) == []
    confirmed_draft = test_authoring._confirm(test_authoring._draft())
    confirmed_draft["body"][0]["doc"]["prose"] = "Return x plus 9."
    rejected = authoring.finalize(confirmed_draft)
    assert rejected["outcome"] == "refused" and rejected["contract"] is None
    assert rejected["readings"]["offset"]["status"] == "differs"



def test_sandbox_definitions_and_python_properties_authorize_different_equalities():
    literals = ("True", "1", "1.0")
    records = [test_premises.returns("f(0)", literal, rid=f"r{i}") for i, literal in enumerate(literals)]
    prose = "If x is at least 0, return 1."
    for expected in literals:
        relation = definition(expected)
        defined = test_premises.confirmed(unit(prose, relations=[relation]))
        status, judged = premises.decide_records(defined, "f", records)
        assert status == "checked"
        for i, observed in enumerate(literals):
            judgment = judged[f"r{i}"]
            if observed == expected:
                assert judgment["verdict"] == "entailed"
            else:
                assert (judgment["verdict"], judgment["expected"]) == ("contradicts:relation:value", expected)
        if expected != "1":
            assert compare(defined)["status"] == "differs"

        relation["holds"] = "raised is not None or " + relation["holds"]
        property_only = test_premises.confirmed(unit(prose, relations=[relation]))
        status, judged = premises.decide_records(property_only, "f", records)
        assert status == "checked"
        assert [item["verdict"] for item in judged.values()] == ["entailed"] * 3
        report = compare(property_only)
        assert report["status"] == "unresolved" and not report["findings"]


def test_single_conditional_result_is_not_forced_where_the_reading_is_silent():
    report = compare(unit("If x is at least 0, return 1.", relations=[definition("(1 if x >= 0 else 9)")]))
    assert report["status"] == "unresolved" and not report["findings"]


def test_unstated_prose_domain_cannot_manufacture_an_out_of_domain_outcome_clash():
    value = unit("If x is at least 0, return 5.", rules=[
        {**rule(5), "when": [["x", ">", 0]]},
        {"id": "zero", "when": [["x", "==", 0]], "then": "returns:9", "clause": "an unreachable rule"},
    ], domain="x > 0")
    assert compare(value)["status"] == "matched"
    value["body"][0]["domain"] = "x < 0"
    report = compare(value)
    assert report["status"] == "differs" and len(report["findings"]) == 1
    assert "domain excludes the brief's explicit case" in report["findings"][0]["detail"]
