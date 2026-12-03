"""Decode one lexical re-expression of an unreadable project behavior.

form(current) and typed_prose() expose the same operators and intrinsic names
to the formula and prose reply routes using the typed-result reader.
Each single line has at most 128 separators, optionally preceded by a name or
decimal numeral, then a final name or numeral, a closing parenthesis, or both. A separator
is one ASCII space, punctuation operator, or quoted delimiter. Numerals have
at most ten decimal digits. Delimiters have one to eight printable ASCII
characters; escape the active quote or backslash when needed. At most eight
refusal conditions retain their selected order.

lower(choice) parses each field separately with GSE's bounded expression parser
before rendering it into the ordinary prose path. FormulaSyntaxError names a
field that fails this structural check.
GSE owns expression syntax, operation arity, types, partial-operation warrants
and its size limits. The ordinary behavior compiler keeps its prose-size limit.
"""

from __future__ import annotations

import ast

from uroboros.semantics import formal

from . import inquiry_schema, module_layout

MAX_GUARDS = 8
MAX_SEPARATORS = 128
_ARITHMETIC = tuple(formal._OPERATORS.values())
_INTRINSICS = ("size(x)", "split_count(s, delimiter, limit)",
               "component(s, delimiter, index)", "ascii_decimal(s, digits)", "integer(s)")
_WORDS = ("and", "or", "not", "if", "else", "True", "False")
_EXPRESSION = (
    f"Use declared input names, decimal integers, parentheses, {', '.join(_ARITHMETIC)}, "
    "and integer comparisons (== != < <= > >=). Conditions use and, or, not, True and False. "
    "A conditional result uses yes if condition else no with two results of the same type. "
    f"Calls use {', '.join(_INTRINSICS)}. Quote literal delimiters. "
    "Check the component count before access and ASCII decimal digits before conversion."
)
SYNTAX = (
    "Put the ordered Boolean refusal conditions in refuse_when. Use an empty list for no guard. "
    f"Put the successful expression in result. {_EXPRESSION} Earlier guards short-circuit later ones."
)


def typed_prose() -> dict:
    """Describe the typed lines accepted in a project's ordinary prose field."""
    return {
        "task": "In prose, use a return line with an optional preceding ValueError guard. "
                "Use the original brief to choose conditions and results.",
        "lines": [formal.REFUSE + "<condition that raises>", formal.RETURN + "<successful result>"],
        "syntax": _EXPRESSION,
    }


class FormulaSyntaxError(ValueError):
    """One selected field failed to parse as its own bounded expression."""

    code = "project:formula_syntax"

    def __init__(self, field: str):
        self.field = field
        super().__init__(self.code + ":" + field)


def complementary_guards(guards):
    """Identify pairs P and not P in the already parsed refusal sequence."""
    terms = [formal._parse(guard) for guard in guards]
    keys = [ast.dump(term) for term in terms]
    negates = [ast.dump(term.operand) if isinstance(term, ast.UnaryOp) and isinstance(term.op, ast.Not) else None for term in terms]
    return [{"first": first, "second": second} for first in range(len(terms)) for second in range(first + 1, len(terms))
            if keys[first] == negates[second] or negates[first] == keys[second]]


def _delimiter(quote: str) -> str:
    """Match a Python literal in the native converter's canonical JSON string contents."""
    def wire(text):
        return inquiry_schema._literal("".join(inquiry_schema._tokens(text)))

    # Printable ASCII except quotes and backslash. The opposite quote can be
    # written literally; the active quote and backslash can be escaped.
    ordinary = r"[\x20-\x21\x23-\x26\x28-\x5B\x5D-\x7E]"
    other = '"' if quote == "'" else "'"
    char = "(" + "|".join((ordinary, wire(other), wire("\\" + quote), wire("\\\\"))) + ")"
    return wire(quote) + char + f"{{1,{formal.MAX_DELIMITER}}}" + wire(quote)


def form(current: dict) -> dict:
    """Build an anchored lexical form for a previously checked declaration."""
    if not all(module_layout._name(name) for name in current["inputs"]):
        raise ValueError("project_formula:invalid_parameter")
    names = {*current["inputs"], *_WORDS, *(call.split("(", 1)[0] for call in _INTRINSICS)}
    word = "(" + "|".join([*sorted(names), "0", "[1-9][0-9]{0,9}"]) + ")"
    punctuation = "[(), " + "".join(_ARITHMETIC).replace("-", r"\-") + "]"
    separator = "(" + "|".join((punctuation, "[<>]=?", "[!=]=", _delimiter("'"), _delimiter('"'))) + ")"
    # A separator between words prevents concatenated known names from spelling
    # an unknown identifier, including an input followed by a decimal digit.
    start = rf"({word}{separator}|[(\-])"
    pattern = rf"^({word}|{start}({word}?{separator}){{0,{MAX_SEPARATORS - 1}}}({word}|{word}?\)))$"
    expr = {"type": "string", "x-uroboros-string-encoding": inquiry_schema.ENCODING, "pattern": pattern}
    fields = {"outcome": {"enum": ["express"]},
              "refuse_when": {"type": "array", "minItems": 0, "maxItems": MAX_GUARDS, "items": expr},
              "result": expr}
    return {"type": "object", "properties": fields, "required": list(fields), "additionalProperties": False}


def lower(choice: dict) -> dict:
    """Preserve each chosen guard's meaning and short-circuit assessment order."""
    guards = choice["refuse_when"]
    fields = [(f"refuse_when[{i}]", guard) for i, guard in enumerate(guards)]
    for field, expression in [*fields, ("result", choice["result"])]:
        try:
            formal._parse(expression)
        except (TypeError, ValueError) as error:
            raise FormulaSyntaxError(field) from error
    lines = []
    if guards:
        lines.append(formal.REFUSE + " or ".join("(" + guard + ")" for guard in guards))
    lines.append(formal.RETURN + choice["result"])
    return {"outcome": "replace", "behavior": {"kind": "prose", "text": "\n".join(lines)}}
