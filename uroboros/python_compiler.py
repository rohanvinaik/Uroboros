"""The writer reply's AST checks: slot, scope, declarations, excluded realizations (docs/BUILD_SPEC.md, L5, the
python_compiler.py row; docs/SEMANTIC_COMPUTER.md, The source table, Compiler; rulings, 2026-12-01 prompt 270 and
2026-12-01 prompt 258: the writer writes native Python).

Frozen interface (L5, unit 1):
    Slot(path, header): path is (module, function) or (module, Class, method); header is the declared def line.
    Compiled(code, source, realization, detail, path): code is one of codes.codes_of("compiler"). source is the reply's
        def text when admitted, else None. realization is realization_key of the admitted def, else None. detail is ""
        when admitted, else what was refused, naming the node or name. path is the path of the slot the reply was compiled
        for, set by compile_reply on every result (lead's decision, 2026-12-05), so a refusal names its slot.
    realization_key(func) -> str: ast.dump of the body with a leading docstring removed, attributes excluded.
    compile_reply(reply, slot, excluded) -> Compiled. Checks in order:
        1. syntax: the reply does not parse.
        2. scope: the module holds exactly one top-level statement, and it is a def; the body imports no module outside
           sys.stdlib_module_names. An import in the writer's def whose top-level module is not a standard library
           module is a scope refusal (the lead's decision, not a ruling of Rohan's).
        3. declaration: the def matches the header's def (for the synthetic __init__ slot, SYNTHETIC_INIT_HEADER, only its parameters
           are fixed: no return annotation or `-> None` are both accepted; the person declared no __init__): name, async-ness, the arguments in order (positional-only,
           positional, *args, keyword-only, **kwargs) with each annotation by ast.unparse, the count of defaults, the
           count of keyword defaults present, and the return annotation by ast.unparse.
        4. excluded_realization: realization_key is in excluded.
    Otherwise admitted.

Standard library only.
"""

import ast
import sys
from dataclasses import dataclass

from uroboros import codes

SOURCE = "compiler"
_FuncDef = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True)
class Slot:
    path: tuple[str, ...]
    header: str


@dataclass(frozen=True)
class Compiled:
    code: str
    source: str | None
    realization: str | None
    detail: str
    path: tuple[str, ...]

    def __post_init__(self):
        if not codes.is_code(SOURCE, self.code):
            raise ValueError(f"unknown compiler code: {self.code}")


def realization_key(func: _FuncDef) -> str:
    body = func.body[1:] if has_docstring(func) else func.body
    return ast.dump(ast.Module(body=body, type_ignores=[]), include_attributes=False)


def has_docstring(func: _FuncDef) -> bool:
    if not func.body:
        return False
    first = func.body[0]
    return isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)


def compile_reply(reply: str, slot: Slot, excluded: frozenset[str]) -> Compiled:
    try:
        tree = ast.parse(reply)
    except (SyntaxError, ValueError) as error:
        return _refused(slot, "syntax", f"the reply does not parse: {error}")
    func, fault = _scope(tree)
    if func is None:
        return _refused(slot, "scope", fault)
    fault = _declaration_fault(func, slot.header)
    if fault:
        return _refused(slot, "declaration", fault)
    key = realization_key(func)
    if key in excluded:
        return _refused(slot, "excluded_realization", f"the realization of {func.name} is excluded: it was tried before")
    return Compiled("admitted", reply, key, "", slot.path)


def _refused(slot: Slot, code: str, detail: str) -> Compiled:
    return Compiled(code, None, None, detail, slot.path)


def _scope(tree: ast.Module) -> tuple[_FuncDef | None, str]:
    if len(tree.body) != 1:
        return None, f"the reply holds {len(tree.body)} top-level statements; it must hold exactly one def"
    stmt = tree.body[0]
    if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
        return None, f"the top-level statement is {type(stmt).__name__}, not a def"
    foreign = _foreign_import(stmt)
    if foreign:
        return None, f"the body imports {foreign}, which is not a standard library module"
    return stmt, ""


def _foreign_import(func: _FuncDef) -> str:
    for node in ast.walk(func):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if not _is_stdlib(alias.name):
                    return alias.name
        if isinstance(node, ast.ImportFrom):
            module = "." * node.level + (node.module or "")
            if node.level > 0 or not _is_stdlib(node.module or ""):
                return module
    return ""


def _is_stdlib(dotted: str) -> bool:
    return dotted.split(".")[0] in sys.stdlib_module_names


SYNTHETIC_INIT_HEADER = "def __init__(self) -> None: ..."


def _declaration_fault(func: _FuncDef, header: str) -> str:
    declared = ast.parse(header).body[0]
    if not isinstance(declared, (ast.FunctionDef, ast.AsyncFunctionDef)):
        raise ValueError(f"slot header is not a def: {header!r}")
    found = _signature(func)
    if header == SYNTHETIC_INIT_HEADER:  # the person declared no __init__: only its parameters are fixed
        found = [("return annotation", "None") if row == ("return annotation", None) else row for row in found]
    return _first_difference(found, _signature(declared))


def _signature(func: _FuncDef) -> list[tuple[str, object]]:
    args = func.args
    rows: list[tuple[str, object]] = [
        ("name", func.name),
        ("kind", "async" if isinstance(func, ast.AsyncFunctionDef) else "def"),
    ]
    rows += _argument_rows("positional-only", args.posonlyargs)
    rows += _argument_rows("positional", args.args)
    rows += _argument_rows("*args", [args.vararg] if args.vararg else [])
    rows += _argument_rows("keyword-only", args.kwonlyargs)
    rows += _argument_rows("**kwargs", [args.kwarg] if args.kwarg else [])
    rows.append(("defaults count", len(args.defaults)))
    rows.append(("keyword defaults count", sum(default is not None for default in args.kw_defaults)))
    rows.append(("return annotation", _unparse(func.returns)))
    return rows


def _argument_rows(kind: str, arguments: list[ast.arg]) -> list[tuple[str, object]]:
    return [(f"{kind} argument {arg.arg}", _unparse(arg.annotation)) for arg in arguments]


def _unparse(node: ast.expr | None) -> str | None:
    return ast.unparse(node) if node is not None else None


def _first_difference(got: list[tuple[str, object]], want: list[tuple[str, object]]) -> str:
    for index in range(max(len(got), len(want))):
        left = got[index] if index < len(got) else ("(missing)", None)
        right = want[index] if index < len(want) else ("(missing)", None)
        if left != right:
            return f"declaration differs: the reply has {left[0]} = {left[1]!r}; the slot has {right[0]} = {right[1]!r}"
    return ""
