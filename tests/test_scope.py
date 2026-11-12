"""Scope enumerations (docs/ARCHITECTURE.md, The build, item 9; scenario S13): a templated hole names only what is in
scope where it stands, held while the reply is generated (``call_schema``) and checked again at fill (``fill``), from
one table (``contract._hole_scopes``). The campaign's failures (``re(...)``, an undefined ``last``, a function calling
itself) cannot be generated, and a reply that names one anyway is refused as ``bad_reply:scope:<name>``."""

from __future__ import annotations

import ast
import copy
import json
import re
from pathlib import Path

import pytest

from uroboros.harness import contract

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def expr(source: str) -> dict:
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


def stmts(source: str) -> list:
    return [contract.json_from_ast(node)[1] for node in ast.parse(source).body]


def example(name: str, edit=None) -> dict:
    """An example seated without its premises, which this module does not read."""
    form = json.loads((EXAMPLES / name).read_text())
    for node in form["body"]:
        node.pop("premises", None)
    if edit:
        edit(form)
    code, built = contract.seat_contract(form)
    assert code == "ok" and contract.contract_verdict(built) == "ok", code
    return built


def one_hole(code: list, args: list, syntax: dict, imports: tuple = (), holes: dict | None = None) -> dict:
    """A seated module of one function ``f`` over ``args`` whose template is ``code`` with the given holes."""
    form = {
        "format": contract.FORMAT, "path": "m.py", "doc": "A module.", "imports": list(imports), "objects": [],
        "test_imports": ["from m import f"],
        "body": [{
            "function": "f", "doc": {"prose": "A function.", "operations": [{"category": "VALUE", "what": "a value"}]},
            "intent_test": {"source": "def test_f():\n    assert f is not None\n",
                            "covers": [{"category": "VALUE", "subject": "f", "range": "any"}],
                            "never": [{"category": "OUTPUT", "subject": "f", "operator": "none", "range": "any"}]},
            "objects": [], "combines": [], "signature": None, "code": None,
            "ast_template": {"signature": {"args": {"args": [{"arg": a} for a in args]}, "returns": None, "decorator_list": []},
                             "code": code, "choices": {}, "holes": holes or {"result": "expr"}, "syntax": syntax},
        }],
    }
    code_, built = contract.seat_contract(form)
    assert code_ == "ok" and contract.contract_verdict(built) == "ok", code_
    return built


RETURN_HOLE = [{"_type": "Return", "value": {"$slot": "result"}}]
TEXT_SYNTAX = {"expr": ["Name", "Constant", "Call", "Attribute", "Subscript", "BinOp"], "operator": ["Add"], "expr_context": ["Load"]}


def accepts(schema: dict, value: object, node: dict | None = None) -> bool:
    """Whether ``value`` is one the reply schema admits: the subset of JSON schema ``call_schema`` writes."""
    node = schema if node is None else node
    if "$ref" in node:
        return accepts(schema, value, schema["$defs"][node["$ref"].removeprefix("#/$defs/")])
    if "anyOf" in node:
        return any(accepts(schema, value, option) for option in node["anyOf"])
    if "const" in node and value != node["const"]:
        return False
    if "enum" in node and value not in node["enum"]:
        return False
    kind = node.get("type")
    checks = {"object": dict, "array": list, "string": str, "null": type(None), "boolean": bool}
    if kind in checks and not isinstance(value, checks[kind]):
        return False
    if kind == "integer" and (not isinstance(value, int) or isinstance(value, bool)):
        return False
    if kind == "number" and (not isinstance(value, int | float) or isinstance(value, bool)):
        return False
    if "pattern" in node and not re.search(node["pattern"], value):
        return False
    if isinstance(value, dict):
        properties = node.get("properties", {})
        if not set(node.get("required", [])) <= set(value):
            return False
        if node.get("additionalProperties") is False and set(value) - set(properties):
            return False
        return all(accepts(schema, v, properties[k]) for k, v in value.items() if k in properties)
    if isinstance(value, list):
        if len(value) < node.get("minItems", 0):
            return False
        return all(accepts(schema, v, node["items"]) for v in value) if "items" in node else True
    return True


def name_enum(schema: dict, prefix: str = "", ctx: str = "Load") -> set:
    defs = schema["$defs"][f"{prefix}Name"]
    for branch in defs.get("anyOf", [defs]):
        if ctx in branch["properties"]["ctx"]["enum"]:
            return set(branch["properties"]["id"]["enum"])
    return set()


# ── The scenario's three failures, at decode and at fill ────────────────────────────────────────────────────────────


def test_the_campaigns_failures_cannot_be_generated_and_are_refused_at_fill():
    built = example("age-bands.form.json")
    schema = contract.call_schema(built, "age_band")
    assert name_enum(schema) == {"age"} | contract.SCOPE_BUILTINS
    assert '"age_band"' not in json.dumps(schema)
    good = {"refused": expr("age < 0"), "band": expr("'child' if age <= 12 else 'adult'")}
    assert accepts(schema, {"holes": good}) and contract.fill(built, "age_band", {"holes": good})[0] == "filled"
    for bad, name in (("last", "last"), ("is_digit(age)", "is_digit"), ("age_band(age)", "age_band")):
        reply = {"holes": {**good, "band": expr(bad)}}
        assert not accepts(schema, reply), bad
        assert contract.fill(built, "age_band", reply) == (f"bad_reply:scope:{name}", built)


