"""uroboros.harness.brief — a controlled-register reader from brief prose to premises (docs/ARCHITECTURE.md, The build,
item 10).

It follows GSE's design without importing GSE's tree: clause linkers, scope and commitment, and an explicit refusal gate.
The probe of GSE (2026-11-12) found that the leverage for briefs is in grammar, operators and predicate types, not in a
lexicon: comparators and their inclusivity, postfix bounds ("or older"), range links ("through"), signs ("negative"),
quantifiers, and outcomes ("is refused with E", "the result is X"). What this reader cannot read it refuses, naming
the span, and the contract author translates that part. Its output counts only when its premises satisfy the intent
tests and match the author's (``premises.authoring_gate``).

Frozen shapes (change only with the integrator):

read      ``read(prose, inputs)`` returns ``("read", premises)`` with ``premises`` in the contract's premises form
          (``status`` always ``proposed``), or ``("refused", [{"span": <exact text>, "why": <code>}])`` when any sentence
          that bears on the result is outside the register. A reading is never partial: a refused sentence refuses the
          brief, so nothing it said is silently dropped.
reading   ``reading(prose, inputs)`` is the whole account that ``read`` projects (added with the integrator,
          2026-11-12): ``{"outcome": "read" | "refused", "premises": premises | None, "refused": [{"span", "why"}],
          "non_bearing": [{"span", "why"}]}``. ``non_bearing`` lists every span the reader set aside as not bearing on
          the result, for review; a set-aside span never contributes a rule. Every span in both lists is an exact
          substring of the prose.
lexicon   ``LEXICON``: entries ``{"forms": [[word, ...], ...], "class": <COMPARATOR | POSTFIX_BOUND | RANGE_LINK |
          INCLUSIVITY | SIGN | QUANTIFIER | OUTCOME | CONNECTIVE>, "denotes": {...}}``; multiword forms are first-class.

The register. A brief is sentences; a sentence is an optional heading before a colon, then statements separated by
commas, semicolons and "and". Every statement must commit its outcome under a condition on the declared inputs (GSE's
scope and commitment): an outcome whose condition cannot be read is refused, never kept as an unconditional fact.

statement  ``<subject> is <literal>`` and ``<subject> is refused with <Exception>``, each optionally followed by
           ``if|when <condition>``; ``If|When <condition>, <consequent>`` and ``<consequent> if|when <condition>``;
           ``<condition>, <consequent>`` (a fronted condition: "At or below 0, the result is 'none'");
           ``Otherwise, <consequent>``. A consequent is ``the result is X``, ``it|the function returns X``,
           ``return X``, ``raise E``, ``the function raises E``, or ``it|<input> is refused with E``.
subject    a disjunction of conditions ("A, B, or C"), each optionally restricted by ``when <condition>``, optionally
           quantified ("any", "every"); ``any other`` / ``anything else`` is the complement of what came before.
condition  conditions joined by ``and`` or by ``or`` (never both); each one ``[the] <input> [is] [not] <predicate>``,
           ``<sign> [<input>]`` ("a negative age"), or a bare predicate whose input is the one declared input of the
           constant's type ("0 through 12" with one int input). A predicate after ``and``/``or`` with no input of its
           own is about the input before it ("at least 13 and at most 19").
predicate  ``<comparator> <constant>``; ``<constant> <postfix bound>``; ``<constant> through <constant>`` (inclusive;
           "to", a dash, "between … and" and "from … to" state no inclusivity, so refuse unless "inclusive" follows);
           a sign word; a constant (equality).
constant   an int or float numeral (negatives included), a quoted string, True, False; "zero" as a result.

Rules keep each comparison exactly as stated: "0 through 12" is ``>= 0`` and ``<= 12``, "65 or older" ``>= 65``, "under
13" ``< 13``. A complement ("otherwise", "anything else") is computed exactly over the earlier rules, in integer-
normalised bounds, only when those rules all come from one sentence (this one, or the one just before it), and only
as the last statement of the brief.

Non-bearing, by two rules only, each listed in ``reading``'s ``non_bearing``: a heading before a colon whose list was
read and which holds no operator, constant or bearing word (``heading``); a sentence restating the declared types of
the inputs, which must agree with them (``type_restatement``).

Refusal codes: ``no_outcome`` (no outcome the register reads) · ``outcome_not_literal`` · ``exception_unnamed`` ·
``negated_outcome`` · ``antecedent_unattached`` (an if-clause with no consequent) · ``consequent_unattached`` (an
outcome with no condition: never committed as a fact) · ``antecedent_twice`` · ``operand_not_constant`` (a comparison
with something other than a constant, such as another input: a relation, the author's) · ``range_unspecified`` ·
``range_not_numeric`` · ``empty_range`` · ``empty_condition`` (a conjunction nothing satisfies, such as "13 and 14") ·
``negated_range`` · ``and_or_mixed`` · ``subject_unread`` · ``subject_ambiguous`` · ``subject_type`` ·
``constant_type`` · ``input_not_scalar`` · ``quantifier`` (no, some, nothing) · ``connective`` (unless, only, but,
except) · ``modal`` (may, must, never, …) · ``parenthetical`` · ``question`` · ``complement_scope`` ·
``complement_of_unread`` · ``complement_empty`` · ``complement_too_wide`` · ``after_complement`` (a statement after
"otherwise" or "anything else", which already covered it) · ``domain`` (a sign on the inputs' type: the
contract's ``domain``, the author's) · ``type_mismatch`` · ``subject_count`` · ``heading_bears`` ·
``heading_without_list`` · ``unread`` · ``unread_token`` (the coverage gate: a token no reading accounted for) ·
``no_rule`` (nothing read into a rule).
"""

from __future__ import annotations

import ast
import builtins
import copy
import dataclasses
import math
import re


def _entry(cls: str, denotes: dict, *forms: str) -> dict:
    """One lexicon entry; each form's words are separated by single spaces (pure)."""
    return {"forms": [form.split(" ") for form in forms], "class": cls, "denotes": denotes}


