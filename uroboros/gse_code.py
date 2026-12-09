"""The reader's entry (docs/BUILD_SPEC.md, 2C unit 15): the deterministic reader as one function, tokenize, parse, evaluate, claim,
complement, emit; and the choice of the declared callable a span is about (decision 13).

Frozen interface (2C unit 15, pure):
    SOURCE = "code_reader" (the source of its codes in codes.py).
    Refusal(start, end, text, why): frozen; why is a name of gse_code_claims.WHYS; text is text[start:end] of the text read.
    Reading(code, obligations, origins, refused, non_bearing, trace): frozen; code is "read", "non_bearing" or "refused" (codes.py).
        trace is {"lexicon": the lexicon's Merkle root, "tokens": the token count}; its sha256 over json.dumps(trace, sort_keys=True) is stable.
        A span of a callable whose declaration gives a role no sort (an unannotated parameter) is refused `frame_unbuilt` over the whole span,
        its trace naming the role under "unbuilt_role" (the lead's decision, 2026-12-06).
    read(text, frame, lexicon=None, *, span, id_prefix, number_from=1) -> Reading.
    read_span(brief, span, lexicon=None, *, number_from=1) -> Reading.
    chosen_callable(brief, span, lexicon=None) -> Callable | None: the callable read_span reads the span as; None when none can be chosen
        (2C unit 16, the lead's decision of 2026-12-06).

Decisions of the build (the lead's review is the check):
    - Offsets in a Refusal, and in an Origin, are offsets into the text read (for read_span, into span.text). The obligations' provenance
      is the brief span (span.start, span.end) as the caller gives it.
    - read_span's id prefix is span.id.
    - A callable reads a span when its own reading is `read` and every FUNCTION token of the span names that callable. A span that
      names another declared callable's input is refused by the callable's own reading (the word is unread in its frame).
    - Nothing read: when every callable's reading is non_bearing, the first callable's; else the refused reading of the first callable whose frame
      cannot be built (frame_unbuilt), else the reading of the one declared callable the span's FUNCTION tokens name (the lead's decision,
      2026-12-06), else the first callable's refused reading. A
      callable whose reading was `read` but whose span names another callable is refused `subject_unread`, over the whole span.
    - More than one reads: refused `subject_ambiguous` over the whole span.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field

from uroboros import values
from uroboros.brief import Brief, Callable, Span
from uroboros.gse_code_claims import claims
from uroboros.gse_code_complement import resolve
from uroboros.gse_code_emit import emit
from uroboros.gse_code_lexicon import Lexicon, seed
from uroboros.gse_code_sentence import parse_sentence
from uroboros.gse_code_tokens import Frame, Token, frame_for, tokenize

SOURCE = "code_reader"


@dataclass(frozen=True)
class Refusal:
    start: int
    end: int
    text: str
    why: str


@dataclass(frozen=True)
class Reading:
    code: str
    obligations: tuple
    origins: tuple
    refused: tuple[Refusal, ...]
    non_bearing: tuple
    trace: dict = field(default_factory=dict)
    values: tuple = ()  # the abstract values the span proposes (Phase 2M, unit 14); the run keeps them as proposed until the unit is confirmed


def read(text: str, frame: Frame, lexicon: Lexicon | None = None, *, span: tuple[int, int], id_prefix: str, number_from: int = 1) -> Reading:
    """The span read once; where the third register is named and a class's holding sentences propose roles, read again with those roles in the
    frame, so that the span's own sentences (a class that starts empty) read them: the frame is the known values plus the span's own
    proposals (Phase 2M, unit 16; the lead's decision, 2026-12-08)."""
    found = _read_once(text, frame, lexicon, span=span, id_prefix=id_prefix, number_from=number_from)
    if "third" not in frame.registers or frame.kind != "class" or frame.proposed:
        return found
    proposed = _proposals(text, frame, lexicon, span)
    if not proposed:
        return found
    return _read_once(text, dataclasses.replace(frame, state=frame.state + proposed, proposed=proposed), lexicon, span=span,
                      id_prefix=id_prefix, number_from=number_from)


def _proposals(text: str, frame: Frame, lexicon: Lexicon | None, span: tuple[int, int]) -> tuple:
    """The roles the span's holding sentences propose, each sentence read alone (a refusal elsewhere in the span does not take them)."""
    roles: list = []
    for group in _sentences(tokenize(text, frame)):
        alone = _read_once(text[group[0].span[0]:group[-1].span[1]], frame, lexicon, span=span, id_prefix="proposal")
        roles.extend(role for value in alone.values for role in value.roles)
    return tuple(roles)


@dataclass(frozen=True)
class Analysis:
    tokens: tuple[Token, ...]
    sentences: tuple
    trees: tuple
    claims: tuple


def analyse(text: str, frame: Frame, lexicon: Lexicon | None = None) -> Analysis:
    """The text tokenized, cut into sentences, parsed, and claimed with the complement resolved (Phase 2L, unit 6)."""
    lexicon = seed() if lexicon is None else lexicon
    tokens = tokenize(text, frame)
    sentences = tuple(_sentences(tokens))
    trees = tuple(parse_sentence(group, lexicon, frame) for group in sentences)
    return Analysis(tokens, sentences, trees, resolve(claims(trees, tokens, frame), trees, frame))


def _read_once(text: str, frame: Frame, lexicon: Lexicon | None = None, *, span: tuple[int, int], id_prefix: str, number_from: int = 1) -> Reading:
    _check_frame(frame)
    lexicon = seed() if lexicon is None else lexicon
    analysed = analyse(text, frame, lexicon)
    tokens, found = analysed.tokens, analysed.claims
    emitted = emit(found, text, frame, span=span, id_prefix=id_prefix, number_from=number_from)
    trace = {"lexicon": lexicon.root(), "tokens": len(tokens)}
    if emitted.refused:
        refusals = tuple(Refusal(start, end, text[start:end], why) for start, end, why in emitted.refused)
        return Reading("refused", (), (), refusals, emitted.non_bearing, trace)
    if emitted.obligations or emitted.values:
        return Reading("read", emitted.obligations, emitted.origins, (), emitted.non_bearing, trace, emitted.values)
    if emitted.non_bearing:
        return Reading("non_bearing", (), (), (), emitted.non_bearing, trace)
    return Reading("refused", (), (), (Refusal(0, len(text), text, "no_rule"),), (), trace)


def _check_frame(frame: Frame) -> None:
    """A malformed frame is the caller's fault: ValueError, never a refusal (unit 15)."""
    names = [name for name, _sort in frame.roles]
    if len(set(names)) != len(names):
        raise ValueError(f"a frame names a role twice: {names}")
    for name, sort in frame.roles:
        if sort not in values.SORTS:
            raise ValueError(f"the role {name!r} has the unknown sort {sort!r}")
    if frame.kind == "class" and frame.result_role:
        raise ValueError(f"the class {frame.path} has no declared return, so it has no result role {frame.result_role!r}")


def read_span(brief: Brief, span: Span, lexicon: Lexicon | None = None, *, number_from: int = 1, registers: tuple[str, ...] = ("first", "second")) -> Reading:
    return _select(brief, span, lexicon, number_from, registers)[1]


def chosen_callable(brief: Brief, span: Span, lexicon: Lexicon | None = None, registers: tuple[str, ...] = ("first", "second")) -> Callable | None:
    """The declared callable read_span reads the span as (the one whose reading it returns), or None when no single callable
    can be chosen: no callable is declared, or two callables read the span (subject_ambiguous)."""
    return _select(brief, span, lexicon, 1, registers)[0]


def _select(brief: Brief, span: Span, lexicon: Lexicon | None, number_from: int,
            registers: tuple[str, ...] = ("first", "second")) -> tuple[Callable | None, Reading]:
    """The one selection of the span's callable and its reading (the header's rules); read_span and chosen_callable use it."""
    lexicon = seed() if lexicon is None else lexicon
    if not brief.declarations.callables:
        return None, Reading("refused", (), (), (Refusal(0, len(span.text), span.text, "no_rule"),), (), {"lexicon": lexicon.root(), "tokens": 0})
    readings = [(c, _reading_of(brief, c, span, lexicon, number_from, registers)) for c in brief.declarations.callables]
    readers = [(c, reading) for c, reading in readings if _reads(c, reading, brief, span, registers)]
    if len(readers) == 1:
        return readers[0]
    if len(readers) > 1:
        return None, _refused_whole(readers[0][1], span, "subject_ambiguous")
    if all(reading.code == "non_bearing" for _c, reading in readings):
        return readings[0]
    for c, reading in readings:  # nothing read: a callable whose frame cannot be built is named first, since that is a cause to fix
        if reading.code == "refused" and reading.refused[0].why == "frame_unbuilt":
            return c, reading
    named = _named_callable(brief, span, readings)
    if named is not None:
        return named
    for c, reading in readings:
        if reading.code == "refused":
            return c, reading
        if reading.code == "read":   # read by its own frame, but it names another callable's function: gated out (see the header)
            return c, _refused_whole(reading, span, "subject_unread")
    raise AssertionError("every reading is read, refused or non_bearing; none of them was reached")


def _named_callable(brief: Brief, span: Span, readings: list[tuple[Callable, Reading]]) -> tuple[Callable, Reading] | None:
    """Where nothing read the span: the one declared callable the span's FUNCTION tokens name, with its own reading (the lead's decision,
    2026-12-06); None when they name none or more than one. The reader and the unit gate (state.units_due) share this choice."""
    names = {token.text for token in tokenize(span.text, frame_for(brief, readings[0][0].path)) if token.kind == "FUNCTION"}
    if len(names) != 1:
        return None
    return next(((c, reading) for c, reading in readings if c.path[-1] in names), None)


def unbuilt_role(frame: Frame) -> str | None:
    """The first role of the frame whose sort is not a sort of the intent language (a parameter with no annotation has none), else None."""
    return next((name for name, sort in frame.roles if sort not in values.SORTS), None)


def frame_unbuilt(frame: Frame, text: str, lexicon: Lexicon) -> Reading | None:
    """The span refused as `frame_unbuilt` when a declaration gives a role of the frame no sort, naming the role in the trace; else None.
    `read` itself still raises on a malformed frame (the caller's fault); this is for frames made from declarations."""
    role = unbuilt_role(frame)
    if role is None:
        return None
    trace = {"lexicon": lexicon.root(), "tokens": 0, "unbuilt_role": role}
    return Reading("refused", (), (), (Refusal(0, len(text), text, "frame_unbuilt"),), (), trace)


def _reading_of(brief: Brief, c: Callable, span: Span, lexicon: Lexicon, number_from: int, registers: tuple[str, ...] = ("first", "second")) -> Reading:
    frame = frame_for(brief, c.path, registers)
    unbuilt = frame_unbuilt(frame, span.text, lexicon)
    if unbuilt is not None:
        return unbuilt
    return read(span.text, frame, lexicon, span=(span.start, span.end), id_prefix=span.id, number_from=number_from)


def _reads(c: Callable, reading: Reading, brief: Brief, span: Span, registers: tuple[str, ...] = ("first", "second")) -> bool:
    if reading.code != "read":
        return False
    tokens = tokenize(span.text, frame_for(brief, c.path, registers))
    return all(token.text == c.path[-1] for token in tokens if token.kind == "FUNCTION")


def _refused_whole(reading: Reading, span: Span, why: str) -> Reading:
    return Reading("refused", (), (), (Refusal(0, len(span.text), span.text, why),), (), reading.trace)


def _sentences(tokens: tuple[Token, ...]) -> list[tuple[Token, ...]]:
    """The tokens cut into sentences: each runs to its final stop, and the last one runs to the end of the text."""
    groups: list[list[Token]] = [[]]
    for token in tokens:
        groups[-1].append(token)
        if token.kind == "PUNCT" and token.text == ".":
            groups.append([])
    return [tuple(group) for group in groups if group]
