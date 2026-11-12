"""uroboros.harness.entail — exact entailment over a function's typed rules (docs/ARCHITECTURE.md, The build, item 7).

Ported from TrialLedger's layer two (``TrialLedger/layer2/assertions.py`` and ``entail.py`` at commit 4716ee6), with a
program vocabulary in place of the clinical one. It is a port, not a dependency: TrialLedger's engine owns clinical
entailment and is held at 96.5% mutant-complete; this one owns program-domain entailment and grows what a clinical
tool should not carry (integer types and outcome enumerations). Keep the lineage in this docstring when the engines
diverge. Rules here compare one input with a constant, which keeps the enumeration exact. A comparison between two
inputs (``used <= included``) is the relation decider's: a relation in ``premises``, evaluated at the call.

Frozen shapes (change only with the integrator):

Literal     ``Literal(key, op, value)``: ``key`` is ``<qualname>.<parameter>`` or ``<qualname>.result``; ``op`` one of
            ``<``, ``<=``, ``>``, ``>=``, ``==``, ``!=``, ``in``, ``not_in``; ``value`` an int, float, str or bool, or for
            ``in``/``not_in`` a tuple of them. Integer-typed keys are compared as integers (``x <= 12`` is ``x < 13``).
Formula     a Literal, ``AllOf(parts)``, ``AnyOf(parts)`` or ``Not(part)``.
Premise     ``Premise(id, when, then, status)``: under ``when`` (a Formula, or None for always), ``then`` holds. A
            ``proposed`` premise is never used to decide; it only appears as a blocker. A call is pinned as a known
            premise with ``when`` None and ``then`` its arguments' equalities; it then appears in proofs by its id.
Decision    ``Decision(result, proof, blockers)``: ``result`` one of RESULTS; ``proof`` the premise ids a decided result
            rests on (minimal, as TrialLedger computes it), and for an UNDETERMINED with ``undecided_by_constraints``
            every premise considered (not minimal); ``blockers`` named reasons an undecided result is undecided
            (``undecided_by_constraints``, ``no_constraint_mentions_query``, ``proposed_refused:<id>``,
            ``resource_bound``) or an unsupported one unsupported (``query:<problem>``, ``premise:<id>:<problem>``,
            ``duplicate_premise_id:<id>``, ``premise_without_id``, ``status_outside_vocabulary:<id>``, with the
            problems ``formula_problem`` names). A decided result still lists ``proposed_refused:<id>``, as TrialLedger
            does: branch on ``result``, never on whether ``blockers`` is empty. A query value outside a closed key's
            declared values holds nowhere: REFUTED with proof ``()`` when a known premise mentions the key, the
            declaration alone refuting it, else UNDETERMINED with ``no_constraint_mentions_query``.
Types       ``types``: ``{key: "int" | "float" | "str" | "bool" | ("enum", values)}``; an enumerated key is closed over
            its values; a result key over a function's declared outcomes. The contract writes an enumeration as
            ``{"enum": [...]}``; the premises compiler translates it, and any other form is ``type_outside_vocabulary``.
Coverage    ``cover``'s return: ``{"covered": bool, "uncovered": [assignment], "overlaps": [[*ids, assignment]],
            "blockers": [code]}``. An assignment is ``{key: value}`` over the full keys, in ``keys`` order, every key in
            ``keys`` present, a float key's value a float and any other as written. An overlap names the minimal set of
            conflicting premise ids, sorted (two for rule-shaped premises), then the assignment. ``blockers`` is
            ``["resource_bound"]`` when the sample or a point's check passed the bound, else empty.

The port, function by function (TrialLedger 4716ee6, then here):

- ``assertions.Literal``, ``AllOf``, ``AnyOf``, ``Not``: the frozen Literal and connectives. A literal is keyed by a
  plain string; Subject, Predicate, Value, TemporalScope, Scope, Opaque, Branch, Span, Rule and ScopedAssertion are
  dropped, and with them polarity, qualifiers, cohort scope, time and evidence.
- ``entail.proposition_formula``, ``_negate``, ``_fold``: ``_formula``, ``_negate``, ``_fold``. A literal compiles by its
  key's declared type (``_literal``), where TrialLedger compiled by its value kind.
- ``entail.assertion_formula``: ``_known``. A known premise is ``not when or then``, a proposed one is refused with
  ``proposed_refused:<id>``; modality, rule and resolution are dropped.
- ``entail._atoms``, ``_holds``, ``_satisfiable``: kept, with each variable's values from its declared type
  (``_domain``) where TrialLedger read the family from the key's prefix.
- ``entail._components``: unchanged.
- ``entail._proof``: the same deletion, by id, with no status ranking (only known premises decide).
- ``entail.decide``: ``decide``. Every component's satisfiability first, then the query's. Scope routing
  (``scope_blocker_code``), ``OUT_OF_SCOPE`` and a conclusion's status are dropped.
- Not ported: ``weakest_status`` and interpolated premises, ``Context``, ``eligibility_witness``,
  ``rejected_outcome``, ``canonical`` and ``from_canonical``.

Added for the program domain:

- Integer keys. Every comparison becomes ``>=`` or ``<`` against an integer (``_integer``), and ``==`` is the pair of
  those, so an integer domain has no fractional gap. ``==``, ``!=``, ``in`` and ``not_in`` with a non-integral
  constant are refused, never folded to false.
- Float keys, exact over Fraction thresholds, their midpoints and one value beyond each end (TrialLedger's
  measurements).
- ``str`` is an open domain: every value named and one unlisted. ``bool`` and ``("enum", values)`` are closed, so the
  outcomes of one result key exclude each other. Ordering a ``str``, ``bool`` or enum key is refused.
- ``UNSUPPORTED``, with the problem named, where TrialLedger raised ``ModelError``.
- ``formula_problem``, for the premises compiler, and ``cover``, for the authoring gate.
"""

