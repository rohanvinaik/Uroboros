"""Tokens and complete readings as premises (docs/BUILD_SPEC.md, Phase 2L, unit 5; design item 4; L-S4, L-S9, L-S10, L-S15).

The deterministic reader's column of closure. A site's window is the clause around its anchor; each token the reader
recognises rules the candidates it states (a strict premise, with its cause); a token it does not recognise rules nothing
(silence never narrows). A complete reading of a site is one strict premise that removes every candidate it differs from;
the affirmation of NONE is one strict premise that removes every obligation.

Frozen interface (pure):
    SOURCE = "reader".
    window_of(tokens, anchor_index, lexicon, registers) -> (start, end): the half-open token range of the clause around the
        anchor: the maximal run with no STOP punctuation and no token whose entry is labelled AND, OR or OTHERWISE.
    condition_clause(tokens, window, lexicon, registers) -> (start, end) | None: the clause that states when the outcome
        applies (after an IMPLIES inside the window, to the first STOP, OUTCOME token or the window's end; or, when the
        window begins after a STOP and the clause before it begins with an IMPLIES, that clause after the IMPLIES); else None.
    rulings_of_tokens(tokens, window, lexicon, frame, site_id, condition=None) -> tuple[Premise, ...]: the rulings of the
        window's recognised tokens (the table of unit 5), ids `<site_id>.r<n>` in window order. condition is the clause
        range or None; with an unread WORD in it, the operator and binding rulings of its COMPARE, SIGN, MEMBER and ABSENT
        entries are of kind default (L-S15).
    condition_ruling(term, site_id) -> Premise: strict, id `<site_id>.cond`.
    read_ruling(obligation, site_id, brief) -> Premise: strict, id `<site_id>.read`.
    affirm_none(site_id, why) -> Premise: strict, id `<site_id>.none`, affirms `(<site_id>.c0,)`.

A premise's test reads the candidate and the snapshot's brief, never another candidate (L-S6). A coordinate ruling does not
remove NONE unless its coordinate is in BEARING (L-S4).
"""

from uroboros.brief import Brief
from uroboros.gse_code_lexicon import Entry, Lexicon
from uroboros.gse_code_operators import ALL_SIGNS, COMPARISON_OF_SET
from uroboros.gse_code_parse import STOPS
from uroboros.gse_code_tokens import Frame, Token
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.proposal_expr import render_term
from uroboros.reading_coordinates import BEARING, features_of, holds
from uroboros.reading_types import Candidate, Premise, Snapshot, candidate_key
from uroboros.terms import Term

SOURCE = "reader"
OUTCOME_LABELS: tuple[str, ...] = ("RETURN", "RAISE", "STORE", "REMOVE", "ADJOIN", "INCREMENT", "START", "KEEP")
BEARING_LABELS: tuple[str, ...] = ("STORE", "REMOVE", "ADJOIN", "INCREMENT", "START", "KEEP", "RETURN", "RAISE")
STATE_LABELS: tuple[str, ...] = ("STORE", "REMOVE", "ADJOIN", "INCREMENT", "START", "KEEP")
CLAUSE_BREAK_LABELS: tuple[str, ...] = ("AND", "OR", "OTHERWISE")
NEGATION_ROLES: tuple[str, ...] = ("negation", "outcome_negation")
COMPARATOR_LABELS: tuple[str, ...] = ("COMPARE", "SIGN", "MEMBER", "ABSENT")
OPERATOR_HAS: dict[str, str] = {"ADD": "op:add", "SUB": "op:sub", "MUL": "op:mul", "DIV": "op:truediv",
                                "ROUND_DOWN": "op:floordiv", "INT_PART": "op:trunc", "MEMBER": "op:in",
                                "ABSENT": "op:not_in"}

Step = tuple[int, int, tuple[Entry, ...]]  # (token index, token count, every entry of the surface; empty if unread)
Raw = tuple[str, str, frozenset[str], str]  # (coordinate, polarity, atoms, kind)


def window_of(tokens: tuple[Token, ...], anchor_index: int, lexicon: Lexicon, registers: tuple[str, ...]) -> tuple[int, int]:
    """The half-open token range of the clause around the anchor (the anchor included)."""
    words = _words(tokens)
    start = anchor_index
    while start > 0 and not _is_boundary(tokens, words, lexicon, registers, start - 1):
        start -= 1
    end = anchor_index + 1
    while end < len(tokens) and not _is_boundary(tokens, words, lexicon, registers, end):
        end += 1
    return (start, end)


