"""Located construction refusals retain the existing static decision boundary."""

import ast
import copy
import hashlib
import json

import pytest

from tests.detective_replay import FakeChat
from tests.test_inquiry_candidate_line import experiment, whole_body
from tests.test_loop import WRITER
from uroboros.harness import inquiry, inquiry_candidate


def test_next_actual_request_locates_raise_and_both_split_sites_without_execution(tmp_path, monkeypatch):
    body = "if value < low:\n        raise TypeError('lower')\n    text = ''.split([])\n    return ''.split([])"
    selection = experiment(body, operation="compile")
    source = json.loads(selection)["answer"]["source"]
    chat = FakeChat(selection, experiment("return value", operation="compile"))
    monkeypatch.setattr(inquiry, "_execute", lambda *args: pytest.fail("compile diagnostics must not execute"))
    report = inquiry.investigate(whole_body(), "clamp", {}, tmp_path / "inquiry", WRITER, chat=chat, budget=2)
    request = json.JSONDecoder().raw_decode(chat.payloads[1]["messages"][0]["content"])[0]
    feedback = request["construction_feedback"]
    residual = feedback["residuals"][0]
    assert residual["code"] == "inquiry_candidate:execution_policy:inquiry:raise_shape"
    located = residual["diagnostics"]
    assert located["code"] == "inquiry:raise_shape"
    assert located["source_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert located["coverage"] == "complete" and located["omitted"] == 0
    sites = located["diagnostics"]
    assert [(site["line"], site["snippet"]) for site in sites if site["node_type"] == "Raise"] == [(3, "raise TypeError('lower')")]
    assert [(site["line"], site["snippet"]) for site in sites if site["code"] == "inquiry:attribute_not_allowed"] == [(4, "''.split"), (5, "''.split")]
    assert all(site["reason"] for site in sites)
    assert any("direct list.append" in site["reason"] for site in sites)
    assert all(fact["observation"] == {"status": "compiled", "executed": False} for fact in report["knowledge"]["facts"])
    assert all("diagnostics" not in fact for fact in report["knowledge"]["facts"])
    assert report["knowledge"]["constraints"] == report["request_constraints"] == []
    assert request["refusal_feedback"]["exclusions"] == []
    assert inquiry_candidate.select(whole_body(), "clamp", report)["status"] == "proposed"


@pytest.mark.parametrize("source,code", [
    (None, "inquiry:source_limit"), ([], "inquiry:source_limit"),
    ("x" * (inquiry.MAX_SOURCE + 1), "inquiry:source_limit"),
    ("def f(:", "inquiry:execution_syntax"), ("\ud800", "inquiry:execution_syntax"),
    ("def f(): pass\ndef f(): pass", "inquiry:function_declarations"),
    ("ValueError = 1", "inquiry:protected_binding"),
    ("private__name = 1", "inquiry:private_name"),
    ("def f(value: list[int]): return value", "inquiry:function_shape"),
    ("value = []\nvalue[0] += 1", "inquiry:augmented_target"),
    ("f()[0] = 1", "inquiry:assignment_target"),
    ("len[0] = 1", "inquiry:protected_binding"),
    ("result = [" + ",".join(["0"] * 520) + "]", "inquiry:execution_size"),
])
def test_whole_source_preflight_does_not_claim_complete_diagnostics(source, code):
    result = inquiry.execution_diagnostics(source)
    assert result["code"] == inquiry.execution_policy(source) == code
    assert result["coverage"] == "preflight_only"
    assert result["diagnostics"] == [] and result["omitted"] is None
    assert (result["source_sha256"] is not None) == (type(source) is str)


@pytest.mark.parametrize("source", [
    "", " " * inquiry.MAX_SOURCE,
    "def f(value: int) -> int:\n    if value < 0:\n        raise ValueError((value,))\n    return value\nresult = f(1)",
    "items = []\nitems.append(1)\nresult = items",
])
def test_admitted_contexts_have_no_diagnostics(source):
    result = inquiry.execution_diagnostics(source)
    assert result["code"] == inquiry.execution_policy(source) == "admitted"
    assert result["coverage"] == "complete" and result["diagnostics"] == [] and result["omitted"] == 0


@pytest.mark.parametrize("source,code", [
    ("raise", "inquiry:raise_shape"),
    ("raise ValueError('x') from None", "inquiry:raise_shape"),
    ("raise ValueError(message='x')", "inquiry:raise_shape"),
    ("raise ValueError(*[])", "inquiry:raise_shape"),
    ("result = ValueError('x')", "inquiry:call_not_allowed"),
    ("result = ValueError", "inquiry:name_not_allowed:ValueError"),
    ("items = []\nresult = items.append", "inquiry:attribute_not_allowed"),
    ("raise ValueError(f'{1}')", "inquiry:syntax_not_allowed:JoinedStr"),
])
def test_exception_and_append_permissions_are_bound_to_the_original_sites(source, code):
    result = inquiry.execution_diagnostics(source)
    assert result["code"] == inquiry.execution_policy(source) == code
    assert result["diagnostics"][0]["code"] == code


def test_distinct_sites_are_bounded_and_omissions_are_counted():
    source = "\n".join(f"result = missing{index}" for index in range(12))
    result = inquiry.execution_diagnostics(source)
    assert result["code"] == "inquiry:name_not_allowed:missing0"
    assert result["coverage"] == "bounded" and result["omitted"] == 4
    assert [site["line"] for site in result["diagnostics"]] == list(range(1, 9))
    assert all(site["snippet_status"] == "exact" for site in result["diagnostics"])


def test_source_segments_are_exact_and_columns_are_utf8_bytes():
    source = "label = 'é'; result = ''.split([])"
    result = inquiry.execution_diagnostics(source)
    site = next(site for site in result["diagnostics"] if site["node_type"] == "Call")
    assert site["snippet"] == "''.split([])"
    assert site["column"] == len("label = 'é'; result = ".encode())
    assert site["end_column"] == len(source.encode())
    assert source == "label = 'é'; result = ''.split([])"
    long = inquiry.execution_diagnostics("raise TypeError('" + "a" * 257 + "')")
    site = long["diagnostics"][0]
    assert site["snippet"] is None and site["snippet_status"] == "omitted_size"
    assert site["node_type"] == "Raise" and site["line"] == 1


def test_expression_policy_keeps_raise_and_append_outside_expression_grammar():
    assert inquiry.expression_policy("ValueError('x')") == "inquiry:call_not_allowed"
    assert inquiry.expression_policy("[].append(1)") == "inquiry:call_not_allowed"
    assert inquiry.expression_policy("1 is 1") == "inquiry:identity_scope"
    assert inquiry.expression_policy("type(1) is int") == "admitted"


def test_same_ast_site_reports_only_its_first_failure():
    source = "result = 1 is 1 is 1"
    failures = inquiry.execution_diagnostics(source)
    assert failures["code"] == "inquiry:identity_scope"
    assert len(failures["diagnostics"]) == 1
    assert failures["diagnostics"][0]["node_type"] == "Compare"


def test_feedback_preserves_located_evidence_and_does_not_modify_selector_result():
    source = "raise TypeError('x')"
    diagnostics = inquiry.execution_diagnostics(source)
    candidate = {"status": "unavailable", "residuals": [{"code": "inquiry_candidate:execution_policy:inquiry:raise_shape", "experiment": "exact-experiment", "diagnostics": diagnostics}]}
    before = copy.deepcopy(candidate)
    feedback = inquiry_candidate.feedback(candidate)
    assert candidate == before
    actual = feedback["residuals"][0]["diagnostics"]
    assert actual["source_sha256"] == diagnostics["source_sha256"]
    assert all(site.pop("reason") for site in actual["diagnostics"])
    assert actual == diagnostics


@pytest.mark.parametrize("diagnostics", [None, [], {}, {"diagnostics": [None]}])
def test_malformed_diagnostic_projection_has_named_refusal(diagnostics):
    candidate = {"status": "unavailable", "residuals": [{"code": "inquiry_candidate:execution_policy:inquiry:raise_shape", "diagnostics": diagnostics}]}
    feedback = inquiry_candidate.feedback(candidate)
    assert feedback["status"] == "unavailable"
    assert feedback["residuals"][0]["code"] == "inquiry_candidate:feedback_invalid"


@pytest.mark.parametrize("field,value", [("code", None), ("line", True), ("column", -1),
                                          ("snippet_status", "rewritten"), ("snippet", "x" * 257)])
def test_malformed_nested_site_is_not_exposed_as_located_evidence(field, value):
    diagnostics = inquiry.execution_diagnostics("raise TypeError('x')")
    diagnostics["diagnostics"][0][field] = value
    candidate = {"status": "unavailable", "residuals": [{"code": "inquiry_candidate:execution_policy:inquiry:raise_shape", "diagnostics": diagnostics}]}
    feedback = inquiry_candidate.feedback(candidate)
    assert feedback["residuals"][0]["code"] == "inquiry_candidate:feedback_invalid"


def test_locations_match_original_ast_not_unparsed_text():
    source = "result = (  '').split( [ ] )"
    result = inquiry.execution_diagnostics(source)
    tree = ast.parse(source)
    call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call))
    site = next(site for site in result["diagnostics"] if site["node_type"] == "Call")
    assert site["snippet"] == ast.get_source_segment(source, call) == "(  '').split( [ ] )"
