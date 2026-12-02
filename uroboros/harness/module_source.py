"""Source coordinates linking reviewed module declarations to native premises.

Structural syntax is read only from complete standalone declarations, with
literal signatures and a path that can be checked against the build. Unread
text stays in the clause catalog. A fallback restatement covers exact source
clauses and carries those original spans to the compiled premises.
"""

import ast
import re

from ..semantics.interface import _QUOTED, _SENTENCE
from . import contract

_DECLARATION = re.compile(
    r"(?:(?:write|define|expose|implement|export)\s+(?:(?:a|an|the)\s+)?"
    r"(?:(?:pure|public|python)\s+)*(?:function\s+)?|def\s+)"
    r"(?P<signature>`?\w+\s*\([^()]*\)\s*(?:->\s*\w+)?`?)"
    r"(?:(?:\s+(?:in|from)\s+(?:the\s+)?(?:module\s+)?)(?P<path>`?[\w/.-]+\.py`?))?[.:]?",
    re.IGNORECASE,
)
_ALTERNATIVE = re.compile(r"\b(?:otherwise|else)\b", re.IGNORECASE)


def catalog(prose):
    """All nonblank spans, retaining original punctuation and offsets."""
    mask = _QUOTED.sub(lambda item: re.sub(r"[^\r\n]", "■", item.group()), prose)
    rows = []
    for span in _SENTENCE.finditer(mask):
        written = span.group()
        start = span.start() + len(written) - len(written.lstrip())
        end = span.start() + len(written.rstrip())
        if start < end:
            rows.append({"id": f"source_{len(rows)}", "start": start, "end": end, "text": prose[start:end]})
    return rows


def _signature(source):
    match = _DECLARATION.fullmatch(source)
    if not match:
        return None
    try:
        node = ast.parse(f"def {match['signature'].strip(' `')}: pass").body[0]
    except SyntaxError:
        return None
    if not isinstance(node, ast.FunctionDef):
        return None
    args = node.args
    if (args.vararg or args.kwarg or args.defaults or args.posonlyargs or args.kwonlyargs or not args.args
            or any(not isinstance(arg.annotation, ast.Name) or arg.annotation.id not in contract.PREMISE_TYPES for arg in args.args)
            or node.returns is not None and (not isinstance(node.returns, ast.Name) or node.returns.id not in ("int", "str"))):
        return None
    declaration = {"name": node.name, "inputs": {arg.arg: arg.annotation.id for arg in args.args}}
    if node.returns is not None:
        declaration["returns"] = node.returns.id
    return {"declaration": declaration, "path": match["path"].strip("`") if match["path"] else None}


def structure(prose):
    return [{**row, **parsed} for row in catalog(prose) if (parsed := _signature(row["text"])) is not None]


def conforms(function, reading):
    exact = reading["declaration"]
    return (function["name"] == exact["name"] and list(function["inputs"].items()) == list(exact["inputs"].items())
            and ("returns" not in function or "returns" not in exact or function["returns"] == exact["returns"]))


def behavioral(function, filename):
    """Mask structural spans only when they agree with the exact seated declaration."""
    prose = function["prose"]
    declarations = [row for row in structure(prose) if conforms(function, row) and row["path"] in (None, filename)]
    rows = catalog(prose)
    assigned = {row["id"] for row in declarations}
    if not assigned:
        return prose, rows, declarations
    return "\n".join(row["text"] for row in rows if row["id"] not in assigned), rows, declarations


def attest(prose, rows, proposal):
    """Require complete consumption of the source clauses by an exact mapping."""
    required = list(rows)
    links = []
    for item in proposal:
        text, rendered = item["source"], item["read_as"]
        if not rendered.strip() or "\n" in rendered or "\r" in rendered:
            return None
        for index, row in enumerate(required):
            if prose[required[0]["start"]:row["end"]] == text:
                links.append({"source": text, "spans": required[:index + 1], "read_as": rendered})
                del required[:index + 1]
                break
        else:
            return None
    return links if not required else None


def loses_branch(links, compiled):
    """Find source-linked explicit alternatives with no applicable two-arm value."""
    unsupported = []
    for link in links:
        source = link["source"]
        if not _ALTERNATIVE.search(_QUOTED.sub("", source)):
            continue
        definitions = [r["defines"] for r in compiled["relations"] if r["clause"] == source and r["defines"] is not None]
        if not any(isinstance(ast.parse(expression, mode="eval").body, ast.IfExp) for expression in definitions):
            unsupported.append(link)
    return unsupported