from __future__ import annotations

import dataclasses
import itertools
import math
import operator
from fractions import Fraction

ENTAILED = "ENTAILED"
REFUTED = "REFUTED"
UNDETERMINED = "UNDETERMINED"
INCONSISTENT = "INCONSISTENT"
UNSUPPORTED = "UNSUPPORTED"
RESULTS = (ENTAILED, REFUTED, UNDETERMINED, INCONSISTENT, UNSUPPORTED)
# The declared resource bound: the most assignments one enumeration may visit. Beyond it the decision is
# UNDETERMINED with the blocker "resource_bound", never a guess.
MAX_ASSIGNMENTS = 1 << 16

OPS = ("<", "<=", ">", ">=", "==", "!=", "in", "not_in")
STATUSES = ("known", "proposed")
SCALAR_TYPES = ("int", "float", "str", "bool")
COMPARE = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge, "==": operator.eq}
# The member an open str domain always keeps: a value no literal names.
UNLISTED = "\u0000unlisted"
TRUE = ("const", True)
QUERY = ""  # the query's label among the components (premise ids are never empty)


@dataclasses.dataclass(frozen=True)
class Literal:
    key: str
    op: str
    value: object


@dataclasses.dataclass(frozen=True)
class AllOf:
    parts: tuple


@dataclasses.dataclass(frozen=True)
class AnyOf:
    parts: tuple


@dataclasses.dataclass(frozen=True)
class Not:
    part: object


@dataclasses.dataclass(frozen=True)
class Premise:
    id: str
    when: object
    then: object
    status: str = "known"


@dataclasses.dataclass(frozen=True)
class Decision:
    result: str
    proof: tuple = ()
    blockers: tuple = ()


class _Refused(ValueError):
    """A formula, premise or type outside the vocabulary; its argument names the problem."""


# ── Types (pure) ────────────────────────────────────────────────────────────────────────────────────────────────────


