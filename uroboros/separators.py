"""The separator planner (docs/SEMANTIC_COMPUTER.md, Rival resolution and the source table; docs/INTENT_LANGUAGE.md,
The solver; docs/BUILD_SPEC.md, L4).

For each generated rival it finds the histories on which the target and the rival differ, or says that they agree
everywhere on the declared domain, and it computes σ: the minimum number of histories (probes) that separate every
separable rival (rulings, 2026-12-05, "Differ is decided by the solver on a grounded history" and "The declared
domain, per sort").

Frozen interface (L4):
    expression_domains(brief, declared, premises, extra, assignment, ceiling) -> (Unit, dict[str, Domain]): the planner's own domains at
        an assignment of a callable's inputs, for a caller that asks the solver itself (2C unit 5a).
    Probe(unit, assignment, kind, events): frozen dataclass. events (the lead's decision, no default): for a history
        probe the event names in call order of the sequence the probe runs, the target's, or a rival's where its calls
        differ (a reorder_effect rival is recorded on the sequence where its direction failed: the rival's for
        "target entails rival" failing, the target's for "rival entails target" failing, so its probes and
        directions are per sequence and covers never mix sequences); () for an expression probe. kind is "expression", "history" or "state" (the lead's decision; "state" Phase 2M, unit 9): every
        consumer branches on kind, never on unit[0] == "history". unit is the callable path of an expression unit, or
        ("history", obligation_id) of a history unit, which is only a key. assignment is (role, value) pairs in role order.
    Prediction(allowed, expects, kind): what one reading predicts at a probe. allowed: the return values an expression
        unit's reading allows (evaluate.UNLISTED stands for a value nothing names); expects: the grounded
        expectations of a history unit's reading, its raise expectations included. kind (the lead's decision, for
        the questions to render each differently): "allows" (some return value is allowed; also a history's),
        "allows_nothing" (the reading allows no outcome at this input), "no_return" (the unit declares no return role).
    Separation(rival_id, code, direction, probes, target, rival, witnesses, detail): code is one of
        codes.codes_of("separator_planner"). direction is "call_question" for an input condition's rival (below), else "fence" when the rival allows what the target forbids
        (the target's test kills its realizations there) or "narrowing" when it only forbids what the target allows
        (no test kills it); None unless separating. probes are the separating probes found, target and rival the
        predictions at each, in the same order. witnesses: per probe, the solver's assignment (the negative witness of the
        failing direction, result roles included) where the readings disagree; () when the solver gave none, as when the
        raise sets differ. detail names why, for no_probe and bounded.
        directions (the lead's decision): per separating probe, "fence" or "narrowing". The overall direction is "fence"
        if any probe fences. It is "narrowing" only if every probe of the declared domain was decided (none cut by
        the ceiling, none bounded by the solver, none void) and none fences; where a narrowing was found but some
        probe was undecided the code is bounded (detail: "narrowing on the probes decided; a fence may lie beyond"),
        with the probes, predictions, witnesses and directions found kept, because a bounded item is never settled.
    Separation.void: "unsupported_query" when every probe was void and every void was the solver's unsupported_query, else ""
        (additive; the lead's decision, 2026-12-05). Plan.unsupported: the obligation ids all of whose rivals are so.
    Plan(separations, cover, sigma, exact, empty_target, uncovered, unsupported, excluded_inputs, ruled_out, ruled_out_undecided): one Separation per generated rival, a minimum cover of the separable
        rivals, its size, and whether σ is exact (False when a search or an enumeration was cut, or a rival is
        bounded: sigma is then an upper bound). empty_target (the lead's decision): each probe at which the target's own
        set allows no outcome, with the solver's deciding obligation ids; the controller consumes it as a solver
        inconsistent, which routes to ask. sigma is exactly (the lead's decision) the minimum cover of the separated
        rivals, or, when the search is cut, the greedy cover as an upper bound on that minimum. A bounded rival is not
        covered and may need more histories: uncovered holds the bounded rivals' ids. excluded_inputs (the lead's
        decision): the probes outside the declared domain because a precondition is False there (see Preconditions).
    plan(obligations, generated, brief, ceiling) -> Plan. Only generated entries with code "generated" are planned.

Units. An expression unit is a callable path. Its target set is every Obligation with status known or interpolated
whose scope unit path is that path, and a rival's set is the target set with the target obligation replaced by the
rival. A history unit is one HistoryObligation, and a rival's reading is the rival. Probes of one unit never cover
another unit's rivals, so σ is the sum of the units' minimum covers.

A claim is what an obligation constrains, as a term: required, or(not(applicability), body); forbidden,
or(not(applicability), not(body)); permitted and open, Lit(True). A direction is "holds" when the solver entails
the other reading's claim from this reading's set, at the probe, or the set is inconsistent there (it allows no
outcome, and every claim follows from it: vacuous; the lead's decision); "fails" when it refutes it or leaves it
undetermined with a negative witness, an assignment where the claim is False (the lead's decision: a claim that is
Undefined where it could not be evaluated is not a difference, so undetermined with no negative witness is "void");
"void" when the query is out of scope or unsupported; and
"bounded" when the solver's ceiling stopped it. A probe where either direction fails separates the rival, a failing
direction having a counterexample whatever the other could not establish; otherwise one where either is void is not used for it, one where either is bounded is
bounded, and otherwise both hold.

A history is decided as one Obligation: its body is the and of its assert terms and, for each return expectation, an
eq of the call's result role with the expected value. Raise expectations are compared outside the solver: when the
two raise sets (event, class) differ, both directions fail. A history call with no raise expectation is expected to
return (the lead's decision), so a differing raise set is a fence both ways: the rival allows a return where the
target requires the raise, or the reverse. When the rival has other calls than the target
(reorder_effect), each is compared on each call sequence, and on a sequence an obligation does not describe it
constrains nothing; a direction fails if it fails on either.

The declared domain, per sort: the values the target set and every rival of its unit name (literals, with the
elements of any container, and a history's witness grounding), deduplicated by values.same, in first-occurrence
order, then as many fresh values nothing names as there are roles of that sort (int: 0, 1, ... ; float: those as
floats; str: "s0", "s1", ...; and, the lead's decision, list: [], [f0], [f0, f1], ...; tuple, set and frozenset the
same; dict: {}, {f0: f0}, ... with f the fresh ints). bool is exactly (False, True) and none exactly (None,), closed,
with no fresh values. A nominal class sort, or no declared sort, has named values only, because nothing can
construct one. A probe is one assignment of every input role (an expression unit's parameters, a history's
params; the witness grounding is a history's first probe) from the product of the domains. Beyond ceiling probes
only the first ceiling are enumerated, and a rival they do not separate is bounded.
The input roles are closed singleton domains at a probe. The return role of an expression unit and the result roles
of a history are open domains of the named values of their sort, the values the target set and the rival set compute
at the probe (each subterm that reads only input roles, evaluated at the probe's assignment, when defined), the
probe's own values, and fresh values (as many as there are roles of that sort, inputs and results together). A probe
is what a test can choose, so only the inputs are probe coordinates; the solver enumerates the result values. The
computed values are the lead's decision under the 2026-12-05 domain ruling: a computed value is a value the
obligation names at that grounding.

Predictions. An expression unit's allowed values are those of the return role's domain that decide does not refute
(or find inconsistent), and UNLISTED when a value no domain member names is not excluded. A history's are its
expectations with the params replaced by the probe's values (terms.substitute).

An obligation with the sign open constrains nothing to the solver, so both readings of a rival of one would agree
trivially. When the target obligation is open, the target and the rival are each taken as required for that rival's
comparison only (dataclasses.replace), so reading A is compared with reading B: a question at an open site shows each
reading's predicted outcome, which needs each reading taken as holding. This is the lead's decision. Every other open
obligation of the set still constrains nothing.

agreeing (the lead's decision) only when every probe was decided "holds" both ways: no probe void, none bounded,
none cut. A probe where the target's set allows no outcome is recorded in Plan.empty_target; the rival's agreement
there is vacuous, so a rival whose only agreement is at such probes is no_probe, "the target allows no outcome at any
probe". (A rival's own set allowing no outcome stays "holds": the approved n > 100 vs n > 200 narrowing.) If none separates and some probe was void, it is no_probe, the count in the detail.

An input condition's rivals (the lead's decision, Rohan 2026-12-05, "Agreed"). A target that is a precondition (it
names only input roles; an open one is read as required) narrows the declared inputs and is not an obligation on the
code, so it generates no test and its own falsity is never an empty_target. Its rivals differ only in whether the
function is ever called at some input: at each probe the two claims are evaluated on the inputs, and one where exactly
one is True separates them, with the direction "call_question" (neither fence nor narrowing; each probe's direction is
"call_question"). The predictions have kind "allows" where the reading allows the call and "allows_nothing" where
it is never called. A call_question rival is not covered by a probe of sigma, since it is never a test. Rivals that
agree at every probe are agreeing; a claim that is not Boolean is void, cause unsupported_query.

Preconditions (the lead's decision). An obligation whose claim mentions roles and no return role and no history result
role (only inputs) constrains the inputs: it is a precondition. A probe where a confirmed precondition's claim is
False lies outside the declared domain, and is skipped for every rival (neither void nor empty_target); it is listed
in Plan.excluded_inputs. empty_target is reported only at probes where every precondition holds, so a conflict among
obligations that mention the result is found, and "low is never greater than high" removes the low > high probes.
The obligation being varied is not among the preconditions applied to its own rivals (the lead's decision): they
are compared where they differ, as n > 50 against n > 100 at n = 60; the other confirmed preconditions still exclude
probes. A history unit is its one obligation, so it has no other precondition.

Ruled out (the lead's decision, Rohan 2026-12-05, "Agreed, yes"). An obligation whose applicability can hold only on
inputs a confirmed precondition rules out ("clamp raises ValueError when low is greater than high" with "low is never
greater than high") is a conflict between the two, never dropped silently: Plan.ruled_out lists (obligation id,
precondition id). It is decided over the declared domain: the applicability and the preconditions are jointly
unsatisfiable at every probe while the applicability alone is satisfiable at some. An applicability that overlaps the
allowed inputs even partly is planned on the allowed part, no conflict. A precondition alone is named when it rules the
applicability out by itself, else every precondition of the set is. Not decided when the probes were cut by the ceiling: the obligations with an applicability, in a unit that has a
precondition, are then listed in Plan.ruled_out_undecided (absence is never rendered as emptiness), and next_move names
each a residual.

σ. The minimum number of probes covering every separable rival of a unit (the lead's decision: a fence rival is
covered only by a probe where it fences, which is a killing test; a narrowing rival by any probe that separates it): probe subsets by increasing size, at most
ceiling subsets examined in all; if the search is cut, greedy (the probe covering the most uncovered rivals, ties by
enumeration order) and exact is False.

The outcomes at each probe (Phase 2S, unit 2; docs/BUILD_SPEC.md, Unit 2). ProbeOutcome(probe, domain, allowed, signs, deciding,
undecided) is, at one probe, the outcomes there (an expression unit's return role over the planner's domain; a history
unit's joint outcomes of its result roles, each a tuple of (role key, value) pairs in sorted key order), those the unit's
confirmed obligations do not refute, each premise's computed sign (obligations.sign_at, sign_over), the deciding ids when
none is allowed (a state unit, Phase 2M, state_outcome.py: the ids that settled the outcome, with rests_on the frame defaults among them and suspended the defaults
suspended to decide it, both () for every other unit), and the first solver code among bounded, unsupported_query, out_of_scope (or the text of a premise naming two outcome roles, below). outcomes_at(obligations, generated,
brief, ceiling) -> tuple[ProbeOutcome, ...]. result_role(brief, path) is a callable's return role as (name, sort), or None.
A probe the confirmed preconditions exclude (outside the declared inputs) is kept, with excluded the ids of the false
preconditions and its outcomes those with them lifted (the lead's decision, 2026-12-05): the partition draws a region there
only where a pending rival differs. An expression probe where no premise names the return role has an empty domain and no outcome to class: it is kept, with
domain, allowed and signs (), and partition classes it dof_zero ("no premise speaks of the result here"; the lead's decision,
2026-12-05: absence would read as nothing). A premise that names more than one outcome role at a probe makes the probe's
undecided the text "premise <id> names more than one outcome role: <roles>" (the lead's decision): never a fault, and the
partition classes it bounded with that text as its detail.

Standard library only.
"""

