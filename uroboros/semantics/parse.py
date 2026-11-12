"""uroboros.semantics.parse — L3, tokens to expression trees by one left-to-right state machine (docs/ARCHITECTURE.md,
item 11).

GSE's sentence architecture: a sentence is read left to right, each resolved result becoming the next operand; NOT
is a sign carried by an operand, never an operator; a clause is a super-word, read by the same machine recursively.

Frozen shapes (change only with the integrator; ``Op.signs`` added with the integrator, 2026-11-12):

Atom        ``Atom(token, entry)``: one token with its lexicon entry, or None for a literal, input or name.
Op          ``Op(label, operands, sign, span, signs)``: an operator from the lexicon (``Operator.label``) applied to
            its operands (Atoms, Ops or Clauses), ``sign`` +1 or -1 (NOT folded in as a sign), ``span`` the exact
            text as ``(start, end)``, ``signs`` its entry's sign set (``Operator.signs``) or None. A comparison is
            ``COMPARE`` with its entry's truth set, never narrowed ("at least 65" {0, +1}); "not at least 65" is the
            same Op with sign -1, which evaluates to the complement. A range is ``BETWEEN`` with the sign set its words
            add to each end ({0} when they state both ends included, None when they state nothing or conflict).
Clause      ``Clause(kind, parts, span)``: ``kind`` one of ``statement`` · ``condition`` · ``consequent`` ·
            ``otherwise`` · ``heading``; ``parts`` its trees, in order.
Linked      ``Linked(linker, clauses, span)``: clauses joined by a linker: ``IMPLIES`` (if/when), ``UNLESS`` (IMPLIES over
            a negated antecedent), ``OTHERWISE`` (the else arm of what precedes), ``AND``, ``OR``, ``EACH`` (a
            quantified scope).
Unread      ``Unread(span, why)``: what the machine could not read, with a refusal code (brief.py's codes); never
            dropped.
parse(tokens, lexicon) -> list   one tree per sentence, in order: a Linked, a Clause, or an Unread.

The grammar is the brief reader's (``uroboros.harness.brief``), ported: its statement, subject and condition forms,
its segmentation into sentences, headings and statements, and its refusal codes. What the parse decides is syntax
alone, read from the ``position`` and ``role`` of each word's ``lexicon.Operator`` and never from a decomposition: every check that needs the declared inputs' types, the earlier rules or the meaning of an operator is the
claims layer's, made as it walks the tree in order. So the machine reads a statement in the brief reader's order and
stops at the first phrase it cannot read, leaving an Unread there and keeping everything read before it: the claims
layer meets the earlier parts' checks first, exactly where the brief reader did.

Spans are ``(start, end)`` offsets into the prose (``span`` is None on an Unread only inside the machine, for an
empty phrase; a statement's Unread takes the statement's span). A multiword form is one Atom whose token is the
form's tokens merged: its span is exact, its text the words joined by single spaces.

The trees:

    a sentence     ``Linked("AND", parts)``: its statements in order, then its heading ``Clause("heading")`` (holding
                   ``Unread(…, "heading_bears")`` when the heading bears on the result), then ``Unread(…,
                   "unread_token")`` for each run of tokens no reading accounted for (the coverage gate, judged after
                   every sentence); a question is ``Unread(…, "question")``; a type restatement is
                   ``Clause("statement", atoms)``, decoded by ``restated``.
    a statement    ``Linked("IMPLIES", (conditions…, consequent))`` with its parts in the order the machine reads
                   them: prose order, a trailing condition or ``Clause("otherwise")`` after the consequent, except
                   that an outcome naming its own subject is read first, before a condition written ahead of it ("At
                   or below 0, the result is 'none'" is ``(consequent, condition)``); ``Linked("OTHERWISE",
                   (consequent,))`` for an outcome under the complement of what precedes; a bare
                   ``Clause("consequent")`` for an outcome with no condition (never a fact); or an Unread.
    a consequent   ``Clause("consequent", (Op("RETURN" | "RAISE", (value,)),))``.
    a condition    one reading of joined conditions, ``Clause("condition", (inner,))``, where ``inner`` is one atom or
                   ``Linked("AND" | "OR", atoms)`` read with the subject carried from atom to atom; an atom is
                   ``Clause("condition", parts)`` holding one Op, its subject's Atom before it (or after it, behind a
                   sign word: "a negative age"), and an Unread for words left after it.
    a subject      a condition, ``Linked("EACH", (condition,))`` under "any"/"every", ``Clause("otherwise")`` for
                   "anything else", ``Linked("AND", (condition, condition))`` for "<condition> when <condition>", or
                   ``Linked("OR", items)`` for a list closed by "or".
"""