def _scalar(value: object) -> bool:
    """An int, str, bool or finite float."""
    if isinstance(value, float):
        return math.isfinite(value)
    return isinstance(value, int | str)


def _kind(declared: object) -> str:
    """A declared type's family: ``int``, ``float``, ``str``, ``bool``, ``enum``, or ``""`` outside the vocabulary.
    An enumeration is ``("enum", values)`` with at least one value, each a scalar, none repeated."""
    if isinstance(declared, str):
        return declared if declared in SCALAR_TYPES else ""
    if not (isinstance(declared, tuple | list) and len(declared) == 2 and declared[0] == "enum"):
        return ""
    values = declared[1]
    if not (isinstance(values, tuple | list) and values and all(_scalar(v) for v in values)):
        return ""
    return "enum" if len(set(values)) == len(values) else ""


def _closed(declared: object) -> tuple:
    """The values of a closed type: bool's two, or an enumeration's, in their declared order."""
    return (False, True) if declared == "bool" else tuple(declared[1])


def _key_kind(key: object, types: dict) -> str:
    """The family of a key's declared type; ``_Refused`` for a key with no type or one outside the vocabulary."""
    if not isinstance(key, str) or key not in types:
        raise _Refused(f"untyped_key:{key}")
    kind = _kind(types[key])
    if not kind:
        raise _Refused(f"type_outside_vocabulary:{key}")
    return kind


# ── Formulas (pure; TrialLedger's proposition_formula, _negate and _fold) ─────────────────────────────────────────────


def _negate(formula: tuple) -> tuple:
    if formula[0] == "const":
        return ("const", not formula[1])
    return ("not", formula)


def _fold(op: str, parts: tuple) -> tuple:
    """A conjunction or disjunction with its constant parts folded away."""
    absorbing = op == "or"
    if ("const", absorbing) in parts:
        return ("const", absorbing)
    kept = tuple(part for part in parts if part != ("const", not absorbing))
    if not kept:
        return ("const", not absorbing)
    return kept[0] if len(kept) == 1 else (op, kept)


def _number(key: str, value: object) -> Fraction:
    """A numeric constant, exactly; a bool, a non-number or a non-finite float is refused."""
    if isinstance(value, bool) or not isinstance(value, int | float) or not _scalar(value):
        raise _Refused(f"value_not_of_type:{key}")
    return Fraction(value)


def _integer(key: str, op: str, number: Fraction) -> tuple:
    """``x <op> c`` over the integers as one comparison, ``>=`` or ``<``, against an integer: ``x < c`` is
    ``x < ceil(c)``, ``x >= c`` is ``x >= ceil(c)``, ``x <= c`` is ``x < floor(c) + 1``, ``x > c`` is
    ``x >= floor(c) + 1``. So ``x <= 12`` is ``x < 13`` and ``x <= 12.5`` is ``x < 13``."""
    if op in ("<", ">="):
        return ("cmp", key, op, math.ceil(number))
    return ("cmp", key, "<" if op == "<=" else ">=", math.floor(number) + 1)


def _equal(key: str, kind: str, value: object) -> tuple:
    """``key == value`` over the key's type. On an integer key, ``>= v`` and ``< v + 1``; a non-integral value is
    refused (a fraction pinned on an integer key is a type error, not a contradiction). On a float key, an exact
    comparison. Otherwise a member: a bool for bool, a str for str, any scalar for an enumeration, where a value
    outside the declared ones holds at no value of the key."""
    if kind in ("int", "float"):
        number = _number(key, value)
        if kind == "float":
            return ("cmp", key, "==", number)
        if number.denominator != 1:
            raise _Refused(f"value_not_of_type:{key}")
        return ("and", (("cmp", key, ">=", int(number)), ("cmp", key, "<", int(number) + 1)))
    fits = {"bool": isinstance(value, bool), "str": isinstance(value, str), "enum": _scalar(value)}[kind]
    if not fits:
        raise _Refused(f"value_not_of_type:{key}")
    return ("member", key, value)