LEXICON: list = [
    # COMPARATOR: an operator before its constant ("at most 12").
    _entry("COMPARATOR", {"op": "<"}, "below", "under", "less than", "fewer than", "younger than", "lower than", "smaller than", "up to but not including", "up to but excluding", "<"),
    _entry("COMPARATOR", {"op": "<="}, "at most", "at or below", "at or under", "no more than", "no greater than", "no higher than", "no older than", "up to", "up to and including", "<="),
    _entry("COMPARATOR", {"op": ">"}, "above", "over", "more than", "greater than", "older than", "higher than", "larger than", ">"),
    _entry("COMPARATOR", {"op": ">="}, "at least", "at or above", "at or over", "no less than", "no fewer than", "no younger than", "no lower than", ">="),
    _entry("COMPARATOR", {"op": "=="}, "exactly", "equal to", "=="),
    _entry("COMPARATOR", {"op": "!="}, "other than", "not equal to", "different from", "!="),
    # POSTFIX_BOUND: a bound after its constant ("65 or older").
    _entry("POSTFIX_BOUND", {"op": ">="}, "or older", "or more", "or above", "or greater", "or higher", "or over", "or larger"),
    _entry("POSTFIX_BOUND", {"op": "<="}, "or younger", "or less", "or fewer", "or below", "or lower", "or under", "or smaller"),
    # RANGE_LINK: between two constants. Only "through" states its inclusivity; the others need INCLUSIVITY after.
    _entry("RANGE_LINK", {"inclusive": True}, "through", "thru"),
    _entry("RANGE_LINK", {"inclusive": None}, "to", "-", "until", "till"),
    _entry("RANGE_LINK", {"inclusive": None, "prefix": "and"}, "between"),
    _entry("RANGE_LINK", {"inclusive": None, "prefix": "to"}, "from"),
    _entry("INCLUSIVITY", {"inclusive": True}, "inclusive", "both inclusive"),
    _entry("INCLUSIVITY", {"inclusive": False}, "exclusive"),
    # SIGN: a comparison with zero.
    _entry("SIGN", {"op": "<", "value": 0}, "negative"),
    _entry("SIGN", {"op": ">", "value": 0}, "positive"),
    _entry("SIGN", {"op": ">=", "value": 0}, "nonnegative", "non-negative"),
    _entry("SIGN", {"op": "<=", "value": 0}, "nonpositive", "non-positive"),
    _entry("SIGN", {"op": "==", "value": 0}, "zero"),
    _entry("SIGN", {"op": "!=", "value": 0}, "nonzero", "non-zero"),
    # QUANTIFIER: "every" adds nothing; "complement" is what the earlier rules leave; the rest refuse.
    _entry("QUANTIFIER", {"scope": "every"}, "any", "every", "each", "all"),
    _entry("QUANTIFIER", {"scope": "complement"}, "any other", "every other", "all other", "anything else", "everything else"),
    _entry("QUANTIFIER", {"scope": "none"}, "no", "none", "nothing", "nobody"),
    _entry("QUANTIFIER", {"scope": "some"}, "some", "something", "several"),
    _entry("QUANTIFIER", {"scope": "count", "count": 2}, "both"),
    # OUTCOME: "subject" says whether the form names its own subject ("the result is") or follows one ("is refused with").
    _entry("OUTCOME", {"kind": "raises", "subject": False}, "is refused with", "are refused with", "is rejected with", "are rejected with", "is refused", "are refused", "is rejected", "are rejected"),
    _entry("OUTCOME", {"kind": "raises", "subject": True}, "raises", "raise", "it raises", "the function raises"),
    _entry("OUTCOME", {"kind": "returns", "subject": True}, "the result is", "returns", "return", "it returns", "the function returns"),
    # CONNECTIVE: clause linkers. "refuse" marks the ones whose scope this register does not read.
    _entry("CONNECTIVE", {"kind": "if"}, "if", "when", "whenever"),
    _entry("CONNECTIVE", {"kind": "otherwise"}, "otherwise", "else", "in every other case", "in all other cases"),
    _entry("CONNECTIVE", {"kind": "and"}, "and"),
    _entry("CONNECTIVE", {"kind": "or"}, "or"),
    _entry("CONNECTIVE", {"kind": "then"}, "then"),
    _entry("CONNECTIVE", {"kind": "not"}, "not"),
    _entry("CONNECTIVE", {"kind": "refuse"}, "unless", "except", "except when", "except that", "only", "only when", "only if", "but", "but only when", "but only if"),
]

_FORMS: dict = {}  # first word of a form -> [(form, entry)], longest first
for _e in LEXICON:
    for _form in _e["forms"]:
        _FORMS.setdefault(_form[0], []).append((tuple(_form), _e))
for _list in _FORMS.values():
    _list.sort(key=lambda pair: -len(pair[0]))

_ARTICLES = frozenset({"a", "an", "the"})
_COPULAS = frozenset({"is", "are"})
_GENERIC_NOUNS = frozenset({"value", "values", "input", "inputs", "argument", "arguments", "number", "numbers"})
_ALL_INPUTS = frozenset({"inputs", "arguments", "parameters"})
_HEDGES = frozenset({"may", "might", "can", "could", "should", "must", "would", "usually", "typically", "normally", "generally", "often", "sometimes", "never", "always", "probably", "possibly", "perhaps", "ideally"})
_BEARING_WORDS = frozenset({"excluding", "exclude", "excludes", "without", "besides", "beyond", "except", "unless"})
_TYPE_NOUNS = {"int": "int", "ints": "int", "integer": "int", "integers": "int", "float": "float", "floats": "float", "str": "str", "strs": "str", "string": "str", "strings": "str", "bool": "bool", "bools": "bool", "boolean": "bool", "booleans": "bool", "list": "list", "lists": "list"}
_NUMBER_WORDS = {"two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
_NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_ORDERING = frozenset({"<", "<=", ">", ">="})
_INPUT_TYPES = ("int", "float", "str", "bool", "list", "tuple", "dict", "any")  # contract.PREMISE_TYPES
_IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]*")
_MAX_COMPLEMENT = 256  # conjunctions a complement may expand to before it refuses

_TOKEN = re.compile(
    r"(?P<str>(?<![\w'\"])'[^'\n]*'(?![\w'])|(?<![\w'\"])\"[^\"\n]*\"(?![\w\"]))"
    r"|(?P<num>(?<![\w.])-?\d+(?:\.\d+)?(?!\w))"
    r"|(?P<word>[A-Za-z_][A-Za-z0-9_]*(?:-[A-Za-z0-9_]+)*)"
    r"|(?P<sym><=|>=|==|!=)"
    r"|(?P<punct>\S)"
)


@dataclasses.dataclass(frozen=True)
class _Tok:
    """One token: ``kind`` num · str · lit · exc · param · word · punct · op; ``value`` the constant, the input's
    name, the lowercased word, or an operator's ``denotes``; ``cls`` an operator's lexicon class."""

    i: int
    kind: str
    text: str
    start: int
    end: int
    value: object = None
    cls: str = ""


class _Unread(Exception):
    """A phrase outside the register: its tokens and the refusal code."""

    def __init__(self, toks: list, why: str):
        super().__init__(why)
        self.toks, self.why = toks, why