import ast
import dataclasses
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, Any, Iterable, NamedTuple, Union
from itertools import combinations, count, islice, product
from math import prod

from uroboros import codes, histories, obligations, operators, solver, terms, values
from uroboros.brief import Brief, Callable, roles_for
from uroboros.evaluate import UNLISTED, Undefined, evaluate, ordered
from uroboros.obligations import HistoryObligation, Obligation
from uroboros.operators import Generated
from uroboros.scope import Unit
from uroboros.solver import Domain
from uroboros.terms import AtEvent, Apply, Comp, Lit, Op, Quant, Role, Term

SOURCE = "separator_planner"
_ADMITTED = ("known", "interpolated")
_VERDICT = {
    "entailed": "holds",
    "refuted": "fails",
    "undetermined": "fails",
    "inconsistent": "holds",
    "out_of_scope": "void",
    "unsupported_query": "void",
    "bounded": "bounded",
}


@dataclass(frozen=True)
class Probe:
    unit: tuple[str, ...]
    assignment: tuple[tuple[str, object], ...]
    kind: str
    events: tuple[str, ...]


@dataclass(frozen=True)
class Prediction:
    allowed: tuple[object, ...]
    expects: tuple[histories.Expect, ...]
    kind: str


@dataclass(frozen=True)
class Separation:
    rival_id: str
    code: str
    direction: str | None
    probes: tuple[Probe, ...]
    target: tuple[Prediction, ...]
    rival: tuple[Prediction, ...]
    witnesses: tuple[tuple[tuple[str, object], ...], ...]
    detail: str
    directions: tuple[str, ...] = ()
    void: str = ""  # "unsupported_query" when every probe was void and every void was the solver's unsupported_query


@dataclass(frozen=True)
class Plan:
    separations: tuple[Separation, ...]
    cover: tuple[Probe, ...]
    sigma: int
    exact: bool
    empty_target: tuple[tuple[Probe, tuple[str, ...]], ...] = ()
    uncovered: tuple[str, ...] = ()
    unsupported: tuple[str, ...] = ()  # obligation ids whose rivals were all void for unsupported_query at every probe
    excluded_inputs: tuple[Probe, ...] = ()
    ruled_out: tuple[tuple[str, str], ...] = ()
    ruled_out_undecided: tuple[str, ...] = ()


@dataclass(frozen=True)
class ProbeOutcome:
    """The outcomes at one probe of a unit (Phase 2S, unit 2): the domain of outcomes there, those the unit's confirmed
    obligations do not refute, each premise's computed sign, and why the probe was not decided when it was not."""

    probe: Probe
    domain: tuple[object, ...]
    allowed: tuple[object, ...]
    signs: tuple[tuple[str, str], ...]
    deciding: tuple[str, ...]
    undecided: str
    excluded: tuple[str, ...] = ()  # the ids of the preconditions false at the probe: outside the declared inputs; the outcomes are those with them lifted
    rests_on: tuple[str, ...] = ()  # the frame defaults among the deciding premises (Phase 2M, unit 7; the floor is what rests on none)
    suspended: tuple[str, ...] = ()  # the frame defaults suspended to decide this probe (Phase 2M, unit 7)


# A probe's identity.

def value_key(value: object) -> str:
    """One canonical text for a value, exact-typed like values.same: a scalar is its repr (so 1, True and 1.0 differ);
    a container is its type name and its elements' keys, a set or a dict in a sorted order, so that equal sets built in
    another order have one key."""
    if isinstance(value, (list, tuple)):
        return f"{type(value).__name__}[{', '.join(value_key(item) for item in value)}]"
    if isinstance(value, (set, frozenset)):
        return f"{type(value).__name__}{{{', '.join(sorted(value_key(item) for item in value))}}}"
    if isinstance(value, dict):
        return "dict{" + ", ".join(sorted(f"{value_key(k)}: {value_key(v)}" for k, v in value.items())) + "}"
    return repr(value)


def probe_key(probe: "Probe") -> tuple:
    """A probe's one canonical hashable identity (the lead's decision): its kind, unit, events and assignment with each
    value as its value_key. A Probe whose assignment holds a list, dict or set is itself unhashable, so every set or dict
    of probes is a set or dict of probe keys. observer.test_id derives its probe identity from this."""
    return (probe.kind, probe.unit, tuple((name, value_key(value)) for name, value in probe.assignment), probe.events)


# Terms and values.