def condition_clause(tokens: tuple[Token, ...], window: tuple[int, int], lexicon: Lexicon,
                     registers: tuple[str, ...]) -> tuple[int, int] | None:
    """The clause that states when the outcome applies, or None (see the module's interface)."""
    words = _words(tokens)
    start, end = window

    def label(j: int) -> str | None:
        return _label_at(words, j, lexicon, registers)

    for k in range(start, end):
        if label(k) == "IMPLIES":
            stop = k + 1
            while stop < end and not (_is_stop(tokens, stop) or label(stop) in OUTCOME_LABELS):
                stop += 1
            return (k + 1, stop) if stop > k + 1 else None
    if start > 0 and _is_stop(tokens, start - 1):
        first = start - 1
        while first > 0 and not _is_stop(tokens, first - 1):
            first -= 1
        if label(first) == "IMPLIES" and first + 1 < start - 1:
            return (first + 1, start - 1)
    return None


def rulings_of_tokens(tokens: tuple[Token, ...], window: tuple[int, int], lexicon: Lexicon, frame: Frame, site_id: str,
                      condition: tuple[int, int] | None = None) -> tuple[Premise, ...]:
    """The strict and default rulings of the window's recognised tokens, numbered in window order (the table of unit 5)."""
    words = _words(tokens)
    steps = _walk(tokens, words, window, lexicon, frame.registers)
    raw: list[tuple[int, int, str, str, frozenset[str], str, str]] = []  # (index, seq, coord, polarity, atoms, kind, word)

    def in_condition(i: int) -> bool:
        return condition is not None and condition[0] <= i < condition[1]

    def clause_of(i: int) -> tuple[int, int]:
        return condition if in_condition(i) and condition is not None else window

    unread_in_condition = condition is not None and any(
        tokens[i].kind == "WORD" and not entries and in_condition(i) for i, _n, entries in steps)

    def add(index: int, coord: str, polarity: str, atoms: set[str], kind: str, word: str) -> None:
        raw.append((index, len(raw), coord, polarity, frozenset(atoms), kind, word))

    for i, count, entries in steps:
        word = _text(tokens, i, count)
        for coord, polarity, atoms, kind in _agreed_rulings(
                [_entry_rulings(tokens, steps, entry, i, count, unread_in_condition, in_condition, clause_of)
                 for entry in entries] or [_unentered(tokens[i])]):
            add(i, coord, polarity, set(atoms), kind, word)
    _sign_rulings(tokens, steps, window, in_condition, add)
    ordered = sorted(raw, key=lambda row: (row[0], row[1]))
    return tuple(_ruling(f"{site_id}.r{n}", coord, polarity, atoms, kind, word)
                 for n, (_index, _seq, coord, polarity, atoms, kind, word) in enumerate(ordered, 1))


def _unentered(token: Token) -> list[Raw]:
    """The rulings of a token with no entry: only an EXCEPTION or an INPUT token rules (an unread word rules nothing)."""
    if token.kind == "EXCEPTION":
        return [("raises", "has", frozenset({str(token.value)}), "strict")]
    if token.kind == "INPUT":
        return [("mentions", "has", frozenset({f"role:{token.value}"}), "strict")]
    return []


def _agreed_rulings(per_entry: list[list[Raw]]) -> list[Raw]:
    """2L unit 5a: a token with several entries rules only what every entry rules alike (same coordinate, polarity and atoms; the
    weaker kind where the kinds differ); on the rest it rules nothing, each entry's reading staying a candidate."""
    first, rest = per_entry[0], per_entry[1:]
    agreed: list[Raw] = []
    for coord, polarity, atoms, kind in first:
        kinds = [k for others in rest for c, p, a, k in others if (c, p, a) == (coord, polarity, atoms)]
        if len(kinds) == len(rest):
            agreed.append((coord, polarity, atoms, "default" if "default" in [kind, *kinds] else kind))
    return agreed