def _literal(item: Literal, types: dict) -> tuple:
    """One literal as a formula over its key's declared type. ``!=`` and ``not_in`` negate ``==`` and ``in``;
    ``in`` is the disjunction of equalities over a non-empty tuple; an ordering compares a number."""
    kind = _key_kind(item.key, types)
    key, op, value = item.key, item.op, item.value
    if op not in OPS:
        raise _Refused(f"op_outside_vocabulary:{key}")
    if op in ("in", "not_in"):
        if not isinstance(value, tuple | list) or not value:
            raise _Refused(f"value_not_of_type:{key}")
        held = _fold("or", tuple(_equal(key, kind, member) for member in value))
        return _negate(held) if op == "not_in" else held
    if op in ("==", "!="):
        held = _equal(key, kind, value)
        return _negate(held) if op == "!=" else held
    if kind not in ("int", "float"):
        raise _Refused(f"op_not_for_type:{key}")
    number = _number(key, value)
    return ("cmp", key, op, number) if kind == "float" else _integer(key, op, number)


def _formula(item: object, types: dict) -> tuple:
    """A Formula compiled for enumeration; ``AllOf``, ``AnyOf`` and ``Not`` keep their structure (an empty ``AllOf``
    is true, an empty ``AnyOf`` false). Anything else is refused as ``not_formula``."""
    if isinstance(item, Literal):
        return _literal(item, types)
    if isinstance(item, Not):
        return _negate(_formula(item.part, types))
    if isinstance(item, AllOf | AnyOf) and isinstance(item.parts, tuple | list):
        parts = tuple(_formula(part, types) for part in item.parts)
        return _fold("and" if isinstance(item, AllOf) else "or", parts)
    raise _Refused("not_formula")


def formula_problem(formula: object, types: dict) -> str:
    """What makes a Formula undecidable under ``types``, as a code, or ``ok`` (pure): ``not_formula``,
    ``untyped_key:<key>``, ``type_outside_vocabulary:<key>``, ``op_outside_vocabulary:<key>``,
    ``op_not_for_type:<key>`` (an ordering on a str, bool or enumerated key), ``value_not_of_type:<key>``."""
    try:
        _formula(formula, types)
    except _Refused as problem:
        return str(problem)
    return "ok"


def _known(premises: list, types: dict) -> tuple:
    """The known premises' formulas by id, each ``not when or then``, and the blockers the proposed ones raise
    (``proposed_refused:<id>``, sorted). TrialLedger's ``assertion_formula``. ``_Refused`` names the first problem by id
    order: ``premise_without_id``, ``duplicate_premise_id:<id>``, ``status_outside_vocabulary:<id>``,
    ``premise:<id>:<formula problem>``. A proposed premise is never compiled."""
    ids = [p.id if isinstance(p, Premise) else None for p in premises]
    if not all(isinstance(i, str) and i for i in ids):
        raise _Refused("premise_without_id")
    repeated = sorted({i for i in ids if ids.count(i) > 1})
    if repeated:
        raise _Refused(f"duplicate_premise_id:{repeated[0]}")
    formulas, blockers = {}, []
    for premise in sorted(premises, key=lambda p: p.id):
        if premise.status == "proposed":
            blockers.append(f"proposed_refused:{premise.id}")
            continue
        if premise.status != "known":
            raise _Refused(f"status_outside_vocabulary:{premise.id}")
        try:
            when = TRUE if premise.when is None else _formula(premise.when, types)
            formulas[premise.id] = _fold("or", (_negate(when), _formula(premise.then, types)))
        except _Refused as problem:
            raise _Refused(f"premise:{premise.id}:{problem}") from None
    return formulas, tuple(blockers)


# ── Exact finite enumeration (pure; TrialLedger's _atoms, _holds, _satisfiable, _components, _proof) ──────────────────


