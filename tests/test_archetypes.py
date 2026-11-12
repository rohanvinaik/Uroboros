"""The archetype catalogue (docs/ARCHITECTURE.md, The build, item 9; scenario S12): control flow the model never writes.
The author names an archetype and its parameters; seating expands it into a template whose holes are expressions; a
fill of those expressions renders a function that runs as the archetype says."""

from __future__ import annotations

import ast
import copy
import json
import re
from pathlib import Path

import pytest

from uroboros.harness import archetypes, contract

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def expr(source: str) -> dict:
    return contract.json_from_ast(ast.parse(source, mode="eval").body)[1]


def form(archetype: dict, imports: tuple = (), **entry) -> dict:
    """A one-function module in the seat's form whose function ``f`` names ``archetype``."""
    return {
        "format": contract.FORMAT, "path": "m.py", "doc": "A module.", "imports": list(imports), "objects": [],
        "test_imports": ["from m import f"],
        "body": [{
            "function": "f", "doc": {"prose": "A function.", "operations": [{"category": "VALUE", "what": "a value"}]},
            "intent_test": {"source": "def test_f():\n    assert f is not None\n",
                            "covers": [{"category": "VALUE", "subject": "f", "range": "any"}],
                            "never": [{"category": "OUTPUT", "subject": "f", "operator": "none", "range": "any"}]},
            "objects": [], "combines": [], "signature": None, "code": None, "archetype": archetype, **entry,
        }],
    }


def written(archetype: dict, holes: dict, imports: tuple = ()) -> tuple:
    """The archetype seated, filled with ``holes`` (Python source by hole) and rendered: ``(source, f)``."""
    code, built = contract.seat_contract(form(archetype, imports))
    assert code == "ok" and contract.contract_verdict(built) == "ok", code
    status, filled = contract.fill(built, "f", {"holes": {name: expr(text) for name, text in holes.items()}})
    assert status == "filled", status
    status, source = contract.render_module(filled)
    assert status == "ok", status
    space: dict = {}
    exec(compile(source, "m.py", "exec"), space)
    return source, space["f"]


def raises(f, *args) -> bool:
    try:
        f(*args)
    except ValueError:
        return True
    return False


SCAN_MERGE = {"name": "scan_merge", "params": {"items": "ranges", "fields": ["start", "end"]}}
S12_HOLES = {"invalid": "start > end", "empty": "start == end", "joins": "start <= merged[-1][1]",
             "extended": "(merged[-1][0], max(merged[-1][1], end))", "fresh": "(start, end)"}


def test_scan_merge_expands_into_the_five_holes_the_scenario_names():
    status, template = archetypes.expand(SCAN_MERGE, {"function": "merge_ranges"})
    assert status == "expanded" and list(template["holes"]) == ["invalid", "empty", "joins", "extended", "fresh"]
    assert set(template["holes"].values()) == {"expr"} and template["choices"] == {}
    assert template["signature"] == {"args": {"args": [{"arg": "ranges"}]}, "returns": None, "decorator_list": []}
    source, merge = written(SCAN_MERGE, S12_HOLES)
    function = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef))
    assert ast.unparse(ast.Module(body=function.body[1:], type_ignores=[])).splitlines() == [
        "for start, end in ranges:",
        "    if start > end:",
        "        raise ValueError((start, end))",
        "merged = []",
        "for start, end in sorted(ranges):",
        "    if start == end:",
        "        continue",
        "    if merged and start <= merged[-1][1]:",
        "        merged[-1] = (merged[-1][0], max(merged[-1][1], end))",
        "    else:",
        "        merged.append((start, end))",
        "return merged",
    ]
    assert merge([(3, 5), (1, 3), (7, 7), (8, 9)]) == [(1, 5), (8, 9)] and raises(merge, [(1, 2), (3, 1)])


def test_the_ranges_example_seats_with_the_archetype_in_place_of_its_template():
    example = json.loads((EXAMPLES / "ranges.form.json").read_text())
    node = example["body"][0]
    node.pop("ast_template")
    node.pop("premises", None)
    node["archetype"] = SCAN_MERGE
    code, built = contract.seat_contract(example)
    assert code == "ok" and contract.contract_verdict(built) == "ok"
    seated = built["body"][0]
    assert seated["archetype"] == SCAN_MERGE and set(seated["ast_template"]["holes"]) == {"invalid", "empty", "joins", "extended", "fresh"}
    form = contract.seat_form(built)
    again = form["body"][0]
    assert again["archetype"] == SCAN_MERGE and "ast_template" not in again
    code, reseated = contract.seat_contract(copy.deepcopy(form))
    assert code == "ok" and reseated["body"][0]["ast_template"] == seated["ast_template"]