from __future__ import annotations

import dataclasses

from uroboros.semantics.tokens import Token, word


@dataclasses.dataclass(frozen=True)
class Atom:
    token: object
    entry: object = None


@dataclasses.dataclass(frozen=True)
class Op:
    label: str
    operands: tuple
    sign: int
    span: tuple
    signs: frozenset | None = None


@dataclasses.dataclass(frozen=True)
class Clause:
    kind: str
    parts: tuple
    span: tuple


@dataclasses.dataclass(frozen=True)
class Linked:
    linker: str
    clauses: tuple
    span: tuple


@dataclasses.dataclass(frozen=True)
class Unread:
    span: tuple
    why: str


# ── The grammar's own words (brief.py's word classes) ─────────────────────────────────────────────────────────────

_ARTICLES = frozenset({"a", "an", "the"})
_COPULAS = frozenset({"is", "are"})
_GENERIC_NOUNS = frozenset({"value", "values", "input", "inputs", "argument", "arguments", "number", "numbers"})
_ALL_INPUTS = frozenset({"inputs", "arguments", "parameters"})
_HEDGES = frozenset({"may", "might", "can", "could", "should", "must", "would", "usually", "typically", "normally", "generally", "often", "sometimes", "never", "always", "probably", "possibly", "perhaps", "ideally"})
_BEARING_WORDS = frozenset({"excluding", "exclude", "excludes", "without", "besides", "beyond", "except", "unless"})
_TYPE_NOUNS = {"int": "int", "ints": "int", "integer": "int", "integers": "int", "float": "float", "floats": "float", "str": "str", "strs": "str", "string": "str", "strings": "str", "bool": "bool", "bools": "bool", "boolean": "bool", "booleans": "bool", "list": "list", "lists": "list"}
_NUMBER_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_COUNTS = {"both": 2}  # a quantifier's count: the lexicon holds no cardinals
_CONSTANTS = ("NUMBER", "STRING", "BOOL", "NONE")
_OP = {frozenset({-1}): "<", frozenset({-1, 0}): "<=", frozenset({1}): ">", frozenset({0, 1}): ">=", frozenset({0}): "==", frozenset({-1, 1}): "!="}


# ── Roles: what an entry is to this grammar ─────────────────────────────────────────────────────────────────────────


_KINDS = {"IMPLIES": "if", "OTHERWISE": "otherwise", "AND": "and", "OR": "or", "UNLESS": "refuse", "EXCEPT": "refuse"}


def role(entry: object) -> tuple | None:
    """An entry's role in the first register's grammar as ``(class, denotes)``, the brief reader's terms, or None for
    a word the grammar reads as the word it is (pure). Read from the entry's ``Operator`` alone: its role, position,
    sign set, label and arity; never from its decomposition."""
    op = getattr(entry, "operator", None)
    if op is None:
        return None
    kind = op.role
    if kind == "comparator":
        return ("POSTFIX_BOUND" if op.position == "postfix" else "COMPARATOR"), {"op": _OP[op.signs]}
    if kind == "range_link":
        return "RANGE_LINK", {"inclusive": True if op.signs == frozenset({0}) else None}
    if kind in ("range_from", "range_between"):
        return "RANGE_LINK", {"inclusive": None, "prefix": "to" if kind == "range_from" else "and"}
    if kind == "inclusivity":
        return "INCLUSIVITY", {"inclusive": op.signs == frozenset({0})}
    if kind == "sign":
        return "SIGN", {"op": _OP[op.signs], "value": 0}
    if kind == "quantifier":
        return "QUANTIFIER", {"scope": "none" if op.label == "NO" else "every"}
    if kind == "indefinite":
        return "QUANTIFIER", {"scope": "some"}
    if kind == "count":
        return "QUANTIFIER", {"scope": "count", "count": _COUNTS.get(entry.form[-1])}
    if kind == "complement":
        return "QUANTIFIER", {"scope": "complement"}
    if kind == "outcome":
        return "OUTCOME", {"kind": "returns" if op.label == "RETURN" else "raises", "subject": op.position == "prefix"}
    if kind == "connective":
        return "CONNECTIVE", {"kind": _KINDS[op.label]}
    if kind in ("then", "negation"):
        return "CONNECTIVE", {"kind": "then" if kind == "then" else "not"}
    return None


@dataclasses.dataclass
class _W:
    """One position of the read: its index, its Atom and the Atom's role."""

    i: int
    atom: Atom
    role: tuple | None

    @property
    def token(self) -> object:
        return self.atom.token


def _span(ws: list) -> tuple | None:
    return (ws[0].token.span[0], ws[-1].token.span[1]) if ws else None


def _unread(ws: list, why: str) -> Unread:
    return Unread(_span(ws), why)


