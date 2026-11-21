"""Materialize a selected, confirmed flat function contract into importable modules.

check_bindings(layout, cli) validates flat names, module count and command shape
before any review or compiler result. check_edges(unit, layout, cli) checks the
module graph derived from the semantic contract. check_layout(unit, layout, cli)
validates the mapping from every emitted function
name to two or three modules including the unary string command. It returns ready + module edges,
or refused + a code. materialize(unit, source, layout, cli, out) accepts only
the selected filled contract's rendered AST. A direct call must name the helper
declared by the contract. A module imports exactly the helpers it uses. The CLI
module exports its callable and adds a main guard. Success publishes one fresh
directory and returns written + per-file SHA256 hashes, dependency edges and
ownership evidence. ownership(unit, layout, sources) independently binds each
original contract function to the definition and bytes of its emitted module.
An optional return_type of int or str must match the selected callable's own
return annotation. The command enforces that exact Python type on every return.
Integration checks the declaration against confirmed teaching and runtime calls.

This first boundary admits ordinary functions, a module docstring and postponed
annotations. Other globals, executable signatures and reflective bindings have
no checked relocation and receive a refusal. Compilation here never runs source.
"""

from __future__ import annotations

import ast
import builtins
import fcntl
import hashlib
import keyword
import os
import symtable
import sys
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from tempfile import TemporaryDirectory

from . import contract, premises

_SAFE_GLOBALS = frozenset(
    ["abs", "all", "any", "bool", "bytes", "chr", "dict", "divmod", "enumerate", "filter", "float", "frozenset", "int", "isinstance", "issubclass", "iter", "len", "list", "map", "max", "min", "next", "ord", "pow", "range", "reversed", "round", "set", "slice", "sorted", "str", "sum", "tuple", "zip", "ArithmeticError", "IndexError", "KeyError", "RuntimeError", "TypeError", "ValueError", "ZeroDivisionError", "StopIteration"]
)
_TYPES = {"bool", "bytes", "dict", "float", "frozenset", "int", "list", "set", "str", "tuple"}
_RESERVED_MODULES = {name.casefold() for name in sys.stdlib_module_names} | {
    "sitecustomize", "usercustomize", "pytest", "conftest", "obligations",
}
_FUTURE = "from __future__ import annotations"
_CLI_FIELDS = {"module", "function", "error_text", "error_exit"}


def _refused(code, detail=""):
    return {"outcome": "refused", "code": "layout:" + code, "detail": detail}


def _name(value):
    return isinstance(value, str) and value.isascii() and value.isidentifier() and not value.startswith("_") and not keyword.iskeyword(value)


def _module(value):
    return _name(value) and value.casefold() not in _RESERVED_MODULES


def _relationships(unit, layout, cli):
    """Imports use the contract's flat emitted names, even for nested qualnames."""
    imports = {module: {} for module in [*layout.values(), cli["module"]]}
    for parent, children in contract.callees(unit).items():
        target = layout[parent.rsplit(".", 1)[-1]]
        for child in children:
            if layout[child] != target:
                imports[target][child] = layout[child]
    entry = cli["function"]
    if layout[entry] != cli["module"]:
        imports[cli["module"]][entry] = layout[entry]
    return imports


def check_bindings(layout, cli, *, names=None):
    """Check declarations, fixed command values and the two- or three-module bound."""
    if not isinstance(layout, dict) or not layout or not all(_name(k) and _module(v) for k, v in layout.items()):
        return _refused("mapping")
    if not isinstance(cli, dict) or not _CLI_FIELDS <= cli.keys() <= _CLI_FIELDS | {"return_type"}:
        return _refused("cli")
    if "return_type" in cli and cli["return_type"] not in ("int", "str"):
        return _refused("return_type")
    if not _module(cli["module"]) or not _name(cli["function"]) or cli["function"] not in layout:
        return _refused("cli_name")
    message, status = cli["error_text"], cli["error_exit"]
    if (not isinstance(message, str) or not message or message.splitlines() != [message]
            or not _utf8(message) or type(status) is not int or not 1 <= status <= 125):
        return _refused("cli_error")
    modules = set(layout.values()) | {cli["module"]}
    if len({name.casefold() for name in modules}) != len(modules):
        return _refused("module_collision")
    if names is not None and (set(names) != set(layout) or len(set(names)) != len(names)):
        return _refused("function_mapping")
    if len(modules) not in (2, 3):
        return _refused("module_count", str(len(modules)))
    for name in layout:
        if name in vars(builtins):
            return _refused("shadowed_builtin", name)
    return {"outcome": "ready", "code": "layout:bindings_ready"}


