"""Check flat-to-module relocation against the selected source and public command."""

import ast
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path

import pytest

from uroboros.harness import contract, detective, module_layout, premises

LAYOUT = {"measure": "measure_cmd", "width": "width_logic"}
CLI = {"module": "measure_cmd", "function": "measure", "error_text": "bad argument", "error_exit": 9}


def node(name, statements, children=()):
    status, code = contract.json_from_ast(ast.parse(statements).body)
    assert status == "ok"
    return {
        "function": name, "doc": {"prose": "Count supplied characters.", "operations": [{"category": "VALUE", "what": "count"}]},
        "intent_test": {"source": f"def test_count():\n    assert {name}('a') == 1\n",
                        "covers": [{"category": "VALUE"}, {"category": "OUTPUT", "operator": "const"}]},
        "signature": {"args": {"args": [{"arg": "text", "annotation": {"_type": "Name", "id": "str", "ctx": "Load"}}]}},
        "code": code, "objects": [], "functions": list(children),
        "premises": {"status": "proposed", "inputs": {"text": "str"}, "relations": [
            {"id": "count", "when": [], "holds": "result == len(text)", "clause": "Count supplied characters."}],
            "authored": {"kind": "model", "model": "fixture", "call": "draft"}},
    }


def unit_for(root):
    unit = {"format": contract.FORMAT, "path": "selected.py", "doc": "Measure text.", "objects": [],
            "imports": [], "test_imports": [], "detective": list(contract.DETECTIVE_ORDER), "body": [root]}
    assert contract.contract_verdict(unit) == "ok"
    for qualname, _, _, _ in contract.elements(unit):
        status, unit = premises.confirm(unit, qualname, "fixture reviewer", {"kind": "model", "model": "fixture", "call": "review"})
        assert status == "confirmed"
    return unit


@pytest.fixture
def unit():
    return unit_for(node("measure", "return width(text)", [node("width", "if not text:\n    raise ValueError()\nreturn len(text)")]))


def selected(unit):
    status, source = contract.render_module(unit)
    assert status == "ok", status
    return source


def command(directory, arguments):
    argv = detective.sandboxed([sys.executable, "-E", "-s", "-B", "-S", *arguments], directory)
    if argv[0] != detective.SANDBOX_EXEC:
        pytest.skip("Detective sandbox required to execute selected source")
    result = subprocess.run(argv, cwd=directory, stdin=subprocess.DEVNULL, capture_output=True, timeout=5, check=False)
    return result.returncode, result.stdout, result.stderr


@pytest.mark.parametrize("cli_module", ["measure_cmd", "public_command"])
def test_materialization_records_files_and_runs_the_checked_interfaces(tmp_path, unit, cli_module):
    source = selected(unit)
    cli = {**CLI, "module": cli_module}
    out = tmp_path / "delivery"
    written = module_layout.materialize(unit, source, LAYOUT, cli, out)
    assert written["outcome"] == "written", written
    assert written["files"] == {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir()}
    assert written["edges"]["measure_cmd"] == ["width_logic"]
    if cli_module == "public_command":
        assert written["edges"][cli_module] == ["measure_cmd"]
    original = {f.name: ast.dump(f) for f in ast.parse(source).body if isinstance(f, ast.FunctionDef)}
    emitted = {f.name: ast.dump(f) for p in out.iterdir() for f in ast.parse(p.read_text()).body if isinstance(f, ast.FunctionDef)}
    assert emitted == original
    assert written["owners"] == {
        qualname: {
            "owner": f"{LAYOUT[name]}.py::{name}",
            "source_sha256": written["files"][f"{LAYOUT[name]}.py"],
            "function_sha256": hashlib.sha256(original[name].encode()).hexdigest(),
        }
        for qualname, name in [("measure", "measure"), ("measure.width", "width")]
    }
    assert command(out, ["-c", f'from {cli_module} import measure; print(measure("abc"))']) == (0, b"3\n", b"")
    assert command(out, ["-m", cli_module, "aa"]) == (0, b"2\n", b"")
    for args in ([], [""], ["a", "b"]):
        assert command(out, ["-m", cli_module, *args]) == (9, b"", b"bad argument\n")