def _op(w: _W | None, cls: str, kind: str | None = None) -> bool:
    return w is not None and w.role is not None and w.role[0] == cls and (kind is None or w.role[1].get("kind") == kind)


def _word_of(w: _W | None) -> str | None:
    return word(w.token) if w is not None and w.role is None else None


def _word(w: _W | None, words: frozenset | dict) -> bool:
    return _word_of(w) in words


def _punct(w: _W | None, marks: str) -> bool:
    return w is not None and w.role is None and w.token.kind == "PUNCT" and w.token.text in marks.split()


def _constant(w: _W | None) -> bool:
    return w is not None and w.role is None and w.token.kind in _CONSTANTS


def _is_value(w: _W | None) -> bool:
    """A constant a result can be: a numeral, a quoted string, True, False, None, or "zero"."""
    return _constant(w) or (_op(w, "SIGN") and w.role[1]["op"] == "==")


def _noun(w: _W | None) -> tuple | None:
    """``("input", name)`` for an input's name or its plural, ``("generic", None)`` for value/input/number, else None."""
    if w is None or w.role is not None:
        return None
    if w.token.kind == "INPUT":
        return "input", w.token.value
    return ("generic", None) if _word(w, _GENERIC_NOUNS) else None


def _split(ws: list, is_sep) -> tuple:
    """``ws`` split at separators outside brackets: the parts, and the separators between them (pure)."""
    parts, seps, cur, depth = [], [], [], 0
    for w in ws:
        depth += _punct(w, "( [") - _punct(w, ") ]")
        if depth == 0 and is_sep(w):
            parts.append(cur)
            seps.append(w)
            cur = []
        else:
            cur.append(w)
    parts.append(cur)
    return parts, seps


def _why(ws: list, default: str = "unread") -> str:
    """The refusal code for a phrase that begins outside the grammar (pure)."""
    w = ws[0] if ws else None
    if _punct(w, "( )"):
        return "parenthetical"
    if _word(w, _HEDGES):
        return "modal"
    if _op(w, "CONNECTIVE", "refuse"):
        return "connective"
    if _op(w, "QUANTIFIER") and w.role[1]["scope"] in ("none", "some"):
        return "quantifier"
    return default


def stopped(tree: object) -> bool:
    """Whether the machine stopped inside ``tree``: an Unread, or a Clause or Linked whose last part stopped (pure)."""
    if isinstance(tree, Unread):
        return True
    if isinstance(tree, Clause) and tree.parts:
        return stopped(tree.parts[-1])
    if isinstance(tree, Linked) and tree.clauses:
        return stopped(tree.clauses[-1])
    return False


# ── The lexical pass ─────────────────────────────────────────────────────────────────────────────────────────────


def _key(token: object) -> str | None:
    """A token's lexical key: its word, or a punctuation mark; None where no form may match."""
    return token.text if token.kind == "PUNCT" else word(token)


def _atoms(toks: list, lexicon: object) -> list:
    """The tokens read as atoms, multiword forms merged by longest match from the left. A postfix bound followed by a
    constant is the shorter form: "under 0 or over 150" is "or" and a comparator, since a postfix bound ends its
    predicate."""
    keys = [_key(t) for t in toks]
    out, j = [], 0
    while j < len(toks):
        found = lexicon.lookup(keys, j)
        while found is not None:
            entry, length = found
            after = toks[j + length].kind if j + length < len(toks) else None
            if not ((role(entry) or ("",))[0] == "POSTFIX_BOUND" and after in _CONSTANTS):
                break
            found = lexicon.lookup(keys[: j + length - 1], j)
        if found is None:
            out.append(_W(len(out), Atom(toks[j], None), None))
            j += 1
            continue
        entry, length = found
        merged = toks[j : j + length]
        token = merged[0] if length == 1 else Token(" ".join(t.text for t in merged), "WORD", (merged[0].span[0], merged[-1].span[1]), " ".join(entry.form))
        out.append(_W(len(out), Atom(token, entry), role(entry)))
        j += length
    return out


# ── A cursor over one phrase ─────────────────────────────────────────────────────────────────────────────────────


class _Stop(Exception):
    """A phrase outside the grammar: its positions (possibly empty) and the refusal code."""

    def __init__(self, ws: list, why: str):
        super().__init__(why)
        self.ws, self.why = ws, why


class _Cursor:
    def __init__(self, ws: list):
        self.ws, self.at = ws, 0

    def peek(self, ahead: int = 0) -> _W | None:
        j = self.at + ahead
        return self.ws[j] if j < len(self.ws) else None

    def take(self) -> _W:
        w = self.ws[self.at]
        self.at += 1
        return w

    def rest(self) -> list:
        return self.ws[self.at :]

    def skip_article(self) -> None:
        if _word(self.peek(), _ARTICLES):
            self.take()


