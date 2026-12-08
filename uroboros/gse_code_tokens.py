"""The reader's tokens (docs/BUILD_SPEC.md, 2C unit 8, L2 of the deterministic reader): prose to typed tokens with exact spans.
The text is read left to right, deterministically; a token's text is the slice of the read text at its span.

Frozen interface (2C unit 8, pure):
    KINDS: "WORD", "NUMBER", "STRING", "BOOL", "NONE", "EXCEPTION", "INPUT", "FUNCTION", "PUNCT".
    Token(text, kind, span, value): frozen. span is half-open offsets into the text read; text == text_read[span[0]:span[1]].
    Frame(path, kind, roles, inputs, callables, result_role, registers=("first", "second"), state=(), members=()): frozen. path is the callable's declared path;
        kind is "function", "method" or "class"; roles are (name, sort) pairs of brief.roles_for; inputs the parameters' names;
        callables the names of every declared callable; result_role the return role's name, "" for a class or a callable with no
        declared return.
        state (Phase 2M, unit 14; frame_for takes the brief's abstract value of the class, and the run hands a reader a brief whose abstract values
        include the proposed ones of the unit's other spans, run._with_proposals): the roles of the class's abstract value, the declarations' known ones and this span's own proposals; members:
        (name, sort) of each parameter of each method of the class, which the third register reads the nouns of a sentence against. The
        third register is read only when registers names it (the caller names the registers a lexicon is read in).
    frame_for(brief, path, registers=("first", "second")) -> Frame: KeyError when the path is not declared.
    tokenize(text, frame) -> tuple[Token, ...].
"""

from __future__ import annotations

import builtins
import re
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction

from uroboros.abstract_value import StateRole
from uroboros.brief import Brief, roles_for

KINDS: tuple[str, ...] = ("WORD", "NUMBER", "STRING", "BOOL", "NONE", "EXCEPTION", "INPUT", "FUNCTION", "PUNCT")
_NUMERAL = re.compile(r"-?[0-9]+(?:\.[0-9]+)?")
_TWO_CHAR_PUNCT = ("<=", ">=", "==", "!=")
_NUMBER_WORDS: dict[str, int] = {
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}


@dataclass(frozen=True)
class Token:
    text: str
    kind: str
    span: tuple[int, int]
    value: object


@dataclass(frozen=True)
class Frame:
    path: tuple[str, ...]
    kind: str
    roles: tuple[tuple[str, str], ...]
    inputs: tuple[str, ...]
    callables: tuple[str, ...]
    result_role: str
    registers: tuple[str, ...] = ("first", "second")
    state: tuple[StateRole, ...] = ()
    members: tuple[tuple[str, str], ...] = ()
    proposed: tuple[StateRole, ...] = ()  # the roles this span's own holding sentences propose (they are also in state)


def frame_for(brief: Brief, path: tuple[str, ...], registers: tuple[str, ...] = ("first", "second")) -> Frame:
    decl = brief.declarations
    target = next((c for c in decl.callables if c.path == path), None)
    if target is None:
        raise KeyError(path)
    roles = roles_for(decl, path)
    inputs = tuple(param.name for param in target.params)
    result_role = next((name for name in roles if name not in inputs), "")
    callables = tuple(c.path[-1] for c in decl.callables)
    class_path = path if target.kind == "class" else path[:-1]
    held = [v for v in brief.abstract if v.unit == class_path and v.status in ("known", "proposed")]
    state_roles = tuple(dict.fromkeys(role for v in held for role in v.roles))
    members = tuple((param.name, param.sort) for c in decl.callables if c.kind == "method" and c.path[:-1] == class_path
                    for param in c.params)
    return Frame(path, target.kind, tuple(roles.items()), inputs, callables, result_role, registers,
                 state_roles, members)


def tokenize(text: str, frame: Frame) -> tuple[Token, ...]:
    tokens: list[Token] = []
    index = 0
    while index < len(text):
        if text[index].isspace():
            index += 1
            continue
        token = _token_at(text, index, frame)
        tokens.append(token)
        index = token.span[1]
    return tuple(tokens)


def _token_at(text: str, start: int, frame: Frame) -> Token:
    ch = text[start]
    if ch in "'\"":
        return _string_or_punct(text, start)
    if _starts_number(text, start):
        return _number(text, start)
    if ch.isalpha() or ch == "_":
        return _word(text, start, frame)
    return _punct(text, start)


def _starts_number(text: str, start: int) -> bool:
    ch = text[start]
    if "0" <= ch <= "9":
        return True
    if ch != "-" or start + 1 >= len(text) or not ("0" <= text[start + 1] <= "9"):
        return False
    return start == 0 or text[start - 1].isspace()


def _string_or_punct(text: str, start: int) -> Token:
    quote = text[start]
    close = text.find(quote, start + 1)
    if close == -1:
        return Token(quote, "PUNCT", (start, start + 1), quote)
    return Token(text[start:close + 1], "STRING", (start, close + 1), text[start + 1:close])


def _number(text: str, start: int) -> Token:
    match = _NUMERAL.match(text, start)
    assert match is not None  # _starts_number guarantees a numeral here
    numeral = match.group(0)
    value: object = Fraction(Decimal(numeral)) if "." in numeral else int(numeral)
    return Token(numeral, "NUMBER", (start, match.end()), value)


def _word(text: str, start: int, frame: Frame) -> Token:
    end = _word_end(text, start)
    word = text[start:end]
    if word in ("True", "False"):
        return Token(word, "BOOL", (start, end), word == "True")
    if word == "None":
        return Token(word, "NONE", (start, end), None)
    if _is_exception(word):
        return Token(word, "EXCEPTION", (start, end), word)
    name = _input_named(word, frame.inputs)
    if name is not None:
        return Token(word, "INPUT", (start, end), name)
    if word in frame.callables:
        return Token(word, "FUNCTION", (start, end), word)
    if word.lower() in _NUMBER_WORDS:
        return Token(word, "NUMBER", (start, end), _NUMBER_WORDS[word.lower()])
    return Token(word, "WORD", (start, end), word.lower())


def _word_end(text: str, start: int) -> int:
    end = start
    while end < len(text):
        ch = text[end]
        if ch.isalnum() or ch in "_-":
            end += 1
        elif ch == "'" and end > start and text[end - 1].isalpha() and end + 1 < len(text) and text[end + 1].isalpha():
            end += 1  # a possessive or contraction apostrophe inside a word, as in "it's"
        else:
            break
    return end


def _is_exception(word: str) -> bool:
    obj = getattr(builtins, word, None)
    if isinstance(obj, type) and issubclass(obj, BaseException):
        return True
    camel = word[:1].isupper() and word.isidentifier()
    return camel and (word.endswith("Error") or word.endswith("Exception"))


def _input_named(word: str, inputs: tuple[str, ...]) -> str | None:
    for name in inputs:
        plural = name.lower() + "s"
        if word in {name, _capitalised(name), plural, _capitalised(plural)}:
            return name
    return None


def _capitalised(text: str) -> str:
    return text[:1].upper() + text[1:]


def _punct(text: str, start: int) -> Token:
    pair = text[start:start + 2]
    if pair in _TWO_CHAR_PUNCT:
        return Token(pair, "PUNCT", (start, start + 2), pair)
    ch = text[start]
    return Token(ch, "PUNCT", (start, start + 1), ch)
