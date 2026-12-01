"""Recover independently parseable method boundaries in a Python proposal.

A construction retry can preserve siblings only when the complete token
stream proves distinct top-level definitions. An unprovable boundary, foreign
statement, or duplicate method leaves the original refusal in force.
"""

import ast
import io
import token
import tokenize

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
        for (name, start), (_, end) in zip(starts, starts[1:]):
            method, = ast.parse("".join(lines[start:end]), type_comments=True).body
            if not isinstance(method, ast.FunctionDef) or method.name != name:
                return None
    except (ValueError, SyntaxError, tokenize.TokenError, interface_shape._Refusal):
        return None
    return {"closed_bodies": names[:-1], "open_body": names[-1]}
