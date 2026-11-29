"""Compact fragments preserve the ordinary scaffold and observer boundaries."""
from __future__ import annotations

import ast
import copy
import json

import pytest

from tests.test_inquiry_candidate import _encoded, _unit
from tests.test_observer_bindings import legacy_scan
from uroboros.harness import contract, inquiry, inquiry_slots, observer_bindings


def expression_unit(declaration="def f(x: int) -> int:\n    pass"):
    unit = _unit(declaration)
    unit["body"][0]["ast_template"].update(
        code=[{"_type": "Return", "value": {"$slot": "value"}}], holes={"value": "expr"})
    assert contract.contract_verdict(unit) == "ok"
    return unit


def test_frame_exposes_existing_scopes_and_independent_json_values():
    unit = expression_unit()
    before = copy.deepcopy(unit)
    result = inquiry_slots.frame(unit, "f")
    assert result["status"] == "ready"
    assert result["holes"] == {"value": "expr"}
    assert "x" in result["scopes"]["value"]["read"]
    assert result["markers"] == {"__inquiry_slot_0__": "value"}
    assert "return __inquiry_slot_0__" in result["preview"]
    json.dumps(result)
    result["signature"]["args"]["args"][0]["arg"] = "other"
    result["scopes"]["value"]["read"].clear()
    assert unit == before


def test_render_is_exact_ordinary_fill_and_preserves_parent_authority():
    unit = expression_unit()
    before = copy.deepcopy(unit)
    fragments = {"value": "x + 1"}
    result = inquiry_slots.render(unit, "f", fragments)
    assert result["status"] == "rendered", result
    reply = {"holes": {"value": _encoded(ast.parse("x + 1", mode="eval").body)}}
    status, expected = contract.fill(unit, "f", reply)
    assert status == "filled"
    assert result["reply"] == reply and result["contract"] == expected
    assert result["source"] == "def f(x: int) -> int:\n    return x + 1"
    assert observer_bindings.validate(unit, "f", result["representation"]) == result["representation"]
    assert result["representation"]["rendered_source"] == result["source"]
    assert unit == before and fragments == {"value": "x + 1"}
    recovered = inquiry_slots.extract(unit, "f", result["source"])
    assert recovered == {"status": "proposed", "reply": reply, "contract": expected, "local_names": {}}


def test_whole_body_render_preserves_user_string_and_leaves_extraction_to_existing_bridge():
    unit = _unit()
    result = inquiry_slots.render(unit, "f", {"body": '"user supplied string"\nreturn items'})
    assert result["status"] == "rendered", result
    definition = ast.parse(result["source"]).body[0]
    assert ast.get_docstring(definition) == "user supplied string"
    assert len(definition.body) == 2
    assert inquiry_slots.extract(unit, "f", result["source"])["code"] == "inquiry_slots:whole_body_bridge_required"


@pytest.mark.parametrize("unit,qualname", [(None, "f"), ({}, "f"), ([], "f"), (False, "f"), ({}, []), ({}, None)])
def test_malformed_frame_inputs_are_named(unit, qualname):
    assert inquiry_slots.frame(unit, qualname)["status"] == "unavailable"
    assert inquiry_slots.render(unit, qualname, {})["status"] == "refused"
    assert inquiry_slots.extract(unit, qualname, "")["status"] == "unavailable"


def test_unknown_and_filled_targets_are_unavailable():
    unit = expression_unit()
    assert inquiry_slots.frame(unit, "missing")["code"] == "inquiry_slots:unknown_target"
    filled = inquiry_slots.render(unit, "f", {"value": "x"})["contract"]
    assert inquiry_slots.frame(filled, "f")["code"] == "inquiry_slots:already_filled"


@pytest.mark.parametrize("holes,code", [
    (None, "holes_mismatch"), ({}, "holes_mismatch"), ({"value": "x", "extra": "1"}, "holes_mismatch"),
    ({"value": None}, "fragment_type"), ({"value": ""}, "fragment_empty"),
    ({"value": " "}, "fragment_empty"), ({"value": "x = 1"}, "fragment_syntax"),
    ({"value": "("}, "fragment_syntax"), ({"value": "x" * (inquiry.MAX_SOURCE + 1)}, "source_limit"),
])
def test_fragment_shape_and_syntax_refusals(holes, code):
    result = inquiry_slots.render(expression_unit(), "f", holes)
    assert result["status"] == "refused"
    assert result["code"] == "inquiry_slots:" + code
    assert result["reply"] is result["contract"] is None


@pytest.mark.parametrize("body", ["", "# only a comment", "return ("])
def test_empty_and_invalid_bodies_are_refused(body):
    assert inquiry_slots.render(_unit(), "f", {"body": body})["status"] == "refused"