@dataclasses.dataclass
class _Ctx:
    """One reading's state: what each token was used for, and what was read, refused and set aside."""

    prose: str
    inputs: dict
    used: set = dataclasses.field(default_factory=set)
    accounted: set = dataclasses.field(default_factory=set)
    entries: list = dataclasses.field(default_factory=list)  # (sentence, conjunction, outcome, sign word, clause)
    refused: list = dataclasses.field(default_factory=list)
    non_bearing: list = dataclasses.field(default_factory=list)
    sentence: int = 0
    complemented: bool = False  # a complement was taken: it covers everything after it too

    def span(self, toks: list) -> tuple:
        return (toks[0].start, toks[-1].end) if toks else (0, 0)

    def text(self, toks: list) -> str:
        start, end = self.span(toks)
        return self.prose[start:end]

    def use(self, *toks: _Tok) -> None:
        self.used.update(tok.i for tok in toks)

    def refuse(self, toks: list, why: str, whole: list | None = None) -> None:
        """Record a refusal naming ``toks``; the tokens of ``whole`` (the refused statement) are accounted for."""
        start, end = self.span(toks)
        self.refused.append((start, end, why))
        self.accounted.update(tok.i for tok in (whole if whole is not None else toks))

    def set_aside(self, toks: list, why: str) -> None:
        start, end = self.span(toks)
        self.non_bearing.append((start, end, why))
        self.use(*toks)


# ── Tokens ───────────────────────────────────────────────────────────────────────────────────────────────────────────


def _is_exception(word: str) -> bool:
    """A CamelCase name that is a builtin exception or is named like one (pure)."""
    if not re.fullmatch(r"[A-Z][a-z0-9]*(?:[A-Z][a-z0-9]*)+", word):
        return False
    known = getattr(builtins, word, None)
    return (isinstance(known, type) and issubclass(known, BaseException)) or word.endswith(("Error", "Exception", "Warning"))


def _classify(kind: str, text: str, inputs: dict) -> tuple:
    """A raw match's token kind and value (pure)."""
    if kind == "str":
        return "str", text[1:-1]
    if kind == "num":
        return "num", float(text) if "." in text else int(text)
    if kind in ("sym", "punct"):
        return "punct", text
    if text in ("True", "False", "None"):
        return "lit", {"True": True, "False": False, "None": None}[text]
    if text in inputs:
        return "param", text
    if text[:1].isupper() and text[:1].lower() + text[1:] in inputs:
        return "param", text[:1].lower() + text[1:]
    if _is_exception(text):
        return "exc", text
    return "word", text.lower()


def _form_at(raw: list, j: int) -> tuple:
    """The longest lexicon form starting at raw token ``j``, as ``(length, entry)``, or ``(0, None)`` (pure)."""
    kind, _, _, _, value = raw[j]
    if kind not in ("word", "punct"):
        return 0, None
    for form, entry in _FORMS.get(value, []):
        words = raw[j : j + len(form)]
        if len(words) == len(form) and all(k in ("word", "punct") and v == w for (k, _, _, _, v), w in zip(words, form, strict=True)):
            after = raw[j + len(form)][0] if j + len(form) < len(raw) else None
            if entry["class"] == "POSTFIX_BOUND" and after in ("num", "str", "lit"):
                continue  # "under 0 or over 150": a postfix bound ends its predicate, so this is "or" and a comparator
            return len(form), entry
    return 0, None


def _tokens(prose: str, inputs: dict) -> list:
    """The prose's tokens with exact offsets, multiword operators merged by longest match from the left (pure)."""
    raw = []
    for match in _TOKEN.finditer(prose):
        kind, value = _classify(match.lastgroup, match.group(), inputs)
        raw.append((kind, match.group(), match.start(), match.end(), value))
    out, j = [], 0
    while j < len(raw):
        length, entry = _form_at(raw, j)
        if length:
            start, end = raw[j][2], raw[j + length - 1][3]
            out.append(_Tok(len(out), "op", prose[start:end], start, end, entry["denotes"], entry["class"]))
            j += length
        else:
            kind, text, start, end, value = raw[j]
            out.append(_Tok(len(out), kind, text, start, end, value))
            j += 1
    return out


def _op(tok: _Tok | None, cls: str, kind: str | None = None) -> bool:
    return tok is not None and tok.kind == "op" and tok.cls == cls and (kind is None or tok.value.get("kind") == kind)


def _word(tok: _Tok | None, words: frozenset) -> bool:
    return tok is not None and tok.kind == "word" and tok.value in words


def _punct(tok: _Tok | None, marks: str) -> bool:
    return tok is not None and tok.kind == "punct" and tok.text in marks.split()


def _is_value(tok: _Tok | None) -> bool:
    """A constant a result can be: a numeral, a quoted string, True, False, None, or "zero"."""
    return tok is not None and (tok.kind in ("num", "str", "lit") or (_op(tok, "SIGN") and tok.value["op"] == "=="))


def _value_of(tok: _Tok) -> object:
    return tok.value["value"] if tok.kind == "op" else tok.value


def _split(toks: list, is_sep) -> tuple:
    """``toks`` split at separators outside brackets: the parts, and the separators between them (pure)."""
    parts, seps, cur, depth = [], [], [], 0
    for tok in toks:
        depth += _punct(tok, "( [") - _punct(tok, ") ]")
        if depth == 0 and is_sep(tok):
            parts.append(cur)
            seps.append(tok)
            cur = []
        else:
            cur.append(tok)
    parts.append(cur)
    return parts, seps


# ── A cursor over one phrase ─────────────────────────────────────────────────────────────────────────────────────────


class _Cursor:
    """A position in one phrase. Every token the grammar reads is taken, and taking it marks it used, so the coverage
    gate sees exactly what was read."""

    def __init__(self, toks: list, ctx: _Ctx):
        self.toks, self.at, self.ctx = toks, 0, ctx

    def peek(self, ahead: int = 0) -> _Tok | None:
        j = self.at + ahead
        return self.toks[j] if j < len(self.toks) else None

    def take(self) -> _Tok:
        tok = self.toks[self.at]
        self.at += 1
        self.ctx.use(tok)
        return tok

    def rest(self) -> list:
        return self.toks[self.at :]

    def skip_article(self) -> None:
        if _word(self.peek(), _ARTICLES):
            self.take()

    def end(self) -> None:
        """Every token read, or the first unread one's refusal."""
        if self.at < len(self.toks):
            raise _Unread(self.rest(), _why(self.rest()))


def _why(toks: list, default: str = "unread") -> str:
    """The refusal code for a phrase that begins outside the grammar (pure)."""
    tok = toks[0] if toks else None
    if _punct(tok, "( )"):
        return "parenthetical"
    if _word(tok, _HEDGES):
        return "modal"
    if _op(tok, "CONNECTIVE", "refuse"):
        return "connective"
    if _op(tok, "QUANTIFIER") and tok.value["scope"] in ("none", "some"):
        return "quantifier"
    return default


# ── Conditions ───────────────────────────────────────────────────────────────────────────────────────────────────────