def test_a_revision_of_an_archetypes_parameters_never_keeps_the_old_template():
    """The archetype stands in place of the template: seating re-expands it every time, so changed parameters give
    their own template, and a template given beside the archetype that is not its expansion is refused."""
    example = json.loads((EXAMPLES / "ranges.form.json").read_text())
    node = example["body"][0]
    node.pop("ast_template")
    node.pop("premises", None)
    node["archetype"] = SCAN_MERGE
    built = contract.seat_contract(copy.deepcopy(example))[1]
    renamed = copy.deepcopy(example)
    renamed["body"][0]["archetype"] = {**SCAN_MERGE, "params": {**SCAN_MERGE["params"], "fields": ["low", "high"]}}
    code, revised = contract.seat_contract(renamed)
    assert code == "ok" and revised["body"][0]["ast_template"] != built["body"][0]["ast_template"]
    stale = copy.deepcopy(renamed)
    stale["body"][0]["ast_template"] = built["body"][0]["ast_template"]
    assert contract.seat_contract(stale)[0] == "archetype:template_differs:merge_ranges"
    same = copy.deepcopy(example)
    same["body"][0]["ast_template"] = built["body"][0]["ast_template"]
    assert contract.seat_contract(same)[0] == "ok"


# Each archetype with parameters, a fill, and what the rendered function must do.
CASES = {
    "scan_merge": (SCAN_MERGE["params"], S12_HOLES, (), lambda f: f([(1, 3), (3, 5)]) == [(1, 5)] and f([(1, 2), (4, 5)]) == [(1, 2), (4, 5)] and raises(f, [(2, 1)])),
    "fold": ({"items": "values", "item": ["v"], "acc": "total", "initial": 0}, {"step": "total + v", "result": "total"}, (), lambda f: f([1, 2, 3]) == 6 and f([]) == 0),
    "filter_map": ({"items": "words", "item": ["w"]}, {"keep": "len(w) > 2", "value": "w.upper()"}, (), lambda f: f(["ab", "abc", "xyzw"]) == ["ABC", "XYZW"]),
    "guard_then_compute": ({"subject": "age", "args": ["age"]}, {"refused": "age < 0", "result": "age * 2"}, (), lambda f: f(4) == 8 and raises(f, -1)),
    "decision_table": (
        {"subject": "age", "table": [[12, "child"], [19, "teen"], [64, "adult"]], "otherwise": "senior"},
        {"refused": "age < 0", "within": "age <= edge"}, (),
        lambda f: [f(a) for a in (0, 12, 13, 19, 20, 64, 65)] == ["child", "child", "teen", "teen", "adult", "adult", "senior"] and raises(f, -1),
    ),
    "search_first": ({"items": "values", "item": ["v"], "missing": None}, {"found": "v < 0", "result": "-v"}, (), lambda f: f([3, -4, -5]) == 4 and f([1]) is None),
    "regex_parse": (
        {"text": "text", "pattern": r"(\d+)h"}, {"refused": "int(groups[0]) > 23", "result": "int(groups[0]) * 3600"}, ("import re",),
        lambda f: f("2h") == 7200 and raises(f, "24h") and raises(f, "2m"),
    ),
    "collect_mapping": (
        {"args": ["text"], "item": ["line"], "key": "key", "value": "value"},
        {"lines": "text.splitlines()", "skip": "line.strip() == ''", "entry": "(line.split('=')[0].strip(), line.split('=')[1].strip())"}, (),
        lambda f: f("a = 1\n\nb=2") == {"a": "1", "b": "2"} and raises(f, "a=1\na=2"),
    ),
}


def if_tested(source: str) -> set:
    """The holes a scaffold tests: each standing as an ``if``'s test, or as an operand of the ``and`` that is one."""
    tree = ast.parse(re.sub(r"\{[A-Za-z_]+\}", "x", source))
    tests = [node.test for node in ast.walk(tree) if isinstance(node, ast.If)]
    operands = [o for test in tests for o in (test.values if isinstance(test, ast.BoolOp) else [test])]
    return {o.id.removeprefix("HOLE_") for o in operands if isinstance(o, ast.Name) and o.id.startswith("HOLE_")}


def test_the_catalogue_is_complete_and_each_entry_is_well_formed():
    assert set(CATALOG_NAMES) == set(archetypes.CATALOG) and 6 <= len(archetypes.CATALOG) <= 8
    for name, entry in archetypes.CATALOG.items():
        assert set(entry) == {"doc", "params", "source", "holes", "results", "syntax"}, name
        assert set(entry["params"].values()) <= set(archetypes.PARAM_KINDS) and "args" not in entry["params"], name
        assert set(re.findall(r"HOLE_([A-Za-z0-9_]+)", entry["source"])) == set(entry["holes"]), name
        assert all(isinstance(what, str) and what for what in entry["holes"].values()), name
        # Each hole states its result kind: a condition exactly where the scaffold tests it, else a value.
        assert {hole for hole, kind in entry["results"].items() if kind == "condition"} == if_tested(entry["source"]), name
        assert set(entry["results"]) == set(entry["holes"]) and set(entry["results"].values()) <= {"condition", "value"}, name
        assert archetypes._results_hold(entry["results"], set(entry["holes"]), entry["syntax"]), name