def test_a_module_is_in_scope_but_is_never_called():
    built = one_hole(RETURN_HOLE, ["text"], TEXT_SYNTAX, imports=("import re",))
    schema = contract.call_schema(built, "f")
    assert "re" in name_enum(schema)
    callee = schema["$defs"]["Call"]["properties"]["func"]["anyOf"][0]["properties"]["id"]["enum"]
    assert "re" not in callee and "len" in callee
    for source, code in (
        ("re(text)", "bad_reply:scope:re"),
        ("re.fullmatch('a+', text)", "filled"),
        ("re.fullmatch('(a)', text).group(1)", "filled"),  # a public class's attribute of an allowlisted module
        ("text.lower()", "filled"),
        ("text.frobnicate()", "bad_reply:scope:frobnicate"),
        ("text.format(text)", "bad_reply:scope:format"),  # a text formatter reads attributes by name
        ("text[0](text)", "bad_reply:scope:Subscript"),
    ):
        reply = {"holes": {"result": expr(source)}}
        assert contract.fill(built, "f", reply)[0] == code, source
        assert accepts(schema, reply) == (code == "filled"), source


def test_an_author_import_outside_the_allowlist_brings_its_name_and_no_attribute():
    built = one_hole(RETURN_HOLE, ["text"], TEXT_SYNTAX, imports=("import os", "from math import floor, pi"))
    scope = contract._hole_scopes(built, "f")["result"]
    assert {"os", "floor", "pi"} <= scope["read"] and "floor" in scope["call"] and "pi" not in scope["call"]
    assert contract.fill(built, "f", {"holes": {"result": expr("os.getcwd()")}})[0] == "bad_reply:scope:getcwd"
    assert contract.fill(built, "f", {"holes": {"result": expr("floor(pi) + len(text)")}})[0] == "filled"


def test_a_breach_is_named_before_scope():
    built = one_hole(RETURN_HOLE, ["text"], TEXT_SYNTAX)
    assert contract.fill(built, "f", {"holes": {"result": expr("open(text)")}})[0] == "bad_reply:policy:name:open"
    assert contract.fill(built, "f", {"holes": {"result": expr("text.__class__")}})[0] == "bad_reply:policy:attribute:__class__"


# ── Where a hole stands decides what it sees ─────────────────────────────────────────────────────────────────────


def test_each_hole_sees_the_locals_bound_before_it():
    def archetyped(form):
        node = form["body"][0]
        node.pop("ast_template")
        node["archetype"] = {"name": "scan_merge", "params": {"items": "ranges", "fields": ["start", "end"]}}

    built = example("ranges.form.json", archetyped)
    scopes = contract._hole_scopes(built, "merge_ranges")
    assert "merged" not in scopes["invalid"]["read"] and {"start", "end", "ranges"} <= scopes["invalid"]["read"]
    assert all({"merged", "start", "end"} <= scopes[h]["read"] for h in ("empty", "joins", "extended", "fresh"))
    schema = contract.call_schema(built, "merge_ranges")
    refs = {h: s["$ref"].removeprefix("#/$defs/").removesuffix("expr") for h, s in schema["properties"]["holes"]["properties"].items()}
    assert refs["invalid"] != refs["joins"] and len({refs[h] for h in ("empty", "joins", "extended", "fresh")}) == 1
    assert "merged" not in name_enum(schema, refs["invalid"]) and "merged" in name_enum(schema, refs["joins"])
    right = {"invalid": expr("start > end"), "empty": expr("start == end"), "joins": expr("start <= merged[-1][1]"),
             "extended": expr("(merged[-1][0], max(merged[-1][1], end))"), "fresh": expr("(start, end)")}
    assert accepts(schema, {"holes": right}) and contract.fill(built, "merge_ranges", {"holes": right})[0] == "filled"
    early = {**right, "invalid": expr("merged and start > end")}
    assert not accepts(schema, {"holes": early})
    assert contract.fill(built, "merge_ranges", {"holes": early}) == ("bad_reply:scope:merged", built)
    assert not accepts(schema, {"holes": {**right, "fresh": expr("merge_ranges(ranges)")}})


def test_a_comprehension_binds_its_own_variable_and_only_inside_itself():
    syntax = {"expr": ["Name", "Constant", "Call", "Attribute", "GeneratorExp"], "expr_context": ["Load", "Store"]}
    built = one_hole(RETURN_HOLE, ["title"], syntax)
    scope = contract._hole_scopes(built, "f")["result"]
    assert scope["binds"] and "ch" in scope["write"] and "ch" not in scope["read"]
    schema = contract.call_schema(built, "f")
    assert "ch" in name_enum(schema) and "ch" in name_enum(schema, ctx="Store") and "title" in name_enum(schema, ctx="Store")
    for source, code in (("'-'.join(ch for ch in title)", "filled"), ("'-'.join(ch for x in title)", "bad_reply:scope:ch"), ("ch", "bad_reply:scope:ch")):
        assert contract.fill(built, "f", {"holes": {"result": expr(source)}})[0] == code, source


