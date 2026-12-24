"""uroboros.semantics.parse — L3, tokens to expression trees by one left-to-right state machine (docs/ARCHITECTURE.md,
item 11).

GSE's sentence architecture: a sentence is read left to right, each resolved result becoming the next operand; NOT
is a sign carried by an operand, never an operator; a clause is a super-word, read by the same machine recursively.

Frozen shapes (change only with the integrator; ``Op.signs``, ``parse``'s ``registers`` and ``restated`` added with the
integrator, 2026-11-12):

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
parse(tokens, lexicon, registers=None, *, bound_names=frozenset()) -> list   one tree per sentence, in order: a Linked, a Clause, or an Unread;
                                 ``registers`` the registers read (``lexicon.REGISTERS``, all of them when None; the
                                 argument added with the integrator, 2026-11-12), since domains segments a sentence
                                 at a type sentence. The frame's bound names identify shadowed intrinsic spellings.
restated(clause) -> tuple        a type sentence's ``Clause("statement")`` decoded: ``(names, every, count, signs,
                                 stated type)``, ``every`` meaning all the inputs before ``names``, ``signs`` the sign
                                 word's truth set or None.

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
                   ``Clause("consequent")`` for an outcome with no condition (never a fact); a type sentence among
                   statements (domains: "…; basis points are nonnegative integers"), ``Clause("statement", atoms)``
                   as a whole sentence's is; or an Unread.
    a consequent   ``Clause("consequent", (Op("RETURN" | "RAISE", (value,)),))``; with arithmetic, where the first
                   register reads no literal, the value may be a term: Ops ``PLUS`` · ``MINUS`` · ``TIMES`` · ``DIVIDE``
                   · ``FLOOR_DIVIDE`` · ``MODULO`` over constants and inputs' references, written as marks (``+ - * /
                   // %``) or words ("plus", "minus", "times", "divided by"), multiplying before adding, with
                   parentheses; and a count, "the number of <A> <ordering> <B>", ``Op("SUM", (A, B), signs)``.
    a condition    one reading of joined conditions, ``Clause("condition", (inner,))``, where ``inner`` is one atom or
                   ``Linked("AND" | "OR", atoms)`` read with the subject carried from atom to atom; an atom is
                   ``Clause("condition", parts)`` holding one Op, its subject's Atom before it (or after it, behind a
                   sign word: "a negative age"), and an Unread for words left after it.
    an operand     a comparator's: a constant, or (two_inputs, read by claims) ``[the] <input>`` or ``[the] <word>`` for
                   a word the brief puts right after exactly one input ("the included allowance" makes "allowance"
                   name ``included``), as an Atom of an INPUT token with that word's span and text. A range's ends are
                   constants only.
    a refusal      (apply, read by claims) an atom ``<declared function> [does not] refuses <argument>``, ``Op("REFUSES",
                   (function, argument), sign)``; and in a term, ``<declared function>(<term>, ...)``, ``Op("APPLY",
                   (function, arguments...))``.
    transforms     (read only where the register is: each position carries the registers in force) a term may be
                   "the length of x", "the first|last character of x" (``Op("INDEX", (x, 0 | -1))``), and a factor
                   may be followed by "with every <character> removed", "stripped of surrounding spaces", "in
                   lowercase" (each ``Op("APPLY", (the library transform, x, ...))``); a predicate may be "<n>
                   characters [long]" after a comparator or alone (``Op("LENGTH", (n,), signs)``) and "with|without|
                   containing '<c>'" (``Op("IN", (c,), sign)``); an atom may open "anything that …", or with a
                   measured subject ("the last character of text is 'X'"); and "f refuses any line of x" quantifies
                   (``Op("ANY", (the lines of x,))``).
    discourse      (read where the register is) a definition ``Clause("statement", (Op("DEFINES", (name, term)),))``
                   for "the <noun phrase> is <term>"; a reference in a term ``Op("REFERS", (name, modifier
                   inputs...))`` for "it" or "the <noun phrase> [of <input> | at a rate of <input>]"; "<term>, in
                   integer <units>" as ``Op("ROUND", (term, unit))``; a rounding instruction ``Clause("statement",
                   (Op("ROUND", (what, tie rule, unit)), Op("EXAMPLE", (from, to))...))``; a procedure's step,
                   "removes every <character> from <input> and …" before an outcome, as a DEFINES of "result" first
                   in its statement; "<owner>'s <noun> (<declared function>)" as the function applied to the owner;
                   and "divisible by <n>" (``Op("DIVISIBLE", (n,))``). Statements read whole or not at all: a
                   permission "<subject> may|can be <sign word> | larger than a float represents exactly" as
                   ``Op("PERMITS", (subject, predicate))`` (the float bound ``FLOAT_EXACT``); "the result must be exact"
                   as ``Op("EXACT", ())``; "<words> only, never <words>" as ``Op("UNEXPRESSED", ())``; a sentence of
                   them, joined by "and" and ", so" and after a ":", as a Linked AND of those statements; "<f>
                   refuses exactly those [with <Exception>]" as ``Op("THOSE", (f, "those"[, Exception]))``; and the
                   unit equation "One <unit> is <a>/<b> of a percent, so <n> <units> is the whole <noun>" as
                   ``Op("UNIT", (unit words, a, b, n, units, whole))``. The claims layer resolves and checks them.
    a subject      a condition, ``Linked("EACH", (condition,))`` under "any"/"every", ``Clause("otherwise")`` for
                   "anything else", ``Linked("AND", (condition, condition))`` for "<condition> when <condition>", or
                   ``Linked("OR", items)`` for a list closed by "or".
"""

from __future__ import annotations

import dataclasses
import itertools

from uroboros.semantics.lexicon import REGISTERS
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
# Words that never name an input, though one may follow it: the grammar's own, arithmetic's, and prepositions.
_FUNCTION_WORDS = _ARTICLES | _COPULAS | _HEDGES | frozenset({"plus", "minus", "times", "divided", "by", "of", "to", "in", "on", "at", "for", "from", "with", "without", "containing", "as", "it", "its", "be", "has", "have", "stripped", "removed", "split", "lowercase", "uppercase"})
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
    """One position of the read: its index, its Atom, the Atom's role, and the one input the word names where the
    brief uses it so ("the included allowance" makes "allowance" name ``included``), else None."""

    i: int
    atom: Atom
    role: tuple | None
    names: str | None = None
    regs: frozenset = frozenset()  # the registers this reading reads, the same at every position
    bound_names: frozenset = frozenset()  # declarations in scope, including names absent from the prose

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


