"""The joint outcome of a call at a state and arguments (docs/BUILD_SPEC.md, Phase 2M, unit 7, design items 5 and 9;
docs/INTENT_LANGUAGE.md, State and effects).

Frozen interface (Phase 2M, unit 7; pure):
    outcome_at(brief, premises, path, assignment, ceiling) -> separators.ProbeOutcome
        path: a method or constructor path of a class with a known abstract value. assignment: (name, value) pairs, the
        parameters and the "r@before" keys (none for a constructor). premises: the known and interpolated obligations of the
        unit with the defaults added by the caller (frame_default.defaults).

The input roles and the r@before keys are closed singleton domains. The outputs are the result role, when the callable has one, and
each r@after key for every role r of the abstract value, each an open domain of the named values of its sort: the values the
premises' terms compute at the assignment, the before value of the role, fresh values (as many as there are outputs of that sort),
and UNLISTED. A joint outcome is a tuple of (key, value) pairs in sorted key order. It is allowed iff the solver does not refute the
conjunction of its coordinates from the premises scoped to the path: each coordinate alone first (a value refuted alone is dropped
from the product), then the product jointly. A product beyond the ceiling is undecided "bounded".

signs, deciding and excluded are an expression unit's, read over the joint outcomes: deciding holds the ids of the premises that
settled a value of a coordinate (entailed or refuted it), or, where no outcome is allowed, the ids of the contradiction.
rests_on is the ids among deciding that are frame defaults. Where the premises are inconsistent at the probe and a frame default is
in the contradiction, frame_default.settle suspends every default of it together, the outcome is decided again without them, and
suspended holds their ids; a contradiction that holds no default is a collision (allowed is empty).

A path with no result role and no known abstract value has no outcome: ValueError.

Dependencies: abstract_value, effect_roles, frame_default, obligations, scope, separators, solver, terms. Standard library only.
"""

from itertools import product
from math import prod
from typing import NamedTuple

from uroboros import frame_default, obligations, scope, solver, values
from uroboros.abstract_value import AbstractValue, StateRole, role_key
from uroboros.brief import Brief
from uroboros.effect_roles import roles_with_state
from uroboros.evaluate import UNLISTED, evaluate
from uroboros.obligations import Obligation
from uroboros.scope import Unit
from uroboros.separators import (Probe, ProbeOutcome, _deduplicated, _domain_values, _literals, _pool_at, _raised, claim, result_role)
from uroboros.solver import Domain
from uroboros.terms import AtEvent, Lit, Op, Role, Term

_UNDECIDED = ("bounded", "unsupported_query", "out_of_scope")
_ANNOTATIONS = {"map": "dict[{0}, {1}]", "set": "set[{0}]", "sequence": "list[{0}]"}


class _Output(NamedTuple):
    key: str
    term: Term
    sort: str
    annotation: str
    result: bool


class _Unit(NamedTuple):
    brief: Brief
    path: tuple[str, ...]
    context: Unit
    value: AbstractValue | None
    params: tuple[str, ...]
    outputs: tuple[_Output, ...]
    premises: tuple[Obligation, ...]
    ceiling: int


class _Decided(NamedTuple):
    domain: tuple[tuple[tuple[str, object], ...], ...]
    allowed: tuple[tuple[tuple[str, object], ...], ...]
    deciding: tuple[str, ...]
    undecided: str


def outcome_at(brief: Brief, premises: tuple, path: tuple[str, ...], assignment: tuple[tuple[str, object], ...],
               ceiling: int) -> ProbeOutcome:
    """The joint outcome of the call at the probe, the defaults it rests on, and those it suspended."""
    unit = _unit(brief, path, premises, ceiling)
    probe = Probe(path, tuple(assignment), "state", ())
    env = dict(assignment)
    excluded = _false_preconditions(unit, env)
    live = tuple(ob for ob in unit.premises if ob.id not in excluded)
    decided = _decide(unit, live, env)
    suspended: tuple[str, ...] = ()
    if not decided.allowed and not decided.undecided:
        settled = frame_default.settle(live, lambda current: _contradiction(unit, current, env), "premises")
        if settled.suspended:
            suspended = tuple(s.default_id for s in settled.suspended)
            live = settled.premises
            decided = _decide(unit, live, env)
    if not decided.domain:
        return ProbeOutcome(probe, (), (), (), (), decided.undecided, excluded, (), suspended)
    signs = _signs(live, env, decided.domain)
    return ProbeOutcome(probe, decided.domain, decided.allowed, signs, decided.deciding, decided.undecided, excluded,
                        _rests_on(live, decided.deciding), suspended)