def _kind(spec: object) -> str:
    """An input's comparable kind: num · str · bool, ``enum:<kind>``, or ``collection`` (pure)."""
    if spec in ("int", "float"):
        return "num"
    if spec in ("str", "bool"):
        return spec
    if isinstance(spec, dict) and isinstance(spec.get("enum"), list):
        kinds = {_const_kind(v) for v in spec["enum"]}
        return f"enum:{kinds.pop()}" if len(kinds) == 1 else "enum:mixed"
    return "collection"


def _const_kind(value: object) -> str:
    if isinstance(value, bool):
        return "bool"
    if isinstance(value, int | float):
        return "num"
    return "str" if isinstance(value, str) else "none"


def _noun(tok: _Tok | None, inputs: dict) -> tuple | None:
    """``("input", name)`` for an input's name or its plural, ``("generic", None)`` for value/input/number, else None."""
    if tok is None:
        return None
    if tok.kind == "param":
        return "input", tok.value
    if tok.kind == "word":
        for name in inputs:
            if tok.value == name.lower() + "s":
                return "input", name
        if tok.value in _GENERIC_NOUNS:
            return "generic", None
    return None


def _constant(cur: _Cursor) -> object:
    """The constant at the cursor, or the whole phrase refused: a comparison with anything else (another input, a noun
    phrase) is a relation, which rules cannot state."""
    tok = cur.peek()
    if tok is None or tok.kind not in ("num", "str", "lit"):
        raise _Unread(cur.toks, "operand_not_constant")
    cur.take()
    return tok.value


def _inclusive_range(cur: _Cursor, lo: object, inclusive: object) -> list:
    """The two bounds of a range after its link, if its inclusivity is stated and its ends are ordered numbers."""
    hi = _constant(cur)
    if _op(cur.peek(), "INCLUSIVITY"):
        stated = cur.take().value["inclusive"]
        inclusive = stated if inclusive is None or inclusive == stated else "conflict"
    if inclusive is not True:
        raise _Unread(cur.toks, "range_unspecified")
    if _const_kind(lo) != "num" or _const_kind(hi) != "num":
        raise _Unread(cur.toks, "range_not_numeric")
    if lo > hi:
        raise _Unread(cur.toks, "empty_range")
    return [(">=", lo), ("<=", hi)]


def _prefix_range(cur: _Cursor) -> list:
    """``between A and B`` or ``from A to|through B``, with the stated inclusivity."""
    prefix = cur.take()
    lo = _constant(cur)
    link = cur.peek()
    if prefix.value["prefix"] == "and" and _op(link, "CONNECTIVE", "and"):
        cur.take()
        return _inclusive_range(cur, lo, None)
    if prefix.value["prefix"] == "to" and _op(link, "RANGE_LINK") and "prefix" not in link.value:
        cur.take()
        return _inclusive_range(cur, lo, link.value["inclusive"])
    raise _Unread(cur.toks, "range_unspecified")


def _predicate(cur: _Cursor) -> tuple:
    """``([(op, constant)], is_range, sign word)`` for the predicate at the cursor."""
    tok = cur.peek()
    if _op(tok, "COMPARATOR"):
        cur.take()
        return [(tok.value["op"], _constant(cur))], False, None
    if _op(tok, "SIGN"):
        cur.take()
        return [(tok.value["op"], tok.value["value"])], False, tok.text.lower()
    if _op(tok, "RANGE_LINK") and "prefix" in tok.value:
        return _prefix_range(cur), True, None
    if tok is not None and tok.kind in ("num", "str", "lit"):
        value = cur.take().value
        link = cur.peek()
        if _op(link, "POSTFIX_BOUND"):
            cur.take()
            return [(link.value["op"], value)], False, None
        if _op(link, "RANGE_LINK") and "prefix" not in link.value:
            cur.take()
            return _inclusive_range(cur, value, link.value["inclusive"]), True, None
        return [("==", value)], False, None
    raise _Unread(cur.toks, _why(cur.rest(), "subject_unread"))


def _bind(toks: list, ctx: _Ctx, conds: list) -> str:
    """The one declared input a subjectless predicate's constant can be about, or the refusal."""
    kinds = {_const_kind(c) for _, c in conds}
    candidates = [name for name, spec in ctx.inputs.items() if _kind(spec).removeprefix("enum:") in kinds]
    if len(candidates) != 1:
        raise _Unread(toks, "subject_ambiguous" if candidates else "subject_type")
    return candidates[0]


def _checked(toks: list, ctx: _Ctx, name: str, conds: list) -> list:
    """The conditions on input ``name`` as ``[name, op, constant]``, each of a type the input can be compared with."""
    kind = _kind(ctx.inputs[name])
    if kind == "collection":
        raise _Unread(toks, "input_not_scalar")
    enum = ctx.inputs[name]["enum"] if kind.startswith("enum:") else None
    for op, const in conds:
        fits = _const_kind(const) == kind.removeprefix("enum:") and (op not in _ORDERING or kind == "num")
        if not fits or (enum is not None and const not in enum):
            raise _Unread(toks, "constant_type")
    return [[name, op, const] for op, const in conds]


def _atom(toks: list, ctx: _Ctx, carried: str | None) -> tuple:
    """One condition: ``(conjunction, input, sign word)``. ``carried`` is the input of the condition before it."""
    cur = _Cursor(toks, ctx)
    cur.skip_article()
    name, negated, sign = carried, False, None
    noun = _noun(cur.peek(), ctx.inputs)
    if noun is not None:
        cur.take()
        name = noun[1]
        if _word(cur.peek(), _COPULAS):
            cur.take()
        if _op(cur.peek(), "CONNECTIVE", "not"):
            cur.take()
            negated = True
        conds, is_range, sign = _predicate(cur)
    elif _op(cur.peek(), "SIGN"):
        conds, is_range, sign = _predicate(cur)
        noun = _noun(cur.peek(), ctx.inputs)
        if noun is not None:
            cur.take()
            name = noun[1] or carried
    else:
        conds, is_range, sign = _predicate(cur)
    cur.end()
    if negated:
        if is_range:
            raise _Unread(toks, "negated_range")
        conds = [(_NEGATED[op], const) for op, const in conds]
    name = name or _bind(toks, ctx, conds)
    return _checked(toks, ctx, name, conds), name, sign


def _condition_parts(toks: list, ctx: _Ctx) -> tuple:
    """The conditions joined by ``and`` or ``or`` (never both), the joining word, and the ``and`` a ``between`` owns."""
    owned = set()
    for j, tok in enumerate(toks):
        if _op(tok, "RANGE_LINK") and tok.value.get("prefix") == "and":
            following = next((t for t in toks[j + 1 :] if _op(t, "CONNECTIVE", "and")), None)
            if following is not None:
                owned.add(following.i)
    parts, seps = _split(toks, lambda t: t.i not in owned and _op(t, "CONNECTIVE") and t.value["kind"] in ("and", "or"))
    joins = {sep.value["kind"] for sep in seps}
    if len(joins) > 1:
        raise _Unread(toks, "and_or_mixed")
    if any(not part for part in parts):
        raise _Unread(toks, "unread")
    ctx.use(*seps)
    return parts, joins.pop() if joins else "and"