@pytest.mark.parametrize(("layout", "cli", "reason"), [
    ({}, CLI, "mapping"),
    ({"measure": "measure_cmd"}, CLI, "function_mapping"),
    ({**LAYOUT, "width": "sys"}, CLI, "mapping"),
    ({**LAYOUT, "width": "pytest"}, CLI, "mapping"),
    ({**LAYOUT, "width": "../logic"}, CLI, "mapping"),
    ({**LAYOUT, "width": "MEASURE_CMD"}, CLI, "module_collision"),
    (LAYOUT, {**CLI, "module": "width_logic"}, "module_cycle"),
    (LAYOUT, {**CLI, "function": "undefined"}, "cli_name"),
    (LAYOUT, {**CLI, "error_exit": True}, "cli_error"),
    (LAYOUT, {**CLI, "error_text": "bad\n"}, "cli_error"),
    (LAYOUT, {**CLI, "error_text": "\ud800"}, "cli_error"),
])
def test_invalid_layouts_never_create_files(unit, tmp_path, layout, cli, reason):
    result = module_layout.materialize(unit, selected(unit), layout, cli, tmp_path / "delivery")
    assert result["code"] == "layout:" + reason
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize(("body", "reason"), [
    ("return len(text)", "missing_call"),
    ("fn = width\nreturn fn(text)", "indirect_function"),
    ("width = len\nreturn width(text)", "shadowed_function"),
    ("return unknown(text) + width(text)", "undeclared_global"),
    ("return globals()['width'](text)", "undeclared_global"),
    ("return width(text).__class__", "unsupported_expression"),
])
def test_source_edges_match_direct_declared_helpers(tmp_path, body, reason):
    unit = unit_for(node("measure", body, [node("width", "return len(text)")]))
    result = module_layout.materialize(unit, selected(unit), LAYOUT, CLI, tmp_path / "out")
    assert result["code"] == "layout:" + reason, result
    assert list(tmp_path.iterdir()) == []


def test_unconfirmed_or_substituted_source_is_refused_without_writes(unit, tmp_path):
    source = selected(unit)
    out = tmp_path / "delivery"
    assert module_layout.materialize(unit, source.replace("return width(text)", "return 0"), LAYOUT, CLI, out)["code"] == "layout:source_mismatch"
    assert module_layout.materialize(unit, "def broken(", LAYOUT, CLI, out)["code"] == "layout:source_parse"
    changed = deepcopy(unit)
    changed["body"][0]["premises"]["confirmation"]["restatement"] = "0" * 64
    assert module_layout.check_layout(changed, LAYOUT, CLI)["code"] == "layout:premises"
    assert list(tmp_path.iterdir()) == []


def test_racing_or_repeated_materializations_cannot_replace_previous_output(tmp_path, unit):
    source = selected(unit)
    out = tmp_path / "delivery"
    with ThreadPoolExecutor(max_workers=2) as workers:
        results = list(workers.map(lambda _: module_layout.materialize(unit, source, LAYOUT, CLI, out), range(2)))
    assert sorted(result["code"] for result in results) == ["layout:destination_exists", "layout:written"]
    entry = out / "measure_cmd.py"
    entry.write_text("existing")
    assert module_layout.materialize(unit, source, LAYOUT, CLI, out)["code"] == "layout:destination_exists"
    assert entry.read_text() == "existing"
    assert list(tmp_path.iterdir()) == [out]


def test_unmapped_globals_and_non_string_entry_are_refused(unit):
    unit["imports"] = ["import sys"]
    assert module_layout.check_layout(unit, LAYOUT, CLI)["code"] == "layout:module_import"
    root = node("measure", "return 1")
    root["premises"]["inputs"]["text"] = "int"
    changed = unit_for(root)
    assert module_layout.check_layout(changed, {"measure": "logic"}, CLI)["code"] == "layout:entry_input"


def test_prefill_layout_and_future_annotations_are_supported(unit, tmp_path):
    unit["imports"] = ["from __future__ import annotations"]
    filled = deepcopy(unit)
    for _, _, part, _ in contract.elements(unit):
        part["ast_template"] = {"signature": part["signature"], "holes": {"result": "expr"}, "choices": {},
                                "code": [{"_type": "Return", "value": {"$slot": "result"}}]}
        part["signature"] = part["code"] = None
    assert module_layout.check_layout(unit, LAYOUT, CLI)["outcome"] == "ready"
    assert module_layout.materialize(unit, selected(filled), LAYOUT, CLI, tmp_path / "out")["code"] == "layout:selected_source"
    finished = module_layout.materialize(filled, selected(filled), LAYOUT, CLI, tmp_path / "out")
    assert finished["outcome"] == "written", finished
    assert command(tmp_path / "out", ["-m", CLI["module"], "yes"]) == (0, b"3\n", b"")