def check_edges(unit, layout, cli):
    """Read module dependencies from a seated contract's declared function calls."""
    found = contract.elements(unit)
    if any(kind != "function" for _, kind, _, _ in found):
        return _refused("non_function_element")
    bindings = check_bindings(layout, cli, names=[node["function"] for _, _, node, _ in found])
    if bindings["outcome"] != "ready":
        return bindings
    edges = {module: sorted(set(bindings.values())) for module, bindings in _relationships(unit, layout, cli).items()}
    try:
        order = list(TopologicalSorter(edges).static_order())
    except CycleError as error:
        return _refused("module_cycle", error.args[1])
    reachable = {cli["module"]}
    for module in reversed(order):
        if module in reachable:
            reachable.update(edges[module])
    if unreachable := sorted(set(edges) - reachable):
        return _refused("unreachable_modules", unreachable)
    return {"outcome": "ready", "code": "layout:ready", "edges": edges}


def check_layout(unit, layout, cli):
    """Check interfaces before spending a construction call. No files are touched."""
    try:
        verdict = contract.contract_verdict(unit)
    except (AttributeError, KeyError, RecursionError, TypeError, ValueError) as error:
        return _refused("contract", str(error))
    if verdict != "ok":
        return _refused("contract", verdict)
    checked = check_edges(unit, layout, cli)
    if checked["outcome"] != "ready":
        return checked
    if any(ast.unparse(node) != _FUTURE for node in contract._imports(unit)):
        return _refused("module_import")
    found = contract.elements(unit)
    for qualname, _, node, _ in found:
        name = node["function"]
        known = premises.state(unit, qualname)
        if known != "known":
            return _refused("premises", f"{qualname}: {known}")
        if name == cli["function"]:
            args = premises.parameters(node)
            if args is None or len(args.posonlyargs + args.args) != 1 or args.kwonlyargs or args.vararg or args.kwarg or args.defaults:
                return _refused("entry_signature", name)
            parameter = (args.posonlyargs + args.args)[0]
            if node["premises"]["inputs"].get(parameter.arg) not in ("str", "any"):
                return _refused("entry_input", name)
            if "return_type" in cli and parameter.annotation is None:
                return _refused("entry_input", name)
            if parameter.annotation is not None and not (isinstance(parameter.annotation, ast.Name) and parameter.annotation.id == "str"):
                return _refused("entry_input", name)
            if "return_type" in cli:
                signature = node.get("signature") or (node.get("ast_template") or {}).get("signature") or {}
                _, annotation = contract.ast_from_json(signature.get("returns"), "expr", "?")
                if not isinstance(annotation, ast.Name) or annotation.id != cli["return_type"]:
                    return _refused("entry_return_annotation", {"function": name, "required": cli["return_type"],
                                                               "selected": ast.unparse(annotation) if annotation is not None else None})
    return checked


def _utf8(text):
    try:
        text.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return True


def _scope_names(table, fn, helpers, expected):
    symbols = table.get_symbols()
    shadow = sorted(s.get_name() for s in symbols if s.is_local() and s.get_name() in helpers)
    if shadow:
        return _refused("shadowed_function", f"{fn}: {shadow}")
    globals_ = {s.get_name() for s in symbols if s.is_referenced() and s.is_global()}
    unknown = sorted(globals_ - _SAFE_GLOBALS - expected)
    if unknown:
        return _refused("undeclared_global", f"{fn}: {unknown}")
    for child in table.get_children():
        problem = _scope_names(child, fn, helpers, expected)
        if problem:
            return problem
    return None