def _conditions(toks: list, ctx: _Ctx) -> list:
    """A condition read into disjunctive normal form: ``[(conjunction, sign word)]``, each conjunction satisfiable."""
    if not toks:
        raise _Unread(toks, "unread")
    parts, join = _condition_parts(toks, ctx)
    atoms, carried = [], None
    for part in parts:
        conj, carried, sign = _atom(part, ctx, carried)
        atoms.append((conj, sign))
    dnf = atoms if join == "or" else [([c for conj, _ in atoms for c in conj], next((s for _, s in atoms if s), None))]
    for conj, _ in dnf:
        if _canon(conj, ctx.inputs) is None:
            raise _Unread(toks, "empty_condition")
    return dnf


def _product(left: list, right: list, ctx: _Ctx, toks: list) -> list:
    """Two DNFs conjoined, each conjunction satisfiable."""
    out = []
    for lconj, lsign in left:
        for rconj, rsign in right:
            conj = lconj + rconj
            if _canon(conj, ctx.inputs) is None:
                raise _Unread(toks, "empty_condition")
            out.append((conj, lsign or rsign))
    return out


# ── Complements, exactly ─────────────────────────────────────────────────────────────────────────────────────────────


def _int_bound(op: str, const: object) -> tuple:
    """An integer input's comparison as an inclusive bound: ``("lo" | "hi", n)`` (pure)."""
    if op == ">":
        return "lo", math.floor(const) + 1
    if op == ">=":
        return "lo", math.ceil(const)
    if op == "<":
        return "hi", math.ceil(const) - 1
    return "hi", math.floor(const)


def _integral(value: object) -> bool:
    return isinstance(value, int) or float(value).is_integer()


def _canon_int(name: str, conds: list) -> list | None:
    lo = max((n for side, n in (_int_bound(op, c) for op, c in conds if op in _ORDERING) if side == "lo"), default=None)
    hi = min((n for side, n in (_int_bound(op, c) for op, c in conds if op in _ORDERING) if side == "hi"), default=None)
    eqs = {c for op, c in conds if op == "=="}
    nes = {c for op, c in conds if op == "!="}

    def inside(v: object) -> bool:
        return (lo is None or v >= lo) and (hi is None or v <= hi)

    if eqs:
        value = eqs.pop()
        ok = not eqs and _integral(value) and inside(value) and value not in nes
        return [[name, "==", int(value)]] if ok else None
    if lo is not None and hi is not None and lo > hi:
        return None
    if lo is not None and lo == hi:
        return None if lo in nes else [[name, "==", lo]]
    bounds = ([[name, ">=", lo]] if lo is not None else []) + ([[name, "<=", hi]] if hi is not None else [])
    return bounds + [[name, "!=", v] for v in sorted(nes) if _integral(v) and inside(v)]


def _canon_float(name: str, conds: list) -> list | None:
    lows = [(c, op == ">") for op, c in conds if op in (">", ">=")]
    highs = [(c, op == "<") for op, c in conds if op in ("<", "<=")]
    lo = max(lows, default=None)
    hi = min(highs, key=lambda b: (b[0], not b[1]), default=None)

    def above(v: object) -> bool:
        return lo is None or v > lo[0] or (v == lo[0] and not lo[1])

    def below(v: object) -> bool:
        return hi is None or v < hi[0] or (v == hi[0] and not hi[1])

    eqs = {c for op, c in conds if op == "=="}
    nes = {c for op, c in conds if op == "!="}
    if eqs:
        value = eqs.pop()
        return [[name, "==", value]] if not eqs and above(value) and below(value) and value not in nes else None
    if lo is not None and hi is not None and not (lo[0] < hi[0] or (lo[0] == hi[0] and not lo[1] and not hi[1])):
        return None
    bounds = ([[name, ">" if lo[1] else ">=", lo[0]]] if lo else []) + ([[name, "<" if hi[1] else "<=", hi[0]]] if hi else [])
    return bounds + [[name, "!=", v] for v in sorted(nes) if above(v) and below(v)]


def _canon_eq(name: str, conds: list, spec: object) -> list | None:
    """Equalities and inequalities over a string, bool or enumerated input; a bool's ``!= v`` is ``== not v``."""
    if spec == "bool":
        conds = [("==", not c) if op == "!=" else (op, c) for op, c in conds]
    eqs = [c for op, c in conds if op == "=="]
    nes = [c for op, c in conds if op == "!="]
    values = spec["enum"] if isinstance(spec, dict) else None
    if eqs:
        value = eqs[0]
        ok = all(v == value for v in eqs) and value not in nes and (values is None or value in values)
        return [[name, "==", value]] if ok else None
    if values is not None and all(v in nes for v in values):
        return None
    return [[name, "!=", v] for v in dict.fromkeys(nes)]


def _canon(conj: list, inputs: dict) -> list | None:
    """A conjunction's normal form, input by input in declared order: integer comparisons as inclusive bounds, one
    equality where there is one, inequalities only inside the bounds; None when nothing satisfies it (pure)."""
    out = []
    for name, spec in inputs.items():
        conds = [(op, c) for p, op, c in conj if p == name]
        if not conds:
            continue
        if spec == "int":
            part = _canon_int(name, conds)
        elif spec == "float":
            part = _canon_float(name, conds)
        else:
            part = _canon_eq(name, conds, spec)
        if part is None:
            return None
        out += part
    return out


def _complement(toks: list, ctx: _Ctx) -> list:
    """What every earlier rule leaves, as DNF: the negation of their disjunction, exact and normalised. The earlier
    rules must all come from one sentence (this one, or the one just before it); otherwise "otherwise" could mean
    either scope, and the reading refuses."""
    if ctx.refused:
        raise _Unread(toks, "complement_of_unread")
    sentences = {entry[0] for entry in ctx.entries}
    here = [entry for entry in ctx.entries if entry[0] == ctx.sentence]
    if not sentences or len(sentences) > 1 or (not here and sentences != {ctx.sentence - 1}):
        raise _Unread(toks, "complement_scope")
    dnf: list = [[]]
    for _, conj, _, _, _ in ctx.entries:
        grown = []
        for base in dnf:
            for p, op, c in conj:
                cand = _canon(base + [[p, _NEGATED[op], c]], ctx.inputs)
                if cand is not None and cand not in grown:
                    grown.append(cand)
        if len(grown) > _MAX_COMPLEMENT:
            raise _Unread(toks, "complement_too_wide")
        dnf = grown
    if not dnf:
        raise _Unread(toks, "complement_empty")
    ctx.complemented = True
    return [(conj, None) for conj in dnf]