def domains_at(brief: Brief, premises: tuple, path: tuple[str, ...], assignment: tuple[tuple[str, object], ...],
               ceiling: int) -> tuple[Unit, dict[str, Domain]]:
    """The planner's own domains for a state call at an assignment (as separators.expression_domains for an expression): the unit's
    context for the solver and a Domain per input, per r@before key and per output, the premises' terms naming the values. For a
    caller that asks the solver itself (state_unit's directions)."""
    unit = _unit(brief, path, premises, ceiling)
    return unit.context, _domains(unit, unit.premises, dict(assignment))


# The unit.

def _unit(brief: Brief, path: tuple[str, ...], premises: tuple, ceiling: int) -> _Unit:
    class_path = path[:-1]
    value = next((v for v in brief.abstract if v.unit == class_path and v.status == "known"), None)
    constructor = path[-1:] == ("__init__",)
    result = None if constructor else result_role(brief, path)
    if value is None and result is None:
        raise ValueError(f"{'.'.join(path)} has no result role and no known abstract value: it has no outcome")
    roles = roles_with_state(brief, path)
    params = tuple(name for name in roles if name != (result[0] if result else None)
                   and (value is None or name not in {r.name for r in value.roles}))
    outputs = _outputs(value, result)
    context = Unit("method", path)
    mine = tuple(ob for ob in premises if isinstance(ob, Obligation) and ob.status in ("known", "interpolated")
                 and scope.applies(ob.scope, context))
    return _Unit(brief, path, context, value, params, outputs, mine, ceiling)


def _outputs(value: AbstractValue | None, result: tuple[str, str] | None) -> tuple[_Output, ...]:
    found: list[_Output] = []
    if result is not None:
        found.append(_Output(result[0], Role(result[0], result[1]), result[1], "", True))
    for role in (value.roles if value is not None else ()):
        found.append(_Output(role_key(role.name, "after"), AtEvent(role.name, "after"), role.concrete, _annotation(role), False))
    return tuple(sorted(found, key=lambda out: out.key))


def _annotation(role: StateRole) -> str:
    template = _ANNOTATIONS.get(role.abstract)
    return template.format(*role.element_sorts) if template else ""


def _false_preconditions(unit: _Unit, env: dict[str, object]) -> tuple[str, ...]:
    found = []
    for ob in unit.premises:
        if obligations.is_precondition(ob, unit.params):
            try:
                outside = evaluate(claim(ob), env) is False
            except ValueError:
                outside = False
            if outside:
                found.append(ob.id)
    return tuple(found)


# The domains.

def _domains(unit: _Unit, premises: tuple[Obligation, ...], env: dict[str, object]) -> dict[str, Domain]:
    term_list = [t for ob in premises for t in (ob.body, ob.applicability)]
    named = _deduplicated(_literals(term_list))
    raised = _raised(term_list)
    pool = _pool_at(named, env, term_list)
    domains = {name: Domain((value,), closed=True) for name, value in env.items()}
    for out in unit.outputs:
        wanted = sum(1 for other in unit.outputs if other.sort == out.sort)
        found = _domain_values(out.sort, pool, wanted, out.annotation)
        closed = out.sort in ("bool", "none")
        domains[out.key] = Domain(found + (tuple(raised) if out.result else ()), closed=closed)
    return domains


# The decision.