CATALOG_NAMES = sorted(CASES)


@pytest.mark.parametrize("name", CATALOG_NAMES)
def test_every_archetype_expands_fills_and_runs_as_it_says(name):
    params, holes, imports, behaves = CASES[name]
    status, template = archetypes.expand({"name": name, "params": params}, {"function": "f"})
    assert status == "expanded" and contract._template_rules(template)[0] == "ok"
    assert set(template["holes"]) == set(holes) and set(template["holes"].values()) == {"expr"}
    _source, f = written({"name": name, "params": params}, holes, imports)
    assert behaves(f)
    shown = archetypes.notes({"name": name, "params": params})
    assert set(shown) == set(holes) and not any("{" in text for text in shown.values())


def test_a_pattern_is_fixed_or_a_choice_and_never_written_by_the_model():
    fixed = archetypes.expand({"name": "regex_parse", "params": {"text": "text", "pattern": r"(\d+)h"}}, {})[1]
    assert fixed["choices"] == {} and "pattern" not in fixed["holes"]
    assert fixed["code"][0]["value"]["args"][0] == {"_type": "Constant", "value": r"(\d+)h"}
    offered = {"hours": r"(\d+)h", "minutes": r"(\d+)m"}
    status, chosen = archetypes.expand({"name": "regex_parse", "params": {"text": "text", "pattern": offered}}, {})
    assert status == "expanded" and set(chosen["choices"]["pattern"]) == {"hours", "minutes"} and "pattern" not in chosen["holes"]
    assert {"$slot": "pattern"} in chosen["code"][0]["value"]["args"]
    code, built = contract.seat_contract(form({"name": "regex_parse", "params": {"text": "text", "pattern": offered}}, ("import re",)))
    reply = {"choices": {"pattern": "minutes"}, "holes": {"refused": expr("False"), "result": expr("int(groups[0])")}}
    status, filled = contract.fill(built, "f", reply)
    assert code == "ok" and status == "filled" and r"re.fullmatch('(\\d+)m', text)" in contract.render_module(filled)[1]


@pytest.mark.parametrize(
    ("archetype", "function", "code"),
    [
        ({"name": "loop_forever", "params": {}}, {}, "unknown:loop_forever"),
        ({"name": "scan_merge"}, {}, "params:form"),
        ({"name": "scan_merge", "params": {"items": "ranges"}}, {}, "params:missing:fields"),
        ({"name": "scan_merge", "params": {**SCAN_MERGE["params"], "gap": 1}}, {}, "params:unknown:gap"),
        ({"name": "scan_merge", "params": {"items": "ranges", "fields": ["start", "start"]}}, {}, "params:bad:fields"),
        ({"name": "scan_merge", "params": {"items": "ranges", "fields": ["start", "class"]}}, {}, "params:bad:fields"),
        ({"name": "scan_merge", "params": {"items": "ranges", "fields": ["ranges", "end"]}}, {}, "params:clash:ranges"),
        ({"name": "scan_merge", "params": {**SCAN_MERGE["params"], "args": ["spans"]}}, {}, "params:not_an_argument:items"),
        ({"name": "scan_merge", "params": SCAN_MERGE["params"]}, {"premises": {"inputs": {"spans": "list"}}}, "params:not_an_argument:items"),
        ({"name": "regex_parse", "params": {"text": "text", "pattern": "(unclosed"}}, {}, "params:bad:pattern"),
        ({"name": "decision_table", "params": {"subject": "age", "table": [[1, 2, 3]], "otherwise": None}}, {}, "params:bad:table"),
        ({"name": "collect_mapping", "params": {"item": ["line"], "key": "key", "value": "value"}}, {}, "params:missing:args"),
        ({"name": "fold", "params": {"items": "xs", "item": ["x"], "acc": "acc", "initial": float("nan")}}, {}, "params:bad:initial"),
    ],
)
def test_expand_names_each_fault(archetype, function, code):
    assert archetypes.expand(archetype, function) == (code, None)


BROKEN = {"doc": "A broken entry.", "params": {"subject": "arg"}, "source": "if HOLE_test:\n    return {subject}\nreturn HOLE_value\n",
          "holes": {"test": "the test", "value": "the value"}, "results": {"test": "condition", "value": "value"},
          "syntax": {"expr": ["Name", "Constant", "Compare"], "cmpop": ["Eq"], "expr_context": ["Load"]}}


