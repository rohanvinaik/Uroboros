"""Recover independently parseable method boundaries in a Python proposal.

A construction retry can preserve siblings only when the complete token
stream proves distinct top-level definitions. An unprovable boundary, foreign
statement, or duplicate method leaves the original refusal in force.
"""

import ast
import builtins
import io
import symtable
import token
import tokenize
from itertools import pairwise

from . import interface_shape


def _boundaries(source, *, prefix=False):
    """Locate the starts of separate bare method definitions."""
    depth, first, starts = 0, True, []
    tokens = iter(tokenize.generate_tokens(io.StringIO(source).readline))
    try:
        for item in tokens:
            if item.type == token.INDENT:
                depth += 1
            elif item.type == token.DEDENT:
                depth -= 1
            elif item.type == token.NEWLINE:
                first = True
            elif item.type not in {tokenize.NL, tokenize.COMMENT, token.ENDMARKER}:
                if first and depth == 0:
                    if item.type != token.NAME or item.string != "def":
                        return []
                    name = next(tokens)
                    if name.type != token.NAME or name.start[0] != item.start[0]:
                        return []
                    starts.append((name.string, item.start[0] - 1))
                first = False
    except tokenize.TokenError:
        if not prefix:
            raise
    return starts


def parts(raw, shape, scope, *, ignore_docstrings=False):
    """Return named, independent proposal parts or refuse to partition the reply."""
    try:
        nodes = list(interface_shape._patch_nodes(raw, shape, strict_layout=True, ignore_docstrings=ignore_docstrings))
        if not all(isinstance(node, ast.FunctionDef) for node in nodes):
            return {}
        chunks = [(node.name, ast.unparse(node)) for node in nodes]
    except SyntaxError:
        try:
            source = interface_shape._patch_text(raw, strict_layout=True)
            starts = _boundaries(source)
            lines = source.splitlines(keepends=True)
            ends = [line for _, line in starts[1:]] + [len(lines)]
            chunks = [(name, "".join(lines[start:end])) for (name, start), end in zip(starts, ends)]
        except (SyntaxError, tokenize.TokenError, interface_shape._Refusal):
            return {}
    except (ValueError, RecursionError, interface_shape._Refusal):
        return {}
    result = dict(chunks)
    return result if len(result) == len(chunks) and result.keys() <= set(scope) else {}


def _receiver_attributes(method):
    parameters = method.args.posonlyargs + method.args.args
    if not parameters:
        return None
    receiver = parameters[0].arg
    nodes = tuple(node for statement in method.body for node in ast.walk(statement))
    direct = {id(node.value): node.attr for node in nodes
              if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == receiver}
    uses = {id(node) for node in nodes if isinstance(node, ast.Name) and node.id == receiver}
    return set(direct.values()) if uses <= direct.keys() else None


def scoped_parts(raw, shape, scope, *, ignore_docstrings):
    """Return only independently owned methods from a complete, uniquely parsed suite."""
    try:
        tree = ast.parse(interface_shape._patch_text(raw, strict_layout=True), type_comments=True)
        outer = [node for node in tree.body if not (ignore_docstrings and interface_shape._doc(node))]
        if any(isinstance(node, ast.ClassDef) for node in outer) and len(outer) != 1:
            return None
        nodes = list(interface_shape._patch_nodes(raw, shape, strict_layout=True, ignore_docstrings=ignore_docstrings))
    except (SyntaxError, ValueError, RecursionError, interface_shape._Refusal):
        return None
    if not all(isinstance(node, ast.FunctionDef) and not node.decorator_list and not node.type_params for node in nodes):
        return None
    methods = {node.name: node for node in nodes}
    if len(methods) != len(nodes):
        return None
    admitted = [methods[name] for name in scope if name in methods]
    dropped = [node for node in nodes if node.name not in scope]
    if not admitted or not dropped:
        return None
    changed = [node for node in dropped if ast.dump(node) != interface_shape._dump(shape.current.get(node.name))]
    attributes = [_receiver_attributes(method) for method in admitted]
    if any(item is None for item in attributes):
        return None
    observed = set().union(*(item for item in attributes if item is not None))
    for node in changed:
        if node.name in observed or node.name.startswith("__") and node.name != "__init__":
            return None
        if node.name == "__init__" and observed and not all(isinstance(stmt, ast.Pass) for stmt in node.body):
            return None
    return "\n\n".join(ast.unparse(node) for node in admitted), [node.name for node in dropped]


def bound_globals(source, class_name, methods):
    """Check lexical global loads against the retained module and Python built-ins."""
    module = symtable.symtable(source, "<scope projection>", "exec")
    classes = [child for child in module.get_children() if child.get_name() == class_name]
    if len(classes) != 1:
        return False
    available = vars(builtins).keys() | {symbol.get_name() for symbol in module.get_symbols()
                                        if symbol.is_assigned() or symbol.is_imported() or symbol.is_namespace()}
    tables = [child for child in classes[0].get_children() if child.get_name() in methods]
    while tables:
        current = tables.pop()
        if any(symbol.is_global() and symbol.is_referenced() and symbol.get_name() not in available
               for symbol in current.get_symbols()):
            return False
        tables.extend(current.get_children())
    return True


def body_prefix(raw, scope):
    """Identify a possibly open method only when earlier boundaries parse."""
    raw = raw.lstrip("\n")
    first, _, rest = raw.partition("\n")
    if first.strip() in {"```python", "```py", "```"}:
        raw = rest
    try:
        source = interface_shape._patch_text(raw, strict_layout=True)
        starts = _boundaries(source, prefix=True)
        names = [name for name, _ in starts]
        if not names or len(set(names)) != len(names) or not set(names) <= set(scope):
            return None
        lines = source.splitlines(keepends=True)
        for (name, start), (_, end) in pairwise(starts):
            method, = ast.parse("".join(lines[start:end]), type_comments=True).body
            if not isinstance(method, ast.FunctionDef) or method.name != name:
                return None
    except (ValueError, SyntaxError, tokenize.TokenError, interface_shape._Refusal):
        return None
    return {"closed_bodies": names[:-1], "open_body": names[-1]}