# ── Predicates and conditions ────────────────────────────────────────────────────────────────────────────────────


def _the_constant(cur: _Cursor) -> _W:
    """The constant at the cursor, or the whole phrase refused: a comparison with anything else (another input, a noun
    phrase) is a relation, which rules cannot state."""
    w = cur.peek()
    if not _constant(w):
        raise _Stop(cur.ws, "operand_not_constant")
    return cur.take()


def _signs(w: _W) -> frozenset | None:
    return w.atom.entry.operator.signs


def _compared(w: _W, operand: _W, first: _W) -> Op:
    """The Op a comparator (``COMPARE``) or sign word (``SIGN``, whose operand is the sign word itself, zero) states,
    with its entry's truth set."""
    end = max(w.token.span[1], operand.token.span[1])
    return Op(w.atom.entry.operator.label, (operand.atom,), 1, (first.token.span[0], end), _signs(w))


def _range(cur: _Cursor, lo: _W, link: _W | None, first: _W) -> Op:
    """A range after its link: its high end, and the sign set its link and the inclusivity word after it add to each
    end; a link and a word that disagree state nothing. BETWEEN decides whether that is a range it reads."""
    hi = _the_constant(cur)
    last, signs = hi, (_signs(link) if link is not None else None)
    if _op(cur.peek(), "INCLUSIVITY"):
        last = cur.take()
        stated = _signs(last)
        signs = stated if signs is None or signs == stated else None
    return Op("BETWEEN", (lo.atom, hi.atom), 1, (first.token.span[0], last.token.span[1]), signs)


def _prefix_range(cur: _Cursor) -> Op:
    """``between A and B`` or ``from A to|through B``, with the stated inclusivity."""
    prefix = cur.take()
    lo = _the_constant(cur)
    link = cur.peek()
    if prefix.role[1]["prefix"] == "and" and _op(link, "CONNECTIVE", "and"):
        cur.take()
        return _range(cur, lo, None, prefix)
    if prefix.role[1]["prefix"] == "to" and _op(link, "RANGE_LINK") and "prefix" not in link.role[1]:
        cur.take()
        return _range(cur, lo, link, prefix)
    raise _Stop(cur.ws, "range_unspecified")


def _predicate(cur: _Cursor) -> Op:
    """The predicate at the cursor as an Op on the condition's subject."""
    w = cur.peek()
    if _op(w, "COMPARATOR"):
        cur.take()
        return _compared(w, _the_constant(cur), w)
    if _op(w, "SIGN"):
        cur.take()
        return _compared(w, w, w)
    if _op(w, "RANGE_LINK") and "prefix" in w.role[1]:
        return _prefix_range(cur)
    if _constant(w):
        cur.take()
        link = cur.peek()
        if _op(link, "POSTFIX_BOUND"):
            cur.take()
            return Op("COMPARE", (w.atom,), 1, (w.token.span[0], link.token.span[1]), _signs(link))
        if _op(link, "RANGE_LINK") and "prefix" not in link.role[1]:
            cur.take()
            return _range(cur, w, link, w)
        return Op("COMPARE", (w.atom,), 1, w.token.span, frozenset({0}))
    raise _Stop(cur.ws, _why(cur.rest(), "subject_unread"))


def _atom(ws: list) -> object:
    """One condition: ``[the] <input> [is] [not] <predicate>``, ``<sign> [<input>]``, or a bare predicate, as an atom
    Clause; the words after its predicate, if any, an Unread at its end."""
    cur = _Cursor(ws)
    cur.skip_article()
    parts: list = []
    try:
        if _noun(cur.peek()) is not None:
            parts.append(cur.take().atom)
            if _word(cur.peek(), _COPULAS):
                cur.take()
            negation = cur.take() if _op(cur.peek(), "CONNECTIVE", "not") else None
            op = _predicate(cur)
            if negation is not None:
                op = Op(op.label, op.operands, -op.sign, (negation.token.span[0], op.span[1]), op.signs)
            parts.append(op)
        elif _op(cur.peek(), "SIGN"):
            parts.append(_predicate(cur))
            if _noun(cur.peek()) is not None:
                parts.append(cur.take().atom)
        else:
            parts.append(_predicate(cur))
    except _Stop as stop:
        return _unread(stop.ws, stop.why)
    if cur.rest():
        parts.append(_unread(cur.rest(), _why(cur.rest())))
    return Clause("condition", tuple(parts), _span(ws))


