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


def hole_prefix(schema: dict, hole: str) -> str:
    """The prefix of the grammar copy a hole is generated under: its reference names that copy's ``expr``, or the
    root its result kind holds it to (``result_<kind>``)."""
    ref = schema["properties"]["holes"]["properties"][hole]["$ref"].removeprefix("#/$defs/")
    return re.sub(r"(?:expr|result_[a-z]+)$", "", ref)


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
    refs = {h: hole_prefix(schema, h) for h in schema["properties"]["holes"]["properties"]}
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
            prefix = hole_prefix(schema, hole)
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


# ── Result kinds: what a hole's root may be, and a list never indexed by a tuple ────────────────────────────────────


def archetyped(name: str, params: dict, args: list, imports: tuple = ()) -> dict:
    """A seated module of one function ``f`` over ``args`` named as the archetype ``name``."""
    form = {
        "format": contract.FORMAT, "path": "m.py", "doc": "A module.", "imports": list(imports), "objects": [],
        "test_imports": ["from m import f"],
        "body": [{
            "function": "f", "doc": {"prose": "A function.", "operations": [{"category": "VALUE", "what": "a value"}]},
            "intent_test": {"source": "def test_f():\n    assert f is not None\n",
                            "covers": [{"category": "VALUE", "subject": "f", "range": "any"}],
                            "never": [{"category": "OUTPUT", "subject": "f", "operator": "none", "range": "any"}]},
            "objects": [], "combines": [], "signature": None, "code": None,
            "archetype": {"name": name, "params": {**params, "args": args}},
        }],
    }
    code, built = contract.seat_contract(form)
    assert code == "ok" and contract.contract_verdict(built) == "ok", code
    return built


SCAN_MERGE = ("scan_merge", {"items": "ranges", "fields": ["start", "end"]}, ["ranges"])
MERGED_RIGHT = {"invalid": "start > end", "empty": "start == end", "joins": "start <= merged[-1][1]",
                "extended": "(merged[-1][0], max(merged[-1][1], end))", "fresh": "(start, end)"}


@pytest.mark.parametrize(
    ("archetype", "right", "hole", "measured"),
    [
        (SCAN_MERGE, MERGED_RIGHT, "joins", "merged[-1,] + start"),  # the 4B's live merge_ranges fill, 2026-11-12
        (SCAN_MERGE, MERGED_RIGHT, "extended", "(merged[-1,], end)"),
        (("guard_then_compute", {"subject": "ch"}, ["ch", "last"]), {"refused": "ch not in '0123456789'", "result": "int(ch)"},
         "refused", "str('0123456789X')"),  # isbn_digit's condition, written as a text
        (("regex_parse", {"text": "text", "pattern": "(?:([0-9]+)h)?"}, ["text"], ("import re",)),
         {"refused": "groups == (None,)", "result": "int(groups[0])"},
         "refused", "('None', 'None', 'None') - ('0', '0', '0') and ('None', 'None', 'None') + ('0', '0', '0')"),  # duration, live
    ],
)
def test_the_measured_mistypes_cannot_be_generated_and_are_refused_at_fill(archetype, right, hole, measured):
    built = archetyped(*archetype)
    schema = contract.call_schema(built, "f")
    good = {name: expr(text) for name, text in right.items()}
    assert accepts(schema, {"holes": good}) and contract.fill(built, "f", {"holes": good})[0] == "filled"
    bad = {"holes": {**good, hole: expr(measured)}}
    assert not accepts(schema, bad)
    assert contract.fill(built, "f", bad) == (f"bad_reply:result_type:{hole}", built)


def test_the_request_the_line_sends_holds_the_result_kinds():
    """The schema the wire sends as the reply's format is the one that refuses a mistyped hole while decoding."""
    built = archetyped(*SCAN_MERGE)
    request = contract.call_payload(built, "f", contract.MODELS[contract.LINE_MODEL], "ollama")
    shape = request["payload"]["format"]
    good = {name: expr(text) for name, text in MERGED_RIGHT.items()}
    assert accepts(shape, {"holes": good}) and not accepts(shape, {"holes": {**good, "joins": expr("merged[-1,] + start")}})


