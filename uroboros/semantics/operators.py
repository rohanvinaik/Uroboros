"""uroboros.semantics.operators — L4, one pure function per operator label (docs/ARCHITECTURE.md, item 11).

Frozen shapes (change only with the integrator; the comparators made one ``COMPARE`` with the integrator, 2026-11-12):

OPERATIONS  ``{label: function}``: each ``function(operands, sign, signs) -> predicate | Unread-code str`` is pure,
            total over its arity, and the only place its label's meaning lives (one rule per operator: a lexicon
            entry, this function, a frozen predicate, its OPERAND_FIELDS row). ``signs`` is the Op's (``parse.Op.signs``,
            its entry's ``Operator.signs``). Labels: ``COMPARE`` (one operator for every comparator: its meaning is its
            entry's truth set, never narrowed; NOT is the Op's sign, the complement), ``BETWEEN`` (arity 3, the sign
            set its words add to each end), ``IN``, ``EXCEPT``, ``EACH``, ``EVERY``, ``ANY``, ``NO``, ``RETURN``,
            ``RAISE``, ``SIGN`` (negative, positive, nonnegative, zero: COMPARE with zero), ``MUST``; the arithmetic
            ``PLUS``, ``MINUS``, ``TIMES``, ``DIVIDE``, ``FLOOR_DIVIDE``, ``MODULO``, ``ROUND``, ``SUM``; ``APPLY`` (a
            declared function or a lexicon transform), ``INDEX``, ``LENGTH``. The first register (parity with
            ``brief.read``) needs only ``COMPARE``, ``BETWEEN``, ``SIGN``, ``RETURN``, ``RAISE`` and the linkers; the
            rest land after parity.
evaluate(tree) -> predicate | str    a parse tree (``parse.Op`` / ``Clause`` / ``Linked``) to a predicate, or a refusal
                                     code; never a guess.

The first register's operations. A comparison's subject is the condition's, which the claims layer binds: until
then it is ``SUBJECT``. "other than 13" is COMPARE 13 at {-1, +1}; "not at most 12" is COMPARE 12 at {-1, 0} with sign
-1, which holds at {+1}. A sign word is SIGN applied to itself, a word whose value is zero. BETWEEN owns inclusivity:
its ends include SAME exactly when its sign set holds 0, and the first register reads only a range whose words state
both ends included (anything else is ``range_unspecified``, as in the brief reader); then it checks that the ends are
ordered numbers. A decimal numeral's Literal is the float its text reads as, as in the brief reader (its token keeps
the exact Fraction): the rules are rendered with that float, so their normal forms and complements are computed with
it too. A linker combines what its clauses evaluate to; UNLESS and EXCEPT name a scope the first register does not
read.

arithmetic: PLUS, MINUS, TIMES, DIVIDE (exact), FLOOR_DIVIDE and MODULO make ``Arithmetic`` of their two terms; SUM
is a count, "the number of A above B": ``sum`` over each unit counted from one up to A that stands to B as its sign
set says ({+1} for "above"), of one; RETURN of a term is the function's value defined by it.

apply: APPLY is a declared function applied to its arguments, ``Apply(f, args)``, read through f's own premises
(never its written code); REFUSES is "f refuses x", ``TypeAssertion(Apply(f, (x,)), "RAISE")``, whether f's premises
refuse that call, and under NOT its negation. ``REFUSES`` is a label beside the frozen list (added for apply).

transforms: CHARACTER_COUNT measures a named string input in Python code points; LENGTH is "<n> characters", the
subject's length compared with n; IN is "with|without '<c>'",
``Membership``; INDEX is "the first|last character of x", ``Index(x, 0 | -1)``; APPLY of a ``LIBRARY`` transform
(``len``, ``strip``, ``lower``, ``remove``, ``lines``) is that transform; ANY over "any line of x" quantifies the
predicate that takes it.

discourse: DEFINES is a definition, ``Equality(Var(name, "definition"), term)``; ROUND is a term rounded to whole units
by a stated tie rule (``round_half_away``, ``round_half_toward``, ``round_half_even``), its mode supplied by the claims
layer from the brief's rounding instruction; EXAMPLE is a rounding's example, ``Equality(from, to)``. A reference
(REFERS) is resolved by the claims layer to the term it names before evaluation; evaluated unresolved it is
``reference_unresolved``.
"""

from __future__ import annotations

import ast
from fractions import Fraction