def _multiplied_by(first: _W | None, second: _W | None) -> bool:
    """The two unbound words in the infix spelling; declared names keep their role."""
    return all(w is not None and w.role is None and isinstance(w.token, Token) and w.token.kind == "WORD" and w.token.value == spelling
               for w, spelling in ((first, "multiplied"), (second, "by")))


def _named(ws: list, arithmetic: bool) -> list:
    """The positions with each plain word that names exactly one input marked with it: a content word the brief puts
    right after an input as written ("the included allowance") names that input, everywhere in the brief, unless it
    names two. A function word never names one (``_FUNCTION_WORDS``: "used plus included" names nothing). Only an
    operand or a term's reference reads the mark; the positions are this read's own."""
    infix = {w.i for w, after in itertools.pairwise(ws) if _multiplied_by(w, after)} if arithmetic else set()
    named: dict = {}
    for w, after in itertools.pairwise(ws):
        if after.i in infix:
            continue
        if w.role is None and w.token.kind == "INPUT" and word(w.token) is None and after.role is None and after.token.kind == "WORD" and word(after.token) not in _FUNCTION_WORDS:
            named.setdefault(word(after.token), set()).add(w.token.value)
    for w in ws:
        inputs = named.get(word(w.token)) if w.i not in infix and w.role is None and w.token.kind == "WORD" else None
        w.names = next(iter(inputs)) if inputs and len(inputs) == 1 else None
    return ws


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


def _operand(cur: _Cursor) -> _W:
    """A comparator's operand: a constant, or an input's reference (``_reference``). Whether a comparison with an
    input is read (two_inputs) is the claims layer's."""
    w = cur.peek()
    if _constant(w):
        return cur.take()
    ref = _reference(cur)
    if ref is None:
        raise _Stop(cur.ws, "operand_not_constant")
    return ref


def _names(w: _W | None) -> str | None:
    """The input a position names: an input as written, capitalised or plural, or a word the brief uses for one."""
    if w is None or w.role is not None:
        return None
    return w.token.value if w.token.kind == "INPUT" else w.names


def _reference(cur: _Cursor) -> _W | None:
    """``[the] <input> [<a word naming it>]`` ("the included allowance", "used units") or ``[the] <a word naming an
    input>`` ("the allowance"), as one position whose Atom is an INPUT token, its span the words' and its text theirs
    joined by single spaces; None, taking nothing, when there is none."""
    j = 1 if _word(cur.peek(), _ARTICLES) else 0
    first = cur.peek(j)
    name = _names(first)
    if name is None:
        return None
    taken = [first]
    after = cur.peek(j + 1)
    if first.token.kind == "INPUT" and after is not None and after.token.kind == "WORD" and _names(after) == name:
        taken.append(after)
    cur.at += j + len(taken)
    if len(taken) == 1 and first.token.kind == "INPUT":
        return first
    span = (taken[0].token.span[0], taken[-1].token.span[1])
    return _W(first.i, Atom(Token(" ".join(w.token.text for w in taken), "INPUT", span, name), None), None)


# ── Terms (arithmetic) ──────────────────────────────────────────────────────────────────────────────────────────

_ADDING = {"plus": "PLUS", "+": "PLUS", "minus": "MINUS", "-": "MINUS"}
_MULTIPLYING = {"times": "TIMES", "*": "TIMES", "/": "DIVIDE", "%": "MODULO"}
_ORDERINGS = (frozenset({-1}), frozenset({-1, 0}), frozenset({1}), frozenset({0, 1}))


def _mark(w: _W | None) -> str | None:
    """An arithmetic operator's spelling at a position: a plain word, a mark, or the dash (a range link elsewhere)."""
    if w is None:
        return None
    if w.token.text == "-":
        return "-"
    if w.role is None and w.token.kind == "PUNCT":
        return w.token.text
    return _word_of(w)


def _operator(cur: _Cursor, table: dict) -> str | None:
    """The arithmetic operator at the cursor from ``table``, taken, or None: "divided by" and ``//`` among the
    multiplying ones."""
    mark = _mark(cur.peek())
    if table is _MULTIPLYING and _multiplied_by(cur.peek(), cur.peek(1)):
        cur.at += 2
        return "TIMES"
    if table is _MULTIPLYING and mark == "/" and _mark(cur.peek(1)) == "/":
        cur.at += 2
        return "FLOOR_DIVIDE"
    if table is _MULTIPLYING and mark == "divided" and _mark(cur.peek(1)) == "by":
        cur.at += 2
        return "DIVIDE"
    if mark in table:
        cur.at += 1
        return table[mark]
    return None


def _tree_span(tree: object) -> tuple:
    return tree.token.span if isinstance(tree, Atom) else tree.span


def _joined(label: str, left: object, right: object, signs: frozenset | None = None) -> Op:
    return Op(label, (left, right), 1, (_tree_span(left)[0], _tree_span(right)[1]), signs)


def _count(cur: _Cursor) -> object | None:
    """``the number of <A> <ordering> <B>`` ("the number of used units above the included allowance"): the units
    counted from one up to A that stand so to B, as ``Op("SUM", (A, B), signs)``; None, taking nothing, when absent."""
    start = cur.at
    j = 1 if _word(cur.peek(), _ARTICLES) else 0
    if not (_word(cur.peek(j), frozenset({"number"})) and _word(cur.peek(j + 1), frozenset({"of"}))):
        return None
    first = cur.peek()
    cur.at += j + 2
    counted = _reference(cur)
    w = cur.peek()
    if counted is None or not _op(w, "COMPARATOR") or _signs(w) not in _ORDERINGS:
        cur.at = start
        return None
    cur.take()
    bound = _reference(cur)
    if bound is None:
        cur.at = start
        return None
    return Op("SUM", (counted.atom, bound.atom), 1, (first.token.span[0], bound.token.span[1]), _signs(w))


def _application(cur: _Cursor) -> object | None:
    """``<declared function>(<term>, ...)`` written as code ("excess_units(used, included)"), as ``Op("APPLY", (the
    function's Atom, the arguments...))``; None, taking nothing, when absent."""
    w = cur.peek()
    if w is None or w.role is not None or w.token.kind != "FUNCTION" or not _punct(cur.peek(1), "("):
        return None
    cur.at += 2
    args = [] if _punct(cur.peek(), ")") else [_term(cur)]
    while _punct(cur.peek(), ","):
        cur.take()
        args.append(_term(cur))
    if not _punct(cur.peek(), ")"):
        raise _Stop(cur.rest() or cur.ws, "unread")
    close = cur.take()
    return Op("APPLY", (w.atom, *args), 1, (w.token.span[0], close.token.span[1]))


# ── transforms: lengths, indices and library transforms ────────────────────────────────────────────────────────

