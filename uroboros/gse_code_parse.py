"""The reader's parse layer for conditions and outcomes (docs/BUILD_SPEC.md, 2C unit 9, L3 of the deterministic reader): tokens to the
tree of one condition or one outcome, after GSE's symbolic evaluator. A tree of operators over operands; each lexicon operator carries
its label, arity and sign set; NOT is a sign carried by the operand and never an operator; argument order and clause order stay
distinct; what cannot be read is left unread and named, never guessed and never partly read.

The target is what the intent language can state (terms.py, obligations.py): a comparison of a role with a literal or another role, a
range, a sign word, conditions joined by `and` or by `or` (never both), and an outcome that returns a value or raises (S15).

Frozen interface (2C unit 9, pure):
    Atom(token, entry): frozen; entry None for a literal, a role or a name.
    Op(label, operands, sign, span, signs): frozen. sign is +1 or -1 (NOT is never folded into the operand); signs is the entry's sign
        set, never narrowed ("at least 65" is {0, 1}); a range's signs is the sign each end adds.
    Unread(span, why): frozen; why is a name of gse_code_claims.WHYS.
    parse_condition(tokens, start, lexicon, frame) -> (Op | Unread, index after the condition).
    parse_outcome(tokens, start, lexicon, frame) -> (Op | Unread, index after the outcome).
Emptiness (`empty_condition`) is decided exactly only for a condition that compares one int role with number literals: the condition is
evaluated at each literal's floor plus -1, 0, 1 and 2, which covers every region of the integers the literals cut. A condition that
compares a role with another role, or holds a role of another sort, is never decided empty (not refused, not guessed).
Also public, for the sentence layer (unit 10): Reader, which answers where a clause starts and ends.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass
from fractions import Fraction

from uroboros import values
from uroboros.gse_code_lexicon import Entry, Lexicon
from uroboros.gse_code_tokens import Frame, Token

LITERAL_KINDS = ("NUMBER", "STRING", "BOOL", "NONE")
STOPS = (",", ";", ".", ":")
PREDICATE_ROLES = ("comparator", "sign", "range_from", "range_between", "negation")
CLAUSE_ROLES = ("outcome", "then", "complement")
LITERAL_SORT = {"STRING": "str", "BOOL": "bool", "NONE": "none"}
VALUE_KINDS = LITERAL_KINDS + ("INPUT",)  # what a copula may be followed by, for equality
EQUALITY_SIGNS = frozenset({0})


@dataclass(frozen=True)
class Atom:
    token: Token
    entry: Entry | None


@dataclass(frozen=True)
class Op:
    label: str
    operands: tuple
    sign: int
    span: tuple[int, int]
    signs: frozenset | None


@dataclass(frozen=True)
class Unread:
    span: tuple[int, int]
    why: str


def parse_condition(tokens: tuple[Token, ...], start: int, lexicon: Lexicon, frame: Frame) -> tuple[Op | Unread, int]:
    return Reader(tokens, lexicon, frame).condition(start)


def parse_outcome(tokens: tuple[Token, ...], start: int, lexicon: Lexicon, frame: Frame) -> tuple[Op | Unread, int]:
    return Reader(tokens, lexicon, frame).outcome(start)


class Reader:
    """The tokens, the lexicon and the frame, with the questions both layers ask: what entry is here, where does a clause start."""

    def __init__(self, tokens: tuple[Token, ...], lexicon: Lexicon, frame: Frame):
        self.tokens = tokens
        self.lexicon = lexicon
        self.frame = frame
        self.words = tuple(str(t.value) if t.kind == "WORD" else f"<{t.kind}>" for t in tokens)
        self.roles = dict(frame.roles)

    # ---- what is at a position ----

    def entry(self, i: int) -> tuple[Entry, int] | None:
        if i >= len(self.tokens):
            return None
        return self.lexicon.lookup(self.words, i, self.frame.registers)

    def length(self, i: int) -> int:
        found = self.entry(i)
        return 0 if found is None else found[1]

    def role(self, i: int) -> str | None:
        found = self.entry(i)
        if found is None or found[0].operator is None:
            return None
        return found[0].operator.role

    def label(self, i: int) -> str | None:
        found = self.entry(i)
        if found is None or found[0].operator is None:
            return None
        return found[0].operator.label

    def punct(self, i: int, texts: tuple[str, ...] = STOPS) -> bool:
        return i < len(self.tokens) and self.tokens[i].kind == "PUNCT" and self.tokens[i].text in texts

    def is_copula(self, i: int) -> bool:
        return self.role(i) == "copula"

    def outcome_head(self, i: int) -> tuple[Entry, int] | None:
        """The outcome entry at i, after the frame's own callable's name or a subject entry when one stands there, and the index after the head."""
        if i < len(self.tokens) and self.tokens[i].kind == "FUNCTION" and self.tokens[i].value == self.frame.path[-1]:
            found = self.entry(i + 1) if self.role(i + 1) == "outcome" else None
            return None if found is None else (found[0], i + 1 + found[1])
        if self.role(i) == "subject":
            i += self.length(i)  # a subject entry names this callable itself ("the function", "it")
            found = self.entry(i)
            return None if found is None or self.role(i) != "outcome" else (found[0], i + found[1])
        found = self.entry(i)
        if found is None or self.role(i) != "outcome":
            return None
        return found[0], i + found[1]

    def starts_outcome(self, i: int) -> bool:
        return self.outcome_head(i) is not None

    def starts_clause(self, i: int) -> bool:
        return self.starts_outcome(i) or self.label(i) == "IMPLIES" or self.role(i) in CLAUSE_ROLES

    def clause_end(self, i: int) -> int:
        """The index of the first boundary at or after i: the end, a stop, a linker, an outcome, or a connective before a clause."""
        while i < len(self.tokens):
            if self.punct(i) or self.starts_clause(i):
                return i
            found = self.entry(i)
            if found is not None and self.label(i) in ("AND", "OR") and self.starts_clause(i + found[1]):
                return i
            i += 1
        return i

    def span(self, a: int, b: int) -> tuple[int, int]:
        """The span of tokens a up to b (exclusive); an empty range is the zero-width span at a's start (or at the end)."""
        if not self.tokens:
            return (0, 0)
        if a >= len(self.tokens):
            end = self.tokens[-1].span[1]
            return (end, end)
        if b <= a:
            return (self.tokens[a].span[0], self.tokens[a].span[0])
        return (self.tokens[a].span[0], self.tokens[b - 1].span[1])

    def unread_at(self, i: int, a: int, b: int) -> Unread:
        """The refusal for what stands at i: a word outside the lexicon names itself; anything else is unparsed over a..b."""
        while i < len(self.tokens) and self.role(i) == "determiner" and self.length(i) and i + self.length(i) < len(self.tokens):
            i += self.length(i)  # a determiner no reference follows is not accounted for: the word after it is the one refused
        if i < len(self.tokens) and self.tokens[i].kind == "WORD" and self.entry(i) is None:
            return Unread(self.tokens[i].span, "unread_token")
        return Unread(self.span(a, b), "unparsed")

    # ---- conditions ----

    def condition(self, start: int) -> tuple[Op | Unread, int]:
        end = self.clause_end(self._after_reference(start))
        if start >= end:
            return Unread(self.span(start, end), "unparsed"), end
        arms: list[Op] = []
        connective: str | None = None
        subject: Atom | None = None
        i = start
        while True:
            arm, i = self._comparison(i, end, subject)
            if isinstance(arm, Unread):
                return arm, end
            arms.append(arm)
            subject = arm.operands[0]
            if i >= end:
                break
            label = self.label(i)
            if label not in ("AND", "OR"):
                return self.unread_at(i, i, end), end
            if connective not in (None, label):
                return Unread(self.span(start, end), "and_or_mixed"), end
            connective = label
            i += self.length(i)
        tree = arms[0] if len(arms) == 1 else Op(connective or "AND", tuple(arms), 1, self.span(start, end), None)
        if self._empty(tree):
            return Unread(self.span(start, end), "empty_condition"), end
        return tree, end

    def _after_reference(self, i: int) -> int:
        """The index after a reference (a parameter or the result) at i, else i: a condition's subject is not an outcome's start."""
        refer = _refer()
        ref = refer.input_reference(self, i, len(self.tokens)) or refer.result_reference(self, i, len(self.tokens))
        return i if ref is None else ref.next

    def _comparison(self, i: int, end: int, inherited: Atom | None) -> tuple[Op | Unread, int]:
        first = self._sign_first(i, end, inherited)
        if first is not None:
            return first
        start = i
        subject = None
        ref = _refer().input_reference(self, i, end)
        if ref is not None:
            subject, i = ref.atom, ref.next
        else:
            misplaced = _refer().misplaced(self, i, end)
            if misplaced is not None:
                return misplaced, end
        copula = i < end and self.is_copula(i)
        if copula:
            i += self.length(i)
        sign = 1
        if i < end and self.role(i) == "negation":
            sign = -1
            i += self.length(i)
        if copula and i < end and self.tokens[i].kind in VALUE_KINDS and self.role(i + 1) != "postfix_bound":
            return self._equality(start, i, end, subject, inherited, sign)
        return self._predicate(start, i, end, subject, inherited, sign)

    def _equality(self, start: int, i: int, end: int, subject: Atom | None, inherited: Atom | None, sign: int):
        """A copula followed directly by a value is equality (lead's decision, Q1): the comparison whose sign set is {0}, negated by `not`."""
        operand, j = self._operand(i, end, start)
        if isinstance(operand, Unread):
            return operand, j
        return self._finish(start, j, "COMPARE", subject, inherited, (operand,), None, sign, EQUALITY_SIGNS)

    def _sign_first(self, i: int, end: int, inherited: Atom | None) -> tuple[Op | Unread, int] | None:
        """`a negative age`: an optional determiner, a sign word, then the role it is about."""
        j = i + self.length(i) if i < end and self.role(i) == "determiner" else i
        if j >= end or self.role(j) != "sign":
            return None
        entry, length = self.entry(j)  # type: ignore[misc]
        j += length
        ref = _refer().input_reference(self, j, end)
        subject = None if ref is None else ref.atom
        if ref is not None:
            j = ref.next
        return self._finish(i, j, "SIGN", subject, inherited, (), entry, 1)

    def _predicate(self, start: int, i: int, end: int, subject: Atom | None, inherited: Atom | None, sign: int):
        if i >= end:
            return Unread(self.span(start, end), "unparsed"), i
        role = self.role(i)
        if role == "comparator":
            entry, length = self.entry(i)  # type: ignore[misc]
            operand, j = self._operand(i + length, end, start)
            if isinstance(operand, Unread):
                return operand, j
            return self._finish(start, j, "COMPARE", subject, inherited, (operand,), entry, sign)
        if role == "sign":
            entry, length = self.entry(i)  # type: ignore[misc]
            return self._finish(start, i + length, "SIGN", subject, inherited, (), entry, sign)
        if role in ("range_from", "range_between"):
            return self._range(start, i, end, subject, inherited, sign)
        if self.tokens[i].kind in LITERAL_KINDS and self.role(i + 1) == "postfix_bound":
            entry, length = self.entry(i + 1)  # type: ignore[misc]
            return self._finish(start, i + 1 + length, "COMPARE", subject, inherited, (Atom(self.tokens[i], None),), entry, sign)
        return self.unread_at(i, start, end), end

    def _operand(self, i: int, end: int, start: int) -> tuple[Atom | Unread, int]:
        if i >= end:
            return Unread(self.span(start, end), "unparsed"), end
        ref = _refer().input_reference(self, i, end)
        if ref is not None:
            return ref.atom, ref.next
        misplaced = _refer().misplaced(self, i, end)
        if misplaced is not None:
            return misplaced, end
        if self.tokens[i].kind in LITERAL_KINDS:
            return Atom(self.tokens[i], None), i + 1
        return self.unread_at(i, start, end), end

    def _range(self, start: int, i: int, end: int, subject: Atom | None, inherited: Atom | None, sign: int):
        entry, length = self.entry(i)  # type: ignore[misc]
        low, j = self._operand(i + length, end, start)
        if isinstance(low, Unread):
            return low, j
        link_entry = None
        if entry.operator.role == "range_from":  # type: ignore[union-attr]
            if self.role(j) != "range_link":
                return self.unread_at(j, start, end), end
            link_entry, link_length = self.entry(j)  # type: ignore[misc]
            j += link_length
        elif self.label(j) == "AND":
            j += self.length(j)
        else:
            return self.unread_at(j, start, end), end
        high, j = self._operand(j, end, start)
        if isinstance(high, Unread):
            return high, j
        stated = link_entry.operator.signs if link_entry is not None else None  # type: ignore[union-attr]
        if j < end and self.role(j) == "inclusivity":
            word, word_length = self.entry(j)  # type: ignore[misc]
            if stated is not None and word.operator.signs != stated:  # type: ignore[union-attr]
                return Unread(self.span(start, j + word_length), "unparsed"), j + word_length
            stated = word.operator.signs  # type: ignore[union-attr]
            j += word_length
        if stated is None:
            return Unread(self.span(start, j), "range_unspecified"), j
        return self._finish(start, j, "BETWEEN", subject, inherited, (low, high), None, sign, stated)

    def _finish(self, start: int, j: int, label: str, subject: Atom | None, inherited: Atom | None, rest: tuple,
                entry: Entry | None, sign: int, signs: frozenset | None = None):
        """Resolve the subject, check the sorts, and build the Op over tokens start..j."""
        span = self.span(start, j)
        resolved = subject or inherited or self._implicit(start, rest)
        if isinstance(resolved, Unread):
            return Unread(span, resolved.why), j
        if not self._sorts_agree(label, resolved, rest):
            return Unread(span, "type_mismatch"), j
        if signs is None:
            signs = entry.operator.signs if entry is not None and entry.operator is not None else None
        return Op(label, (resolved,) + rest, sign, span, signs), j

    def _implicit(self, start: int, rest: tuple) -> Atom | Unread:
        """The one input whose sort fits the operands, when the comparison names no subject and none stands before it."""
        fits = [name for name in self.frame.inputs if all(_agree(self.roles.get(name), self._sort(x)) for x in rest)]
        if len(fits) == 1:
            at = self.tokens[start].span[0] if start < len(self.tokens) else (self.tokens[-1].span[1] if self.tokens else 0)
            return Atom(Token("", "INPUT", (at, at), fits[0]), None)
        return Unread((0, 0), "subject_unread" if not fits else "subject_ambiguous")

    def _sort(self, atom: Atom) -> str | None:
        token = atom.token
        if token.kind == "INPUT":
            sort = self.roles.get(str(token.value))
        elif token.kind == "NUMBER":
            sort = "float" if isinstance(token.value, Fraction) else "int"
        else:
            sort = LITERAL_SORT.get(token.kind)
        return sort if sort in values.SORTS else None

    def _sorts_agree(self, label: str, subject: Atom, rest: tuple) -> bool:
        left = self._sort(subject)
        if label == "SIGN":
            return left is None or left in ("int", "float")
        return all(_agree(left, self._sort(x)) for x in rest)

    # ---- decided emptiness, over the integers, for comparisons with literals only ----

    def _empty(self, tree: Op) -> bool:
        leaves = list(_leaves(tree))
        if any(not self._decidable(leaf) for leaf in leaves):
            return False
        names = sorted({str(leaf.operands[0].token.value) for leaf in leaves})
        candidates = [_candidates([leaf for leaf in leaves if leaf.operands[0].token.value == name]) for name in names]
        return not any(_holds(tree, dict(zip(names, point))) for point in itertools.product(*candidates))

    def _decidable(self, leaf: Op) -> bool:
        subject = leaf.operands[0]
        if self.roles.get(str(subject.token.value)) != "int":
            return False
        return all(x.token.kind == "NUMBER" for x in leaf.operands[1:])

    # ---- outcomes ----

    def outcome(self, start: int) -> tuple[Op | Unread, int]:
        head = self.outcome_head(start)
        if head is None:
            end = self.clause_end(start + 1)
            return self.unread_at(start, start, end), end
        entry, i = head
        end = self.clause_end(i)
        if not self.frame.result_role:
            return Unread(self.span(start, end), "no_outcome"), end
        label = entry.operator.label  # type: ignore[union-attr]
        signs = entry.operator.signs  # type: ignore[union-attr]
        sign = -1 if signs == frozenset({-1}) else 1
        if label == "RAISE":
            return self._raise(start, i, end, sign, signs)
        return self._return(start, i, end, sign, signs)

    def _raise(self, start: int, i: int, end: int, sign: int, signs: frozenset | None) -> tuple[Op | Unread, int]:
        if i < len(self.tokens) and self.tokens[i].kind == "EXCEPTION":
            return Op("RAISE", (Atom(self.tokens[i], None),), sign, self.span(start, i + 1), signs), i + 1
        return Unread(self.span(start, end), "unparsed"), end

    def _return(self, start: int, i: int, end: int, sign: int, signs: frozenset | None) -> tuple[Op | Unread, int]:
        operand, j = self._operand(i, end, start)
        if isinstance(operand, Unread):
            return operand, j
        if not _agree(self.roles.get(self.frame.result_role), self._sort(operand)):
            return Unread(self.span(start, j), "type_mismatch"), j
        return Op("RETURN", (operand,), sign, self.span(start, j), signs), j