from uroboros.semantics.predicates import (
    Apply,
    Arithmetic,
    Comparison,
    Conditional,
    Conjunction,
    Disjunction,
    Equality,
    Index,
    Interval,
    Literal,
    Membership,
    Negation,
    Outcome,
    Quantified,
    Refusal,
    TypeAssertion,
    Var,
    complement,
)

SUBJECT = Var("_", None)  # the subject a condition is about, bound by the claims layer
INCLUDED = frozenset({0})  # the sign set that includes an end: SAME joins it


def _numeric(term: object) -> bool:
    return isinstance(term, Literal) and term.type in ("int", "float")


# ── The operations ───────────────────────────────────────────────────────────────────────────────────────────────────


def _compare(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A comparison of the subject with the one operand, holding at ``signs`` (or their complement under NOT)."""
    if signs is None or len(operands) != 1 or isinstance(operands[0], str):
        return "unread"
    return Comparison(SUBJECT, operands[0], signs if sign > 0 else complement(signs))


def _sign(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A sign word: a comparison of the subject with zero."""
    return _compare((Literal(0, "int"),), sign, signs)


def _between(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A range ``[low, high]`` over ordered numbers whose words state both ends included; under NOT, its negation."""
    if len(operands) != 2:
        return "unread"
    if signs != INCLUDED:
        return "range_unspecified"
    low, high = operands
    if not (_numeric(low) and _numeric(high)):
        return "range_not_numeric"
    if low.value > high.value:
        return "empty_range"
    interval = Interval(SUBJECT, Comparison(SUBJECT, low, frozenset({1}) | signs), Comparison(SUBJECT, high, frozenset({-1}) | signs))
    return interval if sign > 0 else Negation(interval)


def _return(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """The function returns a literal, which must render as itself; or (arithmetic) a term over its inputs."""
    if len(operands) == 1 and isinstance(operands[0], Arithmetic | Var | Apply | Index) and sign > 0:
        return Outcome(operands[0])
    if len(operands) != 1 or not isinstance(operands[0], Literal) or operands[0].type == "exception":
        return "outcome_not_literal"
    if sign < 0:
        return "negated_outcome"
    value = operands[0].value
    try:
        exact = ast.literal_eval(repr(value)) == value
    except (ValueError, SyntaxError):
        exact = False
    return Outcome(operands[0]) if exact else "outcome_not_literal"


def _raise(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """The function raises a named exception."""
    if len(operands) != 1 or not isinstance(operands[0], Literal) or operands[0].type != "exception":
        return "exception_unnamed"
    return Refusal(operands[0]) if sign > 0 else "negated_outcome"


def _implies(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A conditional: its conditions, conjoined, then its consequent."""
    conditions = [p for p in operands if not isinstance(p, Outcome | Refusal)]
    consequents = [p for p in operands if isinstance(p, Outcome | Refusal)]
    if len(consequents) != 1 or not conditions:
        return "consequent_unattached" if consequents else "antecedent_unattached"
    condition = conditions[0] if len(conditions) == 1 else Conjunction(tuple(conditions))
    return Conditional(condition, consequents[0], None)


def _otherwise(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """The consequent under the complement of what precedes it: what precedes is the claims layer's to know."""
    return "complement_scope"


def _conjoin(operands: tuple, sign: int, signs: frozenset | None) -> object:
    return Conjunction(tuple(operands))


def _disjoin(operands: tuple, sign: int, signs: frozenset | None) -> object:
    return Disjunction(tuple(operands))


def _every(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """EVERY, EACH and ANY over a subject add nothing to its condition."""
    return operands[0] if len(operands) == 1 else Conjunction(tuple(operands))


def _no(operands: tuple, sign: int, signs: frozenset | None) -> object:
    return "quantifier"


def _connective(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """UNLESS and EXCEPT: a scope the first register does not read."""
    return "connective"


_ARITHMETIC = {"PLUS": "+", "MINUS": "-", "TIMES": "*", "DIVIDE": "/", "FLOOR_DIVIDE": "//", "MODULO": "%"}
UNIT = Var("_unit", "int")  # what a count ranges over, the units counted from one: a name no input has


def _arithmetic(label: str):
    """One arithmetic operation: its two operands, terms, in order (exact: ``/`` is division without rounding)."""

    def operation(operands: tuple, sign: int, signs: frozenset | None) -> object:
        if len(operands) != 2 or sign < 0 or not all(isinstance(o, _TERMS) for o in operands):
            return "outcome_not_literal"
        return Arithmetic(_ARITHMETIC[label], tuple(operands))

    operation.__name__ = f"_{label.lower()}"
    return operation


def _sum(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A count, "the number of A above B": the sum, over each unit counted from one up to A that stands to B as
    ``signs`` says, of one."""
    if len(operands) != 2 or sign < 0 or signs is None or not all(isinstance(o, Var | Arithmetic | Literal) for o in operands):
        return "outcome_not_literal"
    counted, bound = operands
    units = Conjunction((Comparison(UNIT, Literal(1, "int"), frozenset({0, 1})), Comparison(UNIT, counted, frozenset({-1, 0})), Comparison(UNIT, bound, signs)))
    return Arithmetic("sum", (Quantified("EACH", UNIT, units, Literal(1, "int")),))


_TERMS = (Literal, Var, Arithmetic, Apply, Index)
LIBRARY = frozenset({"len", "strip", "lower", "remove", "lines"})  # the library transforms the transforms register reads
LINE = Var("_line", "str")  # what "any line of x" ranges over: a name no input has
REQUIRES_STR = "required:str"  # a lexical input requirement, discharged against the frame before emitting a claim


def _apply(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A function applied to its arguments: a declared one, ``f(a, b)``, what it returns as its own premises define
    it; or a library transform (``LIBRARY``)."""
    callee, *args = operands
    if sign < 0 or not all(isinstance(a, _TERMS) for a in args):
        return "outcome_not_literal"
    return Apply(callee, tuple(args))


def _refuses(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """``f refuses x``: the declared function's own premises refuse that call (``TypeAssertion`` of the call, RAISE);
    of "any line of x", whether it refuses any one of them; under NOT, its negation."""
    callee, argument = operands
    if isinstance(argument, Quantified) and argument.body is None:
        refused = Quantified(argument.quantifier, argument.var, argument.domain, TypeAssertion(Apply(callee, (argument.var,)), "RAISE"))
    elif isinstance(argument, _TERMS):
        refused = TypeAssertion(Apply(callee, (argument,)), "RAISE")
    else:
        return "subject_unread"
    return refused if sign > 0 else Negation(refused)


def _any(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"any line of x": ANY over the lines, its body the predicate that takes it (pending, None, until then); over a
    subject (the first register's quantified scope) it adds nothing."""
    if len(operands) == 1 and isinstance(operands[0], Apply) and operands[0].callee == "lines":
        return Quantified("ANY", LINE, operands[0], None)
    return _every(operands, sign, signs)


def _character_count(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """Python string length, carrying the input type required by the word “characters” into binding."""
    if len(operands) != 1 or not isinstance(operands[0], Var) or sign < 0:
        return "constant_type"
    return Apply("len", (Var(operands[0].name, REQUIRES_STR),))


def _length(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"exactly ten characters": the subject's length compared with the count, holding at ``signs``."""
    if len(operands) != 1 or not isinstance(operands[0], Literal) or signs is None:
        return "operand_not_constant"
    return Comparison(Apply("len", (SUBJECT,)), operands[0], signs if sign > 0 else complement(signs))


def _in(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"with '='", "without '='": the character in the subject (sign -1: not in it)."""
    if len(operands) != 1 or not isinstance(operands[0], Literal):
        return "operand_not_constant"
    return Membership(operands[0], SUBJECT, sign)


def _index(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"the first|last character of x": its end, as a slice of at most one character (none of an empty x)."""
    if len(operands) != 2 or not isinstance(operands[0], _TERMS) or not isinstance(operands[1], Literal):
        return "outcome_not_literal"
    return Index(operands[0], operands[1])


_CALLS = ("APPLY", "REFUSES", "DEFINES")  # the first operand names a function or a definition: no term
MODES = ("half_away", "half_toward", "half_even")  # how a rounding breaks a tie: away from zero, toward it, to even


def _defines(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"The exact portion is <term>": the name's value, ``Equality(Var(name, "definition"), term)``."""
    name, term = operands
    if not isinstance(name, str) or not isinstance(term, _TERMS):
        return "outcome_not_literal"
    return Equality(Var(name, "definition"), term)


def _round(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A term rounded to the nearest whole unit, a tie broken by the mode the brief states: ``Arithmetic("round_<mode>",
    (term,))``; the claims layer gives it the mode, from the brief's rounding instruction."""
    if len(operands) != 2 or not isinstance(operands[0], _TERMS) or not (isinstance(operands[1], Literal) and operands[1].value in MODES):
        return "rounding_unstated"
    return Arithmetic(f"round_{operands[1].value}", (operands[0],))


def _divisible(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """"divisible by n": the subject modulo n is zero (under NOT, it is not)."""
    if len(operands) != 1 or not (isinstance(operands[0], Literal) and operands[0].type == "int" and operands[0].value != 0):
        return "operand_not_constant"
    return Comparison(Arithmetic("%", (SUBJECT, operands[0])), Literal(0, "int"), frozenset({0}) if sign > 0 else frozenset({-1, 1}))


def _example(operands: tuple, sign: int, signs: frozenset | None) -> object:
    """A rounding's example, "0.5 cents becomes 1": ``Equality(from, to)``, checked by the claims layer."""
    return Equality(operands[0], operands[1]) if len(operands) == 2 else "unread"


OPERATIONS: dict = {
    "COMPARE": _compare,
    "APPLY": _apply,
    "REFUSES": _refuses,
    "CHARACTER_COUNT": _character_count,
    "LENGTH": _length,
    "DEFINES": _defines,
    "DIVISIBLE": _divisible,
    "ROUND": _round,
    "EXAMPLE": _example,
    "IN": _in,
    "INDEX": _index,
    **{label: _arithmetic(label) for label in _ARITHMETIC},
    "SUM": _sum,
    "SIGN": _sign,
    "BETWEEN": _between,
    "RETURN": _return,
    "RAISE": _raise,
    "IMPLIES": _implies,
    "OTHERWISE": _otherwise,
    "AND": _conjoin,
    "OR": _disjoin,
    "EACH": _every,
    "EVERY": _every,
    "ANY": _any,
    "NO": _no,
    "UNLESS": _connective,
    "EXCEPT": _connective,
}


# ── Evaluation ───────────────────────────────────────────────────────────────────────────────────────────────────────


def term(atom: object) -> object:
    """The term a parse Atom denotes: a Literal or an input's Var, or a refusal code (pure). A sign word denotes zero."""
    entry, token = atom.entry, atom.token
    if entry is not None and entry.operator is not None and entry.operator.label == "SIGN":
        return Literal(0, "int")
    kind, value = token.kind, token.value
    if kind == "NUMBER":  # a decimal numeral is the float its text reads as (inf beyond range), as in the brief reader
        return Literal(float(token.text), "float") if isinstance(value, Fraction) else Literal(value, "int")
    if kind in ("STRING", "BOOL", "NONE", "EXCEPTION"):
        return Literal(value, {"STRING": "str", "BOOL": "bool", "NONE": "none", "EXCEPTION": "exception"}[kind])
    if kind == "INPUT":
        return Var(value, None)
    return "operand_not_constant"


def evaluate(tree: object) -> object:
    """A parse tree to a predicate, or a refusal code; never a guess (pure)."""
    kind = type(tree).__name__
    if kind == "Atom":
        return term(tree)
    if kind == "Unread":
        return tree.why
    if kind == "Op":
        called = tree.label in _CALLS  # its first operand names the declared function, which is no term
        operands = [evaluate(o) for o in tree.operands[called:]]
        failed = next((o for o in operands if isinstance(o, str)), None)
        if failed is not None or tree.label not in OPERATIONS:
            return failed or "unread"
        callee = (tree.operands[0].token.value,) if called else ()
        return OPERATIONS[tree.label]((*callee, *operands), tree.sign, tree.signs)
    if kind == "Clause":
        if tree.kind == "otherwise":  # what precedes is the claims layer's to know
            return "complement_scope"
        if tree.kind not in ("condition", "consequent"):
            return "unread"
        parts = [evaluate(p) for p in tree.parts if type(p).__name__ != "Atom"]  # an atom's subject is bound later
        failed = next((p for p in parts if isinstance(p, str)), None)
        if failed is not None:
            return failed
        return parts[0] if len(parts) == 1 else Conjunction(tuple(parts))
    if kind == "Linked":
        clauses = [evaluate(c) for c in tree.clauses]
        failed = next((c for c in clauses if isinstance(c, str)), None)
        if failed is not None:
            return failed
        return OPERATIONS[tree.linker](tuple(clauses), 1, None) if tree.linker in OPERATIONS else "unread"
    return "unread"