def _condition_parts(ws: list) -> tuple:
    """The conditions joined by ``and`` or ``or`` (never both), and the joining word; the ``and`` a ``between`` owns
    is not a joint."""
    owned = set()
    for j, w in enumerate(ws):
        if _op(w, "RANGE_LINK") and w.role[1].get("prefix") == "and":
            following = next((t for t in ws[j + 1 :] if _op(t, "CONNECTIVE", "and")), None)
            if following is not None:
                owned.add(following.i)
    parts, seps = _split(ws, lambda t: t.i not in owned and _op(t, "CONNECTIVE") and t.role[1]["kind"] in ("and", "or"))
    joins = {sep.role[1]["kind"] for sep in seps}
    if len(joins) > 1:
        raise _Stop(ws, "and_or_mixed")
    if any(not part for part in parts):
        raise _Stop(ws, "unread")
    return parts, joins.pop() if joins else "and"


def _conditions(ws: list) -> object:
    """One reading of joined conditions, ``Clause("condition", (inner,))``; it stops at the first atom it cannot read."""
    if not ws:
        return Unread(None, "unread")
    try:
        parts, join = _condition_parts(ws)
    except _Stop as stop:
        return _unread(stop.ws, stop.why)
    atoms: list = []
    for part in parts:
        atoms.append(_atom(part))
        if stopped(atoms[-1]):
            break
    inner = atoms[0] if len(parts) == 1 else Linked(join.upper(), tuple(atoms), _span(ws))
    return Clause("condition", (inner,), _span(ws))


# ── Outcomes and statements ──────────────────────────────────────────────────────────────────────────────────────


def _outcome(cur: _Cursor, kind: str, anchor: _W) -> Op:
    """The outcome after its operator or copula: ``RAISE`` of an exception or ``RETURN`` of a literal."""
    if kind == "raises":
        start = cur.at
        cur.skip_article()
        w = cur.peek()
        if w is None or w.role is not None or w.token.kind != "EXCEPTION":
            raise _Stop(cur.ws[start:] or cur.ws, "exception_unnamed")
        cur.take()
        return Op("RAISE", (w.atom,), 1, (anchor.token.span[0], w.token.span[1]))
    w = cur.peek()
    if _op(w, "CONNECTIVE", "not"):
        raise _Stop(cur.rest(), "negated_outcome")
    if not _is_value(w):
        raise _Stop(cur.rest() or cur.ws, "outcome_not_literal")
    cur.take()
    return Op("RETURN", (w.atom,), 1, (anchor.token.span[0], w.token.span[1]))


def _copula_at(ws: list) -> int | None:
    """Where a bare copula states a result (``is 'child'``, ``is not 'child'``): not inside an if- or unless-clause
    (pure)."""
    depth = 0
    for j, w in enumerate(ws):
        depth += _punct(w, "( [") - _punct(w, ") ]")
        if depth:
            continue
        if _op(w, "CONNECTIVE", "if") or _op(w, "CONNECTIVE", "refuse"):
            return None
        if _word(w, _COPULAS):
            after = ws[j + 1 : j + 3]
            if after and _op(after[0], "CONNECTIVE", "not"):
                after = after[1:]
            if after and _is_value(after[0]):
                return j
    return None


def _anchor(ws: list) -> int | None:
    """The statement's outcome: its first outcome operator or result copula (pure)."""
    op = next((j for j, w in enumerate(ws) if _op(w, "OUTCOME")), None)
    copula = _copula_at(ws)
    found = [j for j in (op, copula) if j is not None]
    return min(found) if found else None


def _consequent(ws: list) -> object:
    """A consequent that names its own subject: ``the result is X``, ``return X``, ``raise E``, ``it is X``,
    ``it|[the] <input> is refused with E``."""
    cur = _Cursor(ws)
    try:
        if _op(cur.peek(), "CONNECTIVE", "then"):
            cur.take()
        w = cur.peek()
        if _op(w, "OUTCOME") and w.role[1]["subject"]:
            cur.take()
            op = _outcome(cur, w.role[1]["kind"], w)
        else:
            cur.skip_article()
            if not (_word(cur.peek(), frozenset({"it"})) or _noun(cur.peek())):
                raise _Stop(cur.rest() or ws, _why(cur.rest(), "consequent_unattached"))
            cur.take()
            w = cur.peek()
            if _op(w, "OUTCOME") and not w.role[1]["subject"]:
                cur.take()
                op = _outcome(cur, w.role[1]["kind"], w)
            elif _word(w, _COPULAS):
                cur.take()
                op = _outcome(cur, "returns", w)
            else:
                raise _Stop(cur.rest() or ws, _why(cur.rest(), "no_outcome"))
        if cur.rest():
            raise _Stop(cur.rest(), _why(cur.rest()))
    except _Stop as stop:
        return _unread(stop.ws, stop.why)
    return Clause("consequent", (op,), _span(ws))


