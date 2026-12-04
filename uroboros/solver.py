"""The solver: decide a query from scoped premises by exact finite enumeration (docs/INTENT_LANGUAGE.md, The solver;
docs/BUILD_SPEC.md, L1). After TrialLedger's assertion_formula and decide (layer2/entail.py).

Frozen interface (L1, unit 8):
    Decision(code, deciding, blockers, witness): frozen dataclass. code is one of codes.codes_of("solver").
        deciding: obligation ids of a minimal deciding set (minimal, not necessarily minimum); () for codes that
        no premise decides (out_of_scope, bounded, unsupported_query). blockers: sorted tuple of strings.
        witness: {"positive": assignment or None, "negative": assignment or None} for entailed, refuted and
        undetermined; None otherwise.
    decide(query, premises, context, domains, ceiling, relations=None) -> Decision.

Premise contribution (required: applicability -> body; forbidden: applicability -> not body). A proposed premise
contributes nothing and records proposed_refused:<id>. Permitted and open premises contribute nothing. A premise
whose scope does not apply in the context is scoped out.

Decisions that go beyond the written rules (see the report for the lead's review):
    - a query that is undefined on a feasible assignment, or not a bool, is unsupported_query;
    - a contributing premise in a component that uses a role with no domain is unsupported_query;
    - an assignment where a premise is undefined is excluded, so a component whose every assignment is excluded
      reads as inconsistent, with its undefined:<id>:<reason> blockers beside it.

Standard library only.
"""

from dataclasses import dataclass
from itertools import product
from math import prod

from uroboros import codes
from uroboros.evaluate import Undefined, evaluate
from uroboros.obligations import Obligation
from uroboros.relations import Relation, expand
from uroboros.scope import Unit, applies
from uroboros.terms import AtEvent, Apply, Op, Quant, Role


@dataclass(frozen=True)
class Decision:
    code: str
    deciding: tuple[str, ...]
    blockers: tuple[str, ...]
    witness: dict | None


@dataclass(frozen=True)
class _Member:
    ob: Obligation
    formula: object
    keys: frozenset[str]


def decide(query, premises: tuple[Obligation, ...], context: Unit, domains: dict[str, tuple], ceiling: int,
           relations: dict[str, Relation] | None = None) -> Decision:
    rels = relations or {}
    query = expand(query, rels)
    query_keys = _keys(query)
    blockers: set[str] = set()
    contributing: list[_Member] = []
    scoped_out_keys: list[frozenset[str]] = []
    for ob in premises:
        if ob.status == "proposed":
            blockers.add(f"proposed_refused:{ob.id}")
            continue
        if ob.sign in ("permitted", "open"):
            continue
        applicability = expand(ob.applicability, rels)
        body = expand(ob.body, rels)
        if not applies(ob.scope, context):
            scoped_out_keys.append(_keys(applicability) | _keys(body))
            continue
        formula = _formula(ob.sign, applicability, body)
        contributing.append(_Member(ob, formula, _keys(formula)))

    if not query_keys <= set(domains):
        return _verdict("unsupported_query", (), blockers)

    if query_keys and not any(m.keys & query_keys for m in contributing) and any(
            k & query_keys for k in scoped_out_keys):
        return _verdict("out_of_scope", (), blockers)

    query_members, rest = _close(query_keys, contributing)
    groups: list[tuple[list[_Member], frozenset[str]]] = []
    while rest:
        seed = rest[0]
        members, rest = _close(seed.keys, rest[1:])
        groups.append((sorted([seed] + members, key=lambda m: m.ob.id), frozenset()))

    components = [(query_members, query_keys)] + groups
    for members, base in components:
        keys = _keys_of(members, base)
        if not keys <= set(domains):
            return _verdict("unsupported_query", (), blockers)
        size = prod(len(domains[k]) for k in keys)
        if size > ceiling:
            blockers.add(f"ceiling:{size}")
            return _verdict("bounded", (), blockers)

    inconsistent = None
    for members, base in components:
        if not _feasible(members, base, domains, blockers):
            inconsistent = (members, base)
            break
    if inconsistent is not None:
        members, base = inconsistent
        deciding = _minimal(members, lambda subset: not _feasible(subset, base, domains, set()))
        return _verdict("inconsistent", deciding, blockers)

    code, positive, negative = _judge(query, query_members, query_keys, domains, blockers)
    if code == "unsupported_query":
        return _verdict(code, (), blockers)
    deciding = _minimal(query_members, lambda subset: _judge(query, subset, query_keys, domains, set())[0] == code)
    return Decision(code, deciding, tuple(sorted(blockers)), {"positive": positive, "negative": negative})