def test_ordinary_scope_and_unchanged_execution_policy_remain_required():
    unit = expression_unit()
    refused = inquiry_slots.render(unit, "f", {"value": "unknown_name"})
    assert refused["code"].startswith("inquiry_slots:fill:bad_reply:scope:")
    result = inquiry_slots.render(_unit(), "f", {"body": "return [x for x in items]"})
    assert result["status"] == "refused", result
    assert result["code"] == "inquiry_slots:inquiry_candidate:execution_policy:inquiry:syntax_not_allowed:ListComp"
    assert result["source"] is result["representation"] is None
    assert result["local_names"] == {}


def test_whole_body_reuses_injective_mapping_without_capture_or_algorithm_changes():
    unit = _unit()
    body = "copied = []\nlinked = copied\nx = 0\nfor element in items:\n    linked.append(element)\nreturn copied"
    before = copy.deepcopy(unit)
    fragments = {"body": body}
    result = inquiry_slots.render(unit, "f", fragments)
    assert result["status"] == "rendered", result
    mapping = result["local_names"]
    assert set(mapping) == {"copied", "linked", "element"}
    assert len(set(mapping.values())) == len(mapping)
    assert not set(mapping.values()) & {"items", "x", "copied", "linked", "element"}
    scope = inquiry_slots.frame(unit, "f")["scopes"]["body"]
    assert set(mapping.values()) <= set(scope["write"])

    class Restore(ast.NodeTransformer):
        def visit_Name(self, node):
            inverse = {new: old for old, new in mapping.items()}
            if node.id in inverse:
                return ast.copy_location(ast.Name(id=inverse[node.id], ctx=node.ctx), node)
            return node

    actual = ast.parse(result["source"]).body[0]
    restored = ast.Module(body=[Restore().visit(node) for node in actual.body], type_ignores=[])
    assert ast.dump(restored) == ast.dump(ast.parse(body))
    assert result["contract"]["body"][0]["signature"] == unit["body"][0]["ast_template"]["signature"]
    assert unit == before and fragments == {"body": body}


@pytest.mark.parametrize("body,code", [
    ("copied = []\nreturn absent_global", "execution_policy:inquiry:name_not_allowed:absent_global"),
    ("_private = []\nreturn _private", "execution_policy:inquiry:private_name"),
    ("def nested():\n    return items\nreturn nested()", "binding_scope"),
    ("copied = lambda: items\nreturn copied()", "binding_scope"),
])
def test_whole_body_mapping_does_not_grant_free_names_private_names_or_nested_scopes(body, code):
    result = inquiry_slots.render(_unit(), "f", {"body": body})
    assert result["status"] == "refused", result
    assert result["code"] == "inquiry_slots:inquiry_candidate:" + code
    assert result["local_names"] == {}


def test_expression_slots_do_not_rename_free_names():
    result = inquiry_slots.render(expression_unit(), "f", {"value": "unallocated"})
    assert result["code"] == "inquiry_slots:fill:bad_reply:scope:unallocated"
    assert result["local_names"] == {}


@pytest.mark.parametrize("change", ["choices", "stmt", "mixed", "wrapped_body"])
def test_unsupported_template_shapes_are_named(change):
    unit = _unit()
    template = unit["body"][0]["ast_template"]
    if change == "choices":
        template["choices"] = {"decision": {"first": True, "second": False}}
    elif change == "stmt":
        template.update(holes={"body": "stmt"}, code=[{"$slot": "body"}])
    elif change == "mixed":
        template.update(holes={"condition": "expr", "body": "body"},
                        code=[{"_type": "If", "test": {"$slot": "condition"}, "body": {"$slot": "body"}}])
    else:
        template["code"] = [{"_type": "If", "test": {"_type": "Constant", "value": True}, "body": {"$slot": "body"}}]
    assert inquiry_slots.frame(unit, "f")["status"] == "unavailable"


def test_target_objects_and_child_dependencies_are_not_silently_omitted():
    unit = expression_unit()
    unit["body"][0]["objects"] = [{"object": "local", "doc": "A local.", "value": {"_type": "Constant", "value": 1}, "intent": "1"}]
    assert inquiry_slots.frame(unit, "f")["status"] == "unavailable"
    unit = expression_unit()
    child = copy.deepcopy(unit["body"][0])
    child["function"] = "helper"
    unit["body"][0]["functions"] = [child]
    assert inquiry_slots.frame(unit, "f")["code"] == "inquiry_slots:dependencies_unsupported"


@pytest.mark.parametrize("replacement", ["False", "1", "1.0"])
def test_fixed_boolean_scaffold_is_typed_exactly(replacement):
    unit = expression_unit()
    unit["body"][0]["ast_template"]["code"] = [
        {"_type": "If", "test": {"_type": "Constant", "value": True},
         "body": [{"_type": "Return", "value": {"$slot": "value"}}]},
        {"_type": "Return", "value": {"_type": "Constant", "value": 0}}]
    good = inquiry_slots.render(unit, "f", {"value": "x"})
    assert good["status"] == "rendered"
    assert inquiry_slots.extract(unit, "f", good["source"])["status"] == "proposed"
    changed = good["source"].replace("if True:", "if " + replacement + ":")
    assert inquiry_slots.extract(unit, "f", changed)["code"] == "inquiry_slots:scaffold_mismatch"