_CHARACTERS = {"hyphen": "-", "hyphens": "-", "space": " ", "spaces": " ", "comma": ",", "commas": ",", "period": ".", "periods": ".", "underscore": "_", "underscores": "_", "slash": "/", "slashes": "/", "colon": ":", "colons": ":", "semicolon": ";", "semicolons": ";"}
_ENDS = {"first": 0, "last": -1}


def _transforms(cur: _Cursor) -> bool:
    return bool(cur.ws) and "transforms" in cur.ws[0].regs


def _words(cur: _Cursor, *words: str, at: int = 0) -> bool:
    """Whether the words at the cursor are spelled ``words`` (a fixed phrase: "with every", "any line of"), whatever
    the lexicon makes of each one alone (pure)."""
    return all((w := cur.peek(at + k)) is not None and w.token.kind in ("WORD", "FUNCTION") and w.token.text.lower() == word for k, word in enumerate(words))


def _library(name: str, first: _W, last: _W) -> Atom:
    """A library transform's name as the callee of an APPLY: an Atom of a FUNCTION token, the words' span."""
    return Atom(Token(name, "FUNCTION", (first.token.span[0], last.token.span[1]), name), None)


def _literal(value: object, w: _W) -> Atom:
    """A constant the words state ("ten", "hyphen") as an Atom of a NUMBER or STRING token at their span."""
    kind = "NUMBER" if isinstance(value, int) else "STRING"
    return Atom(Token(w.token.text, kind, w.token.span, value), None)


def _character(cur: _Cursor) -> Atom | None:
    """A character: a one-character quoted string, or its name ("hyphen"); taken, or None."""
    w = cur.peek()
    if w is not None and w.role is None and w.token.kind == "STRING" and len(w.token.value) == 1:
        return cur.take().atom
    if _word(w, _CHARACTERS):
        cur.take()
        return _literal(_CHARACTERS[_word_of(w)], w)
    return None


def _count_of_characters(cur: _Cursor) -> Atom | None:
    """``<n> characters [long]``, n a numeral or a number word: the count as an Atom; taken, or None."""
    w = cur.peek()
    number = w.token.value if _constant(w) and w.token.kind == "NUMBER" and isinstance(w.token.value, int) else _NUMBER_WORDS.get(_word_of(w))
    if number is None or not _word(cur.peek(1), frozenset({"character", "characters"})):
        return None
    cur.at += 2
    if _word(cur.peek(), frozenset({"long"})):
        cur.take()
    return w.atom if _constant(w) else _literal(number, w)


def _measured(cur: _Cursor) -> object | None:
    """A length, the number of characters in a named input, or the first or last character of a factor."""
    start = cur.at
    j = 1 if _word(cur.peek(), _ARTICLES) else 0
    first = cur.peek()
    if _words(cur, "the", "number", "of", "characters", "in"):
        param = cur.peek(5)
        prefix = cur.ws[start : start + 5]
        if (param is not None and param.role is None and isinstance(param.token, Token) and param.token.kind == "INPUT"
                and all(w.token.kind == "WORD" and w.names is None for w in prefix)):
            cur.at += 6
            if "len" in param.bound_names:
                return _unread(cur.ws[start : cur.at], "reference_mismatch")
            return Op("CHARACTER_COUNT", (param.atom,), 1, (prefix[0].token.span[0], param.token.span[1]))
    if _words(cur, "length", "of", at=j):
        cur.at += j + 2
        inner = _factor(cur)
        return Op("APPLY", (_library("len", first, cur.ws[cur.at - 1]), inner), 1, (first.token.span[0], _tree_span(inner)[1]))
    end = cur.peek(j)
    if _word_of(end) in _ENDS and _words(cur, "character", "of", at=j + 1):
        cur.at += j + 3
        inner = _factor(cur)
        return Op("INDEX", (inner, _literal(_ENDS[_word_of(end)], end)), 1, (first.token.span[0], _tree_span(inner)[1]))
    cur.at = start
    return None


def _transformed(cur: _Cursor, inner: object) -> object:
    """A factor with the transforms written after it: ``with every <character> removed``, ``stripped of surrounding
    spaces``, ``in lowercase``; each an APPLY of the library transform."""
    while True:
        start, first = cur.at, cur.peek()
        if _words(cur, "with", "every"):
            cur.at += 2
            character = _character(cur)
            if character is not None and _words(cur, "removed"):
                cur.take()
                inner = Op("APPLY", (_library("remove", first, cur.ws[cur.at - 1]), inner, character), 1, (_tree_span(inner)[0], cur.ws[cur.at - 1].token.span[1]))
                continue
        elif _words(cur, "stripped", "of", "surrounding", "spaces"):
            cur.at += 4
            space = Atom(Token("spaces", "STRING", cur.ws[cur.at - 1].token.span, " "), None)
            inner = Op("APPLY", (_library("strip", first, cur.ws[cur.at - 1]), inner, space), 1, (_tree_span(inner)[0], cur.ws[cur.at - 1].token.span[1]))
            continue
        elif _words(cur, "in", "lowercase"):
            cur.at += 2
            inner = Op("APPLY", (_library("lower", first, cur.ws[cur.at - 1]), inner), 1, (_tree_span(inner)[0], cur.ws[cur.at - 1].token.span[1]))
            continue
        cur.at = start
        return inner


def _factor(cur: _Cursor, *, multiplier: bool = False) -> object:
    """A constant, a parenthesised term, a declared function applied, a count, or an input's reference; with
    transforms, a length or an end character. Explicit multiplication can read an unbound finite number word."""
    token = cur.peek()
    if multiplier and token is not None and token.token.kind == "WORD" and _names(token) is None:
        number = _NUMBER_WORDS.get(_word_of(token))
        if number is not None:
            return _literal(number, cur.take())
    if _transforms(cur):
        measured = _measured(cur)
        return _transformed(cur, measured if measured is not None else _plain_factor(cur))
    return _plain_factor(cur)


def _plain_factor(cur: _Cursor) -> object:
    """A constant, a parenthesised term, a declared function applied, a count, or an input's reference."""
    w = cur.peek()
    if _constant(w):
        return cur.take().atom
    applied = _application(cur)
    if applied is not None:
        return applied
    if _punct(w, "("):
        cur.take()
        inner = _term(cur)
        if not _punct(cur.peek(), ")"):
            raise _Stop(cur.rest() or cur.ws, "unread")
        cur.take()
        return inner
    counted = _count(cur)
    if counted is not None:
        return counted
    ref = _reference(cur)
    if ref is None and _discoursing(cur):
        referent = _referent(cur)
        if referent is not None:
            return referent
    if ref is None:
        raise _Stop(cur.rest() or cur.ws, "outcome_not_literal")
    return ref.atom