def _atoms(formula: tuple) -> list:
    """Every variable occurrence of a formula: (key, the threshold or member it names)."""
    tag = formula[0]
    if tag == "const":
        return []
    if tag in ("cmp", "member"):
        return [(formula[1], formula[-1])]
    if tag == "not":
        return _atoms(formula[1])
    return [atom for part in formula[1] for atom in _atoms(part)]


def _holds(formula: tuple, assignment: dict) -> bool:
    tag = formula[0]
    if tag == "const":
        return formula[1]
    if tag == "cmp":
        return COMPARE[formula[2]](assignment[formula[1]], formula[3])
    if tag == "member":
        return assignment[formula[1]] == formula[2]
    if tag == "and":
        return all(_holds(part, assignment) for part in formula[1])
    if tag == "or":
        return any(_holds(part, assignment) for part in formula[1])
    return not _holds(formula[1], assignment)


def _domain(declared: object, named: list) -> list:
    """The values one variable takes in an enumeration, exact for every comparison the formulas make. An integer key
    takes each threshold named and one below the least: with every comparison ``>=`` or ``<`` against an integer,
    each threshold stands for the integers up to the next. A float key takes each threshold, each midpoint between
    two and one beyond each end, as Fractions (a comparison with a named threshold is constant between them). A str
    key takes each value named and one unlisted (the domain is open). A closed key takes its declared values."""
    kind = _kind(declared)
    if kind in ("bool", "enum"):
        return list(_closed(declared))
    cuts = sorted(set(named))
    if kind == "str":
        return [*cuts, UNLISTED]
    if not cuts:
        return [0]
    if kind == "int":
        return [cuts[0] - 1, *cuts]
    between = [(low + high) / 2 for low, high in itertools.pairwise(cuts)]
    return sorted({cuts[0] - 1, *cuts, *between, cuts[-1] + 1})


def _space(formulas: list, types: dict, bound: int, extra: tuple = ()) -> tuple | None:
    """The variables the formulas (and ``extra``) name, sorted, and each one's values; None past the bound."""
    named: dict = {key: [] for key in extra}
    for key, payload in (atom for formula in formulas for atom in _atoms(formula)):
        named.setdefault(key, []).append(payload)
    keys = sorted(named)
    ranges = [_domain(types[key], named[key]) for key in keys]
    if math.prod(len(values) for values in ranges) > bound:
        return None
    return keys, ranges


def _models(formulas: list, keys: list, ranges: list):
    """Every assignment over ``keys`` that satisfies every formula, in sorted order."""
    for chosen in itertools.product(*ranges):
        assignment = dict(zip(keys, chosen, strict=True))
        if all(_holds(formula, assignment) for formula in formulas):
            yield assignment


def _satisfiable(formulas: list, types: dict, bound: int) -> bool | None:
    """Whether some assignment satisfies every formula; None when the domains exceed the bound."""
    space = _space(formulas, types, bound)
    if space is None:
        return None
    return next(_models(formulas, *space), None) is not None


def _components(items: list) -> list:
    """The labels grouped by shared variables (transitively), each group sorted, the groups sorted."""
    groups: list = []
    for label, variables in items:
        joined, labels, rest = set(variables), [label], []
        for group_variables, group_labels in groups:
            if group_variables & joined:
                joined |= group_variables
                labels += group_labels
            else:
                rest.append((group_variables, group_labels))
        groups = [*rest, (joined, labels)]
    return sorted(tuple(sorted(labels)) for _, labels in groups)


def _proof(members: dict, extra: tuple, types: dict, bound: int) -> tuple:
    """A minimal set of premise ids whose formulas with ``extra`` are unsatisfiable: each premise is dropped, in id
    order, when the rest still suffice, so the proof is deterministic."""
    kept = sorted(members)
    for premise_id in sorted(members):
        trial = [i for i in kept if i != premise_id]
        if _satisfiable([members[i] for i in trial] + [extra], types, bound) is False:
            kept = trial
    return tuple(kept)


