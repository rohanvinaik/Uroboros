"""The reader's sentence layer (docs/BUILD_SPEC.md, 2C unit 10, L3 of the deterministic reader): the conditions and outcomes of unit 9 to
statements, by the linkers `if`, `when`, `otherwise`, `then` and a fronted condition.

A sentence is an optional heading before a colon, then statements joined by commas, semicolons and `and`. A statement is
`<outcome> if|when <condition>`, `If|When <condition>, <outcome>`, a fronted condition `<condition>, <outcome>`, or
`Otherwise, <outcome>`. An outcome with no condition is a statement of its own (2R unit 1; the claims layer commits it under `Lit(True)`:
INTENT_LANGUAGE.md, A raise), an `if` clause with no outcome is
`antecedent_unattached`, two `if` clauses on one outcome are `antecedent_twice`. A type restatement `<role> is|are [not] <type>` (roles copula, negation, type of the lexicon) is a statement of its own: a `Clause("type")`
over an `Op("TYPE", (role atom, type atom), sign, span, None)`, the type atom's entry carrying the sort it stands for (unit 7); unit 12
sets it aside or refuses it by comparing that sort with the role's declared sort. A condition or an outcome that unit 9 refuses passes its
own name through, over its own span: the sentence is never partly read, so the first refusal is the sentence's.

Frozen interface (2C unit 10, pure):
    Clause(kind, parts, span): frozen; kind is "statement", "condition", "consequent", "otherwise", "heading", "type" or "state" (the third
        register's, Phase 2M unit 14: parts are gse_code_state.StateItems); parts are the Ops read.
    Linked(linker, clauses, span): frozen; linker is "IMPLIES", "OTHERWISE", "AND" or "OR".
    parse_sentence(tokens, lexicon, frame) -> Linked | Clause | Unread: one tree per sentence. A sentence's span runs from its first
        token to its final stop when it has one.
"""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass

from uroboros.gse_code_lexicon import Lexicon
from uroboros.gse_code_parse import VALUE_KINDS, Atom, Op, Reader, Unread
from uroboros.gse_code_tokens import Frame, Token


@dataclass(frozen=True)
class Clause:
    kind: str
    parts: tuple
    span: tuple[int, int]


@dataclass(frozen=True)
class Linked:
    linker: str
    clauses: tuple
    span: tuple[int, int]


def _refer():
    """gse_code_refer, imported when used (it takes Atom from gse_code_parse)."""
    from uroboros import gse_code_refer
    return gse_code_refer


def parse_sentence(tokens: tuple[Token, ...], lexicon: Lexicon, frame: Frame) -> Linked | Clause | Unread:
    if not tokens:
        return Unread((0, 0), "unparsed")
    from uroboros import gse_code_state  # here: gse_code_state takes Clause from this module
    state = gse_code_state.parse_state(tokens, lexicon, frame)  # the third register, only where the frame names it (Phase 2M, unit 14)
    if state is not None:
        return state
    return _Sentence(Reader(tokens, lexicon, frame)).read()