def _function_check(fn, table, helpers, children):
    name = fn.name
    args = fn.args
    if fn.decorator_list or getattr(fn, "type_params", []) or args.defaults or any(item is not None for item in args.kw_defaults):
        return _refused("executable_signature", name)
    annotations = [arg.annotation for arg in ast.walk(args) if isinstance(arg, ast.arg)] + [fn.returns]
    if any(a is not None and not (isinstance(a, ast.Name) and a.id in _TYPES) for a in annotations):
        return _refused("annotation", name)
    expected = set(children)
    problem = _scope_names(table, name, helpers, expected)
    if problem:
        return problem
    calls = set()
    used = set()
    unsupported = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda,
                   ast.Global, ast.Nonlocal, ast.Import, ast.ImportFrom)
    for stmt in fn.body:
        for node in ast.walk(stmt):
            if isinstance(node, unsupported) or (isinstance(node, ast.Attribute) and node.attr.startswith("_")):
                return _refused("unsupported_expression", f"{name}: {type(node).__name__}")
            if isinstance(node, ast.Name) and node.id in helpers and isinstance(node.ctx, ast.Load):
                used.add(id(node))
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in helpers:
                calls.add(id(node.func))
    if calls != used:
        return _refused("indirect_function", name)
    invoked = {node.id for node in ast.walk(fn) if isinstance(node, ast.Name) and id(node) in calls}
    if expected != invoked:
        return _refused("missing_call", f"{name}: {sorted(expected - invoked)}")
    return None


def _main_guard(cli):
    if "return_type" in cli:
        type_guard = (f'    if type(_cli_value) is not {cli["return_type"]}:\n'
                      f'        raise TypeError("the command result must have exact type {cli["return_type"]}")\n')
    else:
        type_guard = ('    if type(_cli_value) not in (int, str):\n'
                      '        raise TypeError("the command result must be an integer or text")\n')
    return (
        'if __name__ == "__main__":\n'
        '    import sys as _cli_sys\n'
        '    try:\n'
        '        if len(_cli_sys.argv) != 2:\n'
        '            raise ValueError()\n'
        f'        _cli_value = {cli["function"]}(_cli_sys.argv[1])\n'
        '    except ValueError:\n'
        f'        print({cli["error_text"]!r}, file=_cli_sys.stderr)\n'
        f'        raise SystemExit({cli["error_exit"]})\n'
        f'{type_guard}'
        '    print(_cli_value)\n'
    )


def _render(unit, source, layout, cli):
    if not isinstance(source, str) or not _utf8(source):
        return _refused("source_parse", "expected UTF-8 Python source"), {}
    verdict, selected = contract.render_module(unit)
    if verdict != "ok":
        return _refused("selected_source", verdict), {}
    try:
        tree = ast.parse(source)
        if ast.dump(tree) != ast.dump(ast.parse(selected)):
            return _refused("source_mismatch"), {}
        tables = {table.get_name(): table for table in symtable.symtable(source, "<selected>", "exec").get_children()}
    except (SyntaxError, TypeError, ValueError, RecursionError) as error:
        return _refused("source_parse", str(error)), {}
    preamble = [stmt for stmt in tree.body if not isinstance(stmt, ast.FunctionDef)]
    imports = _relationships(unit, layout, cli)
    helpers = set(layout)
    children = {q.rsplit(".", 1)[-1]: values for q, values in contract.callees(unit).items()}
    parts = {module: [ast.unparse(stmt) for stmt in preamble] for module in imports}
    for module, bindings in imports.items():
        for name, dependency in sorted(bindings.items()):
            parts[module].append(f"from {dependency} import {name}")
    for fn in tree.body:
        if isinstance(fn, ast.FunctionDef):
            problem = _function_check(fn, tables[fn.name], helpers, children.get(fn.name, ()))
            if problem:
                return problem, {}
            segment = ast.get_source_segment(source, fn)
            if segment is None:
                return _refused("source_location", fn.name), {}
            parts[layout[fn.name]].append(segment)
    parts[cli["module"]].append(_main_guard(cli))
    outputs = {module + ".py": ("\n\n".join(chunks).rstrip() + "\n").encode() for module, chunks in parts.items()}
    for path, body in outputs.items():
        compile(body, path, "exec", dont_inherit=True)
    return None, outputs


