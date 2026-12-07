"""The reader's arithmetic operands (docs/BUILD_SPEC.md, 2R unit 6): an operand of an outcome or of a comparison is an atom, or one arithmetic
operation over parameters and number literals. English marks no precedence, so a second arithmetic word is refused `arith_chain`, as `and_or_mixed` refuses
a mixed condition; "rounded down" is read only after a division, as is "the integer part of" before one (`rounding_unread` otherwise).

Frozen interface (2R unit 6, pure):
    operand(reader, i, end, start) -> tuple[Atom | Op | Unread, int]: an atom, or Op(ADD | SUB | MUL | DIV | ROUND_DOWN | INT_PART, operands, +1, span, None),
        and the index after it; `start` is where the refused span begins.
    sort_of(reader, node) -> str | None: the sort of an atom or of an arithmetic Op (float for DIV, int for ROUND_DOWN and INT_PART of ints, int for two ints
        otherwise), so that the subject's sort is decided against it as against a literal.

    operand := [integer-part] atom [arithmetic atom] [rounding]      atom := [determiner] [input_marker] INPUT | a literal
An operand of sort str, bool or none under an arithmetic word is `type_mismatch`; a literal zero divisor is `unparsed`. A comparison whose bound is an Op is
never decided empty (gse_code_parse reads number tokens only), not refused. An arithmetic expression is an operand only: as a subject it is `unparsed`.
"""

from __future__ import annotations

from uroboros import gse_code_refer as refer
from uroboros.gse_code_lexicon import Entry
from uroboros.gse_code_parse import LITERAL_KINDS, Atom, Op, Reader, Unread

ARITHMETIC = ("ADD", "SUB", "MUL", "DIV")
NUMERIC = ("int", "float")


def operand(reader: Reader, i: int, end: int, start: int) -> tuple[Atom | Op | Unread, int]:
    if i >= end:
        return Unread(reader.span(start, end), "unparsed"), end
    part = _rounding(reader, i, end)
    int_part = part is not None and _label(part[0]) == "INT_PART"
    j = i + part[1] if int_part and part is not None else i
    first = _atom(reader, j, end)
    if first is None:
        return (Unread(reader.span(start, end), "unparsed"), end) if int_part else (reader.unread_at(i, start, end), end)
    if isinstance(first, Unread):
        return first, end
    atom, k = first
    word = reader.entry_of(k, "arithmetic") if k < end else None
    if word is None:
        return _plain(reader, atom, k, end, i, int_part)
    return _operation(reader, atom, word, k, end, i, int_part)


def sort_of(reader: Reader, node: Atom | Op) -> str | None:
    if isinstance(node, Atom):
        return reader._sort(node)
    if node.label == "DIV":
        return "float"
    if node.label in ("ROUND_DOWN", "INT_PART"):
        return "int" if _ints(reader, node.operands[0]) else "float"
    return "int" if _ints(reader, node) else "float"


def _ints(reader: Reader, node: Op) -> bool:
    return all(sort_of(reader, x) == "int" for x in node.operands)


def _plain(reader: Reader, atom: Atom, k: int, end: int, i: int, int_part: bool) -> tuple[Atom | Op | Unread, int]:
    """An atom with no arithmetic word after it: a rounding word after it (or before it) has no division to round."""
    if int_part or (k < end and _rounding(reader, k, end) is not None):
        return Unread(reader.span(i, end), "rounding_unread"), end
    return atom, k


def _operation(reader: Reader, left: Atom, word: tuple[Entry, int], k: int, end: int, i: int, int_part: bool) -> tuple[Atom | Op | Unread, int]:
    label = _label(word[0])
    second = _atom(reader, k + word[1], end)
    if second is None:
        return Unread(reader.span(i, end), "unparsed"), end
    if isinstance(second, Unread):
        return second, end
    right, m = second
    if any(reader._sort(a) not in NUMERIC for a in (left, right)):
        return Unread(reader.span(i, m), "type_mismatch"), m
    if label == "DIV" and right.token.kind == "NUMBER" and right.token.value == 0:
        return Unread(reader.span(i, m), "unparsed"), m
    op = Op(label, (left, right), 1, reader.span(i, m), None)
    if m < end and reader.entry_of(m, "arithmetic") is not None:
        return Unread(reader.span(i, end), "arith_chain"), end
    return _rounded(reader, op, m, end, i, int_part)


def _rounded(reader: Reader, op: Op, m: int, end: int, i: int, int_part: bool) -> tuple[Atom | Op | Unread, int]:
    rounding = _rounding(reader, m, end) if m < end else None
    if rounding is not None and int_part:
        return Unread(reader.span(i, end), "arith_chain"), end          # two roundings
    if rounding is None and not int_part:
        return op, m
    if op.label != "DIV" or (rounding is not None and _label(rounding[0]) != "ROUND_DOWN"):
        return Unread(reader.span(i, end), "rounding_unread"), end
    label = "INT_PART" if int_part else "ROUND_DOWN"
    after = m + (rounding[1] if rounding is not None else 0)
    return Op(label, (op,), 1, reader.span(i, after), None), after


def _atom(reader: Reader, j: int, end: int) -> tuple[Atom, int] | Unread | None:
    """[determiner] [input_marker] INPUT, or a literal at j; a result reference is `result_misplaced`; anything else is None."""
    if j >= end:
        return None
    ref = refer.input_reference(reader, j, end)
    if ref is not None:
        return ref.atom, ref.next
    misplaced = refer.misplaced(reader, j, end)
    if misplaced is not None:
        return misplaced
    if reader.tokens[j].kind in LITERAL_KINDS:
        return Atom(reader.tokens[j], None), j + 1
    return None


def _rounding(reader: Reader, i: int, end: int) -> tuple[Entry, int] | None:
    return reader.entry_of(i, "rounding") if i < end else None


def _label(entry: Entry) -> str:
    return str(entry.operator.label) if entry.operator is not None else ""
