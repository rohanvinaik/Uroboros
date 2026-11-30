"""Separate source-linked receiver laws from literal worked histories.

Only the ordinary build calls `catalog`. Its recognized formal references
are removed from the literal parser by line number, leaving source text and
line origins intact. Archived evidence keeps its original literal grammar.
"""

from __future__ import annotations

import ast
import re
import tokenize

from . import receiver_coverage, receiver_inquiry, receiver_source, state_contract

_CALL = re.compile(r"[^\W\d]\w*(?:\.[^\W\d]\w*)?\s*\(")
_OUTCOME = re.compile(r"(returns?|raises?)\b\s*(.+)", re.IGNORECASE)
_EXAMPLE = re.compile(r"(?:worked )?examples?(?:\s+\d+)?(?:\s*\([^)]*\))?:", re.IGNORECASE)
_NORMATIVE_SECTION = re.compile(r"(?:requirements|contract|behavio[u]r|specification):", re.IGNORECASE)
_VALIDATION = re.compile(r"Validate\s+([^\W\d]\w*)\s+is\b.*\braise\b", re.IGNORECASE)
_GUARD = re.compile(r"Raise\s+`?\w+`?\s+if\s+`?([^\W\d]\w*)`?\s+is\b.*\binteger\b", re.IGNORECASE)
_CONDITIONAL_RAISE = re.compile(
    r"(?:Raise\s+`?\w+`?\s+(?:if|when|unless)\b|(?:If|When|Unless)\b.*\braise\s+`?\w+)",
    re.IGNORECASE,
)
_MAX_ROWS = 400


def _assertion(rest):
    if rest.startswith(("->", "→")):
        rest = "returns " + rest[2 if rest.startswith("->") else 1 :].lstrip()
    return _OUTCOME.fullmatch(rest)


def _reference(text, signatures):
    """Recognize an actual declared formal call or a descriptive zero-arg norm."""
    display = text.removeprefix("`")
    if not _CALL.match(display):
        return None
    try:
        stop = state_contract._end(display, ")")
        node = ast.parse(display[:stop], mode="eval").body
        rest = display[stop:].removeprefix("`").strip().lstrip("—–").strip()
        if not isinstance(node, ast.Call) or not rest:
            return None
        if isinstance(node.func, ast.Name):
            name = node.func.id
        elif isinstance(node.func, ast.Attribute) and isinstance(node.func.value, ast.Name):
            name = node.func.attr
        else:
            return None
        if name not in signatures or name.startswith("_"):
            return None
        if any(kw.arg is None for kw in node.keywords):
            return None
        kwargs = {kw.arg: kw.value for kw in node.keywords}
        if len(kwargs) != len(node.keywords):
            return None
        signature = state_contract._signature(name, signatures[name])
        values = list(signature.bind(None, *node.args, **kwargs).arguments.items())[1:]
        if values and all(
            isinstance(value, ast.Name) and value.id == role for role, value in values
        ):
            return name, [role for role, _ in values]
        if values or not (match := _assertion(rest)):
            return None
        kind, tail = match.groups()
        if tail.startswith(("`", "'", '"', "[", "{", "(")):
            return None
        try:
            expectation = state_contract._expectation(kind, tail)
        except (ValueError, SyntaxError):
            return name, []
        return (name, []) if "raises" in expectation and not expectation["raises"].isidentifier() else None
    except (ValueError, TypeError, SyntaxError, tokenize.TokenError, state_contract._Refused):
        return None


def catalog(prose, signatures, *, whole_clauses=False, include_context=False):
    """Return prospective norm rows with exact clauses, methods and formal roles."""
    rows, excluded = [], []
    examples = False
    scope = None
    for number, text in enumerate(prose.splitlines(), 1):
        stripped = text.strip().lstrip("#-* ").strip()
        if not stripped:
            continue
        if _EXAMPLE.fullmatch(stripped) or stripped.startswith("|"):
            examples = True
            scope = None
        elif _NORMATIVE_SECTION.fullmatch(stripped):
            examples = False
            scope = None
        if examples or _NORMATIVE_SECTION.fullmatch(stripped):
            continue
        if header := receiver_inquiry._function_header(text, signatures):
            scope = header
            continue
        reference = _reference(stripped, signatures)
        if reference:
            scope, formals = reference
            excluded.append(number)
        elif not text[0].isspace():
            scope = None
        if not reference:
            try:
                if state_contract._prose_step(text, number, False, signatures) is not None:
                    continue
            except state_contract._Refused:
                continue  # The literal owner preserves this refusal.
        references = receiver_source.references(text, signatures) if whole_clauses else {}
        if not reference and references:
            excluded.append(number)
        validation = (_VALIDATION.match(stripped) or _GUARD.match(stripped)) if scope else None
        refusal = _CONDITIONAL_RAISE.match(stripped) if scope else None
        unbound = None
        if validation or refusal:
            signature = state_contract._signature(scope, signatures[scope])
            parameters = set(list(signature.parameters)[1:])
            if validation and validation[1] not in parameters:
                unbound = validation[1]
            if (legacy := receiver_coverage._REPEATED_REFUSAL.fullmatch(stripped)) and legacy["role"] in parameters:
                refusal = None
        row = {
            "line": number, "text": text, "method": scope,
            "formals": formals if reference else [],
            "required": bool(reference or references or validation or refusal),
        }
        if references:
            row["references"] = references
        if unbound is not None:
            row["unbound_argument"] = unbound
        rows.append(row)
    if not any(row["required"] for row in rows) and (not include_context or not any(_context_clause(row["text"]) for row in rows)):
        return None
    return {
        "code": "receiver_norms:ready" if len(rows) <= _MAX_ROWS else "receiver_norms:bounded",
        "format": "receiver_norms/3" if include_context else "receiver_norms/2" if whole_clauses else "receiver_norms/1",
        "excluded": excluded, "clauses": rows[:_MAX_ROWS],
    }


def _context_clause(text):
    stripped = text.strip().lstrip("#-* ").strip()
    return (len(re.findall(r"\b\w+\b", stripped)) >= 4 and not stripped.endswith(":")
            and not re.fullmatch(r"(?:Build|Implement|Provide) (?:the |a )?(?:given |supplied )?\w+(?: class)?[.!]?", stripped, re.IGNORECASE)
            and not re.fullmatch(r"(?:Use|Match|Follow|Implement from) (?:only )?(?:the|these) (?:given |worked )?examples?(?: only)?[.!]?",
                                 stripped, re.IGNORECASE))


def needs_context(prose, signatures, semantics, context, *, inherited):
    """Preserve a grounded inquiry or exact guard before opening prose attribution."""
    histories = semantics["histories"]
    if not histories:
        return False
    public = [name for name in signatures if not name.startswith("_")]
    given = {step["method"] for history in histories for step in history["steps"] if "expect" in step}
    if inherited and set(public) <= given and all(
        len(state_contract._signature(name, signatures[name]).parameters) == 1 for name in public
    ):
        return False
    if any(row["method"] is None and _context_clause(row["text"]) for row in context["clauses"]):
        return True
    inquiry = receiver_inquiry.plan(prose, signatures, semantics)
    if inquiry["code"] in {"receiver_inquiry:ready", "receiver_inquiry:already_represented"}:
        return False
    methods = {name: state_contract._signature(name, signatures[name]) for name in signatures}
    obligations, _ = receiver_coverage._partitions(prose, signatures, methods, repeated_guards=True)
    return not any(row["kind"] == "repeated_key_guard" for row in obligations)