def _definitions(source: str) -> list[ast.FunctionDef | ast.AsyncFunctionDef]:
    return [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)]


def ownership(unit, layout, sources: dict[str, bytes]) -> dict:
    """Bind original contract qualnames to verified emitted definitions (pure)."""
    if (
        not isinstance(layout, dict)
        or not layout
        or not all(_name(name) and _module(module) for name, module in layout.items())
        or not isinstance(sources, dict)
        or not all(
            isinstance(path, str) and path.endswith(".py") and _module(path[:-3]) and type(data) is bytes
            for path, data in sources.items()
        )
    ):
        return _refused("ownership_inputs")
    try:
        elements = contract.elements(unit)
        if any(kind != "function" for _, kind, _, _ in elements):
            return _refused("ownership_contract")
        qualnames = {node["function"]: qualname for qualname, _, node, _ in elements}
        status, canonical = contract.render_module(unit)
        if status != "ok":
            return _refused("ownership_contract", status)
        selected = {fn.name: ast.dump(fn) for fn in _definitions(canonical)}
    except (AttributeError, KeyError, RecursionError, SyntaxError, TypeError, ValueError):
        return _refused("ownership_contract")
    if layout.keys() != qualnames.keys() or len(qualnames) != len(elements) or selected.keys() != layout.keys():
        return _refused("ownership_mapping")

    owners = {}
    for path, data in sources.items():
        try:
            definitions = _definitions(data.decode("utf-8"))
        except (RecursionError, SyntaxError, ValueError):
            return _refused("ownership_source", path)
        source_digest = hashlib.sha256(data).hexdigest()
        for fn in definitions:
            if not isinstance(fn, ast.FunctionDef) or layout.get(fn.name) != path[:-3]:
                return _refused("ownership_location", f"{path}::{fn.name}")
            qualname = qualnames[fn.name]
            if qualname in owners:
                return _refused("ownership_duplicate", qualname)
            structure = ast.dump(fn)
            if structure != selected[fn.name]:
                return _refused("ownership_function", qualname)
            owners[qualname] = {
                "owner": f"{path}::{fn.name}",
                "source_sha256": source_digest,
                "function_sha256": hashlib.sha256(structure.encode("utf-8")).hexdigest(),
            }
    if len(owners) != len(qualnames):
        return _refused("ownership_missing", sorted(set(qualnames.values()) - owners.keys()))
    return owners


def materialize(unit, source: str, layout: dict, cli: dict, out: Path) -> dict:
    """Publish fresh output once. Concurrent publishers serialize on its parent."""
    checked = check_layout(unit, layout, cli)
    if checked["outcome"] != "ready":
        return checked
    if not isinstance(out, Path) or out.name in ("", ".", ".."):
        return _refused("destination")
    problem, files = _render(unit, source, layout, cli)
    if problem:
        return problem
    owners = ownership(unit, layout, files)
    if owners.get("outcome") == "refused":
        return owners
    try:
        with TemporaryDirectory(dir=out.parent, prefix=".layout-") as stage:
            payload = Path(stage) / "payload"
            payload.mkdir()
            for name, data in files.items():
                (payload / name).write_bytes(data)
            descriptor = os.open(out.parent, os.O_RDONLY)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
                if os.path.lexists(out):
                    return _refused("destination_exists", str(out))
                payload.rename(out)
            finally:
                os.close(descriptor)
    except OSError as error:
        return _refused("write", str(error))
    hashes = {name: hashlib.sha256(data).hexdigest() for name, data in files.items()}
    return {"outcome": "written", "code": "layout:written", "files": hashes, "edges": checked["edges"], "owners": owners}