# ── Outcomes and statements ──────────────────────────────────────────────────────────────────────────────────────────


def _outcome(cur: _Cursor, kind: str) -> str:
    """The outcome after its operator or copula: ``raises:<Exception>`` or ``returns:<literal>``."""
    if kind == "raises":
        start = cur.at
        cur.skip_article()
        tok = cur.peek()
        if tok is None or tok.kind != "exc":
            raise _Unread(cur.toks[start:] or cur.toks, "exception_unnamed")
        cur.take()
        return f"raises:{tok.value}"
    tok = cur.peek()
    if _op(tok, "CONNECTIVE", "not"):
        raise _Unread(cur.rest(), "negated_outcome")
    if not _is_value(tok):
        raise _Unread(cur.rest() or cur.toks, "outcome_not_literal")
    cur.take()
    rendered = f"returns:{_value_of(tok)!r}"
    try:
        same = ast.literal_eval(rendered.partition(":")[2]) == _value_of(tok)
    except (ValueError, SyntaxError):  # a decimal beyond float range renders as ``inf``, which is no literal
        same = False
    if not same:
        raise _Unread([tok], "outcome_not_literal")
    return rendered


def _copula_at(toks: list) -> int | None:
    """Where a bare copula states a result (``is 'child'``, ``is not 'child'``): not inside an if- or unless-clause
    (pure)."""
    depth = 0
    for j, tok in enumerate(toks):
        depth += _punct(tok, "( [") - _punct(tok, ") ]")
        if depth:
            continue
        if _op(tok, "CONNECTIVE", "if") or _op(tok, "CONNECTIVE", "refuse"):
            return None
        if _word(tok, _COPULAS):
            after = toks[j + 1 : j + 3]
            if after and _op(after[0], "CONNECTIVE", "not"):
                after = after[1:]
            if after and _is_value(after[0]):
                return j
    return None


def _anchor(toks: list) -> int | None:
    """The statement's outcome: its first outcome operator or result copula (pure)."""
    op = next((j for j, tok in enumerate(toks) if _op(tok, "OUTCOME")), None)
    copula = _copula_at(toks)
    found = [j for j in (op, copula) if j is not None]
    return min(found) if found else None


def _consequent(toks: list, ctx: _Ctx) -> str:
    """A consequent that names its own subject: ``the result is X``, ``return X``, ``raise E``, ``it is X``,
    ``it|[the] <input> is refused with E``."""
    cur = _Cursor(toks, ctx)
    if _op(cur.peek(), "CONNECTIVE", "then"):
        cur.take()
    tok = cur.peek()
    if _op(tok, "OUTCOME") and tok.value["subject"]:
        cur.take()
        out = _outcome(cur, tok.value["kind"])
    else:
        cur.skip_article()
        if not (_word(cur.peek(), frozenset({"it"})) or _noun(cur.peek(), ctx.inputs)):
            raise _Unread(cur.rest() or toks, _why(cur.rest(), "consequent_unattached"))
        cur.take()
        tok = cur.peek()
        if _op(tok, "OUTCOME") and not tok.value["subject"]:
            cur.take()
            out = _outcome(cur, tok.value["kind"])
        elif _word(tok, _COPULAS):
            cur.take()
            out = _outcome(cur, "returns")
        else:
            raise _Unread(cur.rest() or toks, _why(cur.rest(), "no_outcome"))
    cur.end()
    return out


def _if_first(toks: list, ctx: _Ctx) -> list:
    """``If <condition>, <consequent>``; without the comma, the consequent begins at an outcome naming its subject."""
    ctx.use(toks[0])
    comma = next((j for j, tok in enumerate(toks) if _punct(tok, ",")), None)
    if comma is None:
        comma = next((j for j, tok in enumerate(toks) if j > 1 and _op(tok, "OUTCOME") and tok.value["subject"]), None)
        ante, cons = (toks[1:comma], toks[comma:]) if comma is not None else (toks[1:], [])
    else:
        ctx.use(toks[comma])
        ante, cons = toks[1:comma], toks[comma + 1 :]
    if not cons:
        raise _Unread(toks, "antecedent_unattached")
    dnf = _conditions(ante, ctx)
    out = _consequent(cons, ctx)
    return [(conj, out, sign) for conj, sign in dnf]


def _otherwise_first(toks: list, ctx: _Ctx) -> list:
    """``Otherwise, <consequent>``: the consequent under the complement of the earlier rules."""
    ctx.use(toks[0])
    rest = toks[1:]
    if rest and _punct(rest[0], ","):
        ctx.use(rest[0])
        rest = rest[1:]
    if not rest:
        raise _Unread(toks, "antecedent_unattached")
    out = _consequent(rest, ctx)
    return [(conj, out, sign) for conj, sign in _complement(toks, ctx)]


def _trailing(rest: list, ctx: _Ctx, whole: list) -> list | None:
    """A condition after the outcome: ``if|when <condition>`` as DNF, ``otherwise`` as the complement, or None."""
    if not rest:
        return None
    if _op(rest[0], "CONNECTIVE", "if"):
        ctx.use(rest[0])
        return _conditions(rest[1:], ctx)
    if _op(rest[0], "CONNECTIVE", "otherwise") and len(rest) == 1:
        ctx.use(rest[0])
        return _complement(whole, ctx)
    raise _Unread(rest, _why(rest))


def _fronted(toks: list, k: int, ctx: _Ctx) -> list:
    """An outcome naming its own subject, with its condition before it (``At or below 0, the result is 'none'``) or
    after it (``the result is 'child' if …``). With neither, it is refused: never an unconditional fact. The outcome
    is read first, since it is what the statement asserts."""
    cur = _Cursor(toks[k:], ctx)
    out = _outcome(cur, cur.take().value["kind"])
    ante = toks[:k]
    if ante and _punct(ante[-1], ","):
        ctx.use(ante[-1])
        ante = ante[:-1]
    if not ante:
        dnf = _trailing(cur.rest(), ctx, toks)
        if dnf is None:
            raise _Unread(toks, "consequent_unattached")
        return [(conj, out, sign) for conj, sign in dnf]
    dnf = _conditions(ante, ctx)
    rest = cur.rest()
    if rest:
        raise _Unread(rest, "antecedent_twice" if _op(rest[0], "CONNECTIVE", "if") else _why(rest))
    return [(conj, out, sign) for conj, sign in dnf]