def _entry_rulings(tokens, steps, entry: Entry, i: int, count: int, unread_in_condition: bool, in_condition,
                   clause_of) -> list[Raw]:
    """The coordinate rulings that one entry states at index i (the table of unit 5, before the sign)."""
    found: list[Raw] = []

    def add(_index: int, coord: str, polarity: str, atoms: set[str], kind: str, _word: str) -> None:
        found.append((coord, polarity, frozenset(atoms), kind))

    label = _label((entry,))
    if label in STATE_LABELS:
        add(i, "channel", "in", {"state"}, "strict", "")
        add(i, "effect", "in", {str(label).lower()}, "strict", "")
    elif label == "RETURN":
        add(i, "channel", "in", {"return"}, "strict", "")
    elif label == "RAISE":
        add(i, "channel", "in", {"raise"}, "strict", "")
    elif label == "IMPLIES":
        add(i, "condition", "not", {"unconditional"}, "strict", "")
    elif label in OPERATOR_HAS:
        kind = _comparator_kind(str(label), i, unread_in_condition, in_condition)
        add(i, "operator", "has", {OPERATOR_HAS[str(label)]}, kind, "")
    elif label in ("COMPARE", "SIGN") and _signs((entry,)) in COMPARISON_OF_SET:
        _comparison_rulings(tokens, steps, (entry,), i, count, "", clause_of, unread_in_condition, in_condition, add, label)
    return found


def condition_ruling(term: Term, site_id: str) -> Premise:
    """Strict: removes every obligation whose applicability is not the term; keeps NONE and histories (silence never narrows)."""
    shown = render_term(term)
    cause = f"the condition clause states {shown}"

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        ob = candidate.obligation
        if ob is None or isinstance(ob, HistoryObligation):
            return None
        return None if ob.applicability == term else cause

    return Premise(id=f"{site_id}.cond", source=SOURCE, kind="strict", identity="condition:" + shown, test=test)


def read_ruling(obligation: Obligation | HistoryObligation, site_id: str, brief: Brief) -> Premise:
    """Strict: removes every candidate whose coordinates differ from the reading's (NONE differs from every reading)."""
    reference = features_of(obligation, brief)
    told = render_term(obligation.body) if isinstance(obligation, Obligation) else candidate_key(obligation)
    cause = f"the deterministic reader read this sentence as {told}"

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        return None if features_of(candidate.obligation, brief) == reference else cause

    return Premise(id=f"{site_id}.read", source=SOURCE, kind="strict", identity="read:" + candidate_key(obligation),
                   test=test)


def affirm_none(site_id: str, why: str) -> Premise:
    """Strict: removes every candidate that has an obligation, and affirms NONE (the reader found no requirement)."""
    cause = f"the reader found no requirement: {why}"

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        return None if candidate.obligation is None else cause

    return Premise(id=f"{site_id}.none", source=SOURCE, kind="strict", identity="non_bearing:" + why, test=test,
                   affirms=(f"{site_id}.c0",))


def _ruling(premise_id: str, coord: str, polarity: str, atoms: frozenset[str], kind: str, word: str) -> Premise:
    """A coordinate ruling: the candidate must hold it (polarity over its features) or it is removed, with the word's cause."""
    shown = ",".join(sorted(atoms))
    cause = f"{coord} {polarity} {shown}: the word {word!r} states it"

    def test(candidate: Candidate, snapshot: Snapshot) -> str | None:
        if candidate.obligation is None and coord not in BEARING:
            return None
        brief = snapshot.brief
        if brief is None:
            raise ValueError("a coordinate ruling reads the candidate's features: the snapshot needs its brief")
        value = features_of(candidate.obligation, brief)[coord]
        return None if holds(polarity, atoms, value) else cause

    return Premise(id=premise_id, source=SOURCE, kind=kind, identity=f"{coord}:{polarity}:{shown}", test=test)


def _comparator_kind(label: str, index: int, unread_in_condition: bool, in_condition) -> str:
    """Operator and binding rulings of a comparator inside a condition with an unread word are defaults (L-S15)."""
    return "default" if unread_in_condition and in_condition(index) and label in COMPARATOR_LABELS else "strict"


def _comparison_rulings(tokens, steps, entry: tuple[Entry, ...], index, count, word, clause_of, unread_in_condition, in_condition, add,
                        label):
    """The operator of a COMPARE or SIGN entry, negated by a negation in its clause, and its subject and object bindings."""
    clause = clause_of(index)
    negated = any(_role(e) in NEGATION_ROLES and clause[0] <= j < clause[1] for j, _n, e in steps)
    signs = _signs(entry)
    if signs is None:
        return
    name = COMPARISON_OF_SET[ALL_SIGNS - signs] if negated else COMPARISON_OF_SET[signs]
    kind = _comparator_kind(label, index, unread_in_condition, in_condition)
    add(index, "operator", "in", {f"op:{name}"}, kind, word)
    subject = _leaf_before(tokens, index, clause)
    if subject is not None:
        add(index, "binding", "in", {f"*:{name}/0={subject}"}, kind, word)
    if label == "COMPARE":
        obj = _leaf_after(tokens, index + count, clause)
        if obj is not None:
            add(index, "binding", "in", {f"*:{name}/1={obj}"}, kind, word)