# ── discourse: definitions, references, anaphora and rounding across sentences ──────────────────────────────────


def _discoursing(cur: _Cursor) -> bool:
    return bool(cur.ws) and "discourse" in cur.ws[0].regs


def _name(words: list) -> Atom:
    """A noun phrase's words as one Atom: its text, its span, and its lowercased words as the name."""
    span = (words[0].token.span[0], words[-1].token.span[1])
    return Atom(Token(" ".join(w.token.text for w in words), "WORD", span, " ".join(_word_of(w) for w in words)), None)


def _phrase(cur: _Cursor) -> list | None:
    """``the <content words>``: the article and the words of a noun phrase, none a function word or an input; taken,
    or None."""
    start = cur.at
    if not _words(cur, "the"):
        return None
    cur.take()
    words = []
    while (w := cur.peek()) is not None and w.role is None and w.token.kind == "WORD" and _word_of(w) not in _FUNCTION_WORDS and w.names is None:
        words.append(cur.take())
    if not words:
        cur.at = start
        return None
    return words


def _referent(cur: _Cursor) -> Op | None:
    """A reference in a term (discourse), resolved by the claims layer: "it", or "the <noun phrase>" with the inputs it
    is "of" or "at a rate of"; as ``Op("REFERS", (name, modifier inputs...))``. Taken, or None."""
    w = cur.peek()
    if _words(cur, "it"):
        cur.take()
        return Op("REFERS", (Atom(Token(w.token.text, "WORD", w.token.span, "it"), None),), 1, w.token.span)
    words = _phrase(cur)
    if words is None:
        return None
    article = cur.ws[cur.at - len(words) - 1]  # the reference's span opens at its "the"
    modifiers, last = [], words[-1]
    while True:
        mark = cur.at
        if _words(cur, "of"):
            cur.at += 1
        elif _words(cur, "at", "a", "rate", "of"):
            cur.at += 4
        else:
            break
        ref = _reference(cur)
        if ref is None:
            cur.at = mark
            break
        modifiers.append(ref.atom)
        last = ref
    return Op("REFERS", (_name(words), *modifiers), 1, (article.token.span[0], last.token.span[1]))


def _defined(ws: list) -> object | None:
    """A definition (discourse): ``the <noun phrase> is <term>``, the term more than one constant, as
    ``Clause("statement", (Op("DEFINES", (name, term)),))``; None when the statement is not one."""
    cur = _Cursor(ws)
    words = _phrase(cur)
    if words is None or not _word(cur.peek(), _COPULAS):
        return None
    cur.take()
    try:
        term = _term(cur)
    except _Stop:
        return None
    if cur.rest() or isinstance(term, Atom) and term.token.kind in _CONSTANTS:
        return None
    return Clause("statement", (Op("DEFINES", (_name(words), term), 1, _span(ws)),), _span(ws))


_MODES = {("away", "from", "zero"): "half_away", ("to", "even"): "half_even", ("toward", "zero"): "half_toward"}


def _example(cur: _Cursor) -> Op | None:
    """``<number> <unit> becomes <number>``: a rounding's example, ``Op("EXAMPLE", (from, to))``; taken, or None."""
    start, first = cur.at, cur.peek()
    if not (_constant(first) and first.token.kind == "NUMBER") or cur.peek(1) is None:
        return None
    cur.at += 2
    to = cur.peek(1)
    if not (_words(cur, "becomes") and _constant(to) and to.token.kind == "NUMBER"):
        cur.at = start
        return None
    cur.at += 2
    return Op("EXAMPLE", (first.atom, to.atom), 1, (first.token.span[0], to.token.span[1]))


def _step(ws: list) -> Op | None:
    """A procedure's step (discourse), the clause before its outcome: ``removes every <character> from <input> [and]``,
    as the APPLY of the transform; None when the clause is not one."""
    cur = _Cursor(ws)
    first = cur.peek()
    if not (_words(cur, "removes") or _words(cur, "remove")) or not _words(cur, "every", at=1):
        return None
    cur.at += 2
    character = _character(cur)
    if character is None or not _words(cur, "from"):
        return None
    cur.take()
    ref = _reference(cur)
    if ref is None:
        return None
    if _words(cur, "and"):
        cur.take()
    if cur.rest():
        return None
    return Op("APPLY", (_library("remove", first, cur.ws[cur.at - 1]), ref.atom, character), 1, (first.token.span[0], ref.token.span[1]))


def _possessive(cur: _Cursor) -> Op | None:
    """``[the] result's <noun> (<declared function>)`` or ``<input>'s <noun> (<declared function>)`` (discourse): the
    function the parentheses name, applied to what owns the noun; "the result" is the procedure's step. Taken, or
    None."""
    start = cur.at
    j = 1 if _word(cur.peek(), _ARTICLES) else 0
    owner = cur.peek(j)
    if owner is None or not (_words(cur, "result", at=j) or _names(owner) is not None):
        return None
    if not (_punct(cur.peek(j + 1), "'") and _words(cur, "s", at=j + 2) and cur.peek(j + 3) is not None and _punct(cur.peek(j + 4), "(")):
        return None
    function, close = cur.peek(j + 5), cur.peek(j + 6)
    if function is None or function.role is not None or function.token.kind != "FUNCTION" or not _punct(close, ")"):
        cur.at = start
        return None
    cur.at += j + 7
    if owner.token.kind == "INPUT":
        base = owner.atom
    elif owner.names is not None:
        base = Atom(Token(owner.token.text, "INPUT", owner.token.span, owner.names), None)
    else:
        base = Op("REFERS", (Atom(Token(owner.token.text, "WORD", owner.token.span, "result"), None),), 1, owner.token.span)
    return Op("APPLY", (function.atom, base), 1, (cur.ws[start].token.span[0], close.token.span[1]))


FLOAT_EXACT = 2**53  # "what a float represents exactly": the integers up to it, and no further, are exact as floats


def _gloss(cur: _Cursor) -> bool:
    """``(<plain words>)`` after a permission ("(refunds)"): a gloss, taken whole; False, taking nothing, otherwise."""
    start = cur.at
    if not _punct(cur.peek(), "("):
        return False
    cur.take()
    words = 0
    while (w := cur.peek()) is not None and w.role is None and w.token.kind == "WORD":
        cur.take()
        words += 1
    if words and _punct(cur.peek(), ")"):
        cur.take()
        return True
    cur.at = start
    return False