def _subject_item(toks: list, ctx: _Ctx) -> list:
    """One disjunct of a subject: an optional quantifier, a condition, an optional ``when <condition>``."""
    head = toks[0] if toks else None
    if _op(head, "QUANTIFIER"):
        scope = head.value["scope"]
        if scope == "complement":
            ctx.use(head)
            noun = toks[1:]
            if len(noun) > 1 or (noun and _noun(noun[0], ctx.inputs) is None):
                raise _Unread(toks, "subject_unread")
            ctx.use(*noun)
            return _complement(toks, ctx)
        if scope != "every":
            raise _Unread(toks, "quantifier")
        ctx.use(head)
        toks = toks[1:]
    when = next((j for j, tok in enumerate(toks) if _op(tok, "CONNECTIVE", "if")), None)
    if when is None:
        return _conditions(toks, ctx)
    ctx.use(toks[when])
    return _product(_conditions(toks[:when], ctx), _conditions(toks[when + 1 :], ctx), ctx, toks)


def _subject(toks: list, ctx: _Ctx) -> list:
    """A subject: one condition, or a list of them closed by ``or`` ("A, B, or C"), as DNF."""
    if not toks:
        raise _Unread(toks, "consequent_unattached")
    items, seps = _split(toks, lambda t: _punct(t, ",") or _op(t, "CONNECTIVE", "or"))
    ors = [sep for sep in seps if _op(sep, "CONNECTIVE", "or")]
    if seps and not ors:
        raise _Unread(toks, "unread")
    if ors and any(_split(item, lambda t: _op(t, "CONNECTIVE", "and"))[1] for item in items):
        raise _Unread(toks, "and_or_mixed")
    ctx.use(*seps)
    items = [item for item in items if item]
    return [disjunct for item in items for disjunct in _subject_item(item, ctx)]


def _predicated(toks: list, k: int, ctx: _Ctx) -> list:
    """``<subject> is <literal>`` or ``<subject> is refused with E``, optionally followed by ``if|when <condition>``."""
    dnf = _subject(toks[:k], ctx)
    cur = _Cursor(toks[k:], ctx)
    anchor = cur.take()
    out = _outcome(cur, anchor.value["kind"] if anchor.kind == "op" else "returns")
    after = _trailing(cur.rest(), ctx, toks)
    if after is not None:
        dnf = _product(dnf, after, ctx, toks)
    return [(conj, out, sign) for conj, sign in dnf]


def _statement(toks: list, ctx: _Ctx) -> list:
    """One statement as ``[(conjunction, outcome, sign word)]``, or ``_Unread``."""
    hedge = next((tok for tok in toks if _word(tok, _HEDGES)), None)
    if hedge is not None:
        raise _Unread(toks, "modal")
    if _op(toks[0], "CONNECTIVE", "if"):
        return _if_first(toks, ctx)
    if _op(toks[0], "CONNECTIVE", "otherwise"):
        return _otherwise_first(toks, ctx)
    k = _anchor(toks)
    if k is None:
        raise _Unread(toks, _why(toks, "no_outcome"))
    if _op(toks[k], "OUTCOME") and toks[k].value["subject"]:
        return _fronted(toks, k, ctx)
    return _predicated(toks, k, ctx)


# ── Sentences ────────────────────────────────────────────────────────────────────────────────────────────────────────


def _closes(chunk: list, open_if: bool) -> bool:
    """Whether a comma-separated chunk completes a statement: it states an outcome, and is not the continuation of an
    if-clause still waiting for its consequent (pure)."""
    if any(_op(tok, "OUTCOME") for tok in chunk):
        return True
    if open_if and _op(chunk[0], "CONNECTIVE") and chunk[0].value["kind"] in ("and", "or"):
        return False
    return _copula_at(chunk) is not None


def _and_split(chunk: list) -> list:
    """A chunk split at each ``and`` that joins two complete statements, as ``[(piece, the and before it | None)]``. An
    ``and`` after an if-clause may continue that clause, so it never splits there (pure)."""
    pieces, start, sep = [], 0, None
    for j, tok in enumerate(chunk):
        left = chunk[start:j]
        if not (_op(tok, "CONNECTIVE", "and") and left and _closes(left, False) and _closes(chunk[j + 1 :], False)):
            continue
        if any(_op(t, "CONNECTIVE", "if") for t in left):
            continue
        pieces.append((left, sep))
        start, sep = j + 1, tok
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


def _groups(body: list, ctx: _Ctx) -> list:
    """The body's statements: pieces gathered until one states an outcome. A leading ``and`` joins statements; pieces
    after the last outcome stay with the statement before them."""
    groups, current, open_if = [], None, False
    for piece, sep in _pieces(body):
        if not piece:
            continue
        if current is None:
            if sep is not None:
                ctx.use(sep)
            if groups and _op(piece[0], "CONNECTIVE", "and") and len(piece) > 1:
                ctx.use(piece[0])
                piece = piece[1:]
            current, open_if = list(piece), _op(piece[0], "CONNECTIVE", "if") or _op(piece[0], "CONNECTIVE", "refuse")
        else:
            current += [sep, *piece] if sep is not None else piece
        if _closes(piece, open_if):
            groups.append(current)
            current, open_if = None, False
    if current is not None:
        if groups and not any(_op(tok, "OUTCOME") or _word(tok, _COPULAS) for tok in current):
            groups[-1] += current
        else:
            groups.append(current)
    return groups


def _restated(toks: list, inputs: dict) -> tuple | None:
    """``(names, count, signed, stated type)`` when the sentence has exactly a type restatement's form, ``[both | all
    <number>] <input> [and <input>]… | inputs  is|are [a|an] [<sign>] <type noun>``, else None (pure)."""

    def at(k: int) -> _Tok | None:
        return toks[k] if k < len(toks) else None

    j, count = 0, None
    if _op(at(j), "QUANTIFIER") and at(j).value["scope"] in ("every", "count"):
        count, j = at(j).value.get("count"), j + 1
    if _word(at(j), frozenset(_NUMBER_WORDS)):
        count, j = _NUMBER_WORDS[at(j).value], j + 1
    j += _word(at(j), _ARTICLES)
    names = list(inputs) if _word(at(j), _ALL_INPUTS) else []
    j += bool(names)
    while not names or _op(at(j), "CONNECTIVE", "and"):
        j += bool(names)
        noun = _noun(at(j), inputs)
        if noun is None or noun[0] != "input":
            return None
        names.append(noun[1])
        j += 1
    if not _word(at(j), _COPULAS):
        return None
    j += 1 + _word(at(j + 1), frozenset({"a", "an"}))
    signed = _op(at(j), "SIGN")
    j += signed
    if j + 1 != len(toks) or not _word(at(j), frozenset(_TYPE_NOUNS)):
        return None
    return names, count, signed, _TYPE_NOUNS[at(j).value]


