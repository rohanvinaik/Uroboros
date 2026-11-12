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
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
import math

from uroboros.semantics import operators, parse
from uroboros.semantics.parse import Clause, Linked, Op, Unread
from uroboros.semantics.predicates import (
    Comparison,
    Conditional,
    Conjunction,
    Interval,
    Literal,
    Negation,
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


class _Refused(Exception):
    """A statement refused: the span named (None for the statement's own) and the code."""

    def __init__(self, span: tuple | None, why: str):
        super().__init__(why)
        self.span, self.why = span, why


@dataclasses.dataclass
class _State:
    """One reading's state: what was read so far (its rules, by sentence), refused, set aside and claimed."""

    inputs: dict
    entries: list = dataclasses.field(default_factory=list)  # (sentence, conjunction, outcome, sign word)
    refused: list = dataclasses.field(default_factory=list)
    out: list = dataclasses.field(default_factory=list)
    sentence: int = 0
    complemented: bool = False  # a complement was taken: it covers everything after it too

    def claim(self, claim: Claim) -> None:
        self.out.append(claim)

    def refuse(self, span: tuple, why: str) -> None:
        self.refused.append((span, why))
        self.claim(Claim(Unread(span, why), "unresolved", span))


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


def _bind(span: tuple, inputs: dict, conds: list) -> str:
    """The one declared input a subjectless predicate's constant can be about, or the refusal."""
    kinds = {_const_kind(c) for _, c in conds}
    candidates = [name for name, spec in inputs.items() if _kind(spec).removeprefix("enum:") in kinds]
    if len(candidates) != 1:
        raise _Refused(span, "subject_ambiguous" if candidates else "subject_type")
    return candidates[0]


def _checked(span: tuple, inputs: dict, name: str, conds: list) -> list:
    """The conditions on input ``name`` as ``[name, op, constant]``, each of a type the input can be compared with."""
    kind = _kind(inputs[name])
    if kind == "collection":
        raise _Refused(span, "input_not_scalar")
    enum = inputs[name]["enum"] if kind.startswith("enum:") else None
    for op, const in conds:
        fits = _const_kind(const) == kind.removeprefix("enum:") and (op not in _ORDERING or kind == "num")
        if not fits or (enum is not None and const not in enum):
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


def canon(conj: list, inputs: dict) -> list | None:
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


def _complement(span: tuple, st: _State) -> list:
    """What every earlier rule leaves, as DNF: the negation of their disjunction, exact and normalised. The earlier
    rules must all come from one sentence (this one, or the one just before it); otherwise "otherwise" could mean
    either scope, and the reading refuses."""
    if st.refused:
        raise _Refused(span, "complement_of_unread")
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
    return [(_OP[predicate.signs], predicate.rhs.value)]


def _sign_word(op: Op) -> str | None:
    """The sign word a SIGN Op applies to ("negative"), lowercased as written, else None (pure)."""
    return op.operands[0].token.text.lower() if op.label == "SIGN" and op.operands else None


def _atom(clause: Clause, carried: str | None, st: _State) -> tuple:
    """One atom: ``(conjunction, input, sign word)``. ``carried`` is the input of the atom before it."""
    if isinstance(clause, Unread):
        raise _Refused(clause.span, clause.why)
    at = next(j for j, part in enumerate(clause.parts) if isinstance(part, Op))
    op = clause.parts[at]
    predicate = operators.evaluate(op)
    if isinstance(predicate, str):
        raise _Refused(clause.span, predicate)
    unread = next((part for part in clause.parts if isinstance(part, Unread)), None)
    if unread is not None:
        raise _Refused(unread.span, unread.why)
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


def _outcome(clause: object) -> object:
    """A consequent's Outcome or Refusal."""
    if isinstance(clause, Unread):
        raise _Refused(clause.span, clause.why)
    op = clause.parts[0]
    predicate = operators.evaluate(op)
    if isinstance(predicate, str):
        raise _Refused(op.operands[0].token.span if op.operands else op.span, predicate)
    return predicate


def _statement(tree: object, st: _State) -> list:
    """One statement as ``[(conjunction, outcome, sign word)]``, or ``_Refused``."""
    if isinstance(tree, Unread):
        raise _Refused(tree.span, tree.why)
    if isinstance(tree, Clause):  # an outcome with no condition: never a fact
        _outcome(tree)
        raise _Refused(tree.span, "consequent_unattached")
    if tree.linker == "OTHERWISE":
        out = _outcome(tree.clauses[0])
        return [(conj, out, sign) for conj, sign in _complement(tree.span, st)]
    conditions, out = [], None
    for clause in tree.clauses:
        if isinstance(clause, Clause) and clause.kind == "consequent":
            out = _outcome(clause)
        else:
            conditions.append(_dnf(clause, st))
    dnf = conditions[0]
    for more in conditions[1:]:
        dnf = _product(dnf, more, tree.span, st)
    return [(conj, out, sign) for conj, sign in dnf]


def _comparison(cond: list, inputs: dict) -> Comparison:
    name, op, const = cond
    spec = inputs[name]
    return Comparison(Var(name, spec if isinstance(spec, str) else "enum"), Literal(const, literal_type(const)), _SIGNS[op])


def _group(tree: object, st: _State) -> None:
    """Read one statement into rules, or refuse it. A statement after a complement is refused: "anything else"
    already covered what it states, so the two would overlap."""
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
        st.claim(Claim(rule, "rule", tree.span, {"sign": sign} if sign else {}))


# ── Sentences ────────────────────────────────────────────────────────────────────────────────────────────────────


def _restatement(clause: Clause, st: _State) -> None:
    """A sentence restating the declared types of inputs: set aside when it agrees; refused when it miscounts, adds a
    sign (a domain, the author's) or disagrees."""
    names, every, count, signed, stated = parse.restated(clause)
    names = (list(st.inputs) if every else []) + names
    if count is not None and count != len(names):
        st.refuse(clause.span, "subject_count")
    elif signed:
        st.refuse(clause.span, "domain")
    elif any(st.inputs[name] != stated for name in names):
        st.refuse(clause.span, "type_mismatch")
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
    entries, refused = len(st.entries), len(st.refused)
    heading = None
    for part in tree.clauses:
        if isinstance(part, Clause) and part.kind == "heading":
            heading = part
        elif isinstance(part, Unread) and part.why == "unread_token":
            gate.append(part)
        else:
            _group(part, st)
    if heading is not None:
        _heading(heading, len(st.entries) > entries, len(st.refused) > refused, st)


def claims(trees: list, frame: dict) -> list:
    """Every tree's claims, in reading order: each sentence's statements, then its heading; the coverage gate's runs
    after every sentence."""
    st = _State(dict(frame["inputs"]))
    gate: list = []
    for n, tree in enumerate(trees):
        st.sentence = n
        _sentence(tree, st, gate)
    for unread in gate:
        st.refuse(unread.span, unread.why)
    return st.out


def claim_key(claim: Claim) -> str:
    """``code.claim/1:`` and the sha256 of the claim's canonical predicate."""
    encoded = json.dumps(canonical(claim.predicate), sort_keys=True, separators=(",", ":"))
    return f"{KEY_VERSION}:{hashlib.sha256(encoded.encode()).hexdigest()}"