CONDITION = [
    ("start <= end", True), ("start and end", True), ("not start", True), ("start", True), ("True", True), ("False", True),
    ("isinstance(start, int)", True), ("all(ranges)", True), ("'ab'.startswith('a')", True), ("'1'.isdigit()", True),
    ("start + end", False), ("-start", False), ("(start, end)", False), ("'x'", False), ("1", False), ("None", False),
    ("str(start)", False), ("len(ranges)", False), ("max(start, end)", False), ("'A'.lower()", False), ("'a,b'.split(',')", False),
    ("start if end else end", False), ("ranges[0]", False),
    # A condition's operands are conditions: each value of an and/or, the operand of a not.
    ("start and start < end", True), ("not (start < end)", True), ("start or (end and not ranges)", True),
    ("(start - end) and end", False), ("not len(ranges)", False), ("start and (end or end + 1)", False), ("not 'x'.lower()", False),
]
NUMBER = [
    ("start + end", True), ("start // 2", True), ("-start", True), ("start", True), ("3", True), ("len(ranges)", True),
    ("int('3')", True), ("abs(start)", True), ("max(start, end)", True), ("'aa'.count('a')", True), ("ranges[0]", True),
    ("start if end else end", True),
    ("True", False), ("'3'", False), ("start < end", False), ("not start", False), ("str(start)", False), ("(start,)", False),
    ("'a'.isdigit()", False), ("sorted(ranges)", False),
]
TEXT = [
    ("'x'", True), ("f'{start}'", True), ("'a' + 'b'", True), ("str(start)", True), ("'A'.lower()", True), ("','.join(ranges)", True),
    ("repr(start)", True), ("min(ranges)", True), ("ranges[0]", True),
    ("1", False), ("start - end", False), ("start == end", False), ("len(ranges)", False), ("'a,b'.split(',')", False),
    ("'a'.isdigit()", False), ("'ab'.encode()", False),
]


@pytest.mark.parametrize(("kind", "source", "admitted"), [("condition", *c) for c in CONDITION] + [("int", *c) for c in NUMBER] + [("str", *c) for c in TEXT])
def test_each_result_kind_admits_its_roots_and_the_schema_says_the_same(kind, source, admitted):
    """One table, two readers: ``_root_admits`` (fill) and ``_result_root`` (the schema) agree on every root."""
    root = expr(source)
    assert contract._root_admits(kind, root) is admitted
    assert contract._root_admits("value", root)
    syntax = {"expr": ["Name", "Constant", "Tuple", "Subscript", "Call", "Compare", "BoolOp", "UnaryOp", "BinOp", "IfExp",
                       "Attribute", "JoinedStr", "FormattedValue"], "operator": ["Add", "Sub", "FloorDiv"],
              "unaryop": ["Not", "USub"], "expr_context": ["Load"]}
    built = one_hole(RETURN_HOLE, ["start", "end", "ranges"], syntax)
    scope = contract._hole_scopes(built, "f")["result"]
    defs = contract._scoped_defs(scope, contract._template_rules(built["body"][0]["ast_template"])[2], "expr", "")
    defs[contract._result_def(kind, "")] = contract._result_root(kind, defs, "")
    schema = {"$defs": defs, "$ref": f"#/$defs/{contract._result_def(kind, '')}"}
    assert accepts(schema, root) is admitted, source


def test_a_result_kind_holds_the_root_and_not_its_arguments():
    """Measured, and not held: slugify's ``repr(title.encode, encoding='utf-8')`` is a call that returns a str, so a
    ``str`` root admits it. What is wrong is its argument and its keyword, and a result kind reads neither."""
    assert contract._root_admits("str", expr("repr(title.encode, encoding='utf-8')"))


def test_a_callee_whose_result_is_unknown_is_admitted():
    """A function the hole may call, an author's import or a module's member: nothing says what it returns."""
    for source in ("is_digit(ch)", "re.fullmatch('a', ch)", "math.isfinite(ch)", "itertools.chain(ch)"):
        assert contract._root_admits("condition", expr(source)), source
    assert contract._callee_admits("condition", "is_digit", method=False) and not contract._callee_admits("condition", "len", method=False)
    assert set(contract.SCOPE_BUILTINS) <= {n for names in contract._RETURNS.values() for n in names}
    assert {n for names in contract._RETURNS.values() for n in names} <= contract.SCOPE_BUILTINS | contract.SCOPE_ATTRIBUTES


def test_a_list_or_tuple_local_of_the_scaffold_is_never_indexed_by_a_tuple():
    merge = contract._hole_scopes(archetyped(*SCAN_MERGE), "f")
    assert merge["invalid"]["sequences"] == frozenset() and all(merge[h]["sequences"] == {"merged"} for h in ("empty", "joins", "extended", "fresh"))
    parse = contract._hole_scopes(archetyped("regex_parse", {"text": "text", "pattern": r"(\d+)h"}, ["text"], ("import re",)), "f")
    assert parse["refused"]["sequences"] == {"groups"} and parse["result"]["result"] == "value"
    fold = contract._hole_scopes(archetyped("fold", {"items": "xs", "item": ["x"], "acc": "acc", "initial": []}, ["xs"]), "f")
    assert fold["step"]["sequences"] == frozenset()  # rebound by the hole itself, so not known to stay a list
    mapping = contract._hole_scopes(archetyped("collect_mapping", {"item": ["line"], "key": "key", "value": "value"}, ["text"]), "f")
    assert mapping["entry"]["sequences"] == frozenset()  # a dict may be indexed by a tuple
    assert contract._tuple_index(expr("f(merged[0][1, 2])"), frozenset({"merged"})) is False  # the row's own type is unknown
    assert contract._tuple_index(expr("f(x, merged[1:2, 0])"), frozenset({"merged"}))
    assert not contract._tuple_index(expr("ranges[0, 1]"), frozenset({"merged"}))  # a parameter's type is the premises', not the scaffold's