def _formula(sign: str, applicability, body):
    if sign == "required":
        return Op("or", (Op("not", (applicability,)), body))
    return Op("or", (Op("not", (applicability,)), Op("not", (body,))))


def _keys(term) -> frozenset[str]:
    """Domain keys a term reads: a role's name, an AtEvent's "role@event", and a quantifier's domain."""
    if isinstance(term, Role):
        return frozenset({term.name})
    if isinstance(term, AtEvent):
        return frozenset({f"{term.role}@{term.event}"})
    if isinstance(term, (Op, Apply)):
        return frozenset().union(*(_keys(arg) for arg in term.args)) if term.args else frozenset()
    if isinstance(term, Quant):
        return _keys(term.body) | {term.domain}
    return frozenset()


def _keys_of(members: list[_Member], base: frozenset[str]) -> frozenset[str]:
    return frozenset(base).union(*(m.keys for m in members))


def _close(seed: frozenset[str], pool: list[_Member]) -> tuple[list[_Member], list[_Member]]:
    """The members of the pool connected to the seed through shared keys, and the rest of the pool."""
    keys = set(seed)
    members: list[_Member] = []
    rest = list(pool)
    grew = True
    while grew:
        grew = False
        for m in list(rest):
            if m.keys & keys:
                keys |= m.keys
                members.append(m)
                rest.remove(m)
                grew = True
    return sorted(members, key=lambda m: m.ob.id), rest


def _feasible(members: list[_Member], base: frozenset[str], domains: dict[str, tuple], blockers: set[str]) -> list:
    """The assignments over the component's keys where every member is True. Undefined excludes an assignment."""
    keys = sorted(_keys_of(members, base))
    found = []
    for combo in product(*(domains[k] for k in keys)):
        env = dict(zip(keys, combo))
        results = []
        for m in members:
            value = evaluate(m.formula, env)
            if isinstance(value, Undefined):
                _record_undefined(m.ob.id, value.reason, blockers)
            results.append(value)
        if any(isinstance(r, Undefined) for r in results):
            continue
        if all(r is True for r in results):
            found.append(env)
    return found


def _record_undefined(ob_id: str, reason: str, blockers: set[str]) -> None:
    prefix = f"undefined:{ob_id}:"
    if not any(b.startswith(prefix) for b in blockers):
        blockers.add(prefix + reason)


def _judge(query, members: list[_Member], base: frozenset[str], domains: dict[str, tuple], blockers: set[str]):
    """The code for the query over the members' feasible assignments, with a witness for each side."""
    feasible = _feasible(members, base, domains, blockers)
    if not feasible:
        return "inconsistent", None, None
    positive = negative = None
    for env in feasible:
        value = evaluate(query, env)
        if isinstance(value, Undefined) or not isinstance(value, bool):
            return "unsupported_query", None, None
        if value and positive is None:
            positive = dict(env)
        if not value and negative is None:
            negative = dict(env)
    if positive is not None and negative is not None:
        code = "undetermined"
    elif positive is not None:
        code = "entailed"
    else:
        code = "refuted"
    return code, positive, negative


def _minimal(members: list[_Member], still) -> tuple[str, ...]:
    """Drop members one at a time, in id order, while the verdict stays the same. The remainder is minimal."""
    current = list(members)
    for m in list(members):
        candidate = [x for x in current if x is not m]
        if still(candidate):
            current = candidate
    return tuple(sorted(x.ob.id for x in current))


def _verdict(code: str, deciding: tuple[str, ...], blockers: set[str]) -> Decision:
    assert codes.is_code("solver", code), code
    return Decision(code, deciding, tuple(sorted(blockers)), None)
