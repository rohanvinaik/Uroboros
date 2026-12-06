"""The `isolate` graft: a subset of the candidate's changed procedure bodies grafted onto the incumbent. Deterministic;
no writer is called (docs/SEMANTIC_COMPUTER.md, The controller's moves, isolate; docs/BUILD_SPEC.md, L5, the graft.py row).
The purpose is to separate the effects of an edit (rulings, 2026-11-21, prompt 100).

Frozen interface (L5, unit 3):
    procedures(source, module) -> dict[path, def node]: top-level defs at (module, name); defs directly in a top-level
        class at (module, Class, name).
    changed(incumbent, candidate, module) -> paths: paths in both whose whole def differs (decorators, header and body,
        a leading docstring removed), in the incumbent's order, then paths only in the candidate, in the candidate's
        order. The whole def is the lead's decision: a header-only or decorator-only edit is a change.
    Lines are split on "\n" only, as ast counts them, so a form feed is not a line break, and a CRLF incumbent keeps its
    "\r" on every untouched line. Grafted lines carry the candidate's own endings; no line ending is rewritten.
    graft(incumbent, candidate, module, paths) -> source: for each path, the incumbent's def text (its line span,
        decorators included) is replaced by the candidate's def text, re-indented to the incumbent's indentation. A path
        only in the candidate is appended at the end of the module, or of its class body. ValueError for a path the
        candidate does not hold, including a path in neither source. Deterministic.
    add_imports(text, statements) -> source: the import statements (each one source line) added at the module's top: after the last
        top-level import of text, else after its docstring, else first. A statement whose every imported name is already imported
        at top level, or was given before in this call, is not added again (the lead's decision, not a ruling of Rohan's; the
        writer's reply may carry `import X` or `from X import Y` of a standard library module outside its defs). Deterministic.
    experiments(incumbent, candidate, module) -> ((path,), graft(...)) pairs, one per changed procedure, each grafted
        alone, in changed order. The one-at-a-time rule is the lead's decision (not Rohan's): each changed procedure is
        separated from the others.

Standard library only.
"""

import ast
import copy

from uroboros import python_compiler

Path = tuple[str, ...]
_DEFS = (ast.FunctionDef, ast.AsyncFunctionDef)


def procedures(source: str, module: str) -> dict[Path, ast.FunctionDef | ast.AsyncFunctionDef]:
    found: dict[Path, ast.FunctionDef | ast.AsyncFunctionDef] = {}
    for stmt in ast.parse(source).body:
        if isinstance(stmt, _DEFS):
            found[(module, stmt.name)] = stmt
        elif isinstance(stmt, ast.ClassDef):
            for member in stmt.body:
                if isinstance(member, _DEFS):
                    found[(module, stmt.name, member.name)] = member
    return found


def changed(incumbent: str, candidate: str, module: str) -> tuple[Path, ...]:
    before = procedures(incumbent, module)
    after = procedures(candidate, module)
    edited = tuple(
        path for path, node in before.items()
        if path in after and _whole_def_key(node) != _whole_def_key(after[path])
    )
    added = tuple(path for path in after if path not in before)
    return edited + added