def test_a_body_hole_never_indexes_its_scaffolds_list_by_a_tuple():
    built = example("ranges.form.json")
    schema = contract.call_schema(built, "merge_ranges")
    good = stmts("if merged and start <= merged[-1][1]:\n    merged[-1] = (merged[-1][0], max(merged[-1][1], end))\nelse:\n    merged.append((start, end))\n")
    assert accepts(schema, {"holes": {"step": good}}) and contract.fill(built, "merge_ranges", {"holes": {"step": good}})[0] == "filled"
    bad = stmts("merged.append((merged[-1,], end))")
    assert not accepts(schema, {"holes": {"step": bad}})
    assert contract.fill(built, "merge_ranges", {"holes": {"step": bad}}) == ("bad_reply:result_type:step", built)


def test_scope_is_named_before_result_type():
    built = archetyped(*SCAN_MERGE)
    reply = {"holes": {**{n: expr(t) for n, t in MERGED_RIGHT.items()}, "joins": expr("last + 1")}}
    assert contract.fill(built, "f", reply)[0] == "bad_reply:scope:last"


# ── An authored template declares its holes' result kinds: ``results`` ───────────────────────────────────────────────


def test_an_authored_template_types_its_holes_through_results():
    syntax = {"expr": ["Name", "Constant", "Compare", "Call", "BinOp"], "operator": ["Sub"], "expr_context": ["Load"]}
    built = one_hole(RETURN_HOLE, ["ch"], syntax)
    template = built["body"][0]["ast_template"]
    assert contract._template_rules(template)[3] == {} and contract._hole_scopes(built, "f")["result"]["result"] == "value"
    typed = copy.deepcopy(built)
    typed["body"][0]["ast_template"]["results"] = {"result": "condition"}
    assert contract.contract_verdict(typed) == "ok" and contract._template_rules(typed["body"][0]["ast_template"])[3] == {"result": "condition"}
    schema = contract.call_schema(typed, "f")
    for source, code in (("ch == 'X'", "filled"), ("ch - ch", "bad_reply:result_type:result"), ("str(ch)", "bad_reply:result_type:result")):
        reply = {"holes": {"result": expr(source)}}
        assert contract.fill(typed, "f", reply)[0] == code, source
        assert accepts(schema, reply) == (code == "filled"), source
        assert contract.fill(built, "f", reply)[0] == "filled", source  # untyped, the same template admits each


COMPARING = {"expr": ["Name", "Constant", "Compare"], "cmpop": ["Eq"], "expr_context": ["Load"]}


@pytest.mark.parametrize(
    ("results", "syntax", "valid"),
    [
        ({"result": "condition"}, COMPARING, True), ({"result": "int"}, COMPARING, True), ({"result": "str"}, COMPARING, True),
        ({}, COMPARING, True),
        ({"result": "value"}, COMPARING, False),  # an untyped hole is one results does not name
        ({"result": "boolean"}, COMPARING, False), ({"other": "condition"}, COMPARING, False), (["condition"], COMPARING, False),
        ({"step": "condition"}, COMPARING, False),  # a body hole has no result kind
        ({"result": "str"}, {**COMPARING, "expr": ["Compare", "Tuple"]}, False),  # no root a str can be under this syntax
    ],
)
def test_template_rules_validate_and_return_the_result_kinds(results, syntax, valid):
    template = {"signature": {"args": {"args": [{"arg": "x"}]}, "returns": None, "decorator_list": []},
                "code": [{"_type": "If", "test": {"$slot": "result"}, "body": {"$slot": "step"}}], "choices": {},
                "holes": {"result": "expr", "step": "body"}, "syntax": syntax, "results": results}
    status, holes, _excluded, given = contract._template_rules(template)
    assert (status == "ok") is valid
    assert (holes, given) == ((template["holes"], results) if valid else ({}, {}))


def test_the_substitution_carries_results_and_refuses_any_other_key():
    from uroboros.harness import decisions

    template = {"signature": {"args": {"args": []}, "returns": None, "decorator_list": []}, "code": [{"_type": "Return", "value": {"$slot": "r"}}],
                "choices": {}, "holes": {"r": "expr"}, "results": {"r": "int"}}
    status, cells = decisions.expand_ast_template(template, None, {"r": {"_type": "Constant", "value": 1}})
    assert status == "expanded" and cells["code"] == [{"_type": "Return", "value": {"_type": "Constant", "value": 1}}]
    assert decisions.expand_ast_template({**template, "notes": {}}, None, {"r": {"_type": "Constant", "value": 1}})[0] == "invalid_template"