def _leaf_before(tokens, index: int, clause: tuple[int, int]) -> str | None:
    """The leaf of the nearest INPUT token before the entry in its clause."""
    for j in range(index - 1, clause[0] - 1, -1):
        if tokens[j].kind == "INPUT":
            return f"role:{tokens[j].value}"
    return None


def _leaf_after(tokens, index: int, clause: tuple[int, int]) -> str | None:
    """The leaf of the nearest INPUT, NUMBER or STRING token after the entry in its clause."""
    for j in range(index, clause[1]):
        token = tokens[j]
        if token.kind == "INPUT":
            return f"role:{token.value}"
        if token.kind in ("NUMBER", "STRING"):
            return f"lit:{token.value!r}"
    return None


def _sign_rulings(tokens, steps, window, in_condition, add) -> None:
    """The sign is ruled only by a read word (L-S10): forbidden by a negation with a bearing entry; else required by a modal,
    or by a bearing entry with no negation. A modal beside a negation with a bearing entry gives forbidden (the row 'must not'
    of unit 5: the negation governs)."""
    bearing = [(i, n, e) for i, n, e in steps if _every(e, lambda x: _label((x,)) in BEARING_LABELS)]
    modal = [(i, n, e) for i, n, e in steps if _every(e, lambda x: _role((x,)) == "modal")]
    negation = [(i, n, e) for i, n, e in steps
                if _every(e, lambda x: _role((x,)) in NEGATION_ROLES) and not in_condition(i)]
    if bearing and negation:
        i, n, _e = negation[0]
        add(i, "sign", "in", {"forbidden"}, "strict", _text(tokens, i, n))
    elif modal:
        i, n, _e = modal[0]
        add(i, "sign", "in", {"required"}, "strict", _text(tokens, i, n))
    elif bearing:
        i, n, _e = bearing[0]
        add(i, "sign", "in", {"required"}, "strict", _text(tokens, i, n))


def _walk(tokens, words: tuple[str, ...], window: tuple[int, int], lexicon: Lexicon, registers: tuple[str, ...]) -> list[Step]:
    """The steps across the window: the longest entry at each index (one token where none), advancing past its length."""
    steps: list[Step] = []
    i, end = window
    while i < end:
        found = lexicon.lookup_all(words, i, registers)
        if found is None:
            steps.append((i, 1, ()))
            i += 1
        else:
            entries, count = found
            steps.append((i, count, entries))
            i += count
    return steps


def _words(tokens: tuple[Token, ...]) -> tuple[str, ...]:
    """The words of the tokens as the reader forms them: the text of a WORD token, '<KIND>' otherwise."""
    return tuple(str(t.value) if t.kind == "WORD" else f"<{t.kind}>" for t in tokens)


def _agreed(entries, attribute: str):
    """The value of the operator's attribute that every entry of the surface has, or None: one entry gives its own, entries that
    differ give none (2L unit 5a)."""
    if isinstance(entries, Entry):
        entries = (entries,)
    if not entries or any(e.operator is None for e in entries):
        return None
    found = {getattr(e.operator, attribute) for e in entries}
    return found.pop() if len(found) == 1 else None


def _every(entries: tuple[Entry, ...], test) -> bool:
    """Whether the surface has an entry and every one of its entries passes the test (a token bears only what all its entries bear)."""
    return bool(entries) and all(test(e) for e in entries)


def _signs(entries) -> frozenset[int] | None:
    return _agreed(entries, "signs")


def _label(entries) -> str | None:
    return _agreed(entries, "label")


def _role(entries) -> str | None:
    return _agreed(entries, "role")


def _label_at(words: tuple[str, ...], index: int, lexicon: Lexicon, registers: tuple[str, ...]) -> str | None:
    found = lexicon.lookup_all(words, index, registers)
    return _label(found[0]) if found is not None else None


def _is_stop(tokens: tuple[Token, ...], index: int) -> bool:
    return tokens[index].kind == "PUNCT" and tokens[index].text in STOPS


def _is_boundary(tokens, words, lexicon: Lexicon, registers: tuple[str, ...], index: int) -> bool:
    if _is_stop(tokens, index):
        return True
    return _label_at(words, index, lexicon, registers) in CLAUSE_BREAK_LABELS


def _text(tokens: tuple[Token, ...], index: int, count: int) -> str:
    return " ".join(t.text for t in tokens[index:index + count])