def test_repeated_slots_must_be_the_same_typed_expression():
    unit = expression_unit()
    unit["body"][0]["ast_template"]["code"] = [{"_type": "Return", "value": {
        "_type": "BinOp", "left": {"$slot": "value"}, "op": "Add", "right": {"$slot": "value"}}}]
    assert inquiry_slots.extract(unit, "f", "def f(x: int) -> int:\n    return x + x")["status"] == "proposed"
    assert inquiry_slots.extract(unit, "f", "def f(x: int) -> int:\n    return True + 1")["code"] == "inquiry_slots:scaffold_mismatch"


@pytest.mark.parametrize("source", [
    "def other(x: int) -> int:\n    return x", "def f(y: int) -> int:\n    return y",
    "def f(x: int = 1) -> int:\n    return x", "def f(x: bool) -> int:\n    return x",
    "def f(x: int) -> bool:\n    return x", "@staticmethod\ndef f(x: int) -> int:\n    return x",
    "def f(x: int) -> int:\n    x = 1\n    return x", "def f(x: int) -> int:\n    return x\nf(1)",
])
def test_source_cannot_change_fixed_interface_or_scaffold(source):
    assert inquiry_slots.extract(expression_unit(), "f", source)["status"] == "unavailable"


def test_literal_negative_default_and_rich_signature_round_trip_without_field_changes():
    unit = expression_unit("def f(x: int, /, limit: int = -1, *, strict: bool = True) -> int:\n    pass")
    result = inquiry_slots.render(unit, "f", {"value": "x if strict else limit"})
    assert result["status"] == "rendered", result
    extracted = inquiry_slots.extract(unit, "f", result["source"])
    assert extracted["status"] == "proposed", extracted
    assert extracted["contract"]["body"][0]["signature"] == unit["body"][0]["ast_template"]["signature"]


def test_attested_legacy_compiler_names_keep_original_source_and_exact_slot_reply():
    unit = legacy_scan()
    fragments = {"invalid": "_design_fields_0 > _design_fields_1", "empty": "_design_fields_0 == _design_fields_1",
                 "joins": "_design_fields_0 <= merged[-1][1]",
                 "extended": "(merged[-1][0], max(merged[-1][1], _design_fields_1))",
                 "fresh": "(_design_fields_0, _design_fields_1)"}
    before = copy.deepcopy(unit)
    result = inquiry_slots.render(unit, "f", fragments)
    assert result["status"] == "rendered", result
    assert "_design_fields_0" in result["source"]
    assert "_design_fields_0" not in result["representation"]["rendered_source"]
    assert observer_bindings.validate(unit, "f", result["representation"]) == result["representation"]
    extracted = inquiry_slots.extract(unit, "f", result["source"])
    assert extracted["status"] == "proposed" and extracted["reply"] == result["reply"]
    assert inquiry_slots.extract(unit, "f", result["representation"]["rendered_source"])["status"] == "unavailable"
    assert unit == before


def test_execute_envelope_projects_original_slots_not_observer_local_names(tmp_path):
    from tests.detective_replay import FakeChat
    from tests.test_observer_bindings import experiment, scan_reply
    from uroboros.harness import inquiry_candidate, inquiry_schema

    unit = legacy_scan()
    call = "f([(1, 3), (2, 4)])"
    source = experiment(unit, call=call)
    definition = source.removesuffix(inquiry_schema.SEPARATOR + call)
    choice = {"operation": "execute", "definition": definition, "call": call, "claim": "", "revision_of": None}
    report = inquiry.investigate(unit, "f", {}, tmp_path / "first", contract.DEFAULT_MODEL, budget=1,
                                 chat=FakeChat(json.dumps({"answer": choice})))
    [fact] = report["knowledge"]["facts"]
    assert fact["source"] != source and "observer_local_0" in fact["source"]
    assert fact["representation"]["source"] == source
    found = inquiry_candidate.select(unit, "f", report)
    assert found["status"] == "proposed" and found["reply"] == scan_reply()
    assert found["provenance"]["definition"] == definition
    assert inquiry_candidate.select(unit, "f", report, rejected=[found["reply"]])["status"] == "unavailable"

    # Cache reuse keeps the original fact; neither current selection order nor
    # another rendering can change the original experiment's construction basis.
    restored = inquiry.investigate(unit, "f", {}, tmp_path / "restored", contract.DEFAULT_MODEL,
                                   budget=0, memory=report)
    assert not restored["episodes"] and restored["knowledge"]["facts"] == [fact]
    assert inquiry_candidate.select(unit, "f", restored) == found
    stored = restored["knowledge"]["facts"][0]
    stored["provenance"]["transcript"] = "/foreign/inquiry.json"
    assert inquiry_candidate.select(unit, "f", restored)["status"] == "unavailable"