def _keys(term: Term) -> frozenset[str]:
    """The solver's domain keys a term reads: a role's name, an AtEvent's "role@event", and a quantifier's domain."""
    if isinstance(term, Role):
        return frozenset({term.name})
    if isinstance(term, AtEvent):
        return frozenset({f"{term.role}@{term.event}"})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(_keys(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return _keys(term.body) | {term.domain}
    if isinstance(term, Comp):
        return _keys(term.source) | _keys(term.body)
    return frozenset()


def _keys_of(term_list: list[Term]) -> frozenset[str]:
    return frozenset().union(*(_keys(term) for term in term_list)) if term_list else frozenset()


def _obligation_terms(ob: Obligation | HistoryObligation) -> list[Term]:
    """Every term the obligation holds: an Obligation's body and applicability; a history's argument and expectation terms."""
    if isinstance(ob, HistoryObligation):
        found: list[Term] = []
        for call in ob.history.calls:
            found.extend(call.args)
            found.extend(value for _name, value in call.kwargs)
        found.extend(expect.term for expect in ob.history.expects if expect.term is not None)
        return found
    return [ob.body, ob.applicability]


def _flatten(value: object, out: list) -> None:
    """The value and, recursively, the elements of a container and the keys and values of a dict. A value outside
    values.SORTS is not a value here."""
    try:
        values.sort_of(value)
    except ValueError:
        return
    out.append(value)
    if isinstance(value, (list, tuple, set, frozenset)):
        for element in ordered(value):
            _flatten(element, out)
    elif isinstance(value, dict):
        for key, item in value.items():
            _flatten(key, out)
            _flatten(item, out)


def _has(value: object, pool: list) -> bool:
    return any(values.same(value, other) for other in pool)


def _deduplicated(pool: list) -> list:
    """The pool's values in first-occurrence order, one for each value (values.same): value_key is one canonical text for a value,
    exact-typed like values.same, so a seen set of keys decides what the pairwise comparison decided (the lead's decision,
    2026-12-06: the same results, in linear time)."""
    seen: set[str] = set()
    out: list = []
    for value in pool:
        key = value_key(value)
        if key not in seen:
            seen.add(key)
            out.append(value)
    return out


def _literals(term_list: list[Term]) -> list:
    """The literal values of the terms, containers taken apart, in first-occurrence order."""
    found: list = []
    for term in term_list:
        for _path, sub in operators.term_sites(term):
            if isinstance(sub, Lit):
                _flatten(sub.value, found)
    return found


def _held_raises(value: object, out: list) -> None:
    """The Raised the value is, or holds as an element of a container or a key or value of a dict."""
    if values.is_raised(value):
        out.append(value)
    elif isinstance(value, (list, tuple, set, frozenset)):
        for element in ordered(value):
            _held_raises(element, out)
    elif isinstance(value, dict):
        for key, item in value.items():
            _held_raises(key, out)
            _held_raises(item, out)


def _raised(term_list: list[Term]) -> list:
    """Every Raised a literal of the terms is, or holds in a container, in first-occurrence order, one for each exception
    (values.same). Apart from _literals, which keeps to the sorts, so _of_sort never meets a Raised (S17)."""
    found: list = []
    for term in term_list:
        for _path, sub in operators.term_sites(term):
            if isinstance(sub, Lit):
                _held_raises(sub.value, found)
    return _deduplicated(found)


def _computed(term_list: list[Term], env: dict[str, object]) -> list:
    """The values the terms compute at the probe: each non-literal subterm that reads only the roles of env, and no
    free variable, evaluated there when defined. Each term's values are remembered by the term and the probe (the lead's decision,
    2026-12-06: the same terms are computed at the same probes by every rival), and are the same lists as computing them again."""
    found: list = []
    key_of_env = tuple((name, value_key(value)) for name, value in env.items())
    for term in term_list:
        found.extend(_computed_by(term, env, key_of_env))
    return found


_COMPUTED: dict[tuple, tuple[Term, tuple]] = {}
_COMPUTED_LIMIT = 200_000


def _computed_by(term: Term, env: dict[str, object], key_of_env: tuple) -> tuple:
    """The term's values at the probe, remembered by the term's identity (the same object is asked again by every rival; terms that
    are equal as dataclasses may differ in a literal's type, Lit(1) and Lit(True), so equality is not the key) and the probe's
    exact-typed key. The remembered entry holds the term, so its id is not reused while it is remembered."""
    key = (id(term), key_of_env)
    found = _COMPUTED.get(key)
    if found is None or found[0] is not term:
        found = (term, tuple(_computed_fresh(term, env)))
        if len(_COMPUTED) >= _COMPUTED_LIMIT:
            _COMPUTED.clear()
        _COMPUTED[key] = found
    return found[1]


def _computed_fresh(term: Term, env: dict[str, object]) -> list:
    found: list = []
    for _path, sub in operators.term_sites(term):
        if isinstance(sub, Lit) or not _keys(sub) <= env.keys() or terms.free_vars(sub):
            continue
        try:
            value = evaluate(sub, env)
        except ValueError:
            continue
        if not isinstance(value, Undefined):
            _flatten(value, found)
    return found


def _of_sort(sort: str, pool: list) -> list:
    return [value for value in _deduplicated(pool) if values.sort_of(value) == sort]


def _fresh(sort: str, named: list, wanted: int) -> list:
    """As many fresh values of the sort as wanted, none of them named: ints from 0, floats the same, strs s0, s1."""
    makers = {"int": lambda n: n, "float": float, "str": lambda n: f"s{n}"}
    if sort not in makers:
        return []
    out: list = []
    for number in count():
        if len(out) == wanted:
            return out
        candidate = makers[sort](number)
        if not _has(candidate, named):
            out.append(candidate)
    return out


_SEQUENCES = {"list": list, "tuple": tuple, "set": set, "frozenset": frozenset}
_CONTAINERS = frozenset(_SEQUENCES) | {"dict"}
_EXHAUSTIVE = {"bool": (False, True), "none": (None,)}


def element_sorts(annotation: str) -> tuple[str, str]:
    """The element sort of a declared container annotation (list[str] gives str), and for a dict its value sort; "int"
    when the annotation gives none, or names a sort that has no fresh values."""
    try:
        node = ast.parse(annotation, mode="eval").body if annotation else None
    except SyntaxError:
        node = None
    if not isinstance(node, ast.Subscript):
        return "int", "int"
    inner = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
    names = [item.id if isinstance(item, ast.Name) else "int" for item in inner]
    first = names[0] if names else "int"
    second = names[1] if len(names) > 1 and names[1] != "..." else first
    return tuple(sort if sort in ("int", "float", "str", "bool") else "int" for sort in (first, second))  # type: ignore[return-value]


def _fresh_elements(sort: str, pool: list) -> list:
    """Two fresh element values of the sort: ints 0, 1; floats; strs s0, s1; a bool is False, True."""
    if sort == "bool":
        return [False, True]
    return _fresh(sort, _of_sort(sort, pool), 2)


def _fresh_containers(sort: str, named: list, pool: list, annotation: str) -> list:
    """The four shapes of fresh containers, none of them named (the lead's decision): [], [f0], [f0, f1], [f0, f0]. A set
    or frozenset has no repeat, so three: the same without [f0, f0]; a dict has {}, {f0: f0}, {f0: f0, f1: f1}. The
    elements are fresh values of the declared element sort (list[str] gives "s0", "s1"; the dict's keys and values each
    of theirs), else ints."""
    key_sort, value_sort = element_sorts(annotation)
    keys, items = _fresh_elements(key_sort, pool), _fresh_elements(value_sort, pool)
    if sort == "dict":
        shapes = [{}, {keys[0]: items[0]}, {keys[0]: items[0], keys[1]: items[1]}]
    else:
        make = _SEQUENCES[sort]
        shapes = [make(), make(keys[:1]), make(keys[:2])] + ([make([keys[0], keys[0]])] if sort in ("list", "tuple") else [])
    out: list = []
    for candidate in shapes:
        if not _has(candidate, named) and not _has(candidate, out):
            out.append(candidate)
    return out


def _domain_values(sort: str, pool: list, fresh_wanted: int, annotation: str = "") -> tuple:
    """The named values of the sort, then the fresh ones. bool is exactly (False, True) and none (None,). A container
    sort has its four fresh shapes whatever fresh_wanted is. A sort nothing can construct (a nominal class, or none
    declared) has its named values only."""
    if sort in _EXHAUSTIVE:
        return _EXHAUSTIVE[sort]
    named = _of_sort(sort, pool)
    if sort in _CONTAINERS:
        return tuple(named + _fresh_containers(sort, named, pool, annotation))
    return tuple(named + _fresh(sort, named, fresh_wanted))


def _domain_of(sort: str, pool: list, fresh_wanted: int, closed_only: bool = False) -> Domain:
    return Domain(_domain_values(sort, pool, fresh_wanted), closed=(sort in _EXHAUSTIVE) or closed_only)


# Claims, and the solver's answer.

def claim(ob: Obligation) -> Term:
    """What the obligation constrains, as a term: obligations.claim, which it now is (Phase 2S, unit 1)."""
    return obligations.claim(ob)


Witness = tuple[tuple[str, object], ...]


class Answer(NamedTuple):
    """One direction at one probe: the verdict, the solver's witness where the claim is false, and the deciding
    obligation ids when the premise set allows no outcome there (None otherwise)."""

    verdict: str
    witness: Witness
    empty: tuple[str, ...] | None = None
    events: tuple[str, ...] | None = None
    cause: str = ""  # why a "void" verdict is void: the solver's code (out_of_scope, unsupported_query) or "undefined"


def _holds(premises: tuple[Obligation, ...], restored: dict[str, object], claim: Term, context: Unit, domains: dict[str, Domain],
           ceiling: int) -> Answer:
    """The direction's verdict and, where the solver found an assignment on which the claim is false, that one (with the input roles
    of the premises left out as vacuous at the probe, `restored`)."""
    decision = solver.decide(claim, premises, context, domains, ceiling)
    assert codes.is_code("solver", decision.code), decision.code
    found = (decision.witness or {}).get("negative")
    if found is not None and restored:
        found = {**restored, **found}
    witness: Witness = () if found is None else tuple(sorted(found.items()))
    empty = decision.deciding if decision.code == "inconsistent" else None
    verdict = _VERDICT[decision.code]
    if verdict == "fails" and found is None:
        verdict = "void"  # undetermined by Undefined alone: could not evaluate, which is not a difference
    cause = (decision.code if decision.code in ("out_of_scope", "unsupported_query") else "undefined") if verdict == "void" else ""
    return Answer(verdict, witness, empty, None, cause)


def _combined(answers: list[Answer]) -> Answer:
    """One direction over several comparisons: fails if any fails (with its witness), else void, else bounded, else holds."""
    empty = next((answer.empty for answer in answers if answer.empty is not None), None)
    for verdict in ("fails", "void", "bounded"):
        for answer in answers:
            if answer[0] == verdict:
                return answer._replace(empty=empty)
    return Answer("holds", (), empty)


def _as_required(ob: Any) -> Any:
    """The obligation with the sign open replaced by required (dataclasses.replace)."""
    return replace(ob, sign="required")


def _events_of(calls: tuple[histories.Call, ...]) -> tuple[str, ...]:
    return tuple(call.event for call in calls)


def _swapped(target_set: tuple[Obligation, ...], target_id: str, rival: Obligation) -> tuple[Obligation, ...]:
    return tuple(rival if ob.id == target_id else ob for ob in target_set)


def _closed_singletons(assignment: dict[str, object]) -> dict[str, Domain]:
    return {name: Domain((value,), closed=True) for name, value in assignment.items()}


def _pinned(applicability: Term) -> tuple[tuple[str, object], ...] | None:
    """The inputs a point example's applicability pins: `role == literal`, alone or joined by `and`; None for any other term."""
    conjuncts = applicability.args if isinstance(applicability, Op) and applicability.name == "and" else (applicability,)
    pinned = []
    for conjunct in conjuncts:
        if not (isinstance(conjunct, Op) and conjunct.name == "eq" and len(conjunct.args) == 2
                and isinstance(conjunct.args[0], Role) and isinstance(conjunct.args[1], Lit)):
            return None
        pinned.append((conjunct.args[0].name, conjunct.args[1].value))
    return tuple(pinned)


def _vacuous(ob: Obligation, assignment: dict[str, object]) -> bool:
    """A required or forbidden obligation whose applicability is a conjunction of input equalities (a point example's) and is false at
    the probe's inputs: it holds there whatever the result is."""
    if ob.sign not in ("required", "forbidden") or ob.applicability == Lit(True):
        return False
    pinned = _pinned(ob.applicability)
    return pinned is not None and any(name in assignment and not values.same(assignment[name], value) for name, value in pinned)


def _component(start: frozenset[str], premises: tuple[Obligation, ...]) -> frozenset[str]:
    """The roles joined to the start by the premises, a premise joining the roles its applicability and body name (the solver's
    component of the query: its witness assigns exactly these)."""
    joined = start
    pending = [_keys_of(_obligation_terms(ob)) for ob in premises]
    while True:
        meeting = [keys for keys in pending if keys & joined and not keys <= joined]
        if not meeting:
            return joined
        joined = joined.union(*meeting)


def _live(premises: tuple[Obligation, ...], assignment: dict[str, object],
          claim: Term) -> tuple[tuple[Obligation, ...], dict[str, object]]:
    """The premises without those a probe makes vacuous (the lead's decision, 2026-12-06), and the input roles only the dropped ones
    joined to the claim, with their values at the probe. The domains are drawn from the whole set, as before. The solver's witness
    assigns every role of the claim's component, so the premises are dropped only when the component, apart from the inputs, is the
    same without them (the value the solver picks for a role depends on the roles it enumerates); else every premise is kept."""
    vacuous = [ob for ob in premises if _vacuous(ob, assignment)]
    if not vacuous:
        return premises, {}
    live = tuple(ob for ob in premises if ob not in vacuous)
    start = _keys(claim)
    whole, kept = _component(start, premises), _component(start, live)
    if whole - assignment.keys() != kept - assignment.keys():
        return premises, {}
    return live, {name: assignment[name] for name in whole - kept if name in assignment}


def _pool_at(named: list, env: dict[str, object], term_list: list[Term]) -> list:
    """What names a value at a probe: the unit's named values, what the terms compute from the probe, the probe."""
    pool = list(named) + _computed(term_list, env)
    for value in env.values():
        _flatten(value, pool)
    return pool


# The units.

def result_role(brief: Brief, path: tuple[str, ...]) -> tuple[str, str] | None:
    """The first role of the callable's roles that is not a declared parameter's name, as (name, sort): its return role."""
    declared = next((c for c in brief.declarations.callables if c.path == path), None)
    if declared is None:
        return None
    names = {param.name for param in declared.params}
    return next(((name, sort) for name, sort in roles_for(brief.declarations, path).items() if name not in names), None)


class _Expression:
    """An expression unit: a callable, its target set, and the rivals generated for its obligations."""

    def __init__(self, brief: Brief, declared: Callable, target_set: tuple[Obligation, ...],
                 rivals: list[Obligation], ceiling: int):
        self.key = declared.path
        self.kind = "expression"
        self.events: tuple[str, ...] = ()
        self.target_set = target_set
        self.context = Unit("method" if declared.kind == "method" else "function", declared.path)
        self.inputs = [(param.name, param.sort) for param in declared.params]
        self.annotations = {param.name: param.annotation for param in declared.params}
        self.output = result_role(brief, declared.path)
        self.ceiling = ceiling
        everything = [t for ob in self.target_set + tuple(rivals) for t in _obligation_terms(ob)]
        self.named = _deduplicated(_literals(everything))
        self.raised = _raised(everything)
        self.first = None

    def input_domains(self) -> list[tuple[str, tuple]]:
        wanted = {sort: sum(1 for _n, s in self.inputs if s == sort) for _name, sort in self.inputs}
        return [(name, _domain_values(sort, self.named, wanted[sort], self.annotations[name])) for name, sort in self.inputs]

    def _domains(self, assignment: dict[str, object], pair: tuple[tuple[Obligation, ...], ...]) -> dict[str, Domain]:
        term_list = [t for premises in pair for ob in premises for t in _obligation_terms(ob)]
        domains = _closed_singletons(assignment)
        pool = _pool_at(self.named, assignment, term_list)
        for key in sorted(_keys_of(term_list) - domains.keys()):
            if self.output is not None and key.split("@")[0] == self.output[0]:
                sorts = [sort for _name, sort in self.inputs] + [self.output[1]]
                of_sort = _domain_of(self.output[1], pool, sorts.count(self.output[1]))
                domains[key] = Domain(of_sort.values + tuple(self.raised), closed=of_sort.closed)
            else:
                domains[key] = Domain(())
        return domains

    def preconditions(self, varied: str) -> list[Term]:
        """The claims of the target set that mention only input roles, the obligation being varied excepted."""
        names = [name for name, _sort in self.inputs]
        return [claim(ob) for ob in self.target_set if ob.id != varied and obligations.is_precondition(ob, names)]

    def precondition_ids(self) -> list[tuple[str, Term]]:
        """(id, claim) of each input condition of the target set."""
        names = [name for name, _sort in self.inputs]
        return [(ob.id, claim(ob)) for ob in self.target_set if obligations.is_precondition(ob, names)]

    def conditioned(self) -> list[Obligation]:
        """The obligations of the target set that are not input conditions and have an applicability to satisfy."""
        names = [name for name, _sort in self.inputs]
        return [ob for ob in self.target_set
                if not obligations.is_precondition(ob, names) and ob.applicability != Lit(True)]

    def target_of(self, target_id: str) -> Obligation | None:
        return next((ob for ob in self.target_set if ob.id == target_id), None)

    def input_condition(self, target_id: str) -> Obligation | None:
        """The target, taken as required when open, when it is a precondition: a condition on the inputs."""
        original = self.target_of(target_id)
        if original is None:
            return None
        read = _as_required(original) if original.sign == "open" else original
        return read if obligations.is_precondition(read, [name for name, _sort in self.inputs]) else None

    def _readings(self, rival: Obligation, target_id: str
                  ) -> tuple[Obligation, Obligation, tuple[Obligation, ...], tuple[Obligation, ...]]:
        """The target (the obligation the rival varies, by id), the rival, the target's set and the rival's set, with
        an open target and its rival taken as required for this comparison, so that reading A is compared with
        reading B."""
        original = self.target_of(target_id)
        assert original is not None
        target = _as_required(original) if original.sign == "open" else original
        varied = _as_required(rival) if original.sign == "open" else rival
        return target, varied, _swapped(self.target_set, original.id, target), _swapped(
            self.target_set, original.id, varied)

    def directions(self, rival: Obligation, assignment: dict[str, object], target_id: str = ""
                   ) -> tuple[Answer, Answer]:
        target, varied, target_set, rival_set = self._readings(rival, target_id)
        domains = self._domains(assignment, (target_set, (varied,), rival_set))
        forward = _holds(*_live(target_set, assignment, claim(varied)), claim(varied), self.context, domains, self.ceiling)
        backward = _holds(*_live(rival_set, assignment, claim(target)), claim(target), self.context, domains, self.ceiling)
        return forward, backward

    def predictions(self, rival: Obligation, assignment: dict[str, object], target_id: str = ""
                    ) -> tuple[Prediction, Prediction]:
        _target, varied, target_set, rival_set = self._readings(rival, target_id)
        domains = self._domains(assignment, (target_set, (varied,), rival_set))
        return (self._prediction(self._vacuous_dropped(target_set, assignment), domains),
                self._prediction(self._vacuous_dropped(rival_set, assignment), domains))

    @staticmethod
    def _vacuous_dropped(premises: tuple[Obligation, ...], assignment: dict[str, object]) -> tuple[Obligation, ...]:
        """The premises of a prediction without those the probe makes vacuous: only the allowed outcomes are read from them."""
        return tuple(ob for ob in premises if not _vacuous(ob, assignment))

    def _prediction(self, premises: tuple[Obligation, ...], domains: dict[str, Domain]) -> Prediction:
        if self.output is None:
            return Prediction((), (), "no_return")
        allowed = self._allowed(premises, domains)
        return Prediction(allowed, (), "allows" if allowed else "allows_nothing")

    def _allowed(self, premises: tuple[Obligation, ...], domains: dict[str, Domain]) -> tuple[object, ...]:
        return self._decided(premises, domains)[0]

    def _decided(self, premises: tuple[Obligation, ...], domains: dict[str, Domain]
                 ) -> tuple[tuple[object, ...], str, tuple[str, ...]]:
        """The allowed outcomes; the first solver code among bounded, unsupported_query and out_of_scope that any
        decision returned ("" when none); and the deciding ids of the first inconsistent decision (() when none)."""
        if self.output is None:
            return (), "", ()
        name, sort = self.output
        domain = domains.get(name, Domain(()))
        role = Role(name, sort)
        allowed: list[object] = []
        undecided: list[str] = []
        deciding: list[tuple[str, ...]] = []

        def noted(decision: solver.Decision) -> solver.Decision:
            if decision.code in _UNDECIDED and not undecided:
                undecided.append(decision.code)
            if decision.code == "inconsistent" and not deciding:
                deciding.append(decision.deciding)
            return decision

        for value in domain.values:
            decision = noted(solver.decide(Op("eq", (role, Lit(value))), premises, self.context, domains, self.ceiling))
            if decision.code not in ("refuted", "inconsistent"):
                allowed.append(value)
        if not domain.closed:
            unlisted = noted(self._unlisted_decision(premises, domains, role, domain))
            if self._names_unlisted(unlisted, role):
                allowed.append(UNLISTED)
        return tuple(allowed), undecided[0] if undecided else "", deciding[0] if deciding else ()

    def _unlisted_decision(self, premises: tuple[Obligation, ...], domains: dict[str, Domain], role: Role,
                           domain: Domain) -> solver.Decision:
        query = Op("not_in", (role, Lit(tuple(domain.values))))
        return solver.decide(query, premises, self.context, domains, self.ceiling)

    @staticmethod
    def _names_unlisted(decision: solver.Decision, role: Role) -> bool:
        witness = (decision.witness or {}).get("positive")
        return witness is not None and witness.get(role.name) is UNLISTED


class _History:
    """A history unit: one HistoryObligation and the rivals generated for it."""

    def __init__(self, brief: Brief, target: HistoryObligation, rivals: list[HistoryObligation], ceiling: int):
        self.key = ("history", target.id)
        self.kind = "history"
        self.events = _events_of(target.history.calls)
        self.target = target
        self.ceiling = ceiling
        self.sorts = operators.role_table(target, brief)
        self.params = target.params
        self.context = target.scope.unit
        grounding = [value for _name, value in target.grounding]
        literals = _literals([t for ob in [target] + rivals for t in _obligation_terms(ob)])
        grounded: list = []
        for value in grounding:
            _flatten(value, grounded)
        self.named = _deduplicated(literals + grounded)
        self.first = tuple(target.grounding)

    def input_domains(self) -> list[tuple[str, tuple]]:
        wanted = {sort: sum(1 for _n, s in self.params if s == sort) for _name, sort in self.params}
        return [(name, _domain_values(sort, self.named, wanted[sort])) for name, sort in self.params]

    def _domains(self, assignment: dict[str, object], pair: tuple[HistoryObligation, ...]) -> dict[str, Domain]:
        term_list = [t for ob in pair for t in _obligation_terms(ob)]
        read = term_list + [self._as_obligation(ob).body for ob in pair]
        domains = _closed_singletons(assignment)
        pool = _pool_at(self.named, assignment, term_list)
        for key in sorted(_keys_of(read) - domains.keys()):
            sort = self.sorts.get(key.split("@")[0])
            if sort is None:
                domains[key] = Domain(())
                continue
            same_sort = sum(1 for other in self.sorts.values() if other == sort)
            domains[key] = _domain_of(sort, pool, same_sort)
        return domains

    def preconditions(self, varied: str) -> list[Term]:
        """None: a history unit is its one obligation, which is the one varied."""
        return []

    def _as_obligation(self, ob: HistoryObligation, open_as_required: bool = False) -> Obligation:
        """The history as one Obligation: the and of its asserts and, per return expectation, result == value. An
        open sign is taken as required when open_as_required."""
        result_of = {call.event: call.result for call in ob.history.calls}
        parts: list[Term] = []
        for expect in ob.history.expects:
            if expect.kind == "assert" and expect.term is not None:
                parts.append(expect.term)
            elif expect.kind == "return" and expect.term is not None:
                role = result_of.get(expect.event)
                if role is not None:
                    parts.append(Op("eq", (Role(role, self.sorts.get(role, "")), expect.term)))
        body = Lit(True) if not parts else parts[0] if len(parts) == 1 else Op("and", tuple(parts))
        sign = "required" if open_as_required and ob.sign == "open" else ob.sign
        return Obligation(ob.id, sign, body, ob.scope, ob.status, ob.provenance)

    @staticmethod
    def _raises(ob: HistoryObligation) -> frozenset[tuple[str, str | None]]:
        return frozenset((e.event, e.exception) for e in ob.history.expects if e.kind == "raise")

    def directions(self, rival: HistoryObligation, assignment: dict[str, object], target_id: str = ""
                   ) -> tuple[Answer, Answer]:
        if self._raises(self.target) != self._raises(rival):
            return (Answer("fails", (), None, _events_of(rival.history.calls)),
                    Answer("fails", (), None, _events_of(self.target.history.calls)))
        domains = self._domains(assignment, (self.target, rival))
        sequences = [self.target.history.calls]
        if rival.history.calls != self.target.history.calls:
            sequences.append(rival.history.calls)
        opened = self.target.sign == "open"
        target = self._as_obligation(self.target, opened)
        other = self._as_obligation(rival, opened)
        forward: list[Answer] = []
        backward: list[Answer] = []
        for calls in sequences:
            says_target = self.target.history.calls == calls
            says_rival = rival.history.calls == calls
            ran = _events_of(calls)
            forward.append(self._on(target if says_target else None, other if says_rival else None, domains)
                           ._replace(events=ran))
            backward.append(self._on(other if says_rival else None, target if says_target else None, domains)
                            ._replace(events=ran))
        return _combined(forward), _combined(backward)

    def _on(self, premise: Obligation | None, described: Obligation | None, domains: dict[str, Domain]) -> Answer:
        term = Lit(True) if described is None else claim(described)
        premises = () if premise is None else (premise,)
        return _holds(premises, {}, term, self.context, domains, self.ceiling)

    def predictions(self, rival: HistoryObligation, assignment: dict[str, object], target_id: str = ""
                    ) -> tuple[Prediction, Prediction]:
        return (Prediction((), self._grounded(self.target, assignment), "allows"),
                Prediction((), self._grounded(rival, assignment), "allows"))

    @staticmethod
    def _grounded(ob: HistoryObligation, assignment: dict[str, object]) -> tuple[histories.Expect, ...]:
        mapping: dict[str, Term] = {name: Lit(value) for name, value in assignment.items()}
        out = []
        for expect in ob.history.expects:
            if expect.term is None:
                out.append(expect)
                continue
            try:
                out.append(histories.Expect(expect.event, expect.kind, term=terms.substitute(expect.term, mapping)))
            except ValueError:
                out.append(expect)
        return tuple(out)


if TYPE_CHECKING:  # annotation only: state_unit imports this module, so it is imported where a unit is routed
    from uroboros.state_unit import StateUnit

_Unit = Union[_Expression, _History, "StateUnit"]

_UNDECIDED = ("bounded", "unsupported_query", "out_of_scope")


# Probes.

def _enumerate(unit: _Unit, ceiling: int) -> tuple[tuple[Probe, ...], bool, str]:
    """The unit's probes in order (a history's witness grounding first), whether more existed than the ceiling, and
    why there are none when there are none. A state unit has its own probes: the nodes of its class's model and the calls from each."""
    if not isinstance(unit, (_Expression, _History)):
        return unit.probes()
    roles = unit.input_domains()
    empty = [name for name, domain in roles if not domain]
    if empty:
        return (), False, "no probe values exist for the input role " + ", ".join(empty)
    names = [name for name, _domain in roles]
    grid = prod(len(domain) for _name, domain in roles)
    first = None if unit.first is None else tuple(value for _name, value in unit.first)
    rest = (combo for combo in product(*(domain for _name, domain in roles)) if first is None or not _same(combo, first))
    total = grid + (0 if first is None or _within(first, roles) else 1)
    chosen = ([first] if first is not None else []) + list(islice(rest, ceiling - (1 if first is not None else 0)))
    probes = tuple(Probe(unit.key, tuple(zip(names, combo)), unit.kind, unit.events) for combo in chosen)
    return probes, total > ceiling, ""


def _same(left: tuple, right: tuple) -> bool:
    return len(left) == len(right) and all(values.same(a, b) for a, b in zip(left, right))


def _within(combo: tuple, roles: list[tuple[str, tuple]]) -> bool:
    return all(_has(value, list(domain)) for value, (_name, domain) in zip(combo, roles))


# One rival.

def _verdict(forward: Answer, backward: Answer) -> str:
    """separating, void, bounded or agreeing, for one probe. A direction that fails has a counterexample, so it
    separates whatever the other could not establish; otherwise a void direction (out of scope, unsupported, or
    Undefined with no counterexample) means the probe is not used for this rival."""
    pair = (forward[0], backward[0])
    if "fails" in pair:
        return "separating"
    if "void" in pair:
        return "void"
    if "bounded" in pair:
        return "bounded"
    return "agreeing"


_BOUNDED_NARROWING = "narrowing on the probes decided; a fence may lie beyond"


def _state(forward: Answer, backward: Answer) -> str:
    """The probe's verdict; an agreement at a probe where the target allows no outcome is vacuous: "empty"."""
    state = _verdict(forward, backward)
    return "empty" if state == "agreeing" and forward.empty is not None else state


def _failures(probe: Probe, forward: Answer, backward: Answer) -> list[tuple[Probe, str, Witness]]:
    """The separating records of one probe: each failing direction on the sequence it failed on, a direction pair that
    failed on one sequence being one record. fence if the rival-entails-target direction failed, else narrowing."""
    groups: dict[tuple[str, ...], list[tuple[str, Answer]]] = {}
    for name, answer in (("forward", forward), ("backward", backward)):
        if answer.verdict == "fails":
            groups.setdefault(probe.events if answer.events is None else answer.events, []).append((name, answer))
    out = []
    for events, members in groups.items():
        direction = "fence" if any(name == "backward" for name, _a in members) else "narrowing"
        witness = next((answer.witness for _n, answer in members if answer.witness), ())
        out.append((dataclasses.replace(probe, events=events), direction, witness))
    return out


def _registered(registry: list[Probe], probe: Probe) -> int:
    """The index of the probe in the unit's registry, added when new."""
    if probe not in registry:
        registry.append(probe)
    return registry.index(probe)


def _excluded(unit: _Unit, probes: tuple[Probe, ...], varied: str) -> frozenset[int]:
    """The indexes of the probes where a precondition's claim is False: outside the declared domain. The obligation
    being varied is not among the preconditions."""
    claims = unit.preconditions(varied)
    out: set[int] = set()
    for index, probe in enumerate(probes):
        env = dict(probe.assignment)
        for precondition in claims:
            try:
                outside = evaluate(precondition, env) is False
            except ValueError:
                outside = False
            if outside:
                out.add(index)
    return frozenset(out)


def _call_state(target: Any, rival: Any, env: dict[str, object]) -> tuple[str, str]:
    """For two input conditions at one probe: separating when exactly one allows the call, agreeing when both do or
    neither does, void when either could not be evaluated. The second is the cause."""
    here = [evaluate(claim(ob), env) for ob in (target, rival)]
    if any(not isinstance(value, bool) for value in here):
        return "void", "unsupported_query"
    return ("separating" if here[0] != here[1] else "agreeing"), ""


def _call_prediction(target: Any, env: dict[str, object]) -> Prediction:
    """Whether the reading allows the call at the input: "allows", or "allows_nothing" (it is never called there)."""
    return Prediction((), (), "allows" if evaluate(claim(target), env) is True else "allows_nothing")


def _call_separation(unit: _Expression, rival_id: str, rival: Obligation, probes: tuple[Probe, ...], cut: bool,
                     skip: frozenset[int], target_id: str) -> Separation:
    """An input condition and its rival differ only in whether the function is called at some input: separated by a
    question to the person, never by a test, so not covered by a probe of σ."""
    target = unit.input_condition(target_id)
    assert target is not None
    read = _as_required(rival) if unit.target_of(target_id).sign == "open" else rival  # type: ignore[union-attr]
    found: list[Probe] = []
    states: list[str] = []
    causes: list[str] = []
    pairs: list[tuple[Prediction, Prediction]] = []
    for index, probe in enumerate(probes):
        if index in skip:
            continue
        env = dict(probe.assignment)
        state, cause = _call_state(target, read, env)
        states.append(state)
        if state == "void":
            causes.append(cause)
        if state == "separating":
            found.append(probe)
            pairs.append((_call_prediction(target, env), _call_prediction(read, env)))
    if not found:
        return _unseparated(rival_id, states, cut, causes)
    each = tuple("call_question" for _ in found)
    return Separation(rival_id, "separating", "call_question", tuple(found), tuple(p[0] for p in pairs),
                      tuple(p[1] for p in pairs), tuple(() for _ in found),
                      "the readings differ only in whether the function is called at these inputs", each)


def _holds_at(term: Any, env: dict[str, object], wanted: bool) -> bool:
    try:
        return evaluate(term, env) is wanted
    except ValueError:
        return False


def _ruled_out_undecided(unit: _Expression) -> list[str]:
    """The obligations whose being ruled out was not decided, the probe enumeration being cut: those with an
    applicability, in a unit with an input condition."""
    return [ob.id for ob in unit.conditioned()] if unit.precondition_ids() else []


def _ruled_out(unit: _Expression, probes: tuple[Probe, ...]) -> list[tuple[str, str]]:
    """(obligation id, precondition id) for each obligation whose applicability holds at some probe, and at none where
    the preconditions hold: ruled out by them."""
    conditions = unit.precondition_ids()
    out: list[tuple[str, str]] = []
    for ob in unit.conditioned():
        envs = [dict(probe.assignment) for probe in probes]
        live = [env for env in envs if _holds_at(ob.applicability, env, True)]
        if not live or any(all(not _holds_at(c, env, False) for _i, c in conditions) for env in live):
            continue
        singles = [i for i, c in conditions if all(_holds_at(c, env, False) for env in live)]
        out.extend((ob.id, i) for i in (singles[:1] or [i for i, _c in conditions]))
    return out


def _separation(unit: _Unit, rival_id: str, rival: Obligation | HistoryObligation, probes: tuple[Probe, ...],
                registry: list[Probe], cut: bool, empties: dict[int, tuple[str, ...]],
                skip: frozenset[int] = frozenset(), target_id: str = "") -> tuple[Separation, tuple[int, ...]]:
    """The Separation of one rival over the unit's probes (the registry begins with them; a probe on another sequence
    is added to it), and the indexes that cover it. The probes where the target's own set allows no outcome are recorded in
    empties, by index."""
    found: list[int] = []
    each: list[str] = []
    witnesses: list[Witness] = []
    states: list[str] = []
    causes: list[str] = []
    for index, probe in enumerate(probes):
        if index in skip:
            continue
        forward, backward = unit.directions(rival, dict(probe.assignment), target_id)  # type: ignore[arg-type]
        state = _state(forward, backward)
        states.append(state)
        if state == "void":
            causes.extend(a.cause for a in (forward, backward) if a.verdict == "void")
        if forward.empty is not None:
            empties.setdefault(index, forward.empty)
        if state == "separating":
            for record, direction, witness in _failures(probe, forward, backward):
                found.append(_registered(registry, record))
                each.append(direction)
                witnesses.append(witness)
    if found:
        undecided = cut or any(state in ("bounded", "void") for state in states)
        separation = _separating(unit, rival_id, rival, registry, found, tuple(each), tuple(witnesses), target_id)
        if "fence" not in each and undecided:
            return dataclasses.replace(separation, code="bounded", direction=None, detail=_BOUNDED_NARROWING), ()
        return separation, _covering(found, tuple(each))
    return _unseparated(rival_id, states, cut, causes), ()


def _covering(found: list[int], each: tuple[str, ...]) -> tuple[int, ...]:
    """The probe indexes that cover the rival: a fence only where it fences (a killing test), a narrowing anywhere
    it separates."""
    if "fence" not in each:
        return tuple(found)
    return tuple(index for index, direction in zip(found, each) if direction == "fence")


def _separating(unit: _Unit, rival_id: str, rival: Obligation | HistoryObligation, probes: list[Probe],
                found: list[int], each: tuple[str, ...], witnesses: tuple[Witness, ...],
                target_id: str = "") -> Separation:
    fenced = "fence" in each
    chosen = tuple(probes[i] for i in found)
    pairs = [unit.predictions(rival, dict(probe.assignment), target_id) for probe in chosen]  # type: ignore[arg-type]
    detail = "the rival allows what the target forbids" if fenced else "the rival only forbids what the target allows"
    return Separation(rival_id, "separating", "fence" if fenced else "narrowing", chosen,
                      tuple(p[0] for p in pairs), tuple(p[1] for p in pairs), witnesses, detail, each)


def _unseparated(rival_id: str, states: list[str], cut: bool, causes: list[str] | None = None) -> Separation:
    if cut or "bounded" in states:
        why = "the probe enumeration was cut at the ceiling" if cut else "the solver's ceiling stopped a probe"
        if cut and "bounded" in states:
            why += "; the solver's ceiling stopped a probe"
        return Separation(rival_id, "bounded", None, (), (), (), (), why)
    if not states:
        return Separation(rival_id, "no_probe", None, (), (), (), (), "every probe lies outside the declared inputs")
    voids = states.count("void")
    if voids:
        why = f"{voids} of {len(states)} probes were void (the query is out of scope or unsupported) and none separates"
        every = voids == len(states) and bool(causes) and all(cause == "unsupported_query" for cause in causes)
        return Separation(rival_id, "no_probe", None, (), (), (), (), why, (), "unsupported_query" if every else "")
    if "agreeing" in states:
        return Separation(rival_id, "agreeing", None, (), (), (), (), "each entails the other on every probe")
    if "empty" in states:
        return Separation(rival_id, "no_probe", None, (), (), (), (), "the target allows no outcome at any probe")
    return Separation(rival_id, "no_probe", None, (), (), (), (), "no probe was decided")


def _rival_obligation(rival: Any) -> Any:
    return rival.rival


def _unplanned(rival_id: str, reason: str) -> Separation:
    return Separation(rival_id, "no_probe", None, (), (), (), (), reason)


# Units from the generated rivals.

def _target_of(all_obligations: tuple, entry: Generated):
    return next((ob for ob in all_obligations if ob.id == entry.obligation_id), None)


def _rival_obligations(entries: list[Generated]) -> list[Any]:
    return [entry.rival.rival for entry in entries if entry.rival is not None]


def _build(brief: Brief, all_obligations: tuple, entries: list[Generated], ceiling: int) -> _Unit | str:
    """The unit of these entries (they share a unit), or why there is none."""
    target = _target_of(all_obligations, entries[0])
    if isinstance(target, HistoryObligation):
        return _History(brief, target, _rival_obligations(entries), ceiling)
    from uroboros import state_unit  # here, not at the top: state_unit imports this module
    if state_unit.is_state(brief, target):
        unit = state_unit.StateUnit(brief, target.scope.unit.path, all_obligations, _rival_obligations(entries), ceiling)  # type: ignore[union-attr]
        if unit.target_of(target.id) is None:  # type: ignore[union-attr]
            return f"the target {target.id} is not known or interpolated"  # type: ignore[union-attr]
        return unit
    path = target.scope.unit.path  # type: ignore[union-attr]
    declared = next((c for c in brief.declarations.callables if c.path == path), None)
    if declared is None:
        return f"the scope unit {'.'.join(path)} is not a declared callable"
    target_set = tuple(ob for ob in all_obligations
                       if isinstance(ob, Obligation) and ob.status in _ADMITTED and ob.scope.unit.path == path)
    if target not in target_set:
        return f"the target {target.id} is not known or interpolated"  # type: ignore[union-attr]
    return _Expression(brief, declared, target_set, _rival_obligations(entries), ceiling)  # type: ignore[union-attr]


def _unit_key(all_obligations: tuple, entry: Generated, brief: Brief):
    target = _target_of(all_obligations, entry)
    if target is None:
        return None
    if isinstance(target, HistoryObligation):
        return ("history", target.id)
    from uroboros import state_unit  # here, not at the top: state_unit imports this module
    if state_unit.is_state(brief, target):
        return ("state",) + tuple(target.scope.unit.path)
    return ("expression",) + tuple(target.scope.unit.path)


def _groups(all_obligations: tuple, generated: tuple[Generated, ...], brief: Brief) -> dict:
    """The generated rivals by unit, in order of first appearance; None keys the entries with no target."""
    groups: dict = {}
    for entry in generated:
        if entry.code == "generated" and entry.rival is not None:
            groups.setdefault(_unit_key(all_obligations, entry, brief), []).append(entry)
    return groups


# σ.

@dataclass
class Budget:
    left: int


def _exact_cover(covers: dict[int, frozenset[int]], universe: frozenset[int], budget: Budget) -> list[int] | None:
    """The fewest probes covering the universe, subsets by increasing size; None when the budget ran out."""
    distinct: dict[frozenset[int], int] = {}
    for index in sorted(covers):
        distinct.setdefault(covers[index], index)
    candidates = sorted(distinct.values())
    for size in range(1, len(candidates) + 1):
        for subset in combinations(candidates, size):
            if budget.left <= 0:
                return None
            budget.left -= 1
            if frozenset().union(*(covers[i] for i in subset)) >= universe:
                return list(subset)
    return candidates


def _greedy_cover(covers: dict[int, frozenset[int]], universe: frozenset[int]) -> list[int]:
    """The probe covering the most uncovered rivals, ties by enumeration order, until all are covered."""
    uncovered = set(universe)
    chosen: list[int] = []
    while uncovered:
        best = max(sorted(covers), key=lambda i: len(covers[i] & uncovered))
        chosen.append(best)
        uncovered -= covers[best]
    return chosen


def unit_cover(separated: list[tuple[int, ...]], budget: Budget) -> tuple[list[int], bool]:
    """The probe indexes covering every separable rival of a unit (separated: each one's separating probe indexes),
    and whether the cover is the minimum."""
    covers: dict[int, frozenset[int]] = {}
    for rival, indexes in enumerate(separated):
        for index in indexes:
            covers[index] = covers.get(index, frozenset()) | {rival}
    universe = frozenset(range(len(separated)))
    if not universe:
        return [], True
    exact = _exact_cover(covers, universe, budget)
    if exact is not None:
        return sorted(exact), True
    return sorted(_greedy_cover(covers, universe)), False


# The plan.

def plan(obligations: tuple, generated: tuple[Generated, ...], brief: Brief, ceiling: int) -> Plan:
    if ceiling < 1:
        raise ValueError("the ceiling is at least 1")
    results: dict[str, Separation] = {}
    budget = Budget(ceiling)
    cover: list[Probe] = []
    empty: list[tuple[Probe, tuple[str, ...]]] = []
    outside: list[Probe] = []
    ruled: list[tuple[str, str]] = []
    undecided: list[str] = []
    exact = True
    for key, entries in _groups(obligations, generated, brief).items():
        unit = None if key is None else _build(brief, obligations, entries, ceiling)
        if unit is None or isinstance(unit, str):
            reason = unit or "the target obligation is not among the obligations"
            results.update({e.rival.id: _unplanned(e.rival.id, reason) for e in entries})  # type: ignore[union-attr]
            continue
        chosen, unit_exact, unit_bounded, unit_results, unit_empty, unit_outside, unit_ruled, unit_undecided = _plan_unit(unit, entries, budget)
        results.update(unit_results)
        empty.extend(unit_empty)
        outside.extend(unit_outside)
        ruled.extend(unit_ruled)
        undecided.extend(unit_undecided)
        cover.extend(chosen)
        exact = exact and unit_exact and not unit_bounded
    separations = tuple(results[e.rival.id] for e in generated if e.code == "generated" and e.rival is not None)
    uncovered = tuple(s.rival_id for s in separations if s.code == "bounded")
    return Plan(separations, tuple(cover), len(cover), exact, tuple(empty), uncovered, _unsupported(generated, separations),
                tuple(outside), tuple(ruled), tuple(undecided))


def _unsupported(generated: tuple[Generated, ...], separations: tuple[Separation, ...]) -> tuple[str, ...]:
    """The obligations all of whose rivals were void for unsupported_query at every probe."""
    void = {s.rival_id: s.void for s in separations}
    by_obligation: dict[str, list[str]] = {}
    for entry in generated:
        if entry.code == "generated" and entry.rival is not None:
            by_obligation.setdefault(entry.obligation_id, []).append(void.get(entry.rival.id, ""))
    return tuple(oid for oid, causes in by_obligation.items() if causes and all(cause == "unsupported_query" for cause in causes))


def _plan_unit(unit: _Unit, entries: list[Generated], budget: Budget):
    """The unit's cover, whether it is exact, whether any rival of the unit is bounded, and its Separations by id."""
    probes, cut, why = _enumerate(unit, unit.ceiling)
    registry = list(probes)
    skips: dict[str, frozenset[int]] = {}
    results: dict[str, Separation] = {}
    separated: list[tuple[int, ...]] = []
    empties: dict[int, tuple[str, ...]] = {}
    for entry in entries:
        rival = entry.rival
        assert rival is not None
        if not probes:
            results[rival.id] = _unplanned(rival.id, why)
            continue
        if isinstance(unit, _Expression) and unit.target_of(entry.obligation_id) is None:
            results[rival.id] = _unplanned(rival.id, f"the target {entry.obligation_id} is not known or interpolated")
            continue
        if entry.obligation_id not in skips:
            skips[entry.obligation_id] = _excluded(unit, probes, entry.obligation_id)
        skip = skips[entry.obligation_id]
        if isinstance(unit, _Expression) and unit.input_condition(entry.obligation_id) is not None:
            results[rival.id] = _call_separation(unit, rival.id, _rival_obligation(rival), probes, cut,
                                                 skip, entry.obligation_id)
            continue
        separation, indexes = _separation(unit, rival.id, _rival_obligation(rival), probes, registry, cut, empties, skip,
                                          entry.obligation_id)
        results[rival.id] = separation
        if separation.code == "separating":
            separated.append(indexes)
    indexes, exact = unit_cover(separated, budget)
    bounded = cut or any(s.code == "bounded" for s in results.values())
    empty = [(probes[i], empties[i]) for i in sorted(empties)]
    outside = [probes[i] for i in sorted(frozenset().union(*skips.values()))]
    ruled = _ruled_out(unit, probes) if isinstance(unit, _Expression) and probes and not cut else []
    undecided = _ruled_out_undecided(unit) if isinstance(unit, _Expression) and cut else []
    return [registry[i] for i in indexes], exact, bounded, results, empty, outside, ruled, undecided



# The outcomes at each probe (Phase 2S, unit 2; the partition reads them).

def outcomes_at(obligations: tuple, generated: tuple[Generated, ...], brief: Brief, ceiling: int) -> tuple[ProbeOutcome, ...]:
    """The ProbeOutcome of every probe of every unit that has generated rivals, in group order and then probe order."""
    found: list[ProbeOutcome] = []
    for key, entries in _groups(obligations, generated, brief).items():
        if key is None:
            continue
        unit = _build(brief, obligations, entries, ceiling)
        if isinstance(unit, str):
            continue
        probes, _cut, _why = _enumerate(unit, ceiling)
        if isinstance(unit, _Expression):
            found.extend(_expression_outcomes(unit, probes))
        elif isinstance(unit, _History):
            found.extend(_history_outcomes(unit, probes))
        else:
            found.extend(unit.outcomes(probes))
    return tuple(found)


def _expression_outcomes(unit: _Expression, probes: tuple[Probe, ...]) -> list[ProbeOutcome]:
    """An expression unit with a return role: each probe, with the premises' signs there. A probe outside the declared
    inputs is kept with the ids of the preconditions false there (excluded), its outcomes those with them lifted: the
    partition draws a region there only where a pending rival differs. A probe where no premise names the return role has
    an empty domain."""
    if unit.output is None:
        return []
    names = [name for name, _sort in unit.inputs]
    premises = tuple(ob for ob in unit.target_set if ob.sign in ("required", "forbidden")
                     and not obligations.is_precondition(ob, names))
    return [_probe_outcome(unit, probe, premises) for probe in probes]


def _false_preconditions(unit: _Expression, probe: Probe) -> tuple[str, ...]:
    env = dict(probe.assignment)
    found = []
    for oid, claim_term in unit.precondition_ids():
        try:
            outside = evaluate(claim_term, env) is False
        except ValueError:
            outside = False
        if outside:
            found.append(oid)
    return tuple(found)


def _probe_outcome(unit: _Expression, probe: Probe, premises: tuple[Obligation, ...]) -> ProbeOutcome:
    excluded = _false_preconditions(unit, probe)
    target_set = tuple(ob for ob in unit.target_set if ob.id not in excluded)
    domains = unit._domains(dict(probe.assignment), (target_set,))
    domain = unit._decided((), domains)[0]
    if not domain:
        return ProbeOutcome(probe, (), (), (), (), "", excluded)
    allowed, code, deciding = unit._decided(target_set, domains)
    signs, problem = _signs(premises, probe, domain)
    if problem:
        return ProbeOutcome(probe, domain, allowed, (), (), problem, excluded)
    return ProbeOutcome(probe, domain, allowed, signs, deciding if allowed == () else (), code, excluded)


def _signs(premises: tuple[Obligation, ...], probe: Probe, domain: tuple[object, ...]
           ) -> tuple[tuple[tuple[str, str], ...], str]:
    """Each premise's sign at the probe, and "" or the first problem: a premise naming more than one outcome role there."""
    env = dict(probe.assignment)
    signs: list[tuple[str, str]] = []
    for ob in premises:
        unbound = sorted(terms.free_roles(obligations.claim(ob)) - env.keys())
        if len(unbound) > 1:
            return (), f"premise {ob.id} names more than one outcome role: {', '.join(unbound)}"
        signs.append((ob.id, obligations.sign_at(ob, probe, domain)))
    return tuple(signs), ""


def _history_outcomes(unit: _History, probes: tuple[Probe, ...]) -> list[ProbeOutcome]:
    """A history unit: the joint outcomes of the result roles its body reads, each role over the planner's domain for it."""
    claim_term = obligations.claim(unit._as_obligation(unit.target))
    return [_history_outcome(unit, probe, claim_term) for probe in probes]


def _history_outcome(unit: _History, probe: Probe, claim_term: Term) -> ProbeOutcome:
    env = dict(probe.assignment)
    domains = unit._domains(env, (unit.target,))
    roles = sorted(key for key in domains if key not in env)
    if any(not domains[key].values for key in roles):
        return ProbeOutcome(probe, (), (), (), (), "unsupported_query")
    sizes = [len(domains[key].values) + (0 if domains[key].closed else 1) for key in roles]
    if prod(sizes) > unit.ceiling:
        return ProbeOutcome(probe, (), (), (), (), "bounded")
    choices = [domains[key].values + (() if domains[key].closed else (UNLISTED,)) for key in roles]
    outcomes: tuple[dict[str, object], ...] = tuple(dict(zip(roles, combo)) for combo in product(*choices))
    domain = tuple(tuple(sorted(o.items())) for o in outcomes)
    allowed = tuple(d for d, o in zip(domain, outcomes) if evaluate(claim_term, {**env, **o}) is not False)
    signs = ((unit.target.id, obligations.sign_over(claim_term, env, outcomes)),)
    return ProbeOutcome(probe, domain, allowed, signs, (unit.target.id,) if allowed == () else (), "")


def predict(readings: tuple[tuple[Obligation, ...], ...], probe: Probe, brief: Brief, ceiling: int) -> tuple[Prediction, ...]:
    """One Prediction per premise set at the probe, all under ONE domain (Phase 2S, unit 4): the domain is built from the
    first reading and the obligations of the others, so a repair rival is predicted over the same outcomes as the brief as
    written. Used by op_repair, whose rivals are not planned, so the planner's own predictions do not reach them."""
    if probe.kind == "state":
        from uroboros import state_unit  # here, not at the top: state_unit imports this module
        return state_unit.predict_readings(readings, probe, brief, ceiling)
    declared = next((c for c in brief.declarations.callables if c.path == probe.unit), None)
    if declared is None:
        raise ValueError(f"the probe's unit {'.'.join(probe.unit)} is not a declared callable")
    rivals: list[Obligation] = []
    for reading in readings[1:]:
        for ob in reading:
            if ob not in readings[0] and ob not in rivals:
                rivals.append(ob)
    unit = _Expression(brief, declared, readings[0], rivals, ceiling)
    domains = unit._domains(dict(probe.assignment), readings)
    return tuple(unit._prediction(reading, domains) for reading in readings)


def expression_domains(brief: Brief, declared: Callable, premises: tuple[Obligation, ...], extra: tuple[Obligation, ...],
                       assignment: dict[str, object], ceiling: int) -> tuple[Unit, dict[str, Domain]]:
    """The planner's own domains for a callable at an assignment of its inputs (2C unit 5a): the unit's context for the solver
    and a Domain per role the premises and the extra obligations name, the inputs closed to the assignment and the result over
    the values their terms name (a raise among them). For a caller that asks the solver itself."""
    unit = _Expression(brief, declared, premises, list(extra), ceiling)
    return unit.context, unit._domains(dict(assignment), (premises + extra,))