def _group_of(label_variables: set, formulas: dict) -> tuple:
    """Every component of the premises with ``label_variables`` as the query's label, and the query's members."""
    variables = {premise_id: {key for key, _ in _atoms(formula)} for premise_id, formula in formulas.items()}
    groups = _components([(QUERY, label_variables), *variables.items()])
    asked = next(group for group in groups if QUERY in group)
    return groups, {premise_id: formulas[premise_id] for premise_id in asked if premise_id != QUERY}


def decide(premises: list, query: object, types: dict, bound: int = MAX_ASSIGNMENTS) -> Decision:
    """Whether the known premises entail, refute or leave undecided the query, by exact finite enumeration over the
    keys the query's connected component depends on (TrialLedger's ``decide``). Satisfiability first: inconsistent
    premises entail nothing and answer INCONSISTENT with the conflicting ids as proof.

    UNSUPPORTED: the query or a premise is outside the vocabulary; the blocker names it (``query:<problem>``, or
    ``_known``'s codes). INCONSISTENT: some component of the premises is unsatisfiable, anywhere; its proof a minimal
    unsatisfiable set. UNDETERMINED with ``resource_bound``: a component exceeds the bound, so nothing is shown.
    UNDETERMINED with ``no_constraint_mentions_query``: no known premise shares a key with the query. ENTAILED or
    REFUTED: the query, or its negation, holds at every assignment of its component that satisfies the premises,
    with a minimal proof. Otherwise UNDETERMINED with ``undecided_by_constraints``, the proof every premise
    considered. Every decision's blockers also name each proposed premise (``proposed_refused:<id>``)."""
    try:
        asked = _formula(query, types)
    except _Refused as problem:
        return Decision(UNSUPPORTED, (), (f"query:{problem}",))
    try:
        formulas, refused = _known(premises, types)
    except _Refused as problem:
        return Decision(UNSUPPORTED, (), (str(problem),))
    groups, members = _group_of({key for key, _ in _atoms(asked)}, formulas)
    exhausted = False
    for group in groups:
        component = {premise_id: formulas[premise_id] for premise_id in group if premise_id != QUERY}
        state = _satisfiable(list(component.values()), types, bound) if component else True
        if state is False:
            return Decision(INCONSISTENT, _proof(component, TRUE, types, bound), refused)
        exhausted = exhausted or state is None
    if exhausted:
        return Decision(UNDETERMINED, (), tuple(sorted({*refused, "resource_bound"})))
    if not members:
        return Decision(UNDETERMINED, (), tuple(sorted({*refused, "no_constraint_mentions_query"})))
    against = _satisfiable([*members.values(), _negate(asked)], types, bound)
    towards = _satisfiable([*members.values(), asked], types, bound)
    if against is None or towards is None:
        return Decision(UNDETERMINED, (), tuple(sorted({*refused, "resource_bound"})))
    if against is False:
        return Decision(ENTAILED, _proof(members, _negate(asked), types, bound), refused)
    if towards is False:
        return Decision(REFUTED, _proof(members, asked, types, bound), refused)
    return Decision(UNDETERMINED, tuple(sorted(members)), tuple(sorted({*refused, "undecided_by_constraints"})))


# ── Coverage: the authoring gate's check (pure) ─────────────────────────────────────────────────────────────────────


def _sample(declared: object, named: list) -> list:
    """The values ``cover`` tries for one key. Each threshold k gives k-1, k and k+1, which include one value beyond
    each end; a float key also each midpoint, so no cell between two thresholds is missed. A str key takes each
    value named and one more, a closed key its declared values, and a key with no threshold 0."""
    kind = _kind(declared)
    if kind in ("bool", "enum"):
        return list(_closed(declared))
    cuts = sorted(set(named))
    if kind == "str":
        # One value no comparison names: the empty string, or else one longer than every value named. Chosen without a
        # loop, so every mutant of this choice terminates and Detective can measure it.
        fresh = "" if "" not in cuts else "?" * (1 + max(len(cut) for cut in cuts))
        return [*cuts, fresh]
    if not cuts:
        return [0]
    near = {cut + step for cut in cuts for step in (-1, 0, 1)}
    if kind == "float":
        near |= {(low + high) / 2 for low, high in itertools.pairwise(cuts)}
    return sorted(near)