@pytest.mark.parametrize(
    ("change", "code"),
    [
        ({}, "expanded"),
        ({"source": "if HOLE_test\n    return {subject}\nreturn HOLE_value\n"}, "bad_source:syntax"),
        ({"source": "if HOLE_test:\n    return {subject}\nreturn HOLE_value + len(t'{subject}')\n"}, "bad_source:syntax"),  # no grammar node
        ({"source": "if HOLE_test:\n    return {subject}\nreturn HOLE_other\n"}, "bad_source:holes"),
        ({"source": "HOLE_test = 1\nif HOLE_test:\n    return {subject}\nreturn HOLE_value\n"}, "bad_source:holes"),
        ({"source": "if HOLE_test:\n    return {absent}\nreturn HOLE_value\n"}, "bad_source:placeholder:absent"),
        ({"results": {"test": "condition"}}, "bad_source:results"),
        ({"results": {"test": "boolean", "value": "value"}}, "bad_source:results"),
        ({"results": {"test": "condition", "value": "str"}, "syntax": {"expr": ["Compare", "Tuple"], "cmpop": ["Eq"], "expr_context": ["Load"]}},
         "bad_source:results"),  # no root a str can be under that syntax
        ({"syntax": {"expr": ["Name", "Constant", "Compare", "Nope"], "cmpop": ["Eq"], "expr_context": ["Load"]}}, "bad_source:template"),
    ],
)
def test_a_broken_catalogue_entry_is_named_and_never_expands(monkeypatch, change, code):
    monkeypatch.setitem(archetypes.CATALOG, "broken", {**BROKEN, **change})
    status, template = archetypes.expand({"name": "broken", "params": {"subject": "x"}}, {})
    assert status == code and (template is None) == (code != "expanded")


@pytest.mark.parametrize(
    ("results", "syntax", "holds"),
    [
        ({"a": "condition"}, {"expr": ["Compare"]}, True),
        ({"a": "condition"}, {"expr": ["Tuple"]}, False),
        ({"a": "condition"}, {"expr": ["UnaryOp"], "unaryop": ["USub"]}, False),  # a not is the only unary condition
        ({"a": "condition"}, {"expr": ["UnaryOp"], "unaryop": ["Not"]}, True),
        ({"a": "condition"}, {"expr": ["UnaryOp"]}, True),  # an operator family the syntax leaves open
        ({"a": "int"}, {"expr": ["BinOp"], "operator": ["Div"]}, False),
        ({"a": "value"}, {"expr": ["Tuple"]}, True),
        ({"a": "condition"}, {}, True),
        ({"a": "condition", "b": "value"}, {"expr": ["Compare"]}, False),
        (["condition"], {"expr": ["Compare"]}, False),
    ],
)
def test_each_hole_has_one_kind_some_root_can_be(results, syntax, holds):
    assert archetypes._results_hold(results, {"a"}, syntax) is holds


def test_the_signature_comes_from_args_then_the_premises_then_the_arg_parameters():
    params = SCAN_MERGE["params"]
    args = lambda template: [a["arg"] for a in template["signature"]["args"]["args"]]  # noqa: E731
    assert args(archetypes.expand(SCAN_MERGE, {})[1]) == ["ranges"]
    assert args(archetypes.expand(SCAN_MERGE, {"premises": {"inputs": {"ranges": "list", "gap": "int"}}})[1]) == ["ranges", "gap"]
    assert args(archetypes.expand({"name": "scan_merge", "params": {**params, "args": ["ranges", "limit"]}}, {})[1]) == ["ranges", "limit"]


def test_seating_names_an_archetype_that_does_not_expand():
    assert contract.seat_contract(form({"name": "loop_forever", "params": {}})) == ("archetype:unknown:loop_forever:f", None)


def test_the_request_the_line_sends_shows_what_each_hole_computes():
    """The hole notes live in the catalogue, never in the template; ``call_context`` shows them, so the request
    ``call_payload`` builds, the one the line sends, carries each, with the archetype's parameters written in."""
    code, built = contract.seat_contract(form(SCAN_MERGE))
    assert code == "ok"
    request = contract.call_payload(built, "f", contract.MODELS[contract.LINE_MODEL], "ollama")
    text = request["payload"]["messages"][-1]["content"]
    shown = json.loads(text)["function"]["hole_notes"]
    assert shown == archetypes.notes(SCAN_MERGE) and set(shown) == set(S12_HOLES)
    for note in shown.values():
        assert json.dumps(note, ensure_ascii=False) in text
    assert "hole_notes" not in built["body"][0]["ast_template"]
    plain = contract.seat_contract(form(SCAN_MERGE))[1]
    del plain["body"][0]["archetype"]
    assert "hole_notes" not in contract.call_context(plain, "f")["function"]
