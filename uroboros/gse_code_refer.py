"""The reader's references (docs/BUILD_SPEC.md, 2R unit 4): what the reader takes as a name of a role, and where a determiner is accounted for.

A parameter, with an optional determiner and the word "input" before it, is an input reference. The result words of the lexicon (role
`result_ref`) and the frame's own callable's name are a result reference, whose atom is the frame's result role as an `INPUT` token, so that
`gse_code_operators` makes `Role(result_role, sort)` of it as it does of a parameter. A determiner is accounted for only when a reference follows it;
before anything else it stays unread and the sentence is refused on the word that follows.

Frozen interface (2R unit 4, pure):
    Reference(atom, next, kind): frozen; kind is "input", "result" or "callable".
    determiner_before(reader, i, end) -> int: i past a determiner entry at i when a reference follows it, else i.
    input_reference(reader, i, end) -> Reference | None: [determiner] [input_marker] INPUT-token.
    result_reference(reader, i, end) -> Reference | None: [determiner] result_ref entry; or the FUNCTION token naming the frame's own callable.
    misplaced(reader, i, end) -> Unread | None: `result_misplaced` over a result reference at i (a condition's subject, an operand), else None.
`reader` is gse_code_parse.Reader. A declared parameter wins: the tokenizer makes it an INPUT before any word, so a parameter called `output` is that
parameter and never the result. A FUNCTION token naming another declared callable is not a reference of this frame.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros.gse_code_parse import Atom, Reader, Unread
from uroboros.gse_code_tokens import Token


@dataclass(frozen=True)
class Reference:
    atom: Atom
    next: int
    kind: str


def determiner_before(reader: Reader, i: int, end: int) -> int:
    found = reader.entry_of(i, "determiner") if i < end else None
    if found is not None:
        j = i + found[1]
        if _bare_input(reader, j, end) is not None or _bare_result(reader, j, end, callable_too=False) is not None:
            return j
    return i


def input_reference(reader: Reader, i: int, end: int) -> Reference | None:
    return _bare_input(reader, determiner_before(reader, i, end), end)


def result_reference(reader: Reader, i: int, end: int) -> Reference | None:
    j = determiner_before(reader, i, end)
    return _bare_result(reader, j, end, callable_too=j == i)


def misplaced(reader: Reader, i: int, end: int) -> Unread | None:
    """A result reference anywhere but an outcome's subject is refused `result_misplaced`, over the reference (determiner included)."""
    ref = result_reference(reader, i, end)
    return None if ref is None else Unread(reader.span(i, ref.next), "result_misplaced")


def _bare_input(reader: Reader, j: int, end: int) -> Reference | None:
    marker = reader.entry_of(j, "input_marker") if j < end else None
    if marker is not None:
        j += marker[1]
    if j < end and reader.tokens[j].kind == "INPUT":
        return Reference(Atom(reader.tokens[j], None), j + 1, "input")
    return None


def _bare_result(reader: Reader, j: int, end: int, *, callable_too: bool) -> Reference | None:
    role = reader.frame.result_role
    if not role or j >= end:
        return None
    token = reader.tokens[j]
    if token.kind == "FUNCTION":
        if callable_too and token.value == reader.frame.path[-1]:
            return Reference(Atom(Token(token.text, "INPUT", token.span, role), None), j + 1, "callable")
        return None
    found = reader.entry_of(j, "result_ref")
    if found is None:
        return None
    entry, length = found
    last = reader.tokens[j + length - 1]
    words = Token(" ".join(t.text for t in reader.tokens[j:j + length]), "INPUT", (token.span[0], last.span[1]), role)
    return Reference(Atom(words, entry), j + length, "result")