def test_the_form_schema_offers_results_with_the_typed_kinds():
    shape = contract.contract_schema()["$defs"]["function"]["properties"]["ast_template"]["properties"]["results"]
    assert shape["additionalProperties"] == {"enum": list(contract.TYPED_RESULTS)} and set(contract.TYPED_RESULTS) == {"condition", "int", "str"}


def test_an_archetype_writes_its_typed_holes_into_its_template():
    template = contract._find(archetyped(*SCAN_MERGE), "f")[0]["ast_template"]
    assert template["results"] == {"invalid": "condition", "empty": "condition", "joins": "condition"}


def test_a_typed_root_compares_something_and_joins_two():
    """Measured live (isbn, 2026-11-12): the 4B wrote ``divisible``, a condition, as a comparison with nothing to
    compare, its arithmetic ``isbn_checksum(...) % 11`` left alone; Python refuses that only when the module compiles.
    A typed root's comparison has an operator and a comparator, and its boolean operation at least two values."""
    built = example("isbn.form.json")
    schema = contract.call_schema(built, "is_valid_isbn10")
    good = {"without_hyphens": expr("text.replace('-', '')"), "divisible": expr("total % 11 == 0")}
    assert accepts(schema, {"holes": good}) and contract.fill(built, "is_valid_isbn10", {"holes": good})[0] == "filled"
    for bad in ({"_type": "Compare", "left": expr("total % 11"), "ops": [], "comparators": []},
                {"_type": "BoolOp", "op": "And", "values": [expr("total == 0")]}):
        reply = {"holes": {**good, "divisible": bad}}
        assert not accepts(schema, reply)
        assert contract.fill(built, "is_valid_isbn10", reply) == ("bad_reply:result_type:divisible", built)


def test_isbns_authored_holes_are_typed_and_the_measured_text_condition_is_refused():
    built = example("isbn.form.json")
    digit = "is_valid_isbn10.isbn_checksum.isbn_digit"
    assert {h: s["result"] for h, s in contract._hole_scopes(built, digit).items()} == {"is_digit": "condition", "digit_value": "int", "is_last_x": "condition"}
    schema = contract.call_schema(built, digit)
    good = {"is_digit": expr("ch in '0123456789'"), "digit_value": expr("int(ch)"), "is_last_x": expr("ch == 'X' and last")}
    assert accepts(schema, {"holes": good}) and contract.fill(built, digit, {"holes": good})[0] == "filled"
    for hole, source in (("is_digit", "str('0123456789X')"), ("digit_value", "ch == '1'"), ("is_last_x", "'X'")):
        reply = {"holes": {**good, hole: expr(source)}}
        assert not accepts(schema, reply) and contract.fill(built, digit, reply) == (f"bad_reply:result_type:{hole}", built), source


def test_a_typed_comparison_cannot_leave_its_lists_out():
    """An absent list field reads as empty (``ast_from_json``), so the schema requires the fields it holds to a length."""
    built = example("isbn.form.json")
    schema = contract.call_schema(built, "is_valid_isbn10")
    good = {"without_hyphens": expr("text.replace('-', '')")}
    for bad in ({"_type": "Compare", "left": expr("total % 11")}, {"_type": "BoolOp", "op": "Or"}):
        reply = {"holes": {**good, "divisible": bad}}
        assert not accepts(schema, reply)
        assert contract.fill(built, "is_valid_isbn10", reply) == ("bad_reply:result_type:divisible", built)


@pytest.mark.parametrize(
    "change",
    [
        None,  # not a template at all
        {"holes": ["result"]}, {"syntax": []}, {"holes": {}, "syntax": COMPARING},  # limits on no hole
        {"holes": {"result": "expression"}}, {"holes": {"1x": "expr"}},
        {"syntax": {"expr": ["Nope"]}}, {"syntax": {"expr": []}}, {"syntax": {"expr": ["Name", "Name"]}}, {"syntax": {"stmt": ["Import"]}},
    ],
)
def test_template_rules_refuse_a_malformed_template(change):
    template = {"signature": {"args": {"args": []}, "returns": None, "decorator_list": []}, "code": [{"_type": "Return", "value": {"$slot": "result"}}],
                "choices": {}, "holes": {"result": "expr"}, "syntax": COMPARING}
    assert contract._template_rules(template)[0] == "ok"
    assert contract._template_rules(None if change is None else {**template, **change}) == ("invalid_template", {}, (), {})