def test_a_body_hole_reads_its_own_local_only_after_binding_it():
    built = example("ranges.form.json")
    good = stmts(
        "if start == end:\n    continue\nlast = merged[-1] if merged else None\n"
        "if last and start <= last[1]:\n    merged[-1] = (last[0], max(last[1], end))\nelse:\n    merged.append((start, end))\n"
    )
    assert contract.fill(built, "merge_ranges", {"holes": {"step": good}})[0] == "filled"
    unbound = stmts("if last and start <= last[1]:\n    continue\nmerged.append((start, end))\n")
    assert contract.fill(built, "merge_ranges", {"holes": {"step": unbound}}) == ("bad_reply:scope:last", built)
    recursing = stmts("merged = merge_ranges(ranges)")
    assert contract.fill(built, "merge_ranges", {"holes": {"step": recursing}}) == ("bad_reply:scope:merge_ranges", built)


def test_a_function_calls_what_it_combines_and_nothing_above_it():
    built = example("usage-bill.form.json")
    total = contract._hole_scopes(built, "total_cents")["metered_charge"]
    assert "excess_units" in total["call"] and "total_cents" not in total["read"]
    lower = contract._hole_scopes(built, "total_cents.excess_units")["result"]
    assert "total_cents" not in lower["read"] and "excess_units" not in lower["read"]
    assert contract.fill(built, "total_cents", {"holes": {"metered_charge": expr("excess_units(used, included) * rate_cents")}})[0] == "filled"


def test_a_scaffold_try_binds_for_the_statements_after_it():
    built = example("isbn.form.json")
    scopes = contract._hole_scopes(built, "is_valid_isbn10")
    assert "total" not in scopes["without_hyphens"]["read"] and "total" in scopes["divisible"]["read"]
    checksum = contract._hole_scopes(built, "is_valid_isbn10.isbn_checksum")
    assert {"total", "position", "ch"} <= checksum["is_last"]["read"] and "isbn_digit" in checksum["weight"]["call"]


# ── One table, two readers ─────────────────────────────────────────────────────────────────────────────────────────


@pytest.mark.parametrize("form", sorted(p.name for p in EXAMPLES.glob("*.form.json")))
def test_every_schema_reference_resolves_and_every_enumerated_name_fills(form):
    """Each example's templated holes: every ``$ref`` the schema writes is defined, and every name the schema lets a
    hole read, or call, is one ``fill``'s scope check admits; the decoder and the check read one table."""
    built = example(form)
    for qualname in contract.call_order(built):
        node = contract._find(built, qualname)[0]
        if not (node.get("ast_template") or {}).get("holes"):
            continue
        schema = contract.call_schema(built, qualname)
        text = json.dumps(schema)
        assert set(re.findall(r'"#/\$defs/([^"]+)"', text)) <= set(schema["$defs"]), qualname
        scopes = contract._hole_scopes(built, qualname)
        for hole, kind in node["ast_template"]["holes"].items():
            if kind != "expr":
                continue
            prefix = schema["properties"]["holes"]["properties"][hole]["$ref"].removeprefix("#/$defs/").removesuffix("expr")
            readable = name_enum(schema, prefix) - (contract.FRESH_NAMES - scopes[hole]["read"])
            assert readable == scopes[hole]["read"], (qualname, hole)
            for name in sorted(readable):
                assert contract._scope_breach(scopes[hole], ast.Name(id=name, ctx=ast.Load())) == "", (qualname, hole, name)
            for name in sorted(scopes[hole]["call"]):
                call = ast.Call(func=ast.Name(id=name, ctx=ast.Load()), args=[], keywords=[])
                assert contract._scope_breach(scopes[hole], call) == "", (qualname, hole, name)
            assert contract._scope_breach(scopes[hole], ast.Name(id=node["function"], ctx=ast.Load())) == node["function"]


def test_an_untemplated_call_keeps_the_open_grammar():
    """No scope exists before an untemplated reply writes its own signature, so its names stay Detective's to read."""
    built = one_hole(RETURN_HOLE, ["text"], TEXT_SYNTAX)
    del built["body"][0]["ast_template"]
    schema = contract.call_schema(built, "f")
    assert schema["$defs"]["Name"] == contract.grammar_defs(contract.BODY_EXCLUDES)["Name"]
    assert "pattern" in schema["$defs"]["Name"]["properties"]["id"]


def test_the_schema_holds_only_the_grammar_a_hole_reaches():
    built = example("age-bands.form.json")
    before = copy.deepcopy(built)
    schema = contract.call_schema(built, "age_band")
    assert set(schema["$defs"]) == {"expr", "Compare", "Constant", "IfExp", "Name", "constant"}
    assert built == before