def _whole_def_key(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    # The whole def: decorators, header and body, with a leading docstring removed. Unlike python_compiler.realization_key
    # (which keys excluded realizations by the body alone), a header-only or decorator-only edit is a change here.
    whole = copy.copy(node)
    whole.body = node.body[1:] if python_compiler.has_docstring(node) else node.body
    return ast.dump(whole, include_attributes=False)


def graft(incumbent: str, candidate: str, module: str, paths: tuple[Path, ...]) -> str:
    text = incumbent
    for path in paths:
        text = _graft_one(text, candidate, module, path)
    return text


def experiments(incumbent: str, candidate: str, module: str) -> tuple[tuple[tuple[Path, ...], str], ...]:
    return tuple(
        ((path,), graft(incumbent, candidate, module, (path,)))
        for path in changed(incumbent, candidate, module)
    )


def _graft_one(text: str, candidate: str, module: str, path: Path) -> str:
    donor = procedures(candidate, module).get(path)
    if donor is None:
        raise ValueError(f"the candidate holds no procedure at {'.'.join(path)}")
    new_lines = _def_lines(candidate, donor)
    donor_indent = _indent_of(new_lines[0])
    lines = _split_lines(text)
    existing = procedures(text, module).get(path)
    if existing is not None:
        start, end = _span(existing)
        indent = _indent_of(lines[start - 1])
        lines[start - 1:end] = _reindent(new_lines, donor_indent, indent)
    elif len(path) == 2:
        lines = _append_to_module(lines, new_lines)
    else:
        lines = _append_to_class(lines, text, path, new_lines)
    return "\n".join(lines)


def _split_lines(text: str) -> list[str]:
    # Split on "\n" only, as ast counts lines: a form feed is not a line break, and each line keeps its "\r" if it has one.
    return text.split("\n")


def _append_to_module(lines: list[str], new_lines: list[str]) -> list[str]:
    tail = [""] if lines[-1:] == [""] else []
    body = lines[:-1] if tail else lines
    if not body:
        return new_lines + tail
    return body + ["", *new_lines] + tail


def _append_to_class(lines: list[str], text: str, path: Path, new_lines: list[str]) -> list[str]:
    cls = next((stmt for stmt in ast.parse(text).body
                if isinstance(stmt, ast.ClassDef) and stmt.name == path[1]), None)
    if cls is None:
        raise ValueError(f"the incumbent holds no top-level class {path[1]}, so {'.'.join(path)} cannot be appended")
    indent = _indent_of(lines[cls.body[0].lineno - 1])
    body = _reindent(new_lines, _indent_of(new_lines[0]), indent)
    return lines[:cls.end_lineno] + ["", *body] + lines[cls.end_lineno:]


def _span(node: ast.FunctionDef | ast.AsyncFunctionDef) -> tuple[int, int]:
    start = min([node.lineno] + [decorator.lineno for decorator in node.decorator_list])
    return start, node.end_lineno or node.lineno


def _def_lines(source: str, node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[str]:
    start, end = _span(node)
    return _split_lines(source)[start - 1:end]


def _reindent(lines: list[str], old: str, new: str) -> list[str]:
    return [new + line[len(old):] if line.strip() and line.startswith(old) else line for line in lines]


def _indent_of(line: str) -> str:
    return line[:len(line) - len(line.lstrip())]


def add_imports(text: str, statements: tuple[str, ...]) -> str:
    tree = ast.parse(text)
    have = {fact for stmt in tree.body for fact in _import_facts(stmt)}
    added: list[str] = []
    for statement in statements:
        node = ast.parse(statement).body[0]
        facts = _import_facts(node)
        if facts and facts <= have:
            continue
        have |= facts
        added.append(statement.strip())
    if not added:
        return text
    lines = _split_lines(text)
    anchor = _import_anchor(tree)
    if anchor == 0:
        return "\n".join([*added, "", *lines])
    return "\n".join(lines[:anchor] + added + lines[anchor:])


def _import_facts(stmt: ast.stmt) -> frozenset[tuple]:
    """What an import statement binds, one fact per imported name, so that spelling and grouping do not matter."""
    if isinstance(stmt, ast.Import):
        return frozenset(("import", alias.name, alias.asname) for alias in stmt.names)
    if isinstance(stmt, ast.ImportFrom):
        return frozenset(("from", stmt.level, stmt.module, alias.name, alias.asname) for alias in stmt.names)
    return frozenset()


def _import_anchor(tree: ast.Module) -> int:
    """The line after which new imports go: the last top-level import's last line, else the docstring's, else 0 (the top)."""
    imports = [stmt.end_lineno or stmt.lineno for stmt in tree.body if isinstance(stmt, (ast.Import, ast.ImportFrom))]
    if imports:
        return max(imports)
    first = tree.body[0] if tree.body else None
    if (isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str)):
        return first.end_lineno or first.lineno
    return 0