def _permitted(cur: _Cursor, subject: Atom | None) -> Clause | None:
    """``[<subject>] may|can be <sign word> | larger than a float represents exactly [(<gloss>)]`` (discourse), the
    subject a word the claims layer binds to an input ("Amounts"), the inputs ("Inputs"), or ``subject`` when it is
    elided; as ``Clause("statement", (Op("PERMITS", (subject, predicate)),))``. Taken whole, or None."""
    start, first = cur.at, cur.peek()
    if subject is None:
        w = cur.peek()
        if w is None or w.role is not None or w.token.kind not in ("WORD", "INPUT"):
            return None
        subject = cur.take().atom
    if not ((_words(cur, "may") or _words(cur, "can")) and _words(cur, "be", at=1)):
        cur.at = start
        return None
    cur.at += 2
    w = cur.peek()
    if _op(w, "SIGN"):
        cur.take()
        predicate = _compared(w, w, w)
    elif _op(w, "COMPARATOR") and _words(cur, "a", "float", "represents", "exactly", at=1):
        cur.at += 5
        bound = Atom(Token("a float represents exactly", "NUMBER", (cur.ws[cur.at - 4].token.span[0], cur.ws[cur.at - 1].token.span[1]), FLOAT_EXACT), None)
        predicate = Op("COMPARE", (bound,), 1, (w.token.span[0], cur.ws[cur.at - 1].token.span[1]), _signs(w))
    else:
        cur.at = start
        return None
    _gloss(cur)
    span = (first.token.span[0], cur.ws[cur.at - 1].token.span[1])
    return Clause("statement", (Op("PERMITS", (subject, predicate), 1, span),), span)


def _permission(ws: list) -> Clause | None:
    """A statement that is a permission and nothing else (discourse), or None."""
    cur = _Cursor(ws)
    said = _permitted(cur, None)
    return said if said is not None and not cur.rest() else None


def _exactness(ws: list) -> Clause | None:
    """``the result must be exact`` (discourse): ``Clause("statement", (Op("EXACT", ()),))``, or None."""
    cur = _Cursor(ws)
    if _words(cur, "the", "result", "must", "be", "exact") and len(ws) == 5:
        return Clause("statement", (Op("EXACT", (), 1, _span(ws)),), _span(ws))
    return None


def _elaboration(ws: list) -> Clause | None:
    """``<words> only, never <words>`` ("integer arithmetic only, never a float", discourse): how the result is to be
    computed, which the premises cannot observe: ``Clause("statement", (Op("UNEXPRESSED", ()),))``, or None."""
    for j in range(1, len(ws) - 3):
        marked = _words(_Cursor(ws[j:]), "only") and _punct(ws[j + 1], ",") and _words(_Cursor(ws[j + 2 :]), "never")
        if marked and all(w.token.kind == "WORD" for w in ws[:j] + ws[j + 3 :]):
            return Clause("statement", (Op("UNEXPRESSED", (), 1, _span(ws)),), _span(ws))
    return None


def _constraints(ws: list) -> Linked | None:
    """A sentence of constraints (discourse), its heading's clauses joined by "and" and ", so", then ":" and their
    elaboration: "Inputs are integers and can be larger than a float represents exactly, so the result must be exact:
    integer arithmetic only, never a float." Every clause must be a type restatement, a permission (its subject the
    clause's before it when elided), "the result must be exact", or an elaboration; as ``Linked("AND", clauses)``;
    None otherwise."""
    colon = next((j for j, w in enumerate(ws) if _punct(w, ":")), None)
    head, body = (ws[:colon], ws[colon + 1 :]) if colon is not None else (ws, [])
    pieces, current = [], []
    for w in head:
        if _op(w, "CONNECTIVE", "and") or _punct(w, ","):
            pieces.append(current)
            current = []
        elif _words(_Cursor([w]), "so") and not current:
            continue
        else:
            current.append(w)
    pieces.append(current)
    clauses, subject = [], None
    for piece in pieces:
        if not piece:
            return None
        if _restated(piece) is not None:
            clauses.append(Clause("statement", tuple(w.atom for w in piece), _span(piece)))
            subject = piece[0].atom
            continue
        said = _exactness(piece) or _permission(piece)
        if said is None and subject is not None:
            cur = _Cursor(piece)
            said = _permitted(cur, subject)
            said = said if said is not None and not cur.rest() else None
        if said is None:
            return None
        clauses.append(said)
    if body:
        said = _elaboration(body)
        if said is None:
            return None
        clauses.append(said)
    if not any(c.parts and isinstance(c.parts[0], Op) and c.parts[0].label in ("EXACT", "PERMITS", "UNEXPRESSED") for c in clauses):
        return None
    return Linked("AND", tuple(clauses), _span(ws))


def _those(ws: list) -> Clause | None:
    """``<declared function> refuses exactly those [with <Exception>]`` (discourse): the set an earlier clause names,
    defined by what the function refuses; its antecedent the claims layer resolves. ``Clause("statement",
    (Op("THOSE", (function, "those"[, exception])),))``, or None."""
    cur = _Cursor(ws)
    function = cur.peek()
    if function is None or function.role is not None or function.token.kind != "FUNCTION" or not _words(cur, "refuses", "exactly", "those", at=1):
        return None
    those = cur.peek(3)
    cur.at += 4
    operands = [function.atom, Atom(Token(those.token.text, "WORD", those.token.span, "those"), None)]
    if _words(cur, "with") and cur.peek(1) is not None and cur.peek(1).token.kind == "EXCEPTION":
        operands.append(cur.peek(1).atom)
        cur.at += 2
    if cur.rest():
        return None
    return Clause("statement", (Op("THOSE", tuple(operands), 1, _span(ws)),), _span(ws))


def _counting(w: object) -> bool:
    """A positive whole number written as one (a unit equation's a, b and n), never a bool, a fraction or zero."""
    return w is not None and w.role is None and w.token.kind == "NUMBER" and type(w.token.value) is int and w.token.value > 0


def _unit(ws: list) -> Clause | None:
    """A unit equation (discourse): ``One <unit> is <a> / <b> of a percent, so <n> <units> is the whole <noun>``, the
    units an input written as its words ("basis points") and a, b, n positive whole numbers: ``Clause("statement",
    (Op("UNIT", (one unit's words, a, b, n, the input, the whole's noun)),))``; None otherwise."""
    cur = _Cursor(ws)
    if not _words(cur, "one"):
        return None
    cur.take()
    words = []
    while (w := cur.peek()) is not None and w.role is None and w.token.kind == "WORD" and not _word(w, _COPULAS):
        words.append(cur.take())
    a, slash, b = cur.peek(1), cur.peek(2), cur.peek(3)
    if not (words and _word(cur.peek(), _COPULAS) and _counting(a) and _punct(slash, "/") and _counting(b) and _words(cur, "of", "a", "percent", at=4)):
        return None
    cur.at += 7
    n, units = cur.peek(2), cur.peek(3)
    if not (_punct(cur.peek(), ",") and _words(cur, "so", at=1) and _counting(n) and units is not None and units.token.kind == "INPUT"):
        return None
    cur.at += 4
    if not (_word(cur.peek(), _COPULAS) and _words(cur, "the", "whole", at=1) and cur.peek(3) is not None and len(cur.ws) == cur.at + 4):
        return None
    whole = cur.peek(3)
    return Clause("statement", (Op("UNIT", (_name(words), a.atom, b.atom, n.atom, units.atom, whole.atom), 1, _span(ws)),), _span(ws))


