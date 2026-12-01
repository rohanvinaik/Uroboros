"""Potential source sites for the receiver's finite public transition language.

A recognized mention opens a typed question. It supplies neither an expected
observation nor authority to choose a transition.
"""

from __future__ import annotations

import ast
import re
import tokenize

from . import receiver_keyed, state_contract

_CALL = re.compile(r"(?<![\w.])(?:[^\W\d]\w*\.)?([^\W\d]\w*)\s*\(")
_INITIAL = re.compile(r"\b(?:initial(?:ly|iz\w*)?|construct(?:ed|or|ion)?|start\w*|begin\w*|newly\s+created|"
                      r"on\s+creation|new\s+\w+\s+(?:has|holds|contains|is))\b", re.IGNORECASE)
_MEMBERSHIP = re.compile(r"\b(?:duplicate|repeat\w*|already|again|existing|absent|missing|unfamiliar|first\s+time|new\s+key)\b", re.IGNORECASE)
_REPEAT = re.compile(r"\b(?:duplicate|repeat\w*|already|existing|again)\b", re.IGNORECASE)
_RAISE = re.compile(r"\b(?:rais(?:e|es|ing)|throws?|signals?|rejects?\s+(?:it\s+)?with)\s+`?([A-Za-z_]\w*)\b", re.IGNORECASE)
_VALIDATION = re.compile(r"\b(?:valid\w*|invalid|positive|nonnegative|negative|integer|below|less\s+than|at\s+least|minimum)\b", re.IGNORECASE)
_BOUND = re.compile(r"\b(?:below|less\s+than|at\s+least|minimum(?:\s+of)?)\s+(-?\d+)\b", re.IGNORECASE)


def references(text, signatures):
    """Return exact declared method/formal bindings in a prose clause."""
    result = {}
    for match in _CALL.finditer(text):
        method = match[1]
        if method not in signatures or method.startswith("_") and method != "__init__":
            continue
        rest = text[match.start():]
        try:
            stop = state_contract._end(rest, ")")
            node = ast.parse(rest[:stop], mode="eval").body
            if not isinstance(node, ast.Call) or any(k.arg is None for k in node.keywords):
                continue
            kwargs = {k.arg: k.value for k in node.keywords}
            if len(kwargs) != len(node.keywords):
                continue
            sign = state_contract._signature(method, signatures[method])
            args = list(sign.bind(None, *node.args, **kwargs).arguments.items())[1:]
        except (SyntaxError, TypeError, ValueError, tokenize.TokenError, state_contract._Refused):
            continue
        if all(isinstance(value, ast.Name) and name == value.id for name, value in args):
            result[method] = [name for name, _ in args]
    return result


def sites(catalog, signatures, methods):
    """Index potential sites while keeping contextual clauses out of constructor authority."""
    linked = {name: [] for name in ("__init__", *methods)}
    contextual, unassigned = [], []
    for row in catalog["clauses"]:
        names = set(references(row["text"], signatures)) & linked.keys()
        if row["method"] in linked:
            names.add(row["method"])
        if not names and _INITIAL.search(row["text"]):
            names.add("__init__")
        for name in names:
            linked[name].append(row["line"])
        if not names:
            (unassigned if row["required"] else contextual).append(row["line"])
    counts = [line for lines in linked.values() for line in lines]
    return {"linked": linked, "contextual": contextual, "unassigned": unassigned,
            "missing": [name for name, nums in linked.items() if not 0 < len(nums) <= 8],
            "shared": sorted({line for line in counts if counts.count(line) > 1})}


def dimensions(catalog, signatures, source_sites):
    """Generate typed source dimensions without interpreting the branch consequences."""
    rows = {row["line"]: row["text"] for row in catalog["clauses"]}
    result = {}
    for method, lines in source_sites["linked"].items():
        if method == "__init__":
            continue
        params, _ = receiver_keyed._signature(signatures, method)
        found = []
        for line in lines:
            text = rows[line]
            throws = list(dict.fromkeys(name for name in _RAISE.findall(text) if name.isidentifier()))
            named = {role for role in params if re.search(rf"(?<!\w){re.escape(role)}(?!\w)", text)}
            for role, sort in params.items():
                if named and role not in named:
                    continue
                if sort in {"int", "str"} and _MEMBERSHIP.search(text):
                    found.append({"kind": "membership", "arg": role, "line": line, "exceptions": throws,
                                  "case": "repeat" if _REPEAT.search(text) else "missing"})
                if sort == "int" and throws and _VALIDATION.search(text):
                    explicit = [int(value) for value in _BOUND.findall(text)]
                    if not explicit and re.search(r"\bpositive\b", text, re.IGNORECASE):
                        explicit = [1]
                    found.append({"kind": "integer", "arg": role, "line": line, "exceptions": throws,
                                  "limits": list(dict.fromkeys([*explicit, 0, 1]))})
        if found:
            result[method] = found
    return result


def literals(catalog, source_sites):
    """Provide bounded, prospective constants without granting them source authority."""
    rows = {row["line"]: row["text"] for row in catalog["clauses"]}
    result = {}
    for method, lines in source_sites["linked"].items():
        values = []
        for line in lines:
            text = rows[line]
            for token in re.findall(r"(?<!\w)-?\d+(?!\w)|\bzero\b|\bone\b", text, re.IGNORECASE):
                value = {"zero": 0, "one": 1}.get(token.lower())
                if value is None and len(token) <= 7:
                    value = int(token)
                if value is not None and abs(value) <= 1_000_000 and value not in values:
                    values.append(value)
        result[method] = values[:4]
    return result