def _if_first(ws: list) -> object:
    """``If <condition>, <consequent>``; without the comma, the consequent begins at an outcome naming its subject."""
    comma = next((j for j, w in enumerate(ws) if _punct(w, ",")), None)
    if comma is None:
        comma = next((j for j, w in enumerate(ws) if j > 1 and _op(w, "OUTCOME") and w.role[1]["subject"]), None)
        ante, cons = (ws[1:comma], ws[comma:]) if comma is not None else (ws[1:], [])
    else:
        ante, cons = ws[1:comma], ws[comma + 1 :]
    if not cons:
        return _unread(ws, "antecedent_unattached")
    condition = _conditions(ante)
    if stopped(condition):
        return Linked("IMPLIES", (condition,), _span(ws))
    return Linked("IMPLIES", (condition, _consequent(cons)), _span(ws))


def _otherwise_first(ws: list) -> object:
    """``Otherwise, <consequent>``: the consequent under the complement of the earlier rules."""
    rest = ws[1:]
    if rest and _punct(rest[0], ","):
        rest = rest[1:]
    if not rest:
        return _unread(ws, "antecedent_unattached")
    return Linked("OTHERWISE", (_consequent(rest),), _span(ws))


def _trailing(rest: list, whole: list) -> object:
    """A condition after the outcome: ``if|when <condition>``, ``otherwise`` (the complement, over the whole
    statement), an Unread, or None for nothing."""
    if not rest:
        return None
    if _op(rest[0], "CONNECTIVE", "if"):
        return _conditions(rest[1:])
    if _op(rest[0], "CONNECTIVE", "otherwise") and len(rest) == 1:
        return Clause("otherwise", (rest[0].atom,), _span(whole))
    return _unread(rest, _why(rest))


def _fronted(ws: list, k: int) -> object:
    """An outcome naming its own subject, with its condition before it (``At or below 0, the result is 'none'``) or
    after it (``the result is 'child' if …``). With neither, it stands alone: never committed as a fact. The outcome
    is read first, since it is what the statement asserts."""
    cur = _Cursor(ws[k:])
    anchor = cur.take()
    try:
        op = _outcome(cur, anchor.role[1]["kind"], anchor)
    except _Stop as stop:
        return _unread(stop.ws, stop.why)
    consequent = Clause("consequent", (op,), _span(ws[k : k + cur.at]))
    ante = ws[:k]
    if ante and _punct(ante[-1], ","):
        ante = ante[:-1]
    if not ante:
        after = _trailing(cur.rest(), ws)
        if after is None:
            return Clause("consequent", (op,), _span(ws))
        if isinstance(after, Clause) and after.kind == "otherwise":
            return Linked("OTHERWISE", (consequent,), _span(ws))
        return Linked("IMPLIES", (consequent, after), _span(ws))
    condition = _conditions(ante)
    if stopped(condition):
        return Linked("IMPLIES", (consequent, condition), _span(ws))
    rest = cur.rest()
    if not rest:
        return Linked("IMPLIES", (consequent, condition), _span(ws))
    unread = _unread(rest, "antecedent_twice" if _op(rest[0], "CONNECTIVE", "if") else _why(rest))
    return Linked("IMPLIES", (consequent, condition, unread), _span(ws))


def _subject_item(ws: list) -> object:
    """One disjunct of a subject: an optional quantifier, a condition, an optional ``when <condition>``."""
    head = ws[0] if ws else None
    quantified = False
    if _op(head, "QUANTIFIER"):
        scope = head.role[1]["scope"]
        if scope == "complement":
            noun = ws[1:]
            if len(noun) > 1 or (noun and _noun(noun[0]) is None):
                return _unread(ws, "subject_unread")
            return Clause("otherwise", tuple(w.atom for w in ws), _span(ws))
        if scope != "every":
            return _unread(ws, "quantifier")
        quantified, ws = True, ws[1:]
    when = next((j for j, w in enumerate(ws) if _op(w, "CONNECTIVE", "if")), None)
    if when is None:
        tree = _conditions(ws)
    else:
        left = _conditions(ws[:when])
        clauses = (left,) if stopped(left) else (left, _conditions(ws[when + 1 :]))
        tree = Linked("AND", clauses, _span(ws))
    return Linked("EACH", (tree,), _span([head, *ws])) if quantified else tree


