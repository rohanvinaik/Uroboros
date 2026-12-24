"""uroboros.semantics.tokens — L2, prose to typed tokens (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; PUNCT widened, and INPUT written as its words, with the integrator,
2026-11-12):

Token       ``Token(text, kind, span, value)``: ``text`` exactly as in the prose; ``span`` ``(start, end)`` offsets
            into it; ``kind`` one of ``WORD`` · ``NUMBER`` (``value`` an int or a Fraction, negatives included) ·
            ``STRING`` (a quoted literal; ``value`` the str) · ``BOOL`` (True/False) · ``NONE`` · ``EXCEPTION`` (a
            CamelCase exception name; ``value`` the name) · ``INPUT`` (a declared parameter or its plural; with
            domains, an underscored name written as its words, "basis points", one token; ``value`` the parameter's
            name) · ``FUNCTION`` (a declared function name) · ``PUNCT`` (any other symbol: ``,``
            ``;`` ``:`` ``.`` ``(`` ``)`` and every other mark, the two-character comparisons ``<=`` ``>=`` ``==``
            ``!=`` as one token).
tokenize(prose, frame) -> list   ``frame`` is ``{"inputs": {name: type}, "functions": [name, ...]}``, and may name the
                                 registers read (``"registers"``, ``lexicon.registers``). Deterministic; a possessive
                                 apostrophe never opens a string; hyphenated words stay one word.

Ported from ``uroboros.harness.brief._TOKEN`` and ``_classify``. A NUMBER's value is exact: an int, or a Fraction
exactly when the numeral has a decimal point ("5.0" stays a Fraction), made through Decimal so that no length of
numeral is refused here. A WORD's ``value`` is the word lowercased, a FUNCTION's its name, a PUNCT's its text. An INPUT
is the parameter's name as written, the same with its first letter capitalised, or its plural (the name lowercased,
then "s"); a plural reads, wherever a word is expected, as the word it is. With domains, an input whose name joins
words by underscores may be written as those words ("basis points" is ``basis_points``): one INPUT token, its text
exactly as in the prose.
"""

from __future__ import annotations

import builtins
import dataclasses
import re
from decimal import Decimal
from fractions import Fraction

from uroboros.semantics.lexicon import registers


@dataclasses.dataclass(frozen=True)
class Token:
    text: str
    kind: str
    span: tuple
    value: object = None


_TOKEN = re.compile(
    r"(?P<str>(?<![\w'\"])'[^'\n]*'(?![\w'])|(?<![\w'\"])\"[^\"\n]*\"(?![\w\"]))"
    r"|(?P<num>(?<![\w.])-?\d+(?:\.\d+)?(?!\w))"
    r"|(?P<word>[A-Za-z_][A-Za-z0-9_]*(?:-[A-Za-z0-9_]+)*)"
    r"|(?P<sym><=|>=|==|!=)"
    r"|(?P<punct>\S)"
)
_LITERALS = {"True": ("BOOL", True), "False": ("BOOL", False), "None": ("NONE", None)}


def is_exception(word: str) -> bool:
    """A CamelCase name that is a builtin exception or is named like one (pure)."""
    if not re.fullmatch(r"[A-Z][a-z0-9]*(?:[A-Z][a-z0-9]*)+", word):
        return False
    known = getattr(builtins, word, None)
    return (isinstance(known, type) and issubclass(known, BaseException)) or word.endswith(("Error", "Exception", "Warning"))


def _name(text: str, inputs: dict, functions: list) -> tuple:
    """An identifier's kind and value: a literal, an input as written or capitalised, an exception, an input's plural,
    a declared function, or a word (pure)."""
    if text in _LITERALS:
        return _LITERALS[text]
    if text in inputs:
        return "INPUT", text
    if text[:1].isupper() and text[:1].lower() + text[1:] in inputs:
        return "INPUT", text[:1].lower() + text[1:]
    if is_exception(text):
        return "EXCEPTION", text
    lowered = text.lower()
    plural = next((name for name in inputs if lowered == name.lower() + "s"), None)
    if plural is not None:
        return "INPUT", plural
    if text in functions:
        return "FUNCTION", text
    return "WORD", lowered


def _classify(group: str, text: str, inputs: dict, functions: list) -> tuple:
    """A raw match's kind and value (pure)."""
    if group == "str":
        return "STRING", text[1:-1]
    if group == "num":
        return "NUMBER", Fraction(Decimal(text)) if "." in text else int(text)
    if group in ("sym", "punct"):
        return "PUNCT", text
    return _name(text, inputs, functions)


def word(token: Token) -> str | None:
    """The token as the word it is, lowercased: a WORD, a FUNCTION, or an input's plural (its name lowercased, then
    "s"); else None (pure). Any other spelling of an input is a name, never a word."""
    if token.kind in ("WORD", "FUNCTION"):
        return token.text.lower()
    if token.kind == "INPUT" and token.text.lower() == token.value.lower() + "s":
        return token.text.lower()
    return None


def _spelled(out: list, prose: str, inputs: dict) -> list:
    """The tokens with each input whose name joins words by underscores, written as those words ("basis points" for
    ``basis_points``, its first letter capitalised or not), merged into one INPUT token: its text exactly as in the
    prose. Longest names first; only plain words merge (pure)."""
    names = sorted((name for name in inputs if "_" in name.strip("_")), key=lambda n: -n.count("_"))
    for name in names:
        parts = [part for part in name.split("_") if part]
        merged, j = [], 0
        while j < len(out):
            run = out[j : j + len(parts)]
            spelled = [parts[0][:1].upper() + parts[0][1:], *parts[1:]]
            if len(run) == len(parts) and all(t.kind == "WORD" and t.text in (p, q) for t, p, q in zip(run, parts, spelled, strict=True)):
                start, end = run[0].span[0], run[-1].span[1]
                merged.append(Token(prose[start:end], "INPUT", (start, end), name))
                j += len(parts)
            else:
                merged.append(out[j])
                j += 1
        out = merged
    return out


def tokenize(prose: str, frame: dict) -> list:
    """The prose's tokens with exact offsets, in order (pure); with domains, an input's name written as its words is
    one INPUT token."""
    inputs, functions = frame.get("inputs") or {}, list(frame.get("functions") or [])
    out = []
    for match in _TOKEN.finditer(prose):
        kind, value = _classify(match.lastgroup, match.group(), inputs, functions)
        out.append(Token(match.group(), kind, (match.start(), match.end()), value))
    return _spelled(out, prose, inputs) if "domains" in registers(frame) else out
