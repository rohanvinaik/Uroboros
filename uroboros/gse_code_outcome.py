"""The reader's outcomes (docs/BUILD_SPEC.md, 2R unit 5): an outcome is a predicate whose subject is the result role, said with a subject
(the result, the output, the callable's own name, "it", "the function", "the code") and a verb (is, must be, must not exceed, returns, raises).
The condition's own predicate grammar (comparator, sign word, postfix bound, range, equality after a copula) is reused with the result atom as the
subject, so no predicate is written twice. A negation in an outcome is kept as the Op's sign -1 (the brief's sign: the claims layer gives it `forbidden`
over the comparison as stated; only a condition complements).

Frozen interface (2R unit 5, pure):
    parse_outcome_predicate(reader, start) -> tuple[Op | Unread, int]: the outcome read from start, and the index after it.
    starts_outcome(reader, i) -> bool: whether an outcome begins at i (so that a condition ends before it).

    outcome   := head [modal] [negation] verb tail
    head      := result reference | the callable's own name | subject entry
    verb      := copula | RETURN | RAISE | verb_comparator (a copula or a verb_comparator after a result reference; RETURN and RAISE after the
                 callable's own name or a subject entry, or an outcome entry of the first register that carries its own verb)
    negation  := "not" | "never", before or after the verb, at most one in all
A rule fires from the role of an entry it finds: a result reference is a `result_ref` entry (second register) or the callable's own name; a lexicon with
no such entry reads only the first register's outcome entries, with a value after them, as before.
"""

from __future__ import annotations

from dataclasses import dataclass

from uroboros import gse_code_refer as refer
from uroboros.gse_code_lexicon import Entry
from uroboros.gse_code_parse import LITERAL_KINDS, Atom, Op, Reader, Unread, _agree
from uroboros.gse_code_tokens import Token

NEGATIONS = ("negation", "outcome_negation")
VERB_LABELS = ("RETURN", "RAISE")


@dataclass(frozen=True)
class _Head:
    subject: Atom | None  # the result atom of a reference; None for an outcome entry, whose atom is made over the head
    verb: Entry
    kind: str             # "copula", "compare", "return" or "raise"
    after: int            # the index after the verb
    negations: int        # the negations said before the verb, and by an entry that carries one


def starts_outcome(reader: Reader, i: int) -> bool:
    return _find_head(reader, i) is not None


def parse_outcome_predicate(reader: Reader, start: int) -> tuple[Op | Unread, int]:
    head = _find_head(reader, start)
    if head is None:
        end = reader.clause_end(start + 1)
        return reader.unread_at(_failure_point(reader, start), start, end), end
    end = reader.clause_end(head.after)
    if not reader.frame.result_role:
        return Unread(reader.span(start, end), "no_outcome"), end
    if head.kind == "raise":
        return _raise(reader, head, start, end)
    return _tail(reader, head, start, end)


# ---- the head ----

def _find_head(reader: Reader, start: int) -> _Head | None:
    ref = refer.result_reference(reader, start, len(reader.tokens))
    if ref is not None:
        return _after_reference(reader, ref)
    return _entry_head(reader, start)


def _after_reference(reader: Reader, ref: refer.Reference) -> _Head | None:
    i, negations = _modal_and_negation(reader, ref.next)
    role = reader.role(i)
    found = reader.entry(i)
    if found is None:
        return None
    entry, length = found
    if role == "copula":
        return _Head(ref.atom, entry, "copula", i + length, negations)
    if role == "verb_comparator":
        return _Head(ref.atom, entry, "compare", i + length, negations)
    if role == "outcome" and ref.kind == "callable" and entry.operator is not None and entry.operator.label in VERB_LABELS:
        return _Head(ref.atom, entry, str(entry.operator.label).lower(), i + length, negations + _carries_negation(entry))
    return None


def _entry_head(reader: Reader, start: int) -> _Head | None:
    """An outcome entry of the first register at start, or after the callable's own name or a subject entry (and a modal and a negation)."""
    i, negations = start, 0
    token = reader.tokens[i] if i < len(reader.tokens) else None
    if token is not None and token.kind == "FUNCTION" and token.value == reader.frame.path[-1]:
        i, negations = _modal_and_negation(reader, i + 1)
    elif reader.role(i) == "subject":
        i, negations = _modal_and_negation(reader, i + reader.length(i))
    found = reader.entry(i)
    if found is None or reader.role(i) != "outcome" or found[0].operator is None or found[0].operator.label not in VERB_LABELS:
        return None
    entry, length = found
    return _Head(None, entry, str(entry.operator.label).lower() if entry.operator else "", i + length, negations + _carries_negation(entry))