def _decide(unit: _Unit, premises: tuple[Obligation, ...], env: dict[str, object]) -> _Decided:
    domains = _domains(unit, premises, env)
    if any(not domains[out.key].values for out in unit.outputs):
        return _Decided((), (), (), "unsupported_query")
    sizes = [len(domains[out.key].values) + (0 if domains[out.key].closed else 1) for out in unit.outputs]
    if prod(sizes) > unit.ceiling:
        return _Decided((), (), (), "bounded")
    notes = _Notes()
    survivors = [_survivors(unit, premises, domains, out, notes) for out in unit.outputs]
    domain = _joint_domain(unit, domains)
    allowed = tuple(joint for combo in product(*survivors) for joint in [_joint(unit, premises, domains, combo, notes)]
                    if joint is not None)
    deciding = notes.settled if allowed else (notes.inconsistent or tuple(sorted(notes.settled)))
    return _Decided(domain, allowed, tuple(sorted(set(deciding))), notes.undecided)


class _Notes:
    def __init__(self) -> None:
        self.settled: tuple[str, ...] = ()
        self.inconsistent: tuple[str, ...] = ()
        self.undecided = ""

    def note(self, decision: solver.Decision) -> solver.Decision:
        if decision.code in _UNDECIDED and not self.undecided:
            self.undecided = decision.code
        if decision.code in ("entailed", "refuted"):
            self.settled = tuple(sorted(set(self.settled) | set(decision.deciding)))
        if decision.code == "inconsistent" and not self.inconsistent:
            self.inconsistent = decision.deciding
        return decision


def _atom(out: _Output, value: object) -> Term:
    """eq(term, v). For UNLISTED the literal is UNLISTED itself: eq of it is never True or False where the role takes it (the
    solver's rule for a value nothing names), so the query is undetermined where the premises leave it open and refuted where they
    pin the role to something named."""
    return Op("eq", (out.term, Lit(value)))


def _survivors(unit: _Unit, premises: tuple[Obligation, ...], domains: dict[str, Domain], out: _Output, notes: "_Notes") -> list:
    domain = domains[out.key]
    kept: list = []
    for candidate in domain.values + (() if domain.closed else (UNLISTED,)):
        decision = notes.note(solver.decide(_atom(out, candidate), premises, unit.context, domains, unit.ceiling))
        if decision.code not in ("refuted", "inconsistent"):
            kept.append(candidate)
    return kept


def _joint(unit: _Unit, premises: tuple[Obligation, ...], domains: dict[str, Domain], combo: tuple,
           notes: "_Notes") -> tuple[tuple[str, object], ...] | None:
    atoms = [_atom(out, value) for out, value in zip(unit.outputs, combo)]
    query = atoms[0] if len(atoms) == 1 else Op("and", tuple(atoms))
    decision = notes.note(solver.decide(query, premises, unit.context, domains, unit.ceiling))
    if decision.code in ("refuted", "inconsistent"):
        return None
    return tuple((out.key, value) for out, value in zip(unit.outputs, combo))


def _joint_domain(unit: _Unit, domains: dict[str, Domain]) -> tuple[tuple[tuple[str, object], ...], ...]:
    choices = [domains[out.key].values + (() if domains[out.key].closed else (UNLISTED,)) for out in unit.outputs]
    return tuple(tuple((out.key, value) for out, value in zip(unit.outputs, combo)) for combo in product(*choices))


def _contradiction(unit: _Unit, premises: tuple[Obligation, ...], env: dict[str, object]) -> tuple[str, ...]:
    """The ids of a minimal contradiction of the premises at the probe, () when they are consistent there."""
    domains = _domains(unit, premises, env)
    decision = solver.decide(Lit(True), premises, unit.context, domains, unit.ceiling)
    return decision.deciding if decision.code == "inconsistent" else ()


# The signs and the floor.

def _signs(premises: tuple[Obligation, ...], env: dict[str, object], domain: tuple) -> tuple[tuple[str, str], ...]:
    outcomes = tuple(dict(joint) for joint in domain)
    return tuple((ob.id, obligations.sign_over(claim(ob), env, outcomes)) for ob in premises if ob.sign in ("required", "forbidden"))


def _rests_on(premises: tuple[Obligation, ...], deciding: tuple[str, ...]) -> tuple[str, ...]:
    defaults = {ob.id for ob in premises if obligations.is_default(ob)}
    return tuple(i for i in deciding if i in defaults)