def _rounding(ws: list) -> object | None:
    """A rounding instruction (discourse): ``round <it> to the nearest <unit>``, then ``, and when <it> is exactly
    halfway between two <units> round away from zero | to even | toward zero``, then examples in parentheses (``0.5
    cents becomes 1 and -0.5 cents becomes -1``). As ``Clause("statement", (Op("ROUND", (what, mode, unit)),
    examples...))``, the mode ``unstated`` without the halfway clause; None when the statement is not one."""
    cur = _Cursor(ws)
    if not _words(cur, "round"):
        return None
    first = cur.take()
    what = _referent(cur)
    unit = cur.peek(3) if what is not None else None
    if what is None or not _words(cur, "to", "the", "nearest") or unit is None or unit.role is not None or unit.token.kind != "WORD":
        return None  # a unit is a word, never a constant or an input
    cur.at += 3
    unit = cur.take()
    mode = "unstated"
    if _punct(cur.peek(), ",") and _words(cur, "and", "when", at=1):
        cur.at += 3
        if _referent(cur) is None or not _words(cur, "is", "exactly", "halfway", "between", "two"):
            return None
        cur.at += 6  # the unit, plural
        if not _words(cur, "round"):
            return None
        cur.take()
        mode = next((m for words, m in _MODES.items() if _words(cur, *words)), None)
        if mode is None:
            return None
        cur.at += next(len(words) for words, m in _MODES.items() if m == mode)
    examples = []
    if _punct(cur.peek(), "("):
        cur.take()
        while (example := _example(cur)) is not None:
            examples.append(example)
            if not _words(cur, "and"):
                break
            cur.take()
        if not examples or not _punct(cur.peek(), ")"):
            return None
        cur.take()
    if cur.rest():
        return None
    mode_atom = Atom(Token(mode, "STRING", first.token.span, mode), None)
    return Clause("statement", (Op("ROUND", (what, mode_atom, unit.atom), 1, _span(ws)), *examples), _span(ws))


def _product(cur: _Cursor) -> object:
    times = _MULTIPLYING.get(_mark(cur.peek(1))) == "TIMES" or _multiplied_by(cur.peek(1), cur.peek(2))
    left = _factor(cur, multiplier=times)
    while (label := _operator(cur, _MULTIPLYING)) is not None:
        left = _joined(label, left, _factor(cur, multiplier=label == "TIMES"))
    return left


def _term(cur: _Cursor) -> object:
    """An arithmetic term over constants and inputs, left to right, multiplying before adding: ``+ - * / // %``
    written as marks or as words ("plus", "minus", "times", "divided by"); ``/`` is exact division."""
    left = _product(cur)
    while (label := _operator(cur, _ADDING)) is not None:
        left = _joined(label, left, _product(cur))
    return left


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
        counted = _count_of_characters(cur) if _transforms(cur) else None
        if counted is not None:  # "exactly ten characters": the subject's length
            return Op("LENGTH", (counted,), 1, (w.token.span[0], cur.ws[cur.at - 1].token.span[1]), _signs(w))
        return _compared(w, _operand(cur), w)
    if _discoursing(cur) and _words(cur, "divisible", "by") and _constant(cur.peek(2)) and cur.peek(2).token.kind == "NUMBER":
        cur.at += 2
        n = cur.take()
        return Op("DIVISIBLE", (n.atom,), 1, (w.token.span[0], n.token.span[1]))
    if _transforms(cur):
        start = cur.at
        counted = _count_of_characters(cur)
        if counted is not None:
            return Op("LENGTH", (counted,), 1, (w.token.span[0], cur.ws[cur.at - 1].token.span[1]), frozenset({0}))
        if _word(w, frozenset({"with", "without", "containing"})):
            cur.take()
            character = _character(cur)
            if character is not None:
                sign = -1 if _word_of(w) == "without" else 1
                return Op("IN", (character,), sign, (w.token.span[0], character.token.span[1]))
        cur.at = start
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
        elif _refusing(cur):
            parts.append(_refuses(cur))
        elif _transforms(cur) and _words(cur, "anything", "that"):
            cur.at += 2  # a subject the claims layer binds: the one input the predicate can be about
            if _word(cur.peek(), _COPULAS):
                cur.take()
            negation = cur.take() if _op(cur.peek(), "CONNECTIVE", "not") else None
            op = _predicate(cur)
            parts.append(Op(op.label, op.operands, -op.sign, op.span, op.signs) if negation is not None else op)
        elif _discoursing(cur) and (owned := _possessive(cur)) is not None:
            parts.append(owned)
            if _word(cur.peek(), _COPULAS):
                cur.take()
            negation = cur.take() if _op(cur.peek(), "CONNECTIVE", "not") else None
            op = _predicate(cur)
            parts.append(Op(op.label, op.operands, -op.sign, op.span, op.signs) if negation is not None else op)
        elif _transforms(cur) and (measured := _measured(cur)) is not None:
            parts.append(_transformed(cur, measured))
            if _word(cur.peek(), _COPULAS):
                cur.take()
            negation = cur.take() if _op(cur.peek(), "CONNECTIVE", "not") else None
            op = _predicate(cur)
            parts.append(Op(op.label, op.operands, -op.sign, op.span, op.signs) if negation is not None else op)
        else:
            parts.append(_predicate(cur))
    except _Stop as stop:
        return _unread(stop.ws, stop.why)
    if cur.rest():
        parts.append(_unread(cur.rest(), _why(cur.rest())))
    return Clause("condition", tuple(parts), _span(ws))


_REFUSE = frozenset({"refuses", "refuse", "rejects", "reject"})


def _refusing(cur: _Cursor) -> bool:
    """Whether the phrase at the cursor is ``<declared function> [does not] refuses <argument>``: a function no noun
    and no word the grammar reads first (pure)."""
    w = cur.peek()
    if w is None or w.role is not None or w.token.kind != "FUNCTION" or _noun(w) is not None or _why([w], "") != "":
        return False
    negated = _word(cur.peek(1), frozenset({"does"})) and _op(cur.peek(2), "CONNECTIVE", "not")
    return _word(cur.peek(3 if negated else 1), _REFUSE)