def _modal_and_negation(reader: Reader, i: int) -> tuple[int, int]:
    """[modal] [negation] at i: the index after them, and how many negations (0 or 1) they say."""
    if reader.role(i) == "modal":
        i += reader.length(i)
    if reader.role(i) in NEGATIONS:
        return i + reader.length(i), 1
    return i, 0


def _carries_negation(entry: Entry) -> int:
    return 1 if entry.operator is not None and entry.operator.signs == frozenset({-1}) else 0


def _failure_point(reader: Reader, start: int) -> int:
    """Where an outcome that has no head fails: the word after a result reference (and its modal and negation), else the start."""
    ref = refer.result_reference(reader, start, len(reader.tokens))
    return start if ref is None else _modal_and_negation(reader, ref.next)[0]


# ---- the tail ----

def _subject(reader: Reader, head: _Head, start: int) -> Atom:
    if head.subject is not None:
        return head.subject
    span = reader.span(start, head.after)
    text = " ".join(t.text for t in reader.tokens[start:head.after])
    return Atom(Token(text, "INPUT", span, reader.frame.result_role), None)


def _raise(reader: Reader, head: _Head, start: int, end: int) -> tuple[Op | Unread, int]:
    i = head.after
    if head.negations > 1 or i >= len(reader.tokens) or reader.tokens[i].kind != "EXCEPTION":
        return Unread(reader.span(start, end), "unparsed"), end
    sign = -1 if head.negations else 1
    signs = frozenset({-1}) if head.negations else head.verb.operator.signs  # type: ignore[union-attr]
    return Op("RAISE", (Atom(reader.tokens[i], None),), sign, reader.span(start, i + 1), signs), i + 1


def _tail(reader: Reader, head: _Head, start: int, end: int) -> tuple[Op | Unread, int]:
    i, negations = head.after, head.negations
    if not reader.has_second:
        return _first_register_value(reader, head, start, i, end)
    if head.kind != "compare" and i < end and reader.role(i) in NEGATIONS:
        negations += 1
        i += reader.length(i)
    if negations > 1 or i >= end:
        return Unread(reader.span(start, end), "unparsed"), end
    sign = -1 if negations else 1
    subject = _subject(reader, head, start)
    if head.kind == "compare":
        operand, j = reader._operand(i, end, start)
        if isinstance(operand, Unread):
            return operand, j
        return reader._finish(start, j, "COMPARE", subject, None, (operand,), head.verb, sign)
    if _starts_value(reader, i, end):
        value = _value(reader, head, start, i, end, sign)
        if value is not None:
            return value
    return reader._predicate(start, i, end, subject, None, sign)


def _starts_value(reader: Reader, i: int, end: int) -> bool:
    if reader.tokens[i].kind in LITERAL_KINDS or reader.entry_of(i, "rounding") is not None:
        return True
    return refer.input_reference(reader, i, end) is not None or refer.result_reference(reader, i, end) is not None


def _value(reader: Reader, head: _Head, start: int, i: int, end: int, sign: int) -> tuple[Op | Unread, int] | None:
    """A value after the verb is the result's equality with it; None when a postfix bound follows it (a predicate, read by the caller)."""
    operand, j = reader._operand(i, end, start)
    if isinstance(operand, Unread):
        return operand, j
    if reader.role(j) == "postfix_bound":
        return None
    if not _agree(reader.roles.get(reader.frame.result_role), reader._sort(operand)):
        return Unread(reader.span(start, j), "type_mismatch"), j
    signs = head.verb.operator.signs if head.kind == "return" and head.verb.operator is not None else None
    return Op("RETURN", (operand,), sign, reader.span(start, j), signs), j


def _first_register_value(reader: Reader, head: _Head, start: int, i: int, end: int) -> tuple[Op | Unread, int]:
    """With no second-register entry in the lexicon an outcome entry is followed by a value alone, as in 2C unit 9."""
    operand, j = reader._operand(i, end, start)
    if isinstance(operand, Unread):
        return operand, j
    if not _agree(reader.roles.get(reader.frame.result_role), reader._sort(operand)):
        return Unread(reader.span(start, j), "type_mismatch"), j
    signs = head.verb.operator.signs if head.verb.operator is not None else None
    return Op("RETURN", (operand,), 1, reader.span(start, j), signs), j
