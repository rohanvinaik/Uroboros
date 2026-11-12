"""uroboros.semantics.tokens — L2, prose to typed tokens (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator):

Token       ``Token(text, kind, span, value)``: ``text`` exactly as in the prose; ``span`` ``(start, end)`` offsets
            into it; ``kind`` one of ``WORD`` · ``NUMBER`` (``value`` an int or a Fraction, negatives included) ·
            ``STRING`` (a quoted literal; ``value`` the str) · ``BOOL`` (True/False) · ``NONE`` · ``EXCEPTION`` (a
            CamelCase exception name; ``value`` the name) · ``INPUT`` (a declared parameter or its plural; ``value``
            the parameter's name) · ``FUNCTION`` (a declared function name) · ``PUNCT`` (``,`` ``;`` ``:`` ``.``
            ``(`` ``)``).
tokenize(prose, frame) -> list   ``frame`` is ``{"inputs": {name: type}, "functions": [name, ...]}``. Deterministic; a
                                 possessive apostrophe never opens a string; hyphenated words stay one word.
"""

from __future__ import annotations

import dataclasses


@dataclasses.dataclass(frozen=True)
class Token:
    text: str
    kind: str
    span: tuple
    value: object = None


def tokenize(prose: str, frame: dict) -> list:
    raise NotImplementedError