def _refuses(cur: _Cursor) -> Op:
    """``<f> [does not] refuses <argument>``: ``Op("REFUSES", (f's Atom, the argument), sign)``, sign -1 under NOT;
    the argument a constant or an input's reference, or the atom is unread as the first register leaves it."""
    function = cur.take()
    sign = 1
    if _word(cur.peek(), frozenset({"does"})):
        cur.at += 2  # "does not", which _refusing saw
        sign = -1
    cur.take()
    w = cur.peek()
    if _transforms(cur) and _words(cur, "any", "line", "of"):
        cur.at += 3
        lines = _factor(cur)
        domain = Op("APPLY", (_library("lines", w, cur.ws[cur.at - 1]), lines), 1, (w.token.span[0], _tree_span(lines)[1]))
        return Op("REFUSES", (function.atom, Op("ANY", (domain,), 1, domain.span)), sign, (function.token.span[0], domain.span[1]))
    if _transforms(cur) and not _constant(w):
        try:
            argument = _factor(cur)
        except _Stop:
            raise _Stop(cur.ws, "subject_unread") from None
        return Op("REFUSES", (function.atom, argument), sign, (function.token.span[0], _tree_span(argument)[1]))
    argument = cur.take() if _constant(w) else _reference(cur)
    if argument is None:
        raise _Stop(cur.ws, "subject_unread")
    return Op("REFUSES", (function.atom, argument.atom), sign, (function.token.span[0], argument.token.span[1]))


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


def _outcome(cur: _Cursor, kind: str, anchor: _W, arith: bool = False) -> Op:
    """The outcome after its operator or copula: ``RAISE`` of an exception or ``RETURN`` of a literal; with
    ``arith`` (arithmetic), ``RETURN`` of a term where it is more than one constant."""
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
    if arith:
        start = cur.at
        try:
            term = _term(cur)
        except _Stop:
            term = None
        if term is not None and not (isinstance(term, Atom) and term.token.kind in _CONSTANTS):
            comma = 1 if _punct(cur.peek(), ",") else 0  # a separator the segmentation may have read already
            if _discoursing(cur) and _words(cur, "in", "integer", at=comma) and (named := cur.peek(comma + 2)) is not None and named.role is None and named.token.kind == "WORD":
                cur.at += comma + 2  # "in integer cents": the value rounded to whole units (a unit is a word), as the brief says to round it
                unit = cur.take()
                term = Op("ROUND", (term, unit.atom), 1, (_tree_span(term)[0], unit.token.span[1]))
            return Op("RETURN", (term,), 1, (anchor.token.span[0], _tree_span(term)[1]))
        cur.at = start  # one constant: the first register's own reading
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


def _consequent(ws: list, arith: bool = False) -> object:
    """A consequent that names its own subject: ``the result is X``, ``return X``, ``raise E``, ``it is X``,
    ``it|[the] <input> is refused with E``."""
    cur = _Cursor(ws)
    try:
        if _op(cur.peek(), "CONNECTIVE", "then"):
            cur.take()
        w = cur.peek()
        if _op(w, "OUTCOME") and w.role[1]["subject"]:
            cur.take()
            op = _outcome(cur, w.role[1]["kind"], w, arith)
        else:
            cur.skip_article()
            if not (_word(cur.peek(), frozenset({"it"})) or _noun(cur.peek())):
                raise _Stop(cur.rest() or ws, _why(cur.rest(), "consequent_unattached"))
            cur.take()
            w = cur.peek()
            if _op(w, "OUTCOME") and not w.role[1]["subject"]:
                cur.take()
                op = _outcome(cur, w.role[1]["kind"], w, arith)
            elif _word(w, _COPULAS):
                cur.take()
                op = _outcome(cur, "returns", w, arith)
            else:
                raise _Stop(cur.rest() or ws, _why(cur.rest(), "no_outcome"))
        if cur.rest():
            raise _Stop(cur.rest(), _why(cur.rest()))
    except _Stop as stop:
        return _unread(stop.ws, stop.why)
    return Clause("consequent", (op,), _span(ws))


def _if_first(ws: list, arith: bool = False) -> object:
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
    return Linked("IMPLIES", (condition, _consequent(cons, arith)), _span(ws))


def _otherwise_first(ws: list, arith: bool = False) -> object:
    """``Otherwise, <consequent>``: the consequent under the complement of the earlier rules."""
    rest = ws[1:]
    if rest and _punct(rest[0], ","):
        rest = rest[1:]
    if not rest:
        return _unread(ws, "antecedent_unattached")
    return Linked("OTHERWISE", (_consequent(rest, arith),), _span(ws))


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


def _fronted(ws: list, k: int, arith: bool = False) -> object:
    """An outcome naming its own subject, with its condition before it (``At or below 0, the result is 'none'``) or
    after it (``the result is 'child' if …``). With neither, it stands alone: never committed as a fact. The outcome
    is read first, since it is what the statement asserts."""
    cur = _Cursor(ws[k:])
    anchor = cur.take()
    try:
        op = _outcome(cur, anchor.role[1]["kind"], anchor, arith)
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
    step = _step(ante) if ante and "discourse" in ante[0].regs else None
    if step is not None:  # a procedure: the step's value is "the result" in the condition after the outcome
        binding = Clause("statement", (Op("DEFINES", (Atom(Token("result", "WORD", step.span, "result"), None), step), 1, _span(ante)),), _span(ante))
        after = _trailing(cur.rest(), ws)
        if after is None or isinstance(after, Clause) and after.kind == "otherwise":
            return Clause("consequent", (op,), _span(ws))
        return Linked("IMPLIES", (binding, consequent, after), _span(ws))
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


def _predicated(ws: list, k: int, arith: bool = False) -> object:
    """``<subject> is <literal>`` or ``<subject> is refused with E``, optionally followed by ``if|when <condition>``."""
    subject = _subject(ws[:k])
    if stopped(subject):
        return Linked("IMPLIES", (subject,), _span(ws))
    cur = _Cursor(ws[k:])
    anchor = cur.take()
    try:
        op = _outcome(cur, anchor.role[1]["kind"] if anchor.role is not None else "returns", anchor, arith)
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