def _restatement(toks: list, ctx: _Ctx) -> bool:
    """Whether the sentence restates the declared types of inputs ("Ages are ints.", "Both inputs are integers."):
    set aside when it agrees with ``inputs``; refused when it disagrees, miscounts, or adds a sign (a domain)."""
    form = _restated(toks, ctx.inputs)
    if form is None:
        return False
    names, count, signed, stated = form
    if count is not None and count != len(names):
        raise _Unread(toks, "subject_count")
    if signed:
        raise _Unread(toks, "domain")
    if any(ctx.inputs[name] != stated for name in names):
        raise _Unread(toks, "type_mismatch")
    ctx.set_aside(toks, "type_restatement")
    return True


def _heading(heading: list, body_read: bool, body_refused: bool, ctx: _Ctx) -> None:
    """A heading before a colon is set aside only when the list after it was read and it holds nothing that could
    bear on the result: no operator, constant, exception, punctuation, hedge or excluding word. Beside a refused
    list it is moot, since the sentence is refused."""
    bears = [tok for tok in heading if tok.kind not in ("word", "param") or _word(tok, _HEDGES | _BEARING_WORDS)]
    if bears:
        ctx.refuse(heading, "heading_bears")
    elif body_refused:
        ctx.accounted.update(tok.i for tok in heading)
    elif body_read:
        ctx.set_aside(heading, "heading")
    else:
        ctx.refuse(heading, "heading_without_list")


def _sentence(toks: list, end: _Tok | None, ctx: _Ctx) -> None:
    """Read one sentence: its statements become entries, or refusals naming the unread span."""
    if end is not None and end.text == "?":
        ctx.refuse(toks or [end], "question")
        return
    try:
        if _restatement(toks, ctx):
            return
    except _Unread as unread:
        ctx.refuse(unread.toks, unread.why, toks)
        return
    colon = next((j for j, tok in enumerate(toks) if _punct(tok, ":")), None)
    heading, body = (toks[:colon], toks[colon + 1 :]) if colon is not None else ([], toks)
    if colon is not None:
        ctx.use(toks[colon])
    entries, refused = len(ctx.entries), len(ctx.refused)
    for group in _groups(body, ctx):
        _group(group, ctx)
    if heading:
        _heading(heading, len(ctx.entries) > entries, len(ctx.refused) > refused, ctx)


def _group(toks: list, ctx: _Ctx) -> None:
    """Read one statement into entries, or refuse it. A statement after a complement is refused: "anything else"
    already covered what it states, so the two would overlap."""
    complemented = ctx.complemented
    try:
        produced = _statement(toks, ctx)
    except _Unread as unread:
        ctx.refuse(unread.toks or toks, unread.why, toks)
        return
    if complemented:
        ctx.refuse(toks, "after_complement")
        return
    clause = ctx.text(toks)
    for conj, out, sign in produced:
        if not conj:
            ctx.refuse(toks, "consequent_unattached")
            return
    ctx.entries.extend((ctx.sentence, conj, out, sign, clause) for conj, out, sign in produced)


def _sentences(toks: list, ctx: _Ctx) -> list:
    """The tokens split into sentences at full stops, question and exclamation marks: ``[(tokens, end mark)]``."""
    out, cur = [], []
    for tok in toks:
        if _punct(tok, ". ? !"):
            ctx.use(tok)
            out.append((cur, tok))
            cur = []
        else:
            cur.append(tok)
    if cur:
        out.append((cur, None))
    return out


# ── The reading ──────────────────────────────────────────────────────────────────────────────────────────────────────


def _gate(toks: list, ctx: _Ctx) -> None:
    """The coverage gate: every token was read, set aside, or lies in a refused statement; any other run of tokens is
    refused, so a grammar path that skipped a word can never pass silently."""
    run: list = []
    for tok in [*toks, None]:
        if tok is not None and tok.i not in ctx.used and tok.i not in ctx.accounted:
            run.append(tok)
            continue
        if run:
            ctx.refuse(run, "unread_token")
        run = []


def _rule_id(outcome: str, sign: str | None, n: int) -> str:
    """A rule's id: its result when that is a name-like string, else its sign word, else ``r<n>`` (pure)."""
    kind, _, rest = outcome.partition(":")
    if kind == "returns":
        value = ast.literal_eval(rest)
        if isinstance(value, str) and _IDENT.fullmatch(value):
            return value
    return sign or f"r{n}"


def _premises(ctx: _Ctx) -> dict:
    """The entries as proposed premises in the contract's form, rules in prose order with unique ids."""
    rules, seen = [], set()
    for n, (_, conj, out, sign, clause) in enumerate(ctx.entries, 1):
        base = _rule_id(out, sign, n)
        rid, k = base, 2
        while rid in seen:
            rid, k = f"{base}_{k}", k + 1
        seen.add(rid)
        rules.append({"id": rid, "when": [list(c) for c in conj], "then": out, "clause": clause})
    results = list(dict.fromkeys(rule["then"] for rule in rules))
    return {"status": "proposed", "inputs": copy.deepcopy(ctx.inputs), "results": results, "rules": rules}


def _check_inputs(inputs: object) -> None:
    """A malformed ``inputs`` is the caller's fault, not the prose's: ValueError."""
    if not isinstance(inputs, dict) or not inputs:
        raise ValueError("inputs: a non-empty {name: type}")
    for name, spec in inputs.items():
        enum = isinstance(spec, dict) and set(spec) == {"enum"} and isinstance(spec["enum"], list) and spec["enum"]
        if not (isinstance(name, str) and _IDENT.fullmatch(name)) or not (spec in _INPUT_TYPES or enum):
            raise ValueError(f"inputs: {name!r}: {spec!r}")


def reading(prose: str, inputs: dict) -> dict:
    """The whole account of reading ``prose`` over ``inputs``: ``{"outcome", "premises", "refused", "non_bearing"}``
    (pure; see the module docstring)."""
    _check_inputs(inputs)
    ctx = _Ctx(prose, dict(inputs))
    toks = _tokens(prose, inputs)
    for n, (sentence, end) in enumerate(_sentences(toks, ctx)):
        ctx.sentence = n
        _sentence(sentence, end, ctx)
    _gate(toks, ctx)
    if not ctx.refused and not ctx.entries:
        ctx.refused.append((0, len(prose), "no_rule"))
    refused = [{"span": prose[s:e], "why": why} for s, e, why in sorted(dict.fromkeys(ctx.refused))]
    non_bearing = [{"span": prose[s:e], "why": why} for s, e, why in sorted(ctx.non_bearing)]
    if refused:
        return {"outcome": "refused", "premises": None, "refused": refused, "non_bearing": non_bearing}
    return {"outcome": "read", "premises": _premises(ctx), "refused": [], "non_bearing": non_bearing}


def read(prose: str, inputs: dict) -> tuple:
    """The brief's prose read into proposed premises over ``inputs`` (``{name: type}``), or the refusal."""
    account = reading(prose, inputs)
    if account["outcome"] == "read":
        return "read", account["premises"]
    return "refused", account["refused"]