def _refer():
    """gse_code_refer, imported when used: it takes Atom from this module."""
    from uroboros import gse_code_refer
    return gse_code_refer


def _agree(left: str | None, right: str | None) -> bool:
    """The sorts of the two sides agree as proposal_expr's type check says: equal, or an int against a float."""
    if left is None or right is None or left == right:
        return True
    return {left, right} == {"int", "float"}


def _leaves(tree: Op):
    if tree.label in ("AND", "OR"):
        for arm in tree.operands:
            yield from _leaves(arm)
    else:
        yield tree


def _constants(leaf: Op) -> list[int | Fraction]:
    consts = [x.token.value for x in leaf.operands[1:]]
    return consts if leaf.label != "SIGN" else [0]


def _candidates(leaves: list[Op]) -> list[int]:
    points = {math.floor(c) + d for leaf in leaves for c in _constants(leaf) for d in (-1, 0, 1, 2)}
    return sorted(points)


def _relation(x: int, c: int | Fraction) -> int:
    return (x > c) - (x < c)


def _holds(tree: Op, point: dict[str, int]) -> bool:
    if tree.label == "AND":
        return all(_holds(arm, point) for arm in tree.operands)
    if tree.label == "OR":
        return any(_holds(arm, point) for arm in tree.operands)
    x = point[str(tree.operands[0].token.value)]
    signs = tree.signs or frozenset()
    if tree.label == "BETWEEN":
        low, high = (a.token.value for a in tree.operands[1:])
        inside = _relation(x, low) in ({0, 1} if 0 in signs else {1}) and _relation(x, high) in ({-1, 0} if 0 in signs else {-1})
        return inside == (tree.sign == 1)
    constant = 0 if tree.label == "SIGN" else tree.operands[1].token.value
    return (_relation(x, constant) in signs) == (tree.sign == 1)