def _statement(ws: list, typed: bool = False, arith: bool = False) -> object:
    """One statement's tree."""
    if ws and "discourse" in ws[0].regs and (permitted := _permission(ws) or _those(ws)) is not None:
        return permitted  # a permission, or "f refuses exactly those", read by a check (discourse)
    if any(_word(w, _HEDGES) for w in ws):
        tree = _unread(ws, "modal")
    elif _op(ws[0], "CONNECTIVE", "if"):
        tree = _if_first(ws, arith)
    elif _op(ws[0], "CONNECTIVE", "otherwise"):
        tree = _otherwise_first(ws, arith)
    else:
        k = _anchor(ws)
        if k is None and typed and _restated(ws) is not None:
            tree = Clause("statement", tuple(w.atom for w in ws), _span(ws))  # a type sentence among statements
        elif k is None and ws and "discourse" in ws[0].regs and (said := _defined(ws) or _rounding(ws)) is not None:
            tree = said  # a definition or a rounding instruction (discourse)
        elif k is None:
            tree = _unread(ws, _why(ws, "no_outcome"))
        elif _op(ws[k], "OUTCOME") and ws[k].role[1]["subject"]:
            tree = _fronted(ws, k, arith)
        else:
            tree = _predicated(ws, k, arith)
    return _filled(tree, _span(ws))


# ── Sentences ────────────────────────────────────────────────────────────────────────────────────────────────────


def _closes(chunk: list, open_if: bool, typed: bool = False) -> bool:
    """Whether a comma-separated chunk completes a statement: it states an outcome, and is not the continuation of an
    if-clause still waiting for its consequent; with ``typed`` (domains), a type sentence completes one too (pure)."""
    if any(_op(w, "OUTCOME") for w in chunk):
        return True
    if open_if and _op(chunk[0], "CONNECTIVE") and chunk[0].role[1]["kind"] in ("and", "or"):
        return False
    if _copula_at(chunk) is not None or (typed and _restated(chunk) is not None):
        return True
    if chunk and "discourse" in chunk[0].regs and _those(chunk) is not None:
        return True
    return bool(chunk) and "discourse" in chunk[0].regs and _defined(chunk) is not None  # a definition is a statement


def _and_split(chunk: list, typed: bool = False) -> list:
    """A chunk split at each ``and`` that joins two complete statements, as ``[(piece, the and before it | None)]``. An
    ``and`` after an if-clause may continue that clause, so it never splits there (pure)."""
    pieces, start, sep = [], 0, None
    for j, w in enumerate(chunk):
        left = chunk[start:j]
        if not (_op(w, "CONNECTIVE", "and") and left and _closes(left, False, typed) and _closes(chunk[j + 1 :], False, typed)):
            continue
        if any(_op(t, "CONNECTIVE", "if") for t in left):
            continue
        pieces.append((left, sep))
        start, sep = j + 1, w
    pieces.append((chunk[start:], sep))
    return pieces


def _pieces(body: list, typed: bool = False) -> list:
    """The body's pieces between commas, semicolons and statement-joining ``and``s, each with the separator before it."""
    chunks, seps = _split(body, lambda t: _punct(t, ", ;"))
    out = []
    for j, chunk in enumerate(chunks):
        for k, (piece, sep) in enumerate(_and_split(chunk, typed)):
            out.append((piece, sep if k else (seps[j - 1] if j else None)))
    return out


def _groups(body: list, typed: bool = False) -> tuple:
    """The body's statements, pieces gathered until one states an outcome, and the separators read between them. A
    leading ``and`` joins statements; pieces after the last outcome stay with the statement before them. With
    ``typed`` (domains), a type sentence is a statement of its own."""
    groups, current, open_if, used = [], None, False, set()
    for piece, sep in _pieces(body, typed):
        if not piece:
            continue
        alone = "discourse" in piece[0].regs and _those(piece) is not None  # a statement of its own, like a type sentence
        if (typed or alone) and current is not None and (alone or _restated(piece[1:] if _op(piece[0], "CONNECTIVE", "and") else piece) is not None):
            groups.append(current)  # a type sentence is a statement of its own: what was pending ends before it
            current, open_if = None, False
        if current is None:
            if sep is not None:
                used.add(sep.i)
            if groups and _op(piece[0], "CONNECTIVE", "and") and len(piece) > 1:
                used.add(piece[0].i)
                piece = piece[1:]
            current, open_if = list(piece), _op(piece[0], "CONNECTIVE", "if") or _op(piece[0], "CONNECTIVE", "refuse")
        else:
            current += [sep, *piece] if sep is not None else piece
        if _closes(piece, open_if, typed):
            groups.append(current)
            current, open_if = None, False
    if current is not None:
        alone = bool(current) and "discourse" in current[0].regs and _rounding(current) is not None  # an instruction
        if groups and not alone and not any(_op(w, "OUTCOME") or _word(w, _COPULAS) for w in current):
            groups[-1] += current
        else:
            groups.append(current)
    return groups, used


def _restated(ws: list) -> tuple | None:
    """``(names, every, count, signs, stated type)`` when the sentence has exactly a type restatement's form, ``[both
    | all <number>] <input> [and <input>]… | inputs  is|are [a|an] [<sign>] <type noun>``, else None (pure); ``every``
    means all the inputs, before ``names``; ``signs`` the sign word's truth set, or None."""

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
    signs = at(j).atom.entry.operator.signs if _op(at(j), "SIGN") else None
    j += signs is not None
    if j + 1 != len(ws) or not _word(at(j), _TYPE_NOUNS):
        return None
    return names, every, count, signs, _TYPE_NOUNS[_word_of(at(j))]


def restated(clause: Clause) -> tuple:
    """A type restatement Clause decoded: ``(names, every, count, signs, stated type)`` (pure)."""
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


def _sentence(ws: list, end: _W | None, typed: bool = False, arith: bool = False) -> object:
    """One sentence's tree."""
    if end is not None and end.token.text == "?":
        return _unread(ws or [end], "question")
    if ws and "discourse" in ws[0].regs and (said := _unit(ws) or _constraints(ws)) is not None:
        return said if isinstance(said, Linked) else Linked("AND", (said,), said.span)  # read by checks (discourse)
    if _restated(ws) is not None:
        return Clause("statement", tuple(w.atom for w in ws), _span(ws))
    colon = next((j for j, w in enumerate(ws) if _punct(w, ":")), None)
    heading, body = (ws[:colon], ws[colon + 1 :]) if colon is not None else ([], ws)
    groups, covered = _groups(body, typed)
    parts: list = [_statement(group, typed, arith) for group in groups]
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


def parse(tokens: list, lexicon: object, registers: frozenset | None = None, *, bound_names: frozenset = frozenset()) -> list:
    """One tree per sentence for the selected registers; bound names identify shadowed intrinsic spellings."""
    regs = frozenset(REGISTERS if registers is None else registers)
    typed, arith = "domains" in regs, "arithmetic" in regs
    positions = _named(_atoms(tokens, lexicon), arith)
    for w in positions:
        w.regs = regs
        w.bound_names = bound_names
    return [_sentence(ws, end, typed, arith) for ws, end in _sentences(positions)]