def test_module_count_covers_the_whole_delivery_including_cli(unit):
    assert module_layout.check_layout(unit, dict.fromkeys(LAYOUT, CLI["module"]), CLI)["code"] == "layout:module_count"
    four = unit_for(node("measure", "return width(text) + extra(text)", [
        node("width", "return len(text)"), node("extra", "return 0")]))
    result = module_layout.check_layout(four, {**LAYOUT, "extra": "other_logic"}, {**CLI, "module": "public_cmd"})
    assert result["code"] == "layout:module_count" and result["detail"] == "4"


def test_single_command_reaches_every_application_module_before_materialization(tmp_path):
    separated = unit_for(node("measure", "return len(text)"))
    separated["body"].extend(unit_for(node("unused", "return len(text)"))["body"])
    mapping = {"measure": "measure_cmd", "unused": "spare_module"}
    reason = {"outcome": "refused", "code": "layout:unreachable_modules", "detail": ["spare_module"]}
    assert module_layout.check_layout(separated, mapping, CLI) == reason
    assert module_layout.materialize(separated, selected(separated), mapping, CLI, tmp_path / "out") == reason
    assert not (tmp_path / "out").exists()

    single = unit_for(node("measure", "return len(text)"))
    valid = module_layout.check_layout(single, {"measure": "measure_logic"}, CLI)
    assert valid["outcome"] == "ready" and valid["edges"] == {"measure_cmd": ["measure_logic"], "measure_logic": []}


def test_arity_and_annotated_string_input_match_the_confirmed_parameters(unit):
    arg = unit["body"][0]["signature"]["args"]["args"][0]
    arg["annotation"]["id"] = "int"
    assert module_layout.check_layout(unit, LAYOUT, CLI)["code"] == "layout:entry_input"
    root = node("measure", "return width(text)", [node("width", "return len(text)")])
    root["signature"]["args"]["args"].append({"arg": "limit"})
    root["premises"]["inputs"]["limit"] = "int"
    assert module_layout.check_layout(unit_for(root), LAYOUT, CLI)["code"] == "layout:entry_signature"


def test_invalid_source_destination_and_partial_write_leave_no_delivery(unit, tmp_path, monkeypatch):
    out = tmp_path / "out"
    source = selected(unit)
    assert module_layout.materialize(unit, source.encode(), LAYOUT, CLI, out)["code"] == "layout:source_parse"
    assert module_layout.materialize(unit, source, LAYOUT, CLI, None)["code"] == "layout:destination"
    out.symlink_to(tmp_path / "missing", target_is_directory=True)
    assert module_layout.materialize(unit, source, LAYOUT, CLI, out)["code"] == "layout:destination_exists"
    out.unlink()
    write = Path.write_bytes

    def fail_on_second_file(path, data):
        if path.name == "width_logic.py":
            raise OSError("injected write failure")
        return write(path, data)

    monkeypatch.setattr(Path, "write_bytes", fail_on_second_file)
    assert module_layout.materialize(unit, source, LAYOUT, CLI, out)["code"] == "layout:write"
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("bad", [None, True, [], "float", "int | str"])
def test_invalid_declared_result_is_refused_before_construction(bad):
    assert module_layout.check_bindings(LAYOUT, {**CLI, "return_type": bad})["code"] == "layout:return_type"


def test_selected_annotation_must_match_before_the_function_is_published(unit, tmp_path):
    cli = {**CLI, "return_type": "int"}
    root = unit["body"][0]
    for wrong in (None, {"_type": "Name", "id": "bool", "ctx": "Load"}):
        root["signature"]["returns"] = wrong
        result = module_layout.materialize(unit, selected(unit), LAYOUT, cli, tmp_path / "delivery")
        assert result["code"] == "layout:entry_return_annotation" and result["detail"]["required"] == "int"
        assert not (tmp_path / "delivery").exists()
    root["signature"]["returns"] = {"_type": "Name", "id": "int", "ctx": "Load"}
    root["ast_template"] = {"signature": root["signature"], "holes": {"result": "expr"}, "choices": {},
                            "code": [{"_type": "Return", "value": {"$slot": "result"}}]}
    root["signature"] = root["code"] = None
    assert module_layout.check_layout(unit, LAYOUT, cli)["code"] == "layout:ready"