def _subject(ws: list) -> object:
    """A subject: one condition, or a list of them closed by ``or`` ("A, B, or C")."""
    if not ws:
        return Unread(None, "consequent_unattached")
    items, seps = _split(ws, lambda t: _punct(t, ",") or _op(t, "CONNECTIVE", "or"))
    ors = [sep for sep in seps if _op(sep, "CONNECTIVE", "or")]
    if seps and not ors:
        return _unread(ws, "unread")
    if ors and any(_split(item, lambda t: _op(t, "CONNECTIVE", "and"))[1] for item in items):
        return _unread(ws, "and_or_mixed")
    items = [item for item in items if item]
    trees: list = []
    for item in items:
        trees.append(_subject_item(item))
        if stopped(trees[-1]):
            break
    return trees[0] if len(items) == 1 else Linked("OR", tuple(trees), _span(ws))


def _predicated(ws: list, k: int) -> object:
    """``<subject> is <literal>`` or ``<subject> is refused with E``, optionally followed by ``if|when <condition>``."""
    subject = _subject(ws[:k])
    if stopped(subject):
        return Linked("IMPLIES", (subject,), _span(ws))
    cur = _Cursor(ws[k:])
    anchor = cur.take()
    try:
        op = _outcome(cur, anchor.role[1]["kind"] if anchor.role is not None else "returns", anchor)
    except _Stop as stop:
        return Linked("IMPLIES", (subject, _unread(stop.ws, stop.why)), _span(ws))
    consequent = Clause("consequent", (op,), _span(ws[k : k + cur.at]))
    after = _trailing(cur.rest(), ws)
    return Linked("IMPLIES", (subject, consequent) + ((after,) if after is not None else ()), _span(ws))


def _filled(tree: object, span: tuple) -> object:
    """``tree`` with an empty phrase's Unread given the statement's span (pure)."""
    if isinstance(tree, Unread):
        return tree if tree.span is not None else Unread(span, tree.why)
    if isinstance(tree, Clause):
        return Clause(tree.kind, tuple(_filled(p, span) for p in tree.parts), tree.span)
    if isinstance(tree, Linked):
        return Linked(tree.linker, tuple(_filled(c, span) for c in tree.clauses), tree.span)
    return tree


def _statement(ws: list) -> object:
    """One statement's tree."""
    if any(_word(w, _HEDGES) for w in ws):
        tree = _unread(ws, "modal")
    elif _op(ws[0], "CONNECTIVE", "if"):
        tree = _if_first(ws)
    elif _op(ws[0], "CONNECTIVE", "otherwise"):
        tree = _otherwise_first(ws)
    else:
        k = _anchor(ws)
        if k is None:
            tree = _unread(ws, _why(ws, "no_outcome"))
        elif _op(ws[k], "OUTCOME") and ws[k].role[1]["subject"]:
            tree = _fronted(ws, k)
        else:
            tree = _predicated(ws, k)
    return _filled(tree, _span(ws))


# ── Sentences ────────────────────────────────────────────────────────────────────────────────────────────────────


def _closes(chunk: list, open_if: bool) -> bool:
    """Whether a comma-separated chunk completes a statement: it states an outcome, and is not the continuation of an
    if-clause still waiting for its consequent (pure)."""
    if any(_op(w, "OUTCOME") for w in chunk):
        return True
    if open_if and _op(chunk[0], "CONNECTIVE") and chunk[0].role[1]["kind"] in ("and", "or"):
        return False
    return _copula_at(chunk) is not None


def _and_split(chunk: list) -> list:
    """A chunk split at each ``and`` that joins two complete statements, as ``[(piece, the and before it | None)]``. An
    ``and`` after an if-clause may continue that clause, so it never splits there (pure)."""
    pieces, start, sep = [], 0, None
    for j, w in enumerate(chunk):
        left = chunk[start:j]
        if not (_op(w, "CONNECTIVE", "and") and left and _closes(left, False) and _closes(chunk[j + 1 :], False)):
            continue
        if any(_op(t, "CONNECTIVE", "if") for t in left):
            continue
        pieces.append((left, sep))
        start, sep = j + 1, w
    pieces.append((chunk[start:], sep))
    return pieces


def _pieces(body: list) -> list:
    """The body's pieces between commas, semicolons and statement-joining ``and``s, each with the separator before it."""
    chunks, seps = _split(body, lambda t: _punct(t, ", ;"))
    out = []
    for j, chunk in enumerate(chunks):
        for k, (piece, sep) in enumerate(_and_split(chunk)):
            out.append((piece, sep if k else (seps[j - 1] if j else None)))
    return out


