"""uroboros.semantics.claims — L5, propositions, the commitment gate for briefs, claim keys (docs/ARCHITECTURE.md,
item 11).

GSE's narrative gate commits neither a deontic MUST nor a refusal, which is how its conditionals became facts. For
briefs:

Claim       ``Claim(predicate, commitment, span, provenance)``: ``commitment`` one of
            ``obligation`` (a MUST, or a plain statement of what the function does) ·
            ``negated_obligation`` (a refusal, MUST NOT) ·
            ``rule`` (a Conditional: committed as a rule, neither arm committed alone) ·
            ``domain`` (what the inputs are: a type or sign sentence) ·
            ``non_bearing`` (a heading or type restatement that agrees; listed) ·
            ``abstained`` · ``unresolved`` (hand-backs, never obligations); ``provenance`` (added with the integrator,
            2026-11-12) a dict of the words that name the claim, not its meaning (``{"sign": "negative"}``: the sign
            word that names a rule whose result cannot), never part of its key.
claims(trees, frame) -> list     every tree's claims, in order; an Unread becomes ``unresolved`` with its span. This
                                 layer resolves a complement ("otherwise", "anything else"): it holds the document's
                                 state, the earlier rules and refusals a complement's scope and refusal depend on.
claim_key(claim) -> str          ``"code.claim/1:" + sha256`` of the canonical predicate: two briefs needing different
                                 contracts must never share one (argument swap, clause order); one meaning, one key
                                 ("a negative age" and "an age below 0").

The first register's claims, ported from ``uroboros.harness.brief``. This layer walks each sentence's tree in order,
as the brief reader read it, and makes every check the parse could not: an operator's meaning (``operators``), whose
input a subjectless condition is about, whether each constant fits its input's type, whether a condition can hold,
and the scope of a complement ("otherwise", "anything else"), which is what the earlier rules leave and so needs them.
The first failure met, a parse Unread or one of these, refuses the statement. A heading is judged after its list, and
the coverage gate's runs after every sentence, as the brief reader did.

What each claim is, in the first register:

    rule          one disjunct of a read statement: ``Conditional(Conjunction(comparisons), Outcome | Refusal)``,
                  ``span`` the statement's. A conditional is committed as a rule, never an arm alone: an outcome with
                  no readable condition is refused (``consequent_unattached``), never a fact.
    unresolved    a refusal: ``predicate`` the ``parse.Unread(span, why)`` naming the refused span and its code.
    non_bearing   ``predicate`` None for a heading set aside, a TypeAssertion (or a Conjunction of them) for a type
                  restatement that agrees with the declared inputs.

A sign word gives a rule its id when its result cannot ("negative"), but a predicate holds no words: "a negative age"
and "an age below 0" are one claim, and the word is the claim's ``provenance``.

The registers beyond the first, each read only where ``frame["registers"]`` names it (``lexicon.registers``):

    two_inputs    a comparison whose operand is another input ("at or below the allowance") is a Comparison of two
                  Vars, and its statement a rule claim like any other (emit makes it a relation). Two rules decide
                  what it is about, and only these: an input operand is never its own subject (a subjectless
                  comparison binds the one other input of the operand's kind, else ``subject_ambiguous``); and the
                  operand may be a word the brief puts right after one input ("the included allowance", in
                  ``parse``). Two inputs are compared only when their kinds are, an ordering only between numbers
                  (``constant_type``). Satisfiability is judged pair by pair (``empty_condition``); what such a rule
                  leaves is not read yet (``complement_of_relation``). Outside the register it is the brief reader's
                  ``operand_not_constant``, at the same point of the walk.
    domains       a type sentence with a sign ("Both inputs are nonnegative integers"), as a whole sentence or among
                  statements ("…; basis points are nonnegative integers"), is a ``domain`` claim: a Conjunction of each
                  input's comparison with zero, after the count and the types are checked as for any restatement.
                  Outside the register it is the brief reader's ``domain`` refusal (or ``no_outcome`` among
                  statements, where the brief reader does not look for one).
    arithmetic    an outcome may be a term (``Arithmetic``, a count's ``sum``, an input), its inputs typed: inside
                  arithmetic, numbers only (``constant_type``). Under a condition it is a rule claim like any other;
                  with no condition, a term defining the value everywhere ("Return the number of used units above the
                  included allowance") is an ``obligation``, a plain statement of what the function does. A literal
                  with no condition stays the first register's ``consequent_unattached``: never a fact.
    apply         a term may apply a declared function, ``Apply(f, args)``, read through f's own premises; and "f
                  refuses x" is a condition, ``TypeAssertion(Apply(f, (x,)), "RAISE")`` (``Negation`` of it for "does
                  not refuse"), held whole in a rule: never normalised, its satisfiability not judged (vacuous, never
                  wrong), and what such a rule leaves not read yet (``complement_of_relation``). Outside the register
                  an application is ``outcome_not_literal`` and a refusal ``subject_unread``, the first register's.
    transforms    a length ("exactly ten characters": ``len(x)`` compared), a character in or out ("without '='":
                  ``Membership``), an end character ("the last character of x": ``Index``), the library transforms
                  ("with every hyphen removed", "stripped of surrounding spaces", "in lowercase") and ANY over the lines
                  of a text ("f refuses any line of text") are held whole in a rule, like a refusal. A length or a
                  character in or out is about the input named, carried, or bound for "anything that …": the one input
                  that has a length (else ``subject_ambiguous`` or ``subject_type``; a number is ``constant_type``).
                  The parse reads none of them outside the register, so the brief reader's codes stand there.
    discourse     GSE's paragraph scale: what one sentence names, read where another uses it. A definition ("The exact
                  portion is …") is collected before any statement is read, so a reference may precede it; a
                  reference resolves only to exactly one antecedent by type and position: "it" to the definition
                  before it in its sentence, else in the nearest sentence before that holds one; a noun phrase to the
                  definition of that name, else the one whose head noun it shares ("the portion", "the exact
                  portion"), its "of <input>" modifiers read by that definition. A procedure's step ("Removes every
                  hyphen from text and returns …") is "the result" in its statement. "<x>, in integer <units>" is x
                  rounded by the brief's own rounding sentence for it, its tie rule stated ("round it to the nearest
                  cent, and when it is exactly halfway … round away from zero"), its examples checked. A condition on
                  what a declared function gives holds only where the function does not refuse. Every binding is the
                  claim's provenance (``{"bound": {"portion": "exact portion", …}}``). Once the brief is read, a
                  definition or rounding sentence some statement used is set aside (``definition``, ``rounding``);
                  one none used is refused, and one called exact whose term is not is ``exact_inexact``: exact is
                  the exact rational value, a term built from int constants and int inputs by ``+ - * /`` and
                  negation (so "/ 10000 / 2" is), never ``//``, ``%``, ``floor``, a rounding, or a float or
                  non-number constant or input. Three sentence kinds are read by a
                  check, never assumed, and bear nothing
                  of their own: a permission ("Amounts may be negative (refunds)", "can be larger than a float
                  represents exactly") is set aside as ``permission`` only when the domain the brief states allows it,
                  its subject the one input it names (else ``permission_conflict``); a unit equation ("One basis point
                  is 1/100 of a percent, so 10000 basis points is the whole amount") is set aside as ``unit`` only when
                  its numbers agree, its unit is an input "at a rate of" which a definition is used, the whole binds
                  the input its noun names only as the one other input of the unit's type (else
                  ``anaphor_ambiguous``, ``{"competing": {"the whole amount": [...]}}`` recorded), and every definition
                  over exactly those two inputs gives the whole at that many units (else ``unit_inconsistent``); "the result must be exact" is an
                  ``obligation``, ``TypeAssertion(Var("result"), "int")`` (an int, never a bool), and how it is
                  computed ("integer arithmetic only, never a float") is ``abstained`` with ``{"held_by": HELD_BY}``,
                  which the premises cannot observe. "<f> refuses exactly those" binds "those" to the one text the
                  brief speaks of before it, an input or an earlier step over one; with more it is refused
                  (``anaphor_ambiguous``, ``{"competing": {"those": [...]}}`` recorded).

How a reading is checked (docs/ARCHITECTURE.md, item 11): a reading counts only when it agrees with the author's
premises. A whole brief's reading agrees when, over each side's derived teaching sample, the other side's premises
contradict none of its points, both ways, and it decides some of them. A sentence that states part of a function
agrees where it speaks: wherever its own condition holds, the authored premises give its outcome, and wherever its
condition does not hold it is silent, so neither the closure of a whole brief nor another sentence's refusal counts
against it. A reading that disagrees is a refusal, never a guess.

Refusal codes beyond the first register's (``uroboros.harness.brief``'s, which every register keeps):

    complement_of_relation   two_inputs: a complement ("otherwise") of rules that compare two inputs, not yet read
    division_inexact         arithmetic (emit): a term holding exact division, which no relation builtin computes
                             exactly; refused, never rounded
    definition_unused        discourse: a definition (or a rounding sentence) no statement uses, refused rather than
                             set aside, since it may be the author's missing link
    reference_unresolved     discourse: a reference no definition answers
    anaphor_ambiguous        discourse: a reference more than one antecedent fits
    reference_mismatch       discourse: a reference "of" an input its definition does not read
    rounding_unstated        discourse: whole units of a term the brief gives no rounding, or no tie rule, for
    example_contradicts      discourse: a rounding's example its stated tie rule does not give
    permission_conflict      discourse: a permission the stated domain does not allow
    unit_inconsistent        discourse: a unit equation whose numbers, input or whole disagree with the formula it
                             restates
    exact_inexact            discourse: a definition the brief calls exact ("The exact portion is …") whose term is
                             not the exact rational value: anything but int constants and int inputs under ``+ - * /``
                             and negation (``//``, ``%``, ``floor``, a rounding, a float or non-number operand)
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math
import operator
from fractions import Fraction

from uroboros.semantics import lexicon, operators, parse, tokens
from uroboros.semantics.parse import Clause, Linked, Op, Unread
from uroboros.semantics.predicates import (
    OPERAND_FIELDS,
    Apply,
    Arithmetic,
    Comparison,
    Conditional,
    Conjunction,
    Equality,
    Index,
    Interval,
    Literal,
    Membership,
    Negation,
    Outcome,
    Quantified,
    TypeAssertion,
    Var,
    canonical,
    literal_type,
)


@dataclasses.dataclass(frozen=True)
class Claim:
    predicate: object
    commitment: str
    span: tuple
    provenance: dict = dataclasses.field(default_factory=dict)


KEY_VERSION = "code.claim/1"
_NEGATED = {"<": ">=", "<=": ">", ">": "<=", ">=": "<", "==": "!=", "!=": "=="}
_ORDERING = frozenset({"<", "<=", ">", ">="})
_SIGNS = {"<": frozenset({-1}), "<=": frozenset({-1, 0}), ">": frozenset({1}), ">=": frozenset({0, 1}), "==": frozenset({0}), "!=": frozenset({-1, 1})}
_OP = {signs: op for op, signs in _SIGNS.items()}
_MAX_COMPLEMENT = 256  # conjunctions a complement may expand to before it refuses
HOLDS = "holds"  # a condition held whole (apply: "f refuses x"), ``["", HOLDS, predicate]``: kept, never normalised


class _Refused(Exception):
    """A statement refused: the span named (None for the statement's own) and the code."""

    def __init__(self, span: tuple | None, why: str):
        super().__init__(why)
        self.span, self.why = span, why


@dataclasses.dataclass
class _State:
    """One reading's state: what was read so far (its rules, by sentence), refused, set aside and claimed."""

    inputs: dict
    registers: frozenset = frozenset()
    entries: list = dataclasses.field(default_factory=list)  # (sentence, conjunction, outcome, sign word)
    refused: list = dataclasses.field(default_factory=list)
    out: list = dataclasses.field(default_factory=list)
    sentence: int = 0
    complemented: bool = False  # a complement was taken: it covers everything after it too
    definitions: list = dataclasses.field(default_factory=list)  # discourse: the brief's named definitions
    roundings: list = dataclasses.field(default_factory=list)  # discourse: its rounding instructions
    bound: dict = dataclasses.field(default_factory=dict)  # discourse: what the statement being read resolved
    local: dict = dataclasses.field(default_factory=dict)  # discourse: a procedure's step, "the result", in its statement
    rated: set = dataclasses.field(default_factory=set)  # discourse: the inputs a resolved reference is "of" or "at a rate of"
    checked: list = dataclasses.field(default_factory=list)  # discourse: permissions and unit equations, judged at the end
    steps: list = dataclasses.field(default_factory=list)  # discourse: each procedure's step, (its parse tree, sentence)

    def claim(self, claim: Claim) -> None:
        self.out.append(claim)

    def refuse(self, span: tuple, why: str, provenance: dict | None = None) -> None:
        self.refused.append((span, why))
        self.claim(Claim(Unread(span, why), "unresolved", span, provenance or {}))


# ── Types and binding ────────────────────────────────────────────────────────────────────────────────────────────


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
    kind = literal_type(value)
    return "num" if kind in ("int", "float") else kind


def _operand_kind(operand: object, inputs: dict) -> str:
    """What a comparison's operand is: a constant's kind, or an input's (two_inputs) without its ``enum:`` (pure)."""
    return _kind(inputs[operand.name]).removeprefix("enum:") if isinstance(operand, Var) else _const_kind(operand)


def _bind(span: tuple, inputs: dict, conds: list) -> str:
    """The one declared input a subjectless predicate's operand can be about, or the refusal. An input operand is
    never its own subject: "at or below the allowance" is about the one other input of its kind."""
    kinds = {_operand_kind(c, inputs) for _, c in conds}
    operands = {c.name for _, c in conds if isinstance(c, Var)}
    candidates = [name for name, spec in inputs.items() if _kind(spec).removeprefix("enum:") in kinds and name not in operands]
    if len(candidates) != 1:
        raise _Refused(span, "subject_ambiguous" if candidates else "subject_type")
    return candidates[0]


def _checked(span: tuple, inputs: dict, name: str, conds: list) -> list:
    """The conditions on input ``name`` as ``[name, op, operand]``, each operand of a kind the input can be compared
    with: an ordering only between numbers, a constant of an enumerated input one of its values."""
    kind = _kind(inputs[name])
    if kind == "collection":
        raise _Refused(span, "input_not_scalar")
    enum = inputs[name]["enum"] if kind.startswith("enum:") else None
    for op, const in conds:
        fits = _operand_kind(const, inputs) == kind.removeprefix("enum:") and (op not in _ORDERING or kind == "num")
        if not fits or (enum is not None and not isinstance(const, Var) and const not in enum):
            raise _Refused(span, "constant_type")
    return [[name, op, const] for op, const in conds]


# ── Normal forms and complements, exactly ────────────────────────────────────────────────────────────────────────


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


_MIRROR = {"<": ">", "<=": ">=", ">": "<", ">=": "<=", "==": "==", "!=": "!="}


def _canon_inputs(conds: list, inputs: dict) -> list | None:
    """Comparisons between two inputs (two_inputs), each pair once in declared order with the intersection of what
    is said of it; None when a pair is said to stand no way at all, or an input to differ from itself. Satisfiability
    is judged pair by pair, so a cycle through three inputs ("a < b, b < c, c < a") is kept: vacuous, never wrong."""
    order = list(inputs)
    said: dict = {}
    for name, op, other in conds:
        a, b = name, other.name
        if order.index(a) > order.index(b):
            a, b, op = b, a, _MIRROR[op]
        said[(a, b)] = said.get((a, b), frozenset({-1, 0, 1})) & _SIGNS[op]
    out = []
    for (a, b), signs in sorted(said.items(), key=lambda kv: (order.index(kv[0][0]), order.index(kv[0][1]))):
        if not signs or (a == b and 0 not in signs):
            return None
        if a != b and signs != frozenset({-1, 0, 1}):
            out.append([a, _OP[signs], Var(b, inputs[b] if isinstance(inputs[b], str) else "enum")])
    return out


def canon(conj: list, inputs: dict) -> list | None:
    """A conjunction's normal form, input by input in declared order: integer comparisons as inclusive bounds, one
    equality where there is one, inequalities only inside the bounds, then the comparisons between two inputs; None
    when nothing satisfies it (pure)."""
    opaque = list({repr(cond): cond for cond in conj if cond[1] == HOLDS}.values())
    between = [cond for cond in conj if cond[1] != HOLDS and isinstance(cond[2], Var)]
    conj = [cond for cond in conj if cond[1] != HOLDS and not isinstance(cond[2], Var)]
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
    if between:
        pairs = _canon_inputs(between, inputs)
        if pairs is None:
            return None
        out += pairs
    return out + opaque


def _complement(span: tuple, st: _State) -> list:
    """What every earlier rule leaves, as DNF: the negation of their disjunction, exact and normalised. The earlier
    rules must all come from one sentence (this one, or the one just before it); otherwise "otherwise" could mean
    either scope, and the reading refuses."""
    if st.refused:
        raise _Refused(span, "complement_of_unread")
    if any(op == HOLDS or isinstance(c, Var) for entry in st.entries for _, op, c in entry[1]):
        raise _Refused(span, "complement_of_relation")  # what a comparison of two inputs leaves: not yet read
    sentences = {entry[0] for entry in st.entries}
    here = [entry for entry in st.entries if entry[0] == st.sentence]
    if not sentences or len(sentences) > 1 or (not here and sentences != {st.sentence - 1}):
        raise _Refused(span, "complement_scope")
    dnf: list = [[]]
    for _, conj, _, _ in st.entries:
        grown = []
        for base in dnf:
            for p, op, c in conj:
                cand = canon(base + [[p, _NEGATED[op], c]], st.inputs)
                if cand is not None and cand not in grown:
                    grown.append(cand)
        if len(grown) > _MAX_COMPLEMENT:
            raise _Refused(span, "complement_too_wide")
        dnf = grown
    if not dnf:
        raise _Refused(span, "complement_empty")
    st.complemented = True
    return [(conj, None) for conj in dnf]


def _product(left: list, right: list, span: tuple, st: _State) -> list:
    """Two DNFs conjoined, each conjunction satisfiable."""
    out = []
    for lconj, lsign in left:
        for rconj, rsign in right:
            conj = lconj + rconj
            if canon(conj, st.inputs) is None:
                raise _Refused(span, "empty_condition")
            out.append((conj, lsign or rsign))
    return out


# ── Conditions ───────────────────────────────────────────────────────────────────────────────────────────────────


def _conds(predicate: object) -> list:
    """An operator's predicate on the subject as ``[(op, constant)]``: a comparison, or a range's two bounds (pure)."""
    if isinstance(predicate, Interval):
        return [(_OP[b.signs], b.rhs.value) for b in (predicate.low, predicate.high)]
    return [(_OP[predicate.signs], predicate.rhs if isinstance(predicate.rhs, Var) else predicate.rhs.value)]


def _sign_word(op: Op) -> str | None:
    """The sign word a SIGN Op applies to ("negative"), lowercased as written, else None (pure)."""
    return op.operands[0].token.text.lower() if op.label == "SIGN" and op.operands else None


def _atom(clause: Clause, carried: str | None, st: _State) -> tuple:
    """One atom: ``(conjunction, input, sign word)``. ``carried`` is the input of the atom before it."""
    if isinstance(clause, Unread):
        raise _Refused(clause.span, clause.why)
    ops = [j for j, part in enumerate(clause.parts) if isinstance(part, Op)]
    at = ops[-1]  # the predicate; an Op before it is a measured subject (transforms: "the last character of text")
    op = clause.parts[at]
    predicate = operators.evaluate(op)
    if isinstance(predicate, str):
        raise _Refused(clause.span, predicate)
    if len(ops) > 1 or isinstance(predicate, Membership) or isinstance(predicate, Comparison) and isinstance(predicate.lhs, Apply):
        return _held(clause, predicate, clause.parts[ops[0]] if len(ops) > 1 else None, carried, st)
    if isinstance(predicate, Comparison) and isinstance(predicate.rhs, Var) and "two_inputs" not in st.registers:
        raise _Refused(clause.span, "operand_not_constant")  # a comparison of two inputs, outside the first register
    refusal = isinstance(predicate, TypeAssertion | Quantified) or isinstance(predicate, Negation) and isinstance(predicate.part, TypeAssertion | Quantified)
    if refusal and "apply" not in st.registers:
        raise _Refused(clause.span, "subject_unread")  # "f refuses x", outside the first register
    unread = next((part for part in clause.parts if isinstance(part, Unread)), None)
    if unread is not None:
        raise _Refused(unread.span, unread.why)
    if refusal:
        typed = _typed_any(predicate, st.inputs)
        if typed is _FAIL or _reads_transforms(typed) and "transforms" not in st.registers:
            raise _Refused(clause.span, "constant_type")
        return [["", HOLDS, typed]], carried, None
    if isinstance(predicate, Negation):
        raise _Refused(clause.span, "negated_range")
    subject = next((part for part in clause.parts if isinstance(part, parse.Atom)), None)
    named = subject.token.value if subject is not None and subject.token.kind == "INPUT" else None
    before = subject is not None and clause.parts.index(subject) < at
    name = named if before else (named or carried) if subject is not None else carried
    conds = _conds(predicate)
    name = name or _bind(clause.span, st.inputs, conds)
    return _checked(clause.span, st.inputs, name, conds), name, _sign_word(op)


def _reading(clause: object, st: _State) -> list:
    """One reading of joined conditions in disjunctive normal form, ``[(conjunction, sign word)]``, each satisfiable."""
    if isinstance(clause, Unread):
        raise _Refused(clause.span, clause.why)
    inner = clause.parts[0]
    atoms, join = (list(inner.clauses), inner.linker.lower()) if isinstance(inner, Linked) else ([inner], "and")
    read, carried = [], None
    for atom in atoms:
        conj, carried, sign = _atom(atom, carried, st)
        read.append((conj, sign))
    dnf = read if join == "or" else [([c for conj, _ in read for c in conj], next((s for _, s in read if s), None))]
    for conj, _ in dnf:
        if canon(conj, st.inputs) is None:
            raise _Refused(clause.span, "empty_condition")
    return dnf


def _dnf(tree: object, st: _State) -> list:
    """A condition or subject tree in disjunctive normal form, read in order."""
    if isinstance(tree, Unread):
        raise _Refused(tree.span, tree.why)
    if isinstance(tree, Clause) and tree.kind == "otherwise":
        return _complement(tree.span, st)
    if isinstance(tree, Clause):
        return _reading(tree, st)
    if tree.linker == "EACH":  # "any", "every": adds nothing
        return _dnf(tree.clauses[0], st)
    if tree.linker == "AND":  # "<condition> when <condition>"
        left = _dnf(tree.clauses[0], st)
        for clause in tree.clauses[1:]:
            left = _product(left, _dnf(clause, st), tree.span, st)
        return left
    return [disjunct for item in tree.clauses for disjunct in _dnf(item, st)]  # "A, B, or C"


_FAIL = object()  # what typing gives for a name that is no input


def _typed_any(value: object, inputs: dict) -> object:
    """A predicate or term with every input it reads typed, the variables a count or a quantifier binds kept;
    ``_FAIL`` for an unknown input or a required string outside its domain. Walks ``OPERAND_FIELDS``."""
    if isinstance(value, Var):
        if value.type == operators.REQUIRES_STR:
            return _var(value.name, inputs) if _kind(inputs.get(value.name)).removeprefix("enum:") == "str" else _FAIL
        if value in (operators.UNIT, operators.LINE):
            return value
        return _var(value.name, inputs) if value.name in inputs else _FAIL
    fields = OPERAND_FIELDS.get(type(value).__name__)
    if not fields:
        return value
    changed = {}
    for name in fields:
        held = getattr(value, name)
        typed = tuple(_typed_any(v, inputs) for v in held) if isinstance(held, tuple) else _typed_any(held, inputs)
        if typed is _FAIL or isinstance(typed, tuple) and _FAIL in typed:
            return _FAIL
        changed[name] = typed
    return dataclasses.replace(value, **changed)


def _substituted(value: object, term: object) -> object:
    """A predicate with its subject (``operators.SUBJECT``) replaced by ``term`` (pure)."""
    if value == operators.SUBJECT:
        return term
    fields = OPERAND_FIELDS.get(type(value).__name__)
    if not fields:
        return value
    return dataclasses.replace(value, **{n: tuple(_substituted(v, term) for v in getattr(value, n)) if isinstance(getattr(value, n), tuple) else _substituted(getattr(value, n), term) for n in fields})


def _calls(value: object) -> list:
    """The applications of declared functions a predicate or term holds, innermost first (pure)."""
    found = []
    for name in OPERAND_FIELDS.get(type(value).__name__) or ():
        held = getattr(value, name)
        for v in held if isinstance(held, tuple) else (held,):
            found += _calls(v)
    if isinstance(value, Apply) and value.callee not in operators.LIBRARY:
        found.append(value)
    return found


def _reads_transforms(value: object) -> bool:
    """Whether a predicate or term holds a library transform or an end character (pure)."""
    if isinstance(value, Index) or isinstance(value, Apply) and value.callee in operators.LIBRARY:
        return True
    fields = OPERAND_FIELDS.get(type(value).__name__) or ()
    return any(_reads_transforms(v) for n in fields for v in (getattr(value, n) if isinstance(getattr(value, n), tuple) else (getattr(value, n),)))


_SIZED = ("str", "collection")
_TRANSFORMED = {"len": "num", "strip": "str", "lower": "str", "remove": "str", "lines": "collection"}  # what each gives


def _term_kind(term: object, inputs: dict) -> object:
    """A term's kind (pure): an input's or a constant's, ``num`` for arithmetic or a length, ``str`` for an end
    character of a string or a string transform, ``collection`` for its lines; None where it is not known (a declared
    function's result, a bound variable); ``_FAIL`` for an end character, a length or a transform of a term that has
    none (a number)."""
    if isinstance(term, Var):
        return _kind(inputs[term.name]).removeprefix("enum:") if term.name in inputs else None
    if isinstance(term, Literal):
        return _const_kind(term.value)
    if isinstance(term, Arithmetic):
        return "num"
    if isinstance(term, Index) or isinstance(term, Apply) and term.callee in operators.LIBRARY:
        inner = _term_kind(term.term if isinstance(term, Index) else term.args[0], inputs)
        sized = _SIZED if isinstance(term, Index) or term.callee == "len" else ("str",)
        if inner is _FAIL or inner is not None and inner not in sized:
            return _FAIL
        if isinstance(term, Index):
            return inner
        return _TRANSFORMED[term.callee]
    return None


def _kinds_agree(value: object, inputs: dict) -> bool:
    """Whether every measured term in a held predicate has what it measures, and every comparison or range in it
    compares terms of one kind (pure): never the last character of a number, or a length with a string."""
    if isinstance(value, Comparison):
        kinds = (_term_kind(value.lhs, inputs), _term_kind(value.rhs, inputs))
        return _FAIL not in kinds and (None in kinds or kinds[0] == kinds[1])
    if isinstance(value, Interval):
        return _term_kind(value.term, inputs) is not _FAIL and all(_kinds_agree(b, inputs) for b in (value.low, value.high) if b is not None)
    if isinstance(value, Index | Apply) and _term_kind(value, inputs) is _FAIL:
        return False
    fields = OPERAND_FIELDS.get(type(value).__name__) or ()
    return all(_kinds_agree(v, inputs) for n in fields for v in (getattr(value, n) if isinstance(getattr(value, n), tuple) else (getattr(value, n),)))


def _held(clause: Clause, predicate: object, measured: object, carried: str | None, st: _State) -> tuple:
    """An atom held whole (transforms): a length ("exactly ten characters"), a character in or out ("without '='"),
    or a predicate of a measured subject ("the last character of text is 'X'"). Its subject is the measured term, or
    the input named, carried or bound: the one input that has a length."""
    unread = next((part for part in clause.parts if isinstance(part, Unread)), None)
    if unread is not None:
        raise _Refused(unread.span, unread.why)
    if measured is not None:
        term = operators.evaluate(_resolved(measured, st) if "discourse" in st.registers else measured)
        if isinstance(term, str):
            raise _Refused(clause.span, term)
        name = carried
    else:
        subject = next((part for part in clause.parts if isinstance(part, parse.Atom)), None)
        name = subject.token.value if subject is not None and subject.token.kind == "INPUT" else carried
        if name is None:
            candidates = [n for n, spec in st.inputs.items() if _kind(spec).removeprefix("enum:") in _SIZED]
            if len(candidates) != 1:
                raise _Refused(clause.span, "subject_ambiguous" if candidates else "subject_type")
            name = candidates[0]
        if _kind(st.inputs[name]).removeprefix("enum:") not in _SIZED:
            raise _Refused(clause.span, "constant_type")
        term = Var(name, None)
    typed = _typed_any(_substituted(predicate, term), st.inputs)
    if typed is _FAIL or not _kinds_agree(typed, st.inputs):  # a measure of a number, or a kind compared with another
        raise _Refused(clause.span, "constant_type")
    # A condition on what a declared function gives holds only where it gives something: where it does not refuse.
    guards = [Negation(TypeAssertion(call, "RAISE")) for call in dict.fromkeys(_calls(typed))]
    return [*(["", HOLDS, guard] for guard in guards), ["", HOLDS, typed]], name, None


def _applies(term: object) -> bool:
    """Whether a term applies a declared function (pure)."""
    if isinstance(term, Apply) and term.callee not in operators.LIBRARY:
        return True
    if isinstance(term, Apply | Index):
        return any(_applies(p) for p in (term.args if isinstance(term, Apply) else (term.term,)))
    if isinstance(term, Arithmetic):
        return any(_applies(p) for p in term.operands)
    return isinstance(term, Quantified) and any(_applies(c.rhs) for c in term.domain.parts)


def _span_of(tree: object) -> tuple:
    return tree.token.span if isinstance(tree, parse.Atom) else tree.span


def _typed(term: object, inputs: dict, numeric: bool) -> object | None:
    """A term with its inputs typed, or None where it reads no input or holds what arithmetic cannot take: inside
    arithmetic every input and constant a number (pure)."""
    if isinstance(term, Literal):
        return term if not numeric or term.type in ("int", "float") else None
    if isinstance(term, Var):
        if term == operators.UNIT:
            return term
        if term.name not in inputs or numeric and _kind(inputs[term.name]) != "num":
            return None
        return _var(term.name, inputs)
    if isinstance(term, Arithmetic):
        parts = [_typed(p, inputs, True) for p in term.operands]
        return None if any(p is None for p in parts) else Arithmetic(term.op, tuple(parts))
    if isinstance(term, Apply | Index):  # a declared function's value has its own premises' type
        typed = _typed_any(term, inputs)
        if typed is _FAIL:
            return None
        kind = _term_kind(typed, inputs)  # a measure of a number has none; inside arithmetic, a measure is a number
        return None if kind is _FAIL or numeric and kind not in ("num", None) else typed
    if isinstance(term, Quantified):
        bounds = [Comparison(c.lhs, _typed(c.rhs, inputs, True), c.signs) for c in term.domain.parts]
        if any(b.rhs is None for b in bounds):
            return None
        return Quantified(term.quantifier, term.var, Conjunction(tuple(bounds)), term.body)
    return None


def _outcome(clause: object, st: _State) -> object:
    """A consequent's Outcome or Refusal; with arithmetic, an Outcome may be a term, its inputs typed (numbers inside
    arithmetic, else ``constant_type``)."""
    if isinstance(clause, Unread):
        raise _Refused(clause.span, clause.why)
    op = clause.parts[0]
    if "discourse" in st.registers:
        op = _resolved(op, st)
    predicate = operators.evaluate(op)
    if isinstance(predicate, str):
        raise _Refused(_span_of(op.operands[0]) if op.operands else op.span, predicate)
    if isinstance(predicate, Outcome) and not isinstance(predicate.value, Literal):
        if "arithmetic" not in st.registers or _applies(predicate.value) and "apply" not in st.registers or _reads_transforms(predicate.value) and "transforms" not in st.registers:
            raise _Refused(_span_of(op.operands[0]), "outcome_not_literal")
        typed = _typed(predicate.value, st.inputs, isinstance(predicate.value, Arithmetic))
        if typed is None:
            raise _Refused(_span_of(op.operands[0]), "constant_type")
        return Outcome(typed)
    return predicate


def _statement(tree: object, st: _State) -> list:
    """One statement as ``[(conjunction, outcome, sign word)]``, or ``_Refused``."""
    if isinstance(tree, Unread):
        raise _Refused(tree.span, tree.why)
    if isinstance(tree, Clause):  # an outcome with no condition: never a fact
        _outcome(tree, st)
        raise _Refused(tree.span, "consequent_unattached")
    if tree.linker == "OTHERWISE":
        out = _outcome(tree.clauses[0], st)
        return [(conj, out, sign) for conj, sign in _complement(tree.span, st)]
    conditions, out = [], None
    for clause in tree.clauses:
        if isinstance(clause, Clause) and clause.kind == "statement" and clause.parts and isinstance(clause.parts[0], Op) and clause.parts[0].label == "DEFINES":
            name, step = clause.parts[0].operands  # a procedure's step: "the result" names it in this statement
            st.local[name.token.value] = (step, clause.span)
            continue
        if isinstance(clause, Clause) and clause.kind == "consequent":
            out = _outcome(clause, st)
        else:
            conditions.append(_dnf(clause, st))
    dnf = conditions[0]
    for more in conditions[1:]:
        dnf = _product(dnf, more, tree.span, st)
    return [(conj, out, sign) for conj, sign in dnf]


def _var(name: str, inputs: dict) -> Var:
    spec = inputs[name]
    return Var(name, spec if isinstance(spec, str) else "enum")


def _comparison(cond: list, inputs: dict) -> object:
    name, op, const = cond
    if op == HOLDS:
        return const
    rhs = _var(const.name, inputs) if isinstance(const, Var) else Literal(const, literal_type(const))
    return Comparison(_var(name, inputs), rhs, _SIGNS[op])


def _group(tree: object, st: _State) -> None:
    """Read one statement into rules, or refuse it. A statement after a complement is refused: "anything else"
    already covered what it states, so the two would overlap."""
    st.bound, st.local = {}, {}
    if isinstance(tree, Clause) and tree.kind == "statement" and tree.parts and isinstance(tree.parts[0], Op):
        label = tree.parts[0].label
        if label == "EXACT":  # "the result must be exact": what premises can decide of it
            st.claim(Claim(TypeAssertion(Var("result", None), "int"), "obligation", tree.span, {"why": "exact"}))
        elif label == "UNEXPRESSED":  # how the result is computed: no premise observes it
            st.claim(Claim(None, "abstained", tree.span, {"held_by": HELD_BY}))
        elif label in ("PERMITS", "UNIT"):
            st.checked.append((tree.parts[0], tree.span, st.sentence))
        elif label == "THOSE":
            _judge_those(tree.parts[0], tree.span, st)
        return  # a definition or a rounding instruction (discourse): judged once the whole brief is read
    if isinstance(tree, Clause) and tree.kind == "statement":  # a type sentence among statements (domains)
        _restatement(tree, st)
        return
    if isinstance(tree, Clause) and tree.kind == "consequent" and "arithmetic" in st.registers:
        _definition(tree, st)
        return
    complemented = st.complemented
    try:
        produced = _statement(tree, st)
    except _Refused as refused:
        st.refuse(refused.span or tree.span, refused.why)
        return
    if complemented:
        st.refuse(tree.span, "after_complement")
        return
    if any(not conj for conj, _, _ in produced):
        st.refuse(tree.span, "consequent_unattached")
        return
    for conj, out, sign in produced:
        st.entries.append((st.sentence, conj, out, sign))
        rule = Conditional(Conjunction(tuple(_comparison(c, st.inputs) for c in conj)), out, None)
        provenance = {**({"sign": sign} if sign else {}), **({"bound": dict(st.bound)} if st.bound else {})}
        st.claim(Claim(rule, "rule", tree.span, provenance))


def _definition(tree: Clause, st: _State) -> None:
    """An outcome with no condition (arithmetic): a term defining the function's value everywhere ("Return the number
    of used units above the included allowance") is an obligation, ``result == <term>``. A literal stays what the
    first register makes it, a consequent with no condition, never a fact; and after a complement it overlaps."""
    complemented = st.complemented
    try:
        out = _outcome(tree, st)
    except _Refused as refused:
        st.refuse(refused.span or tree.span, refused.why)
        return
    if not isinstance(out, Outcome) or isinstance(out.value, Literal):
        st.refuse(tree.span, "consequent_unattached")
    elif complemented:
        st.refuse(tree.span, "after_complement")
    else:
        st.claim(Claim(out, "obligation", tree.span, {"bound": dict(st.bound)} if st.bound else {}))


# ── Sentences ────────────────────────────────────────────────────────────────────────────────────────────────────


def _restatement(clause: Clause, st: _State) -> None:
    """A sentence restating the declared types of inputs: set aside when it agrees; refused when it miscounts or
    disagrees. A sign on the type ("nonnegative integers") states the inputs' domain: with domains, a ``domain``
    claim, each input compared with zero (numbers only, else ``constant_type``); outside it the brief reader's
    ``domain`` refusal, the author's."""
    names, every, count, signs, stated = parse.restated(clause)
    names = (list(st.inputs) if every else []) + names
    if count is not None and count != len(names):
        st.refuse(clause.span, "subject_count")
    elif signs is not None and "domains" not in st.registers:
        st.refuse(clause.span, "domain")
    elif any(st.inputs[name] != stated for name in names):
        st.refuse(clause.span, "type_mismatch")
    elif signs is not None and any(_kind(st.inputs[name]) != "num" for name in names):
        st.refuse(clause.span, "constant_type")
    elif signs is not None:
        bounds = tuple(Comparison(_var(name, st.inputs), Literal(0, "int"), signs) for name in names)
        st.claim(Claim(Conjunction(bounds), "domain", clause.span))
    else:
        asserted = tuple(TypeAssertion(Var(name, stated), stated) for name in names)
        st.claim(Claim(asserted[0] if len(asserted) == 1 else Conjunction(asserted), "non_bearing", clause.span))


def _heading(heading: Clause, read: bool, refused: bool, st: _State) -> None:
    """A heading is set aside only when the list after it was read and it bears on nothing; beside a refused list it
    is moot, since the sentence is refused."""
    if heading.parts:
        st.refuse(heading.parts[0].span, heading.parts[0].why)
    elif refused:
        return
    elif read:
        st.claim(Claim(None, "non_bearing", heading.span))
    else:
        st.refuse(heading.span, "heading_without_list")


def _sentence(tree: object, st: _State, gate: list) -> None:
    """One sentence: its statements in order, then its heading; its gate runs wait for the end of the reading."""
    if isinstance(tree, Unread):
        st.refuse(tree.span, tree.why)
        return
    if isinstance(tree, Clause):
        _restatement(tree, st)
        return
    entries, refused, claimed = len(st.entries), len(st.refused), len(st.out)
    heading = None
    for part in tree.clauses:
        if isinstance(part, Clause) and part.kind == "heading":
            heading = part
        elif isinstance(part, Unread) and part.why == "unread_token":
            gate.append(part)
        else:
            _group(part, st)
    if heading is not None:
        read = len(st.entries) > entries or any(c.commitment in ("domain", "non_bearing") for c in st.out[claimed:])
        _heading(heading, read, len(st.refused) > refused, st)


# ── Discourse: what a sentence names, read where another uses it ─────────────────────────────────────────────────


@dataclasses.dataclass
class _Definition:
    """A named definition, "The exact portion is …": its name, its term's parse tree, where it stands."""

    name: str
    term: object
    span: tuple
    sentence: int
    used: bool = False


@dataclasses.dataclass
class _Rounding:
    """A rounding instruction, "round it to the nearest cent, and when …": what it rounds (a reference), its tie rule,
    its unit, its examples, where it stands, and the definition it rounds once resolved."""

    what: object
    mode: str
    unit: str
    examples: list
    span: tuple
    sentence: int
    target: object = None
    used: bool = False


def _statements(tree: object) -> list:
    return list(tree.clauses) if isinstance(tree, Linked) and tree.linker == "AND" else [tree]


def _collect(trees: list, st: _State) -> None:
    """The brief's definitions and rounding instructions, before any statement is read: a reference may come before
    what it names ("Return the portion …" before "The exact portion is …")."""
    for n, tree in enumerate(trees):
        for part in _statements(tree):
            if isinstance(part, Linked) and part.linker == "IMPLIES" and part.clauses and isinstance(part.clauses[0], Clause) and part.clauses[0].kind == "statement":
                st.steps.append((part.clauses[0].parts[0].operands[1], n, part.clauses[0].span))  # a procedure's step
            if not (isinstance(part, Clause) and part.kind == "statement" and part.parts and isinstance(part.parts[0], Op)):
                continue
            op = part.parts[0]
            if op.label == "DEFINES":
                st.definitions.append(_Definition(op.operands[0].token.value, op.operands[1], part.span, n))
            elif op.label == "ROUND":
                what, mode, unit = op.operands
                examples = [(e.operands[0], e.operands[1], e.span) for e in part.parts[1:]]
                st.roundings.append(_Rounding(what, mode.token.value, unit.token.value, examples, part.span, n))
    for rounding in st.roundings:
        rounding.target = _antecedent(rounding.what, rounding.sentence, st)


def _antecedent(ref: Op, sentence: int, st: _State) -> object:
    """The one definition a reference names, ``"ambiguous"`` for more than one, or None for none. "it" names the
    definition before it in its sentence, else in the nearest sentence before that holds one; a noun phrase names the
    definition of that name, else the one whose head noun it shares ("the portion", "the exact portion")."""
    name = ref.operands[0].token.value
    if name == "it":
        before = [d for d in st.definitions if d.sentence == sentence and d.span[1] <= ref.span[0]]
        if not before:
            earlier = [d.sentence for d in st.definitions if d.sentence < sentence]
            before = [d for d in st.definitions if earlier and d.sentence == max(earlier)]
        candidates = before
    else:
        candidates = [d for d in st.definitions if d.name == name] or [d for d in st.definitions if d.name.split()[-1] == name.split()[-1]]
    if len(candidates) > 1:
        return "ambiguous"
    return candidates[0] if candidates else None


def _inputs_of(tree: object) -> set:
    """The inputs a parse tree reads, through Atoms of INPUT tokens (pure)."""
    if isinstance(tree, parse.Atom):
        return {tree.token.value} if tree.token.kind == "INPUT" else set()
    return {name for part in getattr(tree, "operands", ()) for name in _inputs_of(part)}


def _singular(word: str) -> str:
    return word.removesuffix("s")


def _resolved(tree: object, st: _State, depth: int = 0) -> object:
    """A parse tree with each reference replaced by the term its one antecedent defines, and a rounding to whole units
    given the tie rule the brief states for what it rounds; every binding recorded (``st.bound``). A reference with no
    antecedent is ``reference_unresolved``, with two ``anaphor_ambiguous``; one "of" an input its definition does not
    read is ``reference_mismatch``; a rounding with no stated tie rule is ``rounding_unstated``."""
    if not isinstance(tree, Op) or depth > 8:
        if depth > 8:
            raise _Refused(_span_of(tree), "reference_unresolved")  # a definition that names itself
        return tree
    if tree.label == "REFERS" and tree.operands[0].token.value in st.local:
        step, _span = st.local[tree.operands[0].token.value]
        st.bound[tree.operands[0].token.text] = "the procedure's step"
        return _resolved(step, st, depth + 1)
    if tree.label == "REFERS":
        found = _antecedent(tree, st.sentence, st)
        if found is None or found == "ambiguous":
            raise _Refused(tree.span, "reference_unresolved" if found is None else "anaphor_ambiguous")
        if not {m.token.value for m in tree.operands[1:]} <= _inputs_of(found.term):
            raise _Refused(tree.span, "reference_mismatch")
        st.rated |= {m.token.value for m in tree.operands[1:]}
        found.used = True
        st.bound[tree.operands[0].token.text] = found.name
        return _resolved(found.term, st, depth + 1)
    if tree.label == "ROUND" and len(tree.operands) == 2 and isinstance(tree.operands[0], Op) and tree.operands[0].label == "REFERS":
        what, unit = tree.operands
        found = _antecedent(what, st.sentence, st)
        rules = [r for r in st.roundings if r.target is found and found not in (None, "ambiguous") and _singular(r.unit) == _singular(unit.token.value)]
        if len(rules) != 1 or rules[0].mode == "unstated":
            raise _Refused(tree.span, "rounding_unstated")
        rules[0].used = True
        st.bound["rounding"] = f"{rules[0].mode}, to the nearest {rules[0].unit}"
        mode = parse.Atom(tokens.Token(rules[0].mode, "STRING", unit.token.span, rules[0].mode), None)
        return Op("ROUND", (_resolved(what, st, depth), mode), tree.sign, tree.span, tree.signs)
    if tree.label == "ROUND" and len(tree.operands) == 2 and isinstance(tree.operands[1], parse.Atom) and tree.operands[1].token.kind != "STRING":
        raise _Refused(tree.span, "rounding_unstated")  # whole units, of a term no rounding instruction names
    return Op(tree.label, tuple(_resolved(o, st, depth) for o in tree.operands), tree.sign, tree.span, tree.signs)


def _rounded(value: object, mode: str) -> int:
    """A number rounded to the nearest whole, a tie broken by ``mode`` (pure; exact)."""
    exact = Fraction(str(value))
    sign, size = (1 if exact >= 0 else -1), abs(exact)
    floor = math.floor(size)
    if size - floor != Fraction(1, 2):
        return sign * (floor + (size - floor > Fraction(1, 2)))
    return sign * {"half_away": floor + 1, "half_toward": floor, "half_even": floor + floor % 2}[mode]


HELD_BY = ("only the exact result is decided: it is an int, never a float or a bool (the obligation that the result be "
           "exact); the computation that produces it is not observed, so how it is computed is not checked")
_SAMPLE = (-12345, -7, -1, 0, 1, 2, 9, 12345)  # where a unit equation's consequence is checked against its formula


def _number(value: object) -> bool:
    return isinstance(value, (int, Fraction)) and not isinstance(value, bool)


_ARITHMETIC = {"+": operator.add, "-": operator.sub, "*": operator.mul, "/": operator.truediv, "//": operator.floordiv, "%": operator.mod}


def _value(term: object, env: dict) -> object:
    """A term's exact value where its inputs take ``env``'s values (pure; Fraction for exact division), or None where
    it has none: a constant that is no number, a division by zero, or a part with no value."""
    if isinstance(term, Literal):
        return term.value if _number(term.value) else None
    if isinstance(term, Var):
        return env.get(term.name)
    if not isinstance(term, Arithmetic):
        return None
    values = [_value(o, env) for o in term.operands]
    if not all(_number(v) for v in values):
        return None
    if len(values) == 1 and (term.op.startswith("round_") or term.op in ("neg", "floor")):
        (value,) = values
        return -value if term.op == "neg" else math.floor(value) if term.op == "floor" else _rounded(value, term.op.removeprefix("round_"))
    if len(values) != 2 or term.op not in ("+", "-", "*", "/", "//", "%") or term.op in ("/", "//", "%") and values[1] == 0:
        return None  # a count's sum, or a division by zero: no value here
    left, right = values
    return _ARITHMETIC[term.op](Fraction(left) if term.op == "/" else left, right)  # only the op asked for is computed


def _named_input(word: str, st: _State) -> object:
    """The input a word names (discourse): every input for "inputs"; else the one whose name holds the word (singular),
    ``"ambiguous"`` for more, None for none ("the whole amount" is amount_cents, its name's own word)."""
    word = word.lower()
    if word in ("inputs", "arguments", "parameters"):
        return list(st.inputs)
    named = [n for n in st.inputs if _singular(word) in (_singular(part) for part in n.lower().split("_"))]
    return [named[0]] if len(named) == 1 else ("ambiguous" if named else None)


def _domain_conds(st: _State) -> list:
    """The domain the brief states so far, as conditions ``[input, op, constant]`` (pure)."""
    return [[c.lhs.name, _OP[c.signs], c.rhs.value] for claim in st.out if claim.commitment == "domain" for c in claim.predicate.parts]


def _judge_permission(op: Op, span: tuple, st: _State) -> None:
    """A permission ("Amounts may be negative"): set aside when the domain allows what it permits, for each input it
    names (``permission_conflict`` otherwise)."""
    subject, predicate = op.operands
    names = [subject.token.value] if subject.token.kind == "INPUT" else _named_input(subject.token.text, st)
    if names is None or names == "ambiguous":
        st.refuse(span, "reference_unresolved" if names is None else "anaphor_ambiguous")
        return
    permitted = operators.evaluate(predicate)
    domain = _domain_conds(st)
    for name in names:
        if _kind(st.inputs[name]) != "num":
            st.refuse(span, "constant_type")
            return
        if canon([*(c for c in domain if c[0] == name), [name, _OP[permitted.signs], permitted.rhs.value]], st.inputs) is None:
            st.refuse(span, "permission_conflict")
            return
    st.claim(Claim(None, "non_bearing", span, {"why": "permission", "bound": {subject.token.text: ", ".join(names)}}))


def _judge_unit(op: Op, span: tuple, st: _State) -> None:
    """A unit equation ("One basis point is 1/100 of a percent, so 10000 basis points is the whole amount"), checked
    three ways: its two clauses agree (n units are a hundred percent); its whole names one input by its own word, and
    that input is the one other input of the unit's type (``anaphor_ambiguous`` otherwise, the inputs that fit
    recorded); and the definition it restates, the one reading both, gives the whole at n units. Set aside when it does and some
    reference is "at a rate of" its input (``definition_unused`` when none is), ``unit_inconsistent`` otherwise."""
    words, a, b, n, units, whole = op.operands
    spoken = [_singular(part) for part in units.token.value.split("_") if part]
    if [_singular(w) for w in words.token.value.split()] != spoken or n.token.value * Fraction(a.token.value) / b.token.value != 100:
        st.refuse(span, "unit_inconsistent")
        return
    named = _named_input(whole.token.text, st)
    if named is None or named == "ambiguous" or len(named) != 1:
        st.refuse(span, "reference_unresolved" if named is None else "anaphor_ambiguous")
        return
    unit, total = units.token.value, named[0]
    if total == unit:  # the whole is what the units measure, never the units themselves
        st.refuse(span, "unit_inconsistent")
        return
    fits = [name for name in st.inputs if name != unit and st.inputs[name] == st.inputs[unit]]
    if fits != [total]:  # the whole binds only as the one other input of the unit's type
        st.refuse(span, "anaphor_ambiguous", {"competing": {f"the whole {whole.token.text}": fits}})
        return
    if unit not in st.rated:
        st.refuse(span, "definition_unused")
        return
    restated = [d for d in st.definitions if d.used and {unit, total} <= _inputs_of(d.term)]
    if not restated:
        st.refuse(span, "unit_inconsistent")
        return
    for d in restated:
        try:
            term = operators.evaluate(_resolved(d.term, st))
        except _Refused as refused:  # a definition with no reading gives no whole: refused by its own code
            st.refuse(d.span, refused.why)
            st.refuse(span, "unit_inconsistent")
            return
        if _inputs_of(d.term) != {unit, total} or any(_value(term, {unit: n.token.value, total: value}) != value for value in _SAMPLE):
            st.refuse(span, "unit_inconsistent")
            return
    st.bound = {}
    st.claim(Claim(None, "non_bearing", span, {"why": "unit", "bound": {f"the whole {whole.token.text}": total}}))


def _described(step: Op) -> str:
    """A procedure's step in words, from its own tokens ("text with every '-' removed")."""
    callee, owner, *rest = step.operands
    if callee.token.value == "remove" and rest:
        return f"{owner.token.text} with every {rest[0].token.value!r} removed"
    return f"{callee.token.value} of {owner.token.text}"


def _judge_those(op: Op, span: tuple, st: _State) -> None:
    """"f refuses exactly those": "those" must name one antecedent, a text the brief has spoken of before it: a text
    input, or a procedure's step that made one from it ("the result" of "Removes every hyphen from text"). With more
    than one it is ``anaphor_ambiguous``, the competing bindings recorded; with one, what it defines is used by no
    statement this register reads (``definition_unused``)."""
    texts = [name for name, spec in st.inputs.items() if _kind(spec) == "str"]
    steps = [(step, sentence, where) for step, sentence, where in st.steps if sentence < st.sentence and _inputs_of(step) & set(texts)]
    competing = [*texts, *(f"{_described(step)} (sentence {sentence + 1}'s step)" for step, sentence, _where in steps)]
    if len(competing) != 1:
        st.refuse(span, "anaphor_ambiguous" if competing else "reference_unresolved", {"competing": {"those": competing}})
    else:
        st.refuse(span, "definition_unused", {"bound": {"those": competing[0]}})


_EXACT = frozenset({"+", "-", "*", "/", "neg"})  # what keeps an exact rational value exact


def _exact(term: object) -> bool:
    """Whether a term's value is the exact rational one, as ``_value`` computes it with Fraction (pure): built from int
    constants and int inputs by ``+ - * /`` and negation, a quotient of exact terms exact. ``//``, ``%``, ``floor``, a
    rounding, a float or non-number constant or input, or anything else is not."""
    if isinstance(term, Literal):
        return term.type == "int" and type(term.value) is int
    if isinstance(term, Var):
        return term.type == "int"
    return isinstance(term, Arithmetic) and term.op in _EXACT and all(_exact(o) for o in term.operands)


def _judge_discourse(st: _State) -> None:
    """Once every statement is read: a definition another statement used is set aside (its meaning is in that
    statement's claim, bound by provenance), one no statement used is refused (``definition_unused``: it may be the
    author's missing link), one whose own term has no reading is refused by that code, and one the brief calls exact ("The exact portion is …") is refused when its term is not
    (``exact_inexact``: anything but int constants and inputs under ``+ - * /`` and negation); a rounding instruction
    likewise, after its examples are checked (``example_contradicts``) and its "it" resolved (``anaphor_ambiguous``,
    ``reference_unresolved``)."""
    for d in st.definitions:
        if not d.used:
            st.refuse(d.span, "definition_unused")
            continue
        try:
            term = operators.evaluate(_resolved(d.term, st))
        except _Refused as refused:  # used, but its term has no reading (a reference in it unresolved): refused
            st.refuse(d.span, refused.why)
            continue
        typed = _typed_any(term, st.inputs)
        if "exact" in d.name.lower().split() and not _exact(typed):
            st.refuse(d.span, "exact_inexact")
            continue
        st.bound = {}
        st.claim(Claim(Equality(Var(d.name, "definition"), typed), "non_bearing", d.span, {"why": "definition"}))
    for r in st.roundings:
        if r.target is None or r.target == "ambiguous":
            st.refuse(r.what.span, "reference_unresolved" if r.target is None else "anaphor_ambiguous")
            continue
        if not r.used:
            st.refuse(r.span, "definition_unused")
            continue
        wrong = next((span for given, then, span in r.examples if _rounded(given.token.value, r.mode) != then.token.value), None)
        if wrong is not None:
            st.refuse(wrong, "example_contradicts")
        else:
            st.claim(Claim(None, "non_bearing", r.span, {"why": "rounding", "rounds": r.target.name}))
    for op, span, sentence in st.checked:
        st.sentence = sentence
        (_judge_permission if op.label == "PERMITS" else _judge_unit)(op, span, st)


def claims(trees: list, frame: dict) -> list:
    """Every tree's claims, in reading order: each sentence's statements, then its heading; with discourse, the
    definitions and rounding instructions once the whole brief is read; the coverage gate's runs after every
    sentence."""
    st = _State(dict(frame["inputs"]), lexicon.registers(frame))
    if "discourse" in st.registers:
        _collect(trees, st)
    gate: list = []
    for n, tree in enumerate(trees):
        st.sentence = n
        _sentence(tree, st, gate)
    if "discourse" in st.registers:
        _judge_discourse(st)
    for unread in gate:
        st.refuse(unread.span, unread.why)
    return st.out


def claim_key(claim: Claim) -> str:
    """``code.claim/1:`` and the sha256 of the claim's canonical predicate."""
    encoded = json.dumps(canonical(claim.predicate), sort_keys=True, separators=(",", ":"))
    return f"{KEY_VERSION}:{hashlib.sha256(encoded.encode()).hexdigest()}"