@pytest.mark.parametrize(("result_type", "value"), [("int", "'1'"), ("int", "True"), ("str", "1")])
def test_typed_process_never_prints_a_wrongly_typed_success(tmp_path, result_type, value):
    root = node("measure", "return " + value)
    root["signature"]["returns"] = {"_type": "Name", "id": result_type, "ctx": "Load"}
    unit = unit_for(root)
    cli = {**CLI, "return_type": result_type}
    out = tmp_path / "delivery"
    written = module_layout.materialize(unit, selected(unit), {"measure": "measure_logic"}, cli, out)
    assert written["code"] == "layout:written", written
    process = command(out, ["-m", cli["module"], "x"])
    assert process[0] != 0 and process[0] != cli["error_exit"] and process[1] == b""
    assert b"TypeError" in process[2]


def test_ownership_hashes_source_independently_of_function_structure(tmp_path, unit):
    out = tmp_path / "delivery"
    cli = {**CLI, "module": "public_command"}
    receipt = module_layout.materialize(unit, selected(unit), LAYOUT, cli, out)
    assert receipt["outcome"] == "written"
    sources = {path.name: path.read_bytes() for path in out.iterdir()}
    assert module_layout.ownership(unit, LAYOUT, sources) == receipt["owners"]

    changed = {**sources, "width_logic.py": b"# additional context\n" + sources["width_logic.py"]}
    verified = module_layout.ownership(unit, LAYOUT, changed)
    assert verified["measure"] == receipt["owners"]["measure"]
    assert verified["measure.width"] == {
        **receipt["owners"]["measure.width"],
        "source_sha256": hashlib.sha256(changed["width_logic.py"]).hexdigest(),
    }


@pytest.mark.parametrize(("change", "code"), [
    ("missing", "ownership_missing"), ("duplicate", "ownership_duplicate"),
    ("moved", "ownership_location"), ("async", "ownership_location"),
    ("edited", "ownership_function"), ("invalid_utf8", "ownership_source"),
    ("string_bytes", "ownership_inputs"),
])
def test_ownership_refuses_unverified_emitted_functions(tmp_path, unit, change, code):
    out = tmp_path / "delivery"
    receipt = module_layout.materialize(unit, selected(unit), LAYOUT, CLI, out)
    assert receipt["outcome"] == "written"
    sources = {path.name: path.read_bytes() for path in out.iterdir()}
    target = "width_logic.py"
    _, declaration, body = sources[target].partition(b"def width")
    fn = declaration + body
    if change == "missing":
        sources.pop(target)
    elif change == "duplicate":
        sources[target] += b"\n" + fn
    elif change == "moved":
        sources.pop(target)
        sources["measure_cmd.py"] += b"\n" + fn
    elif change == "async":
        sources[target] = sources[target].replace(b"def width", b"async def width")
    elif change == "edited":
        sources[target] = sources[target].replace(b"return len(text)", b"return 42")
    elif change == "invalid_utf8":
        sources[target] = b"\xff"
    else:
        sources[target] = sources[target].decode()
    assert module_layout.ownership(unit, LAYOUT, sources)["code"] == "layout:" + code


def test_materialization_refuses_invalid_ownership_before_any_write(tmp_path, unit, monkeypatch):
    render = module_layout._render

    def wrong_owner(*args):
        verdict, sources = render(*args)
        assert not verdict
        sources["width_logic.py"] = sources["width_logic.py"].replace(b"return len(text)", b"return 42")
        return verdict, sources

    monkeypatch.setattr(module_layout, "_render", wrong_owner)
    out = tmp_path / "delivery"
    result = module_layout.materialize(unit, selected(unit), LAYOUT, CLI, out)
    assert result == {"outcome": "refused", "code": "layout:ownership_function", "detail": "measure.width"}
    assert list(tmp_path.iterdir()) == []