class _Sentence:
    def __init__(self, reader: Reader):
        self.r = reader
        self.n = len(reader.tokens)

    def read(self) -> Linked | Clause | Unread:
        heading, i = self._heading()
        if isinstance(heading, Unread):
            return heading
        if heading is not None and self._finished(i):
            return heading
        trees, i = self._statements(i)
        if isinstance(trees, Unread):
            return trees
        if self.r.punct(i, (".",)):
            i += 1
        if i < self.n:
            return self.r.unread_at(i, i, self.n)
        if heading is not None:
            trees = [heading] + trees
        return self._close(trees, self.r.span(0, i)[1])

    def _close(self, trees: list, end: int) -> Linked | Clause:
        """One tree, or an AND of several, its span running from the sentence's first token to `end`."""
        if len(trees) == 1:
            return dataclasses.replace(trees[0], span=(trees[0].span[0], end))
        return Linked("AND", tuple(trees), (trees[0].span[0], end))

    def _finished(self, i: int) -> bool:
        return i >= self.n or (self.r.punct(i, (".",)) and i + 1 >= self.n)

    def _heading(self) -> tuple[Clause | Unread | None, int]:
        colon = next((i for i in range(self.n) if self.r.punct(i, (":",))), None)
        if colon is None:
            return None, 0
        if all(t.kind == "WORD" and self.r.entry(i) is None for i, t in enumerate(self.r.tokens[:colon])) and colon > 0:
            return Clause("heading", (), self.r.span(0, colon)), colon + 1
        return Unread(self.r.span(0, colon), "unparsed"), colon

    def _statements(self, i: int) -> tuple[list | Unread, int]:
        trees: list = []
        condition: Clause | None = None  # the condition of the statement before, carried by a comma or `and` (the lead, 2026-12-07)
        while True:
            tree, i = self._statement(i)
            if isinstance(tree, Unread):
                return tree, i
            tree = self._under(tree, condition)
            condition = tree.clauses[0] if isinstance(tree, Linked) and tree.linker == "IMPLIES" else None
            trees.append(tree)
            nxt = self._join(i)
            if nxt is None:
                return trees, i
            i, carried = nxt
            condition = condition if carried else None

    def _under(self, tree: Linked | Clause, condition: Clause | None) -> Linked | Clause:
        """A statement with an outcome and no condition of its own, after a comma or `and` that carries a condition, is under that condition."""
        if condition is None or not isinstance(tree, Clause) or tree.kind != "statement":
            return tree
        (outcome,) = tree.parts
        return Linked("IMPLIES", (condition, Clause("consequent", (outcome,), outcome.span)), tree.span)

    def _join(self, i: int) -> tuple[int, bool] | None:
        """The index of the next statement when a comma, a semicolon or `and` joins one to the one before, and whether the join carries the
        condition of the statement before (a comma or `and` does, a semicolon does not); else None."""
        carried = True
        if self.r.punct(i, (",", ";")):
            carried = not self.r.punct(i, (";",))
            i += 1
            if self.r.label(i) == "AND":
                i += self.r.length(i)
        elif self.r.label(i) == "AND":
            i += self.r.length(i)
        else:
            return None
        return None if self._finished(i) else (i, carried)

    # ---- one statement ----

    def _statement(self, i: int) -> tuple[Linked | Clause | Unread, int]:
        typed = self._type(i)
        if typed is not None:
            return typed
        if self.r.role(i) == "complement":
            return self._otherwise(i)
        if self.r.label(i) == "IMPLIES":
            return self._fronted(i, i + self.r.length(i))
        if self.r.starts_outcome(i):
            return self._outcome_first(i)
        if starts_precondition(self.r, i):
            return self._precondition(i)
        if _refer().result_reference(self.r, i, self.n) is not None:
            failed, j = self.r.outcome(i)  # a statement that opens with the result is an outcome that failed: its refusal names the word
            if isinstance(failed, Unread):
                return failed, j
        return self._fronted(i, i)

    def _type(self, i: int) -> tuple[Clause, int] | None:
        """`<role> is|are [not] <type>` at i (a parameter, or the result: 2R unit 5), or None when the tokens there are not one."""
        refer = _refer()
        ref = refer.input_reference(self.r, i, self.n) or refer.result_reference(self.r, i, self.n)
        if ref is None or not self.r.is_copula(ref.next):
            return None
        j = ref.next + self.r.length(ref.next)
        sign = 1
        if self.r.role(j) == "negation":
            sign, j = -1, j + self.r.length(j)
        found = self.r.entry(j)
        if found is None or self.r.role(j) != "type" or found[0].operator is None or found[0].operator.sort is None:
            return None
        end = j + found[1]
        words = self.r.tokens[j:end]
        type_token = Token(" ".join(t.text for t in words), "WORD", self.r.span(j, end), " ".join(found[0].form))
        span = self.r.span(i, end)
        op = Op("TYPE", (ref.atom, Atom(type_token, found[0])), sign, span, None)
        return Clause("type", (op,), span), end

    def _otherwise(self, i: int) -> tuple[Linked | Unread, int]:
        start = i
        i += self.r.length(i)
        if self.r.punct(i, (",",)):
            i += 1
        outcome, j = self.r.outcome(i)
        if isinstance(outcome, Unread):
            return outcome, j
        clause = Clause("otherwise", (outcome,), self.r.span(start, j))
        return Linked("OTHERWISE", (clause,), self.r.span(start, j)), j

    def _fronted(self, start: int, at: int) -> tuple[Linked | Unread, int]:
        """`If|When <condition>, <outcome>` (start is the linker) or a fronted `<condition>, <outcome>` (start is the condition)."""
        condition, j = self.r.condition(at)
        if isinstance(condition, Unread):
            return condition, j
        condition_end = j
        if self.r.punct(j, (",",)):
            j += 1
        if self.r.role(j) == "then":
            j += self.r.length(j)
        if self._finished(j) or self.r.punct(j, (";", ",")):
            return Unread(self.r.span(start, condition_end), "antecedent_unattached"), j
        if self.r.label(j) == "IMPLIES":
            return self._twice(start, j), j
        outcome, k = self.r.outcome(j)
        if isinstance(outcome, Unread):
            return outcome, k
        if self.r.label(k) == "IMPLIES":
            return self._twice(start, k), k
        return self._implies(condition, outcome, start, k), k

    def _outcome_first(self, start: int) -> tuple[Linked | Clause | Unread, int]:
        outcome, j = self.r.outcome(start)
        if isinstance(outcome, Unread):
            return outcome, j
        if self.r.label(j) != "IMPLIES":
            return self._without_condition(outcome, j), j
        condition, k = self.r.condition(j + self.r.length(j))
        if isinstance(condition, Unread):
            return condition, k
        if self.r.label(k) == "IMPLIES":
            return self._twice(start, k), k
        return self._implies(condition, outcome, start, k), k

    def _precondition(self, i: int) -> tuple[Clause | Unread, int]:
        """`<input> [copula] <modal> [negation] [copula] <predicate>` (2R unit 5a): a statement over a parameter alone, committed by the claims layer."""
        found = _precondition(self.r, i)
        assert found is not None  # starts_precondition holds
        op, j = found
        if isinstance(op, Unread):
            return op, j
        if j < self.n and not self.r.punct(j) and self.r.label(j) not in ("AND", "OR"):
            return self.r.unread_at(j, j, self.n), j
        return Clause("precondition", (op,), op.span), j

    def _without_condition(self, outcome: Op, j: int) -> Clause | Unread:
        """A statement with an outcome and no condition (2R unit 1): the outcome alone, whatever it is. Only a stop or an `and`/`or` may follow."""
        if j < self.n and not self.r.punct(j) and self.r.label(j) not in ("AND", "OR"):
            return self.r.unread_at(j, j, self.n)
        return Clause("statement", (outcome,), outcome.span)

    def _implies(self, condition: Op, outcome: Op, start: int, end: int) -> Linked:
        clauses = (Clause("condition", (condition,), condition.span), Clause("consequent", (outcome,), outcome.span))
        return Linked("IMPLIES", clauses, self.r.span(start, end))

    def _twice(self, start: int, second: int) -> Unread:
        """Two antecedents on one outcome: the span runs from the first linker to the end of the second condition."""
        at = second + self.r.length(second)
        return Unread(self.r.span(start, self.r.clause_end(at)), "antecedent_twice")