def _groups(body: list) -> tuple:
    """The body's statements, pieces gathered until one states an outcome, and the separators read between them. A
    leading ``and`` joins statements; pieces after the last outcome stay with the statement before them."""
    groups, current, open_if, used = [], None, False, set()
    for piece, sep in _pieces(body):
        if not piece:
            continue
        if current is None:
            if sep is not None:
                used.add(sep.i)
            if groups and _op(piece[0], "CONNECTIVE", "and") and len(piece) > 1:
                used.add(piece[0].i)
                piece = piece[1:]
            current, open_if = list(piece), _op(piece[0], "CONNECTIVE", "if") or _op(piece[0], "CONNECTIVE", "refuse")
        else:
            current += [sep, *piece] if sep is not None else piece
        if _closes(piece, open_if):
            groups.append(current)
            current, open_if = None, False
    if current is not None:
        if groups and not any(_op(w, "OUTCOME") or _word(w, _COPULAS) for w in current):
            groups[-1] += current
        else:
            groups.append(current)
    return groups, used


def _restated(ws: list) -> tuple | None:
    """``(names, every, count, signed, stated type)`` when the sentence has exactly a type restatement's form, ``[both
    | all <number>] <input> [and <input>]… | inputs  is|are [a|an] [<sign>] <type noun>``, else None (pure); ``every``
    means all the inputs, before ``names``."""

    def at(k: int) -> _W | None:
        return ws[k] if k < len(ws) else None

    j, count = 0, None
    if _op(at(j), "QUANTIFIER") and at(j).role[1]["scope"] in ("every", "count"):
        count, j = at(j).role[1].get("count"), j + 1
    if _word(at(j), _NUMBER_WORDS):
        count, j = _NUMBER_WORDS[_word_of(at(j))], j + 1
    j += _word(at(j), _ARTICLES)
    every = _word(at(j), _ALL_INPUTS)
    j += every
    names: list = []
    while not (every or names) or _op(at(j), "CONNECTIVE", "and"):
        j += bool(every or names)
        noun = _noun(at(j))
        if noun is None or noun[0] != "input":
            return None
        names.append(noun[1])
        j += 1
    if not _word(at(j), _COPULAS):
        return None
    j += 1 + _word(at(j + 1), frozenset({"a", "an"}))
    signed = _op(at(j), "SIGN")
    j += signed
    if j + 1 != len(ws) or not _word(at(j), _TYPE_NOUNS):
        return None
    return names, every, count, signed, _TYPE_NOUNS[_word_of(at(j))]


def restated(clause: Clause) -> tuple:
    """A type restatement Clause decoded: ``(names, every, count, signed, stated type)`` (pure)."""
    return _restated([_W(j, atom, role(atom.entry)) for j, atom in enumerate(clause.parts)])


def _bears(heading: list) -> bool:
    """Whether a heading holds anything that could bear on the result: an operator, constant, exception, punctuation,
    hedge or excluding word (pure)."""
    return any(w.role is not None or w.token.kind not in ("WORD", "FUNCTION", "INPUT") or _word(w, _HEDGES | _BEARING_WORDS) for w in heading)


def _gate(ws: list, covered: set) -> list:
    """The coverage gate: each run of positions no reading accounted for, as an Unread (pure)."""
    runs, run = [], []
    for w in [*ws, None]:
        if w is not None and w.i not in covered:
            run.append(w)
            continue
        if run:
            runs.append(_unread(run, "unread_token"))
        run = []
    return runs


def _sentence(ws: list, end: _W | None) -> object:
    """One sentence's tree."""
    if end is not None and end.token.text == "?":
        return _unread(ws or [end], "question")
    if _restated(ws) is not None:
        return Clause("statement", tuple(w.atom for w in ws), _span(ws))
    colon = next((j for j, w in enumerate(ws) if _punct(w, ":")), None)
    heading, body = (ws[:colon], ws[colon + 1 :]) if colon is not None else ([], ws)
    groups, covered = _groups(body)
    parts: list = [_statement(group) for group in groups]
    covered |= {w.i for group in groups for w in group} | {w.i for w in heading}
    if colon is not None:
        covered.add(ws[colon].i)
    if heading:
        bears = (_unread(heading, "heading_bears"),) if _bears(heading) else ()
        parts.append(Clause("heading", bears, _span(heading)))
    parts += _gate(ws, covered)
    span = _span(ws) or _span([end] if end is not None else [])
    return Linked("AND", tuple(parts), span or (0, 0))


def _sentences(ws: list) -> list:
    """The positions split into sentences at full stops, question and exclamation marks: ``[(positions, end mark)]``."""
    out, cur = [], []
    for w in ws:
        if _punct(w, ". ? !"):
            out.append((cur, w))
            cur = []
        else:
            cur.append(w)
    if cur:
        out.append((cur, None))
    return out


def parse(tokens: list, lexicon: object) -> list:
    """One tree per sentence, in order."""
    return [_sentence(ws, end) for ws, end in _sentences(_atoms(tokens, lexicon))]