def _pin(key: str, kind: str, value: object) -> tuple:
    """``key == value`` for a sampled value."""
    if kind == "int":
        return ("and", (("cmp", key, ">=", value), ("cmp", key, "<", value + 1)))
    return ("cmp", key, "==", value) if kind == "float" else ("member", key, value)


def _plain(kind: str, value: object) -> object:
    """A sampled value as reported: a float key's as a float, any other as sampled."""
    return float(value) if kind == "float" else value


def _outcomes_at(formulas: list, types: dict, outcome_key: str, bound: int) -> set | None:
    """The outcomes the formulas leave possible; None past the bound."""
    space = _space(formulas, types, bound, (outcome_key,))
    if space is None:
        return None
    return {assignment[outcome_key] for assignment in _models(formulas, *space)}


def cover(premises: list, keys: tuple, types: dict, outcome_key: str, bound: int = MAX_ASSIGNMENTS) -> dict:
    """Whether the known premises decide ``outcome_key`` at every value of ``keys`` (the authoring gate's coverage
    check), over a sample generated from the premises' own thresholds: each threshold k gives k-1, k and k+1, and one
    value beyond each end. ``{"covered": bool, "uncovered": [assignment, ...], "overlaps": [[*ids, assignment], ...],
    "blockers": [code, ...]}`` (the Coverage shape above).

    A point is decided when exactly one outcome is possible there, uncovered when more than one is, and an overlap when
    none is: its entry names the minimal set of premise ids that conflict there, sorted (two for rule-shaped premises),
    then the point. A point whose check passed the bound is never shown decided: it is uncovered, and ``blockers`` is
    ``["resource_bound"]``. A sample larger than the bound checks nothing: not covered, no points, ``blockers``
    ``["resource_bound"]``. Only the premises connected to ``keys`` and the outcome are read; proposed ones decide
    nothing. ``ValueError`` names a caller's misuse, never a property of the premises: a malformed premise
    (``_known``'s codes), ``untyped_key:<key>``, ``outcome_not_closed:<key>``."""
    try:
        formulas, _ = _known(premises, types)
        kinds = [_key_kind(key, types) for key in keys]
    except _Refused as problem:
        raise ValueError(str(problem)) from None
    if not isinstance(outcome_key, str) or _kind(types.get(outcome_key)) not in ("bool", "enum"):
        raise ValueError(f"outcome_not_closed:{outcome_key}")
    _, members = _group_of({*keys, outcome_key}, formulas)
    named = [atom for formula in members.values() for atom in _atoms(formula)]
    samples = [_sample(types[key], [payload for k, payload in named if k == key]) for key in keys]
    if math.prod(len(values) for values in samples) > bound:
        return {"covered": False, "uncovered": [], "overlaps": [], "blockers": ["resource_bound"]}
    uncovered, overlaps, cut = [], [], False
    for chosen in itertools.product(*samples):
        pin = _fold("and", tuple(_pin(key, kind, value) for key, kind, value in zip(keys, kinds, chosen, strict=True)))
        point = {key: _plain(kind, value) for key, kind, value in zip(keys, kinds, chosen, strict=True)}
        outcomes = _outcomes_at([*members.values(), pin], types, outcome_key, bound)
        cut = cut or outcomes is None
        if outcomes is None or len(outcomes) > 1:
            uncovered.append(point)
        elif not outcomes:
            overlaps.append([*_proof(members, pin, types, bound), point])
    covered = not uncovered and not overlaps
    return {"covered": covered, "uncovered": uncovered, "overlaps": overlaps, "blockers": ["resource_bound"] if cut else []}