# ---- 2R unit 5a: a modal sentence over a parameter alone ----

def _precondition_head(reader: Reader, i: int):
    """(the subject's reference, the index after [copula] modal, whether a copula was said) for a parameter followed by a modal, else None."""
    refer = _refer()
    ref = refer.input_reference(reader, i, len(reader.tokens))
    if ref is None:
        return None
    j, copula = ref.next, reader.is_copula(ref.next)
    if copula:
        j += reader.length(j)
    if reader.role(j) != "modal":
        return None
    return ref, j + reader.length(j), copula


def starts_precondition(reader: Reader, i: int) -> bool:
    return _precondition_head(reader, i) is not None


def _precondition(reader: Reader, start: int) -> tuple[Op | Unread, int] | None:
    head = _precondition_head(reader, start)
    if head is None:
        return None
    ref, j, copula = head
    n = len(reader.tokens)
    negations = 0
    if reader.role(j) in ("negation", "outcome_negation"):
        negations, j = 1, j + reader.length(j)
    if reader.is_copula(j):
        copula, j = True, j + reader.length(j)
    if j < n and reader.role(j) in ("negation", "outcome_negation"):
        negations, j = negations + 1, j + reader.length(j)
    end = reader.clause_end(j)
    if negations > 1 or j >= end:
        return Unread(reader.span(start, end), "unparsed"), end
    sign = -1 if negations else 1
    if copula and reader.tokens[j].kind in VALUE_KINDS and reader.role(j + 1) != "postfix_bound":
        return reader._equality(start, j, end, ref.atom, None, sign)
    return reader._predicate(start, j, end, ref.atom, None, sign)
